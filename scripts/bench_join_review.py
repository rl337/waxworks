"""Compare the independently projected wide texture and live foreground."""

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bench_take import FPS, OUT, H, Take, W


def review():
    take = Take()
    writer = ff.write_frames(
        str(OUT / "registration.mp4"),
        (2 * W, H),
        fps=FPS * 0.25,
        quality=8,
        macro_block_size=1,
    )
    writer.send(None)
    errors = []

    def compare(t, source, terrain, x, y):
        # Only score common, in-frame ground. Sky and hills belong to the
        # storm alone, and the lower rays leave the texture during the pan.
        valid = (x >= 0) & (x <= W - 1) & (y >= 281) & (y <= 321)
        if not valid.any():
            return
        projected = cv2.remap(source, x, y, cv2.INTER_LINEAR)
        diff = cv2.absdiff(projected, terrain)
        errors.append(diff[valid].mean())
        writer.send(np.hstack([projected, terrain]).tobytes())

    try:
        for i in range(58):
            take.frame(38 + i / FPS, layers=compare)
    finally:
        writer.close()
    print(
        f"Mean absolute RGB error in overlapping foreground {np.mean(errors):.2f} across {len(errors)} frames"
    )


if __name__ == "__main__":
    review()
