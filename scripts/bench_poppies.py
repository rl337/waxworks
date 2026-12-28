"""Compare California poppy forms, development and response to the same visitor."""

import argparse
from math import cos, sin

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bee_route import CUP, Route
from bench_bee_sequence import pack
from bench_take import OUT, Take, V, View, native, normalize

from waxworks.environment.california_poppy import GREEN, UP, Peduncle, Poppy, tube
from waxworks.environment.pimpernel import ramp


class Study:
    draw = Take.draw

    def __init__(self):
        self.n = native()

    def view_at(self, target, span, angle, aspect=1):
        w, h = int(900 * aspect), 900
        self.rgb = np.full((h, w, 3), (0.019, 0.039, 0.031), "f")
        self.depth = np.full((h, w), 1e8, "f")
        front = np.array([0, cos(angle), -sin(angle)])
        eye = target - front * span * 2
        light = normalize(np.array([-0.58, -0.61, 0.65]))
        self.view = View(
            w,
            h,
            V(*eye),
            V(1, 0, 0),
            V(*np.cross([1, 0, 0], front)),
            V(*front),
            V(*light),
            V(*light),
            2 * h,
            1,
            0.14,
            0,
            0,
            0,
            self.rgb.ctypes.data,
            self.depth.ctypes.data,
            None,
            0,
            V(1, 1, 1),
        )

    def image(self, width, height):
        a = cv2.resize(self.rgb, (width, height), interpolation=cv2.INTER_AREA)
        return np.uint8(255 * np.clip(a, 0, 1) ** 0.455)

    def forms(self, seed, angle):
        self.view_at(UP * 9, 74, angle)
        self.draw(*pack(Poppy.sample(seed).flower()), 0.38)
        return self.image(340, 330)

    def life(self, frame):
        p = Poppy.sample(1)
        t = frame / 24
        age = np.interp(
            t,
            [0, 2, 4, 6, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20],
            [
                6 - p.bloom_day,
                17 - p.bloom_day,
                60 - p.bloom_day,
                -14,
                -0.15,
                0.22,
                1,
                1.6,
                2,
                3.4,
                4.3,
                5.6,
                28,
                30,
                30.4,
                31,
            ],
        )
        day = age + p.bloom_day
        light = 1 - 0.98 * ramp(t, 10, 11) + 0.98 * ramp(t, 11, 12)
        span = np.interp(
            t,
            [0, 2, 4, 6, 7.9, 14, 16.8, 18, 20],
            [32, 60, 130, 182, 74, 78, 108, 116, 224],
        )
        center = np.interp(
            t,
            [0, 3, 4, 6, 7.9, 14, 16.8, 18, 20],
            [3, 10, 25, 62, 135, 135, 151, 152, 109],
        )
        self.view_at(
            np.array([9 * ramp(t, 4, 7), 0, center]),
            span,
            0.19
            + 0.63 * (1 - ramp(t, 4, 6))
            + 0.59 * (ramp(t, 8.7, 10) - ramp(t, 13, 15)),
            16 / 9,
        )
        self.draw(*pack(p.plant(day, light)), 0.37)
        return self.image(960, 540)


def caption(im, label):
    cv2.putText(
        im,
        label,
        (15, im.shape[0] - 16),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.54,
        (235, 233, 207),
        1,
        cv2.LINE_AA,
    )
    return im


def compare():
    study = Study()
    route = Route()
    out = OUT / "poppies"
    out.mkdir(exist_ok=True)
    gold, color = pack(Poppy.sample(1).flower())
    writer = ff.write_frames(
        str(out / "stems.mp4"), (1080, 560), fps=24, macro_block_size=1, quality=9
    )
    writer.send(None)
    try:
        for i in range(192):
            t = 15 + i / 24
            pose, rotation, origin = route.worker(t, (169.35 * t) % 1)
            path, tilt = route.stem.frame(min(t, 21.2), CUP)
            mesh, col = pack(route.bee.mesh(pose), 1000)
            local = (mesh @ rotation + origin - path[-1]) @ tilt.T
            panels = []
            for length in [85, 136.3, 170]:
                stem = Peduncle(length)
                tip = length * np.array([-sin(stem.lean), 0, cos(stem.lean)])
                path, tilt = stem.frame(t, tip)
                held, grip = stem.frame(min(t, 21.2), tip)
                study.view_at(np.array([-34, 0, 96]), 260, 0.68, 360 / 560)
                study.draw(*pack([tube("stem", path, stem.radius_mm, GREEN)]))
                study.draw(gold @ tilt + path[-1], color, 0.38)
                study.draw(local @ grip + held[-1], col, 0.14)
                im = study.image(360, 560)
                z = int(
                    280
                    + (96 - tip[2])
                    * cos(0.68)
                    * 560
                    / (260 + (96 - tip[2]) * sin(0.68) / 2)
                )
                cv2.line(im, (9, z), (38, z), (155, 174, 143), 1)
                im[:, 0] = [67, 92, 78]
                panels.append(
                    caption(im, f"{length:g} mm    dip {tip[2] - path[-1, 2]:.1f} mm")
                )
            frame = np.hstack(panels)
            if i == 70:
                cv2.imwrite(str(out / "stems.jpg"), frame[:, :, ::-1])
            writer.send(frame.tobytes())
    finally:
        writer.close()


def run(proof):
    s = Study()
    out = OUT / "poppies"
    out.mkdir(exist_ok=True)
    sheet = np.vstack(
        [np.hstack([s.forms(i, a) for i in [0, 1, 2, 5]]) for a in [0.96, 0.19]]
    )
    cv2.imwrite(str(out / "forms.png"), sheet[:, :, ::-1])
    if proof:
        images = [
            cv2.resize(s.life(t * 24), (295, 166))
            for t in [2, 4, 6, 8, 9, 10, 11, 14.9, 17, 18.5, 19, 20]
        ]
        cv2.imwrite(
            str(out / "check.jpg"),
            np.vstack([np.hstack(images[i : i + 3]) for i in range(0, 12, 3)])[
                :, :, ::-1
            ],
        )
        return
    writer = ff.write_frames(
        str(out / "lifecycle.mp4"),
        (960, 540),
        fps=24,
        macro_block_size=1,
        quality=9,
        output_params=["-movflags", "+faststart"],
    )
    writer.send(None)
    try:
        for i in range(480):
            writer.send(s.life(i).tobytes())
    finally:
        writer.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--load", action="store_true")
    args = parser.parse_args()
    if args.load:
        compare()
    else:
        run(args.proof)
