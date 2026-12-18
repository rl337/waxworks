"""Compare complete production seconds against a prior hybrid watcher run.

Use identical shot selections and shutter levels. Never treat a storm's
'Finished' line as its total runtime. The previous worker rendered the
storm before starting the encoder timer. Report only comparable measured
intervals. CPU/GPU queues overlap and cannot be added for wall time.
"""

import ast
import hashlib
import json
import re
import statistics
from pathlib import Path

import cv2
import numpy as np


def baseline(reference, seconds):
    from reed_exposure import DIRECTORY

    if not re.fullmatch(r"[0-9a-f]{16}", reference):
        raise ValueError("Expected a motion digest")
    folder = DIRECTORY / reference
    request = json.loads((folder / "review-request.json").read_text())
    job = request["request"]["id"]
    if not re.fullmatch(r"\d{8}-\d{6}-[0-9a-f]{8}", job) or not request[
        "sha256"
    ].startswith(reference):
        raise ValueError("Invalid reference manifest")
    if list(seconds) != [
        s for c in request["clips"] for s in range(c["start"], c["start"] + 10)
    ]:
        raise ValueError("Expected original review ranges")
    return folder, request


def timings(log):
    records = {}
    batches = []
    for line in log.splitlines():
        if line.startswith("{'device':"):
            batches.append(ast.literal_eval(line))
        match = re.fullmatch(r"Finished .*take-(\d{3})\.mp4 ([0-9.]+)", line)
        if match:
            second = int(match[1])
            records[second] = (float(match[2]), batches if second < 38 else [])
            if second < 38:
                batches = []
    return records


def compare_clip(first, second):
    """Compare decoded delivery pixels. These measurements include H.264."""
    a, b = cv2.VideoCapture(str(first)), cv2.VideoCapture(str(second))
    changed = total = peak = 0
    try:
        for cap in (a, b):
            if not cap.isOpened() or cap.get(cv2.CAP_PROP_FPS) != 24:
                raise ValueError("Invalid review rate")
        for i in range(240):
            x, y = a.read()[1], b.read()[1]
            if any(v is None or v.shape != (2160, 3840, 3) for v in (x, y)):
                raise ValueError(f"Invalid review frame {i}")
            if np.array_equal(x, y):
                continue
            diff = cv2.absdiff(x, y)
            changed += 1
            total += int(diff.sum())
            peak = max(peak, int(diff.max()))
        if a.read()[0] or b.read()[0]:
            raise ValueError("Extra frames")
    finally:
        a.release()
        b.release()
    return dict(
        frames=240,
        changed_frames=changed,
        peak=peak,
        mean=total / (240 * 3840 * 2160 * 3),
    )


def compare(reference, seconds, folder):
    old, manifest = baseline(reference, seconds)
    if old == folder:
        raise ValueError("Reference must be a different render")
    job = manifest["request"]["id"]
    before = timings((Path("build/ci/metal/results") / f"{job}.log").read_text())
    levels = json.loads((folder / "levels.json").read_text())
    if levels != json.loads((old / "levels.json").read_text()):
        raise ValueError("Exposure plan changed")
    changes = [
        name
        for name, digest in manifest["sources"].items()
        if not Path(name).exists()
        or hashlib.sha256(Path(name).read_bytes()).hexdigest() != digest
    ]
    rows = []
    for c in manifest["clips"]:
        start = c["start"]
        indices = range(start, start + 10)
        runs = [
            json.loads((folder / f"metrics-{s:03d}.json").read_text()) for s in indices
        ]
        row = dict(
            scene=c["scene"],
            samples=sum(r["samples"] for r in runs),
            elapsed=sum(r["elapsed"] for r in runs),
        )
        if row["samples"] != c["samples"]:
            raise ValueError("Shutter count changed")
        pairs = [before[s] for s in indices]
        if start < 38:
            for label, groups in (
                ("before", [b for _, g in pairs for b in g]),
                ("after", [b for r in runs for b in r["cuda"]]),
            ):
                if sum(b["batch_size"] for b in groups) != row["samples"]:
                    raise ValueError("Missing storm work")
                row[label] = sum(b["job_seconds"] for b in groups)
                row[label + "_compile"] = sum(b["compile_seconds"] for b in groups)
            row["metric"] = "CUDA job seconds including transfer"
        else:
            row["metric"] = "render and encode seconds"
            row["before"] = sum(t for t, _ in pairs)
            row["after"] = row["elapsed"]
        by_count = {}
        for r in runs:
            for _, n, elapsed in r.get("frame_times", []):
                by_count.setdefault(n, []).append(elapsed)
        row["by_shutter_samples"] = {
            n: dict(frames=len(t), median=statistics.median(t), seconds=sum(t))
            for n, t in sorted(by_count.items())
        }
        row["slowest_second"] = start + max(
            range(len(runs)), key=lambda i: runs[i]["elapsed"]
        )
        row["speedup"] = row["before"] / row["after"]
        row["decoded"] = compare_clip(old / c["review"], folder / c["review"])
        print("Review", row, flush=True)
        rows.append(row)
        path = folder / "comparison.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(
            json.dumps(
                dict(
                    reference=reference,
                    source_changes=changes,
                    clips=rows,
                    complete=len(rows) == len(manifest["clips"]),
                ),
                indent=2,
            )
        )
        tmp.replace(path)
