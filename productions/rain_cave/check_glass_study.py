"""Physical boundary and appearance-data checks for the local bottle study."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from glass_study import GlassStudy, SHAPES

out=Path('build/scenes/rain_cave')
results={}
for name,params in SHAPES.items():
    model=GlassStudy(**params)
    point=lambda h,r: np.array([h-model.axis_offset,r,model.radius])
    # Empty bore, solid lip, outer air, solid base, open mouth.
    assert model.field(point(model.height-.003,0))>0
    assert model.field(point(model.height-.003,.011))<0
    assert model.field(point(model.height-.003,.016))>0
    assert model.field(point(.002,0))<0
    assert model.field(point(model.height+.001,0))>0
    # Optical surface normal faces away from material at both wall interfaces.
    n=model.normal(point(.06,model.radius))
    assert n[1]>.999
    n=model.normal(point(.06,model.radius-model.wall))
    assert n[1]<-.999
    # Finite geometry through finish, including high curvature joins.
    h=np.linspace(0,model.height,500)
    grid=np.stack([h-model.axis_offset,np.full_like(h,.013),np.full_like(h,model.radius)],axis=-1)
    assert np.isfinite(model.field(grid)).all()
    images={c:np.asarray(Image.open(out/f'glass-caustics-{name}-{c}.png')).astype(float) for c in ['brown','green','clear']}
    energies={c:float(im.sum()) for c,im in images.items()}
    assert energies['clear']>energies['brown'] and energies['clear']>energies['green']
    assert images['brown'][...,0].sum()>images['brown'][...,2].sum()
    assert images['green'][...,1].sum()>images['green'][...,0].sum()
    results[name]={'boundaries':'passed','normals':'passed','transmitted_energy':energies}
(out/'glass-validation.json').write_text(json.dumps(results,indent=2))
print(json.dumps(results,indent=2))
