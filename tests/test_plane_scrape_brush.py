"""MESH38/criterion61: explicit shared-plane paths over the existing stroke."""

import json
from threading import Event

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    BrushDab,
    BrushStrokeFailed,
    BrushStrokePath,
    MeshPlane,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PlaneScrapeBrush,
    PolygonMesh,
    ScrapeStroke,
    SurfaceDistance,
    SurfaceVertexNormal,
    VertexIndices,
)
from waxworks.mesh_preview.container_mesh import lathe


def cap_fixture(*, bumps=False, uneven=False):
    radial = np.linspace(0.57, 0.03, 19)
    if uneven:
        radial = 0.03 + 0.54 * (np.linspace(1, 0, 19) ** 1.4)
    profile = [
        (0, -0.8),
        (0.2, -0.8),
        (0.4, -0.8),
        (0.6, -0.8),
        (0.8, -0.8),
        (0.95, -0.65),
        (0.95, -0.35),
    ]
    profile += [
        (float(0.6 + 0.35 * np.sin(t)), float(-0.35 + 0.35 * np.cos(t)))
        for t in np.linspace(np.pi / 2, 0, 13)[1:]
    ]
    profile += [(float(r), 0) for r in radial] + [(0, 0)]
    mesh = PolygonMesh.from_mesh(
        lathe("owned plane and bank", "regression", profile, 48)
    )
    v = np.array(mesh.vertices)
    core = (np.linalg.norm(v[:, :2], axis=1) < 0.56) & (v[:, 2] == 0)
    if bumps:
        v[core, 2] += 0.012 * np.exp(
            -((v[core, 0] - 0.1) ** 2 + (v[core, 1] + 0.1) ** 2) / 0.04
        )
    return PolygonMesh(
        mesh.name,
        mesh.role,
        v.tolist(),
        mesh.faces,
        {
            "core": np.flatnonzero(core).tolist(),
            "bank": np.flatnonzero(v[:, 2] < 0).tolist(),
        },
    )


def dabs(scale=1):
    return tuple(
        BrushDab((x * scale, y * scale, 0), 0.65 * scale, 0.6)
        for x, y in [(0.35, 0), (0.1, -0.1), (-0.15, -0.2)]
    )


@pytest.fixture
def actions():
    return build_injector(WaxworksConfig()).inject(AssetActions)


@pytest.mark.parametrize("uneven", [False, True], ids=["regular", "uneven"])
def test_plane_is_a_fixed_point_and_bank_memberships_survive(actions, uneven):
    mesh = cap_fixture(uneven=uneven)
    before = mesh.to_dict()
    plane = MeshPlane(normal=(0, 0, 1))
    brush = PlaneScrapeBrush(
        plane=plane,
        iterations=2,
        max_displacement_m=0.04,
        front_faces_only=True,
        normal_estimation=SurfaceVertexNormal.ANGLE,
    )
    result = actions.sculpt_stroke(mesh, BrushStrokePath(brush, dabs()))
    assert result.materialize().to_dict() == before and mesh.to_dict() == before
    assert all(
        r["target_plane"] == plane.to_dict()
        and r["plane_source"] == "explicit"
        and "sampled_plane" not in r
        for r in result.to_dict()["dabs"]
    )


@pytest.mark.parametrize("uneven", [False, True], ids=["regular", "uneven"])
def test_positive_bumps_approach_one_plane_without_filling_bank(actions, uneven):
    mesh = cap_fixture(bumps=True, uneven=uneven)
    v = np.array(mesh.vertices)
    core = mesh.vertex_set("core").indices
    bank = mesh.vertex_set("bank").indices
    brush = PlaneScrapeBrush(
        plane=MeshPlane(normal=(0, 0, 1)),
        iterations=2,
        max_displacement_m=0.04,
        front_faces_only=True,
        normal_estimation=SurfaceVertexNormal.ANGLE,
    )
    out = actions.sculpt_stroke(
        mesh,
        BrushStrokePath(brush, dabs()),
        protected_vertices=VertexIndices(bank),
        vertex_set_name="planed",
    ).materialize()
    q = np.array(out.vertices)
    assert q[list(core), 2].min() >= 0 and q[list(core), 2].max() < 0.0005
    assert np.sqrt(np.mean(q[list(core), 2] ** 2)) < 0.1 * np.sqrt(
        np.mean(v[list(core), 2] ** 2)
    )
    np.testing.assert_array_equal(q[list(bank)], v[list(bank)])
    assert out.vertex_set("core") == mesh.vertex_set("core") and out.vertex_set(
        "bank"
    ) == mesh.vertex_set("bank")


def test_path_equals_explicit_strokes_and_keeps_the_plane_after_each_dab(actions):
    mesh = cap_fixture(bumps=True)
    plane = MeshPlane(normal=(0, 0, 1))
    brush = PlaneScrapeBrush(plane=plane, iterations=2, max_displacement_m=0.04)
    actual = actions.sculpt_stroke(mesh, BrushStrokePath(brush, dabs())).materialize()
    expected = mesh
    for dab in dabs():
        expected = actions.sculpt_mesh(
            expected,
            ScrapeStroke(
                seed_vertex=min(
                    range(len(expected.vertices)),
                    key=lambda i: np.linalg.norm(
                        np.array(expected.vertices[i]) - dab.centre_m
                    ),
                ),
                centre_m=dab.centre_m,
                radius_m=dab.radius_m,
                strength=dab.strength,
                iterations=2,
                max_displacement_m=0.04,
                distance_mode=SurfaceDistance.EUCLIDEAN,
                plane=plane,
            ),
        ).materialize()
    assert actual.to_dict() == expected.to_dict()


@pytest.mark.parametrize("scale,angles", [(0.1, (0, 0, 0)), (3, (20, -15, 30))])
def test_plane_and_dab_coordinates_transform_explicitly(actions, scale, angles):
    base = cap_fixture(bumps=True)
    mesh = base.scaled((scale, scale, scale)).rotated(angles)
    marker = PolygonMesh(
        "frame", "fixture", [(0, 0, 0), (0, 0, 1), (1, 0, 0)], [(0, 1, 2)]
    ).rotated(angles)
    origin = np.array(marker.vertices[0])
    normal = np.array(marker.vertices[1]) - origin
    points = PolygonMesh(
        "centres", "fixture", [d.centre_m for d in dabs(scale)], [(0, 1, 2)]
    ).rotated(angles)
    path = BrushStrokePath(
        PlaneScrapeBrush(
            plane=MeshPlane(point_m=origin, normal=normal),
            iterations=2,
            max_displacement_m=0.04 * scale,
        ),
        [BrushDab(c, 0.65 * scale, 0.6) for c in points.vertices],
    )
    out = actions.sculpt_stroke(mesh, path).materialize()
    depth = (np.array(out.vertices) - origin) @ normal
    core = mesh.vertex_set("core").indices
    assert (
        depth[list(core)].min() > -1e-13 * scale
        and depth[list(core)].max() < 0.0005 * scale
    )


def test_recipe_captures_plane_inputs_and_rejects_conflicting_orientation(actions):
    point = [0, 0, 0]
    normal = [0, 0, 1]
    plane = MeshPlane(point, normal)
    brush = PlaneScrapeBrush(plane=plane)
    point[2] = 10
    normal[0] = 1
    path = BrushStrokePath(brush, dabs())
    encoded = json.loads(json.dumps(path.to_dict()))
    decoded = BrushStrokePath.from_dict(encoded)
    encoded["brush"]["parameters"]["plane"]["point_m"][2] = 9
    assert decoded.brush.plane == plane and plane.point_m == (0, 0, 0)
    assert decoded.to_dict() == path.to_dict()
    equivalent = BrushStrokePath(
        brush, [BrushDab((0, 0, 0), 1, 0.6, (0, 0, 7))]
    )
    assert actions.sculpt_stroke(cap_fixture(), equivalent).materialize().vertices
    with pytest.raises(BrushStrokeFailed, match="orientation conflicts"):
        actions.sculpt_stroke(
            cap_fixture(),
            BrushStrokePath(brush, [BrushDab((0, 0, 0), 1, 0.6, (1, 0, 0))]),
        )
    with pytest.raises(ValueError, match="MeshPlane"):
        PlaneScrapeBrush(plane={})


def test_later_failure_and_cancellation_accept_no_partial_result(actions):
    mesh = cap_fixture(bumps=True)
    before = mesh.to_dict()
    path = BrushStrokePath(
        PlaneScrapeBrush(plane=MeshPlane(normal=(0, 0, 1))),
        [dabs()[0], BrushDab((100, 0, 0), 0.1)],
    )
    with pytest.raises(BrushStrokeFailed) as error:
        actions.sculpt_stroke(mesh, path)
    assert error.value.dab_index == 1 and mesh.to_dict() == before
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        actions.sculpt_stroke(mesh, path, budget=MeshTopologyBudget(cancellation=event))
    assert mesh.to_dict() == before


def test_cli_replays_fixed_plane_path_through_existing_action(tmp_path, capsys):
    mesh = cap_fixture(bumps=True)
    path = BrushStrokePath(
        PlaneScrapeBrush(
            plane=MeshPlane(normal=(0, 0, 1)), iterations=2, max_displacement_m=0.04
        ),
        dabs(),
    )
    source = tmp_path / "mesh.json"
    recipe = tmp_path / "path.json"
    source.write_text(json.dumps(mesh.to_dict()))
    recipe.write_text(json.dumps(path.to_dict()))
    assert (
        main(["assets", "sculpt-mesh", "--input", str(source), "--stroke", str(recipe)])
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    assert len(result["dabs"]) == 3 and all(
        r["plane_source"] == "explicit" for r in result["dabs"]
    )
