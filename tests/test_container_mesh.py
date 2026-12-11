"""Geometry invariants across all container profiles and supported resolutions."""

import json
import math
from collections import Counter

import pytest

from waxworks.assets.builtin_catalog import builtin_catalog
from waxworks.assets.container_catalog import container_shapes
from waxworks.mesh_preview.container_mesh import build_container
from waxworks.mesh_preview.container_preview import write_container_preview


@pytest.mark.parametrize("shape", container_shapes(), ids=lambda s: s.key)
@pytest.mark.parametrize("segments", [12, 64])
def test_hollow_shell(shape, segments):
    mesh = build_container(shape, segments=segments)[0]
    assert all(math.isfinite(x) for v in mesh.vertices for x in v)
    edges = Counter()
    volume = 0
    for face in mesh.triangles:
        a, b, c = (mesh.vertices[i] for i in face)
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        cross = [
            u[1] * v[2] - u[2] * v[1],
            u[2] * v[0] - u[0] * v[2],
            u[0] * v[1] - u[1] * v[0],
        ]
        assert sum(x * x for x in cross) > 1e-24
        volume += (
            sum(
                a[i]
                * [
                    b[1] * c[2] - b[2] * c[1],
                    b[2] * c[0] - b[0] * c[2],
                    b[0] * c[1] - b[1] * c[0],
                ][i]
                for i in range(3)
            )
            / 6
        )
        for x, y in zip(face, face[1:] + face[:1]):
            edges[tuple(sorted((x, y)))] += 1
        # Mouth can only have its annular rim, never a triangle across the bore.
        if min(p[2] for p in (a, b, c)) > shape.height_m * 0.999:
            assert (
                min(math.hypot(p[0], p[1]) for p in (a, b, c)) > shape.diameter_m * 0.1
            )
    assert set(edges.values()) == {2}
    assert volume > 0
    assert max(v[2] for v in mesh.vertices) == pytest.approx(shape.height_m)
    assert min(v[2] for v in mesh.vertices) == 0
    assert max(v[0] for v in mesh.vertices) * 2 == pytest.approx(shape.diameter_m)


@pytest.mark.parametrize("segments", [0, 11, 257, 24.5, True])
def test_invalid_resolution(segments):
    with pytest.raises(ValueError):
        build_container(container_shapes()[0], segments=segments)


def test_scaled_shape_and_preview(tmp_path):
    shape = container_shapes()[2]
    mesh = build_container(shape, {"height_m": 0.3, "diameter_m": 0.08})[0]
    assert max(v[2] for v in mesh.vertices) == 0.3
    assert max(v[0] for v in mesh.vertices) == 0.04
    path = write_container_preview(builtin_catalog(), tmp_path, 12)
    assert "__MESH_DATA__" not in path.read_text()
    assert "__MATERIAL_RENDERER__" not in path.read_text()
    payload = json.loads((tmp_path / "container_meshes.json").read_text())
    assert len(payload["assets"]) == 6
    assert len(list(tmp_path.glob("*.obj"))) == 6
    assert all(
        p["asset"]["export"]["bytes"] is None for p in payload["scene"]["placements"]
    )
