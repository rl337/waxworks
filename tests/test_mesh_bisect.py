"""Plane clipping acceptance: closed caps, explicit memberships and bounded work."""

import copy
import math
from collections import Counter
from threading import Event

import numpy as np
import pytest

from waxworks.mesh import MeshPlane, PolygonMesh, VertexIndices
from waxworks.models import Cylinder, UVSphere
from waxworks.models.polygon_mesh import MeshTopologyBudget, MeshTopologyStopped


def cube():
    return PolygonMesh(
        "cube",
        "clay",
        [
            (-1, -1, -1),
            (1, -1, -1),
            (1, 1, -1),
            (-1, 1, -1),
            (-1, -1, 1),
            (1, -1, 1),
            (1, 1, 1),
            (-1, 1, 1),
        ],
        [
            (0, 3, 2, 1),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ],
    )


def incidence(mesh):
    edges = Counter(
        (a, b) for f in mesh.faces for a, b in zip(f, f[1:] + f[:1], strict=True)
    )
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items())


def volume(mesh):
    t = np.asarray(mesh.vertices)[np.asarray(mesh.triangulated().triangles)]
    return np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6


@pytest.mark.parametrize("normal", [(1, 0, 0), (1, 0.2, 0.3), (1e308, 1e308, 0)])
def test_bisect_is_closed_outward_with_exact_shared_intersections(normal):
    source = cube().with_vertex_set("all")
    plane = MeshPlane(normal=normal)
    result = source.bisected(plane, vertex_set_name="cut")
    incidence(result)
    assert volume(result) == pytest.approx(4)
    assert all(np.dot(p, plane.normal) >= -1e-14 for p in result.vertices)
    assert all(
        abs(np.dot(result.vertices[i], plane.normal)) < 1e-14
        for i in result.vertex_set("cut").indices
    )
    old = [p for p in source.vertices if np.dot(p, plane.normal) >= 0]
    assert result.vertices[: len(old)] == old
    assert result.vertex_set("all").indices == tuple(range(len(old)))
    assert set(range(len(old), len(result.vertices))) <= set(
        result.vertex_set("cut").indices
    )
    assert source.vertex_set("all").indices == tuple(range(8))


def test_triangulated_cut_keeps_collinear_vertices_without_t_junctions():
    source = PolygonMesh.from_mesh(cube().triangulated())
    result = source.bisected(MeshPlane(), vertex_set_name="cut")
    incidence(result)
    assert len(result.vertex_set("cut").indices) == 9
    assert volume(result) == pytest.approx(4)


def test_groups_remap_deletions_empty_sets_and_no_automatic_inheritance():
    source = cube().with_vertex_set("deleted", VertexIndices((0, 3, 4, 7)))
    source = source.with_vertex_set("source", VertexIndices((1, 5)))
    source = source.with_vertex_set("cut", VertexIndices((0, 1)))
    saved = copy.deepcopy(source.to_dict())
    cut = source.bisected(MeshPlane(), vertex_set_name="cut")
    assert cut.vertex_set("deleted").indices == ()
    assert cut.vertex_set("source").indices == (0, 2)
    assert cut.vertex_set("cut").indices == (0, 4, 5, 6, 7, 8)
    removed = source.bisected(MeshPlane(), vertex_set_name="cut", membership="remove")
    assert removed.vertex_set("cut").indices == (0,)
    assert source.to_dict() == saved
    assert source.bisected(MeshPlane()).vertex_set_names() == source.vertex_set_names()


def test_noop_tangent_coplanar_and_small_snaps():
    source = cube()
    missed = source.bisected(MeshPlane((-2, 0, 0)), vertex_set_name="cut")
    assert missed.vertices == source.vertices and missed.faces == source.faces
    assert missed.vertex_set("cut").indices == ()
    tangent = source.bisected(MeshPlane((-1, 0, 0)), vertex_set_name="cut")
    assert tangent.vertices == source.vertices and tangent.faces == source.faces
    assert tangent.vertex_set("cut").indices == ()
    snapped = source.bisected(MeshPlane((-1 + 1e-10, 0, 0)), vertex_set_name="cut")
    assert snapped.vertex_set("cut").indices == (0, 3, 4, 7)
    incidence(snapped)
    with pytest.raises(ValueError):
        source.bisected(MeshPlane((1, 0, 0)))


def test_plane_through_existing_vertices_and_sign_reversal():
    source = cube()
    a = source.bisected(MeshPlane(normal=(1, 1, 0)), vertex_set_name="seam")
    b = source.bisected(
        MeshPlane(normal=(-1, -1, 0)), keep="negative", vertex_set_name="seam"
    )
    assert a.to_dict() == b.to_dict()
    incidence(a)
    assert volume(a) == pytest.approx(4)
    # Plane's tangential point offset must not change its geometry.
    c = source.bisected(MeshPlane((0, 1e308, 0)), vertex_set_name="seam")
    assert c.to_dict() == source.bisected(MeshPlane(), vertex_set_name="seam").to_dict()


def test_open_input_requires_explicit_unfilled_mode():
    source = cube()
    source.faces.pop(0)
    with pytest.raises(ValueError, match="Closed"):
        source.bisected(MeshPlane())
    result = source.bisected(MeshPlane(), fill=False)
    assert all(p[0] >= 0 for p in result.vertices)
    assert len(result.vertices) == 8


def test_multiple_cut_components_are_explicitly_unsupported():
    a, b = cube().translated((0, -3, 0)), cube().translated((0, 3, 0))
    source = PolygonMesh(
        "pair",
        "clay",
        a.vertices + b.vertices,
        a.faces + [tuple(v + 8 for v in f) for f in b.faces],
    )
    with pytest.raises(ValueError, match="multiple/hole"):
        source.bisected(MeshPlane())
    assert len(source.bisected(MeshPlane(), fill=False).faces) == 10


@pytest.mark.parametrize(
    "source",
    [Cylinder().control_mesh(12), PolygonMesh.from_mesh(UVSphere().mesh(12)[0])],
)
def test_original_primitives_clip_in_oblique_planes(source):
    result = source.bisected(MeshPlane((0.03, 0, 0), (1, 0.2, 0.1)), keep="negative")
    incidence(result)
    assert volume(result) > 0


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(keep="both"),
        dict(fill=1),
        dict(tolerance_m=-1),
        dict(tolerance_m=math.nan),
        dict(vertex_set_name=" "),
        dict(membership="toggle"),
    ],
)
def test_invalid_requests_leave_source_unchanged(kwargs):
    source = cube()
    saved = source.to_dict()
    with pytest.raises(ValueError):
        source.bisected(MeshPlane(), **kwargs)
    assert source.to_dict() == saved


def test_plane_and_budget_validation_and_stops():
    for normal in [(0, 0, 0), (math.inf, 0, 0), (True, 0, 0)]:
        with pytest.raises(ValueError):
            MeshPlane(normal=normal)
    for budget in [
        MeshTopologyBudget(max_vertices=8),
        MeshTopologyBudget(max_faces=8),
        MeshTopologyBudget(max_triangles=13),
        MeshTopologyBudget(max_vertex_set_memberships=4),
    ]:
        with pytest.raises(ValueError, match="budget"):
            cube().bisected(MeshPlane(), vertex_set_name="cut", budget=budget)
    event = Event()
    event.set()
    for budget in [
        MeshTopologyBudget(cancellation=event),
        MeshTopologyBudget(max_seconds=1e-12),
    ]:
        with pytest.raises(MeshTopologyStopped):
            cube().bisected(MeshPlane(), budget=budget)
