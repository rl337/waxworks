"""Reed Bed bee blocking. Distances in mm, screen time in seconds."""

import argparse
import ctypes as ct
from time import perf_counter

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bee_foraging import DAY, routes
from bee_route import CUP, DURATION, FPS, UP, Route, clock
from bench_seed import (
    _mesh,
    _normals,
    _patch,
    _powder,
    _unit,
    bloom_surface,
    draw_surface,
    track_organ,
)
from bench_take import OUT, Take, V, View, native, normalize
from bench_timing import sky_palette
from poppy_stand import batches, stand
from reed_lens import defocus, lens_sigma, pimpernel_lens, resolve_depth

from waxworks.environment import meadow_macro
from waxworks.environment.bumblebee import tube
from waxworks.environment.meadow_scene import MeadowScene
from waxworks.environment.pollen import DRY_RGB
from waxworks.models.detail import DetailContext, DetailLevel, SceneRole
from waxworks.rendering.strand_sampling import StrandPass

W, H = 1536, 864


VISIT_KEY = normalize(np.array([-0.48, -0.36, 0.79]))


def loose_pollen(pile, seed, weight=1.0):
    """Small pre-existing aggregates on posed mid-to-tip fibre segments, mm."""
    fibres = pile[2::3]
    rng = np.random.default_rng(seed)
    ids = rng.choice(len(fibres), min(len(fibres), 144), replace=False)
    fraction = rng.uniform(0.4, 0.92, (len(ids), 1))
    strand = fibres[ids]
    centers = (1 - fraction) * strand[:, :2].mean(1) + fraction * strand[:, 2]
    # Fixed seed and fibre indices keep particles attached across poses.
    radius = rng.uniform(0.019, 0.046, (len(ids), 1, 1))
    axes = np.vstack((np.eye(3), -np.eye(3)))
    vertices = centers[:, None] + weight * radius * axes
    facets = [[0,1,2],[1,3,2],[3,4,2],[4,0,2],[1,0,5],[3,1,5],[4,3,5],[0,4,5]]
    return vertices[:, facets].reshape(-1, 3, 3)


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
    for points, color in batches((roots, vectors), DAY, 1,heads=False):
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
        self.gold = pack(self.poppy.flower())
        self.extras = [pack(self.bee.distant_mesh(i)) for i in [-2, 1, 3]]
        self.distant_body = pack(self.bee.distant_body())
        self.visits = routes(self.poppies, self.clearings)
        self.background = np.zeros((H, W, 3), "f")
        u = np.linspace(0, 1, H)[:, None, None]
        zenith, horizon = sky_palette(1.0, VISIT_KEY[2])
        self.background[:] = zenith * (1 - u) + horizon * u

    def draw_visible_worker(self, pose, rotation, origin, phase, sampler=None, sweep=False, *, lead=False):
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
        role = self.scene.workers
        # The tracking camera resolves the lead's stripes and tucked feet even
        # at 8 output pixels of radius (this board renders at double size).
        if sweep and lead and role == SceneRole.AUTO and ctx.pixels >= 16:
            role = SceneRole.FOREGROUND
        if self.bee.detail_for(ctx, role) == DetailLevel.DISTANT:
            if sweep:
                # Keep the wing hinge, beat and optical coverage continuous as
                # the body crosses the distance threshold. No opaque stand-ins.
                tri, color = self.distant_body
                self.wing_transforms.append((rotation, origin, sampler, sampler is not None))
            else:
                tri, color = self.extras[phase % 3]
            self.draw(tri @ rotation + center, color)
            return
        self.draw_worker(pose, rotation, origin, sweep, sampler is not None, sampler, lead=lead)

    def worker_surface(self, part, xyz, colors, tint):
        """Resolve facets and loose grains only on a visible, focused patch."""
        view = self.view
        eye = np.asarray(view.eye)
        sun = np.asarray(view.sun)
        track_organ(view, part.name, xyz)
        footprint = meadow_macro.footprint_for(xyz, eye, view, 2)
        if part.material == "eye":
            weight = meadow_macro.EYE.weight(footprint)
            if weight:
                a, b, c = xyz.transpose(1, 0, 2)
                normal = _unit(np.cross(b - a, c - a))
                half = _unit(_unit(eye - xyz.mean(1)) + sun)
                flash = np.abs((normal * half).sum(1)) ** 80
                facets = np.random.default_rng(819).uniform(0.55, 1.1, len(xyz))
                colors = colors + weight * (0.09 * flash * facets)[:, None]
            self.draw(xyz, colors, 0.14)
            return
        weight = meadow_macro.LOAD.weight(footprint)
        if not weight:
            self.draw(xyz, colors, 0.14)
            return
        # Preserve the ordinary face shading at the start of the blend.
        a, b, c = xyz.transpose(1, 0, 2)
        normal = _unit(np.cross(b - a, c - a))
        normal[(normal * (eye - a)).sum(1) < 0] *= -1
        angle = normal @ sun
        diffuse = (
            0.45
            + 0.68 * (np.maximum(angle, 0) + 0.14 * np.maximum(-angle, 0))
            + 0.13 * normal[:, 2]
        )
        spec = np.maximum((normal * _unit(sun + _unit(eye - a))).sum(1), 0) ** 28
        pigment = colors * diffuse[:, None] + (0.023 + 0.055 * view.wet) * spec[
            :, None
        ] * [0.78, 0.89, 1]
        base = np.concatenate(
            [xyz, np.broadcast_to(pigment[:, None], xyz.shape)], axis=2
        )
        p, color = _patch(xyz, colors, 32, True, 1)
        normal = _normals(p, True)
        rng = np.random.default_rng(97 + sum(map(ord, part.name)))
        relief = rng.normal(0, 0.004, p.shape[:2])
        relief *= np.sin(np.linspace(0, np.pi, len(p)))[:, None]
        p += normal * relief[..., None]
        core = _mesh(
            p, color * (1 + 17 * relief[..., None]), _normals(p, True), sun, True, 0.14
        )
        grains = _powder(p, normal, sun, rng, 1, 0.5, packed=True)
        grains[..., 3:] *= tint
        if weight < 1:
            view.detail_samples = 2
            view.detail_layers = (base, weight)
        draw_surface(self.n, view, np.concatenate((core, grains)))

    def draw_worker(self, pose, rotation, origin, sweep, guest=False, sampler=None, *, lead=False):
        if sweep:
            self.wing_transforms.append((rotation, origin, sampler, guest))
        tint = np.array([1, 0.73, 0.52]) if guest else 1
        costs=getattr(self,"object_costs",None)
        # Estimate how much of a 60 micron aggregate survives the lens.
        depth = float((origin + rotation[2] * 5.5 - np.asarray(self.view.eye)) @ self.view.front)
        contrast = 0.0
        if depth > 0:
            projection = self.view.f / 2
            blur = lens_sigma(depth, self.view.focus, projection, pupil=self.view.pupil)
            diameter = 0.06 * projection / depth / np.hypot(1, 2 * blur)
            contrast = float(np.clip((diameter - 0.25) / 0.6, 0, 1))
        transfer = None
        if (lead and not guest and getattr(self, "groom_lead", False)
                and (contrast > 0 or 7.5 <= self.view.time < 8.75)):
            from reed_groom import stroke

            pose, transfer = stroke(self.bee, pose, self.view.time, loose_pollen)
        parts = self.bee.mesh(
            pose, include_wings=not sweep, body_cache=getattr(self, "body_cache", None)
        )
        for index, part in enumerate(parts):
            if costs is not None:
                started=perf_counter()
            xyz = part.triangles * 1000 @ rotation + origin
            colors = part.colors * tint
            if part.material in ("eye","pollen") and self.scene.workers in (SceneRole.AUTO, SceneRole.MACRO):
                self.worker_surface(part,xyz,colors,tint)
            elif part.material == "pile":
                if getattr(self, "resident", None) is not None and index < len(
                    self.bee.body
                ):
                    self.resident.bee(self.bee, index, pose, rotation, origin)
                    xyz = self.resident.resolve(xyz)
                self.strands.add(xyz, colors, part.normals[:, 0] @ rotation)
                if part.name in ("head/pile", "thorax/pile") and contrast > 0:
                    start = perf_counter()
                    dust = loose_pollen(xyz, 137 if part.name == "head/pile" else 291, contrast)
                    if transfer is not None and part.name == "thorax/pile":
                        grain, local = transfer
                        faces = dust[8 * grain:8 * (grain + 1)]
                        faces += local @ rotation + origin - faces.mean((0, 1))
                    self.draw(dust, DRY_RGB, 0.04)
                    if costs is not None:
                        costs.record("bee/" + part.name + "/pollen", start, len(dust),
                                     len(dust) * 48)
            else:
                self.draw(xyz, colors, 0.14)

            if costs is not None:
                costs.record("bee/"+part.name,started,len(xyz),xyz.nbytes+colors.nbytes)

    def draw_ground(self):
        if getattr(self, "landing", None) is not None:
            self.landing.draw(self)

    def draw_plants(self, t):
        if getattr(self, "fast_field", False):
            self.draw(*self.field, 0.38, field=True)
        else:
            self.draw(*self.field, 0.38)
        for points,color in batches(self.poppies,DAY+20*getattr(self,"senescence",0),1,view=self.view,role=self.scene.poppies,foliage=False):
            self.draw(points,color,.38)
        for centers, scarlet in self.flowers:
            from reed_lens import field_flowers
            field_flowers(self.n, self.view, centers, scarlet,
                          getattr(self, "senescence", 0.0), samples=2)
        draws = getattr(self, "entry_geometry", None) if t == 0 else None
        if 0 < t < 13 and self.view.focus < 110:
            self.view.future_organs = {
                part.name:part.triangles*1000 for part in self.first.flower(clock(t+1/60))
            }
        # Resolve partial grain coverage against the complete flower,
        # including filaments and sepals behind the anther rim.
        geometry = draws or self.flower_geometry(t)
        for points, colors, translucency in sorted(
            geometry, key=lambda part: isinstance(part[2], str) and "-anther" in part[2]
        ):
            if isinstance(translucency, str):
                costs=getattr(self,"object_costs",None)
                if costs is not None:
                    started=perf_counter()
                track_organ(self.view,translucency,points)
                surface = bloom_surface(translucency, points, colors,
                                        np.array(self.view.eye), np.array(self.view.sun), view=self.view, samples=2)
                tri = np.ascontiguousarray(surface, "f")
                draw_surface(self.n,self.view,tri)
                if costs is not None:
                    costs.record(translucency,started,len(tri),tri.nbytes,self.view.macro_active)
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
        seconds = getattr(self, "approach_seconds", 128 + t)
        if hasattr(self, "closing_pose"):
            seconds = 198 + self.elapsed
        self.view.focus, self.view.pupil = pimpernel_lens(np.linalg.norm(eye - target), seconds)
        if optics is not None:
            self.view.shutter_pose = getattr(self, "shutter_pose", None)
        elif hasattr(self, "closing_pose"):
            self.view.shutter_pose = self.closing_pose(t, center)
        elif t < 13:
            self.view.shutter_pose = (*self.camera(t+1/60,center), vertical, focal)
        self.draw_ground()
        self.draw_plants(t)
        self.wing_transforms = []
        if self.clearings and t >= 21.2:
            self.encounters(t, pose, rot, pos, eye)
        else:
            self.draw_visible_worker(pose, rot, pos, int(t * FPS), sweep=self.wing_blur is not None, lead=True)
        for i, route in enumerate(self.visits):
            self.draw_visible_worker(*route.sample(t), int(t * FPS + i))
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
        size = max(1, W // 2), max(1, H // 2)
        rgb = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        post = getattr(self, "post", None)
        if post and depth.shape == (2 * size[1], 2 * size[0]):
            depth = post.depth(depth)
        else:
            depth = resolve_depth(depth, size)
        self.view.w, self.view.h = size
        self.view.f = size[0] * focal
        self.view.depth = depth.ctypes.data
        self.view.rgb = rgb.ctypes.data
        mask = np.zeros_like(depth)
        if post:
            post.shadows(self.view, mask, depth)
        else:
            self.n.shadows(ct.byref(self.view), mask.ctypes.data)
        from reed_lens import shadow_filter, tone_map

        rgb *= 1 - 0.38 * shadow_filter(mask, 1.8)[:, :, None]
        rgb = defocus(self.n, rgb, depth, self.view.focus, self.view.f, pupil=self.view.pupil,view=self.view)
        return rgb if getattr(self, "linear_output", False) else tone_map(rgb)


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
