"""Indexed deformation captures source/selection and rejects partial or bad edits."""

import copy
import json
from threading import Event

import pytest

from tests.test_mesh_bisect import cube
from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    MeshTopologyBudget,
    MeshTopologyStopped,
    VertexIndices,
    VertexSet,
)


def test_action_displacement_preserves_indices_and_explicit_zero_participation():
    source = cube().with_vertex_set("selected", VertexIndices((1, 2)))
    saved = copy.deepcopy(source.to_dict())
    vectors = [(0, 0, 0)] * 8
    vectors[1] = (0.1, 0.2, 0.3)
    result = (
        build_injector(WaxworksConfig())
        .inject(AssetActions)
        .displace_mesh(
            source, vectors, vertices=VertexSet("selected"), vertex_set_name="edited"
        )
    )
    assert result.faces == list(map(tuple, source.faces))
    assert result.vertices[1] == (1.1, -0.8, -0.7)
    assert result.vertex_set("edited").indices == (1, 2)
    assert result.vertex_set("selected").indices == (1, 2)
    assert all(result.vertices[i] == source.vertices[i] for i in range(8) if i != 1)
    vectors[1] = (99, 99, 99)
    result.vertices[0] = (99, 99, 99)
    assert source.to_dict() == saved
    removed = source.displaced(
        [(0, 0, 0)] * 8,
        vertices=VertexIndices((1,)),
        vertex_set_name="selected",
        membership="remove",
    )
    assert removed.vertex_set("selected").indices == (2,)


@pytest.mark.parametrize(
    "kind", ["length", "nan", "shape", "outside", "collapse", "overflow"]
)
def test_invalid_displacements_are_atomic(kind):
    source = cube()
    saved = copy.deepcopy(source.to_dict())
    vectors = [(0, 0, 0)] * 8
    if kind == "length":
        vectors.pop()
    if kind == "nan":
        vectors[0] = (float("nan"), 0, 0)
    if kind == "shape":
        vectors[0] = (0, 0)
    if kind == "outside":
        vectors[0] = (0.1, 0, 0)
    if kind == "collapse":
        vectors[1] = (-2, 0, 0)
    if kind == "overflow":
        vectors = [(1e308, 1e308, 1e308)] * 8
    with pytest.raises(ValueError):
        source.displaced(
            vectors, vertices=VertexIndices((1,)) if kind == "outside" else None
        )
    assert source.to_dict() == saved


def test_bounds_and_cancel():
    source = cube()
    vectors = [(0, 0, 0)] * 8
    stop = Event()
    stop.set()
    with pytest.raises(MeshTopologyStopped):
        source.displaced(vectors, budget=MeshTopologyBudget(cancellation=stop))
    with pytest.raises(ValueError):
        source.displaced(
            vectors,
            vertex_set_name="all",
            budget=MeshTopologyBudget(max_vertex_set_memberships=7),
        )
    empty = source.displaced(
        vectors, vertices=VertexIndices(()), vertex_set_name="none"
    )
    assert empty.vertex_set("none").indices == ()


def test_cli_calls_shared_displacement_action(tmp_path, capsys):
    source = cube()
    vectors = [[0, 0, 0.1]] * 8
    request = dict(
        source=source.to_dict(), displacements_m=vectors, vertex_set_name="moved"
    )
    path = tmp_path / "displacement.json"
    path.write_text(json.dumps(request))
    assert main(["assets", "displace-mesh", "--input", str(path)]) == 0
    assert (
        json.loads(capsys.readouterr().out)
        == source.displaced(vectors, vertex_set_name="moved").to_dict()
    )
