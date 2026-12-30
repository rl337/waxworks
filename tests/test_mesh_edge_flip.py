"""MESH-40 ordered projected flips through real actions, mesh and CLI."""

import json
from threading import Event

import pytest

from tests.test_mesh_surface import actions
from waxworks.cli import main
from waxworks.di import WaxworksConfig
from waxworks.mesh import (
    MeshPlane,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    PythonSurfaceKernel,
    SurfaceKernel,
)


def prism(xy=None, ac=False):
    xy = xy or [(0, 0), (1, 0), (1, 0.1), (0, 1)]
    points = [(x, y, -0.2) for x, y in xy] + [(x, y, 0) for x, y in xy]
    top = [(4, 5, 6), (4, 6, 7)] if ac else [(4, 5, 7), (5, 6, 7)]
    bottom = [(0, 2, 1), (0, 3, 2)] if ac else [(0, 3, 1), (1, 3, 2)]
    faces = top + bottom
    for i in range(4):
        j = (i + 1) % 4
        faces.extend([(i, j, j + 4), (i, j + 4, i + 4)])
    return PolygonMesh(
        "original-prism",
        "regression",
        points,
        faces,
        {"history": [0, 4], "top": [4, 5, 6, 7], "empty": []},
    )


def test_ordered_flip_preserves_vertices_sets_and_composes_two_parent_lineage():
    m = prism()
    before = m.to_dict()
    r = actions().flip_mesh_edges(m, [(5, 7)], plane=MeshPlane(normal=(0, 0, 1)))
    d = r.to_dict()
    out = r.materialize()
    assert out.vertices == m.vertices
    assert out.to_dict()["vertex_sets"] == before["vertex_sets"]
    assert len(out.faces) == len(m.faces)
    assert set(d["diagnostics"]["steps"][0]["replacement"]) == {4, 6}
    assert r.face_ancestors[:2] == ((0, 1), (0, 1))
    assert out.faces[2:] == m.faces[2:]
    assert m.to_dict() == before

    assert d["diagnostics"]["output_solid"]["embedded_intersections"] == 0
    assert len(r.source_sha256) == 64
    again = actions().flip_mesh_edges(
        m, [(5, 7), (4, 6)], plane=MeshPlane(normal=(0, 0, 1))
    )
    assert len(again.to_dict()["diagnostics"]["steps"]) == 2
    assert again.face_ancestors[:2] == ((0, 1), (0, 1))
    assert {frozenset(f) for f in again.materialize().faces} == {
        frozenset(f) for f in m.faces
    }


@pytest.mark.parametrize(
    "kwargs", [{"protected_edges": [(7, 5)]}, {"fixed_faces": [0]}]
)
def test_protected_source_edges_and_fixed_face_slots_fail_atomically(kwargs):
    m = prism()
    before = m.to_dict()
    with pytest.raises(ValueError, match="protected|fixed"):
        actions().flip_mesh_edges(
            m, [(5, 7)], plane=MeshPlane(normal=(0, 0, 1)), **kwargs
        )
    assert m.to_dict() == before


@pytest.mark.parametrize(
    "edges",
    [
        None,
        "5,7",
        [(5, 5)],
        [(True, 7)],
        [(5, 50)],
        [(4, 6)],
        [(5, 7), (5, 7)],
        [(5, 7, 4)],
    ],
)
def test_invalid_or_missing_current_edge_never_returns_partial_work(edges):
    m = prism()
    before = m.to_dict()
    with pytest.raises(ValueError):
        actions().flip_mesh_edges(m, edges, plane=MeshPlane(normal=(0, 0, 1)))
    assert m.to_dict() == before


def test_nonconvex_projection_and_existing_replacement_diagonal_reject():
    m = prism([(0, 0), (-0.2, -0.1), (1, 0), (-0.2, 1)], ac=True)
    with pytest.raises(ValueError, match="convex"):
        actions().flip_mesh_edges(m, [(4, 6)], plane=MeshPlane(normal=(0, 0, 1)))
    m = PolygonMesh(
        "tetra",
        "regression",
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)],
        [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)],
    )
    with pytest.raises(ValueError, match="diagonal"):
        actions().flip_mesh_edges(m, [(0, 1)], plane=MeshPlane(normal=(0, 0, 1)))


def test_empty_sequence_is_fresh_validated_identity_and_cancellation_is_atomic():
    m = prism()
    r = actions().flip_mesh_edges(m, [], plane=MeshPlane())
    assert r.materialize().to_dict() == m.to_dict()
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        actions().flip_mesh_edges(
            m,
            [(5, 7)],
            plane=MeshPlane(normal=(0, 0, 1)),
            budget=MeshTopologyBudget(cancellation=event),
        )
    with pytest.raises(ValueError, match="budget"):
        actions().flip_mesh_edges(
            m,
            [(5, 7)] * 37,
            plane=MeshPlane(normal=(0, 0, 1)),
            budget=MeshTopologyBudget(max_triangles=12),
        )
    inward = prism()
    inward.faces = [tuple(reversed(f)) for f in inward.faces]
    with pytest.raises(ValueError, match="inward"):
        actions().flip_mesh_edges(inward, [], plane=MeshPlane())


def test_injected_kernel_cannot_ignore_the_captured_sequence():
    class Wrong(PythonSurfaceKernel):
        def flip_edges(self, source, edges, **kwargs):
            return super().flip_edges(source, [], **kwargs)

    class Config(WaxworksConfig):
        def get_surface_kernel_class(self):
            return Wrong

    with pytest.raises(ValueError, match="Injected edge flip"):
        actions(Config()).flip_mesh_edges(
            prism(), [(5, 7)], plane=MeshPlane(normal=(0, 0, 1))
        )

    class Unsupported(PythonSurfaceKernel):
        flip_edges = SurfaceKernel.flip_edges

    with pytest.raises(ValueError, match="does not support"):
        prism().flipped_edges([], kernel=Unsupported(), plane=MeshPlane())


def test_cli_mesh_and_action_agree(tmp_path, capsys):
    m = prism()
    expected = m.flipped_edges(
        [(5, 7)], kernel=PythonSurfaceKernel(), plane=MeshPlane(normal=(0, 0, 1))
    ).to_dict()
    source = tmp_path / "mesh.json"
    edges = tmp_path / "steps.json"
    source.write_text(json.dumps(m.to_dict()))
    edges.write_text("[[5,7]]")
    assert (
        main(
            [
                "assets",
                "flip-mesh-edges",
                "--input",
                str(source),
                "--edges",
                str(edges),
                "--normal",
                "0",
                "0",
                "1",
            ]
        )
        == 0
    )
    assert json.loads(capsys.readouterr().out) == expected


def test_projected_convex_flip_rejects_a_self_intersecting_3d_endpoint():
    m = prism()
    points = [list(p) for p in m.vertices]
    points[5][2] = 2.0
    points[1][2] = 1.8
    m = PolygonMesh(m.name, m.role, points, m.faces, dict(m.vertex_sets))
    before = m.to_dict()
    # Identical top/bottom diagonals bound a valid thin sloping solid.
    actions().flip_mesh_edges(m, [], plane=MeshPlane(normal=(0, 0, 1)))
    # The convex projected quad's replacement cuts through the bottom wall.
    with pytest.raises(ValueError, match="intersect|contact|clearance|shell"):
        actions().flip_mesh_edges(m, [(5, 7)], plane=MeshPlane(normal=(0, 0, 1)))
    assert m.to_dict() == before


def test_composed_ancestry_limit_is_atomic_independently_of_request_count(monkeypatch):
    from waxworks.models import mesh_edge_flip

    m = prism()
    before = m.to_dict()
    # 12 initial singleton ancestors; the first flip needs14 memberships.
    monkeypatch.setattr(mesh_edge_flip, "_MAX_ANCESTOR_MEMBERSHIPS", 13)
    with pytest.raises(ValueError, match="ancestry budget"):
        actions().flip_mesh_edges(m, [(5, 7)], plane=MeshPlane(normal=(0, 0, 1)))
    assert m.to_dict() == before


@pytest.mark.parametrize("limit,requests", [(11, []), (15, [(5, 7)])])
def test_initial_and_step_history_ancestry_share_the_storage_ceiling(
    monkeypatch, limit, requests
):
    from waxworks.models import mesh_edge_flip

    m = prism()
    before = m.to_dict()
    monkeypatch.setattr(mesh_edge_flip, "_MAX_ANCESTOR_MEMBERSHIPS", limit)
    with pytest.raises(ValueError, match="ancestry budget"):
        actions().flip_mesh_edges(m, requests, plane=MeshPlane(normal=(0, 0, 1)))
    assert m.to_dict() == before

