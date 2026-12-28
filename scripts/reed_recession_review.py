"""Render the storm recession through the seed reveal on the film clock."""

import time

import bench_take as bt
import imageio_ffmpeg as ff
import numpy as np
import storm_study


def review(render, rate):
    """CPU motion check. Use the uncompressed last storm plate for the tilt."""
    out = bt.OUT / "review-2-4"
    out.mkdir(exist_ok=True, parents=True)
    start = time.perf_counter()

    def weather(frame):
        return np.asarray(render(frame * rate / 24, samples=144, seek=True))

    take = bt.Take(plate_factory=lambda: [weather(911)], size=(576, 324), ss=2)
    video = ff.write_frames(
        str(out / "Reed-Bed-recession.mp4"),
        take.size,
        fps=24,
        codec="libx264",
        macro_block_size=1,
        output_params=["-crf", "15", "-movflags", "+faststart"],
        quality=None,
    )
    video.send(None)
    try:
        for frame in range(31 * 24, 48 * 24):
            t = frame / 24
            if frame < 912:
                image = take.composite_wide(weather(frame), t)
            else:
                image = take.frame(t)
            video.send(image.tobytes())
            if frame % 24 == 0:
                print(t, time.perf_counter() - start, flush=True)
    finally:
        video.close()


if __name__ == "__main__":
    approach = storm_study.StormApproach()
    storm_study.run(
        True,
        True,
        approach.initial,
        "recession",
        approach=approach,
        cluster="opening",
        charged=True,
        schedule=review,
    )
