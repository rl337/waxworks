"""Carrier changes on the lead visit and shoulder wash."""

from pathlib import Path

import numpy as np

from scripts.bee_route import Route
from scripts.reed_groom import stroke
from scripts.reed_runoff import SplashGrain, shoulder_wash
from waxworks.environment.grassland import Grassland


def test_brush_contacts_without_releasing_hind_feet(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bench_bee_sequence import loose_pollen

    route = Route(density=2)
    bee = route.bee
    ids = set()
    for t in (11, 9, 7.875, 8.125, 8.375, 7.5):
        pose, _, _ = route.worker(t, 0)
        moved, transfer = stroke(bee, pose, t, loose_pollen)
        if t == 7.5:
            assert moved == pose and transfer is None
            continue
        assert moved.feet[:4] == pose.feet[:4] and moved.feet[5] == pose.feet[5]
        index, center = transfer
        ids.add(index)
        parts = {p.name: p.triangles * 1000 for p in bee.mesh(moved)}
        if t <= 8.375:
            brush = parts["middle1/tarsus0"].reshape(-1, 3)
            assert np.linalg.norm(brush - center, axis=1).min() < 1e-8
        if t == 7.875:
            dust = loose_pollen(parts["thorax/pile"], 291)
            np.testing.assert_allclose(dust.reshape(-1, 24, 3)[index].mean(0), center)
        if t >= 8.375:
            basket = parts["hind1/pollen"].reshape(-1, 3)
            assert np.linalg.norm(basket - center, axis=1).min() < 1e-8
    assert len(ids) == 1


def test_shoulder_impact_and_dry_control(monkeypatch):
    land = Grassland()
    (_, water, dry), none = shoulder_wash(land, 0)
    assert none is None and not water.any() and not dry.any()
    (axis, _, net), grain = shoulder_wash(land)
    assert abs(net.sum()) < 1e-12
    assert net[grain.source] < 0 < net[grain.path[-1]]
    assert len(grain.path) > 1
    assert (abs(np.diff(grain.path, axis=0)).sum(1) == 1).all()
    end = grain.position(axis, 71)
    assert grain.position(axis, 27.01)[2] > 0
    assert grain.position(axis, 26) == (7.5, 9, 0)
    assert end == grain.position(axis, 47) == grain.position(axis, 221)
    monkeypatch.setattr(SplashGrain, "depth", 8 * SplashGrain.depth)
    (_, _, net), coarse = shoulder_wash(land)
    assert len(coarse.path) == 1 and abs(net.sum()) < 1e-12
