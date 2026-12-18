"""Recreate UHD focus and wing studies independently of the movie cache."""

import argparse
import ctypes as ct
from time import perf_counter

import bench_take as bt
import cv2
import numpy as np
from reed_lens import defocus
from reed_production import visit_board

from waxworks.actions import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.rendering.macro_lens import MotionBlur

SIZE = (3840, 2160)


def focus(out):
    """Move focus at fixed projection across each automatic flower threshold."""
    native = bt.native()
    w, h = SIZE
    xyz = np.array([[0, 0, -25], [0, 0, 0]], "f")
    sun = bt.V(*bt.normalize(np.array([-0.6, -0.2, 0.7])))
    for edge in (9, 42, 155):
        distance = w * 6 / (edge * 2)
        for k, scale in enumerate(
            (0.86, 0.88, 0.91, 0.94, 0.97, 0.9999, 1, 1.0001, 1.03)
        ):
            rgb = np.zeros((h, w, 3), "f")
            depth = np.full((h, w), 1e8, "f")
            view = bt.View(
                w,
                h,
                bt.V(0, 0, distance),
                bt.V(1, 0, 0),
                bt.V(0, 1, 0),
                bt.V(0, 0, -1),
                sun,
                sun,
                w,
                1,
                0,
                0,
                0,
                0,
                rgb.ctypes.data,
                depth.ctypes.data,
            )
            # Twice the boundary radius, with a two-pixel blur at scale 1.
            view.pupil = 2
            view.focus = 1 / (1 / (distance - 6) + 2 / scale / w)
            start = perf_counter()
            native.wildflowers(ct.byref(view), 1, xyz.ctypes.data, 1, 0)
            elapsed = perf_counter() - start
            image = defocus(native, rgb, depth, view.focus, w, pupil=view.pupil)
            print(
                edge,
                scale,
                rgb[:, :, 0].sum(),
                image[:, :, 0].sum(),
                elapsed,
                flush=True,
            )
            half = 2 * edge + 18
            crop = image[
                h // 2 - half : h // 2 + half, w // 2 - half : w // 2 + half, ::-1
            ]
            cv2.imwrite(
                str(out / f"focus{edge}-{k}.png"),
                np.uint8(np.clip(crop, 0, 1) ** 0.455 * 255),
            )


def wings(out):
    """Separate vein diameter, shutter duration and wing phase in a dorsal view."""
    assets = build_injector(WaxworksConfig()).inject(AssetActions)
    board = visit_board(SIZE)
    board.draw_plants = lambda t: None
    board.draw_ground = lambda: None
    board.visits = []
    t = 2.0
    _, axes, origin = board.worker(t, 0)
    target = origin + 4 * axes[2]
    optics = (target + 33 * axes[2] - 7 * axes[0], target, axes[0], 0.89)
    board.motion_fps = 24
    rate = 169.35
    for i, (vein, beats, phase) in enumerate(
        (
            (0.6, 0, 0),
            (1.4, 0, 0),
            (1, 0, 0),
            (1, 1, 0),
            (1, 0.25, 0),
            (1, 0, 0.25),
            (1, 0, 0.5),
            (1, 0, 0.75),
            (1, 1, 1),
        )
    ):
        board.bee = assets.bumblebee(
            length_m=0.016, density=2.0, pollen=0.28, seed=41, vein_radius=vein
        )
        board.wing_blur = MotionBlur(4, beats * 360 * board.motion_fps / rate)
        start = perf_counter()
        image = board.render(t + phase / rate, optics=optics if i < 8 else None)
        cv2.imwrite(str(out / f"bee{i}.png"), image[:, :, ::-1])
        print(i, vein, beats, phase, perf_counter() - start, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("focus", "wings"))
    study = parser.parse_args().study
    directory = bt.OUT / "review-2-3" / study
    directory.mkdir(parents=True, exist_ok=True)
    {"focus": focus, "wings": wings}[study](directory)
