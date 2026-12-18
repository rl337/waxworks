"""Absolute screen-time cues for the storm-to-flowering study."""

import numpy as np

from waxworks.environment.pimpernel import ramp


def normalize(x):
    return np.asarray(x) / np.linalg.norm(x)


def clock(t):
    if t <= 38:
        return t * 40 / 86400
    sunset = 38 * 40 / 86400
    if t <= 43:
        return sunset
    if t < 46:
        # Hold the damp surface grade through the first accelerated night.
        u = t - 43
        return (
            sunset
            + 0.06 * (u - 0.25 + 0.25 * max(0, 1 - 2 * u) ** 2)
            + 0.295 * max(0, u - 2) ** 2
        )
    if t <= 92:
        # Slow the shared sky and illumination through the ridge crossing.
        # The offset and its first two derivatives vanish at both joins.
        x = t - 88.52
        if abs(x) < 1.4:
            t -= 0.83 * x * (1 - (x / 1.4) ** 2) ** 3
        return np.interp(
            t, [46, 74, 80, 90, 92], [sunset + 0.46, 6.86, 7.86, 9.86, 10.12]
        )
    return 10.12 + 130 * ramp(t, 92, 106) + 1.75 * ramp(t, 106, 119)


def integrated_daylight(t):
    """Blend out individual nights during the accelerated seasonal passage."""
    return ramp(t, 89.5, 92) * (1 - ramp(t, 106, 108))


def night_lighting(t, opening, raw, key):
    """Return the shared light direction and linear RGB camera gain.

    Sample a fixed window of solar time so seeking or distributing shutter
    samples never changes adaptation. The moon is opposite the authored sun.
    """
    weight = ramp(t, 43, 44) * (1 - integrated_daylight(t)) * (1 - ramp(t, 118, 119))
    if not weight:
        return key, np.ones(3)
    z = raw[2]
    moon = ramp(-z, 0, 0.62) * weight
    if moon:
        direction = normalize([-raw[0], -raw[1], max(0.12, -z)])
        key = normalize((1 - moon) * key + moon * direction)
    # Remember the darkest recent sky until dawn takes over. A single
    # delayed sample would darken the ridge again just before sunrise.
    earliest = 106 if t > 106 else 38
    past = min(
        opening.solar.direction(opening.initial, clock(max(earliest, t - lag)) * 86400)[2]
        for lag in (0.5, 1.0, 1.5)
    )
    darkness = 0.5 - 0.5 * np.tanh((z + 0.065) * 3.1)
    recovery = 0.88 * ramp(-past, 0, 0.78) * darkness
    stops = weight * (0.35 - 2.35 * darkness + recovery)
    # Boost the cool key separately from the broadband exposure adjustment.
    gain = 2**stops * (1 + moon * np.array([0.26, 0.41, 0.65]))
    return key, gain


def exposure(t, raw):
    integrated = integrated_daylight(t)
    # Extend civil twilight over a few extra frames on the broad reveal.
    slope = 3.35 - 1.08 * ramp(t, 72, 78)
    day = (1 - integrated) * (
        0.5 + 0.5 * np.tanh((raw[2] + 0.06) * slope)
    ) + integrated * (0.73 + 0.052 * np.sin(t * 1.5))
    sun = normalize([raw[0] * 0.65 - 0.35, raw[1] * 0.56 + 0.14, 0.65 + 0.36 * raw[2]])
    return day, normalize(
        (1 - integrated) * sun + integrated * np.array([-0.54, 0.23, 0.81])
    )


def sky_palette(day, altitude, seasonal=0.0):
    """Linear zenith and horizon for the growth camera and visiting bees.

    Match the storm renderer's painted clear sky at low sun. Dissolve the
    daily colour cycle into stable daylight during accelerated growth.
    """
    noon = ramp(altitude, 0.04, 0.68)
    noon += seasonal * (1 - noon)
    daylight = ramp(day, 0.06, 0.80)
    twilight = 4 * day * (1 - day)
    blue = (np.array([98, 151, 203]) / 255) ** (1 / 0.455)
    gold = (np.array([246, 196, 133]) / 255) ** (1 / 0.455)
    zenith = blue + noon * (np.array([0.09, 0.30, 0.73]) - blue)
    horizon = gold + noon * (np.array([0.58, 0.72, 0.86]) - gold)
    horizon += twilight * np.array([0.08, -0.12, 0.03])
    night = np.array([0.030, 0.089, 0.205])
    low = np.array([0.16, 0.186, 0.218])
    return night + daylight * (zenith - night), low + daylight * (horizon - low)


def stage(t):
    return np.interp(t, [46, 52, 58, 64, 74], [0, 3, 7, 10, 15])


def spring(t):
    return np.interp(t, [90, 100, 108, 119, 128], [1, 4.55, 6.9, 9.7, 9.85])


def scarlet_stage(t):
    # The same seedling continues through branching, bud formation and anthesis.
    if t < 85:
        return 23.4 * ramp(t, 74, 85)
    return 23.4 + 0.6 * ramp(t, 85, 108) + 5 * ramp(t, 108, 117)


def camera(t, flower=None, visitor_target=None):
    # Hold the optical centre until even the last foreground row clears.
    # Ease in and out of a constant log-distance speed.
    u = np.clip(t - 40.4, 0, 6.2)
    zoom = (min(u, 1) ** 2 / 2 + max(0, u - 1) - max(0, u - 5.2) ** 2 / 2) / 5.2
    rise = 0.64 * ramp(t, 54, 60) + 0.36 * ramp(t, 63, 71)
    dist = 3250 * np.exp(np.log(3.85 / 3250) * zoom + np.log(12.5 / 3.85) * rise)
    pitch = np.deg2rad(
        -11 + 39 * ramp(t, 38, 40.4) + 31 * ramp(t, 40.4, 45.4) - 37 * ramp(t, 49, 64)
    )
    yaw = -0.32 * ramp(t, 40.4, 46) + 0.64 * ramp(t, 50, 74)
    target = np.array([-0.26 + 0.32 * rise, -0.08, 0.4 + 2.46 * rise])
    if t < 40.4:
        # The seed lies on the centre ray at the end of the tilt.
        finish = np.deg2rad(28)
        target += dist * np.array(
            [0, np.cos(pitch) - np.cos(finish), np.sin(finish) - np.sin(pitch)]
        )
    lift = ramp(t, 85, 90.5)
    if 74 < t < 90.5:
        # Follow the shoot and then the first near-side axillary bud in mm.
        age = scarlet_stage(t)
        track = ramp(age, 0, 16)
        bud = ramp(age, 16.8, 22.8)
        aim = np.array([12.9, 8.0, 28.6]) + bud * np.array([9.6, -1.3, 5.6])
        target += (aim - target) * track * (1 - lift)
        dist *= np.exp((np.log(2.3) * ramp(age, 0, 12) - np.log(1.65) * bud) * (1 - lift))
    dist *= np.exp(np.log(3400 / 12.5) * lift)
    pitch -= np.deg2rad(20) * lift
    yaw += -0.78 * ramp(t, 85, 91) + 0.94 * ramp(t, 91, 96)
    target[2] += 0.22 * dist * lift
    if t > 94:
        dip = ramp(t, 94, 106)
        close = ramp(t, 104, 116)
        dist *= np.exp(np.log(78 / 3400) * dip + np.log(18.5 / 78) * close)
        pitch += 0.32 * dip + 0.56 * close
        yaw -= 0.86 * ramp(t, 94, 117)
        target = target * (1 - dip) + flower * dip
    focal = 0.87
    if t > 120:
        depart = ramp(t, 120, 123.7)
        travel = ramp(t, 121, 125.3)
        approach = ramp(t, 123.7, 126.7)
        target = target * (1 - travel) + visitor_target * travel
        # Settle over the corolla before leaving the growth camera. Keep the
        # background outside both views during the coordinate-system change.
        dist += 69.1 * depart
        dist *= np.exp(np.log(8.0 / 87.6) * approach)
        pitch += 0.36 * depart - 0.49 * approach
        yaw += 1.10 * ramp(t, 123.7, 126.7)
        focal += 0.65 * approach
    return target, dist, pitch, yaw, focal
