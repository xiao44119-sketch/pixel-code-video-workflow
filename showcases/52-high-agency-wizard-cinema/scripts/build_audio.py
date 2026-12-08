#!/usr/bin/env python3
"""
V6.5 Wizard-Finance Studio 3-Movement 48kHz Acoustic & Foley Engine (v2 Pre-Publish Master)
《巫师财经风｜把方向盘抢回来：高能动性》（16:9 原生 60fps）

三乐章真实录音室原声配乐架构：
1. 第一乐章（冷启动 + 壹 + 贰 | 0.00s - 125.18s）：
   冷峻脉冲金融纪录片律动 (`bgm_act012_pulse.mp3`) — 紧绷低频脉冲 + 精密节拍 + 极简暗调钢琴；
2. 第二乐章（叁 + 肆 | 125.46s - 215.20s）：
   史诗交响急促跳弓弦乐 (`bgm_act34_symphony.mp3`) — CH03 由深沉宇宙铜管切入 3D 观念宇宙，
   CH04 跨入交响高潮推进 10 级破壁与五步飞轮，直冲 S21 峰顶后 0.48s 刀切死寂；
3. 第三乐章（终幕主语金句 | 215.72s - 224.70s）：
   音乐厅大三角钢琴与弦乐终曲和弦 (`bgm_finale_piano.mp3` 尾声乐句) — 自然泛音余韵收束；
4. 声场精修：
   人声中频避让 EQ (-3.5dB @ 2.2kHz) + 平滑 RMS 侧链闪避 + 5 处绝对真空断音 + 全片物理拟音 Foley + EBU R128 -14 LUFS 母带。
"""
import json
import math
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
AUDIO_DIR = ROOT / "assets/generated/audio"
BGM_DIR = ROOT / "assets/imported/bgm"
OUT_WAV = ROOT / "assets/generated/master_audio_48k.wav"
FFMPEG = (
    os.environ.get("FFMPEG_BIN")
    or shutil.which("ffmpeg")
    or (str(Path.home() / ".local/bin/ffmpeg") if (Path.home() / ".local/bin/ffmpeg").exists() else None)
    or "ffmpeg"
)
SR = 48000

STAGES = [
    ("COLD", 0, "S01", "冷启动暴击：90% 技能作废"),
    ("CH01", 1, "S04", "壹 · 50% 的人，死于机械顺从"),
    ("CH02", 2, "S09", "贰 · 工具会报废，语境永远值钱"),
    ("CH03", 3, "S14", "叁 · AI 夺不走的 5 大底牌"),
    ("CH04", 4, "S18", "肆 · 杀出你的 10 级新手村"),
]

# Tight 0.14-0.20s fast-cut pacing; 0.96s chapter slam windows (0.28s pure blackout silence + 0.64s slam)
GAP_AFTER = {
    "S01": 0.14,
    "S02": 0.14,
    "S03": 0.96,  # -> CH01 Chapter Slam!
    "S04": 0.16,
    "S05": 0.16,
    "S06": 0.18,
    "S07": 0.14,
    "S08": 0.96,  # -> CH02 Chapter Slam!
    "S09": 0.14,
    "S10": 0.16,
    "S11": 0.16,
    "S12": 0.16,
    "S13": 0.96,  # -> CH03 Chapter Slam!
    "S14": 0.18,
    "S15": 0.16,
    "S16": 0.16,
    "S17": 0.96,  # -> CH04 Chapter Slam!
    "S18": 0.16,
    "S19": 0.18,
    "S20": 0.20,
    "S21": 0.56,  # 0.48s 绝对真空黑屏静音 -> 终极主语钢琴金句!
    "S22": 2.30,  # 音乐厅钢琴尾音自然消散
}


def vis_len(s: str) -> int:
    return max(1, len(re.sub(r"[，。！？、；：“”‘’（）《》·—\s]", "", s)))


def read_wav(p: Path) -> np.ndarray:
    with wave.open(str(p), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)


def write_wav(p: Path, arr: np.ndarray):
    pcm = (np.clip(arr, -0.98, 0.98) * 32767.0).astype(np.int16)
    with wave.open(str(p), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def load_bgm_segment(mp3_path: Path, ss: float, dur: float, target_rms: float, vocal_carve: bool = True) -> np.ndarray:
    """Decode studio BGM slice to 48kHz stereo float32 with optional vocal-clarity EQ & RMS leveling."""
    af = "highpass=f=32,lowpass=f=15000"
    if vocal_carve:
        # Gentle studio dip around narrator vocal presence (1.2-3.4kHz) so narration cuts cleanly
        af += ",equalizer=f=2100:t=q:w=1.1:g=-3.8,equalizer=f=900:t=q:w=1.4:g=-1.8"
    cmd = [
        FFMPEG, "-v", "error",
        "-ss", f"{ss:.3f}", "-t", f"{dur:.3f}",
        "-i", str(mp3_path),
        "-af", af,
        "-ar", str(SR), "-ac", "2", "-f", "f32le", "-",
    ]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    arr = np.frombuffer(raw, dtype=np.float32).copy().reshape(-1, 2)
    rms = float(np.sqrt(np.mean(arr ** 2)) + 1e-8)
    arr *= (target_rms / rms)
    return arr


def one_pole_lp(sig: np.ndarray, fc: float) -> np.ndarray:
    a = 1.0 - math.exp(-2.0 * math.pi * fc / SR)
    out = np.empty_like(sig)
    y = 0.0
    for i in range(len(sig)):
        y += a * (sig[i] - y)
        out[i] = y
    return out


def add_st(buf: np.ndarray, sig: np.ndarray, t_sec: float, gain: float = 1.0, pan: float = 0.0):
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


# ── Physical Foley & Cinematic Impact SFX ──
def synth_timpani_slam(rng, dur: float = 0.92) -> np.ndarray:
    """Symphonic Timpani + sub-brass chapter slam after 0.28s pure silence."""
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f = 96.0 * np.exp(-t * 4.2) + 46.0
    ph = 2 * math.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 3.9) + 0.42 * np.sin(ph * 1.50) * np.exp(-t * 6.5)
    hit = one_pole_lp(rng.normal(0, 1, n).astype(np.float32), 680.0) * np.exp(-t * 34.0)
    return ((body * 0.88 + hit * 0.48) * 0.42).astype(np.float32)


def sfx_blade_rip(rng) -> np.ndarray:
    """0.04s metallic cold-open blade rip."""
    n = int(SR * 0.36)
    t = np.arange(n, dtype=np.float32) / SR
    ring = (np.sin(2 * math.pi * 2900 * t) + 0.6 * np.sin(2 * math.pi * 4350 * t)) * np.exp(-t * 14.0)
    sweep = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 28.0)
    return ((ring * 0.45 + sweep * 0.35) * 0.22).astype(np.float32)


def sfx_slr_shutter(rng) -> np.ndarray:
    """Crisp SLR mechanical mirror-slap shutter click."""
    n = int(SR * 0.11)
    t = np.arange(n, dtype=np.float32) / SR
    sig = np.zeros(n, dtype=np.float32)
    for d, fc, amp in [(0.0, 2400.0, 1.0), (0.042, 3100.0, 0.72)]:
        idx = int(d * SR)
        tt = np.arange(n - idx, dtype=np.float32) / SR
        sig[idx:] += (
            rng.normal(0, 0.7, n - idx).astype(np.float32) * np.exp(-tt * 140.0)
            + np.sin(2 * math.pi * fc * tt) * np.exp(-tt * 95.0) * 0.45
        ) * amp
    return (sig * 0.23).astype(np.float32)


def sfx_wax_stamp_thud(rng) -> np.ndarray:
    n = int(SR * 0.36)
    t = np.arange(n, dtype=np.float32) / SR
    thud = np.sin(2 * math.pi * 76.0 * t) * np.exp(-t * 16.0)
    paper = one_pole_lp(rng.normal(0, 1, n).astype(np.float32), 1400.0) * np.exp(-t * 45.0)
    return ((thud * 0.85 + paper * 0.45) * 0.30).astype(np.float32)


def sfx_electric_arc(rng) -> np.ndarray:
    """Seligman cage high-voltage electrical zap."""
    n = int(SR * 0.46)
    t = np.arange(n, dtype=np.float32) / SR
    crackle = rng.normal(0, 1, n).astype(np.float32) * (0.5 + 0.5 * np.sin(2 * math.pi * 42 * t)) * np.exp(-t * 7.5)
    buzz = (np.sin(2 * math.pi * 120 * t) + 0.4 * np.sin(2 * math.pi * 240 * t)) * np.exp(-t * 6.0)
    return ((crackle * 0.32 + buzz * 0.25) * 0.22).astype(np.float32)


def sfx_mech_claw_lock(rng) -> np.ndarray:
    """Crisp mechanical ratcheting claw grab for Difficult -> Impossible."""
    n = int(SR * 0.24)
    t = np.arange(n, dtype=np.float32) / SR
    clack = (np.sin(2 * math.pi * 1480 * t) + 0.5 * np.sin(2 * math.pi * 2960 * t)) * np.exp(-t * 42.0)
    sub = np.sin(2 * math.pi * 110 * t) * np.exp(-t * 22.0)
    return ((clack * 0.45 + sub * 0.55) * 0.24).astype(np.float32)


def sfx_spotlight_switch(rng) -> np.ndarray:
    """Stage spotlight power-on thump for S11 Context x Vision."""
    n = int(SR * 0.32)
    t = np.arange(n, dtype=np.float32) / SR
    click = rng.normal(0, 0.8, n).astype(np.float32) * np.exp(-t * 110.0)
    boom = np.sin(2 * math.pi * 68 * t) * np.exp(-t * 14.0)
    return ((click * 0.35 + boom * 0.78) * 0.28).astype(np.float32)


def sfx_parchment_slash(rng) -> np.ndarray:
    n = int(SR * 0.45)
    t = np.arange(n, dtype=np.float32) / SR
    ns = rng.normal(0, 1, n).astype(np.float32)
    bp = one_pole_lp(ns, 4600.0) - one_pole_lp(ns, 1200.0)
    env = np.sin(math.pi * t / 0.45) ** 1.4
    return (bp * env * 0.20).astype(np.float32)


def sfx_chain_snap(rng) -> np.ndarray:
    """LV.10 chain severed by crimson blade!"""
    n = int(SR * 0.55)
    t = np.arange(n, dtype=np.float32) / SR
    snap = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 45.0)
    clang = (np.sin(2 * math.pi * 1680 * t) + 0.7 * np.sin(2 * math.pi * 2890 * t)) * np.exp(-t * 11.0)
    sub = np.sin(2 * math.pi * 64 * t) * np.exp(-t * 9.0)
    return ((snap * 0.45 + clang * 0.5 + sub * 0.55) * 0.28).astype(np.float32)


def sfx_flywheel_tick(rng, pitch_hz: float = 1320.0) -> np.ndarray:
    """Precision horological click as each of the 5 Flywheel steps locks in."""
    n = int(SR * 0.14)
    t = np.arange(n, dtype=np.float32) / SR
    ping = (np.sin(2 * math.pi * pitch_hz * t) + 0.35 * np.sin(2 * math.pi * pitch_hz * 2.0 * t)) * np.exp(-t * 36.0)
    tick = rng.normal(0, 0.5, n).astype(np.float32) * np.exp(-t * 140.0)
    return ((ping * 0.55 + tick * 0.30) * 0.18).astype(np.float32)


def add_scoring_reverb(buf: np.ndarray) -> np.ndarray:
    out = buf.copy()
    for d_s, gL, gR in [(0.028, 0.14, 0.09), (0.058, 0.09, 0.12), (0.112, 0.07, 0.06)]:
        d = int(d_s * SR)
        if d < len(buf):
            out[d:, 0] += buf[:-d, 1] * gL
            out[d:, 1] += buf[:-d, 0] * gR
    return out


def apply_fades(seg: np.ndarray, fi_s: float = 0.04, fo_s: float = 0.06) -> np.ndarray:
    out = seg.copy()
    fi = min(len(out) // 3, int(fi_s * SR))
    fo = min(len(out) // 3, int(fo_s * SR))
    if fi > 0:
        out[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    if fo > 0:
        out[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]
    return out


def main():
    durations = json.loads((SRC_DIR / "durations.json").read_text(encoding="utf-8"))

    t_cur = 0.06
    lines_meta = []
    subtitles = []
    for item in durations:
        lid = item["id"]
        dur = float(item["duration"])
        st = round(t_cur, 3)
        ed = round(t_cur + dur, 3)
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
            subtitles.append({
                "id": f"{lid}_{i+1}",
                "start": round(sc, 3),
                "end": round(sc + sd, 3),
                "text": txt,
                "hl": hl,
            })
            sc += sd
        t_cur = ed + GAP_AFTER.get(lid, 0.16)

    total_dur = round(t_cur, 3)
    by_id = {x["id"]: x for x in lines_meta}

    # Exact 0.28s pure-black silence windows + chapter card slam timings
    chapters = {}
    for prev_id, st_num in [("S03", 1), ("S08", 2), ("S13", 3), ("S17", 4)]:
        sil_start = round(by_id[prev_id]["end"] + 0.04, 3)
        slam_at = round(sil_start + 0.28, 3)
        chapters[st_num] = {"silence_start": sil_start, "slam_at": slam_at}

    finale_silence = [round(by_id["S21"]["end"] + 0.04, 3), round(by_id["S22"]["start"] - 0.02, 3)]

    stages_meta = []
    for idx, (code, snum, first_id, title) in enumerate(STAGES):
        st_start = 0.0 if idx == 0 else chapters[snum]["silence_start"]
        if idx + 1 < len(STAGES):
            st_end = chapters[STAGES[idx + 1][1]]["silence_start"]
        else:
            st_end = total_dur
        stages_meta.append({
            "code": code,
            "stage": snum,
            "title": title,
            "start": round(st_start, 3),
            "end": round(st_end, 3),
            "silence_start": chapters[snum]["silence_start"] if snum in chapters else 0.0,
            "slam_at": chapters[snum]["slam_at"] if snum in chapters else 0.0,
            "first_line_start": by_id[first_id]["start"],
        })

    meta = {
        "title": "把方向盘抢回来：未来10年唯一不会作废的能力｜高能动性",
        "output_name": "巫师财经风_把方向盘抢回来_高能动性_骁清Finn",
        "fps": 60,
        "width": 1920,
        "height": 1080,
        "total_duration": total_dur,
        "finale_silence": finale_silence,
        "stages": stages_meta,
        "lines": lines_meta,
    }
    (SRC_DIR / "timeline_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (SRC_DIR / "timeline.js").write_text(f"window.TIMELINE = {json.dumps(meta, ensure_ascii=False, indent=2)};\n", encoding="utf-8")
    (SRC_DIR / "subtitles.json").write_text(json.dumps(subtitles, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ Wizard v2 Timeline compiled: {total_dur:.2f}s | {len(stages_meta)} acts | {len(subtitles)} subtitles")

    n_tot = int(math.ceil(total_dur * SR)) + SR
    voice_buf = np.zeros((n_tot, 2), dtype=np.float32)
    voice_env = np.zeros(n_tot, dtype=np.float32)

    # Voice track + smooth RMS-aligned sidechain gate
    for ln in lines_meta:
        w = read_wav(AUDIO_DIR / ln["wav"])
        s0 = int(round(ln["start"] * SR))
        s1 = min(n_tot, s0 + len(w))
        voice_buf[s0:s1] += w[: s1 - s0] * 1.12
        e0 = max(0, s0 - int(0.08 * SR))
        e1 = min(n_tot, s1 + int(0.16 * SR))
        voice_env[e0:e1] = 1.0

    voice_rms = float(np.sqrt(np.mean(voice_buf[voice_env > 0.5] ** 2)) + 1e-8)
    print(f"  Voice active RMS: {voice_rms:.4f}")
    voice_env_sm = one_pole_lp(voice_env, 4.5)

    # ── 3-Movement Studio BGM Score ──
    bgm_buf = np.zeros((n_tot, 2), dtype=np.float32)

    # Movement I: Cold Open + Act 1 + Act 2 (0.00s -> CH03 silence_start = 125.18s)
    # Sleek, tense, forward-driving investigative finance pulse (100% pure instrumental!)
    m1_end = chapters[3]["silence_start"]
    m1 = load_bgm_segment(BGM_DIR / "bgm_act012_pulse.mp3", ss=0.0, dur=m1_end + 0.1, target_rms=voice_rms * 0.39, vocal_carve=True)
    m1 = apply_fades(m1, fi_s=0.05, fo_s=0.04)
    add_st(bgm_buf, m1, 0.0, gain=1.0)

    # Movement II-A: Act 3 (CH03 slam_at 125.46s -> CH04 silence_start 166.81s)
    # Cosmic orchestral horn intro -> driving Vivaldi/Zimmer spiccato strings!
    m2a_start = chapters[3]["slam_at"]
    m2a_dur = chapters[4]["silence_start"] - m2a_start
    m2a = load_bgm_segment(BGM_DIR / "bgm_act34_symphony.mp3", ss=0.5, dur=m2a_dur + 0.1, target_rms=voice_rms * 0.41, vocal_carve=True)
    m2a = apply_fades(m2a, fi_s=0.06, fo_s=0.04)
    add_st(bgm_buf, m2a, m2a_start, gain=1.0)

    # Movement II-B: Act 4 Climax (CH04 slam_at 167.09s -> finale_silence[0] 215.20s)
    # Jumps cleanly into the massive symphonic climax arc (120.0s -> 168.11s) with gentle dynamic compression so war drums never mask narration!
    m2b_start = chapters[4]["slam_at"]
    m2b_dur = finale_silence[0] - m2b_start
    m2b = load_bgm_segment(BGM_DIR / "bgm_act34_symphony.mp3", ss=120.0, dur=m2b_dur + 0.1, target_rms=voice_rms * 0.35, vocal_carve=True)
    # Soft-tame the final 9s war-drum surge (159s-168s in source) so S21 lands with laser vocal clarity
    tame_n = min(len(m2b), int(9.5 * SR))
    if tame_n > 0:
        m2b[-tame_n:] *= np.linspace(1.0, 0.78, tame_n, dtype=np.float32)[:, None]
    m2b = apply_fades(m2b, fi_s=0.04, fo_s=0.03)
    add_st(bgm_buf, m2b, m2b_start, gain=1.0)

    # Movement III: Grand Concert Piano & Strings Resolution (S22.start 215.72s -> 224.70s)
    # Sublime final resolution phrase from 194.2s with natural hall decay!
    m3_start = by_id["S22"]["start"] - 0.02
    m3_dur = total_dur - m3_start
    m3 = load_bgm_segment(BGM_DIR / "bgm_finale_piano.mp3", ss=194.2, dur=m3_dur + 0.2, target_rms=voice_rms * 0.38, vocal_carve=False)
    m3 = apply_fades(m3, fi_s=0.08, fo_s=1.40)
    add_st(bgm_buf, m3, m3_start, gain=1.0)

    # ── Physical Foley & Precision Cut SFX ──
    rng = np.random.default_rng(52136)
    sfx_buf = np.zeros((n_tot, 2), dtype=np.float32)

    # S01: 0.03s blade rip + 4x 0.70s SLR shutter clicks + Crimson wax stamp slam
    add_st(sfx_buf, sfx_blade_rip(rng), 0.03, gain=0.95, pan=0.0)
    for k in range(4):
        add_st(sfx_buf, sfx_slr_shutter(rng), 0.35 + k * 0.70, gain=0.92, pan=-0.22 + k * 0.14)
    add_st(sfx_buf, sfx_wax_stamp_thud(rng), by_id["S01"]["start"] + by_id["S01"]["duration"] * 0.74, gain=1.05, pan=0.0)

    # 4 Chapter Timpani Slams right at slam_at after 0.28s dead silence!
    for st_num in (1, 2, 3, 4):
        add_st(sfx_buf, synth_timpani_slam(rng, 0.92), chapters[st_num]["slam_at"], gain=1.0, pan=0.0)

    # S06 Seligman electric arc
    add_st(sfx_buf, sfx_electric_arc(rng), by_id["S06"]["start"] + by_id["S06"]["duration"] * 0.24, gain=0.85, pan=-0.2)
    # S07 Mechanical claw grabbing Difficult -> Impossible
    add_st(sfx_buf, sfx_mech_claw_lock(rng), by_id["S07"]["start"] + by_id["S07"]["duration"] * 0.28, gain=0.85, pan=0.0)
    # S08 Chief Scientist radar lock-in
    add_st(sfx_buf, sfx_flywheel_tick(rng, 1680.0), by_id["S08"]["start"] + 0.12, gain=0.85, pan=0.15)
    # S11 Cold stage spotlight switch ON (Context x Vision)
    add_st(sfx_buf, sfx_spotlight_switch(rng), by_id["S11"]["start"] + 0.02, gain=0.92, pan=0.0)
    # S12 Shakespeare parchment crimson brush slash
    add_st(sfx_buf, sfx_parchment_slash(rng), by_id["S12"]["start"] + by_id["S12"]["duration"] * 0.58, gain=0.95, pan=0.1)
    # S16 Rocket compute telemetry ping
    add_st(sfx_buf, sfx_flywheel_tick(rng, 1860.0), by_id["S16"]["start"] + 0.15, gain=0.75, pan=-0.12)
    # S20 LV.10 Chain Snap + 5 precision ticks synced to the 5 Flywheel steps!
    add_st(sfx_buf, sfx_chain_snap(rng), by_id["S20"]["start"] + 0.08, gain=1.0, pan=0.0)
    for k, frac in enumerate([0.24, 0.40, 0.56, 0.70, 0.84]):
        ft = by_id["S20"]["start"] + by_id["S20"]["duration"] * frac
        add_st(sfx_buf, sfx_flywheel_tick(rng, 1180.0 + k * 140.0), ft, gain=0.78, pan=-0.2 + k * 0.1)

    sfx_buf = add_scoring_reverb(sfx_buf)

    # ── Enforce 100% Razor-Clean -inf dB Silence Inside All 5 Blackout Windows ──
    SILENCE_WINDOWS = [
        (chapters[1]["silence_start"], chapters[1]["slam_at"]),
        (chapters[2]["silence_start"], chapters[2]["slam_at"]),
        (chapters[3]["silence_start"], chapters[3]["slam_at"]),
        (chapters[4]["silence_start"], chapters[4]["slam_at"]),
        (finale_silence[0], finale_silence[1]),
    ]
    fade_s = int(0.022 * SR)
    for sa, sb in SILENCE_WINDOWS:
        i0, i1 = int(round(sa * SR)), int(round(sb * SR))
        if 0 < i0 < i1 < n_tot:
            bgm_buf[i0:i1] = 0.0
            sfx_buf[i0:i1] = 0.0
            if i0 >= fade_s:
                bgm_buf[i0 - fade_s : i0] *= np.linspace(1.0, 0.0, fade_s, dtype=np.float32)[:, None]
                sfx_buf[i0 - fade_s : i0] *= np.linspace(1.0, 0.0, fade_s, dtype=np.float32)[:, None]

    # Smooth theatrical sidechain ducking:
    # Under active voice -> 0.44x of leveled BGM (~ -14 dB below voice, lush & crystal-clear);
    # During chapter slams / musical breaths / finale piano tail -> blooms to 1.00x!
    duck_gain = (1.0 - 0.56 * voice_env_sm)[:, None]
    # Extra gentle bloom on the finale S22 piano tail after narrator finishes
    s22_end_idx = int(round(by_id["S22"]["end"] * SR))
    tail_boost = np.ones((n_tot, 1), dtype=np.float32)
    ramp = int(0.45 * SR)
    if s22_end_idx + ramp < n_tot:
        tail_boost[s22_end_idx : s22_end_idx + ramp, 0] = np.linspace(1.0, 1.35, ramp, dtype=np.float32)
        tail_boost[s22_end_idx + ramp :, 0] = 1.35

    mix = voice_buf + bgm_buf * duck_gain * tail_boost + sfx_buf * 0.78

    fi, fo = int(0.05 * SR), int(1.35 * SR)
    end_idx = int(round(total_dur * SR))
    mix = mix[:end_idx]
    mix[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    mix[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

    raw_wav = OUT_WAV.with_name("master_raw_48k.wav")
    write_wav(raw_wav, mix)
    subprocess.run([
        FFMPEG, "-y", "-i", str(raw_wav),
        "-af", "loudnorm=I=-14:TP=-1.2:LRA=9",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(OUT_WAV),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw_wav.unlink(missing_ok=True)
    print(f"🎉 Wizard v2 Studio 48kHz Master Audio ready ({total_dur:.2f}s, -14 LUFS): {OUT_WAV}")


if __name__ == "__main__":
    main()
