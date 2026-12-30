"""Explicit local codec boundary for unit/render/layout review movies.

Pillow and a caller-supplied, SHA-256-pinned FFmpeg executable are required by
``FFmpegEncoder``. Neither is downloaded or silently substituted. The core
contracts and scheduling remain usable without provisioning a media codec.
"""

from __future__ import annotations

import io
import os
import select
import subprocess
import sys
import tempfile
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from waxworks.production.checkpoints import file_digest
from waxworks.production.handoff_model import sha256


class PassCancelled(RuntimeError):
    """A stop request or deadline ended assembly; no completed output is published."""


def check_stop(stop, deadline):
    """Raise PassCancelled for an explicit callback stop or expired monotonic deadline."""
    if (stop is not None and stop()) or time.monotonic() >= deadline:
        raise PassCancelled("Preview pass cancelled or deadline reached")


@dataclass(frozen=True)
class EncoderProgram:
    """Explicit executable path/digest; provisioning is checked only on encoding."""

    path: str
    sha256: str

    def __post_init__(self):
        if not isinstance(self.path, str) or not Path(self.path).is_absolute():
            raise ValueError("Encoder requires an absolute executable path")
        sha256(self.sha256)


class MovieEncoder(ABC):
    """Injected codec; encode consumes verified PNG bytes and fully checks its movie."""

    @abstractmethod
    def cache_identity(self):
        """Return finite JSON covering codec implementation and all output settings.

        Include runtime/decoder dependencies. Differently configured instances
        must produce different identities; never rely on a class name alone.
        """

    @abstractmethod
    def validate_frame(self, payload, width, height):
        """Reject malformed/incorrectly sized RGB PNG bytes without filesystem writes."""

    @abstractmethod
    def encode(self, program, frames, destination, level, rate, count, stop, deadline):
        """Encode exact ordered bytes to a temporary file; check full decode/count.

        Return codec evidence. Poll stop/deadline, drain/reap children on failure,
        and never publish final filenames or completion receipts. No audio,
        retiming, frame interpolation or source paths are accepted here.
        """


class FFmpegEncoder(MovieEncoder):
    """Pillow-decoded RGB PNG input streamed to explicit, pinned local FFmpeg."""

    def cache_identity(self):
        """Pin built-in implementation, Python/Pillow decoder and encoding settings."""
        try:
            from PIL import Image, __version__
        except ImportError as exc:
            raise RuntimeError("Unit movie encoding requires Pillow") from exc
        return dict(implementation=file_digest(Path(__file__)), python=sys.version,
                    pillow=__version__, zlib=Image.core.zlib_version,
                    format="rgb-png-to-h264-yuv420p", preset="veryfast", crf=18)

    def _image(self, payload, width, height):
        try:
            from PIL import Image
        except ImportError as exc:
            raise RuntimeError("Unit movie encoding requires Pillow") from exc
        image = Image.open(io.BytesIO(payload))
        if image.format != "PNG" or image.mode != "RGB" or image.size != (width, height):
            raise ValueError("Expected matching RGB PNG frame")
        image.load()
        return image

    def validate_frame(self, payload, width, height):
        """Fully decode the exact input bytes and require declared RGB PNG dimensions."""
        self._image(payload, width, height).close()

    def _wait(self, child, stop, deadline):
        while child.poll() is None:
            check_stop(stop, deadline)
            time.sleep(.02)
        if child.returncode:
            raise RuntimeError("FFmpeg exited with status " + str(child.returncode))

    def _reap(self, child):
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=1)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=2)

    def encode(self, program, frames, destination, level, rate, count, stop, deadline):
        """Stream and decode a silent H.264 MP4 within the supplied absolute deadline.

        EncoderProgram identity, all input dimensions and decoded frame count are
        verified. Exact rational frame rate is passed to FFmpeg. Pillow/FFmpeg
        errors propagate; cancellation reaps subprocesses before returning.
        """
        if file_digest(Path(program.path)) != program.sha256:
            raise ValueError("Encoder executable digest changed")
        args = [
            program.path, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{level.width}x{level.height}", "-r", f"{rate[0]}/{rate[1]}",
            "-i", "pipe:0", "-an", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(destination),
        ]
        written = 0
        with tempfile.TemporaryFile() as errors:
            child = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors)
            try:
                os.set_blocking(child.stdin.fileno(), False)
                for payload in frames:
                    check_stop(stop, deadline)
                    with self._image(payload, level.width, level.height) as image:
                        data = memoryview(image.tobytes())
                    while data:
                        check_stop(stop, deadline)
                        if child.poll() is not None:
                            raise RuntimeError("FFmpeg stopped during frame input")
                        if not select.select([], [child.stdin], [], .05)[1]:
                            continue
                        try:
                            size = os.write(child.stdin.fileno(), data[:65536])
                        except BlockingIOError:
                            continue
                        data = data[size:]
                    written += 1
                child.stdin.close()
                self._wait(child, stop, deadline)
            finally:
                self._reap(child)
                if not child.stdin.closed:
                    child.stdin.close()
        if written != count:
            raise ValueError("Encoder input frame count differs from pass plan")
        return self.verify_movie(program, destination, level, rate, count, stop, deadline)

    def verify_movie(self, program, path, level, rate, count, stop, deadline):
        """Fully decode and verify a silent movie's native presentation timeline.

        Use the pinned executable with copyts and the demuxer time base. Compare
        represented presentation times, not MP4 tick sizes or encoded packet DTS.
        Reject shifted/irregular PTS, wrong dimensions/count, and extra streams.
        Return verified metadata; failures raise ValueError/RuntimeError or
        PassCancelled. Temporary diagnostic streams are removed on return.
        """
        if file_digest(Path(program.path)) != program.sha256:
            raise ValueError("Encoder executable digest changed")
        # Mapping all streams makes unexpected audio visible. Preserve native PTS
        # and ticks: the raw-output default could otherwise normalize timestamps.
        with tempfile.TemporaryFile() as decoded, tempfile.TemporaryFile() as errors:
            child = subprocess.Popen([
                program.path, "-v", "error", "-copyts", "-i", str(path), "-map", "0",
                "-enc_time_base:v", "demux", "-fps_mode", "passthrough",
                "-f", "framemd5", "-",
            ], stdout=decoded, stderr=errors)
            try:
                self._wait(child, stop, deadline)
            finally:
                self._reap(child)
            decoded.seek(0)
            lines = decoded.read().decode("ascii").splitlines()
        media = [x.split(":", 1)[1].strip() for x in lines if x.startswith("#media_type")]
        dimensions = [x.split(":", 1)[1].strip() for x in lines if x.startswith("#dimensions")]
        timebases = [x.split(":", 1)[1].strip() for x in lines if x.startswith("#tb")]
        frame_rows = [x.split(",") for x in lines if x and not x.startswith("#")]
        if (media != ["video"] or dimensions != [f"{level.width}x{level.height}"]
                or len(timebases) != 1 or len(frame_rows) != count):
            raise ValueError("Full movie decode metadata/frame count mismatch")
        tick = Fraction(timebases[0])
        frame_duration = Fraction(rate[1], rate[0])
        for index, row in enumerate(frame_rows):
            if len(row) != 6:
                raise ValueError("Invalid decoded movie timing row")
            stream, _, pts, duration = [int(x.strip()) for x in row[:4]]
            if (stream != 0 or pts * tick != index * frame_duration
                    or duration * tick != frame_duration):
                raise ValueError("Decoded movie timestamps differ from the exact frame clock")
        return dict(decoded_frames=len(frame_rows), dimensions=[level.width, level.height],
                    rate=list(rate), audio_streams=media.count("audio"))
