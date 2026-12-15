"""Single-worker blocking in millimetres and screen seconds for Reed Bed."""

from math import cos, pi, sin

import numpy as np

from waxworks.actions.assets import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.environment.bumblebee import unit as normalize
from waxworks.environment.california_poppy import Peduncle
from waxworks.environment.flower_load import LIFT, TOUCH, ArchedVisit, FlowerLoad, yaw
from waxworks.environment.pimpernel import ramp

STEM = Peduncle()
CUP = np.array([465.0, 53.0, 128.0])
UP = np.array([0.0, 0.0, 1.0])
DURATION = 30
FPS = 24


def mix(a, b, u):
    return a + (b - a) * u


def cup(t):
    return STEM.frame(t, CUP)[0][-1]


def clock(t):
    return float(
        np.interp(
            t,
            [0, 1, 5, 6.2, 9.2, 10, 11, 12],
            [0, 0.18, 3.25, 4.45, 6.26, 6.85, 7.65, 9],
        )
    )


def second(t):
    return float(
        np.interp(
            t,
            [14, 15.5, 16, 16.5, 20.6, 21.2, 22.6],
            [0, 0.75, TOUCH, 1.75, 3.12, LIFT, 5.12],
        )
    )


class Route:
    def __init__(self, stem=STEM, *, density=0.32):
        self.stem = stem
        self.first = ArchedVisit()
        self.next = FlowerLoad()
        assets = build_injector(WaxworksConfig()).inject(AssetActions)
        self.bee = assets.bumblebee(
            length_m=0.016, density=density, pollen=0.28, seed=41
        )

    def worker(self, t, phase):
        if t <= 11:
            pose, rotation, offset = self.first.placement(clock(t), self.bee, phase)
            return pose, rotation, offset * 1000
        # Offset from the pollen platform follows its recoil until release.
        u = second(t)
        pose, rotation, origin = self.next.local_pose(
            u, self.bee, phase, 1, working_curl=0.53
        )
        path, tilt = self.stem.frame(min(t, 21.2), CUP)
        rotation = rotation @ tilt
        point = path[-1] + (origin * 1000 + UP * 4.55) @ tilt
        if t < 16:
            q = 16 - t
            point += np.array(
                [-13 * q * q, 4 * q * sin(q * 3), 12 * ramp(q, 0, 0.52) + 6 * q]
            )
            if t < 15:
                _, rot, start = self.first.placement(7.65, self.bee, phase)
                a = (t - 11) / 4
                blend = ramp(a, 0, 1)
                start = start * 1000 + np.array([83, -5, 27]) * (t - 11)
                point = (
                    mix(start, point, blend)
                    + np.array([0, 34 * sin(2 * pi * a), 14 * sin(3 * pi * a)])
                    * sin(pi * a) ** 2
                )
                rotation = rotation @ yaw(0.43 * sin(3 * pi * a) * sin(pi * a))
                if t < 11.42:
                    # Blend both flight attitudes around the thorax.
                    f = ramp(t, 11, 11.42)
                    x = normalize(mix(rot[0], rotation[0], f))
                    z = normalize(np.cross(x, mix(rot[1], rotation[1], f)))
                    rotation = np.stack((x, np.cross(z, x), z))
        if t > 21.2:
            d = t - 21.2
            flight = d * ramp(d, 0, 1.3)
            point += np.array(
                [
                    57 * flight,
                    108 * flight,
                    31 * ramp(d, 0, 1.25)
                    + 17 * sin(d * 2) * ramp(d, 1, 2)
                    + 6 * flight,
                ]
            )
            rotation = rotation @ yaw(1.13 * ramp(d, 0, 1.25))
        return pose, rotation, point

    def camera(self, t, bee):
        flower = self.first.frame(clock(t))[0][-1] * 1000
        approach = ramp(t, 0.66, 1.97)
        target = mix(flower, (flower + bee) / 2, approach)
        # Lead the swing and ease back into a close view for pollen collection.
        swing = ramp(t, 3.75, 5.02) * (1 - ramp(t, 5.95, 7.6))
        target = mix(target, np.array([15.0, 0, 50.0]), swing)
        target = mix(target, bee, ramp(t, 9.4, 10.52))
        target = mix(
            target, (bee + self.stem.frame(t, CUP)[0][-1]) * 0.5, ramp(t, 14.55, 16)
        )
        target = mix(
            target, CUP + [0, 0, 4], ramp(t, 15.65, 16) * (1 - ramp(t, 16.6, 17.6))
        )
        reveal = ramp(t, 22, 29.7)
        target = mix(
            target, self.stem.frame(21.2, CUP)[0][-1] + [0, 0, 9], ramp(t, 20.5, 21.2)
        )
        span = 33 + 47 * ramp(t, 0, 1) - 42 * ramp(t, 6, 7.6) + 89 * swing
        span += (
            14 * ramp(t, 9, 10.5)
            + 14 * ramp(t, 13, 15)
            - 22 * ramp(t, 16, 17.7)
            + 39 * ramp(t, 20.4, 21.2)
        )
        # The folded wings hang below the thorax on the inverted visit.
        inverted = ramp(t, 6, 7.6) * (1 - ramp(t, 9.6, 11))
        target -= UP * 2.6 * inverted
        span += 10 * inverted
        angle = (
            -0.12
            + 1.20 * ramp(t, 10.2, 12.4)
            - 1.38 * ramp(t, 13.4, 15.9)
            + 1.05 * ramp(t, 19.8, 21.2)
        )
        tilt = (
            0.51
            - 0.43 * ramp(t, 4.6, 6.4)
            + 0.19 * ramp(t, 9, 11)
            + 0.42 * ramp(t, 14, 16)
        )
        front = np.array([sin(angle) * cos(tilt), cos(angle) * cos(tilt), -sin(tilt)])
        eye = target - front * span * 1.12
        # Hold horizontal camera position while the worker disappears into the field.
        if t >= 21.2:
            eye += UP * 139 * reveal
            target = mix(target, bee, 0.96 * ramp(t, 21.2, 21.94))
            target = mix(target, CUP + [340, 611, -19], reveal)
        return eye, target
