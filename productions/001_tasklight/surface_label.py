"""Local scene label components: metres, Z-up, editable SVG source."""
from typing import Annotated
from waxworks.models.exhibition import Dependency, Exhibit
from waxworks.models.decals import label_bindings
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace
from dataclasses import dataclass
from pathlib import Path
import math
from waxworks.mesh_preview.container_mesh import Mesh

@Exhibit(gallery=False)
@dataclass(frozen=True)
class SvgArtwork:
    path: Path

@Exhibit(gallery=False)
@dataclass(frozen=True)
class SurfaceLabel:
    artwork: Annotated[SvgArtwork, Dependency("Editable label sheet")]
    width_m: float = .065
    height_m: float = .078
    bottom_m: float = .025
    angle_rad: float = math.atan2(-.38,.25)
    offset_m: float = .00012

    def mesh(self, bottle):
        """Sample the injected bottle profile; outward paper face with metre offset."""
        mesh=Mesh('issues_label','label_paper')
        radius=bottle.diameter_m/2
        for j in range(5):
            z=self.bottom_m+self.height_m*j/4
            r=bottle.radial_profile.evaluate(z/bottle.height_m)[0]*radius+self.offset_m
            for i in range(33):
                a=self.angle_rad+(i/32-.5)*self.width_m/radius
                mesh.vertices.append((r*math.cos(a),r*math.sin(a),z))
        for j in range(4):
            for i in range(32):
                a=j*33+i
                mesh.triangles.extend(((a,a+1,a+34),(a,a+34,a+33)))
        return mesh

    def uv(self, point, centre=(.12,-.04,.7493)):
        x,y,z=(point[i]-centre[i] for i in range(3))
        delta=(math.atan2(y,x)-self.angle_rad+math.pi)%(2*math.pi)-math.pi
        return (.5+delta*(2.94*.0254/2)/self.width_m,1-(z-self.bottom_m)/self.height_m)

_sheet = label_bindings()[0].label
ISSUES = SurfaceLabel(SvgArtwork(ProductionManager(ProductionWorkspace(repo_root())).source(_sheet.production, _sheet.source)))
