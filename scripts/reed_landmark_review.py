"""Compare opposing solar azimuths with and without the landmark shadow."""

from unittest.mock import patch

import bench_bee_sequence as bee
import cv2
import numpy as np
from reed_film_review import SIZE, bt
from reed_return import Return

OUT = bt.OUT / "review-3-27"


def pairs(name, owner, draw, light):
    bounds = owner.rock_bounds
    centers = []
    for key in ("film", "reverse"):
        with light(key):
            for state in ("on", "off"):
                owner.rock_bounds = bounds if state == "on" else (bt.V(), bt.V())
                im = draw()
                assert cv2.imwrite(
                    str(OUT / f"{name}-{key}-{state}.png"), im[:, :, ::-1]
                )
                if state == "on":
                    shaded = im
                else:
                    diff = cv2.subtract(im, shaded).max(2)
                    y, x = np.nonzero(diff > 4)
                    assert len(x)
                    centers.append((x.mean(), y.mean()))
                    print(
                        name,
                        key,
                        len(x),
                        round(x.mean()),
                        round(y.mean()),
                        diff.max(),
                        flush=True,
                    )
        owner.rock_bounds = bounds
    assert np.linalg.norm(np.subtract(*centers)) > 100, "Check for a fixed shadow"


def closing():
    scene = Return(size=tuple(x * 2 for x in SIZE))

    def light(key):
        return patch.object(
            bee,
            "VISIT_KEY",
            bee.VISIT_KEY * ([-1, -1, 1] if key == "reverse" else [1, 1, 1]),
        )

    pairs("dry", scene.landing, lambda: scene.shot(5327 / 24 - 198), light)


def approach():
    scene = bt.Take(
        plate_factory=lambda: [cv2.imread(str(OUT / "sky911.png"))[:, :, ::-1]],
        size=SIZE,
        ss=2,
    )
    original = scene.illumination

    def light(key):
        def illuminate(t, raw):
            day, sun = original(t, raw)
            return day, sun * ([-1, -1, 1] if key == "reverse" else [1, 1, 1])

        return patch.object(scene, "illumination", illuminate)

    pairs("wet", scene, lambda: scene.frame(43), light)
    assert cv2.imwrite(str(OUT / "wet44.png"), scene.frame(44)[:, :, ::-1])


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    closing()
    approach()
