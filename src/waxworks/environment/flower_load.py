"""A one-mode flower support in SI units, driven by a prescribed load transfer."""

from dataclasses import dataclass
from functools import cached_property
from math import cos, isfinite, pi, sin, sqrt

import numpy as np

from waxworks.environment.bumblebee import BeePose, Part, pitch
from waxworks.environment.pimpernel import ramp
from waxworks.environment.pimpernel_fruit import flower_frame, reproductive
from waxworks.environment.pimpernel_growth import tube

TOUCH = 1.25
LIFT = 3.72
RATE = 480
DURATION = 5.5


# Approach obliquely from the near side, clear of the supporting stalk.
HEADING = np.array([[cos(0.48), sin(0.48), 0], [-sin(0.48), cos(0.48), 0], [0, 0, 1]])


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
                    for x, y in ((-1.86, 1.58), (-3.17, 2.12), (-4.45, 1.11))
                ]
            )
            * 0.001
        )
        aims = aims @ HEADING[:2, :2]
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

    @cached_property
    def anthers(self):
        tips = []
        for p in self.bloom:
            if "-anther" in p.name:
                vertices = p.triangles.reshape(-1, 3)
                tips.append(vertices[vertices[:, 2].argmax()])
        tips = np.array(tips)
        # One distinct pollen-bearing surface on each side of the approach.
        local = tips @ HEADING.T
        return np.array(
            [tips[np.argmin(local[:, 0] - sign * local[:, 1])] for sign in (-1, 1)]
        )

    def foot_sites(self, t):
        sites = self.landing_sites.copy()
        for side, index in enumerate((0, 3)):
            start = 1.78 + 0.39 * side
            sweep = ramp(t, start, start + 0.34) * (
                1 - ramp(t, 2.81 + 0.18 * side, 3.18 + 0.18 * side)
            )
            sites[index] += sweep * (self.anthers[side] - sites[index])
            sites[index, 2] += 0.00067 * sin(pi * sweep)
        return sites

    def placement(self, t, bee, phase=0.0):
        """Brake into the rim, then shift weight towards the anthers."""
        drop = self.displacement(min(t, LIFT))
        carried = self.stalk(drop)[-1]
        scale = bee.instance.parameters["length_m"] / 16
        # Slow flight retains a hanging abdomen. Fast transit extends it.
        before = max(0, TOUCH - t)
        after = max(0, t - LIFT)
        air = before + after
        speed = ramp(air, 0.24, 0.95)
        reach = ramp(air, 0, 0.38)
        beat = 1 - self.transfer(t)
        lean = ramp(t, TOUCH + 0.14, 2.1) * (1 - ramp(t, 3.04, LIFT - 0.09))
        work = lean * (0.93 + 0.07 * sin(12 * t))
        room = ramp(self.rest_height - drop, 0.001, 0.005)
        rotation = HEADING @ self.rotation(drop)
        # Pitch about the centre of the thorax, independently of the neck
        # and abdominal joints. The head advances only after contact.
        attitude = -0.30 * (1 - speed) + 0.36 * work + 0.07 * speed
        posture = pitch(attitude)
        curl = (0.35 + 0.45 * work) * (0.68 + 0.32 * room) * (1 - speed) - 0.23 * speed
        nod = 0.13 * (1 - speed) + 0.33 * work
        pivot = np.array([0, 0, 5.5]) * scale
        center = np.array(
            [
                -0.0015 - (5.49 - 2.05 * work) * scale,
                0,
                0.00122 + (5.75 - 0.66 * work) * scale,
            ]
        )
        origin = center - pivot @ posture
        sites = self.foot_sites(t) @ HEADING.T
        feet = (sites - origin) @ posture.T + np.array([-0.12, 0, 0.096]) * scale
        tucked = (
            np.array(
                [
                    (x, s * y, z)
                    for s in (-1, 1)
                    for x, y, z in (
                        (3.35, 2.18, 1.25),
                        (0.45, 2.68, 0.94),
                        (-2.94, 2.51, 0.65),
                    )
                ]
            )
            * scale
        )
        feet = feet * (1 - reach) + tucked * reach
        gather = 1 - 0.72 * speed
        pose = BeePose(
            spread=0.14 + 0.83 * beat + 0.04 * (1 - beat) * sin(8 * t),
            stroke=beat * (0.32 + 0.54 * sin(2 * pi * phase)),
            gather=gather,
            probe=0.04 + 0.12 * work,
            antenna_sweep=0.58 * sin(7 * t + 0.56 * sin(9 * t)) * (1 - beat),
            feet=tuple(map(tuple, feet)),
            curl=curl,
            nod=nod,
        )
        # Lift vertically before crossing the recovering flower.
        offset = (
            carried
            + origin @ rotation
            + np.array(
                [
                    -0.036 * before**2 + 0.029 * after**2,
                    -0.005 * air**2,
                    0.0033 * ramp(air, 0, 0.40) + 0.005 * air**2,
                ]
            )
        )
        return pose, posture @ rotation, offset

    def visitor(self, t, bee, phase=0.0):
        pose, rotation, offset = self.placement(t, bee, phase)
        for p in bee.mesh(pose):
            yield p._replace(
                triangles=p.triangles @ rotation + offset,
                normals=np.rint(p.normals @ rotation).clip(-127, 127).astype("i1"),
            )
