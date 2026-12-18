# Modeller grows plants

- ID: `modeller_grows_plants`
- Persona: `harlan_jessop` — botanical modeller

As Harlan, I want to grow a patch from individual seeds without swapping visible meshes.

## Acceptance

- LIVE-03 — Keep root anchors and organ IDs stable through emergence, branching, flowering, fruit and drying. Distinguish species evidence from inferred transitions.
- Test four growth habits, staggered neighbours, wind and an isolated plant. Compare fixed and moving views. Check that the same flower bears the final fruit and no attachment slides.

See [the exploration plan](../../living-environments.md) for evidence and open work.

### First animated mesh

Sample an anchored stem and two folding leaves at frame and shutter times.
Ensure names, material roles and triangle indices survive a seek. Reject
incompatible topology before interpolation. Compare the exact vertices
offered to inspection and ray geometry before attempting GPU acceleration.

### Combined milestone · Seed to first true leaves

- Render one scarlet pimpernel continuously from swelling through coat
  rupture, root entry, shoot emergence, unfolding cotyledons and expansion
  of the first true leaves. Show the next growth at the tip. An isolated
  sprout clip alone leaves this milestone open.
- Track the seed coat, root, stem, cotyledons and true leaves separately.
  Preserve plant identity, the established root anchor and displaced soil
  through changes in growth rate. Check for visible swaps or sliding.
- Compare a fixed view and the macro pullback at matching biological ages.
  Inspect buried root contact separately. Seek back across coat rupture
  and leaf emergence and reproduce the same poses and attachments.
- Record the reference basis for each transition, especially coat release.
  Hand the rooted juvenile pose to maturation. Flowering and fruit remain
  later acceptance checks for LIVE-03.

### Curve deformation and vertex weights

- Author one straight indexed mesh through the root and stalk. Keep shared
  vertex IDs, normals and masks across the collar. Use face labels to
  inspect the root and shoot separately without cutting the surface.
- Drive bending and growth with a sampled path and independent cross-section
  scales. Anchor roll and verify that replaying a pose preserves attachment
  positions and orientation. Keep leaves attached as stem segments elongate.
- Apply overlapping weights to deformation and material response. Verify
  that a second operation preserves unrelated weights and connectivity.

### Seed orientation and emergence

- Seat each patch grain against the rendered soil. Inspect the opening from
  the side for daylight and check the hidden pre-emergence organs.
- Start a slender radicle in the seed's local direction and turn it down
  without sliding the buried tip. Let the shoot turn up from the same seed.
  Compare opposing orientations, including both grasses, and preserve the
  established mature poses and organ topology when seeking.

### LIVE-03 — Scarlet pimpernel macro pass

As Harlan, I want to follow the same stamens through the Reed Bed camera
handoff. Seek 125–128 s at 24 fps and inspect the eye, petal colour and
silhouettes on both sides. Require stable powder grains and tapered filament
hairs in object space, continuous lighting, and no extra geometry on distant
plants. A requested missing representation falls back to the nearest lower
authored level, or the lowest available. Review backlighting and highlights
separately from physically validated scattering and caustics.

For each macro asset record a fresh whole-object reference pass, including
non-featured surfaces and life stages. Document unknowns before modelling.
In automatic mode compare resolved features in delivery pixels. A large
blurred silhouette alone must not trigger macro. Verify the same framing at
different sampling factors, out of focus, and outside the frame.

### LIVE-03 — Pimpernel surface continuity

As Harlan, compare the same camera and seed with and without fine surfaces.
Check the split seed, cotyledons, shoot, true leaves, bud, open flower,
persistent calyx, drying lid and released seeds. Keep surface features in
organ coordinates through motion. Resolve optical detail independently of
extra geometry. Check blur, offscreen rejection, energetic response to
backlighting, seam continuity and cost. Distinguish thin-sheet approximation
from measured scattering and refractive caustics.

### LIVE-03 — Macro infrastructure across moving subjects

Compare a moving seed, bending flower and tracking camera with stationary
controls. Check foreground coverage at depth jumps without staining focused
pixels. Compare opaque and transmitting grains at matched thickness under
front and back light in both painted sediment and mesh shading. Record
per-object timings, counts and buffer sizes without changing the image.
Separate measured backend parity from unavailable hardware.
