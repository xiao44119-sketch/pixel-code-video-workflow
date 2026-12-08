# Pixel & Code-Driven Cinema Video Engine (AI 纯代码电影级视频生产引擎 · V1→V6)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Engine: Native 60fps Canvas + Metal](https://img.shields.io/badge/Engine-Native%2060fps%20Canvas%20%2B%20Metal-emerald)](docs/V4_TO_V6_CINEMA_ARCHITECTURE.md)
[![Audio: 48kHz Studio Reverb & Foley](https://img.shields.io/badge/Audio-48kHz%20Acoustic%20%2B%20Foley-gold)](docs/V4_TO_V6_CINEMA_ARCHITECTURE.md)
[![Workflow: Clean Feed + JianYing Pro](https://img.shields.io/badge/Pipeline-Clean%20Feed%20%2B%20JianYing%20Pro-coral)](docs/STORYBOARD_TUTORIAL.md)

> **告别 AI 视频的“四角 HUD 人机味”与随机抽卡漂移——用数学确定性、物理表面材质、AE 急推运动模糊与 48kHz 室内乐拟音，直接用代码编译原生 60fps 电影级知识大片。**

<p align="center">
  <img src="showcases/49-snowboard-edge-catch-physics/cover_16x9_v2_pro.jpg" alt="真 3D 透视雪坡物理网感封面" width="100%" />
</p>

---

## 🔥 V4 → V5 → V6 重大升级亮点（2026.11 更新）

详见完整架构演进手册：[**`docs/V4_TO_V6_CINEMA_ARCHITECTURE.md`**](docs/V4_TO_V6_CINEMA_ARCHITECTURE.md)

1. **V4 AE Cinema 电影质感引擎（原生 60fps · 0% 人机 HUD）**
   - 彻底清除四角时码、假进度条、无意义英文与网格杂音；
   - 预烘焙 4 种真实物理材质贴图（博物馆暖白档案纸 / 暗翡翠麻将绒面 / 粗粝玄武岩 / 阿尔卑斯压雪面），FFmpeg 后置 35mm 细微暗颗粒；
   - **AE Speed-Graph 急推急刹**（`cubic-bezier(0.84, 0, 0.16, 1)`）+ **欠阻尼弹簧物理** + **180° 快门 6× 子帧时间运动模糊**；
   - Apple Silicon **6 并发 Metal 加速渲染（~85–95 fps）**，3 分钟 11,658 帧原生 60fps 成片 2 分钟出片；
   - **48kHz 录音室声学母带**：毛毡立式钢琴（Felt Piano）+ 拉弦大提琴 + 早期反射混响 + 自动人声侧链闪避 + **0.55s 戏剧真空静默**。
2. **V5 巫师财经级高能快剪引擎（2.2s/镜）**
   - 将 38s/3 镜的慢开场压缩重构为 **26.5s/12 镜暴击节奏**：`0.04s` 冷启动刀锋撕裂、`0.28s` 真空断音 → 交响定音鼓章节重锤、`0.70s` 单反机械快门 4 连拍蒙太奇 + **136 BPM 维瓦尔第《冬》式跳弓弦乐**。
3. **`#Vibe知识大赏` 反同质化物理引擎 + 真 3D 数学曲面封面**
   - 单一视觉母题连续变形推演（如单板滑雪卡刃力矩 $\tau = F \cdot h$ 与理想走刃方程 $R = R_{\text{sc}} \cdot \cos\theta$），搭配钢刃切雪与卡刃铲雪物理拟音；
   - 彻底废除“圆角卡片框 + 胶囊标签”人机封面，采用 **全出血真 3D 透视地形网格 + 极致 8 字大标题**（原生输出 9:16 竖版 & 16:9 横版双 Retina 封面）。
4. **V6 混合电影引擎蓝图（Google Flow 实拍 × 60fps 代码 AE）**
   - 30% Google Flow（Veo）实拍电影空镜（SHA-256 增量缓存）+ 70% 代码 AE 逻辑推演与透明通道 AR 矢量叠层，经统一 LUT 调色装配为 **剪映 Pro 真 7 轨无损工程**。
5. **V6.5 轻底座工程管道与 `v2` 审片闭环（`templates/v6-thin-pipeline`，2026.12 更新）**
   - **薄管道、不锁审美**：仅抽离可复用工程底座 `src/canvas-kit.js`（`Kit.at()` / `Kit.span()` 弹性配音同步、`Kit.createTxt()` 防阴影残影与文字重叠/越界自动检测、`Kit.motionBlur()` 6× 快门、`Kit.bakeGrain()` 静态胶片颗粒），每期视觉继续 100% 独立手写；
   - **完整 `BT.709` 色彩 + 自动减负**：`render.mjs` 显式写入 `scale=in_range=pc:out_range=tv,setparams=...bt709`，彻底解决全范围发灰偏色；混音后自动清理临时无声母版；
   - **剪映 60fps 自动识别 + [`v2`](https://github.com/agentnativeinc/v2) 画圈审片**：导出器自动探测母版 60fps 并写入时间线顶层；兼容 `v2` 目录布局，支持浏览器并排对比与画面画红圈批注闭环。
6. **V6.6 真实原声三乐章配乐与总剪辑质检闭环（2026.12 升级）**
   - **真实录音室配乐海选与多乐章混音**：新增 `scripts/bgm_scout.py`（本地/剪映曲库声学指纹排序、12s 试听切片与 4s RMS 能量画像）与 `scripts/mix_score.py`（按 `audio_plan.json` 声明式编排三乐章纯器乐 BGM、`-3.8dB @ 2.1kHz` 人声中频避让 EQ、平滑 RMS 侧链闪避、10 种物理 Foley 与 `-∞ dB` 黑屏真空断音，校准至 `-14 LUFS` 并导出试听样本）；
   - **总剪辑快剪原语与三道硬质检**：`canvas-kit.js` 新增 `Kit.inBlackout()` / `Kit.activeStage()` / `Kit.cutFlash()` / `Kit.impactShake()` / `Kit.stepIndex()` 帧级硬切原语；统一 `scripts/test_shots.mjs` 自动执行 Clean Feed `Y<865` 碰撞检查、黑屏像素亮度 `meanLuma<=12` 门禁与 `>9s` 长镜头节奏审计（标杆成片见 [`showcases/52-high-agency-wizard-cinema`](showcases/52-high-agency-wizard-cinema)）。

---

## 🖼️ V4 / V5 实拍渲染静帧画廊（100% 纯代码渲染）

| V4 暖白实体纸纹 + 12 刷毛粗炭笔划除 | V4 王家卫暗翡翠玉牌 + 6× 快门运动模糊 |
| :---: | :---: |
| ![假攻略档案纸](showcases/47-high-cognition-low-income-v4/shots/B04.jpg) | ![点炮运动模糊](showcases/47-high-cognition-low-income-v4/shots/B11_dianpao.jpg) |
| **V5 巫师财经级定音鼓章节大卡** | **V5 三连断头台 + 玄武岩砸穿全场** |
| ![巫师财经章节卡](showcases/48-v5-fast-cut-scissors/shots/C03_chapter_slam.jpg) | ![纹丝不动玄武岩](showcases/48-v5-fast-cut-scissors/shots/C08_rock_slam.jpg) |
| **单板滑雪卡刃力学推演（$\tau = F \cdot h$）** | **走刃刻滑方程实时模拟器（$R = R_{\text{sc}}\cos\theta$）** |
| ![卡刃力学推演](showcases/49-snowboard-edge-catch-physics/shots/03_torque_flip.jpg) | ![走刃刻滑模拟](showcases/49-snowboard-edge-catch-physics/shots/04_carve_60deg.jpg) |
| **第 50 期《Coffee Chat》3D 脑间同步曲面封面** | **午后胡桃木咖啡馆光影 × 弱连接金桥 × Deep Talk 锁频** |
| ![Coffee Chat 3D 封面](showcases/50-coffee-chat-deeptalk-science/cover_16x9_v2_pro.jpg) | ![脑间同步与弱连接](showcases/50-coffee-chat-deeptalk-science/shots/05_st4_deeptalk.jpg) |
| **弱连接力量拓扑（Granovetter, 1973）** | **3D 认知地形等高线 × 双向校准** |
| ![弱连接金桥](showcases/50-coffee-chat-deeptalk-science/shots/03_st2_weaktie.jpg) | ![认知地图双向校准](showcases/50-coffee-chat-deeptalk-science/shots/06_st5_map.jpg) |
| **第 52 期 巫师财经风《高能动性》斩断铁链封面** | **冷启动 4 连拍 + 透明叠暗「作废」红章（38.1MB / 60fps）** |
| ![高能动性斩链封面](showcases/52-high-agency-wizard-cinema/cover_16x9.jpg) | ![冷启动作废红章](showcases/52-high-agency-wizard-cinema/shots/01_s01_stamp.jpg) |
| **AI 聚光灯：语境 × 愿景（三乐章配乐 + 帧级硬切）** | **黑金五步高能动性飞轮（口播弹性聚光推进）** |
| ![语境与愿景聚光灯](showcases/52-high-agency-wizard-cinema/shots/12_s11_spotlight.jpg) | ![五步高能动性飞轮](showcases/52-high-agency-wizard-cinema/shots/20_s20_flywheel_step3.jpg) |

---

## 🏗️ V6 融合架构拓扑（Google Flow × Code AE × JianYing Pro）

```mermaid
flowchart LR
    S["统一剧本清单 episode.json"] --> P1["Google Flow 实拍空镜 (30%)"]
    S --> P2["60fps 代码 AE 物理/数据引擎 (70%)"]
    S --> P3["48kHz 声学配乐 + 物理 Foley"]

    P1 --> C1["SHA-256 增量缓存 · 绝不重复烧额度"]
    P2 --> C2["纯代码推演 + 透明 AR 冻帧蓝图层"]
    P3 --> C3["自动侧链闪避 · -14 LUFS 母带"]

    C1 --> M["统一 Lookbook LUT + 35mm 颗粒"]
    C2 --> M
    M --> JY["剪映 Pro 多轨无损草稿 (Clean Feed + 独立双色字幕)"]
    C3 --> JY
```

---

## 📐 四大底层非谈判契约 (Non-Negotiable Contracts)

1. **视频母版纯净度契约 (Clean Feed Rule)**：代码渲染画面严禁烧录底部硬字幕，严格保留底部安全区（16:9 为 `Y=860..1040`，9:16 为底部 20%）交由剪映 Pro 独立双色字幕轨渲染。
2. **100% 确定性时间驱动 (Deterministic Timing)**：严禁 `Date.now()` 与无种子随机数，任意时刻 $t$ 均可单帧精准复现与断点重渲。
3. **强制关键帧视觉质检 (Zero-Blind-Render)**：全量 60fps 渲染前必先执行 `test_shots.mjs` 抽帧肉眼核查，杜绝阴影泄漏、字体缺字与元素越界。
4. **0 密钥硬编码安全契约**：所有 TTS / API 凭证统一走环境变量（如 `FISH_AUDIO_API_KEY`），严禁写入源码。

---

## 📁 仓库目录结构

```bash
pixel-code-video-workflow/
├── docs/
│   ├── V4_TO_V6_CINEMA_ARCHITECTURE.md  # 🆕 V4→V5→V6 电影级代码视频架构演进全书
│   ├── GROK_CODE_VIDEO_HANDOVER.md      # V1-V2 底层数学动画生产体系规范
│   ├── STORYBOARD_TUTORIAL.md           # 故事板双会话编导 SOP
│   ├── MEMORY_HANDOVER_GREEK_MYTH_SERIES.md
│   └── MEMORY_HANDOVER_HUNT_SERIES.md
├── showcases/
│   ├── 52-high-agency-wizard-cinema/   # 🆕 巫师财经风《高能动性》v2 终审版 (三乐章真实配乐 + 60fps BT.709)
│   ├── 50-coffee-chat-deeptalk-science/ # 午后咖啡馆实景 × 弱连接/暗知识/Deep Talk 脑间同步 (60fps)
│   ├── 49-snowboard-edge-catch-physics/ # 阿尔卑斯单板物理模拟 + 真3D网感双封面 (60fps)
│   ├── 48-v5-fast-cut-scissors/         # V5 巫师财经级 26s/12镜高能快剪样片 (60fps)
│   ├── 47-high-cognition-low-income-v4/ # V4 194s 全片18幕 AE 电影版 (60fps)
│   ├── 26-greek-sisyphus/               # 古希腊神话：西西弗斯多机位蒙太奇
│   ├── 18-boomerang/                    # 黑曜石哲学：回旋镖
│   └── 01-dark-finance/                 # 暗黑像素财经：钱起源于一种共识
├── templates/
│   ├── v6-thin-pipeline/                # 🆕 V6.6 轻底座新片模板（三乐章配乐 + 总剪辑质检 + BT.709 60fps + v2）
│   └── storyboard-engine/               # HyperFrames 故事板引擎脚手架
└── scripts/                             # 通用无头渲染与快照脚本
```

---

## 🚀 快速体验（以 `49-snowboard-edge-catch-physics` 为例）

```bash
# 1. 配置语音合成密钥（可选，仓库内已内置 timeline.js 可直接预览画面）
export FISH_AUDIO_API_KEY="your_api_key_here"

# 2. 零依赖抽帧走查（10 秒内验证全部 9 个物理关键帧）
node showcases/49-snowboard-edge-catch-physics/test_shots.mjs

# 3. 渲染 9:16 竖版 + 16:9 横版真 3D 数学曲面封面（2x Retina）
node showcases/49-snowboard-edge-catch-physics/render_covers_v2.mjs

# 4. 6 并发 Metal 加速渲染原生 60fps 纯净母版并自动装配剪映 Pro 置顶草稿
node showcases/49-snowboard-edge-catch-physics/render.mjs
python3 showcases/49-snowboard-edge-catch-physics/export_draft.py

# 5. 使用 V6.6 轻底座开新片（真实配乐海选 → 多乐章母带 → 总剪辑质检 → v2 审片 → 剪映 60fps）
cp -R templates/v6-thin-pipeline ./53-my-next-video && cd ./53-my-next-video && v2 init
python3 scripts/bgm_scout.py --top 10 --slice 4
python3 scripts/mix_score.py --audition
node scripts/test_shots.mjs --strict
```

---

## 📜 许可证

本项目基于 [MIT](LICENSE) 开源协议，欢迎 Star、Fork 与用于商业/知识科普视频工业化生产。
