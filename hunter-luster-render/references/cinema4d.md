# Hunter Luster Render · Cinema 4D

适用于静态工业设备。可在渲染设置中选择标准、Redshift 或 Octane。新建摄影棚会生成可编辑的材质、灯光、相机和地面。直接运行脚本无需安装 AI 客户端、网络服务或额外的 Python 包。独立脚本包不自动更新。

## 在 C4D 中直接运行

1. 解压脚本包，将 `render_c4d.py`、`hlr_native.py`、`finishes.py` 一起放在 `scripts` 下。在 C4D 中打开设备文件，确认单位、上下轴、材质标签、外部贴图及设备正面。新建摄影棚时，只保留设备及其零件，避免把原来的布景网格计入构图。
2. 先确认渲染设置中的引擎与工程一致。进入「扩展 → 用户脚本 → 运行脚本」，选择 `scripts/render_c4d.py`。也可以在脚本管理器中打开这个文件并执行。如提示找不到材质表，选择同目录下的 `finishes.py`。
3. 选择输出位置。Redshift 和 Octane 会先询问是否只生成工程。选「是」输出工程和清单，选「否」进入渲染流程。接着在预览提示中选「是」出 960 像素宽的预览，选「否」出主图。脚本复制当前文档，在所选位置新建带时间的 HLR 文件夹。渲染期间界面可能暂时无法操作。
4. 如已出图，打开 `render.png` 与 `parts.json`，检查白漆、观察窗、标识和内部机构。打开 `studio.c4d` 可调整相机、灯光和材质。如果已手动微调，直接在这个工程里提高采样并渲染。若预览无需调整，可回到原始模型再次执行脚本，选「否」出高采样主图。交接时连同 `tex` 等外链目录一起交付。

原工程已有灯光、天空、地面或 HLR 摄影棚时，桌面入口会沿用原布光，需要先绑定渲染相机。只想沿用原相机时，也需自行准备原场景灯光。自动选择会沿用原有 Redshift 或 Octane。要切换引擎，先准备只有设备的独立副本，检查原有材质兼容性。脚本保留已有节点，不能在第三方引擎之间无损转换节点或摄影棚。原有物理渲染器仅提供保留原棚的路径，未做成图验证。

## Redshift 与 Octane

插件必须在当前 C4D 中成功加载。渲染需要相应的授权与计算设备。已有影棚保留其灯光和采样。新影棚采用五盏区域灯、85 mm 镜头和弧形背景。用 Key 塑造白漆，Strip 与 Rim 刻画折边，Work light 提亮内腔，Reflection 控制玻璃反射。各引擎的能量单位与色彩管理不同，先检查显示变换和曝光，再调灯光。

| 引擎 | 新建材质 | 新建影棚的采样起点 |
| --- | --- | --- |
| Redshift | 用 RS Standard Material 连接 Surface，写入线性底色、金属度、反射粗糙度、IOR 和折射 | 预览 4–64，主图 16–256，误差阈值分别为 0.04 和 0.01。实际采样受自动模式影响 |
| Octane | 用 Universal 材质配置 GGX、Albedo、Metallic、粗糙度、IOR 与透射，给面光源绑定 Octane LightTag | 工程开放内核覆盖时选 Path Tracing，预览 128、主图 1024。若清单中出现内核提示，在渲染设置中手动复核采样 |

**验证范围**　C4D 2023.2.2 标准渲染器已出图。Redshift 3.5.14 已验证 52 项材质生成、Surface 连接、工程保存重开、相机与灯光。测试环境没有可用的 Redshift 渲染许可证。Octane 已参照 OTOY 两版 C4D 插件的参数定义，用模拟对象在 C4D 内测试 52 项材质、区域灯和采样参数，尚未用实际插件保存或渲染。两种第三方引擎均需在目标工作站试光验收。

**首次检查**　用只有设备的副本出小图。重开 `studio.c4d`，确认渲染器、相机、五盏灯及材质编辑器中的节点。检查白漆 A01 为非金属、粗糙度 0.46，导轨 D04 金属度 1、粗糙度 0.21，观察窗 B01 有透射，铭牌沿用原材质。核对贴图和文字后再出终稿。保留原棚时按源工程核对灯光数量。

`parts.json` 的 `engine` 为实际选择，`notices` 提示需要手动检查的设置。`project_saved` 表示工程已保存，`rendered` 表示已输出 PNG，`render_failed` 和 `png_failed` 分别表示渲染或写图失败。失败时先检查对应插件的日志、授权、算力和贴图。缺少插件时停止，不自动使用其他引擎。

有关节点与参数，请参阅 [Maxon Redshift 开发指南](https://developers.maxon.net/docs/cpp/2024_4_0/page_manual_redshift_rendrer.html)、[OTOY Universal 材质](https://docs.otoy.com/cinema4d/UniversalMaterial.html) 和 [Octane 内核设置](https://docs.otoy.com/cinema4d/LiveViewerSettings.html)。

## 通过技能或 C4D Python 执行

优先在可用的桌面版 C4D 内置 Python 中运行，支持已打开的文档或绝对文件路径。下面的示例在脚本管理器里执行，先替换两个路径。输出目录必须是尚不存在的新目录。用外部客户端连接时，若等待超时，先检查工程与 PNG 是否已生成，避免重复启动。

```python
import c4d
import sys
from pathlib import Path

S = Path("/path/to/hunter-luster-render")
JOB = Path("/path/to/work")
sys.path.insert(0, str(S / "scripts"))
try:
    import render_c4d as hlr
    model = c4d.documents.GetActiveDocument()
    hlr.run(model, JOB / "proof", preview=True, keep_studio=None)
finally:
    sys.path.pop(0)
```

- `engine="auto"` 按原工程选择。也可指定 `"standard"`、`"redshift"`、`"octane"`。仅交付工程加 `project_only=True`。例如 `hlr.run(model, JOB / "rs", engine="redshift", project_only=True, keep_studio=None)`。使用 Octane 试光可写 `hlr.run(model, JOB / "oct", engine="octane", preview=True, keep_studio=None)`。两个示例分别使用适合该渲染器的设备副本。
- `model` 也可传入 `.c4d`、`.fbx`、`.obj` 或 `.stl` 的绝对路径。交换格式依赖本机导入器。STEP 先经可用的 CAD 导入器或转换工具处理。核对实际尺寸、坐标方向、层级、实例和材料分区。
- `keep_studio=None` 自动识别原棚，`True` 保留原相机、灯光和画幅比例，`False` 新建标准摄影棚并拒绝重复布光。新增相机为 85 mm，默认 `azimuth=31, elevation=11`，Y 向上，方位角从 −Z 朝 +X 计算。
- 使用原始输入出终稿时，可调用 `hlr.run(model, JOB / "final", overrides=JOB / "overrides.json", keep_studio=None)`。无人工映射时省略 `overrides`。默认新画幅 3600 × 2400、16 位 PNG，`width` 可指定宽度。
- 只有在本机 c4dpy 已通过独立授权并能运行时才走命令行。以下命令中的 C4DPY 是可执行文件，S 是包根目录，MODEL 是输入文件，JOB 是工作目录。已有摄影棚时加 `--keep-studio`，需要项目映射时加 `--map "$JOB/overrides.json"`。

```bash
"$C4DPY" "$S/scripts/render_c4d.py" "$MODEL" "$JOB/proof" --engine auto --preview
"$C4DPY" "$S/scripts/render_c4d.py" "$MODEL" "$JOB/rs" --engine redshift --project-only
"$C4DPY" "$S/scripts/render_c4d.py" "$MODEL" "$JOB/oct" --engine octane --preview
```

## 从 Blender 转入

在已安装 Blender 5.x 的电脑上运行以下命令。BLENDER 指向 Blender 程序，MODEL 指向原始 BLEND 文件，JOB 已存在，目标 FBX 文件应为新文件。

```bash
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/blend_to_fbx.py" -- "$MODEL" "$JOB/model.fbx"
```

脚本导出当前视图层内可见且允许渲染的设备网格、文字、曲线、曲面与空对象，不导出相机、灯光和动画。可见的布景网格也会被导出，先在副本中隔离设备。FBX 无法完整保留着色节点、约束和部分实例。打开 FBX 后对照源文件检查标识、贴图、朝向、总尺寸及零件数量。字体转为几何后，对象类型和数量可能改变。

## 复核材质与白漆曝光

1. 参考 `references/materials.md` 和 `scripts/finishes.py`。独立零件按对象名匹配，同一网格用材质标签绑定的选集分区。保留已有或继承的材质、标识、实例和隐藏件。仅凭形状或父级推断的材质写入 `candidate`，列入 `review` 待核，不直接替换。没有材质标签的裸选集须先绑定标签。合并且没有分区的网格需先拆分或建立选集。
2. 检查 `parts.json` 中的 `id`、`selection`、`original`、`material` 和 `reason`。已有的 CAD 占位材质也会被保留。需要替换时，新建 UTF-8 编码的 `overrides.json`，只列确定要改的项目。示例为 `{"柜门#0":"B01","柜门#1":"A01","柜门#2":"KEEP","0.1/零件#0":"D04"}`。序号按材质标签从 0 起算，同名对象须用原清单完整 ID。调整层级或标签顺序后重新生成清单。映射只修改标签所用材质，保留投影及选集。
3. 按 8 位 RGB 均值观察白漆，主要受光大面先调至约 205–230。分别查看顶盖、折边、侧板和下柜，避开文字和窄高光。若大片接近 240，先调主光 Key、轮廓光 Rim 和背景亮度。用 Work light 照顾工位与金属层次，保留玻璃反射和功能色。检查脚杯接地、铭牌、门缝、噪点和断开的贴图。确认工程能重新打开，最终图与工程一致。
