#!/usr/bin/env python3
"""
Fish Audio TTS —— V5 巫师财经级高能快剪开场样片（~21s · 12 镜极速剪刀差）
语速提升至 1.13x，短句高密度断句，专为 0.05s~0.12s 极紧气口与重音砸屏设计！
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

WORK_DIR = "/Users/mlx/Desktop/IP/code-video-works/48-v5-fast-cut-scissors-demo"
OUT_DIR = os.path.join(WORK_DIR, "audio_fish")
os.makedirs(OUT_DIR, exist_ok=True)

LINES = [
    {"id": "F01", "tts": "能上X的年轻人，视野领先了一个版本，却普遍更迷茫了。",
     "subs": [("能上X的年轻人，视野领先了一个版本，", "领先了一个版本"),
              ("却普遍更迷茫了。", "更迷茫了")]},
    {"id": "F02", "tts": "这就是：高认知，低收入陷阱。",
     "subs": [("这就是：高认知，低收入陷阱。", "高认知，低收入陷阱")]},
    {"id": "F03", "tts": "算法每秒都在往你眼里灌：暴富神话、同辈高光、华尔街播客、马斯克直播。",
     "subs": [("算法每秒都在往你眼里灌：", "往你眼里灌"),
              ("暴富神话、同辈高光、华尔街播客、马斯克直播。", "暴富神话")]},
    {"id": "F04", "tts": "一转眼就产生一种错觉：我已经和全球前沿同步了。",
     "subs": [("一转眼就产生一种错觉：", "错觉"),
              ("我已经和全球前沿同步了。", "全球前沿同步")]},
    {"id": "F05", "tts": "可你的工资、你的工作、你的机会，纹丝不动！",
     "subs": [("可你的工资、你的工作、你的机会，", "工资"),
              ("纹丝不动！", "纹丝不动")]},
    {"id": "F06", "tts": "认知一路狂飙，现实死死卡住。这道剪刀差，就是焦虑本身。",
     "subs": [("认知一路狂飙，现实死死卡住。", "死死卡住"),
              ("这道剪刀差，就是焦虑本身。", "剪刀差")]},
    {"id": "F07", "tts": "而真正把你推进坑里的，是网上无处不在的：结果偷渡。",
     "subs": [("而真正把你推进坑里的，", "推进坑里"),
              ("是网上无处不在的：结果偷渡。", "结果偷渡")]},
]


def tts(text, out_mp3, speed=1.13, retry=3):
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
                raise RuntimeError(f"tiny response {len(data)}B")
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
    speed = 1.13
    for item in LINES:
        mp3 = os.path.join(OUT_DIR, f"{item['id']}.mp3")
        if not (os.path.exists(mp3) and os.path.getsize(mp3) > 1800):
            try:
                tts(item["tts"], mp3, speed)
            except Exception as e:
                print(f"[{item['id']}] speed prosody fallback ({e})")
                speed = None
                tts(item["tts"], mp3, None)
        d = get_dur(mp3)
        total += d
        out.append({"id": item["id"], "tts": item["tts"], "duration": d,
                    "subs": [{"text": t, "hl": h} for t, h in item["subs"]]})
        print(f"  {item['id']}  {d:5.2f}s  {item['tts']}")
    with open(os.path.join(OUT_DIR, "durations.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\n🎉 V5 Fast-Cut Voice ready: {len(out)} lines, raw {total:.2f}s")


if __name__ == "__main__":
    main()
