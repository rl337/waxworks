"""Watcher delivery of the Reed Bed cutaway using native Metal only."""

import fcntl
import io
import platform
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from emergence_study import FPS, PALETTE, N, meshes, simulate
from PIL import Image

from waxworks.environment.mesh_motion import MeshInterval
from waxworks.production.checkpoints import (
    FrameCheckpoints,
    atomic_bytes,
    atomic_json,
    file_digest,
)
from waxworks.production.mesh_animation import MeshAnimation

SIZE = (1280, 720)
SAMPLES = 4
VIEW = dict(
    span=0.014,
    left=-0.0055,
    top=0.00545,
    eye=-0.022,
    wall=0.0023,
    mirror_x=0.00255,
    mirror_y=-0.00192,
    slope=2.4,
    ground=-0.0001,
    light=(-0.56, -1, 0.68),
)


def validate(path):
    with Image.open(path) as frame:
        if frame.format != "PNG" or frame.size != SIZE or frame.mode != "RGB":
            raise ValueError("Invalid checkpoint frame")
        frame.load()


def deliver(out, resume=False, limit=N):
    out.mkdir(parents=True, exist_ok=True)
    with (out / "writer.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        animation = MeshAnimation(*SIZE, VIEW, PALETTE)
        sources = [
            "scripts/mesh_delivery.py",
            "scripts/emergence_study.py",
            "src/waxworks/mesh_preview/container_mesh.py",
            "src/waxworks/environment/mesh_motion.py",
            "src/waxworks/production/mesh_animation.py",
            "src/waxworks/rendering/metal_motion.py",
            "src/waxworks/rendering/motion.metal",
            "src/waxworks/rendering/moving_geometry.py",
        ]
        identity = dict(
            device=str(animation.renderer.device.name()),
            os=platform.mac_ver()[0],
            numpy=np.__version__,
            python=platform.python_version(),
            size=SIZE,
            samples=SAMPLES,
            frames=N,
            fps=FPS,
            view=VIEW,
            simulation="crust",
            sources={s: file_digest(Path(s)) for s in sources},
        )
        store = FrameCheckpoints(out / "sequence", identity, validate, resume=resume)
        points, radii, _ = simulate("crust")

        def pose(i):
            i = min(i, N - 1)
            return meshes(i / FPS, points[i], radii)

        reused = 0
        for i in range(limit):
            if store.reusable(i):
                reused += 1
                continue
            interval = MeshInterval.between(
                i / FPS, pose(i), (i + 1) / FPS, pose(i + 1)
            )
            rgb = animation.frame(interval, SAMPLES)
            buf = io.BytesIO()
            Image.frombytes("RGB", SIZE, rgb).save(buf, format="PNG", compress_level=1)
            atomic_bytes(store.path(i), buf.getvalue())
            store.record(i)
        if limit < N:
            print(f"Checkpointed {limit} frames")
            return
        store.require(range(N))
        path = out / "motion.partial.mp4"
        writer = imageio_ffmpeg.write_frames(
            str(path), SIZE, fps=FPS, quality=9, codec="libx264", macro_block_size=1
        )
        writer.send(None)
        try:
            for i in range(N):
                with Image.open(store.path(i)) as image:
                    writer.send(image.tobytes())
        finally:
            writer.close()
        if imageio_ffmpeg.count_frames_and_secs(str(path))[0] != N:
            raise RuntimeError("Incomplete motion clip")
        path.replace(out / "motion.mp4")
        atomic_json(
            out / "report.json",
            dict(
                identity=identity,
                reused=reused,
                rendered=N - reused,
                sha256=file_digest(out / "motion.mp4"),
            ),
        )
