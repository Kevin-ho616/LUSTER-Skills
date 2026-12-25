"""Cinema 4D native renderers. All changes are made on an isolated document."""
import math

import c4d as c

RS, RS_LIGHT = 1036219, 1036751
OCT, OCT_MATERIAL = 1029525, 1029501
ENGINES = {"redshift": RS, "octane": OCT}
SPACE = "com.redshift3d.redshift4c4d.class.nodespace"
STANDARD = "com.redshift3d.redshift4c4d.nodes.core.standardmaterial"
OUTPUT = "com.redshift3d.redshift4c4d.node.output"


def select(rd, requested, keep):
    old = rd[c.RDATA_RENDERENGINE]
    known = {
        c.RDATA_RENDERENGINE_STANDARD: "standard",
        c.RDATA_RENDERENGINE_PHYSICAL: "physical",
        RS: "redshift",
        OCT: "octane",
    }
    if old not in known:
        raise ValueError("无法识别源工程渲染器，请先检查插件与原材质。")
    current = known[old]
    if requested == "auto":
        requested = "standard" if current == "physical" and not keep else current
    elif requested not in ("standard", *ENGINES):
        raise ValueError("请选择 auto、standard、redshift 或 octane。")
    if current != requested and (keep or current in ENGINES):
        raise ValueError("请沿用原棚和原渲染器，或另存不含第三方材质与灯光的设备副本。")
    if requested in ENGINES:
        ident = ENGINES[requested]
        if c.plugins.FindPlugin(ident, c.PLUGINTYPE_VIDEOPOST) is None:
            raise RuntimeError("未加载 " + requested + " 渲染插件，请检查 C4D 版本与插件。")
        if ident == OCT and c.plugins.FindPlugin(OCT_MATERIAL, c.PLUGINTYPE_MATERIAL) is None:
            raise RuntimeError("当前 Octane 插件没有注册 Octane Material。")
        if ident == RS and c.plugins.FindPlugin(RS_LIGHT, c.PLUGINTYPE_OBJECT) is None:
            raise RuntimeError("当前 Redshift 插件没有注册 RS Light。")
    return requested


def video(rd, ident):
    vp = rd.GetFirstVideoPost()
    while vp is not None and vp.GetType() != ident:
        vp = vp.GetNext()
    return vp


def configure(rd, engine, preview, keep):
    ident = ENGINES[engine]
    rd[c.RDATA_RENDERENGINE] = ident
    vp = video(rd, ident)
    if vp is None:
        vp = c.documents.BaseVideoPost(ident)
        rd.InsertVideoPost(vp)
    if keep:
        return
    if engine == "redshift":
        vp[c.REDSHIFT_RENDERER_UNIFIED_MIN_SAMPLES] = 8 if preview else 24
        vp[c.REDSHIFT_RENDERER_UNIFIED_MAX_SAMPLES] = 96 if preview else 384
        vp[c.REDSHIFT_RENDERER_UNIFIED_ADAPTIVE_ERROR_THRESHOLD] = .025 if preview else .006
    else:
        enable = getattr(c, "VP_KERNEL_ENABLE", 1005)
        if vp[enable] is None:
            return "此版本未开放工程级内核设置，请在 Octane 中复核内核与采样。"
        original = vp[enable]
        oct_value(vp, "VP_KERNEL_ENABLE", 1005, True)
        vp.Message(c.MSG_UPDATE)
        if any(vp[k] is None for k in (getattr(c, "SET_KERNEL_TYPE", 3001),
                                       getattr(c, "SET_PATHTRACE_MAXSAMPLES", 3063))):
            vp[enable] = original
            return "保留 Octane 原有采样，请检查 Path Tracing 与最大采样数。"
        oct_value(vp, "SET_KERNEL_TYPE", 3001, getattr(c, "VP_PTKERNEL", 2))
        oct_value(vp, "SET_PATHTRACE_MAXSAMPLES", 3063, 192 if preview else 1280)


def linear(color):
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in (color[0], color[1], color[2]))


def _set_rs_port(surface, key, value, required=True):
    port = surface.GetInputs().FindChild(STANDARD + "." + key)
    if port.IsNullValue():
        if required:
            raise RuntimeError("Redshift 缺少端口 " + key)
        return
    if hasattr(port, "SetPortValue"):
        port.SetPortValue(value)
    else:
        port.SetDefaultValue(value)


def redshift(scene, name, rgb, metal, rough, trans, ior=1.5, coat=None, emit=0.0):
    import maxon
    mat = c.BaseMaterial(c.Mmaterial)
    mat.SetName(name)
    scene.InsertMaterial(mat)
    ref = mat.GetNodeMaterialReference()
    space = maxon.Id(SPACE)
    graph = ref.CreateEmptyGraph(space)
    color = maxon.Color(*rgb)
    values = dict(
        base_color=color,
        metalness=metal,
        refl_roughness=rough,
        refl_ior=ior,
        refr_weight=trans,
        refr_color=color if trans else maxon.Color(1., 1., 1.),
    )
    with graph.BeginTransaction() as txn:
        surface = graph.AddChild(maxon.Id(), maxon.Id(STANDARD))
        output = graph.AddChild(maxon.Id(), maxon.Id(OUTPUT))
        for key, value in values.items():
            _set_rs_port(surface, key, value, required=True)
        if coat:
            _set_rs_port(surface, "coat_weight", float(coat[0]), required=False)
            _set_rs_port(surface, "coat_roughness", float(coat[1]), required=False)
        if emit > 0:
            _set_rs_port(surface, "emission_color", color, required=False)
            _set_rs_port(surface, "emission_weight", float(emit), required=False)
        port = surface.GetOutputs().FindChild(STANDARD + ".outcolor")
        port.Connect(output.GetInputs().FindChild(OUTPUT + ".surface"))
        txn.Commit()
    return mat


def oct_value(node, symbol, fallback, value):
    key = getattr(c, symbol, fallback)
    if node[key] is None:
        raise RuntimeError("Octane 插件缺少参数 " + symbol)
    node[key] = value
    actual = node[key]
    if isinstance(value, c.Vector):
        ok = isinstance(actual, c.Vector) and (actual - value).GetLength() < .0001
    else:
        ok = actual is not None and math.isclose(actual, value, abs_tol=.0001)
    if not ok:
        raise RuntimeError("Octane 参数回读失败 " + symbol)


def octane(scene, name, rgb, metal, rough, trans, ior=1.5, coat=None, emit=0.0):
    mat = c.BaseMaterial(OCT_MATERIAL)
    mat.SetName(name)
    scene.InsertMaterial(mat)
    oct_value(mat, "OCT_MATERIAL_TYPE", 2509, getattr(c, "OCT_MAT_TYPE_UNIVERSAL", 2516))
    mat.Message(c.MSG_UPDATE)
    oct_value(mat, "OCT_MAT_BRDF_MODEL", 2585, getattr(c, "OCT_MAT_BRDF_GGX", 2))
    oct_value(mat, "OCT_MATERIAL_DIFFUSE_COLOR", 2515, c.Vector(*rgb))
    oct_value(mat, "OCT_MAT_SPECULAR_MAP_FLOAT", 2613, metal)
    oct_value(mat, "OCT_MATERIAL_ROUGHNESS_FLOAT", 2532, rough)
    oct_value(mat, "OCT_DIELECTRIC_INDEX", 2612, ior)
    if trans:
        oct_value(mat, "OCT_MATERIAL_TRANSMISSION_COLOR", 2554, c.Vector(*rgb) * trans)
        oct_value(mat, "OCT_MATERIAL_FAKESHADOW", 2562, True)
    mat.Message(c.MSG_UPDATE)
    return mat


def material(scene, engine, name, color, metal, rough, trans=0., ior=1.5, coat=None, emit=0.0):
    builder = redshift if engine == "redshift" else octane
    return builder(scene, name, linear(color), float(metal), rough, trans, ior, coat=coat, emit=emit)


def oct_light_id():
    for plugin in c.plugins.FilterPluginList(c.PLUGINTYPE_TAG, True):
        label = plugin.GetName().lower()
        if plugin.GetID() != 1029643 and ("octane" not in label or "daylight" in label):
            continue
        tag = c.BaseTag(plugin.GetID())
        if tag is None:
            continue
        fields = {
            desc[0].id: bc.GetString(c.DESC_IDENT)
            for bc, desc, _ in tag.GetDescription(c.DESCFLAGS_DESC_0)
            if desc.GetDepth()
        }
        if {"LIGHTTAG_POWER", "LIGHTTAG_VIS_CAM"} <= set(fields.values()):
            return plugin.GetID()
        if (plugin.GetID() == 1029643 or "light" in label or "灯" in label) and {1151, 1160, 1163, 1166, 1172} <= fields.keys():
            return plugin.GetID()
    raise RuntimeError("未找到包含功率和相机可见性参数的 Octane LightTag。")


def light(obj, engine, tag_id, w, h, power, tint):
    if engine == "redshift":
        obj[c.REDSHIFT_LIGHT_TYPE] = c.REDSHIFT_LIGHT_TYPE_PHYSICAL_AREA
        obj[c.REDSHIFT_LIGHT_PHYSICAL_AREA_GEOMETRY] = c.REDSHIFT_LIGHT_AREA_GEOMETRY_RECTANGLE
        obj[c.REDSHIFT_LIGHT_PHYSICAL_AREA_SIZEX] = w
        obj[c.REDSHIFT_LIGHT_PHYSICAL_AREA_SIZEY] = h
        obj[c.REDSHIFT_LIGHT_PHYSICAL_AREA_NORMALIZE] = False
        obj[c.REDSHIFT_LIGHT_PHYSICAL_AREA_VISIBLE_IN_RENDER] = False
        obj[c.REDSHIFT_LIGHT_PHYSICAL_COLOR] = c.Vector(*tint)
        obj[c.REDSHIFT_LIGHT_PHYSICAL_UNITSTYPE] = c.REDSHIFT_LIGHT_UNITSTYPE_IMAGE
        obj[c.REDSHIFT_LIGHT_PHYSICAL_INTENSITY] = power * 5.4
    else:
        obj[c.LIGHT_TYPE] = c.LIGHT_TYPE_AREA
        obj[c.LIGHT_AREADETAILS_SIZEX] = w
        obj[c.LIGHT_AREADETAILS_SIZEY] = h
        obj[c.LIGHT_COLOR] = c.Vector(*tint)
        tag = obj.MakeTag(tag_id)
        oct_value(tag, "LIGHTTAG_USELIGHT_PARAMS", 1160, True)
        oct_value(tag, "LIGHTTAG_SURFACE_BRIGHTNESS", 1166, True)
        oct_value(tag, "LIGHTTAG_POWER", 1151, power * 26.)
        oct_value(tag, "LIGHTTAG_VIS_CAM", 1163, False)
        oct_value(tag, "LIGHTTAG_DOUBLE_SIDED", 1172, True)


def sweep(scene, group, engine, base, scale, right, front, sweep_rgb=(.85, .87, .90), sweep_rough=.72):
    profile = [(-6., 0.)]
    for i in range(17):
        angle = i * math.pi / 32
        profile.append((1.4 + math.sin(angle), 1. - math.cos(angle)))
    profile.append((2.4, 6.))
    points = [
        base + (right * x - front * z + c.Vector(0, y, 0)) * scale
        for z, y in profile
        for x in (-7., 7.)
    ]
    wall = c.PolygonObject(len(points), len(profile) - 1)
    wall.SetName("HLR • Sweep")
    scene.InsertObject(wall, parent=group)
    wall.SetAllPoints(points)
    for i in range(len(profile) - 1):
        k = i * 2
        wall.SetPolygon(i, c.CPolygon(k, k + 2, k + 3, k + 1))
    wall.MakeTag(c.Tphong)
    wall.MakeTag(c.Ttexture).SetMaterial(material(scene, engine, wall.GetName(), sweep_rgb, 0., sweep_rough))
    wall.Message(c.MSG_UPDATE)


def verify(scene, engine, names):
    rd = scene.GetActiveRenderData()
    ident = ENGINES[engine]
    if rd[c.RDATA_RENDERENGINE] != ident or video(rd, ident) is None:
        raise RuntimeError("保存后渲染器或视频后处理器不一致。")
    expected = set(names)
    for mat in scene.GetMaterials():
        if mat.GetName() not in expected:
            continue
        if engine == "redshift":
            import maxon
            ref = mat.GetNodeMaterialReference()
            space = maxon.Id(SPACE)
            ok = ref and ref.HasSpace(space)
            if ok:
                graph = ref.GetGraph(space)
                outputs = maxon.GraphModelHelper.FindNodesByAssetId(graph, maxon.Id(OUTPUT), True)
                ok = any(
                    node.GetInputs().FindChild(OUTPUT + ".surface").GetConnections(maxon.PORT_DIR.INPUT)
                    for node in outputs
                )
        else:
            ok = mat.GetType() == OCT_MATERIAL and mat[getattr(c, "OCT_MATERIAL_TYPE", 2509)] == getattr(c, "OCT_MAT_TYPE_UNIVERSAL", 2516)
        if ok:
            expected.discard(mat.GetName())
    if expected:
        raise RuntimeError("原生材质保存后缺失 " + str(sorted(expected)))
