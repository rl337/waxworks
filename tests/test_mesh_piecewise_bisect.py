"""Local quad cuts follow delivery diagonals while preserving unaffected control faces."""

from collections import Counter

import numpy as np
import pytest

from waxworks.mesh import MeshPlane, MeshTransform, PolygonMesh
from waxworks.models import QuadSphere, RadialCubeLayout, SpherifiedCubeLayout


def geometry(mesh):
    return Counter(
        tuple(sorted(tuple(round(x, 11) for x in mesh.vertices[i]) for i in face))
        for face in mesh.triangulated().triangles
    )


@pytest.mark.parametrize("layout", [RadialCubeLayout(), SpherifiedCubeLayout()])
@pytest.mark.parametrize("normal", [(1, 0, 0), (1, 0.1, 0.2)])
def test_local_piecewise_quad_cut_matches_delivery_and_retains_untouched_faces(
    layout, normal
):
    source = QuadSphere(1, layout).control_mesh(
        divisions=12, vertex_set_name="original"
    )
    plane = MeshPlane((0.79, 0, 0), normal)
    cut = source.bisected(
        plane,
        keep="negative",
        quad_mode="piecewise",
        cap_mode="star",
        vertex_set_name="cut",
    )
    reference = PolygonMesh.from_mesh(source.triangulated()).bisected(
        plane, keep="negative", cap_mode="star", vertex_set_name="cut"
    )
    assert geometry(cut) == geometry(reference)
    mapping = {tuple(p): i for i, p in enumerate(cut.vertices)}
    untouched = [
        f
        for f in source.faces
        if all(
            np.dot(np.array(source.vertices[i]) - plane.point_m, plane.normal) < -1e-9
            for i in f
        )
    ]
    for face in untouched:
        assert tuple(mapping[tuple(source.vertices[i])] for i in face) in cut.faces
    old = [
        p
        for p in source.vertices
        if np.dot(np.array(p) - plane.point_m, plane.normal) < -1e-9
    ]
    assert cut.vertices[: len(old)] == old
    assert cut.vertex_set("original").indices == tuple(range(len(old)))
    assert not (
        set(cut.vertex_set("original").indices) & set(cut.vertex_set("cut").indices)
    )
    edges = Counter(
        (a, b) for f in cut.faces for a, b in zip(f, f[1:] + f[:1], strict=True)
    )
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items())


def test_internal_delivery_diagonal_does_not_weld_to_unrelated_actual_edge():
    source = PolygonMesh(
        "open",
        "primitive",
        [(-1, -1, -0.2), (1, -1, 0.1), (1, 1, 0.3), (-1, 1, -0.1), (0, 2, 1)],
        [(0, 1, 2, 3), (0, 2, 4)],
    )
    result = source.bisected(
        MeshPlane(),
        keep="negative",
        fill=False,
        quad_mode="piecewise",
        vertex_set_name="cut",
    )
    # Same endpoint IDs denote a quad-internal diagonal and an unrelated actual
    # source edge. They must receive two geometrically coincident, distinct IDs.
    ids = [
        i
        for i, p in enumerate(result.vertices)
        if np.allclose(p, (0, 0, 0.05), atol=1e-15, rtol=0)
    ]
    assert len(ids) == 2 and all(i in result.vertex_set("cut").indices for i in ids)
    assert sorted(sum(i in f for f in result.faces) for i in ids) == [1, 2]


def test_reflection_preserves_delivery_diagonal_and_default_guard():
    source = QuadSphere(1).control_mesh(divisions=12)
    plane = MeshPlane((0.79, 0, 0))
    with pytest.raises(ValueError, match="planar"):
        source.bisected(plane, keep="negative", cap_mode="star")
    cut = source.bisected(
        plane, keep="negative", quad_mode="piecewise", cap_mode="star"
    )
    transform = MeshTransform(scale=(-1, 1, 1))
    mirrored = source.transformed(transform).bisected(
        MeshPlane((-0.79, 0, 0)),
        keep="positive",
        quad_mode="piecewise",
        cap_mode="star",
    )
    reference = PolygonMesh.from_mesh(
        source.transformed(transform).triangulated()
    ).bisected(MeshPlane((-0.79, 0, 0)), keep="positive", cap_mode="star")
    assert geometry(mirrored) == geometry(reference)
    expected = cut.transformed(transform)
    assert {tuple(round(v, 11) for v in p) for p in mirrored.vertices} == {
        tuple(round(v, 11) for v in p) for p in expected.vertices
    }

    # Reversing a newly clipped planar quad can change its triangle-fan anchor;
    # that tessellation change must preserve its actual area.
    def area(mesh):
        t = np.asarray(mesh.vertices)[np.asarray(mesh.triangulated().triangles)]
        return (
            np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum()
            / 2
        )

    assert area(mirrored) == pytest.approx(area(expected), abs=1e-12)

    with pytest.raises(ValueError, match="quad_mode"):
        source.bisected(plane, quad_mode="arbitrary")
