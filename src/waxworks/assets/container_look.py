"""Procedural preview surfaces and camera for container studies.

The offline renderer consumes these bound meta objects. Glass and amber transmit light; the preview approximates transmission with
Fresnel-weighted transparency. Refraction and volume absorption are not simulated.
"""

from waxworks.assets.meta_object import (
    Camera,
    SceneLook,
    Shader,
    Texture,
    World,
    camera_parameters,
    shader_parameters,
    texture_parameters,
    world_parameters,
)


def container_look() -> SceneLook:
    """Container materials, a fine procedural grain, camera and world.

    Linear RGB palette: aluminium (.55,.64,.70), tinplate (.40,.48,.53),
    amber (.32,.12,.025), green (.08,.22,.10), clear glass (.28,.50,.49),
    steel (.50,.55,.58), ceramic (.9,.87,.76), rubber (.5,.08,.035).
    Roughness/metallic/bump defaults per role are aluminium .28/1/.08,
    tinplate .38/.92/.14, amber .14/0/.015, green .17/0/.02,
    glass .12/0/.012, steel .22/1/.04, ceramic .24/0/.025,
    rubber .82/0/.12. IOR is 1.5 for glass and 1.45 otherwise.
    Transmission is .9 for glass and .7 for amber; other surfaces remain opaque.
    For portable PBR delivery, bump is used as roughness-grain contrast only;
    no normals or base colours are perturbed. Grain scale is 180 cycles/m,
    detail 2, noise roughness .5, distortion 0. Metals receive directional
    brushing and dielectrics isotropic variation in 64-pixel linear PNG tiles.
    Box UVs preserve physical scale with visible chart seams possible.
    Preview and GLB use the same pixels; preview lighting is approximate.
    Camera: 45mm at (0,-1,.5), targeting (0,0,.15). World: strength .5,
    color (.03,.04,.05), exposure zero. UI roughness is a multiplier over
    these authored values; the source defaults stay unchanged.

    >>> from waxworks.assets.container_look import container_look
    >>> look = container_look()
    >>> len(look.shaders)
    8
    >>> look.shaders[0].bind()['metallic']
    1.0
    >>> look.shaders[0].bind()['roughness']
    0.28
    >>> [s.bind()['transmission'] for s in look.shaders if s.material_name in ('amber', 'glass')]
    [0.7, 0.9]
    >>> look.textures[0].bind()['scale']
    180.0
    >>> look.camera.bind()['lens_mm']
    45.0
    """
    surfaces = (
        ("aluminium", (0.55, 0.64, 0.70), 0.28, 1.0, 0.08),
        ("tinplate", (0.40, 0.48, 0.53), 0.38, 0.92, 0.14),
        ("amber", (0.32, 0.12, 0.025), 0.14, 0.0, 0.015),
        ("green", (0.08, 0.22, 0.10), 0.17, 0.0, 0.02),
        ("glass", (0.28, 0.50, 0.49), 0.12, 0.0, 0.012),
        ("steel", (0.50, 0.55, 0.58), 0.22, 1.0, 0.04),
        ("ceramic", (0.9, 0.87, 0.76), 0.24, 0.0, 0.025),
        ("rubber", (0.5, 0.08, 0.035), 0.82, 0.0, 0.12),
    )
    return SceneLook(
        look_id="waxworks.look.containers",
        label="Container inspection",
        summary="Procedural grain, metallic reflections and dielectric highlights.",
        textures=(
            Texture(
                texture_id="waxworks.texture.container_grain",
                label="Fine surface grain",
                summary="Noise for brushing and surface wear",
                parameters=texture_parameters(scale=180, detail=2),
            ),
        ),
        lights=(),
        shaders=tuple(
            Shader(
                shader_id=f"waxworks.shader.container_{role}",
                material_name=role,
                label=role,
                summary="Procedural inspection surface",
                texture_id="waxworks.texture.container_grain",
                parameters=shader_parameters(
                    color=color,
                    roughness=roughness,
                    metallic=metallic,
                    bump=bump,
                    transmission=0.9 if role == "glass" else 0.7 if role == "amber" else 0.0,
                    ior=1.5 if role in ("amber", "green", "glass") else 1.45,
                ),
            )
            for role, color, roughness, metallic, bump in surfaces
        ),
        camera=Camera(
            camera_id="waxworks.camera.containers",
            object_name="inspection_camera",
            label="Inspection camera",
            summary="Front three-quarter inspection",
            parameters=camera_parameters(
                lens_mm=45, location=(0, -1, 0.5), target=(0, 0, 0.15)
            ),
        ),
        world=World(
            world_id="waxworks.world.containers",
            object_name="inspection_world",
            label="Inspection world",
            summary="Neutral dark studio",
            parameters=world_parameters(color=(0.03, 0.04, 0.05), strength=0.5),
        ),
    )
