# LUSTER Slide Layout

## 一键安装

```bash
npx -y skills@latest add Kevin-ho616/luster-slide-layout -g -y
```

需要 Node.js 22.20.0 或更高版本（含 `npx`）和 Git。此命令会全局安装 `luster-slide-layout`，并跳过确认提示。

## 使用说明

用于凌云光的产品介绍、技术评审和项目汇报。已有 PPT 原稿时，保留文案、数据、图片与备注，用公司母版调整排版。由 AI 协助策划时，从受众与目标出发，确认内容后先给分页稿，再交付可编辑的 PPTX。

用 `$luster-slide-layout` 调用。包内提供公司封面、采用 3.77 厘米宽双行股票代码标识的浅色内页母版，以及 15 页常用场景样册。另附[9 页信息密度样册](assets/density-progression-examples.pptx)，第 8 页示范 16 pt 表格正文与 11 pt 灰色表注的层级。[七页版式样张](assets/layout-color-examples.pptx)第 2 页可对照工序小标题、正文和图注。[跨页型视觉规范与样页](references/visual-system.md)涵盖设备图窗、图标、数据解读、产业链与多层架构。新增[6 页复杂内容样册](assets/complex-content-examples.pptx)，提供复杂架构、参数表和多图混排各两页。整套标准内页收紧标题区间距，配套说明见[页型索引](references/scenario-index.md#高密度复杂内容的六页样册)。全套页型禁止大面积深色色块，品牌红固定为 `#DF0011`。排版使用可编辑 PPTX 的演示工具，随包的原稿核对脚本只依赖 Python 3 标准库。

> 用 `$luster-slide-layout` 美化这份技术评审稿。保留原文、型号和单位，拉开标题与正文层级，把工序和共享平台画成可编辑的架构图。

[查看 Skill](SKILL.md) · [场景选型索引](references/scenario-index.md) · [15 页可编辑样册](assets/scenario-examples.pptx)
