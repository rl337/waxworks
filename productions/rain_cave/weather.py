"""Deterministic local weather evaluation and vertical mesh drainage anchoring."""
import math
import numpy as np

class Drainage:
    def __init__(self,meshes):
        self.faces=[]
        for m in meshes:
            if m.name.startswith('deck_'):
                v=np.asarray(m.vertices)
                self.faces.extend((m.name,v[f]) for f in np.asarray(m.triangles))
    def above(self,point):
        x,y,z=point
        if not hasattr(self,'triangles'):
            self.triangles=np.array([t for _,t in self.faces])
            self.names=[n for n,_ in self.faces]
        a,b,c=self.triangles[:,0],self.triangles[:,1],self.triangles[:,2]
        det=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1])
        safe=np.where(abs(det)<1e-12,1,det)
        u=((b[:,1]-c[:,1])*(x-c[:,0])+(c[:,0]-b[:,0])*(y-c[:,1]))/safe
        v=((c[:,1]-a[:,1])*(x-c[:,0])+(a[:,0]-c[:,0])*(y-c[:,1]))/safe
        heights=u*a[:,2]+v*b[:,2]+(1-u-v)*c[:,2]
        valid=(abs(det)>1e-12)&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(heights>z+.015)
        if not valid.any():raise ValueError(f'No overhead drainage surface at {point}')
        index=int(np.argmin(np.where(valid,heights,np.inf)))
        return float(heights[index])-.002,self.names[index]

class Weather:
    def __init__(self,events):
        self.events=sorted(events,key=lambda e:e['impact'])
    def sample(self,t):
        # Causal accumulation with slow drainage; no frame-order dependence.
        energy=sum(math.exp(-(t-e['impact'])/180) for e in self.events if e['impact']<=t)
        recent=sum(1 for e in self.events if t-2<e['impact']<=t)/2
        return dict(seconds=t,wetness=1-math.exp(-energy/900),rate=recent)
