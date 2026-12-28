# GPU-oriented optical pipeline experiments

Status (2026-12-13): combined-normal completed the full 5,184-frame film on the
Apple M5 Max. All 90 matching-quality image checks passed (85 opening frames
plus five reference views); MP4 soundtrack encoding and decode verification passed.
Mean frame time was 2.94 s, mean CPU preparation 0.158 s, mean GPU wait 2.69 s,
and Metal resource allocation remained near 675 MB. Source and evidence are pinned
in `../../../scenes/rain-cave/v1/scene.json`. These numerical checks do not replace
visual review. Temporal reprojection/reuse remains intentionally absent.

## Changes

1. **Selective ray compatibility:** build-time conservative AABB overlap flags
   identify optical triangles whose hit may compete with a distinct medium/object.
   Native intersections return directly only for unflagged triangles, away from
   triangle edges, away from grazing incidence, and within 20 metres. Other hits
   retain the proven bounded software tie-breaker. No meshes or surfaces are
   removed. This resolves compatibility policy at preparation time, rather than
   physically deleting overlapping scene geometry. The original strict GPU probe
   gate is retained; any failed refined result aborts the hardware variant.
2. **Pass-specific indexed draw lists:** glass-depth and glass-shading passes use
   only potentially glass triangles. Shadows omit wholly glass/sky triangles.
   Mixed-material triangles remain conservative. The opaque pass still submits
   all geometry because bottle labels are resolved within the glass surface
   shader. Original order within each list is preserved.
3. **Persistent staging and overlap:** one to three command buffers can be in
   flight. Each slot owns plant textures and grow-only shared particle buffers;
   the CPU waits before reusing a slot. Shared accumulation/render targets use the
   same Metal queue and tracked resource hazards. Completion, error, timeout and
   cancellation handling retain resource lifetime until submitted work is drained.
4. **GPU convergence:** linear sums/counts, image history, error reduction, tile
   streaks and active masks remain on the GPU. No convergence images are read back
   to Python each batch. Actual per-pixel counts are read once at the end for
   evidence. Stopping still uses a heuristic two-batch mean-change criterion,
   not an unbiased variance guarantee. Rare highlights may fail this heuristic.
5. **Independent effect budgets:** lens/film samples can be 128 or 256; shutter
   samples can be 16..256, no more than the lens budget; stochastic glass paths
   can be one or two per aperture sample. Defaults preserve two glass paths and
   the full shutter sampling. Lower budgets are separate quality experiments.
6. **GPU debris:** static leaf/dust/fragment geometry and the entire authored
   motion cache are uploaded once. Vertex shaders interpolate motion (respecting
   generation/respawn boundaries), rotate meshes, orient dust and apply birth
   fade. CPU evaluation remains for smaller rain/runoff geometry and camera/plant
   sampling. This is GPU cache playback, not a new fluid/wind simulation.

The existing surface-property cache can be combined with these options. Unified
memory makes retained motion data practical, but does not remove bandwidth costs
or the need to protect CPU/GPU buffer lifetimes. The motion-cache upload is about
149 MB; measurements record actual cache and device allocation sizes. No opaque
claim of total peak system-memory use is made.

## Commands

The persistent operations watcher loads this new registered command on every job:

```sh
waxworks production pipeline-benchmark --frames 1
waxworks production pipeline-benchmark --variant combined-normal --frames 85
```

Agent submission (after starting the operations watcher once):

```sh
.venv/bin/python local-assets/productions/rain_cave/operations/watcher.py --submit pipeline-benchmark -- --frames 1
```

Default one-frame tests cover buffer reuse, draw lists, selective rays, GPU
convergence, GPU debris, separate budgets, combined Normal, and combined adaptive
Normal. Each has independent logs, immutable source snapshots, checksummed native
and experiment sources, timing/error reports, and a side-by-side clip. No variant
is automatically adopted. Subsequent 85-frame runs and later rain/glass shots are
necessary to assess motion and wet surfaces. Existing 85-frame baselines cover
only the opening 3.54 seconds.

`buffer-ring` is the image-equivalent orchestration baseline for the new runner.
All new variants inherit buffer reuse/ring submission; compare incremental gains
against it, not only against the older production timings. Render-time ratios
against old logs remain subject to thermal/load differences. CPU preparation,
GPU command durations, CPU wait, submission counts and allocated bytes are
recorded separately. Setup includes overlap analysis, AS construction and baking.

Quality gates remain p99 <= 2/255, p99.9 <= 8/255, maximum <= 32/255. Normal=128
has user visual acceptance for the earlier opening clip, not automatic acceptance
of new one-path/shutter/adaptive approximations. Check bright glass edges,
transparent object ordering, particle births, motion blur, rain contacts, seams
and temporal flicker before applying any combined result to production.

## C kernel boundary

Python remains the orchestration/reference layer. The first ambiguity-classifier
measurement took about two seconds for 115,744 triangles, amortised across a run.
It does not justify a C dependency by itself. Per-frame CPU preparation timings
will determine whether a small typed C kernel is needed after GPU debris and
persistent buffers remove the known allocation/transform work. No C extension
has been added without evidence of a remaining CPU bottleneck.

## Completed overnight entrypoint

`waxworks production render-overnight` generates five Normal/128 baseline views,
checks 85 saved Normal opening frames plus those five views, then renders all
5,184 frames and muxes the original soundtrack. Image-gate failures try a less
aggressive candidate; runtime failures stop. Every complete frame is retained.
This runner currently requires a new job ID; automatic resume is not implemented.
The 256-sample comparison gate is not used to reject an already accepted
128-sample quality setting; optimisation parity uses matching sample budgets.

## Verified recovery and profiling

Use `waxworks production render-overnight --job-id ID` for a new gated Normal
run, and `waxworks production render-overnight --job-id NEW-ID --resume-id ID`
to resume a run created by this checkpoint implementation. The saved variant
and render settings remain pinned; the new job ID identifies the operator request.
Legacy frame-only runs cannot be adopted. Valid PNGs need matching content receipts.
The final encoder uses the archived v5 camera-following stereo master, not the old
exported `listen.wav`; changed audio or source/quality settings reject reuse.

`waxworks production recovery-study --job-id ID` tests corrupt-frame repair and
in-flight cancellation on actual Metal, then verifies a four-frame delivery.
`waxworks production reliability-study --job-id ID` compares three slots, one slot
and serialized pass diagnostics over representative adjacent frames. New overnight
candidates use one slot following the measured study, still gated on all 90 images.
Keep diagnostics off for production. Timestamp sums across overlapping command
buffers are not unique GPU busy time or utilisation.

Accepted bounded studies: `dependable-20261213-075653-0bd6ecc7` and
`recovery-20261213-075654-0f81ac41` under `build/benchmarks/`; the full gate and short
delivery passed under `build/renders/rain-cave-overnight-20261213-080022-e73f371d/`.
The private implementation commit is paired with the core production helpers on
Waxworks branch `feature/dependable-rendering`.
