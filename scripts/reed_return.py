"""Return from the last pollinator to the opening view. Units are millimetres."""

import ctypes as ct

import cv2
import numpy as np
from bee_route import UP, mix
from bench_bee_patch import Patch, curve, pack
from bench_seed import whole_seed
from bench_take import Take, V, View, grain_cache
from reed_draft import encode, join, segment
from soil_rounding import rounded

from waxworks.environment.bumblebee import tube
from waxworks.environment.grassland import field
from waxworks.environment.meadow_scene import MeadowScene
from waxworks.environment.pimpernel import ramp
from waxworks.environment.pimpernel_fruit import (
    GRAVITY,
    RELEASE,
    flower_frame,
    reproductive,
)
from waxworks.models.detail import FullDetailObject


def horizon(im, opening, s, front_z):
    """Reproject the opening skyline into the final tilt, then settle on frame zero."""
    h, w = im.shape[:2]
    # The sun and ridgeline follow the vertical camera rotation. Feather into
    # the live ground below the ridge, outside the finite field's silhouette.
    pitch = -np.arcsin(front_z)
    f = w * 1.12
    y = np.arange(h, dtype="f")[:, None]
    src = h * 0.5 + f * np.tan(np.arctan((y - h * 0.5) / f) + pitch + 0.09)
    if src.min() >= h:
        return im
    a = np.clip((src / h - 0.68) / 0.31, 0, 1)
    a = (a * a * (3 - 2 * a)) * (1 - ramp(s, 28, 29.95))
    # Compress the last strip of foreground instead of extending the last
    # row when the lens is still pointing down.
    edge = 0.70 * h
    src = np.minimum(src, edge) + np.maximum(0, src - edge) * (h - 1 - edge) / max(
        1, float(src[-1, 0]) - edge
    )
    src = np.clip(src, 0, h - 1)
    low = src.astype(int)
    fraction = (src - low).astype("f")[..., None]
    sky = opening[low[:, 0]].astype("f")
    sky += fraction * (opening[np.minimum(low[:, 0] + 1, h - 1)] - sky)
    return np.rint(sky + a[..., None] * (im - sky)).astype("u1")


# At 217 seconds the lens sees only the fallen seeds inside the clearing.
# Change the off-camera surroundings here, before the camera rises again.
BARE = 19.0


def dry_plain(core, anchor):
    """Continue the seed bed into eroded earth with scattered stem fragments."""
    rng = np.random.default_rng(4817)
    edge = np.geomspace(87, 18000, 134)
    axis = np.r_[-edge[::-1], core[0, :, 0], edge]
    x, y = np.meshgrid(axis, axis)

    def relief(x, y):
        fade = np.clip((np.hypot(x, y) - 70) / 190, 0, 1)
        return -0.62 + fade * (
            12 * field(x, y, 480, 19)
            + 2.5 * field(x, y, 115, 25)
            + 0.48 * field(x, y, 34, 8)
        )

    bed = np.zeros((*x.shape, 12), "f")
    z = relief(x, y)
    bed[..., :3] = np.stack([x, y, z], axis=-1)
    dy, dx = np.gradient(z, axis, axis)
    n = np.stack([-dx, -dy, np.ones_like(dx)], axis=-1)
    bed[..., 6:9] = n / np.linalg.norm(n, axis=2, keepdims=True)
    shade = (
        1
        + 0.19 * field(x, y, 190, 124)
        + 0.14 * field(x, y, 47, 83)
        + rng.uniform(-0.08, 0.08, x.shape)
    )
    bed[..., 3:6] = shade[..., None] * [0.153, 0.092, 0.046]
    centre = bed[len(edge) : -len(edge), len(edge) : -len(edge)]
    centre[:] = core
    # Lose the stretched vertex pigment where the grid spacing widens.
    r = np.linalg.norm(core[..., :2], axis=2)
    centre[..., 3:6] = mix(
        core[..., 3:6],
        np.array([0.153, 0.092, 0.046]),
        np.clip((r - 8) / 16, 0, 1)[..., None],
    )
    # Wind leaves loose groups of broken straw, lying along the surface.
    cx, cy = rng.uniform([-1600, -1200], [1600, 2600], (1250, 2)).T
    x, y = np.repeat([cx, cy], 6, axis=1) + rng.normal(0, 24, (2, 6 * len(cx)))
    keep = np.hypot(x, y) > 27
    x, y = x[keep], y[keep]
    angle = rng.normal(0.6, 0.75, len(x))
    along = np.stack([np.cos(angle), np.sin(angle)], axis=1)
    tip = along * rng.uniform(3, 21, (len(x), 1))
    side = along[:, ::-1] * [-1, 1] * rng.uniform(0.13, 0.59, (len(x), 1))
    base = np.c_[x, y]
    xy = np.stack(
        [base - side, base + side, base + tip + 0.3 * side, base + tip - 0.3 * side],
        axis=1,
    )
    x, y = xy.transpose(2, 0, 1)
    h = np.where(np.hypot(x, y) < 83, -0.000093 * (x * x + y * y), relief(x, y))
    h += rng.uniform(0.05, 0.35, (len(h), 1))
    h[:, 2:] += rng.uniform(0, 1.8, (len(h), 1))
    debris = np.dstack([xy, h]) + anchor
    tri = debris[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 3)
    straw = rng.uniform(0.45, 1.25, (len(h), 1)) * [0.32, 0.21, 0.091]
    return bed, (tri.astype("f"), np.repeat(straw, 2, axis=0).astype("f"))


class Landing(FullDetailObject):
    """Bind the same patch of soil to the visit and seed cameras."""

    def __init__(self, patch):
        offset = patch.first.frame(0)[0][-1] * 1000 - flower_frame(1, 5)[0][-1]
        self.anchor = flower_frame(1, 19)[0][-1] + offset + [0, -11, 0]
        self.anchor[2] = 0.65
        # Leave a bare patch in the grass below the seed capsule. Move
        # complete tufts so triangles and their neighbours stay connected.
        xyz, col = patch.field
        delta = xyz[:, :, :2] - self.anchor[:2]
        norm = np.linalg.norm(delta, axis=2, keepdims=True)
        # A smooth radial displacement avoids amputating leaf tips.
        xyz[:, :, :2] += (
            delta / np.maximum(norm, 0.001) * np.maximum(0, 14 - 0.34 * norm)
        )
        # The coarse far-field triangles span the clearing even when
        # their corners lie outside it. Replace them with the granular bed.
        near = np.linalg.norm(xyz[:, :, :2].mean(1) - self.anchor[:2], axis=1)
        keep = ~((near < 43) & (xyz[:, :, 2].max(1) < 2))
        keep &= near > 15.5
        patch.field = xyz[keep], col[keep]
        grains = np.load(grain_cache())
        xyz = (grains["vertices"] - grains["centers"][:, None, :]) * 1000
        xyz[:, :, :2] += grains["centers"][:, None, :2] * 1000
        xyz[:, :, :2] += self.anchor[:2]
        xyz[:, :, 2] += 0.65
        # Scatter a second ring without a rectangular cut at the outer edge.
        rng = np.random.default_rng(385)
        angle = rng.uniform(0, 2 * np.pi, len(xyz))
        radius = rng.uniform(4, 21, len(xyz))
        outer = xyz - xyz.mean(1, keepdims=True)
        outer = outer * rng.uniform(1, 2.8, (len(xyz), 1, 1))
        outer += (
            self.anchor
            + np.c_[
                radius * np.cos(angle), radius * np.sin(angle), np.zeros_like(angle)
            ][:, None, :]
        )
        xyz = np.concatenate([xyz, outer])
        # Jittered lattice with a fine interior and a coarser apron.
        axis = np.r_[
            np.geomspace(83, 10.1, 45) * -1,
            np.linspace(-10, 10, 210),
            np.geomspace(10.1, 83, 45),
        ]
        x, y = np.meshgrid(axis, axis)
        x += rng.uniform(-0.033, 0.033, x.shape)
        y += rng.uniform(-0.033, 0.033, y.shape)
        hills = rng.normal(0, 0.012, x.shape) - 0.000093 * (x * x + y * y)
        # The shared terrain shader expects millimetres relative to the
        # landing site. Interpolate vertex pigment across the coarse apron.
        self.bed = np.zeros((*x.shape, 12), "f")
        self.bed[..., :3] = np.stack([x, y, hills], axis=-1)
        self.bed[..., 3:6] = rng.uniform(0.92, 1.08, (*x.shape, 1)) * [
            0.153,
            0.092,
            0.046,
        ]
        self.bed[..., 8] = 1
        self.sand, self.normals = rounded(xyz[:, grains["faces"]], 1)
        self.sand = np.ascontiguousarray(self.sand, "f")
        self.pigment = np.ascontiguousarray(
            np.tile(grains["albedo"], (2, 1)) * 0.47, "f"
        )
        grains.close()

    def draw(self, patch, plain=None):
        local = View.from_buffer_copy(patch.view)
        local.eye = V(*(np.asarray(local.eye) - self.anchor))
        # Conservative sphere bound for the complete 166 mm square.
        rel = -np.asarray(local.eye)
        if rel @ np.asarray(local.front) < -118:
            return
        local.wet = 0
        # The terrain pass needs a pristine depth buffer for its grit pass.
        bed = self.bed if plain is None else plain
        if plain is not None:
            local.age = 0
            local.dry_plain = 1
        h, w = bed.shape[:2]
        if getattr(patch, "age", 0) >= 19 and np.linalg.norm(local.eye) < 160:
            bed = bed.copy()
            # Project soft contact beneath each descending seed. The bed is
            # shared by shutter lanes, so shade only this sample's copy.
            for name, tri, *_ in patch.organs:
                if not name.startswith("seed-"):
                    continue
                points = tri + patch.offset + patch.tipshift() - self.anchor
                height = points[..., 2].min()
                if height > 0.85:
                    continue
                x, y = points.mean((0, 1))[:2]
                r2 = (bed[..., 0] - x) ** 2 + (bed[..., 1] - y) ** 2
                bed[..., 3:6] *= (1 - 0.76 * np.exp(-r2 / 0.25 - 4 * max(height, 0)))[
                    ..., None
                ]
        bands = getattr(patch, "terrain_workers", 1)
        if plain is not None and bands > 1:
            patch.n.terrain_bands(ct.byref(local), w, h, bed.ctypes.data, bands)
        else:
            patch.n.terrain(ct.byref(local), w, h, bed.ctypes.data)
        if np.linalg.norm(local.eye) < 340:
            Take.draw_pebbles(patch, self.sand, self.normals, self.pigment)


class Return(Patch):
    def __init__(self, size=(7680, 4320),scene=MeadowScene()):
        super().__init__(size=size, density=1.0,scene=scene)
        stem, rotation = self.first.frame(0)
        self.stem0 = stem * 1000
        p, x, y, z = flower_frame(1, 5)
        self.offset = self.stem0[-1] - p[-1]
        self.start = cv2.Rodrigues(np.stack([x, y, z], axis=1) @ rotation)[0]
        self.foliage = pack(
            [
                q
                for q in self.first.flower(0)
                if q.name != "stalk" and not q.name.startswith("bud1-")
            ],
            1000,
        )
        self.visits = []
        self.landing = Landing(self)
        self.plain, self.debris = dry_plain(self.landing.bed, self.landing.anchor)
        self.fresh = self.field[1]
        self.straw = self.fresh.mean(1, keepdims=True) * np.array(
            [1.62, 1.05, 0.43], "f"
        )
        self.maturity = np.sin(self.field[0][:, 0, 0:1] * 0.009) * 0.13
        # Resolve the seed resting plane against the finest aggregates.
        self.floor = np.full(12, 3.52 - self.offset[2])
        for _ in range(2):
            for name, tri, *_ in reproductive(1, 23, self.floor):
                if name.startswith("seed-"):
                    self.floor[int(name[5:])] += 0.65 - (
                        tri[:, :, 2].min() + self.offset[2] - 3
                    )

    def tipshift(self):
        return np.array([0.0, -11.0, -3.0]) * ramp(self.age, 7, 14)

    def camera(self, t, bee):
        end, look = super().camera(70, bee)
        s = self.elapsed
        age = self.age
        p, x, y, z = flower_frame(1, age)
        centre = p[-1] + self.offset + self.tipshift() + z * 1.6
        fall = max(0, age - RELEASE - 0.09)
        centre[2] = max(0.65, centre[2] - 0.5 * GRAVITY * fall**2)
        target = mix(look, centre, ramp(s, 0, 4))
        target += UP * 19 * ramp(s, 22, 25)
        span = curve(
            s,
            [
                (0, 39.0),
                (5, 21.0),
                (10, 16.0),
                (14, 11.0),
                (15, 18.0),
                (16.6, 24.0),
                (18.2, 15.0),
                (20, 15.0),
            ],
        )
        span *= np.exp(4.05 * ramp(s, 20, 28))
        tilt = curve(
            s,
            [
                (0, 0.98),
                (6, 0.57),
                (12, 0.26),
                (14, 0.29),
                (16.1, 1.18),
                (20, 1.32),
                (24, 0.76),
                # Keep the camera above the field through the handoff.
                (29, 0.32),
            ],
        )
        az = -0.12 + 0.38 * ramp(s, 0, 11) - 0.26 * ramp(s, 16, 24)
        direction = np.array(
            [np.sin(az) * np.cos(tilt), np.cos(az) * np.cos(tilt), -np.sin(tilt)]
        )
        eye = target - direction * (span * 1.12)
        # Pan about the elevated eye to reveal the distant skyline. Rotating
        # about the seed would push the camera through the ground.
        turn = ramp(s, 25, 29.95)
        pitch = tilt * (1 - turn) - 0.09 * turn
        target = eye + span * 1.12 * np.array(
            [np.sin(az) * np.cos(pitch), np.cos(az) * np.cos(pitch), -np.sin(pitch)]
        )
        return mix(end, eye, ramp(s, 0, 1.4)), target

    def draw_ground(self):
        self.landing.draw(self, self.plain if self.elapsed >= BARE else None)

    def draw_plants(self, t):
        if self.elapsed < BARE:
            super().draw_plants(t)
        else:
            self.draw(*self.debris)

    def encounters(self, t, pose, rot, pos, eye):
        age = self.age
        path, *_ = flower_frame(1, age)
        tip = path[-1] + self.offset + self.tipshift()
        if self.elapsed < BARE:
            self.draw_shoot(tip, age)
        orient = cv2.Rodrigues(self.start * (1 - ramp(age, 5, 9.6)))[0]
        for name, xyz, col, normals, _ in self.organs:
            if name.endswith("pedicel"):
                continue
            fallen = any(
                tag in name for tag in ("-lobe", "-filament", "-hair", "-anther")
            )
            if (
                self.elapsed >= BARE
                and not fallen
                and not name.startswith("seed-")
                and not name.endswith(("-lid", "-stigma", "-style"))
            ):
                continue
            points = (xyz - path[-1]) @ orient + tip
            # Continue the lid's fall below the original study's crop.
            if name.endswith(("-lid", "-style", "-stigma")) and age > 20.225:
                points[:, :, 2] -= (
                    0.5 * GRAVITY * (min(age - 19.55, 1.4) ** 2 - 0.675**2)
                )
            if age > 11.55 and fallen:
                col = mix(
                    col,
                    col.mean(1, keepdims=True) * [1.17, 0.78, 0.44],
                    ramp(self.elapsed, 19, 23),
                )
                points[:, :, 2] -= ramp(age, 11.55, 12.38) * (self.offset[2] - 3)
            if name.startswith("seed-") and np.linalg.norm(eye - points[0, 0]) < 65:
                mesh = whole_seed(points, col, np.asarray(self.view.sun))
                self.n.seed_mesh(ct.byref(self.view), len(mesh), mesh.ctypes.data)
            elif name.endswith(("-lid", "-bowl")):
                # Retain the original smooth normals on both halves at release.
                n = -(normals @ orient) / 127
                diffuse = (
                    0.49
                    + 0.64 * np.maximum(0, n @ np.asarray(self.view.sun))
                    + 0.12 * n[..., 2]
                )
                mesh = np.ascontiguousarray(
                    np.concatenate(
                        [points, col[:, None, :] * diffuse[..., None]], axis=2
                    ),
                    "f",
                )
                self.n.seed_mesh(ct.byref(self.view), len(mesh), mesh.ctypes.data)
            else:
                self.draw(points, col, 0.42)

    def draw_shoot(self, tip, age):
        u = np.linspace(0, 1, len(self.stem0))[:, None]
        stem = self.stem0 + (tip - self.stem0[-1]) * u**10
        self.draw(
            *pack(
                [
                    tube(
                        "stalk",
                        stem,
                        np.linspace(0.185, 0.089, len(stem)),
                        [0.073, 0.205, 0.032],
                    )
                ]
            )
        )
        tri, rgb = self.foliage
        moved = tri.copy()
        moved[:, :, 1] += ramp(age, 8, 17) * np.maximum(0, 1 - tri[:, :, 2] / 78) * 12
        self.draw(
            moved,
            mix(rgb, rgb.mean(1, keepdims=True) * [1.7, 1.04, 0.4], ramp(age, 13, 22)),
            0.42,
        )

    def shot(self, s, opening=None):
        if s >= 29.95 and opening is not None:
            return opening.copy()
        self.senescence = ramp(s, 10, 23)
        self.elapsed = s
        self.age = min(24, 5 + s)
        dry = np.clip((s - 10) / 13 + self.maturity, 0, 1) if 8 < s < BARE else 0
        color = (
            self.fresh
            if not 8 < s < BARE
            else self.fresh + (self.straw - self.fresh) * dry
        )
        self.field = (self.field[0], color)
        self.organs = tuple(reproductive(1, self.age, self.floor))
        im = self.render(70)
        if s > 24 and opening is not None:
            im = horizon(im, opening, s, self.view.front[2])
        return im


def closing():
    import imageio_ffmpeg as ff

    if all(segment(i).exists() for i in range(198, 228)):
        if all(segment(i).exists() for i in range(198)):
            join(range(228), "reed-bed-cycle-4k")
        return
    opening = None
    scene = Return()
    for i in [14, 15, 16, *(j for j in range(30) if j not in (14, 15, 16))]:
        if i == 24:
            reader = ff.read_frames(str(segment(0)))
            next(reader)
            opening = np.frombuffer(next(reader), np.uint8).reshape(2160, 3840, 3)
            reader.close()
        if not segment(198 + i).exists():
            encode(198 + i, (scene.shot(i + k / 24, opening) for k in range(24)))
    if all(segment(i).exists() for i in range(228)):
        join(range(228), "reed-bed-cycle-4k")


if __name__ == "__main__":
    closing()
