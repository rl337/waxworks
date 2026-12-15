"""Bounded NumPy raster composition of authored meshes for documentation artwork.

Explicit offline inspection renderer: smooth lighting and approximate transmission,
not the native Metal optical renderer. No browser capture or remote dependencies.
"""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
import json
import argparse
import math
from pathlib import Path
from time import perf_counter
import numpy as np
from PIL import Image

from waxworks.actions.frames import FrameActions
from waxworks.di import ProjectConfigs, build_injector
from waxworks.production.checkpoints import file_digest
from waxworks.production.frame_scene import FrameScene

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--reuse-photons',action='store_true',help='Explicitly reuse the existing unchanged lamp/bottle photon bake')
parser.add_argument('--output', type=Path, help='Write verified frames to a fresh job directory')
parser.add_argument('--selected-frames',dest='frames', type=int, nargs='+', default=[0])
parser.add_argument('--benchmark', action='store_true')
args=parser.parse_args()
if args.frames != [0]:
    parser.error("First Light is a still at frame 0")
if args.benchmark and not args.output:
    parser.error("Measured renders need a fresh output directory")
start=perf_counter()
inputs=Path("build/scenes/001_tasklight")
for filename, script in [("masthead-data.js","build_masthead.py"),
                         ("optical-data.js","build_optical_preview.py")]:
    if not (inputs/filename).is_file():
        raise FileNotFoundError(f"Prepare First Light with build_scene.py and {script} before rendering")
source=(inputs/"masthead-data.js").read_text()
data=json.loads(source.split('=',1)[1].rstrip(';'))
from tasklight_scene import LampPose, LampCord, TaskLamp, scene_meshes
from build_scene import _documents
pose=LampPose(shoulder_deg=-65,elbow_deg=145,shade_deg=58,yaw_deg=-25.7,lit=True)
posed=scene_meshes(pose=pose)
class RearCord(LampCord):
    def curves(self):
        socket=super().curves()[0][0]
        # Pre-composition coordinates; final lamp translation is (.35,-.28,0).
        z=self.tabletop_m+.004; x=socket[0]; edge=.37465+.28
        return ((socket,(x,socket[1]+.06,socket[2]),(x,.32,z),(x,.42,z)),
                ((x,.42,z),(x,.52,z),(x,edge-.04,z),(x,edge,z)),
                ((x,edge,z),(x,edge+.025,z),(x,edge+.025,z-.04),(x,edge+.025,z-.10)),
                ((x,edge+.025,z-.10),(x,edge+.025,z-.25),(x+.02,edge+.025,z-.4),(x+.02,edge+.025,z-.55)))
posed['cord']=RearCord(lamp_pose=pose).mesh()
for m in posed['cord']:m.name='cord_'+m.name
bulb=np.array(TaskLamp(pose).emitter()[0])+[0,-.18,.7493]
opt=json.loads(Path('build/scenes/001_tasklight/optical-data.js').read_text().split('=',1)[1].rstrip(';'))
opt['label'][3]-=.7
opt['cap_offset']=[.0425,-.0225,-opt['bottle_height']+.009]
opt['light']=(bulb-[.27,-.31,.7493]).tolist()
# Reuse the optical study's numerical photon tracing, without a browser or GL.
import subprocess
js=(Path(__file__).resolve().parent/'optical.js').read_text()
core=js[js.index('const P='):js.index('const profileCode=')]
runner='const fs=require("fs");const optical='+json.dumps(opt)+';const status={};const requestAnimationFrame=f=>setImmediate(f);\n'+core+'\nphotons(optical.light,true,true).then(r=>fs.writeFileSync("build/scenes/001_tasklight/masthead-photons.json",JSON.stringify({...r,pixels:Array.from(r.pixels),capPixels:Array.from(r.capPixels)})));'
if not args.reuse_photons or not (inputs/"masthead-photons.json").is_file():
    Path('build/scenes/001_tasklight/masthead-photons.cjs').write_text(runner)
    subprocess.run(['node','build/scenes/001_tasklight/masthead-photons.cjs'],check=True,timeout=100)
flux=json.loads(Path('build/scenes/001_tasklight/masthead-photons.json').read_text())
print('Photon deposits:',flux['deposits'],'cap:',flux['capDeposits'])
floor_flux=np.asarray(flux['pixels']).reshape(384,384,4)[...,:3]/255
cap_flux=np.asarray(flux['capPixels']).reshape(64,64,4)[...,:3]/255
start=perf_counter()
data['rest']['meshes']=[m for m in data['rest']['meshes'] if not m['name'].startswith(('lamp_','cord_'))]+_documents({k:posed[k] for k in ('lamp','cord')},data['look'])['meshes']
from masthead_tin import documents
tin_meshes,tin_materials=documents()
data['rest']['meshes'].extend(tin_meshes)
data['look']['shaders'].extend(tin_materials)
def render_frame(frame):
    """Rasterise the authored still, including projection, shading and final resize.

    Both publication and timed runs start from the same prepared scene and
    photon maps. Allocate a fresh depth buffer and colour image on every call.
    """
    if frame != 0:
        raise ValueError("First Light is a still")
    start=perf_counter()
    W,H=3200,800
    # Perspective puts the physically small bottle in the foreground, with lamp behind.
    eye=np.array([.55,-1.2,.90]);target=np.array([.55,0,.90]);focal=1800.
    forward=target-eye;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    rotation=np.array([right,up,-forward])
    yy,xx=np.mgrid[:H,:W]
    bg=np.zeros((H,W,3),dtype=np.float32)
    factor=(xx/W*.5+yy/H*.5)[...,None]
    bg[:]=np.array([.010,.018,.025])*(1-factor)+np.array([.035,.047,.055])*factor
    image=bg.copy();depth=np.full((H,W),np.inf,dtype=np.float32)
    materials={m['material_name']:m for m in data['look']['shaders']}
    albedo_pixels={name:np.asarray(m['baked_albedo']['pixels'],dtype=np.float32).reshape(m['baked_albedo']['size'],m['baked_albedo']['size'],3)/255 for name,m in materials.items() if m.get('baked_albedo')}
    light=np.array([-.4,-.4,1.]);light/=np.linalg.norm(light)
    parts=[]
    for mesh in data['rest']['meshes']:
        v=np.asarray(mesh['vertices'],dtype=float).copy()
        if mesh['name'].startswith('desk_'):v[:,0]*=1.8
        # Bottle and cap are brought toward camera as a composed still-life arrangement.
        if mesh['name'].startswith('bottle_'):
            centre=np.array([.12,-.04]);xy=v[:,:2]-centre;a=-.7
            v[:,:2]=xy@np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])+centre
            v+=np.array([.15,-.27,0])
        if mesh['name'].startswith(('lamp_', 'cord_')):v+=np.array([.35,-.28,0])
        if mesh['name'].startswith('cap_'):v+=np.array([.1275,-.2675,0])
        f=np.asarray(mesh['triangles'],dtype=int)
        faceN=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
        normals=np.zeros_like(v)
        for j in range(3):np.add.at(normals,f[:,j],faceN)
        normals/=np.maximum(np.linalg.norm(normals,axis=1)[:,None],1e-12)
        view=(v-eye)@rotation.T;z=-view[:,2]
        projected=np.stack([W/2+focal*view[:,0]/z,H*.34-focal*view[:,1]/z],axis=1)
        mat=materials[mesh['role']];p=mat['parameters']
        for i,face in enumerate(f):
            if np.min(z[face])<=.02:continue
            parts.append((p.get('transmission',0)>0,float(np.mean(z[face])),projected[face],z[face],normals[face],mat,np.asarray(mesh['uvs'][i*3:i*3+3]),v[face]))
    parts.sort(key=lambda t:(t[0],-t[1]))
    for index,(_,distance,pts,z,n,mat,uv,world) in enumerate(parts):
        if index%1000==0 and perf_counter()-start>180:raise RuntimeError('Masthead exceeded 180 second budget')
        x0=max(0,int(np.floor(pts[:,0].min())));x1=min(W,int(np.ceil(pts[:,0].max()))+1)
        y0=max(0,int(np.floor(pts[:,1].min())));y1=min(H,int(np.ceil(pts[:,1].max()))+1)
        if x0>=x1 or y0>=y1:continue
        a,b,c=pts;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-8:continue
        y,x=np.mgrid[y0:y1,x0:x1];x=x+.5;y=y+.5
        u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den
        v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
        w=np.stack([u,v,1-u-v],axis=-1)
        inv=w/z;d=1/np.sum(inv,axis=-1);weights=inv*d[...,None]
        mask=(np.min(w,axis=-1)>=-1e-7)&(d<depth[y0:y1,x0:x1])
        if not mask.any():continue
        N=weights@n;N/=np.maximum(np.linalg.norm(N,axis=-1)[...,None],1e-9)
        p=mat['parameters'];base=np.array([p['base_r'],p['base_g'],p['base_b']])
        if mat.get('baked_albedo'):
            tex=mat['baked_albedo'];pixels=albedo_pixels[mat['material_name']]
            coords=np.clip(weights@uv,0,.99999)*tex['size'];base=pixels[coords[...,1].astype(int),coords[...,0].astype(int)]**2.2
        q=weights@world
        ld=bulb-q;dist=np.linalg.norm(ld,axis=-1);ld/=np.maximum(dist[...,None],1e-9)
        aim=np.array([.27,-.31,.85])-bulb;aim/=np.linalg.norm(aim)
        cone=np.clip(((-ld)@aim-.75)/.20,0,1)
        direct=np.maximum(0,np.sum(N*ld,axis=-1))*cone*.12/np.maximum(dist*dist,.01)
        diffuse=.20+.45*np.abs(N@light)+direct
        facing=np.abs(N@(-forward));f0=((p['ior']-1)/(p['ior']+1))**2
        fresnel=f0+(1-f0)*(1-facing)**5
        half=light-forward;half/=np.linalg.norm(half)
        spec=np.maximum(0,N@half)**max(2,2/max(.045,p['roughness'])**2-2)
        color=base*diffuse[...,None]*(1-p['metallic']*.45)+(f0*(1-p['metallic'])+base*p['metallic'])*spec[...,None]*1.7
        if mat['material_name']=='tin_metal':
            grain=.83+.08*np.sin(q[...,2]*2300)+.06*np.sin(q[...,0]*1700+q[...,2]*190)
            tarnish=np.clip(np.sin(q[...,0]*137+q[...,1]*91)*np.sin(q[...,2]*177)-.35,0,1)
            color*=grain[...,None];color=color*(1-tarnish[...,None]*.4)+np.array([.10,.045,.015])*tarnish[...,None]*.2
        if mat['material_name']=='laminate':
            q=weights@world
            shade=np.ones(q.shape[:2])
            for cx,cy,r in ((.162,-.245,.052),(.27,-.31,.040),(.3125,-.3325,.019),(-.15,-.12,.10)):
                dist=((q[...,0]-cx)/r)**2+((q[...,1]-cy)/r)**2
                shade*=1-.55*np.exp(-dist*1.4)
            color*=shade[...,None]
        if mat['material_name']=='laminate':
            ij=np.floor(((q[...,:2]-[.27,-.31])/.96+.5)*384).astype(int)
            valid=(np.abs(N[...,2])>.9)&(np.abs(q[...,2]-.7493)<.005)&(ij[...,0]>=0)&(ij[...,0]<384)&(ij[...,1]>=0)&(ij[...,1]<384)
            ij=np.clip(ij,0,383);color+=floor_flux[ij[...,1],ij[...,0]]*valid[...,None]*2.5
        if mat['material_name']=='rubber':
            cq=q-[.3125,-.3325,.7493];r=opt['cap'][0];lo=.0;hi=.0121
            top=np.abs(N[...,2])>.5
            u=np.where(top,cq[...,0]/(2*r)+.5,(np.arctan2(cq[...,1],cq[...,0])+math.pi)/(2*math.pi))
            v=np.where(top,(cq[...,1]/(2*r)+.5)*.5,.5+.5*cq[...,2]/hi)
            ix=np.clip((u*64).astype(int),0,63);iy=np.clip((v*64).astype(int),0,63)
            iscap=(np.linalg.norm(cq[...,:2],axis=-1)<r+.002)&(cq[...,2]>=-.001)&(cq[...,2]<=.014)
            color+=cap_flux[iy,ix]*iscap[...,None]*.6
        if mat['material_name']=='bulb_on':color=np.broadcast_to(np.array([5.,3.8,2.4]),color.shape).copy()
        color=color/(1+color*.45)
        alpha=1-p.get('transmission',0)*(1-fresnel)
        # Slightly stronger glass edge definition for a static inspection still.
        patch=image[y0:y1,x0:x1];composite=color*alpha[...,None]+patch*(1-alpha[...,None]);patch[mask]=composite[mask]
        if p.get('transmission',0)==0:depth[y0:y1,x0:x1][mask]=d[mask]
    result=Image.fromarray(np.uint8(np.clip(image,0,1)**(1/2.2)*255))
    return result.resize((1600,400),Image.Resampling.LANCZOS)


def validate(path):
    with Image.open(path) as image:
        image.load()
        if image.size != (1600,400) or image.mode != "RGB":
            raise ValueError("Invalid First Light frame")


if args.output:
    graph=build_injector().inject(ProjectConfigs).injector("first-light")
    identity=dict(project="first-light", renderer="numpy", width=1600,height=400,
        sources={p.name:file_digest(p) for p in [Path(__file__),inputs/"masthead-data.js",
            inputs/"optical-data.js",inputs/"masthead-photons.json"]})
    scene=FrameScene(identity,1,validate,{"selected":render_frame},"selected")
    rows=graph.inject(FrameActions).render(args.output/"timeline",scene,args.frames,
                                           benchmark=args.benchmark)
    if len({row["pixel_sha256"] for row in rows}) != 1:
        raise RuntimeError("First Light repeated renders differ")
else:
    out=Path("docs/sphinx/_static/brand/masthead-scene001-v1.png")
    out.parent.mkdir(parents=True,exist_ok=True)
    render_frame(0).save(out,optimize=True)
    print(out,round(perf_counter()-start,2),"seconds")
