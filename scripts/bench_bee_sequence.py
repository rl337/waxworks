"""Reed Bed bee blocking. Distances in mm, screen time in seconds."""

import argparse
import ctypes as ct
from math import cos, pi, sin

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bee_route import CUP, DURATION, FPS, UP, Route, clock
from bench_seed import bloom_surface
from bench_take import OUT, Take, V, View, native, normalize
from poppy_stand import batches, stand
from reed_lens import defocus, pupil_radius, resolve_depth

from waxworks.environment.bumblebee import BeePose, tube
from waxworks.environment.california_poppy import Poppy
from waxworks.environment.flower_load import yaw
from waxworks.environment.meadow_scene import MeadowScene
from waxworks.models.detail import DetailContext, DetailLevel, SceneRole
from waxworks.rendering.strand_sampling import StrandPass

W, H = 1536, 864


VISIT_KEY = normalize(np.array([-0.48, -0.36, 0.79]))


def pack(parts, scale=1):
    xyz = []
    rgb = []
    for p in parts:
        xyz.append(p.triangles)
        rgb.append(p.colors)
    return np.concatenate(xyz).astype("f") * scale, np.concatenate(rgb).astype("f")


def field(clearings=(), detailed=False):
    rng = np.random.default_rng(41)
    chunks = []

    def add(points, color):
        xyz = np.array(points, "f").reshape(-1, 3, 3)
        chunks.append((xyz, np.broadcast_to(color, (len(xyz), 3)).astype("f")))

    def floor(x, y):
        return 0.000014 * (x**2 + y**2) + 7 * np.sin(x / 185) * np.sin(y / 250)

    x, y = np.meshgrid(np.arange(-2800, 4601, 48), np.arange(-1200, 5201, 48))
    p = np.stack((x, y, floor(x, y) - 2), axis=-1)
    add(
        np.stack(
            [p[:-1, :-1], p[1:, :-1], p[1:, 1:], p[1:, 1:], p[:-1, 1:], p[:-1, :-1]],
            axis=-2,
        ),
        rng.uniform(0.94, 0.98, ((x.shape[0] - 1) * (x.shape[1] - 1) * 2, 1))
        * [0.077, 0.135, 0.023],
    )
    for count, box in [
        (33000, [-1100, -330, 2500, 2400]),
        (11000, [-220, -155, 730, 380]),
    ]:
        x, y = rng.uniform(box[:2], box[2:], (count, 2)).T
        z = floor(x, y)
        a = np.c_[x, y, z - 3]
        b = a + rng.uniform([-16, -12, 9], [16, 12, 34], (count, 3))
        b[(x < 130) & (abs(y) < 120), 2] *= 0.36
        c = rng.uniform(0.46, 1.4, (count, 1)) * [0.12, 0.249, 0.036]
        if detailed:
            # Taper, fold and twist blades continuously from collar to tip.
            theta = np.arctan2(b[:, 1] - y, b[:, 0] - x)
            reach = b - a

            def section(u):
                angle = theta + 0.55 * u
                half = (1.85 + 0.65 * np.sin(theta * 3)) * (1 - u**2)
                side = (
                    np.c_[-np.sin(angle), np.cos(angle), np.zeros_like(x)]
                    * half[:, None]
                )
                mid = a + reach * [u**1.55, u**1.55, u + 0.24 * np.sin(np.pi * u)]
                ridge = mid.copy()
                ridge[:, 2] += 0.26 * half
                return mid - side, ridge, mid + side

            previous = section(0)
            for step in range(1, 7):
                u = step / 6
                current = section(u)
                for k in (0, 1):
                    lo, hi = previous[k : k + 2]
                    left, right = current[k : k + 2]
                    tint = (
                        c * (0.37 + 0.69 * u) * (0.9 + 0.17 * k) * [1 + 0.18 * u, 1, 1]
                    )
                    add(
                        np.stack((lo, hi, left, left, hi, right), 1),
                        np.repeat(tint, 2, axis=0),
                    )
                previous = current
        else:
            add(np.stack([a - [2, 1, 0], a + [2, 1, 0], b], 1), c)
    flowers = []
    for scarlet in (True, False):
        x, y = rng.uniform([-400, -55], [1900, 1900], (5300, 2)).T
        ok = (y > 85) | (x > 510) | ((x > 185) & (y > 46))
        x, y = x[ok], y[ok]
        z = floor(x, y)
        a = np.c_[x, y, z]
        b = a + rng.uniform([-9, -8, 29], [9, 8, 58 if scarlet else 75], a.shape)
        flowers.append((np.ascontiguousarray(np.stack([a,b],1),"f"),scarlet))
    roots, vectors = stand(floor)
    for point in clearings:
        keep = np.linalg.norm((roots + vectors - point)[:, :2], axis=1) > 76
        roots, vectors = roots[keep], vectors[keep]
    for points, color in batches((roots, vectors), 141.87, 1,heads=False):
        add(points, color)
    return tuple(np.concatenate(x) for x in zip(*chunks)), flowers,(roots,vectors)


class Board(Route):
    draw = Take.draw

    clearings = ()
    wing_blur = None
    motion_fps = FPS

    def __init__(self, *, size=(W, H), density=0.32, strand_grid=4, scene=MeadowScene()):
        self.scene=scene
        super().__init__(density=density)
        self.size = size
        W, H = size
        self.n = native()
        self.strand_grid = strand_grid
        self.field, self.flowers, self.poppies = field(self.clearings, detailed=scene.grass != SceneRole.DISTANT)
        self.gold = pack(Poppy.sample(1).flower())
        self.extras = [pack(self.bee.distant_mesh(i)) for i in [-2, 1, 3]]
        self.rng = np.random.default_rng(90)
        self.visits = self.rng.uniform([510, 210, 115], [1450, 1320, 236], (57, 3))
        self.background = np.zeros((H, W, 3), "f")
        u = np.linspace(0, 1, H)[:, None, None]
        self.background[:] = (
            np.array([0.25, 0.46, 0.69]) * (1 - u) + np.array([0.92, 0.74, 0.39]) * u
        )

    def draw_visible_worker(self, pose, rotation, origin, phase, sampler=None, sweep=False):
        view = self.view
        center = origin + rotation[2] * 5.5
        offset = center - np.asarray(view.eye)
        depth = float(offset @ np.asarray(view.front))
        # Include the wings and their motion envelope at the edges of the frame.
        if depth < -25:
            return
        for axis, span in ((view.right, view.w), (view.up, view.h)):
            if abs(offset @ np.asarray(axis)) > 25 + (depth + 25) * span / (2 * view.f):
                return
        ctx = DetailContext.project(8, max(.001, depth), view.f, view.focus, view.pupil)
        if self.bee.detail_for(ctx, self.scene.workers) == DetailLevel.DISTANT:
            tri, color = self.extras[phase % 3]
            self.draw(tri @ rotation + center, color)
            return
        self.draw_worker(pose, rotation, origin, sweep, sampler is not None, sampler)

    def draw_worker(self, pose, rotation, origin, sweep, guest=False, sampler=None):
        if sweep:
            self.wing_transforms.append((rotation, origin, sampler, guest))
        parts = self.bee.mesh(
            pose, include_wings=not sweep, body_cache=getattr(self, "body_cache", None)
        )
        tint = np.array([1, 0.73, 0.52]) if guest else 1
        for index, part in enumerate(parts):
            xyz = part.triangles * 1000 @ rotation + origin
            colors = part.colors * tint
            if part.material == "pile":
                if getattr(self, "resident", None) is not None and index < len(
                    self.bee.body
                ):
                    self.resident.bee(self.bee, index, pose, rotation, origin)
                    xyz = self.resident.resolve(xyz)
                self.strands.add(xyz, colors, part.normals[:, 0] @ rotation)
            else:
                self.draw(xyz, colors, 0.14)

    def draw_ground(self):
        if getattr(self, "landing", None) is not None:
            self.landing.draw(self)

    def draw_plants(self, t):
        self.draw(*self.field, 0.38)
        for points,color in batches(self.poppies,141.87+20*getattr(self,"senescence",0),1,view=self.view,role=self.scene.poppies,foliage=False):
            self.draw(points,color,.38)
        for centers, scarlet in self.flowers:
            self.n.wildflowers(
                ct.byref(self.view),
                len(centers),
                centers.ctypes.data,
                scarlet,
                getattr(self, "senescence", 0.0),
            )
        draws = getattr(self, "entry_geometry", None) if t == 0 else None
        for points, colors, translucency in draws or self.flower_geometry(t):
            if isinstance(translucency, str):
                surface = bloom_surface(translucency, points, colors,
                                        np.array(self.view.eye), np.array(self.view.sun), view=self.view, samples=2)
                tri = np.ascontiguousarray(surface, "f")
                self.n.seed_mesh(ct.byref(self.view), len(tri), tri.ctypes.data)
            else:
                self.draw(points, colors, translucency)

    def flower_geometry(self, t):
        """Only the fixed entry pose can reuse these world-space arrays."""
        if t < 13:
            other = []
            for part in self.first.flower(clock(t)):
                if any(tag in part.name for tag in ("-lobe", "-anther", "-filament", "-hair", "-style", "-stigma")):
                    yield part.triangles * 1000, part.colors, part.name
                else:
                    other.append(part)
            yield (*pack(other, 1000), 0.42)
        path, tilt = self.stem.frame(t, CUP)
        yield (*pack([tube("stem", path, self.stem.radius_mm, [0.069, 0.206, 0.079])]), 0)
        yield self.gold[0] @ tilt + path[-1], self.gold[1], 0.59

    def render(self, t, *, optics=None):
        self.strands = StrandPass(self.n, self.strand_grid)
        W, H = self.size
        phase = (t * 169.35) % 1
        pose, rot, pos = self.worker(t, phase)
        center = pos + rot[2] * 5.5
        if optics is None:
            eye, target = self.camera(t, center)
            vertical, focal = UP, 1.12
        else:
            eye, target, vertical, focal = optics
        front = normalize(target - eye)
        right = normalize(np.cross(front, vertical))
        up = np.cross(right, front)
        light = VISIT_KEY
        rgb = self.background.copy()
        depth = np.full((H, W), 1e8, "f")
        self.view = View(
            W,
            H,
            V(*eye),
            V(*right),
            V(*up),
            V(*front),
            V(*light),
            V(*light),
            W * focal,
            1,
            0.14,
            0,
            144,
            t,
            rgb.ctypes.data,
            depth.ctypes.data,
            None,
            0,
            V(1, 1, 1),
        )
        self.view.flower_role=self.scene.flowers
        self.view.grass_role=self.scene.grass
        self.view.focus = np.linalg.norm(eye - target)
        self.view.pupil = pupil_radius(self.view.focus)
        self.draw_ground()
        self.draw_plants(t)
        self.wing_transforms = []
        if self.clearings and t >= 21.2:
            self.encounters(t, pose, rot, pos, eye)
        else:
            self.draw_visible_worker(pose, rot, pos, int(t * FPS), sweep=self.wing_blur is not None)
        if t >= 21.6:
            for i, anchor in enumerate(self.visits):
                q = t * (1.1 + 0.022 * i) + i * 1.79
                p = anchor + np.array([61 * cos(q), 43 * sin(q), 14 * sin(2 * q)])
                rotation = yaw(q + pi / 2)
                flying = BeePose(spread=1, stroke=0.55 * sin(q + t * 37), gather=1)
                self.draw_visible_worker(flying, rotation, p - rotation[2] * 5.5, int(t * FPS + i))
        self.strand_pixels = self.strands.resolve(
            self.view, coverage=getattr(self, "coverage", None)
        )
        for rotation, origin, sampler, guest in self.wing_transforms:
            from bee_motion import wing_exposure

            wing_exposure(
                self,
                rgb,
                depth,
                t,
                rotation,
                origin,
                self.wing_blur,
                self.motion_fps,
                sampler=sampler,
                guest=guest,
            )
        focus = np.linalg.norm(eye - target)
        size = max(1, W // 2), max(1, H // 2)
        rgb = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        depth = resolve_depth(depth, size)
        self.view.w, self.view.h = size
        self.view.f = size[0] * focal
        self.view.depth = depth.ctypes.data
        self.view.rgb = rgb.ctypes.data
        mask = np.zeros_like(depth)
        self.n.shadows(ct.byref(self.view), mask.ctypes.data)
        from reed_lens import shadow_filter, tone_map

        rgb *= 1 - 0.38 * shadow_filter(mask, 1.8)[:, :, None]
        rgb = defocus(self.n, rgb, depth, focus, self.view.f)
        return tone_map(rgb)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", type=int, default=1)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--end", type=int, default=DURATION)
    args = parser.parse_args()
    board = Board()
    root = OUT / "bee-block"
    root.mkdir(exist_ok=True)
    writer = ff.write_frames(
        str(root / f"{args.start}-{args.step}.mp4"),
        (W // 2, H // 2),
        fps=FPS / args.step,
        quality=9,
        macro_block_size=1,
        output_params=["-movflags", "+faststart"],
    )
    writer.send(None)
    try:
        for i in range(args.start * FPS, args.end * FPS, args.step):
            im = board.render(i / FPS)
            writer.send(im.tobytes())
            if i % 12 == 0:
                cv2.imwrite(str(root / f"{i}.jpg"), im[:, :, ::-1])
                print(i, flush=True)
    finally:
        writer.close()
