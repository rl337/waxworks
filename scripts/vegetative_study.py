"""Continue the germination camera and damp bed for one uninterrupted take."""

from contextlib import ExitStack
from functools import lru_cache

import imageio_ffmpeg
import numpy as np
from PIL import Image
from pimpernel_study import SIZE, N, packet
from pimpernel_study import camera as germination_camera
from soil_macro import FPS, render_frames, simulate, soil

from waxworks.environment.pimpernel import contact_shapes, ramp, surface
from waxworks.environment.pimpernel_growth import SECONDS, pose
from waxworks.production.checkpoints import atomic_json
from waxworks.rendering.metal_motion import MetalMotionProbe

COUNT = SECONDS * FPS
KEYS = [0, 56, 114, 180, 260, 352, 432, 518, 575]


def camera(t):
    start = germination_camera((N - 1) / FPS)
    widen = 0.21 * ramp(t, 0, 6) + 0.57 * ramp(t, 3, 15) + 0.22 * ramp(t, 10, 20)
    rise = ramp(t, 0.4, 20.6)
    end = ramp(t, 18, 24)
    return dict(
        target_x=start["target_x"] + 0.004 * rise + 0.009 * end,
        target_z=start["target_z"]
        + 0.017 * rise
        + 0.011 * end
        + 0.0028 * ramp(t, 1, 7),
        span=start["span"] + 0.073 * widen - 0.042 * end,
        tilt=start["tilt"] - 1.69 * ramp(t, 1.2, 18),
        distance=start["distance"] + 0.097 * widen - 0.055 * end,
        aperture=start["aperture"] + 0.0014 * widen - 0.00107 * end,
        focus_offset=start["focus_offset"] - 0.003 * rise + 0.0028 * end,
    )


@lru_cache(maxsize=1)
def surroundings():
    """Continue the original soil patch outside the seedling close-up."""
    rng = np.random.default_rng(340)
    xy = rng.uniform([-79, -39], [79, 132], (12500, 2))
    xy = np.vstack([xy, rng.uniform([-21, -17], [21, 19], (9100, 2))])
    xy = xy[(abs(xy[:, 0]) > 8.2) | (xy[:, 1] < -5.3) | (xy[:, 1] > 12.1)]
    x, y = xy.T
    z = (
        0.54 * np.sin(0.54 * x)
        + 0.58 * np.sin(0.35 * y + 0.4 * x)
        + rng.normal(-0.62, 0.34, len(x))
    )
    transition = np.clip((np.hypot(x, y) - 9) / 12, 0, 1)
    z = z * transition - 0.19 * (1 - transition)
    _, offsets, colors = soil(np.zeros(0))
    indices = rng.integers(0, 4300, len(z))
    clods = (
        offsets[indices, :20]
        * (rng.uniform(0.74, 1.53, len(z)) * (1 + 1.16 * transition))[
            :, None, None, None
        ]
    )
    normals = clods / np.linalg.norm(clods, axis=3, keepdims=True)
    pts = clods + np.column_stack([xy, z])[:, None, None, :]
    colors = colors.reshape(-1, 44, 3)[indices, :20] * 0.62
    x, y = np.meshgrid(np.linspace(-120, 120, 160), np.linspace(-90, 200, 186))
    z = rng.normal(-1.14, 0.25, x.shape) - 1.8 * np.exp(-(x * x + y * y) / 90)
    floor = surface(
        "ground",
        np.stack([x, y, z], axis=-1),
        np.array([0.064, 0.028, 0.013]) * rng.uniform(0.48, 1.54, x.shape + (1,)),
    )
    return (
        (np.vstack([pts.reshape(-1, 3, 3), floor[1]]) * 0.001).astype("<f4").tobytes(),
        np.vstack([colors.reshape(-1, 3), floor[2]]),
        np.rint(normals * 127).astype("i1").tobytes() + floor[3].tobytes(),
    )


def growth_packet(t):
    scene, rgb, normals, bumps = packet(t) if t < N / FPS else packet(t - N / FPS, pose)
    vertices, colors, extra = surroundings()
    scene.vertices += vertices
    scene.order = range(len(rgb) + len(colors))
    return (
        scene,
        np.vstack([rgb, colors]),
        normals + extra,
        np.r_[bumps, np.full(len(colors), 0.31)],
    )


def run(out, proof=False):
    out.mkdir(parents=True, exist_ok=True)
    track, r = simulate(stats={}, frames=N, collider=contact_shapes)
    # Render both phases against the same bed and hold the settled soil.
    frames = np.concatenate(
        [track, np.broadcast_to(track[-1], (COUNT, *track.shape[1:]))]
    )
    stats = {}

    def view(t):
        return germination_camera(t) if t < N / FPS else camera(t - N / FPS)

    def encoder(stack, name):
        path = out / (name + ".partial.mp4")
        writer = imageio_ffmpeg.write_frames(
            str(path), SIZE, fps=FPS, quality=9, codec="libx264", macro_block_size=1
        )
        writer.send(None)
        stack.callback(writer.close)
        return writer

    with ExitStack() as stack:
        if not proof:
            full = encoder(stack, "seed-to-buds")
            growth = encoder(stack, "vegetative")
        for i, pixels in render_frames(
            MetalMotionProbe(),
            [frames],
            r,
            SIZE,
            view,
            stats,
            plant_packet=growth_packet,
            rebuild=True,
            indices=[N - 1] + [N + j for j in KEYS] if proof else range(N + COUNT),
        ):
            if i - N in KEYS or i == N - 1:
                name = "handoff" if i == N - 1 else f"pose-{i - N:03}"
                Image.frombytes("RGB", SIZE, pixels).save(out / (name + ".png"))
            if not proof:
                full.send(pixels)
                if i >= N:
                    growth.send(pixels)
    if not proof:
        for name, n in [("vegetative", COUNT), ("seed-to-buds", N + COUNT)]:
            path = out / (name + ".partial.mp4")
            if imageio_ffmpeg.count_frames_and_secs(str(path))[0] != n:
                raise RuntimeError("Incomplete " + name + " take")
            path.replace(out / (name + ".mp4"))
    atomic_json(
        out / "report.json",
        dict(stats, frames=len(KEYS) + 1 if proof else COUNT + N, fps=FPS),
    )
