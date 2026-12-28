"""Low-priority Reed Bed preview work on the existing production watcher."""

import hashlib
import json
import os
import shlex
import subprocess
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "build/ci/metal"
CACHE = ROOT / "build/productions/reed-bed/preview"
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

    def blocks_preview(self, path):
        if path.name.startswith(PREFIX):
            return False
        if os.environ.get("WAXWORKS_SLOT_JOB"):
            try:
                return json.loads(path.read_text())["task"] not in ("preflight", "tissue-comparison", "storage-cleanup", "reference-push", "reference-verify", "reference-cleanup")
            except (OSError, ValueError, KeyError, TypeError):
                pass
        return True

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
            self.blocks_preview(p) for p in (QUEUE / "pending").glob("*.json")
        )


def _render_input(path):
    """Keep the render contract in the key, independent of queue policy."""
    if path == ROOT / "scripts/preview_queue.py":
        return None
    data = path.read_bytes()
    if path == ROOT / "scripts/reed_idle.py":
        # This file also dispatches the renderer. Keep render_shared, tier
        # dimensions and unknown future code. Only omit queue bookkeeping.
        import ast

        tree = ast.parse(data)
        policy = {"Priority", "ReedPreview", "enqueue", "work", "schedule", "choose"}
        tree.body = [
            node for node in tree.body
            if not (isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in policy)
        ]
        return ast.dump(tree, include_attributes=False).encode()
    return data


def fingerprint():
    from reed_draft import ROOT as quality
    from reed_draft import STORM_PLATE
    from reed_exposure import PLAN

    digest = hashlib.sha256(b"reed-preview-v1-856x480")
    paths = [PLAN, quality / STORM_PLATE]
    project = ROOT / "local-assets/productions/reed_bed"
    from reed_inputs import render_sources

    paths.extend(sorted(render_sources(ROOT)))
    paths.extend(sorted(
        p for p in project.rglob("*")
        if p.suffix in {".py", ".c", ".cu", ".h", ".cuh", ".json", ".metal"}
        and p.is_file()
    ))
    for path in paths:
        data = _render_input(path.absolute())
        if data is None:
            continue
        digest.update(str(path.absolute().relative_to(ROOT)).encode() + b"\0")
        if path.name == "production.json":
            metadata = json.loads(data)
            metadata.pop("active", None)
            metadata.pop("status", None)
            data = json.dumps(metadata, sort_keys=True).encode()
        digest.update(hashlib.sha256(data).digest())
    return digest.hexdigest()


TIERS = {480: 856, 1080: 1920, 2160: 3840}


def tier_folder(key, height):
    return CACHE / key / f"{height}p"


def schedule(ready, levels):
    """Never start a higher tier while a lower tier has a gap."""
    clock = set(range(len(levels) // 24))
    for height in TIERS:
        if height not in ready:
            continue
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
            if folder.name in ("480p", "1080p", "2160p") and row.get("height") != int(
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
        clip = source / ("trial.mp4" if len(stats["rows"]) == 24 else f"take-{s:03d}.mp4")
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


def render_shared(key, height, seconds, priority, notify=None):
    """Publish only compatible timeline jobs. Snapshot before dispatch, lock only at commit."""
    import shutil
    from tempfile import TemporaryDirectory

    from reed_cache import install
    from reed_revisions import acceptable, locked, revisions
    from reed_spark import run

    folder = tier_folder(key, height)
    root = folder.parent
    folder.mkdir(parents=True, exist_ok=True)
    epoch = revisions(root)["epoch"]
    if shutil.disk_usage(folder).free < 10_000_000_000 + len(seconds)*24*height*TIERS[height]*12:
        raise OSError("Insufficient free space for staged EXR batch")
    with TemporaryDirectory(dir=folder) as tmp:
        result = run(seconds, preview=True, preview_height=height, idle=priority,
                     notify=notify, archive=Path(tmp))
        if priority.is_set() or fingerprint() != key:
            return []
        with locked(root):
            valid = acceptable(revisions(root), epoch, height, seconds)
            if valid:
                publish(folder, valid, result, priority, height)
                if priority.is_set():
                    return []
                rows = [row for row in result[1]["rows"] if row["frame"] // 24 in valid]
                install(Path(tmp), folder, rows, height, atomic, epoch)
            return valid


def foreground(seconds, height):
    """Use the same bounded batches as the watcher even for a long selection."""
    from threading import Event

    from reed_exposure import load_plan

    if not seconds or any(s not in range(228) for s in seconds):
        raise ValueError("Choose production seconds")
    key = fingerprint()
    levels = load_plan()
    pending = set(seconds)
    while pending:
        batch = choose(pending, levels, height)
        valid = render_shared(key, height, batch, Event())
        if valid != batch:
            raise RuntimeError("Revision changed during render. Obsolete seconds remain pending.")
        pending.difference_update(batch)
    ReedPreview().next_height()


class ReedPreview:
    preview_slot = "spark"
    def status(self, phase, **kw):
        from reed_worker import disk_stats

        snapshot = CACHE / "spark-disks.json"
        remote = kw.pop("spark_disks", None)
        if remote:
            atomic(snapshot, remote)
        else:
            try:
                remote = json.loads(snapshot.read_text())
            except (OSError, ValueError):
                remote = {}
        disks = dict(remote) if isinstance(remote, dict) else {}
        disks["laptop_preview"] = disk_stats(CACHE)
        kw["disks"] = disks
        atomic(
            CACHE / "status.json",
            dict(
                phase=phase, updated=time.time(), key=self.key, counts=self.counts, dirty=self.dirty, covered=self.covered, linear=self.linear, **kw
            ),
        )

    def next_height(self):
        from reed_exposure import load_plan

        self.key = fingerprint()
        from reed_cache import legacy, plan
        from reed_revisions import scan

        available, ready, satisfied, dirty = scan(CACHE / self.key)
        self.dirty = {f"{h}p": len(dirty[h]) for h in TIERS}
        self.counts = {f"{h}p": len(ready[h]) for h in TIERS}
        self.linear = {f"{h}p": sum(s == "scene-linear" for s in ready[h].values()) for h in TIERS}
        self.height, self.seconds, self.covered = plan(
            available, *legacy(CACHE, self.key, cached), load_plan(), choose, satisfied, dirty
        )
        self.status("ready" if self.seconds else "complete")
        return self.height

    def render_batch(self, priority):
        height, seconds = self.height, self.seconds

        def update(**progress):
            self.status("rendering", height=height, seconds=seconds, **progress)

        update(stage="starting")
        try:
            if render_shared(self.key, height, seconds, priority, update):
                self.next_height()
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
        "op", choices=("work", "enable", "pause", "status", "frame", "playback", "assemble", "register", "dirty")
    )
    parser.add_argument("index", type=int, nargs="?", default=0)
    parser.add_argument("--height", type=int, choices=tuple(TIERS))
    parser.add_argument("--stop", type=int, default=5472, help="Exclusive frame for assemble")
    parser.add_argument("--legacy-key", help="Verified source-compatible preview revision")
    parser.add_argument("--stills", type=int, nargs="*", default=[])
    ranges = parser.add_mutually_exclusive_group()
    ranges.add_argument("--frames", metavar="START:STOP")
    ranges.add_argument("--seconds", metavar="START:STOP")
    ranges.add_argument("--all", action="store_true")
    args = parser.parse_args()
    op = args.op
    if op == "dirty":
        from reed_revisions import mark

        if not (args.frames or args.seconds or args.all or args.height):
            parser.error("Select --frames, --seconds, --all or a height")
        try:
            start, stop = map(int, (args.frames or args.seconds or "0:5472").split(":"))
            scale = 24 if args.seconds else 1
            revision = mark(CACHE / fingerprint(), start*scale, stop*scale, args.height, atomic)
        except ValueError as exc:
            parser.error(str(exc))
        print(f"Dirty revision {revision}, frames [{start*scale}, {stop*scale})")
        enqueue()
        raise SystemExit(0)
    args.height = args.height or 480
    if op == "register":
        import re

        from reed_cache import digest
        from reed_draft import ROOT as quality
        if not re.fullmatch("[a-f0-9]{64}", args.legacy_key or ""):
            parser.error("Specify a verified legacy revision")
        stills = {}
        for f in args.stills:
            if not 0 <= f < 5472:
                parser.error("Invalid frame index")
            name = f"{f:06d}.png"
            stills[name] = digest((quality / name).read_bytes())
        atomic(CACHE / fingerprint() / "legacy.json", dict(key=args.legacy_key, stills=stills))
        raise SystemExit(0)
    if op == "assemble":
        from reed_cache import assemble
        print(assemble(CACHE, fingerprint(), cached, args.height, args.index, args.stop))
        raise SystemExit(0)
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
