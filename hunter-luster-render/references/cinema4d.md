# Hunter Luster Render · Cinema 4D

适用于工业通用装备、机器视觉检测设备、精密三维量测设备及点胶涂布等制程装备。可在渲染设置中选择标准、Redshift 或 Octane。脚本先对整机做六层空间位置与共生拓扑分析，赋予协调一致的 `A`–`H` 材质体系，并按所选深浅色商业灯光预设（`--scene`）生成可编辑的材质、灯光、相机和影棚地面。直接运行脚本无需安装 AI 客户端、网络服务或额外的 Python 包。独立脚本包不自动更新。

## 在 C4D 中直接运行

1. 解压脚本包，将 `render_c4d.py`、`hlr_native.py`、`finishes.py` 一起放在 `scripts` 下。在 C4D 中打开设备文件，确认单位、上下轴（Y 向上）、材质标签、外部贴图及设备正操作面。新建摄影棚时，只保留设备及其零件，避免把原来的布景网格计入构图。
2. 先确认渲染设置中的引擎与工程一致。进入「扩展 → 用户脚本 → 运行脚本」，选择 `scripts/render_c4d.py`。也可以在脚本管理器中打开这个文件并执行。如提示找不到材质表，选择同目录下的 `finishes.py`。
3. 选择输出位置。Redshift 和 Octane 会先询问是否只生成工程。选「是」输出工程和清单，选「否」进入渲染流程。接着选择预览尺寸（960 像素预览或 3600 像素主图），并可一键切换标准柔灰白画册棚（`catalog_light`）或暗调重工商业宣传棚（`dark_drama`）。脚本复制当前文档，在所选位置新建带时间的 HLR 文件夹。渲染期间界面可能暂时无法操作。
4. 如已出图，打开 `render.png` 与 `parts.json`，对照 `zone_counts`、`zone` 与 `review` 检查整机六层空间识别、白漆/深色舱门层次、观察窗、标识和内部机构。打开 `studio.c4d` 可继续调整相机、灯光和材质。交接时连同 `tex` 等外链目录一起交付。

原工程已有灯光、天空、地面或 HLR 摄影棚时，桌面入口会沿用原布光，需要先绑定渲染相机。自动选择会沿用原有 Redshift 或 Octane。要切换引擎或切换深浅色新影棚，先准备只有设备的独立副本，检查原有材质兼容性。脚本保留已有精制材质和选集，不能在第三方引擎之间无损转换节点或摄影棚。

## Redshift 与 Octane

插件必须在当前 C4D 中成功加载。渲染需要相应的授权与计算设备。已有影棚保留其灯光和采样。新影棚按 `scene_preset`（共 24 套，全员影棚级：基础十一款 `catalog_light`/`pure_white`/`basic_warm_white`/`basic_silver_satin`/`transparent_png`/`basic_mid_gray`/`basic_dark_gray`/`dark_drama`/`basic_royal_blue`/`cinema_promo`/`basic_deep_teal`；进阶矿物色 `warm_greige`/`glacier_blue`/`basic_black`；材质地面 `showroom_gray`/`micro_cement`/`slate_bench`/`tech_grid`；建筑光影 `cleanroom_lab`/`arch_gobo`/`museum_plinth`；实景工业空间 `cleanroom_env`/`factory_hall`/`optical_darkroom`）自动配置多盏区域灯、85 mm 镜头（或正交相机）、三维建筑布景与弧形无缝背景。详见 [灯光场景指南](lighting.md)。各引擎的能量单位与色彩管理不同，先检查显示变换和曝光，再微调主光与轮廓光。

| 引擎 | 新建材质（90 项预设） | 新建影棚的采样起点 |
| --- | --- | --- |
| Redshift | 用 RS Standard Material 连接 Surface，写入线性底色、金属度、反射粗糙度、阳极氧化/清漆层（`coat`）、自发光（`emission`）、专属 IOR（如红宝石 1.77、PC 灯罩 1.58）和折射权重 | 预览 8–96，主图 24–384，误差阈值分别为 0.025 和 0.006。实际采样受自动模式影响 |
| Octane | 用 Universal 材质配置 GGX、Albedo、Metallic、粗糙度、专属 IOR 与透射，给面光源绑定 Octane LightTag | 工程开放内核覆盖时选 Path Tracing，预览 192、主图 1280。若清单中出现内核提示，在渲染设置中手动复核采样 |

**验证范围**　C4D 2023.2.2 标准渲染器已出图。Redshift 3.5.14 已验证材质节点生成、Surface 连接、工程保存重开、相机与灯光。测试环境没有可用的 Redshift 渲染许可证。Octane 已参照 OTOY 两版 C4D 插件的参数定义，用模拟对象测试材质、区域灯和采样参数，尚未用实际插件保存或渲染。两种第三方引擎均需在目标工作站试光验收。

**首次检查**　用只有设备的副本出小图。重开 `studio.c4d`，确认渲染器、相机、区域灯组及材质编辑器中的节点。检查白漆 A01 为非金属、粗糙度 0.46，导轨 D04 金属度 1、粗糙度 0.18，观察窗 B01/B01.clear/B02 透射分级准确，铭牌沿用原材质。核对贴图和文字后再出终稿。

`parts.json` 记录 `engine`、`scene`、`machine`、`zone_counts` 与 `notices`。`project_saved` 表示工程已保存，`rendered` 表示已输出 PNG，`render_failed` 和 `png_failed` 分别表示渲染或写图失败。缺少插件时停止，不自动使用其他引擎。

有关节点与参数，请参阅 [Maxon Redshift 开发指南](https://developers.maxon.net/docs/cpp/2024_4_0/page_manual_redshift_rendrer.html)、[OTOY Universal 材质](https://docs.otoy.com/cinema4d/UniversalMaterial.html) 和 [Octane 内核设置](https://docs.otoy.com/cinema4d/LiveViewerSettings.html)。

## 通过技能或 C4D Python 执行

优先在可用的桌面版 C4D 内置 Python 中运行，支持已打开的文档或绝对文件路径。下面的示例在脚本管理器里执行，先替换两个路径。输出目录必须是尚不存在的新目录。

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
    hlr.run(
        model,
        JOB / "proof",
        preview=True,
        keep_studio=None,
        scene_preset="catalog_light",
        machine="auto",
        coat="auto",
    )
finally:
    sys.path.pop(0)
```

- `scene_preset` 支持全部 24 套商业影棚级场景预设：基础影棚十一款（`"catalog_light"`、`"pure_white"`、`"basic_warm_white"`、`"basic_silver_satin"`、`"transparent_png"`、`"basic_mid_gray"`、`"basic_dark_gray"`、`"dark_drama"`、`"basic_royal_blue"`、`"cinema_promo"`、`"basic_deep_teal"`）、进阶矿物色系（`"warm_greige"`、`"glacier_blue"`、`"basic_black"`）、真实材质地面系（`"showroom_gray"`、`"micro_cement"`、`"slate_bench"`、`"tech_grid"`）、建筑光影构图系（`"cleanroom_lab"`、`"arch_gobo"`、`"museum_plinth"`）、实景工业空间系（`"cleanroom_env"`、`"factory_hall"`、`"optical_darkroom"`）。
- `machine` 可选 `"auto"`、`"general"`、`"inspection"`、`"metrology"`、`"process"`，辅助无命名白模在工作腔基座（黑阳极铝 vs 花岗石）、视窗（烟灰窗 vs 防 UV 琥珀窗/高透推拉门）与执行头之间做精准领域消歧。
- `coat` 可选 `"auto"`、`"silver_frame"`、`"unibody_white"`、`"silver_white"`（珍珠银白机身）、`"dark_mid"`（浅顶底+石墨深灰中段机身）。传入 `restyle=True` 可替换无贴图的 CAD 粗糙默认材质并保留真实贴图标识；传入 `ortho=True` 启用正交工程投影；传入 `transparent=True` 输出 RGBA 透明底；`lens` 默认 `85.0`。
- `engine="auto"` 按原工程选择，也可指定 `"standard"`、`"redshift"`、`"octane"`。仅交付工程加 `project_only=True`。
- 只有在本机 c4dpy 已通过独立授权并能运行时才走命令行：

```bash
"$C4DPY" "$S/scripts/render_c4d.py" "$MODEL" "$JOB/proof" --engine auto --scene catalog_light --preview
"$C4DPY" "$S/scripts/render_c4d.py" "$MODEL" "$JOB/kv_dark" --engine redshift --scene dark_drama --project-only
"$C4DPY" "$S/scripts/render_c4d.py" "$MODEL" "$JOB/promo" --engine octane --scene cinema_promo --machine process --coat silver_white --preview
```

## 从 Blender 转入

在已安装 Blender 5.x 的电脑上运行以下命令。BLENDER 指向 Blender 程序，MODEL 指向原始 BLEND 文件，JOB 已存在，目标 FBX 文件应为新文件。

```bash
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$S/scripts/blend_to_fbx.py" -- "$MODEL" "$JOB/model.fbx"
```

脚本导出当前视图层内可见且允许渲染的设备网格、文字、曲线、曲面与空对象，不导出相机、灯光和动画。打开 FBX 后对照源文件检查标识、贴图、朝向、总尺寸及零件数量。

## 复核空间分区、材质与深浅场景曝光

1. 参考 [材质与设备谱系规范](materials.md)、[灯光场景指南](lighting.md) 和 `scripts/finishes.py`。脚本对无材质白模或默认占位材质零件按六层空间位置（`top_crown`、`outer_shell`、`operator_front`、`work_cavity`、`lower_bay`、`base_support`）与重复实例聚类自动赋予完整协调材质，标记为 `空间推断` 并列入 `review`；已有贴图、复杂节点和标识默认保护为 `KEEP`。
2. 检查 `parts.json` 中的 `id`、`zone`、`selection`、`original`、`preset`、`candidate` 和 `reason`。需要局部修订时，新建 UTF-8 编码的 `overrides.json`，例如 `{"柜门#0":"B01.clear","0.1/零件#0":"F06","0.2/测针#0":"F07.ruby","铭牌#0":"KEEP"}`。
3. 浅色场景（`catalog_light` / `pure_white`）按 8 位 RGB 均值观察白漆主要受光大面约 `212–234`、侧立面约 `188–208`，避免顶置风罩与背景融边；深色与宣传片场景（`dark_drama` / `cinema_promo`）核查主体明亮通透度、主面白漆色准、双侧冷银轮廓光连续性、观察窗斜向高光反射块以及工作腔核心机构的浮雕分离度。确认工程可重开且成图与工程一致。
