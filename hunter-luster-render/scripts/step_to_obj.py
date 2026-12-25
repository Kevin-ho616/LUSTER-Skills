"""Run with FreeCAD's Python. Real-size OBJ (metres, Z up) with fine smooth-ready tessellation and part labels."""
from pathlib import Path
import re, sys
sys.path.append(str(Path(sys.executable).parent.parent/'lib'))
import FreeCAD as App, Import, MeshPart

source, output=map(lambda s:Path(s).resolve(),sys.argv[1:3])
if source.suffix.lower() not in {'.step','.stp'} or output.suffix.lower()!='.obj':
    raise ValueError('STEP input and new OBJ output required')
doc=App.newDocument()
Import.insert(str(source),doc.Name)
doc.recompute()
offset=0
count=0
with output.open('x',encoding='utf-8') as f:
    f.write('# Hunter Luster Render Z-up metres\n')
    for part in doc.Objects:
        if not part.isDerivedFrom('Part::Feature'): continue
        s=part.Shape.copy()
        if s.isNull() or not s.Faces: continue
        s.Placement=part.getGlobalPlacement()
        parent=part.getParentGeoFeatureGroup()
        label=(parent.Label+'__' if parent else '')+part.Label
        pieces=s.Solids if len(s.Solids)>1 and sum(len(b.Faces) for b in s.Solids)==len(s.Faces) else [s]
        for piece in pieces:
            verts,tris=MeshPart.meshFromShape(Shape=piece,LinearDeflection=.05,AngularDeflection=.085,Relative=False).Topology
            if not tris: continue
            count+=1
            f.write('o '+re.sub(r'[\s#/]','_',label)+'_'+str(count)+'\n')
            for v in verts: f.write('v %.9g %.9g %.9g\n'%(v.x*.001,v.y*.001,v.z*.001))
            for a,b,c in tris: f.write('f %d %d %d\n'%(offset+a+1,offset+b+1,offset+c+1))
            offset+=len(verts)
if not count: raise ValueError('No STEP faces imported')
print('STEP parts:',count,'vertices:',offset)
