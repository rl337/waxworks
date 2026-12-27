"""Opt-in centre-visible caps on actual concave boundaries, without shape repair."""

import copy
import math
from collections import Counter

import numpy as np
import pytest

from waxworks.mesh import MeshPlane, MeshTopologyBudget, PolygonMesh
from waxworks.models import QuadSphere


def prism(profile, cap_triangles=None):
    n = len(profile)
    vertices = [(x, y, z) for z in (-1, 1) for x, y in profile]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    if cap_triangles is None:
        centre = tuple(sum(p[k] for p in profile) / n for k in range(2))
        vertices += [(*centre, -1), (*centre, 1)]
        faces += [(2 * n, (i + 1) % n, i) for i in range(n)]
        faces += [(2 * n + 1, i + n, (i + 1) % n + n) for i in range(n)]
    else:
        faces += [tuple(reversed(t)) for t in cap_triangles]
        faces += [tuple(i + n for i in t) for t in cap_triangles]
    return PolygonMesh("profile", "primitive", vertices, faces)


def concave_profile():
    return [
        (r * math.cos(i * math.tau / 12), r * math.sin(i * math.tau / 12))
        for i in range(12)
        for r in (1 if i % 2 == 0 else 0.6,)
    ]


def closed(mesh):
    edges = Counter(
        (a, b) for f in mesh.faces for a, b in zip(f, f[1:] + f[:1], strict=True)
    )
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items())
    assert len(mesh.vertices) - len(edges) // 2 + len(mesh.faces) == 2
    t = np.asarray(mesh.vertices)[np.asarray(mesh.triangulated().triangles)]
    assert np.all(
        np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) > 0
    )
    return np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6


def test_explicit_star_cap_closes_concavity_and_preserves_source_and_sets():
    source = prism(concave_profile()).with_vertex_set("original")
    saved = copy.deepcopy(source.to_dict())
    with pytest.raises(ValueError, match="convex"):
        source.bisected(MeshPlane(normal=(0, 0, 1)))
    cut = source.bisected(
        MeshPlane(normal=(0, 0, 1)), cap_mode="star", vertex_set_name="cut"
    )
    assert closed(cut) == pytest.approx(closed(source) / 2)
    assert all(p[2] >= 0 for p in cut.vertices)
    assert all(abs(cut.vertices[i][2]) < 1e-14 for i in cut.vertex_set("cut").indices)
    assert len(cut.vertex_set("original").indices) == 13
    assert not (
        set(cut.vertex_set("cut").indices) & set(cut.vertex_set("original").indices)
    )
    assert source.to_dict() == saved
    removed = source.bisected(
        MeshPlane(normal=(0, 0, 1)),
        cap_mode="star",
        vertex_set_name="cut",
        membership="remove",
    )
    assert removed.vertex_set("cut").indices == ()
    assert removed.vertices == cut.vertices and removed.faces == cut.faces


@pytest.mark.parametrize("width", [2, 3])
def test_star_rejects_mean_on_edge_or_outside_kernel_without_search(width):
    profile = [(0, 0), (width, 0), (width, 1), (1, 1), (1, 3), (0, 3)]
    source = prism(profile, [(0, 1, 3), (1, 2, 3), (0, 3, 5), (3, 4, 5)])
    closed(source)
    saved = source.to_dict()
    with pytest.raises(ValueError, match="Star cap"):
        source.bisected(MeshPlane(normal=(0, 0, 1)), cap_mode="star")
    assert source.to_dict() == saved


def test_star_rejects_mean_on_vertex():
    source = prism(
        [(0, 0), (2, 0), (2, 2), (1, 1), (0, 2)], [(0, 1, 3), (1, 2, 3), (0, 3, 4)]
    )
    with pytest.raises(ValueError, match="centre/radius"):
        source.bisected(MeshPlane(normal=(0, 0, 1)), cap_mode="star")


def test_star_rejects_crossed_winding_and_repeated_points():
    # Pentagram: locally consistent angular steps, but two revolutions.
    profile = [
        (math.cos(i * math.tau / 5), math.sin(i * math.tau / 5))
        for i in (0, 2, 4, 1, 3)
    ]
    with pytest.raises(ValueError, match="one revolution"):
        prism(profile).bisected(MeshPlane(normal=(0, 0, 1)), cap_mode="star")
    # Distinct topological IDs at the same geometric seam location reject.
    profile = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 0), (0.5, -0.5)]
    with pytest.raises(ValueError):
        prism(profile).bisected(MeshPlane(normal=(0, 0, 1)), cap_mode="star")


@pytest.mark.parametrize("scale", [1e-4, 1, 1e4])
def test_star_cap_scale_and_rigid_frame_invariance(scale):
    source = prism(concave_profile()).scaled((scale, scale, scale))
    plane = MeshPlane(normal=(0, 0, 1))
    result = source.bisected(plane, cap_mode="star")
    moved = source.rotated((90, 0, 0)).translated((7, -3, 2))
    actual = moved.bisected(MeshPlane((7, -3, 2), (0, -1, 0)), cap_mode="star")
    expected = result.rotated((90, 0, 0)).translated((7, -3, 2))
    # Rigid arithmetic can alter seam ordering slightly; compare actual geometry.
    assert closed(actual) > 0
    assert actual.faces == expected.faces
    np.testing.assert_allclose(
        actual.vertices, expected.vertices, atol=1e-11, rtol=1e-11
    )
    reversed_plane = source.bisected(
        MeshPlane(normal=(0, 0, -1)), keep="negative", cap_mode="star"
    )
    assert reversed_plane.to_dict() == result.to_dict()
    inward = copy.deepcopy(source)
    inward.faces = [tuple(reversed(f)) for f in inward.faces]
    assert closed(inward.bisected(plane, cap_mode="star")) < 0


def test_actual_quad_sphere_delivery_supports_filled_temple_cut():
    source = QuadSphere(1).control_mesh(divisions=64, vertex_set_name="sphere")
    plane = MeshPlane((0.79, 0, 0))
    with pytest.raises(ValueError, match="planar"):
        source.bisected(plane, keep="negative", cap_mode="star")
    delivery = PolygonMesh.from_mesh(source.triangulated())
    saved = delivery.to_dict()
    with pytest.raises(ValueError, match="convex"):
        delivery.bisected(plane, keep="negative")
    result = delivery.bisected(
        plane, keep="negative", cap_mode="star", vertex_set_name="temple"
    )
    assert closed(result) > 0
    assert max(v[0] for v in result.vertices) == 0.79
    assert all(
        abs(result.vertices[i][0] - 0.79) < 1e-14
        for i in result.vertex_set("temple").indices
    )
    old = [v for v in delivery.vertices if v[0] < 0.79]
    assert result.vertices[: len(old)] == old
    assert result.vertex_set("sphere").indices == tuple(range(len(old)))
    assert delivery.to_dict() == saved
    with pytest.raises(ValueError, match="budget"):
        delivery.bisected(
            plane,
            keep="negative",
            cap_mode="star",
            budget=MeshTopologyBudget(max_vertices=len(result.vertices) - 1),
        )


@pytest.mark.parametrize("mode", [None, 1, "", "any", []])
def test_unknown_cap_mode_always_rejects(mode):
    with pytest.raises(ValueError, match="cap_mode"):
        prism(concave_profile()).bisected(
            MeshPlane((0, 0, -2), (0, 0, 1)), fill=False, cap_mode=mode
        )


def test_convex_default_output_unchanged_and_star_does_not_fill_open_request():
    source = prism([(0, 0), (1, 0), (1, 1), (0, 1)])
    plane = MeshPlane(normal=(0, 0, 1))
    assert (
        source.bisected(plane).to_dict()
        == source.bisected(plane, cap_mode="convex").to_dict()
        == source.bisected(plane, cap_mode="star").to_dict()
    )
    assert (
        source.bisected(plane, fill=False).to_dict()
        == source.bisected(plane, fill=False, cap_mode="star").to_dict()
    )
    a = source.translated((3, 0, 0))
    pair = PolygonMesh(
        "pair",
        "primitive",
        source.vertices + a.vertices,
        source.faces + [tuple(i + len(source.vertices) for i in f) for f in a.faces],
    )
    with pytest.raises(ValueError, match="multiple/hole"):
        pair.bisected(plane, cap_mode="star")


@pytest.mark.parametrize("epsilon, accepted", [(0.5e-12, False), (2e-12, True)])
def test_radial_wedge_ambiguity_floor_is_conservative(epsilon, accepted):
    from waxworks.models.mesh_bisect import _star_cap

    # A thin parallelogram centred at the candidate origin has four strict
    # wedges; the public angular guard decides which are numerically usable.
    points = [(1, 0), (1, epsilon), (-1, 0), (-1, -epsilon)]
    if accepted:
        _star_cap(points, lambda: None)
    else:
        with pytest.raises(ValueError, match="ambiguous"):
            _star_cap(points, lambda: None)
