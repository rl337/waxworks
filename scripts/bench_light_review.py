"""Review the encoded continuous study at playback cadence, with no audio."""

import argparse
from pathlib import Path

import cv2
import imageio_ffmpeg as ff
import numpy as np


def measure(path):
    stream = ff.read_frames(str(path), pix_fmt="gray", bpp=1)
    meta = next(stream)
    width, height = meta["size"]
    if meta["fps"] != 24:
        raise ValueError("Review requires the 24 fps export")
    tiles = []
    for data in stream:
        y = np.frombuffer(data, np.uint8).reshape(height, width)
        tiles.append(cv2.resize(y, (16, 9), interpolation=cv2.INTER_AREA))
    if len(tiles) not in (91 * 24, 99 * 24):
        raise ValueError(f"Expected 2184 or 2376 frames, saw {len(tiles)}")
    return np.array(tiles, dtype=float)


def report(tiles):
    mean = tiles.mean(axis=(1, 2))
    for start, end in [
        (29, 38),
        (38, 46),
        (46, 74),
        (74, 80),
        (80, 90),
        (90, 108),
        (108, 120),
        (120, 128),
    ]:
        lo, hi = (start - 29) * 24, (end - 29) * 24
        if lo >= len(mean):
            break
        section = mean[lo:hi]
        delta = abs(np.diff(mean[lo - 1 if lo else 0 : hi]))
        local = abs(np.diff(tiles[lo - 1 if lo else 0 : hi], axis=0)).max(axis=(1, 2))
        origin = max(1, lo)
        print(
            f"{start}-{end} range {section.min():.1f}-{section.max():.1f}  "
            f"step {delta.max():.2f} at {29 + (origin + delta.argmax()) / 24:.3f}  "
            f"tile {local.max():.1f} at {29 + (origin + local.argmax()) / 24:.3f}"
        )
    changes = np.diff(mean)
    print("Largest changes in consecutive frames after storm")
    print(
        [
            (round(29 + (int(k) + 1) / 24, 3), round(float(changes[k]), 2))
            for k in (np.argsort(abs(changes[215:]))[-10:] + 215)
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("movie", type=Path)
    args = parser.parse_args()
    report(measure(args.movie))
