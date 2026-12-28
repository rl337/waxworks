"""Physical regressions from Reed Bed shape and behaviour review."""

from pathlib import Path

import numpy as np
import pytest

from scripts.reed_lens import lens_sigma
from scripts.reed_runoff import fork_history, spill
from scripts.storm_cuda import frame_bytes
from waxworks.environment.grassland import Grassland


@pytest.fixture
def board(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))


def test_saddle_is_a_threshold_and_transport_is_conservative():
    bed = np.array([[0.0, 1.0, 0.0, 8.0, 0.0]])
    loose = np.array([[0.5, 0.0, 0.0, 0.0, 0.0]])
    for pulse in (0.0, 0.8, 1.0, 2.5):
        rain = np.array([[pulse, 0.0, 0.0, 0.0, 0.0]])
        water, fines = spill(bed, rain, loose, 60)
        assert water.sum() == pytest.approx(pulse)
        assert fines.sum() == pytest.approx(0.5)
        assert min(water.min(), fines.min()) >= 0
        assert water[0, -1] == fines[0, -1] == 0
        assert (water[0, 2] > 0) == (pulse > 1)
        assert (fines[0, 2] > 0) == (pulse > 1)
        _, settled = spill(bed, rain * 0, fines)
        np.testing.assert_array_equal(settled, fines)


def test_fork_retains_water_and_sorts_fines():
    axis, water, change = fork_history(Grassland())
    k = len(axis) // 2
    assert water[k, k] > water.mean()
    assert change.min() < 0 < change.max()
    assert change.sum() == pytest.approx(0, abs=1e-9)
    assert water.mean() == pytest.approx(0.32)


def test_lod_scalar_and_depth_map_agree():
    assert (
        lens_sigma(100.0, 90.0, 100.0) == lens_sigma(np.array([100.0]), 90.0, 100.0)[0]
    )


def test_uhd_rainbow_plane_has_its_own_output_bytes():
    for uhd, pixels in [(False, 576 * 324), (True, 3840 * 2160)]:
        assert (
            frame_bytes(True, True, uhd) - frame_bytes(False, True, uhd) == 3 * pixels
        )


def test_return_follows_triangles_on_both_sides_of_diagonal(board):
    from reed_return import ground_height

    x, y = np.meshgrid(np.arange(3), np.arange(3))
    bed = np.dstack((x, y, np.zeros_like(x))).astype(float)
    bed[1, 1, 2] = 2
    actual = ground_height(bed, np.array([[0.25, 0.25], [0.75, 0.75], [1, 1]]))
    np.testing.assert_allclose(actual, [0, 1, 2])


def test_hair_load_follows_the_pose(board):
    from bench_bee_sequence import loose_pollen

    pile = np.random.default_rng(7).normal(size=(600, 3, 3))
    offset = [1, 3, -4]
    dust = loose_pollen(pile, 19)
    np.testing.assert_allclose(loose_pollen(pile + offset, 19), dust + offset)
    assert len(dust) == 144 * 8


def test_return_preserves_fork_but_leaves_the_seed_shelf_clear():
    from scripts.reed_runoff import return_channel

    land = Grassland()
    x, y = np.meshgrid(np.linspace(-14, 14, 161), np.linspace(7, 11, 9))
    original, _ = land.fracture(x / 1000, y / 1000)
    cut, delta = return_channel(land, x, y)
    # Infill changes width and depth. Require both branch centrelines to
    # remain within one sample of the original on each cross-section.
    for branch in (x < 2, x >= 2):

        def centerline(relief):
            weights = np.maximum(relief, 0) * branch
            assert np.all(weights.sum(axis=1) > 0)
            return (weights * x).sum(axis=1) / weights.sum(axis=1)

        np.testing.assert_allclose(
            centerline(cut), centerline(original), atol=x[0, 1] - x[0, 0]
        )
    assert cut.max() < original.max() * 1000
    assert delta.max() > 0
    center, _ = return_channel(land, x * 0, y * 0)
    assert not center.any()


def test_precipitation_redistribution_preserves_seek_history(board):
    from storm_study import routed_rain

    basin = np.array([[0.9, 0.1, 0.8]], "f")
    rain = np.array([[1.6, 0, 0]], "f")
    initial = rain.copy()
    routed = routed_rain(rain, basin)
    np.testing.assert_array_equal(initial, rain)
    np.testing.assert_array_equal(routed, routed_rain(rain, basin))
    assert routed.sum() == pytest.approx(rain.sum())
    assert routed[0, 2] > 0


def test_landmark_sheds_water_and_redirects_fines():
    from dataclasses import replace

    land = Grassland()
    axis, water, delta = fork_history(land)
    _, control, base = fork_history(replace(land, stone=(0.20, 0.20, 0.015, 0.010)))
    x, y = np.meshgrid(axis, axis)
    r = ((x - 24) / 15) ** 2 + ((y - 9) / 10) ** 2
    assert water[r < 1].mean() < control[r < 1].mean()
    assert (delta - base)[(r > 1) & (r < 1.25)].max() > 0
    np.testing.assert_allclose(delta[x < -12], base[x < -12])
