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

# Some Script Manager sessions run the editor buffer without a file name.
scripts = Path(__file__).resolve().parent if globals().get("__file__") else None
if not scripts or not (scripts / "finishes.py").is_file():
    selected = c.storage.LoadDialog(title="请选择脚本包 scripts 目录中的 finishes.py")
    if not selected or Path(selected).name != "finishes.py":
        raise RuntimeError("需要同一脚本包中的 finishes.py")
    scripts = Path(selected).parent
sys.path.insert(0, str(scripts))
try:
    from finishes import PRESETS, named, normal, shape
    import hlr_native as native
finally:
    sys.path.pop(0)

V = c.Vector
RIG = "HLR • Studio"
GLASS = {"B01", "B02", "F03.glass", "F05"}
COLORS = {"红": "C42425", "绿": "008953", "黄": "EBB91E", "橙": "E59817",
          "蓝": "205B9B", "黑": "252933", "白": "E7E9E9"}
COLORS.update(zip("red green yellow amber blue black white".split(), list(COLORS.values())))


def rgb(code):
    return V(*(n / 255 for n in bytes.fromhex(code)))


def material(scene, key, tint, preview, engine):
    color, metal, rough = PRESETS[key]
    name = "HLR • " + key + (" • " + tint if tint else "")
    base = rgb(tint or color)
    if engine in native.ENGINES:
        trans = .94 if key in GLASS else (.38 if key == "B06" else 0.)
        return native.material(scene, engine, name, base, metal, rough, trans)
    mat = c.BaseMaterial(c.Mmaterial)
    mat.SetName(name)
    mat[c.MATERIAL_COLOR_COLOR] = base
    mat[c.MATERIAL_COLOR_BRIGHTNESS] = .50 if metal else 1.
    mat.RemoveReflectionAllLayers()
    layer = mat.AddReflectionLayer()
    layer.SetName("HLR GGX")
    i = layer.GetDataID()
    mat[i + c.REFLECTION_LAYER_MAIN_DISTRIBUTION] = c.REFLECTION_DISTRIBUTION_GGX
    mat[i + c.REFLECTION_LAYER_MAIN_VALUE_ROUGHNESS] = 0. if key == "B03" else rough * .72
    mat[i + c.REFLECTION_LAYER_MAIN_VALUE_REFLECTION] = .84 if metal else (.96 if key == "B03" else .44)
    mat[i + c.REFLECTION_LAYER_MAIN_VALUE_SPECULAR] = .15 if metal else .036
    mat[i + c.REFLECTION_LAYER_COLOR_COLOR] = base if metal else V(1.)
    mat[i + c.REFLECTION_LAYER_SAMPLING_SAMPLE_COUNT] = 4 if preview else 5
    mat[i + c.REFLECTION_LAYER_FRESNEL_MODE] = (c.REFLECTION_FRESNEL_CONDUCTOR
                                               if metal else c.REFLECTION_FRESNEL_DIELECTRIC)
    if metal:
        mat[i + c.REFLECTION_LAYER_FRESNEL_METAL] = (c.REFLECTION_FRESNEL_METAL_ALUMINUM
            if key in {"A04", "D01"} else c.REFLECTION_FRESNEL_METAL_CHROMIUM)
    else:
        mat[i + c.REFLECTION_LAYER_FRESNEL_VALUE_IOR] = 1.49
    if key in GLASS or key == "B06":
        mat[c.MATERIAL_USE_TRANSPARENCY] = True
        mat[c.MATERIAL_TRANSPARENCY_COLOR] = base if key in {"B01", "B02", "B06"} else V(.97, .99, 1.)
        mat[c.MATERIAL_TRANSPARENCY_BRIGHTNESS] = .38 if key == "B06" else .94
        mat[c.MATERIAL_TRANSPARENCY_REFRACTION] = 1.5
    scene.InsertMaterial(mat)
    return mat


def bounds(points):
    coords = list(zip(*[(p.x, p.y, p.z) for p in points]))
    return V(*map(min, coords)), V(*map(max, coords))


def objects(scene):
    # Static meshes and parametric solids. Leave generator inputs and instances intact.
    def visit(nodes, path, parents, visible, inherited):
        for index, obj in enumerate(nodes):
            addr = path + str(index)
            title = obj.GetName()
            if title == RIG or obj.GetType() in (native.RS_LIGHT,c.Olight,c.Ocamera,c.Ofloor,c.Osky,c.Obackground,c.Oenvironment):
                continue
            layer = obj.GetLayerData(scene)
            shown = visible and obj.GetRenderMode() != c.MODE_OFF and (not layer or layer["render"])
            tags = [tag for tag in obj.GetTags() if tag.CheckType(c.Ttexture)]
            generator = bool(obj.GetInfo() & c.OBJECT_GENERATOR)
            if obj.CheckType(c.Opolygon) or (generator and obj.GetRad().GetLength() > 0):
                rad, mid, mg = obj.GetRad(), obj.GetMp(), obj.GetMg()
                corners = [mg * (mid + V(x*rad.x, y*rad.y, z*rad.z))
                           for x,y,z in product((-1,1), repeat=3)]
                yield obj, addr, parents, shown, inherited, tags, corners
            if not (generator and (obj.GetInfo() & c.OBJECT_INPUT or obj.CheckType(c.Oinstance))):
                yield from visit(obj.GetChildren(), addr + ".", parents + [title], shown,
                                 inherited or any(tag.GetMaterial() for tag in tags))
    yield from visit(scene.GetObjects(), "", [], True, False)


def assign(scene, items, lo, hi, overrides, preview, engine):
    extent = hi - lo
    scale = max(extent.x, extent.y, extent.z)
    counts = Counter(o.GetName() for o, *_ in items)
    rows, cache, used, screens = [], {}, set(), []
    for obj, addr, parents, visible, inherited, tags, corners in items:
        a,b = bounds(corners)
        size = [b[i]-a[i] for i in range(3)]
        center = [((a[i]+b[i])*.5-lo[i])/max(extent[i],1.e-9) for i in range(3)]
        outside = any(min(a[i]-lo[i],hi[i]-b[i]) < .05*extent[i] for i in range(3))
        name = obj.GetName()
        for slot, tag in enumerate(tags or [None]):
            old = tag.GetMaterial() if tag else None
            region = tag[c.TEXTURETAG_RESTRICTION] if tag else ""
            short = name + "#" + str(slot)
            token = addr + "/" + short
            key, word = named(region or name)
            reason = "选集或对象名 " + word
            confidence = "高"
            tint = ""
            if old or inherited or not visible or key == "A06.keep" or obj.CheckType(c.Oinstance):
                key, confidence, reason = "KEEP", "保留", "原材质、继承、标识、实例或隐藏对象"
            elif not key and any(named(parent)[0] for parent in parents):
                key = next(named(parent)[0] for parent in reversed(parents) if named(parent)[0])
                confidence, reason = "低", "父级名称候选"
            elif not key:
                # C4D is Y-up. The shared geometry rules expect height last.
                key, reason = shape([x/scale for x in size], [center[0],center[2],center[1]], outside)
                confidence = "低"
            options = [token]
            if counts[name] == 1:
                options.append(short)
                if len(tags) <= 1:
                    options.append(name)
            hit = next((v for v in options if v in overrides), None)
            if hit:
                key, confidence, reason = overrides[hit], "指定", "项目映射"
                used.add(hit)
            if key in {"B06", "B05", "G03"}:
                label = normal(region or name)
                tint = next((v for k,v in COLORS.items() if k in (label.split() if k.isascii() else label)), "")
                if not tint and not hit:
                    confidence, reason = "低", "功能色待确认"
            guess = key
            if confidence == "低" or key in {None, "A06.keep"}:
                key = "KEEP"
            if visible and key == "B03":
                screens.append((b-a,(a+b)*.5))
            if key != "KEEP":
                if (key,tint) not in cache:
                    cache[key,tint] = material(scene, key, tint, preview, engine)
                if not tag:
                    tag = obj.MakeTag(c.Ttexture)
                tag.SetMaterial(cache[key,tint])
            current = tag.GetMaterial() if tag else None
            rows.append(dict(id=token, parents=parents, selection=region, hidden=not visible,
                original=old.GetName() if old else "", material=current.GetName() if current else "",
                preset=key, candidate=guess, confidence=confidence, reason=reason, size=size, center=center))
    if set(overrides) != used:
        raise ValueError("Unknown or ambiguous overrides: " + str(set(overrides)-used))
    return rows, screens


def studio(scene, lo, hi, points, ratio, azimuth, elevation, preview, screens, engine):
    group = c.BaseObject(c.Onull)
    group.SetName(RIG)
    scene.InsertObject(group)
    def add(kind, name, pos, aim=None):
        obj = c.BaseObject(kind)
        obj.SetName("HLR • " + name)
        scene.InsertObject(obj, parent=group)
        obj.SetAbsPos(pos)
        if aim is not None:
            obj.SetAbsRot(c.utils.VectorToHPB(aim-pos))
        return obj
    mid, size = (lo+hi)*.5, hi-lo
    scale = max(size.x, size.y, size.z)
    az,el = map(math.radians,(azimuth,elevation))
    up = V(0,1,0)
    front = V(math.sin(az),0,-math.cos(az))
    right = V(math.cos(az),0,math.sin(az))
    direction = front*math.cos(el) + up*math.sin(el)
    vertical = up*math.cos(el) - front*math.sin(el)
    lens = 85.
    distance = max((p-mid).Dot(direction) + max(abs((p-mid).Dot(right)),
                   abs((p-mid).Dot(vertical))*ratio)*2*lens/36/.87 for p in points)
    camera = add(c.Ocamera, "Camera", mid+direction*distance, mid)
    camera[c.CAMERAOBJECT_APERTURE] = 36.
    camera[c.CAMERAOBJECT_FOCUS] = lens
    camera[c.CAMERAOBJECT_TARGETDISTANCE] = distance
    scene.GetRenderBaseDraw().SetSceneCamera(camera)
    scene.GetActiveBaseDraw().SetSceneCamera(camera)
    tag_id = native.oct_light_id() if engine == "octane" else None
    def light(name,x,y,z,w,h,power,tone,shadow=False):
        kind = native.RS_LIGHT if engine == "redshift" else c.Olight
        obj = add(kind,name,mid+(right*x+front*y+up*z)*scale,mid)
        if engine in native.ENGINES:
            native.light(obj,engine,tag_id,w*scale,h*scale,power,tone)
            return
        obj[c.LIGHT_TYPE] = c.LIGHT_TYPE_AREA
        obj[c.LIGHT_COLOR] = V(*tone)
        obj[c.LIGHT_BRIGHTNESS] = power
        obj[c.LIGHT_AREADETAILS_SIZEX] = w*scale
        obj[c.LIGHT_AREADETAILS_SIZEY] = h*scale
        obj[c.LIGHT_AREADETAILS_SAMPLES] = 32 if preview else 96
        obj[c.LIGHT_AREADETAILS_SHOWINREFLECTION] = name in {"Rim","Strip"}
        obj[c.LIGHT_AREADETAILS_SHOWINSPECULAR] = False
        obj[c.LIGHT_AREADETAILS_SHOWINRENDER] = False
        if shadow:
            obj[c.LIGHT_SHADOWTYPE] = c.LIGHT_SHADOWTYPE_AREA
            obj[c.LIGHT_SHADOW_MINSAMPLES] = 8 if preview else 16
            obj[c.LIGHT_SHADOW_MAXSAMPLES] = 48 if preview else 128
    light("Key",-.92,1.1,1.34,1.55,1.2,1.15,(.982,.989,1),True)
    light("Strip",1.22,.6,.42,.34,1.45,.88,(.87,.94,1))
    light("Rim",-.05,-.84,1.32,1.65,.52,.83,(.91,.95,1),True)
    light("Work light",-.18,.96,.02,.65,.21,.26,(1,1,1))
    light("Reflection",-.87,.55,.08,.35,1.44,.29,(.96,.98,1))
    if engine in native.ENGINES:
        native.sweep(scene,group,engine,V(mid.x,lo.y,mid.z),scale,right,front)
        return
    if screens:
        extent, center = max(screens, key=lambda item: item[0].GetLength())
        axis = min(range(3),key=lambda i:extent[i])
        ray = (center-camera.GetAbsPos()).GetNormalized()
        ray[axis] *= -1
        span = max(extent.x,extent.y,extent.z)*1.32
        u = ray.Cross(up if abs(ray.y)<.98 else right).GetNormalized()
        v = u.Cross(ray)
        card = c.PolygonObject(4,1)
        card.SetName("HLR • Screen reflection")
        scene.InsertObject(card,parent=group)
        card.SetAbsPos(center + ray*scale*1.6)
        card.SetAllPoints([(u*(x+.42*y)+v*y)*span for x,y in ((0,-1),(1,-1),(1,1),(0,1))])
        card.SetPolygon(0,c.CPolygon(0,1,2,3))
        card.Message(c.MSG_UPDATE)
        mask = card.MakeTag(c.Tcompositing)
        for flag in (c.COMPOSITINGTAG_SEENBYCAMERA,c.COMPOSITINGTAG_CASTSHADOW,
                     c.COMPOSITINGTAG_SEENBYTRANSPARENCY,c.COMPOSITINGTAG_SEENBYREFRACTION):
            mask[flag] = False
        card.SetEditorMode(c.MODE_OFF)
        white = c.BaseMaterial(c.Mmaterial)
        white.SetName(card.GetName())
        white[c.MATERIAL_USE_REFLECTION] = white[c.MATERIAL_USE_COLOR] = False
        white[c.MATERIAL_USE_LUMINANCE] = True
        white[c.MATERIAL_LUMINANCE_COLOR] = V(.78,.86,1.)
        white[c.MATERIAL_LUMINANCE_BRIGHTNESS] = .82
        scene.InsertMaterial(white)
        card.MakeTag(c.Ttexture).SetMaterial(white)
    for kind,name,tone,lum in [(c.Ofloor,"Sweep",.54,.77),(c.Osky,"Sky",0,.84)]:
        obj = add(kind,name,V(mid.x,lo.y,mid.z))
        mat = c.BaseMaterial(c.Mmaterial)
        mat.SetName(obj.GetName())
        mat[c.MATERIAL_USE_REFLECTION] = False
        mat[c.MATERIAL_COLOR_COLOR] = V(.95,.97,1)*tone
        mat[c.MATERIAL_USE_LUMINANCE] = True
        mat[c.MATERIAL_LUMINANCE_COLOR] = V(.93,.957,1)*lum
        scene.InsertMaterial(mat)
        obj.MakeTag(c.Ttexture).SetMaterial(mat)


def load(path):
    scene = c.documents.LoadDocument(str(path), c.SCENEFILTER_OBJECTS | c.SCENEFILTER_MATERIALS)
    if scene is None:
        raise RuntimeError("Cinema 4D could not load " + str(path))
    return scene


def run(source, output, *, preview=False, width=None, overrides=None,
        keep_studio=False, azimuth=31, elevation=11, engine="auto", project_only=False):
    out = Path(output).expanduser().resolve()
    if out.exists():
        raise FileExistsError("Choose a new output folder: " + str(out))
    mapping = json.loads(Path(overrides).read_text(encoding="utf-8")) if overrides else {}
    if not isinstance(mapping,dict) or any(v not in (*PRESETS,"KEEP") for v in mapping.values()):
        raise ValueError("Map part IDs to a preset or KEEP")
    if isinstance(source, c.documents.BaseDocument):
        scene = source.GetClone()
        scene.SetDocumentPath(source.GetDocumentPath())
    else:
        path = Path(source).expanduser().resolve(strict=True)
        if path.suffix.lower() not in {".c4d",".fbx",".obj",".stl"}:
            raise ValueError("Use .c4d or export a mesh first")
        scene = load(path)
    scene.ExecutePasses(None, True, True, True, c.BUILDFLAGS_NONE)
    rd = scene.GetActiveRenderData()
    def existing(nodes):
        for obj in nodes:
            if obj.GetName()==RIG or obj.GetType() in (native.RS_LIGHT,c.Olight,c.Ofloor,c.Osky,c.Obackground,c.Oenvironment):
                return True
            if existing(obj.GetChildren()):
                return True
        return False
    if keep_studio is None:
        keep_studio = existing(scene.GetObjects())
    engine = native.select(rd,engine,keep_studio)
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
    lo,hi = bounds(points)
    if (hi-lo).GetLength() < 1.e-7:
        raise ValueError("Degenerate geometry")
    notice = None
    if engine in native.ENGINES:
        notice = native.configure(rd,engine,preview,keep_studio)
        if notice:
            print(notice)
    rows,screens = assign(scene,items,lo,hi,mapping,preview,engine)
    ratio = rd[c.RDATA_XRES]/rd[c.RDATA_YRES] if keep_studio else 1.5
    w = width or (960 if preview else 3600)
    h = max(1,round(w/ratio))
    if not keep_studio:
        if engine == "standard":
            rd[c.RDATA_RENDERENGINE] = c.RDATA_RENDERENGINE_STANDARD
        rd[c.RDATA_AUTOLIGHT] = False
        studio(scene,lo,hi,points,ratio,azimuth,elevation,preview,screens,engine)
    rd[c.RDATA_XRES], rd[c.RDATA_YRES] = float(w),float(h)
    rd[c.RDATA_FILMASPECT] = ratio
    rd[c.RDATA_ANTIALIASING] = c.RDATA_ANTIALIASING_BEST
    rd[c.RDATA_AAMAXLEVEL] = c.RDATA_AAMAXLEVEL_2 if preview else c.RDATA_AAMAXLEVEL_4
    rd[c.RDATA_FORMAT] = c.FILTER_PNG
    rd[c.RDATA_FORMATDEPTH] = c.RDATA_FORMATDEPTH_16
    rd[c.RDATA_RENDERREGION] = False
    rd[c.RDATA_MULTIPASS_ENABLE] = False
    rd[c.RDATA_MULTIPASS_SAVEIMAGE] = False
    rd[c.RDATA_PATH] = "render"
    rd[c.RDATA_SAVEIMAGE] = False
    rd[c.RDATA_GLOBALSAVE] = False
    report = dict(source=scene.GetDocumentName(), engine=engine, notices=[notice] if notice else [],
                  objects=len(items),slots=len(rows),axis="Y-up",
                  review=[r['id'] for r in rows if r['confidence']=="低"],parts=rows)
    scene.SetDocumentName("studio.c4d")
    out.mkdir(parents=True)
    flags = c.SAVEPROJECT_SCENEFILE | c.SAVEPROJECT_ASSETS | c.SAVEPROJECT_USEDOCUMENTNAMEASFILENAME
    missing = []
    if not c.documents.SaveProject(scene,flags,str(out),[],missing) or missing:
        raise RuntimeError("SaveProject failed or assets missing: "+str(missing))
    saved = load(out/"studio.c4d")
    saved.ExecutePasses(None,True,True,True,c.BUILDFLAGS_NONE)
    if not saved.GetRenderBaseDraw().HasCameraLink():
        raise RuntimeError("Saved camera not linked")
    if sum(1 for _ in objects(saved)) != len(items):
        raise RuntimeError("Saved object count differs from the input")
    if c.documents.GetAllAssetsNew(saved,False,"",c.ASSETDATA_FLAG_0,[]) != c.GETALLASSETSRESULT_OK:
        raise RuntimeError("Check linked assets in the saved project")
    if engine in native.ENGINES:
        names = {r["material"] for r in rows if r["preset"] != "KEEP"}
        if not keep_studio:
            names.add("HLR • Sweep")
        native.verify(saved,engine,names)
    def record(status):
        report["status"] = status
        (out/"parts.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    record("project_saved")
    if mapping:
        (out/"overrides.json").write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding="utf-8")
    if project_only:
        print("HLR",engine,"project only",out)
        return
    bmp = c.bitmaps.MultipassBitmap(w,h,c.COLORMODE_RGBw)
    status = c.documents.RenderDocument(saved,saved.GetActiveRenderData().GetData(),bmp,c.RENDERFLAGS_EXTERNAL)
    if status != c.RENDERRESULT_OK:
        record("render_failed")
        raise RuntimeError(f"{engine} 渲染失败（C4D 返回 {status}）。工程已保存至 {out}。请检查渲染日志、授权与计算设备。")
    if bmp.Save(str(out/"render.png"),c.FILTER_PNG,None,c.SAVEBIT_16BITCHANNELS) != c.IMAGERESULT_OK:
        record("png_failed")
        raise RuntimeError("PNG save failed")
    record("rendered")
    print("HLR",len(items),"objects,",len(report["review"]),"to review,",out)


def main():
    if isinstance(globals().get("doc"), c.documents.BaseDocument):
        folder = c.storage.LoadDialog(title="选择输出位置",flags=c.FILESELECT_DIRECTORY)
        if folder:
            ident = doc.GetActiveRenderData()[c.RDATA_RENDERENGINE]
            project = ident in native.ENGINES.values() and c.gui.QuestionDialog(
                "只生成可编辑工程和零件清单？选择否将调用当前渲染器出图。")
            preview = not project and c.gui.QuestionDialog("先出 960 像素预览？选择否将直接渲染 3600 像素主图。")
            target = Path(folder)/datetime.now().strftime("HLR-%Y%m%d-%H%M%S")
            try:
                run(doc,target,preview=preview,keep_studio=None,project_only=project)
            except (ValueError,RuntimeError,OSError) as error:
                c.gui.MessageDialog(str(error))
                return
            c.gui.MessageDialog(("已输出工程与材质清单，未渲染\n" if project else "已输出工程、图片与材质清单\n")+str(target))
        return
    ap = argparse.ArgumentParser()
    ap.add_argument("source")
    ap.add_argument("output")
    ap.add_argument("--engine",choices=["auto","standard","redshift","octane"],default="auto")
    ap.add_argument("--project-only",action="store_true")
    ap.add_argument("--preview",action="store_true")
    ap.add_argument("--width",type=int)
    ap.add_argument("--azimuth",type=float,default=31)
    ap.add_argument("--elevation",type=float,default=11)
    ap.add_argument("--keep-studio",action="store_true")
    ap.add_argument("--map",dest="overrides")
    run(**vars(ap.parse_args()))


if __name__ == "__main__":
    main()
