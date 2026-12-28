"""Build an explicit temporary WebGL optical study from the authored bottle profile."""
import base64
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).parent))
from tasklight_scene import ScrewClosure, bottle_model, scene_look

from surface_label import ISSUES
root=Path(__file__).parent
out=Path('build/scenes/001_tasklight')
out.mkdir(parents=True,exist_ok=True)
mesh=bottle_model().mesh(24)[0]
profile=[]
for x,y,z in mesh.vertices:
    p=[round((x*x+y*y)**.5,9),round(z,9)]
    if not profile or p!=profile[-1]:
        profile.append(p)
model=bottle_model()
curves=[]
for lo,hi,*radii in model.radial_profile.spans:
    for inner in (False,True):
        curves.append([lo*model.height_m,hi*model.height_m,*[r*model.diameter_m/2-(model.wall_m if inner else 0) for r in radii],-1 if inner else 1,max(lo*model.height_m,model.wall_m*2 if inner else 0)])
# Only material base and lip planes remain planar; walls use continuous cubics.
light=scene_look().lights[0].bind()
position=[light[f'location_{a}_m']-v for a,v in zip('xyz',(.12,-.04,.7493))]
(out/'optical-data.js').write_text('const optical='+json.dumps({'liquid':model.liquid.parameters(model),'bottle_height':model.height_m,'label':[model.diameter_m/2+ISSUES.offset_m,ISSUES.bottom_m,ISSUES.bottom_m+ISSUES.height_m,ISSUES.angle_rad,ISSUES.width_m/(model.diameter_m/2)],'label_svg':'data:image/svg+xml;base64,'+base64.b64encode(ISSUES.artwork.path.read_bytes()).decode(),'profile':profile,'light':position,'curves':curves,'thread':[ScrewClosure().neck_radius_m,model.height_m-.008,.003,.00035,.00055,model.height_m*.94,model.height_m],'cap_offset':[.065,-.025,-model.height_m+.009],'cap':[ScrewClosure().neck_radius_m+.0022,model.height_m-.009,model.height_m+.0031]})+';')
for name in ('optical.html','optical.js'):
    (out/name).write_text((root/name).read_text())
print(out/'optical.html')
html=(root/'optical.html').read_text()
html=html.replace('<script src="optical-data.js"></script>', '<script>'+(out/'optical-data.js').read_text()+'</script>')
html=html.replace('<script src="optical.js"></script>', '<script>'+(root/'optical.js').read_text()+'</script>')
(out/'optical-standalone.html').write_text(html)
# Version dependencies so refresh cannot retain an older optical profile/shader.

page=(out/'optical.html').read_text()
for dependency in ('optical-data.js','optical.js'):
    version=hashlib.sha256((out/dependency).read_bytes()).hexdigest()[:12]
    page=page.replace('src="'+dependency+'"','src="'+dependency+'?v='+version+'"')
(out/'optical.html').write_text(page)
