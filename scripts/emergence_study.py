"""Cross-section motion study. Millimetres internally, Waxworks meshes in metres."""

import math
import random
from dataclasses import replace
from pathlib import Path

import numpy as np

from waxworks.assets.meta_object import camera_parameters, shader_parameters
from waxworks.environment.mesh_motion import MeshInterval, ray_vertices
from waxworks.mesh_preview.container_mesh import Mesh, lathe, tube
from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace
from waxworks.rendering.material_study import study_request
from waxworks.rendering.metal_renderer import MetalRenderer
from waxworks.rendering.python_renderer import PythonRenderer
from waxworks.rendering.render_contract import RenderUnavailable

FPS = 24
N = 144
PALETTE = {
    "stem": (0.25, 0.52, 0.045),
    "shoot": (0.45, 0.74, 0.078),
    "leaf": (0.14, 0.47, 0.05),
    "ochre": (0.29, 0.115, 0.042),
    "earth": (0.105, 0.042, 0.023),
    "clay": (0.19, 0.074, 0.028),
    "sand": (0.45, 0.23, 0.08),
}


def ease(t):
    v = max(0, min(1, t))
    return v * v * (3 - 2 * v)


def axis(t):
    # Last 1.2 seconds hold the pose so displaced particles can settle.
    h = -0.72 + 5.02 * ease((t - 0.4) / 4.4)
    return [
        (
            0.28 * math.sin(math.pi * i / 32) * ease(t / 2)
            + 0.48 * (i / 32) ** 2 * ease(t / 1.35) * (1 - ease((t - 1.5) / 2.4)),
            -1.65 + (h + 1.65) * i / 32,
        )
        for i in range(33)
    ]


def leaves(t, sign):
    base, z = axis(t)[-1]
    a = (
        0.14
        + (1.85 + sign * 0.32) * ease((t - 2.9) / 1.6)
        + sign * 0.63 * ease((t - 3.6) / 0.7) * (1 - ease((t - 4.5) / 0.8))
    )
    length = 0.36 + 1.98 * ease((t - 1.55) / 3.45)
    return [
        (
            base + sign * (0.045 + length * math.sin(a) * s),
            z + length * (math.cos(a) * s + 0.055 * math.sin(math.pi * s)),
            0.055
            + (0.055 + 0.31 * ease((t - 2.6) / 2.4)) * math.sin(math.pi * s) ** 0.65,
        )
        for s in (i / 10 for i in range(11))
    ]


def simulate(mode):
    """Project disk contacts in a vertical slice with breakable distance bonds."""
    rng = random.Random(72)
    # Horizontal triangular packing, top layer closes above the initial shoot.
    x = np.array(
        [
            (i * 0.62 + (j % 2) * 0.31, -1.56 + j * 0.548)
            for j in range(5)
            for i in range(-10, 11)
            if j >= 3 or abs(i * 0.62 + (j % 2) * 0.31) > 0.78
        ],
        float,
    )
    radii = np.array([rng.uniform(0.25, 0.31) for _ in x])
    left, right = np.triu_indices(len(x), 1)
    indices = np.where(x[:, 1] > 0.45)[0]
    bonds = list(zip(indices[:-1], indices[1:]))
    bonds = {"loose": [], "damp": bonds[::2], "crust": bonds}[mode]
    pending = bonds
    bonds = []
    old = x.copy()
    poses = []
    broken = 0
    for step in range(-120, N * 4):
        if step == 0:
            bonds = [
                (i, j)
                for i, j in pending
                if math.dist(x[i], x[j]) < radii[i] + radii[j] + 0.1
            ]
            initial = x.copy()
            rest = {(i, j): math.dist(x[i], x[j]) for i, j in bonds}
            poses.append(x.copy())
        t = max(0, (step + 1) / (4 * FPS))
        colliders = [(a, b, 0.175) for a, b in axis(t)]
        for side in (-1, 1):
            colliders += [(a, b, r * 0.46) for a, b, r in leaves(t, side)]
        c = np.array(colliders)
        # 96 steps per screen second, gravity clock slowed 12x.
        v = (x - old) * 0.91
        old = x.copy()
        x += v
        x[:, 1] -= 9810 / (12 * 4 * FPS) ** 2
        for iteration in range(16):
            for i, j in bonds.copy():
                d = x[j] - x[i]
                distance = math.hypot(*d)
                if distance > rest[i, j] + (0.015 if mode == "damp" else 0.055) or (
                    mode == "crust" and abs(d[1] - initial[j, 1] + initial[i, 1]) > 0.24
                ):
                    bonds.remove((i, j))
                    broken += 1
                else:
                    shift = (
                        d
                        * ((distance - rest[i, j]) / distance)
                        * (0.32 if mode == "damp" else 0.49)
                    )
                    x[i] += shift
                    x[j] -= shift
            delta = x[left] - x[right]
            dd = (delta * delta).sum(axis=1)
            contact = dd < (radii[left] + radii[right]) ** 2
            i, j = left[contact], right[contact]
            length = np.sqrt(dd[contact])
            correction = (
                delta[contact]
                * ((radii[i] + radii[j] - length) / np.maximum(length, 1e-10) * 0.4)[
                    :, None
                ]
            )
            np.add.at(x, i, correction)
            np.add.at(x, j, -correction)
            offsets = x[:, None, :] - c[None, :, :2]
            gaps = np.sqrt((offsets**2).sum(axis=2)) - c[:, 2]
            nearest = gaps.argmin(axis=1)
            index = np.arange(len(x))
            normal = offsets[index, nearest]
            x += (
                normal
                * (
                    np.maximum(0, radii - gaps[index, nearest])
                    / np.maximum(1e-10, np.linalg.norm(normal, axis=1))
                )[:, None]
            )
            x[:, 1] = np.maximum(x[:, 1], -1.9 + radii)
            x[:, 0] = np.clip(x[:, 0], -6.65 + radii, 6.65 - radii)
        if step >= 0 and (step + 1) % 4 == 0 and len(poses) < N:
            poses.append(x.copy())
    return np.array(poses), radii, broken


def meshes(t, points, radii):
    """Produce the same named triangle set for both inspection paths."""
    result = [
        tube(
            "stem",
            "stem",
            [(a * 0.001, 0, b * 0.001) for a, b in axis(t)],
            0.000175,
            False,
        )
    ]
    for sign in (-1, 1):
        leaf = Mesh(str(sign), "leaf" if sign < 0 else "shoot")
        curve = leaves(t, sign)
        for i, (x, z, r) in enumerate(curve):
            dx = curve[min(10, i + 1)][0] - curve[max(0, i - 1)][0]
            dz = curve[min(10, i + 1)][1] - curve[max(0, i - 1)][1]
            norm = math.hypot(dx, dz)
            for j in range(8):
                theta = j * math.pi / 4
                w = r * (0.47 * math.cos(theta) + 0.12 * math.sin(theta))
                leaf.vertices.append(
                    (
                        (x - w * dz / norm) * 0.001,
                        r * math.sin(theta) * 0.001,
                        (z + w * dx / norm) * 0.001,
                    )
                )
                if i:
                    a = (i - 1) * 8 + j
                    b = (i - 1) * 8 + (j + 1) % 8
                    leaf.triangles.extend([(a, b, b + 8), (a, b + 8, a + 8)])
        result.append(leaf)
    rng = random.Random(39)
    for i, ((x, z), radius) in enumerate(zip(points, radii)):
        role = rng.choice(["earth", "earth", "ochre", "clay", "clay", "sand"])
        m = lathe(f"grain-{i}", role, [(0, -1), (0.88, -0.48), (0.91, 0.4), (0, 1)], 7)
        m.vertices = [
            (
                (x + a * radius * rng.uniform(0.92, 1.1)) * 0.001,
                b * radius * 0.001,
                (z + c * radius * rng.uniform(0.92, 1.04)) * 0.001,
            )
            for a, b, c in m.vertices
        ]
        result.append(m)
    return tuple(result)


def request(pose):
    template = study_request()
    camera = replace(
        template.look.camera,
        parameters=camera_parameters(
            location=(0, -0.02, 0.002), target=(0, 0, 0.002), lens_mm=60
        ),
    )
    shaders = tuple(
        replace(
            template.look.shaders[0],
            material_name=k,
            shader_id="study." + k,
            parameters=shader_parameters(
                color=v, roughness=0.75, metallic=0, bump=0, transmission=0, ior=1.45
            ),
        )
        for k, v in PALETTE.items()
    )
    return replace(
        template,
        meshes=pose,
        width=144,
        height=90,
        look=replace(template.look, camera=camera, shaders=shaders),
    )


def probe(pose, metal):
    """Compare inspection backends without pretending CPU fallback is GPU evidence."""
    req = request(pose)
    cpu = PythonRenderer().render(req)
    try:
        gpu = metal.render(req)
    except RenderUnavailable as exc:
        return {
            "metal": "unavailable",
            "reason": str(exc),
            "cpu_s": cpu.timings["total"],
        }
    diff = np.abs(
        np.frombuffer(cpu.rgba, np.uint8).astype(float)
        - np.frombuffer(gpu.rgba, np.uint8)
    )
    return dict(
        matched=bool(diff.mean() <= 1 and (diff > 8).mean() <= 0.01),
        metal=gpu.device,
        mean_error=float(diff.mean()),
        fraction_over_8=float((diff > 8).mean()),
        cpu_s=cpu.timings["total"],
    )


def gap_stats(x, r):
    i, j = np.triu_indices(len(r), 1)
    dist = np.linalg.norm(x[:, i] - x[:, j], axis=-1)
    return dict(
        max_penetration_mm=float(np.maximum(0, r[i] + r[j] - dist).max()),
        peak_lift_mm=float((x[:, :, 1] - x[0, :, 1]).max()),
        final_shift_mm=float(np.linalg.norm(x[-1] - x[0], axis=-1).max()),
        last_step_mm=float(np.linalg.norm(x[-1] - x[-2], axis=-1).max()),
    )


def run(out):
    """Write private calibration frames, per-grain replay poses and measurements."""
    import ctypes as ct
    import hashlib
    import subprocess
    import time

    import imageio_ffmpeg
    from PIL import Image, ImageDraw, ImageFont

    from waxworks.production.checkpoints import atomic_json

    out.mkdir(exist_ok=True, parents=True)
    start = time.monotonic()
    lib = out / "preview.so"
    subprocess.run(
        [
            "clang",
            "-O3",
            "-shared",
            "-fPIC",
            str(Path(__file__).with_name("emergence_preview.c")),
            "-o",
            str(lib),
        ],
        check=True,
        timeout=20,
    )
    draw = ct.CDLL(str(lib.resolve())).preview
    draw.restype = None
    modes = ("loose", "damp", "crust")
    data = {}
    report = {}
    metal = MetalRenderer()

    def sample(series, i):
        x, r = series
        a = meshes(i / FPS, x[i], r)
        if i == N - 1:
            return a
        b = meshes((i + 1) / FPS, x[i + 1], r)
        return MeshInterval.between(i / FPS, a, (i + 1) / FPS, b).sample(
            (i + 0.5) / FPS
        )

    for mode in modes:
        x, r, broken = simulate(mode)
        if data:
            assert np.array_equal(data["loose"][0][0], x[0])
        path = out / (mode + ".npz")
        np.savez(path, positions=x, radii=r)
        with np.load(path) as saved:
            data[mode] = (saved["positions"], saved["radii"])
        report[mode] = dict(broken_bonds=broken, **gap_stats(x, r))
        report[mode]["checks"] = []
        for i in (0, 48, 96, 143):
            pose = sample((x, r), i)
            report[mode]["checks"].append(probe(pose, metal))
            expected = ray_vertices(pose)
            if expected != ray_vertices(sample(data[mode], i)):
                raise RuntimeError("Restored pose differs from live sample")
            report[mode]["checks"][-1].update(
                frame=i, ray_sha256=hashlib.sha256(expected).hexdigest()
            )
        print(mode, report[mode]["peak_lift_mm"], flush=True)

    def panel(pose):
        w, h = 800, 1040
        xyz = ray_vertices(pose)
        rgb = np.array([PALETTE[m.role] for m in pose for _ in m.triangles], dtype="f4")
        depth = np.empty((h, w), dtype="f4")
        pixels = np.empty((h, w, 3), dtype="u1")
        assert len(xyz) == len(rgb) * 36
        draw(
            w,
            h,
            len(rgb),
            xyz,
            ct.c_void_p(rgb.ctypes.data),
            ct.c_void_p(depth.ctypes.data),
            ct.c_void_p(pixels.ctypes.data),
        )
        return Image.fromarray(pixels).resize((400, 520), Image.Resampling.LANCZOS)

    encoder = imageio_ffmpeg.write_frames(
        str(out / "emergence.mp4"), (1280, 672), fps=FPS, quality=9, codec="libx264"
    )
    encoder.send(None)
    font = ImageFont.load_default
    hashes = []
    try:
        for i in range(N):
            if time.monotonic() - start > 180:
                raise TimeoutError("Study exceeded 180 seconds")
            frame = Image.new("RGB", (1280, 672), "#0a181c")
            ink = ImageDraw.Draw(frame)
            ink.text(
                (28, 16),
                "WAXWORKS    /    EMERGENCE                                         8 mm sections     /     24 fps",
                font=font(20),
                fill="#c1d8cf",
            )
            for j, mode in enumerate(modes):
                left = 24 + 416 * j
                frame.paste(panel(sample(data[mode], i)), (left, 96))
                ink.text(
                    (left, 56),
                    ["Loose grains", "Damp pairs", "Breakable crust"][j],
                    font=font(26),
                    fill="#f9dfa7",
                )
            ink.text(
                (24, 631),
                "SHOOT CONTACT     /     Constrained cross section",
                font=font(16),
                fill="#9abeb4",
            )
            ink.text((1160, 630), f"{i / FPS:.2f} s", font=font(18), fill="white")
            ink.rectangle((24, 662, 24 + 1231 * i / (N - 1), 665), fill="#b7d86a")
            raw = frame.tobytes()
            hashes.append(hashlib.sha256(raw).hexdigest())
            encoder.send(raw)
            if i in (0, 45, 80, 110, 143):
                frame.save(out / f"pose-{i}.png")
    finally:
        encoder.close()
    if imageio_ffmpeg.count_frames_and_secs(str(out / "emergence.mp4"))[0] != N:
        raise RuntimeError("Incomplete video")
    atomic_json(
        out / "report.json",
        dict(seconds=time.monotonic() - start, trials=report, hashes=hashes),
    )


if __name__ == "__main__":
    run(ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/emergence"))
