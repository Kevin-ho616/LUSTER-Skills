# Hunter Luster Render · 凌云光设备渲染

把工业检测设备或自动化装备的三维装配渲染为产品宣传图。根据零件名称、装配层级、材质槽和几何特征，区分喷涂钣金、铝型材、玻璃、光学件、导轨、气动和电控部件。保留原始模型、功能色、铭牌及已有的复杂材质。

## 在 Cinema 4D 中使用

已有本地包时，解压并保留 `scripts` 目录。在 C4D 中打开设备，运行 `scripts/render_c4d.py`，选择输出位置和预览尺寸。详见 [Cinema 4D 操作指南](references/cinema4d.md)。原生 C4D 工程无需安装 Blender。在渲染设置中选择标准、Redshift 或 Octane。后两者需安装相应插件，可只生成工程。出图还需可用授权和计算设备。

| 渲染器 | 材质和布光 | 验证范围 |
| --- | --- | --- |
| 标准 | GGX 反射、透明件、棚灯与反光板 | C4D 2023.2.2 实际出图通过 |
| Redshift | RS Standard Material、区域灯、无缝背景 | 3.5.14 已生成并重开工程，核对 52 项材质。测试环境缺渲染授权，未验证成图 |
| OctaneRender | Universal 材质、Octane LightTag 和工程级采样 | 已核对插件参数并模拟测试，未在装有 Octane 的主机上验证工程和成图 |

## 安装到 Codex

准备好 Node.js、npx 和 Git，在终端运行以下命令。

```bash
npx -y skills@latest add Kevin-ho616/LUSTER-Skills --skill hunter-luster-render --agent codex -g -y
```

手动安装时，将整个 `hunter-luster-render` 目录放进客户端的技能目录，保留子目录结构。

| 本地依赖 | 用途 |
| --- | --- |
| Cinema 4D，已用 2023.2.2 桌面版验证 | 读取 C4D、FBX、OBJ、STL，生成可编辑 C4D 工程和静帧 |
| Blender 5.x，含 Cycles 和内置 Python | 读取 BLEND、OBJ、GLB/glTF、FBX、STL 并渲染，或将 BLEND 转为 FBX |
| Python 3，建议 3.9 或以上 | 检查技能更新，仅使用标准库 |
| FreeCAD 自带的 Python 环境（可选） | 将 STEP/STP 转为带零件标签的 OBJ |

[技能入口](SKILL.md) 中的应用路径以 macOS 为例。其他系统请使用实际的可执行文件路径。

## 使用

附上三维文件和必要的贴图。有零件表、指定机位或配色参考时可以一并提供。

> 用 $hunter-luster-render 给这台检测设备制作一张产品宣传图。保留机身标识和安全色，让白色钣金、铝框和观察窗有清晰的明暗层次。

> 用 $hunter-luster-render 在 C4D 里给这台设备分配材质，保留铭牌，检查白漆曝光，交付可编辑的 C4D 工程和主图。

> 用 $hunter-luster-render 在 C4D 里用 Redshift 布光并匹配材质，只交付可编辑工程。

> 用 $hunter-luster-render 给这台检测设备做 Octane 预览，保留标识，检查白色门板和金属高光。

> 用 $hunter-luster-render 保持上次的构图，压低顶盖高光，保留工作腔内导轨和夹具的反射。

独立设备先出预览，再对照[材质参考](references/materials.md)核对匹配和曝光。已有摄影棚的工程应先区分设备和布景，避免叠加灯光。STEP 转换可能损失面色和部分实例关系。仅有编号或网格已合并时，请对照零件表核实推测的材质。

## 输出

- 成功渲染后输出 `render.png`。仅生成工程时不输出图片。默认新机位输出 3600 × 2400 的 16 位 PNG，沿用原机位时保留原画幅。
- `studio.blend` 或 `studio.c4d` 保留可编辑的相机、灯光、模型和材质。
- `parts.json` 记录零件、材质槽、匹配依据和待复核项。手工指定材质时，另保留项目的 `overrides.json`。

## 更新与离线使用

通过技能客户端调用时，客户端按照 [SKILL.md](SKILL.md) 运行 [更新脚本](scripts/sync_github.py)。脚本匿名读取仓库 `main` 分支中本技能目录的最新提交，无需 GitHub 账号或额外管理器。首次核对一致后在本地保存 `.luster-sync-base`。更新前校验文件，将需要改写的旧文件备份至 `~/.codex/skill-backups/hunter-luster-render/`。

断网、权限不足、文件冲突或校验失败时，保留本地版本并报告原因。文件完整时可以离线使用，下次调用再查。更新脚本不会上传三维模型、贴图、渲染结果或本地修改。
