# V6 轻底座新片模板（Thin Pipeline · Unconstrained Visuals）

薄管道、不锁审美：工程复用（60fps BT.709 渲染、弹性配音同步、自动删重复母版、60fps 剪映导出、`v2` 版本与画圈审片），每期 `src/index.html` 视觉完全自由手写。

## 3 步开新片

1. **建目录并初始化 `v2`**：
   ```bash
   cp -R templates/v6-thin-pipeline ./51-<topic>
   cd ./51-<topic> && v2 init
   ```
2. **写讲稿、配音与专属视觉**：
   - 在 `src/script_lines.json`（或 `scripts/synthesize_voice.py`）写讲稿，运行 `python3 scripts/synthesize_voice.py`（自动读取 `~/.config/finn-video/.env`）；
   - 生成 `src/timeline_meta.json`、`src/timeline.js`、`src/subtitles.json` 与 `assets/generated/master_audio_48k.wav`；
   - 在 `src/index.html` 引入 `./canvas-kit.js`（提供 `Kit.at()` 弹性配音同步、`Kit.createTxt()` 防阴影残影与文字碰撞检测、`Kit.motionBlur()`、`Kit.bakeGrain()`），自由编写本期专属画面。
3. **渲染、画圈审片与导出剪映**：
   ```bash
   node scripts/render.mjs        # 60fps BT.709 直出 out/*.mp4 并自动清理 master_clean.mp4
   v2 diff                        # 浏览器并排对比与红圈批注，改完用 v2 save --resolves 销号
   python3 scripts/export_draft.py # 自动识别 60fps 注入剪映 Pro 置顶草稿
   ```
