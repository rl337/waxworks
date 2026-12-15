"""Run the static Riverbed optical benchmark near frame 192 with verified resume."""

import argparse
import io
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image
from prepare import cameras, root, scene

from waxworks.actions import FrameActions, RenderActions
from waxworks.di import build_injector
from waxworks.production.checkpoints import atomic_json
from waxworks.rendering.devices import Backend, NvidiaTarget, Selection
from waxworks.rendering.optical_batch import OpticalBatch, OpticalExecution


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scene", type=Path, required=True)
    parser.add_argument("--backend", choices=["auto", "cuda", "optix"], required=True)
    parser.add_argument("--headers", type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--host")
    group.add_argument("--local", action="store_true")
    parser.add_argument("--width", type=int, default=512)
    parser.add_argument("--start", type=int, default=192)
    parser.add_argument("--stop", type=int, default=194)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.host and args.backend == "auto":
        parser.error("Choose cuda or optix explicitly for SSH")
    if not 192 <= args.start < args.stop <= 293:
        parser.error("This view-specific study supports frames 192 through 292")
    ids = range(args.start, args.stop)
    poses = tuple(
        (f, np.asarray(list(cameras(f, args.scene)), "<f4").tobytes()) for f in ids
    )
    batch = OpticalBatch(scene(args.scene, optical_owner=True), poses, args.width)
    injector = build_injector()
    policy = Selection(
        Backend(args.backend), target=NvidiaTarget(args.host, args.headers)
    )
    policy = injector.inject(OpticalExecution).select(policy)
    out = (
        root
        / "build/productions/riverbed-resonance/optics/verified"
        / f"{policy.backend.value}-{args.width}-{args.start}-{args.stop}"
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    size = (args.width, args.width * 9 // 16)

    def validate(path):
        with Image.open(path) as img:
            if img.size != size or img.format != "PNG" or img.mode != "RGB":
                raise ValueError("Invalid frame format")
            img.load()

    lock = out.with_suffix(".lock")
    lock.mkdir()
    try:
        session = injector.inject(FrameActions).open(
            out, batch.identity(policy), validate, resume=args.resume
        )
        todo = tuple(item for item in poses if not session.reusable(item[0]))
        if todo:
            delivery = injector.inject(RenderActions).optical(
                replace(batch, poses=todo), policy
            )
            report = dict(
                device=delivery.device,
                backend=delivery.backend,
                executor=delivery.executor,
                timings=delivery.timings,
                width=args.width,
                samples=128,
                frames=[],
            )
            for result in delivery.frames:
                data = io.BytesIO()
                Image.frombytes("RGB", size, result.rgb).save(
                    data, "PNG", compress_level=2
                )
                session.write(result.frame, data.getvalue())
                report["frames"].append(
                    {k: v for k, v in vars(result).items() if k != "rgb"}
                )
            atomic_json(out / f"run-{time.time_ns()}.json", report)
            print(report)
        session.require(ids)
        print(out)
    finally:
        lock.rmdir()


if __name__ == "__main__":
    main()
