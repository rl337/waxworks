# Production-led release milestones

Each release groups related capabilities and has an approximately three-minute
production demonstration, with a permanent production card. Release numbers are
assigned only when scope and acceptance are ready; the names below are themes.

## 1. Efficient, dependable rendering

**Demonstration:** *After the Rain*, a new roughly three-minute edition/study using
Riverbed Resonance's established assets. Preserve the accepted 216-second original
and camera-following score. A changed camera or timeline needs a new audio handoff;
do not shorten or rearrange the existing mix automatically.

**Current implementation slice:** verified frame checkpoints/resume, pinned audio,
atomic delivery with stream/decode checks, representative paired profiling,
explicit cache dependency identities, existing resident buffers/pass lists and
selective ray traversal. Normal remains 128; High remains 256. No quality reduction
is hidden inside an optimisation.

**Evidence:** the [first study](research/2026-12-13-dependable-rendering-study.md)
records exact ten-frame image parity, a 1.145× measured single-slot improvement,
8.0% diagnostic overhead and real Metal recovery/delivery.

**Evidence gates:** corruption/cancellation recovery, source/config refusal,
matching-quality images, representative adjacent frames, measured instrumentation
overhead and verified delivery. Keep diagnostics separate from production mode.

**Remaining release gates:** general-purpose backend promotion of the private
resident-resource implementation; specialised opaque/transmittance query contracts;
low-overhead native counter sampling; further optimisations justified by the
measurements; author/review the demonstration and its score; visual acceptance.
RF-01–03 are not fully closed by adding recovery alone.

## 2. Living environments

**Demonstration:** *Reed Bed*, approximately three minutes moving from a calm,
backlit river margin through gusts and rain, then into a wet settling environment.
Include close vegetation, droplets on porous and nonporous materials, airborne
leaves and wider wind patterns. The title is provisional.

**Groundwork now:** immutable weather keys, seeded spatial gusts, seekable wind/rain/
cloud state, analytic rainfall accumulation and versioned cache dependencies.
World space is right-handed Z-up; camera-relative directions must be transformed
by the scene author. Consumers share the timeline rather than separate clocks.

**Next build sequence:**

1. Bind the weather field into production scene export; compare existing authored
   motion before changing the approved film.
2. Derive leaf, grass and debris response from shared weather with different drag
   and stiffness. Ray-visible positions must match raster positions at shutter time.
3. Add instanced geometry/update policies, then measured refit versus rebuild.
4. Add absorption, saturation, runoff and drying responses per material; rainfall
   accumulation alone is not surface wetness. Invalidate affected surface/lighting
   caches without invalidating unrelated static geometry.
5. Build the production, request the matching Submediant handoff, capture a card
   with stills/experiments and run the same recovery/delivery gates as milestone 1.

No fluid solver, dynamic acceleration structure, GPU vegetation migration or new
finished film is implied by the timeline foundation.
