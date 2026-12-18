"""Return from the last pollinator to the opening view. Units are millimetres."""

import ctypes as ct
from time import perf_counter

import cv2
import numpy as np
from bee_route import UP, mix
from bench_bee_patch import Patch, curve, pack
from bench_seed import (
    bloom_surface,
    capsule_surface,
    draw_surface,
    track_organ,
    whole_seed,
)
from bench_take import (
    Take,
    V,
    View,
    draw_landmark,
    grain_cache,
    landmark_bounds,
    landmark_normals,
)
from reed_draft import encode, join, segment
from soil_rounding import rounded

from waxworks.environment.bumblebee import tube
from waxworks.environment.grassland import Grassland, field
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
    a = np.clip((src / h - 0.59) / 0.41, 0, 1)
    a = (a * a * (3 - 2 * a)) * (1 - ramp(s, 26.2, 29.95) * ramp(1 - src.min() / h, 0, .5))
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
    result = sky + a[..., None] * (im - sky)
    return result if im.dtype.kind == "f" else np.rint(result).astype("u1")


# At 217 seconds the lens sees only the fallen seeds inside the clearing.
# Change the off-camera surroundings here, before the camera rises again.
BARE = 19.0


def ground_height(bed, xy):
    """Sample the actual two triangles per cell, including the jittered apron."""
    shape = xy.shape[:-1]
    q = xy.reshape(-1, 2)
    mid = len(bed) // 2
    i = np.searchsorted(bed[mid, :, 0], q[:, 0]) - 1
    j = np.searchsorted(bed[:, mid, 1], q[:, 1]) - 1
    z = np.full(len(q), np.nan)
    for dx, dy in ((0,0),(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,1),(-1,1),(1,-1)):
        k = np.flatnonzero(np.isnan(z))
        if not len(k):
            break
        x = np.clip(i[k] + dx, 0, bed.shape[1] - 2)
        y = np.clip(j[k] + dy, 0, bed.shape[0] - 2)
        b, c = bed[y, x+1, :3], bed[y+1, x, :3]
        for a in (bed[y, x, :3], bed[y+1, x+1, :3]):
            u, v = b - a, c - a
            px, py = (q[k] - a[:, :2]).T
            det = u[:, 0]*v[:, 1] - v[:, 0]*u[:, 1]
            s = (px*v[:, 1] - py*v[:, 0]) / det
            t = (py*u[:, 0] - px*u[:, 1]) / det
            inside = (s >= -1e-6) & (t >= -1e-6) & (s+t <= 1.000001)
            z[k[inside]] = (a[:, 2] + s*u[:, 2] + t*v[:, 2])[inside]
    if not np.isfinite(z).all():
        raise ValueError("Straw outside the return terrain")
    return z.reshape(shape)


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
    from waxworks.environment.plant_patch import BLUE_HALF_MM, DRY_BLADE, HAIR_HALF_MM

    # Preserve the draw sequence and carry the parent blade section into litter.
    u = rng.random((len(x), 1))
    lo, hi = np.where((u < 0.5).T, np.array(HAIR_HALF_MM)[:, None],
                      np.array(BLUE_HALF_MM)[:, None])
    half = lo[:, None] + (hi - lo)[:, None] * ((2 * u) % 1)
    side = along[:, ::-1] * [-1, 1] * half
    base = np.c_[x, y]
    xy = np.stack(
        [base - side, base + side, base + tip + 0.3 * side, base + tip - 0.3 * side],
        axis=1,
    )
    x, y = xy.transpose(2, 0, 1)
    h = ground_height(bed, xy)
    # Seat the broken basal edge on the bed. Only the free end can lift.
    lean = rng.uniform(0.05, 0.35, (len(h), 1))
    h[:, :2] -= 0.005
    h[:, 2:] += lean * rng.uniform(0, 1.8, (len(h), 1))
    debris = np.dstack([xy, h]) + anchor
    tri = debris[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3, 3)
    straw = rng.uniform(0.45, 1.25, (len(h), 1)) * DRY_BLADE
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
        # Use the same channel coordinates as the opening. Keep the landing
        # shelf at the solved seed height and retain a shallower silted seam.
        land = Grassland()
        from reed_runoff import return_channel

        from waxworks.environment.storm import StormOpening

        opening = StormOpening()

        cut, deposit = return_channel(land, x, y, opening)
        hills -= cut
        foot = xyz.mean(axis=1)
        offset, _ = return_channel(land, *(foot[:, :2] - self.anchor[:2]).T, opening=opening)
        xyz[:, :, 2] -= offset[:, None]
        stone, _ = land.landmarks()
        self.landmark = stone * 1000 + [0, 0, 13] + self.anchor
        self.landmark_normals = landmark_normals(self.landmark)
        self.rock_bounds = landmark_bounds(self.landmark - self.anchor)
        # The shared terrain shader expects millimetres relative to the
        # landing site. Interpolate vertex pigment across the coarse apron.
        self.bed = np.zeros((*x.shape, 12), "f")
        self.bed[..., :3] = np.stack([x, y, hills], axis=-1)
        self.bed[..., 3:6] = rng.uniform(0.92, 1.08, (*x.shape, 1)) * [
            0.153,
            0.092,
            0.046,
        ]
        self.bed[..., 3:6] *= np.clip(1 - 0.35 * cut + 2 * deposit, 0.55, 1.18)[..., None]
        dx = np.gradient(hills, axis=1) / np.gradient(x, axis=1)
        dy = np.gradient(hills, axis=0) / np.gradient(y, axis=0)
        normal = np.stack([-dx, -dy, np.ones_like(x)], axis=-1)
        self.bed[..., 6:9] = normal / np.linalg.norm(normal, axis=-1, keepdims=True)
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
        local.rock_center, local.rock_radius = self.rock_bounds
        # The terrain pass needs a pristine depth buffer for its grit pass.
        bed = self.bed if plain is None else plain
        if plain is not None or hasattr(patch, "elapsed"):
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
        # Keep world-space projection but match the dry receiver for every stone.
        previous_wet = patch.view.wet
        patch.view.wet = local.wet
        try:
            draw_landmark(patch, self.landmark, self.landmark_normals)
            if np.linalg.norm(local.eye) < 560:
                sink = ramp(np.linalg.norm(local.eye), 210, 560)
                sand = self.sand if not sink else self.sand - np.array([0, 0, 1.5*sink], "f")
                Take.draw_pebbles(patch, sand, self.normals, self.pigment)
        finally:
            patch.view.wet = previous_wet


class Return(Patch):
    def __init__(self, size=(7680, 4320),scene=MeadowScene()):
        super().__init__(size=size, density=1.0,scene=scene)
        stem, rotation = self.first.frame(0)
        self.stem0 = stem * 1000
        p, x, y, z = flower_frame(1, 5)
        self.offset = self.stem0[-1] - p[-1]
        self.start = cv2.Rodrigues(np.stack([x, y, z], axis=1) @ rotation)[0]
        self.visits = []
        self.landing = Landing(self)
        self.plain, self.debris = dry_plain(self.landing.bed, self.landing.anchor)
        self.green, self.fresh = self.field
        self.straw = self.fresh.mean(1, keepdims=True) * np.array(
            [1.62, 1.05, 0.43], "f"
        )
        # A continuous world-space bend keeps shared blade vertices together.
        x, y, z = self.green.transpose(2, 0, 1)
        height = np.maximum(0, z - (.000014*(x*x+y*y) + 7*np.sin(x/185)*np.sin(y/250)))
        self.wilt = np.stack([.32*height, .12*height, -.48*height], axis=-1)
        self.maturity = np.sin(x[:, :1]*.009 + y[:, :1]*.012)*.38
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

    def closing_pose(self, t, centre):
        """Approximate shutter travel without changing the current pose."""
        from copy import copy

        later = copy(self)
        later.elapsed += 1/60
        later.age = min(24, 5+later.elapsed)
        return (*later.camera(t,centre), UP, 1.12)

    def draw_ground(self):
        self.landing.draw(self, self.plain if self.elapsed >= BARE else None)

    def draw_plants(self, t):
        if self.elapsed < BARE:
            super().draw_plants(t)
        else:
            self.draw(*self.debris)

    def _posed_organs(self):
        age = self.age
        path, *_ = flower_frame(1, age)
        tip = path[-1] + self.offset + self.tipshift()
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
            yield name,points,col,-(normals @ orient)/127 if name.endswith(("-lid","-bowl")) else None

    def encounters(self, t, pose, rot, pos, eye):
        from copy import copy

        if self.elapsed < BARE:
            path,*_=flower_frame(1,self.age)
            self.draw_shoot(path[-1]+self.offset+self.tipshift(),self.age)
        if self.age < 24 and self.view.focus < 110:
            later=copy(self)
            later.elapsed+=1/60
            later.age=min(24,5+later.elapsed)
            later.organs=tuple(reproductive(1,later.age,self.floor))
            self.view.future_organs={name:p for name,p,*_ in later._posed_organs()}
        for name,points,col,n in self._posed_organs():
            costs=getattr(self,"object_costs",None)
            if costs is not None:
                started=perf_counter()
            track_organ(self.view,name,points)
            if name.startswith("seed-"):
                mesh = whole_seed(points,col,np.asarray(self.view.sun),self.view)
                self.n.seed_mesh(ct.byref(self.view), len(mesh), mesh.ctypes.data)
            elif name.endswith(("-lid", "-bowl")):
                # Retain the original smooth normals on both halves at release.
                mesh = capsule_surface(name,points,col,n,self.view,self.senescence)
                self.n.seed_mesh(ct.byref(self.view), len(mesh), mesh.ctypes.data)
            else:
                surface=bloom_surface(name,points,col,np.asarray(self.view.eye),np.asarray(self.view.sun),view=self.view,samples=2)
                if surface is None:
                    self.draw(points,col,.42)
                    mesh=points
                else:
                    mesh=np.ascontiguousarray(surface,"f")
                    draw_surface(self.n,self.view,mesh)

            if costs is not None:
                costs.record(name,started,len(mesh),mesh.nbytes,self.view.macro_active)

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
        tri, rgb = pack(self.first.on_shoot(0, self.first.canopy_at(age)), 1000)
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
        self.elapsed = s
        self.age = min(24, 5 + s)
        self.senescence = ramp(self.age, 5, 19)
        if s < BARE:
            season = self.senescence
            dry = season + self.maturity * (4 * season * (1 - season)) * .6
            self.field = (self.green + self.wilt * season,
                          self.fresh + (self.straw - self.fresh) * dry)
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
