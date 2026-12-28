"""Native frame samples and draft coverage for the Reed Bed shot decisions."""

import sys
from time import perf_counter

import bench_take as bt
import cv2
import numpy as np
from reed_draft import SIZE, segment

OUT = bt.OUT / "review-3-16"
GROUPS = {
    "joins": [126 + i / 24 for i in (12, 13, 14, 19, 20, 21, 22, 46, 47)],
    "release": [
        212.5,
        212 + 14 / 24,
        212 + 15 / 24,
        212 + 16 / 24,
        213,
        214,
        215,
        216,
        217,
    ],
    "tilt": [38, 39, 40.4, 41, 42, 43, 44, 44.5, 45],
    "ground": [45.5, 47, 50, 57, 60, 65, 70],
    "field": [74, 81, 88, 92, 103, 113, 117, 121],
    "visit": [128, 132.9583333333, 133, 133.041666667, 135, 148, 171, 192, 197.9583333],
    "return": [198, 202, 209, 212, 217.5833333, 217.625, 218, 220, 221.9583333],
}


def render(group):
    out = OUT / group
    out.mkdir(exist_ok=True, parents=True)
    if group in ("ground", "field", "tilt", "joins"):
        from functools import partial

        from waxworks.environment.draba_temporal import DrabaLeaves

        board = bt.Take(
            plate_factory=lambda: [
                cv2.imread(str(bt.OUT / "review-3-10" / "storm" / "911.png"))[
                    :, :, ::-1
                ]
            ],
            size=SIZE,
            ss=2,
        )
        blades = DrabaLeaves()
        board.temporal_leaves = partial(blades.generate, blades.transform.evaluate)
        if group == "joins":
            from reed_production import Approach, visit_board

            board.approach = Approach(board, visit_board(SIZE))
        draw = board.frame
    else:
        from reed_production import Cycle

        frames = [round(t * 24) for t in GROUPS[group]]
        board = Cycle([0] * 5472, frames, None)

        def draw(t):
            return board.frame(round(t * 24))

    for t in GROUPS[group]:
        start = perf_counter()
        im = draw(round(t * 24) / 24)
        assert im.shape == (2160, 3840, 3)
        assert cv2.imwrite(str(out / f"{round(t * 24)}.png"), im[:, :, ::-1])
        print(group, t, perf_counter() - start, flush=True)


def overview():
    for start in range(0, 228, 24):
        cells = []
        for t in range(start, min(start + 24, 228)):
            cap = cv2.VideoCapture(str(segment(t)))
            assert (
                cap.get(cv2.CAP_PROP_FRAME_COUNT) == 24
                and cap.get(cv2.CAP_PROP_FPS) == 24
            )
            ok, im = cap.read()
            cap.release()
            assert ok and im.shape == (2160, 3840, 3)
            small = cv2.resize(im, (240, 135), interpolation=cv2.INTER_AREA)
            cv2.putText(small, str(t), (5, 19), 0, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
            cells.append(small)
        assert cv2.imwrite(
            str(OUT / f"draft-{start}.jpg"),
            np.vstack([np.hstack(cells[i : i + 4]) for i in range(0, len(cells), 4)]),
        )
        print(start, flush=True)


def changes():
    """Report adjacent-frame mean absolute channel differences before compression."""
    paths = {
        round(t * 24): OUT / group / f"{round(t * 24)}.png"
        for group, times in GROUPS.items()
        for t in times
    }
    for frame in sorted(paths):
        if frame - 1 in paths:
            a, b = (cv2.imread(str(paths[i])) for i in (frame - 1, frame))
            if a is None or b is None:
                raise FileNotFoundError(f"Render both frames ending at {frame}")
            print(frame - 1, frame, round(float(cv2.absdiff(a, b).mean()), 3))


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    for group in sys.argv[1:]:
        if group == "draft":
            overview()
        elif group == "changes":
            changes()
        else:
            render(group)
