# Python-first execution and hardware rendering

- **PERF-01:** Author domain models, orchestration, public APIs and reference
  implementations in Python. Keep typed meta objects independent of backends.
- **PERF-02:** Introduce native C kernels where profiling demonstrates a Python
  interpreter bottleneck. Record representative inputs, baseline measurements,
  proposed acceleration and correctness evidence before replacing a Python path.
  Do not translate code to C merely because it might be faster.
- **PERF-03:** Prefer local GPU hardware rendering for production and interactive
  work. Take inspiration from real-time game-engine design: reuse resources,
  batch submissions, avoid repeated transfers and unnecessary full-scene work.
  Prefer Metal for native rendering. Reserve WebGL for gallery/browser previews
  and browser rendering validation. Python is an explicitly selected reference
  or CPU backend; missing Metal access must not silently switch to CPU/WebGL.
  Shaders and thin native graphics bindings are appropriate implementation details.
- **PERF-04:** Put rendering and performance-critical geometry execution behind
  typed interfaces, bound through WaxworksConfig and constructor injection.
  Prototype in Python, then substitute C/GPU implementations without changing
  scene inputs, authoring code, or result semantics. Keep kernel acceleration
  separate from renderer choice; a C mesh kernel is not itself a GPU renderer.
- **PERF-05:** Backend contracts must declare supported features, device needs,
  precision, output formats and failure behavior. Unsupported features and missing
  devices must be explicit. Software fallback is opt-in and reported, not a hidden
  slow production path. Deterministic offline CI must run without GPU hardware.
- **PERF-06:** Compare backends using the same versioned scenes, camera, look,
  animation time, seeds, resolution and quality settings. Assert geometry/scene
  invariants exactly where appropriate; define numerical and image tolerances
  before evaluation. GPU images need not be bit-identical. Record visual review
  separately from structural and numerical checks.
- **PERF-07:** Performance evidence must distinguish setup/shader compilation,
  scene evaluation, geometry creation, upload, completed GPU execution, readback
  and output encoding. Synchronize GPU timing; command submission time alone is
  not render time. Record cold/warm runs, repeated samples, hardware/backend
  versions, peak memory and end-to-end latency; never compare different quality
  settings without identifying the tradeoff.
- **PERF-08:** Define explicit preview and final-render budgets per benchmark
  scenario before acceptance. Report budget overruns and support bounded work,
  cancellation and progress. Do not invent a universal FPS or render-time promise
  before representative measurements exist.

## Implementation and verification sequence

1. Specify typed request/result and capability contracts from the existing scene
   model. Build the smallest useful Python reference workflow and shared fixtures.
2. Add a local hardware renderer through the same injected interface. Prove Config
   substitution reaches the consumer and missing hardware fails explicitly.
3. Run numerical/image parity and end-to-end timing on the same fixtures; retain
   results under `build/benchmarks/`. Label unrun GPU tests as unverified.
4. Profile remaining CPU time. Add C kernels only for measured hotspots and rerun
   parity, boundary/error, memory ownership and performance checks.

The current embedded WebGL container viewer is a preview foundation, not the new
Python renderer interface. The native inspection Renderer interface now has a Python reference and an optional
Metal implementation preferred by default through Config. scripts/render_study.py
explicitly selects Python for its baseline. The user-run Apple M5 Max report passed
18 constant-surface samples, including Metal parity and timing budgets. Broader
scenes, peak memory and visual acceptance remain unverified. No C kernel is implemented.

Workflow: [DI ownership](../../.cursor/skills/di-config-ownership/SKILL.md).

## Shared dielectric transport

New glass optical renderers must consume geometry-independent dielectric
parameters: refractive index and RGB absorption per metre. Closed shells supply
inner/outer boundaries; material colour must not select separate transport
algorithms. Scene intersection must include other glass instances so reflected
and transmitted paths may cross multiple objects. Renderer quality limits and
unsupported media/roughness features must be explicit. The reusable
``DielectricMaterial`` contract is implemented; the local WebGL triangle-BVH
prototype consumes it. Legacy inspection renderers are not yet migrated.

## Film optimisation evidence

- **PERF-09 — Matching quality and representative work:** Optimisation parity
  MUST use equal aperture/film samples, shutter samples, glass-path budgets,
  adaptive policy, seeds and other image-affecting options. Normal/128 versus
  High/256 is a quality study, not an implementation-parity test. Measure reduced
  budgets separately with explicit visual review. Benchmark sets MUST cover
  expensive and inexpensive views, optical overlap, extreme DOF, weather/particle
  peaks and camera transitions, including adjacent frames for temporal artifacts.
  A passing opening clip MUST NOT establish whole-film acceptance.
- **PERF-10 — Attribution:** Profiling MUST distinguish CPU preparation, transfer,
  command submission, GPU waits, completed GPU execution, readback and encoding.
  GPU optimisation studies SHOULD add timestamps/counters for individual passes.
  Use equivalent instrumented conditions and report measurement overhead. Wait
  duration MUST NOT be labelled utilisation; device allocation MUST NOT be labelled
  total peak system memory. Mark unavailable metrics as unavailable. Use section
  timings and distributions, not just a single average, to prioritize work.
- **PERF-11 — Reuse and ownership:** Persistent resources and cached computations
  MUST declare their dependencies, invalidation keys, lifetime and memory budget.
  Include scene/material/geometry, lights, camera or time only as applicable to
  the cached quantity. Reuse MUST verify those keys; file existence is insufficient.
  Overlapped submissions MUST prevent CPU mutation or resource release before
  dependent GPU work completes, including cancellation/error paths. Selective
  ray shortcuts MUST retain declared behavior for edges, grazing incidence,
  near-coincident surfaces and different media; exercise these cases against the
  reference before bypassing compatibility handling.

Acceptance anchors: compare an optimisation at equal settings and a separate
quality reduction; inspect representative adjacent-frame residuals; invalidate a
cache after changing each declared dependency; interrupt an in-flight workload
without buffer reuse corruption; report per-pass timings or their absence.

The completed private rain film is evidence for its particular Metal pipeline,
not broad acceptance of the public inspection-renderer interface. Its mean GPU
wait dominated CPU preparation, supporting GPU profiling before introducing C.
Per-pass attribution and hardware utilisation remain unmeasured.

Workflow: [production rendering](../../.cursor/skills/production-rendering/SKILL.md).

- **PERF-12:** Before accepting a traversal optimisation, exercise adversarial
  intersections and path-dependent sampling. Compare matched lossless sequences
  against declared spatial, temporal and peak residual limits. Preserve failing
  coordinates for replay. Do not filter the compared frames.

- **PERF-13:** Separate device discovery, backend selection and execution.
  Reject unsupported features before rendering. Report any opt-in CPU fallback.
- **PERF-14:** Inject pose sampling, geometry acceleration, traversal and ray
  verification independently. Bound exact work and expose corrected decisions
  before shading. Verification applies to the supplied geometry precision.

- **PERF-15:** NVIDIA inspection execution requires an explicit remote target
  for SSH, bounded ephemeral compilation, an idle check, verified local
  delivery and separate device and transport measurements. Fail closed.

- **PERF-16:** Optical batches must preserve sample order and scene ownership,
  bound device work and output size, record numerical replay counts, and
  reject mismatched checkpoints. Reduced scene studies cannot certify film parity.
