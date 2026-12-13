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
