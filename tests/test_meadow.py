"""Deterministic gusts and establishment in the opening field."""

import numpy as np

from waxworks.environment.airflow import Airflow, Gust
from waxworks.environment.grassland import Grassland


def test_gust_path_advects_and_turns():
    gust = Gust(2, 4, 100, 4, 0.63, 0.2, (24, 36, 21), 7, 1)
    assert gust.sample(2) is None and gust.sample(6) is None
    states = [gust.sample(t) for t in (2.5, 4, 5.5)]
    assert np.all(np.diff([pos[0] for pos, _, _ in states]) > 0)
    assert states[0][1][1] < 0 < states[1][1][1]
    assert states[0][2] < states[1][2] > states[2][2]


def test_air_volume_replay_and_locality():
    wind = Airflow(246)
    a = wind.grid(104)
    b = wind.grid(104.2)
    assert np.array_equal(a, wind.grid(104))
    assert not np.array_equal(a, b)
    assert np.all(a[..., 0] >= 0)
    assert a[..., 1].min() < 0 < a[..., 1].max()
    assert np.any(a[:, 0] != a[:, 1])
    assert np.any(a[..., 0] == 0)


def test_establishment_and_richness():
    g = Grassland()
    sites = [p for i in (-1, 0) for p in g.plants(i, 0)]
    featured = next(p for p in sites if p.identity == "-1/0/1137")
    assert featured.species == "draba"
    assert len(sites) > 7000
    assert 0.52 < np.mean([p.species in ("draba", "pimpernel") for p in sites]) < 0.58
    data = np.array([(p.fertility, p.emergence_day, p.scale) for p in sites])
    poor, _, _, rich = np.array_split(data[data[:, 0].argsort()], 4)
    assert rich[:, 1].mean() + 1 < poor[:, 1].mean()
    assert rich[:, 2].mean() > poor[:, 2].mean()
    assert np.ptp(data[:, 1]) > 4.5
    assert np.all((data[:, 1] > 0) & (data[:, 1] < 7))


def test_basin_retention():
    g = Grassland()
    x, y = np.mgrid[-2:2:0.04, -2:2:0.04]
    water, _ = g.habitat(x, y)
    pool = g.basin(x, y, water)
    fertility = g.fertility(x, y)
    assert np.all((fertility >= 0) & (fertility <= 1))
    assert fertility[pool > 0.8].mean() > fertility[pool < 0.2].mean() + 0.15
