---
name: hunter-luster-render
description: Hunter Luster Render｜凌云光工业设备渲染。用户提供通用工业设备、机器视觉与幅面光电检测设备、精密三维与接触量测设备、点胶涂布与激光热压制程设备或自动化产线三维模型，要求理解部件位置、自动分材质、给 CAD 白模赋材质、搭建深浅色商业片/产品宣传片/画册灯光场景或按凌云光标准出图时使用。也响应“凌云光设备渲染”“Hunter Luster Render”和对成图的曝光、材质、灯光场景与镜头修订。支持 Blender 和 Cinema 4D（C4D、.c4d、Redshift、OctaneRender）。仅做格式转换、机械设计、尺寸分析或非工业设备场景时不自动套用。
---

# Hunter Luster Render

在本地将工业装备三维装配渲染为商业画册静帧、展厅海报、发布会主视觉（KV）或产品宣传片（TVC）关键帧。**拿到模型后必须先理解整机空间拓扑与各部件的空间位置关系，再结合四大工业设备谱系赋予完整协调的整机物理材质，最后匹配深浅色灯光场景出图与复核**，绝不把未命名 CAD 白模留成残缺泥模，也无需用户事先逐件标注。用户仅询问或要方案时按其范围处理。以用户当前指定的模型、BOM、涂装、参考图、场景氛围和机位为先。始终保留原文件，在新建输出目录处理独立副本。

## 调用前检查更新

每次调用（含同一会话再次调用）先将 `S` 定位到当前 `SKILL.md` 解析符号链接后的所在目录，运行一次下方命令。若本次已由共享入口完成同一检查，直接使用结果。

    python3 -B "$S/scripts/sync_github.py"

脚本匿名读取 `Kevin-ho616/LUSTER-Skills` 的 `main` 分支，仅跟踪 `hunter-luster-render/`。首次核对一致后记录版本，无更新直接继续。有更新时先校验、备份并拉取，成功后重读当前入口和本次所需资源。遇到离线、权限不足、版本不明、冲突或校验失败，保留原文件和版本，告知用户。仅在本地包完整时继续，下次调用再查。脚本不会上传模型、图片或本地修改。

## 第一步：理解整机空间位置与四大设备谱系

给到任何模型（含仅有零件流水号的 STEP/OBJ/STL/FBX 或未拆材质的 CAD 白模）时，先建立整机空间认知再赋材质：

1. **核查几何基准与六层空间分区**：检查格式、单位、上下轴、正操作面、总包围盒、对象层级、实例、材质槽与法线。先将整机划分为六个空间功能层（写入 `parts.json` 的 `zone` 与 `zone_counts`）：
   - `top_crown`（顶冠层：信号塔灯、FFU 层流过滤风箱、顶部提手与护栏）；
   - `outer_shell`（外围护壳层：喷涂门板、外露阳极铝型材框、多级观察窗、外凸散热百叶罩、嵌入式门锁合页、主电源隔离开关与防水维护口）；
   - `operator_front`（人机交互层：嵌入式或悬臂工业显示屏、斜置拉丝按钮板、功能按键/急停、外伸键鼠托盘与安全光幕）；
   - `work_cavity`（核心工作腔：消光黑遮光内衬、花岗石/黑阳极承重基座、龙门横梁、成对平行精磨导轨与滚珠丝杠、分度转盘、五轴 CNC 喷砂银铝夹具、坦克拖链、视觉相机/镀膜镜头/光源或点胶/量测执行头）；
   - `lower_bay`（下部电控气动仓：深灰喷塑焊接方钢底架、伺服电机、气源三联件与透明滤杯、工控机与配电端子）；
   - `base_support`（底部接地支撑层：承重不锈钢调平脚杯、微悬空万向脚轮、一体式福马轮）。
2. **识别四大工业设备谱系（`--machine`）与整机涂装母体（`--coat`）**：对照 [材质、设备谱系与空间拓扑规范](references/materials.md) 判定机型属于 `general`（通用工业与模块化连线）、`inspection`（AOI/点灯/DeMura/幅面镀硬铬镜面导辊检测）、`metrology`（3D 线激光/花岗岩基座/白陶瓷载台/远心镜头/红宝石接触测针量测）或 `process`（点胶喷射阀/防 UV 琥珀窗与三色胶筒/无色高透前推拉门/PTFE 铁氟龙/UV 固化与紫铜热压制程）。按需选配 `silver_frame`（银框白柜）、`unibody_white`（一体白柜）、`silver_white`（珍珠银白圆角罩壳）或 `dark_mid`（浅顶底+石墨深灰中段机身）。
3. **全机协调赋材质与原资产保护**：严格遵循“外亮内暗、大面柔哑、小件锐亮、功能色克制点睛”秩序。已有贴图、复杂着色节点、品牌丝印铭牌（`A06.keep`）及真实功能色自动保留；无材质白模、泥模占位材质与无意义 CAD 随机色自动按语义词库 + 六层空间共生拓扑赋予 `A`–`H` 共 90 项精密物理材质（详见 [脚本预设](scripts/finishes.py)）。若源 CAD 导出带有粗糙的未贴图默认金属/塑料槽，可加 `--restyle` 统一升级为凌云光标准工业质感（仍自动保护贴图与铭牌）。必要时在临时副本隐藏外板核查内腔光学/执行头位置后恢复可见性，单一熔合无分区网格可先用 `--split` 按连通零件拆分。

## 第二步：选配深浅色商业片、宣传片与画册灯光场景

根据交付用途从 6 套校准影棚预设（`--scene`）中选择匹配场景，详见 [商业片与深浅色灯光场景指南](references/lighting.md)：

- **浅色画册与展厅系**：
  - `catalog_light`（默认）：标准柔冷灰白无缝画册棚，纯漫射地面零杂乱倒影，脚底短实接触影，白漆层次清晰且顶置风罩不融边。
  - `pure_white`：高调纯白净底棚，内置隐藏式**双侧负补光吸光黑卡（Negative Fill）**防止纯白环境下银铝与镀铬件泛白；配合 `--transparent` 可直出无白边锯齿、带柔和接地阴影的 16 位 RGBA 免抠透明图。
  - `showroom_gray`：中冷石板灰弧形科技展厅棚，丝缎半镜面微反射地面（`R 0.28`）映出底框与脚杯柔和垂直倒影，适合旗舰单机与大型整线鸟瞰海报。
  - `cleanroom_lab`：现代洁净室与光学实验室氛围棚，机顶三排平行长条 LED 洁净灯带在圆角银白机身、幅面镜面导辊与视窗上投射出规整线性高光带，配浅灰蓝微反射环氧地坪。
- **深色与商业宣传片系**：
  - `dark_drama`：暗调重工旗舰发布会 KV 棚，深曜石暗场配底部克制追光渐晕与半反射暗台面，收窄主光拉高明暗比（`2.8:1`），双侧高能冷银窄条轮廓光刀刻般勾出折弯倒角与铝框槽线，内腔聚光凸显核心精密机构。
  - `cinema_promo`：商业宣传片（TVC）冷暖微分离立体棚，午夜深钢蓝暗场，5400K 纯净微暖主光严守白漆与品牌红色准，7200K 冰蓝银背侧轮廓光刻画金属脊线、镀膜镜片与红宝石测针。

工程立面与产线规划图可加 `--ortho` 启用零透视变形的正交相机。

## 第三步：选择渲染软件与执行闭环

- **Cinema 4D（标准 / Redshift / Octane）**：用户指定 C4D、Redshift、Octane、交付 `.c4d` 可编辑工程或输入 `.c4d` 时，按 [Cinema 4D 操作指南](references/cinema4d.md) 执行 [C4D 渲染脚本](scripts/render_c4d.py) 与 [原生渲染器适配脚本](scripts/hlr_native.py)。默认 `--engine auto`，指定第三方引擎用 `--engine redshift` 或 `--engine octane`，支持 `--scene`、`--machine`、`--coat`、`--restyle`、`--ortho` 与 `--project-only`。若把 `.blend` 转交 C4D，先用 [FBX 导出脚本](scripts/blend_to_fbx.py) 导出纯设备副本。只有 `parts.json` 状态为 `rendered` 且视觉核查过实际 PNG 才作为成图交付。
- **Blender（Cycles 5.x，默认主力路径）**：使用独立后台进程执行 [Blender 渲染脚本](scripts/render.py)。STEP/STP 先用 FreeCAD 自带 Python 运行 [STEP 转换脚本](scripts/step_to_obj.py) 转为保留父级标签的米制 Z-up OBJ 并核对零件完整性。

    BLENDER=/Applications/Blender.app/Contents/MacOS/Blender
    /Applications/FreeCAD.app/Contents/Resources/bin/python -B "$S/scripts/step_to_obj.py" "$MODEL" "$JOB/assembly.obj"
    "$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/render.py" -- "$MODEL" "$JOB/proof" --scene catalog_light --machine auto --coat auto --preview --width 1200

- **视觉复核与 `overrides.json` 精修**：首轮试光后，必须同时查看渲染 PNG 与 `parts.json`（重点核对 `zone_counts`、各部件 `zone`、`preset`、`reason` 与 `review` 列表）。核查开放工位前窗是否需设为高透 `B01.clear`、量测基座是否为花岗石 `F06`、特殊测针/胶筒/探针/主电源开关是否需精确指定子代号。编写项目的 `overrides.json`（如 `{"前推拉门#0":"B01.clear","侧窗#0":"B02","基座#0":"F06","测球#0":"F07.ruby","铭牌#0":"KEEP"}`），始终基于**原始输入模型**向新目录输出 3600 × 2400 16 位终稿，严禁对已含 HLR 影棚的 `studio.blend` 重复叠加影棚：

    "$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/render.py" -- "$MODEL" "$JOB/final" --scene dark_drama --machine metrology --map "$JOB/overrides.json"

## 第四步：分场景商业静帧验收

1. **机位、接地与构图**：指定原镜头时 Blender 用 `--keep-camera`、C4D 用 `--keep-studio`。新建英雄机位默认 85 mm 中长焦、`--azimuth 31 --elevation 11`（整线鸟瞰可抬至 `elevation 26~35`，宣传片力量感视角可压至 `elevation 4~6`）。检查四周留白、塔灯顶端、外探键鼠托盘与输送线尾端不裁切；**承重调平脚杯或福马轮底垫紧咬地面带短实接触暗影，旁侧悬空万向脚轮保持真实离地间隙且无假黑斑**。
2. **浅色场景白漆控制与金属防泛白**：在 `catalog_light`、`pure_white`、`showroom_gray`、`cleanroom_lab` 下，分区抽检顶盖、主受光白门、侧封板与下柜（避开铭牌与窄高光）。按 8 位成图 sRGB 均值，主受光大白板控制在 **`205–230`**，折弯 R 角保留 `1–2 px` 连续柔亮线，顶置白色 FFU 与背景边界清楚不融边；银色铝型材、镀铬杆与镜面导辊必须呈现清晰的明暗金属条带，绝不糊成死白。
3. **深色与宣传片场景色准及暗窗反转**：在 `dark_drama`、`cinema_promo` 或 `--coat dark_mid` 下，主受光白漆色相必须纯净中性（严禁被冷轮廓光染成廉价蓝紫塑料）；双侧冷银轮廓光连续勾勒外框与散热鳍片；**深色舱门上的观察窗与熄屏显示器必须借斜向反射旗板切出清晰的冷灰白软箱反射带（反差反转），杜绝暗门与黑窗糊成死黑**。
4. **工作腔纵深与 100% 细节质检**：工作腔消光黑后壁压暗吸光，前排五轴 CNC 喷砂银铝支架、导轨亮线、圆柱转盘、镀膜镜片、红宝石测针或琥珀点胶筒层次分明。100% 放大核查门缝、丝印铭牌、玻璃厚度边缘、紧固件高光与暗腔降噪，排除几何穿插、火点、抠图锯齿与贴图丢失。
5. **规范交付**：交付最终成图（`render.png`）、可重开编辑的工程文件（`studio.blend` 或 `studio.c4d`）、空间与材质清单（`parts.json`）及项目映射（`overrides.json`），并向用户简要说明整机空间分区结果、选用的设备谱系与灯光场景，以及任何保留或待确认的特殊部件。
