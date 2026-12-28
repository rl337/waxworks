# Optical render reuse study

Status: experimental shader compiles and CPU convergence tests pass. GPU speed,
image parity and temporal stability are unverified. Production is unchanged.

## First experiment: adaptive optical sampling

The accepted renderer performs 256 pupil/film/shutter samples at every pixel.
This study keeps that same deterministic sequence, glass equations and camera.
Every 32 samples it compares resolved images. An 8x8 tile may stop after at least
128 samples and two consecutive changes below 1/255 in every RGB channel of
every pixel. A one-tile halo around unresolved tiles remains active. Accumulation
retains the actual per-pixel sample count. Stopped tiles skip scene fragment
shading (including dielectric BVH traversal) and accumulation; geometry submission,
vertex processing, particle generation and particle shading still run.

This is a heuristic convergence experiment, not a statistical error bound. Rare
highlights may be missed; selecting stopping time from the same samples can bias
the estimate. Low change in the mean does not prove low variance. There is no
cross-frame reuse, static irradiance cache or voxel transport cache in this first
experiment. No filtering replaces optical DOF. A zero-speedup or failed image
gate is a valid result; do not promote it automatically.

## Isolation and execution

The script copies native sources into a fresh benchmark directory, records hashes,
and instruments only that private copy. It reads current scene assets. Do not
edit those assets while testing. It never touches production sources, checkpoints
or the running watcher. Its own outputs are excluded from the production renderer
source fingerprint.

After the current film completes, run from a GPU-capable Terminal in the repo:

```sh
.venv/bin/python local-assets/productions/rain_cave/native_optimization/study.py --output build/benchmarks/rain-cave-adaptive-01
```

For a bounded first comparison, append `--times 8`. Do not run concurrently with
the full film when collecting performance measurements. The two jobs would
compete for GPU time. Each view renders a baseline followed by its adaptive pair.
The single backend is warmed by setup; repeat in reversed order before accepting
a performance conclusion. Current runner uses baseline-first order only.

Default times are 0, 8, 64, 100 and 212 seconds. Reports include wall time,
completed command-buffer GPU time, active fractions, mean sample budget, and
per-channel image error. The saved budget map shows where sampling stopped.
Both modes pay for checkpoint readback to make the initial comparison fair;
compare against the uninstrumented renderer before claiming production speedup.

Compile-only validation does not access the GPU:

```sh
.venv/bin/python local-assets/productions/rain_cave/native_optimization/study.py --compile-only --output build/benchmarks/rain-cave-adaptive-compile-new
.venv/bin/python -m unittest discover -s local-assets/productions/rain_cave/native_optimization -p 'test_*.py'
```

## Acceptance before production

- Same frame times, scene hashes, 960x540 dimensions and 256-sample ceiling.
- Candidate error: RGB p99 <= 2/255, p99.9 <= 8/255, maximum <= 32/255.
  These are initial experimental gates, not perceptual equivalence guarantees.
- Inspect glass silhouettes, liquid boundaries, labels, highlights and bokeh.
- Render adjacent frames covering a moving leaf, wind change and rain impact;
  reject flicker, missing brief events and unstable sample-budget boundaries.
- Compare independent high-sample references for sampling bias, not just the
  matching 256-sample sequence. Higher sample counts must not reveal lost details.
- Require repeatable end-to-end improvement of at least 20% on glass-heavy shots;
  no >5% regression on tin shots. Include readback/analysis and CPU preparation.
- Measure peak memory and separate setup from steady-state results. Current
  report covers timings and image errors; peak-memory capture remains pending.
- No switch of the active production render without reviewing those results.

## Follow-on work

1. Replace mean-difference stopping with independent pilot/variance estimates if
   this study shows a useful saving; validate bias and moving highlights.
2. Profile glass traversal and evaluate native Metal ray-intersection acceleration.
3. Cache view-independent opaque material/lighting terms with invalidation for
   clouds, wetness, shadows and animation. Do not cache full glass colour per voxel.
4. Explore directional transport caching only with position, direction, medium,
   geometry/material/light revisions and visibility validity in the cache key.
   Lens motion, secondary-ray disocclusion and animated particles invalidate naive
   reuse even when the primary surface or voxel is stationary.
5. Temporal reuse requires depth, normals, motion, material identity and secondary
   visibility rejection. Evaluate on optical DOF/motion-blur clips, not stills.

## Compare the first 85 saved production frames

Stop the active watcher with Ctrl-C, preserving its completed PNGs, then run:

```sh
local-assets/productions/rain_cave/native_optimization/compare_saved_frames.command
```

This checks that the scene and native source fingerprint exactly matches the
production manifest, requires all 85 original PNGs and logged frame times, then
renders only the adaptive candidates at the identical frame times. It creates a
fresh timestamped output directory and leaves originals unchanged. The report
compares elapsed render-plus-PNG time, includes candidate checkpoint overhead,
and reports a separate setup time. Original timings are rounded to 0.01 seconds
and were collected in a different run, so thermal and background load can differ.

The 85 frames cover 3.54 seconds of the opening shot, not the entire film. The
output includes per-frame pixel error, change in error between adjacent frames
(a flicker diagnostic, not a perceptual guarantee), sample-budget maps and a
silent side-by-side MP4: baseline left, adaptive right. Visual acceptance remains
pending regardless of numerical thresholds. Progress is written to status.json;
reports and completed candidate PNGs are retained after each frame. An interrupted
study is currently restarted in a fresh output directory, not resumed.
