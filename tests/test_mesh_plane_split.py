"""Both-side surface insertion conserves solids without internal interfaces."""

import copy
import json
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_bisect import cube, incidence, volume
from waxworks.actions import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    MeshPlane,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
)


def area(mesh):
    t = np.asarray(mesh.vertices)[np.asarray(mesh.triangulated().triangles)]
    return (
        np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2
    )


@pytest.mark.parametrize("normal", [(1, 0, 0), (1, 0.2, 0.3), (1, 1, 0)])
@pytest.mark.parametrize("triangles", [False, True])
def test_action_split_conserves_surface_and_old_ids_without_cap(normal, triangles):
    source = cube()
    if triangles:
        source = PolygonMesh.from_mesh(source.triangulated())
    source = source.with_vertex_set("old")
    saved = copy.deepcopy(source.to_dict())
    actions = build_injector(WaxworksConfig()).inject(AssetActions)
    result = actions.split_mesh_by_plane(
        source, MeshPlane(normal=normal), vertex_set_name="ring"
    )
    incidence(result)
    assert volume(result) == pytest.approx(volume(source), abs=1e-13)
    assert area(result) == pytest.approx(area(source), abs=1e-13)
    assert result.vertices[:8] == source.vertices
    assert result.vertex_set("old").indices == tuple(range(8))
    assert all(
        abs(np.dot(result.vertices[i], MeshPlane(normal=normal).normal)) < 1e-14
        for i in result.vertex_set("ring").indices
    )
    assert not any(
        all(abs(np.dot(result.vertices[i], normal)) < 1e-14 for i in f)
        for f in result.faces
    )
    assert source.to_dict() == saved
    assert (
        PolygonMesh(**json.loads(json.dumps(result.to_dict()))).to_dict()
        == result.to_dict()
    )


def test_missed_tangent_existing_edges_snap_and_membership_updates():
    source = cube().with_vertex_set("ring")
    for x in (-2, -1):
        result = source.split_by_plane(MeshPlane((x, 0, 0)), vertex_set_name="empty")
        assert result.vertices == source.vertices and result.faces == source.faces
        assert result.vertex_set("empty").indices == ()
    snapped = source.split_by_plane(
        MeshPlane((-1 + 1e-10, 0, 0)), vertex_set_name="snap"
    )
    assert snapped.vertex_set("snap").indices == (0, 3, 4, 7)
    result = source.split_by_plane(
        MeshPlane(normal=(1, 1, 0)), vertex_set_name="ring", membership="remove"
    )
    assert result.vertex_set("ring").indices == (0, 2, 4, 6)
    assert source.split_by_plane(MeshPlane()).vertex_set_names() == ("ring",)
    assert source.vertex_set("ring").indices == tuple(range(8))


def test_piecewise_nonplanar_input_retains_declared_surface():
    source = cube()
    source.vertices[6] = (1, 1, 1.2)
    with pytest.raises(ValueError, match="planar"):
        source.split_by_plane(MeshPlane())
    result = source.split_by_plane(MeshPlane(), quad_mode="piecewise")
    incidence(result)
    assert area(result) == pytest.approx(area(source), abs=1e-13)
    assert volume(result) == pytest.approx(volume(source), abs=1e-13)


def test_atomic_limits_cancellation_invalid_and_open_input():
    source = cube()
    saved = copy.deepcopy(source.to_dict())
    stop = Event()
    stop.set()
    with pytest.raises(MeshTopologyStopped):
        source.split_by_plane(MeshPlane(), budget=MeshTopologyBudget(cancellation=stop))
    for budget in [
        MeshTopologyBudget(max_vertices=8),
        MeshTopologyBudget(max_faces=6),
        MeshTopologyBudget(max_triangles=12),
        MeshTopologyBudget(max_vertex_set_memberships=3),
    ]:
        with pytest.raises(ValueError):
            source.split_by_plane(MeshPlane(), vertex_set_name="ring", budget=budget)
    for kwargs in [
        dict(quad_mode="unknown"),
        dict(tolerance_m=-1),
        dict(vertex_set_name=" "),
    ]:
        with pytest.raises(ValueError):
            source.split_by_plane(MeshPlane(), **kwargs)
    opened = copy.deepcopy(source)
    opened.faces.pop()
    with pytest.raises(ValueError, match="Closed"):
        opened.split_by_plane(MeshPlane())
    assert source.to_dict() == saved


def test_cli_matches_action(tmp_path, capsys):
    from waxworks.cli import main

    request = dict(
        source=cube().to_dict(), plane=dict(normal=[0, 0, 1]), vertex_set_name="support"
    )
    path = tmp_path / "split.json"
    path.write_text(json.dumps(request))
    assert main(["assets", "split-mesh-by-plane", "--input", str(path)]) == 0
    actual = json.loads(capsys.readouterr().out)
    expected = (
        build_injector(WaxworksConfig())
        .inject(AssetActions)
        .split_mesh_by_plane(
            cube(), MeshPlane(normal=(0, 0, 1)), vertex_set_name="support"
        )
    )
    assert actual == json.loads(json.dumps(expected.to_dict()))
