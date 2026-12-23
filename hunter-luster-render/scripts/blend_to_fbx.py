"""Export the visible equipment in a background Blender process for Cinema 4D."""
import sys
from pathlib import Path
import bpy

if not bpy.app.background:
    raise RuntimeError("Run this script in a fresh Blender background process.")
source, target = (Path(arg).resolve() for arg in sys.argv[sys.argv.index("--")+1:])
if source.suffix.lower() != ".blend" or target.suffix.lower() != ".fbx" or target.exists():
    raise ValueError("Use a BLEND input and a new FBX output.")
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False, use_scripts=False)
if bpy.context.mode != "OBJECT":
    bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.select_all(action="DESELECT")
for obj in bpy.context.view_layer.objects:
    if obj.visible_get() and not obj.hide_render and obj.type in {"MESH", "EMPTY", "FONT", "CURVE", "SURFACE"}:
        obj.select_set(True)
if not any(o.type == "MESH" for o in bpy.context.selected_objects):
    raise ValueError("No visible mesh to export")
result = bpy.ops.export_scene.fbx(filepath=str(target), use_selection=True, object_types={"MESH", "EMPTY", "OTHER"},
    use_mesh_modifiers=True, bake_anim=False, axis_forward="-Z", axis_up="Y", path_mode="COPY", embed_textures=True)
if "FINISHED" not in result or not target.is_file():
    raise RuntimeError("FBX export failed")
print("FBX", target, len(bpy.context.selected_objects), "source objects")
