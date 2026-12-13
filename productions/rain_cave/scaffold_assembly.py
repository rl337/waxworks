"""Local mesh scaffold assembly; artistic dimensions, not a load-rated structure."""
from dataclasses import dataclass,asdict
import math,sys
from pathlib import Path
from waxworks.mesh_preview.container_mesh import Mesh,tube
sys.path.insert(0,str(Path(__file__).parent/'aging'))
from study import Exposure,Timber,GalvanizedSteel
from render_components import plank

@dataclass(frozen=True)
class ScaffoldSpec:
    width: float=4.2
    depth: float=3.5
    level_heights: tuple=(1.35,2.7)
    bays: int=3
    frame_material: str='galvanized'
    brace_style: str='diagonal'
    months: float=120
    seed: int=1997
    missing_decks: tuple=(0,1)
    def __post_init__(self):
        if self.width<=0 or self.depth<=0 or self.bays<1 or not self.level_heights:raise ValueError('positive assembly dimensions required')
        if any(a>=b for a,b in zip((0,)+self.level_heights,self.level_heights)):raise ValueError('level heights must increase')
        if self.frame_material not in ('timber','galvanized'):raise ValueError('frame material')
        if self.brace_style not in ('diagonal','cross'):raise ValueError('brace style')

class Scaffold:
    def __init__(self,spec,wood=None,metal=None):
        self.spec=spec;self.wood=wood or Timber();self.metal=metal or GalvanizedSteel()
    def build(self):
        s=self.spec;meshes=[];records=[]
        xs=[-s.width/2,s.width/2];ys=[-.4+i*s.depth/s.bays for i in range(s.bays+1)]
        def member(name,a,b,material):
            radius=.02415 if material=='galvanized' else .055
            meshes.append(tube(name,material,[a,b],radius,closed=False))
            e=Exposure(s.months,shelter=.25 if material=='timber' else 0,coating_integrity=.85 if material=='galvanized' else 0,seed=s.seed)
            records.append(dict(id=name,material=material,exposure=asdict(e),response=(self.metal if material=='galvanized' else self.wood).response(e),anchors=[a,b]))
        for x in xs:
            for i,y in enumerate(ys):member(f'standard_{x}_{i}',(x,y,0),(x,y,s.level_heights[-1]+.08),s.frame_material)
        for level,z in enumerate(s.level_heights):
            low=0 if level==0 else s.level_heights[level-1]
            for x in xs:
                member(f'ledger_{level}_{x}',(x,ys[0],z),(x,ys[-1],z),s.frame_material)
                for j in range(s.bays):
                    member(f'brace_{level}_{x}_{j}',(x,ys[j],low),(x,ys[j+1],z),s.frame_material)
                    if s.brace_style=='cross':member(f'cross_{level}_{x}_{j}',(x,ys[j],z),(x,ys[j+1],low),s.frame_material)
            for j,y in enumerate(ys):member(f'transom_{level}_{j}',(xs[0],y,z),(xs[1],y,z),s.frame_material)
            for bay in range(s.bays):
                if level==0 and bay in s.missing_decks:continue
                for row in range(5):
                    e=Exposure(s.months,shelter=.4 if level==0 else 0,seed=s.seed+level*100+bay*10+row)
                    v,f=plank(e);v[:,0]*=s.width/1.1;v[:,1]*=(s.depth/s.bays/5)/.24
                    v[:,1]+=ys[bay]+(row+.5)*s.depth/s.bays/5;v[:,2]+=z+.045
                    name=f'deck_{level}_{bay}_{row}';meshes.append(Mesh(name,'wood',v.tolist(),f.tolist()))
                    records.append(dict(id=name,material='timber',exposure=asdict(e),response=self.wood.response(e)))
        return meshes,records
