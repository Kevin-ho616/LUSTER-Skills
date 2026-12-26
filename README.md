# LUSTER Skills

凌云光的 AI 技能合集。每个技能都有独立的使用说明、脚本和素材，可以按需安装。

## 技能目录

| 技能 | 适用场景 | 快速入口 |
| --- | --- | --- |
| [Hunter LUSTER Slide Layout](hunter-luster-slide-layout/) | 制作可编辑的 PowerPoint，保留原文美化旧稿，或局部修改指定页面 | [按图选版](hunter-luster-slide-layout/references/layout-index.md) · [技能说明](hunter-luster-slide-layout/SKILL.md) |
| [Hunter YMATE Slide Layout](hunter-ymate-slide-layout/) | 为北京元客视界（YMATE）制作、保真美化或局部修改 100% 原生可编辑 PowerPoint，内置正立「A」与右向「>」品牌符号延展及矢量图标引领引擎 | [按图选版](hunter-ymate-slide-layout/references/layout-index.md) · [品牌符号](hunter-ymate-slide-layout/references/brand-symbol-system.md) · [技能说明](hunter-ymate-slide-layout/SKILL.md) |
| [Hunter 产品手册分层排版](hunter-product-manual-layout/) | 设计产品手册、操作手册及产品目录，交付可编辑源文件和 PDF | [排版与校样](hunter-product-manual-layout/references/typography-and-layout-rules.md) · [技能说明](hunter-product-manual-layout/SKILL.md) |
| [Hunter Luster Render](hunter-luster-render/) | 识别工业设备零件、匹配材质，使用 Blender 或 C4D 标准、Redshift、Octane 制作产品图 | [C4D 操作指南](hunter-luster-render/references/cinema4d.md) · [材质参考](hunter-luster-render/references/materials.md) · [技能说明](hunter-luster-render/SKILL.md) |

## 字体资源

[**凌云追光锐黑体 · Hunter Luster Sans**](fonts/hunter-luster-sans/)　Bold 0.111 · 设计评审版

英文标题、产品型号和关键数字可以这样排。点海报看大图，点动图下载带声音的宣传片。

| 杂志 | 展馆 | 包装 | 叠色 |
| :---: | :---: | :---: | :---: |
| [![跑步杂志 · Sprint](fonts/hunter-luster-sans/showcase/thumbs/08-sprint.webp)](fonts/hunter-luster-sans/showcase/posters/08-sprint.jpg) | [![美术馆外墙 · Light Show](fonts/hunter-luster-sans/showcase/thumbs/17-facade.webp)](fonts/hunter-luster-sans/showcase/posters/17-facade.jpg) | [![咖啡包装 · Crema](fonts/hunter-luster-sans/showcase/thumbs/10-espresso.webp)](fonts/hunter-luster-sans/showcase/posters/10-espresso.jpg) | [![彩色分光 · Spectrum](fonts/hunter-luster-sans/showcase/thumbs/25-spectrum.webp)](fonts/hunter-luster-sans/showcase/posters/25-spectrum.jpg) |

| [快剪版 · 约 70 秒](https://raw.githubusercontent.com/Kevin-ho616/LUSTER-Skills/main/fonts/hunter-luster-sans/showcase/films/hunter-luster-sans-fast.mp4) | [展示版 · 约 75 秒](https://raw.githubusercontent.com/Kevin-ho616/LUSTER-Skills/main/fonts/hunter-luster-sans/showcase/films/hunter-luster-sans-full.mp4) |
| :--- | :--- |
| [![车载仪表、展馆广告与航站楼的应用片段](fonts/hunter-luster-sans/showcase/films/fast.webp)](https://raw.githubusercontent.com/Kevin-ho616/LUSTER-Skills/main/fonts/hunter-luster-sans/showcase/films/hunter-luster-sans-fast.mp4) | [![R 的切角、产品包装、杂志与腕表界面片段](fonts/hunter-luster-sans/showcase/films/full.webp)](https://raw.githubusercontent.com/Kevin-ho616/LUSTER-Skills/main/fonts/hunter-luster-sans/showcase/films/hunter-luster-sans-full.mp4) |

[浏览全部 28 张海报](fonts/hunter-luster-sans/#展示海报) · [安装、用法与许可说明](fonts/hunter-luster-sans/) · [下载独立字体包（ZIP）](https://raw.githubusercontent.com/Kevin-ho616/LUSTER-Skills/main/fonts/hunter-luster-sans/HunterLusterSans-Bold-0.111.zip)

字体含英文字母、数字及常用符号，不含汉字。桌面字体需单独安装，使用前请查看授权说明。

## 安装到 Codex

准备好 Node.js、npx 和 Git 后，按需运行对应的安装命令。

**Hunter LUSTER Slide Layout · 演示文稿排版**

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill hunter-luster-slide-layout --agent codex -g -y
```

**Hunter YMATE Slide Layout · 元客视界演示文稿排版**

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill hunter-ymate-slide-layout --agent codex -g -y
```

**Hunter 产品手册分层排版**

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill hunter-product-manual-layout --agent codex -g -y
```

**Hunter Luster Render · 凌云光设备渲染**

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill hunter-luster-render --agent codex -g -y
```

按工作流选用 Blender 5.x 或 Cinema 4D。C4D 标准渲染器已实测出图。Redshift 已验证原生材质与工程重开，Octane 已通过参数模拟测试。两者出图都需要对应插件、授权与设备，尚未实测成图。从 `.blend` 转入 C4D 需要 Blender，使用随包脚本转换 STEP/STP 需要 FreeCAD。详见[运行环境和使用说明](hunter-luster-render/README.md)。

如果 Git 克隆超时，可以[下载仓库 ZIP](https://codeload.github.com/Kevin-ho616/LUSTER-Skills/zip/refs/heads/main)。解压后，在解压后的仓库根目录中运行以下命令。安装元客视界演示文稿、产品手册或设备渲染技能时，将 `hunter-luster-slide-layout` 换成 `hunter-ymate-slide-layout`、`hunter-product-manual-layout` 或 `hunter-luster-render`。

```bash
npx -y skills@latest add . --skill hunter-luster-slide-layout --agent codex -g -y
```

## 调用示例

> 用 $hunter-luster-slide-layout 找一张能对比五种设备配置的样页，告诉我样册名称和页码。

> 用 $hunter-ymate-slide-layout 为元客视界具身智能与动捕光场方案制作一套 100% 原生可编辑 PPT，按初稿质检精修后交付终稿。

> 用 $hunter-product-manual-layout 保留原文和产品图片，先试排封面、产品页和参数页。

> 用 $hunter-luster-render 给这台检测设备渲染一张浅灰背景的产品图，保留按钮和铭牌，检查白色面板曝光。

浏览演示文稿版式可以直接打开[样页索引](hunter-luster-slide-layout/references/layout-index.md)。制作或编辑 PPTX 前，请按[引擎配置](hunter-luster-slide-layout/README.md#引擎配置)准备 Python 环境。

## 收录新技能

在仓库根目录下为每个技能建立独立文件夹，以 `<技能名>/SKILL.md` 为入口。把使用说明写在同目录的 `README.md`，按需附带脚本、参考资料和素材，再将技能和使用场景加入上方目录。安装命令中的 `--skill` 对应技能名。

每个技能独立记录版本。Hunter Luster Render 的随包脚本只检查和拉取更新，发布本地修改须由用户明确选择。其他技能沿用各自的同步约定。

- **调用前检查更新**。在 `SKILL.md` 的业务步骤前写明更新流程。每次调用只检查 `main` 上本技能目录的最新提交。首次核对文件后记录本地版本。发现更新先备份、同步并校验，再重读入口。遇到冲突时保留本地修改，待合并并验证后再更新版本记录。
- **本地更新后回传**。已获授权的维护环境在验证通过后自动提交本次修改，并核对 GitHub 上的文件。只提交当前技能的相关文件，排除项目稿件、凭据和本机配置。普通安装和拉取更新不会触发上传。
