"""Closed all-quad sphere construction, explicit logical domain and delivery."""

import json
import math
from collections import Counter
from threading import Event

import numpy as np
import pytest

from waxworks.mesh import (
    AffineMesh,
    MeshTopologyBudget,
    MeshTopologyStopped,
    MeshTransform,
    QuadSphereMesh,
)
from waxworks.models import QuadSphere
from waxworks.models.mesh_bisect import _closed
from waxworks.models.polygon_mesh import _capture_polygon


@pytest.mark.parametrize("n", [1, 2, 12, 64])
def test_cube_seams_winding_vertex_links_valence_radius_and_euler(n):
    virtual = QuadSphere(1.25).mesh_modifier(divisions=n)
    mesh = virtual.materialize()
    assert len(mesh.vertices) == 6 * n * n + 2 and len(mesh.faces) == 6 * n * n
    assert len(mesh.triangulated().triangles) == 12 * n * n
    assert all(len(f) == 4 for f in mesh.faces)
    assert len(set(mesh.vertices)) == len(mesh.vertices)
    edges = Counter(
        (a, b) for f in mesh.faces for a, b in zip(f, f[1:] + f[:1], strict=True)
    )
    assert all(c == 1 and edges[b, a] == 1 for (a, b), c in edges.items())
    valence = Counter(a for a, b in edges)
    assert Counter(valence.values()) == ({3: 8} if n == 1 else {3: 8, 4: 6 * n * n - 6})
    assert len(mesh.vertices) - len(edges) // 2 + len(mesh.faces) == 2
    assert all(
        math.isclose(math.hypot(*p), 1.25, rel_tol=2e-15, abs_tol=0)
        for p in mesh.vertices
    )
    for face in mesh.faces:
        a, b, c = (np.asarray(mesh.vertices[i]) for i in face[:3])
        assert np.dot(np.cross(b - a, c - a), a) > 0
    _closed(_capture_polygon(mesh), lambda: None)


def test_deterministic_ids_independent_materializations_and_opt_in_sets():
    unnamed = QuadSphere().mesh_modifier(divisions=4)
    assert unnamed.logical_vertex_set_names() == ()
    named = QuadSphere().mesh_modifier(divisions=4, vertex_set_name="generated")
    assert named.logical_vertex_set("generated").indices == tuple(range(98))
    empty = QuadSphere().mesh_modifier(
        divisions=4, vertex_set_name="empty", membership="remove"
    )
    assert empty.logical_vertex_set("empty").indices == ()
    restored = QuadSphereMesh.from_dict(json.loads(json.dumps(named.to_dict())))
    assert restored.to_dict() == named.to_dict()
    a, b = named.materialize(), named.materialize()
    assert a.to_dict() == b.to_dict() == restored.materialize().to_dict()
    assert a.vertex_set("generated") == named.logical_vertex_set("generated")
    a.vertices[0] = (9, 9, 9)
    a.faces.clear()
    a.vertex_sets.clear()
    assert b.to_dict() == named.materialize().to_dict()


def test_queries_and_logical_limits_do_not_evaluate_coordinates(monkeypatch):
    def forbid(*args):
        raise AssertionError("XYZ was evaluated")

    monkeypatch.setattr(QuadSphereMesh, "_points", forbid)
    value = QuadSphere().mesh_modifier(divisions=64)
    assert (
        value.stored_vertex_count,
        value.logical_vertex_count,
        value.logical_face_count,
    ) == (0, 24578, 24576)
    empty = QuadSphere().mesh_modifier(
        divisions=64, vertex_set_name="empty", membership="remove"
    )
    assert empty.logical_vertex_set("empty").indices == ()
    value.transform_modifier(MeshTransform()).to_dict()
    QuadSphereMesh.from_dict(value.to_dict())
    for budget in [
        MeshTopologyBudget(max_vertices=24577),
        MeshTopologyBudget(max_faces=24575),
        MeshTopologyBudget(max_triangles=49151),
        MeshTopologyBudget(max_vertex_set_memberships=24577),
    ]:
        with pytest.raises(ValueError, match="budget"):
            QuadSphere().mesh_modifier(
                divisions=64, vertex_set_name="all", budget=budget
            )
    with pytest.raises(ValueError, match="budget"):
        value.materialize(budget=MeshTopologyBudget(max_vertices=24577))


def test_affine_recipe_streaming_matches_eager_geometry_and_sets():
    value = QuadSphere(1).mesh_modifier(divisions=12, vertex_set_name="all")
    transform = MeshTransform((0.2, 0.3, 0.4), (10, 20, 30), (-1, 2, 1))
    affine = value.transform_modifier(transform)
    assert affine.stored_vertex_count == 0
    result = affine.materialize()
    expected = value.materialize().transformed(transform)
    np.testing.assert_allclose(result.vertices, expected.vertices, atol=2e-15, rtol=0)
    assert result.faces == expected.faces and result.vertex_sets == expected.vertex_sets
    restored = AffineMesh.from_dict(json.loads(json.dumps(affine.to_dict())))
    assert restored.materialize().to_dict() == result.to_dict()


@pytest.mark.parametrize("radius", [0, -1, True, math.nan, math.inf])
def test_invalid_radii_are_rejected(radius):
    with pytest.raises(ValueError):
        QuadSphere(radius)


@pytest.mark.parametrize("n", [0, -1, True, 1.5, 257, 10**100])
def test_invalid_resolution_and_recipe_are_rejected(n):
    with pytest.raises(ValueError):
        QuadSphere().mesh_modifier(divisions=n)


def test_eager_paths_match_recipe_and_bad_serialized_parameters_fail():
    model = QuadSphere(0.3)
    virtual = model.mesh_modifier(divisions=12)
    assert model.control_mesh(divisions=12).to_dict() == virtual.materialize().to_dict()
    assert model.mesh(12)[0].to_dict() == virtual.triangulated().to_dict()
    for update in [
        dict(kind="bad"),
        dict(mapping="hidden-template"),
        dict(divisions=True),
        dict(vertex_sets={"x": [999999]}),
        dict(vertex_sets=[]),
    ]:
        with pytest.raises(ValueError):
            QuadSphereMesh.from_dict(virtual.to_dict() | update)


def test_cancellation_and_deferred_numeric_failure():
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        QuadSphere().mesh_modifier(budget=MeshTopologyBudget(cancellation=event))
    with pytest.raises(MeshTopologyStopped):
        QuadSphere().mesh_modifier(budget=MeshTopologyBudget(max_seconds=1e-12))
    # Positive finite input can still fail actual face arithmetic; no partial result.
    extreme = QuadSphere(1.7e308).mesh_modifier(divisions=1)
    with pytest.raises(ValueError, match="overflow|finite"):
        extreme.materialize()
