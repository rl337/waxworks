"""Small explicit particle meshes: curled leaf blades, reed splinters and dust."""
import math
import numpy as np
from dataclasses import dataclass

def _finish(vertices,faces,tones,alpha=None):
    v=np.array(vertices);f=np.array(faces);n=np.zeros_like(v)
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    for k in range(3):np.add.at(n,f[:,k],fn)
    n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1e-10)
    return dict(vertices=v.tolist(),normals=n.tolist(),triangles=f.tolist(),tones=tones,alpha=alpha or [1.]*len(v))

@dataclass(frozen=True)
class Leaf:
    length: float
    width: float
    seed: int
    def mesh(self):
        rng=np.random.default_rng(self.seed);variant=self.seed%3;curl=rng.uniform(-.20,.20);twist=rng.uniform(-.25,.25)
        vertices=[];tones=[];faces=[];across=[-1.,-.5,-.035,0,.035,.5,1.];rows=17
        for i in range(rows):
            u=i/(rows-1);shape=max(.01,math.sin(math.pi*u))**(.65 if variant==0 else 1.05)
            if variant==1:shape*=.78+.22*math.cos(u*math.pi*8)
            if variant==2:shape*=1-.35*u
            for j,w in enumerate(across):
                x=(u-.5)*self.length;y=w*self.width/2*shape
                if abs(w)>.9:y*=1.+.055*(-1)**i
                z=curl*self.length*(u-.4)**2+abs(w)**1.7*self.width*.20+twist*y*(u-.5)
                vertices.append([x,y,z])
                # Pale narrow midrib, lateral veins and dry uneven pigmentation.
                vein=abs(w)<.04 or abs((u*7+abs(w)*.65)%1-.5)<.09
                tones.append(float((1.22 if vein else .78)+rng.uniform(-.08,.08)))
                if i<rows-1 and j<len(across)-1:
                    a=i*len(across)+j;b=a+len(across);faces.extend([(a,b,a+1),(a+1,b,b+1)])
        # Short tapering petiole from the blade base.
        k=len(vertices);vertices.extend([[-self.length*.67,-.0005,0],[-self.length*.67,.0005,0],vertices[3],vertices[4]])
        tones.extend([.65]*4);faces.extend([(k,k+1,k+2),(k+1,k+3,k+2)])
        return _finish(vertices,faces,tones)

@dataclass(frozen=True)
class PlantFragment:
    length: float
    width: float
    seed: int
    def mesh(self):
        vertices=[];faces=[];tones=[]
        for i in range(5):
            u=i/4
            for j in range(6):
                angle=j*math.tau/6;radius=self.width*.35*(.55+.45*math.sin(math.pi*(u*.8+.1)))
                vertices.append([(u-.5)*self.length,math.cos(angle)*radius,math.sin(angle)*radius+self.width*.5*math.sin(u*2)])
                tones.append(.7+.35*(j%2))
                if i<4:
                    a=i*6+j;b=i*6+(j+1)%6;faces.extend([(a,b,a+6),(b,b+6,a+6)])
        faces.extend([(0,2,1),(0,3,2),(0,4,3),(0,5,4),(24,25,26),(24,26,27),(24,27,28),(24,28,29)])
        return _finish(vertices,faces,tones)

@dataclass(frozen=True)
class DustMote:
    length: float
    width: float
    seed: int
    def mesh(self):
        vertices=[[0,0,0]]+[[math.cos(i*math.tau/8)*self.length/2,math.sin(i*math.tau/8)*self.width/2,0] for i in range(8)]
        return _finish(vertices,[(0,1+i,1+(i+1)%8) for i in range(8)],[1.]*9,[1.]+[0.]*8)
