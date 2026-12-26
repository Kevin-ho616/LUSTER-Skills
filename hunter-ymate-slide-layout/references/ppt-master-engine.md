# PPT Master 引擎与素材库集成手册（Hunter YMATE Slide Layout 版）

本技能在 `ppt-master/` 目录下完整内置了 **PPT Master v6.6.0**（MIT License）的原生脚本引擎、原生编辑工作流、质量门禁、**5,138 个 `tabler-outline` 与 1,055 个 `tabler-filled` 矢量图标库**以及图表/表格参考模板，并在其中预置注册了元客视界原生品牌工作区：

- **元客视界品牌工作区**：`ppt-master/templates/brands/ymate`（已在 `ppt-master/templates/brands/brands_index.json` 注册，内含源自官方 `.ai` 定稿的 6 套透明 PNG 标志与 `design_spec.md`）。

## 核心原则：品牌规范与“零 HTML”红线优先

1. **品牌规范始终服从本技能**：PPT Master 是通用底层引擎，制作北京元客视界科技有限公司演示稿时，母版、色彩、右向「A / `>`」符号、字体与防网页化规范始终以本技能 `SKILL.md` 及 `assets/ymate-starter.pptx` 为唯一权威。
2. **严禁使用任何 HTML/SVG 截图化整页路线**：只取 PPT Master 的原生文档解析、原生 PPTX 局部编辑、矢量图标库（通过 `scripts/native_icons.py` 直接编译为 DrawingML `<a:custGeom>`）以及包结构交付门禁（`pptx_delivery_check.py`）。

## 常用内置工具命令（均使用 `${SKILL_DIR}/.venv/bin/python`）

| 任务 | 内置脚本路径 | 说明 |
| --- | --- | --- |
| **终稿包结构交付检查** | `ppt-master/scripts/pptx_delivery_check.py <deck.pptx>` | 校验 ZIP 完整性、关系链、字体声明、内嵌媒体与母版结构 |
| **原生局部编辑工作流** | `ppt-master/workflows/edit-native-pptx.md` | 仅修改指定页、保留原母版与动效的标准操作流程 |
| **多格式源资料解析** | `ppt-master/scripts/`（PDF / DOCX / XLSX 解析器） | 从客户需求文档、产品规格表或研究报告提取结构化事实 |
| **原生矢量图标库** | `ppt-master/templates/icons/tabler-outline/` | 由 `scripts/native_icons.py` 直接转为单个可编辑 `<a:custGeom>` 形状，严禁转 PNG 贴图 |
| **版权与来源检查** | `ppt-master/scripts/attribution_guard.py` | 校验外部引用归属，避免误带第三方样稿版权信息 |
