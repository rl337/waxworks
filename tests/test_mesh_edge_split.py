"""MESH-31/criterion54: exact one-pass explicit shared-edge subdivision."""

import json
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_local_refinement import assert_closed
from tests.test_mesh_surface import actions, triangles, volume
from waxworks.cli import main
from waxworks.di import WaxworksConfig
from waxworks.mesh import (
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    PythonSurfaceKernel,
    VertexIndices,
)


def tetra():
    return PolygonMesh(
        "tetra",
        "primitive",
        [(0, 0, 0), (2, 0, 0), (0, 2, 0), (0, 0, 2)],
        [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)],
    ).with_vertex_set("old", VertexIndices([0, 2]))


@pytest.mark.parametrize(
    "edges,expected",
    [
        ([(0, 1)], [(1, 4, 2), (4, 0, 2)]),
        ([(0, 1), (0, 2)], [(0, 5, 4), (1, 4, 2), (4, 5, 2)]),
        ([(0, 1), (0, 2), (1, 2)], [(0, 5, 4), (5, 2, 6), (4, 6, 1), (5, 6, 4)]),
    ],
)
def test_closed_multi_edge_patterns_preserve_surface_and_lineage(edges, expected):
    source = tetra()
    saved = source.to_dict()
    result = actions().split_mesh_edges(source, edges, vertex_set_name="new")
    out = result.materialize()
    assert source.to_dict() == saved and out.vertices[:4] == source.vertices
    assert out.vertex_set("old").indices == (0, 2)
    assert out.vertex_set("new").indices == tuple(range(4, 4 + len(edges)))
    assert [
        f for f, owner in zip(out.faces, result.face_sources) if owner == 0
    ] == expected
    for i, a, b in result.edge_parents:
        np.testing.assert_array_equal(
            out.vertices[i], (np.array(source.vertices[a]) + source.vertices[b]) / 2
        )
    assert_closed(out)
    assert volume(out) == pytest.approx(volume(source))
    again = actions().split_mesh_edges(source, edges, vertex_set_name="new")
    assert result.to_dict() == again.to_dict()


def test_reversed_duplicate_empty_and_unnamed_requests():
    source = tetra()
    one = actions().split_mesh_edges(source, [(0, 1)])
    assert (
        one.to_dict()
        == actions().split_mesh_edges(source, [(1, 0), (0, 1), (1, 0)]).to_dict()
    )
    assert one.materialize().vertex_set_names() == source.vertex_set_names()
    empty = actions().split_mesh_edges(source, []).materialize()
    assert empty.to_dict() == source.to_dict()
    empty.vertices[0] = (8, 8, 8)
    assert source.vertices[0] == (0, 0, 0)


@pytest.mark.parametrize(
    "edges", [None, {}, [(0,)], [(True, 1)], [(0, 0)], [(0, 999)], [(0, 1.0)]]
)
def test_invalid_requests_are_atomic(edges):
    source = tetra()
    saved = source.to_dict()
    with pytest.raises(ValueError):
        actions().split_mesh_edges(source, edges, vertex_set_name="bad")
    assert source.to_dict() == saved


def test_nonedge_raw_count_budget_output_and_cancellation():
    source = triangles()
    saved = source.to_dict()
    existing = {
        tuple(sorted((a, b))) for f in source.faces for a, b in zip(f, f[1:] + f[:1])
    }
    nonedge = next(
        (a, b)
        for a in range(len(source.vertices))
        for b in range(a + 1, len(source.vertices))
        if (a, b) not in existing
    )
    with pytest.raises(ValueError, match="not in source"):
        actions().split_mesh_edges(source, [nonedge])
    with pytest.raises(ValueError, match="request budget"):
        actions().split_mesh_edges(
            source, [(0, 1)] * 37, budget=MeshTopologyBudget(max_triangles=12)
        )
    with pytest.raises(ValueError, match="budget"):
        actions().split_mesh_edges(
            source,
            [(0, 1)],
            budget=MeshTopologyBudget(max_vertices=len(source.vertices)),
        )
    stop = Event()
    stop.set()
    with pytest.raises(MeshTopologyStopped):
        actions().split_mesh_edges(
            source, [(0, 1)], budget=MeshTopologyBudget(cancellation=stop)
        )
    assert source.to_dict() == saved


def test_cli_uses_checked_injected_action(tmp_path, capsys):
    source = tetra()
    path = tmp_path / "source.json"
    path.write_text(json.dumps(source.to_dict()))
    edges = tmp_path / "edges.json"
    edges.write_text("[[0,1],[0,2]]")
    assert (
        main(
            [
                "assets",
                "split-mesh-edges",
                "--input",
                str(path),
                "--edges",
                str(edges),
                "--vertex-set-name",
                "new",
            ]
        )
        == 0
    )
    assert (
        json.loads(capsys.readouterr().out)
        == actions()
        .split_mesh_edges(source, [(0, 1), (0, 2)], vertex_set_name="new")
        .to_dict()
    )


def test_action_rejects_unrequested_kernel_result():
    class Wrong(PythonSurfaceKernel):
        def split_edges(self, source, edges, **kwargs):
            return super().split_edges(source, [], **kwargs)

    class Config(WaxworksConfig):
        def get_surface_kernel_class(self):
            return Wrong

    with pytest.raises(ValueError, match="lineage"):
        actions(Config()).split_mesh_edges(tetra(), [(0, 1)])


def test_existing_global_refinement_keeps_fixed_tetra_pattern():
    source = tetra()
    refined = actions().refine_mesh(source, target_edge_m=2)
    # First pass selects only the three sqrt(8) edges, with unchanged templates.
    split = actions().split_mesh_edges(source, [(1, 2), (1, 3), (2, 3)])
    assert refined.materialize().to_dict() == split.materialize().to_dict()
    assert (
        refined.edge_parents == split.edge_parents
        and refined.face_sources == split.face_sources
    )
