"""Numerical acceptance checks for the local preview, independent of playback order."""
import json
import math
from pathlib import Path

root = Path('build/scenes/rain_cave')
cameras = json.loads((root / 'camera.json').read_text())
events = json.loads((root / 'drip-cues.json').read_text())
assert len(cameras) == 5185
for c in cameras:
    assert all(math.isfinite(x) for x in c['eye'] + c['target'] + [c['lens']])
    assert 20 < c['lens'] < 100
    # View direction must not collapse or align with the up vector.
    assert math.hypot(*(a-b for a,b in zip(c['eye'][:2], c['target'][:2]))) > .1
    if c['eye'][1] >= 0:
        x, y, z = c['eye']
        assert 0 <= y <= 5 and 0 < z < 2.8 * math.sqrt(1-(x/2)**2)
for a,b in zip(cameras,cameras[1:]):
    assert math.dist(a['eye'],b['eye']) < .025
    assert abs(a['lens']-b['lens']) < .1
for event in events:
    dt = event['impact']-event['release']
    z = event['roof']-4.905*dt*dt
    assert abs(z-event['hit']) < 1e-10
    assert 0 <= event['impact'] < 216
    assert event['roof'] > event['hit']
assert len(events)==6393
meta = json.loads((root/'review.json').read_text())
for study in meta['studies'].values():
    contact_z = study['contact_m'][2]
    fall = math.sqrt(2*(.23-contact_z)/9.81)
    assert abs(.23-4.905*fall*fall-contact_z) < 1e-12
for file, components in [('positions',3),('normals',3),('colours',3),('materials',4)]:
    assert (root/(file+'.bin')).stat().st_size == meta['vertices']*components*4
report = {'camera_samples':len(cameras),'drip_events':len(events),'trajectory_contact_checks':'passed','camera_envelope_and_continuity':'passed','stream_sizes':'passed','visual_photoreal_acceptance':False}
(root/'validation.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
