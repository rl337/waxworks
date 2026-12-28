"""Repeatable native UHD parameter plates for Reed Bed. Run locally from the checkout."""

import ctypes as ct
import time
from dataclasses import replace

import bench_take as bt
import cv2
import numpy as np
from bench_seed import capsule_surface, coat_pattern
from PIL import Image
from reed_bow_review import ray_edges
from soil_litter import LitterDetail, litter, river_pebble
from soil_macro import soil
from storm_cuda import bow_table
from storm_study import foreground_rain, relight

from waxworks.environment import pimpernel_fruit as f
from waxworks.environment import plant_patch as g
from waxworks.environment import spring_draba as d
from waxworks.environment.california_poppy import Poppy
from waxworks.environment.grassland import Grassland
from waxworks.environment.pimpernel import blade, coat, surface
from waxworks.environment.pimpernel_growth import age_leaf
from waxworks.environment.plant_detail import MeadowPlant
from waxworks.models.detail import DetailLevel


def main():
    out = bt.OUT / "review-2-3"
    out.mkdir(exist_ok=True, parents=True)
    board = object.__new__(bt.Take)
    board.n = bt.native()
    w, h = 3840, 2160
    V = bt.V

    def shot(name, parts, centre, span, dir=(0.18, 1, -0.32)):
        start = time.perf_counter()
        rgb = np.full((h, w, 3), (0.04, 0.054, 0.061), "f")
        depth = np.full((h, w), 1e8, "f")
        front = bt.normalize(np.array(dir, dtype=float))
        right = bt.normalize(np.cross(front, [0, 0, 1]))
        sun = bt.normalize(np.array([-0.62, -0.25, 0.64]))
        board.view = bt.View(
            w,
            h,
            V(*(centre - front * span * 2)),
            V(*right),
            V(*np.cross(right, front)),
            V(*front),
            V(*sun),
            V(*sun),
            w * 2,
            1,
            0.48,
            0,
            0,
            0,
            rgb.ctypes.data,
            depth.ctypes.data,
        )
        n = 0
        for _, tri, col, *rest in parts:
            board.draw(tri, col, 0.13)
            n += len(tri)
        print(
            name, n, int((depth < 1e7).sum()), time.perf_counter() - start, flush=True
        )
        cv2.imwrite(
            str(out / (name + ".png")),
            np.uint8(np.clip(rgb[:, :, ::-1], 0, 1) ** 0.455 * 255),
        )

    # One camera and substrate show the analytic grains and real meshes
    # together. Lock the keys while moving one hundredth of a millimetre.
    ground = np.array(
        [[x, y, 0, 0.408, 0.274, 0.169, 0, 0, 1, 0, 0, 0]
         for y in (-3, 3) for x in (-3, 3)], "f"
    )
    small, normals = river_pebble(16, 0.058, np.zeros(3), *np.eye(3))
    chips = np.stack([small + [dx, 0, 0.006] for dx in (-0.15, 0, 0.15)])
    sun = bt.normalize(np.array([0.15, 0.85, 0.45]))
    for k, wet in enumerate((0, 0.5, 1)):
        for step in range(2):
            rgb = np.zeros((h, w, 3), "f")
            depth = np.full((h, w), 1e8, "f")
            board.view = bt.View(
                w, h, V(0.01 * step, 0, 1), V(1, 0, 0), V(0, 1, 0), V(0, 0, -1),
                V(*sun), V(*sun), w, 1, wet, 0, 0, 0, rgb.ctypes.data, depth.ctypes.data,
            )
            start = time.perf_counter()
            board.n.terrain(ct.byref(board.view), 2, 2, ground.ctypes.data)
            board.draw_pebbles(chips, normals, [0.34, 0.22, 0.14], keys=[0, 1, 2])
            name = f"grain-pair{k}-{step}"
            print(name, rgb[200:500].mean(), rgb[1050:1110,1850:1910].mean(),
                  time.perf_counter() - start, flush=True)
            cv2.imwrite(str(out / (name + ".png")),
                        np.uint8(np.clip(rgb[:, :, ::-1], 0, 1) ** 0.455 * 255))

    # Three identical stones on one axis, varying only mineral identity.
    # The same camera and mesh inspect the unmodified capsule shader below.
    for k, wet in enumerate((0, 0.5, 1)):
        xyz, normals = river_pebble(16, 0.65, np.zeros(3), *np.eye(3))
        for back in (-1, 1):
            rgb = np.full((h, w, 3), (0.04, 0.054, 0.061), "f")
            depth = np.full((h, w), 1e8, "f")
            sun = bt.normalize(np.array([0.2, back, 0.42]))
            board.view = bt.View(
                w,
                h,
                V(0, -6, 0),
                V(1, 0, 0),
                V(0, 0, 1),
                V(0, 1, 0),
                V(*sun),
                V(*sun),
                w * 2,
                1,
                wet,
                0,
                0,
                0,
                rgb.ctypes.data,
                depth.ctypes.data,
            )
            board.draw_pebbles(
                np.stack([xyz + [dx, 0, 0] for dx in (-0.9, 0, 0.9)]),
                normals,
                [0.24, 0.19, 0.16],
                keys=[0, 1, 2],
            )
            cv2.imwrite(
                str(out / f"mineral{k}-{back}.png"),
                np.uint8(np.clip(rgb[:, :, ::-1], 0, 1) ** 0.455 * 255),
            )
        path, x, y, z = f.flower_frame(1, 16)
        eye = path[-1] + 2 * z - 16 * x
        sun = bt.normalize(x + 0.32 * y)
        rgb.fill(0.04)
        depth.fill(1e8)
        board.view = bt.View(
            w,
            h,
            V(*eye),
            V(*y),
            V(*z),
            V(*x),
            V(*sun),
            V(*sun),
            w * 1.5,
            1,
            0,
            0,
            0,
            0,
            rgb.ctypes.data,
            depth.ctypes.data,
        )
        for name, tri, col, n, _ in f.reproductive(1, 16, np.zeros(12)):
            if name.endswith(("-lid", "-bowl")):
                mesh = capsule_surface(
                    name,
                    tri,
                    col,
                    n.astype(float) / 127,
                    board.view,
                    0.5,
                    wall_mm=(0.12, 0.23, 0.36)[k],
                )
                board.n.seed_mesh(ct.byref(board.view), len(mesh), mesh.ctypes.data)
        cv2.imwrite(
            str(out / f"wall{k}.png"),
            np.uint8(np.clip(rgb[:, :, ::-1], 0, 1) ** 0.455 * 255),
        )

    for k in range(3):
        detail = f.BloomDetail(
            cleft=(0, 0.28, 0.45)[k],
            dry_delay=(k - 1) * 0.5,
            release_delay=0.25 * k,
            mottle=k,
        )
        stem, x, _, z = f.flower_frame(1, 5)
        shot(
            f"cleft{k}",
            f.reproductive(1, 5, np.zeros(12), detail=detail),
            stem[-1] + z,
            5,
            -z + 0.44 * x,
        )
        for age in (16, 19.8):
            path, x, _, z = f.flower_frame(1, age)
            shot(
                f"capsule{age}-{k}",
                f.reproductive(1, age, np.zeros(12), detail=detail),
                path[-1] + z * 2,
                23,
                x + 0.2 * z,
            )
        poppy = replace(Poppy.sample(1), pleat=(0, 1, 1.5)[k])
        for light in (0.5, 1):
            shot(
                f"fold{light}-{k}",
                [(o.name, o.triangles, o.colors) for o in poppy.flower(light=light)],
                np.array([0, 0, 11]),
                105,
                (0.3, 1, -1),
            )
        centres, off, _ = soil(np.empty(0))
        for key in ("wetness", "decay"):
            detail = replace(LitterDetail(), **{key: k * 0.5})
            ids, tri, col, _ = litter(centres, off, detail=detail)
            shot(
                key + str(k),
                [("bed", tri + centres[ids, None, :], col)],
                np.array([1.64, -0.38, 0]),
                3.3,
                (0.1, 0.22, -1),
            )
        # Flat opaque receiver, single step occluder and no scattering.
        light = Image.new("RGB", (w // 4, h // 4))
        light.paste((255, 0, 0), (w // 8, 0, w // 4, h // 4))
        shadow = relight(
            Image.new("RGB", (w, h)),
            Image.new("RGBA", (w, h), (100, 100, 100, 255)),
            light,
            Image.new("L", light.size),
            source_degrees=(0.265, 0.53, 1.06)[k],
        )
        shadow.save(out / f"shadow{k}.png")
        for age in (1, 3):
            impact = foreground_rain(
                Image.new("RGB", (w, h), (60, 55, 45)),
                {0: [(w // 2, 1670, 1.0, True, 0.83)]},
                age,
                np.full((1160, w), (0.1, 0.55, 1)[k], "f"),
            )
            impact.save(out / f"film{age}-{k}.png")
    for k, det in enumerate(
        [
            f.BloomDetail(0.3, 0.5, 0.1, 0.16, 0.6),
            f.BloomDetail(),
            f.BloomDetail(1, 1.5, 0.35, 0.3, 1.2),
        ]
    ):
        parts = list(f.reproductive(1, 5, np.zeros(12), detail=det))
        stem, x, y, z = f.flower_frame(1, 5)
        shot("flower" + str(k), parts, stem[-1], 20, -z + 0.2 * x)
        shot("eye" + str(k), parts, stem[-1] + z, 5, -z + 0.44 * x)
        for blue in [True, False]:
            for t in (5, 14):
                shot(
                    ("poa" if blue else "aira") + str(t) + "-" + str(k),
                    g.grass(
                        np.random.default_rng(41),
                        blue,
                        t,
                        width_scale=0.5 + 0.5 * k,
                        fold_scale=1.5 - 0.5 * k,
                    ),
                    np.array([0, 0, 10]),
                    52,
                )
        shot(
            "pod" + str(k),
            d.silicle("d", np.zeros(3), *np.eye(3), 6 + 1.4 * k, 1),
            np.array([0, 0, 2.5]),
            14,
            (0.48, 1, -0.1),
        )
        centres, off, _ = soil(np.empty(0))
        det = [
            LitterDetail(0.5, 0, 0, 0.03, 0.1, 0.1, 0, 0, 0),
            LitterDetail(),
            LitterDetail(2, 0.5, 1, 0.18, 0.8, 0.65, 1, 2, 1),
        ][k]
        ids, tri, col, counts = litter(centres, off, detail=det)
        shot(
            "bed" + str(k),
            [("bed", tri + centres[ids, None, :], col)],
            np.array([0, 0, 0]),
            14,
            (0.1, 0.2, -1),
        )
        for label, x, y, width in [
            ("twig", -1.97, 0.14, 3.9),
            ("root", 0.76, 1.06, 2.6),
            ("leaf", 1.64, -0.38, 3.3),
        ]:
            shot(
                label + str(k),
                [("detail", tri + centres[ids, None, :], col)],
                np.array([x, y, 0]),
                width,
                (0.1, 0.22, -1),
            )
    for level in [
        DetailLevel.DISTANT,
        DetailLevel.MEDIUM,
        DetailLevel.CLOSE,
        DetailLevel.FULL,
    ]:
        mesh = MeadowPlant("pimpernel").bloom(level)
        shot(
            "neighbour" + str(int(level)),
            [("flower", mesh[:, :, :3], mesh[:, :, 6:].mean(1))],
            np.zeros(3),
            4,
            (0.1, 0.2, -1),
        )

    for k in range(3):
        p = Poppy.sample(1)
        a = [(o.name, o.triangles, o.colors) for o in p.flower(light=k * 0.5)]
        shot("poppy" + str(k), a, np.array([0, 0, 11]), 105, (0.3, 1, -1))
        shot(
            "depth" + str(k),
            d.silicle(
                "d", np.zeros(3), *np.eye(3), 6, 1, valve_depth=[0.57, 0.58, 0.75][k]
            ),
            np.array([0, 0, 2.5]),
            14,
            (1, 0.12, -0.1),
        )
        for key, values in dict(
            vein_relief=[0, 0.025, 0.08],
            edge_curl=[0, 0.13, 0.4],
            tip_taper=[0.5, 1, 1.5],
            age=[10, 25, 40],
        ).items():
            leaf = blade(
                "leaf1",
                np.zeros(3),
                0,
                10,
                3,
                0,
                1,
                False,
                1,
                2,
                **({key: values[k]} if key != "age" else {}),
            )
            shot(
                key + str(k),
                [age_leaf(leaf, values[k] if key == "age" else 10)],
                np.array([5, 0, 0.7]),
                16,
                (0.1, 1, -1),
            )
        for age in [0, 4, 7]:
            parts = []
            for sign in (-1, 1):
                name, tri, col, n, _ = coat(age, sign)
                hill, hilum = coat_pattern(
                    57, 45, sign, bands=[12, 18, 24][k], around=[20, 30, 40][k]
                )
                from waxworks.environment.pimpernel import grid

                mask = (hill * (1 - hilum)).reshape(-1)[grid(57, 45, False)].mean(1)
                parts.append((name, tri, col * (0.83 + 0.9 * mask[:, None])))
            centre = np.concatenate([p[1] for p in parts]).mean((0, 1))
            shot("coat" + str(age) + "-" + str(k), parts, centre, 5, (0.3, 0.4, -1))
    for k, scale in enumerate([0.5, 1, 1.5]):
        im = Image.new("RGB", (3840, 2160), (68, 58, 48))
        pool = np.ones((1160, 3840), "f") * 0.65
        plan = {10: [(x, 1670, 0.74, x > 1800, 1.3) for x in (900, 2400)]}
        for age in [-1, 0, 2, 5]:
            for shutter in [0.21, 0.84]:
                foreground_rain(
                    im, plan, 10 + age, pool, shutter=shutter, diameter_scale=scale
                ).save(out / f"rain{k}-{age}-{shutter}.png")
    edge = ray_edges()
    lut = bow_table()
    print("edges", edge, "peaks", (lut.argmax(0) + 0.5) * 0.025, flush=True)
    for k in range(3):
        shot(
            "bounded" + str(k),
            d.silicle(
                "d", np.zeros(3), *np.eye(3), 6, 1, valve_depth=[0.57, 0.58, 0.75][k]
            ),
            np.array([0, 0, 2.5]),
            14,
            (1, 0.12, -0.1),
        )
        x, y = np.meshgrid(np.linspace(-6, 6, 420), np.linspace(-5, 5, 360))
        depth, clay = Grassland().fracture(x / 1000, y / 1000, moisture=k * 0.5)
        a = surface(
            "bank",
            np.dstack([x, y, -1000 * depth]),
            np.array([0.25, 0.11, 0.05]) * (1 - 0.4 * clay[:, :, None]),
        )
        shot("clay" + str(k), [a], np.zeros(3), 13, (0.25, 1, -1))
        for age in [15, 18, 19.3] if k == 0 else []:
            stem, x, y, z = f.flower_frame(1, age)
            shot(
                "cap" + str(age),
                f.reproductive(1, age, np.zeros(12)),
                stem[-1] + 2 * z,
                22,
                x + 0.2 * z,
            )
        u = (np.arange(w) + 0.5) / w * 1.62 - 0.81
        v = (0.72 - (np.arange(h) + 0.5) / h) * 0.91125
        sx, sz = [(0, 0.05), (0.15, 0.1), (0.35, 0.15)][k]
        cosine = (1 - u * sx - v[:, None] * sz) / np.sqrt(
            (1 + u * u + v[:, None] ** 2) * (1 + sx * sx + sz * sz)
        )
        angle = np.degrees(np.arccos(np.clip(cosine, -1, 1)))
        bin = np.minimum((angle / 0.025).astype(int), 1999)
        rgb = np.where((angle < 45)[:, :, None], lut[bin], 0)
        cv2.imwrite(
            str(out / f"bow{k}.png"), np.uint8(255 * np.clip(rgb[:, :, ::-1], 0, 1))
        )


if __name__ == "__main__":
    main()
