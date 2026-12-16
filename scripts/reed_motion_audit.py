"""Measure moving features on existing proxies, without using flow to generate frames."""

import argparse

import cv2
import numpy as np
from reed_draft import ROOT, SIZE, segment

from waxworks.rendering.macro_lens import AdaptiveShutter, MotionBlur
from waxworks.rendering.viewport_motion import ViewportMotion


def audit(seconds, render=False):
    policy = AdaptiveShutter(3, MotionBlur(3, 144))
    metric = ViewportMotion()
    for s in seconds:
        cap = cv2.VideoCapture(str(segment(s)))
        prev = None
        samples = []
        decisions = []
        readings = []
        while True:
            ok, img = cap.read()
            if not ok:
                break
            curr = cv2.cvtColor(
                cv2.resize(img, (640, 360), interpolation=cv2.INTER_AREA),
                cv2.COLOR_BGR2RGB,
            )
            if prev is not None:
                speeds = metric.measure(prev, curr, SIZE)
                if speeds is not None:
                    readings.append(speeds)
                decisions.append(metric.select(speeds, policy))
                samples.append(1 << decisions[-1].subdivisions)
            prev = curr
        cap.release()
        if len(samples) != 23:
            raise ValueError(f"Incomplete take {s}")
        if render:
            # Protect motion onset and release by looking in both directions.
            levels = [b.subdivisions for b in decisions]
            plan = [max(levels[max(i - 1, 0) : i + 1]) for i in range(24)]
            growth(s, plan, policy.limit.angle)
        print(
            s,
            len(readings),
            np.round(np.median(readings, axis=0), 2) if readings else None,
            np.bincount(samples, minlength=9)[[1, 2, 4, 8]],
            flush=True,
        )


def growth(s, plan, angle):
    from bench_take import Take
    from reed_draft import encode, plate
    from reed_shutter import exposed_frame

    if not 39 <= s < 128:
        raise ValueError("Select a complete growth second inside the shot")
    board = Take(plate_factory=plate, size=SIZE, ss=2)
    encode(
        s,
        (
            exposed_frame(board.frame, s * 24 + i, level, angle)
            for i, level in enumerate(plan)
        ),
        path=ROOT / f"adaptive-growth-{s}.mp4",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("seconds", nargs="+", type=int)
    parser.add_argument("--render-growth", action="store_true")
    args = parser.parse_args()
    audit(args.seconds, args.render_growth)
