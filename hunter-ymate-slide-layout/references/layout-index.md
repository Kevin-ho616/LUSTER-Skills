# 元客视界（YMATE）原生版式与样张索引

新稿与重排先看[现代正文选型](editorial.md)及[七页原生样稿](../assets/editorial-examples.pptx)。只复用正文，不换公司版式。彩色强调优先使用 Logo 青紫渐变。

## [职场逻辑图样册 · 虚拟影棚协作](../assets/logic-examples.pptx)

首张为公司封面。其余页使用标准内页，备注中有阅读和改稿提示。复制时只选正文对象，保留组合和连接符，另填目标页的标题占位符。示意图和分工用于演示，按实际方案核对后再用。

| 读者的问题 | 样册页 | 选择依据 |
| --- | --- | --- |
| 系统有哪些层 | 02 分层架构 | 结构与图注同高。保留层序和各层职能。 |
| 同级事项各有什么特征 | 03 并列关系 | 等权、同尺度、共基线。并列项之间不连箭头。 |
| 换一个条件有何不同 | 04 对照 | 保持视角一致，明确唯一变化项。 |
| 哪几路输入形成结果 | 05 多路汇合 | 保留全部来源，检查各输入与输出方向。 |
| 问题能从哪些角度分解 | 06 问题树 | 同层原因可以同时成立，逐支对应检查项。 |
| 条件满足与否如何处理 | 07 判断分支 | 两条路径各有条件和动作，核对是与否。 |
| 什么时候移交给谁 | 08 角色泳道 | 每行对应一个团队，每列对应一个阶段，按箭头看交接。 |
| 谁牵头，谁配合 | 09 职责矩阵 | 直接改原生表格。行列同时表达两个维度，每行核对牵头方和标色。 |
| 复验结果如何反馈 | 10 反馈闭环 | 有明确回到起点的动作时使用。 |
| 哪些任务能同时开展 | 11 阶段路线图 | 纵向对齐并行项，汇合后再进入下一阶段。 |
| 交付前逐项核对什么 | 12 交付清单 | 每行可独立编辑。编号表示索引，末列留作勾选。 |

## 其他样册

本索引汇总 `hunter-ymate-slide-layout` 内置的 100% 原生可编辑起稿母版、8 页 YMATE 视觉与符号示范样册，以及十类 120 种自动构图入口，供快速按汇报任务选版与复用原生对象。

- **[打开官方起稿母版 ymate-starter.pptx](../assets/ymate-starter.pptx)** · [查看起稿双页预览](layout-preview.jpg)
- **[打开八页 YMATE 示范样册 ymate-showcase-examples.pptx](../assets/ymate-showcase-examples.pptx)** · [查看八页视觉预览](visual-patterns-preview.jpg)
- **[浏览十类 120 种原生构图选型表](native-atlas.md)** · **[查阅右向「A / `>`」八大延展手册](brand-symbol-system.md)**

---

## 一、按演示任务快速选页（全部 100% 原生可编辑）

| 汇报任务 | 推荐复用样页 / 生成方式 | 核心视觉特色 |
| --- | --- | --- |
| **官方浅色封面** | `ymate-starter.pptx` 第 1 页 / `ymate-showcase-examples.pptx` 第 1 页 | 左上 `.ai` 组合标识 + 右侧原生 `>` 裁切超级图形与空间轨道 |
| **品牌符号与视觉规范展示** | `ymate-showcase-examples.pptx` 第 2 页 | 一次性演示 6 种 `native_ymate_brand.py` 原生 `>` 延展 |
| **多业务/核心能力综述（去网页卡片）** | `ymate-showcase-examples.pptx` 第 3 页 | 左侧外围 `draw_icon_margin_rail` + 右侧纯白无框四象限图标分块 |
| **多阶段工艺/数采闭环流程** | `ymate-showcase-examples.pptx` 第 4 页 | `draw_chevron_step_ribbon`（`>` 切角流带 + 图标）+ 底部三栏价值锚点 |
| **空间智能分层平台与治理脊架构** | `ymate-showcase-examples.pptx` 第 5 页 | 2.5D 底座 + 唯一青蓝紫焦核层 + 贝塞尔流向带 + 无套娃细线治理脊 |
| **性能指标对比 + 大数值 KPI 聚焦** | `ymate-showcase-examples.pptx` 第 6 页 | 原生内嵌 Excel 柱形图 + 右侧 `draw_chevron_frame` 折角大数值框 |
| **旧稿识别用深空反白页（不套用）** | `ymate-showcase-examples.pptx` 第 7 页 | `#1B1E24` 深空灰渐变 + 官方 `.ai` 反白标识 + 3D 发光空间透视之门 |
| **产品线与行业落地规格对照表** | `ymate-starter.pptx` 第 2 页 | 上部无框图标三支柱 + `>>>` 过渡桥 + 雾灰表头极简水平线原生表格 |
| **循环飞轮 / 树形层级 / 矩阵 / 漏斗 / 关系图** | `ymate-showcase-examples.pptx` 第 8 页 + `scripts/native_diagrams.py` | 十类 120 种 YMATE 青紫渐变构图，外围可配 `native_icons.py` 圆章点缀 |

---

## 二、复用与二次编辑说明

1. 新建演示稿始终从 `assets/ymate-starter.pptx` 副本起稿，或使用 `python-pptx` 调用 `scripts/native_ymate_brand.py`、`scripts/native_icons.py`、`scripts/native_diagrams.py`、`scripts/ppt_diagram_kit.py` 直接拼装原生页。
2. 跨文件复制示范页时保持“保留源格式”，检查「标准内容页-带标题」母版继承、右上角 `2.28 × 0.83 cm` 官方标识与居中自动页码。
3. 交付前务必依次执行 `scripts/layout_audit.py`（须 0 缺陷）与 `ppt-master/scripts/pptx_delivery_check.py`。
