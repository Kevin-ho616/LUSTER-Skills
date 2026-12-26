# 职场 PPT 内容布局体系与 24 种原生版式图谱（元客视界 YMATE 版）

在元客视界官方原生母版与去 HTML 卡片化排版规范基础上，本指南系统梳理高管汇报、解决方案宣讲、技术评审、行业白皮书与跨团队交付的 **24 种高频原生版式**，每一种均严守**纯白开放画布 + 30%–45% 呼吸留白 + 原生矢量图标分块 + 右向 `>` 品牌符号引导**。

---

## 一、全套职场页型的四条共同基准

1. **统一母版与标识净空**：使用[官方起稿母版](../assets/ymate-starter.pptx)的「标准内容页-带标题」，继承纯白无底纹画布（无背景圆球/圆环/圆点）、左上青蓝紫 `>` 引导锚点、单行 25.5–26 pt 深空灰标题（右端 `≤ 29.40 cm`，无标题下横线）、右上精致小巧 `2.28 × 0.83 cm` `.ai` 官方标识及无细线极简页脚（左下 `www.ymate3d.com` + 底部居中自动页码 + 右下 `YMATE Confidential`）。
2. **去网页卡片化**：能用纯白留白 + `0.75 pt` `#DCE2EC` 细线 + `scripts/native_icons.py` 图标标题讲清的分块，坚决不加圆角描边卡片框；需要强强调的 1 处核心结论或指标，改用品牌专属 `draw_chevron_frame`（折角画框）。
3. **克制色阶**：80%+ 面积保持纯白 `#FFFFFF` 与雾感灰 `#F3F5F7`；仅在唯一焦核层、品牌符号 `>` 或关键数据系列使用青 `#1FD3DE` → 蓝 `#4EA8F6` → 紫 `#8B67F6`（白底文字强调采用高对比 `#1E6FD9` / `#6941E0`）。
4. **原生 OOXML 工程规范**：首次写入 `notes_slide` 时确保 `presentation.xml` 注册 `<p:notesMasterIdLst>`（`scripts/native_diagrams.py` 的 `save()` 已内置自动修复）；终稿必过 `scripts/layout_audit.py`（0 缺陷）与 `ppt-master/scripts/pptx_delivery_check.py`。

---

## 二、24 种高频职场原生版式图谱

| 分类 | 编号与版式名称 | 原生结构与 YMATE 视觉做法 | 推荐实现工具 |
| --- | --- | --- | --- |
| **A. 导览与节奏** | **01** 偏置超级图形封面 | 左侧净空排标识/主副标题/渐变胶囊，右侧大尺度原生 `>` 超级图形与轨道 | `ymate-starter.pptx` P01 |
| | **02** 管理层一页摘要 | 38∶62 非对称无框分栏：左 `draw_chevron_frame` 痛点与主收益，右三图标抓手与待拍板项 | `native_ymate_brand` + `native_icons` |
| | **03** 深空反白章节过渡页 | 深空灰 `#1B1E24` 底 + 官方反白 Logo + 发光 3D 空间之门 `draw_spatial_portal` | `ymate-showcase-examples.pptx` P07 |
| **B. 纯文主张** | **04** 战略价值屋（Message House） | 浅雾顶梁深字主张 + 三图标支柱 + 底层基座 | `native_diagrams.py` (`house`) |
| | **05** 外围图标轨 + 无框多象限 | 左侧 `draw_icon_margin_rail` 导引 + 右侧纯白细十字分割无框分块 | `ymate-showcase-examples.pptx` P03 |
| | **06** 左定题右列表（35∶65） | 左侧核心定义与 `>>>` 动势，右侧 3–5 行带 `0.75 pt` 细横线与线性图标展开 | `native_diagrams.py` (`editorial` / `list`) |
| | **07** 双栏对比（现状 vs 方案） | 左右等宽无框双栏，中轴放 `draw_chevron_progression` (`>>>`) 强调跃迁方向 | `native_diagrams.py` (`comparegrid`) |
| | **08** 三至四支柱能力总览 | 纯白画布上 `draw_icon_heading(..., chevron_cue=True)` + 细竖分割线，零卡片框 | `ymate-starter.pptx` P02 |
| **C. 品牌与概念** | **09** 品牌符号延展矩阵 | 3×2 极简展示台呈现 `>` 六大原生延展（超级图形/阵列/指引/画框/微标/空间之门） | `ymate-showcase-examples.pptx` P02 |
| | **10** 空间透视概念主视觉 | 左侧核心技术宣言 + 右侧 3D `draw_spatial_portal` 演绎动捕/光场/虚拍空间 | `native_ymate_brand.py` |
| **D. 数据与查表** | **11** 单一标杆大数值聚焦 | 左侧 `draw_chevron_frame` 超大 `Inter Bold` 指标 + 右侧两条无框图标口径解读 | `native_diagrams.py` (`kpi`) |
| | **12** 左图右折角洞察（60∶40） | 左侧原生 Excel 柱/折线图（雾灰基线 vs YMATE 蓝）+ 右侧 `draw_chevron_frame` + 图标要点 | `ymate-showcase-examples.pptx` P06 |
| | **13** 多维指标小图并列 | 2–3 个同尺度原生小图横排，末端直接标值，统一 `Inter` 字号 | `native_diagrams.py` (`bars` / `trend`) |
| | **14** 瀑布图 / 增效拆解桥 | 原生堆积柱图拆解成本或效率变化，负向/关键项以深空间蓝或紫色直标 | `native_diagrams.py` (`waterfall`) |
| | **15** 高密度产品规格查表 | 雾灰表头 + `#4EA8F6` 表头底线 + 极简水平行线，单位进列头、无竖网格 | `ymate-starter.pptx` P02 |
| **E. 视觉实证** | **16** 硬件主图 + 部件引线标注 | 动捕相机/光场棚高清主图居中或偏左，细引线配线性图标直指核心部件 | `native_diagrams.py` (`camera`) |
| | **17** 全景 + 定位选框 + 局部对照 | 影棚全景标定蓝框 + 同源局部放大与三维骨骼/4DGS 网格并排 | `native_diagrams.py` (`detail` / `compare`) |
| | **18** 同基线多场景画廊 | 3 张同高图窗（传媒/机器人/文旅）共享水平基线，下方图标标题对齐 | [视觉规范](visual-system.md) |
| **F. 流程协同** | **19** 品牌折角阶段流程带 | `draw_chevron_step_ribbon`（`>` 切角流带 + 图标）+ 下方 `>>>` 价值锚点 | `ymate-showcase-examples.pptx` P04 |
| | **20** 跨角色 / 跨系统泳道图 | 角色或子系统作横向泳道、阶段作纵向列，有向箭头标明交接凭证 | `native_diagrams.py` (`lanes` / `stagegrid`) |
| | **21** 原生甘特排期与交付物 | 表格周次作列、雾灰/品牌蓝进度条、菱形里程碑、末列锁定验收交付物 | `native_diagrams.py` (`schedule`) |
| **G. 系统架构** | **22** 四层 2.5D 空间架构 + 治理脊 | 2.5D 瓷感底座 + 唯一青蓝紫焦核 + 贝塞尔流向带 + 右侧细线无套娃治理脊 | `ymate-showcase-examples.pptx` P05 |
| | **23** 数据飞轮 / 双环耦合闭环 | 原生环形/双环飞轮图 + 外围四个 `draw_icon_badge` 领域锚点 | `ymate-showcase-examples.pptx` P08 |
| **H. 决策与风险** | **24** 二维矩阵 / 优先级与行动项 | 简洁四象限或 RACI / 风险矩阵，配合状态图标、清晰文字与行动责任人 | `native_diagrams.py` (`priority` / `raci`) |
