# Roadmap

## Implemented

- Typed asset definitions, validated parameters, scene placement, and game manifests.
- Typed textures, shaders, lights, cameras, worlds, and scene-look production.
- Container mesh construction, OBJ export, and a portable HTML/WebGL preview.
- Reproducible container GLB packs with PBR materials, source snapshots, CC BY
  attribution, hashes and optional OBJ; procedural texture baking is pending.
- pyiv CLI/Config and a local MechaHarness parameterized-asset recipe.

- Constructor-injected native inspection renderer with a deterministic Python
  reference and preferred macOS Metal implementation. M5 Max study parity passed;
  textures, authored lights and full optical effects are unsupported.

## First official scene

[Scene 001 — Tasklight](../scenes/001_tasklight/SCENE_BRIEF.md) is the first
reference-led production: drawer-equipped steel desk, articulated task lamp and
hollow amber bottle. The initial mesh/material/rig pass is available; native
authored-light rendering, refraction, absorption and caustics are the next gates.

## Production checkpoint — 2026-12-13

The private rain production has completed a 216-second, 5,184-frame Metal film
with its soundtrack at Normal/128. Scene v1 pins its source and score; the
Lowbank peach tin joins the masthead. This does not imply the public inspection
renderer supports all of the private pipeline's features. The original run lacked verified resume. New recovery/delivery and diagnostic
profiling work, along with remaining visual acceptance, is tracked in [production requirements](requirements/production-rendering.md).

## Ordered rendering features

The [research adoption assessment](research/2026-12-13-rendering-adoption-assessment.md)
accounts for every item in the supplied digest, separates goal overlap from implementation fit, and
sets the accepted feature order. All RF items are planned; existing private
implementations are starting points for their stated extensions.

1. **RF-01:** Per-pass profiling and representative benchmarks.
2. **RF-02:** Resident resources, batching and coherent GPU work.
3. **RF-03:** Query-specialized ray traversal and data layouts.
4. **RF-04:** Shared instances and dynamic acceleration structures.
5. **RF-05:** GPU sample allocation and independent effect budgets.
6. **RF-06:** Dependency-aware surface and lighting caches.
7. **RF-07:** Shared multi-bounce transport and photon caustics.
8. **RF-08:** Temporal visibility and history validity.
9. **RF-09:** ReSTIR DI/GI/PT and compatibility-guided reuse.
10. **RF-10:** Clustered geometry and changed-region updates.
11. **RF-11:** Cage-deformed ray-traced vegetation.
12. **RF-12:** Sparse auxiliary spatial grids.
13. **RF-13:** Asset streaming and delivery optimisation.
14. **RF-14:** Browser compute preview and resource interchange.
15. **RF-15:** Explicit denoising and neural reconstruction/upscaling.
16. **RF-16:** Experimental geometry-conditioned generative preview.

Use each item's dependencies and exit criteria; record evidence for any priority
change. Source verification is a feature's first task where evidence is incomplete.
Do not adopt a candidate that fails its image, timing, memory or fidelity gates.
Unselected integrations are outside this queue; their transferable intent remains
in its mapped feature. Reference algorithms are inspiration, not mandatory designs. See
[adoption requirements](requirements/rendering-research-adoption.md).

Public production interfaces, procedural animation and general scene delivery
remain integration work. Reliability gaps such as tested resume continue alongside
this optimisation queue rather than waiting for experimental reconstruction.

Keep new personal creative work under `local-assets/` (preserve existing `projects/` paths), derivatives under `build/`, and
small redistributable examples in the tracked tree.

Film/pose extraction is excluded from core scope; future plugin adoption is deferred.

## Production-led releases

[Release milestones](release-milestones.md) groups the queue into **Efficient,
dependable rendering**, followed by **Living environments**, each with a roughly
three-minute demonstration. The current slice implements verified frame recovery,
delivery checks and paired profiling in the private pipeline, plus reusable
checkpoint/cache/measurement primitives and deterministic weather authoring in
core. General backend promotion and new demonstration films remain release gates.
