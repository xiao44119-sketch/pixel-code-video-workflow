# V6.6 轻底座新片模板（Studio BGM · Chief-Editor Cut · Unconstrained Visuals）

薄管道、不锁审美：工程复用（60fps BT.709 渲染、弹性配音同步、三乐章真实原声配乐、总剪辑质检、`v2` 画圈审片、60fps 剪映导出），每期 `src/index.html` 视觉完全自由手写。

## 5 步开新片（V6.6 工业闭环）

1. **建目录并初始化 `v2`**：
   ```bash
   cp -R templates/v6-thin-pipeline ./53-<topic>
   cd ./53-<topic> && v2 init
   ```
2. **写讲稿与合成 48kHz 配音**：
   - 在 `src/script_lines.json` 写讲稿，运行 `python3 scripts/synthesize_voice.py`（自动读取 `~/.config/finn-video/.env` 或 `FISH_AUDIO_API_KEY`）；
   - 输出 `assets/generated/audio/*.wav` 与 `src/durations.json`。
3. **选曲与多乐章母带混音**：
   - 扫描并声学指纹筛选本地/剪映曲库（支持导出 12s 试听片段 & 查看 4s 能量曲线）：
     ```bash
     python3 scripts/bgm_scout.py --top 12 --slice 6
     python3 scripts/bgm_scout.py --profile assets/imported/bgm/<track>.mp3
     ```
   - 参考 `src/audio_plan.example.json` 编写 `src/audio_plan.json`（定义分幕章节、真空黑屏静音、三乐章配乐切换与物理拟音），生成时间线与 `-14 LUFS` 音频母带并导出 3 段听感检查样本：
     ```bash
     python3 scripts/mix_score.py --audition
     ```
4. **编写视觉并执行总剪辑关键帧质检**：
   - 在 `src/index.html` 引入 `./canvas-kit.js`（新增 `Kit.inBlackout()` / `Kit.activeStage()` / `Kit.cutFlash()` / `Kit.impactShake()` / `Kit.stepIndex()` 剪切原语 + `Kit.at()` / `Kit.span()` + `Kit.createTxt()` 碰撞检测）；
   - 运行统一质检（Clean Feed `Y<865` 防护 + 黑屏纯度 `meanLuma<=12` + `>9s` 长镜头提醒）：
     ```bash
     node scripts/test_shots.mjs --strict
     ```
5. **渲染、画圈审片与导出剪映**：
   ```bash
   node scripts/render.mjs         # 60fps BT.709 直出 out/*.mp4 并自动清理 master_clean.mp4
   v2 diff                         # 浏览器并排对比与红圈批注，改完用 v2 save --resolves 销号
   python3 scripts/export_draft.py # 自动识别 60fps 注入剪映 Pro 置顶草稿
   ```
