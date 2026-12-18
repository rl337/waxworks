"""Parameterized mesh components owned by container models."""

import math
from dataclasses import dataclass

from waxworks.mesh_preview.container_mesh import Mesh, lathe, tube
from waxworks.models.base import MeshObject, validate_segments
from waxworks.models.exhibition import Exhibit


@Exhibit(gallery=False)
@dataclass(frozen=True)
class ContainerAccessory(MeshObject):
    """Dimensioned accessory; dimensions are metres."""

    diameter_m: float
    height_m: float

    def __post_init__(self):
        if any(
            isinstance(v, bool) or not math.isfinite(v) or v <= 0
            for v in (self.diameter_m, self.height_m)
        ):
            raise ValueError("Accessory dimensions must be positive finite metres")


class CanLid(ContainerAccessory):
    """Explicit mesh construction for CanLid; no CSG."""

    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Return fresh mesh parts at the requested radial resolution."""
        validate_segments(segments)
        r, h = self.diameter_m / 2, self.height_m
        # Connect a circular outer edge to an offset elliptical aperture. No fake black decal.
        lid = Mesh("lid_with_aperture", "aluminium")
        for j in range(segments):
            a = j * math.tau / segments
            lid.vertices.extend(
                (
                    (0.845 * r * math.cos(a), 0.845 * r * math.sin(a), 0.976 * h),
                    (
                        0.23 * r * math.cos(a),
                        0.23 * r + 0.33 * r * math.sin(a),
                        0.976 * h,
                    ),
                )
            )
        for j in range(segments):
            a, b, c, d = (
                2 * j,
                2 * ((j + 1) % segments),
                2 * ((j + 1) % segments) + 1,
                2 * j + 1,
            )
            lid.triangles.extend(((a, b, c), (a, c, d)))
        return [lid]


class PullTab(ContainerAccessory):
    """Explicit mesh construction for PullTab; no CSG."""

    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Return fresh mesh parts at the requested radial resolution."""
        validate_segments(segments)
        r, h = self.diameter_m / 2, self.height_m
        points = [
            (
                0.18 * r * math.cos(j * math.tau / 32),
                -0.23 * r + 0.27 * r * math.sin(j * math.tau / 32),
                0.985 * h,
            )
            for j in range(32)
        ]
        return [tube("pull_tab", "aluminium", points, 0.035 * r)]


class SwingClosure(ContainerAccessory):
    """Explicit mesh construction for SwingClosure; no CSG."""

    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Return fresh mesh parts at the requested radial resolution."""
        validate_segments(segments)
        r, h = self.diameter_m / 2, self.height_m
        meshes = []
        # Open bail: neck collar and two side arms to the hanging stopper.
        points = [
            (
                0.49 * r * math.cos(j * math.tau / 48),
                0.49 * r * math.sin(j * math.tau / 48),
                0.93 * h,
            )
            for j in range(48)
        ]
        meshes.append(tube("wire_collar", "steel", points, 0.0009))
        for sign in (-1, 1):
            points = [
                (sign * 0.48 * r, 0, 0.93 * h),
                (sign * 0.60 * r, -0.55 * r, 0.92 * h),
                (sign * 0.35 * r, -1.05 * r, 0.90 * h),
                (sign * 0.28 * r, -1.05 * r, 0.86 * h),
            ]
            meshes.append(tube("wire_bail", "steel", points, 0.0009, False))
        for name, role, z, height, radius in [
            ("stopper", "ceramic", 0.84, 0.045, 0.35),
            ("gasket", "rubber", 0.884, 0.009, 0.38),
        ]:
            m = lathe(
                name,
                role,
                [
                    (0, z * h),
                    (radius * r, z * h),
                    (radius * r, (z + height) * h),
                    (0, (z + height) * h),
                ],
                32,
            )
            m.vertices = [(x, y - 1.05 * r, zv) for x, y, zv in m.vertices]
            meshes.append(m)
        return meshes
