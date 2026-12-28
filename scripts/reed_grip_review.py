"""Measure paired terminal ring centres against posed petals in millimetres."""

import json

import numpy as np
from bee_route import Route, clock
from reed_landing_review import OUT

from waxworks.environment import pimpernel_fruit as f


def clearance(points, faces):
    """Unsigned nearest distance including triangle edges."""
    a, b, c = faces.transpose(1, 0, 2)
    normal = np.cross(b - a, c - a)
    length = np.linalg.norm(normal, axis=1)
    normal /= np.maximum(length[:, None], 1e-20)
    values = []
    for p in points:
        inside = length > 1e-12
        best = np.full(len(faces), np.inf)
        for start, end in ((a, b), (b, c), (c, a)):
            edge = end - start
            diff = p - start
            inside &= (np.cross(edge, diff) * normal).sum(1) >= 0
            u = (diff * edge).sum(1) / np.maximum((edge * edge).sum(1), 1e-20)
            best = np.minimum(
                best, np.linalg.norm(diff - edge * u.clip(0, 1)[:, None], axis=1)
            )
        values.append(
            float(np.where(inside, abs(((p - a) * normal).sum(1)), best).min())
        )
    return values


def review():
    from reed_pollination_review import plates

    route = Route(density=2)
    rows = []
    views = []
    OUT.mkdir(parents=True, exist_ok=True)
    for i in (119, 120, 123, 126, 127):
        t = i / 24
        pose, r, o = route.worker(t, t * 169.35 % 1)
        flower = [
            (p.name, p.triangles * 1000, p.colors) for p in route.first.flower(clock(t))
        ]
        petals = np.concatenate([tri for name, tri, _ in flower if "-lobe" in name])
        legs = [
            p
            for p in route.bee.mesh(pose, include_wings=False)
            if "claw" in p.name or "tarsus" in p.name
        ]
        # Eight terminal vertices, one per quad of the last tube band.
        tips = (
            np.array(
                [p.triangles[-16::2, 2].mean(0) for p in legs if "claw" in p.name]
            ).reshape(6, 2, 3)
            * 1000
            @ r
            + o
        )
        gaps = np.array(clearance(tips.reshape(-1, 3), petals)).reshape(6, 2)
        print(i, gaps.round(4).tolist(), flush=True)
        rows.append(dict(frame=i, gaps_mm=gaps.tolist()))
        if i in (120, 126):
            leg = [
                (p.name, p.triangles * 1000 @ r + o, p.colors)
                for p in legs
                if p.name.startswith("fore-1/")
                and ("claw" in p.name or "tarsus" in p.name)
            ]
            assert len(leg) == 7
            views.append(
                (
                    str(i),
                    -r[1] + 0.85 * r[2],
                    1.5,
                    tips[0].mean(0),
                    flower + leg,
                    r[2],
                    r[2] - 0.4 * r[1],
                )
            )
    (OUT / "gaps.json").write_text(json.dumps(rows, indent=2) + "\n")
    stem, x, y, z = f.flower_frame(1, f.ABSCISSION)
    for dt in (0, 0.3):
        parts = list(f.reproductive(1, f.ABSCISSION + dt, np.zeros(12)))
        views.append(
            (
                f"shed-{dt}",
                x + 0.3 * z,
                19,
                stem[-1] + 1.5 * z,
                parts,
                y,
                0.2 * z - 0.8 * x + 0.4 * y,
            )
        )
    stem, x, y, z = f.flower_frame(1, 5)
    views.append(
        (
            "grazing",
            z + 0.7 * x,
            6,
            stem[-1] + z,
            list(f.reproductive(1, 5, np.zeros(12))),
            y,
            0.14 * z - x + 0.3 * y,
        )
    )
    plates(OUT / "grip", views, (0, None, 1000))


if __name__ == "__main__":
    review()
