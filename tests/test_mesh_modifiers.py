"""Logical modifier IDs, deferred XYZ, explicit allocation and source ownership."""

import copy
import json
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_bisect import cube, incidence, volume
from waxworks.mesh import (
    AffineMesh,
    MeshPlane,
    MeshTopologyBudget,
    MeshTopologyStopped,
    MeshTransform,
    MirroredMesh,
    PolygonMesh,
    VertexIndices,
)
from waxworks.models import Cylinder


def test_mirror_logical_domain_is_explicit_and_actual_positions_are_deferred(
    monkeypatch,
):
    def forbid(*args):
        raise AssertionError("Mirror coordinates were evaluated")

    monkeypatch.setattr(MirroredMesh, "_points", forbid)
    source = cube().with_vertex_set("old")
    virtual = source.symmetry_modifier(vertex_set_name="generated")
    assert type(virtual) is MirroredMesh
    assert virtual.stored_vertex_count == 8
    assert virtual.logical_vertex_count == 12
    assert virtual.logical_face_count == 10
    assert virtual.logical_triangle_count == 20
    assert virtual.logical_vertex_set("old").indices == (0, 1, 2, 3)
    assert virtual.logical_vertex_set("generated").indices == tuple(range(4, 12))
    assert virtual.logical_vertex_set_names() == ("generated", "old")
    assert "vertices" not in virtual.to_dict()
    assert not hasattr(virtual, "vertices") and not hasattr(virtual, "vertex_set")
    transformed = virtual.transform_modifier(MeshTransform(scale=(2, 1, 1)))
    assert (
        transformed.stored_vertex_count == 8 and transformed.logical_vertex_count == 12
    )
    assert transformed.logical_vertex_set("generated") == virtual.logical_vertex_set(
        "generated"
    )
    transformed.to_dict()


@pytest.mark.parametrize("side", ["positive", "negative"])
@pytest.mark.parametrize("plane", [MeshPlane(), MeshPlane(normal=(1, 0.2, 0.3))])
def test_mirror_winding_seam_ids_memberships_and_independent_materializations(
    side, plane
):
    source = cube().with_vertex_set("old").with_vertex_set("empty", VertexIndices(()))
    virtual = source.symmetry_modifier(
        plane, source_side=side, vertex_set_name="mirror"
    )
    recipe = copy.deepcopy(virtual.to_dict())
    source.vertices[0] = (99, 99, 99)
    source.faces.clear()
    source.vertex_sets.clear()
    a, b = virtual.materialize(), virtual.materialize()
    assert a.to_dict() == b.to_dict()
    assert len(a.vertices) == virtual.logical_vertex_count
    incidence(a)
    assert volume(a) == pytest.approx(8)
    assert len(set(a.vertices)) == len(a.vertices)
    for name in virtual.logical_vertex_set_names():
        assert a.vertex_set(name) == virtual.logical_vertex_set(name)
    a.vertices[0] = (88, 88, 88)
    a.faces.clear()
    a.vertex_sets.clear()
    assert virtual.to_dict() == recipe
    assert b.to_dict() == virtual.materialize().to_dict()
    assert (
        MirroredMesh.from_dict(json.loads(json.dumps(recipe))).materialize().to_dict()
        == b.to_dict()
    )


def test_mirror_removes_target_sets_retains_empty_names_and_does_not_inherit():
    source = cube().with_vertex_set("target", VertexIndices((0, 3, 4, 7)))
    value = source.symmetry_modifier(vertex_set_name="new", membership="remove")
    assert value.logical_vertex_set("target").indices == ()
    assert value.logical_vertex_set("new").indices == ()
    with pytest.raises(ValueError, match="Unknown"):
        value.logical_vertex_set("missing")
    # Pure symmetry repeats geometrically, but the old generated target members
    # disappear unless explicitly recaptured in the new logical domain.
    first = cube().symmetry_modifier(vertex_set_name="generated").materialize()
    repeat = first.symmetry_modifier().materialize()
    assert sorted(first.vertices) == sorted(repeat.vertices)
    assert len(repeat.vertex_set("generated").indices) < len(
        first.vertex_set("generated").indices
    )


def test_affine_composition_matches_eager_order_nonuniform_scale_and_reflection():
    base = cube().symmetry_modifier(vertex_set_name="side")
    a = MeshTransform((0.2, -0.3, 0.4), (15, 25, 35), (-1, 2, 3))
    b = MeshTransform((0.1, 0.2, 0.3), (-20, 10, 5), (2, 0.5, 1))
    pivot = (0.2, 0.1, -0.3)
    value = base.transform_modifier(a, pivot_m=pivot).transform_modifier(b)
    expected = base.materialize().transformed(a, pivot_m=pivot).transformed(b)
    got = value.materialize()
    np.testing.assert_allclose(got.vertices, expected.vertices, atol=2e-14, rtol=0)
    assert got.faces == expected.faces
    assert got.vertex_sets == expected.vertex_sets
    assert volume(got) == pytest.approx(volume(expected))
    incidence(got)
    restored = AffineMesh.from_dict(json.loads(json.dumps(value.to_dict())))
    assert restored.materialize().to_dict() == value.materialize().to_dict()
    twice = value.transform_modifier(MeshTransform(scale=(-1, 1, 1))).materialize()
    assert twice.faces == base.materialize().faces


def test_affine_captures_plain_mesh_and_does_not_reinterpret_post_mirror_plane():
    source = cube().with_vertex_set("g", VertexIndices((0, 1)))
    transform = MeshTransform((0.5, 0, 0), (0, 0, 30), (2, 1, 1))
    before = source.transform_modifier(transform)
    expected = source.transformed(transform)
    source.vertices.clear()
    assert before.materialize().to_dict() == expected.to_dict()
    assert (
        AffineMesh.from_dict(before.to_dict()).materialize().to_dict()
        == expected.to_dict()
    )
    mirrored_then_moved = (
        cube().symmetry_modifier().transform_modifier(transform).materialize()
    )
    moved_then_mirrored = (
        cube()
        .transform_modifier(transform)
        .materialize()
        .symmetry_modifier()
        .materialize()
    )
    assert sorted(mirrored_then_moved.vertices) != sorted(moved_then_mirrored.vertices)


def test_logical_output_limits_before_expansion_and_evaluation_limits(monkeypatch):
    def forbid(*args):
        raise AssertionError("Unexpected coordinate expansion")

    monkeypatch.setattr(MirroredMesh, "_points", forbid)
    for budget in [
        MeshTopologyBudget(max_vertices=11),
        MeshTopologyBudget(max_faces=9),
        MeshTopologyBudget(max_triangles=19),
        MeshTopologyBudget(max_vertex_set_memberships=7),
    ]:
        with pytest.raises(ValueError, match="budget"):
            cube().symmetry_modifier(vertex_set_name="mirror", budget=budget)
    value = cube().symmetry_modifier()
    with pytest.raises(ValueError, match="budget"):
        value.materialize(budget=MeshTopologyBudget(max_vertices=11))
    with pytest.raises(ValueError, match="budget"):
        value.transform_modifier(
            MeshTransform(), budget=MeshTopologyBudget(max_vertices=11)
        )


def test_deferred_coordinate_failures_and_cancellation_publish_no_partial_result():
    source = cube().translated((2, 0, 0))
    value = source.transform_modifier(MeshTransform(scale=(1e308, 1, 1)))
    with pytest.raises(ValueError, match="finite"):
        value.materialize()
    collapsed = cube().transform_modifier(MeshTransform((1e20, 0, 0)))
    with pytest.raises(ValueError, match="Collapsed"):
        collapsed.materialize()
    event = Event()
    event.set()
    budget = MeshTopologyBudget(cancellation=event)
    for operation in [
        lambda: cube().symmetry_modifier(budget=budget),
        lambda: cube().transform_modifier(MeshTransform(), budget=budget),
        lambda: value.materialize(budget=budget),
    ]:
        with pytest.raises(MeshTopologyStopped):
            operation()


def test_recipe_loading_rejects_changed_seam_topology_versions_and_counts():
    value = cube().symmetry_modifier()
    for update in [
        dict(kind="unknown"),
        dict(seam=[]),
        dict(seam=[1000]),
        dict(logical_vertex_count=1),
        dict(vertex_sets={"bad": [999]}),
    ]:
        record = value.to_dict() | update
        with pytest.raises(ValueError):
            MirroredMesh.from_dict(record)
    record = value.to_dict()
    record["half"]["faces"].pop()
    with pytest.raises(ValueError):
        MirroredMesh.from_dict(record)
    record = cube().transform_modifier(MeshTransform()).to_dict()
    record["steps"] *= 65
    with pytest.raises(ValueError, match="steps"):
        AffineMesh.from_dict(record)


def test_delivery_triangle_mesh_uses_same_logical_index_domain():
    value = Cylinder().control_mesh(12).symmetry_modifier(vertex_set_name="mirror")
    delivered = value.triangulated()
    assert delivered.to_dict() == value.materialize().triangulated().to_dict()
    assert delivered.vertex_set("mirror") == value.logical_vertex_set("mirror")


def test_neutral_modifier_glb_delivery_preserves_logical_named_ids():
    import struct

    from waxworks.asset_pack.glb_export import encode_glb
    from waxworks.assets.meta_object import Shader, shader_parameters

    value = (
        cube().with_vertex_set("source").symmetry_modifier(vertex_set_name="generated")
    )
    delivered = value.triangulated()
    shader = Shader(
        "waxworks.shader.clay",
        "clay",
        "Clay",
        "Neutral infrastructure fixture.",
        parameters=shader_parameters(color=(0.3, 0.4, 0.5)),
    )
    data = encode_glb(
        [delivered],
        [shader.to_dict()],
        {"copyright": "Original test fixture, CC BY4.0"},
    )
    size = struct.unpack_from("<I", data, 12)[0]
    gltf = json.loads(data[20 : 20 + size])
    primitive = gltf["meshes"][0]["primitives"][0]
    assert (
        gltf["accessors"][primitive["attributes"]["POSITION"]]["count"]
        == value.logical_vertex_count
    )
    assert gltf["meshes"][0]["extras"]["waxworks_vertex_sets"] == {
        n: list(value.logical_vertex_set(n).indices)
        for n in value.logical_vertex_set_names()
    }


def test_translated_oblique_recipe_preserves_logical_ids_and_numerical_geometry():
    plane = MeshPlane((12, -8, 5), (1, 0.3, 0.2))
    value = (
        cube().translated((12, -8, 5)).symmetry_modifier(plane, vertex_set_name="seam")
    )
    restored = MirroredMesh.from_dict(json.loads(json.dumps(value.to_dict())))
    assert restored.logical_vertex_set("seam") == value.logical_vertex_set("seam")
    assert restored.materialize().faces == value.materialize().faces
    np.testing.assert_allclose(
        restored.materialize().vertices,
        value.materialize().vertices,
        atol=1e-12,
        rtol=0,
    )


def test_nested_recipe_deadline_stops_inside_mirror_validation(monkeypatch):
    import waxworks.models.mesh_bisect as engine

    record = cube().symmetry_modifier().transform_modifier(MeshTransform()).to_dict()
    clock = [0.0]
    reached = []
    real_incidence = engine._incidence
    monkeypatch.setattr(engine, "perf_counter", lambda: clock[0])

    def expire_inside_nested_mirror(surface, checkpoint):
        reached.append("logical-incidence")
        clock[0] = 2.0
        return real_incidence(surface, checkpoint)

    monkeypatch.setattr(engine, "_incidence", expire_inside_nested_mirror)
    with pytest.raises(MeshTopologyStopped):
        AffineMesh.from_dict(record, budget=MeshTopologyBudget(max_seconds=1))
    assert reached == ["logical-incidence"]


def test_cancellation_during_materialization_leaves_recipe_reusable(monkeypatch):
    value = Cylinder().control_mesh(128).symmetry_modifier()
    original_points = MirroredMesh._points
    event = Event()

    def cancel_midway(self, checkpoint):
        for i, p in enumerate(original_points(self, checkpoint)):
            if i == 3:
                event.set()
                checkpoint()
            yield p

    monkeypatch.setattr(MirroredMesh, "_points", cancel_midway)
    with pytest.raises(MeshTopologyStopped):
        value.materialize(budget=MeshTopologyBudget(cancellation=event))
    monkeypatch.setattr(MirroredMesh, "_points", original_points)
    assert len(value.materialize().vertices) == value.logical_vertex_count


def test_planar_output_validation_does_not_promise_full_rank_matrix():
    plane = PolygonMesh(
        "plane", "clay", [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [(0, 1, 2, 3)]
    )
    value = plane.transform_modifier(
        MeshTransform(scale=(1, 1, 1e-200))
    ).transform_modifier(MeshTransform(scale=(1, 1, 1e-200)))
    assert value.materialize().to_dict() == plane.to_dict()
    # Materialization validates the actual surface; an unused matrix axis can
    # underflow without collapsing any face. No conditioning guarantee is made.


def test_recipe_metadata_budget_checked_before_raw_membership_normalization():
    record = cube().with_vertex_set("all").symmetry_modifier().to_dict()
    with pytest.raises(ValueError, match="budget"):
        MirroredMesh.from_dict(
            record, budget=MeshTopologyBudget(max_vertex_set_memberships=3)
        )
