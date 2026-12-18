"""Reusable scene meta objects: textures, shaders, lights, cameras, worlds.

Physical assets stay on ``AssetDefinition`` and keep their mesh parts.
These objects are the other half of a scene. They bind with the same
parameter rules (defaults, ranges, unknown names fail closed) and they
do not carry primitive parts.

A ``SceneLook`` composes them. ``SceneLook.produce`` merges a compiled
physical scene with the bound look and returns schema
``waxworks.scene_objects/1``. The parameterization write-up for each
object is its docstring. Doctests under those docstrings are the
specification.

>>> from waxworks.assets.vocabulary import SCHEMA_SCENE_OBJECTS
>>> SCHEMA_SCENE_OBJECTS
'waxworks.scene_objects/1'
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any

from waxworks.assets.archive_guard import assert_catalog_id_allowed
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.parameter_spec import (
    ParameterSpec,
    bind_parameters,
    coerce_parameter,
)
from waxworks.assets.vocabulary import SCHEMA_SCENE_OBJECTS
from waxworks.models.exhibition import Dependency, Exhibit

_DOTTED = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
_IDENT = re.compile(r"^[a-z][a-z0-9_]*$")

_TEXTURE_PARAMETERS = frozenset(
    {"pattern", "scale", "detail", "noise_roughness", "distortion"}
)
_SHADER_PARAMETERS = frozenset(
    {
        "base_r",
        "base_g",
        "base_b",
        "roughness",
        "metallic",
        "transmission",
        "ior",
        "emission_strength",
        "bump",
        "surface",
    }
)
_LIGHT_PARAMETERS = frozenset(
    {
        "kind",
        "energy",
        "color_r",
        "color_g",
        "color_b",
        "size_m",
        "location_x_m",
        "location_y_m",
        "location_z_m",
        "target_x_m",
        "target_y_m",
        "target_z_m",
    }
)
_CAMERA_PARAMETERS = frozenset(
    {
        "lens_mm",
        "sensor_width_mm",
        "clip_end_m",
        "location_x_m",
        "location_y_m",
        "location_z_m",
        "target_x_m",
        "target_y_m",
        "target_z_m",
    }
)
_WORLD_PARAMETERS = frozenset(
    {"color_r", "color_g", "color_b", "strength", "exposure"}
)
_OVERRIDE_GROUPS = frozenset({"textures", "shaders", "lights", "camera", "world"})

__all__ = [
    "Camera",
    "Light",
    "SceneLook",
    "Shader",
    "Texture",
    "World",
    "camera_parameters",
    "light_parameters",
    "shader_parameters",
    "texture_parameters",
    "world_parameters",
]


def _dotted(value: object, what: str) -> str:
    if not isinstance(value, str) or _DOTTED.fullmatch(value) is None:
        raise AssetCompileError(
            "bad_type",
            f"{what} must be a dotted id, got {value!r}",
        )
    assert_catalog_id_allowed(value)
    return value


def _optional_dotted(value: object, what: str) -> str:
    if value is None or value == "":
        return ""
    return _dotted(value, what)


def _ident(value: object, what: str) -> str:
    if not isinstance(value, str) or _IDENT.fullmatch(value) is None:
        raise AssetCompileError(
            "bad_type",
            f"{what} must be a lowercase identifier, got {value!r}",
        )
    return value


def _text(value: object, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AssetCompileError("bad_type", f"{what} must be text")
    return value.strip()


def _number(
    name: str,
    description: str,
    default: float,
    minimum: float,
    maximum: float,
    unit: str | None = None,
) -> ParameterSpec:
    spec = ParameterSpec(
        name=name,
        kind="number",
        description=description,
        default=float(default),
        minimum=minimum,
        maximum=maximum,
        unit=unit,
    )
    coerce_parameter(spec, spec.default)
    return spec


def _choice(
    name: str,
    description: str,
    default: str,
    choices: tuple[str, ...],
) -> ParameterSpec:
    spec = ParameterSpec(
        name=name,
        kind="choice",
        description=description,
        default=default,
        choices=choices,
    )
    coerce_parameter(spec, spec.default)
    return spec


def _rgb(
    prefix: str,
    color: tuple[float, float, float],
    what: str,
) -> tuple[ParameterSpec, ...]:
    channels = (("r", "Red"), ("g", "Green"), ("b", "Blue"))
    return tuple(
        _number(
            f"{prefix}_{channel}",
            f"{label} channel of {what}, linear, from 0 to 1.",
            value,
            0.0,
            1.0,
        )
        for (channel, label), value in zip(channels, color)
    )


def _xyz(
    prefix: str,
    values: tuple[float, float, float],
    description: str,
) -> tuple[ParameterSpec, ...]:
    axes = (("x", "X"), ("y", "Y"), ("z", "Z"))
    return tuple(
        _number(
            f"{prefix}_{axis}_m",
            f"{description} {label}, in meters. Z is up.",
            value,
            -100.0,
            100.0,
            "m",
        )
        for (axis, label), value in zip(axes, values)
    )


def _parameter_tuple(value: object, what: str) -> tuple[ParameterSpec, ...]:
    if not isinstance(value, tuple) or not value:
        raise AssetCompileError("bad_type", f"{what} needs parameters")
    for item in value:
        if not isinstance(item, ParameterSpec):
            raise AssetCompileError(
                "bad_type",
                f"{what} parameters must be ParameterSpec values",
            )
    return value


def _require_names(
    parameters: tuple[ParameterSpec, ...],
    expected: frozenset[str],
    what: str,
) -> None:
    names = [spec.name for spec in parameters]
    if len(names) != len(set(names)):
        raise AssetCompileError("bad_type", f"{what} parameter names must be unique")
    if set(names) != expected:
        raise AssetCompileError(
            "bad_type",
            f"{what} parameters must be {sorted(expected)}",
        )


def _unique(values: list[str], what: str) -> None:
    seen: set[str] = set()
    for value in values:
        if value in seen:
            raise AssetCompileError("bad_type", f"duplicate {what} {value!r}")
        seen.add(value)


def texture_parameters(
    *,
    pattern: str = "noise",
    scale: float = 5.0,
    detail: float = 2.0,
    noise_roughness: float = 0.5,
    distortion: float = 0.0,
) -> tuple[ParameterSpec, ...]:
    """Build the parameter schema shared by every texture.

    ``pattern`` is ``noise`` or ``wave``. ``scale`` is the feature
    frequency: noise cycles, or wave bands. ``detail``,
    ``noise_roughness``, and ``distortion`` apply to ``noise``. A wave
    texture keeps them so one schema covers both patterns; a realizer
    reads ``scale`` for the bands and ignores the noise-only knobs.

    Defaults use noise scale 5 and detail 2.
    An office grain passes its own scale and detail.

    >>> from waxworks.assets.meta_object import texture_parameters
    >>> texture_parameters(scale=12.0, detail=6.0)[1].default
    12.0
    >>> from waxworks.assets.compile_error import AssetCompileError
    >>> try:
    ...     texture_parameters(pattern="marble")
    ... except AssetCompileError as exc:
    ...     exc.code
    'bad_choice'
    """
    return (
        _choice(
            "pattern",
            "noise is grain. wave is bands, and scale is the band frequency.",
            pattern,
            ("noise", "wave"),
        ),
        _number(
            "scale",
            "Feature frequency. Noise cycles, or wave bands.",
            scale,
            0.0,
            1000.0,
        ),
        _number(
            "detail",
            "Noise detail. Unused when pattern is wave.",
            detail,
            0.0,
            16.0,
        ),
        _number(
            "noise_roughness",
            "Noise roughness, from 0 to 1. Unused when pattern is wave.",
            noise_roughness,
            0.0,
            1.0,
        ),
        _number(
            "distortion",
            "Noise distortion. Unused when pattern is wave.",
            distortion,
            0.0,
            10.0,
        ),
    )


def shader_parameters(
    *,
    color: tuple[float, float, float],
    roughness: float = 0.5,
    metallic: float = 0.0,
    transmission: float = 0.0,
    ior: float = 1.45,
    emission_strength: float = 0.0,
    bump: float = 0.0,
    surface: str = "principled",
) -> tuple[ParameterSpec, ...]:
    """Build the parameter schema shared by every shader.

    See ``Shader`` for how the knobs interact. ``color`` is required
    because a surface with no authored color is not a shader yet.

    >>> from waxworks.assets.meta_object import shader_parameters
    >>> names = [spec.name for spec in shader_parameters(color=(0.1, 0.2, 0.3))]
    >>> names[:3]
    ['base_r', 'base_g', 'base_b']
    >>> names[-1]
    'surface'
    """
    return (
        *_rgb("base", color, "the surface color"),
        _number(
            "roughness",
            "Microfacet roughness from 0 (mirror) to 1 (matte).",
            roughness,
            0.0,
            1.0,
        ),
        _number(
            "metallic",
            "Metallic weight from 0 (dielectric) to 1 (metal).",
            metallic,
            0.0,
            1.0,
        ),
        _number(
            "transmission",
            "Transmission weight from 0 (opaque) to 1 (clear).",
            transmission,
            0.0,
            1.0,
        ),
        _number(
            "ior",
            "Index of refraction. Used when transmission is above 0.",
            ior,
            1.0,
            3.0,
        ),
        _number(
            "emission_strength",
            "Emission strength. The base color is the emission color.",
            emission_strength,
            0.0,
            100.0,
        ),
        _number(
            "bump",
            "Bump strength applied from texture_id. 0 is a flat color.",
            bump,
            0.0,
            1.0,
        ),
        _choice(
            "surface",
            "principled is a Principled BSDF. emission is an emission shader.",
            surface,
            ("principled", "emission"),
        ),
    )


def light_parameters(
    *,
    energy: float,
    color: tuple[float, float, float],
    size_m: float,
    location: tuple[float, float, float],
    target: tuple[float, float, float],
    kind: str = "area",
) -> tuple[ParameterSpec, ...]:
    """Build the parameter schema shared by every light.

    See ``Light`` for anchor offsets versus world coordinates. ``kind``
    is ``area`` or ``point``. ``size_m`` is the square size of an area
    light and is ignored for a point light.

    >>> from waxworks.assets.meta_object import light_parameters
    >>> light_parameters(
    ...     energy=10.0,
    ...     color=(1.0, 1.0, 1.0),
    ...     size_m=1.0,
    ...     location=(0.0, 0.0, 2.0),
    ...     target=(0.0, 0.0, 0.0),
    ... )[0].default
    'area'
    """
    return (
        _choice(
            "kind",
            "area is a square aimed at the target. point is omnidirectional.",
            kind,
            ("area", "point"),
        ),
        _number(
            "energy",
            "Light energy in the realizer's units.",
            energy,
            0.0,
            100000.0,
        ),
        *_rgb("color", color, "the light color"),
        _number(
            "size_m",
            "Square size of an area light, in meters. Ignored for a point light.",
            size_m,
            0.01,
            50.0,
            "m",
        ),
        *_xyz("location", location, "Light location"),
        *_xyz("target", target, "Aim point"),
    )


def camera_parameters(
    *,
    lens_mm: float = 50.0,
    sensor_width_mm: float = 36.0,
    clip_end_m: float = 40.0,
    location: tuple[float, float, float] = (0.0, -2.0, 1.5),
    target: tuple[float, float, float] = (0.0, 0.0, 1.0),
) -> tuple[ParameterSpec, ...]:
    """Build the parameter schema shared by every camera.

    ``lens_mm`` is the focal length. ``sensor_width_mm`` is the sensor
    width; a realizer derives the height from the image aspect.
    ``clip_end_m`` is the far clip in meters. Location and target are
    world meters, Z up. The camera looks from the location toward the
    target.

    >>> from waxworks.assets.meta_object import camera_parameters
    >>> camera_parameters(lens_mm=40.0)[0].name
    'lens_mm'
    >>> camera_parameters(lens_mm=40.0)[0].default
    40.0
    """
    return (
        _number(
            "lens_mm",
            "Focal length in millimeters.",
            lens_mm,
            10.0,
            200.0,
        ),
        _number(
            "sensor_width_mm",
            "Sensor width in millimeters. Height follows the image aspect.",
            sensor_width_mm,
            1.0,
            100.0,
        ),
        _number(
            "clip_end_m",
            "Far clip distance in meters.",
            clip_end_m,
            0.1,
            10000.0,
            "m",
        ),
        *_xyz("location", location, "Camera location"),
        *_xyz("target", target, "Camera aim point"),
    )


def world_parameters(
    *,
    color: tuple[float, float, float] = (0.5, 0.5, 0.5),
    strength: float = 1.0,
    exposure: float = 0.0,
) -> tuple[ParameterSpec, ...]:
    """Build the parameter schema shared by every world.

    ``color`` is the background radiance color, linear RGB.
    ``strength`` scales that background. ``exposure`` is a view bias a
    realizer applies on top of the strength. Negative exposure darkens.

    >>> from waxworks.assets.meta_object import world_parameters
    >>> world_parameters(exposure=0.35)[-1].default
    0.35
    """
    return (
        *_rgb("color", color, "the background color"),
        _number(
            "strength",
            "Background strength.",
            strength,
            0.0,
            50.0,
        ),
        _number(
            "exposure",
            "View exposure bias. Negative darkens.",
            exposure,
            -10.0,
            10.0,
        ),
    )


@dataclass(frozen=True)
class Texture:
    """A reusable procedural texture.

    A texture has no mesh and no placement. Shaders reference it by
    ``texture_id`` when they want grain or bands. The same texture can
    feed several shaders; each shader decides how strong the bump is.

    Parameters
    ----------
    pattern
        ``noise`` or ``wave``.
    scale
        Feature frequency. For noise this is the noise scale. For wave
        it is the band frequency.
    detail
        Noise octaves. Present on a wave texture and unused there.
    noise_roughness
        Noise roughness, 0 to 1.
    distortion
        How far the noise warps. 0 is a regular field.

    Examples
    --------
    >>> from waxworks.assets.meta_object import Texture, texture_parameters
    >>> grain = Texture(
    ...     texture_id="waxworks.texture.example",
    ...     label="Example grain",
    ...     summary="A coarse noise field.",
    ...     parameters=texture_parameters(scale=8.0, detail=4.0),
    ... )
    >>> grain.bind()["scale"]
    8.0
    >>> grain.bind({"scale": 3})["scale"]
    3.0
    """

    texture_id: str
    label: str
    summary: str
    parameters: Annotated[tuple[ParameterSpec, ...], Dependency("Parameter schema")]

    def __post_init__(self) -> None:
        object.__setattr__(self, "texture_id", _dotted(self.texture_id, "texture id"))
        object.__setattr__(self, "label", _text(self.label, "texture label"))
        object.__setattr__(self, "summary", _text(self.summary, "texture summary"))
        object.__setattr__(
            self,
            "parameters",
            _parameter_tuple(self.parameters, self.texture_id),
        )
        _require_names(self.parameters, _TEXTURE_PARAMETERS, self.texture_id)
        self.bind()

    def bind(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return bound parameters. Unknown names fail closed."""
        return bind_parameters(self.parameters, overrides or {})

    def to_dict(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return the bound texture. The schema stays on this object."""
        return {
            "texture_id": self.texture_id,
            "label": self.label,
            "summary": self.summary,
            "parameters": self.bind(overrides),
        }


@Exhibit(collections=("materials",))
@dataclass(frozen=True)
class Shader:
    """A reusable surface: principled or emission.

    Colors are linear RGB, written straight onto a shader node. They
    are not sRGB swatches. Lengths are not part of a shader. A shader
    is reused by naming its ``material_name`` from a realizer, or by
    placing the same object in another ``SceneLook``.

    Parameters
    ----------
    base_r, base_g, base_b
        Linear surface color, each from 0 to 1. When ``surface`` is
        ``emission``, this is the emission color.
    roughness
        Microfacet roughness. 0 is a mirror and 1 is matte. Ignored
        when ``surface`` is ``emission``.
    metallic
        0 is dielectric, 1 is metal. Ignored for emission.
    transmission
        0 is opaque, 1 is clear. Ignored for emission.
    ior
        Index of refraction, used when transmission is above 0.
    emission_strength
        Strength of an emission surface. 0 on a principled surface.
    bump
        Strength of the normal from ``texture_id``. Above 0 requires a
        texture, and that texture's pattern must be ``noise`` once the
        shader is placed in a look.
    surface
        ``principled`` or ``emission``.

    ``texture_id`` is empty when the shader is a flat color. It is a
    reference, not a parameter, so several shaders can share one texture
    while binding different bump strengths.

    Examples
    --------
    >>> from waxworks.assets.meta_object import Shader, shader_parameters
    >>> gray = Shader(
    ...     shader_id="waxworks.shader.example",
    ...     material_name="example",
    ...     label="Example gray",
    ...     summary="A flat mid gray.",
    ...     parameters=shader_parameters(color=(0.5, 0.5, 0.5), roughness=0.8),
    ... )
    >>> gray.bind()["roughness"]
    0.8
    >>> from waxworks.assets.compile_error import AssetCompileError
    >>> try:
    ...     gray.bind({"shine": 1})
    ... except AssetCompileError as exc:
    ...     exc.code
    'unknown_parameter'
    >>> try:
    ...     Shader(
    ...         shader_id="waxworks.shader.bad",
    ...         material_name="bad",
    ...         label="Bad",
    ...         summary="Bump with no texture.",
    ...         parameters=shader_parameters(color=(1.0, 1.0, 1.0), bump=0.2),
    ...     )
    ... except AssetCompileError as exc:
    ...     exc.code
    'bad_type'
    """

    shader_id: str
    material_name: str
    label: str
    summary: str
    parameters: Annotated[tuple[ParameterSpec, ...], Dependency("Parameter schema")]
    texture_id: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "shader_id", _dotted(self.shader_id, "shader id"))
        object.__setattr__(
            self,
            "material_name",
            _ident(self.material_name, "material name"),
        )
        object.__setattr__(self, "label", _text(self.label, "shader label"))
        object.__setattr__(self, "summary", _text(self.summary, "shader summary"))
        object.__setattr__(
            self,
            "texture_id",
            _optional_dotted(self.texture_id, "texture id"),
        )
        object.__setattr__(
            self,
            "parameters",
            _parameter_tuple(self.parameters, self.shader_id),
        )
        _require_names(self.parameters, _SHADER_PARAMETERS, self.shader_id)
        bound = self.bind()
        if bound["bump"] > 0.0 and not self.texture_id:
            raise AssetCompileError(
                "bad_type",
                f"{self.shader_id} bump needs a texture_id",
            )

    def bind(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return bound parameters. Unknown names fail closed."""
        return bind_parameters(self.parameters, overrides or {})

    def to_dict(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return the bound shader. The schema stays on this object."""
        return {
            "shader_id": self.shader_id,
            "material_name": self.material_name,
            "label": self.label,
            "summary": self.summary,
            "texture_id": self.texture_id,
            "parameters": self.bind(overrides),
        }


# Both types are now defined, so the compatibility target is a real type.
Exhibit(collections=("textures",), applies_to=(Shader,))(Texture)


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Light:
    """A reusable light.

    An area light is a square aimed at its target, using a track of
    local -Z toward the target with Y up. A point light sits at the
    location and does not use the size. Office lights are area lights.
    A realizer that only builds area lights should refuse ``point``.

    Location and target are world meters when ``anchor_placement`` is
    omitted. When it is set, both are offsets from that placement's
    origin, in the same Z-up frame. Moving the placement moves the
    light. The offset is what ``bind`` returns. ``produce`` adds the
    placement and stores the world point on ``location_m`` and
    ``target_m``.

    Parameters
    ----------
    kind
        ``area`` or ``point``.
    energy
        Realizer energy. 0 is off.
    color_r, color_g, color_b
        Linear light color, each from 0 to 1.
    size_m
        Edge length of a square area light, in meters.
    location_x_m, location_y_m, location_z_m
        World position, or an offset from ``anchor_placement``.
    target_x_m, target_y_m, target_z_m
        Aim point, in the same frame as the location.

    Examples
    --------
    >>> from waxworks.assets.meta_object import Light, light_parameters
    >>> lamp = Light(
    ...     light_id="waxworks.light.example",
    ...     object_name="example",
    ...     label="Example key",
    ...     summary="A dim area light at the ceiling.",
    ...     parameters=light_parameters(
    ...         energy=5.0,
    ...         color=(1.0, 0.95, 0.9),
    ...         size_m=0.5,
    ...         location=(0.0, 0.0, 2.4),
    ...         target=(0.0, 0.0, 0.0),
    ...     ),
    ... )
    >>> lamp.bind()["energy"]
    5.0
    >>> lamp.anchor_placement is None
    True
    """

    light_id: str
    object_name: str
    label: str
    summary: str
    parameters: Annotated[tuple[ParameterSpec, ...], Dependency("Parameter schema")]
    anchor_placement: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "light_id", _dotted(self.light_id, "light id"))
        object.__setattr__(self, "object_name", _ident(self.object_name, "light name"))
        object.__setattr__(self, "label", _text(self.label, "light label"))
        object.__setattr__(self, "summary", _text(self.summary, "light summary"))
        anchor = self.anchor_placement
        if anchor is not None:
            object.__setattr__(self, "anchor_placement", _ident(anchor, "anchor placement"))
        object.__setattr__(
            self,
            "parameters",
            _parameter_tuple(self.parameters, self.light_id),
        )
        _require_names(self.parameters, _LIGHT_PARAMETERS, self.light_id)
        self.bind()

    def bind(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return bound parameters. Unknown names fail closed."""
        return bind_parameters(self.parameters, overrides or {})

    def to_dict(
        self,
        overrides: Mapping[str, Any] | None = None,
        *,
        origin_m: tuple[float, float, float] | None = None,
    ) -> dict[str, Any]:
        """Return the light, with location and target in world meters."""
        bound = self.bind(overrides)
        location = (
            bound["location_x_m"],
            bound["location_y_m"],
            bound["location_z_m"],
        )
        target = (
            bound["target_x_m"],
            bound["target_y_m"],
            bound["target_z_m"],
        )
        if self.anchor_placement is not None:
            if origin_m is None:
                raise AssetCompileError(
                    "unknown_placement",
                    f"{self.light_id} anchor {self.anchor_placement!r} is not in the scene",
                )
            location = tuple(a + b for a, b in zip(origin_m, location))
            target = tuple(a + b for a, b in zip(origin_m, target))
        return {
            "light_id": self.light_id,
            "object_name": self.object_name,
            "label": self.label,
            "summary": self.summary,
            "anchor_placement": self.anchor_placement,
            "parameters": bound,
            "location_m": list(location),
            "target_m": list(target),
        }


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Camera:
    """A reusable camera.

    One look has one camera. Another look reuses the class with
    different parameters, or reuses a camera function from a scene
    module. The frame is Z up. The camera looks from ``location`` toward
    ``target``. The local viewing axis is -Z with local Y up.

    Parameters
    ----------
    lens_mm
        Focal length in millimeters.
    sensor_width_mm
        Sensor width in millimeters. The sensor height follows the
        rendered aspect, so this knob sets the horizontal field of view.
    clip_end_m
        Far clip, in meters.
    location_x_m, location_y_m, location_z_m
        Camera position in world meters.
    target_x_m, target_y_m, target_z_m
        Aim point in world meters.

    Examples
    --------
    >>> from waxworks.assets.meta_object import Camera, camera_parameters
    >>> camera = Camera(
    ...     camera_id="waxworks.camera.example",
    ...     object_name="camera",
    ...     label="Example camera",
    ...     summary="A 35mm camera.",
    ...     parameters=camera_parameters(lens_mm=35.0),
    ... )
    >>> camera.bind()["lens_mm"]
    35.0
    >>> camera.bind()["sensor_width_mm"]
    36.0
    """

    camera_id: str
    object_name: str
    label: str
    summary: str
    parameters: Annotated[tuple[ParameterSpec, ...], Dependency("Parameter schema")]

    def __post_init__(self) -> None:
        object.__setattr__(self, "camera_id", _dotted(self.camera_id, "camera id"))
        object.__setattr__(
            self,
            "object_name",
            _ident(self.object_name, "camera name"),
        )
        object.__setattr__(self, "label", _text(self.label, "camera label"))
        object.__setattr__(self, "summary", _text(self.summary, "camera summary"))
        object.__setattr__(
            self,
            "parameters",
            _parameter_tuple(self.parameters, self.camera_id),
        )
        _require_names(self.parameters, _CAMERA_PARAMETERS, self.camera_id)
        self.bind()

    def bind(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return bound parameters. Unknown names fail closed."""
        return bind_parameters(self.parameters, overrides or {})

    def to_dict(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return the bound camera, with location and target in world meters."""
        bound = self.bind(overrides)
        return {
            "camera_id": self.camera_id,
            "object_name": self.object_name,
            "label": self.label,
            "summary": self.summary,
            "parameters": bound,
            "location_m": [
                bound["location_x_m"],
                bound["location_y_m"],
                bound["location_z_m"],
            ],
            "target_m": [
                bound["target_x_m"],
                bound["target_y_m"],
                bound["target_z_m"],
            ],
        }


@Exhibit(gallery=False)
@dataclass(frozen=True)
class World:
    """A reusable background and exposure.

    The world is the ambient grade of a scene: a background color, a
    strength, and an exposure bias. It is not a mesh light. Emissive
    surfaces and area lights are separate objects, so a scene can turn
    the room glow up without retinting the key light.

    Parameters
    ----------
    color_r, color_g, color_b
        Linear background color, each from 0 to 1.
    strength
        Background strength. 0 is black.
    exposure
        View exposure bias added by a realizer. Negative darkens.

    Examples
    --------
    >>> from waxworks.assets.meta_object import World, world_parameters
    >>> world = World(
    ...     world_id="waxworks.world.example",
    ...     object_name="world",
    ...     label="Example world",
    ...     summary="A neutral gray background.",
    ...     parameters=world_parameters(strength=0.2, exposure=-0.5),
    ... )
    >>> world.bind()["strength"]
    0.2
    >>> world.bind()["exposure"]
    -0.5
    """

    world_id: str
    object_name: str
    label: str
    summary: str
    parameters: Annotated[tuple[ParameterSpec, ...], Dependency("Parameter schema")]

    def __post_init__(self) -> None:
        object.__setattr__(self, "world_id", _dotted(self.world_id, "world id"))
        object.__setattr__(self, "object_name", _ident(self.object_name, "world name"))
        object.__setattr__(self, "label", _text(self.label, "world label"))
        object.__setattr__(self, "summary", _text(self.summary, "world summary"))
        object.__setattr__(
            self,
            "parameters",
            _parameter_tuple(self.parameters, self.world_id),
        )
        _require_names(self.parameters, _WORLD_PARAMETERS, self.world_id)
        self.bind()

    def bind(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return bound parameters. Unknown names fail closed."""
        return bind_parameters(self.parameters, overrides or {})

    def to_dict(self, overrides: Mapping[str, Any] | None = None) -> dict[str, Any]:
        """Return the bound world."""
        return {
            "world_id": self.world_id,
            "object_name": self.object_name,
            "label": self.label,
            "summary": self.summary,
            "parameters": self.bind(overrides),
        }


def _member_tuple(value: object, kind: type, what: str) -> tuple[Any, ...]:
    if not isinstance(value, tuple):
        raise AssetCompileError("bad_type", f"{what} must be a tuple")
    for item in value:
        if not isinstance(item, kind):
            raise AssetCompileError(
                "bad_type",
                f"{what} must contain {kind.__name__} values",
            )
    return value


def _override_map(raw: object) -> dict[str, Any]:
    if raw is None:
        return {}
    if not isinstance(raw, Mapping):
        raise AssetCompileError("bad_type", "overrides must be an object")
    unknown = sorted(set(raw) - _OVERRIDE_GROUPS)
    if unknown:
        raise AssetCompileError(
            "unknown_parameter",
            f"unknown override group {unknown[0]!r}",
        )
    return dict(raw)


def _group(overrides: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    raw = overrides.get(key) or {}
    if not isinstance(raw, Mapping):
        raise AssetCompileError("bad_type", f"override {key} must be an object")
    return raw


def _id_overrides(
    group: Mapping[str, Any],
    object_id: str,
    known: set[str],
) -> Mapping[str, Any]:
    extra = sorted(set(group) - known)
    if extra:
        raise AssetCompileError(
            "unknown_parameter",
            f"unknown override {extra[0]!r}",
        )
    raw = group.get(object_id) or {}
    if not isinstance(raw, Mapping):
        raise AssetCompileError(
            "bad_type",
            f"override {object_id!r} must be an object",
        )
    return raw


def _placement_origins(
    placements: object,
) -> dict[str, tuple[float, float, float]]:
    if not isinstance(placements, list) or not placements:
        raise AssetCompileError("bad_type", "scene manifest needs placements")
    origins: dict[str, tuple[float, float, float]] = {}
    for item in placements:
        if not isinstance(item, Mapping):
            raise AssetCompileError("bad_type", "placement must be an object")
        placement_id = item.get("placement_id")
        if not isinstance(placement_id, str) or not placement_id:
            raise AssetCompileError("bad_type", "placement needs a placement_id")
        if placement_id in origins:
            raise AssetCompileError(
                "bad_type",
                f"duplicate placement {placement_id!r}",
            )
        location = item.get("location_m")
        if not isinstance(location, (list, tuple)) or len(location) != 3:
            raise AssetCompileError(
                "bad_type",
                f"placement {placement_id!r} location_m must be three meters",
            )
        coords: list[float] = []
        for axis in location:
            if isinstance(axis, bool) or not isinstance(axis, (int, float)):
                raise AssetCompileError(
                    "bad_type",
                    f"placement {placement_id!r} location_m must be three meters",
                )
            coords.append(float(axis))
        origins[placement_id] = (coords[0], coords[1], coords[2])
    return origins


@Exhibit(gallery=False)
@dataclass(frozen=True)
class SceneLook:
    """Textures, shaders, lights, one camera, and one world.

    ``produce`` is how a scene is built from Python objects. Pass a
    compiled physical scene (``scene_id`` and ``placements``). The
    result is schema ``waxworks.scene_objects/1``: those placements,
    unchanged, plus the bound look. The game manifest stays
    ``waxworks.game_scene/1`` and does not gain look fields.

    Overrides are optional. ``textures``, ``shaders``, and ``lights``
    map an id to a parameter map. ``camera`` and ``world`` are parameter
    maps, because a look has one of each. Unknown ids, unknown groups,
    and unknown parameter names fail closed.

    A shader bump above 0 must name a texture in this look, and that
    texture's bound pattern must be ``noise``.

    Examples
    --------
    >>> from waxworks.assets.meta_object import Camera, SceneLook, World, camera_parameters, world_parameters
    >>> look = SceneLook(
    ...     look_id="waxworks.look.example",
    ...     label="Example",
    ...     summary="A camera and a world, with no surfaces.",
    ...     textures=(),
    ...     shaders=(),
    ...     lights=(),
    ...     camera=Camera(
    ...         camera_id="waxworks.camera.example",
    ...         object_name="camera",
    ...         label="Example camera",
    ...         summary="A 50mm camera.",
    ...         parameters=camera_parameters(lens_mm=50.0),
    ...     ),
    ...     world=World(
    ...         world_id="waxworks.world.example",
    ...         object_name="world",
    ...         label="Example world",
    ...         summary="A neutral gray background.",
    ...         parameters=world_parameters(),
    ...     ),
    ... )
    >>> document = look.produce(
    ...     {
    ...         "scene_id": "waxworks.example",
    ...         "placements": [
    ...             {"placement_id": "room", "location_m": [0.0, 0.0, 0.0]},
    ...         ],
    ...     }
    ... )
    >>> document["schema"]
    'waxworks.scene_objects/1'
    >>> document["camera"]["parameters"]["lens_mm"]
    50.0
    >>> document["placements"][0]["placement_id"]
    'room'
    """

    look_id: str
    label: str
    summary: str
    textures: Annotated[tuple[Texture, ...], Dependency("Procedural surface inputs")]
    shaders: Annotated[tuple[Shader, ...], Dependency("Bound material definitions")]
    lights: Annotated[tuple[Light, ...], Dependency("Lighting rig")]
    camera: Annotated[Camera, Dependency("Scene camera")]
    world: Annotated[World, Dependency("Environment")]

    def __post_init__(self) -> None:
        object.__setattr__(self, "look_id", _dotted(self.look_id, "look id"))
        object.__setattr__(self, "label", _text(self.label, "look label"))
        object.__setattr__(self, "summary", _text(self.summary, "look summary"))
        object.__setattr__(self, "textures", _member_tuple(self.textures, Texture, "textures"))
        object.__setattr__(self, "shaders", _member_tuple(self.shaders, Shader, "shaders"))
        object.__setattr__(self, "lights", _member_tuple(self.lights, Light, "lights"))
        if not isinstance(self.camera, Camera):
            raise AssetCompileError("bad_type", "look needs a Camera")
        if not isinstance(self.world, World):
            raise AssetCompileError("bad_type", "look needs a World")
        _unique([item.texture_id for item in self.textures], "texture id")
        _unique([item.shader_id for item in self.shaders], "shader id")
        _unique([item.material_name for item in self.shaders], "material name")
        _unique([item.light_id for item in self.lights], "light id")
        _unique([item.object_name for item in self.lights], "light name")
        self._check_shader_textures()

    def _check_shader_textures(self) -> None:
        textures = {item.texture_id: item for item in self.textures}
        for shader in self.shaders:
            self._require_bump_texture(shader, shader.bind(), textures, {})

    def _require_bump_texture(
        self,
        shader: Shader,
        bound: Mapping[str, Any],
        textures: Mapping[str, Texture],
        texture_group: Mapping[str, Any],
    ) -> None:
        if shader.texture_id and shader.texture_id not in textures:
            raise AssetCompileError(
                "unknown_texture",
                f"{shader.shader_id} names unknown texture {shader.texture_id!r}",
            )
        if bound["bump"] <= 0.0:
            return
        if not shader.texture_id:
            raise AssetCompileError(
                "bad_type",
                f"{shader.shader_id} bump needs a texture_id",
            )
        pattern = textures[shader.texture_id].bind(
            _id_overrides(texture_group, shader.texture_id, set(textures))
        )["pattern"]
        if pattern != "noise":
            raise AssetCompileError(
                "bad_type",
                f"{shader.shader_id} bump texture must use pattern noise",
            )

    def produce(
        self,
        scene_manifest: Mapping[str, Any],
        overrides: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Bind this look onto a physical scene and return the document.

        ``scene_manifest`` supplies ``scene_id`` and ``placements``.
        Placements pass through, including each placement's asset
        manifest. Lights with ``anchor_placement`` add that placement's
        ``location_m`` to their authored location and target.
        """
        if not isinstance(scene_manifest, Mapping):
            raise AssetCompileError("bad_type", "scene manifest must be an object")
        scene_id = scene_manifest.get("scene_id")
        if not isinstance(scene_id, str) or not scene_id.strip():
            raise AssetCompileError("bad_type", "scene manifest needs a scene_id")
        placements = scene_manifest.get("placements")
        origins = _placement_origins(placements)
        applied = _override_map(overrides)
        texture_group = _group(applied, "textures")
        shader_group = _group(applied, "shaders")
        light_group = _group(applied, "lights")
        camera_group = _group(applied, "camera")
        world_group = _group(applied, "world")
        texture_ids = {item.texture_id for item in self.textures}
        shader_ids = {item.shader_id for item in self.shaders}
        light_ids = {item.light_id for item in self.lights}
        _id_overrides(texture_group, "", texture_ids)
        _id_overrides(shader_group, "", shader_ids)
        _id_overrides(light_group, "", light_ids)
        textures_by_id = {item.texture_id: item for item in self.textures}
        textures = [
            item.to_dict(_id_overrides(texture_group, item.texture_id, texture_ids))
            for item in self.textures
        ]
        shaders = []
        for item in self.shaders:
            bound_overrides = _id_overrides(shader_group, item.shader_id, shader_ids)
            self._require_bump_texture(
                item,
                item.bind(bound_overrides),
                textures_by_id,
                texture_group,
            )
            shaders.append(item.to_dict(bound_overrides))
        lights = []
        for item in self.lights:
            origin = None
            if item.anchor_placement is not None:
                origin = origins.get(item.anchor_placement)
            lights.append(
                item.to_dict(
                    _id_overrides(light_group, item.light_id, light_ids),
                    origin_m=origin,
                )
            )
        return {
            "schema": SCHEMA_SCENE_OBJECTS,
            "look_id": self.look_id,
            "label": self.label,
            "summary": self.summary,
            "scene_id": scene_id,
            "placements": list(placements) if isinstance(placements, list) else [],
            "textures": textures,
            "shaders": shaders,
            "lights": lights,
            "camera": self.camera.to_dict(camera_group),
            "world": self.world.to_dict(world_group),
        }
