"""Low-priority Reed Bed preview work on the existing production watcher."""

import hashlib
import json
import os
import shlex
import subprocess
import time
import uuid
from pathlib import Path

from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace

ROOT = repo_root()
QUEUE = ROOT / "build/ci/metal"
CACHE = ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/preview")
ENABLED = QUEUE / "preview.enabled"
PREFIX = "zz-preview-"

# Keep stdin open after the exact upload. A disconnect or a cancelled job
# terminates only the new worker process group. Its EXIT trap removes its files.
LEASE = r"""
import os,select,signal,subprocess,sys,tempfile,time
with tempfile.TemporaryFile() as src:
    remaining=int(sys.argv[1])
    while remaining:
        chunk=os.read(0,min(remaining,65536))
        if not chunk: sys.exit(125)
        src.write(chunk)
        remaining-=len(chunk)
    src.seek(0)
    proc=subprocess.Popen(["bash","-c",sys.argv[2]],stdin=src,start_new_session=True)
    try:
        while proc.poll() is None:
            if select.select([0],[],[],.1)[0]:
                sys.exit(125)
        sys.exit(proc.returncode)
    finally:
        if proc.poll() is None:
            try:
                os.killpg(proc.pid,signal.SIGTERM)
                try: proc.wait(timeout=.75)
                except subprocess.TimeoutExpired: pass
                try: os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                proc.wait()
            except ProcessLookupError: pass
"""


def leased_worker(worker, length):
    # GNU timeout normally creates a separate process group.
    worker = worker.replace("timeout ", "timeout --foreground ")
    return "exec " + shlex.join(["python3", "-c", LEASE, str(length), worker])


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix("." + uuid.uuid4().hex + ".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n")
    tmp.replace(path)


def enqueue():
    if not ENABLED.exists() or any((QUEUE / "pending").glob(PREFIX + "*.json")):
        return
    ident = PREFIX + uuid.uuid4().hex
    atomic(
        QUEUE / "pending" / (ident + ".json"),
        dict(
            id=ident,
            task="idle-preview",
            args=[],
            timeout_seconds=604800,
        ),
    )


class Priority:
    current = None
    checked = 0
    stopped = False

    def is_set(self):
        if self.current and time.monotonic() - self.checked >= 1:
            self.checked = time.monotonic()
            try:
                self.stopped = not self.current()
            except (ValueError, OSError):
                self.stopped = True
        if self.stopped:
            return True
        return not ENABLED.exists() or any(
            not p.name.startswith(PREFIX) for p in (QUEUE / "pending").glob("*.json")
        )


def fingerprint():
    from reed_draft import ROOT as quality
    from reed_draft import STORM_PLATE
    from reed_exposure import PLAN

    digest = hashlib.sha256(b"reed-preview-v1-856x480")
    paths = [PLAN, quality / STORM_PLATE]
    from waxworks.di import build_injector
    from waxworks.production.manager import ProductionManager

    manager = build_injector().inject(ProductionManager)
    project = manager.source("reed-bed")
    build = manager.build_path("reed-bed")
    for base in (ROOT / "src/waxworks", ROOT / "scripts", project):
        paths.extend(
            sorted(
                p
                for p in Path(base).rglob("*")
                if p.suffix in {".py", ".c", ".cu", ".h", ".cuh", ".json", ".metal"}
                and p.is_file()
            )
        )
    for path in paths:
        if path.is_relative_to(build):
            name = "$build/" + path.relative_to(build).as_posix()
        elif path.is_relative_to(project):
            name = "$project/" + path.relative_to(project).as_posix()
        else:
            name = path.relative_to(ROOT).as_posix()
        digest.update(name.encode() + b"\0")
        data = path.read_bytes()
        if path.name == "production.json":
            metadata = json.loads(data)
            metadata.pop("active", None)
            metadata.pop("status", None)
            data = json.dumps(metadata, sort_keys=True).encode()
        digest.update(hashlib.sha256(data).digest())
    return digest.hexdigest()


TIERS = {480: 856, 1080: 1920}


def tier_folder(key, height):
    return CACHE / key / f"{height}p"


def schedule(ready, levels):
    """Never start a higher tier while a lower tier has a gap."""
    clock = set(range(len(levels) // 24))
    for height in TIERS:
        missing = clock - ready[height]
        if missing:
            return height, choose(missing, levels, height)
    return None, []


def choose(missing, levels, height=480):
    """Schedule complete seconds without crossing a production boundary."""
    first = min(missing)
    end = next(s for s in (38, 128, 198, 222, 228) if s > first)
    seconds = []
    samples = 0
    for s in range(first, min(first + 8, end)):
        cost = sum(1 << x for x in levels[24 * s : 24 * (s + 1)])
        if s not in missing or samples + cost > (384 if height == 480 else 192):
            break
        samples += cost
        seconds.append(s)
    return seconds


def cached(folder):
    found = set()
    for path in folder.glob("take-*.json"):
        try:
            row = json.loads(path.read_text())
            second = row["second"]
            if (
                type(second) is not int
                or not 0 <= second < 228
                or path.stem != f"take-{second:03d}"
            ):
                continue
            if folder.name in ("480p", "1080p") and row.get("height") != int(
                folder.name[:-1]
            ):
                continue
            if len(row["frames"]) != 24:
                continue
            if (
                hashlib.sha256(path.with_suffix(".mp4").read_bytes()).hexdigest()
                == row["sha256"]
            ):
                found.add(second)
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return found


def publish(folder, seconds, result, priority, height=480):
    import cv2

    source, stats = result
    for s in seconds:
        if priority.is_set():
            return
        clip = source / ("trial.mp4" if len(seconds) == 1 else f"take-{s:03d}.mp4")
        cap = cv2.VideoCapture(str(clip))
        try:
            if cap.get(5) != 24:
                raise ValueError("Unexpected preview frame rate")
            for _ in range(24):
                ok, img = cap.read()
                if not ok or img.shape != (height, TIERS[height], 3):
                    raise ValueError("Incomplete preview")
            if cap.read()[0]:
                raise ValueError("Extra preview frame")
        finally:
            cap.release()
        rows = [r for r in stats["rows"] if r["frame"] // 24 == s]
        if [r["frame"] for r in rows] != list(range(24 * s, 24 * s + 24)):
            raise ValueError("Preview order mismatch")
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / f"take-{s:03d}.mp4"
        tmp = dest.with_suffix(".part")
        data = clip.read_bytes()
        tmp.write_bytes(data)
        tmp.replace(dest)
        atomic(
            dest.with_suffix(".json"),
            dict(
                second=s,
                height=height,
                frames=[r["sha"] for r in rows],
                sha256=hashlib.sha256(data).hexdigest(),
            ),
        )


def playback(folder, start=0):
    """Remux the contiguous ready range without encoding or touching delivery."""
    import imageio_ffmpeg as ff

    available = cached(folder)
    end = start
    while end in available:
        end += 1
    if end == start:
        raise ValueError(f"No cached preview at second {start}")
    out = folder / f"preview-{start:03d}-{end:03d}.mp4"
    playlist = folder / f"{uuid.uuid4().hex}.ffconcat"
    tmp = playlist.with_suffix(".mp4")
    try:
        playlist.write_text(
            "".join(f"file take-{s:03d}.mp4\n" for s in range(start, end))
        )
        subprocess.run(
            [
                ff.get_ffmpeg_exe(),
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-i",
                str(playlist),
                "-c",
                "copy",
                "-movflags",
                "+faststart",
                str(tmp),
            ],
            check=True,
        )
        if ff.count_frames_and_secs(str(tmp))[0] != 24 * (end - start):
            raise ValueError("Preview duration mismatch")
        tmp.replace(out)
    finally:
        playlist.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)
    return out


def inspect_frame(folder, index, height):
    """Decode from the start of the one-second clip for exact frame selection."""
    import cv2

    second, offset = divmod(index, 24)
    if second not in cached(folder):
        raise ValueError(f"Frame {index} is not cached at {height}p")
    cap = cv2.VideoCapture(str(folder / f"take-{second:03d}.mp4"))
    try:
        for _ in range(offset + 1):
            ok, img = cap.read()
            if not ok or img.shape != (height, TIERS[height], 3):
                raise ValueError("Cannot decode preview frame")
    finally:
        cap.release()
    out = folder / f"frame-{index:06d}-{height}p.png"
    if not cv2.imwrite(str(out), img):
        raise OSError(out)
    return out


class ReedPreview:
    def status(self, phase, **kw):
        atomic(
            CACHE / "status.json",
            dict(
                phase=phase, updated=time.time(), key=self.key, counts=self.counts, **kw
            ),
        )

    def next_height(self):
        from reed_exposure import load_plan

        self.key = fingerprint()
        ready = {h: cached(tier_folder(self.key, h)) for h in TIERS}
        self.counts = {f"{h}p": len(ready[h]) * 24 for h in TIERS}
        self.height, self.seconds = schedule(ready, load_plan())
        self.status("ready" if self.seconds else "complete")
        return self.height

    def render_batch(self, priority):
        from reed_spark import run

        height, seconds = self.height, self.seconds
        folder = tier_folder(self.key, height)
        def update(**progress):
            self.status("rendering", height=height, seconds=seconds, **progress)

        update(stage="starting")
        try:
            result = run(seconds, preview=True, preview_height=height, idle=priority, notify=update)
            if not priority.is_set() and fingerprint() == self.key:
                publish(folder, seconds, result, priority, height)
                self.counts[f"{height}p"] = 24 * len(cached(folder))
                self.status("cached", height=height)
        except Exception as exc:
            self.status("backoff", error=str(exc)[-400:])
            raise
        finally:
            if priority.is_set():
                self.status("yielded" if ENABLED.exists() else "paused")


def work():
    from preview_queue import run_batch

    priority = Priority()

    def wait(seconds):
        until = time.monotonic() + seconds
        while time.monotonic() < until and not priority.is_set():
            time.sleep(0.1)

    try:
        wait(2)
        if not priority.is_set() and not run_batch(ROOT, QUEUE, priority, atomic):
            wait(10)
    except Exception as exc:
        if not priority.is_set():
            print("Idle preview deferred", exc, flush=True)
            wait(60)
            raise
    finally:
        enqueue()


if __name__ == "__main__":
    os.chdir(ROOT)
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "op", choices=("work", "enable", "pause", "status", "frame", "playback")
    )
    parser.add_argument("index", type=int, nargs="?", default=0)
    parser.add_argument("--height", type=int, choices=tuple(TIERS), default=480)
    args = parser.parse_args()
    op = args.op
    if op in ("playback", "frame"):
        folder = tier_folder(fingerprint(), args.height)
        print(
            playback(folder, args.index)
            if op == "playback"
            else inspect_frame(folder, args.index, args.height)
        )
        raise SystemExit(0)
    if op == "work":
        work()
    elif op == "enable":
        ENABLED.parent.mkdir(parents=True, exist_ok=True)
        ENABLED.touch()
        if not any((QUEUE / "running").glob(PREFIX + "*.json")):
            enqueue()
    elif op == "pause":
        ENABLED.unlink(missing_ok=True)
    elif op == "status":
        if (QUEUE / "preview-state.json").exists():
            print((QUEUE / "preview-state.json").read_text())
        print("enabled" if ENABLED.exists() else "paused")
        if (CACHE / "status.json").exists():
            print((CACHE / "status.json").read_text())
