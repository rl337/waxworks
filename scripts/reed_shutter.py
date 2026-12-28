"""Compare instantaneous and finite exposures without changing the draft cache."""

import argparse

import numpy as np
from PIL import Image
from reed_draft import ROOT

from waxworks.rendering.macro_lens import MotionBlur


def exposed_frame(render, frame, level, angle):
    # Undo the board's display power curve before averaging. Highlights already clip.
    linear = (np.arange(256, dtype="f") / 255) ** (1 / 0.455)
    mean = MotionBlur(level, angle).apply(
        lambda t: linear[np.asarray(render(t))], frame / 24, 24
    )
    return np.rint(255 * np.clip(mean, 0, 1) ** 0.455).astype("uint8")


def compare(name, render, frame, level, angle):
    sharp = Image.fromarray(np.asarray(render(frame / 24)))
    exposed = Image.fromarray(exposed_frame(render, frame, level, angle))
    for label, img in (("instant", sharp), ("shutter", exposed)):
        img.save(ROOT / f"{name}-{label}.png", compress_level=2)


def clouds():
    from storm_study import StormApproach, run

    def schedule(render, rate):
        compare(
            "cloud",
            lambda t: render(t * rate, samples=216, seek=True),
            291,
            3,
            180,
        )

    approach = StormApproach()
    run(
        True,
        True,
        approach.initial,
        "cluster-opening-initial",
        approach=approach,
        cluster="opening",
        charged=True,
        schedule=schedule,
    )


# One hero wingbeat. Short enough to hold the head as the camera tracks.
BEAT_ANGLE = 360 * 24 / 169.35


def flight(board):
    import imageio_ffmpeg as ff

    writer = ff.write_frames(
        str(ROOT / "flight-shutter.mp4"),
        (1536, 432),
        fps=24,
        codec="libx264",
        output_params=["-crf", "15"],
    )
    writer.send(None)
    try:
        for f in range(24, 72):
            sharp = board.render(f / 24)
            exposed = exposed_frame(board.render, f, 4, BEAT_ANGLE)
            writer.send(np.hstack((sharp, exposed)).tobytes())
    finally:
        writer.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("subject", choices=("bee", "cloud", "flight", "partial"))
    ROOT.mkdir(parents=True, exist_ok=True)
    subject = parser.parse_args().subject
    if subject == "flight":
        from bench_bee_patch import Patch

        flight(Patch())
    elif subject in ("bee", "partial"):
        from bench_bee_patch import Patch

        board = Patch(size=(7680, 4320), density=1.0)
        compare(
            subject,
            board.render,
            42,
            5,
            144 if subject == "bee" else BEAT_ANGLE,
        )
    else:
        clouds()
