"""MESH-26: independent stencils, topology, ownership, budgets and shared delivery."""

import copy
import json
import math
import struct
from collections import Counter
from threading import Event

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    MeshTopologyBudget,
    MeshTopologyStopped,
    MeshTransform,
    PolygonMesh,
    SubdivisionSurface,
    VertexIndices,
)
from waxworks.models import SubdivisionBox, SubdivisionCylinder, SubdivisionSphere
from waxworks.models.subdivision_surface import PythonSubdivisionKernel


def cube():
    return SubdivisionBox((2, 2, 2), sharp=False).control_mesh()


def closed(mesh):
    edges = Counter()
    for face in mesh.faces:
        for a, b in zip(face, face[1:] + face[:1]):
            edges[a, b] += 1
    assert all(count == 1 and edges[b, a] == 1 for (a, b), count in edges.items())
    # Euler characteristic of these genus-zero independent fixtures.
    assert len(mesh.vertices) - len(edges) // 2 + len(mesh.faces) == 2


def test_independent_one_step_cube_stencils_and_closed_counts():
    cage = cube()
    s = cage.subdivision_modifier(levels=1)
    p = s.materialize()
    assert (
        s.stored_vertex_count,
        s.logical_vertex_count,
        s.logical_face_count,
        s.logical_triangle_count,
    ) == (8, 26, 24, 48)
    np.testing.assert_allclose(
        p.vertices[:8], np.asarray(cage.vertices) * 5 / 9, rtol=0, atol=1e-15
    )
    assert (0.75, 0.75, 0.0) in p.vertices  # edge stencil, independently calculated
    assert (1.0, 0.0, 0.0) in p.vertices  # face stencil
    assert all(len(f) == 4 for f in p.faces)
    closed(p)
    s2 = cage.subdivision_modifier(levels=2)
    assert (s2.logical_vertex_count, s2.logical_face_count) == (98, 96)


@pytest.mark.parametrize(
    "edges,expected",
    [
        ([], (-5 / 9, -5 / 9, -5 / 9)),
        ([(0, 1)], (-5 / 9, -5 / 9, -5 / 9)),  # dart uses the smooth mask
        ([(0, 1), (0, 3)], (-0.75, -0.75, -1)),
        ([(0, 1), (0, 3), (0, 4)], (-1, -1, -1)),
    ],
)
def test_independent_smooth_dart_crease_corner_and_children(edges, expected):
    s = cube().subdivision_modifier(levels=1, sharp_edges=edges)
    e = s.evaluate()
    np.testing.assert_allclose(
        e.materialize().vertices[0], expected, atol=1e-15, rtol=0
    )
    assert len(e.sharp_edges) == 2 * len(edges)
    # Each sharp edge has precisely its two original endpoints and a midpoint.
    for a, b in edges:
        mid = tuple((np.asarray(cube().vertices[a]) + cube().vertices[b]) / 2)
        i = e.materialize().vertices.index(mid)
        assert tuple(sorted((a, i))) in e.sharp_edges
        assert tuple(sorted((b, i))) in e.sharp_edges


def test_extraordinary_triangle_neighborhood_tetrahedron():
    cage = PolygonMesh(
        "tetra",
        "clay",
        [(1, 1, 1), (-1, -1, 1), (-1, 1, -1), (1, -1, -1)],
        [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)],
    )
    out = cage.subdivision_modifier(levels=1).materialize()
    assert len(out.vertices) == 14 and len(out.faces) == 12
    # valence3: F=P/9, mean edge-midpoints=P/3 -> P'=7P/27.
    np.testing.assert_allclose(
        out.vertices[:4], np.asarray(cage.vertices) * 7 / 27, atol=1e-15, rtol=0
    )
    closed(out)


def test_nested_refinement_and_rigid_uniform_scale_equivariance():
    cage = cube().with_vertex_set("old", VertexIndices((0, 3)))
    edges = [(0, 1), (1, 2)]
    first = cage.subdivision_modifier(levels=1, sharp_edges=edges).evaluate()
    nested = (
        first.materialize()
        .subdivision_modifier(levels=1, sharp_edges=first.sharp_edges)
        .evaluate()
    )
    direct = cage.subdivision_modifier(levels=2, sharp_edges=edges).evaluate()
    assert nested.materialize().to_dict() == direct.materialize().to_dict()
    assert nested.sharp_edges == direct.sharp_edges
    t = MeshTransform(
        translation_m=(0.3, -0.5, 0.7), rotation_degrees=(23, -17, 42), scale=(2, 2, 2)
    )
    transformed = (
        cage.transformed(t)
        .subdivision_modifier(levels=2, sharp_edges=edges)
        .materialize()
    )
    expected = direct.materialize().transformed(t)
    np.testing.assert_allclose(
        transformed.vertices, expected.vertices, atol=2e-15, rtol=0
    )


def test_capture_named_groups_codec_and_independent_outputs():
    cage = (
        cube()
        .with_vertex_set("old", VertexIndices((0, 3)))
        .with_vertex_set("new", VertexIndices((1,)))
    )
    s = cage.subdivision_modifier(levels=1, vertex_set_name="new")
    record = copy.deepcopy(s.to_dict())
    assert s.logical_vertex_set("old").indices == (0, 3)
    assert s.logical_vertex_set("new").indices == (1,) + tuple(range(8, 26))
    assert s.logical_vertex_set_names() == ("new", "old")
    cage.vertices[0] = (999, 999, 999)
    cage.faces.clear()
    cage.vertex_sets.clear()
    clone = SubdivisionSurface.from_dict(json.loads(json.dumps(record)))
    assert clone.to_dict() == record
    a, b = s.materialize(), s.materialize()
    a.vertices[0] = (99, 99, 99)
    assert b.to_dict() == clone.materialize().to_dict()
    assert s.to_dict() == record
    assert cube().subdivision_modifier().logical_vertex_set_names() == ()
    removal = (
        cube()
        .with_vertex_set("target")
        .subdivision_modifier(levels=1, vertex_set_name="target", membership="remove")
    )
    assert removal.logical_vertex_set("target").indices == tuple(range(8))
    with pytest.raises(ValueError):
        s.logical_vertex_set("absent")


@pytest.mark.parametrize("n", [4, 6, 8])
def test_actual_cylinder_caps_rims_shrinkage_counts_and_normal_fans(n):
    model = SubdivisionCylinder(1, 2, n)
    s = model.subdivision_modifier(levels=2)
    e = s.evaluate()
    p = e.materialize()
    assert s.control_vertex_count == 2 * n + 2
    assert len(p.vertices) == 40 * n + 2
    assert len(e.sharp_edges) == 8 * n
    assert min(v[2] for v in p.vertices) == -1 and max(v[2] for v in p.vertices) == 1
    # Finite cubic-curve crease rule at the original rim vertex, twice refined.
    c = math.cos(2 * math.pi / n)
    # Independently use explicit two repeated crease masks instead of a fitted radius.
    r1 = (3 + c) / 4
    edge1 = (1 + c) / 2
    expected = (6 * r1 + 2 * edge1) / 8
    assert p.vertices[0][0] == pytest.approx(expected)
    assert all(math.hypot(x, y) < 1 for x, y, z in p.vertices)
    closed(p)
    d = e.triangulated()
    assert len(d.vertices) == len(p.vertices) + 8 * n
    # At each sharp rim position, each delivered fan belongs either to cap or side.
    for i, point in enumerate(d.vertices):
        touching = [t for t in d.triangles if i in t]
        cap = [all(d.vertices[j][2] == point[2] for j in t) for t in touching]
        if abs(point[2]) == 1 and math.hypot(*point[:2]) > 0.5:
            assert all(cap) or not any(cap)


def test_sharp_box_exact_size_and_normal_delivery_memberships():
    e = SubdivisionBox((2, 4, 6)).subdivision_modifier(levels=0).evaluate()
    assert len(e.materialize().vertices) == 8
    d = e.triangulated()
    assert len(d.vertices) == 24 and len(d.triangles) == 12
    np.testing.assert_array_equal(np.ptp(np.asarray(d.vertices), axis=0), (2, 4, 6))
    for levels in (1, 2, 3):
        out = (
            SubdivisionBox((2, 4, 6)).subdivision_modifier(levels=levels).materialize()
        )
        closed(out)
        np.testing.assert_array_equal(
            np.ptp(np.asarray(out.vertices), axis=0), (2, 4, 6)
        )
    named = SubdivisionSurface(
        SubdivisionBox().control_mesh().with_vertex_set("all"),
        levels=0,
        sharp_edges=SubdivisionBox().sharp_edges(),
    ).triangulated()
    assert named.vertex_set("all").indices == tuple(range(24))


@pytest.mark.parametrize("levels", [-1, 7, True, 1.5])
def test_invalid_levels(levels):
    with pytest.raises(ValueError):
        cube().subdivision_modifier(levels=levels)


@pytest.mark.parametrize(
    "edges", [[(0, 6)], [(0, 1), (1, 0)], [(True, 1)], [(0,)], iter([(0, 1)])]
)
def test_invalid_unsupported_or_duplicate_crease_metadata(edges):
    with pytest.raises(ValueError):
        cube().subdivision_modifier(sharp_edges=edges)


def test_budget_preflight_cancellation_richer_data_open_mesh_and_codec_rejection():
    cage = cube()
    before = copy.deepcopy(cage.to_dict())
    for budget in (
        MeshTopologyBudget(max_vertices=50),
        MeshTopologyBudget(max_faces=50),
        MeshTopologyBudget(max_triangles=100),
    ):
        with pytest.raises(ValueError, match="budget"):
            cage.subdivision_modifier(levels=2, budget=budget)
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        cage.subdivision_modifier(budget=MeshTopologyBudget(cancellation=event))
    s = cage.subdivision_modifier(levels=2)
    with pytest.raises(ValueError, match="budget"):
        s.evaluate(budget=MeshTopologyBudget(max_vertices=50))
    assert cage.to_dict() == before
    cage.faces.pop()
    with pytest.raises(ValueError, match="closed"):
        cage.subdivision_modifier()
    rich = cube()
    rich.uvs = []
    with pytest.raises(ValueError):
        rich.subdivision_modifier()
    record = s.to_dict()
    record["future_attribute"] = {}
    with pytest.raises(ValueError):
        SubdivisionSurface.from_dict(record)
    with pytest.raises(ValueError, match="normal-split"):
        SubdivisionBox().subdivision_modifier(levels=0).evaluate().triangulated(
            budget=MeshTopologyBudget(max_vertices=10)
        )


class RecordingKernel(PythonSubdivisionKernel):
    calls = 0

    def evaluate(self, *args, **kwargs):
        type(self).calls += 1
        return super().evaluate(*args, **kwargs)


class SubdivisionConfig(WaxworksConfig):
    def get_subdivision_kernel_class(self):
        return RecordingKernel


def test_shared_injected_action_cli_and_glb_readback(tmp_path, capsys):
    config = SubdivisionConfig()
    actions = build_injector(config).inject(AssetActions)
    RecordingKernel.calls = 0
    s = actions.subdivision_primitive(SubdivisionBox((2, 4, 6)), levels=0)
    e = actions.evaluate_subdivision(s)
    output = tmp_path / "cube.glb"
    actions.export_subdivision(e, output)
    assert RecordingKernel.calls == 1
    assert (
        main(
            [
                "assets",
                "primitive",
                "--shape",
                "box",
                "--size-m",
                "2",
                "4",
                "6",
                "--levels",
                "0",
                "--glb",
                str(output),
            ],
            config=SubdivisionConfig(),
        )
        == 0
    )
    record = json.loads(capsys.readouterr().out)
    assert RecordingKernel.calls == 2
    assert record["recipe"] == s.to_dict()
    assert record["result"]["canonical"] == e.materialize().to_dict()
    assert record["result"]["backend"] == "python-binary64"
    data = output.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20 : 20 + size])
    primitive = doc["meshes"][0]["primitives"][0]
    acc = doc["accessors"][primitive["attributes"]["NORMAL"]]
    view = doc["bufferViews"][acc["bufferView"]]
    offset = 20 + size + 8 + view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    normals = np.frombuffer(
        data, dtype="<f4", count=acc["count"] * 3, offset=offset
    ).reshape(-1, 3)
    assert len(normals) == 24
    assert set(map(tuple, normals)) == {
        (1.0, 0.0, 0.0),
        (-1.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (0.0, -1.0, 0.0),
        (0.0, 0.0, 1.0),
        (0.0, 0.0, -1.0),
    }
    assert (
        main(
            ["assets", "primitive", "--shape", "cylinder", "--ring-vertices", "3"],
            config=SubdivisionConfig(),
        )
        == 1
    )
    assert not capsys.readouterr().out


def test_sampled_compatibility_and_new_mesh_object_adapter():
    from waxworks.models import Cylinder, UVSphere

    old = UVSphere(1).mesh(12)[0]
    assert len(old.vertices) == 62 and len(old.triangles) == 120
    np.testing.assert_allclose(
        np.linalg.norm(old.vertices, axis=1), 1, atol=1e-15, rtol=0
    )
    assert len(Cylinder().mesh(12)[0].vertices) == 26
    for model in (
        SubdivisionBox(),
        SubdivisionSphere(),
        SubdivisionCylinder(ring_vertices=6),
    ):
        assert model.mesh(12)[0].triangles


@pytest.mark.parametrize(
    "model", [SubdivisionBox(), SubdivisionCylinder(ring_vertices=6)]
)
def test_safe_continuation_keeps_creases_and_delivery_triangle_correspondence(model):
    first = model.subdivision_modifier(levels=1).evaluate()
    continued = first.subdivision_modifier(levels=1).evaluate()
    direct = model.subdivision_modifier(levels=2).evaluate()
    assert continued.materialize().to_dict() == direct.materialize().to_dict()
    assert continued.sharp_edges == direct.sharp_edges
    canonical = direct.materialize().triangulated()
    delivery = direct.triangulated()
    assert [[canonical.vertices[i] for i in t] for t in canonical.triangles] == [
        [delivery.vertices[i] for i in t] for t in delivery.triangles
    ]


def test_delivery_membership_preflight_and_cancel_after_capture():
    s = SubdivisionSurface(
        SubdivisionBox().control_mesh().with_vertex_set("corners"),
        levels=0,
        sharp_edges=SubdivisionBox().sharp_edges(),
    )
    e = s.evaluate()
    with pytest.raises(ValueError, match="membership budget"):
        e.triangulated(budget=MeshTopologyBudget(max_vertex_set_memberships=10))
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        s.evaluate(budget=MeshTopologyBudget(cancellation=event))


@pytest.mark.parametrize(
    "damage", ["groups", "creases", "counts", "topology", "edge_ids"]
)
def test_injected_kernel_output_cannot_bypass_result_validation(damage):
    from dataclasses import replace

    class BadKernel(PythonSubdivisionKernel):
        def evaluate(self, *args, **kwargs):
            e = super().evaluate(*args, **kwargs)
            if damage == "groups":
                e = replace(e, _snapshot=replace(e._snapshot, vertex_sets=()))
            elif damage == "creases":
                e = replace(e, sharp_edges=())
            elif damage == "counts":
                e = replace(e, control_vertex_count=0)
            elif damage == "edge_ids":
                e = replace(e, sharp_edges=((0, 999),))
            else:
                e = replace(
                    e, _snapshot=replace(e._snapshot, faces=e._snapshot.faces[:-1])
                )
            return e

    class BadConfig(WaxworksConfig):
        def get_subdivision_kernel_class(self):
            return BadKernel

    actions = build_injector(BadConfig()).inject(AssetActions)
    source = actions.subdivision_primitive(
        SubdivisionBox(), levels=1, vertex_set_name="refined"
    )
    with pytest.raises(ValueError):
        actions.evaluate_subdivision(source)
