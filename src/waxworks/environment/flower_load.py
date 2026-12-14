"""A one-mode flower support in SI units, driven by a prescribed load transfer."""

from dataclasses import dataclass
from functools import cached_property
from math import cos, isfinite, pi, sin, sqrt

import numpy as np

from waxworks.environment.bumblebee import BeePose, Part
from waxworks.environment.pimpernel import ramp
from waxworks.environment.pimpernel_fruit import flower_frame, reproductive
from waxworks.environment.pimpernel_growth import tube

TOUCH = 1.25
LIFT = 3.72
RATE = 480
DURATION = 5.5


def pitch(angle):
    return np.array(
        [[cos(angle), 0, -sin(angle)], [0, 1, 0], [sin(angle), 0, cos(angle)]]
    )


@dataclass(frozen=True)
class FlowerLoad:
    """A frozen pimpernel on a bending stalk with a unilateral ground stop.

    Force is the portion of the visitor weight no longer carried by flight.
    The shape is an inextensible circular arc with a fixed root direction.
    Effective stiffness and damping are adjustable study values.
    """

    mass_kg: float = 0.00026
    stiffness_n_m: float = 0.19
    damping_ratio: float = 0.38
    stalk_m: float = 0.014
    incline: float = 0.80

    def __post_init__(self):
        if not all(isfinite(x) and x > 0 for x in vars(self).values()) or not (
            0.4 <= self.incline <= 1.1
            and 0.008 <= self.stalk_m <= 0.03
            and 0.00003 <= self.mass_kg <= 0.001
            and 0.025 <= self.stiffness_n_m <= 1.0
            and self.damping_ratio <= 1.0
        ):
            raise ValueError("Flower load outside study range")

    @cached_property
    def bloom(self):
        # Isolate the plant's actual open corolla. Preserve its local petal relief.
        path, x, y, z = flower_frame(1, 5)
        basis = np.stack([x, y, z], axis=1)
        return tuple(
            Part(
                name,
                (tri - path[-1]) @ basis * 0.001,
                rgb,
                np.rint(normals @ basis).clip(-127, 127).astype("i1"),
                "flower",
            )
            for name, tri, rgb, normals, _ in reproductive(1, 5, None)
            if not name.endswith("-pedicel")
        )

    @cached_property
    def landing_sites(self):
        # Target actual petal face centres, avoiding the filaments at the centre.
        faces = np.concatenate([p.triangles for p in self.bloom if "-lobe" in p.name])
        centres = faces.mean(axis=1)
        aims = (
            np.array(
                [
                    (x, y * s)
                    for s in (-1, 1)
                    for x, y in ((1.12, 2.06), (-1.55, 2.77), (-3.82, 1.49))
                ]
            )
            * 0.001
        )
        return centres[
            np.linalg.norm(centres[:, None, :2] - aims, axis=2).argmin(axis=0)
        ]

    @property
    def rest_height(self):
        return self.stalk_m * sin(self.incline) + 0.00022

    def rotation(self, drop):
        return pitch(0.30 * drop / self.rest_height)

    @cached_property
    def stop(self):
        low, high = 0.0, self.rest_height
        vertices = np.concatenate([p.triangles for p in self.bloom]).reshape(-1, 3)
        for _ in range(32):
            mid = (low + high) / 2
            clearance = (
                self.rest_height - mid + (vertices @ self.rotation(mid)[:, 2]).min()
            )
            if clearance < 0:
                high = mid
            else:
                low = mid
        return low

    @staticmethod
    def transfer(t):
        return ramp(t, TOUCH, TOUCH + 0.23) * (1 - ramp(t, LIFT - 0.21, LIFT))

    @cached_property
    def history(self):
        # Semi-implicit substeps, including the small effective moving stem mass.
        h = 1 / RATE
        curve = [0.0]
        x = v = 0.0
        for i in range(1, round(RATE * DURATION) + 1):
            load = self.transfer(i * h)
            mass = 0.000024 + load * self.mass_kg
            damping = 2 * self.damping_ratio * sqrt(self.stiffness_n_m * mass)
            v += (
                h
                * (load * 9.81 * self.mass_kg - self.stiffness_n_m * x - damping * v)
                / mass
            )
            x += h * v
            if x > self.stop:
                x, v = self.stop, 0.0
            curve.append(x)
        return np.array(curve)

    def displacement(self, t):
        if not 0 <= t <= DURATION:
            raise ValueError("Time outside study")
        return float(np.interp(t * RATE, np.arange(len(self.history)), self.history))

    def stalk(self, drop):
        """Solve for the bend angle that produces the requested end height."""
        u = (np.arange(32) + 0.5) / 32
        lo, hi = -1.2, 2 * self.incline
        for _ in range(32):
            bend = (lo + hi) / 2
            angles = self.incline - u * bend
            if self.stalk_m * np.sin(angles).mean() + 0.00022 > self.rest_height - drop:
                lo = bend
            else:
                hi = bend
        steps = (
            np.column_stack((np.cos(angles), np.zeros_like(u), np.sin(angles)))
            * self.stalk_m
            / len(u)
        )
        return np.vstack((np.zeros(3), steps.cumsum(axis=0))) + [
            -self.stalk_m * cos(self.incline),
            0,
            0.00022,
        ]

    def flower(self, t):
        drop = self.displacement(t)
        stem = self.stalk(drop)
        rotation = self.rotation(drop)
        _, tri, rgb, n, _ = tube(
            "stalk",
            stem,
            np.linspace(0.000185, 0.000089, len(stem)),
            [0.073, 0.205, 0.032],
        )
        yield Part("stalk", tri, rgb, n, "flower")
        for p in self.bloom:
            yield p._replace(
                triangles=p.triangles @ rotation + stem[-1],
                normals=np.rint(p.normals @ rotation).clip(-127, 127).astype("i1"),
            )

    def visitor(self, t, bee, phase=0.0):
        """Pose the animal in the flower frame, then release on a separate path."""
        drop = self.displacement(t)
        carried = self.stalk(drop)[-1]
        # Blend away from the moving flower once the feet have cleared it.
        fly = 1 - ramp(t, TOUCH - 0.78, TOUCH) + ramp(t, LIFT, LIFT + 0.85)
        if t > LIFT:
            departed = self.displacement(LIFT)
            carried = self.stalk(departed)[-1]
            drop = departed
        rotation = self.rotation(drop * (1 - fly))
        scale = bee.instance.parameters["length_m"] / 16
        origin = np.array([-3.74 * scale, 0, 0.00106])
        posture = pitch(0.17 * (1 - fly))
        # Six target constraints, with the paired claw tips just above the sheet.
        feet = self.landing_sites - origin + np.array([-0.12, 0, 0.096]) * scale
        feet[:, 2] += fly * 0.0012
        feet[:, :2] *= 1 - 0.3 * fly
        feet = feet @ posture.T
        beat = 1 - self.transfer(t)
        pose = BeePose(
            0.14 + 0.83 * beat + 0.04 * (1 - beat) * sin(8 * t),
            beat * (0.32 + 0.54 * sin(2 * pi * phase)),
            0.0,
            0.12 + (0.69 + 0.10 * sin(13 * t)) * (1 - beat),
            antenna_sweep=0.76 * sin(7 * t + 0.56 * sin(9 * t)) * (1 - beat),
            feet=tuple(map(tuple, feet)),
        )
        offset = (
            carried
            + origin @ rotation
            + fly * np.array([-0.036 if t < TOUCH else 0.043, 0.002, 0.011])
        )
        rotation = posture @ rotation
        for p in bee.mesh(pose):
            yield p._replace(
                triangles=p.triangles @ rotation + offset,
                normals=np.rint(p.normals @ rotation).clip(-127, 127).astype("i1"),
            )
