"""Play the current moon crossing at delivery cadence and shutter."""

from functools import partial

import cv2
import imageio_ffmpeg as ff
import numpy as np
from reed_exposure import expose, load_plan
from reed_film_review import bt

from waxworks.environment.draba_temporal import DrabaLeaves

OUT = bt.OUT / "review-3-33"
SIZE = (960, 540)
FRAMES = range(2088, 2160)


def render():
    OUT.mkdir(exist_ok=True, parents=True)
    scene = bt.Take(
        plate_factory=lambda: [
            cv2.imread(str(OUT.parent / "review-3-27/sky911.png"))[:, :, ::-1]
        ],
        size=SIZE,
        ss=2,
    )
    blades = DrabaLeaves()
    scene.temporal_leaves = partial(blades.generate, blades.transform.evaluate)
    levels = load_plan()
    for f in FRAMES:
        im = expose(scene.frame, f, levels[f])
        assert cv2.imwrite(str(OUT / f"{f}.png"), im[:, :, ::-1])
        print(f, levels[f], flush=True)


def encode():
    writer = ff.write_frames(
        str(OUT / "Reed-Bed-Moonset-Eased.mp4"),
        SIZE,
        fps=24,
        codec="libx264",
        quality=None,
        macro_block_size=1,
        output_params=["-crf", "14", "-movflags", "+faststart"],
    )
    writer.send(None)
    try:
        for f in FRAMES:
            image = cv2.imread(str(OUT / f"{f}.png"))
            writer.send(np.ascontiguousarray(image[:, :, ::-1]).tobytes())
    finally:
        writer.close()


if __name__ == "__main__":
    render()
    encode()
