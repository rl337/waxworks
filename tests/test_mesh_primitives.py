"""Metric, welded and outward topology for the original primitive models."""

import math

import numpy as np
import pytest

from waxworks.models import Cylinder, UVSphere


@pytest.mark.parametrize("segments", [12, 24, 64])
@pytest.mark.parametrize("model", [UVSphere(0.2), Cylinder(0.12, 0.3)])
def test_primitive_is_closed_outward_and_nondegenerate(model, segments):
    mesh = model.mesh(segments)[0]
    vertices = np.asarray(mesh.vertices)
    faces = np.asarray(mesh.triangles)
    assert faces.min() == 0 and faces.max() == len(vertices) - 1
    assert len(np.unique(vertices, axis=0)) == len(vertices)
    tri = vertices[faces]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    assert (np.linalg.norm(cross, axis=1) > 0).all()
    assert (np.einsum("ij,ij->i", tri.mean(1), cross) > 0).all()
    directed = np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    _, counts = np.unique(np.sort(directed, axis=1), axis=0, return_counts=True)
    assert (counts == 2).all()
    assert set(map(tuple, directed)) == set(map(tuple, directed[:, ::-1]))
    assert len(vertices) - len(counts) + len(faces) == 2


def test_sphere_radius_resolution_poles_and_fresh_evaluation():
    sphere = UVSphere(0.2)
    mesh = sphere.mesh(24)[0]
    assert len(mesh.vertices) == 2 + (12 - 1) * 24
    assert len(mesh.triangles) == 2 * 24 * (12 - 1)
    np.testing.assert_allclose(
        np.linalg.norm(mesh.vertices, axis=1), 0.2, atol=1e-15, rtol=0
    )
    assert sum(abs(v[2]) == 0.2 for v in mesh.vertices) == 2
    mesh.vertices[0] = (99, 99, 99)
    assert sphere.mesh(24)[0].vertices[0] == (0.0, 0.0, -0.2)


def test_cylinder_dimension_and_volume_conventions():
    mesh = Cylinder(0.12, 0.3).mesh(24)[0]
    v = np.array(mesh.vertices)
    f = np.array(mesh.triangles)
    tri = v[f]
    assert len(v) == 50 and len(f) == 96
    assert set(v[:, 2]) == {-0.15, 0.15}
    assert v[:, 0].min() == pytest.approx(-0.12)
    assert v[:, 0].max() == pytest.approx(0.12)
    volume = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])).sum() / 6
    assert volume == pytest.approx(24 / 2 * 0.12**2 * math.sin(2 * math.pi / 24) * 0.3)


@pytest.mark.parametrize("bad", [0, -1, True, float("nan"), float("inf"), "1"])
def test_invalid_dimensions_fail_before_meshing(bad):
    with pytest.raises(ValueError):
        UVSphere(bad)
    with pytest.raises(ValueError):
        Cylinder(0.1, bad)


@pytest.mark.parametrize("bad", [11, 257, 12.0, True])
def test_invalid_resolution_is_rejected(bad):
    with pytest.raises(ValueError):
        UVSphere().mesh(bad)
    with pytest.raises(ValueError):
        Cylinder().mesh(bad)
