"""Build Scene 001 inspection artifacts and real rigid-rig demonstration frames.

Run from the Waxworks repository root. Native Metal remains the preferred renderer;
this modelling package also includes WebGL preview and explicitly selected Python
geometry-review frames, because the authored optical look is not yet supported.
Never calls a backend fallback. Does not publish or alter Git state.
"""
from __future__ import annotations
from waxworks.paths import repo_root
from waxworks.production.manager import ProductionManager
from waxworks.production.project import ProductionWorkspace

import argparse
import hashlib
import json
import math
import shutil
from dataclasses import asdict, replace
from importlib.resources import files
from pathlib import Path

from PIL import Image
from tasklight_scene import CordPose, IndustrialDesk, LampPose, scene_look, scene_meshes

from label_export import encode_glb, bake, pixels
from surface_label import ISSUES
from waxworks.asset_pack.material_bake import (
    SIZE,
    png_bytes,
    roughness_pixels,
    triangle_uvs,
)
from waxworks.assets.meta_object import camera_parameters
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh_preview.container_mesh import obj_text
from waxworks.rendering.python_renderer import PythonRenderer
from waxworks.rendering.render_contract import RenderRequest, RenderService

SOURCE=Path(__file__).resolve().parent
OUTPUT=Path('build/scenes/001_tasklight')


class ReferenceConfig(WaxworksConfig):
    """Explicit CPU reference for deterministic modelling evidence, not final lighting."""
    def get_renderer_class(self):
        return PythonRenderer


def _reference_look(look):
    return replace(look, textures=(), lights=(), shaders=tuple(replace(s,texture_id='',parameters=tuple(
        replace(p,default=0) if p.name=='bump' else p for p in s.parameters)) for s in look.shaders))


def _bound_look(look):
    data={'shaders':[s.to_dict() for s in look.shaders],
          'textures':[t.to_dict() for t in look.textures],
          'lights':[x.to_dict() for x in look.lights],
          'camera':look.camera.to_dict(), 'world':look.world.to_dict()}
    textures={t['texture_id']:t['parameters'] for t in data['textures']}
    for shader in data['shaders']:
        shader['baked_roughness']={'size':SIZE,'pixels':list(roughness_pixels(shader['parameters'],textures[shader['texture_id']]))}
    next(s for s in data["shaders"] if s["material_name"]=="label_paper")["baked_albedo"]=pixels()
    return data


def _documents(groups, look):
    documents=[]
    textures={t['texture_id']:t['parameters'] for t in look['textures']}
    shaders={s['material_name']:s for s in look['shaders']}
    for meshes in groups.values():
        for mesh in meshes:
            d=mesh.to_dict()
            d['uvs']=triangle_uvs(mesh.vertices,mesh.triangles,textures[shaders[mesh.role]['texture_id']]['scale'])
            if mesh.role=="label_paper":
                bottom=min(v[2] for v in mesh.vertices)-ISSUES.bottom_m
                d["uvs"]=[ISSUES.uv(mesh.vertices[i],(.12,-.04,bottom)) for face in mesh.triangles for i in face]
            documents.append(d)
    return {'meshes':documents}


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    bake()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lamp-color',default='#202124',help='Type 75 paint in sRGB #RRGGBB')
    args=parser.parse_args()
    look=scene_look(lamp_color=args.lamp_color)
    bound=_bound_look(look)
    groups=scene_meshes()
    meshes=[m for parts in groups.values() for m in parts]
    credit={'copyright':'Copyright (c) 2026 Richard Lee','creator':'Richard Lee / Waxworks',
            'license':'CC-BY-4.0','license_url':'https://creativecommons.org/licenses/by/4.0/',
            'source':str((SOURCE/'tasklight_scene.py').relative_to(repo_root())),
            'changes':'Original reference-inspired procedural study; estimates and limitations recorded in references.',
            'scene_id':'waxworks.scene001_tasklight'}
    (OUTPUT/'scene.glb').write_bytes(encode_glb(meshes,bound['shaders'],credit,textures=bound['textures']))
    (OUTPUT/'scene.obj').write_text(obj_text(meshes))
    for name,parts in groups.items():
        (OUTPUT/f'{name}.glb').write_bytes(encode_glb(parts,bound['shaders'],credit,textures=bound['textures']))
    for shader in bound['shaders']:
        (OUTPUT/f"{shader['material_name']}-roughness.png").write_bytes(png_bytes(bytes(shader['baked_roughness']['pixels'])))
    (OUTPUT/'look.json').write_text(json.dumps(bound,indent=2))
    (OUTPUT/'references.json').write_text((SOURCE/'reference_products.json').read_text())
    # Pose frames exercise real authoring controls, rather than moving a screenshot.
    motions={}
    evidence={}
    service=build_injector(ReferenceConfig()).inject(RenderService)
    preview_look=_reference_look(look)
    inspection=tuple(m for parts in scene_meshes(segments=12,profile_segments=16).values() for m in parts)
    rest=service.render(RenderRequest(inspection,preview_look,width=88,height=88))
    (OUTPUT/'assembly-reference.png').write_bytes(rest.png_bytes())
    for clip in ('drawers','lamp','springs','cord','bottle'):
        frames=[]
        images=[]
        specs=[]
        for i in range(16):
            phase=(1-math.cos(math.tau*i/16))/2
            drawers=(phase,phase,phase,phase,phase) if clip=='drawers' else (0,0,0,0,0)
            pose=LampPose(shoulder_deg=-20+25*phase,elbow_deg=90-35*phase,shade_deg=45+20*phase) if clip=='lamp' else LampPose()
            if clip=='springs':
                pose=LampPose(elbow_deg=30+75*phase)
            lift=.12*phase if clip=='bottle' else 0.
            cord=CordPose(sway_m=.12*phase,curl_m=-.08*phase) if clip=='cord' else CordPose()
            g=scene_meshes(drawers,pose,bottle_lift_m=lift,segments=12,cord_pose=cord,profile_segments=16)
            frames.append(_documents(g,bound))
            specs.append({'time_s':i/8,'drawers':drawers,'lamp':asdict(pose),'cord':asdict(cord),'bottle_lift_m':lift})
            flat=tuple(m for parts in g.values() for m in parts)
            frame_look=preview_look
            if clip=='springs':
                flat=tuple(g['lamp'])
                frame_look=replace(preview_look,camera=replace(preview_look.camera,parameters=camera_parameters(
                    lens_mm=65,location=(.05,-1.1,1.05),target=(-.35,.1,.99))))
            if clip=='cord':
                flat=tuple(g['cord'])
                frame_look=replace(preview_look,camera=replace(preview_look.camera,parameters=camera_parameters(
                    lens_mm=55,location=(-1.5,-1,1),target=(-.75,.12,.5))))
            result=service.render(RenderRequest(flat,frame_look,width=88,height=88))
            images.append(Image.frombytes('RGBA',(88,88),result.rgba).convert('RGB'))
        images[0].save(OUTPUT/f'{clip}-rig.gif',save_all=True,append_images=images[1:],duration=125,loop=0)
        evidence[clip]={'frames':16,'fps':8,'duration_s':2,'distinct_frames':len({im.tobytes() for im in images}),
                        'renderer':'explicit Python constant-surface inspection, not optical final'}
        motions[clip]=frames
        (OUTPUT/f'{clip}-poses.json').write_text(json.dumps(specs,indent=2))
    reference_cache=repo_root()/'build/references/first-light'
    if reference_cache.is_dir():shutil.copytree(reference_cache,OUTPUT/'references',dirs_exist_ok=True)
    (OUTPUT/'reference-fit.html').write_text((SOURCE/'reference-fit.html').read_text())
    reference_lamp=scene_meshes(pose=LampPose(shoulder_deg=-45,elbow_deg=90,shade_deg=30))['lamp']
    payload={'reference_detail':_documents({'lamp':scene_meshes(pose=LampPose(shoulder_deg=-35,elbow_deg=90,shade_deg=30))['lamp']},bound),'reference_lamp':_documents({'lamp':reference_lamp},bound),'lamp_color':args.lamp_color,'look':bound,'rest':_documents(groups,bound),'motions':motions}
    (OUTPUT/'preview-data.js').write_text('const scene='+json.dumps(payload,separators=(',',':'))+';')
    (OUTPUT/'material_renderer.js').write_text(files('waxworks.mesh_preview').joinpath('material_renderer.js').read_text())
    (OUTPUT/'index.html').write_text((SOURCE/'preview.html').read_text())
    report={'scene':'waxworks.scene001_tasklight','title':'Scene 001 — Tasklight','stage':'mesh/material/rig first pass',
            'objects':{k:{'parts':len(v),'triangles':sum(len(m.triangles) for m in v)} for k,v in groups.items()},
            'lamp_model':'Anglepoise Type 75 reference study','lamp_color':args.lamp_color,
            'tabletop_height_m':IndustrialDesk().height_m,'rigs':evidence,
            'materials':'original baked roughness grain and PBR factors; no photo textures',
            'exports':'static GLB pose; animation controls and poses are source/JSON, not embedded glTF animation',
            'optics':'pending: native authored light, refraction, volume absorption, shadows, caustics',
            'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in SOURCE.iterdir() if p.is_file()},
            'visual_review':'assembly review pending; geometry frames are not final optical evidence'}
    (OUTPUT/'report.json').write_text(json.dumps(report,indent=2))
    print(OUTPUT/'index.html')


if __name__=='__main__':
    main()
