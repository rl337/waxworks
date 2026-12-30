"""MESH-38/criterion66: explicit strip planes and optional brush heads."""

import json
import math
from pathlib import Path

import numpy as np
import pytest

from tests.test_mesh_bisect import cube
from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    ClayStripsStroke,
    GaussianBrushHead,
    PolygonMesh,
    RoundedSquareBrushHead,
    SurfaceDistance,
    SurfaceStroke,
    VertexIndices,
)


def actions():
    return build_injector(WaxworksConfig()).inject(AssetActions)


def stroke(**kw):
    return ClayStripsStroke(
        **(
            dict(
                seed_vertex=0,
                radius_m=1,
                centre_m=(0, 0, 1),
                normal_m=(0, 0, 1),
                tangent_m=(1, 0, 0),
                plane_offset_m=0.18,
                strength=1,
                max_displacement_m=1,
                distance_mode=SurfaceDistance.EUCLIDEAN,
            )
            | kw
        )
    )


def test_heads_values_tail_continuity_and_independent_roundness():
    square = RoundedSquareBrushHead(roundness=0.2)
    assert square.influence(0, 0) == 1 and square.influence(0.8, 0.8) == 1
    assert square.influence(1, 1) == 0 and square.influence(0.9, 0) == pytest.approx(
        0.5
    )
    gaussian = GaussianBrushHead()
    assert gaussian.influence(0, 0) == 1
    assert 0 < gaussian.influence(1.1, 0) < gaussian.influence(1, 0) < 1
    assert gaussian.influence(1.5, 0) == 0
    eps = 1e-5
    assert gaussian.influence(1.5 - eps, 0) / eps < 1e-4
    assert gaussian.influence(0.4, 0.3) == pytest.approx(math.exp(-0.5))
    assert gaussian.support_extent == 1.5


def test_strip_depth_endpoints_square_corners_and_gaussian_tail():
    s = stroke()
    centre = (0, 0, 1)
    assert s._influence((0.7, 0.7, 1), centre, 1) == 1
    assert s._influence((1, 1, 1), centre, 1) == 0
    assert s._delta(0, [(0, 0, 1)], {}, centre, {}) == pytest.approx(
        (0, 0, 0.3 * 0.18 * 0.82)
    )
    endpoint = stroke(centre_m=(0, 0, 0), plane_offset_m=0.25)
    for z in [0.25, -0.75, 0.26, -0.76]:
        assert endpoint._influence((0, 0, z), (0, 0, 0), abs(z)) == 0
    g = stroke(brush_head=GaussianBrushHead())
    assert g._influence((1.1, 0, 1), centre, 1.1) > 0
    assert g._influence((1.51, 0, 1), centre, 1.51) == 0


@pytest.mark.parametrize(
    "changes",
    [
        dict(tangent_m=(0, 0, 1)),
        dict(tangent_m=(0, 0, 0)),
        dict(iterations=2),
        dict(centre_m=None),
        dict(normal_m=None),
        dict(plane_offset_m=math.inf),
        dict(gain=-1),
        dict(inverted=1),
        dict(distance_mode=SurfaceDistance.GEODESIC),
    ],
)
def test_invalid_state_rejects(changes):
    with pytest.raises(ValueError):
        stroke(**changes)


def test_action_covariance_protection_roundtrip_and_cli(tmp_path, capsys):
    mesh = PolygonMesh.from_mesh(cube().triangulated()).with_vertex_set("old")
    before = mesh.to_dict()
    s = stroke(
        centre_m=(0, 0, 1),
        radius_m=2,
        protected_vertices=VertexIndices((6,)),
        brush_head=GaussianBrushHead(),
    )
    result = actions().sculpt_mesh(mesh, s, vertex_set_name="worked")
    out = result.materialize()
    assert (
        mesh.to_dict() == before and out.vertex_sets["old"] == mesh.vertex_sets["old"]
    )
    assert (
        out.vertices[6] == mesh.vertices[6]
        and 6 not in out.vertex_sets["worked"].indices
    )
    assert any(a != b for a, b in zip(out.vertices, mesh.vertices))
    assert SurfaceStroke.from_dict(json.loads(json.dumps(s.to_dict()))) == s

    def turn(p):
        return (p[2] + 2, p[0] - 3, p[1] + 0.5)

    rotated = PolygonMesh(
        name="turned",
        role="surface",
        vertices=[turn(p) for p in mesh.vertices],
        faces=mesh.faces,
        vertex_sets=mesh.vertex_sets,
    )
    rs = stroke(
        centre_m=turn((0, 0, 1)),
        normal_m=(1, 0, 0),
        tangent_m=(0, 1, 0),
        radius_m=2,
        protected_vertices=VertexIndices((6,)),
        brush_head=GaussianBrushHead(),
    )
    ro = actions().sculpt_mesh(rotated, rs).materialize()
    np.testing.assert_allclose(ro.vertices, [turn(p) for p in out.vertices], atol=1e-12)
    src = tmp_path / "mesh.json"
    spec = tmp_path / "stroke.json"
    src.write_text(json.dumps(mesh.to_dict()))
    spec.write_text(json.dumps(s.to_dict()))
    main(
        [
            "assets",
            "sculpt-mesh",
            "--input",
            str(src),
            "--stroke",
            str(spec),
            "--vertex-set-name",
            "worked",
        ]
    )
    data = json.loads(capsys.readouterr().out)
    assert data == result.to_dict()


FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures/clay-strips-response.json").read_text()
)


@pytest.mark.parametrize("case", FIXTURE["cases"], ids=lambda c: c["id"])
def test_original_measured_response_every_prefix_and_held_out(case):
    mesh = PolygonMesh(**FIXTURE["geometries"][case["geometry"]])
    before = mesh.to_dict()
    head = RoundedSquareBrushHead(
        roundness=FIXTURE["roundness"], radial_samples=FIXTURE["falloff"]
    )
    for frame in case["frames"]:
        s = stroke(
            **frame,
            radius_m=FIXTURE["radius_m"],
            plane_offset_m=FIXTURE["plane_offset_m"],
            gain=FIXTURE["gain"],
            inverted=case["inverted"],
            brush_head=head,
            normal_min_dot=-1,
        )
        result = actions().sculpt_mesh(mesh, s)
        assert not result.to_dict()["diagnostics"]["response_modified_by_safeguards"]
        mesh = result.materialize()
    errors = np.linalg.norm(np.array(mesh.vertices) - case["expected_vertices"], axis=1)
    assert errors.max() <= case["maximum_error_m"]
    assert mesh.vertex_sets == PolygonMesh(**before).vertex_sets


@pytest.mark.parametrize("head", [RoundedSquareBrushHead(), GaussianBrushHead()])
@pytest.mark.parametrize("inverted", [False, True])
def test_full_support_bound_contains_nonzero_corners_tails_and_depth(head, inverted):
    s = stroke(brush_head=head, inverted=inverted, plane_offset_m=-0.3)
    centre = (0, 0, 1)
    sign = -1 if inverted else 1
    for u in np.linspace(-head.support_extent, head.support_extent, 15):
        for v in np.linspace(-head.support_extent, head.support_extent, 15):
            for depth in [0.00001, 0.2, 0.99999]:
                point = (u, v, 1 + sign * (-0.3 - depth))
                if head.influence(u, v) > 0:
                    assert math.dist(point, centre) < s._support_radius()


def test_capture_uses_actual_influence_at_zero_strength_and_caps_are_reported():
    mesh = PolygonMesh.from_mesh(cube().triangulated())
    s = stroke(radius_m=2, strength=0)
    result = actions().sculpt_mesh(mesh, s, vertex_set_name="touched")
    assert result.materialize().vertices == mesh.vertices
    assert result.materialize().vertex_set("touched").indices
    assert all(
        mesh.vertices[i][2] == 1
        for i in result.materialize().vertex_set("touched").indices
    )
    capped = (
        actions()
        .sculpt_mesh(mesh, stroke(radius_m=2, gain=100, max_displacement_m=0.001))
        .to_dict()["diagnostics"]
    )
    assert capped["response_modified_by_safeguards"]
    assert capped["max_displacement_m"] <= 0.001 * (1 + 1e-10)


def test_invalid_custom_head_values_reject_atomically():
    from waxworks.mesh import BrushHead

    class InvalidHead(BrushHead):
        support_extent = 1

        def influence(self, u, v):
            return math.nan

        def to_dict(self):
            return {}

    mesh = PolygonMesh.from_mesh(cube().triangulated())
    before = mesh.to_dict()
    with pytest.raises(ValueError, match="influence"):
        actions().sculpt_mesh(mesh, stroke(radius_m=2, brush_head=InvalidHead()))
    assert mesh.to_dict() == before

    class InvalidExtent(InvalidHead):
        support_extent = math.inf

    with pytest.raises(ValueError):
        stroke(brush_head=InvalidExtent())


def test_finite_axes_with_overflowing_normalization_reject_before_execution():
    for changes in [
        dict(normal_m=(1.7e308, 1.7e308, 1.7e308)),
        dict(tangent_m=(1.7e308, 1.7e308, 1.7e308)),
    ]:
        with pytest.raises(ValueError):
            stroke(**changes)
