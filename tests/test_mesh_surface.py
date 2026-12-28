"""MESH-31/32 native refinement and strokes through real injected actions/CLI."""

import json
import math
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_bisect import cube
from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    CreaseStroke,
    DrawStroke,
    GrabStroke,
    MeshPlane,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    PythonSurfaceKernel,
    ScrapeStroke,
    SmoothStroke,
    SurfaceStroke,
    VertexIndices,
)


def actions(config=None):
    return build_injector(config or WaxworksConfig()).inject(AssetActions)


def triangles():
    return PolygonMesh.from_mesh(cube().triangulated()).with_vertex_set("original")


def volume(mesh):
    v = np.asarray(mesh.vertices)
    t = v[np.asarray(mesh.triangulated().triangles)]
    return np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6


def test_refinement_surface_conformity_volume_lineage_and_membership():
    source = triangles().with_vertex_set("empty", VertexIndices(()))
    before = source.to_dict()
    result = actions().refine_mesh(source, target_edge_m=0.8, vertex_set_name="new")
    mesh = result.materialize()
    record = result.to_dict()
    assert source.to_dict() == before and volume(mesh) == pytest.approx(8)
    assert mesh.vertices[:8] == source.vertices
    assert mesh.vertex_set("original").indices == tuple(range(8))
    assert mesh.vertex_set("empty").indices == ()
    assert mesh.vertex_set("new").indices == tuple(range(8, len(mesh.vertices)))
    for i, a, b in result.edge_parents:
        assert a < i and b < i
        np.testing.assert_array_equal(
            mesh.vertices[i], (np.asarray(mesh.vertices[a]) + mesh.vertices[b]) / 2
        )
    assert record["diagnostics"]["after"]["max_edge_m"] <= 0.8 * (1 + 1e-12)
    # Every child is coplanar/in the corresponding original triangle and areas sum.
    points = np.asarray(mesh.vertices)
    original = np.asarray(source.vertices)
    totals = np.zeros(len(source.faces))
    for f, owner in zip(mesh.faces, result.face_sources):
        t = points[list(f)]
        parent = original[list(source.faces[owner])]
        normal = np.cross(parent[1] - parent[0], parent[2] - parent[0])
        assert np.max(abs((t - parent[0]) @ normal)) < 1e-12
        for a, b in zip(parent, np.roll(parent, -1, axis=0)):
            assert np.min(np.cross(b - a, t - a) @ normal) >= -1e-12
        totals[owner] += np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) / 2
    np.testing.assert_allclose(totals, 2, atol=1e-12, rtol=0)
    edges = {}
    for f in mesh.faces:
        for a, b in zip(f, f[1:] + f[:1]):
            edges[a, b] = edges.get((a, b), 0) + 1
    assert all(n == 1 and edges.get((b, a)) == 1 for (a, b), n in edges.items())
    assert len(mesh.vertices) - len(edges) // 2 + len(mesh.faces) == 2
    result.materialize().vertices[0] = (99, 99, 99)
    assert result.materialize().vertices[0] == source.vertices[0]
    unnamed = actions().refine_mesh(source, target_edge_m=0.8).materialize()
    assert unnamed.vertex_set_names() == source.vertex_set_names()


def test_refinement_limits_cancellation_depth_and_source_atomicity():
    m = triangles()
    saved = m.to_dict()
    e = Event()
    e.set()
    with pytest.raises(MeshTopologyStopped):
        actions().refine_mesh(
            m, target_edge_m=0.5, budget=MeshTopologyBudget(cancellation=e)
        )
    with pytest.raises(ValueError, match="budget"):
        actions().refine_mesh(
            m, target_edge_m=0.5, budget=MeshTopologyBudget(max_vertices=9)
        )
    with pytest.raises(ValueError, match="depth"):
        actions().refine_mesh(m, target_edge_m=0.1, max_passes=0)
    assert m.to_dict() == saved


@pytest.mark.parametrize(
    "stroke",
    [
        DrawStroke(
            seed_vertex=0,
            radius_m=10,
            normal_m=(1, 0, 0),
            height_m=0.05,
            max_displacement_m=0.1,
        ),
        SmoothStroke(
            seed_vertex=0,
            radius_m=10,
            strength=0.2,
            iterations=2,
            max_displacement_m=0.1,
        ),
        ScrapeStroke(
            seed_vertex=0,
            radius_m=10,
            plane=MeshPlane((0.5, 0, 0), (1, 0, 0)),
            max_displacement_m=0.1,
        ),
        GrabStroke(
            seed_vertex=0,
            radius_m=10,
            translation_m=(0, 0, 0.2),
            max_displacement_m=0.1,
        ),
        CreaseStroke(
            seed_vertex=0,
            radius_m=10,
            plane=MeshPlane(normal=(0, 0, 1)),
            inset_m=0.05,
            pinch=0.03,
            max_displacement_m=0.1,
        ),
    ],
)
def test_native_strokes_replay_sets_protection_bounds_and_orientation(stroke):
    m = triangles()
    saved = m.to_dict()
    record = stroke.to_dict()
    record["parameters"]["protected_vertices"] = [0]
    stroke = SurfaceStroke.from_dict(json.loads(json.dumps(record)))
    result = actions().sculpt_mesh(m, stroke, vertex_set_name="stroke")
    assert (
        result.to_dict()
        == actions().sculpt_mesh(m, stroke, vertex_set_name="stroke").to_dict()
    )
    after = result.materialize()
    assert after.vertices[0] == m.vertices[0]
    assert after.vertex_set("original").indices == tuple(range(8))
    assert 0 not in after.vertex_set("stroke").indices
    assert after.faces == m.faces and m.to_dict() == saved
    assert (
        0 < result.to_dict()["diagnostics"]["max_displacement_m"] <= 0.1 * (1 + 1e-12)
    )
    old = np.asarray(m.vertices)[np.asarray(m.faces)]
    new = np.asarray(after.vertices)[np.asarray(after.faces)]
    a = np.cross(old[:, 1] - old[:, 0], old[:, 2] - old[:, 0])
    b = np.cross(new[:, 1] - new[:, 0], new[:, 2] - new[:, 0])
    assert np.all(np.einsum("ij,ij->i", a, b) > 0)
    assert not result.to_dict()["diagnostics"]["global_self_intersection_certified"]


def test_support_cannot_jump_nearby_disconnected_shell_and_zero_strength_capture():
    a = triangles()
    b = a.translated((2.05, 0, 0))
    m = PolygonMesh(
        "two",
        "primitive",
        a.vertices + b.vertices,
        list(a.faces) + [tuple(i + 8 for i in f) for f in b.faces],
    )
    seed = next(i for i, p in enumerate(a.vertices) if p[0] == 1)
    result = actions().sculpt_mesh(
        m,
        GrabStroke(seed_vertex=seed, radius_m=10, translation_m=(0.1, 0, 0)),
        vertex_set_name="affected",
    )
    after = result.materialize()
    assert after.vertices[8:] == m.vertices[8:]
    assert max(after.vertex_set("affected").indices) < 8
    zero = (
        actions()
        .sculpt_mesh(
            a,
            GrabStroke(
                seed_vertex=seed, radius_m=1, strength=0, translation_m=(1, 0, 0)
            ),
            vertex_set_name="zero",
        )
        .materialize()
    )
    assert zero.vertices == a.vertices and zero.vertex_set("zero").indices == (seed,)


def test_scrape_positive_side_and_smoothing_density_shrinkage():
    m = triangles()
    scrape = (
        actions()
        .sculpt_mesh(
            m,
            ScrapeStroke(
                seed_vertex=0,
                radius_m=10,
                plane=MeshPlane((0.5, 0, 0), (1, 0, 0)),
                strength=1,
                max_displacement_m=0.2,
            ),
        )
        .materialize()
    )
    for old, new in zip(m.vertices, scrape.vertices):
        if old[0] <= 0.5:
            assert old == new
        else:
            assert 0.5 <= new[0] < old[0]
    volumes = []
    for source in (m, actions().refine_mesh(m, target_edge_m=1).materialize()):
        result = actions().sculpt_mesh(
            source,
            SmoothStroke(
                seed_vertex=0,
                radius_m=20,
                strength=0.1,
                iterations=2,
                max_displacement_m=0.1,
            ),
        )
        report = result.to_dict()["diagnostics"]
        volumes.append(report["after"]["volume_m3"])
        assert 0 < report["after"]["volume_m3"] < report["before"]["volume_m3"]
    # Equal iteration counts are explicitly not density-independent smoothing.
    assert abs(volumes[0] - volumes[1]) > 0.001


def test_normal_restriction_invalid_parameters_and_cli(tmp_path, capsys):
    m = triangles()
    seed = 0
    result = (
        actions()
        .sculpt_mesh(
            m,
            GrabStroke(
                seed_vertex=seed,
                radius_m=10,
                translation_m=(0, 0, 0.1),
                normal_m=(1, 0, 0),
                normal_min_dot=0.1,
            ),
            vertex_set_name="front",
        )
        .materialize()
    )
    assert all(m.vertices[i][0] > 0 for i in result.vertex_set("front").indices)
    with pytest.raises(ValueError):
        SmoothStroke(seed_vertex=0, radius_m=math.inf)
    with pytest.raises(ValueError):
        actions().sculpt_mesh(
            m, GrabStroke(seed_vertex=999, radius_m=1, translation_m=(1, 0, 0))
        )
    src = tmp_path / "mesh.json"
    src.write_text(json.dumps(m.to_dict()))
    assert (
        main(["assets", "refine-mesh", "--input", str(src), "--target-edge-m", "1"])
        == 0
    )
    assert json.loads(capsys.readouterr().out)["diagnostics"]["no_collapse"]
    stroke = tmp_path / "stroke.json"
    stroke.write_text(
        json.dumps(SmoothStroke(seed_vertex=0, radius_m=10, strength=0.1).to_dict())
    )
    assert (
        main(["assets", "sculpt-mesh", "--input", str(src), "--stroke", str(stroke)])
        == 0
    )
    assert (
        json.loads(capsys.readouterr().out)["diagnostics"]["operation"]
        == "SmoothStroke"
    )


def test_surface_execution_uses_constructor_injected_kernel():
    class Marked(PythonSurfaceKernel):
        def refine(self, source, **kwargs):
            return super().refine(source, target_edge_m=4, max_passes=0)

    class Config(WaxworksConfig):
        def get_surface_kernel_class(self):
            return Marked

    result = actions(Config()).refine_mesh(triangles(), target_edge_m=0.1)
    assert result.to_dict()["diagnostics"]["generated_vertices"] == 0
