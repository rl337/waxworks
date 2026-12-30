"""MESH38: geometric angular influence, independent of shading and cap diagonals."""

import json
import math
from dataclasses import replace

import numpy as np
import pytest

from tests.test_mesh_edge_flip import prism
from tests.test_mesh_surface import actions
from waxworks.mesh import (
    BrushDab,
    BrushStrokePath,
    MeshPlane,
    ScrapeBrush,
    ScrapeStroke,
    SmoothStroke,
    SurfaceDistance,
    SurfaceNormalWeight,
    SurfaceStroke,
    SurfaceVertexNormal,
)


def stroke(policy=SurfaceVertexNormal.AREA):
    return ScrapeStroke(
        seed_vertex=4,
        centre_m=(0.5, 0.3, 0),
        radius_m=2,
        strength=0.6,
        plane=MeshPlane(point_m=(0, 0, -0.02), normal=(0, 0, 1)),
        normal_m=(0, 0, 1),
        normal_weighting=SurfaceNormalWeight.FRONT_FACING,
        normal_estimation=policy,
        distance_mode=SurfaceDistance.EUCLIDEAN,
        max_displacement_m=0.05,
    )


def paired_response(request):
    a = actions()
    m = prism()
    other = a.flip_mesh_edges(
        m, [(5, 7)], plane=MeshPlane(normal=(0, 0, 1))
    ).materialize()
    return a.sculpt_mesh(m, request).materialize(), a.sculpt_mesh(
        other, request
    ).materialize()


def test_area_weighting_retains_the_measured_legacy_diagonal_dependence():
    p, q = paired_response(stroke())
    assert np.max(abs(np.array(p.vertices) - q.vertices)) == pytest.approx(
        0.006649591712383414, abs=1e-14
    )


def test_explicit_area_and_omitted_default_have_identical_complete_receipts():
    a = actions()
    m = prism()
    implicit = ScrapeStroke(
        seed_vertex=4,
        centre_m=(0.5, 0.3, 0),
        radius_m=2,
        strength=0.6,
        plane=MeshPlane(point_m=(0, 0, -0.02), normal=(0, 0, 1)),
        normal_m=(0, 0, 1),
        normal_weighting=SurfaceNormalWeight.FRONT_FACING,
        distance_mode=SurfaceDistance.EUCLIDEAN,
        max_displacement_m=0.05,
    )
    explicit = replace(implicit, normal_estimation=SurfaceVertexNormal.AREA)
    assert implicit.to_dict() == explicit.to_dict()
    assert a.sculpt_mesh(m, implicit).to_dict() == a.sculpt_mesh(m, explicit).to_dict()


def test_angle_weighting_preserves_fixed_plane_point_response_under_coplanar_flip():
    p, q = paired_response(stroke(SurfaceVertexNormal.ANGLE))
    np.testing.assert_allclose(p.vertices, q.vertices, atol=1e-12, rtol=0)


def test_independent_nonplanar_corner_angles_and_coplanar_refinement():
    from waxworks.models.mesh_surface import _geometric_vertex_normals

    points = [(0, 0, 0), (2, 0, 0), (0, 1, 0), (0, 0, 1)]
    faces = [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)]
    n = _geometric_vertex_normals(
        points, faces, SurfaceVertexNormal.ANGLE, lambda: None
    )
    np.testing.assert_allclose(n[0], [math.pi / 2] * 3, atol=1e-15)
    area = _geometric_vertex_normals(
        points, faces, SurfaceVertexNormal.AREA, lambda: None
    )
    np.testing.assert_array_equal(area[0], [1, 2, 2])
    a = actions()
    m = prism()
    refined = a.split_mesh_edges(m, [(5, 7)]).materialize()
    before = _geometric_vertex_normals(
        m.vertices, m.faces, SurfaceVertexNormal.ANGLE, lambda: None
    )
    after = _geometric_vertex_normals(
        refined.vertices, refined.faces, SurfaceVertexNormal.ANGLE, lambda: None
    )
    np.testing.assert_allclose(before, np.asarray(after)[: len(m.vertices)], atol=1e-14)


@pytest.mark.parametrize("scale", [0.001, 1.0, 3.0])
def test_angle_influence_is_rotation_translation_and_scale_covariant(scale):
    from waxworks.mesh import PolygonMesh

    theta = 0.43
    R = np.array(
        [
            [math.cos(theta), 0, math.sin(theta)],
            [0, 1, 0],
            [-math.sin(theta), 0, math.cos(theta)],
        ]
    )
    t = np.array([2.0, -1.0, 0.7])
    a = actions()
    m = prism()
    s = stroke(SurfaceVertexNormal.ANGLE)
    transformed = PolygonMesh(
        m.name,
        m.role,
        (scale * np.asarray(m.vertices) @ R.T + t).tolist(),
        m.faces,
        m.vertex_sets,
    )
    request = replace(
        s,
        centre_m=tuple(scale * np.asarray(s.centre_m) @ R.T + t),
        radius_m=scale * s.radius_m,
        max_displacement_m=scale * s.max_displacement_m,
        normal_m=tuple(R @ np.asarray(s.normal_m)),
        plane=MeshPlane(
            point_m=tuple(scale * np.asarray(s.plane.point_m) @ R.T + t),
            normal=tuple(R @ np.asarray(s.plane.normal)),
        ),
    )
    expected = scale * np.asarray(a.sculpt_mesh(m, s).materialize().vertices) @ R.T + t
    actual = a.sculpt_mesh(transformed, request).materialize().vertices
    np.testing.assert_allclose(actual, expected, atol=1e-12 * max(1, scale), rtol=0)


def test_serialization_is_additive_and_unused_normal_policy_does_not_change_smooth():
    area = stroke()
    angle = stroke(SurfaceVertexNormal.ANGLE)
    assert "normal_estimation" not in area.to_dict()["parameters"]
    assert SurfaceStroke.from_dict(json.loads(json.dumps(angle.to_dict()))) == angle
    path = BrushStrokePath(
        ScrapeBrush(front_faces_only=True, normal_estimation=SurfaceVertexNormal.ANGLE),
        (BrushDab((0.5, 0.3, 0), 2, 0.6, (0, 0, 1)),),
    )
    assert BrushStrokePath.from_dict(json.loads(json.dumps(path.to_dict()))) == path
    assert (
        "normal_estimation"
        not in BrushStrokePath(ScrapeBrush(), path.dabs).to_dict()["brush"][
            "parameters"
        ]
    )
    a = actions()
    m = prism()
    s = SmoothStroke(seed_vertex=0, radius_m=2, strength=0.1)
    np.testing.assert_array_equal(
        a.sculpt_mesh(m, s).materialize().vertices,
        a.sculpt_mesh(m, replace(s, normal_estimation=SurfaceVertexNormal.ANGLE))
        .materialize()
        .vertices,
    )
    with pytest.raises(ValueError, match="typed"):
        replace(s, normal_estimation="angle")


def test_degenerate_and_cancelling_geometric_normals_have_no_fallback_direction():
    from waxworks.models.mesh_surface import _geometric_vertex_normals

    vertices = [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
    normals = _geometric_vertex_normals(
        vertices, [(0, 1, 2), (0, 2, 1)], SurfaceVertexNormal.ANGLE, lambda: None
    )
    np.testing.assert_array_equal(normals, np.zeros((3, 3)))
    with pytest.raises(ValueError, match="Undefined"):
        _geometric_vertex_normals(
            [(0, 0, 0), (1, 0, 0), (2, 0, 0)],
            [(0, 1, 2)],
            SurfaceVertexNormal.ANGLE,
            lambda: None,
        )


def test_cli_brush_recipe_preserves_the_explicit_geometric_estimator(tmp_path, capsys):
    from waxworks.cli import main

    mesh = tmp_path / "mesh.json"
    recipe = tmp_path / "brush.json"
    mesh.write_text(json.dumps(prism().to_dict()))
    path = BrushStrokePath(
        ScrapeBrush(front_faces_only=True, normal_estimation=SurfaceVertexNormal.ANGLE),
        (BrushDab((0.5, 0.3, 0), 2, 0.2, (0, 0, 1)),),
    )
    recipe.write_text(json.dumps(path.to_dict()))
    assert (
        main(["assets", "sculpt-mesh", "--input", str(mesh), "--stroke", str(recipe)])
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    assert (
        result["dabs"][0]["diagnostics"]["normal_estimation"] == "triangle-corner-angle"
    )
