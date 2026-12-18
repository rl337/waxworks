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


def test_camera_returns_to_open_pimpernel_for_first_visit():
    from scripts.bench_timing import scarlet_stage
    from waxworks.environment.pimpernel_fruit import flower_frame

    assert scarlet_stage(74) == 0 and 22.8 < scarlet_stage(85) < 24
    assert np.allclose([scarlet_stage(t) for t in (108, 117, 128)], [24, 29, 29])
    path, _, _, normal = flower_frame(1, scarlet_stage(128) - 24)
    landing = path[-1] + normal * 0.65
    draba = np.array([-12, 0, 50])
    poses = [camera(t, draba, landing) for t in np.arange(120 * 24, 128 * 24 + 1) / 24]
    assert np.allclose(poses[0][0], draba)
    assert np.allclose(poses[-1][0], landing)
    assert np.max(np.linalg.norm(np.diff([p[0] for p in poses], axis=0), axis=1)) < 1
    assert max(p[1] for p in poses) > poses[0][1] > poses[-1][1]
    assert np.allclose(
        [np.r_[p[0], p[1:]] for p in poses[-13:]], np.r_[landing, poses[-1][1:]]
    )


def test_moonset_eases_without_shifting_the_day_cycle():
    centre = 88.52
    times = np.linspace(centre - 1.41, centre + 1.41, 2821)
    days = np.array([clock(t) for t in times])
    speed = np.diff(days) / np.diff(times)
    assert 0.03 < speed.min() < 0.04
    assert speed.max() < 0.32
    for t in (centre - 1.4, centre, centre + 1.4):
        assert np.isclose(clock(t), 7.86 + (t - 80) * 0.2)
    assert np.allclose(speed[[0, -1]], 0.2)


def test_opening_rays_stay_on_the_sunward_side():
    opening = StormOpening()
    # The dot product is affine over the image plane. Check its worst corner.
    for t in np.linspace(0, opening.duration, opening.duration * 24 * 4 + 1):
        x, y, z = opening.solar.direction(opening.initial, t * opening.rate)
        assert y - 0.81 * abs(x) + min(-0.28 * z, 0.72 * z) * 0.91125 > 0


def test_shared_moon_and_delayed_adaptation():
    from scripts.bench_timing import night_lighting

    opening = StormOpening()

    def sample(frame):
        t = frame / 24
        raw = opening.solar.direction(opening.initial, clock(t) * 86400)
        _, key = exposure(t, raw)
        return night_lighting(t, opening, raw, key)

    # Random seeks and reverse playback should produce identical gains.
    for dip, midnight, dawn in [(1820, 1845, 1885), (2079, 2098, 2136)]:
        direction, gain = sample(midnight)
        assert gain[2] > gain[1] > gain[0]
        assert gain[1] > 1.5 * sample(dip)[1][1]
        assert sample(dawn)[1][1] > gain[1]
        assert np.allclose(
            direction,
            opening.solar.full_moon(opening.initial, clock(midnight / 24) * 86400)[0],
        )
        assert np.array_equal(sample(midnight)[1], gain)

    for f in (42 * 24, 92 * 24, 99 * 24, 106 * 24, 120 * 24):
        assert np.array_equal(sample(f)[1], np.ones(3))
    gains = np.array([sample(frame)[1] for frame in range(43 * 24, 120 * 24)])
    assert np.max(np.abs(np.diff(np.log2(gains), axis=0))) < 0.20


def test_daylight_palette_tracks_weather_and_full_cycle():
    from scripts.bench_timing import sky_palette

    assert np.isclose(clock(90) - clock(85), 1)
    dusk, gold = sky_palette(0.8, 0.04)
    noon, horizon = sky_palette(1, 0.79)
    night, _ = sky_palette(0, -0.8)
    assert np.allclose(dusk, (np.array([98, 151, 203]) / 255) ** (1 / 0.455))
    assert np.all(dusk > night)
    assert gold[0] > gold[2] and horizon[2] > horizon[0]
    assert noon[2] > dusk[2]
    assert np.allclose(sky_palette(0.73, -0.8, 1), sky_palette(0.73, 0.8, 1))
