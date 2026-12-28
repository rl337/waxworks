"""Check first touchdown with the shot clock and per-sample detail controls."""

import json
from time import perf_counter
from unittest.mock import patch

import bench_take as bt
import cv2
from reed_exposure import expose, load_plan, wings
from reed_production import VISITS, visit_board

from waxworks.environment import meadow_macro
from waxworks.rendering.detail_transition import compare_transition
from waxworks.rendering.macro_surface import SurfaceFootprint

OUT = bt.OUT / "review-3-9"


class Counts:
    def __init__(self):
        self.faces = self.payload = 0

    def record(self, name, start, faces, payload, *args):
        self.faces += faces
        self.payload += payload


def sequence():
    out = OUT / "sequence"
    out.mkdir(parents=True, exist_ok=True)
    board = visit_board((960, 540))
    plan = load_plan()
    project = meadow_macro.footprint_for
    records = []

    def render(i, held=None):
        started = perf_counter()
        level = plan[VISITS + i]
        wings(board, level)
        board.object_costs = counts = Counts()
        trace = []

        def measure(points, eye, view, samples):
            fp = project(points, eye, view, samples)
            key = getattr(view, "organ_name", "")
            if key.startswith("bud1-") or "pollen" in key or "eye" in key:
                index = len(trace)
                trace.append((key, float(fp.density)))
                if held is not None:
                    assert held[index][0] == key
                    return SurfaceFootprint(held[index][1])
            return fp

        with patch.object(meadow_macro, "footprint_for", measure):
            board.body_cache = {}
            try:
                image = expose(lambda t: board.render(t - 128), VISITS + i, level)
            finally:
                board.body_cache = None
        assert trace and (held is None or len(trace) == len(held))
        if held is None:
            cv2.imwrite(str(out / f"{i}.png"), image[:, :, ::-1])
            row = dict(
                frame=i,
                level=level,
                seconds=perf_counter() - started,
                faces=counts.faces,
                payload=counts.payload,
                queries=len(trace),
            )
            records.append(row)
            print(row, flush=True)
        return image, trace

    previous = None
    for i in range(119, 128):
        image, trace = render(i)
        if previous and i in (120, 125, 126):
            old, prior = previous
            for a, b, frame, hold in [
                (old, image, i, prior),
                (image, old, i - 1, trace),
            ]:
                control, _ = render(frame, hold)
                error = compare_transition(a, b, a, control)
                row = dict(
                    target=frame,
                    pair=i,
                    passed=error.passes(),
                    peak=error.peak,
                    rms=error.residual,
                )
                records.append(row)
                print(row, flush=True)
        previous = image, trace
        (out / "report.json").write_text(json.dumps(records, indent=2) + "\n")
    return all(r.get("passed", True) for r in records)


if __name__ == "__main__":
    raise SystemExit(not sequence())
