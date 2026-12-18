"""A one-mode flower support in SI units, driven by a prescribed load transfer."""

from dataclasses import dataclass, replace
from functools import cached_property
from math import cos, isfinite, pi, sin, sqrt

import numpy as np

from waxworks.environment.bumblebee import BeePose, Part, pitch
from waxworks.environment.pimpernel import ramp
from waxworks.environment.pimpernel_fruit import flower_frame, reproductive
from waxworks.environment.pimpernel_growth import tube
from waxworks.models.detail import FullDetailObject
from waxworks.models.exhibition import Exhibit

TOUCH = 1.25
LIFT = 3.72
RATE = 480
DURATION = 5.5


# Approach obliquely from the near side, clear of the supporting stalk.
HEADING = np.array([[cos(0.48), sin(0.48), 0], [-sin(0.48), cos(0.48), 0], [0, 0, 1]])


@Exhibit(gallery=False)
@dataclass(frozen=True)
class FlowerLoad(FullDetailObject):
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

    max_incline = 1.1
    stalk_range = (0.008, 0.03)
    stem_scale = 1.0

    def __post_init__(self):
        if not all(isfinite(x) and x > 0 for x in vars(self).values()) or not (
            0.4 <= self.incline <= self.max_incline
            and self.stalk_range[0] <= self.stalk_m <= self.stalk_range[1]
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

    @property
    def heading(self):
        return HEADING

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
        aims = aims @ self.heading[:2, :2]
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
    def landed_weight(elapsed):
        return ramp(elapsed, 0.045, 0.23)

    @classmethod
    def transfer(cls, t):
        return cls.landed_weight(t - TOUCH) * (1 - ramp(t, LIFT - 0.21, LIFT))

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
        yield from self.on_stem(stem, rotation)

    def on_stem(self, stem, rotation):
        _, tri, rgb, n, _ = tube(
            "stalk",
            stem,
            np.linspace(0.000185, 0.000089, len(stem)) * self.stem_scale,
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
        local = tips @ self.heading.T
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
        room = ramp(self.rest_height - drop, 0.001, 0.005)
        rotation = self.heading @ self.rotation(drop)
        pose, posture, origin = self.local_pose(t, bee, phase, room)
        before, after = max(0, TOUCH - t), max(0, t - LIFT)
        air = before + after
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

    def local_pose(
        self, t, bee, phase, room, *, brace=0.0, stretch=0.0, working_curl=0.8
    ):
        scale = bee.instance.parameters["length_m"] / 16
        # Slow flight retains a hanging abdomen. Fast transit extends it.
        before = max(0, TOUCH - t)
        after = max(0, t - LIFT)
        air = before + after
        speed = ramp(air, 0.24, 0.95)
        reach = ramp(air, 0, 0.38)
        beat = 1 - self.transfer(t)
        # Inspect from above, catch with all six feet, settle, then feed.
        inspect = ramp(t, 0.39, 0.68) * (1 - ramp(t, 0.76, 1.04))
        catch = ramp(t, TOUCH, TOUCH + 0.085) * (
            1 - ramp(t, TOUCH + 0.14, TOUCH + 0.34)
        )
        flex = brace + (1 - brace) * 0.22 * catch
        lean = ramp(t, TOUCH + 0.36, 2.1) * (1 - ramp(t, 3.04, LIFT - 0.09))
        work = (1 - brace) * lean * (0.93 + 0.07 * sin(12 * t))
        # Pitch about the centre of the thorax, independently of the neck
        # and abdominal joints. The head advances only after contact.
        attitude = -0.30 * (1 - speed) + 0.36 * work + 0.07 * speed
        posture = pitch(attitude + 0.14 * flex - 0.16 * brace + 0.19 * inspect)
        curl = (0.35 + (working_curl - 0.35) * work) * (0.68 + 0.32 * room) * (
            1 - speed
        ) - 0.23 * speed
        curl += (1.22 - curl) * brace - 0.23 * stretch
        nod = 0.13 * (1 - speed) + 0.33 * work + 0.53 * brace
        pivot = np.array([0, 0, 5.5]) * scale
        center = np.array(
            [
                -0.0015
                - (5.49 - 2.05 * work - 0.52 * brace - 0.94 * (flex - brace)) * scale,
                0,
                0.00122
                + (
                    5.75
                    - 0.66 * work
                    - 1.98 * flex
                    - 0.86 * brace
                    + 1.15 * stretch
                    + 6.5 * inspect
                )
                * scale,
            ]
        )
        origin = center - pivot @ posture
        sites = self.foot_sites(t) @ self.heading.T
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
            antenna_sweep=0.58
            * sin(7 * t + 0.56 * sin(9 * t))
            * (1 - beat)
            * (1 - brace),
            feet=tuple(map(tuple, feet)),
            curl=curl,
            nod=nod + 0.19 * inspect,
            flex=flex,
        )
        return pose, posture, origin

    def visitor(self, t, bee, phase=0.0):
        pose, rotation, offset = self.placement(t, bee, phase)
        for p in bee.mesh(pose):
            yield p._replace(
                triangles=p.triangles @ rotation + offset,
                normals=np.rint(p.normals @ rotation).clip(-127, 127).astype("i1"),
            )


def yaw(angle):
    return np.array(
        [[cos(angle), sin(angle), 0], [-sin(angle), cos(angle), 0], [0, 0, 1]]
    )


@dataclass(frozen=True)
class ArchedVisit(FlowerLoad):
    """Single angular bending mode for the taller, right-loaded stem.

    Angles measure total tangent change along the arc. Time is in seconds.
    """

    stalk_m: float = 0.081
    basal_m = 0.020
    max_incline = 1.56
    stalk_range = (0.06, 0.09)
    stem_scale = 1.715
    incline: float = 1.54
    damping_ratio: float = 0.64
    stiffness_n_m: float = 0.069
    arrival_speed = 0.062
    touch = 3.25
    lift = 6.85
    duration = 9.0

    @property
    def heading(self):
        return yaw(pi - 0.16)

    @cached_property
    def history(self):
        # Modal lever and inertia are effective study quantities. The landing
        # velocity contributes a short impulse in addition to static weight.
        dt = 1 / RATE
        lever = 0.0153
        stiffness = self.stiffness_n_m * lever**2
        omega = 9.2
        inertia = stiffness / omega**2
        velocity = angle = 0.0
        result = [angle]
        for i in range(round(self.duration * RATE)):
            t = i * dt
            if i == round(self.touch * RATE):
                velocity += self.mass_kg * self.arrival_speed * lever / inertia
            support = self.landed_weight(t - self.touch) * (
                1 - ramp(t, self.lift, self.lift + 0.29)
            )
            torque = self.mass_kg * 9.81 * lever * support
            velocity += dt * (
                (torque - stiffness * angle) / inertia
                - 2 * self.damping_ratio * omega * velocity
            )
            angle += dt * velocity
            result.append(angle)
        return np.array(result)

    def bend(self, t):
        if not 0 <= t <= self.duration:
            raise ValueError("Time outside arch study")
        return float(np.interp(t * RATE, np.arange(len(self.history)), self.history))

    @cached_property
    def bend_weights(self):
        # The basal internodes yield much less than the slender pedicel.
        return np.interp(
            np.linspace(0, self.stalk_m, 97),
            [0, self.basal_m, self.stalk_m],
            [0, 0.065, 1],
        )

    def frame(self, t):
        tangent = self.incline - self.bend(t) * self.bend_weights
        delta = (
            self.stalk_m
            / len(tangent)
            * np.column_stack(
                (np.cos(tangent), np.zeros_like(tangent), np.sin(tangent))
            )
        )
        stem = np.vstack((np.zeros(3), delta.cumsum(0))) + [-0.0097, 0, 0.00022]
        return stem, pitch(pi / 2 - tangent[-1])

    def displacement(self, t):
        return self.rest_height - self.frame(t)[0][-1, 2]

    @cached_property
    def canopy(self):
        return self.canopy_at(5)

    def canopy_at(self, age):
        """Bind the growth study's organs to their original shoot nodes."""
        from waxworks.environment.pimpernel_fruit import pose
        from waxworks.environment.pimpernel_growth import (
            DURATION,
            STEPS,
            sample_guide_curve,
            shoot_curve,
        )

        base = sample_guide_curve(DURATION)[3]
        path = shoot_curve(
            base, 24 - 1 / 24, 0, 0.18, [5.3, 7.3, 8.4, 7.6, 6.1, 4.8, 2.6], 0.84
        )
        nodes = path[::STEPS]
        organs = []
        for name, tri, rgb, normals, _ in pose(age):
            if name.startswith("lateral"):
                j = int(name[7]) // 2
            elif name.startswith("main"):
                j = int(name[4]) + 1
            elif name.startswith("true"):
                j = 0
            elif name.startswith("bud"):
                if name.startswith("bud1-"):
                    continue
                j = (3, 4, 4, 5)[int(name[3])]
            elif name == "apex":
                j = 7
            else:
                continue
            scale = 1.0 if name.startswith(("bud", "apex")) else 1.36
            organs.append(
                (
                    min(j, 4),
                    Part(
                        name,
                        (tri - nodes[min(j, 4)]) * (scale if j <= 4 else 1.0) * 0.001,
                        rgb,
                        normals,
                        "flower",
                    ),
                )
            )
        upper = path[4 * STEPS :] - nodes[4]
        name, tri, rgb, n, _ = tube(
            "shoot-tip",
            upper,
            np.linspace(0.34, 0.12, len(upper)),
            [0.115, 0.27, 0.035],
        )
        organs.append((4, Part(name, tri * 0.001, rgb, n, "flower")))
        return organs

    def flower(self, t):
        stem, rotation = self.frame(t)
        yield from self.on_stem(stem, rotation)
        yield from self.on_shoot(t, self.canopy)

    def on_shoot(self, t, canopy):
        stem, _ = self.frame(t)
        # Space the internodes along the taller support. The upper shoot
        # branches away from the loaded pedicel at node four.
        frames = []
        bend = self.bend(t)
        for j, u in enumerate((0.10, 0.21, 0.36, 0.52, 0.70)):
            index = round(u * (len(stem) - 1))
            point = stem[index]
            lag = self.bend(max(0, t - (0.12 - j * 0.01))) - bend
            angle = (
                pi / 2
                - self.incline
                + bend * self.bend_weights[index - 1]
                + (0.07 + 0.018 * j) * lag
            )
            orient = yaw(0.35) @ pitch(angle)
            if j == 4:
                orient = pitch(0.68) @ yaw(1.8) @ pitch(angle)
            frames.append((point, orient))
        for j, part in canopy:
            point, orient = frames[j]
            yield part._replace(
                triangles=part.triangles @ orient + point,
                normals=np.rint(part.normals @ orient).clip(-127, 127).astype("i1"),
            )

    @cached_property
    def brace_history(self):
        # Fast recruitment and slower release keep the worker tucked
        # through the reversal without reacting to every small oscillation.
        response = np.zeros_like(self.history)
        for i, speed in enumerate(abs(np.diff(self.history)) * RATE, 1):
            target = ramp(speed, 0.65, 5.5)
            tau = 0.035 if target > response[i - 1] else 0.245
            response[i] = response[i - 1] + (target - response[i - 1]) / (RATE * tau)
        return response

    @property
    def expected_bend(self):
        return self.mass_kg * 9.81 / (self.stiffness_n_m * 0.0153)

    def brace(self, t):
        if not self.touch < t < self.lift:
            return 0.0
        level = np.interp(t * RATE, np.arange(len(self.history)), self.brace_history)
        # Anticipate a large excursion while the wings still carry weight.
        expected = self.expected_bend
        level *= ramp(expected, 0.15, 0.85)
        anticipate = ramp(expected, 0.75, 1.8) * ramp(t, self.touch, self.touch + 0.10)
        anticipate *= 1 - ramp(t, self.touch + 0.15, self.touch + 0.32)
        return float(
            (level + (1 - level) * anticipate)
            * (1 - ramp(t, self.lift - 0.3, self.lift))
        )

    def clock(self, t):
        return float(
            np.interp(
                t,
                [
                    0,
                    self.touch,
                    self.touch + 0.23,
                    self.touch + 0.86,
                    self.lift - 0.48,
                    self.lift,
                    self.duration,
                ],
                [0, TOUCH, TOUCH + 0.23, TOUCH + 0.35, LIFT - 0.5, LIFT, DURATION],
            )
        )

    @cached_property
    def fork_sites(self):
        """Seat each fork on the local corolla, narrowing at exposed margins."""
        faces = np.concatenate([p.triangles for p in self.bloom if "-lobe" in p.name])
        a, b, c = faces.transpose(1, 0, 2)
        u, v = b - a, c - a

        def cross(x, y):
            return x[..., 0] * y[..., 1] - x[..., 1] * y[..., 0]

        det = cross(u, v)
        valid = abs(det) > 1e-16
        det = np.where(valid, det, 1)
        sites = []
        for center in self.landing_sites:
            for width in (0.00012, 0.00009, 0.00006, 0.00003, 0.000015, 0):
                pair = []
                for sign in (-1, 1):
                    d = center + sign * width * self.heading[1] - a
                    m, n = cross(d, v) / det, cross(u, d) / det
                    hit = valid & (m >= 0) & (n >= 0) & (m + n <= 1)
                    if not hit.any():
                        break
                    xyz = a[hit] + m[hit, None] * u[hit] + n[hit, None] * v[hit]
                    pair.append(xyz[np.argmin(abs(xyz[:, 2] - center[2]))])
                if (
                    len(pair) == 2
                    and np.linalg.norm(np.mean(pair, axis=0) - center) < 0.000016
                ):
                    break
            sites.append(pair if len(pair) == 2 else [center, center])
        return np.array(sites)

    def placement(self, t, bee, phase=0.0):
        local = self.clock(t)
        # Contrast the extended catch with a held, compact silhouette.
        # Shape the performance separately from the physical swing signal.
        signal = self.brace(t)
        tuck = ramp(signal, 0.08, 0.64) * ramp(t, self.touch, self.touch + 0.10)
        anticipation = ramp(t, self.touch - 0.22, self.touch) * (
            1 - ramp(t, self.touch, self.touch + 0.08)
        )
        recoil = (
            0.64
            * ramp(t, self.touch + 0.65, self.touch + 0.93)
            * (1 - ramp(t, self.touch + 0.93, self.touch + 1.22))
        )
        stretch = (anticipation + recoil) * ramp(self.expected_bend, 0.75, 1.8)
        pose, posture, origin = self.local_pose(
            local, bee, phase, 1.0, brace=tuck, stretch=stretch, working_curl=0.52
        )
        stem, grip_rotation = self.frame(min(t, self.lift))
        base = stem[-1]
        # Orbit the far half of the corolla while keeping the head turned in.
        orbit = ramp(t, 1.05, 2.76)
        approach = 1 - ramp(t, 2.58, self.touch)
        depart = max(0, t - self.lift)
        unroll = ramp(depart, 0, 0.75)
        heading = yaw(-0.16 * orbit - pi * orbit + pi * unroll)
        rotation = heading @ grip_rotation
        pivot = np.array([0.0, 0.0, 5.5]) * bee.instance.parameters["length_m"] / 16
        center = base + (origin + pivot @ posture) @ rotation
        if t < self.touch:
            center += np.array([-0.062 * (1 - ramp(t, 0, 1.10)), 0, 0.0035 * approach])
            center += np.array([-0.011 * approach, 0, 0]) @ heading
            center[2] += 0.0013 * sin(5 * t) * approach
            remaining = self.touch - t
            center[2] += self.arrival_speed * remaining * (1 - ramp(remaining, 0, 0.27))

            # Brake late, carry through the turn, then countersteer.
            def pulse(at, width):
                return np.exp(-(((t - at) / width) ** 2)) * ramp(remaining, 0, 0.21)

            brake = pulse(1.03, 0.21) - 0.46 * pulse(1.39, 0.19)
            skid = pulse(2.54, 0.25) - 0.48 * pulse(2.95, 0.15)
            center += np.array(
                [
                    0.008 * brake + 0.010 * skid,
                    0.005 * brake - 0.008 * skid,
                    -0.003 * brake + 0.004 * skid + 0.004 * pulse(2.98, 0.14),
                ]
            )
            bank = 0.41 * pulse(1.91, 0.48) - 0.32 * skid
            roll = np.array(
                [[1, 0, 0], [0, cos(bank), sin(bank)], [0, -sin(bank), cos(bank)]]
            )
            posture = (
                posture @ roll @ pitch(-0.35 * brake + 0.29 * skid) @ yaw(0.34 * skid)
            )
        if depart:
            # Clear the rim along its normal before rolling upright.
            rotation = heading @ pitch(
                (pi / 2 - self.incline + self.bend(self.lift)) * (1 - unroll)
            )
            grip_center = (
                base + (origin + pivot @ posture) @ self.heading @ grip_rotation
            )
            center = grip_center + np.array(
                [
                    0.013 * ramp(depart, 0, 0.54) + 0.047 * depart**2,
                    -0.006 * depart,
                    0.033 * ramp(depart, 0.14, 1.18) - 0.006 * ramp(depart, 0, 0.24),
                ]
            )
        body = posture @ rotation
        offset = center - pivot @ body
        grip = ramp(t, self.touch - 0.08, self.touch) * (
            1 - ramp(t, self.lift, self.lift + 0.08)
        )
        if grip:
            # Use the seated attitude during approach and release. Never pull
            # an airborne toe back to the receiver or constrain a pollen sweep.
            scale = bee.instance.parameters["length_m"] / 16
            rest = np.array([[0.12, -0.12, -0.086], [0.12, 0.12, -0.086]]) * scale
            shift = np.linalg.norm(self.foot_sites(local) - self.landing_sites, axis=1)
            blend = grip * np.clip(1 - shift / 0.00025, 0, 1)
            delta = (
                (self.fork_sites - self.landing_sites[:, None])
                @ self.heading.T
                @ posture.T
            )
            target = delta + np.array([0.12, 0, -0.096]) * scale
            tips = rest + blend[:, None, None] * (target - rest)
            pose = replace(
                pose,
                grip=grip,
                claw_offsets=tuple(tuple(map(tuple, pair)) for pair in tips),
            )
        return pose, body, offset
