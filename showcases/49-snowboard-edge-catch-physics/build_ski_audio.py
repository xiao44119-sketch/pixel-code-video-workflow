#!/usr/bin/env python3
"""
V5 Alpine Physics Audio & Master Timeline Engine
《Vibe知识大赏｜为什么你滑雪换刃总卡刃？》（16:9 原生 60fps）
彻底告别千篇一律的“开智小曲”：
1. 独创雪山清晨声景：清澈晶莹的北欧极简冷调钢琴（Winter Piano / Celesta 泛音）+ 温润大提琴 + 轻快雪山刷鼓（118 BPM）+ 立体声雪谷混响；
2. 强体感物理拟音 Foley：钢刃切雪颗粒沙沙声（Snow Carve）、卡刃铁锹铲雪爆裂 + 重心砸雪闷响（Edge Catch Crunch）、高山冷风转场气浪、量角器立刃刻度声、结尾三条铁律冰晶锁定声；
3. 0.42s 换刃前屏息静默 -> 丝滑 S 弯日出和弦绽放；自动侧链人声闪避 + -14 LUFS 平台直出母带。
"""
import json
import math
import re
import subprocess
import wave
from pathlib import Path
import numpy as np

BASE_DIR = Path("/Users/mlx/Desktop/IP/code-video-works/49-snowboard-edge-catch-physics")
AUDIO_DIR = BASE_DIR / "audio_fish"
FFMPEG = "/Users/mlx/Desktop/IP/finn-video-v2/.tools/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1"
SR = 48000

STAGES = [
    ("ST1", 1, "S01", "0-3s反常识钩子与卡刃实演"),
    ("ST2", 2, "S03", "建立坐标系：山上刃与山下刃"),
    ("ST3", 3, "S05", "卡刃物理：反向阻力与翻转力矩"),
    ("ST4", 4, "S08", "侧切半径与走刃刻滑公式"),
    ("ST5", 5, "S11", "滚落线与侧滑角归零"),
    ("ST6", 6, "S14", "恐惧后仰陷阱与六成压前脚"),
    ("ST7", 7, "S16", "丝滑S弯与上雪道三条铁律"),
]

GAP_AFTER = {
    "S01": 0.24,
    "S02": 0.42,  # Stage 1 -> Stage 2
    "S03": 0.22,
    "S04": 0.46,  # Stage 2 -> Stage 3
    "S05": 0.22,
    "S06": 0.20,
    "S07": 0.50,  # Stage 3 -> Stage 4
    "S08": 0.22,
    "S09": 0.24,
    "S10": 0.48,  # Stage 4 -> Stage 5
    "S11": 0.22,
    "S12": 0.22,
    "S13": 0.46,  # Stage 5 -> Stage 6
    "S14": 0.24,
    "S15": 0.72,  # 0.42s 屏息静默 -> Stage 7 日出丝滑 S 弯 + 三条铁律！
    "S16": 0.28,
    "S17": 0.34,
    "S18": 2.20,  # 收藏卡留白 + 温暖和弦余韵
}


def get_dur(p: Path) -> float:
    res = subprocess.run([FFMPEG, "-i", str(p), "-f", "null", "-"], stderr=subprocess.PIPE, text=True)
    d = 0.0
    for line in res.stderr.splitlines():
        m = re.search(r"time=(\d+):(\d+):(\d+\.\d+)", line)
        if m:
            h, mi, s = m.groups()
            d = int(h) * 3600 + int(mi) * 60 + float(s)
    return round(d, 3)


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
    if st >= len(buf) or st + len(sig) <= 0:
        return
    s0, d0 = max(0, -st), max(0, st)
    n = min(len(sig) - s0, len(buf) - d0)
    if n <= 0:
        return
    gl = gain * math.sqrt(0.5 * (1.0 - pan))
    gr = gain * math.sqrt(0.5 * (1.0 + pan))
    seg = sig[s0:s0 + n]
    buf[d0:d0 + n, 0] += seg * gl
    buf[d0:d0 + n, 1] += seg * gr


def add_alpine_reverb(stereo: np.ndarray, wet: float = 0.30) -> np.ndarray:
    """清澈宽阔的雪山大厅早期反射与尾音"""
    out = stereo.copy()
    taps_l = [(0.021, 0.34), (0.043, 0.26), (0.071, 0.20), (0.113, 0.14), (0.179, 0.09), (0.263, 0.055)]
    taps_r = [(0.027, 0.33), (0.049, 0.25), (0.083, 0.19), (0.131, 0.13), (0.197, 0.085), (0.291, 0.05)]
    rev = np.zeros_like(stereo)
    for d_s, g in taps_l:
        k = int(d_s * SR)
        if k < len(stereo):
            rev[k:, 0] += stereo[:-k, 0] * g + stereo[:-k, 1] * (g * 0.26)
    for d_s, g in taps_r:
        k = int(d_s * SR)
        if k < len(stereo):
            rev[k:, 1] += stereo[:-k, 1] * g + stereo[:-k, 0] * (g * 0.26)
    ker = np.ones(7, dtype=np.float32) / 7.0
    rev[:, 0] = np.convolve(rev[:, 0], ker, mode="same")
    rev[:, 1] = np.convolve(rev[:, 1], ker, mode="same")
    return out + rev * wet


def synth_winter_piano(freq: float, dur: float, bright: float = 1.0) -> np.ndarray:
    """晶莹清冷的北欧冬日钢琴（带细腻钟琴泛音）"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(1.0, t / 0.011)
    e1 = atk * np.exp(-t * 1.35)
    e2 = atk * np.exp(-t * 3.10)
    e3 = atk * np.exp(-t * 8.50)
    w = 2.0 * np.pi * freq * t
    sig = (0.56 * np.sin(w) * e1 + 0.22 * np.sin(w * 1.0011) * e1
           + 0.16 * bright * np.sin(2.0 * w) * e2 + 0.08 * bright * np.sin(4.0 * w) * e3)
    return (sig * np.clip((dur - t) / 0.07, 0.0, 1.0)).astype(np.float32)


def synth_cello(freq: float, dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.clip(t / min(0.45, dur * 0.3), 0.0, 1.0) ** 1.3
    rel = np.clip((dur - t) / min(0.55, dur * 0.3), 0.0, 1.0)
    vib = 1.0 + 0.0035 * np.sin(2.0 * np.pi * 4.6 * t) * np.clip(t / 0.8, 0.0, 1.0)
    ph = 2.0 * np.pi * freq * np.cumsum(vib) / SR
    return ((0.54 * np.sin(ph) + 0.26 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)) * atk * rel).astype(np.float32)


def synth_snow_carve(rng: np.random.Generator, dur: float = 0.85) -> np.ndarray:
    """高拟真单板钢刃切雪“沙沙”颗粒磨雪声（强体感冰雪钩子！）"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    # 颗粒感高频雪晶摩擦带通
    bp = np.convolve(nz, np.ones(4, dtype=np.float32) / 4.0, mode="same") - np.convolve(nz, np.ones(19, dtype=np.float32) / 19.0, mode="same")
    # 模拟立刃加压时的雪面共振包络
    env = np.sin(np.pi * (t / dur)) ** 1.5
    grit = 0.85 + 0.25 * np.sin(2.0 * np.pi * 24.0 * t)
    edge_ring = np.sin(2.0 * np.pi * (1650.0 + 480.0 * (t / dur)) * t) * env * 0.06
    return (bp * env * grit * 0.62 + edge_ring).astype(np.float32)


def synth_edge_catch(rng: np.random.Generator) -> np.ndarray:
    """卡刃瞬间：钢刃狠插雪堆的尖锐爆裂 + 身体拍地低频重锤！"""
    dur = 0.68
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    crunch = (np.convolve(nz, np.ones(5, dtype=np.float32) / 5.0, mode="same")
              - np.convolve(nz, np.ones(26, dtype=np.float32) / 26.0, mode="same")) * np.exp(-t * 14.0) * 0.68
    # 钢刃卡死金属“咔” + 拍地低频闷响 (85Hz -> 32Hz)
    bite = np.sin(2.0 * np.pi * 2280.0 * t) * np.exp(-t * 52.0) * 0.30
    thud = np.sin(2.0 * np.pi * (32.0 * t + (58.0 / 16.0) * (1.0 - np.exp(-16.0 * t)))) * np.minimum(1.0, t / 0.005) * np.exp(-t * 8.5) * 0.85
    return np.tanh((crunch + bite + thud) * 1.15).astype(np.float32)


def synth_alpine_wind(rng: np.random.Generator, dur: float = 0.48, hi: float = 1.0) -> np.ndarray:
    """雪道迎面高速滑行气浪转场"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    bp = np.convolve(nz, np.ones(11, dtype=np.float32) / 11.0, mode="same") - np.convolve(nz, np.ones(44, dtype=np.float32) / 44.0, mode="same")
    env = np.sin(np.pi * t / dur) ** 2.2
    sub = np.sin(2.0 * np.pi * (95.0 * hi - 50.0 * (t / dur)) * t) * env * 0.35
    return (bp * env * 0.48 + sub).astype(np.float32)


def synth_tick(freq: float = 1650.0) -> np.ndarray:
    n = int(0.055 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    return (0.42 * np.sin(2.0 * np.pi * freq * t) * np.exp(-t * 95.0)
            + 0.25 * np.sin(2.0 * np.pi * (freq * 1.5) * t) * np.exp(-t * 130.0)).astype(np.float32)


def synth_soft_kick() -> np.ndarray:
    n = int(0.20 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    ph = 2.0 * np.pi * (48.0 * t + (58.0 / 28.0) * (1.0 - np.exp(-28.0 * t)))
    return (np.sin(ph) * np.minimum(1.0, t / 0.004) * np.exp(-t * 15.0) * 0.60).astype(np.float32)


def synth_brush(rng: np.random.Generator, acc: float = 1.0) -> np.ndarray:
    n = int(0.05 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    hp = np.diff(np.diff(nz, prepend=0.0), prepend=0.0)
    return (hp * np.minimum(1.0, t / 0.003) * np.exp(-t * 72.0) * 0.20 * acc).astype(np.float32)


def duck_music(music: np.ndarray, voice: np.ndarray) -> np.ndarray:
    n = min(len(music), len(voice))
    v = np.abs(voice[:n, 0]) + np.abs(voice[:n, 1])
    hop = SR // 100
    nb = n // hop
    blk = v[:nb * hop].reshape(nb, hop).mean(axis=1)
    env = np.zeros(nb, dtype=np.float32)
    cur = 0.0
    for i, x in enumerate(blk):
        c = 0.35 if x > cur else 0.05
        cur += c * (float(x) - cur)
        env[i] = cur
    act = np.clip((env - 0.012) / 0.045, 0.0, 1.0)
    g = np.repeat(1.0 - 0.48 * act, hop)
    if len(g) < n:
        g = np.pad(g, (0, n - len(g)), mode="edge")
    out = music.copy()
    out[:n] *= g[:, None]
    return out


def build_score_and_foley(total: float, cues: dict, stages: list) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(20261127)
    n_tot = int(math.ceil(total * SR))
    music = np.zeros((n_tot, 2), dtype=np.float32)
    foley = np.zeros((n_tot, 2), dtype=np.float32)

    bpm = 118.0
    beat = 60.0 / bpm
    bar_sec = beat * 4.0

    # 清澈雪山大调 / 关系小调交替（G major / E minor 极富冬日空气感！）
    prog_crisp = [
        (40, [52, 59, 64, 67], [64, 67, 71, 74]),  # Em7
        (36, [48, 55, 60, 64], [60, 64, 67, 71]),  # Cmaj7
        (43, [55, 59, 62, 66], [62, 66, 67, 71]),  # Gmaj7
        (38, [50, 57, 62, 66], [62, 66, 69, 74]),  # Dadd9
    ]
    prog_flow = [
        (36, [52, 55, 60, 64], [64, 67, 71, 76]),  # Cmaj7 明亮流畅
        (38, [50, 57, 62, 66], [66, 69, 74, 78]),  # D
        (40, [52, 59, 62, 67], [67, 71, 74, 79]),  # Em9
        (43, [55, 59, 62, 66], [67, 71, 74, 78]),  # Gmaj7
    ]

    kick = synth_soft_kick()
    st4_t = stages[3]["start"]
    sil0, sil1 = cues["silence_t0"], cues["silence_t1"]
    end_chord_t = cues["end_chord_t"]

    n_bars = int(math.ceil((total - 1.2) / bar_sec))
    for bar in range(n_bars):
        bt = bar * bar_sec
        if sil0 - 0.06 <= bt <= sil1 - 0.04:
            continue
        bright = bt >= st4_t
        bass_m, ch_ms, arp_ms = (prog_flow if bright else prog_crisp)[bar % 4]

        # 1. 温暖大提琴基底
        add_st(music, synth_cello(m2hz(bass_m), bar_sec * 1.04), bt, gain=0.17, pan=-0.12)
        add_st(music, synth_cello(m2hz(ch_ms[1]), bar_sec * 1.04), bt + 0.04, gain=0.09, pan=0.18)

        # 2. 晶莹冬日钢琴分解八分律动
        pat = [0, 2, 1, 3, 2, 3, 1, 2]
        for step, ni in enumerate(pat):
            ts = bt + step * (beat * 0.5)
            if sil0 <= ts < sil1 or ts >= end_chord_t:
                continue
            pan = -0.30 if step % 2 == 0 else 0.30
            add_st(music, synth_winter_piano(m2hz(arp_ms[ni]), 0.95, 1.15 if bright else 0.95),
                   ts, gain=0.14 if step % 2 == 0 else 0.10, pan=pan)

        # 3. 轻盈雪道律动鼓刷
        for bi in (0, 2):
            ts = bt + bi * beat
            if not (sil0 <= ts < sil1) and ts < end_chord_t:
                add_st(music, kick, ts, gain=0.22)
        for si in range(8):
            ts = bt + si * (beat * 0.5)
            if si % 2 == 1 and not (sil0 <= ts < sil1) and ts < end_chord_t:
                add_st(music, synth_brush(rng, 0.78), ts, gain=0.12, pan=0.24)

    # 静默区精准归零（丝滑 S 弯日出前的屏息瞬间！）
    s0_i, s1_i = int(sil0 * SR), int(sil1 * SR)
    fn = int(0.05 * SR)
    if s0_i > fn:
        music[s0_i - fn:s0_i] *= np.linspace(1.0, 0.0, fn, dtype=np.float32)[:, None]
    music[s0_i:s1_i] = 0.0

    # Stage 7 日出 S 弯璀璨 Gmaj9 钢琴绽放 + 终局温润余韵和弦
    for k, m in enumerate([55, 62, 66, 69, 71, 74]):
        add_st(music, synth_winter_piano(m2hz(m), 2.8, 1.2), sil1 + 0.02 + k * 0.045, gain=0.16, pan=(k - 2.5) * 0.18)
    for k, m in enumerate([55, 59, 62, 66, 69, 74]):
        add_st(music, synth_winter_piano(m2hz(m), 3.2, 0.95), end_chord_t + k * 0.05, gain=0.16, pan=(k - 2.5) * 0.18)

    music = add_alpine_reverb(music, wet=0.30)

    # ── 冰雪物理拟音 Foley（0ms 精准同步模拟动画！） ───────────────────────────
    # 1. 开场 0.08s 钢刃切雪声 + 1.25s 第一次卡刃翻飞撞击！
    add_st(foley, synth_snow_carve(rng, 1.05), 0.06, gain=0.72)
    add_st(foley, synth_edge_catch(rng), cues["hook_catch_t"], gain=0.86)

    # 2. 跨 Stage 雪山气浪转场
    for k, st in enumerate(stages[1:], start=1):
        if st["id"] == "ST7":
            continue
        add_st(foley, synth_alpine_wind(rng, 0.46, 1.15 if k % 2 else 0.9), max(0.0, st["start"] - 0.20), gain=0.68)

    # 3. Stage 3 慢动作卡刃物理推演：钢刃插雪 + 翻转力矩重击
    add_st(foley, synth_snow_carve(rng, 0.95), cues["catch_bite_t"] - 0.85, gain=0.52)
    add_st(foley, synth_edge_catch(rng), cues["catch_bite_t"], gain=0.88)

    # 4. Stage 4 侧切半径立刃角度刻度声（0° -> 30° -> 60°）+ 丝滑走刃切雪
    for k, ta in enumerate(cues["angle_ticks"]):
        add_st(foley, synth_tick(1400.0 + k * 280.0), ta, gain=0.58, pan=-0.25 + k * 0.25)
    add_st(foley, synth_snow_carve(rng, 1.30), cues["angle_ticks"][-1] + 0.15, gain=0.66)

    # 5. Stage 5 滚落线对齐：危险搓雪声 -> 刀片丝滑滑过
    add_st(foley, synth_snow_carve(rng, 0.80), cues["fall_align_t"] + 0.15, gain=0.62)

    # 6. Stage 7 静默后丝滑走刃 S 弯 + 3 条上雪道铁律冰晶锁定声！
    add_st(foley, synth_snow_carve(rng, 1.25), sil1 + 0.05, gain=0.64)
    for k, tr in enumerate(cues["rule_ticks"]):
        add_st(foley, synth_tick(1580.0 + k * 240.0), tr, gain=0.56, pan=-0.28 + k * 0.28)
        add_st(foley, synth_winter_piano(m2hz([74, 78, 83][k]), 1.2, 1.3), tr + 0.02, gain=0.22, pan=-0.28 + k * 0.28)

    foley = add_alpine_reverb(foley, wet=0.16)

    tail = int(1.2 * SR)
    ramp = np.linspace(1.0, 0.0, tail, dtype=np.float32)[:, None]
    music[-tail:] *= ramp
    foley[-tail:] *= ramp
    return music, foley


def main():
    raw = json.loads((AUDIO_DIR / "durations.json").read_text(encoding="utf-8"))
    lines, subtitles, inputs, filters, labels = [], [], [], [], []
    cursor = 0.28

    for idx, item in enumerate(raw):
        lid = item["id"]
        trim = AUDIO_DIR / f"{lid}_trim.wav"
        subprocess.run([
            FFMPEG, "-y", "-i", str(AUDIO_DIR / f"{lid}.mp3"),
            "-af", "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB:"
                   "stop_periods=-1:stop_duration=0.14:stop_threshold=-45dB",
            "-ar", str(SR), "-ac", "2", str(trim)
        ], check=True, stderr=subprocess.DEVNULL)
        dur = get_dur(trim)
        st, ed = round(cursor, 3), round(cursor + dur, 3)

        subs = item["subs"]
        ws = [vis_len(s["text"]) for s in subs]
        tw, acc = sum(ws), 0
        srecs = []
        for k, s in enumerate(subs):
            s0 = st + dur * acc / tw
            acc += ws[k]
            s1 = st + dur * acc / tw
            rec = {"id": f"{lid}_{k+1}", "line_id": lid, "stage": item["stage"],
                   "start": round(s0, 3), "end": round(s1, 3), "text": s["text"], "hl": s["hl"]}
            subtitles.append(rec)
            srecs.append(rec)

        lines.append({"id": lid, "stage": item["stage"], "start": st, "end": ed,
                      "duration": dur, "text": item["tts"], "subs": srecs})
        delay = int(round(st * 1000))
        inputs += ["-i", str(trim)]
        filters.append(f"[{idx}:a]adelay={delay}|{delay}[v{idx}]")
        labels.append(f"[v{idx}]")
        cursor = ed + GAP_AFTER.get(lid, 0.28)

    total = round(cursor, 2)
    L = {l["id"]: l for l in lines}

    stages = []
    for k, (sid, st_no, first_line, name) in enumerate(STAGES):
        start = 0.0 if k == 0 else round(L[first_line]["start"] - 0.20, 3)
        stages.append({"id": sid, "stage": st_no, "first_line": first_line, "name": name, "start": start})
    for k in range(len(stages)):
        stages[k]["end"] = stages[k + 1]["start"] if k + 1 < len(stages) else total

    # 精确物理模拟事件时间点
    s10 = L["S10"]
    a0, a1 = s10["start"], s10["end"]
    angle_ticks = [round(a0 + (a1 - a0) * f, 3) for f in (0.12, 0.45, 0.72)]

    s17 = L["S17"]
    rule_ticks = [round(s["start"], 3) for s in s17["subs"]]

    cues = {
        "total_duration": total,
        "hook_catch_t": round(L["S01"]["start"] + 1.15, 3),
        "uphill_t": round(L["S04"]["subs"][0]["start"], 3),
        "downhill_t": round(L["S04"]["subs"][1]["start"], 3),
        "catch_bite_t": round(L["S06"]["subs"][1]["start"] + 0.15, 3),
        "torque_flip_t": round(L["S07"]["subs"][1]["start"], 3),
        "angle_ticks": angle_ticks,
        "fall_align_t": round(L["S12"]["subs"][0]["start"] + 1.2, 3),
        "zero_drift_t": round(L["S13"]["start"], 3),
        "front_press_t": round(L["S15"]["start"], 3),
        "silence_t0": round(L["S15"]["end"] + 0.10, 3),
        "silence_t1": round(stages[6]["start"], 3),
        "rule_ticks": rule_ticks,
        "end_chord_t": round(L["S18"]["end"] - 0.20, 3),
    }

    meta = {"total_duration": total, "cues": cues, "stages": stages, "lines": lines, "subtitles": subtitles}
    (BASE_DIR / "subtitles.json").write_text(json.dumps(subtitles, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "timeline_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE_DIR / "timeline.js").write_text("window.TIMELINE = " + json.dumps(meta, ensure_ascii=False) + ";\n", encoding="utf-8")

    voice_raw, voice_norm = AUDIO_DIR / "voice_raw.wav", AUDIO_DIR / "voice_norm.wav"
    amix = "".join(labels) + f"amix=inputs={len(lines)}:normalize=0,apad=whole_dur={total}[vout]"
    subprocess.run([FFMPEG, "-y", *inputs, "-filter_complex", ";".join(filters + [amix]),
                    "-map", "[vout]", "-t", str(total), "-ar", str(SR), "-ac", "2", str(voice_raw)],
                   check=True, stderr=subprocess.DEVNULL)
    subprocess.run([
        FFMPEG, "-y", "-i", str(voice_raw),
        "-af", "highpass=f=75,equalizer=f=3200:t=q:w=1.2:g=1.8,acompressor=threshold=-17.5dB:ratio=2.4:attack=7:release=85,loudnorm=I=-15:TP=-1.5:LRA=9",
        "-ar", str(SR), "-ac", "2", "-t", str(total), str(voice_norm)
    ], check=True, stderr=subprocess.DEVNULL)

    print("❄️ Synthesizing Alpine Nordic Piano + Cello + Snow-Carving Physics Foley...")
    v_arr = read_wav(voice_norm)
    m_arr, f_arr = build_score_and_foley(total, cues, stages)
    m_duck = duck_music(m_arr, v_arr)
    n = min(len(v_arr), len(m_duck), len(f_arr))
    pre = np.tanh((v_arr[:n] * 0.96 + m_duck[:n] * 0.78 + f_arr[:n] * 0.86) * 1.05) * 0.95

    pre_wav, master_wav = AUDIO_DIR / "premaster_48k.wav", AUDIO_DIR / "master_audio_48k.wav"
    write_wav(pre_wav, pre)
    subprocess.run([FFMPEG, "-y", "-i", str(pre_wav), "-af", "loudnorm=I=-14:TP=-1.0:LRA=8",
                    "-ar", str(SR), "-ac", "2", "-t", str(total), str(master_wav)],
                   check=True, stderr=subprocess.DEVNULL)

    print(f"\n🎉 Ski Physics Alpine Master ready: {total:.2f}s ({len(subtitles)} subtitles, silence={cues['silence_t1'] - cues['silence_t0']:.2f}s)")
    for s in stages:
        print(f"  {s['id']} {s['start']:6.2f}s -> {s['end']:6.2f}s  {s['name']}")


if __name__ == "__main__":
    main()
