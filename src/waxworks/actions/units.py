"""Verified production units, render reels and layout previews on a local run root."""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from waxworks.production import unit_encoding, units
from waxworks.production.checkpoints import atomic_json, digest, file_digest
from waxworks.production.handoff_model import relative_path
from waxworks.production.unit_encoding import EncoderProgram, MovieEncoder, check_stop
from waxworks.production.units import LayoutClip, UnitProduction


def _payload(path, limit):
    with path.open("rb") as stream:
        payload = stream.read(limit + 1)
    if len(payload) > limit:
        raise ValueError("Input exceeds the declared byte limit")
    return payload


def _read(path):
    payload = _payload(path, 20_000_000)
    return json.loads(payload), hashlib.sha256(payload).hexdigest()


def _safe(root, name):
    relative_path(name)
    path = (root / name).resolve()
    if not path.is_relative_to(root.resolve()):
        raise ValueError("Footage path escapes run root")
    return path


@contextmanager
def _writer(root):
    root.mkdir(parents=True, exist_ok=True)
    with (root / ".unit-preview.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


class UnitActions:
    """Shared CLI/application actions with an explicitly injected movie codec.

    All paths are local to the execution machine. Run assembly beside source
    frames; this action does not transfer files, launch a renderer, select a
    backend, generate sound or change the active production. Inputs use exact
    same-rate clocks, speed-one hard cuts and RGB PNG sequences.
    """

    def __init__(self, encoder: MovieEncoder):
        self.encoder = encoder

    def unit_directory(self, root, unit, level):
        """Return a unit's immutable-key cache path without writing it."""
        key = digest(dict(unit=unit.id, clock=unit.clock.to_dict(), source=unit.source_sha256, level=dict(vars(level))))
        return Path(root) / "units" / unit.id / key

    def publish_unit(self, root, unit, level, paths, *, stop=None, budget_seconds=120):
        """Validate complete ordered PNGs and atomically publish a footage receipt.

        paths are relative to root, ordered from the unit clock origin. Missing,
        malformed or wrong-sized files raise before publication. The producer
        must finish frame writes before calling this action and respect the run
        writer lock during assembly. Generated movies never become source inputs.
        """
        root = Path(root).resolve()
        deadline = self._deadline(budget_seconds)
        names = tuple(paths)
        if len(names) != unit.clock.frames or len(set(names)) != len(names):
            raise ValueError("Expected exactly one distinct source file per unit frame")
        with _writer(root):
            rows = []
            for index, name in enumerate(names):
                check_stop(stop, deadline)
                payload = _payload(_safe(root, name), 64_000_000)
                self.encoder.validate_frame(payload, level.width, level.height)
                rows.append(dict(frame=unit.clock.origin + index, path=name, sha256=hashlib.sha256(payload).hexdigest()))
            row = dict(schema="waxworks.unit-footage/1", unit=unit.id, clock=unit.clock.to_dict(),
                       source_sha256=unit.source_sha256, level=dict(vars(level)), frames=rows)
            check_stop(stop, deadline)
            path = self.unit_directory(root, unit, level) / "footage.json"
            atomic_json(path, row)
        return dict(path=str(path), frames=len(rows), sha256=file_digest(path))

    def _deadline(self, seconds):
        if type(seconds) not in (int, float) or not 0 < seconds <= 120:
            raise ValueError("Pass budget must be in (0, 120] seconds")
        return time.monotonic() + seconds

    def _footage(self, root, unit, level, stop, deadline):
        path = self.unit_directory(root, unit, level) / "footage.json"
        row, receipt_digest = _read(path)
        if not isinstance(row, dict):
            raise ValueError("Expected a unit footage object")
        expected = dict(schema="waxworks.unit-footage/1", unit=unit.id, clock=unit.clock.to_dict(),
                        source_sha256=unit.source_sha256, level=dict(vars(level)))
        if {k: v for k, v in row.items() if k != "frames"} != expected:
            raise ValueError("Unit footage identity or preview level differs")
        frames = row["frames"]
        if not isinstance(frames, list) or len(frames) != unit.clock.frames:
            raise ValueError("Incomplete unit footage")
        seen = set()
        for index, frame in enumerate(frames):
            check_stop(stop, deadline)
            if not isinstance(frame, dict) or set(frame) != {"frame", "path", "sha256"} or frame["frame"] != unit.clock.origin + index:
                raise ValueError("Invalid unit frame order")
            if frame["path"] in seen:
                raise ValueError("Duplicate unit frame path")
            seen.add(frame["path"])
            payload = _payload(_safe(root, frame["path"]), 64_000_000)
            if hashlib.sha256(payload).hexdigest() != frame["sha256"]:
                raise ValueError("Source frame digest differs")
            self.encoder.validate_frame(payload, level.width, level.height)
        return row, receipt_digest

    def _identity(self, production, level, program, kind, footages):
        implementation = digest({
            "actions": file_digest(Path(__file__)),
            "model": file_digest(Path(units.__file__)),
            "encoding": file_digest(Path(unit_encoding.__file__)),
            "codec": self.encoder.cache_identity(),
        })
        result = dict(schema="waxworks.unit-pass/1", production=production.id, kind=kind,
                      implementation=implementation, level=dict(vars(level)), rate=list(production.layout.rate),
                      encoder=dict(vars(program)), units=[dict(unit=u.id, receipt=footages[u.id][1]) for u in production.units])
        result["frames"] = sum(c.frames for c in production.layout.clips) if kind == "layout" else sum(u.clock.frames for u in production.units)
        if kind == "layout":
            result["layout"] = production.layout.to_dict()
        return result

    def _location(self, root, identity):
        return root / "passes" / identity["level"]["id"] / identity["kind"] / digest(identity)

    def _ready(self, root, identity):
        location = self._location(root, identity)
        try:
            row, _ = _read(location / "complete.json")
            expected = dict(decoded_frames=identity["frames"], dimensions=[identity["level"]["width"], identity["level"]["height"]], rate=identity["rate"], audio_streams=0)
            if (
                row["identity"] != identity or row["key"] != digest(identity)
                or row["frames"] != identity["frames"] or row["evidence"] != expected
                or row["movie"] != str((location / "preview.mp4").relative_to(root))
                or row["movie_sha256"] != file_digest(location / "preview.mp4")
            ):
                return False
            return True
        except (FileNotFoundError, ValueError, KeyError, TypeError):
            return False

    def status(self, root, production: UnitProduction, program: EncoderProgram, *, budget_seconds=120):
        """Read the first unfinished level/stage without rendering, encoding or writes.

        Return stage unit/render/layout/complete plus height and optional unit.
        Corrupt sources report unit work; incompatible edits cannot become ready
        via a stale movie. Every declared unit gates the tier, including unused
        footage. Stop/deadline errors propagate rather than becoming completion.
        """
        root = Path(root).resolve()
        deadline = self._deadline(budget_seconds)
        for level in production.levels:
            footages = {}
            for unit in production.units:
                try:
                    footages[unit.id] = self._footage(root, unit, level, None, deadline)
                except (FileNotFoundError, ValueError, KeyError, TypeError):
                    return dict(stage="unit", unit=unit.id, height=level.height, level=level.id)
            for kind in ("render", "layout"):
                identity = self._identity(production, level, program, kind, footages)
                if not self._ready(root, identity):
                    return dict(stage=kind, height=level.height, level=level.id)
        return dict(stage="complete", height=None)

    def _assemble(self, root, production, program, height, kind, stop, budget_seconds):
        root = Path(root).resolve()
        deadline = self._deadline(budget_seconds)
        levels = [q for q in production.levels if q.height == height]
        if len(levels) != 1:
            raise ValueError("Unknown preview height")
        level = levels[0]
        with _writer(root):
            footages = {u.id: self._footage(root, u, level, stop, deadline) for u in production.units}
            identity = self._identity(production, level, program, kind, footages)
            if kind == "layout":
                render_identity = self._identity(production, level, program, "render", footages)
                if not self._ready(root, render_identity):
                    raise ValueError("Render pass must complete before layout")
            destination = self._location(root, identity)
            if self._ready(root, identity):
                return _read(destination / "complete.json")[0] | dict(reused=True)
            clips = production.layout.clips if kind == "layout" else tuple(
                LayoutClip(u.id, u.clock.origin, u.clock.origin + u.clock.frames) for u in production.units
            )
            count = sum(c.frames for c in clips)
            by_id = {u.id: u for u in production.units}
            destination.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(suffix=".partial.mp4", dir=destination)
            os.close(fd)
            temporary = Path(name)

            def frames():
                for clip in clips:
                    unit = by_id[clip.unit]
                    for frame in range(clip.start, clip.end):
                        check_stop(stop, deadline)
                        entry = footages[clip.unit][0]["frames"][frame - unit.clock.origin]
                        payload = _payload(_safe(root, entry["path"]), 64_000_000)
                        if hashlib.sha256(payload).hexdigest() != entry["sha256"]:
                            raise ValueError("Source changed during encoding")
                        yield payload

            published = False
            try:
                evidence = self.encoder.encode(program, frames(), temporary, level, production.layout.rate, count, stop, deadline)
                if evidence != dict(decoded_frames=count, dimensions=[level.width, level.height], rate=list(production.layout.rate), audio_streams=0):
                    raise ValueError("Codec did not verify the requested silent movie")
                # Revalidate receipt snapshots and source bytes before final publication.
                for unit in production.units:
                    current = self._footage(root, unit, level, stop, deadline)
                    if current[1] != footages[unit.id][1]:
                        raise ValueError("Footage receipt changed during assembly")
                check_stop(stop, deadline)
                result = dict(identity=identity, key=digest(identity), frames=count, evidence=evidence,
                              movie_sha256=file_digest(temporary), movie=str((destination / "preview.mp4").relative_to(root)),
                              clips=production.compile_layout() if kind == "layout" else [dict(vars(c)) for c in clips])
                temporary.replace(destination / "preview.mp4")
                published = True
                atomic_json(destination / "complete.json", result)
                return result | dict(reused=False)
            except BaseException:
                if published:
                    (destination / "preview.mp4").unlink(missing_ok=True)
                    (destination / "complete.json").unlink(missing_ok=True)
                raise
            finally:
                temporary.unlink(missing_ok=True)

    def render_pass(self, root, production, program, height, *, stop=None, budget_seconds=120):
        """Concatenate every complete unit at one quality; atomically verify its reel.

        Missing/corrupt footage fails before encoding. Return immutable receipt
        and reused flag. Selection is separate; this method performs real work.
        """
        return self._assemble(root, production, program, height, "render", stop, budget_seconds)

    def layout_pass(self, root, production, program, height, *, stop=None, budget_seconds=120):
        """Assemble unit-local selections after the corresponding render reel exists.

        The layout reports its compiled positions in that reel, but streams the
        exact verified original frames to avoid recompression/keyframe trimming.
        An edit-only change preserves all unit footage and the render-pass reel.
        """
        return self._assemble(root, production, program, height, "layout", stop, budget_seconds)
