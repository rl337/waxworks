"""Guard focus framing, independent of Metal availability."""

import pytest


def test_emergence_headroom(monkeypatch):
    from pathlib import Path

    np = pytest.importorskip("numpy")
    pytest.importorskip("imageio_ffmpeg")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from soil_macro import FPS, N, camera, seedling

    for i in range(N):
        t = i / FPS
        c = camera(t)
        forward = np.array([-0.22, 1, -c["tilt"]])
        forward /= np.linalg.norm(forward)
        right = np.cross(forward, [0, 0, 1])
        right /= np.linalg.norm(right)
        up = np.cross(right, forward)
        points = np.vstack([m.vertices for m in seedling(t)]) - [
            c["target_x"],
            0,
            c["target_z"],
        ]
        projected = points @ up * c["distance"] / (points @ forward + c["distance"])
        assert projected.max() * 16 / 9 / c["span"] < 0.45, i


def test_macro_rejects_invalid_budget_before_dispatch():
    from waxworks.rendering.metal_motion import MetalMotionProbe

    renderer = object.__new__(MetalMotionProbe)
    with pytest.raises(ValueError, match="budget"):
        renderer.render_macro(
            None,
            b"",
            1280,
            720,
            samples=0,
            target_x=0,
            target_z=0,
            distance=0.01,
            tilt=0.2,
            aperture=0.001,
            span=0.01,
        )


def test_composite_soil_has_stable_attachment_and_palette(monkeypatch):
    from pathlib import Path

    np = pytest.importorskip("numpy")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from soil_litter import litter

    centres = np.array([[0, 0, 0], [1, 0, 0]], float)
    offsets = np.random.default_rng(5).normal(size=(2, 20, 3, 3)) * 0.15
    ids, triangles, rgb, counts = litter(centres, offsets)
    assert set(counts) == {"leaf", "root", "twig", "sand", "pebble"}
    assert len(ids) == len(triangles) == len(rgb)
    assert np.isfinite(triangles).all() and np.isfinite(rgb).all()
    assert set(ids) == {0, 1}
    displaced = centres.copy()
    displaced[1, 1] += 0.2
    delta = (triangles + displaced[ids, None, :]) - (triangles + centres[ids, None, :])
    assert np.allclose(delta[ids == 1], [0, 0.2, 0])
    assert not delta[ids == 0].any()


def test_soil_surface_origins_follow_supports(monkeypatch):
    from pathlib import Path

    np = pytest.importorskip("numpy")
    pytest.importorskip("imageio_ffmpeg")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from soil_macro import surface_records

    centres = np.array([[1.0, 2.0, 3.0], [4.0, 5.0, 6.0]])
    records = surface_records(centres, 44, [1, 0], 3)
    assert records.shape == (93, 4) and records.nbytes == 93 * 16
    assert not records[:3].any()
    assert np.all(records[3:23, 3] < 0)
    assert np.all(records[23:47, 3] > 0)
    assert np.allclose(records[-2:, :3], centres[::-1] * 0.001)
    centres[1, 1] += 0.25
    moved = surface_records(centres, 44, [1, 0], 3)
    assert np.array_equal(moved[:47], records[:47])
    assert np.allclose((moved - records)[47:-1], [0, 0.00025, 0, 0])
    assert np.array_equal(moved[-1], records[-1])


def test_rounded_grains_share_edge_positions_and_normals(monkeypatch):
    from pathlib import Path

    np = pytest.importorskip("numpy")
    pytest.importorskip("imageio_ffmpeg")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from soil_macro import soil
    from soil_rounding import refine

    _, offsets, _ = soil(np.array([0.2, 0.23]))
    triangles, normals, parent = refine(
        np.array([[0.0, 0, 0], [8.0, 0, 0]]), offsets[:2]
    )
    assert np.array_equal(np.bincount(parent), [16] * 44 + [4] * 44)
    assert normals.dtype == np.int8 and normals.shape == triangles.shape
    assert np.allclose(np.linalg.norm(normals.astype(float), axis=-1), 127, atol=1)
    for start, end, vertices in [(0, 320, 162), (320, 384, 34)]:
        points = triangles[start:end].reshape(-1, 3)
        unique, ids = np.unique(points, axis=0, return_inverse=True)
        assert len(unique) == vertices
        directions = normals[start:end].reshape(-1, 3)
        assert len(np.unique(np.column_stack((points, directions)), axis=0)) == vertices
        faces = ids.reshape(-1, 3)
        edges = np.sort(
            np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1
        )
        assert np.all(np.unique(edges, axis=0, return_counts=True)[1] == 2)


def test_river_stone_is_flat_smooth_and_rescaled(monkeypatch):
    from pathlib import Path

    np = pytest.importorskip("numpy")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from soil_litter import river_pebble

    from waxworks.environment.river_stones import pebble

    mesh, family = pebble(16, 0.001, level=4)
    assert family == "flat"
    points, normals = river_pebble(16, 0.61, np.zeros(3), *np.eye(3))
    assert len(points) == len(mesh.triangles) == 5120
    assert np.ptp(points[:, :, 0]) == pytest.approx(0.61)
    assert np.max(np.abs(points[:, :, 2])) < 0.16
    assert np.allclose(np.linalg.norm(normals.astype(float), axis=-1), 127, atol=1)
    assert len(
        np.unique(np.concatenate((points, normals), axis=2).reshape(-1, 6), axis=0)
    ) == len(mesh.vertices)


def test_soil_links_resist_slip_and_break_permanently(monkeypatch):
    from pathlib import Path

    np = pytest.importorskip("numpy")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from soil_bonds import Bonds

    p = np.array([[0.0, 0.0, 0.0], [0.4, 0.0, 0.0], [0.0, 0.0, -1.0]])
    bonds = Bonds("crust", p, np.full(3, 0.2))
    assert len(bonds.active) == 1
    p[1, 1] = 0.05
    bonds.solve(p)
    assert 0 < p[0, 1] < p[1, 1] < 0.05
    p[1, 1] = 0.3
    bonds.solve(p)
    assert not bonds.active.any()
    p[1, 1] = 0.04
    before = p.copy()
    bonds.solve(p)
    assert np.array_equal(before, p)


def test_soil_comparison_starts_from_identical_settled_positions(monkeypatch):
    from pathlib import Path

    np = pytest.importorskip("numpy")
    pytest.importorskip("imageio_ffmpeg")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import soil_macro

    monkeypatch.setattr(soil_macro, "N", 3)
    dry, r = soil_macro.simulate("dry")
    default_stats = {}
    default, _ = soil_macro.simulate(stats=default_stats)
    assert default_stats["treatment"] == "damp"
    for treatment in ("damp", "crust"):
        stats = {}
        track, radii = soil_macro.simulate(treatment, stats)
        assert np.array_equal(track[0], dry[0])
        assert np.array_equal(radii, r)
        assert stats["links"] > 0
        if treatment == "damp":
            assert np.array_equal(default, track)
            assert default_stats == stats
        assert np.isfinite(track).all()
