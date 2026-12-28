"""Run a bounded Reed Bed production slice on the SparkStation.

Through the watcher submit reed-draft with --mode spark --seconds 16
for the first four storm frames of that second. Later sections sample
the middle two frames. Use --reference local for a fresh standard run,
or a timeline watcher job ID containing all corresponding PNGs. Reference
uploads count towards wall time. The worker uses them to measure the
raw RGB difference before H.264 compression. An unequal image is useful
diagnostic evidence and must never enter the delivery cache.

Use --mode spark --seconds 126 --shutter-workers 4 or 8 to isolate
CPU scheduling on the same corrected geometry. Compare raw frame hashes
and both segment and wall times. Omit the override for production policy.

Use --mode spark-resident --seconds 0 16 to compare the standard and
persistent local CUDA path inside two separate SparkStation jobs. This
mode checks every uncompressed RGB hash and the number of compilations.
It does not change the default hybrid SSH volume transport.

Use --mode spark-segment --seconds 0 for all 24 frames without references.
For residency use --mode spark --seconds 62 70 for two excerpts, or
--mode spark-segment --seconds 62 70 for two whole seconds. The worker
loads the scene once, retains its allocations through the final encode
and exits. Only spark-preview may retain a private compiled volume worker
across jobs. The working directory is always temporary. Keep a batch
in one section with at most 48 shutter samples. Full segments cover
storm and growth. Other sections support sampled excerpts.

The production worker installs binary dependencies in a temporary
workspace, uses the timeline cycle and FFmpeg settings, and returns
checksummed clips with one report. The wall
timer includes provisioning, package transfer and remote cleanup. It
excludes watcher queue time, exposure planning and reference generation.
"""

import hashlib
import io
import json
import os
import re
from pathlib import Path
from time import perf_counter

from waxworks.di import ProjectConfigs, TimelineRenderer, build_injector
from waxworks.rendering.coverage import CoverageBudget
from waxworks.rendering.devices import NvidiaTarget
from waxworks.rendering.nvidia import JobTransport, _verified
from waxworks.rendering.render_contract import RenderStopped

HEARTBEAT_TIMEOUT = 300


class RenderPulse:
    """Watch structured worker pings. Ignore SSH noise and partial lines."""

    def __init__(self, frames, notify, start):
        self.frames = frames
        self.notify = notify
        self.last_signal = self.last_progress = start
        self.offset = self.done = 0
        self.partial = b""
        self.stage = "provisioning"

        self.disks = {}
        self.received_bytes = 0
        self.last_report = start

    def poll(self, log, now, received=None):
        # The worker exits before the shell streams the archive. Only actual
        # forward progress can extend the silence budget during this phase.
        if self.stage == "returning" and received is not None:
            size = os.fstat(received.fileno()).st_size
            if size > self.received_bytes:
                self.received_bytes = size
                self.last_progress = self.last_signal = now
                if now - self.last_report >= 15:
                    self.report(now)
        if now - self.last_signal >= HEARTBEAT_TIMEOUT:
            raise RenderStopped(
                f"Reed heartbeat absent for {HEARTBEAT_TIMEOUT}s during "
                f"{self.stage} ({self.done}/{len(self.frames)} frames)"
            )
        # pread leaves the shared child stderr cursor untouched.
        data = os.pread(log.fileno(), 65536, self.offset)
        self.offset += len(data)
        lines = (self.partial + data).split(b"\n")
        self.partial = lines.pop()[-1024:]
        for line in lines:
            if line.startswith(b"WW-DISK ") and len(line) <= 1024:
                try:
                    disks = json.loads(line[8:])
                except ValueError:
                    continue
                if isinstance(disks, dict):
                    self.disks = {
                        k: v for k, v in disks.items()
                        if k in ("spark_work", "spark_cache") and (
                            v is None or isinstance(v, dict) and all(
                                type(v.get(field)) is int and v[field] >= 0
                                for field in ("used_bytes", "free_bytes", "total_bytes", "sampled_at")
                            )
                        )
                    }
                continue
            match = re.fullmatch(rb"WW-REED (preparing|rendering|returning) ([0-9]{1,4})", line)
            if not match:
                continue
            stage, count = match[1].decode(), int(match[2])
            if not self.done <= count <= len(self.frames):
                continue
            if stage == "preparing" and (self.stage != "provisioning" or count):
                continue
            if self.stage == "returning" or (stage == "returning" and count != len(self.frames)):
                continue
            if count > self.done:
                self.last_progress = now
            self.last_signal = now
            self.stage, self.done = stage, count
            self.report(now)

    def report(self, now):
        self.last_report = now
        if self.notify:
            self.notify(
                stage=self.stage, batch_frames=len(self.frames),
                completed_frames=self.done,
                last_frame=self.frames[self.done-1] if self.done else None,
                seconds_without_progress=round(now-self.last_progress, 1),
                heartbeat_timeout_seconds=HEARTBEAT_TIMEOUT,
                received_bytes=self.received_bytes, spark_disks=self.disks,
            )



class SparkJob(JobTransport):
    def __init__(self, frames=(), notify=None):
        self.frames = frames
        self.notify = notify

    archive = None

    def _read_output(self, received, limit):
        if self.archive is None:
            return super()._read_output(received, limit)
        from reed_cache import receive

        return receive(received, limit, self.frames, *self.archive)

    def _monitor(self, request, start, log, received):
        pulse = RenderPulse(self.frames, self.notify, start)

        def poll():
            if request.cancellation.is_set():
                raise RenderStopped("Render cancelled")
            pulse.poll(log, perf_counter(), received)

        return poll

    worker = (
        'preview_home="$HOME"\n' + JobTransport.workspace
        + """
if (test -f preview-480 || test -f preview-1080) && test -f resident-storm; then
  export WW_PREVIEW_CACHE="$preview_home/.cache/waxworks/reed-preview"
fi
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
timeout 100 python3 -m pip --isolated install --disable-pip-version-check --no-cache-dir --only-binary=:all: --retries 1 --target "$d/deps" -q numpy==2.5.5 opencv-python-headless==5.1.0.95 imageio-ffmpeg==0.8.2 mechaharness==0.18.0 pyiv==1.1.1 Pillow==13.0.0 >&2
export PYTHONPATH="$d/deps:$d/src"
bash guard
nice -n 10 python3 scripts/reed_worker.py >&2
cat stats clip.mp4 > output
sha256sum output
cat output
if test -f archive; then cat pixels; fi
"""
    )


def schedule(second, levels, segment=False):
    """Select a bounded, consecutive sample wholly within a production section."""
    if type(second) is not int or not 0 <= second < 228:
        raise ValueError("Choose one production second")
    first = 24 * second
    if segment:
        frames = list(range(first, first + 24))
        if second >= 128 or sum(1 << levels[f] for f in frames) > 48:
            raise ValueError(
                "Full trial requires a storm or growth second with at most 48 exposures"
            )
        return frames
    return list(range(first, first + 4)) if second < 38 else [first + 12, first + 13]


def preview_frames(seconds, levels):
    """Share one temporary deployment across contiguous full seconds of one shot."""
    if not seconds or any(type(s) is not int or not 0 <= s < 228 for s in seconds):
        raise ValueError("Choose preview seconds in the film")
    if list(seconds) != list(range(seconds[0], seconds[-1] + 1)):
        raise ValueError("Preview seconds must be contiguous")
    if any(seconds[0] < s <= seconds[-1] for s in (38, 128, 198, 222)):
        raise ValueError("Split preview at renderer changes")
    frames = list(range(24 * seconds[0], 24 * (seconds[-1] + 1)))
    if len(seconds) > 8 or sum(1 << levels[f] for f in frames) > 384:
        raise ValueError("Split preview into at most eight seconds and 384 shutter samples")
    return frames


def batch(seconds, levels, segment=False):
    """Share setup only within one scene, in the requested seek order.

    The input archive pins the source, motion plan and any opening plate.
    Reuse lasts for this invocation only. Grouping by second keeps a new
    seek from being encoded as a continuation of an unrelated excerpt.
    Limit the sum of adaptive exposures, including all the requested
    seconds, to the same work budget as the original single-segment job.
    """
    if not seconds or len(set(seconds)) != len(seconds):
        raise ValueError("Select distinct seconds")
    frames = [f for second in seconds for f in schedule(second, levels, segment)]
    sections = {sum(s >= edge for edge in (38, 128, 198)) for s in seconds}
    if len(sections) != 1 or sum(1 << levels[f] for f in frames) > 48:
        raise ValueError("One scene and at most 48 shutter samples per job")
    return frames


def unpack(stats, blob, frames):
    """Validate every advertised boundary before writing any excerpt."""
    from itertools import groupby

    groups = [(s, len(list(g))) for s, g in groupby(frames, key=lambda f: f // 24)]
    if [r["frame"] for r in stats["rows"]] != frames:
        raise ValueError("Unexpected frame order")
    parts = stats.get("segments")
    if parts is None:
        parts = [dict(second=frames[0] // 24, count=len(frames), bytes=len(blob))]
    if [(p["second"], p["count"]) for p in parts] != groups:
        raise ValueError("Unexpected segment order")
    result = {}
    offset = 0
    for p in parts:
        n = p["bytes"]
        if (
            type(n) is not int
            or n < 8
            or offset + n > len(blob)
            or blob[offset + 4 : offset + 8] != b"ftyp"
        ):
            raise ValueError("Invalid clip boundary")
        name = "trial.mp4" if len(parts) == 1 else f"take-{p['second']:03d}.mp4"
        result[name] = memoryview(blob)[offset : offset + n]
        offset += n
    if offset != len(blob):
        raise ValueError("Unexpected trailing data")
    return result


def run(
    seconds,
    reference=None,
    *,
    segment=False,
    temporal=False,
    profile=False,
    flags=(),
    resident=False,
    shutter_workers=None,
    preview=False,
    preview_height=480,
    idle=None,
    notify=None,
    archive=None,
):
    from reed_draft import ROOT, STORM_PLATE
    from reed_exposure import PLAN, detect

    if not seconds or ((profile or temporal) and len(seconds) != 1):
        raise ValueError("Choose one production second")
    graph = build_injector().inject(ProjectConfigs).injector("reed-bed")

    host = NvidiaTarget(graph.inject(TimelineRenderer).spark_host).host
    if not host:
        raise ValueError("Missing SparkStation")
    if idle is not None:
        from reed_exposure import load_plan
        levels = load_plan()
    else:
        levels = detect()
    if segment and reference:
        raise ValueError("Full trial does not accept reference images")
    if preview and (reference or segment or temporal or profile or resident or shutter_workers):
        raise ValueError('Preview jobs use their own delivery settings')
    frames = preview_frames(seconds, levels) if preview else batch(seconds, levels, segment)
    if temporal or profile:
        frames = frames[:1]
    mac = None
    refs = {}
    if reference == "local":
        from tempfile import TemporaryDirectory

        from PIL import Image
        from reed_worker import render

        images = {}
        with TemporaryDirectory() as tmp:
            mac = render(frames, Path(tmp), local_cuda=False, references=images)
        print("Reference", mac, flush=True)
        for frame, image in images.items():
            data = io.BytesIO()
            Image.fromarray(image).save(data, format="PNG", compress_level=1)
            refs[f"ref-{frame}.png"] = data.getvalue()
    start = perf_counter()
    files = list(Path("src/waxworks").rglob("*.py"))
    import ast

    from reed_inputs import NATIVE, WORKERS

    pending = list(WORKERS)
    while pending:
        path = Path("scripts") / (pending.pop() + ".py")
        if not path.is_file() or path in files:
            continue
        files.append(path)
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom) and node.module:
                pending.append(node.module.split(".")[0])
            elif isinstance(node, ast.Import):
                pending.extend(alias.name.split(".")[0] for alias in node.names)
    files.extend(Path("scripts") / name for name in NATIVE)
    files.append(PLAN)
    if any(29 * 24 <= f < 3072 for f in frames):
        files.append(ROOT / STORM_PLATE)
    entries = {str(p): p.read_bytes() for p in files}
    entries["frames.json"] = json.dumps(frames).encode()
    if preview:
        if preview_height not in (480,1080,2160):
            raise ValueError("Unsupported preview height")
        entries[f"preview-{preview_height}"] = b"1"
        if frames[0] < (41 if archive is not None else 38) * 24 or frames[-1] >= 222 * 24:
            entries["resident-storm"] = b"1"
    if shutter_workers is not None:
        if shutter_workers not in (4, 8) or min(frames) < 38 * 24 or profile or temporal or segment:
            raise ValueError("Worker overrides require CPU scene frame trials")
        entries["shutter-workers"] = str(shutter_workers).encode()
    if resident:
        if frames[-1] >= 38 * 24 or segment or profile or temporal or reference:
            raise ValueError(
                "Resident CUDA trial requires storm excerpts without reference uploads"
            )
        entries["resident-storm"] = b"1"
    entries.update(refs)
    if reference and reference != "local":
        if not re.fullmatch(r"[0-9]{8}-[0-9]{6}-[a-f0-9]{8}", reference):
            raise ValueError("Expected an existing watcher job ID")
        for frame in frames:
            path = (
                ROOT.parent
                / "renders"
                / reference
                / "timeline/selected/frames"
                / f"{frame:06}.png"
            )
            entries[f"ref-{frame}.png"] = path.read_bytes()
    if temporal:
        entries["temporal"] = b"1"
    if profile:
        entries["profile"] = json.dumps(flags).encode()
    if archive is not None:
        if not preview:
            raise ValueError("Archive needs preview mode")
        entries["archive"] = b"1"
    payload = SparkJob.pack(entries)
    from reed_idle import leased_worker
    job = SparkJob(frames, notify)
    if archive is not None:
        job.archive = (archive, preview_height)
    job.worker = leased_worker(job.worker, len(payload))
    job.hold_input_open = True
    # Silence budget only. Provisioning has its own 100-second install limit.
    budget = CoverageBudget(max_seconds=HEARTBEAT_TIMEOUT)
    if idle is not None:
        if not preview:
            raise ValueError("Only preview jobs can be preempted")
        budget.cancellation = idle
    result = _verified(job.run(host, payload, budget, perf_counter()))
    meta, clip = result.split(b"\n", 1)
    stats = json.loads(meta)
    from reed_worker import disk_stats

    stats.setdefault("disks", {})["laptop_preview"] = disk_stats(ROOT.parent)
    stats.update(
        upload_bytes=len(payload),
        clip_bytes=len(clip),
        wall=perf_counter() - start,
        reference=reference,
    )
    if mac:
        stats["mac"] = mac
    if reference:
        stats["exact"] = all(row["changed"] == 0 for row in stats["rows"])
    print(stats, flush=True)
    clips = unpack(stats, clip, frames)
    folder = ROOT.parent / "spark-trials" / hashlib.sha256(result).hexdigest()[:16]
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in clips.items():
        (folder / name).write_bytes(data)
    (folder / "report.json").write_text(json.dumps(stats, indent=2))
    print(folder)
    return folder, stats


def compare_resident(seconds):
    """Run two independent temporary deployments with identical absolute frames.

    Include setup and transfer in both wall measurements. Warm groups within
    the second deployment must reuse the original compiled CUDA context.
    A failed parity check leaves trial reports available and fails the job.
    Neither deployment is published to the movie cache.
    """
    if not seconds or len(seconds) < 2 or not all(0 <= s < 38 for s in seconds):
        raise ValueError("Select at least two storm seconds")
    baseline, original = run(seconds)
    folder, trial = run(seconds, resident=True)
    result = compare_stats(original, trial)
    result["control"] = str(baseline)
    (folder / "comparison.json").write_text(json.dumps(result, indent=2))
    print("Resident comparison", result, flush=True)
    if not result["exact"] or not result["reuse"]:
        raise RuntimeError("CUDA reuse or parity check failed")


def compare_stats(original, trial):
    """Verify all decoded raw frame hashes and each batch's compilation status."""

    def identity(report):
        return [(r["frame"], r["samples"], r["sha"]) for r in report["rows"]]

    def groups(report):
        return [batch for s in report["segments"] for batch in s["cuda_batches"]]

    base, warm = groups(original), groups(trial)
    return dict(
        exact=bool(original["rows"])
        and original["inputs"] == trial["inputs"]
        and identity(original) == identity(trial),
        reuse=len(warm) >= 2
        and [b["batch_size"] for b in base] == [b["batch_size"] for b in warm]
        and all(b["resident"] for b in warm)
        and warm[0]["compile_seconds"] > 0
        and all(b["compile_seconds"] == 0 for b in warm[1:]),
        wall_seconds=[r["wall"] for r in (original, trial)],
        compile_seconds=[sum(b["compile_seconds"] for b in g) for g in (base, warm)],
        kernel_ms=[
            sum(sum(sum(t) for t in b["kernel_ms"]) for b in g) for g in (base, warm)
        ],
    )
