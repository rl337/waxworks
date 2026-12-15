"""Reed Bed continuous take inspection. All world coordinates here are in mm."""

import argparse
import ctypes as ct
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bench_contact import Bed, Shell, weather
from bench_scree import clear_stones, margin_grass, scatter, stone_bounds
from bench_timing import (
    camera,
    clock,
    exposure,
    normalize,
    scarlet_stage,
    spring,
    stage,
)
from poppy_stand import batches, stand
from soil_bonds import Bonds
from soil_macro import resolve_contacts
from soil_rounding import rounded

from waxworks.environment import pimpernel, pimpernel_fruit, pimpernel_growth
from waxworks.environment import spring_draba as dr
from waxworks.environment.airflow import Airflow
from waxworks.environment.dry_soil import dust
from waxworks.environment.grassland import Grassland
from waxworks.environment.pimpernel import ramp
from waxworks.environment.river_stones import pebble
from waxworks.environment.storm import StormOpening

ROOT = Path("build/productions/reed-bed")
OUT = ROOT / "take"
W, H = 576, 324
FPS = 24
cv2.setNumThreads(1)
V = ct.c_float * 3
P = ct.c_void_p


class View(ct.Structure):
    _fields_ = (
        [("w", ct.c_int), ("h", ct.c_int)]
        + [(k, V) for k in ("eye", "right", "up", "front", "sun", "solar")]
        + [(k, ct.c_float) for k in ("f", "day", "wet", "pool", "age", "time")]
        + [("rgb", P), ("depth", P), ("wind", P), ("cells", ct.c_int), ("scales", V)]
    )


def native():
    OUT.mkdir(exist_ok=True, parents=True)
    import os

    lib = OUT / f"bench-{os.getpid()}.so"
    subprocess.run(
        [
            "clang",
            "-O3",
            "-ffast-math",
            "-Wall",
            "-Werror",
            "-shared",
            "-fPIC",
            str(Path(__file__).with_name("bench_camera.c")),
            "-o",
            str(lib),
            "-lm",
        ],
        check=True,
    )
    n = ct.CDLL(str(lib.resolve()))
    lib.unlink()
    n.objects.argtypes = [P, ct.c_int, P, P, ct.c_float]
    n.terrain.argtypes = [P, ct.c_int, ct.c_int, P]
    n.shadows.argtypes = [P, P]
    n.shadows.restype = None
    n.sample_air.argtypes = [P, P, P]
    n.sample_air.restype = None
    n.meadow.argtypes = [P, ct.c_int, P, P]
    n.meadow.restype = None
    n.objects.restype = n.terrain.restype = None
    return n


def ground(g):
    # Geometric spacing keeps a fine root cavity inside a kilometre-scale grid.
    r = np.r_[
        np.arange(0, 2, 0.0125),
        np.geomspace(2, 250, 337, endpoint=False),
        np.geomspace(250, 3500000, 340),
    ]
    a = np.r_[-r[:0:-1], r]
    x, y = np.meshgrid(a * 0.001, a * 0.001)
    z = g.height(x, y)
    pitch = np.maximum(np.gradient(a)[None, :], np.gradient(a)[:, None]) * 0.001
    clay = g.fracture(x, y)[1]
    surf = dust(x, y, pitch, g.seed).with_clay(clay)
    mm = z * 1000 + 13
    shade, drained = weather(x * 1000, y * 1000, mm, pitch * 1000)
    z = (mm - 13) * 0.001 + surf.height
    south, east = np.gradient(z, a * 0.001, a * 0.001)
    norm = np.stack((-east, -south, np.ones_like(z)), axis=-1)
    norm /= np.linalg.norm(norm, axis=2, keepdims=True)
    water, cover = g.habitat(x, y)
    pool = g.basin(x, y, water)
    fertility = g.fertility(x[::4, ::4], y[::4, ::4])
    fertility = cv2.resize(fertility, (x.shape[1], x.shape[0]))
    return np.dstack(
        (
            x * 1000,
            y * 1000,
            z * 1000 + 13,
            surf.albedo * shade[..., None],
            norm,
            cover,
            pool * drained,
            fertility,
        )
    ).astype("f")


def rotation(a):
    return np.array(
        [[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]], "f"
    )


def sky_plate():
    movie = ROOT / "foothills/storm-volume/rain-contacts.mp4"
    if not movie.exists():
        subprocess.run(
            [
                sys.executable,
                str(Path(__file__).with_name("storm_study.py")),
                "--charged",
                "--timelapse",
            ],
            check=True,
        )
    gen = ff.read_frames(str(movie))
    meta = next(gen)
    if meta["size"] != (W, H) or meta["fps"] != FPS:
        raise ValueError(
            "Rebuild the opening at 576 × 324 and 24 fps with storm_study.py --contacts"
        )
    plate = [
        np.frombuffer(b, np.uint8).reshape(H, W, 3)
        for i, b in enumerate(gen)
        if i >= 29 * FPS
    ]
    if len(plate) != 9 * FPS:
        raise ValueError("Expected the full 38-second storm opening")
    return plate


class Take:
    def __init__(self, *, plate_factory=sky_plate, size=(W, H), ss=1):
        self.size = size
        self.ss = ss
        W, H = size
        self.scale = W / 576
        self.n = native()
        self.g = Grassland()
        self.air = Airflow(self.g.seed)
        self.opening = StormOpening()
        grains = ROOT / "bench/grains.npz"
        rebuild = not grains.is_file()
        if not rebuild:
            with np.load(grains) as cached:
                rebuild = "damp" not in cached.files
        if rebuild:
            import seed_bench

            seed_bench.OUT.mkdir(parents=True, exist_ok=True)
            seed_bench.layers()
        self.plate = plate_factory() if plate_factory else None
        self.ground = ground(self.g)
        patch = self.g.crevice()
        stone, _ = self.g.landmarks(patch)
        self.stone = stone * 1000 + [0, 0, 13]
        self.contact = Bed(self.ground)
        self.rot = rotation(0.37)
        self.shift = np.array([0.0, 0.0, -0.195])
        bed = np.load(ROOT / "bench/grains.npz")
        self.centers = bed["centers"] * 1000 + [0, 0, 13]
        tri = bed["vertices"][:, bed["faces"]]
        self.grains = rounded(tri, 1)[0] * 1000 + [0, 0, 13]
        # Re-seat the seeded grains on the washed-in bank.
        near = np.linalg.norm(self.centers[:, :2], axis=1) < 2.6
        h = self.contact.floor(self.centers[near, :2])
        dz = h - self.centers[near, 2] + 0.013
        self.centers[near, 2] += dz
        self.grains[near] += dz[:, None, None, None] * [0, 0, 1]
        self.grain_rgb = bed["damp"]
        self.j, self.i = np.mgrid[:H, :W].astype("f")
        self.rng = np.random.default_rng(981)
        self.noise = self.rng.normal(0, 0.004, (H, W)).astype("f")
        self.setup()
        # Render the actual foreground once from the storm camera. Both
        # passes share its perspective, soil, puddles and initial solar time.
        if self.plate is None:
            return
        self.foreground = self.frame(38, ground_only=True)
        self.wide_mask = np.clip((self.j / self.scale - 230) / 49, 0, 1)
        self.wide_mask = (self.wide_mask**2 * (3 - 2 * self.wide_mask))[..., None]
        self.wide = self.wide_frame(-1)

    def wide_frame(self, index):
        return self.composite_wide(self.plate[index])

    def composite_wide(self, storm):
        final = self.plate[-1]
        # Preserve the storm's ambient exposure and transient rain detail
        # without importing its painted puddle boundaries into the terrain.
        horizon = round(255 * self.scale)
        light = storm[horizon:].mean((0, 1)) / final[horizon:].mean((0, 1))
        difference = storm.astype("f") - final
        transient = difference - cv2.GaussianBlur(difference, (7, 7), 1.35)
        ground = self.foreground * light + 0.64 * transient
        return np.uint8(np.clip(storm + (ground - storm) * self.wide_mask, 0, 255))

    def rooted(self, points):
        return points @ self.rot + self.shift

    def setup(self):
        # Fine mobile grains are constrained by their damp neighbours.
        ids = np.flatnonzero(np.linalg.norm(self.centers, axis=1) < 2.2)
        origin = self.centers[ids]
        radius = np.linalg.norm(
            self.grains[ids] - origin[:, None, None, :], axis=-1
        ).mean((1, 2))
        bonds = Bonds("damp", origin, radius)
        p = origin.copy()
        self.motion = np.zeros((151, len(self.centers), 3), "f")
        for k in range(151):
            collider = pimpernel.contact_shapes(k / 10)
            collider[:, :3] = self.rooted(collider[:, :3])
            # Only the radicle continues through the bed after lift.
            if k >= 60:
                collider = collider[:21]
            for _ in range(3):
                p += (origin - p) * 0.045
                resolve_contacts(p, radius, collider)
                bonds.solve(p)
                p[:, 2] = np.maximum(p[:, 2], origin[:, 2])
            self.motion[k, ids] = (p - origin) * ramp(k, 0, 8)
        print(
            "seat",
            self.shift,
            "grain travel",
            np.linalg.norm(self.motion, axis=2).max(),
            flush=True,
        )
        near = np.linalg.norm(self.centers[:, :2], axis=1) < 2.4
        self.contact.grains(self.grains[near] + self.motion[72, near, None, None, :])
        self.shells = []
        for sign in (-1, 1):
            detach = 6.93 + 0.14 * sign
            shell = Shell(
                self.rooted(pimpernel.coat(detach, sign)[1]), sign, self.contact
            )
            self.shells.append((detach, shell))
            print(
                "landing",
                sign,
                shell.states[-1][0],
                shell.clearance,
                len(shell.states),
                flush=True,
            )
        path, _, _, normal = pimpernel_fruit.flower_frame(1, 5)
        self.landing = self.rooted(path[-1] + normal * 0.65)
        sites = []
        for i in range(-5, 5):
            for j in range(-2, 6):
                for plant in self.g.plants(i, j):
                    if plant.identity == "hero":
                        continue
                    xyz = np.array(plant.xyz) * 1000 + [0, 0, 13]
                    if plant.identity == "-1/0/1137":
                        self.draba = xyz
                        continue
                    # Leave the approach to the featured bloom clear of other runners.
                    if (
                        plant.species == self.g.species[0]
                        and np.linalg.norm(xyz[:2] - self.landing[:2]) < 31
                    ):
                        continue
                    sites.append(
                        (
                            *xyz,
                            self.g.species.index(plant.species),
                            plant.heading,
                            plant.emergence_day,
                            plant.scale,
                            plant.fertility,
                        )
                    )
        sites = np.array(sites, "f")
        self.scree = []
        bounds = [stone_bounds(self.stone[None])]
        xy, size = scatter(self.g.seed)
        h = self.g.height(*(xy.T / 1000)) * 1000 + 13
        for k in range(5):
            mesh, _ = pebble(k, 1, 1)
            tri = np.array(mesh.vertices)[mesh.triangles]
            tri -= tri.mean((0, 1))
            centers = np.c_[xy, h][k::5]
            xyz = (
                tri[None] * size[k::5, None, None, None] + centers[:, None, None, :]
            ).astype("f")
            bounds.append(stone_bounds(xyz))
            radius = np.linalg.norm(tri, axis=-1).max() * size[k::5]
            self.scree.append(
                (
                    centers,
                    radius,
                    xyz,
                    np.array([0.115, 0.084, 0.054]) * (0.62 + 0.25 * k),
                )
            )
        rocks = np.concatenate(bounds)
        sites, self.contacts = clear_stones(
            np.vstack([sites, margin_grass(self.g, rocks)]), rocks
        )
        self.sites = sites[np.argsort(np.linalg.norm(sites[:, :2], axis=1))]
        self.poppies = stand(
            lambda x, y: self.g.height(x / 1000, y / 1000) * 1000 + 13, self.g
        )
        self.ranges = np.linalg.norm(self.sites[:, :2], axis=1)

    def draw(self, points, colors, trans=0):
        xyz = np.ascontiguousarray(points, "f").reshape(-1, 3, 3)
        if not len(xyz):
            return
        colors = np.ascontiguousarray(np.broadcast_to(colors, (len(xyz), 3)), "f")
        self.n.objects(
            ct.byref(self.view), len(xyz), xyz.ctypes.data, colors.ctypes.data, trans
        )

    def planting(self, t, grid):
        if self.distance < 300 or t > 90:
            age = scarlet_stage(t)
            if age >= 24:
                organs = pimpernel_fruit.pose(age - 24)
            elif age > 0:
                organs = pimpernel_growth.pose(age)
            else:
                organs = pimpernel.pose(stage(t))
            tri = self.rooted(np.concatenate([o[1] for o in organs]))
            start = len(organs[0][1])
            for detach, shell in self.shells:
                end = start + len(shell.local)
                if stage(t) >= detach:
                    tri[start:end] = shell.sample((stage(t) - detach) * 0.09)
                piece = tri[start:end]
                start = end
                if self.distance < 35:
                    # Project the shell underside onto the bank. Feather the
                    # occlusion as the cotyledons lift it away from the soil.
                    points = piece.reshape(-1, 3)
                    mid = len(grid) // 2
                    patch = grid[mid - 157 : mid + 158, mid - 157 : mid + 158]
                    x, y, z = patch[:, :, :3].transpose(2, 0, 1)
                    shadow = np.ones_like(x)
                    for px, py, pz in points[::800]:
                        if pz > 0.85:
                            continue
                        r2 = (x - px) ** 2 + (y - py) ** 2 + np.maximum(0, pz - z) ** 2
                        shadow = np.minimum(shadow, r2)
                    patch[:, :, 3:6] *= (1 - 0.64 * np.exp(-shadow / 0.082))[:, :, None]
            return tri, np.concatenate([o[2] for o in organs])
        return None

    framing = staticmethod(camera)
    illumination = staticmethod(exposure)

    def frame(self, t, *, layers=None, ground_only=False, wind_time=None):
        if t < 38:
            return self.wide_frame(round((t - 29) * FPS))
        W, H = self.size
        age = spring(t)
        stem, bolt, stretch = dr.scape(
            53, np.random.default_rng(22).uniform(-6, 6), age, 1.4 * dr.UP
        )
        base, bud = dr.attachment(0, age, stem, bolt, stretch, 53)
        flower = self.draba + dr.pedicel(0, base, bud, stretch)[0][-1]
        target, d, tilt, yaw, focal = self.framing(t, flower, self.landing)
        self.distance = d
        f = W * focal
        c, s = np.cos(tilt), np.sin(tilt)
        front = np.array([0, c, -s]) @ rotation(yaw)
        right = normalize(np.cross(front, [0, 0, 1]))
        up = np.cross(right, front)
        eye = target - d * front
        days = clock(t)
        raw = np.array(self.opening.solar.direction(self.opening.initial, days * 86400))
        day, sun = self.illumination(t, raw)
        if 43 < t < 46:
            # Hold the indirect key through the compressed first night.
            # A moving below-horizon key otherwise sweeps a false highlight
            # across the wet sediment just before the first dawn.
            morning = self.opening.solar.direction(
                self.opening.initial, clock(46) * 86400
            )
            _, fill = exposure(46, morning)
            blend = ramp(t, 43.5, 45.2)
            sun = normalize((1 - blend) * sun + blend * fill)
        wet = 1 - 0.30 * ramp(t, 43, 74)
        pool = 1 - ramp(t, 43, 47)
        rgb = np.zeros((H * self.ss, W * self.ss, 3), "f")
        depth = np.full(rgb.shape[:2], 1e8, "f")
        wind = self.air.grid(t if wind_time is None else wind_time) if t > 48 else None
        self.view = View(
            W * self.ss,
            H * self.ss,
            V(*eye),
            V(*right),
            V(*up),
            V(*front),
            V(*sun),
            V(*raw),
            f * self.ss,
            day,
            wet,
            pool,
            days,
            t,
            rgb.ctypes.data,
            depth.ctypes.data,
            wind.ctypes.data if wind is not None else None,
            self.air.cells,
            V(*self.air.scales),
        )
        # Skip invisible distant rings for the close shots.
        grid = self.ground
        mid = len(grid) // 2
        n = min(
            mid,
            1 + np.searchsorted(grid[mid, mid:, 0], (d + np.linalg.norm(target)) * 10),
        )
        if tilt < 0.54 and d > 20:
            n = mid
        grid = np.ascontiguousarray(grid[mid - n : mid + n + 1, mid - n : mid + n + 1])
        if d < 35 and np.shares_memory(grid, self.ground):
            grid = grid.copy()
        plant = self.planting(t, grid)
        self.n.terrain(
            ct.byref(self.view), grid.shape[1], grid.shape[0], grid.ctypes.data
        )
        self.draw(self.stone, [0.156, 0.131, 0.108])
        if d < 340:
            pick = np.linalg.norm(self.centers - target, axis=1) < d * 1.65
            u = stage(t) * 10
            k = min(int(u), 149)
            delta = self.motion[k] + (u - k) * (self.motion[k + 1] - self.motion[k])
            self.draw(
                self.grains[pick] + delta[pick, None, None, :],
                np.repeat(self.grain_rgb[pick], self.grains.shape[1], axis=0),
            )
        for centers, radius, xyz, color in self.scree:
            rel = centers - eye
            z = rel @ front
            visible = (
                (z > radius)
                & (radius * f > 0.45 * z)
                & (abs(rel @ right) < z * W / (2 * f) + 2 * radius)
                & (abs(rel @ up) < z * H / (2 * f) + 2 * radius)
            )
            self.draw(xyz[visible], color)
        if plant is not None:
            self.draw(*plant, 0.4)
        if t >= 94:
            organs = list(
                dr.draba(np.random.default_rng(22), 53, age, sparse=self.ss == 1)
            )
            stem_air = V()
            self.n.sample_air(ct.byref(self.view), V(*self.draba), stem_air)
            points = np.concatenate([o[1] for o in organs]) + self.draba
            # Pin the crown and let the stalk respond progressively with height.
            weight = np.clip((points[..., 2] - self.draba[2]) / 53, 0, 1) ** 2
            points += weight[..., None] * np.array(stem_air) * 1.35
            self.draw(
                points,
                np.concatenate([o[2] for o in organs]),
                0.44,
            )
        if t > 48:
            for points, color in batches(self.poppies, days, day):
                self.draw(points, color, 0.38)
            count = np.searchsorted(self.ranges, 300 + 30 * d)
            self.n.meadow(
                ct.byref(self.view),
                count,
                self.sites.ctypes.data,
                self.contacts.ctypes.data,
            )
        if self.ss > 1:
            # Resolve linear triangle coverage before tone mapping. Preserve
            # nearest depth for shadow and focus queries at silhouette edges.
            uncovered = cv2.resize(
                (depth > 1e7).astype("f"), self.size, interpolation=cv2.INTER_AREA
            )
            rgb = cv2.resize(rgb, self.size, interpolation=cv2.INTER_AREA)
            depth = depth.reshape(H, self.ss, W, self.ss).min(axis=(1, 3))
            self.view.w = W
            self.view.h = H
            self.view.f = f
            self.view.rgb = rgb.ctypes.data
            self.view.depth = depth.ctypes.data
        height = front[2] + (H / 2 - self.j) * up[2] / f
        sky = depth > 1e7 if self.ss == 1 else uncovered > 0
        # Maintain a readable floor in moonlight.
        twilight = 4 * day * (1 - day)
        occlusion = np.zeros((H, W), "f")
        self.n.shadows(ct.byref(self.view), occlusion.ctypes.data)
        rgb *= (
            1
            - (0.25 + 0.24 * day) * cv2.GaussianBlur(occlusion, (7, 7), 1.45)[..., None]
        )
        if sky.any():
            altitude = np.clip(height[sky], 0, 1)
            horizon = np.exp(-altitude * 5)[:, None]
            blue = np.array([0.078, 0.235, 0.54]) * (0.38 + 0.62 * day)
            low = np.array([0.50, 0.58, 0.68]) * (0.32 + 0.68 * day)
            low += np.array([0.32, -0.14, -0.38]) * twilight
            color = blue + horizon * (low - blue)
            # Celestial motion is visible only while individual days are legible.
            if t < 92:
                for body, strength in [(raw, 1.0), (-raw, 0.18)]:
                    facing = body @ front
                    if facing < 0.45:
                        continue
                    x = (self.i[sky] - W * 0.5) / f - body @ right / facing
                    y = (H * 0.5 - self.j[sky]) / f - body @ up / facing
                    radius = np.hypot(x, y)
                    glow = (
                        np.exp(-radius * 10) * 0.72
                        + np.clip((0.011 - radius) * 530, 0, 1) * 3
                    )
                    color += strength * glow[:, None] * (1 - ramp(t, 89.5, 92))
            if self.ss > 1:
                rgb[sky] += color * uncovered[sky, None]
            else:
                rgb[sky] = color
        tint = (
            np.array([0.44, 0.62, 0.93]) * (1 - day)
            + day * np.array([1.04, 1, 0.89])
            + twilight * np.array([0.12, 0.014, -0.044])
        )
        rgb *= tint.astype("f")
        # Soft shoulder preserves texture on white petals across the solar cycle.
        light = rgb * 1.32
        light -= np.maximum(light - 0.54, 0) ** 2 / (np.maximum(light - 0.54, 0) + 0.52)
        frame = np.clip(light, 0, 1) ** 0.455
        frame = np.uint8(255 * np.clip(frame + self.noise[:, :, None], 0, 1))
        if d > 40 and self.ss == 1:
            frame = cv2.GaussianBlur(frame, (3, 3), 0.56)
        # Depth-dependent defocus keeps attention on the focus plane.
        blur = np.clip(
            (np.abs(1 - d / np.maximum(depth, 0.001)) - 0.10) * 1.35, 0, 1
        ) * ramp(110 - d, 0, 90)
        if blur.max() > 0:
            out = cv2.GaussianBlur(frame, (13, 13), 2.6)
            frame = np.uint8(frame * (1 - blur[..., None]) + out * blur[..., None])
        if t < 46:
            # Keep the sunset reflection warm until the pool is behind us.
            warmth = ramp(raw[2], -0.33, 0.2)
            oblique = np.clip((0.48 + height) / 0.38, 0, 1)
            gain = 1 - 0.22 * warmth * oblique
            frame = np.uint8(
                np.clip(
                    frame
                    * gain[..., None]
                    * [1 + 0.09 * warmth, 1 - 0.055 * warmth, 1 - 0.25 * warmth],
                    0,
                    255,
                )
            )
        if ground_only:
            return frame
        if t < 40.4:
            angle = tilt - np.deg2rad(-11)
            v = (H / 2 - self.j) / f
            denom = np.cos(angle) + v * np.sin(angle)
            u0 = (W / 2 + (self.i - W / 2) / denom).astype("f")
            v0 = (H / 2 - f * (v * np.cos(angle) - np.sin(angle)) / denom).astype("f")
            prior = cv2.remap(
                self.wide, u0, v0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
            )
            if layers is not None:
                layers(t, self.wide, frame, u0, v0)
            # Only crossfade where both images already see the same geometry.
            v0 = v0 / self.scale
            a = np.clip((v0 - 281) / 40, 0, 1) * ramp(t, 38, 38.5)
            a = np.maximum(a, np.clip((v0 - 321) / 2, 0, 1))
            # At the sides, leave the texture before reaching its last texel.
            side = np.clip((14 - np.minimum(u0, W - 1 - u0) / self.scale) / 14, 0, 1)
            a = np.maximum(a, side * np.clip((v0 - 256) / 25, 0, 1) * ramp(t, 38, 38.5))
            a = (a * a * (3 - 2 * a))[..., None]
            frame = np.uint8(np.rint(prior * (1 - a) + frame * a))
        return frame


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", type=int, default=29)
    parser.add_argument("--end", type=int, default=47)
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--name", default="descent")
    parser.add_argument(
        "--hold-scene",
        type=float,
        help="Freeze the shot at this second while wind advances",
    )
    args = parser.parse_args()
    if not 29 <= args.start < args.end <= 128 or args.step < 1:
        parser.error("Choose an increasing interval within 29–128 and a positive step")
    start = time.monotonic()
    take = Take()
    writer = ff.write_frames(
        str(OUT / (args.name + ".mp4")),
        (W, H),
        fps=FPS / args.step,
        quality=8,
        macro_block_size=1,
        output_params=["-movflags", "+faststart"],
    )
    writer.send(None)
    metrics = []
    try:
        for i in range(args.start * FPS, args.end * FPS, args.step):
            scene = i / FPS if args.hold_scene is None else args.hold_scene
            rgb = take.frame(scene, wind_time=i / FPS)
            writer.send(np.ascontiguousarray(rgb).tobytes())
            metrics.append([i, float(rgb.mean()), float(rgb.std()), clock(scene)])
            if i % 24 == 0:
                cv2.imwrite(str(OUT / f"{i // 24}.jpg"), rgb[:, :, ::-1])
                print(i // 24, round(time.monotonic() - start, 1), flush=True)
    finally:
        writer.close()
    (OUT / (args.name + ".json")).write_text(json.dumps(metrics))


if __name__ == "__main__":
    main()
