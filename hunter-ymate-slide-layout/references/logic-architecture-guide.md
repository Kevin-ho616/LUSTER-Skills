# Hunter YMATE Slide Layout 原生逻辑与系统架构图增强指南

本模块将高阶商业演示的 **100% 原生可编辑 OOXML 逻辑与架构雕塑能力**（`scripts/ppt_diagram_kit.py`、`scripts/design_engine.py` 与 `references/logic-diagrams/` 六册构图方法库）深度整合进**北京元客视界科技有限公司（YMATE）** VI 体系，专用于空间智能四层平台架构、光场与动捕多源汇流、具身智能双飞轮训练闭环、方案演进与全链路标定治理脊页面。

---

## 一、核心原则：纯正 PPT 原生图形 + 去网页卡片化 + 图标与 `>` 协同

1. **零 HTML / 零网页卡片套娃 / 零栅格贴图**：严禁 HTML/CSS 渲染，也严禁在架构图里用大圆角框套小圆角卡。分层架构与治理脊一律采用**清爽直角或微倒角（`≤ 0.05`）建筑层带、`0.5–0.75 pt` 极细 `#DCE2EC` 分割线、原生贝塞尔流向带、原生矢量图标（`scripts/native_icons.py`）与右向 `>` 品牌符号（`scripts/native_ymate_brand.py`）**构建，确保在 PowerPoint 中逐字、逐形可编辑。
2. **内置 `ymate_spatial` 浅色空间瓷感 & `ymate_obsidian` 深空反白双主题**：
   - **默认浅色主题 `ymate_spatial`（常规评审与汇报页首选）**：80%–85% 面积保持光学纯白 `#FFFFFF` 与极浅冰蓝/雾灰建筑层（`#F3F5F7` / `#F7FAFD`），仅在页面**唯一核心焦核层或中枢（≤ 12% 面积）**使用青→蓝→紫品牌渐变（`#1FD3DE → #4EA8F6 → #8B67F6`），配合 `native_icons.py` 图标瞬间建立秩序。
   - **可选深空主题 `ymate_obsidian`（发布会/展陈技术总览页）**：深空灰 `#1B1E24` 底色配发光青蓝紫核心与 `draw_spatial_portal(..., mode="dark")`。
3. **严格遵守净空与字宽安全边界**：在「标准内容页-带标题」母版上，架构主体舒展排布在 `top 3.00 cm – bottom 17.00 cm`（`1.18" – 6.69"`）黄金空间内，避免挤压页眉 YMATE 标识或底部三段式页脚；所有技术口径与接口清单细节沉淀至讲者备注。

---

## 二、快速调用方式（基于 `ymate-starter.pptx`）

```python
import sys
from pathlib import Path
from pptx import Presentation

SKILL_DIR = Path("~/.agents/skills/hunter-ymate-slide-layout").expanduser()
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import ppt_diagram_kit as kit
import native_icons as ni
import native_ymate_brand as yb

prs = Presentation(str(SKILL_DIR / "assets/ymate-starter.pptx"))
slide = prs.slides.add_slide(prs.slide_layouts.get_by_name("标准内容页-带标题"))
slide.shapes.title.text = "元客视界空间智能平台四层技术架构"

theme = kit.THEMES["ymate_spatial"]  # 深空发布页可切换 kit.THEMES["ymate_obsidian"]
```

### 常用高阶原生组件与元客视界场景速查

| 业务表达任务 | 推荐原生组件 | 典型元客视界（YMATE）场景 |
| --- | --- | --- |
| **底层光学/算力 2.5D 底座** | `kit.draw_3face_plinth(..., theme)` | 高速红外相机阵列、光惯融合穿戴、多视角光场棚与边缘解算底座 |
| **平滑多源数据流向带** | `kit.draw_port_band(slide, src, dst, stops, vertical=True)` | 光学动捕/手部力觉/视频流 → 空间感知与重建引擎 → 行业应用层 |
| **唯一青蓝紫焦核层** | 原生微倒角渐变层 + `yb.draw_ymate_chevron` 极淡内水印 + `ni.draw_icon_badge` | YMATE Spatial Core（`FZMotion` + `LuStage` + `InFision` 核心引擎） |
| **无套娃右侧治理脊** | 雾灰 `#F3F5F7` 直角脊 + `ni.draw_icon` + `0.5 pt` 细分割线列表 | 亚毫米自标定、微秒同步、OpenSDK/ROS2、本地安全合规跨层脊 |
| **四阶段折角流程带** | `yb.draw_chevron_step_ribbon(..., icon_names=[...])` | 具身智能“采集 → 标定 → 重定向 → 策略训练”四步闭环 |
| **双闭环耦合飞轮** | `kit.draw_dual_coupled_loops` / `native_diagrams.py` (`twin` / `iris`) | “人类真值数采环” × “人形机器人实机泛化环”双飞轮 |
| **自由 2.5D 空间雕塑** | `de.extrude_polygon_25d` + `yb.draw_spatial_portal` | 展陈发布或重点方案页“一题一构”原创空间主视觉 |

---

## 三、深度方法论参考（`references/logic-diagrams/`）

- [01 内容逻辑原型与 22 种语法结构](logic-diagrams/01_content_and_structures.md)
- [02 光影、渐变与浅色瓷感材质规范](logic-diagrams/02_lighting_and_materials.md)
- [03 原生 OOXML 工程规范](logic-diagrams/03_ooxml_engineering.md)
- [04 12 列网格与架构排版定律](logic-diagrams/04_layout_and_typography_rules.md)
- [05 一题一构原创空间构图](logic-diagrams/05_bespoke_visual_invention.md)
- [06 303 份实图构图拆解与检索](logic-diagrams/06_reference_construction.md)（配合 `scripts/find_samples.py`）

---

## 四、双重终检门禁

1. 运行 `layout_audit.py` 确保 **`[LAYOUT AUDIT PASS] 0 defects`**（重点确认零 `E09` 卡片套娃、零 `E02/E03` 文本碰撞溢框、所有模块具备 `Icon:*` 图标引领）；
2. 运行 `ppt-master/scripts/pptx_delivery_check.py` 校验包完整性、无孤立媒体与母版页码继承。
