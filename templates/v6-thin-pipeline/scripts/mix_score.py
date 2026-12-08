#!/usr/bin/env python3
"""
V6.6 Declarative Studio 3-Movement Scoring & Foley Mastering Engine.
Reads src/durations.json + src/audio_plan.json to compile:
  - src/timeline_meta.json, src/timeline.js, src/subtitles.json (with blackout & slam anchors)
  - assets/generated/master_audio_48k.wav (-14 LUFS studio master with multi-movement BGM,
    vocal-clarity EQ, RMS sidechain ducking, physical Foley SFX, and -inf dB silence cuts)
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
AUDIO_DIR = ROOT / "assets/generated/audio"
OUT_WAV = ROOT / "assets/generated/master_audio_48k.wav"
SR = 48000


def resolve_ffmpeg() -> str:
    local_bin = Path.home() / ".local/bin/ffmpeg"
    return (
        os.environ.get("FFMPEG_BIN")
        or shutil.which("ffmpeg")
        or (str(local_bin) if local_bin.exists() else None)
        or "ffmpeg"
    )


FFMPEG = resolve_ffmpeg()


def vis_len(s: str) -> int:
    return max(1, len(re.sub(r"[，。！？、；：“”‘’（）《》·—\s]", "", s)))


def read_wav(p: Path) -> np.ndarray:
    with wave.open(str(p), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)


def write_wav(p: Path, arr: np.ndarray) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(arr, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(p), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def one_pole_lp(sig: np.ndarray, fc: float) -> np.ndarray:
    a = 1.0 - math.exp(-2.0 * math.pi * fc / SR)
    out = np.empty_like(sig)
    y = 0.0
    for i in range(len(sig)):
        y += a * (sig[i] - y)
        out[i] = y
    return out


def add_st(buf: np.ndarray, sig: np.ndarray, t_sec: float, gain: float = 1.0, pan: float = 0.0) -> None:
    st = int(round(t_sec * SR))
    if st >= len(buf) or len(sig) == 0:
        return
    if st < 0:
        sig = sig[-st:]
        st = 0
    ed = min(len(buf), st + len(sig))
    seg = sig[: ed - st]
    if seg.ndim == 1:
        ang = (pan + 1.0) * 0.25 * math.pi
        buf[st:ed, 0] += seg * (gain * math.cos(ang))
        buf[st:ed, 1] += seg * (gain * math.sin(ang))
    else:
        buf[st:ed] += seg * gain


def apply_fades(seg: np.ndarray, fi_s: float = 0.04, fo_s: float = 0.06) -> np.ndarray:
    out = seg.copy()
    fi = min(len(out) // 3, int(fi_s * SR))
    fo = min(len(out) // 3, int(fo_s * SR))
    if fi > 0:
        out[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    if fo > 0:
        out[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    return out


def load_bgm_segment(
    src_path: Path, ss: float, dur: float, target_rms: float, vocal_carve: bool = True
) -> np.ndarray:
    af = "highpass=f=32,lowpass=f=15000"
    if vocal_carve:
        af += ",equalizer=f=2100:t=q:w=1.1:g=-3.8,equalizer=f=900:t=q:w=1.4:g=-1.8"
    cmd = [
        FFMPEG, "-v", "error", "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}",
        "-i", str(src_path), "-af", af, "-ar", str(SR), "-ac", "2", "-f", "f32le", "-",
    ]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    arr = np.frombuffer(raw, dtype=np.float32).copy().reshape(-1, 2)
    rms = float(np.sqrt(np.mean(arr ** 2)) + 1e-8)
    arr *= target_rms / rms
    return arr


# ── Built-In Physical Foley Library ──
def synth_timpani_slam(rng: np.random.Generator, dur: float = 0.92, **_kw: Any) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f = 96.0 * np.exp(-t * 4.2) + 46.0
    ph = 2 * math.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 3.9) + 0.42 * np.sin(ph * 1.50) * np.exp(-t * 6.5)
    hit = one_pole_lp(rng.normal(0, 1, n).astype(np.float32), 680.0) * np.exp(-t * 34.0)
    return ((body * 0.88 + hit * 0.48) * 0.42).astype(np.float32)


def sfx_blade_rip(rng: np.random.Generator, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.36)
    t = np.arange(n, dtype=np.float32) / SR
    ring = (np.sin(2 * math.pi * 2900 * t) + 0.6 * np.sin(2 * math.pi * 4350 * t)) * np.exp(-t * 14.0)
    sweep = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 28.0)
    return ((ring * 0.45 + sweep * 0.35) * 0.22).astype(np.float32)


def sfx_slr_shutter(rng: np.random.Generator, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.11)
    sig = np.zeros(n, dtype=np.float32)
    for d, fc, amp in [(0.0, 2400.0, 1.0), (0.042, 3100.0, 0.72)]:
        idx = int(d * SR)
        tt = np.arange(n - idx, dtype=np.float32) / SR
        sig[idx:] += (
            rng.normal(0, 0.7, n - idx).astype(np.float32) * np.exp(-tt * 140.0)
            + np.sin(2 * math.pi * fc * tt) * np.exp(-tt * 95.0) * 0.45
        ) * amp
    return (sig * 0.23).astype(np.float32)


def sfx_wax_stamp(rng: np.random.Generator, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.36)
    t = np.arange(n, dtype=np.float32) / SR
    thud = np.sin(2 * math.pi * 76.0 * t) * np.exp(-t * 16.0)
    paper = one_pole_lp(rng.normal(0, 1, n).astype(np.float32), 1400.0) * np.exp(-t * 45.0)
    return ((thud * 0.85 + paper * 0.45) * 0.30).astype(np.float32)


def sfx_electric_arc(rng: np.random.Generator, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.46)
    t = np.arange(n, dtype=np.float32) / SR
    crackle = rng.normal(0, 1, n).astype(np.float32) * (0.5 + 0.5 * np.sin(2 * math.pi * 42 * t)) * np.exp(-t * 7.5)
    buzz = (np.sin(2 * math.pi * 120 * t) + 0.4 * np.sin(2 * math.pi * 240 * t)) * np.exp(-t * 6.0)
    return ((crackle * 0.32 + buzz * 0.25) * 0.22).astype(np.float32)


def sfx_mech_claw(rng: np.random.Generator, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.24)
    t = np.arange(n, dtype=np.float32) / SR
    clack = (np.sin(2 * math.pi * 1480 * t) + 0.5 * np.sin(2 * math.pi * 2960 * t)) * np.exp(-t * 42.0)
    sub = np.sin(2 * math.pi * 110 * t) * np.exp(-t * 22.0)
    return ((clack * 0.45 + sub * 0.55) * 0.24).astype(np.float32)


def sfx_spotlight_switch(rng: np.random.Generator, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.32)
    t = np.arange(n, dtype=np.float32) / SR
    click = rng.normal(0, 0.8, n).astype(np.float32) * np.exp(-t * 110.0)
    boom = np.sin(2 * math.pi * 68 * t) * np.exp(-t * 14.0)
    return ((click * 0.35 + boom * 0.78) * 0.28).astype(np.float32)


def sfx_parchment_slash(rng: np.random.Generator, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.45)
    t = np.arange(n, dtype=np.float32) / SR
    ns = rng.normal(0, 1, n).astype(np.float32)
    bp = one_pole_lp(ns, 4600.0) - one_pole_lp(ns, 1200.0)
    env = np.sin(math.pi * t / 0.45) ** 1.4
    return (bp * env * 0.20).astype(np.float32)


def sfx_chain_snap(rng: np.random.Generator, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.55)
    t = np.arange(n, dtype=np.float32) / SR
    snap = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 45.0)
    clang = (np.sin(2 * math.pi * 1680 * t) + 0.7 * np.sin(2 * math.pi * 2890 * t)) * np.exp(-t * 11.0)
    sub = np.sin(2 * math.pi * 64 * t) * np.exp(-t * 9.0)
    return ((snap * 0.45 + clang * 0.5 + sub * 0.55) * 0.28).astype(np.float32)


def sfx_flywheel_tick(rng: np.random.Generator, pitch_hz: float = 1320.0, **_kw: Any) -> np.ndarray:
    n = int(SR * 0.14)
    t = np.arange(n, dtype=np.float32) / SR
    ping = (np.sin(2 * math.pi * pitch_hz * t) + 0.35 * np.sin(2 * math.pi * pitch_hz * 2.0 * t)) * np.exp(-t * 36.0)
    tick = rng.normal(0, 0.5, n).astype(np.float32) * np.exp(-t * 140.0)
    return ((ping * 0.55 + tick * 0.30) * 0.18).astype(np.float32)


FOLEY_FUNCS = {
    "timpani_slam": synth_timpani_slam,
    "blade_rip": sfx_blade_rip,
    "slr_shutter": sfx_slr_shutter,
    "wax_stamp": sfx_wax_stamp,
    "electric_arc": sfx_electric_arc,
    "mech_claw": sfx_mech_claw,
    "spotlight_switch": sfx_spotlight_switch,
    "parchment_slash": sfx_parchment_slash,
    "chain_snap": sfx_chain_snap,
    "flywheel_tick": sfx_flywheel_tick,
}


def add_scoring_reverb(buf: np.ndarray) -> np.ndarray:
    out = buf.copy()
    for d_s, g_l, g_r in [(0.028, 0.14, 0.09), (0.058, 0.09, 0.12), (0.112, 0.07, 0.06)]:
        d = int(d_s * SR)
        if d < len(buf):
            out[d:, 0] += buf[:-d, 1] * g_l
            out[d:, 1] += buf[:-d, 0] * g_r
    return out


def resolve_anchor(
    spec: Any,
    total_dur: float,
    by_id: Dict[str, Dict[str, Any]],
    stage_by_code: Dict[str, Dict[str, Any]],
    finale_sil: Optional[List[float]],
) -> float:
    if isinstance(spec, (int, float)):
        return float(spec)
    s = str(spec).strip()
    if s == "start":
        return 0.0
    if s == "end":
        return total_dur
    if s == "finale_silence:start" and finale_sil:
        return finale_sil[0]
    if s == "finale_silence:end" and finale_sil:
        return finale_sil[1]
    parts = s.split(":")
    if len(parts) == 3 and parts[0] == "stage" and parts[1] in stage_by_code:
        return float(stage_by_code[parts[1]].get(parts[2], 0.0))
    if len(parts) == 3 and parts[0] == "line" and parts[1] in by_id:
        ln = by_id[parts[1]]
        if parts[2] == "start":
            return float(ln["start"])
        if parts[2] == "end":
            return float(ln["end"])
        return float(ln["start"]) + float(ln["duration"]) * float(parts[2])
    raise ValueError(f"Unknown timeline anchor: {spec!r}")


def main() -> None:
    ap = argparse.ArgumentParser(description="V6.6 Declarative Multi-Movement Score & Foley Master")
    ap.add_argument("--plan", default=str(SRC_DIR / "audio_plan.json"), help="Path to audio_plan.json")
    ap.add_argument("--audition", action="store_true", help="Export 3 short review MP3 mixes into assets/scratch/audition")
    args = ap.parse_args()

    durations = json.loads((SRC_DIR / "durations.json").read_text(encoding="utf-8"))
    plan_path = Path(args.plan)
    plan: Dict[str, Any] = json.loads(plan_path.read_text(encoding="utf-8")) if plan_path.exists() else {}

    gaps_cfg = plan.get("gaps", {})
    default_gap = float(gaps_cfg.get("default_gap", 0.16))
    lead_in = float(gaps_cfg.get("lead_in", 0.06))

    t_cur = lead_in
    lines_meta: List[Dict[str, Any]] = []
    subtitles: List[Dict[str, Any]] = []
    for item in durations:
        lid = item["id"]
        dur = float(item["duration"])
        st, ed = round(t_cur, 3), round(t_cur + dur, 3)
        lines_meta.append({
            "id": lid,
            "stage": item["stage"],
            "start": st,
            "end": ed,
            "duration": dur,
            "tts": item["tts"],
            "wav": item["wav"],
        })
        subs = item.get("subs", [])
        tot_w = sum(vis_len(s[0]) for s in subs) or 1
        sc = st
        for i, (txt, hl) in enumerate(subs):
            w = vis_len(txt)
            sd = (ed - sc) if i == len(subs) - 1 else dur * (w / tot_w)
            subtitles.append({"id": f"{lid}_{i+1}", "start": round(sc, 3), "end": round(sc + sd, 3), "text": txt, "hl": hl})
            sc += sd
        t_cur = ed + float(gaps_cfg.get(lid, default_gap))

    total_dur = round(t_cur, 3)
    by_id = {x["id"]: x for x in lines_meta}

    # Build stages & blackout silence windows
    stages_cfg = plan.get("stages") or [
        {"code": "ST1", "stage": 1, "first_line": lines_meta[0]["id"], "title": plan.get("title", ROOT.name)}
    ]
    sil_windows: List[Tuple[float, float]] = []
    raw_stages: List[Dict[str, Any]] = []
    for s in stages_cfg:
        snum = int(s["stage"])
        after_id = s.get("after_line")
        sil_start = 0.0
        slam_at = 0.0
        if after_id and after_id in by_id:
            sil_dur = float(s.get("silence_dur", 0.28))
            sil_start = round(by_id[after_id]["end"] + float(s.get("pad_after", 0.04)), 3)
            slam_at = round(sil_start + sil_dur, 3)
            sil_windows.append((sil_start, slam_at))
        first_id = s.get("first_line", lines_meta[0]["id"])
        raw_stages.append({
            "code": s["code"],
            "stage": snum,
            "title": s["title"],
            "silence_start": sil_start,
            "slam_at": slam_at,
            "first_line_start": by_id[first_id]["start"] if first_id in by_id else 0.0,
        })

    for idx, rs in enumerate(raw_stages):
        rs["start"] = 0.0 if idx == 0 else rs["silence_start"]
        rs["end"] = raw_stages[idx + 1]["silence_start"] if idx + 1 < len(raw_stages) else total_dur

    finale_sil: Optional[List[float]] = None
    fs_cfg = plan.get("finale_silence")
    if fs_cfg and fs_cfg.get("after_line") in by_id and fs_cfg.get("before_line") in by_id:
        sa = round(by_id[fs_cfg["after_line"]]["end"] + float(fs_cfg.get("pad_after", 0.04)), 3)
        sb = round(by_id[fs_cfg["before_line"]]["start"] - float(fs_cfg.get("pad_before", 0.02)), 3)
        if sb > sa:
            finale_sil = [sa, sb]
            sil_windows.append((sa, sb))

    stage_by_code = {s["code"]: s for s in raw_stages}
    meta: Dict[str, Any] = {
        "title": plan.get("title", ROOT.name),
        "output_name": plan.get("output_name", ROOT.name),
        "fps": int(plan.get("fps", 60)),
        "width": int(plan.get("width", 1920)),
        "height": int(plan.get("height", 1080)),
        "total_duration": total_dur,
        "stages": raw_stages,
        "lines": lines_meta,
    }
    if finale_sil:
        meta["finale_silence"] = finale_sil

    (SRC_DIR / "timeline_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (SRC_DIR / "timeline.js").write_text(f"window.TIMELINE = {json.dumps(meta, ensure_ascii=False, indent=2)};\n", encoding="utf-8")
    (SRC_DIR / "subtitles.json").write_text(json.dumps(subtitles, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ V6.6 Timeline compiled: {total_dur:.2f}s | {len(raw_stages)} acts | {len(subtitles)} subtitles")

    # Assemble voice track & sidechain envelope
    mix_cfg = plan.get("mix", {})
    voice_gain = float(mix_cfg.get("voice_gain", 1.12))
    duck_depth = float(mix_cfg.get("duck_depth", 0.56))
    sfx_gain = float(mix_cfg.get("sfx_gain", 0.78))
    tail_boost_val = float(mix_cfg.get("tail_boost", 1.35))

    n_tot = int(math.ceil(total_dur * SR)) + SR
    voice_buf = np.zeros((n_tot, 2), dtype=np.float32)
    voice_env = np.zeros(n_tot, dtype=np.float32)
    for ln in lines_meta:
        w = read_wav(AUDIO_DIR / ln["wav"])
        s0 = int(round(ln["start"] * SR))
        s1 = min(n_tot, s0 + len(w))
        voice_buf[s0:s1] += w[: s1 - s0] * voice_gain
        voice_env[max(0, s0 - int(0.08 * SR)) : min(n_tot, s1 + int(0.16 * SR))] = 1.0

    voice_rms = float(np.sqrt(np.mean(voice_buf[voice_env > 0.5] ** 2)) + 1e-8)
    voice_env_sm = one_pole_lp(voice_env, 4.5)

    # Multi-movement Studio BGM track
    bgm_buf = np.zeros((n_tot, 2), dtype=np.float32)
    for mv in plan.get("movements", []):
        src = Path(mv["file"]).expanduser()
        if not src.is_absolute():
            src = ROOT / src
        if not src.exists():
            print(f"⚠️  Skipping missing BGM file: {src}")
            continue
        tl_st = resolve_anchor(mv["timeline_start"], total_dur, by_id, stage_by_code, finale_sil)
        tl_ed = resolve_anchor(mv["timeline_end"], total_dur, by_id, stage_by_code, finale_sil)
        dur = max(0.1, tl_ed - tl_st)
        seg = load_bgm_segment(
            src, ss=float(mv.get("src_start", 0.0)), dur=dur + 0.1,
            target_rms=voice_rms * float(mv.get("level_ratio", 0.38)),
            vocal_carve=bool(mv.get("vocal_carve", True)),
        )
        taper_s = float(mv.get("taper_tail_sec", 0.0))
        taper_g = float(mv.get("taper_tail_gain", 1.0))
        if taper_s > 0 and taper_g < 1.0:
            tn = min(len(seg), int(taper_s * SR))
            seg[-tn:] *= np.linspace(1.0, taper_g, tn, dtype=np.float32)[:, None]
        seg = apply_fades(seg, fi_s=float(mv.get("fade_in", 0.05)), fo_s=float(mv.get("fade_out", 0.05)))
        add_st(bgm_buf, seg, tl_st, gain=1.0)

    # Physical Foley + Custom SFX
    rng = np.random.default_rng(int(plan.get("seed", 52136)))
    sfx_buf = np.zeros((n_tot, 2), dtype=np.float32)
    for cue in plan.get("foley", []):
        at_sec = resolve_anchor(cue["at"], total_dur, by_id, stage_by_code, finale_sil)
        rep = int(cue.get("repeat", 1))
        step = float(cue.get("step", 0.0))
        gain = float(cue.get("gain", 0.9))
        pan = float(cue.get("pan", 0.0))
        pan_step = float(cue.get("pan_step", 0.0))
        if "file" in cue:
            fp = Path(cue["file"]).expanduser()
            if not fp.is_absolute():
                fp = ROOT / fp
            if not fp.exists():
                print(f"⚠️  Skipping missing SFX file: {fp}")
                continue
            sig = load_bgm_segment(fp, ss=0.0, dur=float(cue.get("dur", 3.0)), target_rms=0.14, vocal_carve=False)
            for k in range(rep):
                add_st(sfx_buf, sig, at_sec + k * step, gain=gain, pan=pan + k * pan_step)
        else:
            fn = FOLEY_FUNCS.get(cue.get("type", ""))
            if not fn:
                print(f"⚠️  Unknown Foley type: {cue.get('type')}")
                continue
            for k in range(rep):
                kw = {"pitch_hz": float(cue.get("pitch_hz", 1320.0)) + k * float(cue.get("pitch_step", 0.0))}
                sig = fn(rng, **kw)
                add_st(sfx_buf, sig, at_sec + k * step, gain=gain, pan=pan + k * pan_step)

    sfx_buf = add_scoring_reverb(sfx_buf)

    # Razor-clean -inf dB blackout silence enforcement
    fade_s = int(0.022 * SR)
    for sa, sb in sil_windows:
        i0, i1 = int(round(sa * SR)), int(round(sb * SR))
        if 0 < i0 < i1 < n_tot:
            bgm_buf[i0:i1] = 0.0
            sfx_buf[i0:i1] = 0.0
            if i0 >= fade_s:
                ramp = np.linspace(1.0, 0.0, fade_s, dtype=np.float32)[:, None]
                bgm_buf[i0 - fade_s : i0] *= ramp
                sfx_buf[i0 - fade_s : i0] *= ramp

    duck_gain = (1.0 - duck_depth * voice_env_sm)[:, None]
    last_end_idx = int(round(lines_meta[-1]["end"] * SR))
    tail_boost = np.ones((n_tot, 1), dtype=np.float32)
    r_n = int(0.45 * SR)
    if tail_boost_val > 1.0 and last_end_idx + r_n < n_tot:
        tail_boost[last_end_idx : last_end_idx + r_n, 0] = np.linspace(1.0, tail_boost_val, r_n, dtype=np.float32)
        tail_boost[last_end_idx + r_n :, 0] = tail_boost_val

    mix = voice_buf + bgm_buf * duck_gain * tail_boost + sfx_buf * sfx_gain
    end_idx = int(round(total_dur * SR))
    mix = mix[:end_idx]
    fi, fo = int(0.05 * SR), min(len(mix) // 4, int(1.35 * SR))
    mix[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    mix[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

    raw_wav = OUT_WAV.with_name("master_raw_48k.wav")
    write_wav(raw_wav, mix)
    subprocess.run([
        FFMPEG, "-y", "-i", str(raw_wav),
        "-af", "loudnorm=I=-14:TP=-1.2:LRA=9",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(OUT_WAV),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw_wav.unlink(missing_ok=True)

    eb = subprocess.run([FFMPEG, "-i", str(OUT_WAV), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    summary = "\n".join(eb.stderr.splitlines()[-12:])
    print(f"🎉 V6.6 Studio 48kHz Master Ready ({total_dur:.2f}s): {OUT_WAV}\n{summary}")

    if args.audition:
        aud_dir = ROOT / "assets/scratch/audition"
        aud_dir.mkdir(parents=True, exist_ok=True)
        mid_ss = max(0.0, total_dur * 0.52)
        fin_ss = max(0.0, total_dur - 16.0)
        for name, ss, d in [("mix_01_open.mp3", 0.0, min(22.0, total_dur)), ("mix_02_mid.mp3", mid_ss, 14.0), ("mix_03_finale.mp3", fin_ss, 16.0)]:
            subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{ss:.1f}", "-t", f"{d:.1f}", "-i", str(OUT_WAV), "-b:a", "128k", str(aud_dir / name)], check=True)
        print(f"✓ Exported 3 audition mixes -> {aud_dir}")


if __name__ == "__main__":
    main()
