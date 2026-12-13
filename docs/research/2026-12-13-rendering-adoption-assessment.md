# Rendering research: scope decisions and feature order

Decision date: 2026-12-13. Scope authorized by Richard: assess the entire digest,
assess intent before rejecting an idea, retain inspiration where its purpose overlaps
Waxworks goals, and plan project-native responses in priority order. Updated after
Richard clarified that platform mismatch is not a reason to discard inspiration.
This assessment does not claim the features are implemented.

Input: [Grok's original digest](2026-12-13-yearly-top-3d-rendering-optimization.md),
retrieved unchanged from remote main at `cc3abdd9cd583fd3533d67f2d7c83a7af1649b60`.
The digest is a discovery list, not verified benchmark evidence. Every named item,
practical bullet and recurring theme is accounted for below. Source mechanisms are
examples, not implementation prescriptions. Distinguish retaining an objective
from choosing the source implementation.

## Scope and evidence

Waxworks owns explicit authored meshes, materials, rigs, camera optics and
sample-precise audiovisual productions. Native Metal is the production target;
browser rendering is a preview/gallery target. We preserve Python authoring and
constructor-injected backends. No Unreal migration, game-port project, image-based
scene reconstruction or replacement of scored picture frames is planned.

Evidence labels: **primary checked** means an author/publisher source was read;
**partial** means the underlying technique is sourced but the particular post or
speed claim is not established; **unverified** means the digest supplies too little
primary evidence. Unverified does not mean false or out of scope. Relevant ideas
remain planned, with source/API/license verification as their first task.

## Intent-first assessment

For each reference, ask: what cost, limitation or user experience is it trying to
improve; does that purpose overlap ours; what principle transfers; and what is the
smallest Waxworks-native experiment that tests it? Only then choose implementation.
The intent column below is our interpretation of the supplied material, not a
claim about an author's unstated motives. For unverified posts it remains a
hypothesis to check. Keep that distinction when writing feature tasks.

Examples: competitive latency work suggests responsive scene editing and bounded
queues; frame generation suggests decoupling interaction feedback from expensive
render cadence; VoroTracing suggests co-designing derived representations and
traversal for optical effects. None requires adopting the original SDK, generating
final film frames, or abandoning editable meshes. Unreal fixes can reveal resource
or scheduling costs that a native Metal backend must address differently.

## Complete digest disposition

| ID | Digest item | Interpreted intent / goal overlap | Waxworks direction and implementation boundary | Planned feature | Evidence |
| --- | --- | --- | --- | --- | --- |
| D01 | AMD tetrahedral cages and TetCageAPI | Reduce the cost of independently deforming detailed objects | Plan cage deformation for dense vegetation; adapt the method, not a new DXR/Vulkan backend | RF-11 | Primary checked [S1]; supplied samples are not a Metal implementation |
| D02 | ReSTIR PT Enhanced | Obtain more useful lighting information from each expensive sample | Plan reservoir-based path reuse, reconnection, duplication control and unified DI/GI experiments | RF-09 | Primary checked [S2]; no inherited speedup promise |
| D03 | Compatibility-guided ReSTIR neighbors | Reuse information only where it remains relevant | Plan geometry/material/path-aware spatial reuse | RF-09 | Primary checked [S3] |
| D04 | RTX Mega Geometry | Make detailed geometry affordable by reusing smaller units | Retain reusable geometry-cluster inspiration; direct NVIDIA-specific API integration is not selected | RF-10 | Partial; Microsoft describes the vendor relationship [S4] |
| D05 | Microsoft Clustered Geometry / Partitioned TLAS | Update changed regions instead of rebuilding unrelated work | Plan Metal-native scene partitioning and changed-region updates; DirectX backend adoption is not selected | RF-04, RF-10 | Primary checked [S4, S5]; no claim of Metal feature equivalence |
| D06 | GenSS generative supersampling | Make sparse observations useful for fast visual feedback | Plan an opt-in experimental preview reconstruction feature, never an automatic film default | RF-16 | Primary checked [S6]; research prototype, cost and fidelity unproven for our scenes |
| D07 | Variable Rate Ray Tracing / MW4 | Spend work where instability threatens visible quality | Plan GPU ray-budget allocation and instability detection; apply predictable-work principles to authoring previews rather than game integration | RF-05, RF-08 | Primary checked course description [S7] |
| D08 | VoroTracing | Co-design representation and traversal to retain optical flexibility | Plan co-designed derived render representations, traversal and locality while preserving authored source meshes; trained novel-view reconstruction is not selected | RF-02, RF-03, RF-10, RF-12 | Primary checked author repository [S8]; its representation is not ours |
| D09 | Unnamed Chinese 59% ray-tracing claim | Avoid repeatedly discovering similar spatial relationships | Identified as BMA; plan an exactness-preserving software-traversal study, not a change inside opaque hardware BVHs | RF-03 | Primary checked paper [S9]; CPU Embree study, not demonstrated Metal acceleration |
| D10 | three-mesh-bvh GPU performance doubling | Reduce traversal and memory overhead for interactive queries | Plan relevant BVH layouts, query types and browser traversal improvements; do not promise 2x | RF-03, RF-14 | Partial; upstream changes checked [S10], specific doubling post not established |
| D11 | WebGPU / Three.js path tracers | Make rich rendering accessible in the browser | Plan a capability-tested compute preview alongside the existing browser path | RF-14 | Primary checked author demo [S11]; it dates to 2024, outside the digest's stated year |
| D12 | @idobbins billion-voxel scene | Make large spatial workloads sparse, coherent and bounded | Plan sparse spatial work and auxiliary grids; reproducing the showcase or replacing authored mesh sources is not selected | RF-12 | Unverified performance claim; no exact post/code in digest |
| D13 | @zivnadav custom UE path-traced lighting | Combine convincing light transport with usable feedback speed | Plan native multi-bounce transport, photon caustics and dynamic acceleration; Unreal/DLSS integration is not selected | RF-04, RF-07 | Unverified post claims; use existing Waxworks optical references and source verification |
| D14 | @anxuanng 16k mesh-copy instancing | Avoid paying full geometry cost for repeated objects | Plan shared mesh instances and GPU instance submission, not a target tied to that FPS claim | RF-02, RF-04 | Post unverified; Metal instancing independently supported [S5] |
| D15 | Static batching | Amortize repeated submission and state work | Plan/promote pass-aware batching and culling without breaking transparency/material boundaries | RF-02 | Existing private pass lists; broader claim is generic |
| D16 | Vertex-shader animation | Evaluate motion near its consumer without repeated CPU transfers | Plan/promote shared GPU animation evaluation with consistent ray-visible geometry | RF-02, RF-04 | Existing private grass/debris work; not yet a general contract |
| D17 | Time-sliced streaming | Prevent asset loading from causing long interaction stalls | Plan bounded asynchronous asset decode/upload and explicit readiness | RF-13 | Generic digest suggestion, no quantified benefit established |
| D18 | gltfpack | Reduce delivery and processing costs while retaining useful detail | Plan an optional licensed asset-optimisation adapter and fidelity checks | RF-13 | Tool/version/license review remains an implementation prerequisite |
| D19 | Frame generation / Reflex / competitive latency | Keep interaction feedback responsive when expensive rendering lags | Plan latest-state scheduling, bounded queues and optional history-based interaction feedback; SDK adoption and synthetic final frames are not selected | RF-02, RF-08, RF-15 | Intent overlaps interactive authoring; specific performance claims remain unverified |
| D20 | Neural upscaling / ray reconstruction / Cyberpunk and Apex claims | Recover useful visual quality from a constrained render budget | Plan portable, explicit denoising/reconstruction modes; retain the quality-per-budget objective without assuming game integration or RTX support | RF-15, RF-16 | Partial through [S6, S11]; game claims unverified |
| D21 | GTA VI PC reverse-engineering / port optimisations | Find and remove bottlenecks when workloads meet a different platform | Retain profiling-led adaptation, resource-binding reuse and GPU-driven geometry; the game port and its patches are not selected | RF-01, RF-02, RF-10 | Unverified game claims; no such code needed |
| D22 | Apple Silicon UE5.9 core routing, memory, MetalFX, VSM fixes | Align scheduling, memory and rendering work with the target machine | Plan target-native scheduling, resource profiling and reconstruction; use evidence before affinity changes, without adopting Unreal patches | RF-01, RF-02, RF-15 | Version-specific claims unverified; native API support must be probed |
| D23 | Hardware/software co-design: BLAS refit, two-level BVH, any-hit, Russian roulette | Choose representations and query work together with hardware behavior | Plan explicit query contracts, instanced update policies and statistically tested path termination | RF-03, RF-04, RF-07 | Metal instancing/refit checked [S5]; other methods require dedicated studies |
| D24 | Recurring spatiotemporal reuse and neural reconstruction | Avoid recomputing information that remains useful across samples | Plan separate reusable history and reconstruction capabilities with strict rejection rules | RF-08, RF-09, RF-15, RF-16 | [S2, S3, S6]; ordinary single-layer reprojection is insufficient for our glass/DOF |
| D25 | Cross-API texture sharing experiments | Avoid unnecessary copies and ownership transitions between consumers | Plan portable resource interchange and capability probing for previews; test actual sharing capabilities rather than assuming browser access to native allocations | RF-14 | Unverified interoperability claim; copying is an explicit baseline |
| D26 | Dynamic geometry memory/update costs as a recurring theme | Make scene update costs follow the amount of actual change | Plan measured instancing, changed-region updates and cages, not an assumed current bottleneck | RF-01, RF-04, RF-10, RF-11 | [S1, S4, S5] |

All 26 references retain a goal-level connection after this review. No whole
reference is rejected merely because its hardware, engine or representation differs.
The earlier blanket exclusion of competitive-latency/frame-generation inspiration
is withdrawn. Concrete integrations listed as “not selected” remain outside the
current implementation plan; they are not judgments that the references lack value.

If a future reference has no overlapping purpose, record that goal-level reason
before rejecting it. A speculative overlap should be labelled as such, not inflated
into a compulsory implementation. A planned feature owns the Waxworks outcome;
its algorithm can change as experiments reveal a better way to achieve it.

## Priority order

All RF items below are **planned**. A prototype, source check or capability probe
is the first milestone of a feature, not a substitute for its eventual implementation.
Dependencies are listed by RF number. Failed acceptance leaves a feature blocked
or experimental; it does not silently change this scope decision.

The completed film averaged 2.94 seconds/frame: CPU preparation 0.158 seconds and
GPU wait 2.69 seconds. Sections ranged from roughly 1.16 to 4.03 seconds/frame;
Metal allocation stayed near 675 MB. These measurements prioritize GPU attribution
and work reduction. They do not show GPU utilisation, peak RAM or an AS-update
bottleneck. Earlier temporal reuse deferral is superseded for *planned development*
by this decision; the existing film/reference path remains unchanged.

### RF-01 — Per-pass profiling and representative benchmark suite

Priority 1. Dependencies: none. Owner: renderer instrumentation / production CLI.
Add capability-tested GPU timestamps/counters for opaque, glass depth, glass
shading, particles, accumulation/resolve, acceleration build/refit and cache work.
Record CPU/upload/wait/readback/encode separately, with instrumentation overhead.
Use existing opening, rain peak, focus transitions, overlap and inexpensive shots.
Exit: repeatable reports and p50/p95 section costs, unavailable counters labelled,
same images with profiling enabled, and no attribution of wait time as utilisation.
Estimate later priorities from these measurements; record any reorder explicitly.

### RF-02 — Resident resources, batched and coherent GPU work

Priority 2. Depends: RF-01. Owner: resource/submission backend.
For interactive authoring, add latest-state scheduling and bounded queues so stale
preview work cannot dominate input-to-visible latency. Measure that latency directly;
retain every required frame in offline film jobs. This adopts the latency objective,
not a competitive-gaming SDK.
Promote the private renderer's ring buffers, GPU debris, static material caches and
pass-specific lists into reusable injected components. Add stable resource-binding
caches, instance batching, conservative culling and coherent work ordering where
measured. Profile unified-memory access/storage modes without assuming zero-cost
sharing or adopting game-specific memory patches. Keep ray-visible motion consistent
with raster geometry.
Exit: unchanged fixed-quality images, cancellation/lifetime tests, stable memory,
and measured end-to-end gain without increased transparency ordering errors.
This extends existing private work rather than claiming it is all new.

### RF-03 — Query-specialized ray traversal and data layout

Priority 3. Depends: RF-01, RF-02. Owner: intersection backend.
Separate closest-boundary, opaque occlusion and transmittance queries. Evaluate
per-primitive data access, compact/coherent software BVH layouts and maintained
three-mesh-bvh ideas. Include BMA-inspired starting-node hints only with a proven
conservative recovery/full traversal path; reject probabilistic missed geometry.
Metal hardware traversal internals are not assumed editable. BMA validation is a
subtask after simpler measured query changes, not an immediate native replacement.
Exit: exact hit identity where defined, bounded edge/tangent/medium errors,
transparent shadows preserved, and timings against current selective-ray code.

### RF-04 — Shared geometry instances and dynamic AS lifecycle

Priority 4. Depends: RF-01–03. Owner: scene export / acceleration backend.
Separate shared mesh data from transforms and per-instance materials. Build Metal
instance structures, retain static geometry and refit modest deformation; rebuild
when topology changes or measured traversal quality degrades. Evaluate animated
plants, debris and vessel repetitions, including shutter times.
Exit: memory/build/trace comparisons, transform/material identity, motion parity,
changed-topology rejection and lifetime tests. Lower priority if RF-01 confirms
our current static scene gains little; remains a planned reusable capability.

### RF-05 — GPU sample allocation and independent effect budgets

Priority 5. Depends: RF-01–03. Owner: sampler / work scheduler.
Extend the existing convergence experiment into GPU work compaction and explicit
aperture, shutter and path budgets. Preview gets a bounded frame-work policy;
final rendering gets a declared error/quality policy. Protect small bright
caustics, thin foliage and scored droplets from premature stopping. Add temporal
instability feedback after RF-08, while initial sampling remains within-frame.
Exit: equal-budget comparisons plus separately reviewed reduced-budget results,
rare-highlight tests, bounded workload and no new structured DOF/grass artifacts.

### RF-06 — Dependency-aware surface and lighting caches

Priority 6. Depends: RF-01–03. Owner: material/lighting backend.
Generalize current surface-property bakes. Add cache domains, versioned dependency
keys and invalidation for weather, lights, geometry and time where relevant.
Prototype view-independent irradiance/radiance reuse separately from exact material
properties; retain direct evaluation for glass/view-dependent terms unless validated.
Exit: cached/uncached comparisons under moving clouds and wetness changes, forced
invalidation tests, memory budgets and combined-film timing. A static voxel alone
does not establish static illumination or view-independent transmission.

### RF-07 — Shared multi-bounce transport and photon caustics

Priority 7. Depends: RF-01, RF-03, RF-06. Owner: light transport.
Promote shared dielectric/light evaluation, correct medium boundaries, direct-light
sampling and photon receiver handling into reusable contracts. Evaluate throughput-
weighted Russian roulette with compensation rather than biased path truncation.
Keep any-hit opaque tests separate from colored transmittance. Reuse photons only
when their light/geometry/material dependencies remain valid.
Exit: hollow/liquid/multiple-bottle studies, receiver tint and caustics, energy and
statistical convergence tests, and scene-linear comparisons at declared quality.
This improves/generalizes existing private optics; it is not a claim of missing
all light transport in the completed film.

### RF-08 — Temporal visibility, history and sample validity

Priority 8. Depends: RF-04–07. Owner: temporal data / sampler.
Evaluate an optional low-latency interaction preview that reuses valid history while
fresh samples arrive. Decouple display feedback cadence from expensive sampling,
label stale/reprojected feedback, and discard invalid history immediately. Exact
scored delivery frames continue to use their declared render path.
Add instance/material IDs, motion/visibility data and history-reset reasons.
Track sample time and lens origin: foreground DOF, multiple refracted surfaces,
particle births and camera cuts cannot share a simplistic single depth history.
Initially reuse only domains with demonstrated correspondence; explicitly retrace
unsupported paths. Keep deterministic random access and chunk/resume warm-up rules.
Exit: moving-glass, focus-rack, cloud, rain and disocclusion clips without trails,
and consistent results for sequential versus checkpointed rendering.

### RF-09 — ReSTIR DI/GI/PT and compatibility-guided reuse

Priority 9. Depends: RF-05, RF-07, RF-08. Owner: sampling/light transport.
Implement reservoir infrastructure, then direct illumination, then GI/path reuse.
Study Enhanced PT's reconnection/duplication ideas and compatibility-guided spatial
neighbors as named variants. Derive the estimator and validity domains before
mixing lens/shutter samples or specular chains. Do not claim a raster lighting
reuse recipe automatically solves our dielectric paths.
Exit: statistically checked estimators and temporal clips against high-sample
references, error/time curves, deterministic history handling and explicit excluded
path classes. Report cost of reservoirs and validation, not only reduced ray counts.

### RF-10 — Clustered geometry and changed-region scene updates

Priority 10. Depends: RF-02, RF-04. Owner: geometry/acceleration backend.
Represent reusable bounded mesh clusters and spatial update partitions through
Metal capabilities or an explicitly measured portable implementation. Treat the
render representation as a derived product of authored meshes: choose layouts for
the actual traversal and optical workload instead of copying a research format.
Evaluate
Metal mesh/object shaders and indirect/GPU-driven scheduling where available;
never relabel a software
partition as hardware CLAS/PTLAS. Include cluster/LOD error limits for close glass.
Exit: detailed static/dynamic studies with image parity, update/build/trace memory
and timing, capability reporting and no silhouette, shadow or optical-boundary pops.

### RF-11 — Cage-deformed ray-traced vegetation

Priority 11. Depends: RF-04, RF-10. Owner: plant deformation / intersection.
Implement a Metal-oriented tetrahedral-cage experiment for dense wind/rain plants,
with dense rest geometry reuse and bounded ray/deformation mapping. Check the
published code licence before reuse; its DXR/Vulkan samples are references only.
Exit: agreement with explicitly deformed meshes for hit distance/normals/shadows,
conservative bounds, non-inverted cages, shutter-time correctness and measured
memory/update benefit on our own vegetation. Do not apply cages to rigid bottles.

### RF-12 — Sparse spatial grids for auxiliary queries

Priority 12. Depends: RF-04, RF-06. Owner: spatial cache / environment.
Add sparse occupancy or density grids for conservative coarse rejection, volumetric
weather and cache addressing. Preserve exact mesh tests for optical boundaries;
validate false-negative-free rejection before using it to skip intersections.
Exit: thin-glass and moving-leaf tests, grid-resolution error studies, changed-cell
invalidation and total cost including grid updates. Not a billion-voxel showcase,
physics engine or replacement for the editable mesh representation.

### RF-13 — Bounded asset streaming and delivery optimisation

Priority 13. Depends: RF-02, RF-04. Owner: assets / preview delivery.
Add time-sliced decode/upload and ready-state management. Evaluate optional gltfpack
compression/quantization with pinned tool version/licence and retained originals.
Constrain quantization using silhouette, shell thickness, normals, UV and label
fidelity, not just file size. Production waits for complete required residency.
Exit: load-time/size/memory measurements, cancellation, progressive preview without
invalid bindings and no partially loaded geometry in final film frames.

### RF-14 — Browser compute preview and resource interchange

Priority 14. Depends: RF-02, RF-03, RF-13. Owner: browser preview.
Evaluate a WebGPU compute/BVH path and transferable scene/material assets alongside
the existing WebGL preview. Start resource interchange with an explicit copy;
add sharing only where actual browser/native APIs support it. The shared goal is
lower end-to-end transfer cost; batching, ownership changes or fewer conversions
may solve it better than literal cross-API sharing. Preserve a labelled
capability fallback and shader/label/geometry consistency with native output.
Exit: supported-browser tests, unavailable-feature behavior, measured upload cost
and preview parity. Metal remains the native film renderer.

### RF-15 — Explicit denoising and neural upscaling/reconstruction

Priority 15. Depends: RF-05, RF-08, RF-14 for browser integration. Owner: reconstruction.
Add an optional reconstruction interface with raw output retained. Evaluate
non-generative baselines and available Metal-capable implementations before any
vendor-specific option. Declare changed sampling/resolution; inspect small type,
transparent layers, particles and moving highlights at final display size.
Exit: raw/reference/processed clips, temporal and semantic fidelity checks,
end-to-end cost including model inference and an explicit user-selected mode.
Reconstruction does not replace optical aperture/shutter integration.

### RF-16 — Geometry-conditioned generative preview

Priority 16. Depends: RF-08, RF-15. Owner: experimental preview reconstruction.
Implement an isolated GenSS-inspired candidate after checking source/model
availability, licence, Metal feasibility, memory and inference cost. Feed authored
geometry/lighting; retain the original scene and raw render as authority. No
synthetic frames or generated label lettering may silently enter film delivery.
Exit: distinct experimental mode and comparisons that preserve label text, object
count, geometry and scored contact timing; quantify hallucinations/flicker and
warm-up costs. If it fails fidelity or speed gates it stays experimental/blocked,
not the default renderer. Model-training infrastructure is not assumed available.

## Delivery and implementation policy

Use [production rendering](../requirements/production-rendering.md) and
[performance](../requirements/rendering-performance.md) gates for every slice.
Work in priority order, resolving listed prerequisites before dependent features.
A source-verification blocker must be recorded; move to the next ready feature
rather than adopting an unsupported claim. Reordering requires a recorded reason
from profiling, dependencies or user direction. None of the cited benchmark
multipliers are Waxworks forecasts. No new rendering implementation was added by
this planning change.

## Sources and verification notes

- **S1:** [AMD cages](https://gpuopen.com/learn/how-tetrahedral-cages-significantly-reduce-bvh-memory-usage/) and [TetCageAPI](https://gpuopen.com/learn/amd-worldmotion-tetcageapi/). Author descriptions checked; adaptation feasibility is still work.
- **S2:** [ReSTIR PT Enhanced](https://research.nvidia.com/labs/rtr/publication/lin2026restirptenhanced/). Publisher abstract checked; full estimator/implementation review belongs to RF-09.
- **S3:** [Compatibility-guided neighbors](https://research.nvidia.com/labs/rtr/publication/junkins2026compatibility/). Publisher abstract and code availability checked; no local reproduction yet.
- **S4:** [Microsoft clustered geometry preview](https://devblogs.microsoft.com/directx/clas-ptlas-preview/) and [DXR functional specification](https://microsoft.github.io/DirectX-Specs/d3d/Raytracing2.html). Native DirectX scope; not evidence of an equivalent Metal API.
- **S5:** [Apple Metal ray-tracing guide](https://developer.apple.com/videos/play/wwdc2023/10128/) and [ray-tracing documentation](https://developer.apple.com/documentation/metal/ray-tracing-with-acceleration-structures). Instance/refit concepts verified; device-specific probes remain required.
- **S6:** [AMD GenSS](https://gpuopen.com/learn/genss-generative-supersampling-research/). Publisher describes research-only status and residual flicker. No local model/runtime validation.
- **S7:** [SIGGRAPH course](https://www.advances.realtimerendering.com/s2026/). VRRT talk description verified; implementer must review slides/algorithm before adoption.
- **S8:** [VoroTracing author repository](https://github.com/zenseact/VoroTracing). Novel-view training representation verified; CUDA implementation is not a Waxworks mesh renderer.
- **S9:** [BMA paper](https://www.mdpi.com/2073-431X/15/6/363), DOI `10.3390/computers15060363`. June paper, November secondary coverage. Probabilistic traversal shortcuts require particular care with missed boundaries.
- **S10:** [three-mesh-bvh releases](https://github.com/gkjohnson/three-mesh-bvh/releases). GPU query/layout development verified; inspect exact code, release and licence when evaluating changes.
- **S11:** [H. Long's WebGPU project](https://c-none.github.io/ray-tracing-on-WebGPU/). Author implementation description verified; historical API limitations are not assumed to describe today's browsers.

The vague indie/game claims remain unverified: exact permalinks, code, settings,
hardware and timing definitions were not supplied. Their generic useful concepts
have explicit planned destinations above; their advertised FPS is not evidence.
