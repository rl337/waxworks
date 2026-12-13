"""Isolate native geometry/rasterization from optical and procedural shading."""
from pathlib import Path
import json,time
import numpy as np
from metal_scene import MetalScene
from scene_package import ScenePackage
out=Path('build/renders/metal-diagnostics');out.mkdir(parents=True,exist_ok=True)
backend=MetalScene(ScenePackage(Path('build/scenes/rain_cave')))
report={'buffer_upload':'byte-for-byte matched','frames':[]}
for mode,name in [(1,'material-ids'),(2,'base-colours'),(3,'opaque-shaded'),(0,'shaded-finite-check')]:
    backend.diagnostic=mode
    start=time.monotonic();image=backend.render(0,16);image.save(out/(name+'.png'));a=np.asarray(image)
    row=dict(name=name,seconds=time.monotonic()-start,black_pixels=int(np.all(a[:,:,:3]==0,axis=2).sum()),nonfinite_marker_pixels=int(((a[:,:,0]>220)&(a[:,:,1]<10)&(a[:,:,2]>220)).sum()))
    report['frames'].append(row);print(row,flush=True)
(out/'report.json').write_text(json.dumps(report,indent=2))
