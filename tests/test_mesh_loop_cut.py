"""Closed quad strips, append-only membership and explicit triangle delivery."""

import copy
import json
from collections import Counter
from dataclasses import replace
from threading import Event

import numpy as np
import pytest

from waxworks.mesh import (
    LoopCutBudget,
    LoopCutStopped,
    PolygonMesh,
    VertexIndices,
    VertexSet,
)
from waxworks.models import Cylinder
from waxworks.models.mesh_loop_cut import _incidence, _strip
from waxworks.models.polygon_mesh import _capture_polygon


def cylinder(segments=12):
    return Cylinder(0.1, 0.2).control_mesh(segments)


def measures(mesh):
    triangles = np.asarray(mesh.vertices)[np.asarray(mesh.triangles)]
    cross = np.cross(
        triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    )
    area = np.linalg.norm(cross, axis=1).sum() / 2
    volume = (
        np.einsum(
            "ij,ij->i", triangles[:, 0], np.cross(triangles[:, 1], triangles[:, 2])
        ).sum()
        / 6
    )
    return area, volume


def face_edges(faces):
    return Counter(
        tuple(sorted((a, b)))
        for f in faces
        for a, b in zip(f, f[1:] + f[:1], strict=True)
    )


@pytest.mark.parametrize("segments", [12, 24, 32])
def test_control_mesh_delivery_matches_legacy_primitive_exactly(segments):
    model = Cylinder(0.1, 0.2)
    assert (
        model.control_mesh(segments).triangulated().to_dict()
        == model.mesh(segments)[0].to_dict()
    )


@pytest.mark.parametrize("fraction", [0.25, 0.5, 0.75])
def test_cut_is_conforming_preserves_area_volume_and_exact_old_memberships(fraction):
    source = (
        cylinder()
        .with_vertex_set("old_all")
        .with_vertex_set("empty", VertexIndices(()))
    )
    saved = copy.deepcopy(source.to_dict())
    result = source.loop_cut((1, 13), fraction=fraction, vertex_set_name="loop")
    assert result.vertices[:26] == source.vertices
    assert len(result.vertices) == 38 and len(result.faces) == 48
    assert len(result.triangulated().triangles) == 72
    assert result.vertex_set("old_all").indices == tuple(range(26))
    assert result.vertex_set("empty").indices == ()
    assert result.vertex_set("loop").indices == tuple(range(26, 38))
    assert {round(v[2], 12) for v in result.vertices[26:]} == {
        round(-0.1 + 0.2 * fraction, 12)
    }
    assert set(face_edges(result.faces).values()) == {2}
    assert measures(result.triangulated()) == pytest.approx(
        measures(source.triangulated()), abs=1e-12
    )
    assert source.to_dict() == saved
    result.vertices[0] = (9, 9, 9)
    result.faces[0] = (0, 1, 2)
    result.vertex_sets["old_all"] = VertexIndices(())
    assert source.to_dict() == saved


def test_seed_direction_and_face_storage_do_not_change_cut_geometry():
    source = cylinder()
    forward = source.loop_cut((1, 13), fraction=0.25, vertex_set_name="loop")
    backward = source.loop_cut((13, 1), fraction=0.75, vertex_set_name="loop")
    shuffled = PolygonMesh(
        source.name, source.role, source.vertices.copy(), list(reversed(source.faces))
    ).loop_cut((1, 13), fraction=0.25, vertex_set_name="loop")
    np.testing.assert_allclose(forward.vertices, backward.vertices, atol=1e-15, rtol=0)
    np.testing.assert_allclose(forward.vertices, shuffled.vertices, atol=1e-15, rtol=0)
    assert (
        forward.vertex_set("loop")
        == backward.vertex_set("loop")
        == shuffled.vertex_set("loop")
    )


def test_optional_name_union_removal_and_repeat_cut_preserve_existing_ids():
    source = cylinder().with_vertex_set("loop", VertexIndices((0,)))
    first = source.loop_cut((1, 13), vertex_set_name="loop")
    assert first.vertex_set("loop").indices == (0, *range(26, 38))
    unnamed = source.loop_cut((1, 13))
    assert unnamed.vertex_set_names() == ("loop",) and unnamed.vertex_set(
        "loop"
    ).indices == (0,)
    removal = source.loop_cut((1, 13), vertex_set_name="loop", membership="remove")
    assert removal.vertex_set("loop").indices == (0,)
    assert (
        source.loop_cut((1, 13), vertex_set_name="new", membership="remove")
        .vertex_set("new")
        .indices
        == ()
    )
    # Identify a newly subdivided old vertical edge by actual endpoint positions.
    middle = next(
        i for i, v in enumerate(first.vertices) if i >= 26 and v == (0.1, 0.0, 0.0)
    )
    second = first.loop_cut((1, middle), vertex_set_name="second")
    assert second.vertices[:38] == first.vertices
    assert second.vertex_set("loop") == first.vertex_set("loop")
    assert second.vertex_set("second").indices == tuple(range(38, 50))
    assert set(face_edges(second.faces).values()) == {2}
    restored = PolygonMesh(**json.loads(json.dumps(first.to_dict())))
    assert (
        restored.loop_cut((1, middle)).to_dict()
        == first.loop_cut((1, middle)).to_dict()
    )


def test_named_new_ring_can_be_shaped_without_changing_other_vertices():
    source = cylinder().loop_cut((1, 13), vertex_set_name="ring")
    shaped = source.scaled(
        (0.7, 0.8, 1), vertices=VertexSet("ring"), vertex_set_name="edited"
    )
    assert shaped.vertices[:26] == source.vertices[:26]
    assert shaped.faces == source.faces
    assert shaped.vertex_set("edited") == source.vertex_set("ring")
    assert max(abs(v[0]) for v in shaped.vertices[26:]) == pytest.approx(0.07)


def test_reflection_preserves_polygon_anchor_and_diagonal_for_warped_quad():
    source = PolygonMesh(
        "quad",
        "clay",
        [(0, 0, 0), (1, 0, 0), (1, 1, 0.2), (0, 1, 0)],
        [(0, 1, 2, 3)],
        {"g": [1]},
    )
    reflected = source.scaled((-1, 1, 1))
    assert reflected.faces == [(0, 3, 2, 1)]
    assert reflected.vertex_set("g").indices == (1,)
    assert set(tuple(sorted(t)) for t in reflected.triangulated().triangles) == {
        (0, 1, 2),
        (0, 2, 3),
    }
    expected = source.triangulated().scaled((-1, 1, 1))
    np.testing.assert_allclose(reflected.vertices, expected.vertices, atol=0, rtol=0)
    assert measures(reflected.triangulated()) == pytest.approx(measures(expected))


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(seed_edge=(1, 1)),
        dict(seed_edge=(True, 13)),
        dict(seed_edge=(1, 99)),
        dict(seed_edge=(0, 13)),
        dict(seed_edge=(0, 1)),
        dict(seed_edge=(1, 13), fraction=0),
        dict(seed_edge=(1, 13), fraction=1),
        dict(seed_edge=(1, 13), fraction=float("nan")),
        dict(seed_edge=(1, 13), fraction=True),
        dict(seed_edge=(1, 13), vertex_set_name=" "),
        dict(seed_edge=(1, 13), membership="toggle"),
    ],
)
def test_invalid_requests_fail_without_mutation(kwargs):
    source = cylinder().with_vertex_set("all")
    saved = source.to_dict()
    with pytest.raises(ValueError):
        source.loop_cut(**kwargs)
    assert source.to_dict() == saved


def test_nonplanar_and_bow_tie_traversed_quads_reject():
    warped = cylinder()
    warped.vertices[14] = (0.1, 0.03, 0.13)
    with pytest.raises(ValueError, match="planar|convex"):
        warped.loop_cut((1, 13))
    bow = cylinder()
    a, b, c, d = bow.faces[12]
    bow.faces[12] = (a, c, b, d)
    with pytest.raises(ValueError, match="wound|convex|planar"):
        bow.loop_cut((1, 13))


def test_open_nonmanifold_and_inconsistent_strips_reject():
    source = cylinder()
    open_mesh = PolygonMesh(
        source.name,
        source.role,
        source.vertices.copy(),
        [f for i, f in enumerate(source.faces) if i != 15],
    )
    with pytest.raises(ValueError, match="boundary"):
        open_mesh.loop_cut((1, 13))
    bad = cylinder()
    bad.faces[12] = tuple(reversed(bad.faces[12]))
    with pytest.raises(ValueError, match="wound"):
        bad.loop_cut((1, 13))
    bad = cylinder()
    bad.vertices.append((0.2, 0.3, 0.4))
    bad.faces.append((1, 13, 26))
    with pytest.raises(ValueError, match="Nonmanifold"):
        bad.loop_cut((1, 13))


def test_geometry_metadata_deadline_and_cancel_limits():
    source = cylinder().with_vertex_set("old")
    for budget in (
        LoopCutBudget(max_vertices=37),
        LoopCutBudget(max_faces=47),
        LoopCutBudget(max_triangles=71),
        LoopCutBudget(max_vertex_set_memberships=37),
    ):
        with pytest.raises(ValueError, match="budget"):
            source.loop_cut((1, 13), vertex_set_name="loop", budget=budget)
    event = Event()
    event.set()
    with pytest.raises(LoopCutStopped):
        source.loop_cut((1, 13), budget=LoopCutBudget(cancellation=event))
    with pytest.raises(LoopCutStopped):
        source.loop_cut((1, 13), budget=LoopCutBudget(max_seconds=1e-12))
    with pytest.raises(ValueError):
        replace(LoopCutBudget(), max_faces=True)


def test_incidence_and_traversal_have_cooperative_checkpoints():
    snapshot = _capture_polygon(cylinder(128))
    calls = 0

    def cancel():
        nonlocal calls
        calls += 1
        if calls == 2:
            raise LoopCutStopped("inside topology work")

    with pytest.raises(LoopCutStopped):
        _incidence(snapshot, cancel)
    calls = 0
    edges = _incidence(snapshot, lambda: None)
    with pytest.raises(LoopCutStopped):
        _strip(snapshot, (1, 129), edges, cancel)


def test_face_records_checked_before_copy_and_triangle_delivery_not_inferred():
    class Oversized(list):
        def __iter__(self):
            raise AssertionError("No unbounded face copy")

    source = cylinder()
    source.faces[0] = Oversized([0, 1, 2, 3, 4])
    with pytest.raises(ValueError, match="triangle/quad"):
        source.loop_cut((1, 13))
    assert not hasattr(Cylinder().mesh(12)[0], "loop_cut")


def test_planarity_tolerance_distinguishes_near_planar_from_warped():
    vertices = [
        (-1, -1, -1),
        (1, -1, -1),
        (1, 1, -1),
        (-1, 1, -1),
        (-1, -1, 1),
        (1, -1, 1),
        (1, 1, 1),
        (-1, 1, 1),
    ]
    faces = [
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (1, 2, 6, 5),
        (2, 3, 7, 6),
        (3, 0, 4, 7),
    ]
    for offset, passes in [(1e-10, True), (1e-7, False)]:
        points = vertices.copy()
        points[5] = (1, -1 + offset, 1)
        mesh = PolygonMesh("cube", "clay", points, faces.copy())
        if passes:
            assert len(mesh.loop_cut((0, 4)).vertices) == 12
        else:
            with pytest.raises(ValueError, match="planar"):
                mesh.loop_cut((0, 4))


def test_source_mutation_after_capture_cannot_change_cut_or_named_membership(
    monkeypatch,
):
    import waxworks.models.mesh_loop_cut as engine

    source = cylinder().with_vertex_set("old")
    expected = source.loop_cut((1, 13), vertex_set_name="new")
    capture = engine._capture_polygon

    def mutate_after_capture(mesh, *args):
        snapshot = capture(mesh, *args)
        if mesh is source:
            mesh.vertices[1] = (9, 9, 9)
            mesh.faces[12] = (1, 2, 3)
            mesh.vertex_sets["old"] = VertexIndices(())
        return snapshot

    monkeypatch.setattr(engine, "_capture_polygon", mutate_after_capture)
    assert (
        source.loop_cut((1, 13), vertex_set_name="new").to_dict() == expected.to_dict()
    )
