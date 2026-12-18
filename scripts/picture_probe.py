"""Isolate PyAV from the separate FFmpeg libraries loaded by OpenCV."""

import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

from waxworks.production.delivery import ExportTarget
from waxworks.production.mastering import PictureProfile


def validate(path, profile, size, count, fps):
    """Check actual video tags and every presentation timestamp, including the last."""
    import av

    length = path.stat().st_size
    if profile.file_limit and length > profile.file_limit:
        raise ValueError("Delivery exceeds profile file budget")
    with av.open(str(path)) as movie:
        if len(movie.streams) != 1 or len(movie.streams.video) != 1:
            raise ValueError("Expected one silent picture stream")
        stream = movie.streams.video[0]
        ctx = stream.codec_context
        expected = (
            ("hevc", "yuv420p10le", 9, 18, 9)
            if profile.hdr
            else ("h264", "yuv420p", 1, 1, 1)
        )
        actual = (
            ctx.name,
            ctx.pix_fmt,
            ctx.color_primaries,
            ctx.color_trc,
            ctx.colorspace,
        )
        if (
            actual != expected
            or ctx.color_range != 1
            or (ctx.width, ctx.height) != size
            or stream.average_rate != fps
        ):
            raise ValueError(f"Unexpected picture metadata {actual}")
        decoded = 0
        for frame in movie.decode(stream):
            if (
                frame.is_corrupt
                or frame.interlaced_frame
                or frame.pts is None
                or frame.pts * frame.time_base != Fraction(decoded, fps)
            ):
                raise ValueError(f"Invalid decoded frame {decoded}")
            decoded += 1
        if (
            decoded != count
            or stream.duration is None
            or stream.duration * stream.time_base != Fraction(count, fps)
        ):
            raise ValueError("Unexpected decoded duration or frame count")
    with path.open("rb") as stream:
        checksum = hashlib.file_digest(stream, "sha256").hexdigest()
    return dict(
        codec=actual[0],
        format=actual[1],
        tags=profile.tags,
        size=size,
        frames=decoded,
        fps=fps,
        bytes=length,
        sha256=checksum,
    )


if __name__ == "__main__":
    path, target, hdr, w, h, count, fps = sys.argv[1:]
    profile = PictureProfile(ExportTarget(target), hdr == "True")
    print(
        json.dumps(
            validate(Path(path), profile, (int(w), int(h)), int(count), int(fps))
        )
    )
