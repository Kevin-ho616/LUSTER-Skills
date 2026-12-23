"""Headless, single-job Blender renderer. Use only in a separate background process."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from finishes import (
    COATS,
    MACHINES,
    PRESETS,
    STUDIOS,
    TINTABLE_KEYS,
    TRAITS,
    analyze_assembly,
    is_placeholder_name,
    named,
    normal,
)

if not bpy.app.background:
    raise RuntimeError("Use headless Blender")

parser = argparse.ArgumentParser()
parser.add_argument("source", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--map", type=Path)
parser.add_argument("--preview", action="store_true")
parser.add_argument("--split", action="store_true")
parser.add_argument("--keep-camera", action="store_true")
parser.add_argument("--scene", choices=tuple(STUDIOS), default="catalog_light")
parser.add_argument("--machine", choices=MACHINES, default="auto")
parser.add_argument("--coat", choices=COATS, default="auto")
parser.add_argument("--restyle", action="store_true")
parser.add_argument("--ortho", action="store_true")
parser.add_argument("--transparent", action="store_true")
parser.add_argument("--lens", type=float, default=85.0)
parser.add_argument("--exposure", type=float)
parser.add_argument("--azimuth", type=float, default=31.0)
parser.add_argument("--elevation", type=float, default=11.0)
parser.add_argument("--width", type=int)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

src = args.source.resolve(strict=True)
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
if any((out / n).exists() for n in ("parts.json", "studio.blend", "render.png")):
    raise FileExistsError("Select a new output directory")

overrides = json.loads(args.map.read_text(encoding="utf-8")) if args.map else {}
if not isinstance(overrides, dict) or any(k not in (*PRESETS, "KEEP") for k in overrides.values()):
    raise ValueError("Map object name or name#slot to a preset or KEEP")

ext = src.suffix.lower()
if ext == ".blend":
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext == ".obj":
        with src.open("rb") as f:
            cad = f.readline(80).startswith(b"# Hunter Luster Render Z-up")
        axis = {"forward_axis": "Y", "up_axis": "Z"} if cad else {}
        bpy.ops.wm.obj_import(filepath=str(src), **axis)
    elif ext == ".fbx":
        bpy.ops.wm.fbx_import(filepath=str(src))
    elif ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(src))
    elif ext == ".stl":
        bpy.ops.wm.stl_import(filepath=str(src))
    else:
        raise ValueError("Convert to OBJ/GLB or BLEND first")

scene = bpy.context.scene
if args.split:
    ob = [o for o in scene.objects if o.type == "MESH"]
    if len(ob) != 1 or ob[0].data.shape_keys or ob[0].modifiers:
        raise ValueError("Split requires one plain mesh")
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob[0]
    ob[0].select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")

bpy.context.view_layer.update()
objs = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons)]
if not objs:
    raise ValueError("No mesh solids")


def bounds(points):
    return [Vector(fn(p[i] for p in points) for i in range(3)) for fn in (min, max)]


boxes = {o: [o.matrix_world @ Vector(p) for p in o.bound_box] for o in objs}
corners = [p for o in objs if not o.hide_render and o.visible_get() for p in boxes[o]]
if not corners:
    raise ValueError("No visible meshes")
lo, hi = bounds(corners)
extent = hi - lo
scale = max(extent)
if scale < 1e-7:
    raise ValueError("Degenerate bounds")
mid = (lo + hi) / 2

palette = {
    "red": "C42425",
    "green": "008953",
    "amber": "E59817",
    "yellow": "EBB91E",
    "blue": "205B9B",
    "black": "252933",
    "white": "E7E9E9",
}
aliases = {"红": "red", "绿": "green", "橙": "amber", "黄": "yellow", "蓝": "blue", "黑": "black", "白": "white"}


def srgb(h):
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb) + (1.,)


def colored(mat, slot, part):
    if mat:
        node = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.node_tree else None
        c = node.inputs["Base Color"].default_value if node else mat.diffuse_color
        if max(c[:3]) - min(c[:3]) > .12:
            return tuple(c[:3]) + (1.,)
    for text in (slot, part):
        n = normal(text)
        for word, name in aliases.items():
            if word in n:
                return palette[name]
        for name in palette:
            if name in n.split():
                return palette[name]
    return ""


cache = {}


def material(key, tint=""):
    if (key, tint) in cache:
        return cache[key, tint]
    color, metal, rough = PRESETS[key]
    trait = TRAITS.get(key, {})
    suffix = "source" if isinstance(tint, tuple) else tint
    mat = bpy.data.materials.new("HLR • " + key + (" • " + suffix if suffix else ""))
    if mat.node_tree is None:
        mat.use_nodes = True
    tree = mat.node_tree
    bs = tree.nodes.get("Principled BSDF")
    base_rgba = tint if isinstance(tint, tuple) else srgb(tint or color)
    mat.diffuse_color = bs.inputs["Base Color"].default_value = base_rgba
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal

    trans = trait.get("trans", 0.0)
    if trans > 0:
        bs.inputs["Transmission Weight"].default_value = trans
        bs.inputs["IOR"].default_value = trait.get("ior", 1.5)

    coat = trait.get("coat")
    if coat:
        bs.inputs["Coat Weight"].default_value = coat[0]
        bs.inputs["Coat Roughness"].default_value = coat[1]

    aniso = trait.get("aniso", 0.0)
    if aniso and "Anisotropic" in bs.inputs:
        bs.inputs["Anisotropic"].default_value = aniso

    emit = trait.get("emit", 0.0)
    if emit > 0 and (key != "B06" or tint):
        bs.inputs["Emission Color"].default_value = base_rgba
        bs.inputs["Emission Strength"].default_value = emit

    bump_kind = trait.get("bump")
    if bump_kind:
        coord = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        bump = tree.nodes.new("ShaderNodeBump")
        coord.location = (-980, -300)
        noise.location = (-760, -300)
        bump.location = (-470, -240)
        if bump_kind == "fine_pearl":
            noise.inputs["Scale"].default_value = 3200 / scale
            noise.inputs["Detail"].default_value = 2
            bump.inputs["Strength"].default_value = .042
            bump.inputs["Distance"].default_value = scale * .00002
        elif bump_kind == "sandblast":
            noise.inputs["Scale"].default_value = 2500 / scale
            noise.inputs["Detail"].default_value = 3
            bump.inputs["Strength"].default_value = .065
            bump.inputs["Distance"].default_value = scale * .000026
        elif bump_kind == "granite":
            noise.inputs["Scale"].default_value = 2200 / scale
            noise.inputs["Detail"].default_value = 6
            noise.inputs["Roughness"].default_value = .65
            bump.inputs["Strength"].default_value = .04
            bump.inputs["Distance"].default_value = scale * .000022
            rng = tree.nodes.new("ShaderNodeMapRange")
            rng.location = (-470, -450)
            rng.inputs[1].default_value = .25
            rng.inputs[2].default_value = .75
            rng.inputs[3].default_value = max(.18, rough - .06)
            rng.inputs[4].default_value = min(.55, rough + .08)
            tree.links.new(noise.outputs["Fac"], rng.inputs[0])
            tree.links.new(rng.outputs[0], bs.inputs["Roughness"])
        else:
            noise.inputs["Scale"].default_value = 1800 / scale
            noise.inputs["Detail"].default_value = 2
            bump.inputs["Strength"].default_value = .08
            bump.inputs["Distance"].default_value = scale * .000034
        tree.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])

    cache[key, tint] = mat
    return mat


def has_custom_graph(m):
    if not m or not m.node_tree:
        return False
    return any(n.type not in ("OUTPUT_MATERIAL", "BSDF_PRINCIPLED") for n in m.node_tree.nodes)


def protected(m, restyle=False):
    if not m:
        return False
    if m.name.startswith("HLR • "):
        return True
    if has_custom_graph(m):
        return True
    if restyle or is_placeholder_name(m.name):
        return False
    if m.node_tree:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED" and any(
                n.inputs[k].default_value > 0
                for k in ("Transmission Weight", "Emission Strength", "Metallic")
                if k in n.inputs
            ):
                return True
    return False


def slot_boxes(obj):
    if len(obj.material_slots) < 2:
        return {}
    mesh = obj.data

    def column(rows_data, key):
        arr = np.empty(len(rows_data), dtype=np.int32)
        rows_data.foreach_get(key, arr)
        return arr

    indices = column(mesh.loops, "vertex_index")
    ids = np.repeat(column(mesh.polygons, "material_index"), column(mesh.polygons, "loop_total"))
    xyz = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", xyz)
    transform = np.asarray(obj.matrix_world)
    xyz = xyz.reshape((-1, 3)) @ transform[:3, :3].T + transform[:3, 3]
    lower = np.full((len(obj.material_slots), 3), np.inf)
    upper = -lower
    for axis in range(3):
        values = xyz[indices, axis]
        np.minimum.at(lower[:, axis], ids, values)
        np.maximum.at(upper[:, axis], ids, values)
    return {i: (Vector(lower[i]), Vector(upper[i])) for i in np.unique(ids)}


# Pass 1: Gather full scene inventory & direct semantic signals so we understand the whole assembly first.
slot_records = []
assembly_entries = []
for obj in objs:
    whole = bounds(boxes[obj])
    local = slot_boxes(obj)
    parents = []
    p = obj.parent
    while p:
        parents.append(p.name)
        p = p.parent
    for col in obj.users_collection:
        if col.name not in ("Scene Collection", "Master Collection") and col.name not in parents:
            parents.append(col.name)
    label = obj.name.split("__")[-1]
    oname, owhy = named(label)
    slots = list(obj.material_slots) or [None]
    for i, slot in enumerate(slots):
        a, b = local.get(i, whole)
        original = slot.material if slot else None
        mname = original.name if original else ""
        mkey, mwhy = (None, "") if is_placeholder_name(mname) else named(mname)
        sem_key = oname or mkey
        sem_reason = ("对象名 " + owhy) if oname else ("材质槽 " + mwhy if mkey else "")
        sem_conf = "高" if sem_key else ""
        if mkey and (len(obj.material_slots) > 1 or mkey == "A06.keep" or (oname in ("A01", "A02", "A03") and mkey[0] != "A")):
            sem_key, sem_reason, sem_conf = mkey, "材质槽 " + mwhy, "高"
        if not sem_key:
            for parent in obj.name.split("__")[:-1] + parents:
                suggestion, token = named(parent)
                if suggestion:
                    sem_key, sem_reason, sem_conf = suggestion, "父级 " + token, "父级推断"
                    break
        if oname == "A06.keep":
            sem_key, sem_reason, sem_conf = "A06.keep", "对象名 " + owhy, "保留"
        token = f"{obj.name}#{i}"
        visible = not obj.hide_render and obj.visible_get()
        slot_records.append((obj, i, slot, token, label, parents, a, b, original, mname, sem_key, sem_reason, sem_conf, visible))
        if visible:
            assembly_entries.append({
                "uid": token,
                "name": label,
                "slot_name": mname,
                "parents": parents,
                "lo": (a.x, a.y, a.z),
                "hi": (b.x, b.y, b.z),
                "semantic_key": sem_key,
            })

# Pass 2: Spatial architecture & co-occurrence topology analysis across the entire machine.
topology = analyze_assembly(assembly_entries, up_axis=2, machine=args.machine, coat=args.coat)
zones = topology["zones"]
inferred = topology["inferred"]
detected_machine = topology["machine"]

# Pass 3: Assign coordinated materials across all zones while honoring protected assets and overrides.
screens = []
windows = []
rows = []
seen = set()

for obj, i, slot, token, label, parents, a, b, original, mname, sem_key, sem_reason, sem_conf, visible in slot_records:
    size = (b - a) / scale
    center = [((a[ax] + b[ax]) * .5 - lo[ax]) / max(extent[ax], 1e-8) for ax in range(3)]
    zone = zones.get(token, "hidden")
    inf_key, inf_reason = inferred.get(token, ("D01", "空间位置 内部结构件"))

    key = sem_key
    reason = sem_reason
    confidence = sem_conf or "空间推断"
    if not key:
        key, reason, confidence = inf_key, inf_reason, "空间推断"

    # Apply machine coat override to generic outer enclosure panels when requested.
    if args.coat == "silver_white" and zone in ("outer_shell", "top_crown") and key == "A01":
        key, reason = "A02", reason + " / 珍珠银白机身"
    elif args.coat == "dark_mid" and zone == "outer_shell" and key == "A01" and .37 <= center[2] <= .80:
        key, reason = "A03", reason + " / 深色中段舱门"

    tint = colored(original, mname, label if len(obj.material_slots) < 2 else "")
    if key in ("B05", "B06", "G03") and not tint:
        reason += " / 默认本色"
    if key in ("B01", "B01.dark", "B02") and (min(size) < 1e-6 or min(size) > .12):
        if confidence == "高":
            confidence = "待复核"
        reason += " / 待核对窗板厚度或复合门"

    candidate = key
    is_prot = protected(original, restyle=args.restyle)
    is_non_placeholder_custom = bool(original and not is_placeholder_name(mname) and not args.restyle)

    if key == "A06.keep":
        key, reason, confidence = "KEEP", "保护原有标识", "保留"
    elif is_prot:
        key, reason, confidence = "KEEP", "保留已有精制材质 / " + reason, "保留"
    elif confidence in ("空间推断", "父级推断") and is_non_placeholder_custom:
        key, reason, confidence = "KEEP", "保留已有命名材质 / " + reason, "保留"

    name = token if token in overrides else obj.name
    if name in overrides:
        key, confidence, reason = overrides[name], "指定", "项目映射"
        seen.add(name)

    if key not in ("KEEP", "A06.keep", "NEUTRAL") and not obj.library:
        use_tint = tint if key in TINTABLE_KEYS else ""
        if visible and key == "B03":
            screens.append((max(size), (a + b) / 2, size))
        elif visible and key in ("B01", "B01.dark", "B02", "B01.clear"):
            windows.append((max(size), (a + b) / 2, size))
        mat = material(key, use_tint)
        if slot:
            slot.link = "OBJECT"
            slot.material = mat
        else:
            if obj.data.users > 1 or obj.data.library:
                obj.data = obj.data.copy()
            obj.data.materials.append(mat)
    elif obj.library:
        key, reason, confidence = "KEEP", "外部链接", "保留"

    rows.append(dict(
        id=token,
        zone=zone,
        parents=parents,
        original=mname,
        preset=key,
        candidate=candidate,
        reason=reason,
        confidence=confidence,
        size=[round(d, 6) for d in b - a],
        center=[round(c, 4) for c in center],
        hidden=not visible,
        material=obj.material_slots[i].material.name if obj.material_slots and obj.material_slots[i].material else "",
    ))

if set(overrides) - seen:
    raise ValueError("Unmatched overrides: " + str(set(overrides) - seen))

review_ids = [r["id"] for r in rows if not r["hidden"] and r["confidence"] in ("空间推断", "父级推断", "待复核", "低")]
report = dict(
    source=src.name,
    scene=args.scene,
    scene_label=STUDIOS[args.scene]["label"],
    machine=detected_machine,
    coat=args.coat,
    objects=len(objs),
    slots=len(rows),
    bounds=[list(lo), list(hi)],
    zone_counts=dict(sorted((z, sum(1 for r in rows if r["zone"] == z)) for z in set(r["zone"] for r in rows))),
    review=review_ids,
    parts=rows,
)
(out / "parts.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

# Build isolated studio lighting & environment according to selected preset.
cfg = STUDIOS[args.scene]
for ob in scene.objects:
    if ob.type == "LIGHT" and not ob.library:
        ob.hide_render = True

world = bpy.data.worlds.new("HLR Studio • " + args.scene)
if world.node_tree is None:
    world.use_nodes = True
bg_node = world.node_tree.nodes.get("Background")
bg_node.inputs[0].default_value = (*cfg["world_color"], 1.0)
bg_node.inputs[1].default_value = cfg["world_strength"]
scene.world = world

r = scene.render
r.engine = "CYCLES"
scene.cycles.samples = 16 if args.preview else (220 if cfg["dark"] else 160)
scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = .04 if args.preview else (.007 if cfg["dark"] else .009)
scene.cycles.max_bounces = 10
scene.cycles.transmission_bounces = 8
r.use_compositing = False
r.use_sequencer = False
r.use_border = False
r.film_transparent = args.transparent
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA" if args.transparent else "RGB"
r.image_settings.color_depth = "8" if args.preview else "16"
r.filepath = str(out / "render.png")

scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.view_settings.look = "None"
scene.view_settings.exposure = args.exposure if args.exposure is not None else cfg["exposure"]
scene.view_settings.gamma = 1.0


def add(name, data, pos):
    ob = bpy.data.objects.new("HLR " + name, data)
    scene.collection.objects.link(ob)
    ob.location = pos
    return ob


if not args.keep_camera:
    r.resolution_x = args.width or (960 if args.preview else 3600)
    r.resolution_y = round(r.resolution_x * 2 / 3)
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    cam = scene.camera = add("Camera", bpy.data.cameras.new("Studio"), mid)
    cam.data.lens = args.lens
    cam.data.clip_start = .002 * scale
    cam.data.clip_end = 120 * scale
    az, el = map(math.radians, (args.azimuth, args.elevation))
    direction = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    rot = (-direction).to_track_quat("-Z", "Y")
    cam.rotation_euler = rot.to_euler()
    xyz = [rot.inverted() @ (p - mid) for p in corners]
    aspect = r.resolution_x / r.resolution_y
    if args.ortho:
        cam.data.type = "ORTHO"
        span_x = max(p.x for p in xyz) - min(p.x for p in xyz)
        span_y = max(p.y for p in xyz) - min(p.y for p in xyz)
        cam.data.ortho_scale = max(span_x, span_y * aspect) / .86
        cx = (max(p.x for p in xyz) + min(p.x for p in xyz)) * .5
        cy = (max(p.y for p in xyz) + min(p.y for p in xyz)) * .5
        cam.location = mid + rot @ Vector((cx, cy, 0.0)) + direction * (scale * 4.0)
    else:
        distance = max(
            p.z + max(abs(p.x), abs(p.y) * aspect) * 2 * cam.data.lens / cam.data.sensor_width / .86
            for p in xyz
        )
        cam.location = mid + direction * distance
        for axis, attr in ((0, "shift_x"), (1, "shift_y")):
            uv = [p[axis] / (distance - p.z) * cam.data.lens / cam.data.sensor_width for p in xyz]
            setattr(cam.data, attr, (max(uv) + min(uv)) / 2)
else:
    cam = scene.camera
    if not cam:
        raise ValueError("No source camera")
    width = args.width or (960 if args.preview else r.resolution_x)
    r.resolution_y = round(width * r.resolution_y / r.resolution_x)
    r.resolution_x = width

front = cam.location - mid
front.z = 0
front = front.normalized() if front.length else Vector((0, -1, 0))
right = Vector((-front.y, front.x, 0))


def softbox(name, x, y, z, w, h, power, tone):
    light = bpy.data.lights.new(name, "AREA")
    light.shape = "RECTANGLE"
    light.size = w * scale
    light.size_y = h * scale
    light.energy = power * scale ** 2
    light.color = tone
    ob = add(name, light, mid + scale * (x * right + y * front + Vector((0, 0, z))))
    ob.rotation_euler = (mid - ob.location).to_track_quat("-Z", "Y").to_euler()


for lname, lx, ly, lz, lw, lh, lpow, _c4d_pow, ltone, _sh in cfg["lights"]:
    softbox(lname, lx, ly, lz, lw, lh, lpow, ltone)

# Glossy-only negative-fill absorbing flags preserve dark-and-silver metallic contrast in bright studios.
if cfg["neg_fill"]:
    neg_mat = bpy.data.materials.new("HLR • negative fill")
    if neg_mat.node_tree is None:
        neg_mat.use_nodes = True
    neg_bs = neg_mat.node_tree.nodes.get("Principled BSDF")
    neg_bs.inputs["Base Color"].default_value = (.035, .04, .05, 1.0)
    neg_bs.inputs["Roughness"].default_value = .88
    for side, sx in (("L", -1.75), ("R", 1.75)):
        bpy.ops.mesh.primitive_plane_add(
            size=scale * 1.45,
            location=mid + scale * (sx * right + .18 * front + Vector((0, 0, .12))),
        )
        flag = bpy.context.object
        flag.name = "HLR Negative fill " + side
        flag.rotation_euler = (mid - flag.location).to_track_quat("Z", "Y").to_euler()
        flag.visible_camera = flag.visible_diffuse = flag.visible_shadow = False
        flag.visible_transmission = flag.visible_volume_scatter = False
        flag.data.materials.append(neg_mat)

# Glossy-only reflection flag angled for crisp 45-degree HMI screen or dark-cabinet window reflection.
refl_targets = screens or (windows if (cfg["dark"] or args.coat == "dark_mid") else [])
if refl_targets:
    _, pos, sz = max(refl_targets, key=lambda item: item[0])
    axis = min(range(3), key=lambda j: sz[j])
    eye = (cam.location - pos).normalized()
    ray = -eye
    ray[axis] = eye[axis]
    if abs(eye[axis]) > .28:
        span = max(sz) * 1.65
        rotation = (-ray).to_track_quat("Z", "Y")
        bpy.ops.mesh.primitive_plane_add(
            size=span,
            location=pos + ray * scale * 1.55 + rotation @ Vector((span * .49, 0, 0)),
        )
        card = bpy.context.object
        card.name = "HLR Reflection flag"
        card.rotation_euler = rotation.to_euler()
        card.rotation_euler.rotate_axis("Z", .40)
        card.visible_camera = card.visible_diffuse = card.visible_shadow = False
        card.visible_transmission = card.visible_volume_scatter = False
        cardmat = bpy.data.materials.new("HLR • glossy reflection")
        if cardmat.node_tree is None:
            cardmat.use_nodes = True
        lightshader = cardmat.node_tree.nodes.get("Principled BSDF")
        lightshader.inputs["Emission Color"].default_value = (.94, .97, 1.0, 1.0)
        boost = .65 if args.coat == "dark_mid" and not cfg["dark"] else 0.0
        lightshader.inputs["Emission Strength"].default_value = cfg["flag_strength"] + boost
        card.data.materials.append(cardmat)

bpy.ops.mesh.primitive_plane_add(size=scale * 110, location=(mid.x, mid.y, lo.z - .00003 * scale))
floor = bpy.context.object
floor.name = "HLR Sweep"
fmat = bpy.data.materials.new("HLR • floor " + args.scene)
if fmat.node_tree is None:
    fmat.use_nodes = True
fbs = fmat.node_tree.nodes.get("Principled BSDF")
fbs.inputs["Base Color"].default_value = (*cfg["floor_base"], 1.0)
fbs.inputs["Roughness"].default_value = .88 if args.transparent else cfg["floor_rough"]
if cfg["floor_coat"] > 0 and not args.transparent:
    fbs.inputs["Coat Weight"].default_value = cfg["floor_coat"]
    fbs.inputs["Coat Roughness"].default_value = max(.16, cfg["floor_rough"] * .85)

if args.transparent:
    floor.is_shadow_catcher = True
else:
    fbs.inputs["Emission Color"].default_value = (*cfg["floor_emit_color"], 1.0)
    ftree = fmat.node_tree
    point = ftree.nodes.new("ShaderNodeNewGeometry")
    dist = ftree.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = floor.location
    fade = ftree.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.clamp = False
    r0, r1, e0, e1 = cfg["floor_fade"]
    for idx_in, val in enumerate((r0 * scale, r1 * scale, e0, e1), 1):
        fade.inputs[idx_in].default_value = val
    point.location = (-950, -300)
    dist.location = (-760, -250)
    fade.location = (-540, -250)
    ftree.links.new(point.outputs["Position"], dist.inputs[0])
    ftree.links.new(dist.outputs["Value"], fade.inputs[0])
    ftree.links.new(fade.outputs[0], fbs.inputs["Emission Strength"])

floor.data.materials.append(fmat)
bpy.context.view_layer.update()

# Pack reachable image maps so labels survive moving a job to another folder.
for mat in {slot.material for obj in objs for slot in obj.material_slots if slot.material}:
    if not mat.node_tree:
        continue
    for node in mat.node_tree.nodes:
        img = getattr(node, "image", None)
        if img and not img.library and img.source == "FILE" and not img.packed_file and img.filepath:
            if Path(bpy.path.abspath(img.filepath)).is_file():
                img.pack()
            else:
                print("Missing image:", img.name)

bpy.context.preferences.filepaths.file_preview_type = "NONE"
bpy.ops.wm.save_as_mainfile(filepath=str(out / "studio.blend"), copy=True, relative_remap=True)
bpy.ops.render.render(write_still=True)
print("HLR", args.scene, detected_machine, len(objs), "meshes;", len(review_ids), "spatial/review;", out)
