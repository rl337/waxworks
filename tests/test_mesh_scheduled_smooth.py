"""MESH38/criterion63: measured scheduled sculpt response, not general parity."""

import json
from pathlib import Path

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    BrushDab,
    BrushStrokePath,
    PolygonMesh,
    SmoothBrush,
    SmoothResponse,
    SmoothStroke,
    SurfaceDistance,
    SurfaceStroke,
    VertexIndices,
)

REFERENCE = json.loads(
    (
        Path(__file__).parent
        / "fixtures/mesh_smoothing/blender-5.2.2-sculpt-corner.json"
    ).read_text()
)


@pytest.fixture
def actions(tmp_path):
    return build_injector(WaxworksConfig(workspace=tmp_path)).inject(AssetActions)


@pytest.mark.parametrize("case", REFERENCE["cases"], ids=lambda c: c["id"])
def test_scheduled_response_matches_measured_sculpt_and_path(actions, case):
    mesh = PolygonMesh(**REFERENCE["meshes"][case["mesh"]])
    original = mesh.to_dict()
    held = mesh.vertex_set("protected")
    dabs = []
    brush = SmoothBrush(
        response=SmoothResponse.SCHEDULED_LAPLACIAN, max_displacement_m=1
    )
    for step in case["steps"]:
        dabs.append(
            BrushDab(tuple(step["centre_m"]), case["radius_m"], case["strength"])
        )
        result = actions.sculpt_stroke(
            mesh,
            BrushStrokePath(brush, tuple(dabs)),
            protected_vertices=held,
            vertex_set_name="worked",
        )
        np.testing.assert_allclose(
            result.materialize().vertices,
            step["expected_vertices"],
            atol=REFERENCE["tolerance_m"],
            rtol=0,
        )
        for receipt in result.to_dict()["dabs"]:
            assert receipt["diagnostics"]["response"] == "scheduled-laplacian"
            assert not receipt["diagnostics"]["response_modified_by_safeguards"]
        np.testing.assert_array_equal(result.materialize().faces, mesh.faces)
        for name in mesh.vertex_set_names():
            assert result.materialize().vertex_set(name) == mesh.vertex_set(name)
        for i in held.indices:
            assert result.materialize().vertices[i] == tuple(mesh.vertices[i])
    assert mesh.to_dict() == original


def tip_tetrahedron():
    return PolygonMesh(
        "tip",
        "qualification",
        [(0.9, 0, 0), (100, -1, -1), (100, 1, -1), (100, 0, 1)],
        [(0, 2, 1), (0, 1, 3), (0, 3, 2), (1, 2, 3)],
    ).with_vertex_set("held", VertexIndices([1, 2, 3]))


@pytest.mark.parametrize(
    "strength,schedule",
    [(0, [0]), (0.25, [0.25]), (0.5, [1]), (0.6, [1, 0.44]), (1, [1, 1, 1, 1])],
)
def test_fractional_integer_zero_schedules_and_substep_capture(
    actions, strength, schedule
):
    mesh = tip_tetrahedron()
    path = BrushStrokePath(
        SmoothBrush(response=SmoothResponse.SCHEDULED_LAPLACIAN, max_displacement_m=10),
        (BrushDab((0, 0, 0), 1, strength),),
    )
    result = actions.sculpt_stroke(
        mesh, path, protected_vertices=mesh.vertex_set("held"), vertex_set_name="worked"
    )
    d = result.to_dict()["dabs"][0]["diagnostics"]
    np.testing.assert_allclose(d["substep_strengths"], schedule, atol=1e-14, rtol=0)
    assert result.materialize().vertex_set("worked").indices == (0,)
    if strength == 1:
        assert d["substep_participants"] == [1, 0, 0, 0]
        mean = np.asarray(mesh.vertices[1:]).mean(0)
        expected = np.asarray(mesh.vertices[0]) + 0.028 * (mean - mesh.vertices[0])
        np.testing.assert_allclose(
            result.materialize().vertices[0], expected, atol=1e-14, rtol=0
        )
    if strength == 0:
        assert result.materialize().vertices == mesh.vertices


def test_total_dab_cap_and_next_substeps_use_accepted_geometry(actions):
    mesh = tip_tetrahedron()
    result = actions.sculpt_stroke(
        mesh,
        BrushStrokePath(
            SmoothBrush(
                response=SmoothResponse.SCHEDULED_LAPLACIAN, max_displacement_m=0.01
            ),
            (BrushDab((0, 0, 0), 1, 1),),
        ),
        protected_vertices=mesh.vertex_set("held"),
    )
    d = result.to_dict()["dabs"][0]["diagnostics"]
    assert d["response_modified_by_safeguards"]
    assert (
        d["displacement_cap_vertices_per_step"] == [1] * 4
        and d["substep_participants"] == [1] * 4
    )
    assert np.linalg.norm(
        np.array(result.materialize().vertices[0]) - mesh.vertices[0]
    ) == pytest.approx(0.01)


@pytest.mark.parametrize(
    "factory",
    [
        lambda: SmoothBrush(
            response=SmoothResponse.SCHEDULED_LAPLACIAN, front_faces_only=True
        ),
        lambda: SmoothBrush(response=SmoothResponse.SCHEDULED_LAPLACIAN, iterations=2),
        lambda: SmoothStroke(
            seed_vertex=0, radius_m=1, response=SmoothResponse.SCHEDULED_LAPLACIAN
        ),
        lambda: SmoothStroke(
            seed_vertex=0,
            radius_m=1,
            response=SmoothResponse.SCHEDULED_LAPLACIAN,
            distance_mode=SurfaceDistance.EUCLIDEAN,
            normal_m=(0, 0, 1),
        ),
    ],
)
def test_unqualified_options_reject(factory):
    with pytest.raises(ValueError, match="Scheduled Smooth"):
        factory()


def test_legacy_identity_new_roundtrip_and_cli(actions, tmp_path, capsys):
    legacy = BrushStrokePath(SmoothBrush(), (BrushDab((0, 0, 0), 1),)).to_dict()
    assert "response" not in legacy["brush"]["parameters"]
    assert BrushStrokePath.from_dict(legacy).to_dict() == legacy
    stroke = SmoothStroke(seed_vertex=0, radius_m=1)
    assert "response" not in stroke.to_dict()["parameters"]
    modern = SmoothStroke(
        seed_vertex=0,
        radius_m=1,
        distance_mode=SurfaceDistance.EUCLIDEAN,
        response=SmoothResponse.SCHEDULED_LAPLACIAN,
    )
    assert (
        SurfaceStroke.from_dict(json.loads(json.dumps(modern.to_dict()))).to_dict()
        == modern.to_dict()
    )
    path = BrushStrokePath(
        SmoothBrush(response=SmoothResponse.SCHEDULED_LAPLACIAN),
        (BrushDab((0, 0, 0), 1, 0.25),),
    )
    record = json.loads(json.dumps(path.to_dict()))
    assert BrushStrokePath.from_dict(record).to_dict() == path.to_dict()
    source = tmp_path / "mesh.json"
    recipe = tmp_path / "path.json"
    source.write_text(json.dumps(tip_tetrahedron().to_dict()))
    recipe.write_text(json.dumps(record))
    assert (
        main(["assets", "sculpt-mesh", "--input", str(source), "--stroke", str(recipe)])
        == 0
    )
    assert (
        json.loads(capsys.readouterr().out)["dabs"][0]["diagnostics"]["response"]
        == "scheduled-laplacian"
    )


def test_guarded_substeps_recompute_from_accepted_geometry(actions):
    from tests.test_mesh_draw_clipping import notched_wedge

    mesh = notched_wedge(0.005)
    result = actions.sculpt_stroke(
        mesh,
        BrushStrokePath(
            SmoothBrush(
                response=SmoothResponse.SCHEDULED_LAPLACIAN, max_displacement_m=2
            ),
            (BrushDab((0, 0, 0), 0.3, 1),),
        ),
    )
    report = result.to_dict()["dabs"][0]["diagnostics"]
    assert report["accepted_step_fractions"] == [0.5, 0.0625, 0.015625, 1]
    assert report["response_modified_by_safeguards"]
    # Four ordinary one-step actions recalculate support on each accepted input.
    current = mesh
    for _ in range(4):
        current = actions.sculpt_mesh(
            current,
            SmoothStroke(
                seed_vertex=0,
                centre_m=(0, 0, 0),
                distance_mode=SurfaceDistance.EUCLIDEAN,
                radius_m=0.3,
                strength=1,
                max_displacement_m=2,
            ),
        ).materialize()
    np.testing.assert_array_equal(current.vertices, result.materialize().vertices)
