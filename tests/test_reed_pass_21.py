"""Reed Bed parameter ranges, attachment and independent optical controls."""

from pathlib import Path

import numpy as np
import pytest

from scripts.bench_seed import coat_pattern
from scripts.reed_bow_review import primary_ray, ray_edges
from scripts.storm_cuda import bow_table
from waxworks.environment.pimpernel_fruit import (
    BloomDetail,
    abscission_pose,
    reproductive,
)


def test_drop_chords_and_dispersion():
    b = np.linspace(0, 0.999, 1024)
    for index in (1.331, 1.335, 1.341):
        points, rays = primary_ray(b, index)
        for vector in (*points, *rays):
            np.testing.assert_allclose(np.linalg.norm(vector, axis=1), 1, atol=1e-10)
        for point, ray, n in zip(points, rays, (index, index, 1)):
            np.testing.assert_allclose(
                n * abs(point[:, 0] * ray[:, 1] - point[:, 1] * ray[:, 0]),
                b,
                atol=1e-10,
            )
    peaks = (bow_table().argmax(0) + 0.5) * 0.025
    assert np.all(np.diff(peaks) < 0)
    np.testing.assert_allclose(peaks, ray_edges(), atol=0.3)


def test_coat_lips_remain_periodic():
    for bands, repeats in [(12, 20), (18, 30), (24, 40)]:
        for step in (1, 2, 4):
            halves = [
                coat_pattern(
                    56 * step + 1, 44 * step + 1, sign, bands=bands, around=repeats
                )
                for sign in (-1, 1)
            ]
            for left, right in zip(*halves):
                np.testing.assert_allclose(
                    left[:, [0, -1]], right[:, [0, -1]], atol=1e-11
                )


def test_bloom_dimensions_preserve_pigment_and_cache_identity():
    thin, thick = BloomDetail(tip_ratio=0.3), BloomDetail(tip_ratio=1)
    a, b = [
        dict(
            (name, (tri, rgb))
            for name, tri, rgb, *_ in reproductive(1, 5, None, detail=detail)
        )
        for detail in (thin, thick)
    ]
    for name in a:
        if "filament" in name:
            assert not np.array_equal(a[name][0], b[name][0])
        else:
            np.testing.assert_array_equal(a[name][0], b[name][0])
        np.testing.assert_array_equal(a[name][1], b[name][1])
    assert abscission_pose(1, thin) is not abscission_pose(1, thick)
    with pytest.raises(ValueError):
        BloomDetail(hair_spacing=2)


def test_shutter_only_affects_flight(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from PIL import Image
    from storm_study import fall_speed, foreground_rain

    np.testing.assert_allclose(fall_speed([1, 2, 3]), [4.03, 6.49, 8.06])
    pool = np.ones((200, 576), "f")
    frame = Image.new("RGB", (576, 324))
    plan = {4: [(300, 280, 0.8, True, 1.3)]}

    def count(i, shutter, scale):
        return np.count_nonzero(
            np.asarray(
                foreground_rain(
                    frame, plan, i, pool, shutter=shutter, diameter_scale=scale
                )
            )
        )

    assert count(3, 0.21, 1) < count(3, 0.84, 1)
    assert count(4, 0.21, 1) == count(4, 0.84, 1)
    assert count(5, 0.42, 0.5) < count(5, 0.42, 1.5)


def test_crack_closure_depends_on_clay_content():
    from waxworks.environment.grassland import Grassland

    x = np.linspace(-0.004, 0.004, 501)
    land = Grassland()
    dry, _ = land.fracture(x, 0)
    damp, _ = land.fracture(x, 0, moisture=1, clay_fraction=0.65)
    sand, _ = land.fracture(x, 0, moisture=1, clay_fraction=0)
    assert damp.max() < min(sand.max(), dry.max())
    # Even without clay, lip erosion slightly lowers the bank crest.
    assert sand.max() == pytest.approx(dry.max(), abs=2e-6)
    assert abs(damp.min()) < abs(dry.min())
    assert (damp > 0.001).sum() < (dry > 0.001).sum()
