"""Two adjacent UHD frames, first shutter time each. Replay through native coverage."""

import time

import numpy as np
from reed_exposure import DELIVERY, detect, wings
from reed_production import Cycle

from waxworks.di import ProjectConfigs, TimelineRenderer, build_injector
from waxworks.environment.bumblebee import pitch
from waxworks.rendering.resident import ResidentGeometry


class Capture:
    def __init__(self):
        self.parts = []
        self.poses = []
        self.output = None
        self.errors = 0

    def begin(self, i):
        self.index = i
        self.offset = 0
        if self.output is None:
            self.poses.append([])

    def record(self, points, param):
        if self.output is not None:
            return
        k = len(self.poses[-1])
        if self.index == 0:
            self.parts.append(points.copy())
        elif k >= len(self.parts) or not np.array_equal(points, self.parts[k]):
            raise ValueError("Geometry changed between samples")
        self.poses[-1].append(param)

    def plant(self, points, base, air):
        self.record(points, np.r_[base, np.zeros(19), np.array(air), 53.0])

    def bee(self, bee, index, pose, rotation, origin):
        source = bee.body[index]
        pivot = np.zeros(3)
        angle = 0
        if source.name.startswith("abdomen"):
            pivot = [-2.5, 0, 5.1]
            angle = -pose.curl
        elif source.name.startswith("head"):
            pivot = [2.48, 0, 4.99]
            angle = pose.nod
        self.record(
            source.triangles,
            np.r_[
                pivot,
                pitch(angle).ravel(),
                bee.instance.parameters["length_m"] / 16,
                rotation.ravel(),
                origin,
                0.0,
            ],
        )

    def resolve(self, xyz):
        if self.output is None:
            return xyz
        n = xyz.size // 3
        result = self.output[self.index, self.offset : self.offset + n].reshape(
            xyz.shape
        )
        self.offset += n
        self.errors += np.count_nonzero(result != xyz.astype("f"))
        return result


def trial(frame):
    levels = detect()
    frames = [frame, frame + 1]
    cycle = Cycle(levels, frames, None)
    scene = cycle.take if frame < 3072 else cycle.patch
    cap = Capture()
    scene.resident = cap

    def render(i):
        cap.begin(i)
        f = frames[i]
        t = DELIVERY.times(f, levels[f])[0]
        if f < 3072:
            return scene.frame(t)
        wings(scene, levels[f])
        return scene.render(t - 128)

    start = time.perf_counter()
    ref = [render(i) for i in range(2)]
    print("Capture", frame, time.perf_counter() - start, len(cap.parts), flush=True)
    graph = build_injector().inject(ProjectConfigs).injector("reed-bed")
    if not cap.parts or np.array_equal(*cap.poses):
        raise ValueError("No changing poses")
    cap.output = graph.inject(ResidentGeometry).transform(
        graph.inject(TimelineRenderer).spark_host, cap.parts, cap.poses
    )
    for i in range(2):
        delta = np.abs(ref[i].astype("i2") - render(i))
        if cap.offset != cap.output.shape[1]:
            raise ValueError("Incomplete replay")
        print(
            "Replay",
            frames[i],
            "peak",
            delta.max(),
            "pixels",
            np.count_nonzero(delta.max(axis=2)),
            "cumulative coordinate errors",
            cap.errors,
            flush=True,
        )
        if delta.max():
            raise ValueError("Resident geometry changed pixels")
    if cap.errors:
        raise ValueError("Resident geometry changed native coordinates")
