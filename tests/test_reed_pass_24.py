"""Pass 2.4. Storm water and illumination on the continuous take."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from scripts.reed_runoff import patch_rain, recede, return_channel, storm_fork, swelling
from waxworks.environment.grassland import Grassland
from waxworks.environment.storm import StormOpening


@pytest.fixture
def weather(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import storm_study

    return storm_study


def test_recession_drains_the_lips_first_and_accounts_for_loss():
    basin = np.array([0, 0.5, 1])
    previous = np.full(3, 4.0)
    for seconds in np.linspace(32, 41, 37):
        free, stored, lost = recede(np.full(3, 4.0), 0.1, basin, seconds)
        np.testing.assert_allclose(free + stored + lost, 4.1)
        assert np.all((free >= 0) & (free <= previous))
        assert np.all(np.diff(free) >= 0)
        assert np.all(lost >= 0)
        previous = free
    assert not free.any() and stored.min() >= 0.75
    assert recede(4, 0.1, 0, 35)[0] < recede(4, 0.1, 1, 35)[0]


def test_wide_pool_recedes_without_erasing_the_silt(weather):
    basin = np.array([[0.1, 0.45, 1]], "f")
    rain = np.array([[4, 2, 3]], "f")
    early = weather.rain_partition(rain, basin, seconds=32)
    late = weather.rain_partition(rain, basin, seconds=38)
    assert early[0].min() > 0 and not late[0].any()
    assert np.all(late[1] > early[1])
    assert early[2].min() < 0 < early[2].max()
    np.testing.assert_array_equal(early[2], late[2])
    np.testing.assert_array_equal(
        early[0], weather.rain_partition(rain, basin, seconds=32)[0]
    )


def test_seed_catchment_responds_to_same_storm_and_return():
    opening = StormOpening()
    dry = replace(opening, initial=replace(opening.initial, rain=0))
    land = Grassland()
    assert not patch_rain(dry).any()
    for layer in storm_fork(land, dry)[1:]:
        assert not layer.any()
    grid, retained, silt = storm_fork(land, opening)
    assert not retained.flags.writeable and retained.min() > 0
    assert abs(silt.sum()) < 1e-10 and silt.min() < 0 < silt.max()
    x, y = np.meshgrid(grid[100:275:8], grid[100:275:8])
    _, returned = return_channel(land, x, y, opening)
    np.testing.assert_allclose(returned, silt[100:275:8, 100:275:8])
    assert not swelling(land, opening)[np.hypot(*np.meshgrid(grid, grid)) <= 5].any()


def test_channel_shadow_depends_on_distance_height_and_side(weather):
    ridge = [(2, np.array([0, 0, 0.4, 0, 0]))]

    def visibility(*sources):
        return weather.channel_visibility(0, 1, 0, sources, ridge)

    assert visibility((0, 3, 0.1)) == 0
    assert visibility((0, 3, 0.1), (0, 3, 1)) == 0.5
    assert visibility((0, 1.5, 0.1)) == 1
    assert visibility((0, 1, 0.1)) == 1
    assert visibility((2.4, 3, 0.1)) == 1
