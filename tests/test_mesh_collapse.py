"""MESH-33: deterministic endpoint cleanup and explicit metadata through actions."""

import json
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_surface import actions
from waxworks.cli import main
from waxworks.mesh import (
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    VertexIndices,
)


def octahedron():
    # One deliberately short edge(0,2); all other edges are longer than.2m.
    points = [(0, 0, 1), (0, 0, -1), (0.1, 0, 0.9), (0, 1, 0), (-1, 0, 0), (0, -1, 0)]
    faces = [
        (0, 2, 3),
        (0, 3, 4),
        (0, 4, 5),
        (0, 5, 2),
        (1, 3, 2),
        (1, 4, 3),
        (1, 5, 4),
        (1, 2, 5),
    ]
    return PolygonMesh("short-edge", "primitive", points, faces)


def test_endpoint_cleanup_geometry_links_maps_and_no_membership_inheritance():
    m = (
        octahedron()
        .with_vertex_set("deleted", VertexIndices((0,)))
        .with_vertex_set("keep", VertexIndices((2,)))
        .with_vertex_set("empty", VertexIndices(()))
    )
    saved = m.to_dict()
    result = actions().collapse_mesh(
        m,
        tolerance_m=0.2,
        protected_vertices=VertexIndices((2,)),
        vertex_set_name="changed",
    )
    r = result.to_dict()["diagnostics"]
    out = result.materialize()
    assert r["collapses"] == 1 and r["deleted_old_ids"] == [0]
    assert r["collapsed_to_old_id"] == {"0": 2}
    assert len(out.vertices) == 5 and len(out.faces) == 6
    assert (
        out.vertex_set("deleted").indices == ()
        and out.vertex_set("empty").indices == ()
    )
    kept = r["old_to_new"]["2"]
    assert out.vertices[kept] == m.vertices[2]
    assert out.vertex_set("keep").indices == (kept,)
    assert out.vertex_set("changed").indices
    assert m.to_dict() == saved and r["output_solid"]["embedded_intersections"] == 0
    assert r["max_original_point_displacement_m"] <= 0.2
    assert r["termination"] == "completed-local-eligibility"
    for old, new in r["old_to_new"].items():
        np.testing.assert_array_equal(out.vertices[new], m.vertices[int(old)])
    assert (
        result.to_dict()
        == actions()
        .collapse_mesh(
            m,
            tolerance_m=0.2,
            protected_vertices=VertexIndices((2,)),
            vertex_set_name="changed",
        )
        .to_dict()
    )


def test_full_simplicial_link_rejects_tetrahedron_despite_two_common_neighbors():
    m = PolygonMesh(
        "tetra",
        "primitive",
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)],
        [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)],
    )
    r = actions().collapse_mesh(m, tolerance_m=2).to_dict()["diagnostics"]
    assert r["collapses"] == 0 and r["ineligible_attempts"]["simplicial-link"] == 6
    assert r["remaining_short_edges"]
    assert all(e["reason"] == "simplicial-link" for e in r["remaining_short_edges"])


def test_count_stop_protection_and_rejection_are_explicit(tmp_path, capsys):
    m = octahedron()
    saved = m.to_dict()
    r = (
        actions()
        .collapse_mesh(m, tolerance_m=0.2, max_collapses=0)
        .to_dict()["diagnostics"]
    )
    assert r["termination"] == "qualified-partial-count-limit" and r["collapses"] == 0
    r = (
        actions()
        .collapse_mesh(m, tolerance_m=0.2, protected_vertices=VertexIndices((0, 2)))
        .to_dict()["diagnostics"]
    )
    assert r["collapses"] == 0 and r["ineligible_attempts"]["both-endpoints-protected"]
    e = Event()
    e.set()
    with pytest.raises(MeshTopologyStopped):
        actions().collapse_mesh(
            m, tolerance_m=0.2, budget=MeshTopologyBudget(cancellation=e)
        )
    with pytest.raises(ValueError):
        actions().collapse_mesh(m, tolerance_m=-1)
    with pytest.raises(ValueError):
        actions().collapse_mesh(
            m, tolerance_m=0.2, protected_vertices=VertexIndices((100,))
        )
    assert m.to_dict() == saved
    path = tmp_path / "source.json"
    path.write_text(json.dumps(saved))
    assert (
        main(
            [
                "assets",
                "collapse-mesh",
                "--input",
                str(path),
                "--tolerance-m",
                ".2",
                "--protected-vertices",
                "2",
            ]
        )
        == 0
    )
    assert json.loads(capsys.readouterr().out)["diagnostics"]["collapses"] == 1


def test_cluster_radius_bounds_accumulated_endpoint_drift():
    from waxworks.models import Cylinder

    m = PolygonMesh.from_mesh(Cylinder(0.01, 1).mesh(12)[0])
    result = actions().collapse_mesh(m, tolerance_m=0.011, max_collapses=64)
    report = result.to_dict()["diagnostics"]
    assert report["ineligible_attempts"].get("original-cluster-radius", 0) > 0
    for deleted, retained in report["collapsed_to_old_id"].items():
        assert np.linalg.norm(
            np.asarray(m.vertices[int(deleted)]) - m.vertices[retained]
        ) <= 0.011 * (1 + 1e-12)


def test_final_global_qualification_rejects_nested_shell_after_dent_is_filled():
    from tests.test_mesh_surface import triangles

    body = actions().refine_mesh(triangles(), target_edge_m=0.8).materialize()
    centre = next(i for i, p in enumerate(body.vertices) if tuple(p) == (0, 0, 1))
    body.vertices[centre] = (0, 0, 0.5)
    tetra = [
        (-0.03, -0.03, 0.79),
        (0.03, -0.03, 0.79),
        (-0.03, 0.03, 0.79),
        (-0.03, -0.03, 0.85),
    ]
    n = len(body.vertices)
    extra = [
        tuple(n + i for i in f) for f in [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)]
    ]
    m = PolygonMesh(
        "dented-with-island", "primitive", body.vertices + tetra, body.faces + extra
    ).with_vertex_set("source")
    saved = m.to_dict()
    protected = VertexIndices(tuple(i for i in range(len(m.vertices)) if i != centre))
    with pytest.raises(ValueError, match="Nested|Intersection|contact"):
        actions().collapse_mesh(
            m,
            tolerance_m=0.8,
            max_collapses=1,
            protected_vertices=protected,
            vertex_set_name="unqualified",
        )
    assert m.to_dict() == saved


def two_short_edges():
    source = octahedron()
    source.vertices[3] = (0, 0.2, 0.8)
    return source


def test_explicit_target_does_not_substitute_shorter_incident_edge():
    source = two_short_edges().with_vertex_set("deleted", VertexIndices((3,)))
    before = source.to_dict()
    legacy = actions().collapse_mesh(source, tolerance_m=0.3, max_collapses=1).to_dict()
    assert legacy["diagnostics"]["collapsed_to_old_id"] == {"2": 0}
    result = (
        actions()
        .collapse_mesh(source, tolerance_m=0.3, edges=[(3, 2), (2, 3)], max_collapses=1)
        .to_dict()
    )
    assert result["diagnostics"]["collapsed_to_old_id"] == {"3": 2}
    assert result["diagnostics"]["requested_edges"] == [[2, 3]]
    assert result["diagnostics"]["edge_target_outcomes"] == [
        {"edge": [2, 3], "status": "collapsed"}
    ]
    assert result["mesh"]["vertex_sets"]["deleted"] == []
    assert source.to_dict() == before


def test_empty_targets_are_fresh_identity_and_no_target_inherits_a_deleted_endpoint():
    source = two_short_edges()
    empty = actions().collapse_mesh(source, tolerance_m=0.3, edges=[]).to_dict()
    assert empty["mesh"] == source.to_dict()
    assert empty["diagnostics"]["collapses"] == 0
    result = (
        actions()
        .collapse_mesh(source, tolerance_m=0.3, edges=[(0, 2), (2, 3)])
        .to_dict()["diagnostics"]
    )
    assert result["collapsed_to_old_id"] == {"2": 0}
    assert result["edge_target_outcomes"] == [
        {"edge": [0, 2], "status": "collapsed"},
        {"edge": [2, 3], "status": "removed-by-another-target-collapse"},
    ]


@pytest.mark.parametrize(
    "edge_request", ["0,2", [[0, 0]], [[0, 100]], [[False, 2]], [[0, 1]], [[0, 2, 3]]]
)
def test_invalid_target_edges_reject_without_changing_source(edge_request):
    source = two_short_edges()
    before = source.to_dict()
    with pytest.raises(ValueError):
        actions().collapse_mesh(source, tolerance_m=0.3, edges=edge_request)
    assert source.to_dict() == before


@pytest.mark.parametrize(
    "tolerance, count, protected, reason",
    [
        (0.1, 1, (), "not-short"),
        (0.3, 0, (), "count-limit"),
        (0.3, 1, (2, 3), "protected"),
    ],
)
def test_requested_but_ineligible_edge_has_no_neighbor_fallback(
    tolerance, count, protected, reason
):
    source = two_short_edges()
    result = (
        actions()
        .collapse_mesh(
            source,
            tolerance_m=tolerance,
            edges=[(2, 3)],
            max_collapses=count,
            protected_vertices=VertexIndices(protected),
        )
        .to_dict()
    )
    assert result["mesh"] == source.to_dict()
    assert result["diagnostics"]["edge_target_outcomes"] == [
        {"edge": [2, 3], "status": reason}
    ]


def test_targeted_collapse_cli_and_functional_method_agree(tmp_path, capsys):
    from waxworks.mesh import PythonSurfaceKernel

    source = two_short_edges()
    expected = source.collapsed_edges(
        kernel=PythonSurfaceKernel(), tolerance_m=0.3, edges=[(2, 3)], max_collapses=1
    ).to_dict()
    mesh_file = tmp_path / "mesh.json"
    edges_file = tmp_path / "edges.json"
    mesh_file.write_text(json.dumps(source.to_dict()))
    edges_file.write_text("[[2,3]]")
    assert (
        main(
            [
                "assets",
                "collapse-mesh",
                "--input",
                str(mesh_file),
                "--tolerance-m",
                ".3",
                "--max-collapses",
                "1",
                "--edges",
                str(edges_file),
            ]
        )
        == 0
    )
    assert json.loads(capsys.readouterr().out) == expected


def test_injected_kernel_cannot_substitute_a_valid_unrequested_collapse():
    from waxworks.di import WaxworksConfig
    from waxworks.mesh import PythonSurfaceKernel

    class Wrong(PythonSurfaceKernel):
        def collapse(self, source, *, edges=None, **kwargs):
            return super().collapse(source, edges=[(0, 2)], **kwargs)

    class Config(WaxworksConfig):
        def get_surface_kernel_class(self):
            return Wrong

    with pytest.raises(ValueError, match="unrequested"):
        actions(Config()).collapse_mesh(
            two_short_edges(), tolerance_m=0.3, edges=[(2, 3)], max_collapses=1
        )


def test_target_capture_and_legacy_injected_kernel_compatibility():
    from waxworks.mesh import PythonSurfaceKernel

    class Legacy(PythonSurfaceKernel):
        def collapse(
            self,
            source,
            *,
            tolerance_m,
            max_collapses=512,
            protected_vertices=None,
            vertex_set_name=None,
            membership="add",
            budget=None,
        ):
            return super().collapse(
                source,
                tolerance_m=tolerance_m,
                max_collapses=max_collapses,
                protected_vertices=protected_vertices,
                vertex_set_name=vertex_set_name,
                membership=membership,
                budget=budget,
            )

    source = two_short_edges()
    legacy = source.collapsed_edges(kernel=Legacy(), tolerance_m=0.3, max_collapses=1)
    assert legacy.to_dict()["diagnostics"]["collapsed_to_old_id"] == {"2": 0}
    with pytest.raises(ValueError, match="does not support explicit edges"):
        source.collapsed_edges(kernel=Legacy(), tolerance_m=0.3, edges=[])
    request_edges = [[2, 3]]

    class Mutating(PythonSurfaceKernel):
        def collapse(self, source, *, edges=None, **kwargs):
            request_edges.clear()
            assert edges == ((2, 3),)
            return super().collapse(source, edges=edges, **kwargs)

    result = source.collapsed_edges(
        kernel=Mutating(), tolerance_m=0.3, edges=request_edges, max_collapses=1
    )
    assert result.to_dict()["diagnostics"]["collapsed_to_old_id"] == {"3": 2}


def test_raw_target_limit_and_targeted_cancellation_are_atomic():
    source = two_short_edges()
    before = source.to_dict()
    with pytest.raises(ValueError, match="budget"):
        actions().collapse_mesh(
            source,
            tolerance_m=0.3,
            edges=[(0, 2)] * 25,
            budget=MeshTopologyBudget(max_triangles=8),
        )
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        actions().collapse_mesh(
            source,
            tolerance_m=0.3,
            edges=[(2, 3)],
            budget=MeshTopologyBudget(cancellation=event),
        )
    assert source.to_dict() == before


def test_target_order_is_not_priority_and_rejected_target_is_reported():
    source = two_short_edges()
    a = (
        actions()
        .collapse_mesh(source, tolerance_m=0.3, edges=[(0, 2), (2, 3)])
        .to_dict()
    )
    b = (
        actions()
        .collapse_mesh(source, tolerance_m=0.3, edges=[(3, 2), (2, 0)])
        .to_dict()
    )
    assert a == b
    tetra = PolygonMesh(
        "tetra",
        "primitive",
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)],
        [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)],
    )
    rejected = actions().collapse_mesh(tetra, tolerance_m=2, edges=[(0, 1)]).to_dict()
    assert rejected["mesh"] == tetra.to_dict()
    assert rejected["diagnostics"]["edge_target_outcomes"] == [
        {"edge": [0, 1], "status": "rejected-by-validity-checks"}
    ]


def test_empty_edge_selection_still_rejects_an_invalid_solid():
    source = two_short_edges()
    source.faces = [tuple(reversed(f)) for f in source.faces]
    with pytest.raises(ValueError, match="inward"):
        actions().collapse_mesh(source, tolerance_m=0.3, edges=[])
