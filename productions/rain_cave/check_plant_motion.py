"""Observable wind/rain motion and deterministic cache acceptance."""
from pathlib import Path
import tempfile
import numpy as np
from plant_motion import NoiseWind,PlantParticles

plants=[(0,0,0,.3,.9),(.1,0,0,.3,.9),(9,9,0,.5,.5)]
wind=NoiseWind()
assert np.linalg.norm(wind.sample(np.array([[0.,0,1],[.01,0,1]]),1)[0]-wind.sample(np.array([[0.,0,1],[.01,0,1]]),1)[1])<.01
rain=[dict(id='test-rain',anchor=None,x=.02,y=.01,roof=1.,hit=0.,release=0.,impact=.46)]
with tempfile.TemporaryDirectory() as tmp:
 out=Path(tmp)
 solver=PlantParticles(plants,NoiseWind(strength=0))
 solver.export(out,[],duration=2)
 still=(out/'plant-motion.bin').read_bytes()
 solver.export(out,rain,duration=2)
 struck=(out/'plant-motion.bin').read_bytes()
 assert struck!=still
 solver.export(out,rain,duration=2)
 assert struck==(out/'plant-motion.bin').read_bytes()
 contact=solver.contacts(rain)[0]
 assert 0<contact['time']<rain[0]['impact'] and contact['particle']==0
 assert not solver.contacts([{**rain[0],'anchor':'scored-vessel'}])
 solver=PlantParticles(plants,wind);solver.export(out,[],duration=2)
 moving=np.fromfile(out/'plant-motion.bin',dtype='uint8').reshape(-1,3,2)
 assert np.any(moving[0]!=moving[-1])
 assert abs(moving.astype(float)/255*1.8-.9).max()<=.86
print('Passed: coherent wind, rain impulse, deterministic replay, bounded bend, scored-hit preservation.')
