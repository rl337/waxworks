"""Continuous 70-second bee board. World positions in mm, times in seconds."""

import argparse
from math import cos, pi, sin

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bee_route import FPS, UP, mix, pollen_work
from bench_bee_sequence import OUT, Board, H, W, pack, tube

from waxworks.environment.california_poppy import Peduncle, Poppy
from waxworks.environment.flower_load import LIFT, TOUCH, pitch, yaw
from waxworks.environment.pimpernel import ramp

A, B, C = np.array([[922.0, 917, 207], [1125, 1000, 210], [1304, 1114, 220]])
HOME = np.array([-7.0, 0, 81])
STEM = Peduncle(length_mm=174, radius_mm=1.23, damping=0.29)
BUMP = 44.68
RELEASE = 44.76
TAKEOVER = 45.05
INBOUND = -0.63
LOADS = (
    ((20, 36, -6),),
    ((37.6, RELEASE, 5), (TAKEOVER, 47.5, 13)),
    ((40, 53.6, 7), (49, 54.18, -7)),
)


def frame(i, t):
    return STEM.frame(t, (A, B, C)[i], LOADS[i])


def curve(t, keys):
    # Cubic Hermite with centred tangents and stationary endpoints.
    for i, (a, p) in enumerate(keys[:-1]):
        b, q = keys[i + 1]
        if t > b:
            continue
        u = np.clip((t - a) / (b - a), 0, 1)
        prev, x = keys[max(0, i - 1)]
        nxt, y = keys[min(len(keys) - 1, i + 2)]
        v = (q - x) * (b - a) / (b - prev) if i else 0
        w = (y - p) * (b - a) / (nxt - a) if i + 2 < len(keys) else 0
        return mix(p, q, u * u * (3 - 2 * u)) + u * (1 - u) * ((1 - u) * v - u * w)
    return keys[-1][1]


def flight(t):
    return curve(
        t,
        [
            (24, np.array([609.0, 355, 190])),
            (26, np.array([723.0, 571, 193])),
            (29, A + [-85, -107, 57]),
            (31, A + [-35, -28, 36]),
            (32, A + [-17, -11, 35]),
            (33, A + [-31, -29, 50]),
            (35, B + [-80, -51, 56]),
            (36.6, B + [-30, -15, 38]),
            (37.6, B + [-6, 0, 12]),
            (44.8, B + [-6, 0, 12]),
            (45.25, B + [24, -17, 37]),
            (46, B + [38, -38, 56]),
            (47, C + [-89, -78, 40]),
            (49, C + [-29, -14, 46]),
            (51, C + [-16, -8, 35]),
            (54, C + [-34, -17, 46]),
            (56, C + [-51, -28, 50]),
            (58, C + [-108, -80, 62]),
            (60, np.array([1040.0, 798, 240])),
            (63, np.array([440.0, 207, 226])),
            (65, np.array([111.0, 35, 174])),
            (66.9, HOME + [14, -3, 30]),
            (67.5, HOME + [1, -2, 20]),
            (68.1, HOME + [-19, -3, 27]),
            (70, HOME + [-211, 43, 80]),
        ],
    )


class Patch(Board):
    groom_lead = True

    clearings = (A, B, C)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.cups = [pack(Poppy.sample(k).flower()) for k in [1, 5, 1]]
        self.home = pack(self.first.flower(0), 1000)

    def seated(self, t, i, start, end, angle, offset, phase):
        path, tilt = frame(i, t)
        u = float(
            np.interp(
                t,
                [start - 0.55, start, start + 0.55, end - 0.55, end, end + 0.55],
                [0.7, TOUCH, 2, 3, LIFT, 4.27],
            )
        )
        pose, r, o = self.next.local_pose(u, self.bee, phase, 1, working_curl=0.58)
        work = ramp(t, start+.12, start+.52)*(1-ramp(t,end-.48,end-.12))
        check = 0.
        if i == 2:
            # The resident checks first. The newcomer pauses, then leaves later.
            cue = 53.06 if angle == 0 else 53.17
            check = ramp(t,cue,cue+.11)*(1-ramp(t,cue+.16,cue+.44))
        pose, r, point = pollen_work(t+start, pose, r, o*1000, work, check)
        direction = yaw(angle)
        return (
            pose,
            r @ direction @ tilt,
            path[-1] + (point @ direction + offset + UP * 5.1) @ tilt,
        )

    def worker(self, t, phase):
        if t < 25:
            return super().worker(t, phase)
        pose, r, _ = self.next.local_pose(5, self.bee, phase, 1)
        a = curve(
            t,
            [
                (25, 1.13),
                (31, 0.69),
                (34, 0.11),
                (36, 0.56),
                (37.6, 0.0),
                (45, 0.0),
                (47, 0.85),
                (51, 0.06),
                (54, -2.21),
                (57, -2.1),
                (63, -2.6),
                (67, -pi),
            ],
        )
        r = pitch(-0.18 * sin(t * 4)) @ yaw(a)
        center = flight(t)
        if t < 27:
            _, old, pos = super().worker(t, phase)
            center = mix(pos + old[2] * 5.5, center, ramp(t, 25, 27))
        if 37 <= t <= 45.5:
            pose, seated, pos = self.seated(t, 1, 37.6, RELEASE, 0, np.zeros(3), phase)
            # A glancing strike pushes her towards the camera, off the rim.
            kick = curve(
                t,
                [
                    (BUMP, np.zeros(3)),
                    (44.80, np.array([6.0, -7, 2])),
                    (44.94, np.array([12.0, -17, 1])),
                    (45.07, np.array([15.0, -21, 7])),
                    (45.32, np.array([21.0, -23, 20])),
                ],
            )
            hold = ramp(t, 37, 37.6) * (1 - ramp(t, 44.96, 45.5))
            center = mix(center, pos + seated[2] * 5.5 + kick, hold)
            tip = sin(pi * ramp(t, BUMP, 45.15))
            bank = 0.72 * tip
            roll = np.array(
                [[1, 0, 0], [0, cos(bank), sin(bank)], [0, -sin(bank), cos(bank)]]
            )
            # Both headings are zero at the handoff, then turn into flight.
            recovery = ramp(t, 45.02, 45.5)
            elevation = np.arctan2(-seated[0, 2], seated[0, 0])
            r = (
                roll
                @ pitch(mix(elevation, -0.18 * sin(t * 4), recovery) + 0.42 * tip)
                @ yaw(a * recovery - 0.4 * tip)
            )
        return pose, r, center - 5.5 * r[2]

    def challenger(self, t, phase):
        # Arrive from the far side of the stem, behind the resident's left flank.
        angle = INBOUND * (1 - ramp(t, BUMP, 45.5))
        pose, r, o = self.seated(t, 1, TAKEOVER, 47.5, angle, np.zeros(3), phase)
        if t < TAKEOVER:
            path, tilt = frame(1, t)
            center = curve(
                t,
                [
                    (40.0, np.array([-420.0, 280, 130])),
                    (43.0, np.array([-144.0, 127, 69])),
                    (44.0, np.array([-66.0, 59, 29])),
                    (44.42, np.array([-38.0, 31, 32])),
                    (BUMP, np.array([-17.7, 7.3, 12.6])),
                    (44.80, np.array([-13.9, 4.7, 13.8])),
                    (TAKEOVER, np.array([-6.99, 0, 12.07])),
                ],
            )
            o = mix(path[-1] + center @ tilt - 5.5 * r[2], o, ramp(t, 44.85, TAKEOVER))
        return pose, r, o

    def camera(self, t, bee):
        if t <= 23.2:
            return super().camera(t, bee)
        eye0, look = super().camera(t, bee)
        start = ramp(t, 23.2, 29.6)
        focus = bee.copy()
        for i, on, off in [(0, 31, 32.4), (1, 37.6, 45.1), (2, 49, 55.3)]:
            weight = ramp(t, on - 1.65, on) * (1 - ramp(t, off, off + 2.25))
            path, _ = frame(i, t)
            anchor = mix(path[-1], (A, B, C)[i], 0.85) + UP * 12
            if i == 0:
                anchor += np.array([-17.0, -7, 12])
            if i == 1:
                anchor += np.array([-17.0, 0, 4]) * ramp(t, 39, 41)
            if i == 2:
                anchor += (
                    np.array([-19.0, 0, -9])
                    * ramp(t, 48.6, 49.7)
                    * (1 - ramp(t, 53.6, 54.35))
                )
                anchor += np.array([23.0, 0, 12]) * ramp(t, 53.6, 55.6)
            focus = mix(focus, anchor, weight)
        focus = mix(focus, HOME + UP * 2, ramp(t, 66.7, 68.15))
        span = curve(
            t,
            [
                (23, 290.0),
                (26, 260.0),
                (30, 118.0),
                (32, 126.0),
                (35, 110.0),
                (38, 82.0),
                (43, 93.0),
                (44.9, 100.0),
                (47, 161.0),
                (50, 85.0),
                (52, 88.0),
                (54, 125.0),
                (55, 148.0),
                (57, 130.0),
                (61, 192.0),
                (65, 116.0),
                (67, 65.0),
                (69.9, 39.0),
            ],
        )
        angle = curve(
            t,
            [
                (23, 0.62),
                (30, 0.37),
                (38, -0.22),
                (45, 0.18),
                (50, 0.3),
                (55, -0.13),
                (60, -1.04),
                (64, -0.8),
                (68, -0.12),
            ],
        )
        tilt = (
            0.62
            + 0.22 * ramp(t, 36, 42)
            - 0.17 * ramp(t, 45, 47)
            + 0.2 * ramp(t, 48, 52)
            - 0.3 * ramp(t, 55, 59)
            + 0.26 * ramp(t, 64, 68)
        )
        front = np.array([sin(angle) * cos(tilt), cos(angle) * cos(tilt), -sin(tilt)])
        return mix(eye0, focus - front * span * 1.12, start), mix(look, focus, start)

    def encounters(self, t, pose, rot, pos, eye):
        def drawbee(pose, r, o, sampler=None):
            self.draw_visible_worker(pose, r, o, int(t * 24), sampler, self.wing_blur is not None, lead=sampler is None)

        drawbee(pose, rot, pos)
        if t > 60:
            self.draw(*self.home, 0.42)
        for i, (tri, col) in enumerate(self.cups):
            path, r = frame(i, t)
            self.draw(*pack([tube("stem", path, 1.23, [0.065, 0.21, 0.09])]))
            self.draw(tri @ r + path[-1], col, 0.4)
        for j, (i, start, end, a) in enumerate(
            [
                (0, 20, 36, pi),
                (1, TAKEOVER, 47.5, 0),
                (2, 40, 53.6, 0),
                (2, 49, 54.18, pi),
            ]
        ):
            if t < start - 4 or t > end + 3:
                continue
            phase = (t * (166.8 + j) + 0.25 * j) % 1
            offset = np.zeros(3)

            # Bind the individual beat and pose before the loop advances.
            def sample(s, i=i, start=start, end=end, a=a, j=j):
                phase = (s * (166.8 + j) + 0.25 * j) % 1
                return self.seated(t, i, start, end, a, np.zeros(3), phase)[0]

            if i == 1 and t <= end:
                drawbee(*self.challenger(t, phase), sample)
                continue
            if i == 2:
                offset[0] = (-1 if j == 2 else 1) * (2.4 - 1.78*ramp(t, 52, 53.06) + 1.45*ramp(t, 53.14, 53.57))
            p, r, o = self.seated(t, i, start, end, a, offset, phase)
            d = max(start - t, t - end, 0)
            if d:
                sign = 1 if t > end and i != 2 else -1
                w = ramp(d, 0, 0.68)
                o += np.array(
                    [
                        sign * min(420, 48 * d * d + 17 * d),
                        sign * 23 * d * sin(3 * d),
                        w * 31 + 24 * d,
                    ]
                ) @ yaw(a)
                if i == 2 and t > end:
                    turn = yaw(pi * ramp(d, 0, 0.68))
                    o += 5.5 * (r[2] - (r @ turn)[2])
                    r = r @ turn
            drawbee(p, r, o, sample)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=70)
    args = parser.parse_args()
    board = Patch()
    root = OUT / "bee-patch"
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
