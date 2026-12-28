"""Known-outcome solid unions through the real injected action and local worker."""

import json
import os
import sys
from threading import Event, Timer

import numpy as np
import pytest

from tests.test_mesh_bisect import cube
from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    ManifoldUnionKernel,
    MeshUnion,
    MeshUnionBudget,
    MeshUnionError,
    MeshUnionStopped,
    UnionOperand,
    VertexIndices,
)


def actions(config=None):
    return build_injector(config or WaxworksConfig()).inject(AssetActions)


@pytest.mark.parametrize(
    "offset,volume,shells",
    [((1, 1, 1), 15, 1), ((3, 0, 0), 16, 2), ((0, 0, 0), 8, 1), ((2, 0, 0), 16, 1)],
)
def test_union_known_volumes_shells_and_fidelity(offset, volume, shells):
    a = cube()
    b = a.translated(offset)
    result = actions().union_meshes(a.union_modifier(b))
    r = result.to_dict()
    d = r["diagnostics"]
    report = d["output_qualification"]
    assert report["net_volume_m3"] == pytest.approx(volume)
    assert len(report["shells"]) == shells
    assert report["embedded_intersections"] == 0
    assert d["version"] == "4.0.0" and d["boundary_side_samples"] == 2 * len(
        r["mesh"]["faces"]
    )
    assert not d["gpu"]
    assert a.to_dict() == cube().to_dict()
    assert (
        MeshUnion.from_dict(a.union_modifier(b).to_dict()).to_dict()
        == a.union_modifier(b).to_dict()
    )


def test_names_lineage_generated_capture_protection_and_source_independence():
    a = cube().with_vertex_set("head").with_vertex_set("empty", VertexIndices(()))
    b = cube().translated((1, 1, 1)).with_vertex_set("jaw")
    recipe = a.union_modifier(b, vertex_set_name="seam")
    saved = recipe.to_dict()
    a.vertices[0] = (99, 99, 99)
    result = actions().union_meshes(recipe)
    r = result.to_dict()
    m = result.materialize()
    assert recipe.to_dict() == saved
    assert m.vertex_set("empty").indices == ()
    assert set(m.vertex_set("seam").indices) == set(r["generated_vertices"])
    assert not set(r["generated_vertices"]) & set(m.vertex_set("head").indices)
    assert not set(r["generated_vertices"]) & set(m.vertex_set("jaw").indices)
    assert r["name_map"] == {
        "left": {"empty": "empty", "head": "head"},
        "right": {"jaw": "jaw"},
    }
    for label, operand in [("left", saved["left"]), ("right", saved["right"])]:
        for old, new in r["source_vertex_correspondence"][label].items():
            assert all(
                r["mesh"]["vertices"][i] == operand["source"]["vertices"][int(old)]
                for i in new
            )
    m.vertices[0] = (88, 88, 88)
    assert result.materialize().vertices[0] != (88, 88, 88)
    outer = cube()
    inner = cube().scaled((0.5, 0.5, 0.5))
    with pytest.raises(MeshUnionError, match="Protected"):
        actions().union_meshes(
            MeshUnion(
                UnionOperand("a", outer),
                UnionOperand("b", inner, protected_vertices=VertexIndices((0,))),
            )
        )
    retained = MeshUnion(
        UnionOperand("a", outer, protected_vertices=VertexIndices((0,))),
        UnionOperand("b", inner),
    )
    assert actions().union_meshes(retained).materialize().vertices


def test_collision_policy_and_explicit_remapping():
    a = cube().with_vertex_set("same")
    b = cube().translated((3, 0, 0)).with_vertex_set("same")
    with pytest.raises(ValueError, match="collide"):
        a.union_modifier(b)
    r = (
        actions()
        .union_meshes(a.union_modifier(b, collision_policy="namespace"))
        .to_dict()
    )
    assert set(r["mesh"]["vertex_sets"]) == {"left:same", "right:same"}
    assert r["name_map"]["left"]["same"] == "left:same"


def test_containment_removes_hidden_members_and_rejects_ambiguous_contact():
    a = cube().with_vertex_set("outside")
    b = cube().scaled((0.5, 0.5, 0.5)).with_vertex_set("hidden")
    result = actions().union_meshes(a.union_modifier(b))
    assert result.materialize().vertex_set("hidden").indices == ()
    for offset in [(2, 2, 0), (2, 2, 2)]:
        with pytest.raises(MeshUnionError, match="contact|Coincident"):
            actions().union_meshes(cube().union_modifier(cube().translated(offset)))
    invalid = cube()
    invalid.vertices[6] = (-2, -2, 0)
    with pytest.raises(MeshUnionError):
        actions().union_meshes(cube().union_modifier(invalid))


def test_counts_cancel_and_worker_deadline_are_atomic(tmp_path):
    recipe = cube().union_modifier(cube().translated((1, 0, 0)))
    stop = Event()
    stop.set()
    with pytest.raises(MeshUnionStopped):
        actions().union_meshes(recipe, budget=MeshUnionBudget(cancellation=stop))
    for budget in [MeshUnionBudget(max_vertices=8), MeshUnionBudget(max_triangles=12)]:
        with pytest.raises(MeshUnionError):
            actions().union_meshes(recipe, budget=budget)
    pid_file = tmp_path / "child.pid"

    class SlowKernel(ManifoldUnionKernel):
        def _worker_command(self, source, dest):
            return [
                sys.executable,
                "-c",
                f'import os,time;open({str(pid_file)!r},"w").write(str(os.getpid()));time.sleep(30)',
            ]

    class SlowConfig(WaxworksConfig):
        def get_mesh_union_kernel_class(self):
            return SlowKernel

    with pytest.raises(MeshUnionStopped):
        actions(SlowConfig()).union_meshes(
            recipe, budget=MeshUnionBudget(max_seconds=0.5)
        )
    assert pid_file.exists()
    with pytest.raises(ProcessLookupError):
        os.kill(int(pid_file.read_text()), 0)
    pid_file.unlink()
    event = Event()
    timer = Timer(0.2, event.set)
    timer.start()
    try:
        with pytest.raises(MeshUnionStopped):
            actions(SlowConfig()).union_meshes(
                recipe, budget=MeshUnionBudget(cancellation=event)
            )
    finally:
        timer.cancel()
    assert pid_file.exists()
    with pytest.raises(ProcessLookupError):
        os.kill(int(pid_file.read_text()), 0)


def test_cli_shared_action(tmp_path, capsys):
    recipe = cube().union_modifier(cube().translated((1, 0, 0)))
    p = tmp_path / "union.json"
    p.write_text(json.dumps(recipe.to_dict()))
    assert main(["assets", "union-meshes", "--input", str(p)]) == 0
    r = json.loads(capsys.readouterr().out)
    assert r["diagnostics"]["output_qualification"]["net_volume_m3"] == 12
    assert (
        main(["assets", "union-meshes", "--input", str(p), "--max-seconds", ".000001"])
        == 1
    )
    assert capsys.readouterr().out == ""


def test_smooth_radial_normals_are_not_flattened_at_the_union():
    from waxworks.models import UVSphere

    sphere = UVSphere(1).control_mesh(12)
    m = sphere.triangulated()
    v = np.asarray(m.vertices)
    normals = v / np.linalg.norm(v, axis=1)[:, None]
    box = cube().scaled((0.5, 0.5, 0.5)).translated((0.8, 0, 0))
    box.role = "primitive"
    recipe = sphere.union_modifier(
        box,
        left_corner_normals=normals[np.asarray(m.triangles)].reshape(-1, 3).tolist(),
    )
    r = actions().union_meshes(recipe).to_dict()
    p = np.asarray(r["mesh"]["vertices"])
    n = np.asarray(r["corner_normals"]).reshape(-1, 3, 3)
    faces = np.asarray(r["mesh"]["faces"])
    smooth = [i for i, (owner, _) in enumerate(r["face_sources"]) if owner == 0]
    expected = p[faces[smooth]]
    expected /= np.linalg.norm(expected, axis=2)[:, :, None]
    np.testing.assert_allclose(n[smooth], expected, atol=1e-9, rtol=0)


def test_boundary_validator_catches_omitted_small_disjoint_operand():
    from waxworks.models.mesh_union_validation import boundary_coverage, validate_solid

    sources = []
    for label, mesh in [
        ("a", cube()),
        ("b", cube().scaled((0.0001, 0.0001, 0.0001)).translated((5, 0, 0))),
    ]:
        operand = UnionOperand(label, mesh)
        plain = mesh.triangulated()
        sources.append(
            (
                np.asarray(plain.vertices),
                np.asarray(plain.triangles),
                np.asarray(operand.corner_normals).reshape(-1, 3, 3),
            )
        )
    v, faces, _ = sources[0]
    # This is independently a valid positive solid, but is not the requested union.
    assert validate_solid(cube())[0]["net_volume_m3"] == 8
    with pytest.raises(ValueError, match="omitted"):
        boundary_coverage(
            sources,
            v,
            faces,
            sources[0][2].reshape(-1, 3),
            np.zeros(len(faces), dtype=int),
            np.arange(len(faces)),
        )


def test_conflicting_coincident_shading_and_mixed_roles_reject():
    from waxworks.mesh import CornerNormalMesh

    a = cube()
    normals = CornerNormalMesh.from_smooth_mesh(a.triangulated()).corner_normals
    with pytest.raises(MeshUnionError, match="shading|boundary"):
        actions().union_meshes(a.union_modifier(cube(), left_corner_normals=normals))
    b = cube()
    b.role = "other"
    with pytest.raises(ValueError, match="roles"):
        a.union_modifier(b)


def test_disjoint_small_solid_uses_its_own_quality_scale():
    large = cube().with_vertex_set("large")
    small = (
        cube()
        .scaled((0.0001, 0.0001, 0.0001))
        .translated((5, 0, 0))
        .with_vertex_set("small")
    )
    result = actions().union_meshes(large.union_modifier(small))
    r = result.to_dict()
    shells = r["diagnostics"]["output_qualification"]["shells"]
    assert len(shells) == 2
    assert min(s["signed_volume_m3"] for s in shells) == pytest.approx(8e-12, rel=1e-9)
    assert len(result.materialize().vertex_set("small").indices) == 8
    assert r["diagnostics"]["boundary_coverage"][
        "disjoint_complete_per_source_triangle_area_check"
    ]
