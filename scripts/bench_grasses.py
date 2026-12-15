"""Compare two rooted vegetative grasses under the continuous take's shader."""

import ctypes as ct

import cv2
import imageio_ffmpeg as ff
import numpy as np
from bench_take import OUT, Airflow, V, View, native, normalize


def panel(renderer, air, kind, day, t):
    w, h = 960, 1080
    rgb = np.full((h, w, 3), (0.032, 0.039, 0.029), "f")
    depth = np.full((h, w), 1e8, "f")
    wind = air.grid(48 + t)
    target = np.array([0, 0, 7.7])
    front = normalize(np.array([0.18, 1.0, -0.29]))
    right = normalize(np.cross(front, [0, 0, 1]))
    sun = normalize(np.array([-0.62, -0.25, 0.64]))
    view = View(
        w,
        h,
        V(*(target - front * 54)),
        V(*right),
        V(*np.cross(right, front)),
        V(*front),
        V(*sun),
        V(*sun),
        1790,
        1,
        0.48,
        0,
        day,
        48 + t,
        rgb.ctypes.data,
        depth.ctypes.data,
        wind.ctypes.data,
        air.cells,
        (ct.c_float * 3)(*air.scales),
    )
    site = np.array([0, 0, 0, kind, 0.20, 0, 1, 0.7, 0, 0], "f")
    contacts = np.zeros(4, "f")
    renderer.meadow(ct.byref(view), 1, site.ctypes.data, contacts.ctypes.data)
    rgb = cv2.resize(rgb, (480, 540), interpolation=cv2.INTER_AREA)
    im = np.uint8(np.clip(rgb * 1.42, 0, 1) ** 0.455 * 255)
    label = "Silver hairgrass" if kind == 2 else "Annual bluegrass"
    latin = "Aira caryophyllea" if kind == 2 else "Poa annua"
    cv2.putText(
        im,
        label,
        (22, 32),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.66,
        (235, 233, 213),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(
        im,
        latin,
        (22, 54),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (185, 202, 165),
        1,
        cv2.LINE_AA,
    )
    return im


if __name__ == "__main__":
    renderer = native()
    air = Airflow(981)
    writer = ff.write_frames(
        str(OUT / "grass-study.mp4"),
        (960, 540),
        fps=24,
        quality=9,
        macro_block_size=1,
        output_params=["-movflags", "+faststart"],
    )
    writer.send(None)
    try:
        for i in range(288):
            day = np.interp(i, [0, 96, 192, 252, 287], [1, 12, 46, 110, 110])
            frame = np.hstack([panel(renderer, air, k, day, i / 24) for k in (2, 3)])
            writer.send(frame.tobytes())
            if i in (62, 145, 265):
                cv2.imwrite(str(OUT / f"grass-{i}.jpg"), frame[:, :, ::-1])
    finally:
        writer.close()
