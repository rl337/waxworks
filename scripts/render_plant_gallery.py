"""Bounded studio portraits using the Reed Bed native triangle pass."""

import json
import sys
from pathlib import Path

import numpy as np
from bench_poppies import Study
from PIL import Image

from waxworks.environment.plant_exhibit import meadow
from waxworks.models.exhibition import controls


def portrait(studio, xyz, rgb, focus, path, view):
    low, high = focus.min(axis=(0, 1)), focus.max(axis=(0, 1))
    span = max(np.linalg.norm(high - low) * view.padding, 1.0)
    studio.view_at((low + high) * 0.5, span, np.deg2rad(view.elevation))
    studio.rgb[:] = view.background
    light = np.asarray(view.sun) / np.linalg.norm(view.sun)
    studio.view.sun[:] = light
    studio.view.solar[:] = light
    if view.azimuth:
        angle = np.deg2rad(view.azimuth)
        c, s = np.cos(angle), np.sin(angle)
        centre = (low + high) * 0.5
        xyz = (xyz - centre) @ np.array(
            [[c, s, 0], [-s, c, 0], [0, 0, 1]], "f"
        ) + centre
    studio.draw(xyz, rgb, 0.38)
    Image.fromarray(studio.image(720, 720)).save(path, quality=92, subsampling=0)
    return round(float(span), 2)


def render(folder, selection):
    studio = Study()
    frames = {}
    for plant in meadow():
        if plant.species not in selection:
            continue
        (axis,) = controls(plant.__exhibit__.study)
        for day in axis["samples"]:
            specimen = plant.specimen(day)
            for detail in {v.detail for v in plant.cameras(day)}:
                parts = specimen.parts(detail=detail)
                xyz = np.concatenate([o[1] for o in parts]).astype("f")
                rgb = np.concatenate([o[2] for o in parts]).astype("f")
                for view in plant.cameras(day):
                    if view.detail != detail:
                        continue
                    focus = organ_bounds(plant, parts, day) if view.organ else xyz
                    key = f"{plant.species}-{day}-{view.key}"
                    frames[key] = portrait(
                        studio, xyz, rgb, focus, folder / f"{key}.jpg", view
                    )
    (folder / "spans.json").write_text(json.dumps(frames))


def organ_bounds(plant, parts, day):
    shoot = [
        o[1]
        for o in parts
        if o[0].startswith(plant.focus) and not o[0].endswith(("pedicel", "seeds"))
    ]
    # Fallen corollas and valves still render, but the focus stays on
    # the attached fruit. Track the first poppy cup through pod set.
    if plant.species == "poppy" and shoot:
        centre = shoot[0].mean(axis=(0, 1)) + [
            0,
            0,
            28 if day >= 153 else 12,
        ]
        shoot = [np.array([[centre - [22, 22, 22], centre + [22, 22, 22]]])]
    elif day >= 153:
        shoot = [tri for tri in shoot if tri[..., 2].mean() > 10]
    return np.concatenate(shoot)


if __name__ == "__main__":
    render(Path(sys.argv[1]), sys.argv[2:])
