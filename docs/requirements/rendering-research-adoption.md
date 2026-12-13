# Rendering research adoption

## Motivation and ownership

External rendering research informs Waxworks features but does not establish
compatibility, correctness or a speedup for our scenes. The renderer owner
implements candidates; the production reviewer validates them; the planning
owner maintains source decisions, dependencies and priority.

## Requirements

- **RDA-01 — Exhaustive disposition:** A reviewed digest MUST map every technique
  and bundled implementation claim to a planned feature or explicit scope
  rejection. Split portable algorithms from platform/engine integrations when
  their decisions differ. Missing evidence MUST be distinguished from being out
  of scope. Preserve the original digest and its source revision.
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
- **RDA-05 — Exclusions:** Direct game-port/reverse-engineering work, Unreal engine
  patches, competitive latency SDKs, synthetic delivery-frame generation, and
  trained novel-view reconstruction replacing authored meshes are out of current
  scope. Direct DXR/Vulkan/CUDA/proprietary RTX backend adoption is not authorized
  by this research plan. Retain portable concepts only in their mapped RF items.
  A future explicit scope change may revisit an exclusion.

## Acceptance anchors

1. RDA-01–02: Every digest item has a traceable decision; every retained idea has
   a stable feature ID, priority, dependencies, owner and observable exit criteria.
2. RDA-03: Each candidate records verified sources and unknowns, runs capability
   probes and produces representative same-quality measurements under PERF-06–11.
3. RDA-04: Render static and temporal references with camera/focus changes, optical
   overlap, small labels, particles, changing illumination and scored contacts.
   Show raw and processed output separately; no automatic production adoption.
4. RDA-05: Rejected product/platform integrations do not enter tasks or dependencies
   merely because their generic algorithm was accepted.

Status: scope and ordered plan captured; new RF implementation remains pending.
Existing private rendering work is described within the plan, not counted twice.

Workflow: [production rendering](../../.cursor/skills/production-rendering/SKILL.md).
Related: [performance](rendering-performance.md),
[production rendering](production-rendering.md), [source editions](asset-workspaces.md).
