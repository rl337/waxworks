"""Explicit mesh/material inspection renders. CPU raster; fixed light and camera.
Not production Metal, not calibrated weathering, no structural damage simulation.
"""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw
from study import Exposure, Timber, BareSteel, GalvanizedSteel

OUT=Path('build/scenes/rain_cave/aging/components');OUT.mkdir(parents=True,exist_ok=True)
W,H=800,560

def grid_mesh(rows):
    v=np.array(rows);faces=[]
    for j in range(len(v)-1):
        for i in range(len(v[0])-1):
            a=j*len(v[0])+i;b=a+len(v[0]);faces.extend([(a,a+1,b),(a+1,b+1,b)])
    return v.reshape(-1,3),np.array(faces)

def plank(exposure=None):
    e=exposure or Exposure(0)
    damage=Timber().response(e)['checks']
    bevel=.003+.005*damage
    cross=[(-.12,-.02),(-.12,.02-bevel),(-.12+bevel,.02),(.12-bevel,.02),(.12,.02-bevel),(.12,-.02)]
    vertices=[];faces=[]
    # Top surface has explicit narrow V-shaped drying checks; no texture-only cracks.
    crack_y=[-.071,-.019,.054]
    ys=sorted(set(np.linspace(-.12+bevel,.12-bevel,13).tolist()+[y+d for y in crack_y for d in [-.0025,0,.0025]]))
    xs=np.linspace(-.55,.55,19)
    rows=[]
    for x in xs:
        row=[]
        for y in ys:
            groove=0.
            for j,cy in enumerate(crack_y):
                envelope=max(0.,1-((x-[-.2,.13,-.05][j])/[.23,.32,.4][j])**2)**2
                groove=max(groove,max(0.,1-abs(y-cy)/.0025)*envelope*.009*damage)
            row.append((x,y,.02-groove))
        rows.append(row)
    v,f=grid_mesh(rows);vertices=v.tolist();faces=f.tolist()
    # Join top perimeter to chamfer, sides and underside.
    for i in [0,1,3,4,5]:
        a=cross[i];b=cross[(i+1)%6];base=len(vertices)
        vertices += [(-.55,*a),(.55,*a),(.55,*b),(-.55,*b)]
        faces += [(base,base+1,base+2),(base,base+2,base+3)]
    for x in [-.55,.55]:
        start=len(vertices);vertices += [(x,0,0)]+[(x,*q) for q in cross]
        faces += [(start,start+1+i,start+1+(i+1)%6) for i in range(6)]
    v=np.array(vertices)
    # Stable member variation; artistic distortion limits, not engineering estimates.
    rng=np.random.default_rng(e.seed);bow,twist=rng.uniform(-1,1,2)
    x,y=v[:,0].copy(),v[:,1].copy()
    v[:,2]+=damage*(.006*(y/.12)**2+.007*bow*(1-(x/.55)**2)+.005*twist*(x/.55)*(y/.12))
    return v,np.array(faces)

def tube():
    # Hollow 48.3 mm OD scaffold tube; short segment for material review.
    a=np.linspace(0,2*np.pi,97)
    profile=[(-.43,.02415),(.43,.02415),(.43,.02095),(-.43,.02095),(-.43,.02415)]
    return grid_mesh([[(x,r*np.cos(t),r*np.sin(t)) for t in a] for x,r in profile])

def roof():
    x=np.linspace(-.52,.52,5);y=np.linspace(-.25,.25,181)
    return grid_mesh([[(xx,yy,.014*np.cos(yy*2*np.pi/.076)) for yy in y] for xx in x])

def noise(p):
    # Continuous world-space multiscale field; stable across age and view.
    x,y,z=np.moveaxis(p,-1,0)
    return np.clip(.5+.22*np.sin(x*63+y*113+z*31)*np.sin(y*71-x*41)+.14*np.sin(x*197+y*53)*np.sin(y*231+z*75),0,1)

def render(kind,mesh,e):
    v,faces=plank(e) if kind=='plank' else mesh;v=v.copy()
    material={'plank':Timber(),'tube':BareSteel(),'roof':GalvanizedSteel()}[kind]
    response=material.response(e)
    # Tiny deterministic cupping deformation, no missing parts or moved anchors.
    if kind=='plank':assert np.isfinite(v).all()
    forward=np.array([-.6,1.,-.8]);forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    rotation=np.array([right,up,-forward]);p=v@rotation.T
    scale=620.;screen=np.column_stack([W/2+p[:,0]*scale,H/2-p[:,1]*scale])
    canvas=np.full((H,W,3),[.075,.088,.095]);depth=np.full((H,W),-np.inf)
    # Soft contact cue only; deliberately not a ray-traced shadow.
    yy,xx=np.mgrid[:H,:W];shadow=np.exp(-((xx-W/2)/270)**2-((yy-H*.68)/36)**2)*.03
    canvas-=shadow[...,None]
    light=np.array([-.4,-.6,1.]);light/=np.linalg.norm(light)
    for face in faces:
        a,b,c=screen[face];lo=np.maximum(np.floor(np.min([a,b,c],axis=0)).astype(int),0);hi=np.minimum(np.ceil(np.max([a,b,c],axis=0)).astype(int),[W-1,H-1])
        if np.any(hi<lo):continue
        den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-9:continue
        yy,xx=np.mgrid[lo[1]:hi[1]+1,lo[0]:hi[0]+1];xx=xx+.5;yy=yy+.5
        u=((b[1]-c[1])*(xx-c[0])+(c[0]-b[0])*(yy-c[1]))/den
        w=((c[1]-a[1])*(xx-c[0])+(a[0]-c[0])*(yy-c[1]))/den;t=1-u-w
        z=u*p[face[0],2]+w*p[face[1],2]+t*p[face[2],2]
        region=depth[lo[1]:hi[1]+1,lo[0]:hi[0]+1];mask=(u>=0)&(w>=0)&(t>=0)&(z>region)
        if not mask.any():continue
        pos=u[...,None]*v[face[0]]+w[...,None]*v[face[1]]+t[...,None]*v[face[2]]
        n=np.cross(v[face[1]]-v[face[0]],v[face[2]]-v[face[0]]);n/=max(np.linalg.norm(n),1e-12)
        if np.dot(n,-forward)<0:n=-n
        rough=.7;field=noise(pos)
        if kind=='plank':
            fade=response['fade'];base=np.array([.40,.23,.10])*(1-fade)+np.array([.29,.30,.27])*fade
            grain=.80+.20*np.sin(pos[...,1]*650+np.sin(pos[...,0]*15)*3)
            checks=(np.sin(pos[...,1]*420+np.sin(pos[...,0]*11))>.985)&(field>.55)
            albedo=base*grain[...,None]*(1-checks[...,None]*response['checks']*.7)
        else:
            rust=np.clip((response['rust']-field)*5,0,1)
            base=np.array([.36,.41,.44])*(1-response['fade']*.30)
            albedo=base*(1-rust[...,None])+np.array([.27,.085,.025])*rust[...,None]
            rough=.25+.5*rust
        albedo*=1-.22*e.current_wetness
        halfvec=light-forward;halfvec/=np.linalg.norm(halfvec)
        spec=max(np.dot(n,halfvec),0)**(12+60*(1-np.asarray(rough)))*( .12+.5*e.current_wetness)
        colour=albedo*(.28+.85*max(0,np.dot(n,light)))+np.asarray(spec)[...,None]
        rgb=canvas[lo[1]:hi[1]+1,lo[0]:hi[0]+1];rgb[mask]=colour[mask];region[mask]=z[mask]
    image=Image.fromarray(np.uint8(np.clip(canvas,0,1)**(1/2.2)*255))
    return image.resize((400,280),Image.Resampling.LANCZOS),response

def build():
    models={'plank':plank(),'tube':tube(),'roof':roof()};records=[]
    for kind,(v,f) in models.items():
        assert np.isfinite(v).all() and f.min()>=0 and f.max()<len(v)
        (OUT/(kind+'.json')).write_text(json.dumps({'vertices_m':v.tolist(),'triangles':f.tolist()}))
    html=['<meta charset="utf-8"><title>Scaffold component aging</title><style>body{font:16px system-ui;background:#20272a;color:#eee;margin:24px}table{border-spacing:8px}img{width:310px}a{color:#edbe81}th{text-align:left}</style><h1>Scaffold components · fixed-light aging study</h1><p>Explicit meshes, world-space material masks, identical camera and lighting. CPU inspection render; approximate highlights/contact shading. Ages are artistic presets, not measured deterioration rates.</p><a href="../">Earlier swatches</a>']
    for shelter,wet,label in [(0,0,'Exposed / dry'),(.8,0,'Sheltered / dry'),(0,1,'Exposed / wet')]:
        html.append('<h2>'+label+'</h2><table><tr><th>Component</th>'+''.join(f'<th>{m} months</th>' for m in [0,6,24,120,240])+'</tr>')
        for kind,mesh in models.items():
            html.append('<tr><th>'+kind+'</th>')
            for months in [0,6,24,120,240]:
                e=Exposure(months,shelter=shelter,current_wetness=wet,coating_integrity=.85 if kind=='roof' else 0)
                im,r=render(kind,mesh,e);
                if kind=='plank':
                    av,af=plank(e);(OUT/f'plank-{months}-{shelter}-{wet}.json').write_text(json.dumps({'vertices_m':av.tolist(),'triangles':af.tolist()}))
                name=f'{kind}-{months}-{shelter}-{wet}.png';im.save(OUT/name)
                html.append(f'<td><img src="{name}" alt="{kind} {months} months {label}"></td>');records.append(dict(component=kind,months=months,shelter=shelter,wetness=wet,response=r))
            html.append('</tr>')
        html.append('</table>')
    (OUT/'index.html').write_text(''.join(html));(OUT/'report.json').write_text(json.dumps(records,indent=2));print('45 component renders; finite mesh checks passed')
if __name__=='__main__':build()
