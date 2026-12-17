"""Scene 001 original modelling source: desk, articulated lamp, hollow bottle.

CC BY 4.0 authored geometry/scene; implementation MIT. Reference-inspired studies,
not engineering replicas. Units metres, Z up. Rigs are rigid-part forward
kinematics, not skinning or a simulated spring mechanism. See reference_products.json.
"""
from __future__ import annotations

from typing import Annotated
from waxworks.models.exhibition import Dependency, Exhibit
import math
from dataclasses import dataclass

from waxworks.assets.meta_object import (
    Camera,
    Light,
    SceneLook,
    Shader,
    Texture,
    World,
    camera_parameters,
    light_parameters,
    shader_parameters,
    texture_parameters,
    world_parameters,
)
from waxworks.mesh_preview.container_mesh import Mesh, lathe, tube
from waxworks.models.base import MeshObject, validate_segments
from waxworks.models.containers import Bottle
from waxworks.models.lathe_profile import BezierProfile
from surface_label import ISSUES, SurfaceLabel
from liquid_fill import LiquidFill, LiquidMaterial


# Numerical kernels are private; semantic objects own their parts and controls.
def _box(name, role, size, center):
    sx, sy, sz = (v/2 for v in size)
    points = [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
              (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]
    mesh = Mesh(name, role)
    for face in [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
        offset = len(mesh.vertices)
        mesh.vertices.extend(tuple(points[i][j]+center[j] for j in range(3)) for i in face)
        mesh.triangles.extend([(offset,offset+1,offset+2),(offset,offset+2,offset+3)])
    return mesh


def _transform(mesh, location=(0,0,0), yaw=0):
    c,s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return Mesh(mesh.name, mesh.role, [(location[0]+c*x-s*y,location[1]+s*x+c*y,location[2]+z)
                                      for x,y,z in mesh.vertices], list(mesh.triangles))


def _orient(mesh, start, end):
    axis = [end[i]-start[i] for i in range(3)]
    length = math.hypot(*axis)
    w = [v/length for v in axis]
    ref = (0,1,0) if abs(w[1]) < .95 else (1,0,0)
    u = [ref[1]*w[2]-ref[2]*w[1],ref[2]*w[0]-ref[0]*w[2],ref[0]*w[1]-ref[1]*w[0]]
    d=math.hypot(*u)
    u=[v/d for v in u]
    v=[w[1]*u[2]-w[2]*u[1],w[2]*u[0]-w[0]*u[2],w[0]*u[1]-w[1]*u[0]]
    return Mesh(mesh.name,mesh.role,[tuple(start[i]+x*u[i]+y*v[i]+z*w[i] for i in range(3))
                                    for x,y,z in mesh.vertices],list(mesh.triangles))


def _rod(name, role, start, end, radius, segments):
    length=math.dist(start,end)
    return _orient(lathe(name,role,[(0,0),(radius,0),(radius,length),(0,length)],segments),start,end)


def _range(value, low, high, name):
    if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f'{name} must be finite in [{low}, {high}]')


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Drawer(MeshObject):
    """Open-top drawer, moving towards the user (-Y); metres and normalized extension."""
    name: str
    width_m: float
    depth_m: float
    height_m: float
    center: tuple[float,float,float]
    extension: float = 0.

    def mesh(self, segments=24):
        validate_segments(segments)
        _range(self.extension,0,1,'drawer extension')
        w,d,h=self.width_m,self.depth_m,self.height_m
        x,y,z=self.center
        y -= self.extension*.35
        t=.004
        return [
            _box(self.name+'_front','paint',(w+.018,.012,h),(x,y-d/2,z)),
            _box(self.name+'_bottom','steel',(w,d,t),(x,y,z-h/2+t/2)),
            _box(self.name+'_left','steel',(t,d,h-.012),(x-w/2,y,z)),
            _box(self.name+'_right','steel',(t,d,h-.012),(x+w/2,y,z)),
            _box(self.name+'_back','steel',(w,t,h-.012),(x,y+d/2,z)),
            _rod(self.name+'_handle','chrome',(x-.06,y-d/2-.025,z),(x+.06,y-d/2-.025,z),.005,12),
            _rod(self.name+'_mount_l','chrome',(x-.06,y-d/2,z),(x-.06,y-d/2-.025,z),.005,12),
            _rod(self.name+'_mount_r','chrome',(x+.06,y-d/2,z),(x+.06,y-d/2-.025,z),.005,12),
        ]


@Exhibit(gallery=False)
@dataclass(frozen=True)
class DrawerRails(MeshObject):
    """Paired telescoping slides: cabinet, half-travel carrier and drawer rail.

    Estimated hardware; extension 0..1 gives 350 mm drawer travel. Each adjacent
    stage retains overlap at full extension. Centre drawer hangers attach to top.
    """
    drawer: Annotated[Drawer, Dependency("Fitted drawer")]
    tabletop_bottom_m: float
    suspended: bool = False

    def mesh(self, segments=24):
        validate_segments(segments)
        d=self.drawer
        _range(d.extension,0,1,'drawer extension')
        x,y,z=d.center
        parts=[]
        for side in (-1,1):
            rail_x=x+side*(d.width_m/2+.006)
            if self.suspended:
                height=self.tabletop_bottom_m-z
                parts.append(_box(d.name+f'_rail_hanger_{side}','steel',(.012,d.depth_m,height),
                                  (rail_x,y,z+height/2)))
            for stage,fraction in enumerate((0,.5,1)):
                parts.append(_box(d.name+f'_rail_{side}_stage_{stage}','chrome',
                                  (.008,d.depth_m,.012),
                                  (rail_x-side*stage*.004,y-.35*d.extension*fraction,z)))
        return parts


@Exhibit(gallery=False)
@dataclass(frozen=True)
class CordPose:
    """Artist-controlled hanging cable offsets in metres, not a dynamics solver."""
    sway_m: float = 0.
    curl_m: float = 0.

    def validate(self):
        _range(self.sway_m,-.12,.12,'cord sway')
        _range(self.curl_m,-.08,.08,'cord curl')


@Exhibit(gallery=False)
@dataclass(frozen=True)
class LampPose:
    """Authored hinge angles in degrees; intentionally conservative, non-certified limits."""
    yaw_deg: float = -16.5
    shoulder_deg: float = -20.
    elbow_deg: float = 90.
    shade_deg: float = 37.5
    lit: bool = True

    def validate(self):
        for name,low,high in [('yaw_deg',-180,180),('shoulder_deg',-85,45),('elbow_deg',20,165),('shade_deg',0,80)]:
            _range(getattr(self,name),low,high,name)
        if type(self.lit) is not bool:
            raise ValueError('lit must be boolean')


@Exhibit(gallery=False)
@dataclass(frozen=True)
class LampCord(MeshObject):
    """Cubic Bézier cable: base socket anchor, tabletop route, edge and hanging tail.

    World-space anchors keep the edge fixed while the base yaw changes. Controls
    deform the hanging tail; cable length is not constrained or physics simulated.
    """
    lamp_pose: Annotated[LampPose | None, Dependency("Optional lamp articulation")] = None
    pose: Annotated[CordPose, Dependency("Cable motion")] = CordPose()
    tabletop_m: float = .7493
    edge_x_m: float = -.8397875

    def curves(self):
        self.pose.validate()
        pose=self.lamp_pose or LampPose()
        pose.validate()
        socket=_transform(Mesh('socket','rubber',[(0,.065,.025)],[]),
                          (-.35,.1,self.tabletop_m),pose.yaw_deg).vertices[0]
        z=self.tabletop_m+.004
        edge=self.edge_x_m
        # Four spans; matched tangent directions at all joins.
        return (
            (socket,(socket[0]-.06,socket[1],socket[2]),(-.47,.12,z),(-.55,.12,z)),
            ((-.55,.12,z),(-.63,.12,z),(edge+.06,.12,z),(edge,.12,z)),
            ((edge,.12,z),(edge-.035,.12,z),(edge-.035,.12,z-.04),(edge-.035,.12,z-.10)),
            ((edge-.035,.12,z-.10),(edge-.035,.12,z-.25),
             (edge-.035+self.pose.curl_m,.12+self.pose.sway_m,z-.46),
             (edge-.035+self.pose.curl_m,.12+self.pose.sway_m,z-.60)),
        )

    def points(self):
        points=[]
        for curve in self.curves():
            for j in range(13):
                if points and j==0:
                    continue
                t=j/12
                weights=((1-t)**3,3*(1-t)**2*t,3*(1-t)*t*t,t**3)
                points.append(tuple(sum(weights[k]*curve[k][a] for k in range(4)) for a in range(3)))
        return points

    def mesh(self, segments=24):
        validate_segments(segments)
        return [tube('power_cord','rubber',self.points(),.003,False)]


@Exhibit(productions=("first-light",), packs=("first-light",), finish_roles=('paint', 'steel', 'chrome'))
@dataclass(frozen=True)
class IndustrialDesk(MeshObject):
    """Double-pedestal desk, origin floor centre; measured external envelope.

    Published actual dimensions, rather than rounded sales dimensions, are used.
    Drawer cavities and telescoping slides are modelled; locks remain pending.
    """
    width_m: float = 66.125*.0254
    depth_m: float = 29.5*.0254
    height_m: float = 29.5*.0254
    drawers: tuple[float,...] = (0.,0.,0.,0.,0.)

    def mesh(self, segments=24):
        validate_segments(segments)
        for value,low,high,name in [(self.width_m,1.2,2.2,'desk width'),(self.depth_m,.6,1.,'desk depth'),(self.height_m,.65,.9,'desk height')]:
            _range(value,low,high,name)
        if len(self.drawers)!=5:
            raise ValueError('Five drawer controls required')
        for v in self.drawers:
            _range(v,0,1,'drawer')
        w,d,h=self.width_m,self.depth_m,self.height_m
        t=.0254
        parts=[_box('desktop','laminate',(w,d,t),(0,0,h-t/2)),
               _box('modesty_panel','paint',(w-.10,.012,h-.18),(0,d/2-.05,(h-.18)/2+.08))]
        pedestal_w=(w-.86995-.08)/2
        for side,sign in [('left',-1),('right',1)]:
            x=sign*(.86995/2+pedestal_w/2)
            for edge in (-1,1):
                parts.append(_box(side+f'_side_{edge}','paint',(.012,d-.08,h-t-.065),(x+edge*pedestal_w/2,0,(h-t+.065)/2)))
            parts.append(_box(side+'_bottom','paint',(pedestal_w,d-.08,.012),(x,0,.07)))
            for dx in (-1,1):
                for dy in (-1,1):
                    parts.append(_box(side+f'_foot_{dx}_{dy}','rubber',(.04,.04,.065),(x+dx*(pedestal_w/2-.025),dy*(d/2-.065),.0325)))
            for j,(z,dh) in enumerate([(h-t-.105,.18),(.305,.36)]):
                index=(0 if sign<0 else 2)+j
                drawer=Drawer(side+('_box' if j==0 else '_file'),pedestal_w-.03,.49,dh,(x,-.055,z),self.drawers[index])
                parts.extend(drawer.mesh(segments))
                parts.extend(DrawerRails(drawer,h-t).mesh(segments))
        centre=Drawer('centre',.51435,.396875,.0492,(0,-.10,h-t-.045),self.drawers[4])
        parts.extend(centre.mesh(segments))
        parts.extend(DrawerRails(centre,h-t,True).mesh(segments))
        return parts


@Exhibit(gallery=False)
@dataclass(frozen=True)
class LampFinish:
    """Paint colour as #RRGGBB sRGB; shared by base, arms and outer shade.

    Chrome, cable and white reflector retain their own materials. Invalid colours
    raise ValueError. linear_rgb() supplies the scene's linear material contract.
    """
    color: str = '#202124'

    def linear_rgb(self):
        import re
        if not isinstance(self.color,str) or not re.fullmatch(r'#[0-9a-fA-F]{6}',self.color):
            raise ValueError('lamp color must be #RRGGBB')
        rgb=[int(self.color[i:i+2],16)/255 for i in (1,3,5)]
        return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb)


@Exhibit(gallery=False)
@dataclass(frozen=True)
class TensionSpring(MeshObject):
    """Deforming coil between two eye pins; fixed turns/radius/wire thickness.

    Coil pitch changes with anchor separation. End leads land on the pin centres.
    This is geometric deformation, not a force or fatigue simulation.
    """
    name: str
    start: tuple[float,float,float]
    end: tuple[float,float,float]

    def mesh(self, segments=24):
        validate_segments(segments)
        length=math.dist(self.start,self.end)
        _range(length,.02,.20,'spring span')
        lead=.006
        points=[(0,0,0)]
        points += [(.005*math.cos(math.tau*8*j/64),.005*math.sin(math.tau*8*j/64),
                    lead+(length-2*lead)*j/64) for j in range(65)]
        points.append((0,0,length))
        return [_orient(tube(self.name,'chrome',points,.001,False),self.start,self.end)]


@Exhibit(productions=("first-light",), packs=("first-light",), finish_roles=('lamp_paint', 'chrome', 'reflector'))
@dataclass(frozen=True)
class Type75Lamp(MeshObject):
    """Type 75 reference study with a round base, flat links and driven spring yoke."""
    pose: Annotated[LampPose, Dependency("Lamp articulation")] = LampPose()
    lower_length_m: float = .32
    upper_length_m: float = .31

    def joints(self):
        self.pose.validate()
        for length in (self.lower_length_m,self.upper_length_m):
            _range(length,.15,.4,'arm length')
        a=math.radians(self.pose.shoulder_deg)
        b=math.radians(self.pose.shoulder_deg+self.pose.elbow_deg)
        root=(0,0,.075)
        elbow=(self.lower_length_m*math.sin(a),0,root[2]+self.lower_length_m*math.cos(a))
        head=(elbow[0]+self.upper_length_m*math.sin(b),0,elbow[2]+self.upper_length_m*math.cos(b))
        tilt=math.radians(self.pose.shade_deg)
        mouth=(head[0]+.192*math.sin(tilt),0,head[2]-.192*math.cos(tilt))
        return root,elbow,head,mouth

    def emitter(self):
        """Return local bulb position and aim after base yaw; follows the shade rig."""
        _,_,head,mouth=self.joints()
        dummy=Mesh('emitter','bulb',[tuple(head[i]+.025*(mouth[i]-head[i])/.192 for i in range(3)),mouth],[])
        return tuple(_transform(dummy,yaw=self.pose.yaw_deg).vertices)

    def spring_anchors(self):
        """Local paired anchors; upper-arm rotation drives a parallelogram tie bar.

        Photo-estimated yoke proportions. Both ends have visible pins. A change
        to elbow angle moves the yoke even with the shoulder held fixed.
        """
        root,elbow,head,_=self.joints()
        upper=tuple((head[i]-elbow[i])/self.upper_length_m for i in range(3))
        return tuple(((root[0],side*.026,.020),
                      (root[0]+.035*upper[0],side*.026,root[2]+.035*upper[2]))
                     for side in (-1,1))

    def mesh(self, segments=24):
        validate_segments(segments)
        root,elbow,head,mouth=self.joints()
        base=[(0,0),(.094,0),(.0975,.003),(.0975,.007),(.091,.011),(.060,.015),(.020,.019),(0,.020)]
        parts=[lathe('base_disc','lamp_paint',base,segments),
               _rod('base_pedestal','lamp_paint',(0,0,.015),root,.013,segments)]
        for name,start,end in [('lower_arm',root,elbow),('upper_arm',elbow,head)]:
            for side in (-1,1):
                offset=.018*side
                bar=_box(name+str(side),'lamp_paint',(.011,.006,math.dist(start,end)),(0,0,math.dist(start,end)/2))
                parts.append(_orient(bar,(start[0],offset,start[2]),(end[0],offset,end[2])))
        anchors=self.spring_anchors()
        # Yoke and long parallel tie bar transmit upper-arm rotation to springs.
        q=anchors[0][1]
        yoke=(q[0],0,q[2])
        upper_mount=tuple(elbow[i]+yoke[i]-root[i] for i in range(3))
        parts.append(_rod('spring_yoke','lamp_paint',root,yoke,.006,12))
        parts.append(_rod('upper_linkage_tie','lamp_paint',yoke,upper_mount,.004,12))
        parts.append(_rod('upper_linkage_mount','lamp_paint',elbow,upper_mount,.006,12))
        for index,(p,q) in enumerate(anchors):
            for label,point in [('foot',p),('yoke',q)]:
                parts.append(_rod(f'spring_{index}_{label}_pin','chrome',
                                  (point[0],-.032,point[2]),(point[0],.032,point[2]),.003,12))
            parts.extend(TensionSpring(f'spring_{index}',p,q).mesh(segments))
        parts.append(_rod('spring_foot_bracket','lamp_paint',(anchors[0][0][0],0,anchors[0][0][2]),root,.006,12))
        for i,point in enumerate((root,elbow,head)):
            parts.append(_rod(f'hinge_{i}','chrome',(point[0],-.03,point[2]),(point[0],.03,point[2]),.012,segments))
        # Closed shell material, with an open mouth and reflective inner lining.
        # Smooth bell: sampled photo silhouette, measured rim and overall depth.
        axis=tuple((mouth[i]-head[i])/.192 for i in range(3))
        shade_origin=tuple(head[i]-.045*axis[i] for i in range(3))
        shade_end=tuple(shade_origin[i]+.192*axis[i] for i in range(3))
        outer=[(.0,.020),(.045,.022),(.065,.025),(.085,.035),(.11,.048),(.145,.061),(.175,.070),(.192,.0725)]
        profile=[(0,0)]+[(r,z) for z,r in outer]+[(r-.002,z) for z,r in reversed(outer[1:])]+[(0,.004)]
        parts.append(_orient(lathe('shade','lamp_paint',profile,segments),shade_origin,shade_end))
        inner=[(r-.0025,z) for z,r in outer[2:]]
        parts.append(_orient(lathe('reflector','reflector',inner,segments),shade_origin,shade_end))
        parts.append(_orient(lathe('shade_switch','rubber',[(0,-.009),(.007,-.009),(.007,0),(0,0)],12),shade_origin,shade_end))
        bulbprofile=[(0,.04)]+[(.022*math.sin(math.pi*i/10),.065-.025*math.cos(math.pi*i/10)) for i in range(1,10)]+[(0,.09)]
        parts.append(_orient(lathe('bulb','bulb_on' if self.pose.lit else 'bulb_off',bulbprofile,segments),shade_origin,shade_end))
        return [_transform(m,yaw=self.pose.yaw_deg) for m in parts]


# Local compatibility for existing scene callers.
TaskLamp = Type75Lamp

@Exhibit(gallery=False)
@dataclass(frozen=True)
class ScrewClosure(MeshObject):
    """Estimated 28 mm-style screw finish; not a certified packaging standard.

    Opening 0..1 turns through two 3 mm-pitch revolutions, then lifts 40 mm.
    Cap is a hollow ribbed polymer shell with a separate sealing liner.
    """
    opening: float = 0.
    neck_radius_m: float = 2.94*.0254/2*.38
    mouth_height_m: float = 6.64*.0254

    def __post_init__(self):
        _range(self.opening,0,1,'cap opening')

    @property
    def lift_m(self):
        return .006*min(self.opening*2,1)+.04*max(self.opening*2-1,0)

    def mesh(self, segments=64):
        validate_segments(segments)
        r,h=self.neck_radius_m,self.mouth_height_m
        outer=r+.0022
        cap=lathe('screw_cap','rubber',[(outer,h-.009),(outer,h+.0025),
            (outer-.0006,h+.0031),(0,h+.0031),(0,h+.0015),
            (r+.0013,h+.0015),(r+.0013,h-.009)],(128 if segments>=24 else 32))
        # Fine vertical grip ribs; leave the rounded crown smooth.
        for index,(x,y,z) in enumerate(cap.vertices):
            radius=math.hypot(x,y)
            if radius>outer-.0001:
                angle=math.atan2(y,x)
                scale=(radius+.00025*(.5+.5*math.cos(angle*32)))/radius
                cap.vertices[index]=(x*scale,y*scale,z)
        liner=lathe('cap_seal','rubber',[(0,h+.0003),(r,h+.0003),
            (r,h+.0015),(0,h+.0015)],segments)
        parts=[_transform(m,(0,0,self.lift_m),720*min(self.opening*2,1)) for m in (cap,liner)]
        # Continuous helical glass thread, rather than decorative stacked rings.
        steps=max(24,segments*2)
        points=[((r+.00035)*math.cos(math.tau*2*i/steps),
                 (r+.00035)*math.sin(math.tau*2*i/steps),h-.008+.006*i/steps) for i in range(steps+1)]
        parts.append(tube('neck_thread','amber',points,.00055,closed=False))
        return parts


@Exhibit(productions=("first-light",), packs=("first-light",))
@dataclass(frozen=True)
class LabelledBottle(Bottle):
    labels: Annotated[tuple[SurfaceLabel, ...], Dependency("Applied paper sheets in placement order")] = (ISSUES,)
    liquid: Annotated[LiquidFill | None, Dependency("Optional bottle contents")] = LiquidFill()

    def mesh(self, segments=64):
        return super().mesh(segments)+[label.mesh(self) for label in self.labels]+(self.liquid.mesh(self,segments) if self.liquid else [])


def bottle_model(profile_segments=128):
    """Boston-round exterior with smooth sampled shoulder; 2mm estimated glass wall."""
    profile=[(0,.91),(.008,.96),(.025,.995),(.04,1),(.70,1)]
    # Ease from body into neck with zero slope at both ends.
    profile += [(.70+.20*i/12,1-.64*(.5-.5*math.cos(math.pi*i/12))) for i in range(1,13)]
    profile += [(.94,.36),(.955,.39),(.975,.39),(1,.38)]
    return LabelledBottle(2.94*.0254,6.64*.0254,.002,tuple(profile),'amber', profile_segments=profile_segments, radial_profile=BezierProfile(((0.,.04,.91,.91,1.,1.),(.04,.70,1.,1.,1.,1.),(.70,.94,1.,1.,.38,.38),(.94,1.,.38,.38,.38,.38))))


def scene_meshes(drawers=(0,0,0,0,0),pose=LampPose(),bottle_yaw=0.,bottle_lift_m=0.,segments=24,cord_pose=CordPose(),profile_segments=128,cap_opening=0.,cap_on_desk=True):
    """Resolve each owned mesh with desk-relative tabletop placements."""
    _range(bottle_yaw,-180,180,'bottle yaw')
    _range(bottle_lift_m,0,.15,'bottle lift')
    desk=IndustrialDesk(drawers=tuple(drawers))
    lamp=TaskLamp(pose)
    groups={'desk':desk.mesh(segments),
            'lamp':[_transform(m,(-.35,.10,desk.height_m)) for m in lamp.mesh(segments)],
            'bottle':[_transform(m,(.12,-.04,desk.height_m+bottle_lift_m),bottle_yaw) for m in (bottle_model(profile_segments).mesh(segments)+ScrewClosure(cap_opening).mesh(segments)[2:]+([] if cap_on_desk else ScrewClosure(cap_opening).mesh(segments)[:2]))]}
    if cap_on_desk:
        closure=ScrewClosure()
        groups['cap']=[_transform(m,(.185,-.065,desk.height_m-closure.mouth_height_m+.009)) for m in closure.mesh(segments)[:2]]
    groups['cord']=LampCord(pose,cord_pose,desk.height_m,-desk.width_m/2).mesh(segments)
    for key,meshes in groups.items():
        for m in meshes:
            m.name=key+'_'+m.name
    return groups


def scene_look(pose=LampPose(),lamp_color="#202124"):
    """Authored material grain, physical lamp emitter, camera and subdued world.

    Roughness grain exports portably; native optical rendering is a separate
    pending milestone. Light energy is the current Light contract's renderer units.
    """
    specs=[('liquid',(.80,.95,.98),.03,0,.98),('label_paper',(.955,.922,.825),.85,0,0),('paint',(.018,.021,.025),.42,.2,0),('laminate',(.48,.465,.44),.76,0,0),
           ('steel',(.38,.42,.46),.32,1,0),('chrome',(.62,.65,.68),.15,1,0),
           ('lamp_paint',LampFinish(lamp_color).linear_rgb(),.48,0,0),('reflector',(.8,.8,.8),.45,0,0),
           ('rubber',(.012,.012,.014),.85,0,0),('amber',(.32,.12,.025),.06,0,.92),
           ('bulb_on',(1,.82,.5),.15,0,0),('bulb_off',(.48,.46,.42),.35,0,0)]
    grain=Texture('waxworks.scene001.grain','Material micrograin','Original deterministic procedural grain',texture_parameters(scale=240,detail=2))
    desktop_grain=Texture('waxworks.scene001.desktop_grain','Matte laminate grain',
                          'Fine original surface grain for the caustic receiving plane',
                          texture_parameters(scale=400,detail=6,noise_roughness=.65))
    shaders=tuple(Shader('waxworks.scene001.'+name,name,name,'Original reference-inspired surface',
                        shader_parameters(color=color,roughness=rough,metallic=metal,transmission=trans,
                                          ior=LiquidMaterial().ior if name=='liquid' else 1.5,bump=.22 if name=='laminate' else (.02 if name not in ('amber','chrome') else 0)),
                        desktop_grain.texture_id if name=='laminate' else grain.texture_id)
                  for name,color,rough,metal,trans in specs)
    position,target=TaskLamp(pose).emitter()
    origin=(-.35,.10,IndustrialDesk().height_m)
    position=tuple(position[i]+origin[i] for i in range(3))
    target=tuple(target[i]+origin[i] for i in range(3))
    light=Light('waxworks.scene001.lamp','task_emitter','Task lamp emitter','Follows articulated shade',
                light_parameters(energy=12 if pose.lit else 0,color=(1,.82,.58),size_m=.025,location=position,target=target))
    return SceneLook('waxworks.scene001.look','Tasklight','Single desk optical study',
                     (grain,desktop_grain),shaders,(light,),
                     Camera('waxworks.scene001.camera','hero_camera','Hero camera','Front three-quarter view',
                            camera_parameters(lens_mm=45,location=(2,-3,1.9),target=(0,0,.75))),
                     World('waxworks.scene001.world','studio_world','Studio world','Dim neutral ambient',
                           world_parameters(color=(.04,.04,.04),strength=.1)))
