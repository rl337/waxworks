# Rendering research adoption

## Motivation and ownership

External rendering research informs Waxworks features but does not establish
compatibility, correctness or a speedup for our scenes. The renderer owner
implements candidates; the production reviewer validates them; the planning
owner maintains source decisions, dependencies and priority.

## Requirements

- **RDA-01 — Intent before mechanism:** A reviewed digest MUST record each
  reference's problem/intent, overlap with project goals, transferable principle,
  a possible project-native response, and implementation decision separately.
  Distinguish stated intent from our inferred interpretation. Different hardware,
  engine, language or representation MUST NOT alone reject the inspiration.
  Reject an entire reference only after documenting why its purpose does not
  overlap the project. Missing evidence is a separate state. Preserve the original
  digest and its source revision; map retained intent to a planned feature or
  explicitly labelled hypothesis without treating its mechanism as mandatory.
- **RDA-02 — Accepted plan:** RF-01–RF-16 in the
  [2026-12-13 assessment](../research/2026-12-13-rendering-adoption-assessment.md)
  are planned features, not implemented capabilities. Work MUST follow their
  dependency-respecting priority order. Record blocked prerequisites and any
  reorder justified by profiling or user direction. Failed correctness/fidelity
  gates MUST NOT be bypassed to complete a roadmap item.
- **RDA-03 — Source and platform gates:** Before adopting an implementation,
  verify its primary source, version, licence, required APIs and actual target
  device support. Quote benchmark conditions separately from Waxworks results.
  Unverified figures MUST NOT become acceptance targets or performance promises.
  Native Metal remains preferred; browser paths remain preview/gallery features.
- **RDA-04 — Fidelity and modes:** Preserve editable mesh/rig/material sources,
  physical lens/shutter evaluation, score timing and raw reference output.
  Sampling changes, temporal reuse, denoising, upscaling and generative previews
  MUST be explicit modes with their own comparison and temporal/fidelity gates.
  They MUST NOT silently alter a production preset or synthesize delivery frames.
  History reuse MUST define invalidation and deterministic random-access/resume
  behavior, including unsupported specular, lens and shutter path classes.
- **RDA-05 — Adoption boundaries, not inspiration exclusions:** Native game-port
  work, Unreal patches, latency SDKs, synthetic final-frame generation and trained
  reconstruction replacing authored meshes are not selected implementations.
  Direct DXR/Vulkan/CUDA/proprietary RTX backends are not authorized by this plan.
  Their goals and design principles MUST still be assessed under RDA-01: responsive
  authoring, efficient scheduling, representation/traversal co-design and work
  reuse can be addressed differently in Waxworks. A feature MUST describe our
  intended outcome and evidence, not require copying the reference implementation.

## Acceptance anchors

1. RDA-01–02: Every item separates intent, overlap, adaptation and adoption; every retained idea has
   a stable feature ID, priority, dependencies, owner and observable exit criteria.
2. RDA-03: Each candidate records verified sources and unknowns, runs capability
   probes and produces representative same-quality measurements under PERF-06–11.
3. RDA-04: Render static and temporal references with camera/focus changes, optical
   overlap, small labels, particles, changing illumination and scored contacts.
   Show raw and processed output separately; no automatic production adoption.
4. RDA-05: Platform-specific references can produce a project-native experiment
   without an SDK dependency. Whole-reference rejection cites lack of goal overlap,
   not platform incompatibility. No reference implementation becomes mandatory
   merely because its intent was retained.

Status: scope and ordered plan captured; new RF implementation remains pending.
Existing private rendering work is described within the plan, not counted twice.

Workflow: [production rendering](../../.cursor/skills/production-rendering/SKILL.md).
Related: [performance](rendering-performance.md),
[production rendering](production-rendering.md), [source editions](asset-workspaces.md).
