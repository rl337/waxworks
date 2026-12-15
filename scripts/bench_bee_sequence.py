"""Reed Bed bee blocking. Distances in mm, screen time in seconds."""

import argparse
from math import cos, pi, sin

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bee_route import CUP, DURATION, FPS, UP, Route, clock, cup, mix
from bench_take import OUT, Take, V, View, native, normalize

from waxworks.environment.bumblebee import oval, pitch, sheet, tube
from waxworks.environment.flower_load import yaw
from waxworks.environment.pimpernel import ramp

W, H = 1536, 864


def pack(parts, scale=1):
    xyz = []
    rgb = []
    for p in parts:
        xyz.append(p.triangles)
        rgb.append(p.colors)
    return np.concatenate(xyz).astype("f") * scale, np.concatenate(rgb).astype("f")


def poppy(detail=True):
    """Four overlapping fluted fans with an open central pollen platform."""
    rng = np.random.default_rng(47)
    for i in range(4):
        u = np.linspace(0.01, 1, 22 if detail else 5)[:, None]
        w = np.linspace(-1, 1, 45 if detail else 9)[None, :]
        a = i * pi / 2 + 0.34 + w * (0.85 + 0.17 * u)
        r = 2 + u * (22 - 6 * w * w + 1.1 * sin(i * 3) + 0.42 * np.sin(11 * w + i))
        z = (
            (5 + i * 0.68) * u**1.45
            + 3 * w * w * u
            + u * u * (0.48 * np.sin(13 * w + i) + 0.23 * np.sin(28 * w + 2 * i))
        )
        points = np.stack((r * np.cos(a), r * np.sin(a), z), axis=-1)
        color = np.stack(
            (
                1.06 + 0.11 * u + 0 * w,
                0.115 + 0.33 * u + 0.042 * np.sin(26 * w + i),
                0.007 + 0.011 * u + 0 * w,
            ),
            axis=-1,
        )
        yield sheet("silk", points, color, "flower", False)
    yield oval("ovary", UP * 0.4, [2.4, 2.4, 1.7], [0.48, 0.29, 0.015], detail=6)
    for i in range(44 if detail else 12):
        a = i * 2.4
        r = rng.uniform(1.4, 4.8)
        end = np.array([r * cos(a), r * sin(a), rng.uniform(1.35, 2.7)])
        if detail:
            yield tube(
                "filament", [end * [0.55, 0.55, 0], end], 0.085, [0.98, 0.47, 0.025], 5
            )
        yield oval(
            "anther",
            end,
            [0.35, 0.28, 0.66],
            [1.18, 0.79, 0.057],
            detail=4 if detail else 3,
        )
    for i in range(4):
        a = i * pi / 2
        yield tube(
            "style",
            [[0, 0, 0], [1.2 * cos(a), 1.2 * sin(a), 3.6]],
            0.16,
            [0.75, 0.52, 0.04],
            5,
        )


def small_bee(stroke):
    for x, z, r, c in [
        (-4, -1, 4, [0.019, 0.012, 0.008]),
        (-3, -0.6, 3.7, [0.98, 0.52, 0.028]),
        (0, 0, 3.9, [0.98, 0.62, 0.033]),
        (1, 0, 3.65, [0.03, 0.024, 0.018]),
        (4, -0.6, 2.7, [0.018, 0.012, 0.009]),
    ]:
        yield oval("body", np.array([x, 0, z]), [r * 0.94, r, r], c, detail=4)
    for side in [-1, 1]:
        yield oval(
            "wing",
            np.array([-2, side * 5, 2 + stroke]),
            [2.4, 5.8, 0.22],
            [0.65, 0.59, 0.44],
            detail=4,
        )


def field():
    rng = np.random.default_rng(41)
    chunks = []

    def add(points, color):
        xyz = np.array(points, "f").reshape(-1, 3, 3)
        chunks.append((xyz, np.broadcast_to(color, (len(xyz), 3)).astype("f")))

    def ribbon(a, b, w, color):
        d = np.array(w)
        add(
            np.stack([a - d, a + d, b - d, b - d, b + d, a + d], axis=1),
            np.repeat(color, 2, axis=0),
        )

    def floor(x, y):
        return 0.000014 * (x**2 + y**2) + 7 * np.sin(x / 185) * np.sin(y / 250)

    x, y = np.meshgrid(np.arange(-2800, 4601, 48), np.arange(-1200, 5201, 48))
    p = np.stack((x, y, floor(x, y) - 2), axis=-1)
    add(
        np.stack(
            [p[:-1, :-1], p[1:, :-1], p[1:, 1:], p[1:, 1:], p[:-1, 1:], p[:-1, :-1]],
            axis=-2,
        ),
        rng.uniform(0.7, 1.2, ((x.shape[0] - 1) * (x.shape[1] - 1) * 2, 1))
        * [0.077, 0.135, 0.023],
    )
    for count, box in [
        (33000, [-1100, -330, 2500, 2400]),
        (11000, [-220, -155, 730, 380]),
    ]:
        x, y = rng.uniform(box[:2], box[2:], (count, 2)).T
        z = floor(x, y)
        a = np.c_[x, y, z - 3]
        b = a + rng.uniform([-16, -12, 9], [16, 12, 34], (count, 3))
        b[(x < 130) & (abs(y) < 120), 2] *= 0.36
        c = rng.uniform(0.46, 1.4, (count, 1)) * [0.12, 0.249, 0.036]
        add(np.stack([a - [2, 1, 0], a + [2, 1, 0], b], 1), c)
    for scarlet in (True, False):
        x, y = rng.uniform([-400, -55], [1900, 1900], (5300, 2)).T
        ok = (y > 85) | (x > 510) | ((x > 185) & (y > 46))
        x, y = x[ok], y[ok]
        z = floor(x, y)
        a = np.c_[x, y, z]
        b = a + rng.uniform([-9, -8, 29], [9, 8, 58 if scarlet else 75], a.shape)
        ribbon(a, b, [0.51, 0, 0], np.tile([0.068, 0.16, 0.021], (len(a), 1)))
        n = 5 if scarlet else 8
        theta = np.arange(n) * 2 * pi / n

        def ring(shift):
            return np.stack(
                [np.cos(theta + shift), np.sin(theta + shift), np.full(n, 0.19)], 1
            ) * (6 if scarlet else 3)

        add(
            (b[:, None, None, :] + np.stack([ring(-0.4), ring(0.4), ring(0) * 0], 1)),
            [0.92, 0.054, 0.013] if scarlet else [0.86, 0.84, 0.75],
        )
    # Cluster the poppies around stands separated by low grass.
    centers = rng.uniform([-900, 230], [2900, 3100], (61, 2))
    xy = np.vstack(
        [rng.normal(c, [128, 95], (23, 2)) for c in centers]
        + [rng.uniform([-280, 90], [850, 370], (39, 2))]
    )
    x, y = xy.T
    mask = (y > 85) & (np.linalg.norm(xy - CUP[:2], axis=1) > 85)
    x, y = x[mask], y[mask]
    base = np.c_[x, y, floor(x, y)]
    tips = base + rng.uniform([-26, -16, 90], [26, 22, 194], base.shape)
    ribbon(base, tips, [1.1, 0, 0], np.tile([0.072, 0.19, 0.083], (len(x), 1)))
    for i in range(6):
        a = mix(base, tips, 0.1 + 0.084 * i)
        b = a + rng.uniform([-46, -46, 7], [46, 46, 36], a.shape)
        ribbon(a, b, [3, 0, -1], np.tile([0.06, 0.19, 0.078], (len(a), 1)))
    tri, col = pack(poppy(False))
    for tip in tips:
        if tip[1] < 60:
            continue
        add(
            tri
            @ (pitch(rng.uniform(-0.6, 0.6)) @ yaw(rng.uniform(0, 6.28)))
            * rng.uniform(0.68, 1.28)
            + tip,
            col * [1, rng.uniform(0.72, 1.38), 1],
        )
    return tuple(np.concatenate(x) for x in zip(*chunks))


class Board(Route):
    draw = Take.draw

    def __init__(self):
        super().__init__()
        self.n = native()
        self.field = field()
        self.gold = pack(poppy())
        self.extras = [pack(small_bee(i)) for i in [-2, 1, 3]]
        self.rng = np.random.default_rng(90)
        self.visits = self.rng.uniform([510, 210, 115], [1450, 1320, 236], (57, 3))
        self.background = np.zeros((H, W, 3), "f")
        u = np.linspace(0, 1, H)[:, None, None]
        self.background[:] = (
            np.array([0.25, 0.46, 0.69]) * (1 - u) + np.array([0.92, 0.74, 0.39]) * u
        )

    def render(self, t):
        phase = (t * 169.35) % 1
        pose, rot, pos = self.worker(t, phase)
        center = pos + rot[2] * 5.5
        eye, target = self.camera(t, center)
        front = normalize(target - eye)
        right = normalize(np.cross(front, UP))
        up = np.cross(right, front)
        light = normalize(np.array([-0.48, -0.36, 0.79]))
        rgb = self.background.copy()
        depth = np.full((H, W), 1e8, "f")
        self.view = View(
            W,
            H,
            V(*eye),
            V(*right),
            V(*up),
            V(*front),
            V(*light),
            V(*light),
            W * 1.12,
            1,
            0.14,
            0,
            144,
            t,
            rgb.ctypes.data,
            depth.ctypes.data,
            None,
            0,
            V(1, 1, 1),
        )
        self.draw(*self.field, 0.38)
        if t < 13:
            self.draw(*pack(self.first.flower(clock(t)), 1000), 0.42)
        pos2 = cup(t)
        stem = np.linspace(0, 1, 16)[:, None]
        path = (
            CUP * [1, 1, 0] + UP * stem * pos2[2] + stem**2 * (pos2 - CUP) * [1, 1, 0]
        )
        self.draw(*pack([tube("stem", path, 1.04, [0.069, 0.206, 0.079])]))
        self.draw(self.gold[0] + pos2, self.gold[1], 0.59)
        if t < 26:
            body, col = pack(self.bee.mesh(pose), 1000)
            self.draw(body @ rot.astype("f") + pos.astype("f"), col, 0.14)
        else:
            tri, color = self.extras[int(t * FPS) % 3]
            self.draw(tri @ rot + center, color)
        if t >= 21.6:
            for i, anchor in enumerate(self.visits):
                q = t * (1.1 + 0.022 * i) + i * 1.79
                p = anchor + np.array([61 * cos(q), 43 * sin(q), 14 * sin(2 * q)])
                tri, color = self.extras[int(t * FPS + i) % 3]
                self.draw(tri @ yaw(q + pi / 2) + p, color)
        focus = np.linalg.norm(eye - target)
        blur = np.clip((abs(1 - focus / np.maximum(depth, 1)) - 0.135) * 2.3, 0, 1) * (
            1 - 0.67 * ramp(t, 22, 28)
        )
        im = np.uint8(255 * np.clip(rgb * 1.36, 0, 1) ** 0.455)
        im = cv2.resize(im, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        blur = cv2.resize(blur, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        soft = cv2.GaussianBlur(im, (19, 19), 3.3)
        return np.uint8(im * (1 - blur[:, :, None]) + soft * blur[:, :, None])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=DURATION)
    args = parser.parse_args()
    board = Board()
    root = OUT / "bee-block"
    root.mkdir(exist_ok=True)
    writer = ff.write_frames(
        str(root / f"{args.start}-{args.step}.mp4"),
        (W // 2, H // 2),
        fps=FPS / args.step,
        quality=9,
        macro_block_size=1,
        output_params=["-movflags", "+faststart"],
    )
    writer.send(None)
    try:
        for i in range(args.start * FPS, args.end * FPS, args.step):
            im = board.render(i / FPS)
            writer.send(im.tobytes())
            if i % 12 == 0:
                cv2.imwrite(str(root / f"{i}.jpg"), im[:, :, ::-1])
                print(i, flush=True)
    finally:
        writer.close()
