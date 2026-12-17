"""Isolate visible contributions against the Reed Bed UHD review plates."""

from functools import partial
from unittest.mock import patch

import cv2
from reed_film_review import OUT, SIZE, bt

from waxworks.environment.draba_temporal import DrabaLeaves


def compare(group, t, name, image):
    frame = round(t * 24)
    base = cv2.imread(str(OUT / group / f"{frame}.png"))
    if base is None:
        raise FileNotFoundError(f"Render {group} first")
    diff = cv2.absdiff(base, image[:, :, ::-1]).max(2)
    print(name, frame, int((diff > 4).sum()), int(diff.max()), flush=True)
    path = OUT / "controls"
    path.mkdir(exist_ok=True)
    assert cv2.imwrite(str(path / f"{name}-{frame}.png"), diff)


def closing():
    from reed_return import Return

    board = Return(size=tuple(x * 2 for x in SIZE))
    t = 5327 / 24
    with patch.object(board, "draw_plants", return_value=None):
        compare("return", t, "straw", board.shot(t - 198))
    with patch("reed_return.draw_landmark"):
        compare("return", t, "stone", board.shot(t - 198))


def meadow():
    board = bt.Take(
        plate_factory=lambda: [
            cv2.imread(str(OUT.parent / "review-3-10/storm/911.png"))[:, :, ::-1]
        ],
        size=SIZE,
        ss=2,
    )
    blades = DrabaLeaves()
    board.temporal_leaves = partial(blades.generate, blades.transform.evaluate)
    for kind, name in ((2, "aira"), (3, "poa")):
        mask = board.sites[:, 3] == kind
        start = board.sites[mask, 5].copy()
        board.sites[mask, 5] = 1e6
        for t in (88, 103, 117, 121):
            compare("field", t, name, board.frame(t))
        board.sites[mask, 5] = start


if __name__ == "__main__":
    closing()
    meadow()
