"""LIVE-08. Storm lighting and motion over the existing foothill colour key."""

import argparse
import csv
import ctypes as ct
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from math import isfinite
from pathlib import Path

import imageio_ffmpeg as ff
import numpy as np
from foothill_study import OUT, H, draw_key, fissures, noise, ridge_profile
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from waxworks.environment.storm import (
    OPENING_FLASHES,
    LightningFlash,
    StormApproach,
    StormCell,
    StormOpening,
    presets,
)
from waxworks.models.detail import FullDetailObject

OUTPUT = OUT / "storm-volume"


def landscape(width):
    field = noise(19, 21, 1.8)
    land = draw_key(0, fissures(), noise(70, 4, 1.6), field)
    ridge = ridge_profile(0)
    land.putalpha(
        Image.fromarray(((np.arange(H)[:, None] / H > ridge) * 255).astype("uint8"))
    )
    return land.resize((width, width * 9 // 16), Image.Resampling.LANCZOS)


def relight(frame, land, lighting, rays, distant=False):
    # The landscape is a fixed colour key. Project the cloud shadow onto
    # it separately from the atmospheric light scattered by distant rain.
    shadow, rain, light = lighting.split()
    mask = shadow.filter(ImageFilter.GaussianBlur(2)).resize(frame.size)
    mask = mask.crop(
        (0, round(frame.height * 0.22), frame.width, round(frame.height * 1.22))
    )
    soil = land.convert("RGB")
    if distant:
        sunlit = ImageChops.multiply(
            soil, Image.new("RGB", frame.size, (255, 217, 152))
        )
        cool = ImageChops.multiply(soil, Image.new("RGB", frame.size, (67, 86, 119)))
        cool = ImageChops.add(cool, Image.new("RGB", frame.size, (6, 9, 15)))
        shade = Image.composite(sunlit, cool, mask)
    else:
        shade = ImageChops.multiply(soil, Image.merge("RGB", (mask, mask, mask)))
        shade = ImageChops.multiply(
            shade, Image.new("RGB", frame.size, (255, 223, 197))
        )
        shade = ImageChops.add(shade, shade, 1, 8)
    curtain = Image.composite(
        Image.new("RGB", lighting.size, (255, 191, 94)),
        Image.new("RGB", lighting.size, (52, 47, 52)),
        light,
    )
    offset = (0, round(0.22 * frame.height))
    frame.paste(shade, offset, land)
    frame.paste(curtain.resize(frame.size), (0, 0), rain.resize(frame.size))

    if distant:
        # Keep broad haze subdued while preserving narrow sunlit gaps.
        broad = rays.filter(ImageFilter.GaussianBlur(6))
        detail = ImageChops.subtract(rays, broad).point(lambda v: min(255, 3 * v))
        rays = ImageChops.add(rays.point(lambda v: v * 0.72), detail)
    shafts = Image.new("RGB", lighting.size, (255, 192, 105))
    shafts = Image.composite(
        shafts,
        Image.new("RGB", lighting.size),
        rays.filter(ImageFilter.GaussianBlur(0.55 if distant else 1.2)),
    )
    frame = ImageChops.screen(frame, shafts.resize(frame.size))
    # Soft optical bloom from the visible highlights, after occultation.
    small = frame.resize(lighting.size)
    highlights = small.point(lambda n: max(0, n - 164))
    glow = highlights.filter(ImageFilter.GaussianBlur(9))
    return ImageChops.screen(frame, glow.resize(frame.size))


def discharge_plan(native, lut, block, opening):
    """Accumulate signed parcel charge per cell in a deterministic prepass."""
    native.charged_particles.argtypes = [ct.c_void_p] * 3 + [ct.c_float]
    native.charged_particles.restype = None
    cloud = np.zeros((3, 2240, 5), "f")
    reserve = np.zeros(3)
    events = []
    ground_ready = 0
    channels = {}
    cooldown = {}
    recovery = np.zeros(3)
    next_frame = 0
    for frame in range(0, opening.duration * 24, 2):
        t = frame * opening.rate / 24
        cell = opening.sample(frame / 24)
        native.charged_particles(lut.ctypes.data, block, cloud.ctypes.data, t)
        charges = cloud[:, :, 3]
        balance = np.minimum(
            np.maximum(charges, 0).sum(1), np.maximum(-charges, 0).sum(1)
        )
        # A cell recovers only while both charge populations are present.
        reserve = np.minimum(1.6, 0.97 * reserve + balance / 1320 * (frame >= recovery))
        if frame < next_frame:
            continue
        if any(abs(frame - e.frame) < 12 for e in events):
            continue
        for lane in np.argsort(-reserve):
            if reserve[lane] < 1:
                break
            particles = cloud[lane]
            position = particles[:, :3] + np.array(
                [
                    cell.center_km + 0.001 * cell.drift_m_s * t,
                    cell.distance_km,
                    cell.base_km,
                ]
            )
            x, y, z = position.T
            visible = (y > 1) & (abs(x) < 0.8 * y) & (z < 0.68 * y) & (z > cell.base_km)
            eligible = np.where(visible, particles[:, 3], 0)
            for (source_lane, i, cycle), until in cooldown.items():
                if source_lane == lane and frame < until and particles[i, 4] == cycle:
                    eligible[i] = 0
            neg = np.flatnonzero(eligible < -0.24)
            # Estimate normal field under candidate leaders. A conducting
            # surface responds with opposite polarity to the nearby net charge.
            if frame >= ground_ready and len(neg):
                candidates = neg[(y[neg] < 12.9) & (z[neg] < 4.8)]
                if len(candidates):
                    active = particles[:, 3] != 0
                    horizontal = position[candidates, None, :2] - position[active, :2]
                    height = position[active, 2]
                    induced = -(
                        particles[active, 3]
                        * height
                        / (np.sum(horizontal**2, axis=2) + height**2) ** 1.5
                    ).sum(1)
                    score = (
                        -eligible[candidates] * np.maximum(induced, 0) * reserve[lane]
                    )
                    best = int(score.argmax())
                    if score[best] > 0.38:
                        i = candidates[best]
                        events.append(
                            LightningFlash(
                                frame,
                                float(x[i]),
                                float(y[i]),
                                cell.base_km + 0.015,
                                True,
                            )
                        )
                        reserve[lane] = 0
                        cooldown[(lane, i, particles[i, 4])] = frame + 96
                        ground_ready = frame + 144
                        next_frame = frame + 16
                        break
            pos = np.flatnonzero(eligible > 0.14)
            if not len(neg) or not len(pos):
                continue
            delta = position[neg, None] - position[pos]
            d2 = np.sum(delta**2, axis=2)
            field = -eligible[neg, None] * eligible[pos] / (1 + 0.13 * d2)
            field *= np.exp(-0.17 * (particles[neg, 1, None] + particles[pos, 1]))
            field[(d2 < 0.95) | (d2 > 24)] = 0
            a, b = np.unravel_index(field.argmax(), field.shape)
            if field[a, b] * reserve[lane] < 0.09:
                continue
            ids = [neg[a], pos[b]]
            start, end = position[ids]
            for i in ids:
                cooldown[(lane, i, particles[i, 4])] = frame + 96
            reserve[lane] *= 0.16
            rng = np.random.default_rng(cell.seed + frame)
            recovery[lane] = frame + int(rng.integers(4, 23))
            next_frame = frame + int(rng.integers(11, 18))
            nodes = np.linspace(start, end, 8)
            nodes[1:-1] += rng.normal(0, 0.14, (6, 3))
            flash = LightningFlash(frame, *start, False, float(rng.uniform(0.46, 0.78)))
            channels[frame] = dict(
                cell=int(lane),
                slots=[int(i) for i in ids],
                cycles=particles[ids, 4].tolist(),
                charges=eligible[ids].tolist(),
                nodes=nodes.tolist(),
            )
            events.append(flash)
            break
    return sorted(events, key=lambda e: e.frame), channels


def channel_source(flash, channel, index, energy):
    nodes = np.asarray(channel["nodes"])
    age = index - flash.frame
    weights = np.clip(1 + age * 1.75 - np.arange(8), 0, 1) * np.exp(
        -0.28 * np.maximum(0, age * 1.75 - np.arange(8))
    )
    weights /= max(0.01, weights.sum() / 3)
    points = np.column_stack((nodes, weights))
    return (ct.c_float * 36)(0, 0, 0, -energy, *points.ravel())


def strike_light(frame, flash, energy):
    """Project a seeded descending channel and illuminate the lower atmosphere."""
    w, h = frame.size

    def project(x, y, z):
        return (w * (0.5 + x / y / 1.62), h * (0.72 - z / y / 0.91125))

    cx, _ = project(flash.x, flash.y, flash.z)
    yy, xx = np.ogrid[:h, :w]
    lateral = ((xx - cx) / (0.14 * w)) ** 2
    spill = np.exp(-lateral - ((yy - 0.72 * h) / (0.18 * h)) ** 2)
    spill *= energy * (0.30 if flash.grounded else 0.075)
    layer = Image.fromarray(np.uint8(spill[:, :, None] * np.array([175, 195, 255])))
    frame = ImageChops.screen(frame, layer)
    if not flash.grounded:
        return frame
    rng = np.random.default_rng(flash.frame)
    mask = Image.new("L", (w * 3, h * 3))
    draw = ImageDraw.Draw(mask)

    def channel(start, end, steps, value, width, branch):
        pts = [start, end]
        while len(pts) - 1 < steps:
            split = [pts[0]]
            for left, right in zip(pts, pts[1:]):
                scale = np.linalg.norm(right - left)
                offset = rng.normal(size=3) * scale * np.array([0.145, 0.11, 0.052])
                split.extend([(left + right) * 0.5 + offset, right])
            pts = split
        steps = len(pts) - 1
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            line = [tuple(3 * k for k in project(*point)) for point in (a, b)]
            draw.line(
                line,
                fill=int(value * (1 - 0.95 * i / steps if branch else 1)),
                width=width,
            )
        return pts

    foot = np.array([flash.x, flash.y, flash.y * np.log((flash.y - 0.12) / 12.88) / 35])
    top = np.array([flash.x - 0.32, flash.y, flash.z])
    pts = channel(top, foot, 54, 255, max(3, round(w * 0.005)), False)
    for k in (3, 9, 16, 24, 33):
        a = pts[k]
        b = a + np.array(
            [
                rng.choice([-1, 1]) * rng.uniform(0.21, 0.55),
                0.08,
                -rng.uniform(0.18, 0.49),
            ]
        )
        channel(a, b, 18, 205, max(1, round(w * 0.002)), True)
    mask = mask.resize((w, h), Image.Resampling.LANCZOS)
    glow = np.asarray(mask.filter(ImageFilter.GaussianBlur(0.009 * w)), dtype="f")
    core = np.asarray(mask, dtype="f")
    opacity = np.clip((core * 2.3 + glow * 3.4) * energy, 0, 255)
    light = Image.fromarray(np.uint8(opacity[:, :, None] * np.array([0.89, 0.92, 1.0])))
    return ImageChops.screen(frame, light)


class RainHistory(FullDetailObject):
    """Accumulate actual rain contacts at 24 fps, replaying skipped samples."""

    def __init__(self, native, lut, block, opening, width, height):
        self.contact = native.rain_contact
        self.contact.argtypes = (
            [ct.c_void_p] * 4 + [ct.c_int] * 3 + [ct.c_float, ct.c_int]
        )
        self.contact.restype = None
        self.block = type(block).from_buffer_copy(block)
        self.distance = list(asdict(opening.initial)).index("distance_km") - 1
        self.lut = lut
        self.opening = opening
        self.height = height
        self.top = round(0.72 * height)
        self.water = np.zeros((height - self.top, width), "f")
        self.arrivals = np.zeros_like(self.water)
        self.last = -1
        self.snapshots = {}

    def seek(self, index, grid):
        """Reuse at most one weather checkpoint per two seconds of film."""
        key = index // 48 * 48
        if key <= self.last <= index:
            return self.sample(index, grid)
        self.water[:] = self.snapshots[key]
        self.last = key
        return self.sample(index, grid)

    def sample(self, index, grid):
        if index < self.last:
            self.water.fill(0)
            self.last = -1
        for f in range(self.last + 1, index + 1):
            self.block[self.distance] = self.opening.sample(f / 24).distance_km
            self.contact(
                self.lut.ctypes.data,
                self.block,
                grid.ctypes.data,
                self.arrivals.ctypes.data,
                self.water.shape[1],
                self.height,
                self.top,
                f * self.opening.rate / 24,
                1,
            )
            self.water += self.arrivals
        self.last = index
        return self.water


def moonlight(rgb, terrain, opening, elapsed):
    """Integrate a half-frame shutter across the clear west-facing sky."""
    h, w = rgb.shape[:2]
    scale = w / 1.62
    for dt in (-30, -15, 0, 15, 30):
        (x, y, z), _ = opening.solar.full_moon(opening.initial, elapsed + dt)
        if y < 0.5 or z < 0:
            continue
        cx, cy = w / 2 + scale * x / y, 0.72 * h - scale * z / y
        left, right = max(0, int(cx) - 64), min(w, int(cx) + 65)
        top, bottom = max(0, int(cy) - 64), min(h, int(cy) + 65)
        if left >= right or top >= bottom:
            continue
        j, i = np.ogrid[top:bottom, left:right]
        r = np.hypot(i + 0.5 - cx, j + 0.5 - cy)
        # Enlarge the lunar disc for legibility in the wide study.
        disc = np.clip(0.010 * scale / y + 0.5 - r, 0, 1)
        glow = 0.32 * np.exp(-r / 10) + 0.12 * np.exp(-r / 22)
        alpha = np.minimum(1, disc + glow) * (1 - terrain[top:bottom, left:right] / 255)
        patch = rgb[top:bottom, left:right]
        patch += alpha[:, :, None] * np.maximum(0, [247, 249, 255] - patch) / 5


def pool_mask(water, relief, depth):
    return (
        np.clip((water - 0.94 - relief * 0.27) * 10, 0, 1)
        * depth
        * np.minimum(1, water**2 * 2)
    )


def plan_drops(history, grid, elevation, *, checkpoint=False):
    """Sample contact endpoints first so visible streaks always land in rain."""
    h, w = elevation.shape
    top = history.top
    plan = {}
    for f in range(history.opening.duration * 24 + 1):
        water = history.sample(f, grid)
        if checkpoint and f % 48 == 0:
            history.snapshots[f] = water.copy()
        if not history.arrivals.any():
            continue
        rng = np.random.default_rng(93171 + f)
        x = rng.integers(0, w, 72)
        y = rng.integers(top, h, len(x))
        depth = (y - top) / (h - top)
        keep = (depth > 0.28) & (
            rng.random(len(x)) < 1 - np.exp(-16 * history.arrivals[y - top, x])
        )
        x, y, depth = x[keep], y[keep], depth[keep]
        pool = pool_mask(
            1 - np.exp(-water[y - top, x]),
            elevation[y, x],
            np.clip((y - top) * 14 / h, 0, 1),
        )
        size = depth * rng.uniform(0.58, 1.3, len(x))
        plan[f] = list(
            zip(
                x.tolist(),
                y.tolist(),
                size.tolist(),
                (pool > 0.45).tolist(),
                rng.uniform(0, 6.28, len(x)).tolist(),
            )
        )
    return plan


def foreground_rain(frame, plan, index, pool, air=None):
    """Resolve a short shutter and ballistic ejecta in presentation time."""
    w, h = frame.size
    top = h - len(pool)
    scale = w / 576
    rgb = np.array(frame, dtype="f")
    streaks = Image.new("RGBA", frame.size)
    pen = ImageDraw.Draw(streaks)
    for f in range(index - 17, index + 13):
        age = index - f
        for x, y, size, wet, phase in plan.get(f, ()):
            s = size * scale
            if age < 0:
                speed = (17 + 22 * size) * scale
                distance = (-age - 0.5) * speed
                drift = 0.105 + 0.028 * np.sin(phase)
                for k in range(3):
                    a = distance + k * 0.14 * speed
                    b = a + 0.14 * speed
                    color = (212, 225, 232)
                    gain = 1.0
                    if air is not None:
                        row = min(len(air) - 1, max(0, int((y - a) * len(air) / h)))
                        col = min(
                            air.shape[1] - 1,
                            max(0, int((x - a * drift) * air.shape[1] / w)),
                        )
                        # Scattered light along this line of sight is a proxy
                        # for the local illumination of a foreground streak.
                        warm = min(
                            1.0,
                            max(
                                0.0,
                                (
                                    float(air[row, col, 0])
                                    - 0.26 * (255 - int(air[row, col, 3]))
                                )
                                / 56,
                            ),
                        )
                        color = (
                            int(164 + 91 * warm),
                            int(183 + 52 * warm),
                            int(210 - 40 * warm),
                        )
                        gain = 0.66 + 1.25 * warm
                    pen.line(
                        (x - a * drift, y - a, x - b * drift, y - b),
                        (*color, int(gain * (0.24 + 0.76 * size) * (36, 78, 48)[k])),
                        max(1, round(s)),
                    )
                continue
            if wet:
                r = s * (1 + 1.23 * age)
                region = np.s_[
                    max(top, y - int(r) - 3) : min(h, y + int(r) + 4),
                    max(0, x - int(r) - 3) : min(w, x + int(r) + 4),
                ]
                j, i = np.ogrid[region]
                d = np.hypot(i - x, (j - y) / 0.34)
                slope = np.exp(-(((d - r) / (1.2 * scale)) ** 2)) - 0.88 * np.exp(
                    -(((d - r + 2 * scale) / (1.3 * scale)) ** 2)
                )
                rgb[region] += (
                    slope * pool[j - top, i] * 55 * size * (1 - age / 18) ** 2
                )[:, :, None]
            life = 7 if wet else 4
            if age >= life:
                continue
            t = (age + 0.5) / life
            for k in range(6 if wet else 4):
                a = phase + k * 2.4
                dx = s * t * (3 + 1.2 * k) * np.cos(a)
                dy = s * (
                    0.3 * t * (3 + 1.2 * k) * np.sin(a)
                    - (8 if wet else 4) * (1 + 0.4 * np.sin(3 * a)) * 4 * t * (1 - t)
                )
                color = (
                    (220, 235, 243)
                    if wet
                    else ((55, 36, 21) if k % 2 else (190, 148, 104))
                )
                pen.line(
                    (x + dx, y + dy, x + dx, y + dy + s),
                    (*color, int(160 * (1 - t) * size)),
                    max(1, round(s)),
                )
            if not wet:
                pen.ellipse(
                    (x - 3 * s, y - s, x + 3 * s, y + s),
                    fill=(30, 24, 18, int(100 * (1 - t))),
                )
    result = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8"))
    result.paste(streaks, mask=streaks.getchannel("A"))
    return result


def wet_bench(frame, elevation, water, plan=None, index=0, air=None):
    """Preview water retained in shallow hollows of the painted foreground."""
    if not water.any() and not plan:
        return frame
    width, height = frame.size
    top = round(0.72 * height)
    water = 1 - np.exp(-water)
    soil = np.asarray(frame, dtype="f")[top:]
    y, x = np.indices(soil.shape[:2], dtype="f")
    depth = np.clip((y / height) * 14, 0, 1)
    relief = elevation[top:]
    wet = np.clip(2.2 * water - 0.24 * relief, 0, 1) * depth * np.minimum(1, water * 6)
    dark = soil * (1 - 0.48 * wet[:, :, None])
    pool = pool_mask(water, relief, depth)
    # Mirror the current sky across the horizon, broken up by surface ripples.
    row = np.clip((0.70 * height - y + 3 * relief).astype(int), 0, height - 1)
    reflected = np.asarray(frame)[row, x.astype(int)]
    mix = pool[:, :, None] * (0.78 - 0.35 * y[:, :, None] / len(y))
    frame.paste(
        Image.fromarray((dark * (1 - mix) + reflected * mix).astype("uint8")), (0, top)
    )
    if air is not None:
        scatter = Image.fromarray(air[:, :, :3]).resize(frame.size)
        trans = Image.fromarray(air[:, :, 3]).resize(frame.size).convert("RGB")
        frame = ImageChops.add(ImageChops.multiply(frame, trans), scatter)
    if plan and any(plan.get(f) for f in range(index - 17, index + 13)):
        return foreground_rain(frame, plan, index, pool, air)
    return frame


def run(
    movie,
    timelapse=False,
    cell=None,
    name="sunlight",
    seconds=None,
    approach=None,
    cluster=False,
    charged=False,
    cycle=False,
    detail=False,
    schedule=None,
    uhd=False,
):
    study = f"cluster-{cluster}" if cluster else "approach"
    opening = StormOpening() if cluster == "opening" else None
    if opening:
        study = "rain-contacts" if charged else "opening-lightning"
    backlit = cell is not None
    OUTPUT.mkdir(parents=True, exist_ok=True)
    lib = OUTPUT / "storm-parametric.so"
    subprocess.run(
        [
            "clang",
            "-O3",
            "-ffast-math",
            "-shared",
            "-fPIC",
            str(Path(__file__).with_name("storm_volume.c")),
            "-o",
            str(lib),
            "-lm",
        ],
        check=True,
    )
    native = ct.CDLL(str(lib.resolve()))
    sky = native.sunset if backlit else native.sky
    sky.argtypes = [
        ct.c_void_p,
        ct.c_void_p,
        ct.c_int,
        ct.c_int,
        ct.c_int,
        ct.c_float,
        ct.c_int,
    ]
    params = ()
    if backlit:
        values = asdict(cell)
        del values["seed"]
        block = (ct.c_float * len(values))(*values.values())
        native.field_size.restype = ct.c_size_t
        prepare = native.prepare_cluster if cluster else native.prepare_field
        prepare.argtypes = [ct.c_void_p] * 3 + [ct.c_float]
        if cluster:
            prepare.argtypes += [ct.c_int]
        prepare.restype = None
        grid = np.empty(native.field_size() if cell.background == 0 else 1, "f")
        params = (block,)
        sky.argtypes = [ct.c_void_p, ct.c_void_p, *sky.argtypes]
        (OUTPUT / f"{name}.json").write_text(cell.to_json())
    sky.restype = None
    native.illuminate.argtypes = [ct.c_void_p, ct.c_void_p, *sky.argtypes[:-1]]
    native.illuminate.restype = None
    if backlit:
        sky.argtypes = [*sky.argtypes, ct.c_void_p]
    lut = (
        np.random.default_rng(cell.seed if backlit else 19)
        .uniform(-1, 1, 128**3)
        .astype("f")
    )
    events = OPENING_FLASHES
    channels = {}
    if charged:
        events, channels = discharge_plan(native, lut, block, opening)
        with (OUTPUT / "charged-cues.csv").open("w") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(
                ["start_frame", "peak_frame", "thunder_frame", "event", "pan", "mix"]
            )
            for e in events:
                writer.writerow(
                    [
                        e.frame,
                        e.frame + (1 if e.grounded else 2),
                        e.thunder_frame(),
                        "ground" if e.grounded else "in_cloud",
                        round(e.x / e.y / 0.81, 3),
                        "distinct crack into rumble"
                        if e.grounded
                        else "blend into rolling bed",
                    ]
                )
        (OUTPUT / "discharges.json").write_text(json.dumps(channels, indent=2))
    width = (1024 if backlit else 1280) if movie else 1600
    if approach:
        width = 896 if movie else 1280
        if opening:
            width = 576 if movie and not detail else 960
        (OUTPUT / f"{study}.json").write_text(
            json.dumps(asdict(opening or approach), indent=2)
        )
    if uhd:
        width = 3840
    land = landscape(width)
    if approach:
        # Keep the horizon fixed while lowering the apparent relief of
        # the distant ridge. The opening sky needs room below the anvil.
        half = land.height // 2
        ridge = land.crop((0, 0, width, half)).resize((width, round(half * 0.42)))
        land.paste((0, 0, 0, 0), (0, 0, width, half))
        land.paste(ridge, (0, half - ridge.height))
    height = land.height
    if opening:
        history = RainHistory(
            native, lut, block, opening, 576 if uhd else width, 324 if uhd else height
        )
        elevation = np.asarray(Image.fromarray(noise(246, 7, 3.6)).resize(land.size))
    replay = (
        RainHistory(native, lut, block, opening, width, height)
        if schedule and not uhd
        else None
    )
    drops = (
        plan_drops(
            history,
            grid,
            np.asarray(Image.fromarray(elevation).resize((576, 324)))
            if uhd
            else elevation,
            checkpoint=schedule is not None,
        )
        if opening and not cycle
        else None
    )
    if uhd:
        drops = {
            i: [
                (round(x * width / 576), round(y * height / 324), size, wet, phase)
                for x, y, size, wet, phase in rows
            ]
            for i, rows in drops.items()
        }
    terrain = Image.new("L", land.size)
    terrain.paste(land.getchannel("A"), (0, round(height * 0.22)))
    coverage = np.asarray(
        terrain.resize((width // 4, height // 4), Image.Resampling.BOX)
    )
    data = np.empty((height, width, 3), "uint8")
    with ThreadPoolExecutor(12) as pool:

        def render(
            t, solar_time=None, *, samples=None, seek=False, device=None, capture=None
        ):
            source = None
            if opening:
                index = round(t * 24 / opening.rate)
                for flash in events:
                    energy = flash.strength(index)
                    if energy:
                        source = (ct.c_float * 4)(flash.x, flash.y, flash.z, energy)
                        if index >= flash.frame and flash.frame in channels:
                            source = channel_source(
                                flash, channels[flash.frame], index, energy
                            )
                        break
            if opening:
                current = opening.sample(t / opening.rate)
                target = device or getattr(capture, "__self__", None)
                morning = getattr(target, "morning", False)
                if getattr(target, "air_study", False):
                    current = opening.sample(0)
                if morning:
                    from dataclasses import replace

                    # Re-stage a shower with the sun east of the camera.
                    sx, sy, sz = opening.solar.direction(
                        opening.initial, 16.25 * 3600 + t
                    )
                    current = replace(
                        current, sun_x=sx / -sy, sun_z=sz / -sy, sun_strength=0.9
                    )
                    source = None
                if solar_time is not None:
                    current, daylight = opening.solar.lighting(
                        opening.initial, solar_time
                    )
                water = (
                    history.seek(index, grid)
                    if seek
                    else (replay or history).sample(index, grid)
                )
                for key in ("distance_km", "haze", "sun_x", "sun_z", "sun_strength"):
                    block[list(values).index(key)] = getattr(current, key)
            elif approach:
                block[list(values).index("distance_km")] = approach.sample(
                    t
                ).distance_km
            if backlit and cell.background == 0:
                extra = (2 if opening else int(cluster == "wide"),) if cluster else ()
                prepare(
                    lut.ctypes.data,
                    block,
                    grid.ctypes.data,
                    0 if opening and getattr(target, "air_study", False) else t,
                    *extra,
                )
            if backlit:
                lighting = np.empty((height // 4, width // 4, 3), "uint8")
                shafts = np.empty(lighting.shape[:2], "uint8")
            if capture:
                capture(grid, lut, block, source, t, samples, coverage)
                return
            if device:
                if morning:
                    bow = np.empty_like(data)
                if device.mist:
                    air = np.empty((height // 2, width // 2, 4), "uint8")
                device(
                    grid,
                    lut,
                    block,
                    source,
                    t,
                    samples,
                    coverage,
                    data,
                    lighting,
                    shafts,
                    *([bow] if morning else []),
                    *([air] if device.mist else []),
                )
            else:
                jobs = [
                    pool.submit(
                        sky,
                        *((grid.ctypes.data,) if backlit else ()),
                        lut.ctypes.data,
                        *params,
                        data.ctypes.data,
                        width,
                        j,
                        min(j + 5, height),
                        t,
                        samples or (144 if movie else 180),
                        *((source,) if backlit else ()),
                    )
                    for j in range(0, height, 5)
                ]
                for job in jobs:
                    job.result()
                if backlit:
                    jobs = [
                        pool.submit(
                            native.illuminate,
                            grid.ctypes.data,
                            lut.ctypes.data,
                            *params,
                            lighting.ctypes.data,
                            shafts.ctypes.data,
                            coverage.ctypes.data,
                            width // 4,
                            j,
                            min(j + 4, height // 4),
                            t,
                        )
                        for j in range(0, height // 4, 4)
                    ]
                    for job in jobs:
                        job.result()
            frame = Image.fromarray(data)
            if backlit:
                result = relight(
                    frame,
                    land,
                    Image.fromarray(lighting),
                    Image.fromarray(shafts),
                    distant=bool(approach),
                )
                if opening and morning:
                    result = ImageChops.screen(result, Image.fromarray(bow))
                if source is not None and (not charged or flash.grounded):
                    result = strike_light(result, flash, energy)
                if solar_time is not None:
                    _, lunar = opening.solar.full_moon(opening.initial, solar_time)
                    # Keep a small skylight floor at moonrise and moonset.
                    night = np.array([0.22, 0.39, 0.74], dtype="f")
                    night *= 0.62 + 0.53 * np.sqrt(lunar)
                    rgb = np.asarray(result) * (night + (1 - night) * daylight)
                    altitude = opening.solar.direction(opening.initial, solar_time)[2]
                    noon = np.clip((altitude - 0.14) / 0.47, 0, 1)
                    noon = noon * noon * (3 - 2 * noon)
                    # Cool the warm colour key most in the sky and bright reflections.
                    mix = noon * np.clip(rgb[:, :, 0:1] / 200, 0, 1)
                    rgb += mix * (
                        rgb[:, :, 0:1] * np.array([0.69, 0.91, 1.05], dtype="f") - rgb
                    )
                    moonlight(rgb, np.asarray(terrain), opening, solar_time)
                    result = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8"))
                if opening:
                    if uhd:
                        water = np.asarray(
                            Image.fromarray(water).resize(
                                (width, height - round(0.72 * height)),
                                Image.Resampling.BILINEAR,
                            )
                        )
                    result = wet_bench(
                        result,
                        elevation,
                        water,
                        drops,
                        index,
                        air if device and device.mist else None,
                    )
                return result
            frame.paste(land, (0, round(0.22 * height)), land)
            return frame

        if schedule is not None:
            history.last = -1
            history.water.fill(0)
            return schedule(render, opening.rate)
        if seconds is not None:
            if not isfinite(seconds) or not 0 <= seconds <= 180:
                raise ValueError("Expected 0 to 180 seconds")
            render(seconds).save(OUTPUT / f"{name}-{seconds:g}.jpg", quality=96)
            return
        if opening and not movie:
            for event in events:
                if not charged and not event.grounded and event.frame not in (337, 539):
                    continue
                render(
                    (event.frame + (1 if event.grounded else 2)) * opening.rate / 24
                ).save(OUTPUT / f"flash-{event.frame}.jpg", quality=95)
            for sec in (0, 6, 11, 16, 21, 25, 29, 32, 35, 38):
                render(sec * opening.rate).save(
                    OUTPUT / f"opening-{sec}.jpg", quality=95
                )
            return
        if approach and not movie:
            for t in (0, 300, 390, 450, 510, 570, 600, 900):
                render(t).save(OUTPUT / f"{study}-{t}.jpg", quality=95)
            return
        if backlit and not movie:
            for t in (0, 30, 60, 90, 120, 150):
                render(t).save(OUTPUT / f"{name}-{t:03}.jpg", quality=95)
            return
        if not movie:
            first = render(0)
            last = render(10)
            assert first.tobytes() == render(0).tobytes()
            assert first.tobytes() != last.tobytes()
            first.save(OUTPUT / "sky.jpg", quality=96)
            last.save(OUTPUT / "later.jpg", quality=96)
            return
        path = OUTPUT / ("timelapse.mp4" if timelapse else "storm.mp4")
        if backlit:
            path = OUTPUT / (f"{name}.mp4" if timelapse else f"{name}-real.mp4")
        frames = 360 if timelapse else 240
        rate = 12 if timelapse else 1
        if approach:
            rate = 60
            path = OUTPUT / f"{study}.mp4"
        if opening:
            frames = opening.duration * 24
            rate = opening.rate
        if cycle:
            frames = 24 * 24
            path = OUTPUT / "full-moon-cycle.mp4"
        if detail:
            frames = 10 * 24
            path = OUTPUT / "rain-detail.mp4"
        writer = ff.write_frames(
            str(path),
            (width, 240 if detail else height),
            fps=24,
            quality=9,
            macro_block_size=1,
        )
        writer.send(None)
        try:
            for i in range(frames):
                if detail:
                    frame = render(rate * (24 + i / 24)).crop(
                        (0, height - 240, width, height)
                    )
                elif cycle:
                    end = opening.duration * opening.rate
                    frame = render(end, end + 86400 * i / frames)
                else:
                    frame = render(rate * i / 24)
                if timelapse and not backlit and i in (0, 72, 144, 216, 288, 359):
                    frame.save(OUTPUT / f"timelapse-{i:03}.jpg", quality=95)
                if i % 48 == 0:
                    print(i, flush=True)
                writer.send(frame.tobytes())
        finally:
            writer.close()
        assert ff.count_frames_and_secs(str(path))[0] == frames


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--movie", action="store_true")
    mode.add_argument("--timelapse", action="store_true")
    mode.add_argument("--at", type=float)
    source = parser.add_mutually_exclusive_group()
    source.add_argument(
        "--opening", dest="cluster", action="store_const", const="opening"
    )
    source.add_argument("--contacts", action="store_true")
    source.add_argument("--cycle", action="store_true")
    source.add_argument("--charged", action="store_true")
    source.add_argument("--cluster", choices=("tight", "wide"))
    source.add_argument("--approach", action="store_true")
    source.add_argument("--sun", action="store_true")
    source.add_argument("--preset", choices=presets())
    source.add_argument("--recipe", type=Path)
    args = parser.parse_args()
    if args.contacts:
        args.charged = True
        args.timelapse = True
    if args.cycle:
        args.timelapse = True
    if args.charged or args.cycle:
        args.cluster = "opening"
    name = args.preset or "sunlight"
    cell = presets()[name] if args.preset or args.sun else None
    if args.recipe:
        cell = StormCell.from_json(args.recipe.read_text())
        name = "custom-" + args.recipe.stem
    approach = StormApproach() if args.approach or args.cluster else None
    if approach:
        name = f"cluster-{args.cluster}-initial" if args.cluster else "approach-initial"
        cell = approach.initial
        if args.movie or args.at is not None:
            parser.error("Use --approach or --cluster alone or with --timelapse")
    if args.at is not None and cell is None:
        parser.error("--at requires --sun, --preset or --recipe")
    run(
        args.timelapse or args.movie,
        args.timelapse,
        cell,
        name,
        args.at,
        approach,
        args.cluster,
        args.charged,
        args.cycle,
        args.contacts,
    )
