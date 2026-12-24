# PPT Master 引擎与资源库集成手册

本技能在 `ppt-master/` 目录下完整内置了 **PPT Master v6.6.0**（MIT License, Copyright (c) 2025-2026 Hugo He, [official repo](https://github.com/hugohe3/ppt-master)）的脚本引擎、路由工作流、质量门禁、图标/图表/表格/风格模板库，并在其中预置并注册了凌云光原生品牌与母版工作区：

- 凌云光品牌工作区：`ppt-master/templates/brands/luster`（已在 `brands_index.json` 注册）
- 凌云光结构化母版工作区：`ppt-master/templates/decks/luster`（已在 `decks_index.json` 注册，含封面/目录/章节/标准内容/结束 5 页原型）

> [!IMPORTANT]
> **Python 运行时与完整性门禁（硬规则）**：`ppt-master` 脚本需要 Python 3.10+。本技能根目录已预装完整 Python 3.11 虚拟环境（`${SKILL_DIR}/.venv/bin/python`，含 `PyYAML`、`python-pptx`、`XlsxWriter`、`Pillow`、`openpyxl`、`flask`、`skia-pathops`、`uharfbuzz`、`PyMuPDF`、`mammoth`、`markdownify`、`ebooklib`、`edge-tts` 等全部依赖）。调用内置 `ppt-master` 任何脚本前，令 `PY="${SKILL_DIR}/.venv/bin/python"`、`ENGINE_DIR="${SKILL_DIR}/ppt-master"`，每次调用显式展开路径（不依赖 CWD），并先执行一次 `"${PY}" "${ENGINE_DIR}/scripts/attribution_guard.py"`。请保持 `ppt-master/LICENSE`、`SPONSORS.md`、`SPONSORS_CN.md` 与 `ppt-master/SKILL.md` 完整不动。

---

> [!CAUTION]
> **严禁 HTML 与网页化生成（最高优先级）**：本技能**严禁**任何 HTML/CSS 排版、浏览器/Playwright 渲染截图、html2pptx 或导出 HTML 演示来制作 PPT；也禁止启动 `ppt-master` 的网页 Confirm UI / 预览页替代原生 PPT 交付。所有新稿、架构图、流程图、图文页与数据页**一律默认首选「原生母版直出路线」**（`assets/luster-starter.pptx` + `scripts/native_diagrams.py` + `scripts/native_drawing.py` + `scripts/native_icons.py` + `python-pptx`），直接写入 PowerPoint 原生图形对象。

**品牌与资源**　标准内页双行标识含 688400，宽 3.77 厘米，标题、分区与图表执行[公司版式](layouts.md)和[浅色规范](visual-system.md)。新建逻辑图与图文页先读[原生主图方法](native-diagrams.md)，善用[原生矢量图标引擎](../scripts/native_icons.py)将内置 5,138 个 `tabler-outline` 图标直编为原生 DrawingML 路径，用于导语引领与去框分块。需要找现有样页时查[实页索引](layout-index.md)。旁白及音效使用前区分本地音频、模型与联网服务。

## 一、五条执行路径如何路由选择

按任务形态选择最合适的一条执行路径。所有路径**严禁 HTML 生成**，且均须通过凌云光视觉规范、去网页化密度红线（`references/workplace-layouts.md`）、`scripts/audit_slide_craft.py` 与 RPDC 52 条验收标准：

| 任务形态 | 推荐路径 | 核心工具与入口 |
| --- | --- | --- |
| **1. 新稿起稿、技术方案、架构/流程图、经营与汇报演示（默认首选）** | **原生母版直出路线（推荐默认）** | 逻辑主图与图文页优先用独立的[原生生成器](../scripts/native_diagrams.py)（120 种原生构图，支持 `lead_icon` 与 `symbols`）与[原生图标引擎](../scripts/native_icons.py)（5,138+ 图标直编 DrawingML）。定制页复制 `assets/luster-starter.pptx`，用 `python-pptx` + `Canvas` 直接填充原生占位符、开放式图标分块、原生表格与内嵌 Excel 图表（遵循 `references/workplace-layouts.md` §六 OOXML 规范）。 |
| **2. 仅当需要复杂 LaTeX 原生公式或特定受控矢量精排时（次选）** | **PPT Master 矢量转原生 PPTX 流** | 入口：`${ENGINE_DIR}/workflows/profiles/quick-generate.md` 或 `${ENGINE_DIR}/workflows/generate-pptx.md`。默认指定 `${ENGINE_DIR}/templates/decks/luster`，最后用 `svg_to_pptx.py --native-charts-and-tables` 导出原生 `.pptx`。**严禁输出 HTML 演示，且严禁在 SVG 中堆叠网页式卡片网格。** |
| **3. 同事既有 PPTX 保真美化 / 1:1 重排** | **Beautify 1:1 美化流 + 双向核对** | 入口：`${ENGINE_DIR}/workflows/profiles/beautify-pptx.md`（用 `beautify_inventory.py` 冻结逐页文案与数据，重排后同时用 `beautify_inventory.py --verify` 与本技能 `scripts/compare_copy.py` 核对保真）。 |
| **4. 既有 PPTX 局部改字、删重排页、加备注/动效/旁白（原视觉不动）** | **Edit Native Round-trip 无损流** | 入口：`${ENGINE_DIR}/workflows/edit-native-pptx.md`：`pptx_to_svg.py --roundtrip` → 仅修改计划页与 `page_plan.json` → `svg_to_pptx.py --roundtrip`（未改页字节级无损还原）。 |
| **5. 截图/图片还原为可编辑分层 PPTX** | **Image to PPTX 还原流** | 入口：`${ENGINE_DIR}/workflows/profiles/image-to-pptx.md`（Quick 专用）。 |

---

## 二、内置可复用资源总览（`ppt-master/templates/` & `references/`）

无论采用 `python-pptx` 原生直出还是 `ppt-master` SVG 流水线，均可直接按需取用以下资产：

| 资源类别 | 路径（相对于 `ppt-master/`） | 用法说明（结合凌云光规范） |
| --- | --- | --- |
| **凌云光原生模板** | `templates/decks/luster`<br>`templates/brands/luster` | 引擎定义 `LUSTER Cover` 与 `LUSTER Content` 两个页面家族。原生起稿为一个母版下的封面、标准内页两种版式。含像素坐标（1280×720 对应 33.87×19.05 cm）及公司真实建筑与字标素材。 |
| **5 套矢量 SVG 图标库（支持原生直编）** | `templates/icons/`<br>(`tabler-outline`、`tabler-filled`、`phosphor-duotone`、`chunk-filled`、`simple-icons`) | **凌云光首选 `tabler-outline`（5,138 个线性图标）**：在原生直出路线中，直接通过 `scripts/native_icons.py`（支持 160+ 中英文别名和 `--search`）**零位图编译为 PowerPoint 原生 `<a:custGeom>` 形状**，无需走 SVG/HTML 流水线。同一套稿件统一线性风格，品牌生态标识按需取用 `simple-icons`。 |
| **图表模板与词汇表** | `templates/charts/`<br>`templates/charts/chart-vocabulary.md` | 涵盖折线、柱图、堆积柱、瀑布桥图、面积、雷达、散点、桑基、热力图、漏斗、仪表盘等；先读 `chart-vocabulary.md`，用 `scripts/visualization_recall.py` 检索。 |
| **表格模板与词汇表** | `templates/tables/`<br>`templates/tables/table-vocabulary.md` | 涵盖规格对比表、能力矩阵、分级表、指标表、评分矩阵（Harvey Balls）、记录表；先读 `table-vocabulary.md`。 |
| **14 套高阶风格参考** | `templates/styles/`<br>`references/visual-styles/_index.md` | 凌云光场景最契合：`mbb-consulting`、`consulting-decision`、`solution-proposal`、`technical-deepdive`、`operating-review`、`product-launch`、`incident-postmortem`。注意：风格仅指导构图与信息组织，配色与页眉页脚服从凌云光品牌真值。 |
| **187 种 Office 预设形状** | `references/preset-shape-vocabulary.md`<br>`references/native-shape-authoring.md` | 需要复杂几何轮廓与布尔合并时，通过 `scripts/preset_shape_svg.py` 精确生成可编译为原生 DrawingML 的形状。 |
| **数学公式与超链接** | `references/native-formula.md`<br>`references/native-hyperlinks.md` | LaTeX 自动编译为 PowerPoint 原生可编辑 OMML 公式；支持同稿跳页与外链。 |
| **动效、旁白与音效** | `references/animations.md`<br>`references/video-design.md`<br>`templates/sounds/` | 需要页面切换、对象逐步呈现（`customize-animations`）或语音旁白/视频导出（`generate-audio` + `notes_to_audio.py`）时按需启用。 |

---

## 三、高频工具脚本速查（`ppt-master/scripts/`）

以下脚本均可在任意路线中独立调用（先设置 `SKILL_DIR="<hunter-luster-slide-layout 绝对路径>"`、`PY="${SKILL_DIR}/.venv/bin/python"`、`ENGINE_DIR="${SKILL_DIR}/ppt-master"`）：

```bash
# 0. 完整性自检（每次启用引擎前运行）
"${PY}" "${ENGINE_DIR}/scripts/attribution_guard.py"

# 1. 多格式源文档转 Markdown（PDF / DOCX / XLSX / PPTX / EPUB / HTML / Web URL）
"${PY}" "${ENGINE_DIR}/scripts/source_to_md.py" "<input_file_or_url>"

# 2. 初始化项目与导入资料（支持 --quick-generate）
"${PY}" "${ENGINE_DIR}/scripts/project_manager.py" init "<project_name>" --format ppt169
"${PY}" "${ENGINE_DIR}/scripts/project_manager.py" import-sources "<project_path>" "<sources...>"

# 3. 既有 PPTX 身份探测与 1:1 美化冻结清单
"${PY}" "${ENGINE_DIR}/scripts/beautify_identity.py" "<source.pptx>"
"${PY}" "${ENGINE_DIR}/scripts/beautify_inventory.py" "<slide_library.json>" -o "<beautify_inventory.json>"
"${PY}" "${ENGINE_DIR}/scripts/beautify_inventory.py" "<beautify_inventory.json>" --verify "<output.pptx>"

# 4. 既有 PPTX 无损编辑工作区（未改页字节级保留）
"${PY}" "${ENGINE_DIR}/scripts/pptx_to_svg.py" "<source.pptx>" -o "<workspace>" --inheritance-mode both --roundtrip
"${PY}" "${ENGINE_DIR}/scripts/svg_to_pptx.py" "<workspace>" --roundtrip

# 5. 文字宽度标定、矢量图标同步、图片分析与裁剪预处理
"${PY}" "${ENGINE_DIR}/scripts/text_measure.py" calibrate "<project_path>" --role "title:Microsoft YaHei:28" --role "body:Microsoft YaHei:16"
"${PY}" "${ENGINE_DIR}/scripts/icon_sync.py" "<project_path>" tabler-outline/camera tabler-outline/cpu
"${PY}" "${ENGINE_DIR}/scripts/analyze_images.py" "<project_path>/images"
"${PY}" "${ENGINE_DIR}/scripts/image_treat.py" --help

# 6. SVG 质量门禁检查与原生 PPTX 导出
"${PY}" "${ENGINE_DIR}/scripts/svg_quality_checker.py" "<project_path>" --canonical-authoring --stage final --json
"${PY}" "${ENGINE_DIR}/scripts/svg_to_pptx.py" "<project_path>" --native-charts-and-tables

# 7. 终稿前真机排版质检、原生工艺核查与交付包体健康检查（初稿 -> 调优 -> 终稿）
"${PY}" -B "${SKILL_DIR}/scripts/layout_audit.py" "<draft_or_final.pptx>"
"${PY}" -B "${SKILL_DIR}/scripts/audit_slide_craft.py" "<draft_or_final.pptx>"
"${PY}" "${ENGINE_DIR}/scripts/pptx_delivery_check.py" "<final.pptx>"
# 8. 检索可用于原生 DrawingML 的矢量图标名
"${PY}" -B "${SKILL_DIR}/scripts/native_icons.py" --search "<keyword>"
```

---

## 四、内置依赖说明

`${SKILL_DIR}/.venv`（Python 3.11）已预装全部核心与常用扩展依赖（清单见 `ppt-master/requirements.txt`）：
- 核心排版与原生导出：`PyYAML`、`python-pptx`、`XlsxWriter`、`openpyxl`、`Pillow`、`numpy`、`skia-pathops`、`uharfbuzz`
- 多格式解析：`PyMuPDF`、`mammoth`、`markdownify`、`ebooklib`、`requests`、`beautifulsoup4`
- 交互预览与旁白配音：`flask`、`edge-tts`
- 迁移至新机器时若无 `.venv`，可执行 `uv venv --python 3.11 "${SKILL_DIR}/.venv" && uv pip install --python "${SKILL_DIR}/.venv/bin/python" -r "${SKILL_DIR}/ppt-master/requirements.txt"` 重建。实际依赖以所用命令为准。

---

## 五、与凌云光核心规范的优先级约定

当 `ppt-master` 通用规则与凌云光专属规范同时生效时，遵循以下分工：

1. **品牌、配色、字标、页脚与事实边界**：以凌云光母版（`assets/luster-starter.pptx`、`references/layouts.md`、`references/layout-color.md`、`ppt-master/templates/decks/luster`）为最高准绳；通用风格模板仅借用布局结构与信息节奏，不覆盖公司红（`#DF0011`）、字标与页脚。
2. **文案保真与验收**：采用引擎美化流程时同时使用 `beautify_inventory.py --verify` 与技能根目录的 `scripts/compare_copy.py` 校验。直接重排原生稿时使用后者并逐页查看渲染。定稿前统一按 `references/rpdc-52.md`（01–52 条）复核。
3. **工程与三阶段质量门禁**：首选原生母版直出路线（`native_diagrams.py` / `native_icons.py` / `python-pptx`），严格执行「初稿 `*_draft.pptx` → `scripts/layout_audit.py` + `scripts/audit_slide_craft.py` + 真机渲染视觉排查与主动调优（行距/间距/防重叠/留白） → 终稿 `.pptx` + `pptx_delivery_check.py`」闭环；仅在确需公式或 round-trip 编辑时调用 `ppt-master` 对应管线，严禁输出 HTML 或网页卡片墙。
