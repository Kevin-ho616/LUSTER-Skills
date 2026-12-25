"""Hunter Luster Render for Cinema 4D. Run in C4D's Python, never system Python."""
import argparse
from collections import Counter
from datetime import datetime
from itertools import product
import json
import math
from pathlib import Path
import sys

import c4d as c

scripts = Path(__file__).resolve().parent if globals().get("__file__") else None
if not scripts or not (scripts / "finishes.py").is_file():
    selected = c.storage.LoadDialog(title="请选择脚本包 scripts 目录中的 finishes.py")
    if not selected or Path(selected).name != "finishes.py":
        raise RuntimeError("需要同一脚本包中的 finishes.py")
    scripts = Path(selected).parent
sys.path.insert(0, str(scripts))
try:
    from finishes import (
        COATS,
        GLASS_KEYS,
        MACHINES,
        PRESETS,
        STUDIO_CATEGORIES,
        STUDIOS,
        TINTABLE_KEYS,
        TRAITS,
        analyze_assembly,
        fallback_badge_preset,
        is_placeholder_name,
        named,
        normal,
    )
    import hlr_native as native
finally:
    sys.path.pop(0)

V = c.Vector
RIG = "HLR • Studio"
COLORS = {
    "红": "C42425",
    "绿": "008953",
    "黄": "EBB91E",
    "橙": "E59817",
    "蓝": "205B9B",
    "黑": "252933",
    "白": "ECEEF0",
}
COLORS.update(zip("red green yellow amber blue black white".split(), list(COLORS.values())))


def rgb(code):
    return V(*(n / 255 for n in bytes.fromhex(code)))


def material(scene, key, tint, preview, engine):
    color, metal, rough = PRESETS[key]
    trait = TRAITS.get(key, {})
    name = "HLR • " + key + (" • " + tint if tint else "")
    base = rgb(tint or color)
    trans = trait.get("trans", 0.0)
    ior = trait.get("ior", 1.5)
    emit = trait.get("emit", 0.0)
    coat = trait.get("coat")
    use_emit = emit if (emit > 0 and (key != "B06" or tint)) else 0.0
    if engine in native.ENGINES:
        return native.material(scene, engine, name, base, metal, rough, trans, ior, coat=coat, emit=use_emit)
    mat = c.BaseMaterial(c.Mmaterial)
    mat.SetName(name)
    mat[c.MATERIAL_COLOR_COLOR] = base
    mat[c.MATERIAL_COLOR_BRIGHTNESS] = .55 if metal else 1.
    mat.RemoveReflectionAllLayers()
    layer = mat.AddReflectionLayer()
    layer.SetName("HLR GGX")
    i = layer.GetDataID()
    mat[i + c.REFLECTION_LAYER_MAIN_DISTRIBUTION] = c.REFLECTION_DISTRIBUTION_GGX
    mat[i + c.REFLECTION_LAYER_MAIN_VALUE_ROUGHNESS] = 0. if key == "B03" else rough * .70
    mat[i + c.REFLECTION_LAYER_MAIN_VALUE_REFLECTION] = .90 if metal else (.96 if key == "B03" else .46)
    mat[i + c.REFLECTION_LAYER_MAIN_VALUE_SPECULAR] = .20 if metal else .040
    mat[i + c.REFLECTION_LAYER_COLOR_COLOR] = base if metal else V(1.)
    mat[i + c.REFLECTION_LAYER_SAMPLING_SAMPLE_COUNT] = 4 if preview else 6
    mat[i + c.REFLECTION_LAYER_FRESNEL_MODE] = (
        c.REFLECTION_FRESNEL_CONDUCTOR if metal else c.REFLECTION_FRESNEL_DIELECTRIC
    )
    if metal:
        if key in {"H06.copper"}:
            fresnel_metal = getattr(c, "REFLECTION_FRESNEL_METAL_COPPER", c.REFLECTION_FRESNEL_METAL_CHROMIUM)
        elif key in {"G06.gold", "H06.brass"}:
            fresnel_metal = getattr(c, "REFLECTION_FRESNEL_METAL_GOLD", c.REFLECTION_FRESNEL_METAL_CHROMIUM)
        elif key in {"A04", "B04", "D01", "D01.hard", "E02.mag"}:
            fresnel_metal = c.REFLECTION_FRESNEL_METAL_ALUMINUM
        else:
            fresnel_metal = c.REFLECTION_FRESNEL_METAL_CHROMIUM
        mat[i + c.REFLECTION_LAYER_FRESNEL_METAL] = fresnel_metal
    else:
        mat[i + c.REFLECTION_LAYER_FRESNEL_VALUE_IOR] = ior
    if trans > 0:
        mat[c.MATERIAL_USE_TRANSPARENCY] = True
        mat[c.MATERIAL_TRANSPARENCY_COLOR] = (
            V(.97, .99, 1.) if key in {"B01.clear", "F03.glass", "F05", "G01.cup"} else base
        )
        mat[c.MATERIAL_TRANSPARENCY_BRIGHTNESS] = trans
        mat[c.MATERIAL_TRANSPARENCY_REFRACTION] = ior
    if use_emit > 0:
        mat[c.MATERIAL_USE_LUMINANCE] = True
        mat[c.MATERIAL_LUMINANCE_COLOR] = base
        mat[c.MATERIAL_LUMINANCE_BRIGHTNESS] = min(1.0, use_emit * .45)
    scene.InsertMaterial(mat)
    return mat


def bounds(points):
    coords = list(zip(*[(p.x, p.y, p.z) for p in points]))
    return V(*map(min, coords)), V(*map(max, coords))


def objects(scene):
    def visit(nodes, path, parents, visible, inherited):
        for index, obj in enumerate(nodes):
            addr = path + str(index)
            title = obj.GetName()
            if title == RIG or obj.GetType() in (
                native.RS_LIGHT,
                c.Olight,
                c.Ocamera,
                c.Ofloor,
                c.Osky,
                c.Obackground,
                c.Oenvironment,
            ):
                continue
            layer = obj.GetLayerData(scene)
            shown = visible and obj.GetRenderMode() != c.MODE_OFF and (not layer or layer["render"])
            tags = [tag for tag in obj.GetTags() if tag.CheckType(c.Ttexture)]
            generator = bool(obj.GetInfo() & c.OBJECT_GENERATOR)
            if obj.CheckType(c.Opolygon) or (generator and obj.GetRad().GetLength() > 0):
                rad, mid, mg = obj.GetRad(), obj.GetMp(), obj.GetMg()
                corners = [
                    mg * (mid + V(x * rad.x, y * rad.y, z * rad.z))
                    for x, y, z in product((-1, 1), repeat=3)
                ]
                yield obj, addr, parents, shown, inherited, tags, corners
            if not (generator and (obj.GetInfo() & c.OBJECT_INPUT or obj.CheckType(c.Oinstance))):
                yield from visit(
                    obj.GetChildren(),
                    addr + ".",
                    parents + [title],
                    shown,
                    inherited or any(tag.GetMaterial() for tag in tags),
                )

    yield from visit(scene.GetObjects(), "", [], True, False)


def _c4d_has_shader(mat):
    if not mat or mat.GetType() != c.Mmaterial:
        return False
    for ch in (c.MATERIAL_COLOR_SHADER, c.MATERIAL_LUMINANCE_SHADER, c.MATERIAL_TRANSPARENCY_SHADER, c.MATERIAL_ALPHA_SHADER):
        if mat[ch] is not None:
            return True
    return False


def _c4d_protected(mat, restyle):
    if not mat:
        return False
    mname = mat.GetName()
    if mname.startswith("HLR • "):
        return True
    if mat.GetType() != c.Mmaterial:
        return not restyle
    if _c4d_has_shader(mat):
        return True
    if restyle or is_placeholder_name(mname):
        return False
    return True


def assign(scene, items, lo, hi, overrides, preview, engine, *, machine="auto", coat="auto", restyle=False):
    extent = hi - lo
    counts = Counter(o.GetName() for o, *_ in items)

    # Pass 1: Collect full scene geometry & direct semantic signals before assigning materials.
    records = []
    assembly_entries = []
    for obj, addr, parents, visible, inherited, tags, corners in items:
        a, b = bounds(corners)
        name = obj.GetName()
        for slot, tag in enumerate(tags or [None]):
            old = tag.GetMaterial() if tag else None
            region = tag[c.TEXTURETAG_RESTRICTION] if tag else ""
            short = name + "#" + str(slot)
            token = addr + "/" + short
            mname = old.GetName() if old else ""
            sem_key, word = named(region or name)
            sem_reason = ("选集或对象名 " + word) if sem_key else ""
            sem_conf = "高" if sem_key else ""
            if not sem_key and mname:
                mk, mw = named(mname)
                if mk:
                    sem_key, sem_reason, sem_conf = mk, "材质名 " + mw, "高"
            if not sem_key:
                for parent in reversed(parents):
                    pk, pw = named(parent)
                    if pk:
                        sem_key, sem_reason, sem_conf = pk, "父级 " + pw, "父级推断"
                        break
            records.append((obj, addr, parents, visible, inherited, tags, slot, tag, old, mname, region, short, token, a, b, sem_key, sem_reason, sem_conf))
            if visible:
                assembly_entries.append({
                    "uid": token,
                    "name": name,
                    "slot_name": region or mname,
                    "parents": parents,
                    "lo": (a.x, a.y, a.z),
                    "hi": (b.x, b.y, b.z),
                    "semantic_key": sem_key,
                })

    # Pass 2: Spatial topology analysis across the whole machine (C4D is Y-up -> up_axis=1).
    topology = analyze_assembly(assembly_entries, up_axis=1, machine=machine, coat=coat)
    zones = topology["zones"]
    inferred = topology["inferred"]
    detected_machine = topology["machine"]

    # Pass 3: Cohesive assignment across all spatial zones.
    rows, cache, used, screens, windows = [], {}, set(), [], []
    for (obj, addr, parents, visible, inherited, tags, slot, tag, old, mname, region, short, token, a, b, sem_key, sem_reason, sem_conf) in records:
        size = [b[i] - a[i] for i in range(3)]
        center = [((a[i] + b[i]) * .5 - lo[i]) / max(extent[i], 1.e-9) for i in range(3)]
        name = obj.GetName()
        zone = zones.get(token, "hidden")
        inf_key, inf_reason = inferred.get(token, ("D01", "空间位置 内部结构件"))

        key = sem_key or inf_key
        reason = sem_reason or inf_reason
        confidence = sem_conf or "空间推断"

        if coat == "silver_white" and zone in ("outer_shell", "top_crown") and key == "A01":
            key, reason = "A02", reason + " / 珍珠银白机身"
        elif coat == "dark_mid" and zone == "outer_shell" and key == "A01" and .37 <= center[1] <= .80:
            key, reason = "A03", reason + " / 深色中段舱门"

        tint = ""
        if key in {"B06", "B06.strip", "B05", "G03", "E01"}:
            label = normal(region or mname or name)
            tint = next((v for k, v in COLORS.items() if k in (label.split() if k.isascii() else label)), "")

        candidate = key
        if not visible or obj.CheckType(c.Oinstance):
            key, confidence, reason = "KEEP", "保留", "实例或隐藏对象"
        elif key == "A06.keep":
            if (old and (_c4d_has_shader(old) or not is_placeholder_name(mname))) or (inherited and not old):
                key, confidence, reason = "KEEP", "保留", "保护原有标识"
            else:
                key = fallback_badge_preset(name + " " + region + " " + mname)
                candidate = key
                confidence, reason = "高", "无原材质标识自动补全丝印铭牌"
        elif (old and _c4d_protected(old, restyle)) or (inherited and not old and not restyle):
            key, confidence, reason = "KEEP", "保留", "保留原材质或父级继承 / " + reason

        options = [token]
        if counts[name] == 1:
            options.append(short)
            if len(tags) <= 1:
                options.append(name)
        hit = next((v for v in options if v in overrides), None)
        if hit:
            key, confidence, reason = overrides[hit], "指定", "项目映射"
            used.add(hit)

        if visible and key == "B03":
            screens.append((b - a, (a + b) * .5))
        elif visible and key in GLASS_KEYS:
            windows.append((b - a, (a + b) * .5))

        if key != "KEEP":
            use_tint = tint if key in TINTABLE_KEYS else ""
            if (key, use_tint) not in cache:
                cache[key, use_tint] = material(scene, key, use_tint, preview, engine)
            if not tag:
                tag = obj.MakeTag(c.Ttexture)
            tag.SetMaterial(cache[key, use_tint])

        current = tag.GetMaterial() if tag else None
        rows.append(dict(
            id=token,
            zone=zone,
            parents=parents,
            selection=region,
            hidden=not visible,
            original=mname,
            material=current.GetName() if current else "",
            preset=key,
            candidate=candidate,
            confidence=confidence,
            reason=reason,
            size=size,
            center=center,
        ))
    if set(overrides) != used:
        raise ValueError("Unknown or ambiguous overrides: " + str(set(overrides) - used))
    return rows, screens, windows, detected_machine


def studio(scene, lo, hi, points, ratio, azimuth, elevation, preview, screens, windows, engine, *, scene_preset="catalog_light", coat="auto", ortho=False, lens=85., transparent=False):
    cfg = STUDIOS[scene_preset]
    use_transparent = transparent or bool(cfg.get("transparent"))
    stage_kind = None if use_transparent else cfg.get("stage")
    group = c.BaseObject(c.Onull)
    group.SetName(RIG)
    scene.InsertObject(group)

    def add(kind, name, pos, aim=None):
        obj = c.BaseObject(kind)
        obj.SetName("HLR • " + name)
        scene.InsertObject(obj, parent=group)
        obj.SetAbsPos(pos)
        if aim is not None:
            obj.SetAbsRot(c.utils.VectorToHPB(aim - pos))
        return obj

    def stage_mat(name, color_rgb, *, metal=0.0, rough=.45, emit_lum=0.0):
        mname = "HLR • Stage • " + name
        if engine in native.ENGINES:
            return native.material(scene, engine, mname, color_rgb, metal, rough, 0.0, 1.5, emit=emit_lum)
        mat = c.BaseMaterial(c.Mmaterial)
        mat.SetName(mname)
        mat[c.MATERIAL_COLOR_COLOR] = V(*color_rgb)
        if emit_lum > 0.0:
            mat[c.MATERIAL_USE_LUMINANCE] = True
            mat[c.MATERIAL_LUMINANCE_COLOR] = V(*color_rgb)
            mat[c.MATERIAL_LUMINANCE_BRIGHTNESS] = emit_lum
        mat.RemoveReflectionAllLayers()
        rl = mat.AddReflectionLayer()
        rid = rl.GetDataID()
        mat[rid + c.REFLECTION_LAYER_MAIN_DISTRIBUTION] = c.REFLECTION_DISTRIBUTION_GGX
        mat[rid + c.REFLECTION_LAYER_MAIN_VALUE_ROUGHNESS] = rough
        mat[rid + c.REFLECTION_LAYER_MAIN_VALUE_REFLECTION] = .82 if metal else .30
        scene.InsertMaterial(mat)
        return mat

    mid, size = (lo + hi) * .5, hi - lo
    scale = max(size.x, size.y, size.z)
    plinth_h = .068 * scale if stage_kind == "plinth" else 0.0
    plinth_pad = .16 * scale if stage_kind == "plinth" else 0.0
    floor_y = lo.y - plinth_h
    az, el = map(math.radians, (azimuth, elevation))
    up = V(0, 1, 0)
    front = V(math.sin(az), 0, -math.cos(az))
    right = V(math.cos(az), 0, math.sin(az))
    back = front * -1.0
    direction = front * math.cos(el) + up * math.sin(el)
    vertical = up * math.cos(el) - front * math.sin(el)
    frame_pts = list(points)
    if stage_kind == "plinth":
        for px in (lo.x - plinth_pad, hi.x + plinth_pad):
            for pz in (lo.z - plinth_pad, hi.z + plinth_pad):
                frame_pts.append(V(px, floor_y, pz))
                frame_pts.append(V(px, lo.y, pz))
    distance = max(
        (p - mid).Dot(direction) + max(abs((p - mid).Dot(right)), abs((p - mid).Dot(vertical)) * ratio) * 2 * lens / 36 / .87
        for p in frame_pts
    )
    camera = add(c.Ocamera, "Camera", mid + direction * distance, mid)
    camera[c.CAMERAOBJECT_APERTURE] = 36.
    camera[c.CAMERAOBJECT_FOCUS] = float(lens)
    camera[c.CAMERAOBJECT_TARGETDISTANCE] = distance
    if ortho and hasattr(c, "CAMERA_PROJECTION"):
        camera[c.CAMERA_PROJECTION] = getattr(c, "Pparallel", 1)
    scene.GetRenderBaseDraw().SetSceneCamera(camera)
    scene.GetActiveBaseDraw().SetSceneCamera(camera)

    tag_id = native.oct_light_id() if engine == "octane" else None

    def add_light(name, x, y, z, w, h, power, tone, shadow=False, aim=None):
        kind = native.RS_LIGHT if engine == "redshift" else c.Olight
        obj = add(kind, name, mid + (right * x + front * y + up * z) * scale, mid if aim is None else aim)
        if engine in native.ENGINES:
            native.light(obj, engine, tag_id, w * scale, h * scale, power, tone)
            return
        obj[c.LIGHT_TYPE] = c.LIGHT_TYPE_AREA
        obj[c.LIGHT_COLOR] = V(*tone)
        obj[c.LIGHT_BRIGHTNESS] = power
        obj[c.LIGHT_AREADETAILS_SIZEX] = w * scale
        obj[c.LIGHT_AREADETAILS_SIZEY] = h * scale
        obj[c.LIGHT_AREADETAILS_SAMPLES] = 32 if preview else 96
        obj[c.LIGHT_AREADETAILS_SHOWINREFLECTION] = any(t in name.lower() for t in ("rim", "strip", "kicker", "bay", "spec", "overhead"))
        obj[c.LIGHT_AREADETAILS_SHOWINSPECULAR] = False
        obj[c.LIGHT_AREADETAILS_SHOWINRENDER] = False
        if shadow:
            obj[c.LIGHT_SHADOWTYPE] = c.LIGHT_SHADOWTYPE_AREA
            obj[c.LIGHT_SHADOW_MINSAMPLES] = 8 if preview else 16
            obj[c.LIGHT_SHADOW_MAXSAMPLES] = 48 if preview else 128

    for lname, lx, ly, lz, lw, lh, _b_pow, c4d_pow, ltone, lshadow in cfg["lights"]:
        add_light(lname, lx, ly, lz, lw, lh, c4d_pow, ltone, lshadow)
    add_light("Reflection", -.87, .55, .08, .35, 1.44, .40 if cfg["dark"] else .32, (.96, .98, 1.))

    # Architectural 3D staging props matching Blender presets.
    rear_extent = max((p - mid).Dot(back) for p in points)
    base_origin = V(mid.x, floor_y, mid.z)

    def yaw_c4d(deg):
        rad = math.radians(deg)
        ca, sa = math.cos(rad), math.sin(rad)
        yr = (right * ca + back * sa).GetNormalized()
        yb = (back * ca - right * sa).GetNormalized()
        return yr, yb

    def add_stage_box(name, pos, dims, mat, aligned_world=False, basis=None):
        box = c.BaseObject(c.Ocube)
        box.SetName("HLR • " + name)
        box[c.PRIM_CUBE_LEN] = V(*dims)
        scene.InsertObject(box, parent=group)
        if aligned_world:
            box.SetAbsPos(pos)
        else:
            br, bb = basis if basis else (right, back)
            box.SetMg(c.Matrix(pos, br, up, bb))
        box.MakeTag(c.Ttexture).SetMaterial(mat)
        return box

    if stage_kind == "plinth":
        px_len = (hi.x - lo.x) + plinth_pad * 2.0
        pz_len = (hi.z - lo.z) + plinth_pad * 2.0
        top_h = .048 * scale
        neck_h = plinth_h - top_h
        p_mat = stage_mat("Plinth", (.18, .20, .23), rough=.46)
        n_mat = stage_mat("Plinth Neck", (.08, .09, .11), rough=.78)
        g_mat = stage_mat("Plinth Glow", (.84, .91, 1.0), rough=.40, emit_lum=.88)
        add_stage_box("Plinth Top", V(mid.x, lo.y - top_h * .5, mid.z), (px_len, top_h, pz_len), p_mat, aligned_world=True)
        add_stage_box("Plinth Neck", V(mid.x, floor_y + neck_h * .5, mid.z), (max(.05 * scale, px_len - .13 * scale), neck_h, max(.05 * scale, pz_len - .13 * scale)), n_mat, aligned_world=True)
        add_stage_box("Plinth Glow", V(mid.x, floor_y + neck_h - .005 * scale, mid.z), (max(.06 * scale, px_len - .115 * scale), .005 * scale, max(.06 * scale, pz_len - .115 * scale)), g_mat, aligned_world=True)
        wall_d = max(2.05 * scale, rear_extent + 1.45 * scale)
        r_mat = stage_mat("Backdrop Rib", (.18, .20, .24), metal=.74, rough=.34)
        for idx_r in range(-10, 11):
            add_stage_box(
                f"Backdrop Rib {idx_r + 11:02d}",
                base_origin + right * ((idx_r + .38) * .28 * scale) + back * wall_d + up * (2.0 * scale),
                (.055 * scale, 4.2 * scale, .11 * scale),
                r_mat,
            )
    elif stage_kind == "cleanroom_env":
        cr_r, cr_b = yaw_c4d(10.0)
        wall_d = max(2.35 * scale, rear_extent + 1.75 * scale)
        w_origin = base_origin + back * wall_d
        w_mat = stage_mat("Cleanroom Wall", (.74, .78, .83), rough=.42)
        t_mat = stage_mat("Cleanroom Trim", (.82, .85, .88), metal=.86, rough=.24)
        win_mat = stage_mat("Cleanroom Glass", (.70, .78, .86), rough=.18, emit_lum=.50)
        add_stage_box("Cleanroom Wall", w_origin + cr_b * (.06 * scale) + up * (1.85 * scale), (14.0 * scale, 3.8 * scale, .10 * scale), w_mat, basis=(cr_r, cr_b))
        add_stage_box("Cleanroom Rail", w_origin + cr_b * (-.015 * scale) + up * (.42 * scale), (14.0 * scale, .055 * scale, .04 * scale), t_mat, basis=(cr_r, cr_b))
        add_stage_box("Cleanroom Window", w_origin + cr_b * (-.005 * scale) + up * (1.05 * scale), (12.0 * scale, .78 * scale, .025 * scale), win_mat, basis=(cr_r, cr_b))
        for mx in (-4.0, -2.35, -.75, .95, 2.65, 4.35):
            add_stage_box(f"Cleanroom Mullion {mx:+.2f}", w_origin + cr_r * (mx * scale) + cr_b * (-.022 * scale) + up * (1.05 * scale), (.045 * scale, .82 * scale, .045 * scale), t_mat, basis=(cr_r, cr_b))
    elif stage_kind == "factory_hall":
        fh_r, fh_b = yaw_c4d(16.0)
        wall_d = max(2.85 * scale, rear_extent + 2.2 * scale)
        w_origin = base_origin + back * wall_d
        dado_mat = stage_mat("Factory Dado", (.58, .61, .65), rough=.50)
        col_mat = stage_mat("Factory Column", (.52, .55, .60), metal=.68, rough=.30)
        cur_mat = stage_mat("Factory Curtain", (.78, .84, .90), rough=.22, emit_lum=.62)
        stripe_mat = stage_mat("Factory Aisle", (.34, .46, .58), rough=.42)
        add_stage_box("Factory Dado", w_origin + fh_b * (.06 * scale) + up * (.305 * scale), (16.0 * scale, .61 * scale, .12 * scale), dado_mat, basis=(fh_r, fh_b))
        add_stage_box("Factory Curtain", w_origin + fh_b * (.10 * scale) + up * (2.43 * scale), (16.0 * scale, 3.6 * scale, .06 * scale), cur_mat, basis=(fh_r, fh_b))
        for idx_c, cx in enumerate((-2.05, 1.85)):
            add_stage_box(f"Factory Column {idx_c + 1}", w_origin + fh_r * (cx * scale) + fh_b * (-.26 * scale) + up * (2.1 * scale), (.24 * scale, 4.2 * scale, .24 * scale), col_mat, basis=(fh_r, fh_b))
        stripe_d = max(1.25 * scale, rear_extent + .68 * scale)
        add_stage_box("Factory Aisle", base_origin + back * stripe_d + up * (.0006 * scale), (15.0 * scale, .001 * scale, .040 * scale), stripe_mat, basis=(fh_r, fh_b))
    elif stage_kind == "gobo":
        add_light("Gobo sun", -2.55, 1.10, 2.25, .16, .16, 1.22, (1.0, .948, .872), True)

    if engine in native.ENGINES:
        if not use_transparent:
            native.sweep(
                scene,
                group,
                engine,
                V(mid.x, floor_y, mid.z),
                scale,
                right,
                front,
                sweep_rgb=cfg["c4d_sweep_rgb"],
                sweep_rough=cfg["floor_rough"],
            )
        return

    refl_targets = []
    if screens:
        refl_targets.append(max(screens, key=lambda item: item[0].GetLength()))
    if windows and (cfg["dark"] or coat == "dark_mid" or not screens):
        best_w = max(windows, key=lambda item: item[0].GetLength())
        if not refl_targets or (best_w[1] - refl_targets[0][1]).GetLength() > .28 * scale:
            refl_targets.append(best_w)

    for idx_rf, (extent_s, center_s) in enumerate(refl_targets):
        axis = min(range(3), key=lambda i: extent_s[i])
        ray = (center_s - camera.GetAbsPos()).GetNormalized()
        ray[axis] *= -1
        span = max(extent_s.x, extent_s.y, extent_s.z) * 1.45
        u = ray.Cross(up if abs(ray.y) < .98 else right).GetNormalized()
        v = u.Cross(ray)
        card = c.PolygonObject(4, 1)
        card.SetName(f"HLR • Screen reflection {idx_rf + 1}")
        scene.InsertObject(card, parent=group)
        card.SetAbsPos(center_s + ray * scale * 1.6)
        card.SetAllPoints([(u * (x + .42 * y) + v * y) * span for x, y in ((0, -1), (1, -1), (1, 1), (0, 1))])
        card.SetPolygon(0, c.CPolygon(0, 1, 2, 3))
        card.Message(c.MSG_UPDATE)
        mask = card.MakeTag(c.Tcompositing)
        for flag in (
            c.COMPOSITINGTAG_SEENBYCAMERA,
            c.COMPOSITINGTAG_CASTSHADOW,
            c.COMPOSITINGTAG_SEENBYTRANSPARENCY,
            c.COMPOSITINGTAG_SEENBYREFRACTION,
        ):
            mask[flag] = False
        card.SetEditorMode(c.MODE_OFF)
        white = c.BaseMaterial(c.Mmaterial)
        white.SetName(card.GetName())
        white[c.MATERIAL_USE_REFLECTION] = white[c.MATERIAL_USE_COLOR] = False
        white[c.MATERIAL_USE_LUMINANCE] = True
        white[c.MATERIAL_LUMINANCE_COLOR] = V(.86, .92, 1.)
        white[c.MATERIAL_LUMINANCE_BRIGHTNESS] = .98 if (cfg["dark"] or coat == "dark_mid") else .88
        scene.InsertMaterial(white)
        card.MakeTag(c.Ttexture).SetMaterial(white)

    f_tone, f_lum, sky_lum = cfg["c4d_floor_lum"]
    sw_rgb = V(*cfg["c4d_sweep_rgb"])
    if use_transparent:
        return
    for kind, name, tone, lum in ((c.Ofloor, "Sweep", f_tone, f_lum), (c.Osky, "Sky", 0., sky_lum)):
        obj = add(kind, name, V(mid.x, floor_y, mid.z))
        mat = c.BaseMaterial(c.Mmaterial)
        mat.SetName(obj.GetName())
        mat[c.MATERIAL_USE_REFLECTION] = cfg["floor_coat"] > 0 and kind == c.Ofloor
        if mat[c.MATERIAL_USE_REFLECTION]:
            mat.RemoveReflectionAllLayers()
            rl = mat.AddReflectionLayer()
            rid = rl.GetDataID()
            mat[rid + c.REFLECTION_LAYER_MAIN_DISTRIBUTION] = c.REFLECTION_DISTRIBUTION_GGX
            mat[rid + c.REFLECTION_LAYER_MAIN_VALUE_ROUGHNESS] = cfg["floor_rough"]
            mat[rid + c.REFLECTION_LAYER_MAIN_VALUE_REFLECTION] = cfg["floor_coat"]
        mat[c.MATERIAL_COLOR_COLOR] = sw_rgb * tone
        mat[c.MATERIAL_USE_LUMINANCE] = True
        mat[c.MATERIAL_LUMINANCE_COLOR] = sw_rgb * lum
        scene.InsertMaterial(mat)
        obj.MakeTag(c.Ttexture).SetMaterial(mat)


def load(path):
    scene = c.documents.LoadDocument(str(path), c.SCENEFILTER_OBJECTS | c.SCENEFILTER_MATERIALS)
    if scene is None:
        raise RuntimeError("Cinema 4D could not load " + str(path))
    return scene


def run(
    source,
    output,
    *,
    preview=False,
    width=None,
    overrides=None,
    keep_studio=False,
    azimuth=31,
    elevation=11,
    lens=85.0,
    engine="auto",
    project_only=False,
    scene_preset="catalog_light",
    machine="auto",
    coat="auto",
    restyle=False,
    ortho=False,
    transparent=False,
):
    if scene_preset not in STUDIOS:
        raise ValueError("Unknown studio scene preset: " + str(scene_preset))
    if machine not in MACHINES or coat not in COATS:
        raise ValueError("Invalid machine or coat preset")
    out = Path(output).expanduser().resolve()
    if out.exists():
        raise FileExistsError("Choose a new output folder: " + str(out))
    mapping = json.loads(Path(overrides).read_text(encoding="utf-8")) if overrides else {}
    if not isinstance(mapping, dict) or any(v not in (*PRESETS, "KEEP") for v in mapping.values()):
        raise ValueError("Map part IDs to a preset or KEEP")
    if isinstance(source, c.documents.BaseDocument):
        scene = source.GetClone()
        scene.SetDocumentPath(source.GetDocumentPath())
    else:
        path = Path(source).expanduser().resolve(strict=True)
        if path.suffix.lower() not in {".c4d", ".fbx", ".obj", ".stl"}:
            raise ValueError("Use .c4d or export a mesh first")
        scene = load(path)
    scene.ExecutePasses(None, True, True, True, c.BUILDFLAGS_NONE)
    rd = scene.GetActiveRenderData()

    def existing(nodes):
        for obj in nodes:
            if obj.GetName() == RIG or obj.GetType() in (
                native.RS_LIGHT,
                c.Olight,
                c.Ofloor,
                c.Osky,
                c.Obackground,
                c.Oenvironment,
            ):
                return True
            if existing(obj.GetChildren()):
                return True
        return False

    if keep_studio is None:
        keep_studio = existing(scene.GetObjects())
    engine = native.select(rd, engine, keep_studio)
    if not keep_studio and existing(scene.GetObjects()):
        raise ValueError("Existing studio: isolate equipment first or use keep_studio")
    if keep_studio and not scene.GetRenderBaseDraw().HasCameraLink():
        raise ValueError("原工程已有灯光或背景，请先绑定渲染相机，或另行导出纯设备副本。")
    if (width is not None and width < 2) or not -89 < elevation < 89:
        raise ValueError("Use a positive width and an elevation between -89 and 89 degrees.")
    items = list(objects(scene))
    points = [p for item in items if item[3] for p in item[-1]]
    if not points:
        raise ValueError("No visible geometry")
    lo, hi = bounds(points)
    if (hi - lo).GetLength() < 1.e-7:
        raise ValueError("Degenerate geometry")
    notice = None
    if engine in native.ENGINES:
        notice = native.configure(rd, engine, preview, keep_studio)
        if notice:
            print(notice)
    rows, screens, windows, detected_machine = assign(
        scene,
        items,
        lo,
        hi,
        mapping,
        preview,
        engine,
        machine=machine,
        coat=coat,
        restyle=restyle,
    )
    ratio = rd[c.RDATA_XRES] / rd[c.RDATA_YRES] if keep_studio else 1.5
    w = width or (960 if preview else 3600)
    h = max(1, round(w / ratio))
    use_transparent = transparent or bool(STUDIOS[scene_preset].get("transparent"))
    if not keep_studio:
        if engine == "standard":
            rd[c.RDATA_RENDERENGINE] = c.RDATA_RENDERENGINE_STANDARD
        rd[c.RDATA_AUTOLIGHT] = False
        studio(
            scene,
            lo,
            hi,
            points,
            ratio,
            azimuth,
            elevation,
            preview,
            screens,
            windows,
            engine,
            scene_preset=scene_preset,
            coat=coat,
            ortho=ortho,
            lens=lens,
            transparent=use_transparent,
        )
    rd[c.RDATA_XRES], rd[c.RDATA_YRES] = float(w), float(h)
    rd[c.RDATA_FILMASPECT] = ratio
    rd[c.RDATA_ANTIALIASING] = c.RDATA_ANTIALIASING_BEST
    rd[c.RDATA_AAMAXLEVEL] = c.RDATA_AAMAXLEVEL_2 if preview else c.RDATA_AAMAXLEVEL_4
    rd[c.RDATA_FORMAT] = c.FILTER_PNG
    rd[c.RDATA_FORMATDEPTH] = c.RDATA_FORMATDEPTH_16
    rd[c.RDATA_ALPHACHANNEL] = use_transparent
    if hasattr(c, "RDATA_STRAIGHTALPHA"):
        rd[c.RDATA_STRAIGHTALPHA] = use_transparent
    rd[c.RDATA_RENDERREGION] = False
    rd[c.RDATA_MULTIPASS_ENABLE] = False
    rd[c.RDATA_MULTIPASS_SAVEIMAGE] = False
    rd[c.RDATA_PATH] = "render"
    rd[c.RDATA_SAVEIMAGE] = False
    rd[c.RDATA_GLOBALSAVE] = False
    review_ids = [r["id"] for r in rows if not r["hidden"] and r["confidence"] in ("空间推断", "父级推断", "低")]
    report = dict(
        source=scene.GetDocumentName(),
        engine=engine,
        scene=scene_preset,
        scene_category=STUDIOS[scene_preset]["category"],
        scene_label=STUDIOS[scene_preset]["label"],
        machine=detected_machine,
        coat=coat,
        notices=[notice] if notice else [],
        objects=len(items),
        slots=len(rows),
        axis="Y-up",
        zone_counts=dict(sorted((z, sum(1 for r in rows if r["zone"] == z)) for z in set(r["zone"] for r in rows))),
        review=review_ids,
        parts=rows,
    )
    scene.SetDocumentName("studio.c4d")
    out.mkdir(parents=True)
    flags = c.SAVEPROJECT_SCENEFILE | c.SAVEPROJECT_ASSETS | c.SAVEPROJECT_USEDOCUMENTNAMEASFILENAME
    missing = []
    if not c.documents.SaveProject(scene, flags, str(out), [], missing) or missing:
        raise RuntimeError("SaveProject failed or assets missing: " + str(missing))
    saved = load(out / "studio.c4d")
    saved.ExecutePasses(None, True, True, True, c.BUILDFLAGS_NONE)
    if not saved.GetRenderBaseDraw().HasCameraLink():
        raise RuntimeError("Saved camera not linked")
    if sum(1 for _ in objects(saved)) != len(items):
        raise RuntimeError("Saved object count differs from the input")
    if c.documents.GetAllAssetsNew(saved, False, "", c.ASSETDATA_FLAG_0, []) != c.GETALLASSETSRESULT_OK:
        raise RuntimeError("Check linked assets in the saved project")
    if engine in native.ENGINES:
        names = {r["material"] for r in rows if r["preset"] != "KEEP"}
        if not keep_studio and not use_transparent:
            names.add("HLR • Sweep")
        native.verify(saved, engine, names)

    def record(status):
        report["status"] = status
        (out / "parts.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    record("project_saved")
    if mapping:
        (out / "overrides.json").write_text(json.dumps(mapping, ensure_ascii=False, indent=2), encoding="utf-8")
    if project_only:
        print("HLR", engine, scene_preset, "project only", out)
        return
    bmp = c.bitmaps.MultipassBitmap(w, h, c.COLORMODE_RGBAw if use_transparent else c.COLORMODE_RGBw)
    status = c.documents.RenderDocument(saved, saved.GetActiveRenderData().GetData(), bmp, c.RENDERFLAGS_EXTERNAL)
    if status != c.RENDERRESULT_OK:
        record("render_failed")
        raise RuntimeError(f"{engine} 渲染失败（C4D 返回 {status}）。工程已保存至 {out}。请检查渲染日志、授权与计算设备。")
    if bmp.Save(str(out / "render.png"), c.FILTER_PNG, None, c.SAVEBIT_16BITCHANNELS) != c.IMAGERESULT_OK:
        record("png_failed")
        raise RuntimeError("PNG save failed")
    record("rendered")
    print("HLR", scene_preset, detected_machine, len(items), "objects,", len(report["review"]), "spatial/review,", out)


def main():
    if isinstance(globals().get("doc"), c.documents.BaseDocument):
        folder = c.storage.LoadDialog(title="选择输出位置", flags=c.FILESELECT_DIRECTORY)
        if folder:
            ident = doc.GetActiveRenderData()[c.RDATA_RENDERENGINE]
            project = ident in native.ENGINES.values() and c.gui.QuestionDialog(
                "只生成可编辑工程和零件清单？选择否将调用当前渲染器出图。"
            )
            preview = not project and c.gui.QuestionDialog("先出 960 像素预览？选择否将直接渲染 3600 像素主图。")
            dark = c.gui.QuestionDialog("启用暗调商业宣传片影棚（dark_drama）？选择否将使用标准柔灰白画册棚（catalog_light）。")
            target = Path(folder) / datetime.now().strftime("HLR-%Y%m%d-%H%M%S")
            try:
                run(
                    doc,
                    target,
                    preview=preview,
                    keep_studio=None,
                    project_only=project,
                    scene_preset="dark_drama" if dark else "catalog_light",
                )
            except (ValueError, RuntimeError, OSError) as error:
                c.gui.MessageDialog(str(error))
                return
            c.gui.MessageDialog(
                ("已输出工程与材质清单，未渲染\n" if project else "已输出工程、图片与材质清单\n") + str(target)
            )
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("output")
    ap.add_argument("--engine", choices=["auto", "standard", "redshift", "octane"], default="auto")
    ap.add_argument("--scene", dest="scene_preset", choices=list(STUDIOS), default="catalog_light")
    ap.add_argument("--machine", choices=list(MACHINES), default="auto")
    ap.add_argument("--coat", choices=list(COATS), default="auto")
    ap.add_argument("--restyle", action="store_true")
    ap.add_argument("--ortho", action="store_true")
    ap.add_argument("--transparent", action="store_true")
    ap.add_argument("--project-only", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--width", type=int)
    ap.add_argument("--lens", type=float, default=85.0)
    ap.add_argument("--azimuth", type=float, default=31)
    ap.add_argument("--elevation", type=float, default=11)
    ap.add_argument("--keep-studio", action="store_true")
    ap.add_argument("--map", dest="overrides")
    run(**vars(ap.parse_args()))


if __name__ == "__main__":
    main()
