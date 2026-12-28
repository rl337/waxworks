"""Native UHD storm checkpoints through the film's wide camera handoff."""

import cv2
import numpy as np
import storm_study as storm
from reed_film_review import SIZE, bt

OUT = bt.OUT / "review-3-27"
FRAMES = (
    911,
    396,
    397,
    398,
    564,
    565,
    566,
    720,
    721,
    722,
    723,
    792,
    840,
    863,
    864,
    865,
    888,
    910,
)


def review(render, rate):
    OUT.mkdir(parents=True, exist_ok=True)
    for f in FRAMES:
        file = OUT / f"sky{f}.png"
        image = np.asarray(render(f * rate / 24, samples=144, seek=True))
        assert image.shape == (2160, 3840, 3)
        assert cv2.imwrite(str(file), image[:, :, ::-1])
        print(f, flush=True)


def composite():
    def sky(f):
        return cv2.imread(str(OUT / f"sky{f}.png"))[:, :, ::-1]

    take = bt.Take(plate_factory=lambda: [sky(911)], size=SIZE, ss=2)
    for f in (865, 888, 910, 911, 912, 913):
        im = take.composite_wide(sky(f), f / 24) if f < 912 else take.frame(f / 24)
        assert cv2.imwrite(str(OUT / f"wide{f}.png"), im[:, :, ::-1])


def impacts():
    """Isolate a single wet impact from the production drop plan."""
    from unittest.mock import patch

    foreground = storm.foreground_rain
    selected = []

    def isolate(frame, plan, index, pool, air=None):
        if not selected:
            choices = [
                (row[2], f, row)
                for f in range(720, 724)
                for row in plan.get(f, [])
                if row[3] and 120 < row[0] < 3720 and row[1] < 2090
            ]
            _, hit, drop = max(choices)
            selected.append((hit, drop))
        hit, drop = selected[0]
        result = foreground(frame.copy(), plan, index, pool, air)
        without = dict(plan)
        without[hit] = [row for row in plan[hit] if row != drop]
        control = foreground(frame.copy(), without, index, pool, air)
        delta = cv2.absdiff(np.asarray(result), np.asarray(control)).max(2)
        x, y = drop[:2]
        print(hit, index, x, y, (delta > 4).sum(), delta.max(), flush=True)
        assert cv2.imwrite(
            str(OUT / f"impact{index}.png"),
            np.asarray(result)[y - 150 : y + 60, x - 120 : x + 120, ::-1],
        )
        return result

    def sample(render, rate):
        def at(f):
            render(f * rate / 24, samples=432, seek=True)

        at(719)
        hit = selected[0][0]
        for f in range(hit - 1, hit + 5):
            at(f)

    approach = storm.StormApproach()
    with patch.object(storm, "foreground_rain", isolate):
        storm.run(
            True,
            True,
            approach.initial,
            "impact-review",
            approach=approach,
            cluster="opening",
            charged=True,
            schedule=sample,
            uhd=True,
        )


def moon_frames():
    """Bound the visible lunar disc before terrain and plant occlusion."""
    opening = bt.StormOpening()
    for frame in range(38 * 24, 92 * 24):
        t = frame / 24
        _, _, tilt, yaw, f = bt.camera(t)
        front = np.array([0, np.cos(tilt), -np.sin(tilt)]) @ bt.rotation(yaw)
        right = bt.normalize(np.cross(front, [0, 0, 1]))
        up = np.cross(right, front)
        moon = -np.array(opening.solar.direction(opening.initial, bt.clock(t) * 86400))
        z = moon @ front
        if z < 0.45 or moon[2] < -0.011:
            continue
        x, y = moon @ right / z, moon @ up / z
        if abs(x) < 0.5 / f + 0.011 and abs(y) < 0.28125 / f + 0.011:
            yield frame


def lunar_review():
    from functools import partial

    from reed_exposure import expose, load_plan

    from waxworks.environment.draba_temporal import DrabaLeaves

    take = bt.Take(
        plate_factory=lambda: [cv2.imread(str(OUT / "sky911.png"))[:, :, ::-1]],
        size=SIZE,
        ss=2,
    )
    blades = DrabaLeaves()
    take.temporal_leaves = partial(blades.generate, blades.transform.evaluate)
    levels = load_plan()
    candidates = list(moon_frames())
    if not candidates:
        return
    for f in range(min(candidates) - 1, max(candidates) + 2):
        im = expose(take.frame, f, levels[f])
        assert cv2.imwrite(str(OUT / f"moon{f}.png"), im[:, :, ::-1])


if __name__ == "__main__":
    approach = storm.StormApproach()
    storm.run(
        True,
        True,
        approach.initial,
        "weather-review",
        approach=approach,
        cluster="opening",
        charged=True,
        schedule=review,
        uhd=True,
    )
    composite()
    lunar_review()
    impacts()
