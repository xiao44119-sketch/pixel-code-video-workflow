#!/usr/bin/env python3
"""
V4 Cinema Acoustic Audio & Master Timeline Engine
《高认知，低收入：年轻人如何跳出这个陷阱》（全片 18 幕完整升级版）
升级亮点：
1. 全面替换为 Felt Piano（毛毡立式钢琴）+ Bowed Cello（温润大提琴拉弦）+ 立体声录音室混响（Early Reflections + 扩散尾音），彻底告别干涩电子味；
2. 全片 18 幕精准 J-Cut AE 急推气浪、4 次粗炭笔/马克笔真实纸面划除声、硬壳重击、玉石麻将清脆落桌 + 点炮碎牌弹跳；
3. B11 点炮 → B12 平胡之间保留 0.55s 戏剧真空静默，随后一记聚光灯开关脆响 + 温暖 Fmaj9 大三和弦绽放；
4. 自动人声侧链闪避（Sidechain Ducking）+ -14 LUFS 平台直出母带。
"""
import json
import math
import re
import subprocess
import wave
from pathlib import Path
import numpy as np

BASE_DIR = Path("/Users/mlx/Desktop/IP/code-video-works/47-high-cognition-low-income-v4")
AUDIO_DIR = BASE_DIR / "audio_fish"
FFMPEG = "/Users/mlx/Desktop/IP/finn-video-v2/.tools/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1"
SR = 48000

# 18 个高密度电影视觉分镜（7 幕）
BEATS = [
    ("B01", 0, "L01", "高认知低收入陷阱"),
    ("B02", 1, "L03", "全球前沿同步幻觉"),
    ("B03", 1, "L05", "剪刀差与焦虑阴影"),
    ("B04", 2, "L06", "结果偷渡与归因篡改"),
    ("B05", 2, "L09", "假地图与泥潭狂奔"),
    ("B06", 3, "L10", "扁平信息与立体硬壳"),
    ("B07", 3, "L12", "错算的结构性账单"),
    ("B08", 3, "L13", "收割与麻痹双死路"),
    ("B09", 3, "L14", "硬壳裂隙与第一步"),
    ("B10", 4, "L15", "降维逃离天文单位"),
    ("B11", 4, "L17", "麻将桌憋大牌点炮"),
    ("B12", 4, "L18", "先求平胡局部闭环"),
    ("B13", 5, "L20", "屏幕幻觉与有效交换"),
    ("B14", 5, "L22", "低成本试错与留存"),
    ("B15", 6, "L23", "放过自己停止错位审判"),
    ("B16", 6, "L24", "看清底牌与能力边界"),
    ("B17", 6, "L25", "俯身打好手里每张牌"),
    ("B18", 7, "L27", "四项可收藏自检清单"),
]

# V4 电影级呼吸气口（特别在 L17 点炮后给足 0.96s 制造 0.55s 真空静默！）
GAP_AFTER = {
    "L01": 0.32,
    "L02": 0.65,
    "L03": 0.30,
    "L04": 0.38,
    "L05": 0.72,
    "L06": 0.32,
    "L07": 0.28,
    "L08": 0.36,
    "L09": 0.70,
    "L10": 0.35,
    "L11": 0.36,
    "L12": 0.36,
    "L13": 0.42,
    "L14": 0.76,
    "L15": 0.32,
    "L16": 0.40,
    "L17": 0.96,  # 点炮后 0.55s 戏剧真空静默 -> B12 聚光灯点亮！
    "L18": 0.34,
    "L19": 0.72,
    "L20": 0.34,
    "L21": 0.36,
    "L22": 0.78,
    "L23": 0.36,
    "L24": 0.40,
    "L25": 0.36,
    "L26": 0.80,
    "L27": 0.45,
    "L28": 0.42,
    "L29": 0.42,
    "L30": 0.45,
    "L31": 2.80,  # 收藏墙从容截图留白 + 温暖尾音和弦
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


def add_room_reverb(stereo: np.ndarray, wet: float = 0.30) -> np.ndarray:
    """电影厅立体声早期反射 + 温暖扩散混响"""
    out = stereo.copy()
    taps_l = [(0.023, 0.34), (0.041, 0.27), (0.067, 0.21), (0.109, 0.16), (0.173, 0.11), (0.251, 0.07), (0.370, 0.045)]
    taps_r = [(0.029, 0.33), (0.047, 0.26), (0.079, 0.20), (0.127, 0.15), (0.193, 0.10), (0.283, 0.065), (0.410, 0.04)]
    rev = np.zeros_like(stereo)
    for d_s, g in taps_l:
        k = int(d_s * SR)
        if k < len(stereo):
            rev[k:, 0] += stereo[:-k, 0] * g + stereo[:-k, 1] * (g * 0.25)
    for d_s, g in taps_r:
        k = int(d_s * SR)
        if k < len(stereo):
            rev[k:, 1] += stereo[:-k, 1] * g + stereo[:-k, 0] * (g * 0.25)
    ker = np.ones(9, dtype=np.float32) / 9.0
    rev[:, 0] = np.convolve(rev[:, 0], ker, mode="same")
    rev[:, 1] = np.convolve(rev[:, 1], ker, mode="same")
    return out + rev * wet


def synth_felt_piano(freq: float, dur: float, vel: float = 1.0) -> np.ndarray:
    """Felt Piano（温暖毛毡立式钢琴 + 双弦细微拍音）"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(1.0, t / 0.015)
    env1 = atk * np.exp(-t * 1.15)
    env2 = atk * np.exp(-t * 2.50)
    env3 = atk * np.exp(-t * 5.20)
    w = 2.0 * np.pi * freq * t
    sig = (
        0.58 * np.sin(w) * env1
        + 0.22 * np.sin(w * 1.0012) * env1
        + 0.17 * vel * np.sin(2.0 * w) * env2
        + 0.07 * vel * np.sin(3.0 * w) * env3
        + 0.03 * vel * np.sin(4.0 * w) * np.exp(-t * 10.0)
    )
    fade = np.clip((dur - t) / 0.08, 0.0, 1.0)
    return (sig * fade).astype(np.float32)


def synth_cello_bow(freq: float, dur: float) -> np.ndarray:
    """低沉温暖的大提琴拉弦长音（柔和颤音）"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.clip(t / min(0.55, dur * 0.3), 0.0, 1.0) ** 1.3
    rel = np.clip((dur - t) / min(0.65, dur * 0.3), 0.0, 1.0)
    vib = 1.0 + 0.0038 * np.sin(2.0 * np.pi * 4.7 * t) * np.clip(t / 0.9, 0.0, 1.0)
    ph = 2.0 * np.pi * freq * np.cumsum(vib) / SR
    sig = (0.52 * np.sin(ph) + 0.27 * np.sin(2 * ph) + 0.13 * np.sin(3 * ph)
           + 0.05 * np.sin(4 * ph) + 0.025 * np.sin(5 * ph)) * atk * rel
    return sig.astype(np.float32)


def synth_warm_bass(freq: float, dur: float, punch: float = 0.85) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(1.0, t / 0.010)
    env = atk * np.exp(-t * (2.3 / max(0.35, dur)))
    filt = np.exp(-t * 6.5) * punch
    w = 2.0 * np.pi * freq * t
    sig = (0.64 * np.sin(w) + (0.24 + 0.14 * filt) * np.sin(2.0 * w) + (0.09 + 0.10 * filt) * np.sin(3.0 * w)) * env
    return np.tanh(sig * 1.15).astype(np.float32)


def synth_brush_hat(rng: np.random.Generator, accent: float = 1.0) -> np.ndarray:
    dur = 0.055
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    hp = np.diff(np.diff(nz, prepend=0.0), prepend=0.0)
    env = np.minimum(1.0, t / 0.003) * np.exp(-t * 68.0)
    return (hp * env * 0.22 * accent).astype(np.float32)


def synth_soft_kick(heavy: float = 0.72) -> np.ndarray:
    dur = 0.22
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    ph = 2.0 * np.pi * (46.0 * t + (64.0 / 28.0) * (1.0 - np.exp(-28.0 * t)))
    env = np.minimum(1.0, t / 0.004) * np.exp(-t * 14.5)
    return (np.sin(ph) * env * heavy).astype(np.float32)


def synth_whip_whoosh(rng: np.random.Generator, dur: float = 0.50, pitch_hi: float = 1.0) -> np.ndarray:
    """AE 急推运镜气浪 J-Cut"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    k1 = np.ones(14, dtype=np.float32) / 14.0
    k2 = np.ones(52, dtype=np.float32) / 52.0
    bp = np.convolve(nz, k1, mode="same") - np.convolve(nz, k2, mode="same")
    env = np.sin(np.pi * (t / dur)) ** 2.4
    sub = np.sin(2.0 * np.pi * (92.0 * pitch_hi - 50.0 * (t / dur)) * t) * env * 0.42
    return (bp * env * 0.52 + sub).astype(np.float32)


def synth_marker_swipe(rng: np.random.Generator, dur: float = 0.21) -> np.ndarray:
    """粗炭笔/马克笔在暖白档案纸上划除的真实摩擦声"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    k_a = np.ones(6, dtype=np.float32) / 6.0
    k_b = np.ones(24, dtype=np.float32) / 24.0
    scratch = np.convolve(nz, k_a, mode="same") - np.convolve(nz, k_b, mode="same")
    env = np.minimum(1.0, t / 0.014) * np.clip((dur - t) / 0.05, 0.0, 1.0)
    body = np.sin(2.0 * np.pi * (420.0 + 360.0 * t / dur) * t) * env * 0.14
    return (scratch * env * 0.54 + body).astype(np.float32)


def synth_tile_clack(pitch_scale: float = 1.0) -> np.ndarray:
    """真实玉石麻将牌碰撞声"""
    dur = 0.085
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = (
        0.46 * np.sin(2.0 * np.pi * 2040.0 * pitch_scale * t) * np.exp(-t * 62.0)
        + 0.32 * np.sin(2.0 * np.pi * 3680.0 * pitch_scale * t) * np.exp(-t * 80.0)
        + 0.24 * np.sin(2.0 * np.pi * 620.0 * pitch_scale * t) * np.exp(-t * 48.0)
    )
    return sig.astype(np.float32)


def build_score_and_foley(total: float, cues: dict, beats: list) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(20261124)
    n_total = int(math.ceil(total * SR))
    music = np.zeros((n_total, 2), dtype=np.float32)
    foley = np.zeros((n_total, 2), dtype=np.float32)

    bpm = 108.0
    beat_sec = 60.0 / bpm
    bar_sec = beat_sec * 4.0

    a2 = cues["act2_t"]
    a4 = cues["act4_t"]
    a5 = cues["act5_t"]
    a6 = cues["act6_t"]
    a7 = cues["act7_t"]
    sil0 = cues["silence_t0"]
    sil1 = cues["silence_t1"]
    mute_t = cues["mute_t"]

    prog_dark = [
        (38, [50, 57, 62, 65], [62, 65, 69, 72]),
        (34, [53, 58, 62, 65], [58, 62, 65, 69]),
        (36, [52, 55, 60, 64], [60, 64, 67, 72]),
        (33, [52, 57, 60, 64], [57, 60, 64, 69]),
    ]
    prog_tense = [
        (38, [50, 57, 62, 64], [62, 64, 69, 74]),
        (39, [51, 58, 62, 67], [63, 67, 70, 74]),
        (36, [55, 60, 62, 67], [60, 62, 67, 72]),
        (33, [52, 57, 61, 64], [57, 61, 64, 69]),
    ]
    prog_bright = [
        (41, [53, 57, 60, 64], [65, 69, 72, 76]),
        (36, [52, 55, 60, 62], [64, 67, 72, 74]),
        (38, [50, 57, 60, 65], [62, 65, 69, 72]),
        (34, [53, 58, 62, 69], [62, 65, 69, 74]),
    ]
    prog_warm = [
        (34, [53, 58, 62, 65], [62, 65, 69, 74]),
        (36, [52, 55, 60, 64], [64, 67, 72, 76]),
        (38, [50, 57, 62, 64], [62, 64, 69, 74]),
        (41, [53, 57, 60, 64], [65, 69, 72, 76]),
    ]

    kick_soft = synth_soft_kick(0.54)
    kick_firm = synth_soft_kick(0.76)

    n_bars = int(math.ceil(mute_t / bar_sec))
    for bar in range(n_bars):
        bt = bar * bar_sec
        if bt >= mute_t - 0.15:
            break
        # 跳过点炮真空静默区
        if sil0 - 0.08 <= bt <= sil1 - 0.05:
            continue

        if bt < a2:
            mode = "hook_scissor"
            bass_m, pad_ms, arp_ms = prog_dark[bar % 4]
        elif bt < a4:
            mode = "fake_shell"
            bass_m, pad_ms, arp_ms = prog_tense[bar % 4]
        elif bt < sil0:
            mode = "mahjong_tense"
            bass_m, pad_ms, arp_ms = prog_tense[bar % 4]
        elif bt < a5:
            mode = "pinghu_lift"
            bass_m, pad_ms, arp_ms = prog_bright[bar % 4]
        elif bt < a6:
            mode = "stay_steady"
            bass_m, pad_ms, arp_ms = prog_bright[bar % 4]
        elif bt < a7:
            mode = "warm_heal"
            bass_m, pad_ms, arp_ms = prog_warm[bar % 4]
        else:
            mode = "checklist"
            bass_m, pad_ms, arp_ms = prog_bright[bar % 4]

        # 1. 温暖大提琴拉弦低音长音（室内乐灵魂！）
        cello_g = {"hook_scissor": 0.16, "fake_shell": 0.19, "mahjong_tense": 0.20,
                   "pinghu_lift": 0.17, "stay_steady": 0.15, "warm_heal": 0.21, "checklist": 0.15}[mode]
        add_st(music, synth_cello_bow(m2hz(bass_m), bar_sec * 1.05), bt, gain=cello_g, pan=-0.12)
        add_st(music, synth_cello_bow(m2hz(pad_ms[1]), bar_sec * 1.05), bt + 0.05, gain=cello_g * 0.55, pan=0.18)

        # 2. 温暖律动低音
        bhz = m2hz(bass_m)
        if mode in ("hook_scissor", "stay_steady"):
            for off, d, g in [(0.0, 1.3, 0.20), (1.5, 0.9, 0.14), (3.0, 0.8, 0.13)]:
                if bt + off * beat_sec < mute_t:
                    add_st(music, synth_warm_bass(bhz, d * beat_sec, 0.78), bt + off * beat_sec, gain=g)
        elif mode in ("fake_shell", "mahjong_tense"):
            for step in range(8):
                ts = bt + step * (beat_sec * 0.5)
                if ts < mute_t:
                    g = 0.20 if step % 2 == 0 else 0.11
                    add_st(music, synth_warm_bass(bhz * (2.0 if step == 7 else 1.0), beat_sec * 0.44, 0.95), ts, gain=g)
        elif mode == "pinghu_lift":
            for off, mult, g in [(0.0, 1.0, 0.21), (0.75, 1.0, 0.14), (2.0, 1.0, 0.18), (3.5, 1.5, 0.14)]:
                ts = bt + off * beat_sec
                if ts < mute_t:
                    add_st(music, synth_warm_bass(bhz * mult, beat_sec * 0.55, 0.85), ts, gain=g)
        elif mode == "warm_heal":
            add_st(music, synth_warm_bass(bhz, bar_sec * 0.92, 0.45), bt, gain=0.15)
        else:
            for off in (0.0, 2.0):
                ts = bt + off * beat_sec
                if ts < mute_t:
                    add_st(music, synth_warm_bass(bhz, beat_sec * 1.4, 0.62), ts, gain=0.17)

        # 3. Felt Piano（毛毡立式钢琴——不同幕的极克制编排）
        if mode in ("hook_scissor", "fake_shell", "mahjong_tense"):
            pat = [0, 1, 2, 1, 3, 2, 1, 2]
            for step, ni in enumerate(pat):
                ts = bt + step * (beat_sec * 0.5)
                if ts < mute_t:
                    pan = -0.32 if step % 2 == 0 else 0.32
                    add_st(music, synth_felt_piano(m2hz(arp_ms[ni]), 0.75, 0.82), ts, gain=0.13, pan=pan)
        elif mode in ("pinghu_lift", "stay_steady"):
            for off, g in [(0.0, 0.14), (1.5, 0.11), (3.0, 0.10)]:
                ts = bt + off * beat_sec
                if ts < mute_t:
                    for k, m in enumerate(pad_ms):
                        add_st(music, synth_felt_piano(m2hz(m + 12), 1.15, 0.95),
                               ts + k * 0.018, gain=g * 0.52, pan=(k - 1.5) * 0.18)
        elif mode == "warm_heal":
            # 坂本龙一式温润毛毡钢琴分解和弦
            for k, m in enumerate(arp_ms):
                ts = bt + k * (beat_sec * 0.75)
                if ts < mute_t:
                    add_st(music, synth_felt_piano(m2hz(m + 12), 2.1, 0.75), ts, gain=0.16, pan=(k - 1.5) * 0.25)
        else:  # checklist
            for k, m in enumerate(arp_ms):
                ts = bt + k * beat_sec
                if ts < mute_t:
                    add_st(music, synth_felt_piano(m2hz(m + 12), 1.25, 0.88), ts, gain=0.13, pan=(k - 1.5) * 0.22)

        # 4. 柔和爵士鼓刷打击律动
        if mode in ("hook_scissor", "stay_steady"):
            for bi in (0, 2):
                if bt + bi * beat_sec < mute_t:
                    add_st(music, kick_soft, bt + bi * beat_sec, gain=0.19)
            for si in range(8):
                if bt + si * beat_sec * 0.5 < mute_t and si % 2 == 1:
                    add_st(music, synth_brush_hat(rng, 0.65), bt + si * beat_sec * 0.5, gain=0.12, pan=0.22)
        elif mode in ("fake_shell", "mahjong_tense"):
            for bi in (0, 2):
                if bt + bi * beat_sec < mute_t:
                    add_st(music, kick_firm, bt + bi * beat_sec, gain=0.24)
            for si in range(8):
                if bt + si * beat_sec * 0.5 < mute_t:
                    add_st(music, synth_brush_hat(rng, 0.85 if si % 2 else 0.42),
                           bt + si * beat_sec * 0.5, gain=0.12, pan=-0.18 if si % 2 == 0 else 0.18)
        elif mode == "pinghu_lift":
            for bi in (0, 1.5, 2.5):
                if bt + bi * beat_sec < mute_t:
                    add_st(music, kick_firm, bt + bi * beat_sec, gain=0.22)
            for si in range(8):
                if bt + si * beat_sec * 0.5 < mute_t and si % 2 == 1:
                    add_st(music, synth_brush_hat(rng, 0.85), bt + si * beat_sec * 0.5, gain=0.13, pan=0.24)
        elif mode == "checklist":
            for si in range(4):
                if bt + si * beat_sec < mute_t:
                    add_st(music, synth_brush_hat(rng, 0.52), bt + si * beat_sec, gain=0.09, pan=0.15)

    # ── B11 点炮后真正的 0.55s 戏剧真空静默 + 聚光灯点亮后的 Fmaj9 绽放！ ──────────
    s0_i, s1_i = int(sil0 * SR), int(sil1 * SR)
    fade_s = int(0.06 * SR)
    if s0_i > fade_s:
        music[s0_i - fade_s:s0_i] *= np.linspace(1.0, 0.0, fade_s, dtype=np.float32)[:, None]
    music[s0_i:s1_i] = 0.0

    # 平胡点亮瞬间的温暖 Fmaj9 钢琴琶音
    for k, m in enumerate([53, 60, 64, 67, 69, 72]):
        add_st(music, synth_felt_piano(m2hz(m), 3.0, 0.92), sil1 + 0.03 + k * 0.05, gain=0.15, pan=(k - 2.5) * 0.18)

    # 终局最后一句前的干净留白 + D-add9 温暖余韵
    mute_idx = int(mute_t * SR)
    fade_m = int(0.28 * SR)
    if mute_idx < n_total:
        f0 = max(0, mute_idx - fade_m)
        music[f0:mute_idx] *= np.linspace(1.0, 0.0, mute_idx - f0, dtype=np.float32)[:, None]
        music[mute_idx:] = 0.0

    res_t = cues["end_chord_t"]
    for k, m in enumerate([50, 57, 62, 64, 69, 74]):
        add_st(music, synth_felt_piano(m2hz(m), 3.8, 0.80), res_t + k * 0.05, gain=0.15, pan=(k - 2.5) * 0.18)

    # 给音乐轨加电影级立体声录音室混响！
    music = add_room_reverb(music, wet=0.32)

    # ── 物理级 Foley 音效（0ms 精准同步每一幕视觉事件） ─────────────────────────
    # A. 跨镜头 AE Whip Whoosh J-Cut（所有主要转场前 -0.22s 提前吸入）
    for k, b in enumerate(beats[1:], start=1):
        if b["id"] == "B12":
            continue  # B12 用聚光灯开关脆响，不用 whoosh！
        g = 0.72 if b["act"] != beats[k - 1]["act"] else 0.42
        pitch = 1.15 if k % 2 == 0 else 0.92
        add_st(foley, synth_whip_whoosh(rng, 0.48, pitch), max(0.0, b["start"] - 0.22), gain=g)

    # B. B03 剪刀差金属剪切声
    t_sc = cues["scissor_t"]
    t = np.arange(int(0.42 * SR), dtype=np.float32) / SR
    shear = (np.sin(2.0 * np.pi * (1950.0 + 1500.0 * t) * t) * np.exp(-t * 17.0) * 0.22
             + np.sin(2.0 * np.pi * 88.0 * t) * np.exp(-t * 15.0) * 0.40)
    add_st(foley, shear.astype(np.float32), t_sc, gain=0.68)

    # C. B04 结果偷渡：4 记重磅粗马克笔真实纸面划除声 + 3% 膨胀弹射音
    for k, t_red in enumerate(cues["redact_ticks"]):
        add_st(foley, synth_marker_swipe(rng, 0.20), t_red, gain=0.72, pan=-0.35 + k * 0.22)
    add_st(foley, synth_whip_whoosh(rng, 0.34, 1.35), cues["inflate_t"], gain=0.48)

    # D. B06 硬壳撞击重锤
    t_sh = cues["shell_hit_t"]
    t = np.arange(int(0.65 * SR), dtype=np.float32) / SR
    thud = (np.sin(2.0 * np.pi * (72.0 * np.exp(-t * 6.0) + 30.0) * t) * np.exp(-t * 7.2) * 0.70
            + np.sin(2.0 * np.pi * 920.0 * t) * np.exp(-t * 24.0) * 0.20)
    add_st(foley, thud.astype(np.float32), t_sh, gain=0.80)

    # E. B11 麻将玉牌清脆落桌 + 点炮巨响 + 7 颗碎牌弹跳散落
    for k, t_mj in enumerate(cues["mahjong_ticks"]):
        add_st(foley, synth_tile_clack(0.95 + k * 0.04), t_mj, gain=0.64, pan=-0.42 + k * 0.18)

    t_dp = cues["dianpao_t"]
    t = np.arange(int(0.78 * SR), dtype=np.float32) / SR
    dp = (np.sin(2.0 * np.pi * (105.0 * np.exp(-t * 5.0) + 28.0) * t) * np.exp(-t * 6.2) * 0.85
          + np.sin(2.0 * np.pi * 1450.0 * t) * np.exp(-t * 28.0) * 0.25)
    add_st(foley, dp.astype(np.float32), t_dp, gain=0.88)
    for j in range(7):
        add_st(foley, synth_tile_clack(0.88 + j * 0.05), t_dp + 0.04 + j * 0.065,
               gain=0.46 * (0.86 ** j), pan=float(rng.uniform(-0.65, 0.65)))

    # F. B12 真空静默后的聚光灯开关脆响 + 平胡三连清音（¥10 -> ¥100 -> ¥1,000）
    t = np.arange(int(0.06 * SR), dtype=np.float32) / SR
    sw = (np.sin(2.0 * np.pi * 2800.0 * t) * np.exp(-t * 90.0) * 0.55
          + np.sin(2.0 * np.pi * 420.0 * t) * np.exp(-t * 55.0) * 0.40)
    add_st(foley, sw.astype(np.float32), sil1 - 0.02, gain=0.82)

    for k, (t_coin, m_note) in enumerate(zip(cues["coin_ticks"], [72, 76, 81])):
        add_st(foley, synth_tile_clack(1.12 + k * 0.06), t_coin - 0.03, gain=0.34, pan=-0.25 + k * 0.25)
        add_st(foley, synth_felt_piano(m2hz(m_note), 1.30, 1.25), t_coin, gain=0.30, pan=-0.25 + k * 0.25)

    # G. B13 真实有效交换扣合清音
    add_st(foley, synth_felt_piano(m2hz(77), 1.1, 1.2), cues["exchange_t"], gain=0.32, pan=0.2)
    add_st(foley, synth_felt_piano(m2hz(84), 1.1, 1.2), cues["exchange_t"] + 0.12, gain=0.30, pan=0.25)

    # H. B18 四项自检清单机械锁定声
    for k, t_ck in enumerate(cues["check_ticks"]):
        t = np.arange(int(0.14 * SR), dtype=np.float32) / SR
        tick = (np.sin(2.0 * np.pi * 1320.0 * t) * np.exp(-t * 42.0) * 0.28
                + np.sin(2.0 * np.pi * (880.0 + k * 110.0) * t) * np.exp(-t * 18.0) * 0.22)
        add_st(foley, tick.astype(np.float32), t_ck, gain=0.64, pan=-0.3 + k * 0.2)

    foley = add_room_reverb(foley, wet=0.16)

    # 尾部淡出保护
    tail_n = int(1.5 * SR)
    if tail_n < n_total:
        ramp = np.linspace(1.0, 0.0, tail_n, dtype=np.float32)[:, None]
        music[-tail_n:] *= ramp
        foley[-tail_n:] *= ramp
    return music, foley


def apply_sidechain_duck(music: np.ndarray, voice: np.ndarray) -> np.ndarray:
    n = min(len(music), len(voice))
    v_mono = np.abs(voice[:n, 0]) + np.abs(voice[:n, 1])
    hop = SR // 100
    n_blocks = n // hop
    blocks = v_mono[:n_blocks * hop].reshape(n_blocks, hop).mean(axis=1)
    env = np.zeros(n_blocks, dtype=np.float32)
    cur = 0.0
    for i, val in enumerate(blocks):
        coeff = 0.35 if val > cur else 0.045
        cur += coeff * (float(val) - cur)
        env[i] = cur
    speech_active = np.clip((env - 0.012) / 0.045, 0.0, 1.0)
    gain_blk = 1.0 - 0.50 * speech_active
    gain_full = np.repeat(gain_blk, hop)
    if len(gain_full) < n:
        gain_full = np.pad(gain_full, (0, n - len(gain_full)), mode="edge")
    out = music.copy()
    out[:n] *= gain_full[:, None]
    return out


def main():
    raw = json.loads((AUDIO_DIR / "durations.json").read_text(encoding="utf-8"))
    lines, subtitles, inputs, filters, labels = [], [], [], [], []
    cursor = 0.38

    for idx, item in enumerate(raw):
        lid = item["id"]
        trim = AUDIO_DIR / f"{lid}_trim.wav"
        subprocess.run([
            FFMPEG, "-y", "-i", str(AUDIO_DIR / f"{lid}.mp3"),
            "-af", "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB:"
                   "stop_periods=-1:stop_duration=0.18:stop_threshold=-45dB",
            "-ar", str(SR), "-ac", "2", str(trim)
        ], check=True, stderr=subprocess.DEVNULL)
        dur = get_dur(trim)
        st, ed = round(cursor, 3), round(cursor + dur, 3)

        subs = item["subs"]
        weights = [vis_len(s["text"]) for s in subs]
        total_w, acc = sum(weights), 0
        sub_records = []
        for k, s in enumerate(subs):
            s0 = st + dur * acc / total_w
            acc += weights[k]
            s1 = st + dur * acc / total_w
            rec = {
                "id": f"{lid}_{k+1}", "line_id": lid, "act": item["act"],
                "start": round(s0, 3), "end": round(s1, 3),
                "text": s["text"], "hl": s["hl"]
            }
            subtitles.append(rec)
            sub_records.append(rec)

        lines.append({
            "id": lid, "act": item["act"], "start": st, "end": ed,
            "duration": dur, "text": item["tts"], "subs": sub_records
        })
        delay = int(round(st * 1000))
        inputs += ["-i", str(trim)]
        filters.append(f"[{idx}:a]adelay={delay}|{delay}[v{idx}]")
        labels.append(f"[v{idx}]")
        cursor = ed + GAP_AFTER.get(lid, 0.36)

    total = round(cursor, 2)
    L = {l["id"]: l for l in lines}

    beats = []
    for k, (bid, act, first_line, name) in enumerate(BEATS):
        start = 0.0 if k == 0 else round(L[first_line]["start"] - 0.24, 3)
        beats.append({"id": bid, "act": act, "first_line": first_line, "name": name, "start": start})
    for k in range(len(beats)):
        beats[k]["end"] = beats[k + 1]["start"] if k + 1 < len(beats) else total

    # 精确事件时间点（驱动视觉 & Foley 0ms 同步）
    l07 = L["L07"]
    r_s, r_e = l07["subs"][1]["start"], l07["subs"][1]["end"]
    redact_ticks = [round(r_s + (r_e - r_s) * f, 3) for f in (0.06, 0.29, 0.53, 0.76)]

    l17 = L["L17"]
    mj_s = beats[10]["start"] + 0.35
    mahjong_ticks = [round(mj_s + k * 0.24, 3) for k in range(6)]
    dianpao_t = round(l17["subs"][1]["end"] - 0.72, 3)
    silence_t0 = round(l17["end"] + 0.14, 3)
    silence_t1 = round(beats[11]["start"], 3)

    l18 = L["L18"]
    c_s, c_e = l18["subs"][1]["start"], l18["subs"][1]["end"]
    coin_ticks = [round(c_s + (c_e - c_s) * f, 3) for f in (0.20, 0.54, 0.82)]

    cues = {
        "total_duration": total,
        "act0_t": 0.0,
        "act1_t": beats[1]["start"],
        "act2_t": beats[3]["start"],
        "act3_t": beats[5]["start"],
        "act4_t": beats[9]["start"],
        "act5_t": beats[12]["start"],
        "act6_t": beats[14]["start"],
        "act7_t": beats[17]["start"],
        "scissor_t": round(L["L05"]["subs"][2]["start"], 3),
        "redact_ticks": redact_ticks,
        "inflate_t": round(L["L08"]["start"], 3),
        "shell_hit_t": round(L["L11"]["subs"][2]["start"], 3),
        "mahjong_ticks": mahjong_ticks,
        "dianpao_t": dianpao_t,
        "silence_t0": silence_t0,
        "silence_t1": silence_t1,
        "coin_ticks": coin_ticks,
        "end_loop_t": round(L["L19"]["start"], 3),
        "exchange_t": round(L["L21"]["subs"][1]["start"], 3),
        "check_ticks": [round(L[lid]["start"], 3) for lid in ("L28", "L29", "L30", "L31")],
        "mute_t": round(L["L31"]["subs"][2]["start"] - 0.28, 3),
        "end_chord_t": round(L["L31"]["end"] - 0.15, 3),
    }

    meta = {"total_duration": total, "cues": cues, "beats": beats, "lines": lines, "subtitles": subtitles}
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
        "-af", "highpass=f=75,equalizer=f=3100:t=q:w=1.2:g=1.7,acompressor=threshold=-18dB:ratio=2.3:attack=8:release=90,loudnorm=I=-15:TP=-1.5:LRA=9",
        "-ar", str(SR), "-ac", "2", "-t", str(total), str(voice_norm)
    ], check=True, stderr=subprocess.DEVNULL)

    print("🎼 Synthesizing 7-act V4 Felt-Piano & Cello Studio Master + Foley...")
    v_arr = read_wav(voice_norm)
    m_arr, f_arr = build_score_and_foley(total, cues, beats)
    m_duck = apply_sidechain_duck(m_arr, v_arr)
    n = min(len(v_arr), len(m_duck), len(f_arr))
    pre = np.tanh((v_arr[:n] * 0.96 + m_duck[:n] * 0.78 + f_arr[:n] * 0.80) * 1.04) * 0.95

    pre_wav, master_wav = AUDIO_DIR / "premaster_48k.wav", AUDIO_DIR / "master_audio_48k.wav"
    write_wav(pre_wav, pre)
    subprocess.run([
        FFMPEG, "-y", "-i", str(pre_wav),
        "-af", "loudnorm=I=-14:TP=-1.0:LRA=8",
        "-ar", str(SR), "-ac", "2", "-t", str(total), str(master_wav)
    ], check=True, stderr=subprocess.DEVNULL)

    print(f"\n🎉 V4 Acoustic Studio Master ready: {total:.2f}s ({len(subtitles)} subtitles, silence={silence_t1 - silence_t0:.2f}s)")
    for b in beats:
        print(f"  {b['id']} Act{b['act']} {b['start']:7.2f}s -> {b['end']:7.2f}s  {b['name']}")


if __name__ == "__main__":
    main()
