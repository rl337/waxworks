"""Contact, scale, attribution of colour and conserved quantities in Reed Bed 2.2."""

from dataclasses import asdict, replace

import numpy as np
import pytest

from scripts.reed_runoff import fork_history, swelling
from scripts.soil_litter import LitterDetail, grain_diameter, litter
from waxworks.actions import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.environment import pimpernel_fruit as fruit
from waxworks.environment import spring_draba as draba
from waxworks.environment.california_poppy import Poppy
from waxworks.environment.grassland import Grassland
from waxworks.environment.pollen import basket_fraction
from waxworks.environment.storm import StormCell


def test_cleft_and_release_preserve_non_target_parts():
    def sample(t, **params):
        return {
            name: tri
            for name, tri, *_ in fruit.reproductive(
                1, t, np.zeros(12), detail=fruit.BloomDetail(**params)
            )
        }

    a, b = sample(5, cleft=0), sample(5, cleft=0.45)
    assert len([k for k in a if "anther" in k]) == 5
    for key in a:
        assert np.array_equal(a[key], b[key]) == ("anther" not in key)
    for t in (19.55, 19.8):
        a, b = sample(t), sample(t, release_delay=0.5)
        assert np.array_equal(a["seed-0"], b["seed-0"]) == (t < fruit.RELEASE)
        np.testing.assert_array_equal(a["bud1-lid"], b["bud1-lid"])
    with pytest.raises(ValueError):
        fruit.BloomDetail(release_delay=-0.2)


def test_draba_width_and_trichome_support():
    assert 2.3 < 2 * draba.half_width(draba.U).max() <= 2.5
    grid = np.zeros((33, 25, 3))

    def hairs(spread):
        return draba.leaf_hairs(0, grid, 1, *np.eye(3)[:2], 0, 0, fork_spread=spread)[
            1
        ].reshape(3, -1, 3, 3)

    a, b = hairs(0.25), hairs(0.95)
    np.testing.assert_array_equal(a[0], b[0])
    np.testing.assert_array_equal(a[1:, :, :2], b[1:, :, :2])
    assert not np.array_equal(a[1:, :, 2], b[1:, :, 2])


def test_poppy_folds_recompute_foot_support():
    plant = Poppy.sample(1)
    flat, folded = [replace(plant, pleat=v).landing_sites(0.1) for v in (0, 1.5)]
    np.testing.assert_allclose(flat[:, :2], folded[:, :2])
    assert np.isfinite(folded).all() and not np.array_equal(flat[:, 2], folded[:, 2])


def test_packed_load_conservation_and_guards():
    for fill in np.linspace(0, 1, 11):
        for balance in (-1, -0.5, 0, 0.5, 1):
            pair = [basket_fraction(fill, balance, s) for s in (-1, 1)]
            assert sum(pair) == pytest.approx(2 * fill)
            assert 0 <= min(pair) <= max(pair) <= 1
    assets = build_injector(WaxworksConfig()).inject(AssetActions)

    def parts(**values):
        return {obj.name: obj for obj in assets.bumblebee(density=0.2, **values).mesh()}

    a, b = parts(), parts(thorax_pile=1.4, pollen_moisture=1, pollen_packing=1)
    for key in a:
        if key.endswith("/pollen") or key == "thorax/pile":
            assert not np.array_equal(a[key].triangles, b[key].triangles)
        else:
            np.testing.assert_array_equal(a[key].triangles, b[key].triangles)
    assert "hind-1/pollen" not in parts(pollen_balance=1)


def test_wash_keeps_shelf_and_mass():
    land = Grassland()
    axis, _, net = fork_history(land)
    z = swelling(land)
    assert z.max() > 0 and not z.flags.writeable
    x, y = np.meshgrid(axis, axis)
    assert not z[np.hypot(x, y) <= 5].any()
    assert abs(net.sum()) < 1e-12


def test_litter_decay_does_not_reseed_or_move_sand():
    xy = np.mgrid[-6:7, -4:8].reshape(2, -1).T
    centres = np.column_stack((xy, np.zeros(len(xy))))
    offsets = np.zeros((len(xy), 20, 3, 3))

    def study(**params):
        return litter(centres, offsets, detail=LitterDetail(**params))

    owner, a, col, counts = study(decay=0)
    n = 4 * counts["sand"]
    _, b, _, after = study(decay=1)
    assert len(b) < len(a) and counts == after
    wet, c, tint, _ = study(decay=0, wetness=1)
    np.testing.assert_array_equal(owner, wet)
    np.testing.assert_array_equal(a, c)
    np.testing.assert_array_equal(a[:n], b[:n])
    assert (tint[:n] < col[:n]).all()
    np.testing.assert_array_equal(tint[n:], col[n:])
    grains = a[:n].reshape(-1, 4, 3, 3)
    diam = grain_diameter(np.concatenate((grains[:, 0], grains[:, 1, 2:]), axis=1))
    assert diam.min() < 0.0625 < diam.max()


def test_storm_block_keeps_legacy_order_and_default_density():
    from waxworks.environment.storm import StormOpening

    cell = StormOpening().initial
    fields = asdict(cell)
    assert len(fields) == 27 and list(fields)[-2:] == ["mist_density", "dust_density"]
    assert StormCell.from_json(cell.to_json()) == cell
    with pytest.raises(ValueError):
        replace(cell, dust_density=-1)
