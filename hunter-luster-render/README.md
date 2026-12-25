# Hunter Luster Render · 凌云光工业设备渲染

面向通用工业装备、机器视觉与幅面光电检测设备、精密三维与接触量测设备、点胶涂布与激光热压制程装备的商业级三维渲染技能。拿到模型后先理解整机六层空间位置与部件装配拓扑，再按 `A`–`H` 八大类 90 项工业物理材质预设赋予协调统一的整机质感，支持 **24 套商业影棚级场景预设（基础商业影棚十一款 + 四大进阶质感类十三款）**。未指定背景时先列出场景供用户单选或多选套图，出图过程内置**「试渲自检 → 自主精修 → 复检验收」闭环优化机制**，确保交付即成片。保留原始几何、功能色、铭牌贴图及已精制材质节点。

## 支持的设备谱系与灯光场景

- **四大设备谱系（`--machine`）**：`general`（模块化整线/通用机柜/FFU/三联件）、`inspection`（AOI/点灯/DeMura/线阵相机/幅面镀硬铬镜面导辊/镀金探针）、`metrology`（3D 线激光/花岗岩气浮基座/白陶瓷载台/远心镜头/红宝石接触测针）、`process`（压电点胶阀/防 UV 琥珀窗与三色胶筒/毛细针头/PTFE 铁氟龙/UV 固化与紫铜热压件），默认 `auto` 自动识别。
- **二十四套商业影棚与空间场景预设（`--scene`）**：
  - 基础商业影棚十一款：`catalog_light`（默认浅灰影棚）、`pure_white`（高调纯白影棚）、`basic_warm_white`（暖白象牙影棚）、`basic_silver_satin`（亮银白倒影影棚）、`transparent_png`（一键透明底影棚 PNG）、`basic_mid_gray`（德系标准中灰影棚）、`basic_dark_gray`（沉稳深灰丝缎影棚）、`dark_drama`（黑底旗舰追光影棚）、`basic_royal_blue`（科技宝蓝影棚）、`cinema_promo`（午夜深蓝冷暖商业影棚）、`basic_deep_teal`（深青蓝光电影棚）。
  - 一、进阶矿物色与特色调性影棚：`warm_greige`（暖岩灰建筑美学影棚）、`glacier_blue`（冰川浅青蓝光学影棚）、`basic_black`（极简纯黑净底影棚）。
  - 二、真实材质地面与无缝展厅：`showroom_gray`（中冷石板灰丝缎展厅）、`micro_cement`（微水泥清水混凝土展厅）、`slate_bench`（磨砂暗石板精密台面）、`tech_grid`（极淡工程基准网格地坪）。
  - 三、建筑光影与几何构图棚：`cleanroom_lab`（洁净室平行长条灯带棚）、`arch_gobo`（建筑百叶斜射光影棚）、`museum_plinth`（极简悬浮展台发布会棚）。
  - 四、克制虚化的实景工业空间：`cleanroom_env`（无尘车间实景虚化空间）、`factory_hall`（现代智慧工厂展厅空间）、`optical_darkroom`（精密光学暗室实验室）。
- **整机外观涂装母体（`--coat`）**：`auto`、`silver_frame`（银框白柜）、`unibody_white`（一体折弯白柜）、`silver_white`（珍珠银白圆角罩壳）、`dark_mid`（浅灰白顶底 + 石墨深灰中段机身，自动增强暗窗反射分离度）。

详见 [材质与四大设备谱系规范](references/materials.md) 与 [商业片与深浅色灯光场景指南](references/lighting.md)。

## 在 Cinema 4D 中使用

已有本地包时，解压并保留 `scripts` 目录。在 C4D 中打开设备，运行 `scripts/render_c4d.py`，选择输出位置、预览尺寸与浅色画册/暗调商业影棚。详见 [Cinema 4D 操作指南](references/cinema4d.md)。原生 C4D 工程无需安装 Blender，支持标准、Redshift 与 Octane。

| 渲染器 | 材质和布光 | 验证范围 |
| --- | --- | --- |
| 标准 | GGX 导体/电介质菲涅尔、分级透明件、24 套商业影棚/布景预设与屏幕斜反射卡 | C4D 2023.2.2 实际出图通过 |
| Redshift | RS Standard Material（90 项预设含专属折射率）、物理区域灯组、无缝弧形背景 | 3.5.14 已生成并重开工程核对节点。测试环境缺渲染授权，未验证成图 |
| OctaneRender | Universal 材质、Octane LightTag 和工程级 Path Tracing 采样 | 已核对插件参数并模拟测试，未在装有 Octane 的主机上验证工程和成图 |

## 安装到 Codex

准备好 Node.js、npx 和 Git，在终端运行以下命令。

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill hunter-luster-render --agent codex -g -y
```

手动安装时，将整个 `hunter-luster-render` 目录放进客户端的技能目录，保留子目录结构。

| 本地依赖 | 用途 |
| --- | --- |
| Blender 5.x，含 Cycles（自动启用 Metal/OptiX/CUDA/HIP GPU 加速）和内置 Python | 读取 BLEND、OBJ、GLB/glTF、FBX、STL，完成空间拓扑赋材质、高反差金属高光场与 24 套商业影棚/实景空间高纯净度渲染，或将 BLEND 转为 FBX |
| Cinema 4D，已用 2023.2.2 桌面版验证 | 读取 C4D、FBX、OBJ、STL，生成可编辑 C4D 工程和静帧 |
| Python 3，建议 3.9 或以上 | 检查技能更新与共享拓扑规则，仅使用标准库 |
| FreeCAD 自带的 Python 环境（可选） | 将 STEP/STP 转为保留父级与零件标签的真实尺寸米制 OBJ |

[技能入口](SKILL.md) 中的应用路径以 macOS 为例。其他系统请使用实际的可执行文件路径。

## 使用示例

附上三维文件和必要的贴图。即使输入为纯零件编号的 CAD 白模，也会先按六层空间位置理解部件角色并赋予完整协调的整机材质。

> 用 $hunter-luster-render 先识别这台 CAD 白模设备的内外空间部件，按 3D 量测设备匹配花岗岩基座、导轨和光学扫描头材质，出一张标准画册图和一张暗调发布会 KV。

> 用 $hunter-luster-render 给这台点胶检测一体机换上珍珠银白罩壳、防 UV 琥珀侧窗和高透前推拉门，用商业宣传片冷暖影棚渲染工位质感。

> 用 $hunter-luster-render 给这台深色中段外观检测机制作展厅灰棚效果图，保留机身标识，拉开石墨门板与观察窗的反光层次。

> 用 $hunter-luster-render 在 C4D 里用 Redshift 搭建暗调商业棚并匹配整机材质，交付可编辑工程。

## 输出

- 成功渲染后输出 `render.png`（默认新机位 3600 × 2400、16 位 PNG；开启 `--transparent` 时输出带独立接地柔和阴影的 RGBA 透明抠图）。
- `studio.blend` 或 `studio.c4d` 保留可编辑的相机、灯光、反光旗板、模型和材质。
- `parts.json` 记录整机空间分区统计（`zone_counts`）、检测机型（`machine`）、场景预设（`scene`）、硬件加速设备与采样（`device`、`samples`）、渲染后自动色阶质检指标（`qa_metrics`）、各零件所在空间层（`zone`）、材质匹配依据和待复核清单（`review`）。人工修订时另保留 `overrides.json`。

## 更新与离线使用

通过技能客户端调用时，客户端按照 [SKILL.md](SKILL.md) 运行 [更新脚本](scripts/sync_github.py)。脚本匿名读取仓库 `main` 分支中本技能目录的最新提交，无需 GitHub 账号或额外管理器。首次核对一致后在本地保存 `.luster-sync-base`。更新前校验文件，将需要改写的旧文件备份至 `~/.codex/skill-backups/hunter-luster-render/`。

断网、权限不足、文件冲突或校验失败时，保留本地版本并报告原因。文件完整时可以离线使用，下次调用再查。更新脚本不会上传三维模型、贴图、渲染结果或本地修改。
