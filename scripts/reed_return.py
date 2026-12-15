"""Return from the last pollinator to the opening view. Units are millimetres."""

from pathlib import Path

import cv2
import numpy as np
from bee_route import UP, mix
from bench_bee_patch import Patch, curve, pack
from reed_draft import encode, join, segment

from waxworks.environment.bumblebee import tube
from waxworks.environment.pimpernel import ramp
from waxworks.environment.pimpernel_fruit import (
    GRAVITY,
    RELEASE,
    flower_frame,
    reproductive,
)


class Return(Patch):
    def __init__(self, size=(7680, 4320)):
        super().__init__(size=size, density=1.0)
        stem, rotation = self.first.frame(0)
        self.stem0 = stem * 1000
        p, x, y, z = flower_frame(1, 5)
        self.offset = self.stem0[-1] - p[-1]
        self.start = cv2.Rodrigues(np.stack([x, y, z], axis=1) @ rotation)[0]
        self.foliage = pack(
            [
                q
                for q in self.first.flower(0)
                if q.name != "stalk" and not q.name.startswith("bud1-")
            ],
            1000,
        )
        self.visits = []
        self.anchor = flower_frame(1, 19)[0][-1] + self.offset + [0, -11, 0]
        self.anchor[2] = 0.65
        # Leave a bare patch in the grass below the seed capsule. Move
        # complete tufts so triangles and their neighbours stay connected.
        xyz, col = self.field
        delta = xyz[:, :, :2] - self.anchor[:2]
        norm = np.linalg.norm(delta, axis=2, keepdims=True)
        # A smooth radial displacement avoids amputating leaf tips.
        xyz[:, :, :2] += (
            delta / np.maximum(norm, 0.001) * np.maximum(0, 14 - 0.34 * norm)
        )
        # The coarse far-field triangles span the clearing even when
        # their corners lie outside it. Replace them with the granular bed.
        near = np.linalg.norm(xyz[:, :, :2].mean(1) - self.anchor[:2], axis=1)
        keep = ~((near < 43) & (xyz[:, :, 2].max(1) < 2))
        keep &= near > 15.5
        self.field = xyz[keep], col[keep]
        self.fresh = self.field[1]
        self.straw = self.fresh.mean(1, keepdims=True) * np.array(
            [1.62, 1.05, 0.43], "f"
        )
        self.maturity = np.sin(self.field[0][:, 0, 0:1] * 0.009) * 0.13
        grains = np.load(Path("build/productions/reed-bed/bench/grains.npz"))
        xyz = (grains["vertices"] - grains["centers"][:, None, :]) * 1000
        xyz[:, :, :2] += grains["centers"][:, None, :2] * 1000
        xyz[:, :, :2] += self.anchor[:2]
        xyz[:, :, 2] += 0.65
        # Scatter a second ring without a rectangular cut at the outer edge.
        rng = np.random.default_rng(385)
        angle = rng.uniform(0, 2 * np.pi, len(xyz))
        radius = rng.uniform(4, 21, len(xyz))
        outer = xyz - xyz.mean(1, keepdims=True)
        outer = outer * rng.uniform(1, 2.8, (len(xyz), 1, 1))
        outer += (
            self.anchor
            + np.c_[
                radius * np.cos(angle), radius * np.sin(angle), np.zeros_like(angle)
            ][:, None, :]
        )
        xyz = np.concatenate([xyz, outer])
        # Jittered lattice with a fine interior and a coarser apron.
        axis = np.r_[
            np.geomspace(83, 10.1, 45) * -1,
            np.linspace(-10, 10, 210),
            np.geomspace(10.1, 83, 45),
        ]
        x, y = np.meshgrid(axis, axis)
        x += rng.uniform(-0.033, 0.033, x.shape)
        y += rng.uniform(-0.033, 0.033, y.shape)
        hills = rng.normal(0, 0.012, x.shape) - 0.000093 * (x * x + y * y)
        layer = self.anchor + np.stack([x, y, hills], axis=-1)
        tiles = np.stack(
            [
                layer[:-1, :-1],
                layer[1:, :-1],
                layer[1:, 1:],
                layer[1:, 1:],
                layer[:-1, 1:],
                layer[:-1, :-1],
            ],
            axis=2,
        ).reshape(-1, 3, 3)
        self.bed = tiles, rng.uniform(0.8, 1.2, (len(tiles), 1)) * [0.155, 0.094, 0.048]
        self.sand = xyz[:, grains["faces"]].astype("f")
        self.pigment = np.repeat(
            np.tile(grains["albedo"], (2, 1)) * 0.47, self.sand.shape[1], axis=0
        )
        # Resolve the seed resting plane against the finest aggregates.
        self.floor = np.full(12, 3.52 - self.offset[2])
        for _ in range(2):
            for name, tri, *_ in reproductive(1, 23, self.floor):
                if name.startswith("seed-"):
                    self.floor[int(name[5:])] += 0.69 - (
                        tri[:, :, 2].min() + self.offset[2] - 3
                    )

    def tipshift(self):
        return np.array([0.0, -11.0, -3.0]) * ramp(self.age, 7, 14)

    def camera(self, t, bee):
        end, look = super().camera(70, bee)
        s = self.elapsed
        age = self.age
        p, x, y, z = flower_frame(1, age)
        centre = p[-1] + self.offset + self.tipshift() + z * 1.6
        fall = max(0, age - RELEASE - 0.09)
        centre[2] = max(0.65, centre[2] - 0.5 * GRAVITY * fall**2)
        target = mix(look, centre, ramp(s, 0, 4))
        target += UP * 19 * ramp(s, 22, 25)
        span = curve(
            s,
            [
                (0, 39.0),
                (5, 21.0),
                (10, 16.0),
                (14, 11.0),
                (15, 18.0),
                (16.6, 24.0),
                (18.2, 15.0),
                (20, 15.0),
            ],
        )
        span *= np.exp(5.08 * ramp(s, 20, 29))
        tilt = curve(
            s,
            [
                (0, 0.98),
                (6, 0.57),
                (12, 0.26),
                (14, 0.29),
                (16.1, 1.18),
                (20, 1.32),
                (24, 0.76),
                (29, -0.19),
            ],
        )
        az = -0.12 + 0.38 * ramp(s, 0, 11) - 0.26 * ramp(s, 16, 24)
        direction = np.array(
            [np.sin(az) * np.cos(tilt), np.cos(az) * np.cos(tilt), -np.sin(tilt)]
        )
        eye = target - direction * (span * 1.12)
        return mix(end, eye, ramp(s, 0, 1.4)), target

    def encounters(self, t, pose, rot, pos, eye):
        age = self.age
        path, *_ = flower_frame(1, age)
        tip = path[-1] + self.offset + self.tipshift()
        u = np.linspace(0, 1, len(self.stem0))[:, None]
        stem = self.stem0 + (tip - self.stem0[-1]) * u**10
        self.draw(
            *pack(
                [
                    tube(
                        "stalk",
                        stem,
                        np.linspace(0.185, 0.089, len(stem)),
                        [0.073, 0.205, 0.032],
                    )
                ]
            )
        )
        tri, rgb = self.foliage
        moved = tri.copy()
        moved[:, :, 1] += ramp(age, 8, 17) * np.maximum(0, 1 - tri[:, :, 2] / 78) * 12
        self.draw(
            moved,
            mix(rgb, rgb.mean(1, keepdims=True) * [1.7, 1.04, 0.4], ramp(age, 13, 22)),
            0.42,
        )
        orient = cv2.Rodrigues(self.start * (1 - ramp(age, 5, 9.6)))[0]
        for name, xyz, col, *_ in reproductive(1, age, self.floor):
            if name.endswith("pedicel"):
                continue
            points = (xyz - path[-1]) @ orient + tip
            # Continue the lid's fall below the original study's crop.
            if name.endswith(("-lid", "-style", "-stigma")) and age > 20.225:
                points[:, :, 2] -= (
                    0.5 * GRAVITY * (min(age - 19.55, 1.4) ** 2 - 0.675**2)
                )
            if age > 11.55 and any(
                tag in name for tag in ("-lobe", "-filament", "-hair", "-anther")
            ):
                points[:, :, 2] -= ramp(age, 11.55, 12.38) * (self.offset[2] - 3)
            self.draw(points, col, 0.42)
        self.draw(self.sand, self.pigment)
        self.draw(*self.bed)

    def shot(self, s, opening=None):
        self.elapsed = s
        self.age = min(24, 5 + s)
        dry = np.clip((s - 10) / 13 + self.maturity, 0, 1)
        self.field = (self.field[0], self.fresh + (self.straw - self.fresh) * dry)
        im = self.render(70)
        if s > 24 and opening is not None:
            # Temporary optical handoff to the actual opening camera.
            a = ramp(s, 24, 29.95)
            im = cv2.addWeighted(im, 1 - a, opening, a, 0)
        return im


def closing():
    import imageio_ffmpeg as ff

    if all(segment(i).exists() for i in range(198, 228)):
        if all(segment(i).exists() for i in range(198)):
            join(range(228), "reed-bed-cycle-4k")
        return
    opening = None
    scene = Return()
    for i in [14, 15, 16, *(j for j in range(30) if j not in (14, 15, 16))]:
        if i == 24:
            reader = ff.read_frames(str(segment(0)))
            next(reader)
            opening = np.frombuffer(next(reader), np.uint8).reshape(2160, 3840, 3)
            reader.close()
        if not segment(198 + i).exists():
            encode(198 + i, (scene.shot(i + k / 24, opening) for k in range(24)))
    if all(segment(i).exists() for i in range(228)):
        join(range(228), "reed-bed-cycle-4k")


if __name__ == "__main__":
    closing()
