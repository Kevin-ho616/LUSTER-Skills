# Hunter Product Manual · 产品手册分层排版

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

## 自动更新

每次调用时，支持执行脚本的客户端会按技能入口运行[随包脚本](scripts/sync_github.py)，只检查本技能在 GitHub 主分支的更新。需要 Python 3.9 或更高版本和网络连接。公开仓库无需登录，也无需安装其他 Skill。想手动检查时，在本技能目录运行 `python3 -B scripts/sync_github.py`。

首次运行会核对文件并记录版本。发现更新后，脚本只拉取本技能的变更，将被替换的文件备份至 `~/.codex/skill-backups/hunter-product-manual-layout/`，校验成功后本次任务即使用新版。断网或本地修改冲突时保留原版，下次再查。脚本不会上传本地文件或启动后台服务。
