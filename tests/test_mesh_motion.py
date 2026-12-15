"""Component checks for the shared deformation path, independent of GPU access."""

from dataclasses import replace
from struct import iter_unpack

import pytest

from waxworks.environment.mesh_motion import MeshInterval, ray_vertices
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.rendering.material_study import study_request
from waxworks.rendering.python_renderer import PythonRenderer


def plate(name, dx):
    return Mesh(
        name,
        "rubber",
        [(0.0, 0.0, 0.0), (0.01, 0.0, 0.0), (dx, 0.0, 0.05)],
        [(0, 1, 2)],
    )


def test_cross_backend_sample_keeps_anchor_and_vertex_identity():
    a, b = plate("stem", 0.0), plate("stem", 0.02)
    still = plate("fixed", -0.03)
    clip = MeshInterval.between(1, [a, still], 2, [still, b])
    a.vertices.clear()
    pose = clip.sample(1.5)
    assert pose[0].vertices[0] == (0, 0, 0)
    assert pose[0].vertices[-1] == pytest.approx((0.01, 0, 0.05))
    assert pose[1] == still
    packed = list(iter_unpack("<fff", ray_vertices(pose)))
    for expected, actual in zip(pose[0].vertices + still.vertices, packed, strict=True):
        assert expected == pytest.approx(actual)
    req = study_request()

    def render(t):
        return PythonRenderer().render(replace(req, meshes=clip.sample(t))).rgba

    middle = render(1.5)
    assert render(2) != render(1)
    pose[0].vertices.clear()
    assert render(1.5) == middle
    with pytest.raises(ValueError):
        clip.sample(0.5)


def test_bad_correspondence_rejected():
    a = plate("stem", 0.01)
    for b in (
        replace(a, role="steel"),
        replace(a, name="leaf"),
        replace(a, triangles=[(0, 2, 1)]),
        replace(a, triangles=[(0, 1, 4)]),
        plate("stem", float("nan")),
    ):
        with pytest.raises(ValueError):
            MeshInterval.between(0, [a], 1, [b])
    with pytest.raises(ValueError):
        MeshInterval.between(0, [a, a], 1, [a, a])
