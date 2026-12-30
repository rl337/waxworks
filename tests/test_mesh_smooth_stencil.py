"""MESH-38: remove planar sampling drift without suppressing bank rounding."""

import json
import math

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
    SmoothStencil,
    SmoothStroke,
    SurfaceDistance,
    SurfaceStroke,
    VertexIndices,
)


@pytest.fixture
def actions(tmp_path):
    return build_injector(WaxworksConfig(workspace=tmp_path)).inject(AssetActions)


def planar_fan():
    return closed_fan(
        [(0.2, 0.1, 0), (-1, -1, 0), (2, -1, 0), (1.1, 1.4, 0), (-0.8, 0.7, 0)]
    )


def closed_fan(top):
    n = len(top)
    vertices = top + [(x, y, z - 1) for x, y, z in top]
    faces = []
    for j in range(1, n):
        k = j + 1 if j + 1 < n else 1
        faces.extend([(0, j, k), (n, n + k, n + j), (j, n + j, k), (k, n + j, n + k)])
    return PolygonMesh(
        "irregular cap prism", "fixture", vertices, faces
    ).with_vertex_set("rim", VertexIndices(list(range(1, len(vertices)))))


def smooth(mesh, stencil=SmoothStencil.MEAN_VALUE, **kwargs):
    params = dict(
        seed_vertex=0,
        centre_m=mesh.vertices[0],
        radius_m=4,
        strength=0.6,
        max_displacement_m=2,
        distance_mode=SurfaceDistance.EUCLIDEAN,
        stencil=stencil,
        protected_vertices=mesh.vertex_set("rim"),
    )
    params.update(kwargs)
    return SmoothStroke(**params)


@pytest.mark.parametrize("scale", [0.001, 1, 7])
def test_irregular_planar_disk_is_stationary_under_rigid_and_scale_changes(
    actions, scale
):
    source = planar_fan()
    vertices = np.asarray(source.vertices)
    # Tilt into an affine planar height field, then apply a rigid rotation.
    vertices[:, 2] += 0.3 * vertices[:, 0] - 0.7 * vertices[:, 1] + 0.2
    a = 0.73
    rotation = np.array(
        [[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]
    )
    mesh = PolygonMesh(
        "tilted disk",
        "fixture",
        (scale * (vertices @ rotation.T + np.array([2, -1, 0.4]))).tolist(),
        source.faces,
        source.vertex_sets,
    )
    old = actions.sculpt_mesh(
        mesh,
        smooth(
            mesh,
            SmoothStencil.UNIFORM,
            radius_m=4 * scale,
            max_displacement_m=2 * scale,
        ),
    ).materialize()
    new = actions.sculpt_mesh(
        mesh,
        smooth(mesh, radius_m=4 * scale, max_displacement_m=2 * scale),
        vertex_set_name="worked",
    ).materialize()
    assert np.linalg.norm(np.asarray(old.vertices[0]) - mesh.vertices[0]) > 0.01 * scale
    np.testing.assert_allclose(new.vertices, mesh.vertices, atol=2e-14 * scale, rtol=0)
    assert new.faces == mesh.faces and new.vertex_set("rim") == mesh.vertex_set("rim")
    assert new.vertex_set("worked").indices == (0,)
    assert source.to_dict() == planar_fan().to_dict()


def cap_bank():
    angles = [0, 0.21, 1.1, 2.2, 2.5, 3.4, 4.7, 5.8]
    n = len(angles)
    v = (
        [(0.2, 0.1, 0)]
        + [
            (r * math.cos(a), r * math.sin(a), z)
            for r, z in [(1, 0), (1.2, -0.3), (1.2, -0.8)]
            for a in angles
        ]
        + [(0, 0, -0.8)]
    )
    f = []
    for j in range(n):
        k = (j + 1) % n
        f.append((0, 1 + j, 1 + k))
        for ring in range(2):
            a, b = 1 + ring * n + j, 1 + ring * n + k
            c, d = a + n, b + n
            f.extend([(a, c, b), (b, c, d)])
        f.append((len(v) - 1, 1 + 2 * n + k, 1 + 2 * n + j))
    return PolygonMesh("cap and bank", "fixture", v, f).with_vertex_set(
        "rim", VertexIndices(list(range(1 + n, len(v))))
    )


def test_closed_cap_keeps_planar_interior_and_still_rounds_bank(actions):
    mesh = cap_bank()
    new = actions.sculpt_mesh(
        mesh, smooth(mesh, radius_m=3, strength=0.3)
    ).materialize()
    np.testing.assert_allclose(new.vertices[0], mesh.vertices[0], atol=2e-15, rtol=0)
    q = np.array(new.vertices)
    v = np.array(mesh.vertices)
    assert np.max(v[1:9, 2] - q[1:9, 2]) > 0.005
    assert np.max(np.linalg.norm(q[1:9] - v[1:9], axis=1)) < 0.15
    np.testing.assert_array_equal(q[9:], v[9:])
    assert new.faces == mesh.faces and new.vertex_sets == mesh.vertex_sets


def test_independent_nonplanar_right_angle_ring_has_positive_expected_response(actions):
    mesh = PolygonMesh(
        "right ring",
        "fixture",
        [(0, 0, 0), (2, 0, 0), (0, 1, 0), (0, 0, 1)],
        [(0, 2, 1), (0, 3, 2), (0, 1, 3), (1, 2, 3)],
    ).with_vertex_set("rim", VertexIndices([1, 2, 3]))
    # Three right angles; each edge gets two equal half-angle contributions.
    # Inverse lengths .5,1,1 normalize to .2,.4,.4, giving mean (.4,.4,.4).
    result = actions.sculpt_mesh(mesh, smooth(mesh, strength=0.2, radius_m=0.001))
    q = result.materialize()
    np.testing.assert_allclose(q.vertices[0], [0.08, 0.08, 0.08], atol=1e-15, rtol=0)
    np.testing.assert_array_equal(q.vertices[1:], mesh.vertices[1:])
    guarded = actions.sculpt_mesh(
        mesh, smooth(mesh, strength=1, max_displacement_m=0.01)
    )
    assert np.linalg.norm(
        np.asarray(guarded.materialize().vertices[0])
    ) == pytest.approx(0.01)


def test_mean_value_request_still_rejects_invalid_delivery():
    from waxworks.models.mesh_surface import PythonSurfaceKernel, _SculptDelivery

    class Invalid(PythonSurfaceKernel):
        def _deliver_sculpt_proposal(self, step, checkpoint):
            q = list(step.proposed)
            q[0] = (3, 3, 0)
            return _SculptDelivery(tuple(q))

    class Config(WaxworksConfig):
        def get_surface_kernel_class(self):
            return Invalid

    actions = build_injector(Config()).inject(AssetActions)
    mesh = planar_fan()
    before = mesh.to_dict()
    with pytest.raises(ValueError, match="orientation"):
        actions.sculpt_mesh(mesh, smooth(mesh, max_displacement_m=10))
    assert mesh.to_dict() == before


@pytest.mark.parametrize("bad_vertex", [(0.2, 0.1, 0), (-1, -1, 0)])
def test_undefined_corner_rejects_atomically(actions, bad_vertex):
    original = planar_fan()
    before = original.to_dict()
    v = list(original.vertices)
    v[2] = bad_vertex
    with pytest.raises(ValueError):
        mesh = PolygonMesh(
            "invalid corner", "fixture", v, original.faces, original.vertex_sets
        )
        actions.sculpt_mesh(mesh, smooth(mesh))
    assert original.to_dict() == before


@pytest.mark.parametrize("height", [1e-3, 1e-7, 1e-12])
def test_thin_nearly_collinear_interior_ring_is_finite_and_linearly_precise(
    actions, height
):
    mesh = closed_fan(
        [(0, 0, 0), (1, 0, 0), (0, height, 0), (-1, 0, 0), (0, -height, 0)]
    )
    result = actions.sculpt_mesh(mesh, smooth(mesh)).materialize()
    np.testing.assert_allclose(result.vertices, mesh.vertices, atol=1e-15, rtol=0)


def test_stencil_default_identity_and_round_trip_across_brush_path(actions):
    mesh = planar_fan()
    implicit = SmoothStroke(seed_vertex=0, radius_m=4, strength=0.3)
    explicit = SmoothStroke(
        seed_vertex=0, radius_m=4, strength=0.3, stencil=SmoothStencil.UNIFORM
    )
    assert implicit.to_dict() == explicit.to_dict()
    assert (
        actions.sculpt_mesh(mesh, implicit).to_dict()
        == actions.sculpt_mesh(mesh, explicit).to_dict()
    )
    assert "stencil" not in implicit.to_dict()["parameters"]
    stroke = smooth(mesh, response=SmoothResponse.SCHEDULED_LAPLACIAN)
    assert SurfaceStroke.from_dict(stroke.to_dict()) == stroke
    path = BrushStrokePath(
        SmoothBrush(
            stencil=SmoothStencil.MEAN_VALUE,
            response=SmoothResponse.SCHEDULED_LAPLACIAN,
        ),
        (BrushDab(mesh.vertices[0], 4, 0.6),),
    )
    assert BrushStrokePath.from_dict(path.to_dict()) == path
    result = actions.sculpt_stroke(
        mesh, path, protected_vertices=mesh.vertex_set("rim")
    ).materialize()
    np.testing.assert_allclose(result.vertices, mesh.vertices, atol=1e-15, rtol=0)
    assert (
        "stencil"
        not in BrushStrokePath(SmoothBrush(), path.dabs).to_dict()["brush"][
            "parameters"
        ]
    )


@pytest.mark.parametrize("value", ["mean-value", None, 1])
def test_untyped_stencil_rejects(value):
    with pytest.raises(ValueError, match="SmoothStencil"):
        SmoothStroke(seed_vertex=0, radius_m=1, stencil=value)
    with pytest.raises(ValueError, match="SmoothStencil"):
        SmoothBrush(stencil=value)


def test_cli_preserves_stencil_option(tmp_path, capsys):
    mesh = planar_fan()
    source = tmp_path / "mesh.json"
    recipe = tmp_path / "stroke.json"
    source.write_text(json.dumps(mesh.to_dict()))
    recipe.write_text(json.dumps(smooth(mesh).to_dict()))
    assert (
        main(
            ["assets", "sculpt-mesh", "--input", str(source), "--stroke", str(recipe)],
            config=WaxworksConfig(workspace=tmp_path),
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    np.testing.assert_allclose(
        result["mesh"]["vertices"], mesh.vertices, atol=1e-15, rtol=0
    )
