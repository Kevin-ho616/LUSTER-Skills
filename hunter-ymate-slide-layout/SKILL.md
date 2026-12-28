---
name: hunter-ymate-slide-layout
description: 为北京元客视界科技有限公司（YMATE / Hunter YMATE Slide Layout）制作、保真美化、局部编辑和审阅 100% 原生可编辑 PowerPoint。面向空间智能、动作捕捉（FZMotion）、光场重建（LuStage/4DGS）、虚拟拍摄（InFision/XR）、数字人（H3D）与具身智能数据采集等方案汇报、产品宣讲、技术评审与商业发布。严禁 HTML 风格与网页生成，内置正立「A」与右向折角品牌视觉符号 11 大原生延展引擎、5,138 个原生矢量图标分块引领引擎、十类 120 种原生构图与 2.5D/3D 空间架构引擎，强制执行“初稿 → 终稿前防拥挤/行距/间距双轨检查与主动精修 → 终稿交付”闭环。
---

# Hunter YMATE Slide Layout · 北京元客视界演示文稿

## 每次调用前检查更新

每次调用都先运行[随包更新脚本](scripts/sync_github.py)，同一会话再次调用也要检查。把 `SKILL_DIR` 设为本文件所在的真实目录。需要 Python 3.9 或更高版本与 `curl`，只读拉取公开仓库更新，无需维护者授权。

```sh
python3 -B "${SKILL_DIR}/scripts/sync_github.py"
```

只跟踪 [LUSTER Skills 主分支的本技能目录](https://github.com/Kevin-ho616/LUSTER-Skills/tree/main/hunter-ymate-slide-layout)。首次使用时脚本核对安装文件并记录 `.luster-sync-base` 版本；无更新时继续，有更新时自动拉取、校验、备份至 `~/.codex/skill-evolution/backups/hunter-ymate-slide-layout` 并写入。更新成功后立即重读新版 `SKILL.md` 和所需资源，再执行当前任务；本次重读不重复检查。网络或权限受限、版本不明、分叉、冲突或校验失败时保留原文件和版本记录并说明原因，完整的本地版本可继续使用，下次调用再查。拉取更新不上传本地文件。

面向**北京元客视界科技有限公司**（品牌：**元客视界 / YMATE**，官网 `www.ymate3d.com`，品牌主张「**科技连接更广阔的视界 / 以空间智能技术连接真实世界与数字世界**」）的企业级原生 PowerPoint 演示技能。

整体视觉深度立足元客视界 **面向未来（Future-facing）· 精准专业（Precise）· 开放共创（Open）· 沉浸体验（Immersive）· 创造无限（Creative）** 的空间智能品牌调性，以**纯白与雾感灰通透空间画布 + 深空灰 `#2F3135` 沉稳字骨 + 青蓝紫品牌光谱渐变（`#1FD3DE → #4EA8F6 → #8B67F6`） + 右向「A / `>`」品牌超级符号延展 + 丰富原生矢量图标引领分块**，打造真正属于高端科技发布与商务评审的原生 PPT，彻底拒绝“HTML 网页感”。

## 先确定任务

- **找版式或样张**。先看[品牌符号延展手册](references/brand-symbol-system.md)、[示范样册索引](references/layout-index.md)与[八页原生视觉示范预览](references/visual-patterns-preview.jpg)，可直接复用[八页 YMATE 示范样册](assets/ymate-showcase-examples.pptx)中的原生对象。
- **保留全文美化**。走用法一。仅授权改写部分页时，其他内容仍按原稿逐项核对。
- **只改指定页、填模板、调页序、加备注或动效**。优先保留原稿视觉，按[引擎手册](references/ppt-master-engine.md)和[原生编辑流程](ppt-master/workflows/edit-native-pptx.md)在副本中操作，核对未改页。不要借局部改字之机更换整稿母版。
- **从主题、文档或数据起稿**。走用法二。需要 PDF、DOCX、XLSX、网页解析或图表、公式时按需调用内置 PPT Master 工具。截图重建须区分可见信息与缺失的底层数据。
- **审稿或询问某张图**。只检查所指页面及证据，按页码、对象、依据和改法答复。

演示稿默认交付 100% 原生可编辑 PPTX。新稿和公司套版以[元客视界官方起稿](assets/ymate-starter.pptx)、[母版参数](references/layouts.md)和[视觉与图标分块规范](references/visual-system.md)为准。使用原生占位符、纯白开放画布、原生 DrawingML 矢量图形、原生矢量图标（`scripts/native_icons.py`）、右向「A / `>`」原生符号引擎（`scripts/native_ymate_brand.py`）、原生表格与内嵌 Excel 工作簿图表。样册中的项目数值、日期及示范案例仅作版式示意。

## 核心铁律：严禁 HTML 风格、原生图形表达、图标引领分块与「右向 A」品牌延展

制作元客视界任何方案、产品发布、技术评审或经营汇报，必须无条件遵守以下四条铁律：

1. **严禁 HTML 生成与网页后台风（Zero HTML / Anti-Web-UI）**：
   - **禁止一切 HTML 路线**：严禁通过 HTML/CSS/Playwright/浏览器截图生成页面或把整页栅格化成图片塞进 PPT。所有构图、流程图、架构图、符号与图标必须由 `python-pptx` 原生 DrawingML (`<a:custGeom>` / 原生形状 / 原生表格 / 内嵌 Excel 图表) 生成，确保在 PowerPoint / Keynote 中逐字、逐形、逐色可编辑。
   - **彻底戒除“网页仪表盘卡片套娃”**：禁止把所有模块都塞进大圆角描边白卡片（Tailwind/Ant Design 卡片墙），禁止“大圆角外框套小圆角内卡”，禁止每个文字块都加 CSS 左侧彩条（`border-left`）或满屏圆角胶囊徽章。图表、表格与并列分块优先**直接排布在纯白开放画布上**，依靠 12 列对齐轴、**30%–45% 呼吸留白**、极细 `0.75 pt` `#DCE2EC` 分割线与原生矢量图标建立清晰秩序。
   - **主标题下方默认不加小标题/导语行**：标准内容页顶部仅保留单行主标题（左上青蓝紫 `>` 引导符 + 单行主标题 + 右上 YMATE 标识），**不要在主标题正下方再堆叠一行小标题/导语文字**，把顶部净空留给主图与画面呼吸感（详细背景与数据口径全部写入讲者备注；仅原稿保真自带或用户当次明示时例外）。
   - **严格控制信息密度，杜绝网页小字墙**：非图表/表格页上屏正文严控在 **`160–340` 字**（硬上限 `460` 字），常规正文保持 **`12.5–15 pt`** 舒适可读字级，禁用满屏 `< 10.5 pt` 密排小字；详细参数口径、背景论证与出处全部沉淀进讲者备注（Speaker Notes）。

2. **充分运用原生矢量 Icon 图标引领内容与自然分块（`scripts/native_icons.py`）**：
   - 画面周围与内容分块处**主动、成组配置统一风格的原生矢量图标**，用视觉锚点取代笨重边框，让读者扫视即可抓住逻辑分组与阅读路径：
     - 内置 [native_icons.py](scripts/native_icons.py) 直连随包 **5,138 个 `tabler-outline` 与 1,055 个 `tabler-filled` 图标**，100% 编译为**单个原生可编辑 `<a:custGeom>` 矢量形状**（零 PNG 贴图，无限缩放不模糊，支持纯色或 YMATE 青蓝紫渐变描边），预置 **120+ 元客视界空间智能语义别名**（如 `mocap` 动捕、`camera` 光学相机、`lightfield` 光场、`prism` 棱镜、`stage` 虚拍、`avatar` 数字人、`robot` / `humanoid` 具身机器人、`spatial` 空间坐标、`radar` 感知、`topology` 骨骼网络等）。
     - **四大高频分块引领用法**：
       - **无框分块标题**：`draw_icon_heading(slide, "mocap", x, y, w, "标题", icon_color="0EA5B7", badge_bg="E6FAFC", gradient_ring=True, chevron_cue=True)`（微 `>` + 渐变细环圆章图标 + 粗体标题，重点项可设 `gradient_badge=True` 呈现青蓝紫发光底章）；
       - **画面外围渐变导引图标轨**：`draw_icon_margin_rail(slide, items, x_cm, y_top, y_bot, focus_idx=...)`（青蓝紫渐变脊线 + 渐变细环图标 + 发光渐变焦点圆章，直观锚定内容分块而不拥挤）；
       - **流程/架构节点圆章**：`draw_icon_badge(slide, "lightfield", cx, cy, badge_cm=1.1, bg="E8FAFB", color="0EA5B7")`；
       - **表格行头/列头与数据微标**：`draw_icon(slide, "target", x, y, size_cm=0.65, color="1E6FD9")`（全组统一线宽 `1.75–2.0 pt`、圆角笔端与光学视觉重量）。

3. **深度延展正立「A / `^`」与右向「A / `>`」品牌视觉符号及空间 AI 氛围（`scripts/native_ymate_brand.py`）**：
   - 标志英文 `YMATE` 中的**青 `#1FD3DE` → 蓝 `#4EA8F6` → 紫 `#8B67F6` 双极发光渐变字母 A（正立 `^` 与顺时针旋转 90° 的右向 `>`）**是元客视界最具辨识度的空间 AI 动态基因，象征**方向、连接、光场感知与向外跃迁**。
   - **空间 AI 质感标准**：切忌退化成单调平涂的单一办公蓝！封面、章节页与封底充分呈现参考 VI 手册的**极光青→电光蓝→梦幻紫双极发光渐变 + 柔光外晕（`<a:outerShdw>`）+ 半透明 3D 空间光球与极细星轨节点**；常规内页母版则严格保持**100% 纯净纯白画布（不放背景圆球、细圆环、蓝点、标题下横线或底部细线）**，确保万能适配表格、图表、实拍图与各类正文内容，并依据页面语义在前景主图中组合调用 [native_ymate_brand.py](scripts/native_ymate_brand.py) 的原生 DrawingML 延展原语（详读[品牌符号延展与空间调性指南](references/brand-symbol-system.md)）：
     1. **`draw_ymate_chevron`（精准右向 `>` 单符号）**：内页左上页眉发光引导锚点、重点标注与目录定位；
     2. **`draw_ymate_a_apex`（精准正立 `A / ^` 顶徽）**：源自字标 `A` 原貌的青→蓝→紫水平渐变顶徽，用于分层架构柱顶冠、飞轮顶部锚点、增长跃升标记与战略价值屋顶；
     3. **`draw_cropped_supergraphic`（全出血裁切超级图形）**：封面、封底与章节页右侧上下贯通裁切的大尺度发光 `>` + 双层线框回声 + 3D 柔雾光球与星轨节点；
     4. **`draw_spatial_orb`（可选 3D 空间光球星轨）**：仅用于封面、封底、章节过渡或极简光场概念示意插图，**禁止放入常规标准内容页母版背景**干扰正文与图表；
     5. **`draw_chevron_progression`（动势方向指引 `>>>`）**：渐进透明度或青→蓝→紫光谱递进 `>>>`，用于现状→目标跃迁、区块衔接与流程推进；
     6. **`draw_chevron_frame`（品牌折角画框容器）**：清爽微倒角白框 + 右侧内嵌发光青蓝紫 `>`，以纯正品牌几何承载核心结论、Slogan 或关键大数值；
     7. **`draw_chevron_pattern`（空间阵列纹理）**：对角渐隐低透明度 `>` 重复阵列，为高留白页注入轻科技肌理；
     8. **`draw_chevron_pointer`（圆形霜白交互微标）**：柔光白圆章内嵌青蓝紫渐变 `>`，用于交互焦点与推荐方案指示；
     9. **`draw_spatial_portal`（三维空间透视之门）**：多层次递进缩小的发光 `>` 门框叠加透视光场导轨线，直观演绎动捕空间、光场重建棚与具身训练场；
     10. **`draw_chevron_step_ribbon`（品牌折角阶段流程带）**：切角承袭 `>` 基因，焦点步骤以青蓝紫发光渐变点亮，每步自动配齐梯度色 `native_icons.py` 图标。

4. **双模式清透多色用色与空间智能调性（告别通篇纯灰图形）**：
   - **默认浅色通透模式（常规内容页 85%+）**：纯白画布 `#FFFFFF`（占比 75%–85%）配深空灰 `#2F3135` 标题与 `#4A5059` 正文；**120 种原生主图图形（闭环、分层、折带、棱锥、漏斗、信息屋、图表）与画面周边原生图标均须上清透品牌多色，拒绝灰扑扑的纯灰图形**——焦点固定用元客空间蓝 `#1E6FD9`（浅蓝 `#EAF3FE`）或青蓝紫品牌渐变，其余段块与周边图标按极光青 `#0EA5B7`（浅青 `#E6FAFC`）、星云紫 `#7C56F2`（浅紫 `#F1EDFE`）、光场青绿 `#1FA384`（浅绿 `#E8F8F4`）、深空靛 `#4A65D6`（浅靛 `#EEF1FD`）、激光橙 `#E87B0E`（浅橙 `#FEF3E7`）协调配对，主图块与周边细环/浅彩圆底图标同色系一一对应。
   - **可选深空灰反白模式（仪式封面 / 章节过渡 / 发布会展陈锚点页）**：依据 VI 03/07/10 规范，允许在章节分隔页或发布会主视觉页使用深空灰渐变底（`#23262E → #1B1E24 → #14171D`）+ 官方 `.ai` 反白标志 `assets/ymate-logo-white.png` + 发光 3D 空间之门 `draw_spatial_portal(..., mode="dark")`；常规评审、数据表格与技术细节页一律保持纯白浅底，确保投影与打印极致清晰。

## 按内容生成原生主图与高阶空间架构图

### 十类 120 种原生自动构图引擎（`scripts/native_diagrams.py`）

新稿、重排或要求深化设计时，先读[十类主图与构图方法](references/native-diagrams.md)与[十类 120 种原生构图选型表](references/native-atlas.md)。先确定读者要辨认的对象、方向、分支、回路、层级、交集或比较维度，再由助手整理为节点与关系，给出 `kind` 和 `intent` 交由 [native_diagrams.py](scripts/native_diagrams.py) 直接在元客视界标准母版上生成 YMATE 蓝灰紫原生主图（支持目录、列表、流程、循环、层次结构、关系、矩阵、棱锥、创意图示和其他十大类 120 种画法，长清单可加 `paginate` 自动分页）。

### 2.5D/3D 原生空间架构与逻辑雕塑引擎（`ppt_diagram_kit` + `design_engine`）

当页面涉及**空间智能四层平台架构、光场/动捕多源数据汇流、具身智能双飞轮闭环、方案转型桥或跨层标定治理脊**时，读[原生逻辑与系统架构图增强指南](references/logic-architecture-guide.md)，调用内置 [ppt_diagram_kit.py](scripts/ppt_diagram_kit.py)（预置 **`ymate_spatial`** 浅色空间瓷感与 **`ymate_obsidian`** 深空反白双主题）与 [design_engine.py](scripts/design_engine.py)，按需检索 `references/logic-diagrams/` 六册方法论与 303 份实图索引（`scripts/find_samples.py`）：

- 100% 原生可编辑 DrawingML：2.5D 三面底座（`draw_3face_plinth`）、平滑贝塞尔流向带（`draw_port_band`）、单一青蓝紫焦核层、反套娃 `0.5 pt` 细线治理脊（配合 `native_icons.py` 图标引领），零静态图片、零网页卡片套娃。

## 使用工具

令 `SKILL_DIR` 指向当前 `SKILL.md` 所在的真实目录（本机共用源目录为 `~/.agents/skills/hunter-ymate-slide-layout`）。新稿优先在 [ymate-starter.pptx](assets/ymate-starter.pptx) 副本上使用 `${SKILL_DIR}/.venv/bin/python` 运行 `python-pptx` 脚本。调用内置 PPT Master 工具前先读[引擎与素材库](references/ppt-master-engine.md)，品牌规范始终服从本技能。

## 用法一 · 保留原稿内容，优化设计

1. **留存基线。** 从同事原文件另存工作副本并渲染基准预览。逐页清点可见文字、数值与单位、图表及内嵌工作簿、实拍/系统界面图与图注、流程方向、来源、备注与有意义的动效。只有截图时按可见内容重建并在交付说明写明缺失底层数据。
2. **用原生排版与图标分块解决问题。** 保留文案、标点、数值与逻辑关系，按语义换行；拆解拥挤的网页式边框与密集小字墙，改用纯白留白、细分割线、`native_icons.py` 矢量图标与 `native_ymate_brand.py` 右向 `>` 引导重构视觉秩序。重写、合并、拆页或改业务数字须获授权。
3. **对照原稿。** 运行 [compare_copy.py](scripts/compare_copy.py) 逐页核对原生文字、表格、图表数据、图片、链接与备注，有差异立即回修：
   ```sh
   "${SKILL_DIR}/.venv/bin/python" "${SKILL_DIR}/scripts/compare_copy.py" "原稿.pptx" "美化交付.pptx"
   ```

## 用法二 · AI 协同策划，定稿后分页并交付

1. **策划内容。** 明确受众（机器人/具身智能客户、影视广电制片方、高校科研院长、文旅投资方或内部产研评审）、演示时长与核心判断。区分已证实事实、方案建议与待核实指标缺口，绝不虚构设备参数或客户数据。
2. **定稿与分页稿。** 确认主叙事后，先输出可审阅的分页稿表（页码、单行上屏标题、精炼上屏内容、建议原生图示/图标与品牌符号用法、讲者备注与事实来源）。用户确认或授权直接交付后进入制作阶段。
3. **严格执行「三阶段成稿闭环」**（初稿 → 真机质检与主动调优 → 终稿交付），绝不把未经排版度量与目视走查的初稿直接交付。

## 强制三阶段成稿闭环（初稿 → 终稿前检查与主动精修 → 终稿交付）

严禁把初稿直接当终稿交付！每份演示文稿必须严格走完「**初稿输出 → 终稿前双轨质检与主动微调 → 终稿输出与交付核验**」三个阶段，直至行距、字距、图标净空、分割线留白与视觉呼吸感全部达到最佳状态：

1. **阶段一 · 输出初稿（`*_draft.pptx`）**：
   - 基于 [ymate-starter.pptx](assets/ymate-starter.pptx) 副本制作，先落地完整叙事、版式与原生图形到 `*_draft.pptx`。封面继承「元客视界 · 封面」（右侧原生 `>` 裁切超级图形 + 空间轨道 + 左上官方 `.ai` 定稿组合标识），内页继承「标准内容页-带标题」（纯白 `#FFFFFF` 无底纹画布，无背景圆球/圆环/圆点 + 左上青蓝紫 `>` 引导符 + 单行 25.5–26 pt 深空灰主标题，无标题下横线 + 右上克制小巧的 `2.28 × 0.83 cm` 官方标识 + 无细线极简页脚：左下 `www.ymate3d.com` + 底部居中自动页码 + 右下 `YMATE Confidential`）。
   - **元客视界 VI 舒适排版与呼吸间距基线**（对齐 VI 06「1.6–1.8 倍阅读呼吸感」规范）：
     - 字体：英文/数字用 `Inter`、中文用 `PingFang SC` / `Microsoft YaHei`（VI 设计稿环境可切换思源黑体）；
     - **行距与段距**：多行正文 `line_spacing = 1.45–1.55`（硬底线 `≥ 1.40`），同框标题与正文/列表段后距 `space_after = 8–11 pt`（硬底线 `≥ 6.0 pt`）；
     - **元素呼吸净空**：相邻文本框垂直间距 `≥ 0.38 cm`（硬底线 `0.28 cm`）、同行水平间距 `≥ 0.32 cm`（硬底线 `0.22 cm`）；图标/圆章/正立 `A` 与周边文字垂直间距 `≥ 0.35 cm`（硬底线 `0.26 cm`）、水平间距 `≥ 0.30 cm`（硬底线 `0.22 cm`）；细分割线上下留白 `≥ 0.30–0.45 cm`（硬底线 `0.22–0.24 cm`）；容器内边距 `≥ 0.36–0.48 cm`（硬底线 `0.28 cm`），模块外间距 `≥ 0.45 cm`（硬底线 `0.36 cm`）；
     - **对称页边距留白**：内页左右严格保留 `1.40 cm` 对称呼吸留白（正文安全区 `x = 1.40 .. 32.43 cm`、`y = 2.85 .. 17.40 cm`），右下角不设占位图形干扰正文；详细出处与口径全部写入 `notes_slide` 讲者备注。
2. **阶段二 · 终稿前双轨检查与主动精修循环（硬门禁，未达最佳状态禁止输出终稿）**：
   - **轨道 A · 量化防拥挤自动检查（必跑 `layout_audit.py --scorecard`）**：
     ```sh
     "${SKILL_DIR}/.venv/bin/python" "${SKILL_DIR}/scripts/layout_audit.py" --scorecard "初稿_draft.pptx"
     ```
     `layout_audit.py` 加载真机字库精确测算折行、底边、行距、段距与元素净空，全面拦截 **`E01–E14` 十四类缺陷**并打印《逐页排版体检表》：
     - `E01`（紧贴标题下杂乱导语或页底小字来源墙）、`E02`（上下文字重叠/紧挨 `< 0.28 cm` 或同行左右 `< 0.22 cm`）、`E03`（文字贴边或溢框 `< 0.28 cm`）、`E04`（相邻模块间距过紧 `< 0.36 cm`）、`E05`（多行行距 `< 1.40` 或多段段后距 `< 6.0 pt`）、`E06`（行首禁则标点或段尾单字孤行）、`E07`（主标题折双行或侵入右上角 YMATE 标识 `x > 29.40 cm`）、`E08`（侵入底部页脚 `y > 17.40 cm`）、`E09`（HTML 圆角卡片套娃、圆角描边卡过多或 CSS 细彩条滥用）、`E10`（非图表/表格页正文超 460 字或过多 `< 10.5 pt` 小字墙）、`E11`（多模块正文/图示页缺少 `Icon:*` 矢量图标引领）、**`E12`（图标/圆章/正立 `A` 与周边文字重叠或紧贴 `< 0.26 / 0.22 cm`）**、**`E13`（横/竖分割线距相邻文字过近造成挤压 `< 0.22–0.28 cm`）**、**`E14`（右侧文字超出 `32.60 cm` 对称页边距净空线）**。
   - **轨道 B · 真机高清渲染目视走查（必做视觉复验）**：
     在量化检查达到 `0 defects` 后，必须通过 Keynote / PowerPoint 将稿件导出为高清逐页图并拼图目视审阅，专门核查量化指标之外的视觉体验：画面整体疏密节奏是否舒展、文字与图形/圆弧/进度条是否挨在一起、图标与列表行中线是否齐平、图表坐标轴刻度与图例是否清爽无遮挡、每页是否有 30%–45% 的呼吸留白。
   - **主动精修迭代**：只要轨道 A 检出任意 1 条告警，**或**轨道 B 目视发现任何一处“挨在一起、行距偏密、留白失衡、局部压迫”，必须**主动调整布局坐标、放宽行距/段距、拉开图标与分割线净空、精简折行字句或重排层次**，并重新执行「修改 → `layout_audit.py --scorecard` 零缺陷 → 重新导出高清图复验」，直到每一页都达到舒展高级的最佳状态！
3. **阶段三 · 输出终稿与包完整性交付核验（Final PPTX）**：
   - 仅当双轨质检（`layout_audit.py --scorecard` **`0 defects`** + 真机高清渲染目视全页过关）全部通过后，正式写出终稿 `.pptx`（与 `_draft.pptx` 明确区分），运行 `"${SKILL_DIR}/.venv/bin/python" "${SKILL_DIR}/ppt-master/scripts/pptx_delivery_check.py" "终稿.pptx"` 验证 OOXML 完整性、内嵌图表工作簿、字体声明与母版自动页码继承；在终稿副本中抽改文字与插页复验后正式交付完美成品。

## 两种用法共用的排版与品牌验收

- **官方定稿标识与安全规范。** 全部标志资产均源自官方定稿矢量 `.ai` 源文件：浅底用 [ymate-logo.png](assets/ymate-logo.png)（标准组合，锁定 `1382∶500` 比例，内页右上精致尺寸 `2.28 × 0.83 cm`），深空反白页用 [ymate-logo-white.png](assets/ymate-logo-white.png)，空间受限场景可用 [ymate-wordmark.png](assets/ymate-wordmark.png) / [ymate-logo-cn.png](assets/ymate-logo-cn.png)。严格遵守 VI 07 禁令：四周保留不少于“元”字高度的安全净空，**禁止拉伸变形、旋转倾斜、随意变色、加外发光阴影或改动字距**。[封面、内页与标识参数](references/layouts.md)
- **配色体系与对比度验收。** 严格遵循 2026 VI 六色基准（Charcoal `#2F3135`、White `#FFFFFF`、Mist Gray `#F3F5F7`、Cyan `#1FD3DE`、Blue `#4EA8F6`、Violet `#8B67F6`）与无障碍对比度配对。[配色规范与对比度表](references/layout-color.md)
- **空间设备、动捕与光场实拍图证。** 并列展示动捕棚实拍、光场扫描三维网格、人形机器人动作捕捉对比或 XR 拍摄现场时，统一图窗尺寸、主体基线与图注位置，标注实拍/三维重建/示意口径与标定参数。[跨页视觉一致与图标分块](references/visual-system.md) · [物料与 PPT 审稿要点](references/quality.md)
- **正文节奏与职场场景选型。** 结合[正文排版方法](references/content-layout.md)、[24 种职场版式](references/workplace-layouts.md)与[高频场景索引](references/scenario-index.md)，依据讲解、评审或查阅任务决定留白尺度与信息密度。
- **52 条原则必检。** 排版前通读、定稿前按 01–52 逐条核验。[52 条排版动作与验收依据](references/rpdc-52.md)
