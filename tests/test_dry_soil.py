"""World-space material stability across camera crops."""

import numpy as np
import pytest

from waxworks.environment.dry_soil import dust


def test_mineral_crop_and_normals():
    y, x = np.mgrid[-40:40, -40:40] * 0.00001
    m = dust(x, y, 0.00001)
    crop = dust(x[::2, ::2], y[::2, ::2], 0.00001)
    assert np.array_equal(crop.height, m.height[::2, ::2])
    assert np.array_equal(crop.albedo, m.albedo[::2, ::2])
    assert np.all((m.roughness >= 0.55) & (m.roughness <= 1))
    n = m.normals(0, 0.00001)
    assert np.allclose(np.linalg.norm(n, axis=-1), 1)
    assert n[:, :, 0].std() > 0.05
    assert not dust(x, y, 0.1).height.any()
    with pytest.raises(ValueError):
        dust(x, y, 0)


def test_weathering_follows_the_coat():
    from waxworks.environment.dry_soil import weathered_coat

    rest = np.random.default_rng(4).uniform(-0.0004, 0.0004, (400, 3))
    pigment = np.full_like(rest, 0.027)
    edge = weathered_coat(rest, pigment, 0, 4e-6)
    top = weathered_coat(rest, pigment, 0.001, 4e-6)
    assert edge.albedo.mean() > top.albedo.mean()
    assert edge.roughness.mean() > top.roughness.mean()
    assert np.allclose(
        top.height[::2], weathered_coat(rest[::2], pigment[::2], 0.001, 4e-6).height
    )
    assert np.ptp(top.albedo[:, 0]) > 0.1


def test_compaction_buries_a_subset_of_grains():
    y, x = np.mgrid[:96, :96] * 0.0000125
    surfaces = [dust(x, y, 0.0000125, grain_fraction=f) for f in (0, 0.45, 1)]
    wall, ribbon, top = (s.height for s in surfaces)
    assert np.all(wall <= ribbon) and np.all(ribbon <= top)
    assert np.count_nonzero(ribbon > wall) > 100
    assert np.count_nonzero(top > ribbon) > 100
    with pytest.raises(ValueError):
        dust(x, y, 0.0000125, grain_fraction=1.1)
