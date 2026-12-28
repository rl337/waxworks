"""Moving surfaces, silhouette reconstruction and shared mineral optics."""

import ctypes as ct
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

import numpy as np
import pytest

from scripts.reed_lens import defocus
from scripts.reed_metrics import measure_objects
from waxworks.rendering.macro_surface import SurfaceFootprint


def test_bending_and_tracking_use_corresponding_material_locations():
    eye = np.array([0.0, 0.0, 8.0])
    view = SimpleNamespace(
        front=(0, 0, -1),
        right=(1, 0, 0),
        up=(0, 1, 0),
        f=800,
        w=800,
        h=450,
        focus=8,
        pupil=0.1,
    )
    start = np.array([[-1.0, 0, 0], [0, 0, 0], [1, 0, 0]])

    def read():
        return SurfaceFootprint.project(start, eye, view, 1).density

    assert read() == 100
    view.motion_pair = (start, start + [[0, -0.3, 0], [0, 0, 0], [0, 0.3, 0]])
    assert read() < 20
    view.motion_pair = (start, start + [0.5, 0, 0])
    assert read() < 10
    view.shutter_pose = (
        eye + [0.5, 0, 0],
        np.array([0.5, 0, 0]),
        np.array(view.up),
        1.0,
    )
    assert read() == pytest.approx(100)
    view.motion_pair = (start, start[:1])
    with pytest.raises(ValueError):
        read()


def test_costs_are_scoped_and_thread_safe():
    board = SimpleNamespace(object_costs=None)
    with measure_objects(board) as profile, ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                lambda i: board.object_costs.record(
                    "seed", perf_counter(), 4, 256, i % 2
                ),
                range(20),
            )
        )
    assert board.object_costs is None
    row = profile.snapshot()["seed"]
    assert (row["calls"], row["macro_calls"], row["triangles"]) == (20, 10, 80)
    assert row["bytes_submitted"] == 5120 and row["largest_batch_bytes"] == 256


@pytest.fixture(scope="module")
def variants():
    with pytest.MonkeyPatch.context() as patch:
        patch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
        from bench_take import native

        return native(), native(growth=True), native(coverage=True)


def test_blurred_silhouette_has_partial_coverage_and_preserves_focus(variants):
    depth = np.full((51, 99), 140.0, "f")
    depth[:, :49] = 50
    rgb = np.zeros((51, 99, 3), "f")
    rgb[:, :49] = 1
    original = rgb.copy()
    results = [defocus(n, rgb, depth, 100, 850) for n in variants]
    for result in results:
        assert 0.5 < result[25, 48, 0] < 1 and 0 < result[25, 49, 0] < 0.5
        np.testing.assert_allclose(result[25, 48:50, 0].sum(), 1, atol=2e-6)
        np.testing.assert_allclose(result, results[0], atol=1e-6, rtol=0)
    np.testing.assert_array_equal(rgb, original)
    depth[:, 49:] = 100
    np.testing.assert_allclose(
        defocus(variants[0], rgb, depth, 100, 850), rgb, atol=1e-6
    )


def test_mineral_scatter_matches_reference_across_raster_variants(variants):
    # Compare against a double-precision reference in linear light.
    angles, thickness, clarity, exposure = np.meshgrid(
        np.linspace(-1, 1, 17),
        [0.01, 0.04, 0.2, 0.6, 2],
        [0, 0.3, 1],
        [0, 0.5, 1],
        indexing="ij",
    )
    expected = (
        clarity
        * exposure
        * np.exp(-thickness / 0.105)
        * (
            0.48 * (np.clip((angles + 0.38) / 1.38, 0, 1) - np.maximum(angles, 0))
            + 0.78 * np.maximum(-angles, 0)
        )
    )
    for variant in variants:
        fn = variant.mineral_scatter
        fn.argtypes = [ct.c_float] * 4
        fn.restype = ct.c_float
        actual = np.vectorize(fn)(angles, thickness, clarity, exposure)
        np.testing.assert_allclose(actual, expected, atol=2e-6, rtol=0)
        assert actual[0, 0, -1, -1] > actual[0, -1, -1, -1] > 0
        assert not actual[:, :, 0, :].any() and not actual[:, :, :, 0].any()


def test_primary_bow_tracks_stationary_ray_and_spectral_order():
    from scripts.storm_cuda import bow_table

    # At minimum deviation, cos(i) / (n cos(r)) = 1/2.
    n = np.array([1.331, 1.335, 1.341])
    impact = np.sqrt((4 - n**2) / 3)
    edge = np.degrees(4 * np.arcsin(impact / n) - 2 * np.arcsin(impact))
    table = bow_table()
    peaks = (table.argmax(axis=0) + 0.5) * 50 / len(table)
    assert np.isfinite(table).all() and table.min() >= 0
    assert peaks[0] > peaks[1] > peaks[2]
    np.testing.assert_allclose(peaks, edge, atol=0.25)


def test_organic_litter_tracks_clods_without_duplicating_stones(monkeypatch):

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from soil_litter import litter

    xy = np.mgrid[-6:7, -4:8].reshape(2, -1).T
    centers = np.column_stack((xy, np.zeros(len(xy))))
    offsets = np.zeros((len(xy), 20, 3, 3))
    owners, points, colors, counts = litter(centers, offsets, organic_only=True)
    assert set(counts) == {"leaf", "root", "twig"}
    assert points.shape == (len(owners), 3, 3)
    assert colors.shape == (len(owners), 3)
    assert np.isfinite(points).all()
    assert 0 <= owners.min() <= owners.max() < len(centers)
    # A rigid displacement of the bed must not be applied twice.
    shift = np.array([0, 0, 0.1])
    moved, local, _, _ = litter(centers + shift, offsets, organic_only=True)
    np.testing.assert_array_equal(owners, moved)
    np.testing.assert_allclose(local, points, atol=1e-12)


def test_wet_crown_spreads_then_breaks_up(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from PIL import Image, ImageDraw
    from storm_study import impact_sheet

    def footprint(age, film):
        im = Image.new("RGBA", (200, 200))
        impact_sheet(ImageDraw.Draw(im), 100, 100, 12, age, 0.75, film)
        alpha = np.asarray(im)[..., 3]
        return np.ptp(np.nonzero(alpha)[1]), alpha.sum()

    widths, coverage = zip(*(footprint(age, 1.0) for age in range(4)))
    assert widths[0] < widths[1] < widths[2]
    assert coverage[3] < coverage[1]
    assert footprint(1, 0.5)[0] > widths[1]
