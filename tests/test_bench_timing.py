"""Storm-to-flower study continuity at the actual review cadence."""

import numpy as np

from scripts.bench_timing import camera, clock, exposure, spring, stage
from waxworks.environment.storm import StormOpening


def test_week_and_panorama():
    opening = StormOpening()
    times = np.arange(38 * 24, 120 * 24) / 24
    days = np.array([clock(t) for t in times])
    assert np.all(np.diff(days) >= 0)
    assert np.isclose(clock(90) - clock(80), 2)
    sun = np.array([opening.solar.direction(opening.initial, d * 86400) for d in days])
    nights = sun[:, 2] < 0
    for a, b, count in [(38, 74, 7), (80, 90, 2)]:
        window = nights[(times >= a) & (times < b)]
        assert np.sum(~window[:-1] & window[1:]) == count
    light = np.array([exposure(t, r)[0] for t, r in zip(times, sun)])
    assert abs(np.diff(light)).max() < 0.09
    winter = light[(times >= 92) & (times <= 106)]
    assert np.ptp(winter) < 0.11
    assert min(light[times >= 119]) > 0.9


def test_camera_and_growth_cues():
    assert stage(46) == 0 and stage(74) == 15
    assert spring(108) < 7 and spring(119) > 9
    focus = np.array([-19, 69, 55])
    views = [camera(t, focus) for t in np.arange(38 * 24, 120 * 24) / 24]
    distances = np.array([v[1] for v in views])
    assert distances.min() > 3
    assert np.max(np.abs(np.diff(np.log(distances)))) < 0.06
    assert np.allclose(views[-1][0], focus)
    assert np.allclose(views[-1][1:], views[-24][1:])


def test_storm_tilt_is_a_single_pivot():
    eyes = []
    for t in np.linspace(38, 40.4, 59):
        target, d, tilt, yaw, f = camera(t)
        assert yaw == 0
        eyes.append(target - d * np.array([0, np.cos(tilt), -np.sin(tilt)]))
    assert np.allclose(eyes, eyes[0])
    # Top ray clears the source image and its ground feather before translation.
    angle = tilt - camera(38)[2]
    assert f * np.tan(angle - np.arctan(9 / 32 / f)) > 9 / 32 + 23 / 576


def test_sun_waits_until_the_camera_clears_the_pools():
    o = StormOpening()
    times = np.arange(38 * 24, 43 * 24 + 1) / 24
    rays = np.array([o.solar.direction(o.initial, clock(t) * 86400) for t in times])
    assert np.allclose(rays, rays[0])
    assert rays[0, 2] > 0
    assert o.solar.direction(o.initial, clock(45) * 86400)[2] < 0
