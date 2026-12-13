"""Lowbank peach tin from Rain Scene v1, composed on the evolving desk (metres, Z up)."""
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
from dataclasses import replace
from pathlib import Path
import io,math
import numpy as np
from PIL import Image
import resvg_py
from waxworks.assets.container_catalog import container_shapes
from waxworks.mesh_preview.container_mesh import build_container,Mesh

CENTRE=(.162,-.245,.7493)
LABEL=ProductionManager(ProductionWorkspace(repo_root())).dependency('first-light','production','riverbed-resonance','tins/lowbank.svg')

def documents():
    preset=next(s for s in container_shapes() if s.key=='tin_open_73_110')
    profile=[(0,.97),(.01,1),(.025,1),(.045,.97)]
    for i in range(5):
        z=.16+i*.66/4;profile.extend([(z-.018,.97),(z,.985),(z+.018,.97)])
    profile.extend([(.93,.97),(.965,.97),(.98,1),(1,1)])
    meshes=build_container(replace(preset,profile=tuple(profile)),parameters=dict(diameter_m=.099,height_m=.119,wall_m=.00022),segments=96)
    result=[]
    for m in meshes:
        m.name='peach_'+m.name;m.role='tin_metal';m.vertices=(np.asarray(m.vertices)+CENTRE).tolist()
        d=m.to_dict();d['uvs']=[[0,0]]*(len(m.triangles)*3);result.append(d)
    label=Mesh('peach_peeling_label','tin_paper');uv=[];cols=160;rows=18
    for j in range(rows+1):
        v=j/rows
        for i in range(cols+1):
            u=i/cols;angle=-math.pi/2+(u-1/6)*math.tau+.16
            # Lift a small upper corner; deterministic rough paper edges.
            peel=max(0,1-abs(u-.31)/.045)*max(0,(v-.65)/.35)**2
            radius=.04965+.004*peel
            edge=(.0005*math.sin(u*113)+.00025*math.sin(u*251))*(abs(2*v-1)**12)
            label.vertices.append((CENTRE[0]+radius*math.cos(angle),CENTRE[1]+radius*math.sin(angle),CENTRE[2]+.0119+v*.09282+edge))
            uv.append([u,1-v])
    for j in range(rows):
        for i in range(cols):
            a=j*(cols+1)+i;b=a+1;c=a+cols+1;d=c+1
            label.triangles.extend([(a,b,d),(a,d,c)])
    d=label.to_dict();d['uvs']=[uv[i] for f in label.triangles for i in f];result.append(d)
    # A few clinging beads, rather than a uniformly sweating surface.
    for k,(angle,z,r) in enumerate([(-1.9,.039,.0014),(-1.8,.103,.0011),(-1.1,.063,.0013)]):
        m=Mesh(f'peach_bead_{k}','tin_water');centre=np.array(CENTRE)+[.0502*math.cos(angle),.0502*math.sin(angle),z]
        for j in range(9):
            t=math.pi*j/8
            for i in range(12):
                p=math.tau*i/12;m.vertices.append((centre+r*np.array([math.sin(t)*math.cos(p),math.sin(t)*math.sin(p),1.25*math.cos(t)])).tolist())
        for j in range(8):
            for i in range(12):
                a=j*12+i;b=j*12+(i+1)%12;c=a+12;d=b+12;m.triangles.extend([(a,b,d),(a,d,c)])
        d=m.to_dict();d['uvs']=[[0,0]]*(len(m.triangles)*3);result.append(d)
    png=resvg_py.svg_to_bytes(svg_string=LABEL.read_text(),width=1536,height=512)
    im=Image.open(io.BytesIO(png)).convert('RGB').resize((1024,1024))
    pixels=np.asarray(im).astype(float);yy,xx=np.mgrid[:1024,:1024]
    wear=.90+.055*np.sin(xx*.035)*np.sin(yy*.041)+.025*np.sin(xx*.29+yy*.13)
    pixels=np.uint8(np.clip(pixels*wear[...,None],0,255))
    def mat(name,color,rough,metal=0,trans=0,ior=1.5):
        return {'material_name':name,'parameters':dict(base_r=color[0],base_g=color[1],base_b=color[2],roughness=rough,metallic=metal,transmission=trans,ior=ior)}
    paper=mat('tin_paper',[.7,.6,.4],.76);paper['baked_albedo']={'size':1024,'pixels':pixels.ravel().tolist()}
    return result,[mat('tin_metal',[.36,.39,.40],.30,.85),paper,mat('tin_water',[.65,.75,.8],.07,0,.65,1.333)]
