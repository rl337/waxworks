from collections import Counter

import numpy as np

from waxworks.environment.california_poppy import Peduncle, Poppy


def test_poppy_development():
    p = Poppy.sample(1)
    assert p == Poppy.sample(1) and p != Poppy.sample(2)

    def count(day):
        parts = list(p.plant(day))
        assert all(np.isfinite(part.triangles).all() for part in parts)
        return Counter(part.name for part in parts)

    assert not count(4)
    assert count(9)["cotyledon lobe"] == 4
    assert count(50)["leaf"] and not count(50)["cotyledon"]
    assert count(p.bloom_day - 3)["calyptra"]
    assert count(p.bloom_day + 8)["petal"] == 4
    flower = Counter(o.name for o in p.flower())
    assert flower["petal"] == 4 and flower["anther"] == 2 * p.stamens
    assert flower["stigma"] == 4 and not flower["calyptra"]

    def width(light):
        return np.ptp(
            np.concatenate(
                [o.triangles for o in p.flower(1, light) if o.name == "petal"]
            )[..., 0]
        )

    assert width(1) > 3 * width(0)
    fruit = Counter(o.name for o in p.flower(30.2))
    assert fruit["valve"] == 2 and fruit["seed"] and not fruit["petal"]


def test_poppy_stem_dip_and_recovery():
    tip = np.array([0.0, 0.0, 128.0])

    def dip(stem):
        rest = stem.frame(15, tip)[0]
        path, tilt = stem.frame(20, tip)
        np.testing.assert_allclose(rest[0], path[0])
        np.testing.assert_allclose(
            np.linalg.norm(np.diff(path, axis=0), axis=1).sum(), stem.length_mm
        )
        np.testing.assert_allclose(stem.frame(26, tip)[0], rest, atol=0.001)
        np.testing.assert_allclose(
            (rest[-1] - rest[-2]) @ tilt, path[-1] - path[-2], atol=0.004
        )
        return tip[2] - path[-1, 2]

    assert dip(Peduncle(85)) < dip(Peduncle()) < dip(Peduncle(170))
    assert dip(Peduncle(radius_mm=1.5)) < dip(Peduncle())
    assert abs(dip(Peduncle(lean=0, eccentricity_mm=0))) < 1e-6


def test_overlapping_flowers_share_a_broad_crown():
    for seed, flowers in [(1, 4), (3, 3)]:
        plant = Poppy.sample(seed)
        parts = list(plant.plant(plant.bloom_day + 3))
        counts = Counter(o.name for o in parts)
        assert counts["petal"] == 4 * flowers
        assert counts["stem"] == 1 and counts["branch"] == 5
        assert counts["calyptra"] >= 1
        leaves = np.concatenate([o.triangles for o in parts if o.name == "leaf"])
        assert np.ptp(leaves[..., 0]) > 180
