"""Reference geometry, support grouping, and immutable score-time checks."""
import json,math
from collections import Counter
from pathlib import Path
import numpy as np
from support_props import ConcreteBlock,WoodenPlank,top_height
out=Path('build/scenes/rain_cave');root=Path(__file__).parent
layout=json.loads((out/'layout.json').read_text())['objects']
groups={g:[o for o in layout if o['instrument_group']==g] for g in ['dinging_bottles','percussion_tins','droning_bottles']}
assert Counter(o['support_id'] for o in groups['dinging_bottles'])=={'bench_plank':18}
assert sorted(Counter(o['support_id'] for o in groups['percussion_tins']).values())==[1,1,2]
assert sorted(Counter(o['support_id'] for o in groups['droning_bottles']).values())==[1,1,3,3]
assert len({round(o['label_rotation_rad'],5) for o in layout})==30
for i,a in enumerate(layout):
 for b in layout[i+1:]:
  if a['support_id']!=b['support_id']:continue
  separation=math.dist(a['position_m'][:2],b['position_m'][:2])
  assert separation>(a['parameters']['diameter_m']+b['parameters']['diameter_m'])/2+.011
# The two three-bottle groups must occupy depth as well as width, not a row.
for support in ['wind_block_1','wind_block_2']:
 positions=[o['position_m'] for o in layout if o['support_id']==support]
 assert np.ptp([p[1] for p in positions])>.025
plank=WoodenPlank().mesh('bench_plank',(-1.10,.97,.396875))
for o in groups['dinging_bottles']:
 x,y,z=o['position_m'];r=o['parameters']['diameter_m']/2
 contacts=[top_height(plank,x+r*.92*math.cos(a),y+r*.92*math.sin(a)) for a in np.arange(24)*math.tau/24]
 assert abs(z-max(contacts))<1e-7
 assert z-min(contacts)<.006 # bounded local warping, no floating vessels
# Normal orientation: vertical rays through both core centres must see no solid.
m=ConcreteBlock().mesh('test',orientation='normal')
for x in [-.10,.10]:
 try:top_height(m,x,0)
 except ValueError:pass
 else:raise AssertionError('Core has been capped')
assert abs(top_height(m,0,0)-.193675)<1e-8
for orientation,height in [('side',.193675),('upright',.396875)]:
 v=np.array(ConcreteBlock().mesh('test',orientation=orientation).vertices)
 assert abs(np.ptp(v[:,2])-height)<.002
cues=json.loads((out/'drip-cues.json').read_text());timeline=json.loads((root/'handoff-v4/animation-timeline.json').read_text())
expected={e['id']:e['impactFrame'] for e in timeline['impacts']+timeline['groundRain']['events']}
assert {e['id']:e['impactFrame'] for e in cues}==expected
meta=json.loads((out/'optical-scene.json').read_text());assert meta['label_count']==30
print('Passed: open cores, actual sizes, 18 / 1–2–1 / 1–3–3–1 groups, plank contacts, 30 label rotations, unchanged score impacts.')
