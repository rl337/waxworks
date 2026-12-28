"""Blocking checks in world space, independent of the inspection renderer."""

import numpy as np

from scripts.bee_route import (
    CUP,
    DURATION,
    FPS,
    UP,
    Route,
    clock,
    cup,
    normalize,
    second,
)
from waxworks.environment.flower_load import LIFT, TOUCH


def test_two_landings_and_recovery():
    route = Route()
    assert clock(5) == route.first.touch
    assert clock(10) == route.first.lift
    assert second(16) == TOUCH and second(21.2) == LIFT
    assert route.first.displacement(clock(7)) * 1000 > 40
    assert 3 < CUP[2] - cup(18)[2] < 6
    assert cup(16.45)[2] < cup(18)[2]
    assert np.allclose(cup(25), CUP)
    for t in (7.5, 18):
        pose, _, _ = route.worker(t, 0)
        assert pose.spread < 0.25
        assert pose.feet is not None


def test_chase_then_rise_without_following_second_departure():
    route = Route()
    eyes = []
    for i in range(2 * FPS, DURATION * FPS):
        t = i / FPS
        _, rotation, origin = route.worker(t, 0)
        center = origin + 5.5 * rotation[2]
        eye, target = route.camera(t, center)
        forward = normalize(target - eye)
        right = normalize(np.cross(forward, UP))
        ray = center - eye
        assert ray @ forward > 0
        xy = (
            1.12 * (np.array([right, np.cross(right, forward)]) @ ray) / (ray @ forward)
        )
        assert np.all(abs(xy) < [0.5, 0.28125])
        if t >= 21.2:
            eyes.append(eye)
    eyes = np.asarray(eyes)
    assert np.allclose(eyes[:, :2], eyes[0, :2])
    assert np.all(np.diff(eyes[:, 2]) >= -1e-6)
    assert np.isclose(eyes[-1, 2] - eyes[0, 2], 139)


def test_poppy_takeover_comes_from_behind_and_deflects_resident(monkeypatch):
    from pathlib import Path

    import pytest

    pytest.importorskip("cv2")
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bench_bee_patch import BUMP, Patch, frame

    board = Patch.__new__(Patch)
    Route.__init__(board, density=0)

    def centre(worker):
        _, rotation, origin = worker
        return origin + 5.5 * rotation[2]

    delta = centre(board.challenger(44.5, 0)) - centre(board.worker(44.5, 0))
    assert delta[0] < -20 and delta[1] > 15

    def shell(worker, name):
        pose, rotation, origin = worker
        part = next(p for p in board.bee.mesh(pose) if p.name == name)
        return part.triangles.reshape(-1, 3) * 1000 @ rotation + origin

    def clearance(t):
        body = shell(board.worker(t, 0), "abdomen")[::3]
        head = shell(board.challenger(t, 0), "head")[::3]
        axis = head.mean(0) - body.mean(0)
        axis /= np.linalg.norm(axis)
        return (head @ axis).min() - (body @ axis).max()

    assert clearance(BUMP - 0.08) > 8
    assert 0 < clearance(1073 / 24) < 1.4
    assert clearance(BUMP + 0.16) > 5
    assert centre(board.worker(44.96, 0))[1] < frame(1, 44.96)[0][-1, 1] - 15
    assert board.worker(45.4, 0)[0].spread > 0.8
    assert board.challenger(45.7, 0)[0].spread < 0.25


def test_pollen_gathering_keeps_rear_claws_planted():
    route = Route(density=0)
    feet = []
    sweeps = []
    for t in np.linspace(17.2, 20, 48):
        pose, r, origin = route.worker(t, 0)
        path, tilt = route.stem.frame(t, CUP)
        claws = np.array(pose.feet)*1000 + [.12, 0, -.086]
        feet.append((claws @ r + origin - path[-1]) @ tilt.T)
        sweeps.append(pose.antenna_sweep)
    travel = np.ptp(feet, axis=0)
    assert travel[[2, 5]].max() < 1e-6
    assert travel[[0, 3]].max() > .5
    assert np.ptp(sweeps) > 1


def test_workers_visit_distinct_open_poppies(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bee_foraging import routes
    from bench_bee_patch import Patch
    from bench_bee_sequence import field

    layout = field(Patch.clearings)[2]
    workers = routes(layout, Patch.clearings)
    sites = set()
    assert len(workers) > 1
    for worker in workers:
        assert len(worker.stops) > 2
        for stop in worker.stops:
            assert stop.site not in sites
            sites.add(stop.site)
            np.testing.assert_allclose(stop.tip, layout[0][stop.site]+layout[1][stop.site])
