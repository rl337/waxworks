"""Check site selection and the seasonal transition to standing dry stems."""

import cv2
import numpy as np
from bench_poppies import OUT, Study, caption, pack
from poppy_stand import stand

from waxworks.environment.grassland import Grassland
from waxworks.environment.plant_age import Plant


def main():
    out = OUT / "poppies"
    out.mkdir(exist_ok=True)
    land = Grassland()
    roots, _ = stand(lambda x, y: land.height(x / 1000, y / 1000) * 1000)
    x, y = np.meshgrid(np.linspace(-0.9, 2.9, 570), np.linspace(3.1, 0.085, 452))
    soil = land.fertility(x, y)[..., None]
    field = np.uint8((1 - soil) * [149, 116, 82] + soil * [15, 63, 50])
    planted = field.copy()
    for x, y, _ in roots:
        cv2.circle(
            planted,
            (round((x + 900) * 0.15), round((3100 - y) * 0.15)),
            2,
            (255, 166, 20),
            -1,
            cv2.LINE_AA,
        )

    def label(frame, text):
        return caption(
            cv2.copyMakeBorder(
                frame, 0, 46, 0, 0, cv2.BORDER_CONSTANT, value=(22, 38, 32)
            ),
            text,
        )

    pair = np.hstack(
        [
            label(field, "Soil fertility    tan = lean    green = rich"),
            label(planted, "California poppy sites"),
        ]
    )
    cv2.imwrite(str(out / "fertility.png"), pair[:, :, ::-1])
    s = Study()
    p = Plant("poppy", 0)

    def still(age):
        s.view_at(np.array([0, 0, 98]), 290, 0.42)
        s.draw(*pack(p.at(age).parts()), 0.38)
        return label(s.image(390, 390), f"Day {age}")

    strip = np.vstack(
        [
            np.hstack([still(age) for age in ages])
            for ages in [(32, 98, 137), (154, 165, 180)]
        ]
    )
    cv2.imwrite(str(out / "poppy-ages.png"), strip[:, :, ::-1])


if __name__ == "__main__":
    main()
