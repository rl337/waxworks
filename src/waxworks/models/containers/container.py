"""Semantic container hierarchy with validated, explicit mesh parameters."""

import math
from dataclasses import dataclass, replace
from typing import Annotated

from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.dimension_expr import evaluate_dimension
from waxworks.assets.parameter_spec import coerce_parameter
from waxworks.mesh_preview.container_mesh import Mesh, lathe
from waxworks.models.base import MeshObject, validate_segments
from waxworks.models.containers.components import CanLid, PullTab, SwingClosure
from waxworks.models.containers.parameters import CONTAINER_CONSTRAINTS, dimension_specs
from waxworks.models.containers.weathering import BottleStudy, WeatheredBottle
from waxworks.models.exhibition import Dependency, Exhibit, SvgView
from waxworks.models.lathe_profile import RadialProfile


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Container(MeshObject):
    """Common dimensions in metres; validated against the catalog parameter contract."""

    diameter_m: float
    height_m: float
    wall_m: float
    profile: tuple[tuple[float, float], ...]
    role: str
    radial_profile: Annotated[RadialProfile | None, Dependency("Optional fitted exterior curve")] = None
    profile_segments: int = 128

    def __post_init__(self):
        if (
            type(self.profile_segments) is not int
            or not 4 <= self.profile_segments <= 512
        ):
            raise ValueError("profile_segments must be an integer in [4,512]")
        values = {}
        for spec in dimension_specs(self.diameter_m, self.height_m, self.wall_m):
            values[spec.name] = coerce_parameter(spec, getattr(self, spec.name))
            object.__setattr__(self, spec.name, values[spec.name])
        for constraint in CONTAINER_CONSTRAINTS:
            if evaluate_dimension(constraint, values) <= 0:
                raise AssetCompileError("constraint_failed", constraint)
        profile = tuple(tuple(p) for p in self.profile)
        if len(profile) < 2 or any(
            len(p) != 2 or any(not math.isfinite(v) for v in p) for p in profile
        ):
            raise ValueError(
                "Profile requires at least two finite (height, radius) pairs"
            )
        if any(not 0 <= z <= 1 or not 0 < r <= 1 for z, r in profile):
            raise ValueError("Profile fractions must lie in [0,1], with positive radii")
        if (
            any(b[0] < a[0] for a, b in zip(profile, profile[1:]))
            or profile[0][0] != 0
            or profile[-1][0] != 1
        ):
            raise ValueError("Profile heights must ascend from zero to one")
        if not self.role:
            raise ValueError("Material role must not be empty")
        object.__setattr__(self, "profile", profile)

    def components(self) -> tuple[MeshObject, ...]:
        """Owned accessory objects; subclasses extend through composition."""
        return ()


@Exhibit(
    packs=("containers",),
)
class ProfiledContainer(Container):
    """Hollow revolved mesh shell with a closed material volume and open mouth."""

    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Return a fresh hollow shell and polymorphic accessory meshes."""
        validate_segments(segments)
        r, h, wall = self.diameter_m / 2, self.height_m, self.wall_m
        outside = [(fraction * r, z * h) for z, fraction in self.profile]
        if self.radial_profile is not None:
            outside = [
                (
                    self.radial_profile.evaluate(i / self.profile_segments)[0] * r,
                    i / self.profile_segments * h,
                )
                for i in range(self.profile_segments + 1)
            ]
        # Closed material volume around an empty cavity, with no disk across the mouth.
        bottom = max(wall * 2, h * 0.012)
        inside = [
            (max(rad - wall, wall), max(z, bottom))
            for rad, z in reversed(outside)
            if z > bottom
        ]
        profile = (
            [(0, 0)]
            + outside
            + inside
            + [(max(outside[1][0] - wall, wall), bottom), (0, bottom)]
        )
        meshes = [lathe("hollow_body", self.role, profile, segments)]
        for component in self.components():
            meshes.extend(component.mesh(segments))
        return meshes


@replace(
    ProfiledContainer.__exhibit__,
    incomplete="No metal ageing controls. Revisit when a shot needs worn paint or dents.",
)
class Can(ProfiledContainer):
    """Container with an aperture lid and pull tab.

    >>> from waxworks.models.containers import Can
    >>> can = Can(.06, .12, .0002, ((0, .8), (.1, 1), (1, 1)), 'aluminium')
    >>> [part.name for part in can.mesh(12)]
    ['hollow_body', 'lid_with_aperture', 'pull_tab']
    >>> can.components()[0].height_m
    0.12
    """

    def components(self) -> tuple[MeshObject, ...]:
        """Construct dimensioned lid and tab components at the use site."""
        return (
            CanLid(self.diameter_m, self.height_m),
            PullTab(self.diameter_m, self.height_m),
        )


@Exhibit(
    packs=("containers",),
    collections=("bottles",),
    study=BottleStudy,
    views=(
        SvgView("full", "Full · Bottle body", 490, -0.05, 1.09),
        SvgView("macro", "Macro · Lower body", 246, 0.51, 1.03, "macro"),
        SvgView("label", "Label close-up", 216, 0.54, 0.91, "macro"),
    ),
)
class Bottle(ProfiledContainer):
    """Profiled bottle; neck and shoulder are authored profile parameters."""

    def radius_at(self, height: float) -> float:
        """Return exterior radius in metres at a normalized axial height in [0, 1]."""
        if not 0 <= height <= 1:
            raise ValueError("Invalid height fraction")
        if self.radial_profile is not None:
            return self.radial_profile.evaluate(height)[0] * self.diameter_m / 2
        for (z, a), (top, b) in zip(self.profile, self.profile[1:]):
            if height <= top:
                return (a + (b - a) * (height - z) / (top - z)) * self.diameter_m / 2
        raise ValueError("Incomplete profile")

    def at(
        self, age_years: float, *, exposure=1.0, seed=17, detail="full"
    ) -> WeatheredBottle:
        """Return an independent paper and glass study. Invalid settings raise ValueError.

        >>> from waxworks.models.containers import Bottle
        >>> b = Bottle(.06,.2,.002, ((0,1),(1,1)), "amber")
        >>> b.at(20).label.mesh()
        []
        >>> b.at(5, exposure=0).roughness
        0.08
        """
        return BottleStudy(age_years, exposure, seed, detail).evaluate(self)


@Bottle.__exhibit__
class SwingTopBottle(Bottle):
    """Bottle with an open wire/stopper closure assembly."""

    def components(self) -> tuple[MeshObject, ...]:
        """Construct the closure from this instance's dimensions."""
        return (SwingClosure(self.diameter_m, self.height_m),)


@replace(
    ProfiledContainer.__exhibit__,
    incomplete="No corrosion controls. Revisit when a shot needs rust on exposed metal.",
)
class OpenTin(ProfiledContainer):
    """Open tin whose profile describes its reinforcing beads and rim."""
