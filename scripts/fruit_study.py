"""Paired Metal studies of the reproductive shoot and its neighbours."""

from contextlib import ExitStack
from functools import lru_cache
from types import SimpleNamespace

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pimpernel_study import SIZE, N, packet
from soil_macro import FPS, render_frames, simulate, soil
from soil_rounding import rounded
from vegetative_study import camera as growth_camera
from vegetative_study import surroundings

from waxworks.environment.germination import seating_height
from waxworks.environment.pimpernel import contact_shapes, ramp, surface
from waxworks.environment.pimpernel import pose as seedling
from waxworks.environment.pimpernel_fruit import (
    GRAVITY,
    RELEASE,
    SECONDS,
    flower_frame,
    pose,
)
from waxworks.environment.pimpernel_growth import pose as growing
from waxworks.environment.plant_patch import AIRA, DRABA, POA, neighbours, patch_seed
from waxworks.production.checkpoints import atomic_json
from waxworks.rendering.metal_motion import MetalMotionProbe

COUNT = SECONDS * FPS
PATCH_SECONDS = 24
MIXED = PATCH_SECONDS * FPS
KEYS = [
    0,
    21,
    42,
    63,
    140,
    192,
    204,
    223,
    252,
    263,
    270,
    280,
    299,
    322,
    371,
    396,
    420,
    445,
    467,
    484,
    490,
    504,
    575,
]
WIDE = [
    0,
    8,
    15,
    21,
    26,
    33,
    42,
    55,
    83,
    98,
    120,
    165,
    201,
    214,
    220,
    228,
    252,
    288,
    324,
    365,
    398,
    421,
    433,
    442,
    449,
    457,
    473,
    482,
    505,
    511,
    575,
]


@lru_cache(maxsize=1)
def bed(patch=False):
    """Extend the distant soil and subdivide the landing patch."""
    vertices, colors, normals = surroundings()
    rng = np.random.default_rng(613)
    base = np.frombuffer(vertices, "<f4").reshape(-1, 3, 3) * 1000
    n = len(normals) // 9
    # The existing outer floor follows the clod triangles.
    count = (n - 2 * 159 * 185) // 20
    cages = base[: count * 20].reshape(-1, 20, 3, 3)
    centre = cages.mean((1, 2))
    if patch:
        # Nestle the opening grain in fine soil rather than a large clod.
        radial = np.linalg.norm(centre[:, :2] - [-36, 5], axis=1)
        cages = cages.copy()
        cages[:, :, :, 2] -= np.clip((5 - radial) / 2, 0, 1)[:, None, None] * 2.6
        base = base.copy()
        base[: count * 20] = cages.reshape(-1, 3, 3)
    near = np.linalg.norm(centre[:, :2] - [30, -6], axis=1) < 13
    fine, fn = rounded(cages[near], 2)
    keep = np.r_[np.repeat(~near, 20), np.ones(n - count * 20, bool)]
    # Sand and small aggregates partially bury the larger clods.
    _, offsets, palette = soil(np.zeros(0))
    ids = rng.integers(0, 4000, 3200)
    xy = rng.uniform([18, -16], [42, 5], (len(ids), 2))
    z = (
        -0.19
        + 0.22 * np.sin(0.75 * xy[:, 0])
        + 0.16 * np.cos(xy[:, 1])
        + rng.normal(0, 0.11, len(ids))
    )
    grit, gn = rounded(
        offsets[ids, :20] * rng.uniform(0.44, 1.26, (len(ids), 1, 1, 1)), 1
    )
    grit += np.column_stack([xy, z])[:, None, None, :]
    if patch:
        local = np.random.default_rng(1523)
        pos = local.uniform([-47, -4], [-25, 14], (len(ids), 2))
        # Keep a shallow depression beneath the grain.
        dist = np.linalg.norm(pos - [-36, 5], axis=1)
        dz = local.normal(-0.25, 0.075, len(ids)) - 0.10 * np.exp(-(dist**2))
        dz -= np.clip((0.8 - dist) / 0.4, 0, 1) * 0.23
        grit += np.column_stack((pos - xy, dz - z))[:, None, None, :]
    x, y = np.meshgrid(np.linspace(-260, 260, 301), np.linspace(-120, 360, 301))
    height = rng.normal(-1.68, 0.52, x.shape) + 0.54 * np.sin(x * 0.29) * np.cos(
        y * 0.42
    )
    floor = surface(
        "terrain",
        np.stack([x, y, height], axis=-1),
        np.array([0.064, 0.027, 0.011]) * rng.uniform(0.26, 1.74, x.shape + (1,)),
    )
    xy = rng.uniform([-139, -74], [139, 213], (17000, 2))
    xy = xy[(abs(xy[:, 0]) > 72) | (xy[:, 1] > 121) | (xy[:, 1] < -36)]
    indices = rng.integers(0, 4000, len(xy))
    outer = offsets[indices, :20] * rng.uniform(2.3, 6.4, (len(xy), 1, 1, 1))
    on = outer / np.linalg.norm(outer, axis=-1, keepdims=True)
    outer += np.column_stack([xy, rng.normal(-0.72, 0.51, len(xy))])[:, None, None, :]
    points = np.vstack(
        [
            base[keep],
            fine.reshape(-1, 3, 3),
            grit.reshape(-1, 3, 3),
            floor[1],
            outer.reshape(-1, 3, 3),
        ]
    )
    shades = palette.reshape(-1, 44, 3)[:, 0]
    rgb = np.vstack(
        [
            colors[keep],
            np.repeat(colors[: count * 20 : 20][near], fine.shape[1], 0),
            np.repeat(shades[ids] * 0.79, grit.shape[1], 0),
            floor[2],
            np.repeat(shades[indices] * 0.61, 20, 0),
        ]
    )
    packed = (
        np.frombuffer(normals, "i1").reshape(-1, 9)[keep].tobytes()
        + fn.tobytes()
        + gn.tobytes()
        + floor[3].tobytes()
        + np.rint(on * 127).astype("i1").tobytes()
    )
    return (points * 0.001).astype("<f4").tobytes(), rgb, packed


@lru_cache(maxsize=1)
def landing_heights():
    # Sample the rendered clods beneath a spherical seed contact envelope.
    ground = np.frombuffer(bed()[0], "<f4").reshape(-1, 3, 3) * 1000
    triangles = ground[
        (ground[:, :, 0].max(1) > 21)
        & (ground[:, :, 0].min(1) < 38)
        & (abs(ground[:, :, 1].mean(1) + 6) < 9)
    ]
    samples = np.array([[i, j, 8 - i - j] for i in range(9) for j in range(9 - i)]) / 8
    points = (samples @ triangles).reshape(-1, 3)
    heights = []
    for name, vertices, *_ in pose(24):
        if name.startswith("seed-"):
            xy = (vertices.min((0, 1)) + vertices.max((0, 1)))[:2] / 2
            distance = np.sum((points[:, :2] - xy) ** 2, axis=1)
            mask = distance < 0.46**2
            heights.append(np.max(points[mask, 2] + np.sqrt(0.46**2 - distance[mask])))
    return np.array(heights)


@lru_cache(maxsize=1)
def patch_supports():
    terrain = np.frombuffer(bed(True)[0], "<f4").reshape(-1, 3, 3) * 1000
    heights = {}
    for species, sites in (("draba", DRABA), ("aira", AIRA), ("poa", POA)):
        for i, (x, y, *_) in enumerate(sites):
            grain = patch_seed(species, i).shell()[1] + [x, y, 0]
            # Settle a little into the loose surface after first contact.
            heights[species, i] = seating_height(terrain, grain) - 0.018
    return heights


def sample(t, *, corner_attributes):
    if t < 0:
        age = t + PATCH_SECONDS
        if age < 4:
            main = seedling(age * 15 / 4, corner_attributes=corner_attributes)
        elif age < 14:
            main = growing((age - 4) * 2.4, corner_attributes=corner_attributes)
        else:
            main = pose(age - 14, corner_attributes=corner_attributes)
        return main + list(neighbours(age, supports=patch_supports()))
    return pose(t, heights=landing_heights(), corner_attributes=corner_attributes)


def render_packet(t):
    scene, rgb, normals, bumps = packet(t - PATCH_SECONDS, sample)
    vertices, colors, extra = bed(t < PATCH_SECONDS)
    scene.vertices += vertices
    scene.order = range(len(rgb) + len(colors))
    return (
        scene,
        np.vstack([rgb, colors]),
        normals + extra,
        np.r_[bumps, np.full(len(colors), 0.31)],
    )


def camera(t):
    if t < PATCH_SECONDS:
        # Follow the first draba from ground level to the fruiting raceme.
        rise = ramp(t, 4.12, 8.77)
        wide = ramp(t, 3.95, 6.1) - ramp(t, 6.1, 9.8) + ramp(t, 21.15, 23.94)
        close = ramp(t, 12, 16.65) - ramp(t, 19.55, 21.1)
        span = 2.45 + 24.35 * ramp(t, 0.78, 3.8) + 6 * rise - 20.5 * close
        bloom = ramp(t, 7.8, 9.3) - ramp(t, 10, 12)
        wide *= 1 - bloom
        span -= 17 * bloom
        tilt = 1.25 - 0.58 * rise

        def blend(a, b):
            return a * (1 - wide) + b * wide

        return dict(
            target_x=blend(-35 + 1.4 * bloom - 7.25 * close, 0) * 0.001,
            target_z=blend(
                6.5
                + 3.5 * bloom
                + 48 * rise
                + 3 * ramp(t, 9, 14)
                - 1.78 * close
                + 7 * ramp(t, 19.55, 21.1),
                30,
            )
            * 0.001,
            span=blend(span, 160) * 0.001,
            tilt=blend(tilt, 0.78),
            distance=blend(span * 1.95 + 6, 228) * 0.001,
            aperture=blend(0.055 + 0.006 * span, 1.2) * 0.001,
            focus_offset=blend(7.5 - 3 * rise - 5 * close, 0) * 0.001,
        )
    t -= PATCH_SECONDS
    start = growth_camera(24 - 1 / FPS)
    path, _, _, axis = flower_frame(1, t)
    x, y, z = path[-1] + axis * (1.2 + 0.9 * ramp(t, 8, 15))
    tilt = 0.69 - 0.345 * ramp(t, 8, 15) + 1.18 * ramp(t, 19, 21.4)
    drop = max(0, t - RELEASE - 0.095)
    z = max(0.7, z - 0.5 * GRAVITY * drop**2)
    span = 24 - 10 * ramp(t, 10, 17) + 5 * ramp(t, 18, 20) - 5.6 * ramp(t, 20.6, 23)
    target = dict(
        target_x=(x + 0.22 * y) * 0.001,
        target_z=(z + tilt * y) * 0.001,
        span=span * 0.001,
        tilt=tilt,
        distance=(span * 1.86 - y) * 0.001,
        aperture=0.00036 - 0.0002 * ramp(t, 18, 21),
        focus_offset=y * np.sqrt(1 + 0.22**2 + tilt**2) * 0.001,
    )
    w = ramp(t, 1, 6.3)
    return {k: start[k] * (1 - w) + target[k] * w for k in target}


def verify_texture_attachment(gpu):
    """Track a front-facing textured triangle while matching camera motion."""
    rest = np.array(
        [[-0.004, 0, -0.003], [0.004, 0, -0.003], [0, 0, 0.005]], dtype="<f4"
    )

    def render(dx, scale, bump, bind):
        vertices = (rest * scale + [dx, 0, 0]).astype("<f4")
        scene = SimpleNamespace(
            vertices=vertices.tobytes(),
            order=range(1),
            topology=("texture-test", 1),
            rest_positions=rest.tobytes() if bind else b"",
        )
        pixels = gpu.render_macro(
            scene,
            np.array([0.18, 0.062, 0.024], "<f4").tobytes(),
            96,
            64,
            samples=4,
            target_x=dx,
            target_z=0,
            tilt=0,
            aperture=0,
            distance=0.006 * scale,
            span=0.0015 * scale,
            surfaces=np.array([0, 0, 0, bump], "<f4").tobytes(),
            rebuild=True,
        )
        return np.frombuffer(pixels, np.uint8).reshape(-1, 4)[:, :3].astype(float)

    errors = {}
    # A tiny nonzero bump isolates the matte colour field during resizing.
    # The slope magnitude itself changes under nonuniform deformation.
    for name, scale, bump in [
        ("relief", 1.0, 0.32),
        ("pigment", 1.8, 0.000001),
        ("grain", 1.8, 0.0),
    ]:
        reference = render(0, 1.0, bump, True)
        for bind in (False, True):
            moved = render(0.0031, scale, bump, bind)
            error = float(np.abs(moved - reference).mean())
            errors[name + ("_rest" if bind else "_world")] = error
            if (bind and error > 0.25) or (not bind and error < 1):
                raise RuntimeError(f"Texture attachment check failed: {errors}")
    return errors


def draba_opening(gpu, out):
    """Locked profile and overhead views of one opening flower."""
    from waxworks.environment.spring_draba import flower, pedicel

    def pose(age):
        base = np.array([0, 0, 44.0])
        stalk, _, x, y, axis = pedicel(0, base, age, 0.0)
        basis = np.stack([x, y, axis], axis=1)
        organs = list(flower(0, base, age, 0.0, 53.0, 0.0))
        points = (np.concatenate([o[1] for o in organs]) - stalk[-1]) @ basis
        normals = np.concatenate([o[3] for o in organs]) @ basis
        rgb = np.concatenate([o[2] for o in organs])
        surfaces = np.zeros((len(rgb), 4), dtype="<f4")
        surfaces[:, 3] = np.repeat([o[4] for o in organs], [len(o[1]) for o in organs])
        return (
            (points * 0.001).astype("<f4").tobytes(),
            np.rint(normals).astype("i1").tobytes(),
            rgb.astype("<f4").tobytes(),
            surfaces.tobytes(),
        )

    rest = pose(1.6)[0]
    n = len(rest) // 36
    width = 512
    path = out / "draba-opening.partial.mp4"
    writer = imageio_ffmpeg.write_frames(
        str(path), (2 * width, width), fps=24, quality=9, macro_block_size=1
    )
    writer.send(None)
    try:
        for i, age in enumerate(np.linspace(-0.64, 1.64, 96)):
            vertices, normals, rgb, surfaces = pose(age)
            scene = SimpleNamespace(
                vertices=vertices,
                order=range(n),
                topology=("draba-opening", n),
                rest_positions=rest,
            )
            pair = Image.new("RGB", (2 * width, width))
            for j, tilt in enumerate((0.12, 5.0)):
                pixels = gpu.render_macro(
                    scene,
                    rgb,
                    width,
                    width,
                    samples=16,
                    rebuild=True,
                    target_x=0,
                    target_z=0.00066,
                    tilt=tilt,
                    aperture=0,
                    distance=0.014,
                    span=0.0058,
                    surfaces=surfaces,
                    normals=normals,
                )
                pair.paste(
                    Image.frombytes("RGBA", (width, width), pixels), (j * width, 0)
                )
            if i in (0, 18, 32, 48, 64, 80, 95):
                pair.save(out / f"open-{i:02}.png")
            writer.send(pair.tobytes())
    finally:
        writer.close()
    if imageio_ffmpeg.count_frames_and_secs(str(path))[0] != 96:
        raise RuntimeError("Incomplete draba opening study")
    path.replace(out / "draba-opening.mp4")


def emergence_views(gpu, out):
    """Inspect seedlings in place, including both distant ground covers."""
    stages = (0, 17, 30, 39, 61)
    subjects = (
        ("Draba", DRABA[0], "draba"),
        ("Aira", AIRA[0], "aira"),
        ("Poa", POA[0], "poa"),
    )
    width, height = 420, 330
    sheet = Image.new("RGB", (width * len(stages), height * len(subjects)))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=20)

    def capture(i, scene, colors, buffers):
        if i not in stages:
            return
        col = stages.index(i)
        for row, (label, (x, y, *_), key) in enumerate(subjects):
            # Project the site onto the lens target plane along the same
            # forward vector as motion.metal. Focus on the actual grain.
            tilt = 0.86
            shift = y * np.sqrt(1 + 0.22**2 + tilt**2)
            distance = 50 - shift
            span = (
                (1.7, 1.7, 2.5, 4.3, 8.2) if row == 0 else (2.6, 2.6, 2.95, 3.8, 9.8)
            )[col]
            z = (
                patch_supports()[key, 0]
                + (0.14, 0.14, 0.36, 0.86, 1.75 if row == 0 else 2.85)[col]
            )
            rgba = gpu.render_macro(
                scene,
                colors,
                width,
                height,
                samples=48,
                target_x=(x + 0.22 * y) * 0.001,
                target_z=(z + tilt * y) * 0.001,
                distance=distance * 0.001,
                tilt=tilt,
                focus_offset=shift * 0.001,
                span=span * distance / 50 * 0.001,
                aperture=0.00016,
                **buffers,
            )
            xy = (col * width, row * height)
            sheet.paste(Image.frombytes("RGBA", (width, height), rgba), xy)
            draw.text(
                (xy[0] + 10, xy[1] + 8),
                f"{label}  {i / FPS:.2f} s",
                font=font,
                fill="white",
                stroke_width=2,
                stroke_fill="#22180e",
            )
        if i == stages[-1]:
            sheet.save(out / "seedlings.jpg", quality=95)

    return capture


def run(out, proof=False, patch_only=False, emergence=False):
    patch_only = patch_only or emergence
    out.mkdir(parents=True, exist_ok=True)
    track, r = simulate(stats={}, frames=N, collider=contact_shapes)
    frames = np.broadcast_to(track[-1], (MIXED + COUNT, *track.shape[1:])).copy()
    frames[: 4 * FPS] = track[np.linspace(0, len(track) - 1, 4 * FPS).astype(int)]
    gpu = MetalMotionProbe()
    stats = {"texture_error": verify_texture_attachment(gpu)}
    if proof:
        draba_opening(gpu, out)
    selected = WIDE + [MIXED + i for i in KEYS]
    movies = [("patch", MIXED), ("fruit", COUNT)]
    if patch_only:
        movies = movies[:1]
        selected = WIDE
    if emergence:
        movies = [("emergence", 4 * FPS)]
    total = sum(n for _, n in movies)
    # The tracking camera leaves the oldest foliage behind during flowering.
    # Keep the same framing and lens for the three leaf senescence proofs.
    stages = (0, 371, 504)
    width = 640
    comparison = Image.new("RGB", (width * len(stages), width))

    def leaf_view(i, scene, colors, buffers):
        frame = i - MIXED
        if frame not in stages:
            return
        rgba = gpu.render_macro(
            scene,
            colors,
            width,
            width,
            samples=64,
            rebuild=True,
            **buffers,
            target_x=0.003,
            target_z=0.009,
            span=0.021,
            tilt=0.93,
            distance=0.043,
            aperture=0.00016,
        )
        view = Image.frombytes("RGBA", (width, width), rgba).convert("RGB")
        comparison.paste(view, (stages.index(frame) * width, 0))
        if frame == stages[-1]:
            comparison.save(out / "leaf-age.png")

    with ExitStack() as stack:
        writers = []
        if not proof:
            for name, _ in movies:
                writer = imageio_ffmpeg.write_frames(
                    str(out / (name + ".partial.mp4")),
                    SIZE,
                    fps=FPS,
                    quality=9,
                    codec="libx264",
                    macro_block_size=1,
                )
                writer.send(None)
                stack.callback(writer.close)
                writers.append(writer)
        for i, pixels in render_frames(
            gpu,
            [frames],
            r,
            SIZE,
            camera,
            stats,
            plant_packet=render_packet,
            additional_view=emergence_views(gpu, out)
            if emergence
            else leaf_view
            if not patch_only
            else None,
            rebuild=True,
            initial_centres=track[0],
            indices=selected if proof else range(total),
        ):
            if i in selected:
                name = f"patch-{i:03}" if i < MIXED else f"fruit-{i - MIXED:03}"
                Image.frombytes("RGB", SIZE, pixels).save(out / (name + ".png"))
            if not proof:
                writers[int(i >= MIXED)].send(pixels)
    if not proof:
        for name, n in movies:
            path = out / (name + ".partial.mp4")
            if imageio_ffmpeg.count_frames_and_secs(str(path))[0] != n:
                raise RuntimeError("Incomplete " + name + " take")
            path.replace(out / (name + ".mp4"))
    atomic_json(
        out / "report.json",
        dict(
            stats,
            frames=len(selected) if proof else total,
            fps=FPS,
            landing_mm=[] if patch_only else landing_heights().tolist(),
        ),
    )
