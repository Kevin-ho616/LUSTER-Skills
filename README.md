# LUSTER Skills

凌云光的 AI 技能合集。每个技能都有独立的使用说明、脚本和素材，可以按需安装。

## 技能目录

| 技能 | 适用场景 | 快速入口 |
| --- | --- | --- |
| [LUSTER Slide Layout](skills/luster-slide-layout/) | 制作可编辑的 PowerPoint，保留原文美化旧稿，或局部修改指定页面 | [按图选版](skills/luster-slide-layout/references/layout-index.md) · [技能说明](skills/luster-slide-layout/SKILL.md) |

## 安装到 Codex

安装演示文稿排版技能需要 Node.js、npx 和 Git。在终端运行以下命令即可全局安装。

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill luster-slide-layout --agent codex -g -y
```

如果 Git 克隆超时，可以[下载仓库 ZIP](https://codeload.github.com/Kevin-ho616/LUSTER-Skills/zip/refs/heads/main)。解压后，在包含 `skills` 文件夹的目录中运行以下命令。

```bash
npx -y skills@latest add . --skill luster-slide-layout --agent codex -g -y
```

安装后可以在 Codex 中试用。

> 用 $luster-slide-layout 找一张能对比五种设备配置的样页，告诉我样册名称和页码。

浏览版式可以直接打开[样页索引](skills/luster-slide-layout/references/layout-index.md)。制作或编辑 PPTX 前，请按[引擎配置](skills/luster-slide-layout/README.md#引擎配置)准备 Python 环境。

## 收录新技能

每个技能放在 `skills/<技能名>/` 下，以 `SKILL.md` 为入口。把使用说明写在同目录的 `README.md`，按需附带脚本、参考资料和素材，再将技能和使用场景加入上方目录。安装命令中的 `--skill` 对应技能名。
