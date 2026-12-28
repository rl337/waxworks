"""Perspective emergence with local 3D contact dynamics. Solver units are mm."""

from types import SimpleNamespace

import imageio_ffmpeg
import numpy as np
from emergence_study import FPS, N, axis, ease, leaves, meshes
from soil_litter import litter
from soil_rounding import refine, rounded

from waxworks.environment.seed_bed import (
    DAMP_SCALE,
    FREQUENCIES,
    SHADES,
    dry_grains,
    grain_finish,
)
from waxworks.production.checkpoints import atomic_json
from waxworks.rendering.metal_motion import MetalMotionProbe
from waxworks.rendering.moving_geometry import RayGeometry


def contacts(p, r, t):
    tip = np.array(axis(t))
    shapes = [(x, 0, z, 0.18) for x, z in tip[::2]]
    for sign in (-1, 1):
        shapes.extend((x, 0, z, w) for x, z, w in leaves(t, sign))
    resolve_contacts(p, r, np.array(shapes))


def resolve_contacts(p, r, shapes):
    d = p[:, None, :] - shapes[None, :, :3]
    dist = np.sqrt((d * d).sum(-1) + 1e-12)
    depth = r[:, None] + shapes[:, 3] - dist
    k = depth.argmax(1)
    rows = np.arange(len(p))
    p += d[rows, k] * (np.maximum(depth[rows, k], 0) / dist[rows, k])[:, None]


def simulate(mode="damp", stats=None, *, frames=None, collider=None):
    from soil_bonds import Bonds

    bonds = None
    rng = np.random.default_rng(340)
    grid = np.indices((11, 11, 3)).reshape(3, -1).T
    p = (grid - [5, 5, 2]) * 0.42 + rng.uniform(-0.055, 0.055, grid.shape)
    r = rng.uniform(0.156, 0.248, len(p))
    v = np.zeros_like(p)
    rows, cols = np.triu_indices(len(p), 1)
    snapshots = []
    for step in range(-96, (frames if frames is not None else N) * 4):
        t = max(0, step / (4 * FPS))
        if step == 1 and mode != "dry":
            bonds = Bonds(mode, p, r)
        shapes = collider(t) if collider is not None else None
        prev = p.copy()
        v[:, 2] -= 0.018
        p += v
        if step % 4 == 0:
            close = ((p[rows] - p[cols]) ** 2).sum(1) < 1.2**2
            a, b = rows[close], cols[close]
        for _ in range(5):
            d = p[a] - p[b]
            dist = np.sqrt((d * d).sum(1) + 1e-12)
            push = r[a] + r[b] - dist
            ix = push > 0
            diff = d[ix] * (0.43 * push[ix] / dist[ix])[:, None]
            np.add.at(p, a[ix], diff)
            np.add.at(p, b[ix], -diff)
            if bonds is not None:
                bonds.solve(p)
            p[:, :2] = np.clip(p[:, :2], r[:, None] - 2.35, 2.35 - r[:, None])
            p[:, 2] = np.maximum(p[:, 2], r - 1.13)
            if shapes is None:
                contacts(p, r, t)
            else:
                resolve_contacts(p, r, shapes)
        if bonds is not None:
            # Resist small lateral slips while leaving vertical lift free.
            shift = p[:, :2] - prev[:, :2]
            slip = np.linalg.norm(shift, axis=1, keepdims=True)
            p[:, :2] -= shift * np.minimum(1, 0.00065 / np.maximum(slip, 1e-12))
            if shapes is None:
                contacts(p, r, t)
            else:
                resolve_contacts(p, r, shapes)
        v = np.clip((p - prev) * [0.61, 0.61, 0.84], -0.065, 0.065)
        if step >= 0 and step % 4 == 0:
            snapshots.append(p.copy())
    if stats is not None:
        stats.update(
            treatment=mode,
            links=len(bonds.active) if bonds else 0,
            broken=int((~bonds.active).sum()) if bonds else 0,
        )
    return np.array(snapshots), r


def soil(r):
    rng = np.random.default_rng(12)
    xy = rng.uniform([-9, -6], [9, 13], (4300, 2))
    xy = xy[(np.abs(xy) > 2.39).any(1)]
    outer = np.column_stack((xy, rng.normal(-0.165, 0.105, len(xy))))
    radii = np.r_[r, rng.uniform(0.12, 0.36, len(xy))]
    # Larger, defocused clods continue the bed beyond the active patch.
    far = rng.uniform([-18, 11], [18, 36], (1200, 2))
    mound = 0.6 * np.sin(0.62 * far[:, 0]) + 0.43 * np.cos(0.8 * far[:, 1])
    outer = np.vstack(
        (outer, np.column_stack((far, mound + rng.normal(-0.35, 0.29, len(far)))))
    )
    radii = np.r_[radii, rng.uniform(0.35, 0.95, len(far))]
    count = len(radii)
    # Slightly irregular icosahedra with independent orientations.
    g = (1 + 5**0.5) / 2
    verts = np.array(
        [np.roll([0, x, y * g], j) for j in range(3) for x in (-1, 1) for y in (-1, 1)]
    )
    from itertools import combinations

    faces = np.array(
        [
            f
            for f in combinations(range(12), 3)
            if all(
                np.linalg.norm(verts[i] - verts[j]) < 2.01
                for i, j in combinations(f, 2)
            )
        ]
    )
    rotation = np.linalg.qr(rng.normal(size=(count, 3, 3)))[0]
    offsets = (
        (verts @ rotation)
        * rng.uniform(0.94, 1.18, (count, 12, 1))
        * radii[:, None, None]
        / np.linalg.norm(verts[0])
    )
    colors = SHADES[rng.choice(len(SHADES), count, p=FREQUENCIES)]
    # Small crumbs adhere to each aggregate and move with it.
    pieces = [offsets[:, faces]]
    pigment = [np.repeat(colors[:, None, :], 20, axis=1)]
    for j in range(6):
        crumbs = offsets[:, j * 2, None, :] + offsets[
            :, [1, 4, 6, 11], :
        ] * rng.uniform(0.13, 0.38, (count, 1, 1))
        pieces.append(crumbs[:, [[0, 1, 2], [0, 1, 3], [1, 2, 3], [0, 2, 3]]])
        pigment.append(
            np.repeat(
                (colors * rng.uniform(0.35, 1.8, (count, 1)))[:, None, :], 4, axis=1
            )
        )
    return (
        outer,
        np.concatenate(pieces, axis=1),
        np.concatenate(pigment, axis=1).reshape(-1, 3),
    )


def camera(t):
    u = ease((t - 0.95) / 3.45)
    x, h = axis(t)[-1]
    # Track the rising leaf tips before the cotyledons unfold.
    lift = ease((t - 1.65) / 2.05) * (1 - ease((t - 3.8) / 1.25))
    return dict(
        target_x=x * 0.0007,
        target_z=(0.08 + max(0, h) * 0.56 + 0.89 * lift) * 0.001,
        distance=0.009 + 0.009 * u,
        tilt=0.71 - 0.32 * u,
        span=0.005 + 0.0066 * u + 0.0015 * lift,
        aperture=0.00074 - 0.00026 * u,
    )


def seedling(t):
    plant = meshes(t, [], [])
    stem = plant[0]
    for i, (x, z) in enumerate(axis(t)):
        centre = np.array([x, 0, z]) * 0.001
        section = slice(8 * i, 8 * i + 8)
        ring = np.array(stem.vertices[section])
        stem.vertices[section] = list(
            centre + (ring - centre) * (0.91 - 0.35 * (i / 32) ** 3)
        )
    for leaf in plant[1:]:
        # Close the tips and roll the blades towards the camera.
        for i in range(11):
            section = slice(i * 8, i * 8 + 8)
            ring = np.array(leaf.vertices[section])
            centre = ring.mean(0)
            ring[:, 2] -= 0.46 * (ring[:, 1] - centre[1]) * ease((t - 2.8) / 1.8)
            leaf.vertices[section] = list(
                centre + (ring - centre) * (0.15 if i == 10 else 1)
            )
    for m in plant:
        end = len(m.vertices) - 8
        m.triangles.extend((end, end + j, end + j + 1) for j in range(1, 7))
    return plant


def surface_records(centres, faces_per_clod, owners, plant_count):
    """Attach texture coordinates to translating clods and their debris."""
    records = np.zeros(
        (plant_count + len(centres) * faces_per_clod + len(owners), 4), dtype="<f4"
    )
    split = plant_count + len(centres) * faces_per_clod
    clods = records[plant_count:split].reshape(len(centres), faces_per_clod, 4)
    clods[:, :, :3] = centres[:, None, :] * 0.001
    clods[:, :20, 3] = -0.48
    clods[:, 20:, 3] = 0.38
    records[split:, :3] = centres[owners] * 0.001
    records[split:, 3] = 0.23
    return records


def render_frames(
    gpu,
    tracks,
    r,
    size,
    view,
    summary=None,
    *,
    plant_packet=None,
    indices=None,
    additional_view=None,
    rebuild=False,
    initial_centres=None,
    wetness=None,
):
    """Yield each treatment at a shared instant before advancing the shoot."""
    outer, offsets, colors = soil(r)
    initial = tracks[0][0] if initial_centres is None else initial_centres
    owners, fragments, tints, counts, debris_normals = litter(
        np.vstack((initial, outer)), offsets, with_normals=True
    )
    refined, normals, parent = refine(np.vstack((initial, outer)), offsets)
    clod_ids = parent // offsets.shape[1]
    colors = colors[parent] * DAMP_SCALE
    dry_colors=dry_grains(colors) if wetness is not None else None
    # Litter begins with the sand tetrahedra, followed by the larger debris.
    end = 4 * counts["sand"]
    grit, grit_normals = rounded(fragments[:end].reshape(-1, 4, 3, 3), 1)
    corner_bytes = (
        normals.tobytes() + grit_normals.tobytes() + debris_normals[9 * end :]
    )
    fragments = np.concatenate((grit.reshape(-1, 3, 3), fragments[end:]))
    owners = np.concatenate((np.repeat(owners[:end], 4), owners[end:]))
    tints = np.concatenate((np.repeat(tints[:end], 4, axis=0), tints[end:]))
    if summary is not None:
        summary.update(litter=counts, static=len(outer))
    for i in range(len(tracks[0])) if indices is None else indices:
        t = i / FPS
        if plant_packet is None:
            plant = seedling(t)
            shoot = RayGeometry.sample(plant)
            rgb = np.array(
                [
                    c
                    for m, c in zip(
                        plant,
                        [(0.23, 0.49, 0.035), (0.13, 0.43, 0.014), (0.33, 0.61, 0.027)],
                    )
                    for _ in m.triangles
                ]
            )
            plant_normals = bytes(9 * len(rgb))
            bumps = 0
        else:
            shoot, rgb, plant_normals, bumps = plant_packet(t)
        for treatment,track in enumerate(tracks):
            p = track[i]
            centres = np.vstack((p, outer))
            triangles = (refined + centres.astype("<f4")[clod_ids, None, :]) * 0.001
            surfaces = surface_records(
                centres, offsets.shape[1], owners, len(shoot.order)
            )
            packed = np.concatenate(
                (
                    surfaces[: len(shoot.order)],
                    surfaces[len(shoot.order) + parent],
                    surfaces[-len(owners) :],
                )
            )
            packed[: len(rgb), 3] = bumps
            if hasattr(shoot, "blade_coordinates"):
                packed[:len(shoot.blade_coordinates),:3] = shoot.blade_coordinates
            debris = ((fragments + centres[owners, None, :]) * 0.001).astype("<f4")
            pigment=colors if wetness is None else grain_finish(dry_colors,colors,wetness(i,treatment))
            palette = np.vstack((rgb, pigment, tints)).astype("<f4")
            pose = SimpleNamespace(
                vertices=shoot.vertices + triangles.tobytes() + debris.tobytes(),
                order=range(len(palette)),
                topology=(shoot.topology, len(palette)),
                rest_positions=getattr(shoot,"rest_positions",b""),
                corner_attributes=getattr(shoot,"corner_attributes",b""),
            )
            buffers = dict(
                surfaces=packed.tobytes(), normals=plant_normals + corner_bytes
            )
            colors_bytes = palette.tobytes()
            rgba = gpu.render_macro(
                pose, colors_bytes, *size, samples=64, rebuild=rebuild, **buffers, **view(t)
            )
            if additional_view is not None:
                additional_view(i, pose, colors_bytes, buffers)
            if summary is not None:
                summary["triangles"] = len(palette)
            yield i, np.frombuffer(rgba, np.uint8).reshape(-1, 4)[:, :3].tobytes()


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    gpu = MetalMotionProbe()
    summary = {}
    track, r = simulate(stats=summary)
    size = (1280, 720)
    path = out / "macro.partial.mp4"
    writer = imageio_ffmpeg.write_frames(
        str(path), size, fps=FPS, quality=9, codec="libx264", macro_block_size=1
    )
    writer.send(None)
    timings = []
    try:
        for i, rgb in render_frames(gpu, [track], r, size, camera, summary):
            timings.append(gpu.last_gpu_seconds)
            writer.send(rgb)
            if i % 24 == 0:
                print(i, timings[-1], flush=True)
    finally:
        writer.close()
    if imageio_ffmpeg.count_frames_and_secs(str(path))[0] != N:
        raise RuntimeError("Incomplete macro sequence")
    path.replace(out / "macro.mp4")
    atomic_json(
        out / "report.json",
        dict(
            device=str(gpu.device.name()),
            frames=N,
            dynamic=len(r),
            **summary,
            median_gpu_seconds=float(np.median(timings)),
            max_motion_mm=float(np.linalg.norm(track - track[0], axis=-1).max()),
        ),
    )
