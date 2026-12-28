"""Paired UHD checks for the film push and the seed focus transition."""

import bench_take as bt
import cv2

from waxworks.rendering.detail_transition import compare_transition


def review():
    out = bt.OUT / "review-3-14" / "tilt"
    out.mkdir(parents=True, exist_ok=True)
    take = bt.Take(
        plate_factory=lambda: [
            cv2.imread(str(bt.OUT / "review-3-10" / "storm" / "911.png"))[:, :, ::-1]
        ],
        size=(3840, 2160),
        ss=2,
    )

    def render(t, selector=None):
        take.bank_selector = selector
        im = take.frame(t)
        if selector is None:
            cv2.imwrite(str(out / f"{t:.3f}.png"), im[:, :, ::-1])
            print(t, take.bank_cells, take.view.focus, take.view.pupil, flush=True)
        return im, bt.View.from_buffer_copy(take.view)

    passed = True
    for t in [45.5, 45.25, 45, 44.75, 44.5, 44, 46]:
        u = t + 1 / 24
        a, va = render(t)
        b, vb = render(u)
        for x, y, target, held in [(a, b, u, va), (b, a, t, vb)]:
            c, _ = render(target, held)
            error = compare_transition(x, y, x, c)
            passed &= error.passes()
            print(target, error, error.passes(), flush=True)
    for t in [38, 40.4, 54]:
        render(t)
    return passed


if __name__ == "__main__":
    raise SystemExit(not review())
