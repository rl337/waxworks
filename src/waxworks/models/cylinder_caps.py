"""Explicit cap-layout strategies for nominal sampled cylinder control meshes."""

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass


def _rings(radius, height, segments):
    return [
        (
            radius * math.cos(j * math.tau / segments),
            radius * math.sin(j * math.tau / segments),
            z,
        )
        for z in (-height / 2, height / 2)
        for j in range(segments)
    ]


class CylinderCaps(ABC):
    """Stateless construction strategy; passed explicitly to Cylinder.control_mesh.

    construct receives validated radius/height in metres and12..256segments.
    Return a fresh PolygonMesh, with no named sets, files or tessellation cache.
    Concrete strategies determine authored topology, not render-only quality.
    """

    @abstractmethod
    def construct(self, radius_m, height_m, segments):
        """Construct independent nominal Z-up controls with outward cap cycles."""


@dataclass(frozen=True)
class CenterFanCaps(CylinderCaps):
    """Legacy two cap centres,2n+2vertices; retain historical coordinates/face order."""

    def construct(self, radius_m, height_m, segments):
        """Return cap triangles and side quads, with no implicit named sets."""
        from waxworks.models.polygon_mesh import PolygonMesh

        points = [(0, 0, -height_m / 2), *_rings(radius_m, height_m, segments)]
        top = len(points)
        points.append((0, 0, height_m / 2))
        faces = [(0, 1 + (j + 1) % segments, 1 + j) for j in range(segments)]
        faces.extend(
            (
                1 + j,
                1 + (j + 1) % segments,
                1 + segments + (j + 1) % segments,
                1 + segments + j,
            )
            for j in range(segments)
        )
        faces.extend(
            (1 + segments + j, 1 + segments + (j + 1) % segments, top)
            for j in range(segments)
        )
        return PolygonMesh("cylinder", "primitive", points, faces)


@dataclass(frozen=True)
class PolygonCaps(CylinderCaps):
    """Two authored n-gon caps and side quads;2nvertices, no interior controls.

    Caps retain their boundary as editable faces. Explicit tessellation produces
    n-2triangles per cap without adding vertices. Convex planar n-gon validation
    applies; subdivision/other unqualified n-gon operators reject explicitly.
    """

    def construct(self, radius_m, height_m, segments):
        """Return boundary-only controls with outward caps and no named sets."""
        from waxworks.models.polygon_mesh import PolygonMesh

        points = _rings(radius_m, height_m, segments)
        faces = [tuple(reversed(range(segments)))]
        faces.extend(
            (j, (j + 1) % segments, segments + (j + 1) % segments, segments + j)
            for j in range(segments)
        )
        faces.append(tuple(range(segments, 2 * segments)))
        return PolygonMesh("cylinder", "primitive", points, faces)
