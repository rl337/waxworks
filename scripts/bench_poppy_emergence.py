"""Follow a vigorous California poppy in the Reed Bed growth take."""

import argparse

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bench_bee_sequence import pack
from bench_take import FPS, OUT, H, Take, W
from bench_timing import clock

from waxworks.environment.pimpernel import ramp
from waxworks.environment.plant_age import Plant


class Emergence(Take):
    adapt_to_night = False
    plant = Plant("poppy", age_days=0, seed=1)

    def framing(self, t, flower, landing):
        day = clock(t)
        rosette = ramp(day, 9, 59)
        stalk = ramp(day, 70, 130)
        height = 3 + 5 * ramp(day, 5, 14) + 17 * rosette + 68 * stalk
        distance = 30 + 54 * ramp(day, 5, 15) + 322 * rosette + 137 * stalk
        return (
            np.array([0.0, 0.0, height]),
            distance,
            0.53 + 0.43 * rosette - 0.29 * stalk,
            0.3 * stalk,
            1.12,
        )

    def illumination(self, t, raw):
        # Integrate daylight over the accelerated days of this short study.
        return 0.88, np.array([-0.48, -0.36, 0.8])

    def planting(self, t, grid):
        parts = self.plant.at(clock(t) - 5).parts()
        if parts:
            return pack(parts)


def main(proof):
    shot = Emergence()
    out = OUT / "poppies"
    out.mkdir(exist_ok=True)
    times = np.linspace(48, 128, 4001)
    days = [clock(t) for t in times]
    if not proof:
        writer = ff.write_frames(
            str(out / "poppy-growth.mp4"),
            (W, H),
            fps=FPS,
            quality=9,
            macro_block_size=1,
            output_params=["-movflags", "+faststart"],
        )
        writer.send(None)
    try:
        for i in [0, 36, 72, 120, 192, 240, 315, 359] if proof else range(360):
            day = np.interp(
                i / FPS,
                [0, 2, 4, 7, 9, 10, 11, 14, 15],
                [4.96, 10, 21, 76, 125, 138, 139.5, 141.87, 141.87],
            )
            t = np.interp(day, days, times)
            rgb = shot.frame(t, wind_time=50 + i / FPS)
            if proof:
                cv2.imwrite(str(out / f"p{i}.jpg"), rgb[:, :, ::-1])
            else:
                writer.send(np.ascontiguousarray(rgb).tobytes())
    finally:
        if not proof:
            writer.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--proof", action="store_true")
    main(parser.parse_args().proof)
