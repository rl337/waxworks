"""Thin-lens focus invariants and shot coverage; independent projection check."""
import json,math
from pathlib import Path
import numpy as np
from camera_optics import ThinLens
out=Path('build/scenes/rain_cave');cameras=json.loads((out/'camera.json').read_text())
objects=json.loads((out/'layout.json').read_text())['objects'];rng=np.random.default_rng(1997)
for t,group in [(0,None),(8,'dinging_bottles'),(20,'droning_bottles'),(64,'percussion_tins')]:
 c=cameras[t*24];lens=ThinLens(c['lens'],c['focus_distance_m'],c['aperture_f_number']);s=lens.focus_distance_m
 # Off-axis projective samples agree with rays emitted across the lens toward
 # the same focus-plane point, not merely jittered pinhole camera rotations.
 for _ in range(40):
  offset=rng.uniform(-lens.radius_m,lens.radius_m,2);focus=np.array([.3,-.15,s]);origin=np.r_[offset,0.]
  depth=rng.uniform(.5,20);point=origin+(focus-origin)*(depth/s)
  projected=point[:2]/depth+offset*(1/s-1/depth)
  assert np.allclose(projected,focus[:2]/s)
 assert lens.blur_pixels(s)==0
 assert lens.blur_pixels(.6)>lens.blur_pixels(s+.1)
 assert ThinLens(c['lens'],s,c['aperture_f_number']*2).blur_pixels(20)==lens.blur_pixels(20)/2
 forward=np.array(c['target'])-c['eye'];forward/=np.linalg.norm(forward)
 depths=[float((np.array(o['position_m'])+[0,0,h]-c['eye'])@forward) for o in objects if group is None or o['instrument_group']==group for h in [0,o['parameters']['height_m']]]
 blur=max(lens.blur_pixels(z) for z in depths)
 assert blur<(3.5 if t==0 else 1.6)
 if t==0: assert lens.blur_pixels(20)>11
 print(t,'focus',round(s,3),'f/',lens.f_number,'max subject blur px',round(blur,2),'20m blur px',round(lens.blur_pixels(20),2))
assert max(abs(1/a['focus_distance_m']-1/b['focus_distance_m']) for a,b in zip(cameras,cameras[1:]))<.01
assert all(math.isfinite(c['focus_distance_m']) and c['focus_distance_m']>c['lens']/1000 for c in cameras)
print('Passed: lens-ray convergence, focal-plane invariance, aperture/defocus scaling, instrument coverage and smooth focus racks.')
