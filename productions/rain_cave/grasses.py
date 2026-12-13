"""Art-directed grass families; maturity and vitality are independent unit intervals."""
from dataclasses import dataclass, field
from enum import Enum
import math
import random
from waxworks.mesh_preview.container_mesh import Mesh

class GrassFamily(Enum):
    FINE_MEADOW='fine_meadow'
    TUFTED='tufted'
    REEDLIKE='reedlike'

@dataclass(frozen=True)
class GrassSpec:
    family: GrassFamily=GrassFamily.FINE_MEADOW
    maturity: float=.6
    vitality: float=1.0
    seed: int=0
    tuft_radius_m: float=.06

    def __post_init__(self):
        if not isinstance(self.family,GrassFamily):raise ValueError('family must be a GrassFamily')
        if not math.isfinite(self.tuft_radius_m) or self.tuft_radius_m<=0:raise ValueError('tuft_radius_m must be positive')
        for name in ('maturity','vitality'):
            value=getattr(self,name)
            if not math.isfinite(value) or not 0<=value<=1:raise ValueError(f'{name} must be in [0,1]')

    @property
    def colour(self):
        green=(.08+.07*self.maturity,.20-.045*self.maturity,.035)
        straw=(.34,.25,.105)
        return tuple(a*self.vitality+b*(1-self.vitality) for a,b in zip(green,straw))

@dataclass
class GrassMesh(Mesh):
    spec: GrassSpec=GrassSpec()
    motion: list=field(default_factory=list)
    particles: list=field(default_factory=list)

class GrassPatch:
    def __init__(self,spec):self.spec=spec

    def build(self,name,positions):
        spec=self.spec;rng=random.Random(spec.seed)
        mesh=GrassMesh(name,'grass',spec=spec)
        maximum,width,count={GrassFamily.FINE_MEADOW:(.45,.005,8),GrassFamily.TUFTED:(.65,.009,12),GrassFamily.REEDLIKE:(1.05,.012,5)}[spec.family]
        for x,y,base in positions:
            particle=len(mesh.particles)
            mesh.particles.append((x,y,base,maximum*(.18+.82*spec.maturity),spec.vitality))
            for blade in range(count):
                angle=rng.uniform(0,math.tau);dx,dy=math.cos(angle),math.sin(angle)
                height=maximum*(.18+.82*spec.maturity)*rng.uniform(.7,1.2)
                lean=height*(.12+.32*(1-spec.vitality)+rng.uniform(.05,.25))
                bx=x+rng.uniform(-spec.tuft_radius_m,spec.tuft_radius_m);by=y+rng.uniform(-spec.tuft_radius_m,spec.tuft_radius_m)
                start=len(mesh.vertices)
                for t in [0,.35,.7]:
                    w=width*(.35+.65*spec.maturity)*(1-t*.9)
                    cx=bx+dx*lean*t*t;cy=by+dy*lean*t*t
                    z=base+height*(t-(1-spec.vitality)*.22*t*t)
                    mesh.vertices.extend([(cx-dy*w,cy+dx*w,z),(cx+dy*w,cy-dx*w,z)])
                tip=(bx+dx*lean,by+dy*lean,base+height*(1-(1-spec.vitality)*.22))
                mesh.vertices.append(tip)
                mesh.triangles.extend(tuple(start+i for i in f) for f in [(0,1,2),(1,3,2),(2,3,4),(3,5,4),(4,5,6)])
                # Mature stems carry tapered seed spikes; young dead blades do not.
                if spec.maturity>.7 and blade%3==0:
                    tx,ty,tz=tip;size=height*.10;rad=width*1.8;s=len(mesh.vertices)
                    mesh.vertices.extend([(tx,ty,tz-size),(tx-rad,ty,tz),(tx,ty-rad,tz),(tx+rad,ty,tz),(tx,ty+rad,tz),(tx,ty,tz+size)])
                    mesh.triangles.extend(tuple(s+i for i in f) for f in [(0,2,1),(0,3,2),(0,4,3),(0,1,4),(5,1,2),(5,2,3),(5,3,4),(5,4,1)])
                mesh.motion.extend([(bx,by,base,particle+1)]*(len(mesh.vertices)-start))
        return mesh
