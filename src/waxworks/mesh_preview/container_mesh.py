"""Lathed hollow shells plus swept wire; all coordinates are metres, Z up."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from waxworks.assets.container_catalog import ContainerShape


@dataclass
class Mesh:
    name: str
    role: str
    vertices: list = field(default_factory=list)
    triangles: list = field(default_factory=list)

    def to_dict(self) -> dict:
        """Return a JSON-compatible Mesh description, preserving authored parameters and units."""
        return {
            "name": self.name,
            "role": self.role,
            "vertices": self.vertices,
            "triangles": self.triangles,
        }


def lathe(name: str, role: str, profile: list, segments: int) -> Mesh:
    """Revolve a closed cross-section; weld axis vertices to avoid degenerate caps."""
    mesh = Mesh(name, role)
    rings = []
    for radius, z in profile:
        ids = []
        for j in range(1 if radius == 0 else segments):
            a = j * math.tau / segments
            ids.append(len(mesh.vertices))
            mesh.vertices.append((radius * math.cos(a), radius * math.sin(a), z))
        rings.append(ids)
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for j in range(segments):
            k = (j + 1) % segments
            if len(a) == len(b) == 1:
                break
            if len(a) == 1:
                mesh.triangles.append((a[0], b[k], b[j]))
            elif len(b) == 1:
                mesh.triangles.append((a[j], a[k], b[0]))
            else:
                mesh.triangles.extend(((a[j], a[k], b[k]), (a[j], b[k], b[j])))
    return mesh


def tube(name: str, role: str, points: list, radius: float, closed=True) -> Mesh:
    mesh = Mesh(name, role)
    n = 8
    for i, p in enumerate(points):
        before = points[(i - 1) % len(points)] if closed or i else p
        after = points[(i + 1) % len(points)] if closed or i < len(points) - 1 else p
        tangent = [after[k] - before[k] for k in range(3)]
        length = math.sqrt(sum(v * v for v in tangent))
        t = [v / length for v in tangent]
        ref = (0, 0, 1) if abs(t[2]) < 0.9 else (0, 1, 0)
        u = [
            t[1] * ref[2] - t[2] * ref[1],
            t[2] * ref[0] - t[0] * ref[2],
            t[0] * ref[1] - t[1] * ref[0],
        ]
        length = math.sqrt(sum(v * v for v in u))
        u = [v / length for v in u]
        v = [
            t[1] * u[2] - t[2] * u[1],
            t[2] * u[0] - t[0] * u[2],
            t[0] * u[1] - t[1] * u[0],
        ]
        for j in range(n):
            a = j * math.tau / n
            mesh.vertices.append(
                tuple(
                    p[k] + radius * (math.cos(a) * u[k] + math.sin(a) * v[k])
                    for k in range(3)
                )
            )
    for i in range(len(points) if closed else len(points) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, d = (
                ((i + 1) % len(points)) * n + (j + 1) % n,
                ((i + 1) % len(points)) * n + j,
            )
            mesh.triangles.extend(((a, b, c), (a, c, d)))
    return mesh


def build_container(shape: ContainerShape, parameters=None, segments=64) -> list[Mesh]:
    """Compatibility adapter; delegate to the preset's polymorphic model."""
    return shape.model(parameters).mesh(segments)


def obj_text(meshes: list[Mesh]) -> str:
    lines = ["# Waxworks container mesh; metres; Z up; estimated wall thickness"]
    offset = 1
    for mesh in meshes:
        lines.extend([f"o {mesh.name}", f"usemtl {mesh.role}"])
        lines.extend(
            "v " + " ".join(f"{v:.8f}" for v in point) for point in mesh.vertices
        )
        lines.extend(
            "f " + " ".join(str(i + offset) for i in face) for face in mesh.triangles
        )
        offset += len(mesh.vertices)
    return "\n".join(lines) + "\n"
