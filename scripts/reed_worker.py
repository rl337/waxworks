"""Execute the same UHD exposure schedule and encoder on either host."""

import hashlib
import json
import os
import shutil
import subprocess
import threading
import time
from itertools import groupby
from pathlib import Path


def disk_stats(folder):
    """Filesystem capacity in bytes, not the size of this cache directory."""
    try:
        usage = shutil.disk_usage(folder)
    except OSError:
        return None
    return dict(used_bytes=usage.used, free_bytes=usage.free, total_bytes=usage.total,
                sampled_at=int(time.time()))


def spark_disks():
    """Measure the worker scratch volume and any enabled compiled-kernel cache."""
    disks = {"spark_work": disk_stats(".")}
    cache = os.environ.get("WW_PREVIEW_CACHE")
    if cache:
        disks["spark_cache"] = disk_stats(cache)
    return disks


class Heartbeat:
    """Signal liveness independently of frame duration. Only the render thread increments completed."""

    def __init__(self):
        self.completed = 0
        self.stop = threading.Event()

    def send(self, phase):
        # Keep diagnostics separate from the checksummed binary stream.
        disks = json.dumps(spark_disks(), separators=(",", ":"))
        os.write(2, f"\nWW-DISK {disks}\nWW-REED {phase} {self.completed}\n".encode())

    def run(self):
        while not self.stop.wait(60):
            self.send("rendering")


def render(frames, folder, *, local_cuda, references=None, shutter_workers=None, preview=False, preview_height=480, heartbeat=None, archive=False):
    """Keep geometry, motion integration and encoding in a single process.

    Only the volumes use CUDA. The production native CPU routines still
    resolve fur, vegetation and camera effects. A Mac reference retains the
    lossless frames in memory just long enough for the comparison upload.
    The Spark worker never publishes trial images to the delivery cache.

    A single with_cycle context owns terrain, plant sites and native workers
    across all requested seconds. Only absolute times and camera state
    vary. Each encoder closes before the next seek. A failed segment
    unwinds the same context and leaves no successful transport envelope.
    Segment elapsed time includes guard checks, frame hashing, optional
    reference comparisons and encoding. Frame time excludes those costs.
    Never count the one-off prepared time twice when comparing sessions.
    """
    start = time.perf_counter()
    from reed_draft import encode
    from reed_exposure import load_plan
    from reed_production import with_cycle

    levels = load_plan()
    rows = []
    dimensions = {480: (856, 480), 1080: (1920, 1080), 2160: (3840, 2160)}[preview_height]
    encoding = dict(size=dimensions) if preview else {}

    def excerpt(cycle, frames, target):
        # Each excerpt gets an independent encoder, including non-adjacent
        # seeks. Retain just one second of storm buffers at a time.
        began = time.perf_counter()
        # Old non-resident weather studies still use display plates.
        scene_linear = archive and (getattr(cycle, "hdr_sky", False) or 41 <= frames[0] // 24 < 222)
        if archive:
            for name in ("take", "patch", "closing"):
                board = getattr(cycle, name, None)
                if board is not None:
                    board.linear_output = scene_linear
            approach = getattr(getattr(cycle, "take", None), "approach", None)
            if approach is not None:
                approach.patch.linear_output = scene_linear
        storm = None
        if frames[0] < 38 * 24:
            t = time.perf_counter()
            storm = cycle.storm_frames(frames)
            batch = time.perf_counter() - t

        def check():
            guard = getattr(getattr(cycle, "weather", None), "guard", None)
            if guard:
                guard()
            else:
                subprocess.run(["bash", "guard"], check=True)

        def rendered():
            from reed_samples import ordered_frames

            if storm is None:
                yield from ordered_frames(
                    cycle, frames, guard=check if local_cuda else None
                )
            else:
                for i, f in enumerate(frames):
                    if local_cuda:
                        check()
                    yield f, storm[i], batch / len(frames)

        def images():
            for f, image, elapsed in rendered():
                if archive:
                    import numpy as np
                    from reed_lens import tone_map

                    if scene_linear != (image.dtype.kind == "f"):
                        raise ValueError("Unexpected shutter colour representation")
                    rgb = image if scene_linear else (image.astype("f") / 255) ** (1 / 0.455)
                    half = rgb.astype("<f2")
                    if not np.isfinite(half).all():
                        raise ValueError("Invalid half float frame")
                    with (folder / "pixels").open("ab") as stream:
                        half.tofile(stream)
                    if scene_linear:
                        image = tone_map(half.astype("f"))
                rows.append(
                    dict(
                        frame=f,
                        seconds=elapsed,
                        sha=hashlib.sha256(image.tobytes()).hexdigest(),
                        samples=1 << levels[f],
                        growth_passes=cycle.stats.get("growth_passes", [])
                        if storm is None
                        else [],
                    )
                )
                if archive:
                    rows[-1]["source"] = "scene-linear" if scene_linear else "sdr-derived"
                    rows[-1]["pixel_hash"] = hashlib.sha256(half.tobytes()).hexdigest()
                if references is not None:
                    references[f] = image
                ref = folder / f"ref-{f}.png"
                if local_cuda and ref.exists():
                    import numpy as np
                    from PIL import Image

                    diff = np.abs(
                        np.asarray(Image.open(ref).convert("RGB"), dtype="i2") - image
                    )
                    rows[-1].update(
                        changed=int(np.count_nonzero(diff.max(axis=2))),
                        peak=int(diff.max()),
                        mean=float(diff.mean()),
                    )
                if heartbeat is not None:
                    heartbeat.completed += 1
                yield image

        encode(frames[0] // 24, images(), path=target, expected=len(frames), **encoding)
        return dict(
            second=frames[0] // 24,
            count=len(frames),
            elapsed=time.perf_counter() - began,
            cuda_batches=getattr(cycle, "stats", {}).get("cuda_batches", [])
            if storm is not None
            else [],
        )

    def deliver(cycle):
        prepared = time.perf_counter() - start
        clips = []
        for second, group in groupby(frames, key=lambda f: f // 24):
            target = folder / f"take-{second:03d}.mp4"
            clips.append(excerpt(cycle, list(group), target))
        return dict(
            segments=clips,
            prepared=prepared,
            shutter_workers=getattr(cycle, "shutter_workers", shutter_workers),
            elapsed=time.perf_counter() - start,
            rows=rows,
            inputs=cycle.inputs,
        )

    options = {} if shutter_workers is None else {"workers": shutter_workers}
    if preview:
        options['output_size'] = dimensions
        if archive and local_cuda and (min(frames) < 41*24 or max(frames) >= 222*24):
            options["hdr_sky"] = True
    return with_cycle(levels, frames, deliver, session_size=8, local_cuda=local_cuda, **options)


if __name__ == "__main__":
    frames = json.loads(Path("frames.json").read_text())
    heartbeat = Heartbeat()
    heartbeat.send("preparing")
    threading.Thread(target=heartbeat.run, daemon=True).start()
    if Path("profile").exists():
        from reed_draft import encode
        from reed_profile import profile

        stats, image = profile(frames[0], json.loads(Path("profile").read_text()))
        encode(frames[0] // 24, [image], path=Path("clip.mp4"), expected=1)
        report = {"rows": [stats]}
    elif Path("temporal").exists():
        from reed_draft import encode
        from reed_temporal import compare

        stats, image = compare(frames[0], "cuda")
        encode(frames[0] // 24, [image], path=Path("clip.mp4"), expected=1)
        report = {"rows": [stats]}
    else:
        option = Path("shutter-workers")
        count = int(option.read_text()) if option.exists() else None
        heights = [h for h in (480, 1080, 2160) if Path(f"preview-{h}").exists()]
        if len(heights) > 1:
            raise ValueError("Conflicting preview sizes")
        report = render(
            frames, Path("."), local_cuda=True, shutter_workers=count,
            heartbeat=heartbeat, archive=Path("archive").exists(), preview=bool(heights), preview_height=heights[0] if heights else 480,
        )
        # The transport hashes one envelope. Concatenate only for transport,
        # then split by the recorded byte lengths before playback.
        with Path("clip.mp4").open("wb") as output:
            for part in report["segments"]:
                path = Path(f"take-{part['second']:03d}.mp4")
                part["bytes"] = path.stat().st_size
                with path.open("rb") as source:
                    shutil.copyfileobj(source, output)
    report["disks"] = spark_disks()
    Path("stats").write_text(json.dumps(report) + "\n")
    heartbeat.stop.set()
    heartbeat.completed = len(frames)
    heartbeat.send("returning")
