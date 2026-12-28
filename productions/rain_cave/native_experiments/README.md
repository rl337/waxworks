# Four independent native rendering experiments

Implemented as opt-in, isolated benchmark variants. Shader compilation and CPU
checks pass. GPU execution, hardware intersection parity, image quality and speed
remain unverified. No changes were made to the production renderer or the first
adaptive comparison that is currently running.

## Run

Let the earlier comparison finish (or stop it with Ctrl-C). Do not benchmark two
GPU jobs concurrently. From the repository root:

```sh
local-assets/productions/rain_cave/native_experiments/run_suite.command
```

This runs each variant against the same first 85 saved production frames. For a
short startup test use `--frames 1`; for one experiment use, for example,
`--variant hardware-rays`. Each variant has a bounded subprocess budget, its own
log and fresh output directory under `build/benchmarks/native-four-*`. A failed
variant is recorded and the independent remaining variants are still tried.
The production frames and their source fingerprint are validated before starting.
They are never overwritten. Completed benchmark frames and reports are retained,
but this experimental suite does not yet resume partial runs.

| Variant | Changes from production | Stays unchanged |
| --- | --- | --- |
| hardware-rays | Native Metal triangle acceleration structure and nearest-hit queries | 256 samples, optical equations, geometry and material records |
| samples-128 | 128 stratified pupil/film/shutter samples | Software glass intersections, material functions; no adaptive stopping |
| adaptive-2px | 2x2 tiles, one-tile halo, minimum 128 samples, cap 256 | Software intersections and original materials |
| surface-cache | Bake wood grain/check mask and moisture threshold; ground broad/silt/grit fields to textures once | 256 samples, dynamic lighting, wetness, clouds, normals, reflections and glass |

The old 8x8 adaptive test is preserved separately under `native_optimization/`.
Per-pixel mode is also implemented: invoke study.py with `--tile 1 --halo 0`
(or `--halo 1` to preserve immediate neighbours). The suite deliberately changes
one feature at a time. Do not combine them until their individual results pass.
All candidate images remain in an `adaptive/` subdirectory for compatibility with
the comparison tooling; the options in report.json identify the actual variant.

## Hardware intersections

The acceleration structure is built once from all optical triangle positions,
in exactly the same primitive order as the existing seven-record payload.
Native primitive IDs and barycentrics recover smooth/geometric normals, IOR,
absorption, object ID and surface type from those original records. Inner glass
walls, liquids, label crossings, Fresnel/TIR and multi-bottle transport remain in
the original shader. No any-hit shortcut or back-face culling is enabled.

Before rendering, 3,072 or fewer rays (both sides of triangle centres plus camera
rays) compare hardware intersections to the existing software BVH on the GPU.
Results are written to ray-parity.json. Hit status must agree exactly; maximum
distance error must be below 0.1 mm, normal error below 0.01, and material payload
error below 0.0001. A failed gate aborts that variant; inspect discrepancies before
loosening tolerances. This probe is not exhaustive, and equal-distance shared
edges may legitimately select different triangles; still-image/motion review is
required. Device support for ray tracing from render shaders is checked, with no
silent fallback. Native API execution cannot be verified in the agent sandbox.

Reference: Apple's “Ray tracing with acceleration structures” documentation:
https://developer.apple.com/documentation/metal/ray-tracing-with-acceleration-structures
The local SDK declarations were checked for triangle descriptors, vertex format,
render-stage support and fragment/compute acceleration-structure bindings.

## Surface-property cache scope

Two RGBA32F textures at 2048x2048 cost 128 MiB, baked once per backend instance
on the GPU. Wood and ground have separate world-space XY bounds derived from
their actual mesh vertices. A linear lookup replaces only the selected static
procedural fields. Noise that depends on Z, bump normals, wetness accumulation,
sun/cloud shadows and specular terms are evaluated normally. This is a material
property cache, not a lighting or glass transport cache. Cinder-block procedural
properties are not cached by this experiment.

Finite texture resolution is an approximation, particularly for narrow grain and
checks. Compare 1024/2048/4096 resolutions using --cache-size. Cache construction
is reported in setup time; frame speed alone does not capture amortisation cost.
The cache is rebuilt each run. If persistent storage is added later, invalidate it
for geometry bounds, material/shader revisions, resolution and coordinate changes.
Animated/deformed materials must not reuse static world-coordinate cache entries
without an explicit policy. Current selected planks and ground are stationary.

## Evidence and acceptance

Each frame reports elapsed render-plus-PNG time, completed GPU command time,
RGB error percentiles, and change in candidate error between adjacent frames.
Each variant creates a silent side-by-side video (original left, candidate right).
A separate setup time includes acceleration-structure builds/probes and caching.
Original frame timings include PNG writing and are rounded to 0.01 seconds;
background workload and thermal state may differ between runs. Repeated runs are
needed before accepting small speed differences.

Initial numerical gates: p99 <= 2/255, p99.9 <= 8/255, maximum <= 32/255.
The sampling variant may exceed those because it has a different stratification;
that is evidence to review, not permission to skip the gate. Inspect glass edges,
labels, bright highlights, material grain and bokeh in motion. Early stopping is
heuristic and can bias estimates or miss rare highlights. None of these options
is automatically promoted to production. The first 85 frames cover only 3.54
seconds of the opening; later rain/cloud/close-up shots still need validation.

No temporal reuse or reprojection (option five) has been implemented.

## Hardware-ray compatibility repair

A CPU double-precision audit of the same 3,072 probe directions found 41 rays
with competing surfaces within 0.15 mm, including exactly coincident surfaces
with different object IDs and surface types. Evidence is retained in
`build/benchmarks/ray-near-surface-audit.json`; reproduce it with
`ray_geometry_audit.py` from the repository root. This is a plausible cause of
the GPU mismatch, not proof that it explains every failed probe.

The revised path uses the native nearest hit to establish a short distance
interval, then runs the established triangle arithmetic and traversal order only
within that interval. This preserves equal-distance material selection and
floating-point behaviour while retaining native broad-phase acceleration. The
interval margin is max(4 micrometres, distance * 0.00003), independently of the
unchanged acceptance tolerances. If refinement finds no hit, it explicitly uses
the original software query. Hardware misses remain misses. This hybrid's actual
speed is unmeasured; refinement could reduce or eliminate the acceleration gain.

The GPU parity test now records both raw native errors and refined errors, plus
all rays and per-ray errors in `ray-parity-details.npz`. The same strict gate
still blocks frame rendering on any unacceptable refined result. No normals,
material errors or distance errors are excluded from acceptance.

Rerun only this variant, at the same 256 samples as its saved baseline:

```sh
local-assets/productions/rain_cave/native_experiments/run_suite.command --variant hardware-rays
```

Normal=128 and High=256 remain the user's selected quality definitions. This
benchmark intentionally holds samples at 256 to isolate intersection performance.
A successful gate leads directly to the same 85-frame image/timing comparison.
GPU validation is still pending for this repair; successful shader compilation
alone does not establish that the parity failure has been fixed.
