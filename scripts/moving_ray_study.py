"""Compare refits, fresh builds and exhaustive intersections on a moving cutaway."""

import argparse
import ctypes as ct
import hashlib
import json
import re
import subprocess
from pathlib import Path
from time import perf_counter

import imageio_ffmpeg
import numpy as np
from emergence_study import FPS, PALETTE, N, meshes, simulate

from waxworks.environment.mesh_motion import MeshInterval
from waxworks.rendering.metal_motion import MetalMotionProbe, MetalUnavailable
from waxworks.rendering.moving_geometry import RayGeometry

W, H = 640, 360


def packet(snapshot):
    return (
        snapshot.packed_nodes(),
        np.array(snapshot.order, dtype="<u4").tobytes(),
        snapshot.vertices,
    )


def probe(kernel, snapshot, rays, brute=False):
    output = np.empty((len(rays), 2), "f4")
    kernel(
        *packet(snapshot),
        rays.tobytes(),
        len(rays),
        int(brute),
        ct.c_void_p(output.ctypes.data),
    )
    return output


def image(kernel, snapshot, colors):
    data = ct.create_string_buffer(W * H * 3)
    kernel(*packet(snapshot), colors, W, H, data)
    return data.raw


def probes():
    """World-fixed camera, shadow and reflected paths plus nearly tangent rays."""
    rng = np.random.default_rng(72)
    rays = np.zeros((4, 128, 2, 3), dtype="<f4")
    rays[:, :, 0, 0] = rng.uniform(-0.003, 0.003, (4, 128))
    rays[:, :, 0, 2] = rng.uniform(-0.0019, 0.0047, (4, 128))
    rays[0, :, 0, 1] = -0.022
    rays[0, :, 1] = [0, 1, 0]
    rays[1, :, 0, 1] = 0.0023
    rays[1, :, 1] = [-0.56, -1, 0.68]
    rays[2, :, 0, 0] = rng.uniform(0.0026, 0.0046, 128)
    rays[2, :, 0, 1] = -0.003 - 2.4 * (rays[2, :, 0, 0] - 0.003)
    rays[2, :, 1] = [-4.8 / 6.76, 1 - 2 / 6.76, 0]
    rays[3, :, 0, 0] = -0.005
    rays[3, :, 0, 1] = rng.uniform(-0.00025, 0.00025, 128)
    rays[3, :, 1] = [1, 0.0001, 0.0002]
    rays[:, :, 1] /= np.linalg.norm(rays[:, :, 1], axis=-1, keepdims=True)
    return rays.reshape(-1, 2, 3)


def run(out, require_metal=False):
    """Write a six-second clip and measurements. Stop on mismatched depths."""
    out.mkdir(exist_ok=True, parents=True)
    lib = out / "motion.so"
    subprocess.run(
        [
            "clang",
            "-O3",
            "-shared",
            "-fPIC",
            str(Path(__file__).with_name("moving_ray_probe.c")),
            "-o",
            str(lib),
        ],
        check=True,
        timeout=20,
    )
    native = ct.CDLL(str(lib.resolve()))
    native.probes.restype = native.render.restype = None
    try:
        metal = MetalMotionProbe()
        status = "verified"
    except MetalUnavailable as exc:
        if require_metal:
            raise
        metal = None
        status = str(exc)
    start = perf_counter()
    points, radii, _ = simulate("crust")
    checks = []
    previous = None
    hashes = []
    times = []
    rays = probes()

    def pose(i):
        a = meshes(i / FPS, points[i], radii)
        if i == N - 1:
            return a
        b = meshes((i + 1) / FPS, points[i + 1], radii)
        return MeshInterval.between(i / FPS, a, (i + 1) / FPS, b).sample(
            (i + 0.5) / FPS
        )

    errors = []

    def verify(scene, i):
        actual = probe(native.probes, scene, rays)
        reference = probe(native.probes, scene, rays, True)
        if not np.array_equal(actual, reference):
            raise RuntimeError(f"Exhaustive hit mismatch at {i}")
        if metal:
            gpu = np.frombuffer(
                metal.trace(scene, rays.tobytes()), dtype="<f4"
            ).reshape(-1, 2)
            errors.append(float(np.max(np.abs(gpu[:, 1] - reference[:, 1]))))
            if not np.array_equal(gpu[:, 0], reference[:, 0]) or not errors[-1] <= 1e-7:
                raise RuntimeError(
                    f"Metal hit mismatch at {i}, max depth error {errors[-1]} m"
                )
        return actual

    encoder = imageio_ffmpeg.write_frames(
        str(out / "rays.mp4"),
        (W, H),
        fps=FPS,
        quality=9,
        codec="libx264",
        macro_block_size=1,
    )
    encoder.send(None)
    try:
        for i in range(N):
            if perf_counter() - start > 240:
                raise TimeoutError("Ray study exceeded 240 seconds")
            sample = pose(i)
            t = perf_counter()
            scene = RayGeometry.sample(sample, previous)
            update = perf_counter() - t
            colors = np.array(
                [PALETTE[m.role] for m in sample for _ in m.triangles], dtype="<f4"
            ).tobytes()
            t = perf_counter()
            pixels = image(native.render, scene, colors)
            render = perf_counter() - t
            times.append((update, render))
            actual = verify(scene, i)
            if i in (0, 18, 36, 54, 72, 90, 108, 126, 143):
                t = perf_counter()
                fresh = RayGeometry.sample(sample)
                build = perf_counter() - t
                if pixels != image(native.render, fresh, colors):
                    raise RuntimeError(f"Rebuilt frame differs at {i}")
                changed = None
                if previous:
                    old = probe(native.probes, previous, rays)
                    changed = (
                        (actual != old).any(axis=1).reshape(4, -1).sum(axis=1).tolist()
                    )
                checks.append(
                    dict(
                        frame=i,
                        update=scene.update,
                        build_s=build,
                        update_s=update,
                        changed_since_prior_frame=changed,
                        hits=int((actual[:, 0] >= 0).sum()),
                    )
                )
            hashes.append(hashlib.sha256(pixels).hexdigest())
            encoder.send(pixels)
            previous = scene
    finally:
        encoder.close()
    for i in (90, 18, 0):
        previous = RayGeometry.sample(pose(i), previous)
        verify(previous, i)
        if (
            hashlib.sha256(image(native.render, previous, colors)).hexdigest()
            != hashes[i]
        ):
            raise RuntimeError("Seek mismatch")
    if imageio_ffmpeg.count_frames_and_secs(str(out / "rays.mp4"))[0] != N:
        raise RuntimeError("Incomplete clip")
    report = dict(
        metal=status,
        poses_checked=N + 3,
        max_metal_error_m=max(errors, default=None),
        seek_frames=[90, 18, 0],
        device=str(metal.device.name()) if metal else None,
        elapsed_seconds=perf_counter() - start,
        triangles=len(previous.order),
        frames=N,
        median_update_render_s=np.median(times[1:], axis=0).tolist(),
        probes_per_check=len(rays),
        checks=checks,
        hashes=hashes,
    )
    (out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report["elapsed_seconds"], report["median_update_render_s"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metal-job")
    job = parser.parse_args().metal_job
    out = Path("build/productions/reed-bed/rays")
    if job is not None:
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}", job):
            parser.error("Invalid Metal job ID")
        out = out / "metal" / job
    run(out, require_metal=job is not None)
