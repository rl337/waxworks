# Fangore selects a local renderer

- ID: `developer_selects_native_renderer`
- Persona: `fangore` — Fangore
- Role: Rendering integration developer

As Fangore, I want to select a local CPU or macOS GPU renderer through Config,
so the application consumes the same mesh, look and image contract on each backend.
I begin with a constant-surface sphere study, choose a backend, render a PNG, and
inspect its provenance and timing. If the device is inaccessible or work exceeds
my budget, I receive an explicit failure rather than an undisclosed fallback.

## Acceptance

1. Default Config selects Metal; an explicit Python override reaches RenderService
   through constructor injection. WebGL remains scoped to browser previews.
2. CPU output is deterministic, uses the authored camera/material, and exposes
   checkerboard transmission in glass and amber. Source objects are preserved.
3. Invalid geometry, unsupported features, cancellation and work/time limits fail
   without returning a partial image. Resubmitting a corrected request succeeds.
4. Metal renders the identical request using local GPU work; record cold/warm
   setup, preparation, upload, completed GPU work, readback and encoding.
5. Compare 128×128 glass, amber and steel studies: mean channel error <=1 byte,
   <=1% of channels differ by >8; CPU/cold GPU <=30s and warm GPU <=5s.
   Review images separately. No production speed claim follows from these budgets.

## Evidence

Implementation: `src/waxworks/rendering/`, `WaxworksConfig.get_renderer_class`.
Offline evidence: `tests/test_native_rendering.py` (criteria 1–3).
Real-device evidence: `.venv/bin/python scripts/render_study.py --metal` writes
PNGs and a report under `build/render-study/`. The user-terminal M5 Max run passed
18 samples, including criterion 4 and the study parity/timing portion of 5.
The restricted agent process still cannot enumerate the device.
The report marks visual review pending and peak-memory measurement absent.
These gaps are not waived by passing offline tests. Delete only generated study
outputs when cleaning up; source inputs are never modified.

## PERF-12 • Numerical robustness experiments

As Fangore reviewing an accelerated take, I want to locate speckles before
encoding so I can rerun the affected frames with corrected rendering settings.

1. Compare complete matched RGB sequences. Fail on missing frames, incompatible
   inputs, single large errors, connected errors, persistent errors or flicker.
   Report frame and pixel locations without modifying either input.
2. Exercise shared boundaries, grazing rays, extreme scales, close and coincident
   faces, repeated optical paths and independent camera sampling offline.
3. Keep device-specific replay and visual sign-off separate. The offline checks
   cannot rule out common-mode errors or certify a whole film.

Evidence includes the standalone research diagnostic in scripts/render_residuals.py
and tests/test_render_residuals.py. Native experiments remain separate from
production actions and require their own compiler and device evidence.

PERF-12 device evidence must compare the same packed probe inputs and RGB
results with the host reference. An offline launch simulation must run without
CUDA or SSH and identify itself explicitly. A requested GPU run must fail
on device, transport or checksum errors without substituting a simulation.

## PERF-13 and PERF-14 • Selecting a device and verifying a ray

As Fangore integrating motion and optics, I need to know which executor
and device can actually perform a job and when a ray needs a second opinion.

1. Discover local capabilities without rendering. Keep runtime evidence,
   eligible adapters and software fallback distinct. Explicit choices must
   succeed as requested or fail. Respect the original cancellation and deadline.
2. Render a real inspection image through the injected action. A device
   with no compatible adapter must never produce a substitute image.
3. Sample shutter time, build or refit the pose, and recover a wrong edge
   hit or false miss before shading using a bounded exact reference. Preserve
   primitive identity. Report verification reasons and stop on budget exhaustion.
   For unchanged topology and identical packed positions, reuse the last successful
   Metal structure for new rays within the cache budget. Motion must still refit,
   topology changes must rebuild and failed submissions must preserve prior hits.
4. Exercise selection and tracing offline. Native device parity, GPU replay
   and remote film execution require separate evidence.

## PERF-15 • NVIDIA inspection on an explicit executor

As Fangore I want to run the same bounded inspection on CUDA or OptiX
locally or on a named SSH host and retain verified results locally.

1. Select a backend independently of transport. Never connect by default.
   Reject unsupported capabilities, busy devices, missing prerequisites and
   corrupt delivery. Cancellation and deadlines cover the complete request.
2. Transfer only the selected adapter, geometry and required headers. Verify
   hashes, disable persistent caches, and require scratch cleanup on success.
3. Record setup, uploads, completed work, readback and transport overhead.
   Apply criterion 5's image tolerances to glass, amber and steel. Keep GPU
   evidence separate from offline protocol tests and film acceptance.

## PERF-16 • Optical sequences

As Fangore I want to submit several distinct shutter poses with a shared optical
scene, revisit a failed frame and inspect numerical repairs before encoding.

1. Preserve 128 independent aperture, pixel and shutter samples, linear
   accumulation, labelled glass, refraction, reflection and absorption. Reuse
   one uploaded scene and acceleration structure per bounded batch.
2. Recheck ambiguous hits in double precision before shading. Count retries
   and changed decisions. Compare matching CUDA and OptiX outputs at 4K.
3. Verify returned frames, checkpoint locally, resume only matching inputs
   and preserve frame IDs. Keep the production look and motion gaps explicit.

## PERF-08 and PERF-12 • Cross-platform frame benchmark

Fangore compares identical dynamic frames after a warm-up. Use Snowdrift v1
where its private sources and verified reference are installed. The registered
`snow-benchmark` watcher command accepts a job ID and no executable or scene
path. Missing private inputs must fail explicitly. Public CI cannot claim GPU
evidence. Keep the full protocol and scene code in the private production.

Measure four passes of frames 96–103, rebuilding every fourth frame, at
1280 × 720 and 64 samples per pixel. Include animation, acceleration updates,
shading and host pixel readback. Exclude setup, image checks, encoding and
transport. Report wall seconds per completed frame and pass variation. Require
the reference residual gate and exact Metal A/B pixels for traversal changes
that preserve the mathematical result. Retain a separate reference pipeline.

## PERF-08, PERF-11, PERF-12 • Select a measured Metal plan

As Fangore, rendering integration developer, I can replace the optimisation
policy through WaxworksConfig without changing a renderer or importing Metal
on a CPU worker. Inspection keeps its bounded dispatch. For Snowdrift v1
select direct expanded triangles, preserve the rebuild schedule, specialise
only known plant-free frames and cap dispatch at the compiled pipeline limit.
Unknown hardware and unsupported workloads retain a conservative plan.
Compare the selected path to the original control by exact hashes and to the
OptiX receipt by residuals. Keep failed experiments opt-in. Record timing
scope, provenance, negative results and counter limitations in Python help.

## Benchmark selected production frames

As Fangore I can select distinct absolute frames, including backward cuts, in a
registered production. Preserve their order, warm each renderer once, then
measure four passes with verified PNG writes. Reject invalid selections before
rendering. Include seek costs in render time and separate output time from it.
Do not infer temporal quality across gaps or authorise delivery from a sample.

Run from the checkout with a Metal watcher available.

```sh
waxworks render riverbed-resonance --frames 24,0 --watcher --benchmark
waxworks render snowdrift --frames 103,0,96,215 --watcher --benchmark
```

Read `timeline/frames.jsonl` and `timeline/benchmark.json` under the project's
benchmark job directory. Riverbed Resonance uses the combined Normal candidate
at 128 samples, before overnight parity checks and fallback selection. Snowdrift
requires the local private take and uses its Metal port. Only frames 96–103 have
pinned OptiX references. Other vortex frames check repeatability and control parity.
The public metadata format alone does not specify how to evaluate a scene.
To add a project, declare its timeline renderer in the project's
`project_config.py` and use the injected `FrameActions.render` API.
The watcher still enforces its trusted worker paths.

## Inspecting optimisation support and disagreements

As Fangore I need to trace a proposed speedup to the handler that owns it
and understand which pictures could change before enabling it.

- List direct and inherited optimisations without constructing a GPU. Follow
  each entry to its scope, constraints and evidence on Pages (ROB-01).
- Compare identical production inputs and keep a failing case when an API
  disagrees. Exercise a moving sequence and an independent numerical probe
  before broadening a visual claim (ROB-02 through ROB-04).
- Distinguish offline checks, actual device results and missing evidence in
  the review. A passing study does not qualify a new film (ROB-05).

See [renderer robustness](../renderer-robustness.md). The offline catalogue
and probe tests cannot establish parity on untested hardware.
