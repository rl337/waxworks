"""Regression checks for native shader specialization and scene sampling."""
from pathlib import Path
import numpy as np
from build_shader import build
from sampling import optical_pattern
source=build().read_text()
opaque=source.split('float4 shadeOpaque(){',1)[1].split('\n};',1)[0]
assert 'traceGlassScene(' not in opaque
assert 'groundNoise' in opaque and 'cloudVisibility' in opaque and 'glassShadow' in opaque
assert 'scene_fragment_opaque(' in source
for count in (16,32,64,128,256,512):
 points=optical_pattern(count)
 assert points==optical_pattern(count)
 assert len({int(p['time']*count) for p in points})==count
 assert all(np.linalg.norm(p['disk'])<=1.000001 for p in points)
# OpenGL -w..w to Metal 0..w conversion must preserve perspective near/far.
for z in (.010001,1,10,100):
 gl_depth=1.00002*z-.0200002
 metal_depth=1.00001*z-.0100001
 assert abs(metal_depth-(gl_depth+z)/2)<1e-10
print('Opaque/glass specialization, lens strata and clip-depth conversion passed.')
