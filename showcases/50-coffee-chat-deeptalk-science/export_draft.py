#!/usr/bin/env python3
"""
导出《Vibe知识大赏_为什么都在约CoffeeChat_DeepTalk的价值_骁清Finn》至剪映 Pro 草稿箱
(1920x1080 60fps Clean Feed + 16:9 博物馆级 3D 封面 + 36 条独立双色高亮字幕轨 + 置顶第 0 位)
"""
import json, os, subprocess, sys, time
from pathlib import Path

JIANYING_SCRIPTS = os.environ.get(
    "JIANYING_SKILL_SCRIPTS",
    os.path.expanduser("~/.gemini/config/skills/jianying-draft-export/scripts"),
)
sys.path.insert(0, JIANYING_SCRIPTS)
from draft_builder import JianyingDraft

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
FINAL_VIDEO = os.path.join(WORK_DIR, "Vibe知识大赏_为什么都在约CoffeeChat_DeepTalk的价值_骁清Finn.mp4")
COVER_PATH = os.path.join(WORK_DIR, "cover_16x9_v2_pro.png")
SUB_PATH = os.path.join(WORK_DIR, "subtitles.json")


def main():
    subtitles = json.loads(Path(SUB_PATH).read_text(encoding="utf-8"))
    subprocess.run(["killall", "-9", "VideoFusion"], stderr=subprocess.DEVNULL)
    subprocess.run(["killall", "-9", "VideoFusion-macOS"], stderr=subprocess.DEVNULL)
    subprocess.run(["killall", "-9", "VideoFusion-macOSTrayHelper"], stderr=subprocess.DEVNULL)
    time.sleep(0.8)

    draft_name = "Vibe知识大赏_为什么都在约CoffeeChat_DeepTalk的价值_骁清Finn"
    draft = JianyingDraft(name=draft_name, width=1920, height=1080)
    draft.set_video(FINAL_VIDEO)
    draft.set_cover(COVER_PATH)
    for sub in subtitles:
        draft.add_subtitle(text=sub["text"], start_sec=sub["start"], end_sec=sub["end"], highlight=sub.get("hl", ""))

    draft_folder = draft.save_and_inject(open_app=False)
    draft_root = Path(os.path.expanduser("~/Movies/JianyingPro/User Data/Projects/com.lveditor.draft"))
    root_meta_file = draft_root / "root_meta_info.json"
    if root_meta_file.exists():
        data = json.loads(root_meta_file.read_text(encoding="utf-8"))
        store = data.get("all_draft_store", [])
        target_item, new_store = None, []
        for it in store:
            if it.get("draft_name") == draft_name:
                target_item = it
            else:
                new_store.append(it)
        now_us = int(time.time() * 1_000_000)
        if target_item:
            target_item["tm_draft_create"] = now_us
            target_item["tm_draft_modified"] = now_us
            new_store.insert(0, target_item)
            data["all_draft_store"] = new_store
            data["draft_ids"] = len(new_store)
            root_meta_file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            print(f"✓ 草稿已置顶至 root_meta_info 第 0 位: {draft_name}")

    subprocess.run(["open", "-a", "/Applications/VideoFusion-macOS.app"])
    print(f"✅ Coffee Chat & Deep Talk 科普草稿已注入剪映 Pro: {draft_folder}")


if __name__ == "__main__":
    main()
