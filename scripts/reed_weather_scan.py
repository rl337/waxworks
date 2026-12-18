"""Check opening geometry and locate motion outliers in the encoded draft."""

import cv2
import numpy as np
from reed_draft import segment

from waxworks.environment.storm import StormOpening, opening_flashes


def scan():
    opening = StormOpening()
    events = opening_flashes()
    previous = None
    rows = []
    for second in range(opening.duration):
        stream = cv2.VideoCapture(str(segment(second)))
        for i in range(24):
            frame = second * 24 + i
            ok, image = stream.read()
            if not ok:
                raise ValueError(frame)
            small = cv2.resize(image, (480, 270), interpolation=cv2.INTER_AREA)
            change = 0 if previous is None else cv2.absdiff(previous, small).mean()
            previous = small
            x, y, z = opening.solar.direction(
                opening.initial, frame / 24 * opening.rate
            )
            # Lower bound for dot(sun, [u,1,v]) over the entire CUDA view.
            bound = y - 0.81 * abs(x) - 0.72 * 0.91125 * abs(z)
            flash = any(e.frame <= frame <= e.frame + 11 for e in events)
            rows.append(
                (
                    frame,
                    float(change),
                    flash,
                    bound,
                    float(np.mean(small.min(2) >= 253)),
                )
            )
        stream.release()
    print("minimum sun dot", min(r[3] for r in rows))
    for flash in (True, False):
        subset = [r for r in rows if r[2] == flash]
        print("motion", sorted(subset, key=lambda r: r[1])[-3:])
        print("white", max(subset, key=lambda r: r[4]))


if __name__ == "__main__":
    scan()
