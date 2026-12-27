"""Bounded CPU evidence for functional meshes and future batch-kernel substitution.

Run with Python3.12 from the checkout. No renderer, GPU, remote host, private
production or network is accessed. Inputs/quality match between paths.
"""

import argparse
import hashlib
import json
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

from waxworks.actions import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    Mesh,
    MeshBatchBudget,
    MeshInstance,
    MeshTransform,
    VertexBox,
    VertexSet,
)
from waxworks.models import UVSphere


def benchmark(output: Path, *, selected=False, named=False):
    start = time.perf_counter()
    output.mkdir(parents=True, exist_ok=True)
    action = build_injector(WaxworksConfig()).inject(AssetActions)
    rows = []
    selected = selected or named
    box = VertexBox((-0.2, -0.2, -0.2), (0.2, 0.2, 0)) if selected else None
    selector = VertexSet("lower") if named else box
    pivot = (0, 0, -0.025) if selected else (0, 0, 0)
    for segments in (12, 32):
        (source,) = action.mesh(UVSphere(0.1), segments)
        if named:
            source = source.with_vertex_set("lower", box)
        for count in (1, 32, 256):
            transforms = [
                MeshTransform(
                    (i * 0.001, 0, 1),
                    (10 + i % 11, 20, 30),
                    (-1 if i % 2 and not selected else 1, 1.2, 0.8),
                )
                for i in range(count)
            ]
            for kind in ("shared-source", "distinct-sources"):
                sources = (
                    [source]
                    if kind == "shared-source"
                    else [
                        Mesh(
                            source.name,
                            source.role,
                            source.vertices.copy(),
                            source.triangles.copy(),
                            dict(source.vertex_sets),
                        )
                        for _ in range(count)
                    ]
                )
                instances = [
                    MeshInstance(
                        0 if kind == "shared-source" else i,
                        t,
                        selector,
                        pivot,
                        vertex_set_name="edited" if named else None,
                    )
                    for i, t in enumerate(transforms)
                ]
                single_times = []
                batch_times = []
                delta = 0
                for _ in range(3):
                    t = time.perf_counter()
                    single = [
                        sources[i.source_index].transformed(
                            i.transform,
                            vertices=i.vertices,
                            pivot_m=i.pivot_m,
                            vertex_set_name=i.vertex_set_name,
                        )
                        for i in instances
                    ]
                    single_times.append(time.perf_counter() - t)
                    batch = action.transform_meshes(
                        sources, instances, budget=MeshBatchBudget(max_seconds=30)
                    )
                    batch_times.append(batch.timings["total_s"])
                    for a, b in zip(single, batch.meshes, strict=True):
                        delta = max(
                            delta,
                            max(
                                abs(x - y)
                                for p, q in zip(a.vertices, b.vertices, strict=True)
                                for x, y in zip(p, q, strict=True)
                            ),
                        )
                        if a.triangles != b.triangles:
                            raise ValueError("Topology differs")
                        if a.vertex_sets != b.vertex_sets:
                            raise ValueError("Named sets differ")
                if delta > 1e-12:
                    raise ValueError("Numerical parity failed")
                encoded = time.perf_counter()
                payload = json.dumps(batch.to_dict(), separators=(",", ":"))
                encoding_s = time.perf_counter() - encoded
                rows.append(
                    dict(
                        segments=segments,
                        selection="inclusive lower-half box"
                        if selected
                        else "all vertices",
                        selected_vertices_per_source=len(
                            source.selected_vertices(selector).indices
                        ),
                        instances=count,
                        source_kind=kind,
                        unique_sources=batch.source_count,
                        input_vertices=batch.input_vertices,
                        output_vertices=batch.output_vertices,
                        output_triangles=batch.output_triangles,
                        eager_s=single_times,
                        batch_s=batch_times,
                        median_cpu_ratio=statistics.median(single_times)
                        / statistics.median(batch_times),
                        last_batch_stages_s=batch.timings,
                        maximum_difference_m=delta,
                        json_encoding_s=encoding_s,
                        json_characters=len(payload),
                        backend=batch.capabilities.backend,
                        precision=batch.capabilities.precision,
                        gpu_execution=batch.capabilities.gpu_execution,
                    )
                )
                if time.perf_counter() - start > 110:
                    raise TimeoutError("Benchmark wall budget110s")
    (source,) = action.mesh(UVSphere(0.1), 32)
    if named:
        source = source.with_vertex_set("lower", box)
    tracemalloc.start()
    peak_run = action.transform_meshes(
        [source],
        [
            MeshInstance(
                0,
                MeshTransform(translation_m=(i * 0.001, 0, 1)),
                selector,
                pivot,
                vertex_set_name="edited" if named else None,
            )
            for i in range(256)
        ],
    )
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    sources = [
        "src/waxworks/models/mesh_primitives.py",
        "src/waxworks/models/mesh_transform.py",
        "src/waxworks/models/mesh_batch.py",
        "src/waxworks/models/mesh_selection.py",
        "src/waxworks/mesh_preview/container_mesh.py",
        "src/waxworks/actions/assets.py",
        "scripts/benchmark_mesh_transforms.py",
    ]
    report = dict(
        schema="waxworks.mesh-transform-benchmark/1",
        scope="CPU eager versus CPU batch, same vertices/faces/transforms; GPU unimplemented and not executed",
        python=sys.version,
        host=platform.platform(),
        repeats=3,
        selected=selected,
        named=named,
        rows=rows,
        tracemalloc_peak_bytes=peak,
        peak_scope="Python tracked allocation for one256instance32segment shared-source batch; excludes native/GPU/system peak",
        peak_run_stages_s=peak_run.timings,
        elapsed_s=time.perf_counter() - start,
        source_sha256={
            p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in sources
        },
    )
    (output / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(
        json.dumps(
            dict(
                elapsed_s=report["elapsed_s"],
                peak_bytes=peak,
                largest_shared=next(
                    r
                    for r in rows
                    if r["segments"] == 32
                    and r["instances"] == 256
                    and r["source_kind"] == "shared-source"
                ),
            )
        ),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("build/benchmarks/mesh-transforms/cpu-batch"),
    )
    parser.add_argument(
        "--selected",
        action="store_true",
        help="Transform an inclusive lower-half region about an explicit pivot",
    )
    parser.add_argument(
        "--named",
        action="store_true",
        help="Resolve named lower region and capture edited memberships on the host",
    )
    args = parser.parse_args()
    benchmark(args.output, selected=args.selected, named=args.named)
