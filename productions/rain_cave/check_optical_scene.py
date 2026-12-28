"""Compare GPU BVH layout traversal against independent brute-force intersections."""
import json
from pathlib import Path
import numpy as np
p=Path('build/scenes/rain_cave');meta=json.loads((p/'optical-scene.json').read_text())
nodes=np.fromfile(p/'optical-nodes.bin',np.float32).reshape(-1,4)[:meta['node_count']*3].reshape(-1,3,4)
tri=np.fromfile(p/'optical-triangles.bin',np.float32).reshape(-1,4)[:meta['triangle_count']*7].reshape(-1,7,4)
a=tri[:,0,:3];e1=tri[:,1,:3]-a;e2=tri[:,2,:3]-a

def intersections(ro,rd):
 h=np.cross(rd,e2);det=np.einsum('ij,ij->i',e1,h);safe=np.where(abs(det)>1e-12,det,1.)
 s=ro-a;u=np.einsum('ij,ij->i',s,h)/safe;q=np.cross(s,e1);v=q@rd/safe;t=np.einsum('ij,ij->i',e2,q)/safe
 return np.where((abs(det)>1e-12)&(u>=0)&(v>=0)&(u+v<=1)&(t>.000002),t,np.inf)

rng=np.random.default_rng(834);multi=0;max_visits=0
for _ in range(64):
 ro=np.array([-1.1,-1.6,.95]);target=np.array([rng.uniform(-1.7,-.55),rng.uniform(.79,1.16),rng.uniform(.5,.8)])
 rd=target-ro;rd/=np.linalg.norm(rd);distances=intersections(ro,rd)
 nearest=np.inf;node=0;visits=0
 while node<len(nodes):
  visits+=1;lo,hi,info=nodes[node];near=(lo[:3]-1e-6-ro)/rd;far=(hi[:3]+1e-6-ro)/rd
  hit=max(0.,np.minimum(near,far).max())<=min(nearest,np.maximum(near,far).min())
  if not hit:node=int(lo[3]);continue
  if hi[3]<0:node+=1;continue
  first=int(hi[3]);count=int(info[0]);nearest=min(nearest,distances[first:first+count].min());node=int(lo[3])
 assert np.isclose(nearest,distances.min(),rtol=1e-6) or np.isinf(nearest) and np.isinf(distances.min())
 max_visits=max(max_visits,visits)
 order=np.argsort(distances);ids={int(tri[i,1,3]) for i in order if np.isfinite(distances[i]) and tri[i,0,3]>0}
 multi+=len(ids)>1
assert multi>0
assert max_visits<1024
print(f'64 BVH/brute-force rays agree; {multi} cross multiple glass meshes; max {max_visits} nodes visited')
