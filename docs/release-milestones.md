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

[Story sequence, render experiments and production gates](living-environments.md)

**Demonstration:** *Reed Bed* (working title), a continuous 3–4 minute time-lapse
with a working cut of 3:30.
Open close on seeds on plain soil. Zoom out as the sprouts emerge and grow
into spring draba and scarlet pimpernel among sparse, low grasses. Follow
one scarlet flower as it develops into a lidded capsule.
Return to real time as the pod opens and its seeds fall onto the soil.
End at the opening scale with the new seeds at rest.

**Groundwork now:** immutable weather keys, seeded spatial gusts, seekable wind/rain/
cloud state, analytic rainfall accumulation and versioned cache dependencies.
World space is right-handed Z-up; camera-relative directions must be transformed
by the scene author. Consumers share the timeline rather than separate clocks.

**Next build sequence:**

1. **Seed swelling, germination and early growth.** Follow one scarlet
   pimpernel from a resting seed on damp soil through its first expanded
   true leaves in one continuous render. Review the pullback alongside a
   fixed view. See the [acceptance criteria](requirements/stories/modeller-grows-plants.md).
2. Extend the same growth system to spring draba and stagger the patch.
   Continue into mature branching, flowering and pod development. Keep
   the same plant anchored and the flower-to-pod transition legible.
3. Test the pod split, seed release, descent and soil contact at close range.
   Compare the final seed and soil scale with the opening frame.
4. Check motion at shutter time across raster and ray views. Use shared weather
   for secondary movement if needed. Keep the storm, runoff and material
   wetness experiments separate from this film’s acceptance criteria.
5. Build the production, request the matching Submediant handoff, capture a card
   with stills/experiments and run the same recovery/delivery gates as milestone 1.

No fluid solver, dynamic acceleration structure, GPU vegetation migration or new
finished film is implied by the timeline foundation.
