# Hunter YMATE Slide Layout · 北京元客视界科技有限公司原生演示文稿技能

专为**北京元客视界科技有限公司（YMATE）**打造的企业级 100% 原生可编辑 PowerPoint 制作与美化技能。面向空间智能、高精度动作捕捉（`FZMotion`）、光场重建（`LuStage` / `F7D` / `S4D` / `4DGS`）、虚拟拍摄（`InFision` / XR）、数字人（`H3D`）及具身智能机器人数据采集等全线技术与商业演示场景。

- **[阅读完整主规范 SKILL.md](SKILL.md)**
- **[右向「A / `>`」品牌符号八大延展指南](references/brand-symbol-system.md)**
- **[官方母版参数与标识规范](references/layouts.md)**
- **[八页 YMATE 原生示范样册](assets/ymate-showcase-examples.pptx) · [视觉预览](references/visual-patterns-preview.jpg)**

## 九款职场版式 · 虚拟拍摄

[打开可编辑样册](assets/workplace-variants.pptx) · [预览九款构图](references/workplace-variants.png) · [按页码和用途选版](references/layout-index.md)

矩阵、并列、列表各有三种排法。图形、文字和表格可在 PowerPoint 里修改。中文默认用微软雅黑，英文和数字用 Arial。

## 核心设计哲学与能力亮点

1. **彻底禁止 HTML 生成与网页感（Zero HTML / Anti-Web-UI）**：
   - 100% Python `python-pptx` 原生 DrawingML 矢量图形、原生表格、内嵌 Excel 图表，严禁 HTML/CSS/浏览器截图路线；
   - 彻底摒弃“网页后台圆角卡片套娃、满屏 CSS 左彩条与密集小字墙”，坚持纯白开放画布、12 列网格对齐、30%–45% 呼吸留白与 `0.75 pt` 极细分割线。
2. **正立「A / `^`」与右向「A / `>`」品牌超级符号延展引擎（`scripts/native_ymate_brand.py`）**：
   - 基于官方 `.ai` 定稿提取精准 `15∶26` 贝塞尔几何（垂直左切口 + 锐利内折角 + 圆润右转角 + `#1FD3DE → #4EA8F6 → #8B67F6` 三段发光光谱渐变 + 柔光外晕与 3D 空间光球）；
   - 提供 11 种原生可编辑 DrawingML 延展原语：精准右向 `>`、正立 `A / ^` 顶徽、发光胶囊、3D 空间光球星轨、封面/章节全出血裁切超级图形、内页空间 AI 氛围底纹、动势指引序列 `>>>`、品牌折角画框容器、低透明度空间阵列纹理、圆形交互微标、3D 空间透视之门、品牌折角阶段流程带。
3. **5,138+ 原生矢量图标分块引领引擎（`scripts/native_icons.py`）**：
   - 直连随包 `tabler-outline` / `tabler-filled` 图标库，实时编译为单个原生可编辑 `<a:custGeom>` 形状（零 PNG 贴图，支持纯色与 YMATE 渐变描边）；
   - 内置 120+ 空间智能/动捕/光场/虚拍/具身智能语义别名，提供 `draw_icon`、`draw_icon_badge`、`draw_icon_heading`（配可选微 `>` 引领）及 `draw_icon_margin_rail`（页面外围导引图标轨）。
4. **十类 120 种自动构图 + 2.5D/3D 空间架构雕塑引擎**：
   - `scripts/native_diagrams.py` 支持十类 120 种 YMATE 蓝灰紫原生构图；
   - `scripts/ppt_diagram_kit.py` 内置 **`ymate_spatial`**（浅色空间瓷感）与 **`ymate_obsidian`**（深空灰反白）双主题，支持 2.5D 底座、平滑贝塞尔流向带与无套娃治理脊。
5. **两阶段成稿与防拥挤/行距/间距双轨质检门禁（`scripts/layout_audit.py`）**：
   - 严格强制「**初稿 (`*_draft.pptx`) → 终稿前量化体检 (`layout_audit.py --scorecard` 清零 `E01–E14`) + 高清渲染目视走查与主动微调 → 终稿 (`*.pptx`) 交付与 `pptx_delivery_check.py` 核验**」闭环；
   - 自动拦截标题双行、标识侵占、文字溢框、孤字折行、圆角卡片套娃（`E09`）、密排小字墙（`E10`）、缺少图标引领（`E11`），以及**行距 `< 1.40` / 段后距 `< 6 pt`（`E05`）、文本横纵紧挨（`E02`）、图标/圆章/正立 A 与文字重叠或贴边（`E12`）、分割线上下挤压（`E13`）、超出右侧对称页边距（`E14`）**，输出逐页《呼吸感体检表》，未达最佳状态绝不输出终稿。

## 目录结构

- `assets/ymate-starter.pptx` — 官方原生起稿母版（含「元客视界 · 封面」与「标准内容页-带标题」）
- `assets/ymate-showcase-examples.pptx` — 8 页全功能原生示范样册
- `assets/ymate-logo*.png` / `.svg` — 源自官方 `.ai` 定稿的 6 套透明标志（标准组合、纯中文、纯英文及各自反白版）与品牌符号
- `scripts/native_ymate_brand.py` — 右向「A / `>`」品牌符号八大原生延展引擎
- `scripts/native_icons.py` — 5,138+ 原生矢量图标与外围分块引领引擎
- `scripts/native_diagrams.py` 等 — 十类 120 种原生构图与绘图原语
- `scripts/ppt_diagram_kit.py` & `scripts/design_engine.py` — 2.5D/3D 空间架构与逻辑雕塑引擎
- `scripts/layout_audit.py` & `scripts/compare_copy.py` — 真机字宽质检门禁与原稿保真比对
- `references/` — 完整 VI、符号延展、母版、色彩、构图、职场版式与 52 条原则验收文档
- `ppt-master/` — 内置原生 PPTX 校验、图标与工作流底座（已注册 `ymate` 品牌目录）

## 引擎配置与更新机制

1. **创建独立 Python 环境（首次生成或编辑 PPTX 前执行）**：
   ```sh
   python3 -m venv .venv
   .venv/bin/pip install -r ppt-master/requirements.txt
   ```
2. **调用前自动检查更新**：每次调用前运行 `python3 -B "${SKILL_DIR}/scripts/sync_github.py"`，只读跟踪 [LUSTER Skills `hunter-ymate-slide-layout/`](https://github.com/Kevin-ho616/LUSTER-Skills/tree/main/hunter-ymate-slide-layout)，记录 `.luster-sync-base`，有更新时自动备份至 `~/.codex/skill-evolution/backups/hunter-ymate-slide-layout` 并校验写回；离线或冲突时完整保留本地版本。
