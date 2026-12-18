# Hunter 产品手册分层排版

[技能入口](SKILL.md) · [排版与校样规则](references/typography-and-layout-rules.md) · [InDesign 与 Illustrator 实务](references/indesign-layout-and-illustrator-transfer.md)

用于产品手册、操作手册、宣传册和产品目录。先确认标题层级与正文归属，再按装订方式设计对页、母版、文字和表格。可以只做方案，也可以交付可编辑的 INDD、IDML、AI 文件和阅读或印刷 PDF。

## 安装到 Codex

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill hunter-product-manual-layout --agent codex -g -y
```

## 调用示例

> 用 $hunter-product-manual-layout 梳理这份产品手册的标题层级和正文归属，先给结构草图，确认后再排版。

> 用 $hunter-product-manual-layout 保留原文和产品图片，先试排封面、产品页和参数页，按左装订展示完整对页。

## 制作与校样

按交付格式准备 InDesign、Illustrator 或相应 PDF／矢量排版工具；需要生成视觉素材时，还需可用的 GPT Image 工具。具体制作和验收要求见 Skill 原文。

代表页试排与终稿验收可查阅 [12 条排版规则与 8 条专业校样方法](references/typography-and-layout-rules.md)。使用原生编辑软件时，可对照 [InDesign 排版技巧与 Illustrator 复用](references/indesign-layout-and-illustrator-transfer.md)检查父版、样式和表格。

## 更新

每次调用前先检查本目录在 GitHub 上的更新。有新版本时，先备份、合并并校验，再使用新版。离线时沿用本地版本，遇到合并冲突会保留原有修改并说明原因。
