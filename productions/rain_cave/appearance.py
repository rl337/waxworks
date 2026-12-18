"""Local artistic surface presets in linear RGB; not calibrated weathering."""
from dataclasses import dataclass
import hashlib
from grasses import GrassMesh
from waxworks.models.exhibition import Exhibit

@dataclass(frozen=True)
class Surface:
    colour: tuple
    roughness: float
    metallic: float
    kind: float
    exposure: float=1.

@Exhibit(productions=("riverbed-resonance",), packs=("riverbed-resonance",), finish_roles=("amber", "green", "clear"))
class SceneSurfaces:
    def resolve(self,mesh):
        if isinstance(mesh,GrassMesh):return Surface(mesh.spec.colour,.9+.08*(1-mesh.spec.vitality),0,7)
        role=mesh.role
        seed=int(hashlib.sha256(mesh.name.encode()).hexdigest()[:8],16)/0xffffffff
        if role=='meadow':return Surface((.12,.16,.065),.96,0,7)
        if role=='grass':return Surface((.13+seed*.06,.18+seed*.07,.065+seed*.035),.9,0,7)
        if role=='earth':return Surface((.18,.15,.10),.95,0,6)
        if role=='foliage':return Surface((.065+seed*.035,.10+seed*.05,.055+seed*.025),.95,0,7)
        if role=='bark':return Surface((.10,.085,.06),.96,0,8)
        if role=='sky':return Surface((.48,.55,.59),1,0,9)
        if role=='concrete':return Surface((.29,.28,.245),.94,0,0)
        if role=='wood':return Surface((.24,.22,.17),.82,0,1,.45 if 'deck_0' in mesh.name else 1)
        if role in ('galvanized','metal','steel','aluminium','tinplate'):return Surface((.38,.41,.42),.48,.85,2)
        if role=='masonry':return Surface((.23,.12,.075),.92,0,3)
        if role=='silt':return Surface((.095,.09,.065),.96,0,0)
        if role=='water':return Surface((.045,.085,.09),.12,.2,5)
        if role=='rubber':return Surface((.018,.018,.016),.9,0,0,.4)
        if role=='ceramic':return Surface((.55,.50,.39),.2,0,0,.4)
        if role=='clear':return Surface((.26,.31,.30),.12,.05,4,.4)
        if role=='amber':return Surface((.19,.075,.018),.12,.05,4,.4)
        if role=='green':return Surface((.055,.17,.065),.12,.05,4,.4)
        if role=='glass':
            colours=[(.19,.075,.018),(.055,.17,.065),(.26,.31,.30)]
            return Surface(colours[int(seed*3)%3],.12,.05,4,.4)
        v=.12+.16*seed
        return Surface((v*.95,v,v*.92),.88,0,0)
