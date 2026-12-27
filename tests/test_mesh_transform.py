"""Functional evaluated-mesh operations, including real malformed/overflow cases."""

import copy

import numpy as np
import pytest

from waxworks.mesh import Mesh, MeshTransform
from waxworks.models import Cylinder, UVSphere


def triangle():
    return Mesh(
        "panel",
        "clay",
        [[1.0, 2.0, 3.0], [2.0, 2.0, 3.0], [1.0, 3.0, 3.0]],
        [[0, 1, 2]],
    )


def test_methods_are_eager_source_preserving_independent_values():
    source = triangle()
    saved = copy.deepcopy(source.to_dict())
    moved = source.scaled((2, 3, 4)).rotated((90, 90, 90)).translated((1, -2, 0.5))
    np.testing.assert_allclose(moved.vertices[0], (13, 4, -1.5), atol=1e-12, rtol=0)
    assert (moved.name, moved.role) == ("panel", "clay")
    assert source.to_dict() == saved
    source.vertices[0][0] = 100
    np.testing.assert_allclose(moved.vertices[0], (13, 4, -1.5), atol=1e-12, rtol=0)
    moved.vertices[1] = (0, 0, 0)
    moved.triangles[0] = (2, 1, 0)
    assert source.vertices[1] == saved["vertices"][1]
    assert source.triangles == saved["triangles"]


def test_typed_transform_matches_chain_and_order_matters():
    source = triangle()
    combined = source.transformed(MeshTransform((1, -2, 0.5), (90, 90, 90), (2, 3, 4)))
    chain = source.scaled((2, 3, 4)).rotated((90, 90, 90)).translated((1, -2, 0.5))
    np.testing.assert_allclose(combined.vertices, chain.vertices, atol=1e-12, rtol=0)
    before = source.translated((1, 0, 0)).rotated((0, 0, 90))
    after = source.rotated((0, 0, 90)).translated((1, 0, 0))
    assert not np.allclose(before.vertices, after.vertices)


@pytest.mark.parametrize("scale", [(-1, 1, 1), (-1, -2, 1), (-1, -2, -3)])
def test_reflections_preserve_outward_winding(scale):
    (source,) = UVSphere(0.2).mesh(12)
    changed = source.scaled(scale)
    p = np.asarray(changed.vertices)
    t = p[np.asarray(changed.triangles)]
    assert (
        np.einsum("ij,ij->i", t.mean(1), np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
        > 0
    ).all()
    assert len(changed.vertices) == len(source.vertices)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"scale": (1, 0, 1)},
        {"scale": (1, float("nan"), 1)},
        {"translation_m": (1, 2)},
        {"rotation_degrees": (0, True, 0)},
        {"scale": 1},
    ],
)
def test_invalid_transform_fails_before_geometry(kwargs):
    with pytest.raises(ValueError):
        MeshTransform(**kwargs)


@pytest.mark.parametrize(
    "faces", [[[0, 1, 9]], [[0, 0, 1]], [[0, 1]], [[True, 1, 2]], [[0.0, 1.0, 2.0]], []]
)
def test_invalid_topology_is_rejected_without_mutation(faces):
    source = triangle()
    source.triangles = faces
    saved = copy.deepcopy(source.to_dict())
    with pytest.raises(ValueError):
        source.translated((0, 0, 1))
    assert source.to_dict() == saved


def test_collapsed_nonfinite_overflow_and_richer_attributes_are_rejected():
    source = Mesh("bad", "clay", [(0, 0, 0), (1, 0, 0), (2, 0, 0)], [(0, 1, 2)])
    with pytest.raises(ValueError, match="Collapsed"):
        source.scaled((1, 1, 1))
    source = triangle()
    source.vertices[0][0] = float("nan")
    with pytest.raises(ValueError):
        source.translated((0, 0, 0))
    (source,) = Cylinder(2, 3).mesh(12)
    with pytest.raises(ValueError, match="overflow"):
        source.scaled((1e308, 1e308, 1e308))
    source = triangle()
    with pytest.raises(ValueError, match="Collapsed"):
        source.translated((1e100, 1e100, 1e100))
    source.uvs = []
    with pytest.raises(ValueError, match="richer"):
        source.translated((0, 0, 0))


def test_transform_copies_mutable_input_vectors():
    offset = [0, 0, 1]
    transform = MeshTransform(translation_m=offset)
    offset[2] = 99
    assert transform.translation_m == (0, 0, 1)


@pytest.mark.parametrize("field", ["vertices", "triangles"])
def test_inner_rows_are_shape_checked_before_copying(field):
    class OversizedRow(list):
        def __iter__(self):
            raise AssertionError("Must check row shape before copying")

    source = triangle()
    getattr(source, field)[0] = OversizedRow([0, 1, 2, 3])
    with pytest.raises(ValueError, match="three components"):
        source.translated((0, 0, 0))


def test_transform_vector_shape_and_unrepresentable_numbers_fail_cleanly():
    class OversizedRow(list):
        def __iter__(self):
            raise AssertionError("Must not copy oversized vector")

    with pytest.raises(ValueError):
        MeshTransform(scale=OversizedRow([1, 1, 1, 1]))
    with pytest.raises(ValueError):
        MeshTransform(translation_m=(10**999, 0, 0))
