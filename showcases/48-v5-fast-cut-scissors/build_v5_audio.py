#!/usr/bin/env python3
"""
V5 Wiz-Finance High-Velocity Audio & Micro-Cut Timeline Engine
《高认知，低收入 · 剪刀差》（26s 12镜暴击快剪样片）
升级亮点：
1. 134 BPM 维瓦尔第《冬》式急促跳弓弦乐群（5 声部失谐小提琴/中提琴/大提琴 Spiccato + 松香擦弦瞬态）+ 机械秒表擒纵滴答；
2. 紧缩气口（0.08s~0.16s）+ 两处微真空断音（0.32s 抽空 -> 定音鼓章节重锤「壹 · 高认知低收入陷阱」；剪刀差前 0.18s 断音重击）；
3. 12 镜全卡点拟音：0.06s 冷启动刀锋撕裂、单反机械快门 4 连拍、玻璃碎裂印章、三记断头台重锤 + 万钧玄武岩砸地、结尾急推档案袋盖章。
"""
import json
import math
import re
import subprocess
import wave
from pathlib import Path
import numpy as np

BASE_DIR = Path("/Users/mlx/Desktop/IP/code-video-works/48-v5-fast-cut-scissors-demo")
AUDIO_DIR = BASE_DIR / "audio_fish"
FFMPEG = "/Users/mlx/Desktop/IP/finn-video-v2/.tools/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1"
SR = 48000

# 极紧凑呼吸气口（对比 V4 的 0.35~0.72s，直接提速一倍！）
GAPS = {
    "F01": 0.38,  # 留出 0.32s 真空断音 -> 定音鼓章节大卡重锤！
    "F02": 0.10,  # 章节卡后无缝切入 4 连快闪蒙太奇！
    "F03": 0.08,  # 蒙太奇紧咬「错觉」！
    "F04": 0.12,  # 紧咬三连重锤！
    "F05": 0.14,  # 紧咬剪刀差高潮！
    "F06": 0.36,  # 钻缝急推转入第二章「结果偷渡」悬念！
    "F07": 1.65,  # 尾音定音鼓余韵收束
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


def add_hall_reverb(stereo: np.ndarray, wet: float = 0.28) -> np.ndarray:
    out = stereo.copy()
    taps_l = [(0.019, 0.36), (0.037, 0.28), (0.061, 0.21), (0.097, 0.15), (0.157, 0.10), (0.233, 0.06)]
    taps_r = [(0.023, 0.35), (0.043, 0.27), (0.071, 0.20), (0.113, 0.14), (0.179, 0.09), (0.263, 0.055)]
    rev = np.zeros_like(stereo)
    for d_s, g in taps_l:
        k = int(d_s * SR)
        if k < len(stereo):
            rev[k:, 0] += stereo[:-k, 0] * g + stereo[:-k, 1] * (g * 0.28)
    for d_s, g in taps_r:
        k = int(d_s * SR)
        if k < len(stereo):
            rev[k:, 1] += stereo[:-k, 1] * g + stereo[:-k, 0] * (g * 0.28)
    ker = np.ones(7, dtype=np.float32) / 7.0
    rev[:, 0] = np.convolve(rev[:, 0], ker, mode="same")
    rev[:, 1] = np.convolve(rev[:, 1], ker, mode="same")
    return out + rev * wet


def synth_spiccato(rng: np.random.Generator, freq: float, dur: float = 0.20, accent: float = 1.0) -> np.ndarray:
    """维瓦尔第《冬》式急促跳弓弦乐群（5 声部微失谐泛音 + 弓毛松香瞬态擦弦感）"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    atk = np.minimum(1.0, t / 0.009)
    env = atk * np.exp(-t * (12.5 if accent < 1.1 else 9.5))
    acc = np.zeros(n, dtype=np.float32)
    for det in (-0.0038, -0.0016, 0.0, 0.0019, 0.0041):
        w = 2.0 * np.pi * freq * (1.0 + det) * t
        acc += (0.50 * np.sin(w) + 0.30 * np.sin(2 * w) + 0.16 * np.sin(3 * w)
                + 0.08 * np.sin(4 * w) + 0.04 * np.sin(5 * w))
    acc /= 5.0
    # 弓毛跳弓起音摩擦瞬态
    nz = rng.standard_normal(n).astype(np.float32)
    rosin = (np.convolve(nz, np.ones(4, dtype=np.float32) / 4.0, mode="same")
             - np.convolve(nz, np.ones(18, dtype=np.float32) / 18.0, mode="same"))
    bow_bite = rosin * np.exp(-t * 85.0) * 0.24 * accent
    return ((acc * env * accent) + bow_bite).astype(np.float32)


def synth_timpani_slam(freq: float = 55.0, dur: float = 1.35) -> np.ndarray:
    """巫师财经标志性交响定音鼓 + 低音铜管重锤（Chapter Slam）"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # 定音鼓皮瞬时下沉音高包络
    ph = 2.0 * np.pi * (freq * t + (28.0 / 18.0) * (1.0 - np.exp(-18.0 * t)))
    drum = (0.72 * np.sin(ph) + 0.24 * np.sin(1.504 * ph) * np.exp(-t * 5.0)
            + 0.14 * np.sin(2.0 * ph) * np.exp(-t * 7.0)) * np.minimum(1.0, t / 0.004) * np.exp(-t * 3.2)
    # 鼓槌皮革敲击声 + 低音长号咆哮泛音
    mallet = np.sin(2.0 * np.pi * 680.0 * t) * np.exp(-t * 65.0) * 0.25
    brass = sum(0.14 / k * np.sin(2.0 * np.pi * freq * k * t) for k in range(1, 7)) * np.clip(t / 0.04, 0, 1) * np.exp(-t * 2.6)
    return np.tanh((drum + mallet + brass) * 1.35).astype(np.float32)


def synth_watch_tick(hi: bool = True) -> np.ndarray:
    """瑞士机械表擒纵机构精准滴答声"""
    n = int(0.035 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f1 = 4200.0 if hi else 3300.0
    sig = (0.55 * np.sin(2.0 * np.pi * f1 * t) * np.exp(-t * 180.0)
           + 0.35 * np.sin(2.0 * np.pi * (f1 * 1.62) * t) * np.exp(-t * 240.0))
    return sig.astype(np.float32)


def synth_slr_shutter(rng: np.random.Generator) -> np.ndarray:
    """单反机械反光板 + 快门帘幕清脆咔嚓声（用于 0.7s 快闪蒙太奇！）"""
    dur = 0.13
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    hp = np.diff(nz, prepend=0.0)
    # 两段机械帘幕声（t=0 开帘 + t=0.038s 闭帘）
    e1 = np.exp(-t * 130.0) + 0.75 * np.maximum(0.0, np.exp(-np.maximum(0.0, t - 0.038) * 150.0) * (t >= 0.038))
    body = np.sin(2.0 * np.pi * 1450.0 * t) * e1 * 0.30 + np.sin(2.0 * np.pi * 320.0 * t) * np.exp(-t * 75.0) * 0.32
    return (hp * e1 * 0.34 + body).astype(np.float32)


def synth_blade_rip(rng: np.random.Generator, dur: float = 0.48) -> np.ndarray:
    """冷启动金属利刃撕裂空气声"""
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    ring = (0.38 * np.sin(2.0 * np.pi * (2150.0 + 1850.0 * (t / dur)) * t) * np.exp(-t * 11.0)
            + 0.24 * np.sin(2.0 * np.pi * 4320.0 * t) * np.exp(-t * 16.0)
            + 0.45 * np.sin(2.0 * np.pi * (110.0 - 65.0 * (t / dur)) * t) * np.exp(-t * 9.0))
    air = np.convolve(nz, np.ones(8, dtype=np.float32) / 8.0, mode="same") * np.sin(np.pi * t / dur) ** 2 * 0.30
    return (ring + air).astype(np.float32)


def synth_whip(rng: np.random.Generator, dur: float = 0.40, pitch: float = 1.0) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    bp = np.convolve(nz, np.ones(12, dtype=np.float32) / 12.0, mode="same") - np.convolve(nz, np.ones(48, dtype=np.float32) / 48.0, mode="same")
    env = np.sin(np.pi * (t / dur)) ** 2.3
    sub = np.sin(2.0 * np.pi * (105.0 * pitch - 60.0 * (t / dur)) * t) * env * 0.48
    return (bp * env * 0.54 + sub).astype(np.float32)


def duck_music(music: np.ndarray, voice: np.ndarray) -> np.ndarray:
    n = min(len(music), len(voice))
    v = np.abs(voice[:n, 0]) + np.abs(voice[:n, 1])
    hop = SR // 100
    nb = n // hop
    blk = v[:nb * hop].reshape(nb, hop).mean(axis=1)
    env = np.zeros(nb, dtype=np.float32)
    cur = 0.0
    for i, x in enumerate(blk):
        c = 0.40 if x > cur else 0.06
        cur += c * (float(x) - cur)
        env[i] = cur
    act = np.clip((env - 0.012) / 0.045, 0.0, 1.0)
    g = np.repeat(1.0 - 0.46 * act, hop)
    if len(g) < n:
        g = np.pad(g, (0, n - len(g)), mode="edge")
    out = music.copy()
    out[:n] *= g[:, None]
    return out


def build_score_and_foley(total: float, cues: dict) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(20261125)
    n_tot = int(math.ceil(total * SR))
    music = np.zeros((n_tot, 2), dtype=np.float32)
    foley = np.zeros((n_tot, 2), dtype=np.float32)

    bpm = 136.0
    eighth = (60.0 / bpm) * 0.5   # 0.2206s 疾速八分音符跳弓！
    bar_eighths = 8

    # D Harmonic Minor 巴洛克紧迫和声：Dm -> Gm/Bb -> E°/Bb -> A7
    prog = [
        (38, [50, 57, 62, 65]),  # Dm
        (34, [50, 58, 62, 67]),  # Gm/Bb
        (34, [52, 56, 62, 68]),  # Bbdim/E°7 张力
        (33, [49, 57, 61, 67]),  # A7 属七紧绷
    ]

    ch_sil0 = cues["ch_sil0"]
    ch_slam = cues["chapter_t"]
    sc_slam = cues["scissor_slam_t"]
    end_slam = cues["stamp2_t"]

    total_steps = int(math.ceil((end_slam + 0.2) / eighth))
    for step in range(total_steps):
        ts = step * eighth
        # 两段戏剧真空断音区：1) 章节黑卡前 0.32s；2) 剪刀差砸出前 0.20s
        if (ch_sil0 <= ts < ch_slam) or (sc_slam - 0.22 <= ts < sc_slam):
            continue
        if ts >= end_slam:
            break

        bar_idx = (step // bar_eighths) % 4
        in_bar = step % bar_eighths
        bass_m, chord_ms = prog[bar_idx]
        is_acc = in_bar in (0, 3, 6)  # 3+3+2 切分重音（极具巫师财经/汉斯季默推进感！）

        # 1. 高声部急促跳弓弦乐
        top_m = chord_ms[(step + (1 if in_bar >= 4 else 0)) % 4] + (12 if is_acc else 0)
        spic = synth_spiccato(rng, m2hz(top_m), 0.19, 1.25 if is_acc else 0.78)
        add_st(music, spic, ts, gain=0.19 if is_acc else 0.12, pan=-0.32 if step % 2 == 0 else 0.32)

        # 2. 大提琴低声部脉冲跳弓
        if in_bar % 2 == 0 or is_acc:
            cello = synth_spiccato(rng, m2hz(bass_m + (12 if in_bar == 6 else 0)), 0.22, 1.15)
            add_st(music, cello, ts, gain=0.22, pan=0.0)

        # 3. 瑞士机械表擒纵滴答声
        add_st(music, synth_watch_tick(step % 2 == 0), ts, gain=0.15, pan=0.22 if step % 2 else -0.22)

    # 尾声定音鼓长音解决（D1 + D2 + A2 暗黑史诗收尾）
    add_st(music, synth_timpani_slam(m2hz(38), 2.1), end_slam, gain=0.46)
    music = add_hall_reverb(music, wet=0.28)

    # ── 12 镜逐帧卡点拟音（Foley & Impacts） ──────────────────────────────────
    # Cut 1 (0.04s): 冷启动刀锋瞬间撕裂！
    add_st(foley, synth_blade_rip(rng, 0.46), 0.04, gain=0.82)

    # Cut 2: 「更迷茫了」反相重锤
    add_st(foley, synth_timpani_slam(48.0, 0.65), cues["lost_slam_t"], gain=0.58)

    # Cut 3: 0.32s 真空后 -> 巫师财经标志性章节定音鼓重锤「壹 · 高认知低收入陷阱」！
    add_st(foley, synth_timpani_slam(55.0, 1.20), ch_slam, gain=0.90)

    # Cuts 4-7: 4 连单反机械快门咔嚓 + 闪光灯微响！
    for k, tm in enumerate(cues["montage_ticks"]):
        add_st(foley, synth_slr_shutter(rng), tm, gain=0.82, pan=-0.36 + k * 0.24)

    # Cut 8: 急拉镜头气浪 + 「同步错觉」玻璃震碎重印！
    add_st(foley, synth_whip(rng, 0.36, 1.25), cues["zoom_out_t"] - 0.08, gain=0.68)
    add_st(foley, synth_timpani_slam(62.0, 0.72), cues["illusion_t"], gain=0.74)
    add_st(foley, synth_blade_rip(rng, 0.26), cues["illusion_t"], gain=0.45)

    # Cuts 9-10: 「工资 / 工作 / 机会」三连断头台金属重击 + 「纹丝不动」万钧玄武岩砸地！
    for k, th in enumerate(cues["hammer_ticks"]):
        add_st(foley, synth_slr_shutter(rng), th, gain=0.55, pan=-0.3 + k * 0.3)
        add_st(foley, synth_timpani_slam(72.0 - k * 8.0, 0.42), th, gain=0.52)
    add_st(foley, synth_timpani_slam(41.2, 0.95), cues["rock_slam_t"], gain=0.92)

    # Cut 11: 「剪刀差」巨型双刃撕裂 + 低频重锤！
    add_st(foley, synth_blade_rip(rng, 0.55), sc_slam - 0.04, gain=0.88)
    add_st(foley, synth_timpani_slam(49.0, 1.05), sc_slam, gain=0.85)

    # Cut 12: 5.5x 钻缝急推气浪 + 「贰 · 结果偷渡」朱砂印章重砸收尾！
    add_st(foley, synth_whip(rng, 0.46, 0.95), cues["whip_dossier_t"] - 0.18, gain=0.84)
    add_st(foley, synth_slr_shutter(rng), end_slam, gain=0.68)
    add_st(foley, synth_timpani_slam(44.0, 1.30), end_slam, gain=0.86)

    foley = add_hall_reverb(foley, wet=0.15)

    tail = int(0.9 * SR)
    ramp = np.linspace(1.0, 0.0, tail, dtype=np.float32)[:, None]
    music[-tail:] *= ramp
    foley[-tail:] *= ramp
    return music, foley


def main():
    raw = json.loads((AUDIO_DIR / "durations.json").read_text(encoding="utf-8"))
    lines, subtitles, inputs, filters, labels = [], [], [], [], []
    cursor = 0.14  # 冷启动几乎 0 等待开口！

    for idx, item in enumerate(raw):
        lid = item["id"]
        trim = AUDIO_DIR / f"{lid}_trim.wav"
        subprocess.run([
            FFMPEG, "-y", "-i", str(AUDIO_DIR / f"{lid}.mp3"),
            "-af", "silenceremove=start_periods=1:start_duration=0.015:start_threshold=-44dB:"
                   "stop_periods=-1:stop_duration=0.12:stop_threshold=-44dB",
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
            rec = {"id": f"{lid}_{k+1}", "line_id": lid,
                   "start": round(s0, 3), "end": round(s1, 3), "text": s["text"], "hl": s["hl"]}
            subtitles.append(rec)
            srecs.append(rec)

        lines.append({"id": lid, "start": st, "end": ed, "duration": dur, "text": item["tts"], "subs": srecs})
        print(f"  [{lid}] {st:6.2f}s -> {ed:6.2f}s ({dur:.2f}s) | {item['tts']}")
        delay = int(round(st * 1000))
        inputs += ["-i", str(trim)]
        filters.append(f"[{idx}:a]adelay={delay}|{delay}[v{idx}]")
        labels.append(f"[v{idx}]")
        cursor = ed + GAPS[lid]

    total = round(cursor, 2)
    L = {l["id"]: l for l in lines}

    # 精确计算全部 12 镜快剪切换点与重音卡点！
    m_s, m_e = L["F03"]["subs"][1]["start"], L["F03"]["subs"][1]["end"]
    montage_ticks = [round(m_s + (m_e - m_s) * f, 3) for f in (0.04, 0.28, 0.54, 0.78)]

    h_s, h_e = L["F05"]["subs"][0]["start"], L["F05"]["subs"][0]["end"]
    hammer_ticks = [round(h_s + (h_e - h_s) * f, 3) for f in (0.16, 0.48, 0.78)]

    cues = {
        "total_duration": total,
        "lost_slam_t": round(L["F01"]["subs"][1]["start"] + 0.08, 3),
        "ch_sil0": round(L["F01"]["end"] + 0.04, 3),
        "chapter_t": round(L["F02"]["start"] - 0.06, 3),
        "montage_start_t": round(L["F03"]["start"] - 0.04, 3),
        "montage_ticks": montage_ticks,
        "zoom_out_t": round(L["F04"]["start"] - 0.04, 3),
        "illusion_t": round(L["F04"]["subs"][0]["end"] - 0.26, 3),
        "hammer_start_t": round(L["F05"]["start"] - 0.04, 3),
        "hammer_ticks": hammer_ticks,
        "rock_slam_t": round(L["F05"]["subs"][1]["start"] + 0.04, 3),
        "scissors_build_t": round(L["F06"]["start"] - 0.05, 3),
        "scissor_slam_t": round(L["F06"]["subs"][1]["start"] + 0.16, 3),
        "whip_dossier_t": round(L["F07"]["start"] - 0.08, 3),
        "stamp2_t": round(L["F07"]["subs"][1]["end"] - 0.48, 3),
    }

    meta = {"total_duration": total, "cues": cues, "lines": lines, "subtitles": subtitles}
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
        "-af", "highpass=f=80,equalizer=f=3200:t=q:w=1.2:g=2.0,acompressor=threshold=-17dB:ratio=2.8:attack=5:release=70,loudnorm=I=-14.5:TP=-1.5:LRA=8",
        "-ar", str(SR), "-ac", "2", "-t", str(total), str(voice_norm)
    ], check=True, stderr=subprocess.DEVNULL)

    v_arr = read_wav(voice_norm)
    m_arr, f_arr = build_score_and_foley(total, cues)
    m_duck = duck_music(m_arr, v_arr)
    n = min(len(v_arr), len(m_duck), len(f_arr))
    pre = np.tanh((v_arr[:n] * 0.98 + m_duck[:n] * 0.82 + f_arr[:n] * 0.88) * 1.06) * 0.95

    pre_wav, master_wav = AUDIO_DIR / "premaster.wav", AUDIO_DIR / "master_audio_48k.wav"
    write_wav(pre_wav, pre)
    subprocess.run([FFMPEG, "-y", "-i", str(pre_wav), "-af", "loudnorm=I=-14:TP=-1.0:LRA=8",
                    "-ar", str(SR), "-ac", "2", "-t", str(total), str(master_wav)],
                   check=True, stderr=subprocess.DEVNULL)
    print(f"\n🎉 V5 High-Velocity Audio Master ready: {total:.2f}s (12 cuts, average {total/12:.2f}s/cut!)")


if __name__ == "__main__":
    main()
