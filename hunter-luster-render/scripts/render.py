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
    fallback_badge_preset,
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
parser.add_argument("--cpu", action="store_true")
parser.add_argument("--samples", type=int)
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

LEGACY_STUDIO_RX = (
    "cyclorama", "backdrop", "negfill", "negative fill", "reflection flag",
    "shadow catcher", "studio floor", "studio sweep", "studio bg",
    "无缝背景", "背景布", "摄影棚", "反光旗板", "负补光", "吸光黑卡",
)


def is_legacy_studio_mesh(o):
    if o.library:
        return False
    if o.name.startswith(("HLR ", "HLR •")):
        return True
    if getattr(o, "is_shadow_catcher", False) or not getattr(o, "visible_camera", True):
        return True
    texts = [normal(o.name)] + [normal(s.material.name) for s in o.material_slots if s and s.material]
    return any(tok in t for t in texts for tok in LEGACY_STUDIO_RX)


for o in list(scene.objects):
    if o.type == "MESH" and is_legacy_studio_mesh(o):
        o.hide_render = True
        o.hide_set(True)

bpy.context.view_layer.update()
objs = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) and not o.name.startswith(("HLR ", "HLR •"))]
if not objs:
    raise ValueError("No mesh solids")

# Upgrade raw faceted CAD imports (OBJ/STL or unsmoothed solids without custom split normals)
# so cylinders, rollers, lens barrels, and corner fillets render silky-smooth while >32° chamfers stay razor-sharp.
smoothed_meshes = set()
for o in objs:
    me = o.data
    if me in smoothed_meshes or me.library or me.has_custom_normals:
        continue
    smoothed_meshes.add(me)
    sample_n = min(64, len(me.polygons))
    if ext in (".obj", ".stl") or not any(me.polygons[k].use_smooth for k in range(sample_n)):
        me.shade_smooth()
        if hasattr(me, "set_sharp_from_angle"):
            me.set_sharp_from_angle(angle=math.radians(32.0))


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
    "white": "ECEEF0",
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
    out_node = tree.nodes.get("Material Output")
    base_rgba = tint if isinstance(tint, tuple) else srgb(tint or color)
    mat.diffuse_color = bs.inputs["Base Color"].default_value = base_rgba
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal

    spec_tint = trait.get("spec_tint")
    if spec_tint and "Specular Tint" in bs.inputs:
        bs.inputs["Specular Tint"].default_value = (*spec_tint, 1.0)

    trans = trait.get("trans", 0.0)
    if trans > 0:
        bs.inputs["Transmission Weight"].default_value = trans
        bs.inputs["IOR"].default_value = trait.get("ior", 1.5)

    coat = trait.get("coat")
    if coat:
        bs.inputs["Coat Weight"].default_value = coat[0]
        bs.inputs["Coat Roughness"].default_value = coat[1]
        if trait.get("coat_ior") and "Coat IOR" in bs.inputs:
            bs.inputs["Coat IOR"].default_value = trait["coat_ior"]

    finish = trait.get("finish", "")
    aniso = trait.get("aniso", 0.0)
    if aniso and "Anisotropic" in bs.inputs:
        bs.inputs["Anisotropic"].default_value = aniso
        if "Tangent" in bs.inputs:
            tn = tree.nodes.new("ShaderNodeTangent")
            tn.location = (-520, -80)
            tn.direction_type = "RADIAL"
            tn.axis = "Z"
            tree.links.new(tn.outputs["Tangent"], bs.inputs["Tangent"])
        if finish == "brushed" and "Anisotropic Rotation" in bs.inputs:
            bs.inputs["Anisotropic Rotation"].default_value = .25

    emit = trait.get("emit", 0.0)
    if emit > 0 and (key != "B06" or tint):
        bs.inputs["Emission Color"].default_value = base_rgba
        bs.inputs["Emission Strength"].default_value = emit

    # Purity-first surface micro-finish: avoids sub-pixel Nyquist normal-bump glitter that darkens paint/aluminum
    # and pollutes OpenImageDenoise normal passes.
    if finish == "powder":
        if "Diffuse Roughness" in bs.inputs:
            bs.inputs["Diffuse Roughness"].default_value = .10
    elif finish in ("brushed", "turned"):
        coord = tree.nodes.new("ShaderNodeTexCoord")
        mp = tree.nodes.new("ShaderNodeMapping")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        rng = tree.nodes.new("ShaderNodeMapRange")
        coord.location = (-980, -280)
        mp.location = (-780, -280)
        noise.location = (-560, -280)
        rng.location = (-360, -280)
        mp.inputs["Scale"].default_value = (1.0, 1.0, 22.0) if finish == "turned" else (14.0, 14.0, 1.4)
        noise.inputs["Scale"].default_value = 95.0 / scale
        noise.inputs["Detail"].default_value = 3.0
        noise.inputs["Roughness"].default_value = .55
        rng.clamp = True
        rng.inputs[1].default_value = .25
        rng.inputs[2].default_value = .75
        rng.inputs[3].default_value = max(.06, rough - .028)
        rng.inputs[4].default_value = min(.45, rough + .032)
        tree.links.new(coord.outputs["Object"], mp.inputs["Vector"])
        tree.links.new(mp.outputs["Vector"], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], rng.inputs[0])
        tree.links.new(rng.outputs[0], bs.inputs["Roughness"])
    elif finish == "sandblast":
        coord = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        rng = tree.nodes.new("ShaderNodeMapRange")
        coord.location = (-860, -280)
        noise.location = (-640, -280)
        rng.location = (-420, -280)
        noise.inputs["Scale"].default_value = 320.0 / scale
        noise.inputs["Detail"].default_value = 2.5
        rng.clamp = True
        rng.inputs[1].default_value = .25
        rng.inputs[2].default_value = .75
        rng.inputs[3].default_value = max(.12, rough - .018)
        rng.inputs[4].default_value = min(.45, rough + .020)
        tree.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], rng.inputs[0])
        tree.links.new(rng.outputs[0], bs.inputs["Roughness"])

    bump_kind = trait.get("bump")
    if bump_kind == "granite":
        coord = tree.nodes.new("ShaderNodeTexCoord")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        bump = tree.nodes.new("ShaderNodeBump")
        rng = tree.nodes.new("ShaderNodeMapRange")
        coord.location = (-980, -300)
        noise.location = (-760, -300)
        bump.location = (-470, -240)
        rng.location = (-470, -450)
        noise.inputs["Scale"].default_value = 720.0 / scale
        noise.inputs["Detail"].default_value = 5.0
        noise.inputs["Roughness"].default_value = .62
        bump.inputs["Strength"].default_value = .022
        bump.inputs["Distance"].default_value = scale * .00002
        rng.clamp = True
        rng.inputs[1].default_value = .25
        rng.inputs[2].default_value = .75
        rng.inputs[3].default_value = max(.16, rough - .05)
        rng.inputs[4].default_value = min(.48, rough + .07)
        tree.links.new(coord.outputs["Object"], noise.inputs["Vector"])
        tree.links.new(noise.outputs["Fac"], rng.inputs[0])
        tree.links.new(rng.outputs[0], bs.inputs["Roughness"])
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], bs.inputs["Normal"])

    # Architectural transparent shadow pass for observation windows & optical glass:
    # lets studio Key & Work lights illuminate internal CNC aluminum cavities cleanly without caustic fireflies.
    shadow_pass = trait.get("shadow_pass", 0.0)
    if trans > 0 and shadow_pass > 0 and out_node is not None:
        lp = tree.nodes.new("ShaderNodeLightPath")
        tr_bsdf = tree.nodes.new("ShaderNodeBsdfTransparent")
        mix_sh = tree.nodes.new("ShaderNodeMixShader")
        lp.location = (120, 260)
        tr_bsdf.location = (120, 100)
        mix_sh.location = (340, 220)
        out_node.location = (540, 220)
        sh_rgb = tuple(min(1.0, shadow_pass * (.52 + .48 * c)) for c in base_rgba[:3]) + (1.0,)
        tr_bsdf.inputs["Color"].default_value = sh_rgb
        tree.links.new(lp.outputs["Is Shadow Ray"], mix_sh.inputs[0])
        tree.links.new(bs.outputs["BSDF"], mix_sh.inputs[1])
        tree.links.new(tr_bsdf.outputs["BSDF"], mix_sh.inputs[2])
        tree.links.new(mix_sh.outputs["Shader"], out_node.inputs["Surface"])

    cache[key, tint] = mat
    return mat


def _tree_has_image(tree, visited=None):
    if not tree:
        return False
    if visited is None:
        visited = set()
    if tree in visited:
        return False
    visited.add(tree)
    for n in tree.nodes:
        if n.type == "TEX_IMAGE" and getattr(n, "image", None) is not None:
            return True
        if n.type == "GROUP" and getattr(n, "node_tree", None) is not None:
            if _tree_has_image(n.node_tree, visited):
                return True
    return False


def has_image_texture(m):
    return bool(m and _tree_has_image(m.node_tree))


def has_custom_graph(m):
    if not m or not m.node_tree:
        return False
    return any(n.type not in ("OUTPUT_MATERIAL", "BSDF_PRINCIPLED") for n in m.node_tree.nodes)


def has_meaningful_badge_material(m):
    if not m:
        return False
    if m.name.startswith("HLR • ") or has_image_texture(m) or has_custom_graph(m):
        return True
    if not is_placeholder_name(m.name):
        return True
    node = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None
    c = tuple(node.inputs["Base Color"].default_value[:3]) if node else tuple(m.diffuse_color[:3])
    if max(c) - min(c) > .08 or not (.55 <= sum(c) / 3.0 <= .86):
        return True
    return False


def protected(m, restyle=False):
    if not m:
        return False
    if m.name.startswith("HLR • "):
        return True
    if has_image_texture(m):
        return True
    if restyle:
        return False
    if has_custom_graph(m):
        return True
    if is_placeholder_name(m.name):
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
        if has_meaningful_badge_material(original):
            key, reason, confidence = "KEEP", "保护原有标识", "保留"
        else:
            key = fallback_badge_preset(label + " " + mname)
            candidate = key
            reason, confidence = "无原材质标识自动补全丝印铭牌", "高"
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


def enable_gpu(scn):
    if args.cpu:
        scn.cycles.device = "CPU"
        return False, "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = dt
                prefs.get_devices()
                gpus = [d for d in prefs.devices if d.type != "CPU"]
                if gpus:
                    for d in prefs.devices:
                        d.use = (d.type != "CPU")
                    scn.cycles.device = "GPU"
                    return True, f"{dt}:{gpus[0].name}"
            except Exception:
                continue
    except Exception:
        pass
    scn.cycles.device = "CPU"
    return False, "CPU"


r = scene.render
r.engine = "CYCLES"
use_gpu, device_label = enable_gpu(scene)
if args.samples:
    target_samples = args.samples
elif args.preview:
    target_samples = 48 if use_gpu else 24
elif cfg["dark"] or stage_kind:
    target_samples = 384 if use_gpu else 240
else:
    target_samples = 320 if use_gpu else 192

scene.cycles.samples = target_samples
scene.cycles.use_denoising = True
if hasattr(scene.cycles, "denoiser"):
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
if hasattr(scene.cycles, "denoising_input_passes"):
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
if hasattr(scene.cycles, "denoising_prefilter"):
    scene.cycles.denoising_prefilter = "FAST" if args.preview else "ACCURATE"
if hasattr(scene.cycles, "denoising_quality"):
    scene.cycles.denoising_quality = "BALANCED" if args.preview else "HIGH"
scene.cycles.adaptive_threshold = .016 if args.preview else (.0040 if (cfg["dark"] or stage_kind) else .0045)
scene.cycles.max_bounces = 12
scene.cycles.diffuse_bounces = 5
scene.cycles.glossy_bounces = 8
scene.cycles.transmission_bounces = 10
if hasattr(scene.cycles, "transparent_max_bounces"):
    scene.cycles.transparent_max_bounces = 12
scene.cycles.sample_clamp_direct = 0.0
scene.cycles.sample_clamp_indirect = 5.0 if args.preview else 7.5
if hasattr(scene.cycles, "blur_glossy"):
    scene.cycles.blur_glossy = .35
if hasattr(scene.cycles, "filter_width"):
    scene.cycles.filter_width = 1.22

r.use_compositing = False
r.use_sequencer = False
r.use_border = False
r.film_transparent = use_transparent
r.resolution_percentage = 100
r.image_settings.file_format = "PNG"
r.image_settings.color_mode = "RGBA" if use_transparent else "RGB"
r.image_settings.color_depth = "8" if args.preview else "16"
r.dither_intensity = 0.0 if (use_transparent or not args.preview) else .35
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


# 3-Way Light-Path Separated World Environment:
# - Camera/Transmission rays see a seamless horizon-to-zenith studio backdrop gradient (zero top-dark ceiling drop).
# - Diffuse GI rays receive clean, low-saturation neutral fill (preventing blue/warm color casts on white paint).
# - Glossy rays receive a clean zenith-to-horizon studio specular sky fill so metal faces never reflect dead 0.0 void.
world = bpy.data.worlds.new("HLR Studio • " + args.scene)
if world.node_tree is None:
    world.use_nodes = True
wtree = world.node_tree
wtree.nodes.clear()
w_out = wtree.nodes.new("ShaderNodeOutputWorld")
w_out.location = (620, 120)
w_lp = wtree.nodes.new("ShaderNodeLightPath")
w_lp.location = (-460, 380)
w_tc = wtree.nodes.new("ShaderNodeTexCoord")
w_tc.location = (-920, -40)
w_sep = wtree.nodes.new("ShaderNodeSeparateXYZ")
w_sep.location = (-720, -40)
wtree.links.new(w_tc.outputs["Generated"], w_sep.inputs["Vector"])

w_cam_mr = wtree.nodes.new("ShaderNodeMapRange")
w_cam_mr.interpolation_type = "SMOOTHSTEP"
w_cam_mr.clamp = True
w_cam_mr.location = (-500, -20)
w_cam_mr.inputs[1].default_value = .49
w_cam_mr.inputs[2].default_value = .72
w_cam_mr.inputs[3].default_value = 0.0
w_cam_mr.inputs[4].default_value = 1.0
wtree.links.new(w_sep.outputs["Z"], w_cam_mr.inputs[0])

bg_hor = cfg.get("bg_horizon", tuple(v * cfg["world_strength"] for v in cfg["world_color"]))
bg_zen = cfg.get("bg_zenith", bg_hor)
w_cam_col = mix_rgba(wtree, (-260, -20), w_cam_mr.outputs[0], (*bg_hor, 1.0), (*bg_zen, 1.0))
bg_cam = wtree.nodes.new("ShaderNodeBackground")
bg_cam.location = (-40, -20)
bg_cam.inputs[1].default_value = 1.0
wtree.links.new(w_cam_col, bg_cam.inputs[0])

wc = cfg["world_color"]
wc_lum = .2126 * wc[0] + .7152 * wc[1] + .0722 * wc[2]
wc_clean = tuple(.62 * c + .38 * wc_lum for c in wc)
bg_diff = wtree.nodes.new("ShaderNodeBackground")
bg_diff.location = (-40, 160)
bg_diff.inputs[0].default_value = (*wc_clean, 1.0)
bg_diff.inputs[1].default_value = cfg["world_strength"] * 1.12

w_spec_mr = wtree.nodes.new("ShaderNodeMapRange")
w_spec_mr.interpolation_type = "SMOOTHSTEP"
w_spec_mr.clamp = True
w_spec_mr.location = (-500, -240)
w_spec_mr.inputs[1].default_value = .50
w_spec_mr.inputs[2].default_value = .88
w_spec_mr.inputs[3].default_value = 0.0
w_spec_mr.inputs[4].default_value = 1.0
wtree.links.new(w_sep.outputs["Z"], w_spec_mr.inputs[0])

spec_rig = cfg.get("spec_rig", 1.1)
if cfg["dark"]:
    sp_hor = tuple(max(.008, v * .80) for v in bg_hor)
    sp_zen = (.045 * spec_rig, .052 * spec_rig, .064 * spec_rig)
else:
    sp_hor = tuple(min(1.0, .50 * v + .12) for v in bg_hor)
    sp_zen = (.74 * spec_rig, .77 * spec_rig, .82 * spec_rig)
w_spec_col = mix_rgba(wtree, (-260, -240), w_spec_mr.outputs[0], (*sp_hor, 1.0), (*sp_zen, 1.0))
bg_spec = wtree.nodes.new("ShaderNodeBackground")
bg_spec.location = (-40, -240)
bg_spec.inputs[1].default_value = 1.0
wtree.links.new(w_spec_col, bg_spec.inputs[0])

# Glossy-only mask (exclude transmission rays looking straight through clear glass onto dark backgrounds).
w_gloss_only = wtree.nodes.new("ShaderNodeMath")
w_gloss_only.operation = "SUBTRACT"
w_gloss_only.use_clamp = True
w_gloss_only.location = (-200, 320)
wtree.links.new(w_lp.outputs["Is Glossy Ray"], w_gloss_only.inputs[0])
wtree.links.new(w_lp.outputs["Is Transmission Ray"], w_gloss_only.inputs[1])

w_cam_or_tr = wtree.nodes.new("ShaderNodeMath")
w_cam_or_tr.operation = "MAXIMUM"
w_cam_or_tr.use_clamp = True
w_cam_or_tr.location = (-200, 460)
wtree.links.new(w_lp.outputs["Is Camera Ray"], w_cam_or_tr.inputs[0])
wtree.links.new(w_lp.outputs["Is Transmission Ray"], w_cam_or_tr.inputs[1])

w_mix_spec = wtree.nodes.new("ShaderNodeMixShader")
w_mix_spec.location = (180, 100)
wtree.links.new(w_gloss_only.outputs[0], w_mix_spec.inputs[0])
wtree.links.new(bg_diff.outputs["Background"], w_mix_spec.inputs[1])
wtree.links.new(bg_spec.outputs["Background"], w_mix_spec.inputs[2])

w_mix_cam = wtree.nodes.new("ShaderNodeMixShader")
w_mix_cam.location = (400, 120)
wtree.links.new(w_cam_or_tr.outputs[0], w_mix_cam.inputs[0])
wtree.links.new(w_mix_spec.outputs["Shader"], w_mix_cam.inputs[1])
wtree.links.new(bg_cam.outputs["Background"], w_mix_cam.inputs[2])
wtree.links.new(w_mix_cam.outputs["Shader"], w_out.inputs["Surface"])
scene.world = world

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
    if cfg["dark"] and any(t in low_n for t in ("rim", "kicker", "spot", "strip")):
        sp = 70.0 if ("spot" in low_n or "strip" in low_n) else 78.0
    softbox(lname, lx, ly, lz, lw, lh, lpow, ltone, spread_deg=sp)


# Feathered, single-sided Glossy-Only Studio Specular Softbox Cards:
# wrap aluminum extrusions, turned stainless feet, CNC chamfers, and chrome rollers in crisp platinum-grade
# studio reflections without brightening dark obsidian floors or altering diffuse white-paint exposure.
def _above_floor_mask(st, sgeom):
    """Return 0.0 for glossy rays originating on the studio floor (z_origin ~ floor_z), 1.0 for equipment surfaces."""
    slp = st.nodes.new("ShaderNodeLightPath")
    slp.location = (-560, 420)
    sp_pos = st.nodes.new("ShaderNodeSeparateXYZ")
    sp_pos.location = (-560, 260)
    sp_inc = st.nodes.new("ShaderNodeSeparateXYZ")
    sp_inc.location = (-560, 120)
    st.links.new(sgeom.outputs["Position"], sp_pos.inputs["Vector"])
    st.links.new(sgeom.outputs["Incoming"], sp_inc.inputs["Vector"])
    z_orig = st.nodes.new("ShaderNodeMath")
    z_orig.operation = "MULTIPLY_ADD"
    z_orig.location = (-360, 340)
    st.links.new(slp.outputs["Ray Length"], z_orig.inputs[0])
    st.links.new(sp_inc.outputs["Z"], z_orig.inputs[1])
    st.links.new(sp_pos.outputs["Z"], z_orig.inputs[2])
    z_mr = st.nodes.new("ShaderNodeMapRange")
    z_mr.interpolation_type = "SMOOTHSTEP"
    z_mr.clamp = True
    z_mr.location = (-160, 360)
    z_mr.inputs[1].default_value = floor_z + .025 * scale
    z_mr.inputs[2].default_value = floor_z + .14 * scale
    z_mr.inputs[3].default_value = 0.0
    z_mr.inputs[4].default_value = 1.0
    st.links.new(z_orig.outputs[0], z_mr.inputs[0])
    return z_mr.outputs[0]


def make_feathered_spec_mat(name, strength, rgb_col=(.97, .985, 1.0)):
    sm = bpy.data.materials.new("HLR • " + name)
    if sm.node_tree is None:
        sm.use_nodes = True
    st = sm.node_tree
    st.nodes.clear()
    sout = st.nodes.new("ShaderNodeOutputMaterial")
    sout.location = (560, 120)
    stc = st.nodes.new("ShaderNodeTexCoord")
    stc.location = (-680, -60)
    sgrad = st.nodes.new("ShaderNodeTexGradient")
    sgrad.gradient_type = "QUADRATIC_SPHERE"
    sgrad.location = (-320, -60)
    smp = st.nodes.new("ShaderNodeMapping")
    smp.location = (-500, -60)
    smp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
    smp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
    st.links.new(stc.outputs["Generated"], smp.inputs["Vector"])
    st.links.new(smp.outputs["Vector"], sgrad.inputs["Vector"])

    sgeom = st.nodes.new("ShaderNodeNewGeometry")
    sgeom.location = (-760, 240)
    sfront = st.nodes.new("ShaderNodeMath")
    sfront.operation = "SUBTRACT"
    sfront.use_clamp = True
    sfront.inputs[0].default_value = 1.0
    sfront.location = (-160, 160)
    st.links.new(sgeom.outputs["Backfacing"], sfront.inputs[1])

    z_mask = _above_floor_mask(st, sgeom)
    sf1 = st.nodes.new("ShaderNodeMath")
    sf1.operation = "MULTIPLY"
    sf1.use_clamp = True
    sf1.location = (20, 140)
    st.links.new(sgrad.outputs["Fac"], sf1.inputs[0])
    st.links.new(sfront.outputs[0], sf1.inputs[1])

    sfac = st.nodes.new("ShaderNodeMath")
    sfac.operation = "MULTIPLY"
    sfac.use_clamp = True
    sfac.location = (160, 200)
    st.links.new(sf1.outputs[0], sfac.inputs[0])
    st.links.new(z_mask, sfac.inputs[1])

    sem = st.nodes.new("ShaderNodeEmission")
    sem.location = (140, 20)
    sem.inputs["Color"].default_value = (*rgb_col, 1.0)
    sem.inputs["Strength"].default_value = strength
    str_b = st.nodes.new("ShaderNodeBsdfTransparent")
    str_b.location = (140, -100)
    smix = st.nodes.new("ShaderNodeMixShader")
    smix.location = (360, 120)
    st.links.new(sfac.outputs[0], smix.inputs[0])
    st.links.new(str_b.outputs["BSDF"], smix.inputs[1])
    st.links.new(sem.outputs["Emission"], smix.inputs[2])
    st.links.new(smix.outputs["Shader"], sout.inputs["Surface"])
    return sm


def add_glossy_card(name, pos, w_s, h_s, aim_pt, mat, roll_z=0.0):
    cmesh = bpy.data.meshes.new(name)
    cbm = bmesh.new()
    bmesh.ops.create_grid(cbm, x_segments=1, y_segments=1, size=.5)
    bmesh.ops.scale(cbm, vec=Vector((w_s * scale, h_s * scale, 1.0)), verts=cbm.verts)
    cbm.to_mesh(cmesh)
    cbm.free()
    cob = add(name, cmesh, pos)
    cob.rotation_euler = (aim_pt - pos).to_track_quat("Z", "Y").to_euler()
    if roll_z:
        cob.rotation_euler.rotate_axis("Z", roll_z)
    cob.visible_camera = cob.visible_diffuse = cob.visible_shadow = False
    cob.visible_transmission = cob.visible_volume_scatter = False
    cob.data.materials.append(mat)
    return cob


spec_s = cfg.get("spec_rig", 1.1)
spec_strip_mat = make_feathered_spec_mat("studio spec strip", 1.55 * spec_s)
add_glossy_card("Spec Strip L", mid + scale * (-1.46 * right + .64 * front + Vector((0, 0, .48))), .38, 1.62, mid, spec_strip_mat)
add_glossy_card("Spec Strip R", mid + scale * (1.48 * right + .36 * front + Vector((0, 0, .48))), .34, 1.58, mid, spec_strip_mat)

# Glossy-only negative-fill absorbing flags preserve dark-and-silver metallic contrast in bright studios.
if cfg["neg_fill"]:
    neg_mat = bpy.data.materials.new("HLR • negative fill")
    if neg_mat.node_tree is None:
        neg_mat.use_nodes = True
    neg_bs = neg_mat.node_tree.nodes.get("Principled BSDF")
    neg_bs.inputs["Base Color"].default_value = (.018, .021, .028, 1.0)
    neg_bs.inputs["Roughness"].default_value = .92
    neg_x = cfg.get("neg_fill_x", 1.54)
    for side, sx in (("L", -neg_x), ("R", neg_x)):
        add_glossy_card(
            "Negative fill " + side,
            mid + scale * (sx * right + .02 * front + Vector((0, 0, .14))),
            1.40,
            1.52,
            mid,
            neg_mat,
        )

# Glossy-only crisp 45-degree softbox reflection flags for HMI screens AND primary dark-cabinet windows.
# Invisible to floor glossy rays via exact ray-origin Z masking so floors never suffer off-axis glare patches.
def make_screen_flag_mat(name, strength, rgb_col=(.95, .975, 1.0)):
    fm = bpy.data.materials.new("HLR • " + name)
    if fm.node_tree is None:
        fm.use_nodes = True
    ft = fm.node_tree
    ft.nodes.clear()
    fout = ft.nodes.new("ShaderNodeOutputMaterial")
    fout.location = (560, 120)
    ftc = ft.nodes.new("ShaderNodeTexCoord")
    ftc.location = (-560, -80)
    fsep = ft.nodes.new("ShaderNodeSeparateXYZ")
    fsep.location = (-360, -80)
    fmr = ft.nodes.new("ShaderNodeMapRange")
    fmr.interpolation_type = "SMOOTHSTEP"
    fmr.clamp = True
    fmr.location = (-140, -80)
    fmr.inputs[1].default_value = 0.0
    fmr.inputs[2].default_value = .92
    fmr.inputs[3].default_value = 1.0
    fmr.inputs[4].default_value = .22
    ft.links.new(ftc.outputs["Generated"], fsep.inputs["Vector"])
    ft.links.new(fsep.outputs["X"], fmr.inputs[0])

    fgeom = ft.nodes.new("ShaderNodeNewGeometry")
    fgeom.location = (-760, 240)
    z_mask = _above_floor_mask(ft, fgeom)

    fem = ft.nodes.new("ShaderNodeEmission")
    fem.location = (140, 20)
    fem.inputs["Color"].default_value = (*rgb_col, 1.0)
    fmul = ft.nodes.new("ShaderNodeMath")
    fmul.operation = "MULTIPLY"
    fmul.inputs[1].default_value = strength
    fmul.location = (60, -60)
    ft.links.new(fmr.outputs[0], fmul.inputs[0])
    ft.links.new(fmul.outputs[0], fem.inputs["Strength"])

    ftr = ft.nodes.new("ShaderNodeBsdfTransparent")
    ftr.location = (140, -120)
    fmix = ft.nodes.new("ShaderNodeMixShader")
    fmix.location = (360, 120)
    ft.links.new(z_mask, fmix.inputs[0])
    ft.links.new(ftr.outputs["BSDF"], fmix.inputs[1])
    ft.links.new(fem.outputs["Emission"], fmix.inputs[2])
    ft.links.new(fmix.outputs["Shader"], fout.inputs["Surface"])
    return fm


refl_candidates = []
for sc_item in sorted(screens, key=lambda item: item[0], reverse=True):
    if len(refl_candidates) >= 3:
        break
    if all((sc_item[1] - prev[1][1]).length > .18 * scale for prev in refl_candidates):
        refl_candidates.append((f"Screen{len(refl_candidates) + 1}", sc_item))
if windows and (cfg["dark"] or args.coat == "dark_mid" or not screens):
    best_win = max(windows, key=lambda item: item[0])
    if all((best_win[1] - prev[1][1]).length > .28 * scale for prev in refl_candidates):
        refl_candidates.append(("Window", best_win))

for idx_rf, (rf_tag, (_, pos, sz)) in enumerate(refl_candidates):
    axis = min(range(3), key=lambda j: sz[j])
    eye = (cam.location - pos).normalized()
    ray = -eye
    ray[axis] = eye[axis]
    if abs(eye[axis]) > .22:
        world_span = max(max(sz) * scale * 2.85, .52 * scale)
        rotation = (-ray).to_track_quat("Z", "Y")
        flag_pos = pos + ray * scale * 1.35 + rotation @ Vector((world_span * .42, 0, 0))
        cardmat = make_screen_flag_mat(
            f"glossy reflection {idx_rf + 1}",
            cfg["flag_strength"] + (.65 if args.coat == "dark_mid" and not cfg["dark"] else 0.0),
        )
        card = add_glossy_card(f"Reflection flag {rf_tag}", flag_pos, world_span / scale, world_span / scale, pos, cardmat)
        card.rotation_euler = rotation.to_euler()
        card.rotation_euler.rotate_axis("Z", .40)

if use_transparent:
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=.5, fill_type="NGON", location=(mid.x, mid.y, floor_z))
    floor = bpy.context.object
    sc_sx = (hi.x - lo.x) + .34 * scale
    sc_sy = (hi.y - lo.y) + .34 * scale
    floor.scale = (sc_sx, sc_sy, 1.0)
else:
    bpy.ops.mesh.primitive_plane_add(size=scale * 110, location=(mid.x, mid.y, floor_z))
    floor = bpy.context.object
floor.name = "HLR Sweep"
fmat = bpy.data.materials.new("HLR • floor " + args.scene)
if fmat.node_tree is None:
    fmat.use_nodes = True
ftree = fmat.node_tree
fbs = ftree.nodes.get("Principled BSDF")
f_out = ftree.nodes.get("Material Output")
f_base_rgba = (*cfg["floor_base"], 1.0)
fbs.inputs["Base Color"].default_value = f_base_rgba
fbs.inputs["Roughness"].default_value = .88 if use_transparent else cfg["floor_rough"]
if cfg["floor_coat"] > 0 and not use_transparent:
    fbs.inputs["Coat Weight"].default_value = cfg["floor_coat"]
    fbs.inputs["Coat Roughness"].default_value = max(.16, cfg["floor_rough"] * .85)

if use_transparent:
    floor.is_shadow_catcher = True
    if "Alpha" in fbs.inputs:
        sc_tc = ftree.nodes.new("ShaderNodeTexCoord")
        sc_mp = ftree.nodes.new("ShaderNodeMapping")
        sc_mp.inputs["Location"].default_value = (-1.0, -1.0, 0.0)
        sc_mp.inputs["Scale"].default_value = (2.0, 2.0, 1.0)
        sc_len = ftree.nodes.new("ShaderNodeVectorMath")
        sc_len.operation = "LENGTH"
        sc_mr = ftree.nodes.new("ShaderNodeMapRange")
        sc_mr.interpolation_type = "SMOOTHSTEP"
        sc_mr.clamp = True
        sc_mr.inputs[1].default_value = .68
        sc_mr.inputs[2].default_value = .98
        sc_mr.inputs[3].default_value = 1.0
        sc_mr.inputs[4].default_value = 0.0
        ftree.links.new(sc_tc.outputs["Generated"], sc_mp.inputs["Vector"])
        ftree.links.new(sc_mp.outputs["Vector"], sc_len.inputs[0])
        ftree.links.new(sc_len.outputs["Value"], sc_mr.inputs[0])
        ftree.links.new(sc_mr.outputs[0], fbs.inputs["Alpha"])
else:
    f_lp = ftree.nodes.new("ShaderNodeLightPath")
    f_lp.location = (-1250, -560)
    f_no_diff = ftree.nodes.new("ShaderNodeMath")
    f_no_diff.operation = "SUBTRACT"
    f_no_diff.use_clamp = True
    f_no_diff.inputs[0].default_value = 1.0
    f_no_diff.location = (-980, -560)
    ftree.links.new(f_lp.outputs["Is Diffuse Ray"], f_no_diff.inputs[1])

    # Neutralize indirect GI bounce color from saturated blue/teal/warm floors so white machine doors stay pure neutral.
    fb_lum = .2126 * f_base_rgba[0] + .7152 * f_base_rgba[1] + .0722 * f_base_rgba[2]
    f_neutral_rgba = (
        .35 * f_base_rgba[0] + .65 * fb_lum,
        .35 * f_base_rgba[1] + .65 * fb_lum,
        .35 * f_base_rgba[2] + .65 * fb_lum,
        1.0,
    )

    fbs.inputs["Emission Color"].default_value = (*cfg["floor_emit_color"], 1.0)
    point = ftree.nodes.new("ShaderNodeNewGeometry")
    dist = ftree.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = floor.location
    fade = ftree.nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.clamp = True
    r0, r1, e0, e1 = cfg["floor_fade"]
    for idx_in, val in enumerate((r0 * scale, r1 * scale, e0, e1), 1):
        fade.inputs[idx_in].default_value = val
    emit_clean = ftree.nodes.new("ShaderNodeMath")
    emit_clean.operation = "MULTIPLY"
    emit_clean.location = (-540, -340)
    point.location = (-1250, -300)
    dist.location = (-1040, -260)
    fade.location = (-780, -260)
    ftree.links.new(point.outputs["Position"], dist.inputs[0])
    ftree.links.new(dist.outputs["Value"], fade.inputs[0])
    ftree.links.new(fade.outputs[0], emit_clean.inputs[0])
    ftree.links.new(f_no_diff.outputs[0], emit_clean.inputs[1])
    ftree.links.new(emit_clean.outputs[0], fbs.inputs["Emission Strength"])

    floor_color_out = f_base_rgba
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

            c_lo = tuple(v * .75 for v in cfg["floor_base"]) + (1.0,)
            c_hi = tuple(min(1.0, v * 1.22) for v in cfg["floor_base"]) + (1.0,)
            c_seam = tuple(v * .65 for v in cfg["floor_base"]) + (1.0,)
            m_con = ftree.nodes.new("ShaderNodeMapRange")
            m_con.clamp = True
            m_con.location = (-300, 260)
            m_con.inputs[1].default_value = .30
            m_con.inputs[2].default_value = .70
            m_con.inputs[3].default_value = 0.0
            m_con.inputs[4].default_value = 1.0
            ftree.links.new(mottle.outputs[0], m_con.inputs[0])

            col_cloud = mix_rgba(ftree, (-140, 280), m_con.outputs[0], c_lo, c_hi)
            floor_color_out = mix_rgba(ftree, (40, 240), seam_mul.outputs[0], col_cloud, c_seam)

            r_map = ftree.nodes.new("ShaderNodeMapRange")
            r_map.clamp = True
            r_map.location = (-240, 60)
            r_map.inputs[1].default_value = .28
            r_map.inputs[2].default_value = .72
            r_map.inputs[3].default_value = .26
            r_map.inputs[4].default_value = .64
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
            fbump.inputs["Strength"].default_value = .075
            fbump.inputs["Distance"].default_value = scale * .0009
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

            c_lo = tuple(v * .68 for v in cfg["floor_base"]) + (1.0,)
            c_hi = tuple(min(1.0, v * 1.40) for v in cfg["floor_base"]) + (1.0,)
            floor_color_out = mix_rgba(ftree, (-140, 240), sl_con.outputs[0], c_lo, c_hi)

            r_map = ftree.nodes.new("ShaderNodeMapRange")
            r_map.clamp = True
            r_map.location = (-280, 40)
            r_map.inputs[1].default_value = .30
            r_map.inputs[2].default_value = .70
            r_map.inputs[3].default_value = .19
            r_map.inputs[4].default_value = .55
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
            fbump.inputs["Strength"].default_value = .115
            fbump.inputs["Distance"].default_value = scale * .0011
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
            w_maj.inputs[1].default_value = .44
            w_maj.location = (-440, 220)
            ftree.links.new(g_maj.outputs["Fac"], w_maj.inputs[0])

            w_min = ftree.nodes.new("ShaderNodeMath")
            w_min.operation = "MULTIPLY"
            w_min.inputs[1].default_value = .15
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

            line_col = (.16, .22, .30, 1.0)
            floor_color_out = mix_rgba(ftree, (20, 200), w_masked.outputs[0], f_base_rgba, line_col)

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

            c_seam = tuple(v * .78 for v in cfg["floor_base"]) + (1.0,)
            floor_color_out = mix_rgba(ftree, (-200, 200), seam_m.outputs[0], f_base_rgba, c_seam)

            r_map = ftree.nodes.new("ShaderNodeMapRange")
            r_map.clamp = True
            r_map.location = (-420, -20)
            r_map.inputs[1].default_value = .28
            r_map.inputs[2].default_value = .72
            r_map.inputs[3].default_value = max(.16, cfg["floor_rough"] - .03)
            r_map.inputs[4].default_value = min(.42, cfg["floor_rough"] + .04)
            ftree.links.new(ep_n.outputs["Fac"], r_map.inputs[0])
            ftree.links.new(r_map.outputs[0], fbs.inputs["Roughness"])

            fbump = ftree.nodes.new("ShaderNodeBump")
            fbump.location = (-160, -80)
            fbump.inputs["Strength"].default_value = .015
            fbump.inputs["Distance"].default_value = scale * .0003
            ftree.links.new(ep_n.outputs["Fac"], fbump.inputs["Height"])
            ftree.links.new(fbump.outputs["Normal"], fbs.inputs["Normal"])

        elif floor_style == "breadboard":
            fbs.inputs["Metallic"].default_value = .36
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

            floor_color_out = mix_rgba(ftree, (-40, 240), hole_m.outputs[0], f_base_rgba, (.004, .005, .007, 1.0))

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
            r_map.inputs[3].default_value = .34
            r_map.inputs[4].default_value = .44
            ftree.links.new(bb_n.outputs["Fac"], r_map.inputs[0])
            ftree.links.new(r_map.outputs[0], fbs.inputs["Roughness"])

            neg_h = ftree.nodes.new("ShaderNodeMath")
            neg_h.operation = "MULTIPLY"
            neg_h.inputs[1].default_value = -1.0
            neg_h.location = (-240, 20)
            ftree.links.new(hole_m.outputs[0], neg_h.inputs[0])
            fbump = ftree.nodes.new("ShaderNodeBump")
            fbump.location = (-40, 20)
            fbump.inputs["Strength"].default_value = .22
            fbump.inputs["Distance"].default_value = scale * .0010
            ftree.links.new(neg_h.outputs[0], fbump.inputs["Height"])
            ftree.links.new(fbump.outputs["Normal"], fbs.inputs["Normal"])

    # Feed full floor color to camera/glossy rays, and desaturated neutral bounce to diffuse GI rays.
    clean_base = mix_rgba(ftree, (160, 260), f_lp.outputs["Is Diffuse Ray"], floor_color_out, f_neutral_rgba)
    ftree.links.new(clean_base, fbs.inputs["Base Color"])

    # Seamless infinity-cyclorama horizon blend when no 3D architectural rear wall is present:
    # dissolves far floor camera rays into the World studio gradient so low-angle shots never show a horizon seam.
    if stage_kind is None and f_out is not None:
        far_mr = ftree.nodes.new("ShaderNodeMapRange")
        far_mr.interpolation_type = "SMOOTHSTEP"
        far_mr.clamp = True
        far_mr.location = (-540, -520)
        far_mr.inputs[1].default_value = 2.8 * scale
        far_mr.inputs[2].default_value = 6.2 * scale
        far_mr.inputs[3].default_value = 0.0
        far_mr.inputs[4].default_value = 1.0
        ftree.links.new(dist.outputs["Value"], far_mr.inputs[0])

        cam_fade = ftree.nodes.new("ShaderNodeMath")
        cam_fade.operation = "MULTIPLY"
        cam_fade.use_clamp = True
        cam_fade.location = (-280, -520)
        ftree.links.new(far_mr.outputs[0], cam_fade.inputs[0])
        ftree.links.new(f_lp.outputs["Is Camera Ray"], cam_fade.inputs[1])

        f_trans = ftree.nodes.new("ShaderNodeBsdfTransparent")
        f_trans.location = (180, -140)
        f_mix = ftree.nodes.new("ShaderNodeMixShader")
        f_mix.location = (380, 40)
        f_out.location = (580, 40)
        ftree.links.new(cam_fade.outputs[0], f_mix.inputs[0])
        ftree.links.new(fbs.outputs["BSDF"], f_mix.inputs[1])
        ftree.links.new(f_trans.outputs["BSDF"], f_mix.inputs[2])
        ftree.links.new(f_mix.outputs["Shader"], f_out.inputs["Surface"])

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
    cmat = make_mat("gobo backdrop", (.36, .34, .315), rough=.70, emit_rgb=(.40, .38, .355), emit_strength=.025)
    cyc.data.materials.append(cmat)

    gobo_target = base_origin + back * (curve_start + cove_r * .95) + right * (.12 * scale) + Vector((0, 0, .62 * scale))
    sun_ob = softbox(
        "Gobo sun", -2.55, 1.10, 2.25, .14, .14, 33.0, (1.0, .948, .872), spread_deg=76.0, aim=gobo_target
    )
    sun_ray = gobo_target - sun_ob.location
    gobo_pos = sun_ob.location + sun_ray * .42
    gobo_rot = sun_ray.to_track_quat("-Z", "Y").to_euler()
    gobo_rot.rotate_axis("Z", math.radians(40.0))
    gmesh = bpy.data.meshes.new("Gobo Louver")
    gbm = bmesh.new()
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
    plinth_mat = make_mat("plinth stone", (.050, .057, .068), rough=.46, coat=.04)
    neck_mat = make_mat("plinth neck", (.014, .016, .022), rough=.78)
    glow_mat = make_mat("plinth glow", (.88, .93, 1.0), rough=.4, emit_rgb=(.84, .91, 1.0), emit_strength=2.05)
    ident_rot = Vector((0, 0, 0))
    add_box("Plinth Top", Vector((mid.x, mid.y, lo.z - top_h * .5 - .00003 * scale)), (px_len, py_len, top_h), ident_rot, plinth_mat, bevel=.007 * scale)
    add_box("Plinth Neck", Vector((mid.x, mid.y, floor_z + neck_h * .5)), (max(.05 * scale, px_len - .13 * scale), max(.05 * scale, py_len - .13 * scale), neck_h), ident_rot, neck_mat)
    add_box("Plinth Glow", Vector((mid.x, mid.y, floor_z + neck_h - .005 * scale)), (max(.06 * scale, px_len - .115 * scale), max(.06 * scale, py_len - .115 * scale), .005 * scale), ident_rot, glow_mat)

    wall_y = max(2.05 * scale, rear_extent + 1.45 * scale)
    stage_bg_dist = wall_y
    wall_mat = make_mat("plinth backwall", (.030, .036, .048), rough=.60)
    rib_mat = make_mat("plinth louver", (.062, .072, .090), metallic=.74, rough=.34)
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
    halo.energy = 25.0 * scale ** 2
    halo.color = (.78, .88, 1.0)
    if hasattr(halo, "spread"):
        halo.spread = math.radians(80.0)
    halo_ob = add("Backdrop halo", halo, base_origin + back * (wall_y - .58 * scale) + Vector((0, 0, .72 * scale)))
    halo_ob.rotation_euler = (halo_target - halo_ob.location).to_track_quat("-Z", "Y").to_euler()
    halo_ob.visible_camera = False

elif stage_kind == "cleanroom_env":
    cr_r, cr_b, cr_rot = yaw_basis(10.0)
    wall_y = max(2.35 * scale, rear_extent + 1.75 * scale)
    stage_bg_dist = wall_y
    wall_origin = base_origin + back * wall_y
    wall_mat = make_mat("cleanroom wall", (.65, .70, .75), rough=.42)
    wtree_c = wall_mat.node_tree
    wbs = wtree_c.nodes.get("Principled BSDF")
    wp = wtree_c.nodes.new("ShaderNodeNewGeometry")
    wsub = wtree_c.nodes.new("ShaderNodeVectorMath")
    wsub.operation = "SUBTRACT"
    wsub.inputs[1].default_value = base_origin
    wsc = wtree_c.nodes.new("ShaderNodeVectorMath")
    wsc.operation = "SCALE"
    wsc.inputs["Scale"].default_value = 1.0 / scale
    wb = wtree_c.nodes.new("ShaderNodeTexBrick")
    wb.offset = 0.0
    wb.inputs["Scale"].default_value = 1.6
    wb.inputs["Brick Width"].default_value = 1.0
    wb.inputs["Row Height"].default_value = 8.0
    wb.inputs["Mortar Size"].default_value = .008
    wb.inputs["Mortar Smooth"].default_value = .2
    wtree_c.links.new(wp.outputs["Position"], wsub.inputs[0])
    wtree_c.links.new(wsub.outputs["Vector"], wsc.inputs[0])
    wtree_c.links.new(wsc.outputs["Vector"], wb.inputs["Vector"])
    wtree_c.links.new(mix_rgba(wtree_c, (-180, 180), wb.outputs["Fac"], (.65, .70, .75, 1.0), (.45, .49, .54, 1.0)), wbs.inputs["Base Color"])

    trim_mat = make_mat("cleanroom trim", (.78, .81, .85), metallic=.86, rough=.24)
    base_mat = make_mat("cleanroom skirt", (.25, .28, .32), rough=.52)
    win_mat = make_grad_glass("cleanroom bay glass", floor_z + .62 * scale, floor_z + 1.48 * scale, (.36, .43, .51), (.68, .76, .84), .42)
    ceil_mat = make_mat("cleanroom ceiling", (.68, .72, .77), rough=.46)
    led_mat = make_mat("cleanroom led", (.96, .985, 1.0), rough=.18, emit_rgb=(.95, .985, 1.0), emit_strength=4.8)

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
    dado_mat = make_mat("factory dado", (.42, .45, .49), rough=.50)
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
    dtree.links.new(mix_rgba(dtree, (-180, 180), db.outputs["Fac"], (.42, .45, .49, 1.0), (.28, .31, .35, 1.0)), dbs.inputs["Base Color"])

    col_mat = make_mat("factory column", (.36, .39, .44), metallic=.68, rough=.30)
    mull_mat = make_mat("factory mullion", (.20, .23, .28), metallic=.80, rough=.28)
    curtain_mat = make_grad_glass("factory curtain", floor_z + .55 * scale, floor_z + 3.2 * scale, (.46, .52, .59), (.76, .82, .88), .54)
    stripe_mat = make_mat("factory aisle stripe", (.22, .33, .46), rough=.42)

    add_box("Factory Dado", wall_origin + fh_b * (.06 * scale) + Vector((0, 0, .305 * scale)), (16.0 * scale, .12 * scale, .61 * scale), fh_rot, dado_mat)
    add_box("Factory Sill Cap", wall_origin + fh_b * (.04 * scale) + Vector((0, 0, .62 * scale)), (16.0 * scale, .14 * scale, .04 * scale), fh_rot, mull_mat)
    add_box("Factory Curtain Wall", wall_origin + fh_b * (.10 * scale) + Vector((0, 0, 2.43 * scale)), (16.0 * scale, .06 * scale, 3.6 * scale), fh_rot, curtain_mat)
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

report = dict(
    source=src.name,
    scene=args.scene,
    scene_category=STUDIOS[args.scene]["category"],
    scene_label=STUDIOS[args.scene]["label"],
    machine=detected_machine,
    coat=args.coat,
    device=device_label,
    samples=target_samples,
    exposure=round(scene.view_settings.exposure, 4),
    objects=len(objs),
    slots=len(rows),
    bounds=[list(lo), list(hi)],
    zone_counts=dict(sorted((z, sum(1 for r in rows if r["zone"] == z)) for z in set(r["zone"] for r in rows))),
    review=review_ids,
    parts=rows,
)
(out / "parts.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

bpy.context.preferences.filepaths.file_preview_type = "NONE"
bpy.ops.wm.save_as_mainfile(filepath=str(out / "studio.blend"), copy=True, relative_remap=True)
bpy.ops.render.render(write_still=True)


def compute_render_qa(img_path):
    im = bpy.data.images.load(str(img_path), check_existing=False)
    try:
        w_px, h_px = im.size
        ch = im.channels
        lin = np.array(im.pixels[:], dtype=np.float32).reshape((h_px, w_px, ch))
    finally:
        bpy.data.images.remove(im)
    rgb_lin = np.maximum(lin[..., :3], 0.0)
    rgb_srgb = np.where(rgb_lin <= .0031308, 12.92 * rgb_lin, 1.055 * np.power(rgb_lin, 1.0 / 2.4) - .055) * 255.0
    rgb_srgb = np.clip(rgb_srgb, 0.0, 255.0)
    lum = .2126 * rgb_srgb[..., 0] + .7152 * rgb_srgb[..., 1] + .0722 * rgb_srgb[..., 2]
    # Note: Blender image pixel buffer row 0 is bottom of image, row h_px-1 is top.
    top_bg = float(lum[int(h_px * .88):int(h_px * .97), int(w_px * .35):int(w_px * .65)].mean())
    bot_bg = float(lum[int(h_px * .03):int(h_px * .12), int(w_px * .35):int(w_px * .65)].mean())
    center = lum[int(h_px * .22):int(h_px * .78), int(w_px * .25):int(w_px * .75)]
    p50, p80, p95, p99 = (float(v) for v in np.percentile(center, [50, 80, 95, 99]))
    clip_pct = float((center > 252.5).mean() * 100.0)
    corner_a = 0.0
    if ch >= 4:
        a = lin[..., 3]
        pad_y, pad_x = max(2, int(h_px * .03)), max(2, int(w_px * .03))
        corner_a = float(max(
            a[:pad_y, :pad_x].mean(),
            a[:pad_y, -pad_x:].mean(),
            a[-pad_y:, :pad_x].mean(),
            a[-pad_y:, -pad_x:].mean(),
        ))
    warnings = []
    if p95 < 195.0:
        warnings.append(f"主体高光偏暗(p95={p95:.1f}<195)，建议上调 --exposure +0.12~+0.20")
    if clip_pct > 4.0 and args.scene != "pure_white":
        warnings.append(f"高光过曝偏多(clip={clip_pct:.1f}%)，建议下调 --exposure -0.08~-0.15")
    if use_transparent and corner_a > .015:
        warnings.append(f"透明底四角存在残余Alpha({corner_a:.3f})")
    return dict(
        resolution=[w_px, h_px],
        bg_top_srgb=round(top_bg, 1),
        bg_bottom_srgb=round(bot_bg, 1),
        center_p50_srgb=round(p50, 1),
        center_p80_srgb=round(p80, 1),
        center_p95_srgb=round(p95, 1),
        center_p99_srgb=round(p99, 1),
        highlight_clip_pct=round(clip_pct, 2),
        corner_alpha_mean=round(corner_a, 4),
        warnings=warnings,
    )


qa = compute_render_qa(out / "render.png")
report["status"] = "rendered"
report["qa_metrics"] = qa
(out / "parts.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(
    "HLR", args.scene, detected_machine, f"[{device_label} {target_samples}spp]",
    len(objs), "meshes;", len(review_ids), "spatial/review;",
    f"QA(bg={qa['bg_top_srgb']}/{qa['bg_bottom_srgb']}, p80={qa['center_p80_srgb']}, p95={qa['center_p95_srgb']});",
    out,
)
if qa["warnings"]:
    print("HLR QA WARNINGS:", " | ".join(qa["warnings"]))
