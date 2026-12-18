"""Inspect fragment support in the production bed with a low camera."""

import bench_take as bt
import cv2


def review():
    out = bt.OUT / "review-3-6" / "contact"
    out.mkdir(parents=True, exist_ok=True)
    take = bt.Take(plate_factory=None, size=(3840, 2160), ss=2)
    time = 46
    u = bt.stage(time) * 10
    k = min(int(u), 149)
    delta = take.motion[k] + (u - k) * (take.motion[k + 1] - take.motion[k])
    owner, xyz, _ = take.organic
    start = 0
    for kind, count in take.fragments[:4]:
        section = slice(start, start + count)
        start += count
        if kind == "leaf":
            continue
        points = xyz[section] + delta[owner[section], None, :]
        target = (points.min((0, 1)) + points.max((0, 1))) / 2
        for label, yaw in (("side", 0.12), ("end", 1.6)):
            take.framing = lambda *args: (target, 4.6, 0.36, yaw, 1.65)
            image = take.frame(time)
            cv2.imwrite(str(out / f"{kind}-{label}.png"), image[:, :, ::-1])


if __name__ == "__main__":
    review()
