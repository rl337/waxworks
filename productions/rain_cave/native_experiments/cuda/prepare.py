import io
import json
import runpy
from pathlib import Path

import numpy as np
import resvg_py
from PIL import Image

root = Path(__file__).resolve().parents[4]
p = root / "build/scenes/rain_cave"
pattern = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "native/sampling.py")
)["optical_pattern"]


def unit(v):
    return v / np.linalg.norm(v)


def cameras():
    frames = json.loads((p / "camera.json").read_text())
    for sample in pattern(128):
        index = (8 - 1 / 96 + sample["time"] / 48) * 24
        a = int(index)
        u = index - a

        def blend(key):
            return (1 - u) * np.asarray(frames[a][key]) + u * np.asarray(
                frames[a + 1][key]
            )

        eye = blend("eye")
        fw = unit(blend("target") - eye)
        rt = unit(np.cross(fw, [0, 0, 1]))
        up = np.cross(rt, fw)
        dx, dy = sample["disk"]
        offset = (
            (rt * dx + up * dy) * blend("lens") * 0.0005 / blend("aperture_f_number")
        )
        focus = 1 / (
            (1 - u) / frames[a]["focus_distance_m"]
            + u / frames[a + 1]["focus_distance_m"]
        )
        yield [*eye, *fw, *rt, *up, *offset, blend("lens"), focus, *sample["pixel"]]


def read(n, k):
    return np.fromfile(p / (n + ".bin"), "<f4").reshape(-1, k)


m = json.loads((p / "optical-scene.json").read_text())
t = read("optical-triangles", 4)[: 7 * m["triangle_count"]].reshape(-1, 7, 4)
v = read("positions", 9).reshape(-1, 3, 3)
k = read("materials", 12)[:, 2]
c = json.loads((p / "camera.json").read_text())[192]
print(c)
b = v.mean(1)
r = np.linalg.norm(v - b[:, None], axis=2).max(1)
mask = (
    ((k == 7) | (k == 8) | ((k == 0) & (b[:, 2] < 0.15)))
    & (np.abs(b[:, 0] + 1.12) < 0.47 * (b[:, 1] + 1.6) + 2 * r + 0.1)
    & (b[:, 1] + r > -0.3)
)
print(mask.sum())
with open("data", "wb") as f:
    np.array([len(t), mask.sum()], "<i4").tofile(f)
    np.asarray(list(cameras()), "<f4").tofile(f)
    read("optical-nodes", 4)[m["label_base"] : m["label_base"] + 90].tofile(f)
    im = Image.open(
        io.BytesIO(resvg_py.svg_to_bytes(svg_path=str(p / "label-atlas.svg")))
    ).convert("RGB")
    np.asarray(im)[::-1].tofile(f)
    t.tofile(f)
    np.column_stack([v[mask].reshape(-1, 9), read("colours", 9)[mask, :3]]).tofile(f)
