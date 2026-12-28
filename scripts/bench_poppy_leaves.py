"""Compare the first and later California poppy leaves at equal relative size."""

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bench_poppies import OUT, Study, caption, pack

from waxworks.environment.california_poppy import GREEN, divided_leaf
from waxworks.environment.pimpernel import ramp


def main():
    out = OUT / "poppies"
    out.mkdir(exist_ok=True)
    s = Study()
    writer = ff.write_frames(
        str(out / "leaves.mp4"), (1152, 648), fps=24, quality=9, macro_block_size=1
    )
    writer.send(None)
    try:
        for i in range(168):
            m = 0.18 + 0.82 * ramp(i, 0, 145)
            row = []
            for pairs, label in [(1, "First true leaf"), (4, "Later rosette leaf")]:
                s.view_at(np.array([0, 45, 19]), 120, 1.32, 576 / 648)
                s.draw(
                    *pack(divided_leaf(np.zeros(3), np.pi / 2, 100, GREEN, pairs, m)),
                    0.42,
                )
                row.append(caption(s.image(576, 648), label))
            frame = np.hstack(row)
            if i == 151:
                cv2.imwrite(str(out / "leaves.png"), frame[:, :, ::-1])
            writer.send(frame.tobytes())
    finally:
        writer.close()


if __name__ == "__main__":
    main()
