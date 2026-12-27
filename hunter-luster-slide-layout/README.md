# Hunter LUSTER Slide Layout

为凌云光的产品介绍、技术评审和项目汇报制作可编辑的 PowerPoint。可以按图挑选样页，保留原文美化现有稿件，或从文档和数据开始策划新稿。

**[按图选版](references/layout-index.md) · [下载可编辑 PPTX 索引](https://github.com/Kevin-ho616/LUSTER-Skills/raw/refs/heads/main/hunter-luster-slide-layout/references/layout-index.pptx) · [下载带书签的 PDF](https://github.com/Kevin-ho616/LUSTER-Skills/raw/refs/heads/main/hunter-luster-slide-layout/references/layout-index.pdf) · [查看 SKILL.md](SKILL.md)**

## 一键安装

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill hunter-luster-slide-layout --agent codex -g -y
```

建议使用 Node.js 22.20.0 或更高版本（含 `npx`）和 Git。示例为 Codex 全局安装 `hunter-luster-slide-layout`，跳过确认提示。使用其他客户端时，将 `codex` 换成对应的客户端标识。浏览样册可直接打开上方索引。要运行制稿脚本，请完成下方的[引擎配置](#引擎配置)。

## 自动更新

每次调用时，技能用 Python 3 和 curl 检查本目录在 `main` 上的最新提交。首次检查会核对已安装文件并把版本写入本地的 `.luster-sync-base`。之后仅在本技能更新时备份和同步文件。其他技能的提交不会触发更新。遇到网络故障或本地修改冲突时，保留原版本并提示。

## 原生图形与矢量图标生成

全程**严禁 HTML 与网页截图方式**，直接基于公司母版写入 100% 原生可编辑 PowerPoint 图形（标准内页主标题下不加小标题，留足顶部呼吸空间）。可直接描述要表达的内容，助手提取对象、方向和例外，按[十类主图方法](references/native-diagrams.md)选择构图。内置[原生图形生成器](scripts/native_diagrams.py)支持[十类 120 种构图](references/native-atlas.md)（每类 12 种），配套[原生矢量图标引擎](scripts/native_icons.py)可将内置 5,138 个 `tabler-outline` 图标及 160+ 中英文语义别名直接编译为 PowerPoint 原生 DrawingML 矢量路径，用于开放式去框分块与主图周边解说（`symbols`），告别密集网页卡片感与单调纯灰图形。主图与图标默认采用清透白底 + 凌云红 `#DF0011` 焦点 + 科技蓝/工业青绿/活力橙/精工靛蓝/暖金品牌多色体系，并强制执行「**先出初稿 `*_draft.pptx` → 终稿前真机排版质检（[layout_audit.py](scripts/layout_audit.py) + [audit_slide_craft.py](scripts/audit_slide_craft.py) + 渲染目视检查）与主动调优行距/间距/防重叠 → 零缺陷后再输出终稿**」闭环。

例如“用同一组节点，先说明一次处理到哪里结束，再说明下一轮用什么作为输入”。单向流程和反馈循环会分别构图。没有返回依据时保留单向路径。

## 九款职场版式 · 精密零件检测

[打开可编辑样册](assets/workplace-variants.pptx) · [预览九款构图](references/workplace-variants.png) · [按页码和用途选版](references/layout-index.md)

矩阵、并列、列表各有三种排法。图形、文字和表格可在 PowerPoint 里修改。中文默认用微软雅黑，英文和数字用 Arial。

## 可视化版式索引

**9 份样册 · 63 张可编辑样页 · 11 类汇报任务**。点击下表中的分类，查看每张样页的缩略图、原始标题、源文件和页码。

[![凌云光版式索引总览，点击查看全部分类和原样册页码](references/layout-index/00.jpg)](references/layout-index.md)

| 汇报任务 | 适合呈现的内容 | 合订索引中的样页 |
| --- | --- | ---: |
| [01 开场与导览](references/layout-index.md#01-开场与导览) | 建筑封面、分组目录、章节过渡 | 13–18 |
| [02 正文与配色](references/layout-index.md#02-正文与配色) | 正文留白、分组要点、颜色语义 | 19–24 |
| [03 产品与设备](references/layout-index.md#03-产品与设备) | 产品主图、设备对比、工位实拍 | 25–30 |
| [04 检测与案例](references/layout-index.md#04-检测与案例) | 缺陷定位、复核证据、客户现场 | 31–36 |
| [05 规格与选型](references/layout-index.md#05-规格与选型) | 型号、参数、不同配置的对照表 | 37–42 |
| [06 指标与趋势](references/layout-index.md#06-指标与趋势) | 折线趋势、柱形对比、降本瀑布图 | 43–48 |
| [07 流程与部署](references/layout-index.md#07-流程与部署) | 工序、交付物、部署位置、数据流 | 49–54 |
| [08 系统架构](references/layout-index.md#08-系统架构) | 系统边界、共享平台、技术与产品映射 | 55–60 |
| [09 功能与价值](references/layout-index.md#09-功能与价值) | 功能分解、产业链定位、信息屋 | 61–65 |
| [10 方案与决策](references/layout-index.md#10-方案与决策) | 方案对比、优先级矩阵、决策与行动 | 66–70 |
| [11 项目管理](references/layout-index.md#11-项目管理) | 管理层摘要、泳道图、甘特排期、风险追踪 | 71–75 |

**以跨团队泳道图为例。** 在「11 项目管理」中找到合订索引第 72 页。需要复制到自己的演示稿时，打开[职场扩展样册](assets/workplace-extension-examples.pptx)第 4 页，可直接修改任务框和连接线，也能避免带入索引的导航链接。样页中的客户、日期和数据仅供示范。

合订索引第 1 页是总览，第 2–12 页是分类导航。在 PowerPoint 放映模式或下载后的 PDF 中点击分类和缩略图前往样页，点样页右上角的标识返回分类，点「返回总览」回到首页。

## 使用示例

- **找样页**　用 `$hunter-luster-slide-layout` 找一张适合比较五种设备配置的表格，给出原样册和页码。
- **美化原稿**　用 `$hunter-luster-slide-layout` 整理这份技术评审稿。保留文案、型号、单位、图片和备注，把工序与共享平台画成可编辑的架构图。
- **局部修改**　用 `$hunter-luster-slide-layout` 只更新第 6 页图表和工作簿中的数据，保留其他页的内容与样式。
- **策划新稿**　用 `$hunter-luster-slide-layout` 根据项目周报拟一份面向管理层的汇报。先确认内容，再给分页稿，最后用公司母版生成 PPTX。

## 样册和品牌规范

| 原生 PPTX | 页数 | 可以复用的内容 |
| --- | ---: | --- |
| [标准起稿](assets/luster-starter.pptx) | 2 | 公司封面、标准内页母版与占位符 |
| [基础正文](assets/content-examples.pptx) | 2 | 标题层级、图文区与留白 |
| [典型场景](assets/scenario-examples.pptx) | 15 | 产品、案例、趋势、架构与排期 |
| [版式配色](assets/layout-color-examples.pptx) | 7 | 工序小标题、正文、图注和强调色 |
| [高密度内容](assets/dense-content-examples.pptx) | 6 | 系列参数、指标比较与长文分组 |
| [信息密度](assets/density-progression-examples.pptx) | 9 | 从单图到规格表，第 8 页示范五种配置对照 |
| [系统架构](assets/architecture-examples.pptx) | 9 | 业务边界、技术分层与数据流 |
| [复杂内容](assets/complex-content-examples.pptx) | 6 | 复杂架构、宽表与多图混排各两页 |
| [职场扩展](assets/workplace-extension-examples.pptx) | 7 | 摘要、价值屋、泳道、瀑布图、方案转型与风险追踪 |

新稿以[公司母版](references/layouts.md)和[配色规范](references/layout-color.md)为准。使用白底或浅色分区，避免大面积深色填充。品牌红 `#DF0011` 用于局部强调，内页右上角沿用宽 3.77 厘米、含股票代码 688400 的双行标识。引擎的通用风格只供构图参考。

[场景选型](references/scenario-index.md) · [24 种职场版式](references/workplace-layouts.md) · [跨页视觉规范](references/visual-system.md) · [52 条设计原则](references/rpdc-52.md) · [交付检查](references/quality.md)

## 引擎配置

内置 [PPT Master 6.6.0](references/ppt-master-engine.md)，支持资料解析、原生 PPTX 编辑、图表与矢量图形导出。素材库包括 [5 套共 12,027 个 SVG 图标](ppt-master/templates/icons/README.md)、[33 个图表参考](ppt-master/templates/charts/)、[6 个表格参考](ppt-master/templates/tables/)、[86 个布局参考](ppt-master/templates/layouts/)、[14 套风格参考](ppt-master/templates/styles/)和 [186 个音效](ppt-master/templates/sounds/)。

仓库不含本机 Python 虚拟环境。首次使用或更新后缺少 `.venv` 时，在安装目录中用 [uv](https://docs.astral.sh/uv/) 创建环境。以下为 macOS 和 Linux 示例，若安装位置不同，先切换到实际包含 `SKILL.md` 和 `ppt-master/` 的目录。

```bash
cd "$HOME/.agents/skills/hunter-luster-slide-layout"
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r ppt-master/requirements.txt
.venv/bin/python ppt-master/scripts/attribution_guard.py
```

使用引擎前先运行最后一行完整性检查。只需核对两份 PPTX 的原文、表格、工作簿、图片和备注时，可直接用 Python 3 标准库运行[核对脚本](scripts/compare_copy.py)。

```bash
python3 scripts/compare_copy.py "原稿.pptx" "排版稿.pptx"
```

[PPT Master](https://github.com/hugohe3/ppt-master) 由 Hugo He 开发，保留其 [MIT 许可](ppt-master/LICENSE)及[署名信息](ppt-master/SKILL.md)。素材来源与使用说明见[图标声明](ppt-master/templates/icons/THIRD_PARTY_NOTICES.md)和[音效声明](ppt-master/templates/sounds/THIRD_PARTY_NOTICES.md)。
