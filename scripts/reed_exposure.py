"""Plan bounded exposures from the instantaneous 4K Reed Bed draft."""

import json
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

import cv2
import numpy as np
from reed_draft import ROOT, SIZE, STORM_PLATE, segment

from waxworks.rendering.macro_lens import AdaptiveShutter, MotionBlur
from waxworks.rendering.viewport_motion import ViewportMotion

DIRECTORY = ROOT.parent / "motion"
PLAN = DIRECTORY / "exposure.json"
POLICY = AdaptiveShutter(3, MotionBlur(3, 144))
JOINS = (0, 29 * 24, 38 * 24, 128 * 24, 198 * 24)


def proxies(path):
    cap = cv2.VideoCapture(str(path))
    try:
        if cap.get(cv2.CAP_PROP_FPS) != 24:
            raise ValueError(f"Expected 24 fps in {path}")
        for _ in range(24):
            ok, img = cap.read()
            if not ok or img.shape != (2160, 3840, 3):
                raise ValueError(f"Incomplete UHD proxy {path}")
            yield cv2.cvtColor(
                cv2.resize(img, (640, 360), interpolation=cv2.INTER_AREA),
                cv2.COLOR_BGR2RGB,
            )
        if cap.read()[0]:
            raise ValueError(f"Extra frames in {path}")
    finally:
        cap.release()


def levels(edges):
    # Edge i spans centres i and i+1. Pin the first pose of each new renderer.
    return [
        0 if i in JOINS else max(a, b)
        for i, (a, b) in enumerate(zip([0, *edges], [*edges, 0]))
    ]


def signature(path):
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return [info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def detect(path=PLAN, source=segment, decode=proxies, force=False):
    """Reuse unchanged intervals and remeasure both edges of replaced seconds."""
    metric = ViewportMotion()
    version = sha256(Path(__file__).read_bytes())
    for name in ("viewport_motion.py", "macro_lens.py"):
        version.update(
            (
                Path(__file__).resolve().parents[1] / "src/waxworks/rendering" / name
            ).read_bytes()
        )
    stamps = [signature(source(s)) for s in range(228)]
    cached = {}
    if not force and path.exists():
        try:
            cached = json.loads(path.read_text())
            if (
                cached["version"] != version.hexdigest()
                or len(cached["stamps"]) != 228
                or len(cached["edges"]) != 5471
            ):
                cached = {}
        except (ValueError, KeyError, TypeError):
            cached = {}
    dirty = {
        s
        for s, stamp in enumerate(stamps)
        if not cached or cached["stamps"][s] != stamp
    }
    edges = cached.get("edges", [None] * 5471)
    hashes = cached.get("proxies", {})
    previous = None
    for s in range(228):
        left = s in dirty or s - 1 in dirty
        right = s + 1 in dirty
        if not left and not right:
            continue
        file = source(s)
        if s in dirty:
            hashes.pop(str(s), None)
            if stamps[s]:
                hashes[str(s)] = sha256(file.read_bytes()).hexdigest()
        frames = decode(file) if stamps[s] else [None] * 24
        for i, curr in enumerate(frames):
            f = s * 24 + i
            if f and (s in dirty or (i == 0 and left)):
                if f in JOINS:
                    edges[f - 1] = 0
                elif previous is None or curr is None:
                    edges[f - 1] = None
                else:
                    speed = metric.measure(previous, curr, SIZE)
                    edges[f - 1] = (
                        None
                        if speed is None
                        else metric.select(speed, POLICY).subdivisions
                    )
            previous = curr
    values = levels([POLICY.limit.subdivisions if e is None else e for e in edges])
    missing = [i for i, stamp in enumerate(stamps) if stamp is None]
    if dirty or cached.get("levels") != values:
        data = dict(
            version=version.hexdigest(),
            stamps=stamps,
            edges=edges,
            fps=24,
            angle=POLICY.limit.angle,
            levels=values,
            missing=missing,
            untracked=edges.count(None),
            proxies=hashes,
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile("w", dir=path.parent, delete=False) as tmp:
            json.dump(data, tmp)
        Path(tmp.name).replace(path)
    print(
        "Motion scan",
        len(dirty),
        "changed seconds",
        len(missing),
        "missing",
        np.bincount(values),
        flush=True,
    )
    return values


if __name__ == "__main__":
    detect(force=True)


def load_plan(path=PLAN):
    data = json.loads(path.read_text())
    values = data["levels"]
    if (
        data["fps"] != 24
        or data["angle"] != 144
        or len(values) != 228 * 24
        or any(type(v) is not int or not 0 <= v <= 3 for v in values)
        or any(values[f] for f in JOINS)
    ):
        raise ValueError("Invalid Reed Bed shutter plan")
    return values


def wings(scene, level):
    scene.motion_fps = 24
    scene.wing_blur = MotionBlur(4 - level, 360 * 24 / 169.35)


def integrate(images, count):
    """Accumulate decoded board values one at a time, also for paired CUDA jobs."""
    linear = (np.arange(256, dtype="f") / 255) ** (1 / 0.455)
    total = None
    n = 0
    for image in images:
        n += 1
        if count == 1:
            result = np.asarray(image)
        elif np.asarray(image).dtype.kind == "f":
            if total is None:
                total = np.array(image, dtype="f", copy=True)
            else:
                total += image
        elif total is None:
            total = linear[np.asarray(image)]
        else:
            total += linear[np.asarray(image)]
    if n != count:
        raise ValueError("Incomplete shutter")
    if count == 1:
        return result
    if np.asarray(image).dtype.kind == "f":
        return total / count
    return np.rint(255 * np.clip(total / count, 0, 1) ** 0.455).astype("uint8")


@dataclass(frozen=True)
class ExposureClock:
    """Map an output index to absolute scene seconds without accumulating render steps."""

    output_fps: int = 24
    shutter_angle: float = 144

    def times(self, index, level):
        if (
            type(index) is not int
            or index < 0
            or type(self.output_fps) is not int
            or self.output_fps <= 0
        ):
            raise ValueError("Expected nonnegative frame and positive output rate")
        return MotionBlur(level, self.shutter_angle).times(
            index / self.output_fps, self.output_fps
        )

    def expose(self, render, index, level):
        times = self.times(index, level)
        return integrate((render(t) for t in times), len(times))


DELIVERY = ExposureClock()
expose = DELIVERY.expose


def review_ranges(seconds):
    """Return isolated ten-second selections without making extra full-film exports."""
    from itertools import groupby

    for _, group in groupby(
        enumerate(sorted(set(seconds))), lambda item: item[1] - item[0]
    ):
        run = tuple(s for _, s in group)
        if len(run) == 10:
            yield run


def _sections(seconds, stop, *, folder, values, session_size, reviews=()):
    from reed_draft import encode, join
    from reed_production import with_cycle

    for start, end in [(0, 38), (38, 128), (128, 198), (198, 228)]:
        todo = [s for s in seconds if start <= s < end]
        if not todo or stop.is_set():
            continue

        def deliver(cycle):
            for s in todo:
                if stop.is_set():
                    return
                frames = range(s * 24, (s + 1) * 24)
                frame_times = []

                def rendered():
                    from reed_samples import ordered_frames

                    for f, image, seconds_per_frame in ordered_frames(cycle, frames):
                        if reviews:
                            frame_times.append((f, 1 << values[f], seconds_per_frame))
                        yield image

                started = perf_counter()
                images = cycle.storm_frames(frames) if s < 38 else rendered()
                encode(s, images, path=folder / segment(s).name)
                elapsed = perf_counter() - started
                if reviews:
                    stats = getattr(cycle, "stats", {})
                    data = dict(
                        elapsed=elapsed,
                        frame_times=frame_times,
                        samples=sum(1 << values[f] for f in frames),
                        cuda=stats.get("cuda_batches", []) if s < 38 else [],
                    )
                    (folder / f"metrics-{s:03d}.json").write_text(json.dumps(data))
                for last, run in reviews:
                    if s == last:
                        join(run, f"review-{run[0]:03d}-4k", folder=folder)

        with_cycle(values, [s * 24 for s in todo], deliver, session_size=session_size)


def motion(seconds, *, hybrid=False):
    """Render selected 4K seconds or resume the full cycle with one immutable plan."""
    from functools import partial

    from reed_draft import join, still, weather

    from waxworks.production.parallel import parallel_delivery

    values = detect()
    if not (ROOT / STORM_PLATE).exists():
        weather([911], still)
    digest = sha256(bytes(values))
    for pattern in (
        "scripts/*.py",
        "scripts/*.c*",
        "scripts/strand_raster.h",
        "scripts/growth_raster.h",
        "src/waxworks/rendering/strand_sampling.py",
        "src/waxworks/rendering/temporal*.py",
        "src/waxworks/environment/*.py",
        "src/waxworks/models/detail.py",
        "src/waxworks/rendering/macro_lens.py",
        "src/waxworks/rendering/macro_surface.py",
        "src/waxworks/rendering/dielectric.py",
    ):
        for path in sorted(Path.cwd().glob(pattern)):
            digest.update(path.read_bytes())
    digest.update((ROOT / STORM_PLATE).read_bytes())
    if hybrid:
        digest.update(b"hybrid-session-8-v1")
    folder = DIRECTORY / digest.hexdigest()[:16]
    folder.mkdir(exist_ok=True)
    print("Motion output", folder, flush=True)
    (folder / "levels.json").write_text(json.dumps(values))

    def output(s):
        return folder / segment(s).name

    todo = [s for s in range(228) if s in seconds and not output(s).exists()]
    # Rebuild a missing review even when only some seconds need rendering.
    # Only one worker owns the last missing second in a section.
    reviews = []
    for run in review_ranges(seconds):
        if any(run[0] < edge <= run[-1] for edge in (38, 128, 198)):
            continue
        missing = [s for s in run if s in todo]
        if missing:
            reviews.append((missing[-1], run))
        else:
            join(run, f"review-{run[0]:03d}-4k", folder=folder)
    worker = partial(
        _sections,
        folder=folder,
        values=tuple(values),
        session_size=8 if hybrid else 2,
        reviews=reviews,
    )
    # The closing blend needs a fresh opening image. Keep it on the sole
    # SparkStation owner so the CPU worker never starts another GPU job.
    local = [s for s in todo if hybrid and 38 <= s < 198]
    parallel_delivery(worker, local, [s for s in todo if s not in local])
    if all(output(s).exists() for s in range(228)):
        join(range(228), "reed-bed-motion-4k", folder=folder)
    return folder
