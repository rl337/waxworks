"""Original local tin/label study. Artistic size variants, not certified packaging."""
from pathlib import Path
from dataclasses import replace
import json, math
import numpy as np
from waxworks.assets.container_catalog import container_shapes
from waxworks.mesh_preview.container_mesh import build_container,obj_text
ROOT=Path(__file__).parent
OUT=Path('build/scenes/rain_cave/tins');OUT.mkdir(parents=True,exist_ok=True)
preset=next(s for s in container_shapes() if s.key=='tin_open_73_110')
variants=[('shallows','Shallows','SMOKED SPRATS',85,38,2,'#214f62','#e9e1c3'),('towpath','Towpath','BAKED BEANS',73,110,6,'#9b3529','#f2dfb5'),('lowbank','Lowbank','PEACH HALVES',99,119,5,'#426344','#f4deb0'),('nightshift','Night Shift','GROUND COFFEE',105,155,4,'#26313d','#d9ac67')]
records=[]
for key,brand,product,d,h,beads,ink,paper in variants:
 # Scale-independent shallow beads with physical amplitude bounded for small tins.
 profile=[(0,.97),(.01,1),(.025,1),(.045,.97)]
 for i in range(beads):
  z=.16+i*.66/max(1,beads-1)
  profile.extend([(z-.018,.97),(z, .985),(z+.018,.97)])
 profile.extend([(.93,.97),(.965,.97),(.98,1),(1,1)])
 shape=replace(preset,profile=tuple(profile))
 parameters=dict(diameter_m=d/1000,height_m=h/1000,wall_m=.00022)
 meshes=build_container(shape,parameters=parameters,segments=128)
 pos=[];norm=[]
 for m in meshes:
  v=np.asarray(m.vertices);f=np.asarray(m.triangles);n=np.zeros_like(v)
  fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
  for i in range(3):np.add.at(n,f[:,i],fn)
  n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-12)
  assert np.isfinite(v).all() and np.isfinite(n).all()
  pos.extend(v[f].ravel().tolist());norm.extend(n[f].ravel().tolist())
 for suffix,data in [('positions',pos),('normals',norm)]:np.asarray(data,dtype='<f4').tofile(OUT/f'{key}-{suffix}.bin')
 (OUT/f'{key}.obj').write_text(obj_text(meshes))
 from labels import label_svg
 svg=label_svg(key)
 (ROOT/f'{key}.svg').write_text(svg);(OUT/f'{key}.svg').write_text(svg)
 records.append(dict(id=key,brand=brand,product=product,diameter_mm=d,height_mm=h,wall_mm=.22,beads=beads,vertices=len(pos)//3,label=f'{key}.svg',label_low=.10,label_high=.88))
(OUT/'variants.json').write_text(json.dumps(records,indent=2));(ROOT/'variants.json').write_text(json.dumps(records,indent=2))
for name in ['index.html','study.js']:(OUT/name).write_text((ROOT/name).read_text())
print('Built four hollow, labelled tin variants; finite geometry checks passed.')
