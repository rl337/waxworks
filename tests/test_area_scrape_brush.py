"""MESH38/criterion61: scoped active-dab Scrape response, offline vendor fixtures."""

import json
import math
import struct
from pathlib import Path

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    AreaScrapeBrush,
    BrushDab,
    BrushStrokePath,
    PolygonMesh,
    ScrapeBrush,
    ScrapeStroke,
    SurfaceStroke,
    VertexIndices,
)

REFERENCE = json.loads(
    (Path(__file__).parent / "fixtures/area-scrape-response.json").read_text()
)


def slab(bump=True, n=65):
    def f32(x):
        return struct.unpack("f", struct.pack("f", x))[0]

    v = []
    for bottom in [False, True]:
        for j in range(n):
            for i in range(n):
                x = -2 + 4 * i / (n - 1)
                y = -2 + 4 * j / (n - 1)
                z = (
                    -0.3
                    if bottom
                    else 0.12 * math.exp(-(x * x + y * y) / 0.45**2)
                    if bump
                    else 0.0
                )
                v.append([f32(x), f32(y), f32(z)])
    f = []
    for layer in [0, 1]:
        for j in range(n - 1):
            for i in range(n - 1):
                a = layer * n * n + j * n + i
                q = [a, a + 1, a + 1 + n, a + n]
                if layer:
                    q = q[::-1]
                f.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])
    rim = [
        *range(n),
        *(j * n + n - 1 for j in range(1, n)),
        *(n * (n - 1) + i for i in range(n - 2, -1, -1)),
        *(j * n for j in range(n - 2, 0, -1)),
    ]
    for a, b in zip(rim, rim[1:] + rim[:1]):
        f.extend([[b, a, a + n * n], [b, a + n * n, b + n * n]])
    held = [
        i for i, p in enumerate(v) if i >= n * n or max(abs(p[0]), abs(p[1])) >= 1.75
    ]
    return PolygonMesh(
        "original slab", "regression", v, f, {"held": held, "centre": [n * n // 2]}
    )


@pytest.fixture
def actions():
    return build_injector(WaxworksConfig()).inject(AssetActions)


@pytest.mark.parametrize("case", REFERENCE["cases"], ids=lambda r: r["id"])
def test_measured_reference_active_prefixes(actions, case):
    mesh = slab(case["id"] != "flat-0344")
    before = mesh.to_dict()
    expected = np.array(mesh.vertices)
    for i, p in case["changed"].items():
        expected[int(i)] = p
    brush = AreaScrapeBrush(max_displacement_m=1.0, falloff_samples=REFERENCE["curve"])
    path = BrushStrokePath(
        brush,
        tuple(
            BrushDab(p, 1.0, case["strength"], (0, 0, 1)) for p in case["events"][1:]
        ),
    )
    result = actions.sculpt_stroke(
        mesh, path, protected_vertices=mesh.vertex_set("held"), vertex_set_name="planed"
    )
    q = result.materialize()
    error = np.linalg.norm(np.array(q.vertices) - expected, axis=1)
    assert error.max() <= REFERENCE["maximum_coordinate_error_m"]
    assert mesh.to_dict() == before and tuple(map(tuple, q.faces)) == tuple(
        map(tuple, mesh.faces)
    )
    assert all(q.vertex_sets[k] == v for k, v in mesh.vertex_sets.items())
    assert all(
        tuple(q.vertices[i]) == tuple(mesh.vertices[i])
        for i in mesh.vertex_set("held").indices
    )
    assert all(
        r["effective_strength"] == pytest.approx(case["strength"] ** 2)
        for r in result.to_dict()["dabs"]
    )
    assert BrushStrokePath.from_dict(path.to_dict()).to_dict() == path.to_dict()


def test_plane_sampling_and_overlap_are_observable(actions):
    mesh = slab(False, 17)
    dab = BrushDab((0.1, 0, 0.1), 1.0, 0.6, (0, 0, 1))
    brush = AreaScrapeBrush(overlap_factor=0.2, max_displacement_m=1.0)
    stroke, r = brush._stroke(mesh, dab, VertexIndices(()), lambda: None)
    # Flat source plane; height of sample centre is pulled toward cursor by
    # cubic distance weighting, not a face-area centroid or cursor projection.
    p = np.array(mesh.vertices)
    d = np.linalg.norm(p - np.array(dab.centre_m), axis=1)
    ids = (p[:, 2] == 0) & (d <= 0.5)
    u = 1 - d[ids] / 0.5
    w = u * u * (3 - 2 * u)
    target = np.mean(
        np.array(dab.centre_m) + (p[ids] - dab.centre_m) * (1 - w[:, None]), axis=0
    )
    np.testing.assert_allclose(stroke.plane.point_m, target, atol=1e-13, rtol=0)
    np.testing.assert_allclose(stroke.plane.normal, (0, 0, 1), atol=1e-13)
    assert stroke.centre_m == stroke.plane.point_m and stroke.strength == pytest.approx(
        0.6**2 * 0.6
    )
    assert r["cursor_centre_m"] == list(dab.centre_m)
    assert r["sampling_source"] == "gesture-original"


def test_original_sampling_and_accumulation_are_distinct(actions):
    mesh = slab(True, 33)
    dabs = tuple(
        BrushDab(p, 1.0, 0.7, (0, 0, 1)) for p in [(0, 0, 0.12), (0.25, 0, 0.088)]
    )
    fixed = actions.sculpt_stroke(
        mesh, BrushStrokePath(AreaScrapeBrush(max_displacement_m=1.0), dabs)
    )
    current = actions.sculpt_stroke(
        mesh,
        BrushStrokePath(AreaScrapeBrush(max_displacement_m=1.0, accumulate=True), dabs),
    )
    assert fixed.materialize().vertices != current.materialize().vertices
    assert current.to_dict()["dabs"][1]["sampling_source"] == "current-dab"


@pytest.mark.parametrize(
    "parameters",
    [
        {"iterations": 2},
        {"front_faces_only": True},
        {"overlap_factor": -1},
        {"normal_radius_factor": 0},
        {"area_radius_factor": float("nan")},
        {"falloff_samples": [1, -1]},
    ],
)
def test_unsupported_settings_reject(parameters):
    with pytest.raises(ValueError):
        AreaScrapeBrush(**parameters)


def test_nonfacing_and_empty_samples_reject():
    mesh = slab(False, 17)
    brush = AreaScrapeBrush()
    for p, n in [((0, 0, 0), (0, 0, -1)), ((0, 0, 3), (0, 0, 1))]:
        with pytest.raises(ValueError):
            brush._stroke(
                mesh, BrushDab(p, 0.1, 0.5, n), VertexIndices(()), lambda: None
            )


def test_sampled_stroke_roundtrip_and_legacy_recipe():
    legacy = ScrapeStroke(
        seed_vertex=0,
        radius_m=1,
        plane=__import__("waxworks.mesh", fromlist=["MeshPlane"]).MeshPlane(
            normal=(0, 0, 1)
        ),
    )
    assert "falloff_samples" not in legacy.to_dict()["parameters"]
    sampled = __import__("dataclasses").replace(legacy, falloff_samples=[1, 0.3, 0])
    assert SurfaceStroke.from_dict(sampled.to_dict()).to_dict() == sampled.to_dict()
    assert sampled._radial_weight(0.25) == pytest.approx(0.65)
    assert (
        "AreaScrape"
        not in BrushStrokePath(ScrapeBrush(), (BrushDab((0, 0, 0), 1),)).to_dict()[
            "brush"
        ]["type"]
    )


def held_out_cases():
    import gzip

    return json.loads(
        gzip.decompress(
            (
                Path(__file__).parent / "fixtures/area-scrape-held-out.json.gz"
            ).read_bytes()
        )
    )


@pytest.mark.parametrize(
    "row",
    held_out_cases()["cases"],
    ids=lambda r: r["spec"]["id"] + "-" + str(r["prefix"]),
)
def test_held_out_tilted_scaled_asymmetric_reference(actions, row):
    spec = row["spec"]
    mesh = PolygonMesh(**spec["input"])
    expected = np.array(mesh.vertices)
    for i, p in row["changed"].items():
        expected[int(i)] = p
    if row["prefix"] == 1:
        # A positioning event does not enter the active native path.
        q = mesh
    else:
        path = BrushStrokePath(
            AreaScrapeBrush(max_displacement_m=1.0, falloff_samples=REFERENCE["curve"]),
            tuple(
                BrushDab(p, spec["radius_m"], spec["strength"], spec["view_normal"])
                for p in spec["events"][1:]
            ),
        )
        q = actions.sculpt_stroke(
            mesh, path, protected_vertices=mesh.vertex_set("held")
        ).materialize()
    assert (
        np.linalg.norm(np.array(q.vertices) - expected, axis=1).max()
        <= held_out_cases()["tolerance_m"]
    )
    assert all(mesh.vertex_set(k) == q.vertex_set(k) for k in mesh.vertex_set_names())


def test_application_cli_uses_the_same_area_scrape_recipe(actions, tmp_path, capsys):
    from waxworks.cli import main

    mesh = slab(True, 17)
    path = BrushStrokePath(
        AreaScrapeBrush(max_displacement_m=0.1),
        (BrushDab((0, 0, 0.12), 1, 0.5, (0, 0, 1)),),
    )
    source = tmp_path / "source.json"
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
                "planed",
            ]
        )
        == 0
    )
    result = json.loads(capsys.readouterr().out)
    expected = actions.sculpt_stroke(mesh, path, vertex_set_name="planed").to_dict()
    assert result["mesh"] == expected["mesh"]
    assert result["dabs"][0]["effective_strength"] == 0.25


def test_accumulation_samples_actual_capped_current_geometry(actions):
    mesh = slab(True, 17)
    dabs = (
        BrushDab((0, 0, 0.12), 1, 0.8, (0, 0, 1)),
        BrushDab((0.25, 0, 0.08), 1, 0.8, (0, 0, 1)),
    )
    brush = AreaScrapeBrush(max_displacement_m=0.0001, accumulate=True)
    first = actions.sculpt_stroke(
        mesh, BrushStrokePath(brush, (dabs[0],))
    ).materialize()
    _, sampled = brush._stroke(first, dabs[1], VertexIndices(()), lambda: None)
    full = actions.sculpt_stroke(mesh, BrushStrokePath(brush, dabs)).to_dict()
    assert full["dabs"][1]["sampled_plane"] == sampled["sampled_plane"]
    assert (
        max(math.dist(a, b) for a, b in zip(mesh.vertices, first.vertices))
        <= 0.000100000001
    )


def test_reference_mismatch_and_cancellation_do_not_publish_a_result(actions):
    from threading import Event

    from waxworks.mesh import MeshTopologyBudget, MeshTopologyStopped

    mesh = slab(False, 17)
    before = mesh.to_dict()
    other = slab(False, 17)
    other.faces = list(reversed(other.faces))
    brush = AreaScrapeBrush()
    dab = BrushDab((0, 0, 0), 1, 0.5, (0, 0, 1))
    with pytest.raises(ValueError, match="ordering"):
        brush._stroke_from_reference(mesh, other, dab, VertexIndices(()), lambda: None)
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        actions.sculpt_stroke(
            mesh,
            BrushStrokePath(brush, (dab,)),
            budget=MeshTopologyBudget(cancellation=event),
        )
    assert mesh.to_dict() == before
