"""Local scene outcome checks, including score preservation and causal wetness."""
import json,math,wave
from pathlib import Path
import numpy as np
from weather import Weather
root=Path('build/scenes/rain_cave')
events=json.loads((root/'drip-cues.json').read_text())
original=json.loads((Path(__file__).parent/'handoff-v4/animation-timeline.json').read_text())
byid={e['id']:e for e in events}
for e in original['impacts']:
 new=byid[e['id']]
 assert new['impactFrame']==e['impactFrame']
 assert new['anchor'].startswith('deck_')
 assert abs(new['release']+math.sqrt(2*(new['roof']-new['hit'])/9.81)-new['impact'])<1e-10
weather=Weather(events)
assert weather.sample(0)['wetness']==0
assert weather.sample(216)['wetness']>.1
assert weather.sample(148)['wetness']>weather.sample(12)['wetness']
assert weather.sample(84)==Weather(list(reversed(events))).sample(84)
for name in ['positions','normals','colours','materials']:
 a=np.fromfile(root/(name+'.bin'),dtype='<f4');assert np.isfinite(a).all()
with wave.open(str(root/'listen.wav')) as f:
 assert f.getframerate()==48000 and f.getnframes()==216*48000
cameras=json.loads((root/'camera.json').read_text())
assert all(c['focus_distance_m']>.1 and c['aperture_f_number']>0 for c in cameras)
report=dict(impact_samples_preserved=len(original['impacts']),mesh_anchored_releases='passed',causal_wetness='passed',audio_duration_and_rate='passed',finite_streams='passed',visual_acceptance=False)
(root/'environment-validation.json').write_text(json.dumps(report,indent=2));print(report)
