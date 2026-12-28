"""MESH-30: polygon caps and real action/CLI boundary-only delivery evidence."""

import json
import math
from threading import Event

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    BoundaryOnlyTessellation,
    CenterFanCaps,
    MeshPlane,
    MeshTopologyBudget,
    MeshTopologyStopped,
    MeshTransform,
    PolygonCaps,
    PolygonMesh,
    VertexIndices,
)
from waxworks.models import Cylinder


def actions():
    return build_injector(WaxworksConfig()).inject(AssetActions)


def polygon(n=8):
    return PolygonMesh(
        "cap",
        "primitive",
        [(math.cos(i * math.tau / n), math.sin(i * math.tau / n), 0) for i in range(n)],
        [tuple(range(n))],
    )


def test_caps_counts_surface_coverage_lineage_and_default_compatibility():
    old = Cylinder(1, 2).control_mesh(32)
    assert (
        old.to_dict()
        == Cylinder(1, 2).control_mesh(32, cap_layout=CenterFanCaps()).to_dict()
    )
    # Historical sampled delivery independently fixes legacy positions and order.
    legacy = Cylinder(1, 2).mesh(32)[0]
    assert old.vertices == legacy.vertices
    assert old.triangulated().triangles == legacy.triangles
    m = (
        Cylinder(1, 2)
        .control_mesh(32, cap_layout=PolygonCaps())
        .with_vertex_set("neck")
    )
    m = m.with_vertex_set("empty", VertexIndices(()))
    recipe = m.tessellation_modifier()
    assert (
        recipe.logical_vertex_count,
        recipe.logical_face_count,
        recipe.logical_triangle_count,
    ) == (64, 34, 124)
    assert recipe.stored_vertex_count == 64
    result = actions().tessellate_mesh(recipe)
    delivered = result.materialize()
    assert delivered.vertex_set("neck").indices == tuple(range(64))
    assert delivered.vertex_set("empty").indices == ()
    np.testing.assert_array_equal(delivered.vertices, old.vertices[1:65])
    xyz = np.asarray(delivered.vertices)
    tris = xyz[np.asarray(delivered.triangles)]
    crosses = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    expected_cap = 32 * math.sin(math.tau / 32) / 2
    for face_id, sign in [(0, -1), (33, 1)]:
        selected = np.array(result.face_sources) == face_id
        assert selected.sum() == 30
        normals = crosses[selected]
        assert np.all(sign * normals[:, 2] > 0)
        assert np.linalg.norm(normals, axis=1).sum() / 2 == pytest.approx(expected_cap)
        # Triangle interiors lie in the source convex cap; n-2 fans partition it.
        assert np.all(abs(tris[selected, :, 2] - sign) < 1e-14)
    volume = (
        np.einsum("ij,ij->i", tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum() / 6
    )
    assert volume == pytest.approx(2 * expected_cap)
    assert len(result.face_sources) == len(delivered.triangles) == 124
    assert all(
        set(t) <= set(m.faces[owner])
        for t, owner in zip(delivered.triangles, result.face_sources)
    )


def test_capture_roundtrip_ownership_affines_and_selected_edits():
    m = polygon().with_vertex_set("rim").with_vertex_set("empty", VertexIndices(()))
    r = m.tessellation_modifier()
    saved = r.to_dict()
    m.vertices[0] = (9, 9, 9)
    assert r.to_dict() == saved
    restored = BoundaryOnlyTessellation.from_dict(json.loads(json.dumps(saved)))
    assert restored.evaluate().to_dict() == r.evaluate().to_dict()
    a = r.evaluate().materialize()
    b = r.evaluate().materialize()
    a.vertices[0] = (4, 4, 4)
    assert b.vertices[0] != a.vertices[0]
    source = PolygonMesh(**saved["source"])
    mirrored = source.scaled((-1, 1, 1))
    assert mirrored.faces[0] == (0, 7, 6, 5, 4, 3, 2, 1)
    assert mirrored.vertex_set("rim").indices == source.vertex_set("rim").indices
    translated = source.transform_modifier(
        MeshTransform(translation_m=(1, 2, 3))
    ).materialize()
    assert translated.to_dict()["faces"] == source.to_dict()["faces"]
    # One planar inward move remains convex; an out-of-plane edit must reject.
    valid = source.translated((-0.05, 0, 0), vertices=VertexIndices((0,)))
    assert valid.vertex_set("rim").indices == tuple(range(8))
    before = source.to_dict()
    with pytest.raises(ValueError, match="planar"):
        source.translated(
            (0, 0, 0.1), vertices=VertexIndices((0,)), vertex_set_name="edited"
        )
    assert source.to_dict() == before and "edited" not in source.vertex_set_names()
    with pytest.raises(ValueError, match="convex"):
        source.translated((-2, 0, 0), vertices=VertexIndices((0,)))


@pytest.mark.parametrize(
    "kind", ["concave", "crossed", "collinear", "nonplanar", "repeated", "too-many"]
)
def test_reject_unqualified_ngons_atomically(kind):
    m = polygon()
    if kind == "concave":
        m.vertices[0] = (0.1, 0, 0)
    if kind == "crossed":
        m.faces = [(0, 2, 4, 6, 1, 3, 5, 7)]
    if kind == "collinear":
        m.vertices[1] = tuple((a + b) / 2 for a, b in zip(m.vertices[0], m.vertices[2]))
    if kind == "nonplanar":
        m.vertices[0] = (1, 0, 0.01)
    if kind == "repeated":
        m.faces = [(0, 1, 2, 3, 4, 5, 6, 0)]
    if kind == "too-many":
        m = polygon(257)
    before = list(m.vertices), list(m.faces)
    with pytest.raises(ValueError):
        m.tessellation_modifier()
    assert (m.vertices, m.faces) == before


@pytest.mark.parametrize(
    "operation", ["bisect", "split", "symmetry", "mirror", "loop", "subdivision"]
)
def test_unsupported_operators_require_explicit_tessellation(operation):
    m = Cylinder(1, 2).control_mesh(12, cap_layout=PolygonCaps())
    calls = dict(
        bisect=lambda: m.bisected(MeshPlane()),
        split=lambda: m.split_by_plane(MeshPlane()),
        symmetry=lambda: actions().symmetry_modifier(m),
        mirror=lambda: m.symmetry_modifier(),
        loop=lambda: m.loop_cut((0, 1)),
        subdivision=lambda: m.subdivision_modifier(),
    )
    with pytest.raises(ValueError, match="n-gon"):
        calls[operation]()


def test_budgets_cancel_versions_and_cli(tmp_path, capsys):
    r = polygon(32).with_vertex_set("all").tessellation_modifier()
    e = Event()
    e.set()
    with pytest.raises(MeshTopologyStopped):
        actions().tessellate_mesh(r, budget=MeshTopologyBudget(cancellation=e))
    with pytest.raises(ValueError, match="budget"):
        actions().tessellate_mesh(r, budget=MeshTopologyBudget(max_triangles=29))
    with pytest.raises(ValueError, match="budget"):
        polygon(32).tessellation_modifier(budget=MeshTopologyBudget(max_vertices=31))
    bad = r.to_dict()
    bad["policy"] = "unknown"
    with pytest.raises(ValueError, match="policy"):
        BoundaryOnlyTessellation.from_dict(bad)
    path = tmp_path / "cap.json"
    path.write_text(json.dumps(r.to_dict()))
    assert main(["assets", "tessellate-mesh", "--input", str(path)]) == 0
    data = json.loads(capsys.readouterr().out)
    assert len(data["mesh"]["vertices"]) == 32 and len(data["face_sources"]) == 30
    assert data["mesh"]["vertex_sets"]["all"] == list(range(32))
