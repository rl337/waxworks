"""MESH38/criterion65: explicit incremental native hook, without source assets."""

import json

import numpy as np
import pytest

from tests.test_mesh_bisect import cube
from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    GrabStroke,
    HookStroke,
    PolygonMesh,
    SurfaceDistance,
    VertexIndices,
)


@pytest.fixture
def actions(tmp_path):
    return build_injector(WaxworksConfig(workspace=tmp_path)).inject(AssetActions)


def mesh():
    return PolygonMesh.from_mesh(cube().triangulated()).with_vertex_set("original")


def hook(**kw):
    return HookStroke(
        **dict(
            dict(
                seed_vertex=0,
                centre_m=(0, 0, 1),
                distance_mode=SurfaceDistance.EUCLIDEAN,
                radius_m=3,
                translation_m=(0, 0.1, 0),
                strength=0.5,
                max_displacement_m=1,
            ),
            **kw,
        )
    )


@pytest.mark.parametrize("magnify", [0, 0.5, 1])
def test_independent_transverse_profile_and_preservation(actions, magnify):
    source = mesh()
    before = source.to_dict()
    held = VertexIndices([0, 1])
    result = actions.sculpt_mesh(
        source, hook(magnify=magnify, protected_vertices=held), vertex_set_name="pulled"
    )
    p = np.array(source.vertices)
    r = p - [0, 0, 1]
    t = np.maximum(0, 1 - np.linalg.norm(r, axis=1) / 3)
    # Drag is along Y; its perpendicular plane is XZ. This independent field
    # also checks that distance along the drag does not become transverse pinch.
    transverse = r.copy()
    transverse[:, 1] = 0
    coefficient = (1 - 2 * magnify) * 0.1 / 3
    axis_fade = (
        np.minimum(1, np.linalg.norm(transverse, axis=1) / 3) ** 2
        if magnify < 0.5
        else np.ones(len(p))
    )
    expected = p + (0.5 * t * t * (3 - 2 * t))[:, None] * (
        np.array([0, 0.1, 0]) - coefficient * axis_fade[:, None] * transverse
    )
    expected[list(held.indices)] = p[list(held.indices)]
    np.testing.assert_allclose(
        result.materialize().vertices, expected, atol=1e-14, rtol=0
    )
    assert source.to_dict() == before
    assert result.materialize().vertex_set("original") == source.vertex_set("original")
    assert result.to_dict()["diagnostics"]["accepted_step_fractions"] == [1]


def test_neutral_is_existing_native_translation_and_zero_is_identity(actions):
    source = mesh()
    a = actions.sculpt_mesh(source, hook()).materialize()
    params = dict(vars(hook()))
    params.pop("magnify")
    params.pop("falloff_samples")
    b = actions.sculpt_mesh(source, GrabStroke(**params)).materialize()
    assert a.to_dict() == b.to_dict()
    for magnify in (0, 0.5, 1):
        r = actions.sculpt_mesh(source, hook(translation_m=(0, 0, 0), magnify=magnify))
        assert r.materialize().to_dict() == source.to_dict()


def test_scaled_rotated_field_and_current_geometry_updates(actions):
    source = mesh()
    angles = (20, 35, -15)
    scale = 2.3
    points = (
        PolygonMesh("frame", "test", [(0, 0, 0), (0, 0, 1), (0, 0.1, 0)], [(0, 1, 2)])
        .rotated(angles)
        .scaled((scale,) * 3)
    )
    c = np.array(points.vertices[1])
    d = np.array(points.vertices[2])
    transformed = source.rotated(angles).scaled((scale,) * 3)
    a = (
        actions.sculpt_mesh(source, hook(magnify=0.1))
        .materialize()
        .rotated(angles)
        .scaled((scale,) * 3)
    )
    b = actions.sculpt_mesh(
        transformed,
        hook(
            centre_m=tuple(c),
            translation_m=tuple(d),
            radius_m=3 * scale,
            max_displacement_m=scale,
            magnify=0.1,
        ),
    ).materialize()
    np.testing.assert_allclose(a.vertices, b.vertices, atol=3e-14, rtol=0)
    current = actions.sculpt_mesh(source, hook(magnify=0)).materialize()
    second = hook(centre_m=(0, 0.1, 1), magnify=0)
    result = actions.sculpt_mesh(
        current, second, vertex_set_name="pulled"
    ).materialize()
    anchored = actions.sculpt_mesh(source, second).materialize()
    assert np.linalg.norm(np.array(result.vertices) - anchored.vertices) > 1e-3
    assert result.vertex_set("original") == source.vertex_set("original")


def test_uniform_curve_converges_to_independent_quadratic(actions):
    source = mesh()
    p = np.array(source.vertices)
    u = np.linalg.norm(p - [0, 0, 1], axis=1) / 3
    exact = p + (0.5 * np.maximum(0, 1 - u) ** 2)[:, None] * [0, 0.1, 0]
    errors = []
    for n in (5, 17, 65):
        samples = [(1 - i / (n - 1)) ** 2 for i in range(n)]
        stroke = hook(falloff_samples=samples)
        samples[0] = 0  # capture must isolate caller mutations
        assert stroke.falloff_samples[0] == 1
        after = actions.sculpt_mesh(source, stroke).materialize()
        errors.append(float(np.max(np.abs(np.array(after.vertices) - exact))))
    assert errors[1] < errors[0] / 8 and errors[2] < errors[1] / 8


def test_recipe_cli_and_safeguard_receipts(actions, tmp_path, capsys):
    source = mesh()
    stroke = hook(translation_m=(0, 20, 0), max_displacement_m=0.01)
    record = json.loads(json.dumps(stroke.to_dict()))
    assert HookStroke.from_dict(record) == stroke
    result = actions.sculpt_mesh(source, stroke)
    d = result.to_dict()["diagnostics"]
    assert d["requested_translation_m"] == [0, 20, 0]
    assert (
        d["response_modified_by_safeguards"]
        and d["displacement_cap_vertices_per_step"][0] > 0
    )
    assert d["max_displacement_m"] <= 0.010000000001
    a = tmp_path / "mesh.json"
    b = tmp_path / "hook.json"
    a.write_text(json.dumps(source.to_dict()))
    b.write_text(json.dumps(record))
    assert main(["assets", "sculpt-mesh", "--input", str(a), "--stroke", str(b)]) == 0
    assert (
        json.loads(capsys.readouterr().out)["diagnostics"]["operation"] == "HookStroke"
    )


@pytest.mark.parametrize(
    "kw",
    [
        dict(iterations=2),
        dict(centre_m=None),
        dict(distance_mode=SurfaceDistance.GEODESIC),
        dict(magnify=-0.1),
        dict(magnify=float("nan")),
        dict(falloff_samples=[1]),
        dict(falloff_samples=[0.9, 0]),
        dict(falloff_samples=[1, 0.1]),
        dict(falloff_samples=[1, float("nan"), 0]),
        dict(falloff_samples=[1, 1.1, 0]),
        dict(falloff_samples=[1] * 1025 + [0]),
    ],
)
def test_invalid_hook_controls_reject(kw):
    with pytest.raises(ValueError):
        hook(**kw)
