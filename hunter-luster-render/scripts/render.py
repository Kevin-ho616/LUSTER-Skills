"""Headless, single-job Blender renderer. Use only in a separate background process."""
import argparse, json, math, re, sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from finishes import PRESETS, named, normal, shape

if not bpy.app.background: raise RuntimeError('Use headless Blender')
parser=argparse.ArgumentParser()
parser.add_argument('source',type=Path)
parser.add_argument('out',type=Path)
parser.add_argument('--map',type=Path)
parser.add_argument('--preview',action='store_true')
parser.add_argument('--split',action='store_true')
parser.add_argument('--keep-camera',action='store_true')
parser.add_argument('--azimuth',type=float,default=31)
parser.add_argument('--elevation',type=float,default=11)
parser.add_argument('--width',type=int)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
src=args.source.resolve(strict=True)
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=True)
if any((out/n).exists() for n in ('parts.json','studio.blend','render.png')):
    raise FileExistsError('Select a new output directory')
overrides=json.loads(args.map.read_text()) if args.map else {}
if not isinstance(overrides,dict) or any(k not in (*PRESETS,'KEEP') for k in overrides.values()):
    raise ValueError('Map object name or name#slot to a preset or KEEP')
ext=src.suffix.lower()
if ext=='.blend':
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if ext=='.obj':
        with src.open('rb') as f: cad=f.readline(80).startswith(b'# Hunter Luster Render Z-up')
        axis={'forward_axis':'Y','up_axis':'Z'} if cad else {}
        bpy.ops.wm.obj_import(filepath=str(src),**axis)
    elif ext=='.fbx': bpy.ops.wm.fbx_import(filepath=str(src))
    elif ext in ('.glb','.gltf'): bpy.ops.import_scene.gltf(filepath=str(src))
    elif ext=='.stl': bpy.ops.wm.stl_import(filepath=str(src))
    else: raise ValueError('Convert to OBJ/GLB or BLEND first')
scene=bpy.context.scene
if args.split:
    ob=[o for o in scene.objects if o.type=='MESH']
    if len(ob)!=1 or ob[0].data.shape_keys or ob[0].modifiers: raise ValueError('Split requires one plain mesh')
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=ob[0]
    ob[0].select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.update()
objs=[o for o in scene.objects if o.type=='MESH' and len(o.data.polygons)]
if not objs: raise ValueError('No mesh solids')
def bounds(points):
    return [Vector(fn(p[i] for p in points) for i in range(3)) for fn in (min,max)]
boxes={o:[o.matrix_world@Vector(p) for p in o.bound_box] for o in objs}
corners=[p for o in objs if not o.hide_render and o.visible_get() for p in boxes[o]]
if not corners: raise ValueError('No visible meshes')
lo,hi=bounds(corners)
extent=hi-lo
scale=max(extent)
if scale<1e-7: raise ValueError('Degenerate bounds')
mid=(lo+hi)/2
palette={'red':'C42425','green':'008953','amber':'E59817','yellow':'EBB91E','blue':'205B9B','black':'252933','white':'E7E9E9'}
aliases={'红':'red','绿':'green','橙':'amber','黄':'yellow','蓝':'blue','黑':'black','白':'white'}
def srgb(h):
    rgb=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb)+(1.,)
def colored(mat,slot,part):
    if mat:
        node=next((n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if mat.node_tree else None
        c=node.inputs['Base Color'].default_value if node else mat.diffuse_color
        if max(c[:3])-min(c[:3])>.12:
            return tuple(c[:3])+(1.,)
    for text in [slot,part]:
        n=normal(text)
        for word,name in aliases.items():
            if word in n: return palette[name]
        for name in palette:
            if name in n.split(): return palette[name]
    return ''
cache={}
def material(key,tint=''):
    if (key,tint) in cache:return cache[key,tint]
    color,metal,rough=PRESETS[key]
    suffix='source' if isinstance(tint,tuple) else tint
    mat=bpy.data.materials.new('HLR • '+key+(' • '+suffix if suffix else ''))
    mat.use_nodes=True
    tree=mat.node_tree
    bs=tree.nodes.get('Principled BSDF')
    mat.diffuse_color=bs.inputs['Base Color'].default_value=tint if isinstance(tint,tuple) else srgb(tint or color)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if key in ('B01','B02','F03.glass','F05'):
        bs.inputs['Transmission Weight'].default_value=1
        bs.inputs['IOR'].default_value=1.5
    if key in ('B06','B03','B05','B05.stop'):
        bs.inputs['Coat Weight'].default_value=.28
        bs.inputs['Coat Roughness'].default_value=.09
    if key in ('A01','A02','A03','D01','F02'):
        noise=tree.nodes.new('ShaderNodeTexNoise')
        coord=tree.nodes.new('ShaderNodeTexCoord')
        bump=tree.nodes.new('ShaderNodeBump')
        coord.location=(-970,-300);noise.location=(-760,-300);bump.location=(-480,-240)
        noise.inputs['Scale'].default_value=1800/scale
        noise.inputs['Detail'].default_value=2
        bump.inputs['Strength'].default_value=.085
        bump.inputs['Distance'].default_value=scale*.000035
        tree.links.new(coord.outputs['Object'],noise.inputs['Vector'])
        tree.links.new(noise.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs['Normal'],bs.inputs['Normal'])
    cache[key,tint]=mat
    return mat
def protected(m):
    if not m:return False
    if m.node_tree:
        nodes=m.node_tree.nodes
        if any(n.type not in ('OUTPUT_MATERIAL','BSDF_PRINCIPLED') for n in nodes):return True
        for n in nodes:
            if n.type=='BSDF_PRINCIPLED' and any(n.inputs[k].default_value>0 for k in ('Transmission Weight','Emission Strength','Metallic')):return True
    return False

def slot_boxes(obj):
    # One CAD object may contain a thin window and a deep enclosure.
    if len(obj.material_slots)<2:return {}
    mesh=obj.data
    def column(rows,key):
        arr=np.empty(len(rows),dtype=np.int32)
        rows.foreach_get(key,arr)
        return arr
    indices=column(mesh.loops,'vertex_index')
    ids=np.repeat(column(mesh.polygons,'material_index'),column(mesh.polygons,'loop_total'))
    xyz=np.empty(len(mesh.vertices)*3,dtype=np.float32)
    mesh.vertices.foreach_get('co',xyz)
    transform=np.asarray(obj.matrix_world)
    xyz=xyz.reshape((-1,3))@transform[:3,:3].T+transform[:3,3]
    lower=np.full((len(obj.material_slots),3),np.inf)
    upper=-lower
    for axis in range(3):
        values=xyz[indices,axis]
        np.minimum.at(lower[:,axis],ids,values)
        np.maximum.at(upper[:,axis],ids,values)
    return {i:(Vector(lower[i]),Vector(upper[i])) for i in np.unique(ids)}

screens=[]
rows=[]
seen=set()
for obj in objs:
    whole=bounds(boxes[obj])
    local=slot_boxes(obj)
    parents=[];p=obj.parent
    while p: parents.append(p.name);p=p.parent
    label=obj.name.split('__')[-1]
    oname,why=named(label)
    for i,slot in enumerate(list(obj.material_slots) or [None]):
        a,b=local.get(i,whole)
        size=(b-a)/scale
        center=[((a[i]+b[i])*.5-lo[i])/max(extent[i],1e-8) for i in range(3)]
        outside=any(min(a[i]-lo[i],hi[i]-b[i])<.05*extent[i] for i in range(3))
        original=slot.material if slot else None
        mname=original.name if original else ''
        mkey,mwhy=named(mname)
        key=oname or mkey
        reason='对象名 '+why if oname else '材质槽 '+mwhy
        confidence='高' if key else '低'
        if mkey and (len(obj.material_slots)>1 or mkey=='A06.keep' or oname in ('A01','A02','A03') and mkey[0]!='A'):
            key,reason=mkey,'材质槽 '+mwhy
        if not key:
            for parent in obj.name.split('__')[:-1]+parents:
                suggestion,token=named(parent)
                if suggestion:
                    key,reason,confidence=suggestion,'父级 '+token,'低'
                    break
        if not key: key,reason=shape(size,center,outside)
        tint=colored(original,mname,label if len(obj.material_slots)<2 else '')
        if key in ('B05','B06','G03') and not tint:
            confidence='低';reason+=' / 功能色未知'
        if key in ('B01','B02') and (min(size)<1e-6 or min(size)>.12):
            confidence='低';reason+=' / 待核对窗板厚度或复合门'
        if oname=='A06.keep':key=oname
        if original and (protected(original) or confidence=='低'):
            key,reason='KEEP','保留已有材质 / '+reason
            if confidence!='低':confidence='保留'
        if key=='A06.keep':key,reason,confidence='KEEP','保护原有标识','保留'
        if not key: key,reason='NEUTRAL','待判定 / 中性占位'
        token=f'{obj.name}#{i}'
        name=token if token in overrides else obj.name
        if name in overrides:
            key,confidence,reason=overrides[name],'指定','项目映射'
            seen.add(name)
        if key not in ('KEEP','A06.keep','NEUTRAL') and not obj.library:
            if key not in ('B05','B06','G03','E01','E06','G06.pcb'):tint=''
            if key=='B03':screens.append((max(size),(a+b)/2,size))
            mat=material(key,tint)
            if slot:
                slot.link='OBJECT'
                slot.material=mat
            else:
                if obj.data.users>1 or obj.data.library:obj.data=obj.data.copy()
                obj.data.materials.append(mat)
        elif obj.library:key,reason,confidence='KEEP','外部链接','保留'
        rows.append(dict(id=token,parents=parents,original=mname,preset=key,reason=reason,confidence=confidence,
            size=[round(d,6) for d in b-a],center=[round(c,4) for c in center],hidden=obj.hide_render,
            material=obj.material_slots[i].material.name if obj.material_slots and obj.material_slots[i].material else ''))
if set(overrides)-seen:raise ValueError('Unmatched overrides: '+str(set(overrides)-seen))
report=dict(source=src.name,objects=len(objs),slots=len(rows),bounds=[list(lo),list(hi)],review=[r['id'] for r in rows if r['confidence']=='低'],parts=rows)
(out/'parts.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))

# New studio in this copy only. Reference in scene coordinates, no model transforms.
for ob in scene.objects:
    if ob.type=='LIGHT' and not ob.library: ob.hide_render=True
world=bpy.data.worlds.new('HLR Studio')
world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.80,.815,.85,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.225
scene.world=world
r=scene.render
r.engine='CYCLES'
scene.cycles.samples=12 if args.preview else 160
scene.cycles.use_denoising=True
scene.cycles.adaptive_threshold=.04 if args.preview else .009
scene.cycles.max_bounces=10
scene.cycles.transmission_bounces=8
r.use_compositing=False
r.use_sequencer=False
r.use_border=False
r.film_transparent=False
r.resolution_percentage=100
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGB'
r.image_settings.color_depth='8' if args.preview else '16'
r.filepath=str(out/'render.png')
scene.view_settings.view_transform='Khronos PBR Neutral'
scene.view_settings.look='None'
scene.view_settings.exposure=-.36
scene.view_settings.gamma=1
def add(name,data,pos):
    ob=bpy.data.objects.new('HLR '+name,data)
    scene.collection.objects.link(ob);ob.location=pos
    return ob
if not args.keep_camera:
    r.resolution_x=args.width or (960 if args.preview else 3600)
    r.resolution_y=round(r.resolution_x*2/3)
    r.pixel_aspect_x=r.pixel_aspect_y=1
    cam=scene.camera=add('Camera',bpy.data.cameras.new('Studio'),mid)
    cam.data.lens=85
    cam.data.clip_start=.002*scale
    cam.data.clip_end=120*scale
    az,el=map(math.radians,[args.azimuth,args.elevation])
    direction=Vector((math.sin(az)*math.cos(el),-math.cos(az)*math.cos(el),math.sin(el)))
    rot=(-direction).to_track_quat('-Z','Y')
    cam.rotation_euler=rot.to_euler()
    xyz=[rot.inverted()@(p-mid) for p in corners]
    distance=max(p.z+max(abs(p.x),abs(p.y)*r.resolution_x/r.resolution_y)*2*cam.data.lens/cam.data.sensor_width/.86 for p in xyz)
    cam.location=mid+direction*distance
    for axis,attr in [(0,'shift_x'),(1,'shift_y')]:
        uv=[p[axis]/(distance-p.z)*cam.data.lens/cam.data.sensor_width for p in xyz]
        setattr(cam.data,attr,(max(uv)+min(uv))/2)
else:
    cam=scene.camera
    if not cam:raise ValueError('No source camera')
    width=args.width or (960 if args.preview else r.resolution_x)
    r.resolution_y=round(width*r.resolution_y/r.resolution_x)
    r.resolution_x=width
front=(cam.location-mid);front.z=0
front=front.normalized() if front.length else Vector((0,-1,0))
right=Vector((-front.y,front.x,0))
def softbox(name,x,y,z,w,h,power,tone):
    light=bpy.data.lights.new(name,'AREA')
    light.shape='RECTANGLE'
    light.size=w*scale
    light.size_y=h*scale
    light.energy=power*scale**2
    light.color=tone
    ob=add(name,light,mid+scale*(x*right+y*front+Vector((0,0,z))))
    ob.rotation_euler=(mid-ob.location).to_track_quat('-Z','Y').to_euler()
softbox('Key',-.92,1.1,1.45,1.55,1.22,19,(1,.977,.947))
softbox('Strip',1.22,.6,.42,.34,1.45,3.8,(.93,.96,1))
softbox('Top edge',-.05,-.84,1.32,1.65,.52,20,(.92,.96,1))
softbox('Bounce',-.66,1.35,-.22,1.05,.55,6.3,(1,1,1))
# A softbox seen only in glossy rays, placed at the reflection angle of the largest flat HMI.
if screens:
    _,pos,sz=max(screens,key=lambda item:item[0])
    axis=min(range(3),key=lambda j:sz[j])
    eye=(cam.location-pos).normalized()
    ray=-eye
    ray[axis]=eye[axis]
    if abs(eye[axis])>.35:
        span=max(sz)*1.60
        rotation=(-ray).to_track_quat('Z','Y')
        bpy.ops.mesh.primitive_plane_add(size=span,location=pos+ray*scale*1.55+rotation@Vector((span*.49,0,0)))
        card=bpy.context.object
        card.name='HLR Reflection flag'
        card.rotation_euler=rotation.to_euler()
        card.rotation_euler.rotate_axis('Z',.40)
        card.visible_camera=card.visible_diffuse=card.visible_shadow=card.visible_transmission=card.visible_volume_scatter=False
        cardmat=bpy.data.materials.new('HLR • glossy reflection')
        cardmat.use_nodes=True
        lightshader=cardmat.node_tree.nodes.get('Principled BSDF')
        lightshader.inputs['Emission Color'].default_value=(1,1,1,1)
        lightshader.inputs['Emission Strength'].default_value=2.35
        card.data.materials.append(cardmat)
softbox('Work light',-.18,.96,.02,.64,.18,3.1,(1,.995,.99))
bpy.ops.mesh.primitive_plane_add(size=scale*110,location=(mid.x,mid.y,lo.z-.00003*scale))
floor=bpy.context.object
floor.name='HLR Sweep'
mat=bpy.data.materials.new('HLR • soft white')
mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(.425,.445,.47,1)
bs.inputs['Roughness'].default_value=.71
bs.inputs['Emission Color'].default_value=(.90,.925,.97,1)
tree=mat.node_tree
point=tree.nodes.new('ShaderNodeNewGeometry')
dist=tree.nodes.new('ShaderNodeVectorMath');dist.operation='DISTANCE'
dist.inputs[1].default_value=floor.location
fade=tree.nodes.new('ShaderNodeMapRange')
fade.interpolation_type='SMOOTHSTEP'
for i,k in enumerate((.29*scale,2.05*scale,.068,.585),1):fade.inputs[i].default_value=k
point.location=(-950,-300);dist.location=(-760,-250);fade.location=(-540,-250)
tree.links.new(point.outputs['Position'],dist.inputs[0])
tree.links.new(dist.outputs['Value'],fade.inputs[0])
tree.links.new(fade.outputs[0],bs.inputs['Emission Strength'])
floor.data.materials.append(mat)
bpy.context.view_layer.update()
# Pack reachable image maps so labels survive moving a job to another folder.
for mat in {slot.material for obj in objs for slot in obj.material_slots if slot.material}:
    if not mat.node_tree:continue
    for node in mat.node_tree.nodes:
        img=getattr(node,'image',None)
        if img and not img.library and img.source=='FILE' and not img.packed_file and img.filepath:
            if Path(bpy.path.abspath(img.filepath)).is_file():img.pack()
            else:print('Missing image:',img.name)
bpy.context.preferences.filepaths.file_preview_type='NONE'
bpy.ops.wm.save_as_mainfile(filepath=str(out/'studio.blend'),copy=True,relative_remap=True)
bpy.ops.render.render(write_still=True)
print('HLR',len(objs),'meshes;',len(report['review']),'need review;',out)
