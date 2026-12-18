"""Stream silent 16-bit RGB to FFmpeg and independently decode each picture."""

import json
import subprocess
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np


class Quality:
    """Small luma proxies for review flags. These never change the picture."""

    def __init__(self):
        self.first = None
        self.previous = None
        self.records = []

    def observe(self, index, rgb):
        luma = cv2.cvtColor(
            cv2.resize(rgb, (128, 72), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY
        )
        flags = []
        metrics = dict(
            frame=index,
            mean=float(luma.mean()),
            white_clip=float((rgb.max(axis=2) >= 1).mean()),
            shadow_clip=float((rgb.max(axis=2) <= 0).mean()),
            flags=flags,
        )
        if luma.max() < 0.01:
            flags.append("black")
        if metrics["white_clip"] > 0.01:
            flags.append("highlight-clipping")
        if metrics["shadow_clip"] > 0.2:
            flags.append("crushed-shadows")
        if self.previous is not None:
            delta = float(np.abs(self.previous - luma).mean())
            motion = cv2.calcOpticalFlowFarneback(
                self.previous * 255, luma * 255, None, 0.5, 3, 15, 3, 5, 1.2, 0
            )
            speed = float(np.percentile(np.linalg.norm(motion, axis=2), 95))
            metrics.update(change=delta, motion_p95=speed)
            if delta < 1e-5:
                flags.append("possible-hold")
            if abs(metrics["mean"] - self.records[-1]["mean"]) > 0.12:
                flags.append("exposure-jump")
            if delta > 0.20:
                flags.append("discontinuity")
            if speed > 6:
                flags.append("fast-motion")
        if self.first is None:
            self.first = luma
        self.previous = luma
        self.records.append(metrics)


def command(path, profile, size, fps):
    primaries, transfer, matrix = profile.tags
    codec = "libx265" if profile.hdr else "libx264"
    fmt = "yuv420p10le" if profile.hdr else "yuv420p"
    peak = profile.peak_mbps
    return [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb48le",
        "-s",
        f"{size[0]}x{size[1]}",
        "-r",
        str(fps),
        "-i",
        "pipe:0",
        "-an",
        "-vf",
        f"scale=in_range=full:out_range=tv:out_color_matrix={'bt2020' if profile.hdr else 'bt709'}:flags=accurate_rnd+full_chroma_int,format={fmt},setparams=range=limited:color_primaries={primaries}:color_trc={transfer}:colorspace={matrix}",
        "-c:v",
        codec,
        "-threads",
        "4",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-maxrate",
        f"{peak}M",
        "-bufsize",
        f"{peak * 2}M",
        "-g",
        str(round(2 * fps)),
        "-bf",
        "0",
        "-flags",
        "+cgop",
        "-color_primaries",
        primaries,
        "-color_trc",
        transfer,
        "-colorspace",
        matrix,
        "-color_range",
        "tv",
        "-use_editlist",
        "0",
        "-movflags",
        "+faststart",
        *(
            ["-tag:v", "hvc1", "-x265-params", "open-gop=0:pools=4:log-level=error"]
            if profile.hdr
            else []
        ),
        str(path),
    ]


def validate(path, profile, size, count, fps):
    result = subprocess.run(
        [
            sys.executable,
            str(Path(__file__).with_name("picture_probe.py")),
            str(path),
            profile.target.value,
            str(profile.hdr),
            *map(str, size),
            str(count),
            str(fps),
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode:
        raise ValueError(result.stderr[-1000:])
    return json.loads(result.stdout)


def encode(
    folder,
    profile,
    look,
    frames,
    *,
    start,
    stop,
    size,
    fps,
    provenance,
    check,
    track=None,
    loop=False,
):
    """Atomically promote a picture and receipt together after decode and revision checks."""
    folder = Path(folder)
    folder.parent.mkdir(parents=True, exist_ok=True)
    if folder.exists():
        raise FileExistsError(folder)
    qa = Quality()
    with tempfile.TemporaryDirectory(dir=folder.parent) as tmp:
        stage = Path(tmp) / "verified"
        stage.mkdir()
        path = stage / "picture.mp4"
        with subprocess.Popen(
            command(path, profile, size, fps), stdin=subprocess.PIPE
        ) as encoder:
            try:
                for index, linear in frames:
                    if (
                        index != start + len(qa.records)
                        or index >= stop
                        or linear.shape != (size[1], size[0], 3)
                    ):
                        raise ValueError("Unexpected frame order or dimensions")
                    image = look.apply(linear, hdr=profile.hdr)
                    qa.observe(index, image)
                    if track is not None:
                        x = track.center(index)
                        delta = x - track.center(index - 1) if index > start else 0
                        qa.records[-1].update(
                            center_x=x, pan_in_crop_widths=delta * 256 / 81
                        )
                        if abs(delta) * 256 / 81 > 0.05:
                            qa.records[-1]["flags"].append("fast-pan")
                    encoder.stdin.write(np.rint(image * 65535).astype("<u2").tobytes())
                encoder.stdin.close()
                if encoder.wait():
                    raise RuntimeError("Picture encoding failed")
            except BaseException:
                encoder.kill()
                raise
        if len(qa.records) != stop - start or not qa.records:
            raise ValueError("Incomplete frame sequence")
        if loop:
            change = float(np.abs(qa.previous - qa.first).mean())
            qa.records[-1]["loop_change"] = change
            if change > 0.02:
                qa.records[-1]["flags"].append("loop-seam")
        receipt = dict(
            target=profile.target.value,
            hdr=profile.hdr,
            audio=False,
            look=asdict(look),
            start=start,
            stop=stop,
            source=provenance,
            quality=qa.records,
            output=validate(path, profile, size, stop - start, fps),
        )
        (stage / "receipt.json").write_text(
            json.dumps(receipt, indent=2, allow_nan=False) + "\n"
        )
        with check():
            stage.rename(folder)
    return receipt
