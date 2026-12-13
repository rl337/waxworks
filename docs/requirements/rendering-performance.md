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
