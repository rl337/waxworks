"""Verified frame workflow actions, independent of a particular renderer/codec."""

from __future__ import annotations

import hashlib
import io
import json
import time
from collections.abc import Callable
from pathlib import Path

from waxworks.production.checkpoints import FrameCheckpoints, atomic_bytes, atomic_json
from waxworks.production.frame_scene import FrameScene


class FrameSessionActions:
    """Actions on a verified run; caller owns its exclusive writer lock and codec."""

    def __init__(self, checkpoints: FrameCheckpoints):
        self.checkpoints = checkpoints

    def reusable(self, frame: int) -> bool:
        """Inspect receipt/content/codec without changing frames; false means rerender."""
        return self.checkpoints.reusable(frame)

    def write(self, frame: int, payload: bytes) -> Path:
        """Atomically write a frame then record validated bytes; invalid frames get no receipt."""
        path = self.checkpoints.path(frame)
        atomic_bytes(path, payload)
        self.checkpoints.record(frame)
        return path

    def render(self, frame, renderer):
        """Render one absolute project frame and commit its PNG using production receipts.

        The injected callable owns timeline evaluation, seeking, sampling and
        synchronous readback. It returns a Pillow image. Keep time spent on PNG
        compression, atomic flush and validation visible in the inclusive clock.
        No checkpoint lookup here. Delivery may reuse a verified frame upstream,
        whereas every benchmark repetition must actually render.
        """
        start = time.perf_counter()
        image = renderer(frame)
        ready = time.perf_counter()
        payload = io.BytesIO()
        image.save(payload, format="PNG")
        self.write(frame, payload.getvalue())
        end = time.perf_counter()
        return image, dict(
            render_seconds=ready - start,
            output_seconds=end - ready,
            frame_seconds=end - start,
        )

    def require(self, frames: range) -> None:
        """Reject missing or corrupt completed frames before delivery; no encoding occurs."""
        self.checkpoints.require(frames)


class FrameActions:
    """Open a new or explicitly resumed verified frame workflow."""

    def open(
        self,
        output: Path,
        identity: dict,
        validate: Callable[[Path], None],
        *,
        resume: bool = False,
    ) -> FrameSessionActions:
        """Create/read checkpoints; mismatched identity or implicit reuse raises ValueError.

        The caller provides codec validation and holds an exclusive writer lock.
        No renderer, fake completion state or automatic legacy-frame adoption is used.
        """
        return FrameSessionActions(
            FrameCheckpoints(output, identity, validate, resume=resume)
        )

    def benchmark(
        self,
        output,
        identity,
        validate,
        renderers,
        frames,
        *,
        frame_count,
        passes=4,
        observe=None,
    ):
        """Adapt legacy comparison callers to the production render schedule."""
        scene = FrameScene(
            identity,
            frame_count,
            validate,
            renderers,
            next(iter(renderers), ""),
            observe,
        )
        return self.render(output, scene, frames, benchmark=True, passes=passes)

    def render(
        self,
        output: Path,
        scene: FrameScene,
        frames,
        *,
        benchmark: bool = False,
        passes: int = 4,
    ):
        """Render absolute frames, optionally measuring repeated production work.

        Ordinary output uses a single pass and no warmup. Both schedules
        invoke the same production callable and validated checkpoint writer.
        Preserve caller order even across cuts or backward seeks. Stateful
        projects must restore simulation state for absolute seeks inside their
        renderer. Never compact the timeline or change its frame rate.

        Warm each variant once at full quality before recording. Rotate variants
        across passes to reduce order bias. Four-way trials retain Snowdrift's
        original counterbalance. Startup and PNG work obscured GPU differences
        in short runs, so report batch wall time, per-frame time including output
        and render-only time separately. Batch includes logging and verification,
        excludes warmup, project setup and movie encoding. The optional observer
        runs immediately after each frame outside its clocks for GPU counters.

        Retain one verified image per variant/frame and a pixel digest per pass.
        A digest alone cannot establish visual parity across different backends.
        The project owns reference comparisons and its acceptance thresholds.
        """
        identity, frame_count = scene.identity, scene.frame_count
        renderers, observe = scene.renderers, scene.observe
        if not benchmark:
            passes = 1
            renderers = {scene.selected: renderers[scene.selected]}
        frames = tuple(frames)
        names = tuple(renderers)
        if not frames or any(
            type(f) is not int or not 0 <= f < frame_count for f in frames
        ):
            raise ValueError("Select valid absolute project frames")
        if len(set(frames)) != len(frames) or type(passes) is not int or passes < 1:
            raise ValueError("Use distinct frames and positive passes")
        if not names or any(not n or Path(n).name != n or n == ".." for n in names):
            raise ValueError("Invalid renderer names")
        output.mkdir(parents=True)
        sessions = {
            n: self.open(
                output / n, dict(identity, variant=n, selection=frames), scene.validate
            )
            for n in names
        }
        if benchmark:
            for render in renderers.values():
                render(frames[0])
        start = time.perf_counter()
        rows = []
        order = (0, 1, 3, 2) if len(names) == 4 else range(len(names))
        with (output / "frames.jsonl").open("x") as log:
            for rep in range(passes):
                for frame in frames:
                    for slot in order:
                        name = names[(slot + rep + frame) % len(names)]
                        image, timing = sessions[name].render(frame, renderers[name])
                        extra = observe(name) if observe else {}
                        row = dict(
                            extra,
                            rep=rep,
                            frame=frame,
                            mode=name,
                            **timing,
                            pixel_sha256=hashlib.sha256(image.tobytes()).hexdigest(),
                        )
                        print(json.dumps(row, allow_nan=False), file=log, flush=True)
                        rows.append(row)
        for session in sessions.values():
            session.require(frames)
        report = dict(
            identity=identity,
            frames=frames,
            passes=passes,
            variants=names,
            batch_seconds=time.perf_counter() - start,
        )
        report["selected"] = scene.selected
        report["mode"] = "benchmark" if benchmark else "render"
        report["mean_frame_seconds"] = {
            name: sum(r["frame_seconds"] for r in rows if r["mode"] == name)
            / (passes * len(frames))
            for name in names
        }
        atomic_json(output / ("benchmark.json" if benchmark else "render.json"), report)
        return rows
