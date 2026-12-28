"""Trace a shoulder transect and two diagnostic mineral meshes on the film bed."""

import ctypes as ct
import json
from time import perf_counter

import bench_take as bt
import cv2
import numpy as np
from reed_lens import resolve_depth, tone_map
from reed_runoff import fork_state
from soil_litter import river_pebble
from storm_study import StormOpening, refract_bed

OUT = bt.OUT / "review-3-10"


def shadow_control(bed, full, visible, removed, center, light):
    """Measure lost light on exposed ground in the direction away from a caster."""
    receiver = cv2.erode(
        (full == bed).astype("uint8"), np.ones((9, 9), "uint8")
    ).astype(bool)
    loss = (removed - visible).mean(axis=-1)
    y, x = np.nonzero(receiver & (loss > 0.006))
    if not len(x):
        raise AssertionError("No cast shadow on exposed soil")
    weights = loss[y, x]
    dx, dy = (
        np.average(x, weights=weights) - center[0],
        np.average(y, weights=weights) - center[1],
    )
    along = (-dx * light[0] + dy * light[1]) / np.hypot(light[0], light[1])
    return dict(
        pixels=int(len(x)),
        dx=float(dx),
        dy=float(dy),
        away=float(along),
        passed=bool(along > 20),
    )


def study(*, fine=False, adaptive=False, relight=False):
    out = OUT / ("fine" if fine else "fork")
    if adaptive:
        from reed_terrain import BankDetail

        out = bt.OUT / "review-3-14" / "fork"
    if relight:
        out = out.parent / "relight"
    out.mkdir(exist_ok=True, parents=True)
    g = bt.Grassland()
    opening = StormOpening()

    def patch(grid):
        x = grid[0, :, 0]
        return np.ascontiguousarray(
            grid[
                x.searchsorted(5) : x.searchsorted(13),
                x.searchsorted(3) : x.searchsorted(11),
            ]
        )

    def bed(state):
        if fine:
            return patch(bt.ground_samples(g, state, np.arange(2, 14, 0.0125)))
        return patch(bt.ground(g, state))

    dry = bed(None)
    damp = bed(opening)
    if adaptive:
        detail = [BankDetail(dry, g, None), BankDetail(damp, g, opening)]
    board = object.__new__(bt.Take)
    board.n = bt.native()
    V = bt.V
    lights = [(0.2, 0.9, 0.32)]
    if relight:
        lights.extend([(-0.2, -0.9, 0.32), (0.9, 0.35, 0.54)])
    rocks = []
    for x, key in [(7.87, 2), (8.57, 5)]:
        center = np.array([x, 9.0, float(g.height(x / 1000, 0.009)) * 1000 + 13 + 0.05])
        points, normals = river_pebble(16, 0.65, center, *np.eye(3))
        rocks.append((points, normals, key))
    w, h = 7680, 4320
    size = w // 2, h // 2
    records = []
    times = (0, 38) if relight else (0, 33, 34, 35, 36, 38)
    for t, index in ((t, i) for t in times for i in range(len(lights))):
        sun = V(*bt.normalize(np.array(lights[index])))
        start = perf_counter()
        axis, free, stored, fines = fork_state(g, opening, max(33, t))
        if not t:
            free, stored, fines = (np.zeros_like(free),) * 3
        grid = damp if t else dry
        rgb = np.zeros((h, w, 3), "f")
        z = np.full((h, w), 1e8, "f")
        v = bt.View(
            w,
            h,
            V(7.5, 9, 12),
            V(1, 0, 0),
            V(0, 1, 0),
            V(0, 0, -1),
            sun,
            sun,
            w * 3,
            1,
            float(t > 0),
            0,
            0,
            0,
            rgb.ctypes.data,
            z.ctypes.data,
        )
        v.focus = 12
        board.view = v
        args = (ct.byref(v), grid.shape[1], grid.shape[0], grid.ctypes.data)
        if adaptive:
            print(t, detail[int(bool(t))].draw(board.n, args, 2, view=v))
        else:
            board.n.terrain(*args)
        terrain_depth = resolve_depth(z, size)
        if relight:
            bare = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
            previous = terrain_depth
            footprints = []
        masks = []
        for pts, normals, key in rocks:
            before = z[::2, ::2].copy()
            board.draw_pebbles(pts[None], normals[None], [0.34, 0.22, 0.14], keys=[key])
            masks.append(z[::2, ::2] < before)
            if relight:
                current = resolve_depth(z, size)
                footprints.append(current < previous)
                previous = current
        image = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
        depth = resolve_depth(z, size)
        assert depth.max() < 100
        # Match the take. Shadow the receiving pigment before refraction.
        v.w, v.h, v.f = *size, v.f / 2

        def shadow(field, rocks=False):
            v.depth = field.ctypes.data
            occlusion = np.zeros_like(field)
            board.n.shadows(ct.byref(v), occlusion.ctypes.data)
            if rocks:
                caster = np.where(field < terrain_depth, field, 0).astype("f")
                board.n.rock_shadows(
                    ct.byref(v),
                    occlusion.ctypes.data,
                    caster.ctypes.data,
                    terrain_depth.ctypes.data,
                )
            return bt.shadow_filter(occlusion, 1.45)

        occlusion = shadow(depth, rocks=True)
        if relight:
            # Disjoint markers allow exact removal by restoring the original
            # receiver under each footprint before recomputing all shadows.
            assert not np.any(footprints[0] & footprints[1])
            name = f"{t}-{index}"

            def save(label, linear):
                cv2.imwrite(
                    str(out / f"{name}-{label}.png"), tone_map(linear)[:, :, ::-1]
                )

            visible = image * (1 - 0.49 * occlusion[..., None])
            save("both", visible)
            save("bare", bare * (1 - 0.49 * shadow(terrain_depth)[..., None]))
            for k, mask in enumerate(footprints):
                field = depth.copy()
                field[mask] = terrain_depth[mask]
                removed = image.copy()
                removed[mask] = bare[mask]
                removed *= 1 - 0.49 * shadow(field, rocks=True)[..., None]
                save(f"without-{k}", removed)
                y, x = np.nonzero(mask)
                metrics = shadow_control(
                    terrain_depth, depth, visible, removed, (x.mean(), y.mean()), sun
                )
                row = dict(seconds=t, light=list(sun), stone=k, **metrics)
                print(row, flush=True)
                records.append(row)
            continue
        image *= 1 - 0.49 * occlusion[..., None]
        receiver = depth == terrain_depth
        added = (occlusion - shadow(terrain_depth))[receiver]
        # Reproject the pre-displacement routing surface, including the
        # marker relief. This is a diagnostic receiver, not a fluid solver.
        yy, xx = np.indices(free.shape)
        ground = g.height(axis[xx] / 1000, axis[yy] / 1000) * 1000 + 13
        y, x = np.indices(depth.shape, dtype="f")
        u = (7.5 + (x + 0.5 - size[0] / 2) * depth / (size[0] * 3) + 48) * 4
        vmap = (9 - (y + 0.5 - size[1] / 2) * depth / (size[0] * 3) + 48) * 4

        def sample(field):
            return cv2.remap(field.astype("f"), u, vmap, cv2.INTER_LINEAR)

        water = np.minimum(
            sample(free), np.maximum(0, sample(ground + free) - (12 - depth))
        )
        pool = np.clip(water / 0.12, 0, 1)
        bent = refract_bed(image, pool)
        mix = 0.19 * pool[..., None]
        frame = tone_map(bent * (1 - mix) + mix * np.array([0.24, 0.33, 0.43], "f"))
        cv2.imwrite(str(out / f"{t}.png"), frame[:, :, ::-1])
        row = dict(
            seconds=t,
            shadow_pixels=int(np.count_nonzero(added > 0.1)),
            shadow_peak=float(added.max()),
            render_time=perf_counter() - start,
            coverage=[float((pool[m] > 0.1).mean()) for m in masks],
            fines=[float(fines[228, axis.searchsorted(i)]) for i in (6.75, 7.5)],
            retained=float(stored[228, 219]),
            free=float(free[228, 219]),
            net=float(fines.sum()),
        )
        print(row, flush=True)
        records.append(row)
    (out / "report.json").write_text(json.dumps(records, indent=2) + "\n")


def check_shadows():
    study(adaptive=True, relight=True)
    records = json.loads(
        (bt.OUT / "review-3-14" / "relight" / "report.json").read_text()
    )
    return len(records) == 12 and all(row["passed"] for row in records)


def storm():
    """Hold the old refraction correction over the next moving exposure."""
    from unittest.mock import patch

    import storm_study as s

    from waxworks.rendering.detail_transition import compare_transition

    path = OUT / "storm"
    path.mkdir(exist_ok=True, parents=True)
    original = s.refract_bed

    def capture(soil, pool):
        nonlocal correction
        result = original(soil, pool)
        correction = result - soil
        return result

    correction = None

    def sample(render, rate):
        rows = []
        previous = None
        for index in (0, 648, 744, 792, 816, 840, 863, 864, 865, 888, 911, 792):
            with patch.object(s, "refract_bed", capture):
                image = np.asarray(render(index * rate / 24, samples=144, seek=True))
            target = path / f"{index}.png"
            if index == 792 and previous is not None and len(rows) == 4:
                assert np.array_equal(cv2.imread(str(target))[:, :, ::-1], image)
            cv2.imwrite(str(target), image[:, :, ::-1])
            if index in (864, 865):
                old, prior = previous
                for f, held, a, b in [
                    (index, prior, old, image),
                    (index - 1, correction, image, old),
                ]:
                    with patch.object(s, "refract_bed", lambda soil, pool: soil + held):
                        control = np.asarray(
                            render(f * rate / 24, samples=144, seek=True)
                        )
                    err = compare_transition(
                        a[-608:], b[-608:], a[-608:], control[-608:]
                    )
                    row = dict(
                        frame=f,
                        pair=index,
                        passed=err.passes(),
                        peak=err.peak,
                        rms=err.residual,
                    )
                    rows.append(row)
                    print(row, flush=True)
            previous = image, correction
        (path / "report.json").write_text(json.dumps(rows, indent=2) + "\n")
        return all(r["passed"] for r in rows)

    approach = s.StormApproach()
    return s.run(
        True,
        True,
        approach.initial,
        "water-review",
        approach=approach,
        cluster="opening",
        charged=True,
        schedule=sample,
        uhd=True,
    )


if __name__ == "__main__":
    study()
    study(fine=True)
    raise SystemExit(not storm())
