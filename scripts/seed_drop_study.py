"""Run a bounded CPU inspection of one 40 mm drop at two playback speeds."""

import hashlib
import json
import math
from dataclasses import replace
from time import monotonic

from waxworks.assets.meta_object import camera_parameters
from waxworks.di import build_injector
from waxworks.environment.retiming import RateCurve
from waxworks.mesh_preview.container_mesh import Mesh, lathe
from waxworks.paths import repo_root
from waxworks.production.project import ProductionWorkspace
from waxworks.rendering.material_study import ReferenceConfig, study_request
from waxworks.rendering.render_contract import RenderService


def _ruler():
    """Stationary world-space scale with 5 mm marks and a landing ledge."""
    mesh = Mesh("ruler", "steel")
    for i in range(10):
        z = i * 0.005
        left, right = (
            (-0.012, 0.012) if i == 0 else (-0.008, -0.004 if i % 2 == 0 else -0.0055)
        )
        base = len(mesh.vertices)
        mesh.vertices.extend(
            [
                (left, 0.001, z - 0.00025),
                (right, 0.001, z - 0.00025),
                (right, 0.001, z),
                (left, 0.001, z),
            ]
        )
        mesh.triangles.extend([(base, base + 1, base + 2), (base, base + 2, base + 3)])
    return mesh


def run(output):
    """Write calibration frames and a repeatability report under the build root."""
    output.mkdir(parents=True, exist_ok=True)
    service = build_injector(ReferenceConfig()).inject(RenderService)
    template = study_request()
    started = monotonic()
    rows = []
    for slowdown, tracking in (
        (1, False),
        (12, False),
        (12, True),
        (6, "lead"),
        (12, "lead"),
    ):
        clock = RateCurve(((0, 1 / slowdown),))
        landing = math.sqrt(2 * 0.04 / 9.81)
        last = math.ceil(landing * 24 * slowdown)
        hashes = {}
        # Re-evaluate selected frames in reverse order, including the endpoints.
        for frame in [*range(last + 1), last, last // 2, 0]:
            if monotonic() - started > 60:
                raise TimeoutError("Study exceeded one minute")
            t = min(landing, clock.sample(frame / 24))
            z = 0.04065 - 9.81 * t * t / 2
            mesh = lathe(
                "marker",
                "rubber",
                [
                    (
                        0 if i in (0, 6) else 0.00065 * math.sin(i * math.pi / 6),
                        z - 0.00065 * math.cos(i * math.pi / 6),
                    )
                    for i in range(7)
                ],
                12,
            )
            aim = z if tracking else 0.02065
            if tracking == "lead":
                # Ease out over the final 6 mm and let the subject cross the frame.
                remaining = max(0, z - 0.00065)
                aim = z if remaining >= 0.006 else 0.00365 + remaining**2 / 0.012
            distance = 0.015 / 0.9 if tracking else 0.1
            camera = replace(
                template.look.camera,
                parameters=camera_parameters(
                    location=(0, -distance, aim), target=(0, 0, aim), lens_mm=40
                ),
            )
            req = replace(
                template,
                width=320,
                height=180,
                meshes=(mesh, _ruler()) if tracking == "lead" else (mesh,),
                look=replace(template.look, camera=camera),
                max_seconds=3,
            )
            result = service.render(req)
            png = result.png_bytes()
            digest = hashlib.sha256(png).hexdigest()
            if frame in hashes:
                if digest != hashes[frame]:
                    raise RuntimeError("Frame changed after seek")
                continue
            hashes[frame] = digest
            prefix = "lead" if tracking == "lead" else ("track" if tracking else "drop")
            name = f"{prefix}-{slowdown}-{frame:02}.png"
            pixels = [
                i
                for i, (r, g) in enumerate(zip(result.rgba[::4], result.rgba[1::4]))
                if r > g
            ]
            if not pixels:
                raise RuntimeError("Marker disappeared")
            width = max(i % 320 for i in pixels) - min(i % 320 for i in pixels) + 1
            (output / name).write_bytes(png)
            rows.append(
                dict(
                    file=name,
                    centre_m=z,
                    width_px=width,
                    row=sum(i // 320 for i in pixels) / len(pixels),
                    sha256=digest,
                )
            )
    report = dict(
        backend=result.backend,
        seconds=monotonic() - started,
        frames=rows,
        fps=24,
        repeated_samples=15,
        fixed_width_m=0.09,
        tracked_width_m=0.015,
        diameter_m=0.0013,
    )
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    run(ProductionWorkspace(repo_root()).output_path("reed-bed", "$build/drop-study"))
