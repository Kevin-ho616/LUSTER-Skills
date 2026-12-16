---
deck_id: luster
kind: deck
category: brand
summary: 凌云光技术股份有限公司（LUSTER）标准浅色演示母版工作区，覆盖封面、目录、章节过渡、标准内容页与收尾页，适用于公司汇报、产品方案、技术评审与项目推进。
keywords: [凌云光, LUSTER, 机器视觉, 企业汇报, 解决方案, 技术评审]
primary_color: "#DF0011"
canvas_format: ppt169
canvas_width: 1280
canvas_height: 720
canvas_viewbox: "0 0 1280 720"
source_canvas_width: 1280
source_canvas_height: 720
source_viewbox: "0 0 1280 720"
replication_mode: fidelity
native_structure_mode: structured
page_count: 5
---

# 凌云光（LUSTER） — Design Specification

## I. Template Overview

| Application context | Definition |
| --- | --- |
| Recurring presentation family | 凌云光公司汇报、产品与行业解决方案宣讲、技术评审、项目进展与立项汇报 |
| Intended audiences and outcomes | 面向公司管理层、客户决策人、质量与工艺团队及视觉工程人员；帮助听众快速理解判断、核查数据与图证、对齐排期与行动决策 |
| Delivery and reading assumptions | 兼顾会议现场投影与会后流转复核；保持高留白与清晰字级层级，结论与口径边界同页可见 |
| Representative narrative/page roles | 覆盖公司封面、三栏任务目录、问题驱动章节过渡、标准内容页与收尾页；正文区按材料选用 24 种职场版式与 RPDC 52 条原则验收 |

- 视觉基调源自《凌云光-2025年PPT模板-浅色-2025-04.pptx》及《AI+Vision 助力锂电极限制造》（2026 年 11 月版）：封面以右侧建筑主视觉配左侧大标题，内页以纯白画布、左上品牌红竖线、右上含股票代码的双行标识与标准三段页脚构成克制而权威的工程美学。
- 结构上分为两个可复用 Master 家族：`LUSTER Cover`（封面与收尾）与 `LUSTER Content`（目录、章节与标准正文）。

## II. Color Scheme

| Role | Color | Application |
| --- | --- | --- |
| Brand red | #DF0011 | 标题左侧红竖线、核心焦点强调、小图标和小色标 |
| Deep slate | #354750 | 浅色分区上的标题和表头文字 |
| Secondary slate | #526771 | 线稿矢量图标、基线对比系列与弱强调边条 |
| Soft red tint | #FFEAEA | 风险状态指示底色 |
| Soft slate tint | #F0F2F3 | 中立模块、表格斑马纹与辅助目标区 |
| Primary ink | #1E1E1E | 页标题、分组小标题与核心正文 |
| Muted text | #555B61 | 辅助解释、图注与口径说明 |
| Footer gray | #A6A6A6 | 页脚网址、页码与保密字样 |
| White | #FFFFFF | 标准内容页主画布 |

全套禁止大面积深色色块。表头使用浅灰 `#E8EAEC` 配深灰粗体，架构、顶梁和章节区使用浅青灰 `#DCE8E7` 配深色字，图表柱形使用浅色。不在母版画布上方保留配色色样。

## III. Typography

| Role | Font stack | Application |
| --- | --- | --- |
| Chinese title and body | `"Microsoft YaHei", "PingFang SC", Arial, sans-serif` | 封面大标题、内页标题、分组标题、正文与表格 |
| Latin label and folio | `Arial, "Microsoft YaHei", sans-serif` | 型号、数值、坐标轴、网址与页码 |

- 内页标题 28 pt 粗体单行不越界；分组标题、正文和图注优先按 21、16、11 pt 试排。导语紧随主标题，相关图表与说明成组调整。

## IV. Signature Design Elements

- **封面与收尾（LUSTER Cover Master）**：全出血浅灰蓝天建筑背景（`cover_bg.png`），建筑主体在右，左侧留足浅色净空区排布标题、副标题、署名与日期；右上角保留含股票代码（688400）的官方标识（`logo_cover.png`）。
- **标准内页（LUSTER Content Master）**：纯白画布，左上 `x=54 y=33` 品牌红竖线（`5×48 px`），紧邻黑色粗体标题占位符；右上 `logo_cover.png` 为含 688400 的双行标识，等比宽 3.77 厘米，右对齐正文并与红竖线垂直居中；页脚固定左下 `www.lusterinc.com`、居中自动页码、右下 `LUSTER Confidential`。
- **去框化与克制用色**：内容区优先用留白差与细分隔线（`#C2C9CE`）组织层级，不为普通正文套装饰边框或阴影。

## V. Page Roster

| File | Master | Layout key | PowerPoint picker name | Visual character | Reusable slots |
| --- | --- | --- | --- | --- | --- |
| `01_cover.svg` | LUSTER Cover | cover | 凌云光 · 封面 | 建筑居右、左侧标题簇、右上股票代码标识 | 主标题、副标题、署名、日期 |
| `02_toc.svg` | LUSTER Content | agenda | 目录导览页 | 标准红线页眉 + 三栏汇报任务目录 | 页面标题、三栏分组与条目、页码 |
| `03_chapter.svg` | LUSTER Content | section | 章节过渡页 | 标准红线页眉 + 浅青灰底深字章节区 | 章节主题、过渡问题、章节路线、页码 |
| `04_content.svg` | LUSTER Content | content | 标准内容页-带标题 | 红竖线标题 + 宽幅留白开放正文区 + 溯源底注 | 页面标题、开放正文对象区、口径来源、页码 |
| `05_ending.svg` | LUSTER Cover | closing | 凌云光 · 结束页 | 建筑居右、左侧致谢与联络信息 | 结束标题、副标题、联系方式 |

## VI. Assets

| File | Intended usage |
| --- | --- |
| cover_bg.png | 封面与结束页全出血建筑背景（1673 × 940 px） |
| logo_cover.png | 全套页面右上角含股票代码 688400 的双行标识（474 × 115 px） |
