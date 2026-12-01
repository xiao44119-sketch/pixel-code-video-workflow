#!/usr/bin/env python3
"""
Fish Audio TTS —— 《Vibe知识大赏｜为什么都在约 Coffee Chat？一场对话的底层逻辑》
18 句客观深度科普讲稿（Coffee Chat 本质 × 弱连接 × 暗知识 × Deep Talk 脑间同步），记录真实时长 -> audio_fish/durations.json
"""
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request

API_KEY = os.environ.get("FISH_AUDIO_API_KEY", "").strip()
VOICE_ID = os.environ.get("FISH_AUDIO_VOICE_ID", "db0639bd49fd407e9845829ee044cfa4")
API_URL = "https://api.fish.audio/v1/tts"
FFMPEG = (
    os.environ.get("FFMPEG_BIN")
    or shutil.which("ffmpeg")
    or (os.path.expanduser("~/.local/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.local/bin/ffmpeg")) else None)
    or "ffmpeg"
)

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(WORK_DIR, "audio_fish")
os.makedirs(OUT_DIR, exist_ok=True)

LINES = [
    # Stage 1 · 0-3s 反常识钩子 & 祛魅：Coffee Chat 到底是什么？
    {"id": "S01", "stage": 1,
     "tts": "很多人一听 Coffee Chat，第一反应就是职场精英端着咖啡装腔作势，或者硬着头皮换名片、拉关系。",
     "subs": [("很多人一听 Coffee Chat，第一反应就是装腔作势，", "Coffee Chat"),
              ("或者硬着头皮换名片、拉关系。", "拉关系")]},
    {"id": "S02", "stage": 1,
     "tts": "其实恰恰相反。它本质上是一种低成本、无压力的一对一非正式对话：用一杯咖啡、三四十分钟的时间，和陌生人或跨界前辈坐下来，纯粹地交换彼此的视野。",
     "subs": [("它本质上是低成本、无压力的一对一非正式对话：", "一对一非正式对话"),
              ("用一杯咖啡的三四十分钟，纯粹地交换彼此的视野。", "交换彼此的视野")]},

    # Stage 2 · 社会学底层：弱连接理论（Granovetter 1973）
    {"id": "S03", "stage": 2,
     "tts": "为什么这种看似随意的聊天，往往比闷头刷几百篇干货更有用？社会学家格兰诺维特早就给出了答案：弱连接的力量。",
     "subs": [("为什么看似随意的聊天，比刷几百篇干货更有用？", "更有用"),
              ("社会学家格兰诺维特给出了答案：弱连接的力量。", "弱连接的力量")]},
    {"id": "S04", "stage": 2,
     "tts": "我们身边的家人、死党和同组同事，属于强连接。大家看一样的新闻、在同一个圈子里打转，信息高度重合，很难长出真正的新变量。",
     "subs": [("身边的家人、死党和同事属于强连接，信息高度重合，", "强连接"),
              ("在同一个圈子里打转，很难长出真正的新变量。", "新变量")]},
    {"id": "S05", "stage": 2,
     "tts": "而一个陌生行业、或者比你早走几步的弱连接，就像在两座孤岛之间搭起一座桥。真正打破认知茧房的新机会和新思路，绝大多数都是顺着这座桥传过来的。",
     "subs": [("一个跨界或早走几步的弱连接，就像孤岛之间的一座桥。", "一座桥"),
              ("打破认知茧房的新机会和新思路，大多顺着这座桥传来。", "打破认知茧房")]},

    # Stage 3 · 信息物理学：公开显性知识 vs 未脱敏暗知识（Polanyi 1958）
    {"id": "S06", "stage": 3,
     "tts": "更关键的是信息的纯度。互联网上绝大多数文章、演讲和采访，都是经过公关脱敏和事后美化的显性知识，听起来正确，却往往切不到痛处。",
     "subs": [("网上大多数文章和演讲，都是公关脱敏后的显性知识，", "公关脱敏"),
              ("听起来永远正确，却往往切不到痛处。", "显性知识")]},
    {"id": "S07", "stage": 3,
     "tts": "哲学家波兰尼把真正稀缺的经验称为暗知识。那些在十字路口犹豫的真实体感、踩过的隐蔽坑位、以及说不清道不明的行业直觉，很难被写进书里。",
     "subs": [("波兰尼把真正稀缺的经验称为暗知识：", "暗知识"),
              ("十字路口的真实体感、隐蔽坑位和行业直觉，很难写进书里。", "真实体感")]},
    {"id": "S08", "stage": 3,
     "tts": "只有在没有镜头、没有录音、面对面喝着咖啡的松弛场域里，这些未脱敏的一手经验，才会自然地流淌出来。",
     "subs": [("只有在没有镜头、面对面喝咖啡的松弛场域里，", "松弛场域"),
              ("这些未脱敏的一手经验，才会自然地流淌出来。", "未脱敏")]},

    # Stage 4 · 深度跃迁：从 Coffee Chat 到 Deep Talk 的三层水位
    {"id": "S09", "stage": 4,
     "tts": "但一杯咖啡的真正魔力，往往发生在二十分钟之后。当对话从表层的寒暄，自然滑向了 Deep Talk，也就是深度对话。",
     "subs": [("一杯咖啡的真正魔力，往往发生在二十分钟之后：", "二十分钟之后"),
              ("当对话从表层寒暄，自然滑向 Deep Talk 深度对话。", "Deep Talk")]},
    {"id": "S10", "stage": 4,
     "tts": "一场好聊的对话通常有三层水位。第一层交换头衔和近况，双方还穿着社交盔甲；第二层开始聊手头真正在做的事和真实困惑，防备慢慢卸下。",
     "subs": [("第一层交换头衔和近况，双方还穿着社交盔甲；", "社交盔甲"),
              ("第二层聊真正在做的事和困惑，防备慢慢卸下。", "真实困惑")]},
    {"id": "S11", "stage": 4,
     "tts": "到了第三层 Deep Talk，话题会从具体技巧，升维到彼此的判断逻辑、人生取舍、甚至理想的生活方式。神经科学把这种状态叫脑间同步，两套独立的思维波形，在这一刻真正锁频共振。",
     "subs": [("到了第三层，话题升维到判断逻辑、人生取舍与生活方式。", "判断逻辑"),
              ("神经科学称这种状态为脑间同步：两套思维波形锁频共振。", "脑间同步")]},

    # Stage 5 · Deep Talk 的终极价值：互相校准人生认知地图
    {"id": "S12", "stage": 5,
     "tts": "这种深度交流最迷人的价值，不是听谁灌输几条成功法则，而是互相借用对方的认知地图。",
     "subs": [("深度交流最迷人的价值，不是听谁灌输成功法则，", "成功法则"),
              ("而是互相借用对方的认知地图。", "认知地图")]},
    {"id": "S13", "stage": 5,
     "tts": "站在当下的位置往前看，未来三五年往往是一片迷雾；而对面那个在不同赛道、或提前走过类似路口的人，他身上带着已经走通的等高线。",
     "subs": [("站在当下往前看，未来三五年往往是一片迷雾；", "一片迷雾"),
              ("而提前走过类似路口的人，带着已经走通的等高线。", "等高线")]},
    {"id": "S14", "stage": 5,
     "tts": "他的一句真实复盘，能帮你把远处的暗礁提前点亮，对盲目焦虑瞬间祛魅；同时，你身上新鲜的一线视角，也能照亮他的盲区。这从来不是单向索取，而是双向校准。",
     "subs": [("他的一句真实复盘，帮你点亮暗礁、对焦虑瞬间祛魅；", "瞬间祛魅"),
              ("你新鲜的一线视角也能照亮他的盲区，这叫双向校准。", "双向校准")]},

    # Stage 6 · 普通人怎么聊出高质量 Coffee Chat？三条反功利实操原则
    {"id": "S15", "stage": 6,
     "tts": "那普通人怎么才能把 Coffee Chat 聊透，而不是变成局促的尬聊？记住三条最实在的原则。",
     "subs": [("普通人怎么把 Coffee Chat 聊透，而不是变成尬聊？", "聊透"),
              ("记住三条最实在的反功利原则。", "三条")]},
    {"id": "S16", "stage": 6,
     "tts": "第一，带着具体而真诚的问题去，别问空洞宏大的套话，好问题本身就是最好的入场券。第二，先交出你自己的观察和思考，把单向请教变成平等的视野交换。",
     "subs": [("一，带着具体而真诚的问题去，好问题是最好的入场券。", "好问题"),
              ("二，先交出你的观察与思考，变成平等的视野交换。", "平等的视野交换")]},
    {"id": "S17", "stage": 6,
     "tts": "第三，把时间克制在三四十分钟，在聊得最尽兴时体面收尾。好的链接，永远留一点意犹未尽的余温。",
     "subs": [("三，把时间克制在三四十分钟，在最尽兴时体面收尾。", "三四十分钟"),
              ("好的链接，永远留一点意犹未尽的余温。", "意犹未尽")]},

    # Stage 7 · 温暖金句回收
    {"id": "S18", "stage": 7,
     "tts": "信息大爆炸的时代，我们从不缺标准答案，缺的是能帮你看清世界的真实参照系。下次遇到让你好奇的人，不妨大大方方，约一杯咖啡。",
     "subs": [("信息大爆炸的时代，我们从不缺标准答案，", "标准答案"),
              ("缺的是看清世界的真实参照系。下次遇到好奇的人，约一杯咖啡。", "真实参照系")]},
]


def tts(text, out_mp3, speed=1.06, retry=3):
    if not API_KEY:
        raise RuntimeError("Missing FISH_AUDIO_API_KEY env var")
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
                if len(data) < 1000:
                    raise RuntimeError(f"tiny audio {len(data)}B")
                with open(out_mp3, "wb") as f:
                    f.write(data)
                return len(data)
        except Exception as e:
            last = e
            print(f"  [retry {attempt+1}] {e}")
            time.sleep(1.5)
    raise RuntimeError(f"TTS failed: {last}")


def trim_and_measure(mp3_path, wav_path):
    cmd = [
        FFMPEG, "-y", "-i", mp3_path,
        "-af", "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,"
               "areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,areverse,"
               "highpass=f=75,aresample=48000",
        "-ac", "2", "-c:a", "pcm_s16le", wav_path
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    res = subprocess.run([FFMPEG, "-i", wav_path, "-f", "null", "-"], stderr=subprocess.PIPE, text=True)
    dur = 0.0
    for line in res.stderr.splitlines():
        m = re.search(r"time=(\d+):(\d+):(\d+\.\d+)", line)
        if m:
            h, mi, s = m.groups()
            dur = int(h) * 3600 + int(mi) * 60 + float(s)
    return round(dur, 3)


def main():
    results = []
    total = 0.0
    for item in LINES:
        lid = item["id"]
        mp3 = os.path.join(OUT_DIR, f"{lid}.mp3")
        wav = os.path.join(OUT_DIR, f"{lid}.wav")
        if os.path.exists(wav) and os.path.getsize(wav) > 10000:
            res = subprocess.run([FFMPEG, "-i", wav, "-f", "null", "-"], stderr=subprocess.PIPE, text=True)
            dur = 0.0
            for line in res.stderr.splitlines():
                m = re.search(r"time=(\d+):(\d+):(\d+\.\d+)", line)
                if m:
                    h, mi, s = m.groups()
                    dur = round(int(h) * 3600 + int(mi) * 60 + float(s), 3)
            print(f"[SKIP] {lid}: {dur:.3f}s")
        else:
            sz = tts(item["tts"], mp3)
            dur = trim_and_measure(mp3, wav)
            print(f"[OK]   {lid}: {dur:.3f}s ({sz/1024:.1f}KB)")
            time.sleep(0.25)
        total += dur
        results.append({**item, "duration": dur, "wav": f"{lid}.wav"})

    out_json = os.path.join(OUT_DIR, "durations.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"\n✅ All {len(results)} Coffee Chat lines synthesized! Pure voice={total:.2f}s -> {out_json}")


if __name__ == "__main__":
    main()
