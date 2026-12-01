#!/usr/bin/env python3
"""
V5 Warm Afternoon Café Acoustic & Master Timeline Engine
《Vibe知识大赏｜为什么都在约 Coffee Chat？一场对话的底层逻辑》（16:9 原生 60fps）
1. 独创午后咖啡馆真实声景：温润 Rhodes 电钢 + 指弹尼龙吉他泛音 + 暖大提琴 + 极微弱午后咖啡馆空气底噪（-35dB，有呼吸感不干扰人声）+ 92 BPM 轻刷爵士鼓；
2. 强体感物理拟音 Foley：白瓷咖啡杯轻碰碟子（Ceramic Modal Clink）、奶泡蒸汽轻嘘（Steam Whoosh）、弱连接搭桥星鸣（Bridge Chime）、潜入咖啡液面暗知识滤波扫频、脑间同步双频失谐→锁频共振（Kuramoto Phase-Lock）、黄铜怀表滴答（30-45分钟法则）；
3. Stage 4 Deep Talk 前 0.42s 屏息静默 -> 脑间同步温暖大提琴绽放；自动人声侧链闪避 + -14 LUFS 平台直出母带。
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

BASE_DIR = Path(__file__).resolve().parent
AUDIO_DIR = BASE_DIR / "audio_fish"
FFMPEG = (
    os.environ.get("FFMPEG_BIN")
    or shutil.which("ffmpeg")
    or (str(Path.home() / ".local/bin/ffmpeg") if (Path.home() / ".local/bin/ffmpeg").exists() else None)
    or "ffmpeg"
)
SR = 48000

STAGES = [
    ("ST1", 1, "S01", "破除误解：Coffee Chat 到底是什么"),
    ("ST2", 2, "S03", "社会学底层：弱连接的力量"),
    ("ST3", 3, "S06", "信息纯度：显性知识与暗知识"),
    ("ST4", 4, "S09", "深度跃迁：三层水位与 Deep Talk 脑间同步"),
    ("ST5", 5, "S12", "终极价值：互相校准认知地图"),
    ("ST6", 6, "S15", "普通人三条反功利实操原则"),
    ("ST7", 7, "S18", "真实参照系与温暖收尾"),
]

GAP_AFTER = {
    "S01": 0.24,
    "S02": 0.46,  # ST1 -> ST2
    "S03": 0.22,
    "S04": 0.24,
    "S05": 0.48,  # ST2 -> ST3
    "S06": 0.22,
    "S07": 0.22,
    "S08": 0.62,  # 0.42s 呼吸留白 -> ST4 Deep Talk 绽放！
    "S09": 0.24,
    "S10": 0.24,
    "S11": 0.50,  # ST4 -> ST5
    "S12": 0.24,
    "S13": 0.24,
    "S14": 0.48,  # ST5 -> ST6
    "S15": 0.24,
    "S16": 0.28,
    "S17": 0.58,  # ST6 -> ST7 温暖日落收尾
    "S18": 2.40,  # 温暖余韵留白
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


def m2hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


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


def one_pole_lp(sig: np.ndarray, fc: float) -> np.ndarray:
    a = 1.0 - math.exp(-2.0 * math.pi * fc / SR)
    out = np.empty_like(sig)
    y = 0.0
    for i in range(len(sig)):
        y += a * (sig[i] - y)
        out[i] = y
    return out


# ── Instruments (Warm Rhodes + Acoustic Nylon Pluck + Upright Bass + Warm Cello + Brush) ──
def synth_rhodes(midi: float, dur: float, vel: float = 0.7) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f = m2hz(midi)
    # Warm bell-tine transient + silky sine body + subtle tremolo
    tine = 0.24 * np.sin(2 * math.pi * f * 3.0 * t) * np.exp(-t * 14.0)
    tine += 0.10 * np.sin(2 * math.pi * f * 7.0 * t) * np.exp(-t * 28.0)
    body = (
        1.00 * np.sin(2 * math.pi * f * t) * np.exp(-t * 1.15)
        + 0.26 * np.sin(2 * math.pi * f * 2.0 * t + 0.15) * np.exp(-t * 2.4)
        + 0.07 * np.sin(2 * math.pi * f * 4.0 * t) * np.exp(-t * 5.0)
    )
    trem = 1.0 + 0.055 * np.sin(2 * math.pi * 3.6 * t)
    env = np.minimum(1.0, t / 0.012) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.08))
    return ((body + tine) * trem * env * vel * 0.22).astype(np.float32)


def synth_nylon_pluck(midi: float, dur: float, vel: float = 0.6) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f = m2hz(midi)
    sig = (
        1.0 * np.sin(2 * math.pi * f * t) * np.exp(-t * 2.6)
        + 0.45 * np.sin(2 * math.pi * f * 2.0 * t + 0.2) * np.exp(-t * 4.2)
        + 0.18 * np.sin(2 * math.pi * f * 3.0 * t + 0.4) * np.exp(-t * 7.0)
        + 0.06 * np.sin(2 * math.pi * f * 4.0 * t) * np.exp(-t * 12.0)
    )
    env = np.minimum(1.0, t / 0.005) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.05))
    return (sig * env * vel * 0.20).astype(np.float32)


def synth_upright_bass(midi: float, dur: float, vel: float = 0.7) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f = m2hz(midi)
    sig = (
        1.0 * np.sin(2 * math.pi * f * t) * np.exp(-t * 1.9)
        + 0.32 * np.sin(2 * math.pi * f * 2.0 * t) * np.exp(-t * 4.5)
        + 0.08 * np.sin(2 * math.pi * f * 3.0 * t) * np.exp(-t * 9.0)
    )
    env = np.minimum(1.0, t / 0.014) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.06))
    return (sig * env * vel * 0.28).astype(np.float32)


def synth_warm_cello(midi: float, dur: float, vel: float = 0.55) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f = m2hz(midi)
    vib = 1.0 + 0.004 * np.sin(2 * math.pi * 4.8 * t) * np.minimum(1.0, t / 0.55)
    ph = 2 * math.pi * np.cumsum(f * vib) / SR
    sig = (
        1.0 * np.sin(ph)
        + 0.42 * np.sin(2 * ph + 0.2)
        + 0.20 * np.sin(3 * ph + 0.5)
        + 0.07 * np.sin(4 * ph)
    )
    env = np.minimum(1.0, t / 0.45) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.55))
    return (sig * env * vel * 0.14).astype(np.float32)


def synth_jazz_brush(rng, dur: float = 0.13, accent: float = 1.0) -> np.ndarray:
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    ns = rng.normal(0.0, 1.0, n).astype(np.float32)
    # High-passed silky brush sweep
    hp = ns - one_pole_lp(ns, 2600.0)
    bp = one_pole_lp(hp, 8200.0)
    env = np.minimum(1.0, t / 0.016) * np.exp(-t * 20.0)
    return (bp * env * 0.065 * accent).astype(np.float32)


def synth_rim_tap(rng, vel: float = 0.5) -> np.ndarray:
    n = int(SR * 0.065)
    t = np.arange(n, dtype=np.float32) / SR
    body = np.sin(2 * math.pi * 780.0 * t) * np.exp(-t * 68.0) + 0.5 * np.sin(2 * math.pi * 1540.0 * t) * np.exp(-t * 95.0)
    click = rng.normal(0, 1, n).astype(np.float32) * np.exp(-t * 180.0) * 0.3
    return ((body + click) * vel * 0.16).astype(np.float32)


# ── Café Foley SFX ──
def sfx_ceramic_clink(rng) -> np.ndarray:
    """Realistic white porcelain coffee cup gently touching its saucer."""
    dur = 0.48
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    # Double micro-tap (rim settles on saucer ~28ms later)
    sig = np.zeros(n, dtype=np.float32)
    for delay, amp in [(0.0, 1.0), (0.032, 0.42)]:
        idx = int(delay * SR)
        m = n - idx
        tt = np.arange(m, dtype=np.float32) / SR
        modes = (
            1.00 * np.sin(2 * math.pi * 2340.0 * tt) * np.exp(-tt * 22.0)
            + 0.72 * np.sin(2 * math.pi * 3710.0 * tt + 0.4) * np.exp(-tt * 28.0)
            + 0.45 * np.sin(2 * math.pi * 5480.0 * tt + 1.1) * np.exp(-tt * 42.0)
            + 0.25 * np.sin(2 * math.pi * 1290.0 * tt) * np.exp(-tt * 55.0)
        )
        tap = rng.normal(0, 1, m).astype(np.float32) * np.exp(-tt * 260.0) * 0.35
        sig[idx:] += (modes + tap) * amp
    return (sig * 0.14).astype(np.float32)


def sfx_steam_whoosh(rng, dur: float = 1.05) -> np.ndarray:
    """Warm espresso milk-steam & soft optical transition breeze."""
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    ns = rng.normal(0.0, 1.0, n).astype(np.float32)
    lp = one_pole_lp(ns, 1900.0) - one_pole_lp(ns, 320.0)
    env = np.sin(math.pi * t / dur) ** 1.7
    return (lp * env * 0.16).astype(np.float32)


def sfx_bridge_chime() -> np.ndarray:
    """Delicate golden weak-tie bridge connection harmonic."""
    dur = 1.4
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    sig = np.zeros(n, dtype=np.float32)
    for delay, midi, amp in [(0.0, 77, 0.5), (0.11, 81, 0.6), (0.23, 84, 0.75)]:
        idx = int(delay * SR)
        tt = np.arange(n - idx, dtype=np.float32) / SR
        f = m2hz(midi)
        tone = (np.sin(2 * math.pi * f * tt) + 0.25 * np.sin(2 * math.pi * 2 * f * tt)) * np.exp(-tt * 3.2)
        env = np.minimum(1.0, tt / 0.008)
        sig[idx:] += tone * env * amp
    return (sig * 0.11).astype(np.float32)


def sfx_phase_lock() -> np.ndarray:
    """Two slightly detuned neural oscillators converging into pure 3:2 golden phase-lock!"""
    dur = 2.6
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    u = np.clip(t / 1.6, 0.0, 1.0)
    smooth = u * u * (3 - 2 * u)
    f1 = 261.63 * (1.0 - 0.06 * (1.0 - smooth))  # drifts into C4
    f2 = 392.00 * (1.0 + 0.07 * (1.0 - smooth))  # drifts into G4 (pure 3:2 fifth!)
    ph1 = 2 * math.pi * np.cumsum(f1) / SR
    ph2 = 2 * math.pi * np.cumsum(f2) / SR
    shimmer = np.sin(2 * math.pi * 523.25 * t) * np.clip((t - 1.2) / 0.6, 0.0, 1.0) * 0.35
    sig = 0.55 * np.sin(ph1) + 0.50 * np.sin(ph2) + shimmer
    env = np.minimum(1.0, t / 0.35) * np.minimum(1.0, np.maximum(0.0, (dur - t) / 0.85))
    return (sig * env * 0.14).astype(np.float32)


def sfx_pocket_watch(rng) -> np.ndarray:
    """Warm crisp brass pocket-watch tick-tock x 4."""
    dur = 1.6
    n = int(SR * dur)
    sig = np.zeros(n, dtype=np.float32)
    for k in range(4):
        idx = int(k * 0.38 * SR)
        m = min(int(0.04 * SR), n - idx)
        tt = np.arange(m, dtype=np.float32) / SR
        fc = 4200.0 if k % 2 == 0 else 3550.0
        tick = (np.sin(2 * math.pi * fc * tt) * np.exp(-tt * 140.0)
                + rng.normal(0, 0.3, m).astype(np.float32) * np.exp(-tt * 220.0))
        sig[idx:idx + m] += tick * (0.14 if k % 2 == 0 else 0.11)
    return sig


def build_cafe_room_tone(rng, n_samples: int) -> np.ndarray:
    """Ultra-subtle warm afternoon café ambient air (feels alive, zero speech interference)."""
    wL = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
    wR = rng.normal(0.0, 1.0, n_samples).astype(np.float32)
    # Warm low-mid room murmur (140Hz - 580Hz)
    mL = one_pole_lp(wL, 520.0) - one_pole_lp(wL, 120.0)
    mR = one_pole_lp(wR, 520.0) - one_pole_lp(wR, 120.0)
    t = np.arange(n_samples, dtype=np.float32) / SR
    breathe = 0.82 + 0.18 * np.sin(2 * math.pi * 0.09 * t)
    st = np.stack([mL * breathe, mR * breathe], axis=1)
    return (st * 0.022).astype(np.float32)


def add_warm_reverb(buf: np.ndarray) -> np.ndarray:
    """Intimate warm wooden-café stereo impulse reflections."""
    out = buf.copy()
    taps = [
        (0.029, 0.18, 0.12),
        (0.053, 0.11, 0.16),
        (0.091, 0.12, 0.09),
        (0.143, 0.07, 0.09),
        (0.211, 0.05, 0.05),
    ]
    for d_s, gL, gR in taps:
        d = int(d_s * SR)
        if d < len(buf):
            out[d:, 0] += buf[:-d, 1] * gL
            out[d:, 1] += buf[:-d, 0] * gR
    return out


def main():
    durations = json.loads((AUDIO_DIR / "durations.json").read_text(encoding="utf-8"))

    # 1. Build Timeline & Subtitles
    t_cur = 0.55  # Warm ceramic clink & café sunbeam breath before first voice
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
        t_cur = ed + GAP_AFTER.get(lid, 0.25)

    total_dur = round(t_cur, 3)

    # Compute exact stage spans
    by_id = {x["id"]: x for x in lines_meta}
    stages_meta = []
    for idx, (code, snum, first_id, title) in enumerate(STAGES):
        st_start = 0.0 if idx == 0 else round(by_id[first_id]["start"] - 0.16, 3)
        if idx + 1 < len(STAGES):
            next_first = STAGES[idx + 1][2]
            st_end = round(by_id[next_first]["start"] - 0.16, 3)
        else:
            st_end = total_dur
        stages_meta.append({
            "code": code,
            "stage": snum,
            "title": title,
            "start": st_start,
            "end": st_end,
        })

    meta = {
        "title": "Vibe知识大赏｜为什么都在约 Coffee Chat？一场对话的底层逻辑",
        "fps": 60,
        "width": 1920,
        "height": 1080,
        "total_duration": total_dur,
        "stages": stages_meta,
        "lines": lines_meta,
    }
    (BASE_DIR / "timeline_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "timeline.js").write_text(f"window.TIMELINE = {json.dumps(meta, ensure_ascii=False, indent=2)};\n", encoding="utf-8")
    (BASE_DIR / "subtitles.json").write_text(json.dumps(subtitles, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✓ Timeline compiled: {total_dur:.2f}s | {len(stages_meta)} stages | {len(subtitles)} subtitles")

    # 2. Mix Voice Track
    n_tot = int(math.ceil(total_dur * SR)) + SR
    voice_buf = np.zeros((n_tot, 2), dtype=np.float32)
    voice_env = np.zeros(n_tot, dtype=np.float32)

    for ln in lines_meta:
        w = read_wav(AUDIO_DIR / ln["wav"])
        s0 = int(round(ln["start"] * SR))
        s1 = min(n_tot, s0 + len(w))
        voice_buf[s0:s1] += w[: s1 - s0] * 1.05
        # Soft ducking envelope
        pad_pre = int(0.08 * SR)
        pad_post = int(0.18 * SR)
        e0 = max(0, s0 - pad_pre)
        e1 = min(n_tot, s1 + pad_post)
        voice_env[e0:e1] = 1.0

    # Smooth ducking envelope (120ms)
    voice_env_sm = one_pole_lp(voice_env, 4.5)

    # 3. Synthesize Warm Café Acoustic Score (Fmaj9 -> Dm9 -> Bbmaj9 -> C13sus4 @ 92 BPM)
    rng = np.random.default_rng(20261128)
    bgm_buf = np.zeros((n_tot, 2), dtype=np.float32)
    sfx_buf = np.zeros((n_tot, 2), dtype=np.float32)

    beat = 60.0 / 92.0  # 0.652s per beat
    bar = beat * 4.0

    # Warm jazz-folk chords: (bass_midi, rhodes_voicing, arp_notes, cello_midi)
    PROGRESSION = [
        (41, [53, 57, 60, 64, 67], [64, 67, 69, 72], 53),  # Fmaj9
        (38, [50, 53, 57, 60, 64], [60, 64, 67, 69], 57),  # Dm9
        (46, [53, 58, 62, 65, 69], [62, 65, 69, 72], 58),  # Bbmaj9
        (48, [55, 58, 62, 64, 67], [60, 64, 67, 70], 60),  # C13sus4
    ]

    st_starts = {s["stage"]: s["start"] for s in stages_meta}
    st4_t = st_starts[4]
    st4_silence_start = st4_t - 0.44
    st4_silence_end = st4_t - 0.02

    bar_idx = 0
    t_bar = 0.30
    while t_bar < total_dur - 1.2:
        bass_m, voicing, arp, cello_m = PROGRESSION[bar_idx % len(PROGRESSION)]
        # Determine active stage
        cur_stage = 1
        for sm in stages_meta:
            if t_bar >= sm["start"]:
                cur_stage = sm["stage"]

        # Skip beats falling inside the dramatic breath silence before Stage 4 Deep Talk!
        in_pause = (st4_silence_start - 0.15 <= t_bar <= st4_silence_end)

        if not in_pause:
            # Rhodes warm chord pad on beat 1 (slightly strummed like human fingers)
            rh_vel = 0.58 if cur_stage in (1, 7) else (0.66 if cur_stage in (4, 5) else 0.50)
            for k, m in enumerate(voicing):
                pan = -0.35 + 0.18 * k
                add_st(bgm_buf, synth_rhodes(m, bar * 0.96, vel=rh_vel), t_bar + k * 0.026, gain=0.72, pan=pan)

            # Warm upright bass (beat 1 & beat 3.5 gentle anticipation)
            add_st(bgm_buf, synth_upright_bass(bass_m, beat * 2.4, vel=0.65), t_bar, gain=0.82, pan=-0.06)
            if cur_stage in (2, 3, 5, 6):
                add_st(bgm_buf, synth_upright_bass(bass_m + 7, beat * 1.4, vel=0.45), t_bar + beat * 2.5, gain=0.65, pan=-0.06)

            # Gentle acoustic nylon guitar arpeggio (keeps movement alive & organic)
            arp_vel = 0.48 if cur_stage in (2, 3, 6) else 0.36
            for step in range(4):
                bt = t_bar + step * beat + (0.04 if step % 2 == 1 else 0.0)
                if not (st4_silence_start <= bt <= st4_silence_end):
                    note = arp[(step + bar_idx) % len(arp)]
                    add_st(bgm_buf, synth_nylon_pluck(note, beat * 1.5, vel=arp_vel), bt, gain=0.62, pan=0.28 if step % 2 == 0 else -0.24)

            # Warm Cello counter-melody during Deep Talk (ST4, ST5) & Sunset Finale (ST7)
            if cur_stage in (4, 5, 7):
                add_st(bgm_buf, synth_warm_cello(cello_m + 12, bar * 1.05, vel=0.65 if cur_stage == 4 else 0.52),
                       t_bar + 0.08, gain=0.88, pan=-0.22)

            # Subtle Jazz Brush Percussion (ST2, ST3, ST6)
            if cur_stage in (2, 3, 6):
                for b in range(4):
                    bt = t_bar + b * beat
                    if not (st4_silence_start <= bt <= st4_silence_end):
                        acc = 1.05 if b in (1, 3) else 0.55
                        add_st(bgm_buf, synth_jazz_brush(rng, 0.14, acc), bt, gain=0.72, pan=0.18)
                        if cur_stage == 6 and b == 2:
                            add_st(bgm_buf, synth_rim_tap(rng, 0.42), bt, gain=0.65, pan=-0.15)

        t_bar += bar
        bar_idx += 1

    # Final lingering sunset chord (Fmaj9 warm hold)
    t_end_chord = by_id["S18"]["end"] - 0.6
    for k, m in enumerate([53, 57, 60, 64, 67, 72]):
        add_st(bgm_buf, synth_rhodes(m, 3.2, vel=0.62), t_end_chord + k * 0.055, gain=0.78, pan=-0.35 + 0.14 * k)
    add_st(bgm_buf, synth_warm_cello(65, 3.0, vel=0.55), t_end_chord + 0.1, gain=0.82, pan=0.0)

    # Hard breath dip right before Stage 4 Deep Talk (0.42s clean silence!)
    s_i0 = int(st4_silence_start * SR)
    s_i1 = int(st4_silence_end * SR)
    fade = int(0.04 * SR)
    if 0 < s_i0 < s_i1 < n_tot:
        bgm_buf[s_i0:s_i1] *= 0.04
        bgm_buf[max(0, s_i0 - fade):s_i0] *= np.linspace(1.0, 0.04, min(fade, s_i0))[:, None]
        bgm_buf[s_i1:min(n_tot, s_i1 + fade)] *= np.linspace(0.04, 1.0, min(fade, n_tot - s_i1))[:, None]

    # Add subtle real café ambient bed + warm wooden room reverb
    room_bed = build_cafe_room_tone(rng, n_tot)
    bgm_buf = add_warm_reverb(bgm_buf) + room_bed

    # 4. Place Café & Scientific Foley SFX precisely on timeline cues
    # ST1 Opening: Porcelain coffee cup gently set down on walnut table
    add_st(sfx_buf, sfx_ceramic_clink(rng), 0.14, gain=1.05, pan=-0.12)
    add_st(sfx_buf, sfx_steam_whoosh(rng, 1.1), 0.35, gain=0.65, pan=0.10)

    # ST2 Weak Tie Bridge connects
    add_st(sfx_buf, sfx_steam_whoosh(rng, 0.85), st_starts[2] - 0.15, gain=0.55, pan=0.0)
    add_st(sfx_buf, sfx_bridge_chime(), by_id["S05"]["start"] + 1.8, gain=1.05, pan=0.12)

    # ST3 Diving beneath coffee surface into Tacit Knowledge
    add_st(sfx_buf, sfx_steam_whoosh(rng, 1.0), st_starts[3] - 0.10, gain=0.72, pan=-0.08)
    add_st(sfx_buf, sfx_ceramic_clink(rng), by_id["S08"]["start"] + 1.2, gain=0.68, pan=0.18)

    # ST4 Deep Talk & Brain Synchrony Phase-Lock!
    add_st(sfx_buf, sfx_phase_lock(), by_id["S11"]["start"] + 4.2, gain=1.05, pan=0.0)

    # ST5 Cognitive Terrain Map Illumination
    add_st(sfx_buf, sfx_bridge_chime(), st_starts[5] + 0.1, gain=0.85, pan=-0.15)
    add_st(sfx_buf, sfx_bridge_chime(), by_id["S14"]["start"] + 1.6, gain=0.85, pan=0.15)

    # ST6 Three Practical Rules on Walnut Coasters + Pocket Watch Tick
    add_st(sfx_buf, sfx_ceramic_clink(rng), st_starts[6] - 0.05, gain=0.85, pan=-0.15)
    add_st(sfx_buf, sfx_pocket_watch(rng), by_id["S17"]["start"] + 0.5, gain=0.95, pan=0.14)

    # ST7 Warm Sunset Steam Finale
    add_st(sfx_buf, sfx_steam_whoosh(rng, 1.3), st_starts[7] - 0.2, gain=0.60, pan=0.0)
    add_st(sfx_buf, sfx_ceramic_clink(rng), by_id["S18"]["end"] - 0.9, gain=0.72, pan=0.08)

    sfx_buf = add_warm_reverb(sfx_buf)

    # 5. Sidechain Ducking + Master Export
    duck_gain = (1.0 - 0.58 * voice_env_sm)[:, None]
    mix = voice_buf + bgm_buf * 0.42 * duck_gain + sfx_buf * 0.85

    # Soft global fade-in (0.12s) and fade-out (1.2s)
    fi = int(0.12 * SR)
    fo = int(1.20 * SR)
    end_idx = int(round(total_dur * SR))
    mix = mix[:end_idx]
    mix[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    mix[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]

    raw_wav = AUDIO_DIR / "master_raw_48k.wav"
    master_wav = AUDIO_DIR / "master_audio_48k.wav"
    write_wav(raw_wav, mix)

    # EBU R128 -14 LUFS Loudness Mastering
    subprocess.run([
        FFMPEG, "-y", "-i", str(raw_wav),
        "-af", "loudnorm=I=-14:TP=-1.2:LRA=8",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(master_wav)
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw_wav.unlink(missing_ok=True)
    print(f"🎉 Master 48kHz Café Acoustic Audio ready ({total_dur:.2f}s, -14 LUFS): {master_wav}")


if __name__ == "__main__":
    main()
