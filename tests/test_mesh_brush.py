"""MESH38: sampled native brush paths through shared real application actions."""

import json
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_bisect import cube
from tests.test_mesh_draw_clipping import notched_wedge
from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    BrushDab,
    BrushStrokeFailed,
    BrushStrokePath,
    DrawStroke,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    PythonSurfaceKernel,
    ScrapeBrush,
    SmoothBrush,
    SurfaceDistance,
    SurfaceNormalWeight,
    SurfaceStroke,
    VertexIndices,
)


@pytest.fixture
def actions(tmp_path):
    return build_injector(WaxworksConfig(workspace=tmp_path)).inject(AssetActions)


def triangle_cube():
    return PolygonMesh.from_mesh(cube().triangulated()).with_vertex_set("original")


def test_order_recomputes_local_planes_and_preserves_immutable_branches(actions):
    mesh = triangle_cube()
    mesh.vertices[6] = (1, 1, 1.25)
    before = mesh.to_dict()
    dabs = (
        BrushDab((-0.5, 0, 1), 2.5, 0.6, (0, 0, 1)),
        BrushDab((0.5, 0.3, 1), 2.5, 0.7, (0, 0, 1)),
    )
    brush = ScrapeBrush(iterations=2, max_displacement_m=0.1, front_faces_only=True)
    path = BrushStrokePath(brush, dabs)
    record = path.to_dict()
    record["brush"]["parameters"]["iterations"] = 64
    assert brush.iterations == 2
    result = actions.sculpt_stroke(
        mesh, path, protected_vertices=VertexIndices((0,)), vertex_set_name="worked"
    )
    first = actions.sculpt_stroke(
        mesh,
        BrushStrokePath(brush, dabs[:1]),
        protected_vertices=VertexIndices((0,)),
        vertex_set_name="worked",
    )
    second = actions.sculpt_stroke(
        first.materialize(),
        BrushStrokePath(brush, dabs[1:]),
        protected_vertices=VertexIndices((0,)),
        vertex_set_name="worked",
    )
    assert result.materialize().to_dict() == second.materialize().to_dict()
    receipts = result.to_dict()["dabs"]
    assert receipts[0]["sampled_plane"] != receipts[1]["sampled_plane"]
    reverse = actions.sculpt_stroke(mesh, BrushStrokePath(brush, tuple(reversed(dabs))))
    assert not np.allclose(
        reverse.materialize().vertices,
        result.materialize().vertices,
        atol=1e-10,
        rtol=0,
    )
    assert mesh.to_dict() == before and result.materialize().vertex_set(
        "original"
    ) == mesh.vertex_set("original")
    assert result.materialize().vertices[0] == mesh.vertices[0]
    result.materialize().vertices[0] = (99, 99, 99)
    assert result.materialize().vertices[0] == mesh.vertices[0]
    assert (
        BrushStrokePath.from_dict(json.loads(json.dumps(path.to_dict()))).to_dict()
        == path.to_dict()
    )


@pytest.mark.parametrize("angles", [(0, 0, 0), (30, 20, -15)])
def test_local_scrape_plane_is_geometric_and_rotation_covariant(actions, angles):
    mesh = triangle_cube().rotated(angles)
    # Apply the same public mesh transform to an oriented marker segment.
    marker = PolygonMesh(
        "marker", "clay", [(0, 0, 0), (0, 0, 1), (1, 0, 0)], [(0, 1, 2)]
    ).rotated(angles)
    n = np.asarray(marker.vertices[1]) - marker.vertices[0]
    dab = BrushDab(tuple(n), 2.9, 0.5, tuple(n))
    result = actions.sculpt_stroke(mesh, BrushStrokePath(ScrapeBrush(), (dab,)))
    plane = result.to_dict()["dabs"][0]["sampled_plane"]
    np.testing.assert_allclose(plane["normal"], n, atol=1e-14, rtol=0)
    assert np.dot(plane["point_m"], n) == pytest.approx(1, abs=1e-14)
    np.testing.assert_allclose(
        result.materialize().vertices, mesh.vertices, atol=1e-14, rtol=0
    )


def test_plane_estimate_agrees_on_planar_uneven_delivery(actions):
    original = triangle_cube()
    refined = actions.refine_mesh(original, target_edge_m=0.9).materialize()
    request = BrushStrokePath(ScrapeBrush(), (BrushDab((0, 0, 1), 3, 0.5, (0, 0, 1)),))
    for mesh in (original, refined):
        plane = actions.sculpt_stroke(mesh, request).to_dict()["dabs"][0][
            "sampled_plane"
        ]
        np.testing.assert_allclose(plane["normal"], [0, 0, 1], atol=1e-14)
        np.testing.assert_allclose(plane["point_m"], [0, 0, 1], atol=1e-14)


def test_continuous_front_facing_support_has_no_dot_point_two_cutoff(actions):
    mesh = notched_wedge(0.0026)
    before = mesh.to_dict()
    base = dict(
        seed_vertex=14,
        radius_m=0.3,
        strength=1,
        iterations=1,
        normal_m=(0, 0, 1),
        height_m=0.1,
        max_displacement_m=0.1,
    )
    hard = actions.sculpt_mesh(
        mesh, DrawStroke(**base, normal_min_dot=0.2), vertex_set_name="hard"
    )
    linear = actions.sculpt_mesh(
        mesh,
        DrawStroke(**base, normal_weighting=SurfaceNormalWeight.FRONT_FACING),
        vertex_set_name="linear",
    )
    assert hard.materialize().vertex_set("hard").indices == (12, 14, 16)
    assert {13, 15} <= set(linear.materialize().vertex_set("linear").indices)
    assert linear.materialize().vertices[13] != mesh.vertices[13]
    assert linear.to_dict()["diagnostics"]["accepted_step_fractions"][0] > 0
    assert mesh.to_dict() == before
    legacy = DrawStroke(**base).to_dict()
    assert (
        "normal_weighting" not in legacy["parameters"]
        and "distance_mode" not in legacy["parameters"]
    )
    modern = DrawStroke(
        **base,
        normal_weighting=SurfaceNormalWeight.FRONT_FACING,
        distance_mode=SurfaceDistance.EUCLIDEAN,
        centre_m=mesh.vertices[14],
    )
    assert (
        SurfaceStroke.from_dict(json.loads(json.dumps(modern.to_dict()))).to_dict()
        == modern.to_dict()
    )


def test_failed_later_dab_and_cancel_accept_no_partial_mesh(actions):
    mesh = triangle_cube()
    before = mesh.to_dict()
    path = BrushStrokePath(
        SmoothBrush(), (BrushDab((0, 0, 1), 3, 0.2), BrushDab((100, 0, 0), 0.1))
    )
    with pytest.raises(BrushStrokeFailed) as caught:
        actions.sculpt_stroke(mesh, path, vertex_set_name="worked")
    assert caught.value.dab_index == 1 and mesh.to_dict() == before
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        actions.sculpt_stroke(mesh, path, budget=MeshTopologyBudget(cancellation=event))
    with pytest.raises(MeshTopologyStopped):
        actions.sculpt_stroke(mesh, path, budget=MeshTopologyBudget(max_seconds=1e-12))
    assert mesh.to_dict() == before


def test_one_cumulative_deadline_reaches_injected_kernel(tmp_path):
    class CountingKernel(PythonSurfaceKernel):
        remaining = []

        def sculpt(self, *args, **kwargs):
            self.remaining.append(kwargs["budget"].max_seconds)
            return super().sculpt(*args, **kwargs)

    class Config(WaxworksConfig):
        def get_surface_kernel_class(self):
            return CountingKernel

    actions = build_injector(Config(workspace=tmp_path)).inject(AssetActions)
    request = BrushStrokePath(SmoothBrush(), (BrushDab((0, 0, 1), 3, 0.1),) * 3)
    actions.sculpt_stroke(
        triangle_cube(), request, budget=MeshTopologyBudget(max_seconds=3)
    )
    assert len(CountingKernel.remaining) == 3
    assert all(
        a > b for a, b in zip(CountingKernel.remaining, CountingKernel.remaining[1:])
    )


def test_cli_uses_brush_path_action_and_json_recipe(tmp_path, capsys):
    mesh = triangle_cube()
    path = BrushStrokePath(
        SmoothBrush(max_displacement_m=0.02), (BrushDab((0, 0, 1), 3, 0.1),)
    )
    source = tmp_path / "mesh.json"
    recipe = tmp_path / "path.json"
    source.write_text(json.dumps(mesh.to_dict()))
    recipe.write_text(json.dumps(path.to_dict()))
    assert (
        main(
            [
                "assets",
                "sculpt-mesh",
                "--input",
                str(source),
                "--stroke",
                str(recipe),
                "--vertex-set-name",
                "worked",
            ]
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    assert result["schema"] == "waxworks.brush-result/1" and len(result["dabs"]) == 1
    assert result["mesh"]["vertex_sets"]["worked"]


@pytest.mark.parametrize(
    "factory",
    [
        lambda: BrushDab((0, 0, 0), 0),
        lambda: BrushDab((0, 0, 0), 1, normal_m=(0, 0, 0)),
        lambda: BrushStrokePath(SmoothBrush(), ()),
        lambda: BrushStrokePath(SmoothBrush(), [BrushDab((0, 0, 0), 1)] * 257),
        lambda: SmoothBrush(iterations=0),
        lambda: ScrapeBrush(plane_offset_m=float("nan")),
    ],
)
def test_invalid_bounded_recipes_reject(factory):
    with pytest.raises(ValueError):
        factory()


def test_corner_plane_has_independent_projected_area_weights(actions):
    # A closed cube's top and right faces have equal area; neither Y face faces
    # this diagonal orientation. The two face centroids yield (.5,0,.5).
    n = np.asarray([1.0, 0.0, 1.0]) / np.sqrt(2)
    request = BrushStrokePath(ScrapeBrush(), (BrushDab((0, 0, 0), 4, 0, tuple(n)),))
    for mesh in (
        triangle_cube(),
        actions.refine_mesh(triangle_cube(), target_edge_m=0.9).materialize(),
    ):
        receipt = actions.sculpt_stroke(mesh, request).to_dict()["dabs"][0]
        np.testing.assert_allclose(
            receipt["sampled_plane"]["point_m"], [0.5, 0, 0.5], atol=1e-14
        )
        np.testing.assert_allclose(receipt["sampled_plane"]["normal"], n, atol=1e-14)
        assert receipt["sampled_projected_area_m2"] == pytest.approx(4 * np.sqrt(2))


def test_small_footprint_without_triangle_centroids_rejects(actions):
    mesh = triangle_cube()
    before = mesh.to_dict()
    request = BrushStrokePath(
        ScrapeBrush(), (BrushDab((1, 1, 1), 0.01, 0.5, (0, 0, 1)),)
    )
    with pytest.raises(BrushStrokeFailed, match="empty or cancelling"):
        actions.sculpt_stroke(mesh, request)
    assert mesh.to_dict() == before


def test_cancellation_after_successful_first_dab_has_no_partial_result(tmp_path):
    event = Event()

    class CancellingKernel(PythonSurfaceKernel):
        def sculpt(self, *args, **kwargs):
            result = super().sculpt(*args, **kwargs)
            event.set()
            return result

    class Config(WaxworksConfig):
        def get_surface_kernel_class(self):
            return CancellingKernel

    actions = build_injector(Config(workspace=tmp_path)).inject(AssetActions)
    mesh = triangle_cube()
    before = mesh.to_dict()
    path = BrushStrokePath(SmoothBrush(), (BrushDab((0, 0, 1), 3, 0.1),) * 2)
    with pytest.raises(MeshTopologyStopped):
        actions.sculpt_stroke(mesh, path, budget=MeshTopologyBudget(cancellation=event))
    assert mesh.to_dict() == before
