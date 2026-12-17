"""Decode the draft in presentation order, including every segment boundary."""


import cv2
import numpy as np
from reed_exposure import proxies, segment

from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

OUT = ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/take/continuity-4")


def scan():
    OUT.mkdir(parents=True, exist_ok=True)
    frames = np.lib.format.open_memmap(
        OUT / "frames.npy", mode="w+", dtype=np.uint8, shape=(5472, 90, 160, 3)
    )
    scores = []
    prev = None
    for s in range(228):
        for j, rgb in enumerate(proxies(segment(s))):
            i = 24 * s + j
            im = cv2.resize(rgb, (320, 180), interpolation=cv2.INTER_AREA)
            frames[i] = cv2.resize(im, (160, 90), interpolation=cv2.INTER_AREA)
            if prev is not None:
                diff = cv2.absdiff(prev, im)
                local = diff.reshape(18, 10, 32, 10, 3).mean((1, 3, 4))
                scores.append(
                    (
                        i,
                        diff.mean(),
                        local.max(),
                        abs(im.mean() - prev.mean()),
                        np.mean(diff.max(2) > 48),
                    )
                )
            prev = im
        if s % 10 == 0:
            print(s, flush=True)
    a = np.array(scores)
    m = a[:, 1]
    typical = np.median(
        np.lib.stride_tricks.sliding_window_view(np.pad(m, 8, mode="wrap"), 17), axis=1
    )
    np.savetxt(
        OUT / "edges.csv",
        np.column_stack((a, m / (1 + typical))),
        delimiter=",",
        header="frame,mean,patch,brightness,area48,relative",
        fmt="%.6f",
    )
    print("loop", cv2.absdiff(frames[-1], frames[0]).mean())


if __name__ == "__main__":
    scan()
