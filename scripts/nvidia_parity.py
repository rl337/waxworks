"""Run the explicit PERF-15 hardware study. No downloads or automatic fallback."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from waxworks.actions import RenderActions
from waxworks.di import build_injector
from waxworks.rendering.devices import Backend, NvidiaTarget, Selection
from waxworks.rendering.material_study import study_request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--host")
    target.add_argument("--local", action="store_true")
    parser.add_argument(
        "--headers", type=Path, help="Also test OptiX with the pinned SDK archive"
    )
    args = parser.parse_args()
    actions = build_injector().inject(RenderActions)
    root = Path("build/nvidia-study")
    root.mkdir(parents=True, exist_ok=True)
    out = Path(tempfile.mkdtemp(dir=root))
    print(out, flush=True)
    results = []
    for role in ("glass", "amber", "steel"):
        request = study_request(role, 128)
        cpu = actions.render(request, Selection(Backend.CPU)).image
        (out / f"{role}-cpu.png").write_bytes(cpu.png_bytes())
        for backend in (
            [Backend.CUDA, Backend.OPTIX] if args.headers else [Backend.CUDA]
        ):
            result = actions.render(
                request,
                Selection(backend, target=NvidiaTarget(args.host, args.headers)),
            )
            image = result.image
            png = image.png_bytes()
            (out / f"{role}-{backend}.png").write_bytes(png)
            delta = [abs(a - b) for a, b in zip(cpu.rgba, image.rgba, strict=True)]
            mean = sum(delta) / len(delta)
            over = sum(v > 8 for v in delta) / len(delta)
            row = dict(
                role=role,
                backend=image.backend,
                device=image.device,
                executor=result.executor,
                sha256=hashlib.sha256(png).hexdigest(),
                cpu_seconds=cpu.timings["total"],
                timings=image.timings,
                mean=mean,
                peak=max(delta),
                fraction_over_8=over,
                passed=mean <= 1 and over <= 0.01,
            )
            results.append(row)
            print(role, backend, row["peak"], row["passed"], flush=True)
    (out / "report.json").write_text(json.dumps(results, indent=2) + "\n")
    return int(not all(r["passed"] for r in results))


if __name__ == "__main__":
    raise SystemExit(main())
