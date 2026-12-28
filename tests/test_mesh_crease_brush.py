"""MESH38/criterion64: oriented native Crease paths, existing stroke semantics."""

import json

import numpy as np
import pytest

from tests.test_mesh_bisect import cube
from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    BrushDab,
    BrushStrokeFailed,
    BrushStrokePath,
    CreaseBrush,
    CreaseStroke,
    MeshPlane,
    PolygonMesh,
    SurfaceDistance,
    VertexIndices,
)


@pytest.fixture
def actions(tmp_path):
    return build_injector(WaxworksConfig(workspace=tmp_path)).inject(AssetActions)


def fixture():
    return PolygonMesh.from_mesh(cube().triangulated()).with_vertex_set("original")


@pytest.mark.parametrize("pinch", [0, 0.15])
def test_two_dab_path_matches_direct_strokes_and_preserves_source(actions, pinch):
    mesh = fixture()
    before = mesh.to_dict()
    held = VertexIndices([0, 1, 2, 3])
    brush = CreaseBrush(inset_m=0.02, pinch=pinch, iterations=2, max_displacement_m=0.1)
    dabs = (
        BrushDab((-0.3, 0, 1), 2.8, 0.6, (0, 0, 1)),
        BrushDab((0.3, 0.2, 1), 2.8, 0.5, (0, 0, 1)),
    )
    result = actions.sculpt_stroke(
        mesh,
        BrushStrokePath(brush, dabs),
        protected_vertices=held,
        vertex_set_name="worked",
    )
    current = mesh
    for dab in dabs:
        stroke = CreaseStroke(
            seed_vertex=0,
            centre_m=dab.centre_m,
            radius_m=dab.radius_m,
            strength=dab.strength,
            iterations=2,
            max_displacement_m=0.1,
            protected_vertices=held,
            distance_mode=SurfaceDistance.EUCLIDEAN,
            plane=MeshPlane(dab.centre_m, dab.normal_m),
            inset_m=0.02,
            pinch=pinch,
        )
        current = actions.sculpt_mesh(
            current, stroke, vertex_set_name="worked"
        ).materialize()
    assert (
        current.to_dict() == result.materialize().to_dict() and mesh.to_dict() == before
    )
    assert result.materialize().vertex_set("original") == mesh.vertex_set("original")
    for i in held.indices:
        assert result.materialize().vertices[i] == mesh.vertices[i]
    assert result.to_dict()["dabs"][0]["crease_plane"]["normal"] == [0, 0, 1]


@pytest.mark.parametrize("pinch", [0, 0.2])
def test_one_dab_has_independent_plane_inset_and_tangent_pinch(actions, pinch):
    mesh = fixture()
    centre = np.array([0, 0, 1.0])
    strength = 0.5
    radius = 3
    result = actions.sculpt_stroke(
        mesh,
        BrushStrokePath(
            CreaseBrush(inset_m=0.02, pinch=pinch, max_displacement_m=1),
            (BrushDab(tuple(centre), radius, strength, (0, 0, 1)),),
        ),
    )
    p = np.array(mesh.vertices)
    d = p - centre
    t = 1 - np.linalg.norm(d, axis=1) / radius
    w = strength * t * t * (3 - 2 * t)
    tangent = d.copy()
    tangent[:, 2] = 0
    expected = p + w[:, None] * (-pinch * tangent - np.array([0, 0, 0.02]))
    np.testing.assert_allclose(
        result.materialize().vertices, expected, atol=1e-14, rtol=0
    )


def test_orientation_rotation_and_normalization(actions):
    mesh = fixture()
    angles = (30, 20, -15)
    marker = PolygonMesh(
        "orientation", "test", [(0, 0, 0), (0, 0, 1), (1, 0, 0)], [(0, 1, 2)]
    ).rotated(angles)
    n = np.array(marker.vertices[1]) - marker.vertices[0]
    brush = CreaseBrush(inset_m=0.02, pinch=0.1)
    base = (
        actions.sculpt_stroke(
            mesh, BrushStrokePath(brush, (BrushDab((0, 0, 1), 3, 0.5, (0, 0, 1)),))
        )
        .materialize()
        .rotated(angles)
    )
    result = actions.sculpt_stroke(
        mesh.rotated(angles),
        BrushStrokePath(brush, (BrushDab(tuple(n), 3, 0.5, tuple(3 * n)),)),
    ).materialize()
    np.testing.assert_allclose(result.vertices, base.vertices, atol=1e-14, rtol=0)


def test_recipe_cli_and_later_missing_orientation_fail_atomically(
    tmp_path, capsys, actions
):
    mesh = fixture()
    before = mesh.to_dict()
    brush = CreaseBrush(inset_m=0.02, pinch=0.1)
    dab = BrushDab((0, 0, 1), 3, 0.5, (0, 0, 1))
    path = BrushStrokePath(brush, (dab,))
    record = json.loads(json.dumps(path.to_dict()))
    assert BrushStrokePath.from_dict(record).to_dict() == path.to_dict()
    with pytest.raises(BrushStrokeFailed) as caught:
        actions.sculpt_stroke(
            mesh, BrushStrokePath(brush, (dab, BrushDab((0, 0, 1), 3)))
        )
    assert caught.value.dab_index == 1 and mesh.to_dict() == before
    source = tmp_path / "mesh.json"
    recipe = tmp_path / "path.json"
    source.write_text(json.dumps(before))
    recipe.write_text(json.dumps(record))
    assert (
        main(["assets", "sculpt-mesh", "--input", str(source), "--stroke", str(recipe)])
        == 0
    )
    assert (
        json.loads(capsys.readouterr().out)["dabs"][0]["stroke_type"] == "CreaseStroke"
    )


@pytest.mark.parametrize(
    "kwargs", [dict(inset_m=-1), dict(pinch=1.1), dict(pinch=float("nan"))]
)
def test_invalid_native_controls_reject(kwargs):
    with pytest.raises(ValueError):
        CreaseBrush(**kwargs)
