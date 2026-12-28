"""Behaviour checks for separately parameterized debris families."""
import json
from pathlib import Path
import numpy as np
from debris_particles import DebrisParticles,ParticleFamily,Eddy
class SteadyWind:
 def sample(self,p,t):return np.tile([.6,-.1],(len(p),1))
root=Path(__file__).parent
config=json.loads((root/'debris-effects.json').read_text());families=[ParticleFamily(**{**f,'count':8}) for f in config['families']]
eddy=Eddy((0,0,1),1,3)
a=eddy.sample(np.array([[.5,0,1],[-.5,0,1],[10,0,1]]),0)
assert a[0,1]>0 and a[1,1]<0 and np.linalg.norm(a[2])<1e-20
system=DebrisParticles(SteadyWind(),families,[eddy],seed=3,preroll=2)
a,_=system.simulate(2,24);b,_=system.simulate(2,24)
assert np.array_equal(a,b) and np.isfinite(a).all()
assert np.count_nonzero(a[0,:,2]>.05)>5
still,_=DebrisParticles(SteadyWind(),families,[],seed=3,preroll=2).simulate(2,24)
assert not np.allclose(a[:,:,:3],still[:,:,:3])
# Dust has strong air coupling and slow settling; fragments settle more strongly.
assert families[2].drag>families[0].drag>families[1].drag
assert families[1].gravity>families[0].gravity>families[2].gravity
out=Path('build/scenes/rain_cave');meta=json.loads((out/'debris-motion.json').read_text());frames=np.fromfile(out/'debris-motion.bin',dtype='<f4').reshape(meta['frames'],meta['count'],8)
assert np.isfinite(frames).all() and frames.shape==(12961,360,8)
assert set(p['kind'] for p in meta['particles'])=={'leaf','fragment','dust'}
assert np.count_nonzero(frames[0,:,2]>.05)>100
print('Passed: deterministic replay, active opening, circulating local eddy, distinct family responses, finite 216-second cache.')
for kind in ['leaf','fragment','dust']:
 ids=[i for i,p in enumerate(meta['particles']) if p['kind']==kind]
 print(kind,len(ids),'opening airborne',int((frames[0,ids,2]>.05).sum()),'mean opening height',round(float(frames[0,ids,2].mean()),3))

assert meta['fps']==60
for first in range(0,len(frames)-1,500):
 segment=frames[first:first+501];delta=np.diff(segment[:,:,:3],axis=0);same=segment[1:,:,6]==segment[:-1,:,6]
 assert np.linalg.norm(delta,axis=2)[same].max()<.07
for p in meta['particles']:
 m=p['mesh'];assert np.isfinite(m['vertices']).all() and np.isfinite(m['normals']).all()
 assert max(max(f) for f in m['triangles'])<len(m['vertices'])
 if p['kind']=='leaf':assert len(m['triangles'])>40 and np.ptp(np.array(m['vertices'])[:,2])>.001
print('Passed: 60 Hz motion cache, bounded inter-frame travel and detailed curled leaf meshes.')
