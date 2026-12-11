"""Look objects for the minimalist office still life.

Each function is a reusable texture, shader, light, camera, or world.
The parameterization write-up is the docstring. ``produce_minimalist_office``
binds them onto the compiled ``waxworks.minimalist_office`` placements.

Physical sizes and positions stay in ``minimalist_office_catalog``. This
module is the look: surfaces, grain, lights, the camera, and the grade.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from waxworks.assets.builtin_catalog import builtin_catalog
from waxworks.assets.compile_foundry_request import compile_foundry_request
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

__all__ = [
    "cable_shader",
    "cap_shader",
    "concrete_grain",
    "concrete_shader",
    "daylight_shader",
    "desk_frame_shader",
    "desk_top_shader",
    "door_glass_shader",
    "door_light",
    "door_shader",
    "fill_light",
    "fine_plaster_grain",
    "glass_shader",
    "groove_shader",
    "key_light",
    "label_blue_shader",
    "label_shader",
    "laminate_shader",
    "lamp_metal_shader",
    "metal_wear",
    "minimalist_office_look",
    "office_camera",
    "office_world",
    "plaster_shader",
    "plastic_shader",
    "plywood_shader",
    "produce_minimalist_office",
    "reed_shader",
    "reeded_glass",
    "rib_shader",
    "room_beyond_shader",
    "shoe_shader",
    "switch_shader",
    "trim_shader",
    "wood_shader",
]


def _surface(
    name: str,
    label: str,
    summary: str,
    *,
    color: tuple[float, float, float],
    roughness: float = 0.5,
    metallic: float = 0.0,
    transmission: float = 0.0,
    ior: float = 1.45,
    emission_strength: float = 0.0,
    bump: float = 0.0,
    surface: str = "principled",
    texture_id: str = "",
) -> Shader:
    return Shader(
        shader_id=f"waxworks.shader.{name}",
        material_name=name,
        label=label,
        summary=summary,
        texture_id=texture_id,
        parameters=shader_parameters(
            color=color,
            roughness=roughness,
            metallic=metallic,
            transmission=transmission,
            ior=ior,
            emission_strength=emission_strength,
            bump=bump,
            surface=surface,
        ),
    )


def _grain(
    name: str,
    label: str,
    summary: str,
    *,
    pattern: str = "noise",
    scale: float = 12.0,
    detail: float = 6.0,
) -> Texture:
    return Texture(
        texture_id=f"waxworks.texture.{name}",
        label=label,
        summary=summary,
        parameters=texture_parameters(pattern=pattern, scale=scale, detail=detail),
    )


def _lamp(
    name: str,
    label: str,
    summary: str,
    *,
    energy: float,
    color: tuple[float, float, float],
    size_m: float,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    anchor_placement: str | None = None,
) -> Light:
    return Light(
        light_id=f"waxworks.light.{name}",
        object_name=name,
        label=label,
        summary=summary,
        anchor_placement=anchor_placement,
        parameters=light_parameters(
            energy=energy,
            color=color,
            size_m=size_m,
            location=location,
            target=target,
        ),
    )


def fine_plaster_grain() -> Texture:
    """Fine noise for painted plaster.

    The office walls are smooth. This grain is only a hint of tooth, so
    the shader that uses it keeps bump near zero. ``pattern`` is
    ``noise``. ``scale`` 12 and ``detail`` 6 are the grain the office
    realizer was tuned with. ``noise_roughness`` stays 0.5 and
    ``distortion`` stays 0, a regular field with no swirl.

    Reuse it on any matte painted shell. Pair it with a small bump on
    the shader; a bump near 0.4 reads as concrete, which is a different
    texture.

    >>> from waxworks.assets.minimalist_office_look import fine_plaster_grain
    >>> grain = fine_plaster_grain()
    >>> grain.texture_id
    'waxworks.texture.fine_plaster_grain'
    >>> grain.bind()["pattern"]
    'noise'
    >>> grain.bind()["scale"]
    12.0
    >>> grain.bind()["detail"]
    6.0
    """
    return _grain(
        "fine_plaster_grain",
        "Fine plaster grain",
        "Tight noise for a painted wall.",
    )


def concrete_grain() -> Texture:
    """Noise for the concrete floor.

    ``pattern`` is ``noise``. Scale ``2.5`` and detail ``3`` are coarse
    on purpose: at the office camera the floor is several meters wide,
    and a scale of 12 shrinks to a grain the frame cannot show. Roughness
    ``0.5`` and distortion ``0`` stay at the texture defaults.
    ``concrete_shader`` drives this field with bump ``0.4``. The realizer
    also uses a strong bump as a lighter and darker stain on the shader
    color, so the same field is the trowel marks and the blotches.

    >>> from waxworks.assets.minimalist_office_look import concrete_grain
    >>> concrete_grain().bind()["scale"]
    2.5
    >>> concrete_grain().bind()["detail"]
    3.0
    >>> concrete_grain().texture_id
    'waxworks.texture.concrete_grain'
    """
    return _grain(
        "concrete_grain",
        "Concrete grain",
        "Broad noise for concrete stains and trowel marks.",
        scale=2.5,
        detail=3.0,
    )


def metal_wear() -> Texture:
    """Noise for scuffed sheet metal.

    The desk top is worn, not polished. This is the noise field under
    that wear. Settings match the other office grains (``noise``, scale
    12, detail 6) so the three textures are interchangeable starting
    points. ``desk_top_shader`` applies it at bump 0.12.

    >>> from waxworks.assets.minimalist_office_look import metal_wear
    >>> metal_wear().bind()["detail"]
    6.0
    >>> metal_wear().texture_id
    'waxworks.texture.metal_wear'
    """
    return _grain(
        "metal_wear",
        "Metal wear",
        "Fine noise for a scuffed metal top.",
    )


def reeded_glass() -> Texture:
    """Vertical bands for reeded glass, as a texture rather than slats.

    The office door builds its flutes as thin meshes and does not
    reference this texture. It is here so a later shader can wear the
    same reed pattern without that mesh. ``pattern`` is ``wave`` and
    ``scale`` is 28, the band frequency of that unused wave map.
    ``detail``, ``noise_roughness``, and ``distortion`` stay on the
    schema and are unused while the pattern is wave.

    >>> from waxworks.assets.minimalist_office_look import reeded_glass
    >>> reeded_glass().bind()["pattern"]
    'wave'
    >>> reeded_glass().bind()["scale"]
    28.0
    """
    return _grain(
        "reeded_glass",
        "Reeded glass",
        "Vertical wave bands for a reeded pane.",
        pattern="wave",
        scale=28.0,
        detail=2.0,
    )


def plaster_shader() -> Shader:
    """Wall, ceiling, and lintel plaster.

    The photograph's shell is near-white and matte. Linear color
    ``(0.98, 0.975, 0.96)`` is that paint. The walls were rendering gray
    under the previous darker paint, while the floor was already close
    to the photograph, so the lift is in the paint rather than a hotter
    key. Roughness ``0.95`` keeps the key light from streaking the empty
    left wall. Bump ``0.01`` uses ``fine_plaster_grain``. Metallic,
    transmission, and emission stay at the shader defaults: dielectric,
    opaque, dark. ``surface`` is ``principled``.

    >>> from waxworks.assets.minimalist_office_look import plaster_shader
    >>> shader = plaster_shader()
    >>> shader.texture_id
    'waxworks.texture.fine_plaster_grain'
    >>> shader.bind()["roughness"]
    0.95
    >>> shader.bind()["bump"]
    0.01
    """
    return _surface(
        "plaster",
        "Plaster",
        "Warm off-white matte wall plaster.",
        color=(0.98, 0.975, 0.96),
        roughness=0.95,
        bump=0.01,
        texture_id="waxworks.texture.fine_plaster_grain",
    )


def concrete_shader() -> Shader:
    """Troweled concrete floor.

    Linear color ``(0.40, 0.38, 0.35)`` is a warm gray, held down so the
    floor stays darker than the plaster when the world exposure lifts
    the walls. Roughness ``0.92`` is matte. Bump ``0.4`` through
    ``concrete_grain`` is the trowel and the stain. Metallic and
    transmission stay 0.

    >>> from waxworks.assets.minimalist_office_look import concrete_shader
    >>> shader = concrete_shader()
    >>> shader.bind()["bump"]
    0.4
    >>> shader.bind()["roughness"]
    0.92
    >>> shader.texture_id
    'waxworks.texture.concrete_grain'
    """
    return _surface(
        "concrete",
        "Concrete",
        "Warm gray concrete with visible grain.",
        color=(0.40, 0.38, 0.35),
        roughness=0.92,
        bump=0.4,
        texture_id="waxworks.texture.concrete_grain",
    )


def room_beyond_shader() -> Shader:
    """The cooler wall visible through the doorway.

    The photograph shows a gray-blue room past the glass, not a
    continuation of the white shell. Linear color ``(0.34, 0.40, 0.44)``,
    roughness ``0.85``, no texture. It is dimmer than the plaster so the
    opening has depth. Metallic and transmission stay 0.

    >>> from waxworks.assets.minimalist_office_look import room_beyond_shader
    >>> room_beyond_shader().material_name
    'beyond'
    >>> room_beyond_shader().bind()["roughness"]
    0.85
    """
    return _surface(
        "beyond",
        "Room beyond",
        "Cool gray-blue wall seen through the doorway.",
        color=(0.34, 0.40, 0.44),
        roughness=0.85,
    )


def trim_shader() -> Shader:
    """Door casing and the jamb reveals.

    The casing is white, a step darker than the plaster so the frame
    separates from the wall. Linear color ``(0.80, 0.79, 0.76)``,
    roughness ``0.6``. No bump: the casing is a smooth painted board.
    Metallic and transmission stay 0.

    >>> from waxworks.assets.minimalist_office_look import trim_shader
    >>> trim_shader().bind()["roughness"]
    0.6
    >>> trim_shader().bind()["metallic"]
    0.0
    """
    return _surface(
        "trim",
        "Trim",
        "Painted casing, slightly darker than the plaster.",
        color=(0.80, 0.79, 0.76),
        roughness=0.6,
    )


def door_shader() -> Shader:
    """Dark paint on the door rails, stiles, and mullion.

    The photograph's frame around the reeded glass is near black with a
    little sheen. Linear color ``(0.10, 0.11, 0.12)``, roughness
    ``0.4``, metallic ``0.2``. Transmission stays 0. The glass and the
    flutes are separate shaders.

    >>> from waxworks.assets.minimalist_office_look import door_shader
    >>> door_shader().bind()["metallic"]
    0.2
    >>> door_shader().bind()["roughness"]
    0.4
    """
    return _surface(
        "door",
        "Door paint",
        "Dark painted rails, stiles, and mullion.",
        color=(0.10, 0.11, 0.12),
        roughness=0.4,
        metallic=0.2,
    )


def door_glass_shader() -> Shader:
    """The reeded door pane, behind the mesh flutes.

    The photograph's pane is dark gray below a thin bright strip, not
    a white window. Linear color ``(0.35, 0.40, 0.44)``, roughness
    ``0.2``, transmission ``0.65``, ior ``1.45``. The cool room beyond
    still shows through. Metallic and emission stay 0. The flutes are
    geometry, not this shader's bump. The bright strip is
    ``daylight_shader``.

    >>> from waxworks.assets.minimalist_office_look import door_glass_shader
    >>> shader = door_glass_shader()
    >>> shader.bind()["transmission"]
    0.65
    >>> shader.bind()["ior"]
    1.45
    >>> shader.bind()["roughness"]
    0.2
    """
    return _surface(
        "door_glass",
        "Door glass",
        "Dark transmissive pane behind the reeds.",
        color=(0.35, 0.40, 0.44),
        roughness=0.2,
        transmission=0.65,
        ior=1.45,
    )


def reed_shader() -> Shader:
    """The thin vertical flutes on the door.

    Darker than the rails so each slat catches a line. Linear color
    ``(0.08, 0.09, 0.10)``, roughness ``0.35``, metallic ``0.1``.
    The material name is ``reed_dark``. Transmission stays 0; the pane
    behind the slats does the transmitting.

    >>> from waxworks.assets.minimalist_office_look import reed_shader
    >>> reed_shader().material_name
    'reed_dark'
    >>> reed_shader().bind()["metallic"]
    0.1
    """
    return _surface(
        "reed_dark",
        "Reeds",
        "Dark vertical flutes on the door glass.",
        color=(0.08, 0.09, 0.10),
        roughness=0.35,
        metallic=0.1,
    )


def daylight_shader() -> Shader:
    """Cool glow across the upper door pane.

    This is an emission surface, not a light object. The area lights
    light the room; this plane is only the thin bright band at the top
    of the glass. The photograph is dark reeded glass below that band.
    Linear color ``(0.75, 0.82, 0.88)``, ``emission_strength`` ``0.45``.
    ``surface`` is ``emission``, so roughness, metal, transmission, and
    bump are ignored. The material name is ``daylight``.

    >>> from waxworks.assets.minimalist_office_look import daylight_shader
    >>> shader = daylight_shader()
    >>> shader.bind()["surface"]
    'emission'
    >>> shader.bind()["emission_strength"]
    0.45
    """
    return _surface(
        "daylight",
        "Daylight",
        "Cool emission across the upper door pane.",
        color=(0.75, 0.82, 0.88),
        emission_strength=0.45,
        surface="emission",
    )


def desk_top_shader() -> Shader:
    """Worn dark metal desktop.

    Linear color ``(0.10, 0.085, 0.07)``, roughness ``0.55``, metallic
    ``0.35``. Bump ``0.12`` uses ``metal_wear``. The top stays dark under
    the office exposure: handled metal, not a mirror and not a flat black.

    >>> from waxworks.assets.minimalist_office_look import desk_top_shader
    >>> shader = desk_top_shader()
    >>> shader.texture_id
    'waxworks.texture.metal_wear'
    >>> shader.bind()["metallic"]
    0.35
    >>> shader.bind()["roughness"]
    0.55
    >>> shader.bind()["bump"]
    0.12
    """
    return _surface(
        "desk_top",
        "Desk top",
        "Worn dark metal desktop.",
        color=(0.10, 0.085, 0.07),
        roughness=0.55,
        metallic=0.35,
        bump=0.12,
        texture_id="waxworks.texture.metal_wear",
    )


def desk_frame_shader() -> Shader:
    """Desk frame, legs, rails, and the counter's dark lip.

    Darker and slightly more metal than the top. Linear color
    ``(0.12, 0.10, 0.09)``, roughness ``0.5``, metallic ``0.45``. No
    bump. The office also uses this shader on the counter's front edge,
    so retinting the frame retints that lip.

    >>> from waxworks.assets.minimalist_office_look import desk_frame_shader
    >>> desk_frame_shader().bind()["metallic"]
    0.45
    >>> desk_frame_shader().bind()["roughness"]
    0.5
    """
    return _surface(
        "desk_frame",
        "Desk frame",
        "Dark metal frame, legs, and the counter lip.",
        color=(0.12, 0.10, 0.09),
        roughness=0.5,
        metallic=0.45,
    )


def rib_shader() -> Shader:
    """The horizontal ribs on the desk apron.

    Lighter than the frame so the ribs catch the key light. Linear
    color ``(0.24, 0.19, 0.15)``, roughness ``0.55``, metallic ``0.28``.
    The dark gaps between ribs are ``groove_shader``, not a bump on
    this one.

    >>> from waxworks.assets.minimalist_office_look import rib_shader
    >>> rib_shader().bind()["metallic"]
    0.28
    >>> rib_shader().bind()["roughness"]
    0.55
    """
    return _surface(
        "rib",
        "Desk rib",
        "Lighter metal of the horizontal apron ribs.",
        color=(0.24, 0.19, 0.15),
        roughness=0.55,
        metallic=0.28,
    )


def groove_shader() -> Shader:
    """The dark lines between the desk ribs.

    Near black so the ribs read as separate bars. Linear color
    ``(0.05, 0.04, 0.035)``, roughness ``0.7``. Metallic stays 0.
    These are thin boxes in front of the apron, not a texture.

    >>> from waxworks.assets.minimalist_office_look import groove_shader
    >>> groove_shader().bind()["roughness"]
    0.7
    >>> groove_shader().material_name
    'groove'
    """
    return _surface(
        "groove",
        "Desk groove",
        "Dark gap between the apron ribs.",
        color=(0.05, 0.04, 0.035),
        roughness=0.7,
    )


def plywood_shader() -> Shader:
    """Molded plywood of the chair shell.

    Warm tan, the color of the chair back above the desk. Linear color
    ``(0.62, 0.36, 0.16)``, roughness ``0.38``. Dielectric. The legs
    are ``wood_shader``, a darker stain, so the shell and the legs can
    be retinted apart.

    >>> from waxworks.assets.minimalist_office_look import plywood_shader
    >>> plywood_shader().bind()["roughness"]
    0.38
    >>> plywood_shader().bind()["metallic"]
    0.0
    """
    return _surface(
        "plywood",
        "Plywood",
        "Warm tan molded plywood for the chair shell.",
        color=(0.62, 0.36, 0.16),
        roughness=0.38,
    )


def wood_shader() -> Shader:
    """Stained wood of the chair legs and stretcher.

    Darker than the shell. Linear color ``(0.40, 0.24, 0.12)``,
    roughness ``0.48``. Dielectric, opaque.

    >>> from waxworks.assets.minimalist_office_look import wood_shader
    >>> wood_shader().bind()["roughness"]
    0.48
    """
    return _surface(
        "wood",
        "Wood",
        "Darker stained wood for the chair legs.",
        color=(0.40, 0.24, 0.12),
        roughness=0.48,
    )


def glass_shader() -> Shader:
    """Clear glass for the bottle and the tumbler.

    Linear color ``(0.85, 0.90, 0.90)``, roughness ``0.04``,
    transmission ``1``, ior ``1.45``. One shader covers both vessels.
    The bottle's label and cap are separate shaders on top of this glass.

    >>> from waxworks.assets.minimalist_office_look import glass_shader
    >>> shader = glass_shader()
    >>> shader.bind()["transmission"]
    1.0
    >>> shader.bind()["roughness"]
    0.04
    >>> shader.bind()["ior"]
    1.45
    """
    return _surface(
        "glass",
        "Glass",
        "Clear glass for the bottle and the tumbler.",
        color=(0.85, 0.9, 0.9),
        roughness=0.04,
        transmission=1.0,
        ior=1.45,
    )


def label_shader() -> Shader:
    """Off-white paper of the bottle label.

    Linear color ``(0.90, 0.91, 0.90)``, roughness ``0.45``. A flat
    paper wrap, not a printed graphic. The blue band is
    ``label_blue_shader``.

    >>> from waxworks.assets.minimalist_office_look import label_shader
    >>> label_shader().bind()["roughness"]
    0.45
    """
    return _surface(
        "label",
        "Label",
        "Off-white paper wrap on the bottle.",
        color=(0.9, 0.91, 0.9),
        roughness=0.45,
    )


def label_blue_shader() -> Shader:
    """Blue band on the bottle label.

    Linear color ``(0.25, 0.48, 0.72)``, roughness ``0.4``. A flat ink
    stripe. It is its own shader so the paper and the stripe recolor
    independently.

    >>> from waxworks.assets.minimalist_office_look import label_blue_shader
    >>> label_blue_shader().bind()["roughness"]
    0.4
    """
    return _surface(
        "label_blue",
        "Label blue",
        "Blue ink band on the bottle label.",
        color=(0.25, 0.48, 0.72),
        roughness=0.4,
    )


def cap_shader() -> Shader:
    """Blue plastic cap on the bottle.

    Deeper than the label stripe. Linear color ``(0.15, 0.38, 0.72)``,
    roughness ``0.35``. Dielectric plastic, opaque.

    >>> from waxworks.assets.minimalist_office_look import cap_shader
    >>> cap_shader().bind()["roughness"]
    0.35
    """
    return _surface(
        "cap",
        "Bottle cap",
        "Blue plastic cap.",
        color=(0.15, 0.38, 0.72),
        roughness=0.35,
    )


def lamp_metal_shader() -> Shader:
    """Brushed metal of the task lamp.

    The lamp in the photograph is off, so this is a surface, not a
    light. Linear color ``(0.55, 0.56, 0.57)``, roughness ``0.28``,
    metallic ``0.9``. The base, stem, arm, and shade share it.

    >>> from waxworks.assets.minimalist_office_look import lamp_metal_shader
    >>> lamp_metal_shader().bind()["metallic"]
    0.9
    >>> lamp_metal_shader().bind()["roughness"]
    0.28
    """
    return _surface(
        "lamp_metal",
        "Lamp metal",
        "Brushed metal for the task lamp.",
        color=(0.55, 0.56, 0.57),
        roughness=0.28,
        metallic=0.9,
    )


def plastic_shader() -> Shader:
    """Black plastic of the desk tray and the small box on it.

    Linear color ``(0.05, 0.05, 0.05)``, roughness ``0.45``. Dielectric.
    Both tray parts share this shader.

    >>> from waxworks.assets.minimalist_office_look import plastic_shader
    >>> plastic_shader().bind()["roughness"]
    0.45
    """
    return _surface(
        "plastic",
        "Plastic",
        "Black plastic for the tray and the small box.",
        color=(0.05, 0.05, 0.05),
        roughness=0.45,
    )


def laminate_shader() -> Shader:
    """White laminate of the counter entering the lower right.

    Linear color ``(0.82, 0.82, 0.80)``, roughness ``0.35``. Smoother
    than the plaster and slightly cooler. The dark front lip is
    ``desk_frame_shader``, not this one.

    >>> from waxworks.assets.minimalist_office_look import laminate_shader
    >>> laminate_shader().bind()["roughness"]
    0.35
    """
    return _surface(
        "laminate",
        "Laminate",
        "White counter laminate.",
        color=(0.82, 0.82, 0.80),
        roughness=0.35,
    )


def cable_shader() -> Shader:
    """Black cable leaving the right side of the desk.

    Linear color ``(0.02, 0.02, 0.02)``, roughness ``0.6``. A matte
    rubber. The wall shoe is ``shoe_shader`` and is a separate color.

    >>> from waxworks.assets.minimalist_office_look import cable_shader
    >>> cable_shader().bind()["roughness"]
    0.6
    """
    return _surface(
        "cable",
        "Cable",
        "Matte black cable.",
        color=(0.02, 0.02, 0.02),
        roughness=0.6,
    )


def shoe_shader() -> Shader:
    """Dark shoe molding along the left wall.

    A soft shadow line, not a black stripe. Roughness ``0.6``, linear
    color ``(0.32, 0.30, 0.28)``, just under the concrete so the wall
    meets the floor the way the photograph does. The material name is
    ``shoe``.

    >>> from waxworks.assets.minimalist_office_look import shoe_shader
    >>> shoe_shader().material_name
    'shoe'
    >>> shoe_shader().bind()["roughness"]
    0.6
    """
    return _surface(
        "shoe",
        "Shoe",
        "Soft shadow line where the left wall meets the floor.",
        color=(0.32, 0.30, 0.28),
        roughness=0.6,
    )


def switch_shader() -> Shader:
    """The wall-switch plate on the left wall.

    Off-white plastic, a touch cooler than the plaster. Linear color
    ``(0.90, 0.90, 0.88)``, roughness ``0.4``. A small plate, so the
    color only has to separate from the wall.

    >>> from waxworks.assets.minimalist_office_look import switch_shader
    >>> switch_shader().bind()["roughness"]
    0.4
    """
    return _surface(
        "switch",
        "Switch",
        "Off-white plastic switch plate.",
        color=(0.9, 0.9, 0.88),
        roughness=0.4,
    )


def key_light() -> Light:
    """Large soft key from the left, above the desk.

    The photograph is lit softly from the left, and the left wall is as
    bright as the back wall. This area light washes that wall: world
    location ``(0.2, -0.8, 2.4)``, aimed at ``(-1.5, 1.5, 1.2)``. Energy
    ``90``, square size ``4.5`` m, warm color ``(1.0, 0.96, 0.90)``.
    The floor already matches the photograph from the world alone, so
    the key stays soft instead of pouring onto the concrete. ``kind``
    is ``area``. There is no anchor; the key belongs to the room.

    ``bind`` returns those coordinates. ``produce`` copies them to
    ``location_m`` and ``target_m`` unchanged.

    >>> from waxworks.assets.minimalist_office_look import key_light
    >>> light = key_light()
    >>> light.anchor_placement is None
    True
    >>> light.bind()["energy"]
    90.0
    >>> light.bind()["size_m"]
    4.5
    >>> light.bind()["location_z_m"]
    2.4
    >>> light.bind()["kind"]
    'area'
    """
    return _lamp(
        "key",
        "Key light",
        "Large warm area light from the left.",
        energy=90.0,
        color=(1.0, 0.96, 0.90),
        size_m=4.5,
        location=(0.2, -0.8, 2.4),
        target=(-1.5, 1.5, 1.2),
    )


def door_light() -> Light:
    """Cool area light just behind the door.

    It keeps the lower pane from going black without turning the reeds
    into a lamp. It is anchored to the ``door`` placement. Location
    ``(0.0, 0.55, 1.7)`` and target ``(0.0, -0.4, 1.3)`` are offsets
    from the door origin, in meters, Z up. The door origin is on the
    floor, so Z is the world height. Energy ``12``, size ``0.8`` m,
    color ``(0.75, 0.84, 0.95)``. The bright strip at the top of the
    glass is ``daylight_shader``, not this light.

    With the door at y = 3.88, ``produce`` resolves the location to
    about ``(0.0, 4.43, 1.7)`` and the target to about
    ``(0.0, 3.48, 1.3)``. Move the door and this light follows.

    >>> from waxworks.assets.minimalist_office_look import door_light
    >>> light = door_light()
    >>> light.anchor_placement
    'door'
    >>> light.bind()["energy"]
    12.0
    >>> light.bind()["location_y_m"]
    0.55
    """
    return _lamp(
        "door_light",
        "Door light",
        "Cool area light anchored behind the door.",
        energy=12.0,
        color=(0.75, 0.84, 0.95),
        size_m=0.8,
        location=(0.0, 0.55, 1.7),
        target=(0.0, -0.4, 1.3),
        anchor_placement="door",
    )


def fill_light() -> Light:
    """Weak cool fill from the right.

    Stops the desk's right side from dropping out under the warm key.
    World location ``(1.4, -1.2, 1.6)``, aimed at ``(0.3, 0.6, 0.7)``.
    Energy ``12``, size ``2.2`` m, color ``(0.9, 0.92, 0.95)``. No
    anchor.

    >>> from waxworks.assets.minimalist_office_look import fill_light
    >>> fill_light().bind()["energy"]
    12.0
    >>> fill_light().bind()["size_m"]
    2.2
    """
    return _lamp(
        "fill",
        "Fill light",
        "Weak cool area fill from the right.",
        energy=12.0,
        color=(0.9, 0.92, 0.95),
        size_m=2.2,
        location=(1.4, -1.2, 1.6),
        target=(0.3, 0.6, 0.7),
    )


def office_camera() -> Camera:
    """Camera framed on the still life.

    Focal length ``45`` mm on a ``36`` mm sensor. Location
    ``(-1.15, -2.67, 0.79)``, target ``(-0.63, 0.49, 0.65)``. The lens
    sits near desktop height and a little left of the desk, looking
    toward the door. Far clip is ``40`` m.

    That height is the framing. The photograph crops the doorway at the
    top of the frame and runs the desktop across the middle, with the
    floor line low. A camera up at 1.16 m looking slightly down parks
    the desk in the lower third and leaves a band of wall over the
    door. Dropping the camera onto the desktop puts the door on the top
    edge and the desk top on the horizon. The desk placement is farther
    back so the desktop keeps its size at this focal length.

    The photograph's EXIF focal length is not this number. These knobs
    are the framing. Z is up. The local viewing axis is -Z with Y up.

    >>> from waxworks.assets.minimalist_office_look import office_camera
    >>> camera = office_camera()
    >>> camera.bind()["lens_mm"]
    45.0
    >>> camera.bind()["sensor_width_mm"]
    36.0
    >>> camera.bind()["clip_end_m"]
    40.0
    >>> camera.bind()["location_z_m"]
    0.79
    >>> camera.bind()["location_x_m"]
    -1.15
    """
    return Camera(
        camera_id="waxworks.camera.office",
        object_name="camera",
        label="Office camera",
        summary="45mm camera at desk height, doorway cropped at the top.",
        parameters=camera_parameters(
            lens_mm=45.0,
            sensor_width_mm=36.0,
            clip_end_m=40.0,
            location=(-1.15, -2.67, 0.79),
            target=(-0.63, 0.49, 0.65),
        ),
    )


def office_world() -> World:
    """Faded grade of the photograph.

    Background color ``(0.95, 0.94, 0.91)``, strength ``1.6``, exposure
    ``0.7``. The walls are almost entirely this ambient light. The
    photograph's plaster is near display white (about 210) and the
    floor is a mid gray (about 160), so the world is strong and the key
    is kept soft. This is not a sun and not the key light.

    >>> from waxworks.assets.minimalist_office_look import office_world
    >>> world = office_world()
    >>> world.bind()["strength"]
    1.6
    >>> world.bind()["exposure"]
    0.7
    """
    return World(
        world_id="waxworks.world.office",
        object_name="office",
        label="Office world",
        summary="Near-white background carrying the wall brightness.",
        parameters=world_parameters(
            color=(0.95, 0.94, 0.91),
            strength=1.6,
            exposure=0.7,
        ),
    )


def minimalist_office_look() -> SceneLook:
    """The office look: every meta object above, composed.

    Shaders name textures by id. The door light anchors to the ``door``
    placement. The camera and the world are single objects. Build
    another scene by reusing any of these functions inside a new
    ``SceneLook``.

    >>> from waxworks.assets.minimalist_office_look import minimalist_office_look
    >>> look = minimalist_office_look()
    >>> look.look_id
    'waxworks.look.minimalist_office'
    >>> look.camera.camera_id
    'waxworks.camera.office'
    >>> len(look.shaders)
    24
    >>> len(look.lights)
    3
    """
    return SceneLook(
        look_id="waxworks.look.minimalist_office",
        label="Minimalist office",
        summary=(
            "Textures, shaders, lights, camera, and world for the "
            "minimalist office still life."
        ),
        textures=(
            fine_plaster_grain(),
            concrete_grain(),
            metal_wear(),
            reeded_glass(),
        ),
        shaders=(
            plaster_shader(),
            concrete_shader(),
            room_beyond_shader(),
            trim_shader(),
            door_shader(),
            door_glass_shader(),
            reed_shader(),
            daylight_shader(),
            desk_top_shader(),
            desk_frame_shader(),
            rib_shader(),
            groove_shader(),
            plywood_shader(),
            wood_shader(),
            glass_shader(),
            label_shader(),
            label_blue_shader(),
            cap_shader(),
            lamp_metal_shader(),
            plastic_shader(),
            laminate_shader(),
            cable_shader(),
            shoe_shader(),
            switch_shader(),
        ),
        lights=(key_light(), door_light(), fill_light()),
        camera=office_camera(),
        world=office_world(),
    )


def produce_minimalist_office(
    overrides: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Produce the office scene from catalog placements plus this look.

    Physical placements come from ``waxworks.minimalist_office``. The
    look contributes textures, shaders, lights, the camera, and the
    world. ``overrides`` is forwarded to ``SceneLook.produce``:
    texture, shader, and light overrides are keyed by id; camera and
    world overrides are parameter maps.

    The result is schema ``waxworks.scene_objects/1``. It is not the game
    manifest. ``export.bytes`` on the placements stays null.

    >>> from waxworks.assets.minimalist_office_look import produce_minimalist_office
    >>> document = produce_minimalist_office()
    >>> document["schema"]
    'waxworks.scene_objects/1'
    >>> document["scene_id"]
    'waxworks.minimalist_office'
    >>> ids = [item["placement_id"] for item in document["placements"]]
    >>> ids == [
    ...     "room",
    ...     "door",
    ...     "desk",
    ...     "chair",
    ...     "bottle",
    ...     "tumbler",
    ...     "lamp",
    ...     "tray",
    ...     "counter",
    ...     "switch",
    ... ]
    True
    >>> document["camera"]["parameters"]["lens_mm"]
    45.0
    >>> document["world"]["parameters"]["exposure"]
    0.7
    >>> names = sorted(
    ...     item["material_name"] for item in document["shaders"]
    ... )
    >>> names == [
    ...     "beyond",
    ...     "cable",
    ...     "cap",
    ...     "concrete",
    ...     "daylight",
    ...     "desk_frame",
    ...     "desk_top",
    ...     "door",
    ...     "door_glass",
    ...     "glass",
    ...     "groove",
    ...     "label",
    ...     "label_blue",
    ...     "laminate",
    ...     "lamp_metal",
    ...     "plaster",
    ...     "plastic",
    ...     "plywood",
    ...     "reed_dark",
    ...     "rib",
    ...     "shoe",
    ...     "switch",
    ...     "trim",
    ...     "wood",
    ... ]
    True
    >>> lights = {item["light_id"]: item for item in document["lights"]}
    >>> door = lights["waxworks.light.door_light"]
    >>> [round(value, 2) for value in door["location_m"]]
    [0.0, 4.43, 1.7]
    >>> [round(value, 2) for value in door["target_m"]]
    [0.0, 3.48, 1.3]
    >>> lights["waxworks.light.key"]["parameters"]["energy"]
    90.0
    >>> topped = next(
    ...     item
    ...     for item in document["shaders"]
    ...     if item["material_name"] == "desk_top"
    ... )
    >>> topped["texture_id"]
    'waxworks.texture.metal_wear'
    >>> tuned = produce_minimalist_office({"camera": {"lens_mm": 35}})
    >>> tuned["camera"]["parameters"]["lens_mm"]
    35.0
    >>> from waxworks.assets.compile_error import AssetCompileError
    >>> try:
    ...     produce_minimalist_office({"camera": {"nope": 1}})
    ... except AssetCompileError as exc:
    ...     exc.code
    'unknown_parameter'
    """
    manifest = compile_foundry_request(
        builtin_catalog(),
        {"scene_id": "waxworks.minimalist_office"},
    )
    return minimalist_office_look().produce(manifest, overrides)
