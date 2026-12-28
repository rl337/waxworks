"""One damp-bed seedling with synchronized moving and locked cameras."""

import hashlib
from contextlib import ExitStack
from time import monotonic
from types import SimpleNamespace

import imageio_ffmpeg
import numpy as np
from PIL import Image
from soil_macro import FPS, render_frames, simulate

from waxworks.environment.pimpernel import DURATION, contact_shapes, pose, ramp
from waxworks.environment.plant_textures import blade_coordinates, rest_positions
from waxworks.production.checkpoints import atomic_json
from waxworks.rendering.metal_motion import MetalMotionProbe

N = DURATION * FPS
KEYS = [
    0,
    21,
    55,
    83,
    105,
    120,
    127,
    133,
    139,
    145,
    149,
    159,
    168,
    175,
    196,
    224,
    240,
    263,
    302,
    359,
]
SIZE = (1280, 720)
LOCK = (768, 576)


def packet(t, sample_pose=pose):
    corner_attributes = []
    organs = sample_pose(t, corner_attributes=corner_attributes)
    topology = tuple((name, len(faces)) for name, faces, *_ in organs)
    points = np.concatenate([o[1] for o in organs])
    rgb = np.concatenate([o[2] for o in organs])
    normals = b"".join(o[3].tobytes() for o in organs)
    bumps = np.repeat([o[4] for o in organs], [len(o[1]) for o in organs])
    return (
        SimpleNamespace(
            topology=topology,
            blade_coordinates=blade_coordinates(topology),
            rest_positions=rest_positions(organs),
            corner_attributes=corner_attributes[0].tobytes(),
            order=range(len(points)),
            vertices=(points * 0.001).astype("<f4").tobytes(),
        ),
        rgb,
        normals,
        bumps,
    )


def camera(t):
    rise = ramp(t, 4.65, 10.15)
    leaves = ramp(t, 8.35, 14.55)
    return dict(
        target_x=(-0.20 + 0.4 * ramp(t, 2.2, 5) + 0.13 * rise) * 0.001,
        target_z=(0.40 - 0.08 * ramp(t, 2.7, 4.4) + 1.88 * rise + 1.48 * leaves)
        * 0.001,
        span=(
            3.15
            + 7.15 * rise
            + 3.75 * leaves
            + 1.41 * ramp(t, 4.6, 7) * (1 - ramp(t, 7, 10))
        )
        * 0.001,
        tilt=0.91 - 0.44 * rise + 1.85 * leaves,
        distance=0.009 + 0.01 * rise + 0.005 * leaves,
        aperture=0.00036 + 0.00010 * rise - 0.00013 * leaves,
        focus_offset=-0.00031 * (1 - ramp(t, 2, 5)) - 0.00043 * rise - 0.00081 * leaves,
    )


def locked():
    return dict(
        target_x=0.00021,
        target_z=0.00285,
        span=0.0106,
        tilt=0.84,
        distance=0.020,
        aperture=0.00015,
    )


def run(out, proof=False):
    out.mkdir(parents=True, exist_ok=True)
    start = monotonic()
    gpu = MetalMotionProbe()
    stats = {}
    track, r = simulate(stats=stats, frames=N, collider=contact_shapes)
    np.savez_compressed(out / "contacts.npz", centres_mm=track, radii_mm=r)
    seeks = [263, 127, 55, 196]
    indices = KEYS if proof else [*range(N), *seeks]
    hashes = {}
    fixed_hashes = {}
    viewed = set()
    with ExitStack() as stack:

        def encoder(name, size):
            if proof:
                return None
            writer = imageio_ffmpeg.write_frames(
                str(out / (name + ".partial.mp4")),
                size,
                fps=FPS,
                quality=9,
                codec="libx264",
                macro_block_size=1,
            )
            writer.send(None)
            stack.callback(writer.close)
            return writer

        movie = encoder("pimpernel", SIZE)
        fixed = encoder("fixed", LOCK)
        section = encoder("root-section", (768, 432))
        section_gpu = MetalMotionProbe() if not proof else None
        # Cut through the patch just ahead of the radicle. Use first-pose
        # centres for a stable set of background grains throughout the shot.
        keep = None

        def second(i, scene, colors, buffers):
            nonlocal keep
            if proof:
                return
            pixels = gpu.render_macro(
                scene, colors, *LOCK, samples=20, **buffers, **locked()
            )
            digest = hashlib.sha256(pixels).hexdigest()
            if i in viewed:
                if fixed_hashes[i] != digest:
                    raise RuntimeError("Fixed camera seek mismatch")
                return
            fixed_hashes[i] = digest
            fixed.send(np.frombuffer(pixels, np.uint8).reshape(-1, 4)[:, :3].tobytes())
            if 48 <= i < 216:
                surfaces = np.frombuffer(buffers["surfaces"], "<f4").reshape(-1, 4)
                if keep is None:
                    keep = (
                        (surfaces[:, 1] > -0.000035)
                        & (np.abs(surfaces[:, 0]) < 0.0025)
                        & (surfaces[:, 1] < 0.0024)
                    )

                def select(data, stride):
                    return (
                        np.frombuffer(data, np.uint8)
                        .reshape(-1, stride)[keep]
                        .tobytes()
                    )

                cut = SimpleNamespace(
                    vertices=select(scene.vertices, 36),
                    order=range(int(keep.sum())),
                    topology=("section", scene.topology),
                    corner_attributes=scene.corner_attributes,
                    rest_positions=scene.rest_positions,
                )
                data = section_gpu.render_macro(
                    cut,
                    select(colors, 12),
                    768,
                    432,
                    samples=20,
                    surfaces=select(buffers["surfaces"], 16),
                    normals=select(buffers["normals"], 9),
                    target_x=0.00016,
                    target_z=-0.00009,
                    tilt=0.025,
                    distance=0.014,
                    span=0.00475,
                    aperture=0.00008,
                )
                section.send(
                    np.frombuffer(data, np.uint8).reshape(-1, 4)[:, :3].tobytes()
                )

        for i, pixels in render_frames(
            gpu,
            [track],
            r,
            SIZE,
            camera,
            stats,
            plant_packet=packet,
            indices=indices,
            additional_view=second,
        ):
            digest = hashlib.sha256(pixels).hexdigest()
            if i in viewed:
                if hashes[i] != digest:
                    raise RuntimeError(f"Pullback seek mismatch at {i}")
                continue
            hashes[i] = digest
            viewed.add(i)
            if i in KEYS:
                Image.frombytes("RGB", SIZE, pixels).save(out / f"pose-{i:03}.png")
            if movie:
                movie.send(pixels)
            if i % 24 == 0:
                print(i, flush=True)
    if not proof:
        for name in ("pimpernel", "fixed", "root-section"):
            path = out / (name + ".partial.mp4")
            if imageio_ffmpeg.count_frames_and_secs(str(path))[0] != (
                168 if name == "root-section" else N
            ):
                raise RuntimeError("Incomplete clip")
            path.replace(out / (name + ".mp4"))
    stats.update(
        elapsed=monotonic() - start,
        frames=len(viewed),
        verified_seeks=[] if proof else seeks,
        device=str(gpu.device.name()),
        fps=FPS,
    )
    atomic_json(out / "report.json", stats)
