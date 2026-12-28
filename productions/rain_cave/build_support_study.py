"""Dimension/reference study using the same authored meshes as the shot."""
from pathlib import Path
import json,math
import numpy as np
from PIL import Image,ImageDraw
from support_props import ConcreteBlock,WoodenPlank
out=Path('build/scenes/rain_cave/supports');out.mkdir(parents=True,exist_ok=True)
def image(mesh,path):
 v=np.array(mesh.vertices);v-=(v.min(axis=0)+v.max(axis=0))/2
 eye=np.array([1.,-1.6,1.1]);f=-eye/np.linalg.norm(eye);r=np.cross(f,[0,0,1]);r/=np.linalg.norm(r);u=np.cross(r,f)
 xy=v@np.array([r,u]).T;scale=min(920/np.ptp(xy[:,0]),580/np.ptp(xy[:,1]));q=xy*scale;q[:,0]+=520;q[:,1]=340-q[:,1];depth=v@f
 canvas=np.full((680,1040,3),(35,42,46),dtype=np.uint8);zbuffer=np.full((680,1040),np.inf)
 light=np.array([-.4,-.7,1.]);light/=np.linalg.norm(light)
 for face in mesh.triangles:
  a,b,c=v[list(face)];n=np.cross(b-a,c-a);n/=max(1e-12,np.linalg.norm(n));n*=1 if n@eye>=0 else -1
  brightness=.30+.7*max(0,n@light);base=np.array([159,151,133] if mesh.role=='concrete' else [140,118,84]);rgb=np.uint8(np.clip(base*brightness,0,255))
  a,b,c=q[list(face)];lo=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),0);hi=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int),[1039,679])
  den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  if abs(den)<1e-9 or np.any(hi<lo):continue
  yy,xx=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];xx=xx+.5;yy=yy+.5
  u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
  w=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den
  z=u*depth[face[0]]+w*depth[face[1]]+(1-u-w)*depth[face[2]]
  region=zbuffer[lo[1]:hi[1]+1,lo[0]:hi[0]+1];mask=(u>=0)&(w>=0)&(u+w<=1)&(z<region)
  region[mask]=z[mask];canvas[lo[1]:hi[1]+1,lo[0]:hi[0]+1][mask]=rgb
 im=Image.fromarray(canvas)
 im.resize((520,340),Image.Resampling.LANCZOS).save(path)
parts=[]
for orientation in ['normal','side','upright']:
 m=ConcreteBlock().mesh('block',(0,0,0),orientation);image(m,out/f'{orientation}.png');parts.append(f'<figure><img src="{orientation}.png"><figcaption>Two-core block · {orientation}</figcaption></figure>')
m=WoodenPlank().mesh('plank',(0,0,0));image(m,out/'plank.png');parts.append('<figure><img src="plank.png"><figcaption>One cut 2 × 12 plank · 1.65 m length</figcaption></figure>')
(out/'index.html').write_text('''<meta charset="utf-8"><title>Support geometry study</title><style>body{background:#232a2e;color:#eee;font:17px system-ui;max-width:1100px;margin:30px auto}a{color:#ecc17b}section{display:flex;flex-wrap:wrap}figure{margin:10px}img{width:500px}td,th{padding:10px;text-align:left}</style><h1>Blocks and planks · dimension study</h1><p><a href="../">Return to the shot</a></p><table><tr><th>Object</th><th>Nominal section</th><th>Actual dimensions used</th></tr><tr><td>Two-core CMU</td><td>8 × 8 × 16 in</td><td>193.675 × 193.675 × 396.875 mm</td></tr><tr><td>Dressed plank</td><td>2 × 12 in</td><td>38.1 × 285.75 mm; cut to 1.65 m</td></tr></table><p>Reference-sized original meshes. Outer size and shell/web dimensions follow the Cromwell 8×8×16 regular-weight drawing: face shells 1 5/16 in (33.34 mm), end/centre webs 1 in (25.4 mm). Rounded core corners, 2 mm chamfers and recessed ends are reference-inspired; their unlabelled dimensions are artistic parameters. Hollow cores remain open in all orientations. Plank has explicit checks and modest weathering deformation. These flat-lit CPU inspections demonstrate geometry, not final material or lighting quality.</p><section>'''+''.join(parts)+'''</section><h2>Reference sources</h2><p><a href="https://d85bc6ea86296c327d7f-fc14fae93feb1cf1ff31873061ee8f7d.ssl.cf1.rackcdn.com/528/159/8x8x16.pdf">Cromwell Concrete — dimensioned US 8×8×16 regular-weight CMU</a></p><ul><li><a href="https://ernestmaier.com/cmu-shape-guide/">Ernest Maier — CMU shape guide and actual dimensions</a></li><li><a href="https://strengthinlumber.com/what-is-dimensional-framing-lumber/">West Fraser — dressed lumber dimensions</a></li></ul><p>Scene arrangement: 18 dinging bottles on one plank; four tins on three blocks (1–2–1); eight droning bottles on four blocks (1–3–3–1). Upright blocks carry one bottle, side-laid blocks up to three. All scored audio identities and impact sample times remain unchanged.</p>''')
print('Wrote support study:',out)
