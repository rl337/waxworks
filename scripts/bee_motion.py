"""Sample the moving wing surfaces against a shared, opaque scene depth buffer."""

import numpy as np

from waxworks.rendering.macro_lens import MotionBlur


def wing_exposure(
    board, rgb, depth, t, transform, origin, modifier, fps, *, sampler=None, guest=False
):
    from bench_bee_sequence import pack

    # Hold the root transform at this camera sample. Evaluate only wing articulation.
    times = modifier.times(t, fps)
    if sampler is None:

        def sampler(s):
            return board.worker(t, (s * 169.35) % 1)[0]

    poses = [sampler(s) for s in times]
    if all(p.stroke == poses[0].stroke and p.spread == poses[0].spread for p in poses):
        poses = poses[:1]

    def geometry(p):
        tri, color = pack(board.bee.wing_mesh(p), 1000)
        if guest:
            color = color * [1, 0.73, 0.52]
        return tri @ transform + origin, color

    if len(poses) == 1:
        board.draw(*geometry(poses[0]), 0.14)
        return
    # Bound the swept volume by its sampled vertices, including the veins.
    batches = [geometry(p) for p in poses]
    v = board.view
    x0, y0, x1, y1 = v.w, v.h, 0, 0
    for tri, _ in batches:
        vec = tri.reshape(-1, 3) - np.asarray(v.eye)
        d = vec @ np.asarray(v.front)
        if d.min() <= 0.001:
            x0, y0, x1, y1 = 0, 0, v.w, v.h
            break
        x = v.w / 2 + v.f * (vec @ np.asarray(v.right)) / d
        y = v.h / 2 - v.f * (vec @ np.asarray(v.up)) / d
        x0, y0 = min(x0, int(x.min()) - 2), min(y0, int(y.min()) - 2)
        x1, y1 = max(x1, int(x.max()) + 3), max(y1, int(y.max()) + 3)
    if x0 >= v.w or y0 >= v.h or x1 <= 0 or y1 <= 0:
        return
    box = np.s_[max(0, y0) : y1, max(0, x0) : x1]
    base, z = rgb[box].copy(), depth[box].copy()
    total = np.zeros_like(base)
    for tri, color in batches:
        board.draw(tri, color, 0.14)
        total += rgb[box]
        depth[box] = z
        rgb[box] = base
    rgb[box] = total / len(batches)


def stabilise(board, fps=24, radius=8):
    """Symmetric camera smoothing preserves timing and avoids tracking lag."""
    from functools import lru_cache

    original = board.camera

    @lru_cache(maxsize=128)
    def key(i):
        t = min(70, max(0, i / fps))
        _, r, p = board.worker(t, 0.0)
        return np.array(original(t, p + r[2] * 5.5))

    weights = np.hanning(radius * 2 + 3)[1:-1]
    weights /= weights.sum()

    @lru_cache(maxsize=64)
    def filtered(i):
        return np.tensordot(
            weights, [key(k) for k in range(i - radius, i + radius + 1)], axes=1
        )

    def camera(t, bee):
        x = t * fps
        i = int(np.floor(x))
        u = x - i
        a, b, c, d = [filtered(j) for j in range(i - 1, i + 3)]
        smoothed = b + 0.5 * u * (
            (c - a) + u * ((2 * a - 5 * b + 4 * c - d) + u * (3 * (b - c) + d - a))
        )
        # Pin the shot joins exactly.
        w = min(1.0, max(0.0, min(t, 70 - t)))
        w = w * w * (3 - 2 * w)
        if w < 1:
            smoothed = w * smoothed + (1 - w) * np.array(original(t, bee))
        return tuple(smoothed)

    board.camera = camera


def preview():
    import imageio_ffmpeg as ff
    from bench_bee_patch import Patch
    from reed_draft import ROOT

    board = Patch()
    stabilise(board)
    board.wing_blur = MotionBlur(4, 360 * 60 / 169.35)
    board.motion_fps = 60
    writer = ff.write_frames(
        str(ROOT / "tracking-60.mp4"),
        (768, 432),
        fps=60,
        codec="libx264",
        output_params=["-crf", "14"],
    )
    writer.send(None)
    try:
        for i in range(300):
            writer.send(board.render(10.5 + i / 60).tobytes())
    finally:
        writer.close()


def camera_shutter(board, t, fps, policy):
    """Track nine rays at three depths to measure translation, roll and turning."""

    def view(s):
        _, r, p = board.worker(s, 0.0)
        eye, target = board.camera(s, p + 5.5 * r[2])
        distance = np.linalg.norm(target - eye)
        front = (target - eye) / distance
        right = np.cross(front, [0.0, 0.0, 1.0])
        right /= np.linalg.norm(right)
        return eye, np.stack([right, np.cross(right, front), front]), distance

    eye, basis, distance = view(t)
    width, height = (x // 2 for x in board.size)
    focal = 1.12 * width
    anchors = np.array(
        [
            [u * width / focal, v * height / focal, 1.0]
            for u in (-0.45, 0, 0.45)
            for v in (-0.45, 0, 0.45)
        ]
    )
    world = eye + np.vstack([anchors @ basis * distance * d for d in (0.7, 1.0, 3.0)])

    def project(s):
        origin, axes, _ = view(s)
        local = (world - origin) @ axes.T
        if np.any(local[:, 2] <= 0):
            return np.full((len(world), 2), np.nan)
        return focal * local[:, :2] / local[:, 2:]

    return policy.select(project, t, fps)


def adaptive_preview():
    from collections import Counter

    import imageio_ffmpeg as ff
    from bench_bee_patch import Patch
    from reed_draft import ROOT
    from reed_shutter import exposed_frame

    from waxworks.rendering.macro_lens import AdaptiveShutter

    board = Patch()
    stabilise(board)
    policy = AdaptiveShutter(2, MotionBlur(3, 144))
    writer = ff.write_frames(
        str(ROOT / "tracking-adaptive.mp4"),
        (768, 432),
        fps=24,
        codec="libx264",
        output_params=["-crf", "14"],
    )
    writer.send(None)
    counts = Counter()
    try:
        for frame in range(8 * 24, 16 * 24):
            blur = camera_shutter(board, frame / 24, 24, policy)
            counts[1 << blur.subdivisions] += 1
            board.wing_blur = MotionBlur(
                max(1, 4 - blur.subdivisions), 360 * 24 / 169.35
            )
            writer.send(
                exposed_frame(
                    board.render, frame, blur.subdivisions, blur.angle
                ).tobytes()
            )
    finally:
        writer.close()
    print(counts)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--adaptive", action="store_true")
    (adaptive_preview if parser.parse_args().adaptive else preview)()
