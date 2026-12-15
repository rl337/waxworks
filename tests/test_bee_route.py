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
