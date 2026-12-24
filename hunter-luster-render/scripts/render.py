"""Headless, single-job Blender renderer. Use only in a separate background process."""
import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from finishes import (
    COATS,
    MACHINES,
    PRESETS,
    STUDIO_CATEGORIES,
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
    scene_category=STUDIOS[args.scene]["category"],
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
use_transparent = args.transparent or bool(cfg.get("transparent"))
stage_kind = None if use_transparent else cfg.get("stage")
plinth_h = .068 * scale if stage_kind == "plinth" else 0.0
plinth_pad = .16 * scale if stage_kind == "plinth" else 0.0
floor_z = lo.z - plinth_h - .00003 * scale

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
scene.cycles.samples = 16 if args.preview else (220 if cfg["dark"] else (180 if stage_kind else 160))
scene.cycles.use_denoising = True
scene.cycles.adaptive_threshold = .04 if args.preview else (.007 if cfg["dark"] else .009)
scene.cycles.max_bounces = 10
scene.cycles.transmission_bounces = 8
r.use_compositing = False
r.use_sequencer = False
r.use_border = False
r.film_transparent = use_transparent
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA" if use_transparent else "RGB"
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


def make_mat(name, base_rgb, *, metallic=0.0, rough=0.5, coat=0.0, emit_rgb=None, emit_strength=0.0):
    m = bpy.data.materials.new("HLR • " + name)
    if m.node_tree is None:
        m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bs.inputs["Metallic"].default_value = metallic
    bs.inputs["Roughness"].default_value = rough
    if coat > 0.0:
        bs.inputs["Coat Weight"].default_value = coat
        bs.inputs["Coat Roughness"].default_value = max(.14, rough * .8)
    if emit_strength > 0.0:
        bs.inputs["Emission Color"].default_value = (*(emit_rgb or base_rgb), 1.0)
        bs.inputs["Emission Strength"].default_value = emit_strength
    return m


def mix_rgba(tree, loc, fac, col_a, col_b):
    mx = tree.nodes.new("ShaderNodeMix")
    mx.data_type = "RGBA"
    mx.clamp_factor = True
    mx.location = loc
    s_fac = mx.inputs[0]
    s_a = next(s for s in mx.inputs if s.enabled and s.name == "A")
    s_b = next(s for s in mx.inputs if s.enabled and s.name == "B")
    s_out = next(s for s in mx.outputs if s.enabled)
    if isinstance(fac, (int, float)):
        s_fac.default_value = fac
    else:
        tree.links.new(fac, s_fac)
    if isinstance(col_a, tuple):
        s_a.default_value = col_a
    else:
        tree.links.new(col_a, s_a)
    if isinstance(col_b, tuple):
        s_b.default_value = col_b
    else:
        tree.links.new(col_b, s_b)
    return s_out


def add_box(name, pos, dims, rot, mat, bevel=0.0):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(dims), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = bevel > 0.0
    ob = add(name, mesh, pos)
    ob.rotation_euler = rot
    if mat:
        ob.data.materials.append(mat)
    return ob


frame_corners = list(corners)
if stage_kind == "plinth":
    for px in (lo.x - plinth_pad, hi.x + plinth_pad):
        for py in (lo.y - plinth_pad, hi.y + plinth_pad):
            for pz in (floor_z, lo.z):
                frame_corners.append(Vector((px, py, pz)))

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
    xyz = [rot.inverted() @ (p - mid) for p in frame_corners]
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
back = -front
stage_rot = Matrix(((right.x, back.x, 0.0), (right.y, back.y, 0.0), (0.0, 0.0, 1.0))).to_euler()
rear_extent = max((p - mid).dot(back) for p in corners)


def softbox(name, x, y, z, w, h, power, tone, spread_deg=None, aim=None):
    light = bpy.data.lights.new(name, "AREA")
    light.shape = "RECTANGLE"
    light.size = w * scale
    light.size_y = h * scale
    light.energy = power * scale ** 2
    light.color = tone
    if spread_deg is not None and hasattr(light, "spread"):
        light.spread = math.radians(spread_deg)
    ob = add(name, light, mid + scale * (x * right + y * front + Vector((0, 0, z))))
    target = mid if aim is None else aim
    ob.rotation_euler = (target - ob.location).to_track_quat("-Z", "Y").to_euler()
    return ob


for lname, lx, ly, lz, lw, lh, lpow, _c4d_pow, ltone, _sh in cfg["lights"]:
    sp = None
    low_n = lname.lower()
    if cfg["dark"] and any(t in low_n for t in ("rim", "kicker", "spot")):
        sp = 74.0 if "spot" in low_n else 82.0
    softbox(lname, lx, ly, lz, lw, lh, lpow, ltone, spread_deg=sp)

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

bpy.ops.mesh.primitive_plane_add(size=scale * 110, location=(mid.x, mid.y, floor_z))
floor = bpy.context.object
floor.name = "HLR Sweep"
fmat = bpy.data.materials.new("HLR • floor " + args.scene)
if fmat.node_tree is None:
    fmat.use_nodes = True
ftree = fmat.node_tree
fbs = ftree.nodes.get("Principled BSDF")
f_base_rgba = (*cfg["floor_base"], 1.0)
fbs.inputs["Base Color"].default_value = f_base_rgba
fbs.inputs["Roughness"].default_value = .88 if use_transparent else cfg["floor_rough"]
if cfg["floor_coat"] > 0 and not use_transparent:
    fbs.inputs["Coat Weight"].default_value = cfg["floor_coat"]
    fbs.inputs["Coat Roughness"].default_value = max(.16, cfg["floor_rough"] * .85)

if use_transparent:
    floor.is_shadow_catcher = True
else:
    fbs.inputs["Emission Color"].default_value = (*cfg["floor_emit_color"], 1.0)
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
    point.location = (-1250, -300)
    dist.location = (-1040, -260)
    fade.location = (-780, -260)
    ftree.links.new(point.outputs["Position"], dist.inputs[0])
    ftree.links.new(dist.outputs["Value"], fade.inputs[0])
    ftree.links.new(fade.outputs[0], fbs.inputs["Emission Strength"])

    floor_style = cfg.get("floor_style", "smooth")
    if floor_style != "smooth":
        rel_sub = ftree.nodes.new("ShaderNodeVectorMath")
        rel_sub.operation = "SUBTRACT"
        rel_sub.inputs[1].default_value = floor.location
        rel_sub.location = (-1040, 120)
        rel_sc = ftree.nodes.new("ShaderNodeVectorMath")
        rel_sc.operation = "SCALE"
        rel_sc.inputs["Scale"].default_value = 1.0 / scale
        rel_sc.location = (-860, 120)
        ftree.links.new(point.outputs["Position"], rel_sub.inputs[0])
        ftree.links.new(rel_sub.outputs["Vector"], rel_sc.inputs[0])

        def radial_mask(rad_near, rad_far, loc):
            mr = ftree.nodes.new("ShaderNodeMapRange")
            mr.interpolation_type = "SMOOTHSTEP"
            mr.clamp = True
            mr.location = loc
            mr.inputs[1].default_value = rad_near * scale
            mr.inputs[2].default_value = rad_far * scale
            mr.inputs[3].default_value = 1.0
            mr.inputs[4].default_value = 0.0
            ftree.links.new(dist.outputs["Value"], mr.inputs[0])
            return mr.outputs[0]

        if floor_style == "concrete":
            cloud = ftree.nodes.new("ShaderNodeTexNoise")
            cloud.location = (-660, 280)
            cloud.inputs["Scale"].default_value = .62
            cloud.inputs["Detail"].default_value = 6.0
            cloud.inputs["Roughness"].default_value = .66
            ftree.links.new(rel_sc.outputs["Vector"], cloud.inputs["Vector"])

            trowel = ftree.nodes.new("ShaderNodeTexNoise")
            trowel.location = (-660, 100)
            trowel.inputs["Scale"].default_value = 2.8
            trowel.inputs["Detail"].default_value = 7.0
            trowel.inputs["Roughness"].default_value = .68
            ftree.links.new(rel_sc.outputs["Vector"], trowel.inputs["Vector"])

            mottle = ftree.nodes.new("ShaderNodeMath")
            mottle.operation = "MULTIPLY_ADD"
            mottle.inputs[1].default_value = .55
            mottle.location = (-460, 220)
            ftree.links.new(cloud.outputs["Fac"], mottle.inputs[0])
            trow_mul = ftree.nodes.new("ShaderNodeMath")
            trow_mul.operation = "MULTIPLY"
            trow_mul.inputs[1].default_value = .45
            trow_mul.location = (-460, 80)
            ftree.links.new(trowel.outputs["Fac"], trow_mul.inputs[0])
            ftree.links.new(trow_mul.outputs[0], mottle.inputs[2])

            grain = ftree.nodes.new("ShaderNodeTexNoise")
            grain.location = (-660, -80)
            grain.inputs["Scale"].default_value = 26.0
            grain.inputs["Detail"].default_value = 5.0
            ftree.links.new(rel_sc.outputs["Vector"], grain.inputs["Vector"])

            brick = ftree.nodes.new("ShaderNodeTexBrick")
            brick.offset = 0.0
            brick.location = (-660, -240)
            brick.inputs["Scale"].default_value = .58
            brick.inputs["Brick Width"].default_value = 1.0
            brick.inputs["Row Height"].default_value = 1.0
            brick.inputs["Mortar Size"].default_value = .0052
            brick.inputs["Mortar Smooth"].default_value = .45
            ftree.links.new(rel_sc.outputs["Vector"], brick.inputs["Vector"])

            seam_mul = ftree.nodes.new("ShaderNodeMath")
            seam_mul.operation = "MULTIPLY"
            seam_mul.location = (-440, -220)
            ftree.links.new(brick.outputs["Fac"], seam_mul.inputs[0])
            ftree.links.new(radial_mask(1.8, 4.4, (-660, -400)), seam_mul.inputs[1])

            c_lo = tuple(v * .72 for v in cfg["floor_base"]) + (1.0,)
            c_hi = tuple(min(1.0, v * 1.24) for v in cfg["floor_base"]) + (1.0,)
            c_seam = tuple(v * .62 for v in cfg["floor_base"]) + (1.0,)
            m_con = ftree.nodes.new("ShaderNodeMapRange")
            m_con.clamp = True
            m_con.location = (-300, 260)
            m_con.inputs[1].default_value = .30
            m_con.inputs[2].default_value = .70
            m_con.inputs[3].default_value = 0.0
            m_con.inputs[4].default_value = 1.0
            ftree.links.new(mottle.outputs[0], m_con.inputs[0])

            col_cloud = mix_rgba(ftree, (-140, 280), m_con.outputs[0], c_lo, c_hi)
            col_final = mix_rgba(ftree, (40, 240), seam_mul.outputs[0], col_cloud, c_seam)
            ftree.links.new(col_final, fbs.inputs["Base Color"])

            r_map = ftree.nodes.new("ShaderNodeMapRange")
            r_map.clamp = True
            r_map.location = (-240, 60)
            r_map.inputs[1].default_value = .28
            r_map.inputs[2].default_value = .72
            r_map.inputs[3].default_value = .26
            r_map.inputs[4].default_value = .68
            ftree.links.new(mottle.outputs[0], r_map.inputs[0])
            ftree.links.new(r_map.outputs[0], fbs.inputs["Roughness"])

            bump_mix = ftree.nodes.new("ShaderNodeMath")
            bump_mix.operation = "MULTIPLY_ADD"
            bump_mix.inputs[1].default_value = .65
            bump_mix.location = (-260, -100)
            ftree.links.new(trowel.outputs["Fac"], bump_mix.inputs[0])
            ftree.links.new(grain.outputs["Fac"], bump_mix.inputs[2])
            bump_sub = ftree.nodes.new("ShaderNodeMath")
            bump_sub.operation = "SUBTRACT"
            bump_sub.location = (-100, -120)
            ftree.links.new(bump_mix.outputs[0], bump_sub.inputs[0])
            ftree.links.new(seam_mul.outputs[0], bump_sub.inputs[1])
            fbump = ftree.nodes.new("ShaderNodeBump")
            fbump.location = (60, -100)
            fbump.inputs["Strength"].default_value = .095
            fbump.inputs["Distance"].default_value = scale * .0010
            ftree.links.new(bump_sub.outputs[0], fbump.inputs["Height"])
            ftree.links.new(fbump.outputs["Normal"], fbs.inputs["Normal"])

        elif floor_style == "slate":
            sl_map = ftree.nodes.new("ShaderNodeMapping")
            sl_map.location = (-740, 240)
            sl_map.inputs["Scale"].default_value = (1.0, 2.35, 1.0)
            ftree.links.new(rel_sc.outputs["Vector"], sl_map.inputs["Vector"])

            sl_n = ftree.nodes.new("ShaderNodeTexNoise")
            sl_n.location = (-540, 260)
            sl_n.inputs["Scale"].default_value = 3.2
            sl_n.inputs["Detail"].default_value = 8.0
            sl_n.inputs["Roughness"].default_value = .72
            ftree.links.new(sl_map.outputs["Vector"], sl_n.inputs["Vector"])

            sl_cleft = ftree.nodes.new("ShaderNodeTexNoise")
            sl_cleft.location = (-540, 80)
            sl_cleft.inputs["Scale"].default_value = 10.5
            sl_cleft.inputs["Detail"].default_value = 6.0
            sl_cleft.inputs["Roughness"].default_value = .68
            ftree.links.new(sl_map.outputs["Vector"], sl_cleft.inputs["Vector"])

            sl_v = ftree.nodes.new("ShaderNodeTexVoronoi")
            sl_v.location = (-540, -100)
            sl_v.inputs["Scale"].default_value = 26.0
            sl_v.inputs["Randomness"].default_value = .88
            ftree.links.new(rel_sc.outputs["Vector"], sl_v.inputs["Vector"])

            sl_con = ftree.nodes.new("ShaderNodeMapRange")
            sl_con.clamp = True
            sl_con.location = (-340, 240)
            sl_con.inputs[1].default_value = .32
            sl_con.inputs[2].default_value = .68
            sl_con.inputs[3].default_value = 0.0
            sl_con.inputs[4].default_value = 1.0
            ftree.links.new(sl_n.outputs["Fac"], sl_con.inputs[0])

            c_lo = tuple(v * .65 for v in cfg["floor_base"]) + (1.0,)
            c_hi = tuple(min(1.0, v * 1.42) for v in cfg["floor_base"]) + (1.0,)
            col_sl = mix_rgba(ftree, (-140, 240), sl_con.outputs[0], c_lo, c_hi)
            ftree.links.new(col_sl, fbs.inputs["Base Color"])

            r_map = ftree.nodes.new("ShaderNodeMapRange")
            r_map.clamp = True
            r_map.location = (-280, 40)
            r_map.inputs[1].default_value = .30
            r_map.inputs[2].default_value = .70
            r_map.inputs[3].default_value = .19
            r_map.inputs[4].default_value = .58
            ftree.links.new(sl_n.outputs["Fac"], r_map.inputs[0])
            ftree.links.new(r_map.outputs[0], fbs.inputs["Roughness"])

            mix_h = ftree.nodes.new("ShaderNodeMath")
            mix_h.operation = "MULTIPLY_ADD"
            mix_h.location = (-320, -120)
            mix_h.inputs[1].default_value = .45
            ftree.links.new(sl_cleft.outputs["Fac"], mix_h.inputs[0])
            ftree.links.new(sl_n.outputs["Fac"], mix_h.inputs[2])
            mix_h2 = ftree.nodes.new("ShaderNodeMath")
            mix_h2.operation = "MULTIPLY_ADD"
            mix_h2.location = (-160, -120)
            mix_h2.inputs[1].default_value = .25
            ftree.links.new(sl_v.outputs["Distance"], mix_h2.inputs[0])
            ftree.links.new(mix_h.outputs[0], mix_h2.inputs[2])

            fbump = ftree.nodes.new("ShaderNodeBump")
            fbump.location = (20, -120)
            fbump.inputs["Strength"].default_value = .145
            fbump.inputs["Distance"].default_value = scale * .0013
            ftree.links.new(mix_h2.outputs[0], fbump.inputs["Height"])
            ftree.links.new(fbump.outputs["Normal"], fbs.inputs["Normal"])

        elif floor_style == "grid":
            g_maj = ftree.nodes.new("ShaderNodeTexBrick")
            g_maj.offset = 0.0
            g_maj.location = (-660, 240)
            g_maj.inputs["Scale"].default_value = 1.6
            g_maj.inputs["Brick Width"].default_value = 1.0
            g_maj.inputs["Row Height"].default_value = 1.0
            g_maj.inputs["Mortar Size"].default_value = .0075
            g_maj.inputs["Mortar Smooth"].default_value = .20
            ftree.links.new(rel_sc.outputs["Vector"], g_maj.inputs["Vector"])

            g_min = ftree.nodes.new("ShaderNodeTexBrick")
            g_min.offset = 0.0
            g_min.location = (-660, -20)
            g_min.inputs["Scale"].default_value = 8.0
            g_min.inputs["Brick Width"].default_value = 1.0
            g_min.inputs["Row Height"].default_value = 1.0
            g_min.inputs["Mortar Size"].default_value = .011
            g_min.inputs["Mortar Smooth"].default_value = .24
            ftree.links.new(rel_sc.outputs["Vector"], g_min.inputs["Vector"])

            m_rad = radial_mask(1.25, 2.75, (-660, -260))
            w_maj = ftree.nodes.new("ShaderNodeMath")
            w_maj.operation = "MULTIPLY"
            w_maj.inputs[1].default_value = .48
            w_maj.location = (-440, 220)
            ftree.links.new(g_maj.outputs["Fac"], w_maj.inputs[0])

            w_min = ftree.nodes.new("ShaderNodeMath")
            w_min.operation = "MULTIPLY"
            w_min.inputs[1].default_value = .17
            w_min.location = (-440, 20)
            ftree.links.new(g_min.outputs["Fac"], w_min.inputs[0])

            w_sum = ftree.nodes.new("ShaderNodeMath")
            w_sum.operation = "MAXIMUM"
            w_sum.location = (-280, 140)
            ftree.links.new(w_maj.outputs[0], w_sum.inputs[0])
            ftree.links.new(w_min.outputs[0], w_sum.inputs[1])

            w_masked = ftree.nodes.new("ShaderNodeMath")
            w_masked.operation = "MULTIPLY"
            w_masked.location = (-140, 140)
            ftree.links.new(w_sum.outputs[0], w_masked.inputs[0])
            ftree.links.new(m_rad, w_masked.inputs[1])

            line_col = (.14, .20, .28, 1.0)
            col_grid = mix_rgba(ftree, (20, 200), w_masked.outputs[0], f_base_rgba, line_col)
            ftree.links.new(col_grid, fbs.inputs["Base Color"])

        elif floor_style == "epoxy_panel":
            ep_b = ftree.nodes.new("ShaderNodeTexBrick")
            ep_b.offset = 0.0
            ep_b.location = (-660, 220)
            ep_b.inputs["Scale"].default_value = .42
            ep_b.inputs["Brick Width"].default_value = 1.0
            ep_b.inputs["Row Height"].default_value = 1.0
            ep_b.inputs["Mortar Size"].default_value = .0028
            ep_b.inputs["Mortar Smooth"].default_value = .25
            ftree.links.new(rel_sc.outputs["Vector"], ep_b.inputs["Vector"])

            ep_n = ftree.nodes.new("ShaderNodeTexNoise")
            ep_n.location = (-660, -20)
            ep_n.inputs["Scale"].default_value = 16.0
            ep_n.inputs["Detail"].default_value = 3.0
            ftree.links.new(rel_sc.outputs["Vector"], ep_n.inputs["Vector"])

            seam_m = ftree.nodes.new("ShaderNodeMath")
            seam_m.operation = "MULTIPLY"
            seam_m.location = (-420, 180)
            ftree.links.new(ep_b.outputs["Fac"], seam_m.inputs[0])
            ftree.links.new(radial_mask(2.0, 5.2, (-660, -260)), seam_m.inputs[1])

            c_seam = tuple(v * .76 for v in cfg["floor_base"]) + (1.0,)
            col_ep = mix_rgba(ftree, (-200, 200), seam_m.outputs[0], f_base_rgba, c_seam)
            ftree.links.new(col_ep, fbs.inputs["Base Color"])

            r_map = ftree.nodes.new("ShaderNodeMapRange")
            r_map.clamp = True
            r_map.location = (-420, -20)
            r_map.inputs[1].default_value = .28
            r_map.inputs[2].default_value = .72
            r_map.inputs[3].default_value = max(.16, cfg["floor_rough"] - .03)
            r_map.inputs[4].default_value = min(.42, cfg["floor_rough"] + .045)
            ftree.links.new(ep_n.outputs["Fac"], r_map.inputs[0])
            ftree.links.new(r_map.outputs[0], fbs.inputs["Roughness"])

            fbump = ftree.nodes.new("ShaderNodeBump")
            fbump.location = (-160, -80)
            fbump.inputs["Strength"].default_value = .018
            fbump.inputs["Distance"].default_value = scale * .0003
            ftree.links.new(ep_n.outputs["Fac"], fbump.inputs["Height"])
            ftree.links.new(fbump.outputs["Normal"], fbs.inputs["Normal"])

        elif floor_style == "breadboard":
            fbs.inputs["Metallic"].default_value = .32
            bb_v = ftree.nodes.new("ShaderNodeTexVoronoi")
            bb_v.location = (-660, 220)
            bb_v.inputs["Scale"].default_value = 18.0
            bb_v.inputs["Randomness"].default_value = 0.0
            ftree.links.new(rel_sc.outputs["Vector"], bb_v.inputs["Vector"])

            hole = ftree.nodes.new("ShaderNodeMapRange")
            hole.interpolation_type = "SMOOTHSTEP"
            hole.clamp = True
            hole.location = (-440, 220)
            hole.inputs[1].default_value = .075
            hole.inputs[2].default_value = .125
            hole.inputs[3].default_value = 1.0
            hole.inputs[4].default_value = 0.0
            ftree.links.new(bb_v.outputs["Distance"], hole.inputs[0])

            hole_m = ftree.nodes.new("ShaderNodeMath")
            hole_m.operation = "MULTIPLY"
            hole_m.location = (-240, 220)
            ftree.links.new(hole.outputs[0], hole_m.inputs[0])
            ftree.links.new(radial_mask(1.05, 2.05, (-660, -240)), hole_m.inputs[1])

            col_bb = mix_rgba(ftree, (-40, 240), hole_m.outputs[0], f_base_rgba, (.004, .005, .007, 1.0))
            ftree.links.new(col_bb, fbs.inputs["Base Color"])

            bb_n = ftree.nodes.new("ShaderNodeTexNoise")
            bb_n.location = (-660, -20)
            bb_n.inputs["Scale"].default_value = 54.0
            bb_n.inputs["Detail"].default_value = 3.0
            ftree.links.new(rel_sc.outputs["Vector"], bb_n.inputs["Vector"])
            r_map = ftree.nodes.new("ShaderNodeMapRange")
            r_map.clamp = True
            r_map.location = (-420, -20)
            r_map.inputs[1].default_value = .25
            r_map.inputs[2].default_value = .75
            r_map.inputs[3].default_value = .36
            r_map.inputs[4].default_value = .46
            ftree.links.new(bb_n.outputs["Fac"], r_map.inputs[0])
            ftree.links.new(r_map.outputs[0], fbs.inputs["Roughness"])

            neg_h = ftree.nodes.new("ShaderNodeMath")
            neg_h.operation = "MULTIPLY"
            neg_h.inputs[1].default_value = -1.0
            neg_h.location = (-240, 20)
            ftree.links.new(hole_m.outputs[0], neg_h.inputs[0])
            fbump = ftree.nodes.new("ShaderNodeBump")
            fbump.location = (-40, 20)
            fbump.inputs["Strength"].default_value = .24
            fbump.inputs["Distance"].default_value = scale * .0010
            ftree.links.new(neg_h.outputs[0], fbump.inputs["Height"])
            ftree.links.new(fbump.outputs["Normal"], fbs.inputs["Normal"])

floor.data.materials.append(fmat)

# Architectural 3D stages (strictly behind or beneath equipment; skipped under --transparent).
stage_bg_dist = None
base_origin = Vector((mid.x, mid.y, floor_z))


def make_grad_glass(name, z_lo, z_hi, col_bot, col_top, emit_strength):
    m = make_mat(name, col_top, rough=.22)
    gt = m.node_tree
    gbs = gt.nodes.get("Principled BSDF")
    gp = gt.nodes.new("ShaderNodeNewGeometry")
    gsep = gt.nodes.new("ShaderNodeSeparateXYZ")
    gmr = gt.nodes.new("ShaderNodeMapRange")
    gmr.clamp = True
    gmr.inputs[1].default_value = z_lo
    gmr.inputs[2].default_value = z_hi
    gmr.inputs[3].default_value = 0.0
    gmr.inputs[4].default_value = 1.0
    gt.links.new(gp.outputs["Position"], gsep.inputs["Vector"])
    gt.links.new(gsep.outputs["Z"], gmr.inputs[0])
    gcol = mix_rgba(gt, (-180, 180), gmr.outputs[0], (*col_bot, 1.0), (*col_top, 1.0))
    gt.links.new(gcol, gbs.inputs["Base Color"])
    gt.links.new(gcol, gbs.inputs["Emission Color"])
    gbs.inputs["Emission Strength"].default_value = emit_strength
    return m


def yaw_basis(deg):
    rad = math.radians(deg)
    c_a, s_a = math.cos(rad), math.sin(rad)
    yr = (right * c_a + back * s_a).normalized()
    yb = (back * c_a - right * s_a).normalized()
    yrot = Matrix(((yr.x, yb.x, 0.0), (yr.y, yb.y, 0.0), (0.0, 0.0, 1.0))).to_euler()
    return yr, yb, yrot


if stage_kind == "gobo":
    curve_start = max(.75 * scale, rear_extent + .38 * scale)
    cove_r = .95 * scale
    half_w = 6.2 * scale
    profile = [(curve_start, 0.0)]
    for seg in range(1, 17):
        ang = seg * (math.pi * .5) / 16.0
        profile.append((curve_start + math.sin(ang) * cove_r, (1.0 - math.cos(ang)) * cove_r))
    profile.append((curve_start + cove_r, 4.8 * scale))
    verts = []
    for by, bz in profile:
        verts.append(base_origin + right * (-half_w) + back * by + Vector((0, 0, bz)))
        verts.append(base_origin + right * half_w + back * by + Vector((0, 0, bz)))
    faces = [(k * 2, k * 2 + 1, k * 2 + 3, k * 2 + 2) for k in range(len(profile) - 1)]
    cmesh = bpy.data.meshes.new("Gobo Cyclorama")
    cmesh.from_pydata(verts, [], faces)
    for poly in cmesh.polygons:
        poly.use_smooth = True
    cyc = add("Gobo Cyclorama", cmesh, Vector((0, 0, 0)))
    cmat = make_mat("gobo backdrop", (.37, .35, .325), rough=.70, emit_rgb=(.44, .42, .395), emit_strength=.025)
    cyc.data.materials.append(cmat)

    gobo_target = base_origin + back * (curve_start + cove_r * .95) + right * (.12 * scale) + Vector((0, 0, .62 * scale))
    sun_ob = softbox(
        "Gobo sun", -2.55, 1.10, 2.25, .14, .14, 32.0, (1.0, .945, .865), spread_deg=76.0, aim=gobo_target
    )
    sun_ray = gobo_target - sun_ob.location
    gobo_pos = sun_ob.location + sun_ray * .42
    gobo_rot = sun_ray.to_track_quat("-Z", "Y").to_euler()
    gobo_rot.rotate_axis("Z", math.radians(40.0))
    gmesh = bpy.data.meshes.new("Gobo Louver")
    gbm = bmesh.new()
    # Wide architectural blind wall so outer edges never intrude as a dark wedge on the cyclorama.
    for idx_s in range(-7, 8):
        res = bmesh.ops.create_cube(gbm, size=1.0)
        bmesh.ops.scale(gbm, vec=Vector((12.0 * scale, .17 * scale, .01 * scale)), verts=res["verts"])
        bmesh.ops.translate(gbm, vec=Vector((0.0, idx_s * .42 * scale, 0.0)), verts=res["verts"])
    for mx_bar in (-1.2, 0.35, 1.9):
        res_bar = bmesh.ops.create_cube(gbm, size=1.0)
        bmesh.ops.scale(gbm, vec=Vector((.07 * scale, 8.0 * scale, .01 * scale)), verts=res_bar["verts"])
        bmesh.ops.translate(gbm, vec=Vector((mx_bar * scale, 0.0, 0.0)), verts=res_bar["verts"])
    gbm.to_mesh(gmesh)
    gbm.free()
    gobo_ob = add("Gobo Louver", gmesh, gobo_pos)
    gobo_ob.rotation_euler = gobo_rot
    gobo_ob.visible_camera = gobo_ob.visible_diffuse = gobo_ob.visible_glossy = False
    gobo_ob.visible_transmission = gobo_ob.visible_volume_scatter = False
    gobo_ob.visible_shadow = True
    gobo_ob.data.materials.append(make_mat("gobo blocker", (.02, .02, .02), rough=.9))

elif stage_kind == "plinth":
    px_len = (hi.x - lo.x) + plinth_pad * 2.0
    py_len = (hi.y - lo.y) + plinth_pad * 2.0
    top_h = .048 * scale
    neck_h = plinth_h - top_h
    plinth_mat = make_mat("plinth stone", (.044, .050, .060), rough=.48, coat=.03)
    neck_mat = make_mat("plinth neck", (.012, .014, .018), rough=.78)
    glow_mat = make_mat("plinth glow", (.86, .92, 1.0), rough=.4, emit_rgb=(.82, .90, 1.0), emit_strength=1.85)
    ident_rot = Vector((0, 0, 0))
    add_box("Plinth Top", Vector((mid.x, mid.y, lo.z - top_h * .5 - .00003 * scale)), (px_len, py_len, top_h), ident_rot, plinth_mat, bevel=.007 * scale)
    add_box("Plinth Neck", Vector((mid.x, mid.y, floor_z + neck_h * .5)), (max(.05 * scale, px_len - .13 * scale), max(.05 * scale, py_len - .13 * scale), neck_h), ident_rot, neck_mat)
    add_box("Plinth Glow", Vector((mid.x, mid.y, floor_z + neck_h - .005 * scale)), (max(.06 * scale, px_len - .115 * scale), max(.06 * scale, py_len - .115 * scale), .005 * scale), ident_rot, glow_mat)

    wall_y = max(2.05 * scale, rear_extent + 1.45 * scale)
    stage_bg_dist = wall_y
    wall_mat = make_mat("plinth backwall", (.026, .031, .042), rough=.62)
    rib_mat = make_mat("plinth louver", (.052, .060, .075), metallic=.68, rough=.40)
    add_box("Backdrop Wall", base_origin + back * (wall_y + .10 * scale) + Vector((0, 0, 2.1 * scale)), (11.0 * scale, .12 * scale, 4.4 * scale), stage_rot, wall_mat)
    for idx_r in range(-10, 11):
        add_box(
            f"Backdrop Rib {idx_r + 11:02d}",
            base_origin + right * ((idx_r + .38) * .28 * scale) + back * wall_y + Vector((0, 0, 2.0 * scale)),
            (.055 * scale, .11 * scale, 4.2 * scale),
            stage_rot,
            rib_mat,
            bevel=.004 * scale,
        )
    halo_target = base_origin + back * wall_y + Vector((0, 0, .75 * scale))
    halo = bpy.data.lights.new("Backdrop halo", "AREA")
    halo.shape = "RECTANGLE"
    halo.size = 1.65 * scale
    halo.size_y = 1.15 * scale
    halo.energy = 21.0 * scale ** 2
    halo.color = (.76, .87, 1.0)
    if hasattr(halo, "spread"):
        halo.spread = math.radians(82.0)
    halo_ob = add("Backdrop halo", halo, base_origin + back * (wall_y - .58 * scale) + Vector((0, 0, .72 * scale)))
    halo_ob.rotation_euler = (halo_target - halo_ob.location).to_track_quat("-Z", "Y").to_euler()
    halo_ob.visible_camera = False

elif stage_kind == "cleanroom_env":
    cr_r, cr_b, cr_rot = yaw_basis(10.0)
    wall_y = max(2.35 * scale, rear_extent + 1.75 * scale)
    stage_bg_dist = wall_y
    wall_origin = base_origin + back * wall_y
    wall_mat = make_mat("cleanroom wall", (.60, .65, .70), rough=.44)
    wtree = wall_mat.node_tree
    wbs = wtree.nodes.get("Principled BSDF")
    wp = wtree.nodes.new("ShaderNodeNewGeometry")
    wsub = wtree.nodes.new("ShaderNodeVectorMath")
    wsub.operation = "SUBTRACT"
    wsub.inputs[1].default_value = base_origin
    wsc = wtree.nodes.new("ShaderNodeVectorMath")
    wsc.operation = "SCALE"
    wsc.inputs["Scale"].default_value = 1.0 / scale
    wb = wtree.nodes.new("ShaderNodeTexBrick")
    wb.offset = 0.0
    wb.inputs["Scale"].default_value = 1.6
    wb.inputs["Brick Width"].default_value = 1.0
    wb.inputs["Row Height"].default_value = 8.0
    wb.inputs["Mortar Size"].default_value = .008
    wb.inputs["Mortar Smooth"].default_value = .2
    wtree.links.new(wp.outputs["Position"], wsub.inputs[0])
    wtree.links.new(wsub.outputs["Vector"], wsc.inputs[0])
    wtree.links.new(wsc.outputs["Vector"], wb.inputs["Vector"])
    wtree.links.new(mix_rgba(wtree, (-180, 180), wb.outputs["Fac"], (.60, .65, .70, 1.0), (.40, .44, .49, 1.0)), wbs.inputs["Base Color"])

    trim_mat = make_mat("cleanroom trim", (.70, .74, .78), metallic=.80, rough=.30)
    base_mat = make_mat("cleanroom skirt", (.22, .25, .29), rough=.54)
    win_mat = make_grad_glass("cleanroom bay glass", floor_z + .62 * scale, floor_z + 1.48 * scale, (.34, .41, .49), (.68, .76, .84), .48)
    ceil_mat = make_mat("cleanroom ceiling", (.64, .68, .73), rough=.48)
    led_mat = make_mat("cleanroom led", (.96, .985, 1.0), rough=.18, emit_rgb=(.94, .98, 1.0), emit_strength=4.6)

    add_box("Cleanroom Wall", wall_origin + cr_b * (.06 * scale) + Vector((0, 0, 1.85 * scale)), (14.0 * scale, .10 * scale, 3.8 * scale), cr_rot, wall_mat)
    add_box("Cleanroom Skirting", wall_origin + cr_b * (-.005 * scale) + Vector((0, 0, .06 * scale)), (14.0 * scale, .03 * scale, .12 * scale), cr_rot, base_mat)
    add_box("Cleanroom Rail", wall_origin + cr_b * (-.015 * scale) + Vector((0, 0, .42 * scale)), (14.0 * scale, .04 * scale, .055 * scale), cr_rot, trim_mat)
    add_box("Cleanroom Window Band", wall_origin + cr_b * (-.005 * scale) + Vector((0, 0, 1.05 * scale)), (12.0 * scale, .025 * scale, .78 * scale), cr_rot, win_mat)
    for mx in (-4.0, -2.35, -.75, .95, 2.65, 4.35):
        add_box(f"Cleanroom Mullion {mx:+.2f}", wall_origin + cr_r * (mx * scale) + cr_b * (-.022 * scale) + Vector((0, 0, 1.05 * scale)), (.045 * scale, .045 * scale, .82 * scale), cr_rot, trim_mat)
    add_box("Cleanroom Sill Top", wall_origin + cr_b * (-.022 * scale) + Vector((0, 0, 1.45 * scale)), (12.2 * scale, .05 * scale, .04 * scale), cr_rot, trim_mat)
    add_box("Cleanroom Sill Bot", wall_origin + cr_b * (-.022 * scale) + Vector((0, 0, .65 * scale)), (12.2 * scale, .05 * scale, .04 * scale), cr_rot, trim_mat)

    ceil_z = max(hi.z + .56 * scale, floor_z + 1.65 * scale)
    add_box("Cleanroom Ceiling", base_origin + back * (wall_y * .45) + Vector((0, 0, ceil_z - floor_z + .05 * scale)), (14.0 * scale, wall_y * 1.65, .08 * scale), cr_rot, ceil_mat)
    for idx_b, by in enumerate((-.75, .05, .85, 1.55)):
        add_box(f"Cleanroom Troffer {idx_b + 1}", base_origin + cr_b * (by * scale) + Vector((0, 0, ceil_z - floor_z - .005 * scale)), (6.4 * scale, .18 * scale, .02 * scale), cr_rot, led_mat)

elif stage_kind == "factory_hall":
    fh_r, fh_b, fh_rot = yaw_basis(16.0)
    wall_y = max(2.85 * scale, rear_extent + 2.2 * scale)
    stage_bg_dist = wall_y
    wall_origin = base_origin + back * wall_y
    dado_mat = make_mat("factory dado", (.38, .41, .45), rough=.52)
    dtree = dado_mat.node_tree
    dbs = dtree.nodes.get("Principled BSDF")
    dp = dtree.nodes.new("ShaderNodeNewGeometry")
    dsub = dtree.nodes.new("ShaderNodeVectorMath")
    dsub.operation = "SUBTRACT"
    dsub.inputs[1].default_value = base_origin
    dsc = dtree.nodes.new("ShaderNodeVectorMath")
    dsc.operation = "SCALE"
    dsc.inputs["Scale"].default_value = 1.0 / scale
    db = dtree.nodes.new("ShaderNodeTexBrick")
    db.offset = 0.0
    db.inputs["Scale"].default_value = 1.2
    db.inputs["Brick Width"].default_value = 1.0
    db.inputs["Row Height"].default_value = 6.0
    db.inputs["Mortar Size"].default_value = .010
    db.inputs["Mortar Smooth"].default_value = .25
    dtree.links.new(dp.outputs["Position"], dsub.inputs[0])
    dtree.links.new(dsub.outputs["Vector"], dsc.inputs[0])
    dtree.links.new(dsc.outputs["Vector"], db.inputs["Vector"])
    dtree.links.new(mix_rgba(dtree, (-180, 180), db.outputs["Fac"], (.38, .41, .45, 1.0), (.24, .27, .31, 1.0)), dbs.inputs["Base Color"])

    col_mat = make_mat("factory column", (.30, .33, .37), metallic=.58, rough=.36)
    mull_mat = make_mat("factory mullion", (.16, .19, .23), metallic=.74, rough=.34)
    curtain_mat = make_grad_glass("factory curtain", floor_z + .55 * scale, floor_z + 3.2 * scale, (.44, .50, .57), (.76, .82, .88), .62)
    stripe_mat = make_mat("factory aisle stripe", (.20, .30, .42), rough=.44)

    add_box("Factory Dado", wall_origin + fh_b * (.06 * scale) + Vector((0, 0, .305 * scale)), (16.0 * scale, .12 * scale, .61 * scale), fh_rot, dado_mat)
    add_box("Factory Sill Cap", wall_origin + fh_b * (.04 * scale) + Vector((0, 0, .62 * scale)), (16.0 * scale, .14 * scale, .04 * scale), fh_rot, mull_mat)
    add_box("Factory Curtain Wall", wall_origin + fh_b * (.10 * scale) + Vector((0, 0, 2.43 * scale)), (16.0 * scale, .06 * scale, 3.6 * scale), fh_rot, curtain_mat)
    # Offset mullions & structural columns strictly clear of the machine's crown center and seated flush on the sill.
    for mx in (-4.6, -2.9, -1.25, .85, 2.55, 4.25):
        add_box(f"Factory Mullion {mx:+.2f}", wall_origin + fh_r * (mx * scale) + fh_b * (.04 * scale) + Vector((0, 0, 2.43 * scale)), (.055 * scale, .08 * scale, 3.6 * scale), fh_rot, mull_mat)
    for hz in (1.42, 2.32, 3.22):
        add_box(f"Factory Transom {hz:.2f}", wall_origin + fh_b * (.04 * scale) + Vector((0, 0, hz * scale)), (16.0 * scale, .08 * scale, .055 * scale), fh_rot, mull_mat)
    for idx_c, cx in enumerate((-2.05, 1.85)):
        add_box(f"Factory Column {idx_c + 1}", wall_origin + fh_r * (cx * scale) + fh_b * (-.26 * scale) + Vector((0, 0, 2.1 * scale)), (.24 * scale, .24 * scale, 4.2 * scale), fh_rot, col_mat, bevel=.008 * scale)
        add_box(f"Factory Column Base {idx_c + 1}", wall_origin + fh_r * (cx * scale) + fh_b * (-.26 * scale) + Vector((0, 0, .03 * scale)), (.32 * scale, .32 * scale, .06 * scale), fh_rot, mull_mat, bevel=.005 * scale)
    stripe_y = max(1.25 * scale, rear_extent + .68 * scale)
    add_box("Factory Aisle Line", base_origin + back * stripe_y + Vector((0, 0, .0006 * scale)), (15.0 * scale, .040 * scale, .001 * scale), fh_rot, stripe_mat)

# Scale-invariant gentle depth of field: keeps equipment razor-sharp while softly blurring distant architectural stages.
if cfg.get("dof_blur") and stage_bg_dist and not args.ortho and not use_transparent and not args.keep_camera:
    f_m = cam.data.lens / 1000.0
    d_focus = (cam.location - mid).length
    d_bg = d_focus + stage_bg_dist
    fstop = (f_m * f_m / max(cfg["dof_blur"] * max(d_focus - f_m, 1e-4), 1e-9)) * ((d_bg - d_focus) / d_bg)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = d_focus
    cam.data.dof.aperture_fstop = max(2.2, min(64.0, fstop))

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
