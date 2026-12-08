#!/usr/bin/env python3
"""
V6.6 JianYing Pro Draft Exporter — reads src/timeline_meta.json and src/subtitles.json,
auto-detects native FPS (60fps) from rendered MP4, and pins the draft at index 0.
"""
import json
import os
import re
import sys
from pathlib import Path
from typing import Optional

JIANYING_SCRIPTS = os.environ.get(
    "JIANYING_SKILL_SCRIPTS",
    os.path.expanduser("~/.gemini/config/skills/jianying-draft-export/scripts"),
)
sys.path.insert(0, JIANYING_SCRIPTS)
from draft_builder import JianyingDraft, quit_jianying_cleanly

ROOT = Path(__file__).resolve().parent.parent
META_PATH = ROOT / "src/timeline_meta.json"
SUB_PATH = ROOT / "src/subtitles.json"


def find_cover(root: Path) -> Optional[Path]:
    for rel in ("assets/generated/cover_16x9.png", "assets/generated/cover_9x16.png", "assets/generated/cover.png"):
        p = root / rel
        if p.exists():
            return p
    return None


def main():
    meta = json.loads(META_PATH.read_text(encoding="utf-8"))
    raw_name = meta.get("output_name") or meta.get("title") or ROOT.name
    out_name = re.sub(r"[^\w\u4e00-\u9fff-]+", "_", raw_name)
    draft_name = meta.get("title") or out_name

    video_path = ROOT / "out" / f"{out_name}.mp4"
    if not video_path.exists():
        mp4s = sorted((ROOT / "out").glob("*.mp4"))
        if not mp4s:
            raise FileNotFoundError(f"No rendered MP4 found in {ROOT / 'out'}")
        video_path = mp4s[0]

    subtitles = json.loads(SUB_PATH.read_text(encoding="utf-8")) if SUB_PATH.exists() else []

    quit_jianying_cleanly()
    draft = JianyingDraft(
        name=draft_name,
        width=int(meta.get("width", 1920)),
        height=int(meta.get("height", 1080)),
    )
    draft.set_video(video_path)
    cover = find_cover(ROOT)
    if cover:
        draft.set_cover(cover)
    for sub in subtitles:
        draft.add_subtitle(text=sub["text"], start_sec=sub["start"], end_sec=sub["end"], highlight=sub.get("hl", ""))

    open_app = "--no-open" not in sys.argv
    draft_folder = draft.save_and_inject(open_app=open_app)
    print(f"✅ JianYing draft ready ({draft.fps}fps): {draft_folder}")


if __name__ == "__main__":
    main()
