#!/usr/bin/env python3
"""
V6 Fish Audio TTS Synthesis — reads credentials from env or ~/.config/finn-video/.env.
Writes trimmed 48kHz stereo WAVs to assets/generated/audio/ and src/durations.json.
"""
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "assets/generated/audio"
SRC_DIR = ROOT / "src"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
SRC_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG = (
    os.environ.get("FFMPEG_BIN")
    or shutil.which("ffmpeg")
    or (str(Path.home() / ".local/bin/ffmpeg") if (Path.home() / ".local/bin/ffmpeg").exists() else None)
    or "ffmpeg"
)
API_URL = "https://api.fish.audio/v1/tts"


def load_env(key: str, default: str = "") -> str:
    val = os.environ.get(key, "").strip()
    if val:
        return val
    env_file = Path.home() / ".config/finn-video/.env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and line.startswith(f"{key}="):
                return line.split("=", 1)[1].strip().strip("\"'")
    return default


API_KEY = load_env("FISH_AUDIO_API_KEY")
VOICE_ID = load_env("FISH_AUDIO_VOICE_ID", "db0639bd49fd407e9845829ee044cfa4")

# Replace LINES with this episode's script, or load from src/script_lines.json if present.
LINES = [
    {"id": "S01", "stage": 1,
     "tts": "请先在 script_lines.json 或此处填入本期讲稿。",
     "subs": [("请先填入本期讲稿。", "讲稿")]},
]


def tts(text: str, out_mp3: Path, speed: float = 1.06, retry: int = 3) -> int:
    if not API_KEY:
        raise RuntimeError("Missing FISH_AUDIO_API_KEY in env or ~/.config/finn-video/.env")
    body = {
        "text": text,
        "reference_id": VOICE_ID,
        "format": "mp3",
        "mp3_bitrate": 192,
        "latency": "normal",
        "normalize": True,
    }
    if speed:
        body["prosody"] = {"speed": speed, "volume": 0}
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json", "model": "s2.1-pro-free"},
    )
    last = None
    for attempt in range(retry):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
                if len(data) < 1000:
                    raise RuntimeError(f"tiny audio {len(data)}B")
                out_mp3.write_bytes(data)
                return len(data)
        except Exception as e:
            last = e
            print(f"  [retry {attempt+1}] {e}")
            time.sleep(1.5)
    raise RuntimeError(f"TTS failed: {last}")


def trim_and_measure(mp3_path: Path, wav_path: Path) -> float:
    subprocess.run([
        FFMPEG, "-y", "-i", str(mp3_path),
        "-af", "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,"
               "areverse,silenceremove=start_periods=1:start_duration=0.02:start_threshold=-42dB,areverse,"
               "highpass=f=75,aresample=48000",
        "-ac", "2", "-c:a", "pcm_s16le", str(wav_path),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return measure_wav(wav_path)


def measure_wav(wav_path: Path) -> float:
    res = subprocess.run([FFMPEG, "-i", str(wav_path), "-f", "null", "-"], stderr=subprocess.PIPE, text=True)
    dur = 0.0
    for line in res.stderr.splitlines():
        m = re.search(r"time=(\d+):(\d+):(\d+\.\d+)", line)
        if m:
            h, mi, s = m.groups()
            dur = int(h) * 3600 + int(mi) * 60 + float(s)
    return round(dur, 3)


def main():
    script_json = SRC_DIR / "script_lines.json"
    lines = json.loads(script_json.read_text(encoding="utf-8")) if script_json.exists() else LINES
    results, total = [], 0.0
    for item in lines:
        lid = item["id"]
        mp3 = AUDIO_DIR / f"{lid}.mp3"
        wav = AUDIO_DIR / f"{lid}.wav"
        if wav.exists() and wav.stat().st_size > 10000:
            dur = measure_wav(wav)
            print(f"[SKIP] {lid}: {dur:.3f}s")
        else:
            sz = tts(item["tts"], mp3, speed=item.get("speed", 1.06))
            dur = trim_and_measure(mp3, wav)
            print(f"[OK]   {lid}: {dur:.3f}s ({sz/1024:.1f}KB)")
            time.sleep(0.25)
        total += dur
        results.append({**item, "duration": dur, "wav": f"{lid}.wav"})

    out_json = SRC_DIR / "durations.json"
    out_json.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"✅ All {len(results)} lines synthesized! Pure voice={total:.2f}s -> {out_json}")


if __name__ == "__main__":
    main()
