from pathlib import Path
import numpy as np,json
p=Path('build/scenes/rain_cave');meta=json.loads((p/'optical-scene.json').read_text());count=meta['triangle_count']
records=np.fromfile(p/'optical-triangles.bin',dtype='<f4')[:count*28].reshape(count,7,4);v=records[:,:3,:3].astype(float)
sel=v[np.linspace(0,count-1,1024,dtype=int)];centres=sel.mean(1);normals=np.cross(sel[:,1]-sel[:,0],sel[:,2]-sel[:,0]);normals/=np.linalg.norm(normals,axis=1)[:,None]
eye=np.array(json.loads((p/'camera.json').read_text())[0]['eye']);toward=centres-eye;toward/=np.linalg.norm(toward,axis=1)[:,None]
rays=np.concatenate([np.stack([centres+normals*.05,-normals],1),np.stack([centres-normals*.05,normals],1),np.stack([np.broadcast_to(eye,centres.shape),toward],1)])
a=v[:,0];e1=v[:,1]-a;e2=v[:,2]-a;findings=[]
for i,(ro,rd) in enumerate(rays):
 h=np.cross(rd,e2);det=np.einsum('ij,ij->i',e1,h);safe=np.abs(det)>1e-12;div=np.where(safe,det,1)
 delta=ro-a;u=np.einsum('ij,ij->i',delta,h)/div;q=np.cross(delta,e1);vv=q@rd/div;t=np.einsum('ij,ij->i',e2,q)/div
 valid=safe&(u>=0)&(vv>=0)&(u+vv<=1)&(t>=.000002)&(t<1000)
 if not valid.any():continue
 closest=t[valid].min();near=np.flatnonzero(valid&(t<=closest+.00015))
 if len(near)>1 and (np.ptp(records[near,1,3])>0 or np.ptp(records[near,2,3])>0):
  findings.append({'ray':i,'triangles':near.tolist(),'distances':t[near].tolist(),'payload':records[near,:3,3].tolist()})
Path('build/benchmarks/ray-near-surface-audit.json').write_text(json.dumps({'rays':len(rays),'near_distinct_surface_rays':len(findings),'examples':findings[:40]},indent=2))
print('Near competing surfaces:',len(findings),'of',len(rays));print(json.dumps(findings[:3],indent=2))
