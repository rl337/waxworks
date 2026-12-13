"""Local production acceptance: measured envelope, hollow shell, controls and export."""
import json
import math
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image
from tasklight_scene import (
    CordPose,
    IndustrialDesk,
    LampCord,
    LampFinish,
    LampPose,
    TaskLamp,
    TensionSpring,
    bottle_model,
    scene_look,
    scene_meshes,
)


def test_reference_envelopes_and_tabletop_contact():
    desk=IndustrialDesk()
    groups=scene_meshes(segments=12)
    top=next(m for m in groups['desk'] if m.name=='desk_desktop')
    bounds=[max(v[i] for v in top.vertices)-min(v[i] for v in top.vertices) for i in range(3)]
    assert bounds==pytest.approx((66.125*.0254,29.5*.0254,.0254))
    for name in ('lamp','bottle'):
        assert min(v[2] for m in groups[name] for v in m.vertices)==pytest.approx(desk.height_m)
    bottle=bottle_model()
    assert (bottle.diameter_m,bottle.height_m)==pytest.approx((2.94*.0254,6.64*.0254))


def test_bottle_shell_is_closed_material_volume_with_open_mouth():
    bottle=bottle_model()
    mesh=bottle.mesh(24)[0]
    edges=Counter(tuple(sorted((face[i],face[(i+1)%3]))) for face in mesh.triangles for i in range(3))
    assert set(edges.values())=={2}
    top=[v for v in mesh.vertices if abs(v[2]-bottle.height_m)<1e-9]
    radii={round(math.hypot(v[0],v[1]),6) for v in top}
    assert len(radii)==2 and min(radii)>0
    assert max(radii)-min(radii)==pytest.approx(.002,abs=1e-6)
    assert all(not (all(abs(mesh.vertices[i][2]-bottle.height_m)<1e-9 for i in t)
                   and any(math.hypot(*mesh.vertices[i][:2])<1e-9 for i in t)) for t in mesh.triangles)


def test_drawer_motion_is_rigid_and_does_not_move_desk():
    a=scene_meshes(segments=12)['desk']
    b=scene_meshes(drawers=(1,0,0,0,0),segments=12)['desk']
    for original,moved in zip(a,b,strict=True):
        dy=-.35 if original.name.startswith('desk_left_box') else 0
        if '_rail_' in original.name and original.name.startswith('desk_left_box'):
            dy=-.35*(int(original.name[-1])/2)
        for actual,(x,y,z) in zip(moved.vertices,original.vertices,strict=True):
            assert actual==pytest.approx((x,y+dy,z))


def test_lamp_link_lengths_emitter_and_switch_follow_pose():
    lamp=TaskLamp()
    moved=TaskLamp(replace(lamp.pose,shoulder_deg=10,elbow_deg=50,shade_deg=70))
    for model in (lamp,moved):
        root,elbow,head,_=model.joints()
        assert math.dist(root,elbow)==pytest.approx(model.lower_length_m)
        assert math.dist(elbow,head)==pytest.approx(model.upper_length_m)
    assert lamp.emitter()!=moved.emitter()
    assert scene_look(LampPose(lit=False)).lights[0].bind()['energy']==0
    assert scene_look().lights[0].bind()['energy']>0
    assert scene_look(moved.pose).lights[0].bind()!=scene_look().lights[0].bind()


@pytest.mark.parametrize('factory',[lambda:IndustrialDesk(drawers=(2,0,0,0,0)).mesh(),
                                    lambda:TaskLamp(LampPose(elbow_deg=180)).mesh(),
                                    lambda:scene_meshes(bottle_lift_m=-1)])
def test_invalid_controls_fail(factory):
    with pytest.raises(ValueError):
        factory()


def test_built_exports_and_real_rig_frames():
    root=Path('build/scenes/001_tasklight')
    report=json.loads((root/'report.json').read_text())
    assert report['stage']=='mesh/material/rig first pass'
    for name in ('scene','desk','lamp','cord','bottle'):
        assert (root/f'{name}.glb').read_bytes()[:4]==b'glTF'
    for name in ('drawers','lamp','springs','cord','bottle'):
        with Image.open(root/f'{name}-rig.gif') as image:
            assert image.n_frames>=8
        assert report['rigs'][name]['distinct_frames']>=6


def test_rest_lamp_aim_hits_bottle_midsection():
    light=scene_look().lights[0].bind()
    position=[light[f'location_{a}_m'] for a in 'xyz']
    target=[light[f'target_{a}_m'] for a in 'xyz']
    z=IndustrialDesk().height_m+.08
    t=(z-position[2])/(target[2]-position[2])
    hit=[position[i]+t*(target[i]-position[i]) for i in range(2)]
    assert math.dist(hit,(.12,-.04))<bottle_model().diameter_m/2


def test_base_support_reaches_root_and_overlaps_base():
    lamp=TaskLamp()
    parts={m.name:m for m in lamp.mesh(12)}
    support=parts['base_pedestal']
    assert min(v[2] for v in support.vertices)<max(v[2] for v in parts['base_disc'].vertices)
    assert max(v[2] for v in support.vertices)==pytest.approx(lamp.joints()[0][2])


def test_rails_keep_overlap_at_full_travel_and_fixed_mounts():
    for extension in (0,.5,1):
        parts={m.name:m for m in IndustrialDesk(drawers=(extension,)*5).mesh(12)}
        for drawer in ('left_box','left_file','right_box','right_file','centre'):
            for side in (-1,1):
                intervals=[]
                for stage in range(3):
                    vertices=parts[f'{drawer}_rail_{side}_stage_{stage}'].vertices
                    intervals.append((min(v[1] for v in vertices),max(v[1] for v in vertices)))
                for a,b in zip(intervals,intervals[1:]):
                    assert min(a[1],b[1])-max(a[0],b[0])>.20


def test_cord_anchor_edge_clearance_and_deformation():
    rest=LampCord()
    moved=LampCord(pose=CordPose(.12,-.08))
    assert rest.points()[0]==moved.points()[0]
    assert rest.points()[24]==moved.points()[24]
    assert math.dist(rest.points()[-1],moved.points()[-1])>.1
    for x,y,z in rest.points()+moved.points():
        assert z>=rest.tabletop_m+.003 or x<rest.edge_x_m-.003
    yawed=LampCord(lamp_pose=LampPose(yaw_deg=45))
    assert yawed.points()[0]!=rest.points()[0]
    assert yawed.points()[24]==rest.points()[24]
    with pytest.raises(ValueError):
        LampCord(pose=CordPose(sway_m=1)).mesh()


def test_type75_dimensions_and_paint_parameter():
    lamp=TaskLamp()
    meshes={m.name:m for m in lamp.mesh(48)}
    base=meshes['base_disc']
    assert max(math.hypot(v[0],v[1]) for v in base.vertices)==pytest.approx(.0975)
    assert math.dist(*lamp.joints()[2:])==pytest.approx(.192)
    black=scene_look(lamp_color='#202124')
    red=scene_look(lamp_color='#ff0000')
    for a,b in zip(black.shaders,red.shaders,strict=True):
        if a.material_name=='lamp_paint':
            assert b.bind()['base_r']==1 and b.bind()['base_g']==0
        else:
            assert a==b
    with pytest.raises(ValueError):
        LampFinish('red').linear_rgb()


def test_upper_arm_drives_spring_deformation_and_attached_ends():
    lengths=[]
    topologies=[]
    for angle in (30,55,90,105):
        lamp=TaskLamp(LampPose(elbow_deg=angle))
        for p,q in lamp.spring_anchors():
            mesh=TensionSpring('test',p,q).mesh(12)[0]
            for ring,expected in ((mesh.vertices[:8],p),(mesh.vertices[-8:],q)):
                centroid=tuple(sum(v[i] for v in ring)/8 for i in range(3))
                assert centroid==pytest.approx(expected)
            topologies.append(mesh.triangles)
        lengths.append(math.dist(*lamp.spring_anchors()[0]))
    assert max(lengths)-min(lengths)>.01
    assert all(t==topologies[0] for t in topologies)


def test_desktop_has_dedicated_matte_receiving_surface():
    from waxworks.asset_pack.material_bake import roughness_pixels
    look=scene_look()
    shader=next(s for s in look.shaders if s.material_name=='laminate')
    texture=next(t for t in look.textures if t.texture_id==shader.texture_id)
    parameters=shader.bind()
    pixels=roughness_pixels(parameters,texture.bind())
    roughness=[parameters['roughness']*v/255 for v in pixels[1::3]]
    assert .58<min(roughness)<max(roughness)<=.76
    assert parameters['metallic']==0 and parameters['transmission']==0
    assert texture.bind()['scale']==400


def test_screw_closure_lifts_without_moving_neck_thread():
    from tasklight_scene import ScrewClosure
    shut=ScrewClosure(0).mesh(32)
    released=ScrewClosure(.5).mesh(32)
    opened=ScrewClosure(1).mesh(32)
    for initial,final in zip(shut[:2],opened[:2]):
        assert min(v[2] for v in final.vertices)-min(v[2] for v in initial.vertices)==pytest.approx(.046)
    assert released[-1].vertices == shut[-1].vertices == opened[-1].vertices
    assert ScrewClosure(.5).lift_m == pytest.approx(.006)
    with pytest.raises(ValueError):
        ScrewClosure(1.1)


def test_issues_label_follows_bottle_and_has_no_label_option():
    from surface_label import ISSUES
    bottle=bottle_model()
    assert bottle.labels == (ISSUES,)
    label=next(m for m in bottle.mesh(12) if m.role=='label_paper')
    assert min(v[2] for v in label.vertices)==pytest.approx(.025)
    assert max(v[2] for v in label.vertices)==pytest.approx(.103)
    assert all(math.hypot(x,y)>bottle.diameter_m/2 for x,y,z in label.vertices)
    assert not any(m.role=='label_paper' for m in replace(bottle,labels=()).mesh(12))


def test_liquid_fill_parameters_and_viscosity_independence():
    from liquid_fill import LiquidFill,LiquidMaterial
    bottle=bottle_model()
    wet=LiquidFill(LiquidMaterial(contact_angle_deg=35))
    dry=LiquidFill(LiquidMaterial(contact_angle_deg=120))
    assert wet.parameters(bottle)['meniscus_m']>0
    assert dry.parameters(bottle)['meniscus_m']<0
    assert LiquidFill(LiquidMaterial(contact_angle_deg=90)).parameters(bottle)['meniscus_m']==pytest.approx(0,abs=1e-12)
    thick=replace(wet,material=replace(wet.material,viscosity_pa_s=1))
    assert thick.parameters(bottle)['meniscus_m']==wet.parameters(bottle)['meniscus_m']
    assert LiquidFill(height_fraction=0).mesh(bottle,12)==[]
    assert LiquidFill(height_fraction=1).parameters(bottle)['height_m']==bottle.height_m
    assert LiquidMaterial(transmittance_rgb=(1,1,1)).absorption_per_m==(0,0,0)
    for changes in ({'ior':.5},{'viscosity_pa_s':-1},{'surface_tension_n_m':-1},{'transmittance_rgb':(0,1,1)}):
        with pytest.raises(ValueError):LiquidMaterial(**changes)
