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
from bench_seed import bloom_surface, draw_surface, seed_surfaces, track_organ
from bench_timing import (
    camera,
    clock,
    exposure,
    night_lighting,
    normalize,
    scarlet_stage,
    spring,
    stage,
)
from poppy_stand import batches, stand
from reed_lens import defocus, pimpernel_lens, shadow_filter, tone_map
from soil_bonds import Bonds
from soil_macro import resolve_contacts
from soil_rounding import rounded

from waxworks.environment import pimpernel, pimpernel_fruit, pimpernel_growth
from waxworks.environment import spring_draba as dr
from waxworks.environment.airflow import Airflow
from waxworks.environment.dry_soil import dust
from waxworks.environment.grassland import Grassland
from waxworks.environment.meadow_scene import MeadowScene
from waxworks.environment.pimpernel import ramp
from waxworks.environment.river_stones import pebble
from waxworks.environment.storm import StormOpening
from waxworks.models.detail import SceneRole
from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

ROOT = ProductionWorkspace(repo_root()).output_path("reed-bed")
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
        + [
            ("rgb", P),
            ("depth", P),
            ("wind", P),
            ("cells", ct.c_int),
            ("scales", V),
            ("focus", ct.c_float),
            ("pupil", ct.c_float),
            ("dry_plain", ct.c_int),
            ("flower_role",ct.c_int),("grass_role",ct.c_int),
            ("rock_center", V), ("rock_radius", V),
        ]
    )


def native(*, coverage=False, growth=False, strand_lanes=1):
    if strand_lanes not in (1, 2, 3, 4):
        raise ValueError("Unsupported strand lanes")
    OUT.mkdir(exist_ok=True, parents=True)
    import os

    lib = (
        OUT
        / f"bench-{os.getpid()}{f'-fur{strand_lanes}' if strand_lanes > 1 else '-tiles' if coverage else '-growth' if growth else ''}.so"
    )
    subprocess.run(
        [
            "clang",
            *(["-DWW_GROWTH", "-pthread"] if growth else []),
            *(
                [f"-DWW_STRAND_LANES={strand_lanes}", "-pthread"]
                if strand_lanes > 1
                else []
            ),
            "-O3",
            "-ffast-math",
            "-Wall",
            "-Werror",
            "-shared",
            "-fPIC",
            str(
                Path(__file__).with_name(
                    "coverage_tiles.c" if coverage else "bench_camera.c"
                )
            ),
            "-o",
            str(lib),
            "-lm",
        ],
        check=True,
    )
    n = ct.CDLL(str(lib.resolve()))
    lib.unlink()
    from waxworks.environment.plant_detail import MeadowPlant

    n.plant_level.argtypes=[ct.c_int,ct.c_int,ct.c_float,ct.c_int,ct.c_int,ct.c_int,P]
    n.plant_level.restype=None
    n.plant_meshes=[]
    for scarlet,species in enumerate(("draba","pimpernel")):
        plant=MeadowPlant(species)
        for minimum,level in plant.detail_profile.levels:
            mesh=plant.bloom(level)
            n.plant_meshes.append(mesh)
            n.plant_level(scarlet,level,minimum,plant.leaf_rows[level],plant.stem_sides[level],len(mesh),mesh.ctypes.data)
    n.lens_edges.argtypes = [ct.c_int, ct.c_int, P, P, P]
    n.lens_edges.restype = None
    n.lens_layer.argtypes = [ct.c_int, P, P, ct.c_float, P]
    n.lens_level.argtypes = [
        ct.c_int,
        ct.c_int,
        P,
        P,
        ct.c_int,
        ct.c_int,
        P,
        ct.c_float,
        ct.c_float,
        ct.c_float,
    ]
    n.lens_layer.restype = n.lens_level.restype = None
    n.wildflowers.argtypes = [P, ct.c_int, P, ct.c_int, ct.c_float]
    n.wildflowers.restype = None
    n.objects.argtypes = [P, ct.c_int, P, P, ct.c_float]
    if not coverage:
        n.field_objects.argtypes = n.objects.argtypes
        n.field_objects.restype = None
    n.seed_mesh.argtypes = [P, ct.c_int, P]
    n.seed_mesh.restype = None
    n.pebbles.argtypes = [P, ct.c_int, ct.c_int, P, P, P, P]
    n.pebbles.restype = None
    n.terrain.argtypes = [P, ct.c_int, ct.c_int, P]
    if not coverage:
        n.terrain_bands.argtypes = [*n.terrain.argtypes, ct.c_int]
        n.terrain_bands.restype = None
        n.terrain_refined.argtypes = [*n.terrain_bands.argtypes, P, P, ct.c_float, P, P]
        n.terrain_refined.restype = ct.c_int
    if not growth:
        n.shadows.argtypes = [P, P]
        n.shadows.restype = None
        n.rock_shadows.argtypes = [P, P, P, P]
        n.rock_shadows.restype = None
    n.sample_air.argtypes = [P, P, P]
    n.sample_air.restype = None
    n.meadow.argtypes = [P, ct.c_int, P, P]
    n.meadow.restype = None
    if not growth and not coverage:
        n.meadow_spans.argtypes = n.meadow.argtypes
        n.meadow_spans.restype = None
    n.objects.restype = n.terrain.restype = None
    return n


def ground(g, opening=None):
    # Geometric spacing keeps a fine root cavity inside a kilometre-scale grid.
    r = np.r_[
        np.arange(0, 2, 0.0125),
        np.geomspace(2, 250, 337, endpoint=False),
        np.geomspace(250, 3500000, 340),
    ]
    return ground_samples(g, opening, np.r_[-r[:0:-1], r])


def ground_samples(g, opening, a):
    """Evaluate the film bed on a shared increasing x/y axis in millimetres."""
    x, y = np.meshgrid(a * 0.001, a * 0.001)
    z = g.height(x, y)
    pitch = np.maximum(np.gradient(a)[None, :], np.gradient(a)[:, None]) * 0.001
    clay = g.fracture(x, y)[1]
    loose = dust(x, y, pitch, g.seed)
    surf = loose.with_clay(clay)
    # One parent material across the seed hollow. Keep compaction in
    # the relief, and retain the colour of the surrounding distant bed.
    radius = np.hypot(x, y) * 1000
    local = np.clip((24 - radius) / 8, 0, 1) * np.clip((radius - 4) / 2, 0, 1)
    albedo = surf.albedo + local[..., None] * (loose.albedo - surf.albedo)
    del loose, local, radius
    mm = z * 1000 + 13
    shade, drained = weather(x * 1000, y * 1000, mm, pitch * 1000)
    z = (mm - 13) * 0.001 + surf.height
    water, cover = g.habitat(x, y)
    pool = g.basin(x, y, water)
    if opening is None:
        # Basin projection precedes rainfall. Do not wet the terrain here.
        pool *= drained
    else:
        from reed_runoff import MAX_RETAINED_MM, bank_lift, storm_fork

        axis, retained, deposit = storm_fork(g, opening)
        near = np.flatnonzero(abs(a) < axis[-1])
        region = np.ix_(near, near)
        uv = np.interp(a[near], axis, np.arange(len(axis))).astype("f")
        maps = np.meshgrid(uv, uv)
        fade = np.clip((48 - np.maximum(abs(x[region]), abs(y[region])) * 1000) / 10, 0, 1)
        fines = cv2.remap(deposit, *maps, cv2.INTER_LINEAR) * fade
        moisture = cv2.remap(retained, *maps, cv2.INTER_LINEAR)
        z[region] += 0.001 * bank_lift(
            g, x[region] * 1000, y[region] * 1000, moisture, opening
        )
        # Feather deposited relief out across the solved seed contact shelf.
        support = np.clip((np.hypot(x[region], y[region]) * 1000 - 5) / 4, 0, 1)
        z[region] += 0.001 * fines * support
        shade[region] *= 1 + np.clip(2 * fines, -0.12, 0.22)
        fill = np.clip(moisture / MAX_RETAINED_MM, 0, 1)
        shade[region] *= 1 + 0.19 * fade * (1 - fill)
        # Retained moisture survives inside the drained shelf.
        pool[region] += fade * (fill - pool[region])
    south, east = np.gradient(z, a * 0.001, a * 0.001)
    norm = np.stack((-east, -south, np.ones_like(z)), axis=-1)
    norm /= np.linalg.norm(norm, axis=2, keepdims=True)
    # Near a steep lip the grid can step across a whole clay wall. Filter
    # only its lighting normals where the pitch approaches the 0.235 mm wall.
    # Leave contact heights, the resolved seed shelf and loose grain intact.
    coarse = np.clip((pitch * 1000 - 0.08) / 0.155, 0, 1)
    steep = cv2.dilate(1 - norm[..., 2], np.ones((5, 5), np.uint8))
    weight = coarse * np.clip((steep - 0.12) / 0.28, 0, 1)
    weight = cv2.GaussianBlur(weight, (0, 0), 0.8)
    norm += weight[..., None] * (cv2.GaussianBlur(norm, (0, 0), 2.0) - norm)
    norm /= np.linalg.norm(norm, axis=2, keepdims=True)
    fertility = g.fertility(x[::4, ::4], y[::4, ::4])
    fertility = cv2.resize(fertility, (x.shape[1], x.shape[0]))
    return np.dstack(
        (
            x * 1000,
            y * 1000,
            z * 1000 + 13,
            albedo * shade[..., None],
            norm,
            cover,
            pool,
            fertility,
        )
    ).astype("f")


def storm_basins(width, height):
    """Project the actual drained meadow into the fixed opening camera."""
    n = native()
    n.basin_pass.argtypes = [P, ct.c_int, ct.c_int, P]
    n.basin_pass.restype = None
    grid = np.ascontiguousarray(ground(Grassland()))
    target, distance, tilt, yaw, focal = camera(38)
    front = np.array([0, np.cos(tilt), -np.sin(tilt)]) @ rotation(yaw)
    right = normalize(np.cross(front, [0, 0, 1]))
    rgb = np.zeros((height, width, 3), "f")
    depth = np.full((height, width), 1e8, "f")
    view = View(width, height, V(*(target - distance * front)), V(*right),
                V(*np.cross(right, front)), V(*front))
    view.f = width * focal
    view.rgb, view.depth = rgb.ctypes.data, depth.ctypes.data
    n.basin_pass(ct.byref(view), grid.shape[1], grid.shape[0], grid.ctypes.data)
    return rgb[..., 0].clip(0, 1)


def rotation(a):
    return np.array(
        [[np.cos(a), np.sin(a), 0], [-np.sin(a), np.cos(a), 0], [0, 0, 1]], "f"
    )


def sky_plate():
    movie = ROOT / "foothills/storm-volume/rain-recession.mp4"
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


def grain_cache():
    grains = ROOT / "bench/grains.npz"
    rebuild = not grains.is_file()
    if not rebuild:
        with np.load(grains) as cached:
            rebuild = "damp" not in cached.files
    if rebuild:
        import seed_bench

        seed_bench.OUT.mkdir(parents=True, exist_ok=True)
        seed_bench.layers()
    return grains


def landmark_normals(points):
    """Smooth the worn landmark across shared corners, after nonuniform scaling."""
    _, index = np.unique(points.reshape(-1, 3), axis=0, return_inverse=True)
    index = index.reshape(-1, 3)
    face = np.cross(points[:, 1] - points[:, 0], points[:, 2] - points[:, 0])
    shared = np.zeros((index.max() + 1, 3))
    np.add.at(shared, index, face[:, None])
    shared /= np.maximum(np.linalg.norm(shared, axis=1, keepdims=True), 1e-15)
    return np.rint(127 * shared[index]).astype("i1")


def landmark_bounds(points):
    """Fit a soft shadow proxy in receiver coordinates, in millimetres."""
    vertices = points.reshape(-1, 3)
    lo, hi = vertices.min(0), vertices.max(0)
    return V(*((hi + lo) / 2)), V(*((hi - lo) / 2))


def draw_landmark(board, points, normals):
    """Use one lightly transmitting mineral on both visits to the clearing."""
    Take.draw_pebbles(board, points[None], normals, [0.156, 0.131, 0.108], [1])


class Take:
    def __init__(self, *, plate_factory=sky_plate, size=(W, H), ss=1,scene=MeadowScene(),linear_output=False):
        self.linear_output = linear_output
        self.scene=scene
        self.size = size
        self.ss = ss
        W, H = size
        self.scale = W / 576
        self.n = native()
        self.g = Grassland()
        self.air = Airflow(self.g.seed)
        self.opening = StormOpening()
        grains = grain_cache()
        self.plate = plate_factory() if plate_factory else None
        if self.plate is not None and self.plate[0].shape[:2] != (H, W):
            self.plate = [
                cv2.resize(im, size, interpolation=cv2.INTER_AREA) for im in self.plate
            ]
        self.ground = ground(self.g, self.opening)
        patch = self.g.crevice()
        stone, _ = self.g.landmarks(patch)
        self.stone = stone * 1000 + [0, 0, 13]
        self.stone_normals = landmark_normals(self.stone)
        self.rock_bounds = landmark_bounds(self.stone)
        self.contact = Bed(self.ground)
        self.rot = rotation(0.37)
        self.shift = np.array([0.0, 0.0, -0.195])
        bed = np.load(grains)
        self.centers = bed["centers"] * 1000 + [0, 0, 13]
        tri = bed["vertices"][:, bed["faces"]]
        grains, self.grain_normals = rounded(tri, 1)
        self.grains = grains * 1000 + [0, 0, 13]
        # Re-seat the seeded grains on the washed-in bank.
        near = np.linalg.norm(self.centers[:, :2], axis=1) < 2.6
        h = self.contact.floor(self.centers[near, :2])
        dz = h - self.centers[near, 2] + 0.013
        self.centers[near, 2] += dz
        self.grains[near] += dz[:, None, None, None] * [0, 0, 1]
        self.grain_rgb = bed["damp"]
        # The take already has its own sand and scree. Bind organic litter
        # to the same moving clods as the seed, in millimetres.
        from soil_litter import litter

        offsets = tri * 1000 - bed["centers"][:, None, None, :] * 1000
        spans = []
        owner, local, tint, _ = litter(self.centers, offsets, organic_only=True, spans=spans)
        self.fragments = spans
        self.organic = owner, local + self.centers[owner, None, :], tint
        bed.close()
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
        return self.composite_wide(self.plate[index], 38 if index < 0 else 29 + index / FPS)

    def composite_wide(self, storm, t):
        # Keep the same basins while the storm grade yields to the ground camera.
        weight = ramp(t, 36, 38)
        if weight <= 0:
            return storm
        final = self.plate[-1]
        # Preserve the storm's ambient exposure and transient rain detail
        # while the fixed camera waits for the tilt.
        horizon = round(255 * self.scale)
        light = storm[horizon:].mean((0, 1)) / np.maximum(final[horizon:].mean((0, 1)), 1e-8)
        difference = storm.astype("f") - final
        transient = difference - cv2.GaussianBlur(difference, (7, 7), 1.35)
        ground = self.foreground * light + 0.64 * transient
        result = storm + (ground - storm) * (self.wide_mask * weight)
        return result.astype("f") if storm.dtype.kind == "f" else np.uint8(np.clip(result, 0, 255))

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
            faces = np.asarray(mesh.triangles)
            shared = np.zeros_like(mesh.vertices, dtype=float)
            normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            np.add.at(shared, faces, normal[:, None])
            shared /= np.linalg.norm(shared, axis=1, keepdims=True)
            centers = np.c_[xy, h][k::5]
            # Weakly aligned gravel. Rotate each template and its shading
            # normals together before computing plant clearance.
            yaw = np.random.default_rng([self.g.seed, 981, k]).uniform(
                0, 2 * np.pi, len(centers)
            )
            c, s = np.cos(yaw), np.sin(yaw)
            rot = np.zeros((len(yaw), 3, 3), "f")
            rot[:, 0, 0] = rot[:, 1, 1] = c
            rot[:, 0, 1], rot[:, 1, 0], rot[:, 2, 2] = s, -s, 1
            normals = np.rint(127 * (shared[faces] @ rot[:, None])).astype("i1")
            xyz = (
                (tri @ rot[:, None]) * size[k::5, None, None, None] + centers[:, None, None, :]
            ).astype("f")
            bounds.append(stone_bounds(xyz))
            radius = np.linalg.norm(tri, axis=-1).max() * size[k::5]
            self.scree.append(
                (
                    centers,
                    radius,
                    xyz,
                    normals,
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

    def draw(self, points, colors, trans=0, *, field=False):
        xyz = np.ascontiguousarray(points, "f").reshape(-1, 3, 3)
        if not len(xyz):
            return
        colors = np.ascontiguousarray(np.broadcast_to(colors, (len(xyz), 3)), "f")
        raster = self.n.field_objects if field else self.n.objects
        raster(
            ct.byref(self.view), len(xyz), xyz.ctypes.data, colors.ctypes.data, trans
        )

    def draw_litter(self, spans, show, points, tint, samples):
        from waxworks.environment.meadow_macro import (
            BARK,
            LITTER,
            ROOT,
            footprint_for,
            litter_tint,
            refine_fragment,
            tissue_light,
        )

        v = self.view
        color = litter_tint(spans, show, points, tint, v, samples) * (1 - 0.46 * v.wet)
        faces = len(points)
        payload = faces * 48
        base = offset = start = 0
        for kind, count in spans:
            selected = show[base]
            base += count
            if not selected:
                continue
            section = slice(offset, offset + count)
            offset += count
            if kind == "leaf":
                continue
            feature = {"twig": BARK, "root": ROOT, "membrane": LITTER}[kind]
            if kind != "membrane":
                section = slice(section.start, section.start + 120)
            xyz = points[section]
            weight = feature.weight(footprint_for(xyz, np.asarray(v.eye), v, samples))
            if weight:
                self.draw(points[start:section.start], color[start:section.start])
                light = tissue_light(xyz, color[section], v, weight)
                vertices = np.ascontiguousarray(refine_fragment(xyz, light, kind, weight), "f")
                self.n.seed_mesh(ct.byref(v), len(vertices), vertices.ctypes.data)
                faces += len(vertices) - len(xyz)
                payload += vertices.nbytes - len(xyz) * 48
                start = section.stop
        self.draw(points[start:], color[start:])
        return faces, payload

    def draw_pebbles(self, points, normals, colors, keys=None):
        if not len(points):
            return
        xyz = np.ascontiguousarray(points, "f")
        normals = np.ascontiguousarray(np.broadcast_to(normals, xyz.shape), "i1")
        colors = np.ascontiguousarray(np.broadcast_to(colors, (len(xyz), 3)), "f")
        if keys is None:
            keys = np.arange(len(xyz), dtype=np.uint32) + 3
        keys = np.ascontiguousarray(keys, dtype=np.uint32)
        if keys.shape != (len(xyz),):
            raise ValueError("Expected one mineral key per pebble")
        costs = getattr(self, "object_costs", None)
        if costs is not None:
            start = time.perf_counter()
        self.n.pebbles(
            ct.byref(self.view),
            len(xyz),
            xyz.shape[1],
            xyz.ctypes.data,
            normals.ctypes.data,
            colors.ctypes.data,
            keys.ctypes.data,
        )

        if costs is not None:
            costs.record("mineral/mesh", start, len(xyz)*xyz.shape[1],
                         xyz.nbytes+normals.nbytes+colors.nbytes)

    def planting(self, t, grid):
        if self.distance < 300 or t >= 74:
            age = scarlet_stage(t)
            if age >= 24:
                organs = pimpernel_fruit.pose(age - 24)
            elif age > 0:
                organs = pimpernel_growth.pose(age)
            else:
                organs = pimpernel.pose(stage(t))
            if 45 <= t < 85 and self.distance < 40:
                later = t + 1/60
                next_age = scarlet_stage(later)
                future = (pimpernel_growth.pose(next_age) if next_age > 0
                          else pimpernel.pose(stage(later)))
                self.view.future_organs = {name:self.rooted(xyz) for name,xyz,*_ in future}
                for (detach,shell),organ in zip(self.shells,organs[1:3]):
                    if stage(later) >= detach:
                        self.view.future_organs[organ[0]] = shell.sample((stage(later)-detach)*.09)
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
            if age == 0 or (age < 24 and t < 88):
                return seed_surfaces(
                    organs,
                    tri,
                    np.array(self.view.sun),
                    stage(t),
                    self.distance,
                    self.rot,
                    self.shift, view=self.view, samples=self.ss,
                )
            if age >= 24:
                return self.bloom_layers(organs, tri)
            return tri, np.concatenate([o[2] for o in organs])
        return None

    def bloom_layers(self, organs, tri):
        start = 0
        eye, sun = np.array(self.view.eye), np.array(self.view.sun)
        for name, points, colors, normals, _ in organs:
            part = tri[start:start + len(points)]
            start += len(points)
            track_organ(self.view,name,part)
            light = (normals @ self.rot @ sun) / 127
            lit = colors[:, None, :] * (0.54 + 0.56 * abs(light))[..., None]
            surface = bloom_surface(name, part, colors, eye, sun, view=self.view, samples=self.ss, fallback=lit)
            if surface is None:
                surface = np.concatenate((part, lit), axis=-1)
            yield surface

    framing = staticmethod(camera)
    illumination = staticmethod(exposure)
    adapt_to_night = True

    def frame(self, t, *, layers=None, ground_only=False, wind_time=None):
        """Render one exposure, preserving site order and blade contacts.

        Parallel growth selects meadow_spans on the ordinary native camera.
        The serial path retains exhaustive bounding boxes. The experimental
        grass queue owns a separate rasteriser and remains independent.

        At 123.5 seconds, sampling the native stack located the biggest
        grass cost in triangle coverage. Grouping contact segments changed
        depth, so the production path still solves even off-screen contacts.
        For wide blades, a strip parallel to the longest vertical edge
        conservatively bounds each row before the same barycentric tests.
        Never remove a blade just because its base is outside the view.
        """
        if t < 38:
            # The first growth shutter can straddle 38 s. Its early samples
            # round to the frame immediately beyond the last storm plate.
            index = round((t - 29) * FPS)
            return self.wide if index >= len(self.plate) else self.wide_frame(index)
        W, H = self.size
        approach = (
            getattr(self, "approach", None)
            if (t > 126.55 and layers is None and not ground_only and wind_time is None)
            else None
        )
        if approach and t >= 126.85:
            return approach.render(self, t)
        age = spring(t)
        stem, bolt, stretch = dr.scape(
            53, np.random.default_rng(22).uniform(-6, 6), age, 1.4 * dr.UP
        )
        base, bud = dr.attachment(0, age, stem, bolt, stretch, 53)
        flower = self.draba + dr.pedicel(0, base, bud, stretch)[0][-1]
        if 110 < t < 126:
            # Keep the unfolding neighbour in frame as the raceme stretches.
            base, bud = dr.attachment(2, age, stem, bolt, stretch, 53)
            neighbour = self.draba + dr.pedicel(2, base, bud, stretch)[0][-1]
            flower += (neighbour - flower) * .36 * ramp(t, 110, 118)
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
        gain_rgb = np.ones(3)
        if self.adapt_to_night:
            sun, gain_rgb = night_lighting(t, self.opening, raw, sun)
        # Rotate the visit key into growth space before the camera handoff.
        entry = getattr(self, "approach", None)
        handoff = ramp(t, 123, 126.55) if entry else 0
        if handoff:
            sun = normalize((1-handoff)*sun + handoff*entry.key)
            day += handoff*(1-day)
        wet = 1 - 0.30 * ramp(t, 43, 74)
        pool = 0.0  # Standing water has receded before the tilt.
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
        self.view.focus, pupil = pimpernel_lens(d, t)
        if 45 <= t < 88 or 123 <= t < 126.85:
            # One 144-degree exposure at 24 fps. Hold subject motion fixed.
            aim, span, pitch, pan, lens = self.framing(t+1/60, flower, self.landing)
            direction = np.array([0,np.cos(pitch),-np.sin(pitch)]) @ rotation(pan)
            self.view.shutter_pose = (aim-span*direction,aim,np.array([0,0,1]),lens)
        # The wide transfer holds the meadow in focus between macro subjects.
        stop = ramp(t,120,122.75)*(1-ramp(t,124,126))
        self.view.rock_center, self.view.rock_radius = self.rock_bounds
        self.view.pupil = pupil*(1-stop)
        self.view.flower_role=self.scene.flowers
        self.view.grass_role=self.scene.grass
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
        fast = getattr(self, "growth", None)
        flags = fast.flags if fast else ()
        terrain = fast.n if "terrain" in flags else self.n
        args = (ct.byref(self.view), grid.shape[1], grid.shape[0], grid.ctypes.data)
        bands = getattr(self, "sand_bands", 1)
        self.bank_cells = 0
        lens = getattr(self, "bank_selector", None) or self.view
        # Axial bound for the 14 mm patch, including relief and the lens fade.
        if (hasattr(terrain, "terrain_refined") and
                -np.dot(lens.eye, lens.front) < 20 + lens.f / self.ss * .034 / 1.5):
            from reed_terrain import BankDetail

            if not hasattr(self, "bank_detail"):
                self.bank_detail = BankDetail(self.ground, self.g, self.opening)
            self.bank_cells = self.bank_detail.draw(
                terrain, args, self.ss, bands, mid - n, getattr(self, "bank_selector", None), view=self.view
            )
        elif bands > 1:
            terrain.terrain_bands(*args, bands)
        else:
            terrain.terrain(*args)
        # Retain a receiver only for close soil shots. The native pass
        # fades to zero before the last possible receiver leaves this range.
        rock_bed = None
        if np.linalg.norm(self.view.eye) < 65 and d < 340:
            from reed_lens import resolve_depth

            rock_bed = resolve_depth(depth, self.size)
        draw_landmark(self, self.stone, self.stone_normals)
        if d < 340:
            pick = np.linalg.norm(self.centers - target, axis=1) < d * 1.65
            u = stage(t) * 10
            k = min(int(u), 149)
            delta = self.motion[k] + (u - k) * (self.motion[k + 1] - self.motion[k])
            self.draw_pebbles(
                self.grains[pick] + delta[pick, None, None, :],
                self.grain_normals[pick],
                self.grain_rgb[pick],
                np.flatnonzero(pick) + 3,
            )
            if rock_bed is not None:
                caster = resolve_depth(depth, self.size)
                caster[caster >= rock_bed] = 0
            owner, debris, tint = self.organic
            show = pick[owner]
            if show.any():
                costs = getattr(self, "object_costs", None)
                started = time.perf_counter()
                points = debris[show] + delta[owner[show], None, :]
                faces, payload = self.draw_litter(self.fragments, show, points, tint, self.ss)
                if costs is not None:
                    costs.record("ground/litter", started, faces, payload, False)
        key_base = len(self.grains) + 3
        for centers, radius, xyz, normals, color in self.scree:
            rel = centers - eye
            z = rel @ front
            visible = (
                (z > radius)
                & (radius * f > 0.45 * z)
                & (abs(rel @ right) < z * W / (2 * f) + 2 * radius)
                & (abs(rel @ up) < z * H / (2 * f) + 2 * radius)
            )
            self.draw_pebbles(
                xyz[visible], normals[visible], color, np.flatnonzero(visible) + key_base
            )
            key_base += len(centers)
        if plant is not None:
            if isinstance(plant, tuple):
                self.draw(*plant, 0.4)
            else:
                costs = getattr(self,"object_costs",None)
                if costs is not None:
                    started=time.perf_counter()
                for surface in plant:
                    vertices = np.ascontiguousarray(surface, "f")
                    draw_surface(self.n,self.view,vertices)
                    if costs is not None:
                        costs.record(self.view.organ_name,started,len(vertices),
                                     vertices.nbytes,self.view.macro_active)
                        started=time.perf_counter()
        if t >= 94:
            sparse=self.scene.subject in (SceneRole.DISTANT,SceneRole.BACKGROUND)
            key = (float(age), sparse)
            cache = getattr(self, "organ_cache", None)
            if cache is not None and key in cache:
                organs = cache[key]
            else:
                organs = list(
                    dr.draba(
                        np.random.default_rng(22),
                        53,
                        age,
                        sparse=sparse,
                        leaves=getattr(self, "temporal_leaves", None),
                    )
                )
                if cache is not None:
                    cache.clear()
                    cache[key] = organs
            stem_air = V()
            self.n.sample_air(ct.byref(self.view), V(*self.draba), stem_air)
            points = np.concatenate([o[1] for o in organs]) + self.draba
            if getattr(self, "resident", None) is not None:
                self.resident.plant(points, self.draba, stem_air)
            # Pin the crown and let the stalk respond progressively with height.
            weight = np.clip((points[..., 2] - self.draba[2]) / 53, 0, 1) ** 2
            points += weight[..., None] * np.array(stem_air) * 1.35
            if getattr(self, "resident", None) is not None:
                points = self.resident.resolve(points)
            colors = np.concatenate([o[2] for o in organs])
            if getattr(self, "coverage", None) is None:
                self.draw(points, colors, 0.44)
            else:
                self.coverage(self.view, points, colors, trans=0.44)
        if t > 48:
            for points, color in batches(self.poppies, days, day,view=self.view,role=self.scene.poppies):
                self.draw(points, color, 0.38)
            count = np.searchsorted(self.ranges, 300 + 30 * d)
            meadow = fast.meadow if "grass" in flags else self.n.meadow
            if "parallel" in flags:
                meadow = self.n.meadow_spans
            meadow(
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
            depth = (
                fast.depth(depth)
                if "post" in flags and self.ss == 2
                else depth.reshape(H, self.ss, W, self.ss).min(axis=(1, 3))
            )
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
        if "shadow" in flags:
            fast.shadows(self.view, occlusion, depth)
        else:
            self.n.shadows(ct.byref(self.view), occlusion.ctypes.data)
        if rock_bed is not None and caster.any():
            self.n.rock_shadows(ct.byref(self.view), occlusion.ctypes.data,
                                caster.ctypes.data, rock_bed.ctypes.data)
        rgb *= 1 - (0.25 + 0.24 * day) * shadow_filter(occlusion, 1.45)[..., None]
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
        rgb = defocus(self.n, rgb, depth, self.view.focus, f, pupil=self.view.pupil,view=self.view)
        tint += handoff * (1 - tint)
        rgb *= (tint * gain_rgb).astype("f")
        # Soft shoulder preserves texture on white petals across the solar cycle.
        linear = getattr(self, "linear_output", False)
        if linear:
            frame = rgb
        elif "post" in flags:
            frame = fast.tone(rgb, self.noise)
        else:
            frame = tone_map(rgb, self.noise)
        if d > 40 and self.ss == 1:
            frame = cv2.GaussianBlur(frame, (3, 3), 0.56)
        if t < 46:
            # Carry the sunset grade through the damp-ground descent.
            warmth = ramp(raw[2], -0.33, 0.2)
            oblique = np.clip((0.48 + height) / 0.38, 0, 1)
            gain = 1 - 0.22 * warmth * oblique
            tint = [1 + 0.09 * warmth, 1 - 0.055 * warmth, 1 - 0.25 * warmth]
            if linear:
                frame *= (gain[..., None] * tint) ** (1 / .455)
            else:
                frame = np.uint8(np.clip(frame * gain[..., None] * tint, 0, 255))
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
            blend = prior * (1 - a) + frame * a
            frame = blend.astype("f") if linear else np.uint8(np.rint(blend))
        if approach:
            return approach.render(self, t, frame)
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
