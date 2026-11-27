#!/usr/bin/env python3
"""
Fish Audio TTS —— 《Vibe知识大赏｜为什么你滑雪换刃总卡刃？》
18 句单板滑雪物理科普讲稿（90s 单一视觉母题连续变形推演），记录真实时长 -> audio_fish/durations.json
"""
import json
import os
import re
import subprocess
import time
import urllib.request

API_KEY = os.environ.get("FISH_AUDIO_API_KEY", "")
VOICE_ID = "db0639bd49fd407e9845829ee044cfa4"
API_URL = "https://api.fish.audio/v1/tts"
FFMPEG = "/Users/mlx/Desktop/IP/finn-video-v2/.tools/imageio_ffmpeg/binaries/ffmpeg-macos-aarch64-v7.1"

WORK_DIR = "/Users/mlx/Desktop/IP/code-video-works/49-snowboard-edge-catch-physics"
OUT_DIR = os.path.join(WORK_DIR, "audio_fish")
os.makedirs(OUT_DIR, exist_ok=True)

LINES = [
    # Stage 1 · 0-3s 反常识钩子
    {"id": "S01", "stage": 1,
     "tts": "滑雪换刃总卡刃，一秒把你拍在雪地上，真不是你平衡感差，也不是你胆子小。",
     "subs": [("滑雪换刃总卡刃，一秒把你拍在雪地上，", "总卡刃"),
              ("真不是你平衡感差，也不是你胆子小。", "平衡感差")]},
    {"id": "S02", "stage": 1,
     "tts": "今天用一套物理模型，两分钟让你彻底看懂：卡刃到底怎么发生的，以及怎么一秒变丝滑走刃。",
     "subs": [("今天用一套物理模型，两分钟让你彻底看懂：", "物理模型"),
              ("卡刃到底怎么发生的，以及怎么一秒变丝滑走刃。", "丝滑走刃")]},

    # Stage 2 · 建立坐标系（山上刃 vs 山下刃）
    {"id": "S03", "stage": 2,
     "tts": "先建立最底层的坐标系：只要你在斜坡上滑行，雪板的两条钢刃，就天然分出了生死。",
     "subs": [("先建立最底层的坐标系：", "坐标系"),
              ("只要你在斜坡上滑行，雪板的两条钢刃就天然分出了生死。", "两条钢刃")]},
    {"id": "S04", "stage": 2,
     "tts": "靠山坡上方这一侧，叫山上刃，负责切进雪里承重和刹车；靠下方这一侧，叫山下刃，滑行时必须老老实实抬离雪面。",
     "subs": [("靠山坡上方这一侧，叫山上刃，负责切进雪里承重和刹车；", "山上刃"),
              ("靠下方这一侧，叫山下刃，滑行时必须老老实实抬离雪面。", "山下刃")]},

    # Stage 3 · 卡刃的真实物理（力矩杠杆 τ = F·h）
    {"id": "S05", "stage": 3,
     "tts": "那卡刃是怎么一瞬间发生的？当你横着推坡，或者换刃心慌放平雪板时，你的速度依然朝着山下冲。",
     "subs": [("那卡刃是怎么一瞬间发生的？", "一瞬间发生"),
              ("当你横着推坡，或者换刃心慌放平雪板时，速度依然朝着山下冲。", "朝着山下冲")]},
    {"id": "S06", "stage": 3,
     "tts": "一旦山下刃不小心擦到雪面，金属钢刃就会瞬间像铁锹一样扎进雪堆，给板底施加一个巨大的反向阻力 F。",
     "subs": [("一旦山下刃不小心擦到雪面，", "山下刃"),
              ("钢刃就会像铁锹一样扎进雪堆，产生巨大的反向阻力 F。", "反向阻力 F")]},
    {"id": "S07", "stage": 3,
     "tts": "可你的重心还在板子上方一米处往前冲！下停、上冲，形成剧烈的翻转力矩，山下刃瞬间变成一根绊脚石，把你像甩鞭子一样拍飞。",
     "subs": [("可你的重心还在板子上方一米处往前冲！", "重心"),
              ("下停、上冲，形成剧烈的翻转力矩，", "翻转力矩"),
              ("山下刃瞬间变成绊脚石，把你像甩鞭子一样拍飞。", "拍飞")]},

    # Stage 4 · 侧切半径与走刃刻滑公式 R = R_sc · cos(θ)
    {"id": "S08", "stage": 4,
     "tts": "那为什么高手换刃不仅不卡，还能划出像圆规一样的走刃弧线？秘密藏在雪板的形状里。",
     "subs": [("那为什么高手不仅不卡，还能划出圆规一样的走刃弧线？", "走刃弧线"),
              ("秘密藏在雪板的形状里。", "雪板的形状")]},
    {"id": "S09", "stage": 4,
     "tts": "低头看，单板并不是长方形，而是中间收腰的沙漏形。这条凹弧线的半径，叫侧切半径，全地域雪板一般在八米左右。",
     "subs": [("单板并不是长方形，而是中间收腰的沙漏形。", "沙漏形"),
              ("这条凹弧线的半径，叫侧切半径，一般在八米左右。", "侧切半径")]},
    {"id": "S10", "stage": 4,
     "tts": "当你把雪板立起来，立刃角越大，实际转弯半径就等于侧切半径乘以余弦值。立到六十度，半径直接缩成一半，雪板会自己带着你转弯。",
     "subs": [("立刃角越大，实际转弯半径就等于侧切半径乘以 cos θ。", "cos θ"),
              ("立到六十度，转弯半径直接缩成一半，雪板会自己带着你转弯。", "缩成一半")]},

    # Stage 5 · 滚落线与侧滑角 α → 0°
    {"id": "S11", "stage": 5,
     "tts": "懂了这两条物理，换刃不卡的核心就出来了。百分之九十的新手卡刃，都是因为板子还横着搓雪，就急着放平换刃。",
     "subs": [("百分之九十的新手卡刃，", "百分之九十"),
              ("都是因为板子还横着搓雪，就急着放平换刃。", "横着搓雪")]},
    {"id": "S12", "stage": 5,
     "tts": "此时板头和速度方向夹角极大，一放平必然铲雪。正确动作只有一个：换刃前，先用前脚把板头顺进山坡最陡的直下方向，也就是滚落线。",
     "subs": [("正确动作只有一个：换刃前，先用前脚把板头顺进滚落线。", "滚落线"),
              ("让板头先对齐山坡最陡的直下方向。", "对齐")]},
    {"id": "S13", "stage": 5,
     "tts": "当板头和你的速度矢量完全对齐，侧滑角归零。哪怕这一刻板底放平，雪板也是像刀片一样顺着雪面滑过，根本不会铲雪。",
     "subs": [("当板头和你的速度矢量完全对齐，侧滑角归零。", "侧滑角归零"),
              ("哪怕板底放平，雪板也像刀片一样滑过，根本不会铲雪。", "刀片一样滑过")]},

    # Stage 6 · 恐惧反射悖论（后仰 vs 前脚压六成）
    {"id": "S14", "stage": 6,
     "tts": "很多人一指滚落线、速度一快就心里发慌，身体本能往后脚仰。这恰恰是最致命的反直觉陷阱：重心一后仰，前脚失压，板头根本转不过来。",
     "subs": [("一加速就本能往后脚仰，恰恰是最致命的反直觉陷阱：", "反直觉陷阱"),
              ("重心一后仰，前脚失压，板头根本转不进滚落线。", "前脚失压")]},
    {"id": "S15", "stage": 6,
     "tts": "反过来，越怕越要敢把六成重心压在前脚，抢回板头控制权，顺势滑过中立区，立刻立起新刃。",
     "subs": [("越怕越要敢把六成重心压在前脚，抢回板头控制权，", "六成重心压在前脚"),
              ("顺势滑过中立区，立刻立起新刃。", "立刻立起新刃")]},

    # Stage 7 · 丝滑 S 弯 + 上雪道三条物理铁律收藏卡
    {"id": "S16", "stage": 7,
     "tts": "最后把所有物理缩成三句话，收藏起来，下次上雪道直接照着做。",
     "subs": [("最后把所有物理缩成三句话，下次上雪道直接照着做。", "三句话")]},
    {"id": "S17", "stage": 7,
     "tts": "一，对齐滚落线，横板绝不放平；二，敢给前脚压六成重心；三，过完中立位果断立起新刃，让山下刃永远悬空。",
     "subs": [("一，对齐滚落线，横板绝不放平；", "对齐滚落线"),
              ("二，敢给前脚压六成重心；", "压六成重心"),
              ("三，果断立起新刃，让山下刃永远悬空。", "山下刃永远悬空")]},
    {"id": "S18", "stage": 7,
     "tts": "滑雪从来不是跟重力对抗，而是借着山坡的物理，优雅地走完每一道弧线。",
     "subs": [("滑雪从来不是跟重力对抗，", "不是跟重力对抗"),
              ("而是借着山坡的物理，优雅地走完每一道弧线。", "优雅地走完每一道弧线")]},
]


def tts(text, out_mp3, speed=1.09, retry=3):
    body = {"text": text, "reference_id": VOICE_ID, "format": "mp3", "mp3_bitrate": 192,
            "latency": "normal", "normalize": True}
    if speed:
        body["prosody"] = {"speed": speed, "volume": 0}
    req = urllib.request.Request(API_URL, data=json.dumps(body).encode("utf-8"), headers={
        "Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json", "model": "s2.1-pro-free"})
    last = None
    for attempt in range(retry):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
            if len(data) < 1800:
                raise RuntimeError(f"tiny {len(data)}B")
            with open(out_mp3, "wb") as f:
                f.write(data)
            return len(data)
        except Exception as e:
            last = e
            print(f"  retry {attempt + 1}: {e}")
            time.sleep(1.5)
    raise RuntimeError(last)


def get_dur(p):
    res = subprocess.run([FFMPEG, "-i", p, "-f", "null", "-"], stderr=subprocess.PIPE, text=True)
    d = 0.0
    for line in res.stderr.splitlines():
        m = re.search(r"time=(\d+):(\d+):(\d+\.\d+)", line)
        if m:
            h, mi, s = m.groups()
            d = int(h) * 3600 + int(mi) * 60 + float(s)
    return round(d, 3)


def main():
    out, total = [], 0.0
    speed = 1.09
    for item in LINES:
        mp3 = os.path.join(OUT_DIR, f"{item['id']}.mp3")
        if not (os.path.exists(mp3) and os.path.getsize(mp3) > 1800):
            try:
                tts(item["tts"], mp3, speed)
            except Exception as e:
                print(f"[{item['id']}] speed fallback ({e})")
                speed = None
                tts(item["tts"], mp3, None)
        d = get_dur(mp3)
        total += d
        out.append({"id": item["id"], "stage": item["stage"], "tts": item["tts"], "duration": d,
                    "subs": [{"text": t, "hl": h} for t, h in item["subs"]]})
        print(f"  {item['id']}  {d:5.2f}s  {item['tts'][:22]}…")
    with open(os.path.join(OUT_DIR, "durations.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n🎉 Ski Physics Voice ready: {len(out)} lines, raw {total:.2f}s")


if __name__ == "__main__":
    main()
