---
name: production-rendering
description: Review high-resolution research iterations, matched renders and regressions. Check shared build paths and cache independence. Prepare, validate, benchmark, render or resume a local film, verify its soundtrack delivery, and archive its sources. Use for overnight rendering, Metal optimisation, rendering research triage and feature planning, render progress or failure diagnosis, audiovisual exports, and scene editions.
---

# Production rendering

At shot design time, follow PROD-16 and RENDER-07. Record a specific
`subject` and absolute `start_frame` for every shot in
`$project/shot-framing.json`, including stills, studies and landscape-only
work. Name what the viewer should follow, including any handoff. For example,
use "Worker leaves the poppy and passes the incoming bee". A camera move,
a placeholder or coordinates alone cannot identify the subject. Split a
continuous take into visual beats when attention changes. Author any portrait
crop keys alongside the subject. Check every timed section, run
`waxworks projects validate ID`, and review the framing at entrances, exits
and transitions before approving the shot.


Read `docs/requirements/production-rendering.md` (RENDER-01–07),
`rendering-performance.md` (PERF-06–11), and `asset-workspaces.md` (ASSET-07–08).
For each new creative production, first follow
[production management](../production-management/SKILL.md) and PROD-08: initialize
with `waxworks projects init`, validate the scaffold, and default to private unless
the user explicitly requests public sources. Continue registered projects in place.

Use the following sequence; preserve an existing active job unless the task
requires replacing it. Do not launch competing GPU jobs by accident.

1. **Prepare.** Inspect working-tree changes, current watcher heartbeat, pending
   jobs and outputs. Find the registered pyiv command through CLI help. Use
   `.venv/bin/python -m waxworks.cli` when the executable is absent from PATH.
   Check the device from the actual worker context, available disk space, source
   inputs, audio and deadline. Do not mistake sandbox device denial for missing
   hardware or silently select another backend. Pin quality and all effect budgets.
2. **Validate.** Freeze reference hashes, samples, seeds and numerical tolerances.
   Select glass-heavy and inexpensive views, rain/particle peaks, transitions,
   foreground occlusion and extreme DOF, including adjacent frames. Keep quality
   reductions separate from implementation parity. Do not use a High reference
   to judge a Normal optimisation. If no matching baseline exists, create one.
3. **Benchmark.** Run a bounded startup test, then representative clips. Record
   cold/warm setup and completed GPU work. Separate CPU preparation, uploads,
   per-pass GPU time, waits, readback, encoding and memory. Mark missing counters
   unavailable; wait time is not GPU utilisation and allocation is not peak RAM.
   Preserve unchanged inputs when comparing individual and combined changes.
   Test ray edges, grazing hits and competing surfaces before bypassing refinement.
4. **Render or resume.** Queue a registered command with typed arguments. Let the
   job advance only through its recorded gate policy. Confirm it actually starts.
   Before claiming resume support, exercise interruption, corrupt-frame detection
   and changed-manifest rejection on a short sequence. If resume is absent, state
   that limitation and retain complete frames; do not invent a resume command.
   Stop runtime failures and cancellation rather than silently starting over.
5. **Verify.** Check every expected frame, soundtrack identity and timing, final
   stream metadata and full decode. Review motion, optical edges and scored
   contacts separately. Report encoded, numerically checked and visually accepted
   as distinct states. Read live status before answering a progress request.
6. **Archive.** Pin scene and renderer revisions, inputs, score/timeline, original
   synthesis sources and output hashes. Distinguish a current declared version
   from the version used to synthesize the score. Apply ASSET-07–08 to scene and
   masthead editions; keep generated video out of source commits by default.
   Commit or publish only within the user's authorized scope.

Keep production evidence under the stable production build path. Reserve
`build/benchmarks/` for suite-wide measurements. Run targeted checks
and `./run_checks.sh` after implementation changes. Record unimplemented gates
explicitly rather than weakening requirements to fit the current prototype.

## Known rain-production limits

The 2026-12-13 overnight run passed 90 matching-quality checks and completed its
soundtrack MP4. That original runner saved frames without verified resume. New runs use the
recovery workflow below; legacy runs remain unchanged. Native per-pass GPU
counters remain planned; diagnostic pass timing and final stream/count checks
now have implementation and tests.
Consult current code and run evidence before reusing these historical facts.

## Research adoption and priority

For a research digest or requested optimisation roadmap, follow RDA-01–05 in
`docs/requirements/rendering-research-adoption.md`. Preserve the original source;
For every item, identify the problem it addresses, whether that purpose overlaps
Waxworks goals, its transferable principle, and a project-native experiment.
Label inferred intent. Then assess implementation fit independently: hardware or
engine mismatch alone does not reject inspiration. Reject a whole reference only
with a documented lack of goal overlap; keep unselected integrations separate. Keep relevant but unverified ideas planned
with a source/API/licence verification task; do not call them false or accepted
performance evidence. Give every retained outcome an owner, dependencies and exit
criteria, and use the RF-01–RF-16 order in the linked assessment.

Implement the next ready priority as a bounded slice. Record a profiling-backed
reorder or a blocked prerequisite instead of silently dropping a planned feature.
Keep history/reconstruction modes explicit and preserve raw authored output and
score timing. Never turn a cited FPS or speed multiplier into a Waxworks promise.

## Verified recovery and environment foundations

For new rain jobs, use `production render-overnight --resume-id ID`; never adopt
legacy PNG-only runs as verified checkpoints. Run `production recovery-study`
after changing persistence, cancellation or encoding. Run `production
reliability-study` after timing or submission changes, inspect paired image gates
and report diagnostic overhead. Do not enable serialized pass profiling in a full
film by default. Keep native counter sampling and general backend promotion open.

For Living environments, author shared weather with explicit seconds, world XYZ
metres/second, rainfall mm/hour and cloud fractions. Check random-access sampling
and cumulative rain independently of render order. Declare cache dependencies;
static surface properties omit the camera while wetness/lighting caches include
relevant weather/light state. Do not describe accumulated rain as simulated
surface wetness. Follow `docs/release-milestones.md` for the next integration gates.

## Shared disposable build policy

Apply PROD-11–12: resolve default outputs through `ProjectActions.build_path` or
`ProductionManager.build_path` into workspace build/productions/<stable-id>. Public
and private locations share that directory. Never move outputs with sources,
declare build-scoped source dependencies, or require an old cache for validation.
Reuse only matching source/configuration/tool identities; rebuild missing/stale
outputs with the owning recipe. Keep required non-media handoff inputs in source
editions with verified receipts or manifest inputs (path, role, SHA-256). They are
inputs to this project even when another project generated them. Never promote
scratch or downloaded references to source to hide an absent rebuild recipe.
Check every source role, input and dependency for nested build or cache folders.
Keep reference cache_path as optional metadata. Use an isolated workspace to
test cold-cache validation, stable paths across moves and missing/corrupt input
rejection. Distinguish that from actually running a full renderer rebuild.

Keep rendered sound out of Git. Rebuild from Submediant project sources into
`build/productions/<stable-id>/`. Retain source scores and provenance.

## Research iteration review

Apply [SCENE-11 through SCENE-13](../../../docs/requirements/reference-scene-workflow.md#iterative-reference-research)
on every pass. Read the dated prediction before rendering. Preserve matched
baseline and candidate settings for camera, light, seed, time, focus, shutter,
sampling, resolution and backend. Identify the variable being tested and
record deviations. Use high-resolution, high-detail views for acceptance.

- Shape and behaviour · compare scale and support in a stationary view, then
  follow the production camera through approach, contact, release and recovery
  where applicable. Check between key poses for discontinuities.
- Detail and parameters · compare defaults and meaningful extremes. Inspect
  attachment, distortion and contact as controls change.
- Macro · complete the checklist below for each object. Show why fallbacks
  suffice when the feature is unresolved at delivery size.

Record visual results, resource costs and any shared infrastructure issue
per object. Label proxy diagnostics and unsupported paths explicitly. Repeat
affected comparisons after fixes and return unresolved checks to the
[iteration checklist](../parameterized-assets/SKILL.md#iteration-checklist-for-every-pass).

## Reviewing macro detail

Use [pass 3](../parameterized-assets/SKILL.md#pass-3--macro-detailing) for the
reference observations and expected feature sizes. Compare the previous
authored level and automatic macro with identical camera, shutter, lighting,
seed, backend, samples and delivery resolution. Include frames approaching,
crossing and leaving focus, plus an offscreen or heavily defocused case.
Check both a still at delivery scale and the moving sequence for popping,
shimmer, colour shifts, sliding detail and changes to the underlying shape.

Record the visible gain, activation counts, end-to-end time and peak memory
when available. Report missing measurements explicitly. Selection counts
alone cannot establish a speedup. Keep the cheaper representation where
the difference disappears through the lens. Feed discrepancies back to the
earliest affected reference pass.

### Per-object macro review checklist

Repeat for **every object** gaining macro detail, even if its materials or
renderer passed on a previous object. Keep a dated record in the object's
notes. A shared renderer test cannot close another object's review.

- [ ] For film work, define the shot limits and visible failure before
  starting. Locate the strongest direct and indirect contributions at
  delivery scale, including motion and defocus. Compare matched feature-off
  frames where uncertain. Separate shot approval from reusable asset
  research. Keep off-camera diagnostic refinements in the research backlog
  unless they reveal a film-visible risk. Record exclusions and reopen
  triggers alongside the relevant timecodes.
- [ ] Before rendering, identify the exact object, variants, life stages and
  features under review. For each, cite the reference ID and the observable
  property to compare. When no suitable reference exists, write a falsifiable
  prediction and failure condition **before** seeing the render. Record the
  rationale and uncertainty. Keep later revisions alongside the original.
- [ ] Select representative high-detail views of the whole object, attachments,
  reverse surfaces and smallest visible features. Render at native delivery
  resolution (UHD for Reed Bed), with final geometry, materials, effects and
  sampling. Record dimensions, camera, focus, aperture, shutter, seed, time,
  quality, backend and any deviations. Label diagnostic stills separately.
  A proxy, upscale or isolated material swatch cannot substitute for this.
- [ ] Inspect both the full composition and unscaled 1:1 crops. Compare each
  observation with the cited reference or prior prediction. Record matches,
  mismatches and unresolved items. Check focus transitions in motion.
- [ ] For each interacting pair, name the caster and receiver. Lock camera,
  exposure, pose, time and seed. Render opposing key directions and an
  oblique light, then hide each caster separately and inspect the bare
  receiver and unlit pigment. Compare matched crops and shadow differences.
  Verify direction, contact, penumbra, release and motion across detail
  changes. Check both mesh and painted receivers. A directional silhouette
  that stays in a texture or remains after removal fails. Distinguish
  ambient occlusion and physical marks such as wet soil or an indentation.
  Record the views and any offscreen or transparent-caster limitations.
- [ ] Reassess the shared infrastructure on this object. Inspect detail
  selection and fallbacks, silhouette tessellation, texture attachment,
  normal filtering, lighting, scattering, shadow edges, DOF, motion blur,
  sampling, resource cost and backend support. Separate model errors from
  renderer errors. Record the evidence even when no shared change is needed.
- [ ] For discrepancies, isolate the cause, change the relevant layer, add
  regression coverage and repeat the same views at identical settings. Check
  previous objects affected by shared fixes. Retain before/after evidence
  and cost deltas, including uncertainty. Mark incomplete reviews explicitly.

For rendering changes, start with the [backend consistency checklist](../renderer-robustness/SKILL.md) before implementation and repeat it before promotion.
