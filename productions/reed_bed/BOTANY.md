# Botanical studies · Reed Bed

The patch is a staged composition. Regional flowering dates vary. Use draba
as the early cohort and pimpernel as the later one, with fruit and flower
overlap within each plant. Avoid a synchronised bloom. The measurements
below guide original meshes. Convert millimetres to metres at authoring.

## Spring draba · Draba verna (Erophila verna)

- [Minnesota Wildflowers](https://www.minnesotawildflowers.info/flower/spring-whitlow-grass)
  shows the seed, rosette, flower, sepals and fruit. Start with a slightly
  flattened golden oval about 0.5 mm long. Use rounded elliptic seed leaves
  per [INRAE](https://www2.dijon.inrae.fr/hyppa-a/erpve_ah.htm), then a
  ground-hugging rosette with branched hairs on the true leaves.
- Use an early test range of 50–100 mm for the bare flowering stems. Extend
  the cluster as it ages. Buds sit above open flowers and older fruits.
  Build four deeply split white petals per flower, each with a yellow base,
  around six stamens. At roughly 3 mm across it can look eight-petalled.
- [World Flora Online](https://www.worldfloraonline.org/taxon/wfo-0000677261)
  gives typical flattened fruits of 5–8 × 2–3 mm. Separate two valves from
  the central partition. Keep the spent silhouettes in the background.
  Confirm valve movement from live reference before animating a close-up.

## Scarlet pimpernel · Lysimachia arvensis (Anagallis arvensis)

- [IDTools](https://idtools.org/id/weed-tool/key/GrapeSeedKey/Media/Html/fact_sheets/Ana-arv.html)
  shows mature fruit, seed variation and coat details. Use 1–1.5 × roughly
  1 × 0.7–1 mm seeds, three to five angular faces, rough brown ridges and
  a darker basal scar. Reuse this shape family on both ends of the shot.
- [UC IPM](https://ipm.ucanr.edu/weeds-identification-gallery/scarlet-pimpernel/)
  shows seedling and branching habit. Build paired leaves on square stems.
  Put slender flower stalks at leaf axils. Use five orange-red lobes and a
  darker centre. [Cornell](https://cornellbotanicgardens.org/plant/scarlet-pimpernel)
  gives a flower up to 10 mm across and a stalk that bends back in fruit.
- Study [figure 3](https://www.jardibotanic-gombren.cat/docs/ANAGALLIS%20ARVENSIS.pdf)
  for the open capsule. Keep sepals, lower bowl and removable cap separate.
  Test 12 seeds first, at the low end of the [arable weed guide](https://farmpep.net/sites/default/files/2022-02/The%20encyclopaedia%20of%20arable%20weeds%20%282018%20edition%29.pdf#page=158).
  Verify packing against a scaled fruit before fixing the count. Let gravity
  carry seeds beneath the parent as [documented in the field](https://pmc.ncbi.nlm.nih.gov/articles/PMC7725749/).
  Cap trajectory, release timing and seed bounce still need motion reference.

## Ground cover

- [Early hair-grass, Aira praecox](https://linnet.geog.ubc.ca/Atlas/Atlas.aspx?sciname=Aira+praecox)
  gives fine, rolled blades about 0.5 mm wide. Use scattered small tufts
  on gritty margins. Choose short individuals from the documented 20–120 mm
  typical stem range. Avoid a uniform fringe.
- [Annual bluegrass, Poa annua](https://ipm.ucanr.edu/weeds-identification-gallery/annual-bluegrass/)
  gives contrasting folded blades with boat-shaped tips. Established clumps
  can reach 80–300 mm, so use only a few late-emerging juveniles in a
  slightly damper rear depression. Omit any that mask the flowers.

## First layout test · art direction, not field counts

For a 600 × 400 mm crop start with 24 draba rosettes in three irregular
groups, five pimpernels, 12 hair-grass tufts and three juvenile bluegrass
clumps. Aim for 15–35 mm of visible grass height and at least a third of
the ground exposed from above. Reserve a 40 mm wide bare strip beneath the
fruit and test the entire sightline from the moving camera. Randomise clump
positions within habitat masks, with stable IDs and minimum spacing. Keep
the focal plant, fruit and landing area explicitly placed.

At 3840 pixels across 600 mm, a 0.5 mm seed spans about three pixels.
At 15 mm it spans 128 pixels. Switch detail by projected size, preserving
the same silhouettes. Test an untextured capsule at a provisional 40 mm
drop height first. Free fall takes about 0.09 seconds without drag, just
two frames at 24 fps. Try 12× slow motion for about 26 frames of descent.
Start tracking before release. Check that at least one seed stays sharp
and visible through impact. Allow other seeds to tumble out of focus.

Use instanced meshes for attached organs and soil grains. Released seeds
become individual colliding particles with angular shapes. Use a shared
wind sample with different stiffness per species. Keep the soil quiet until
a root displaces grains or a seed lands. Check for floating roots, clipping,
focus jumps and grass occlusion before increasing population density.

## Reference use

The production manifest maps each study to its source and purpose. The
optional local gallery groups full-size links by species. UC ANR and UC IPM
images credit Joseph M. DiTomaso and Jack Kelly Clark. Minnesota Wildflowers
credits K. Chayka and Peter M. Dziuk. E-Flora BC credits Jamie Fenneman for
the photograph. Seed plates come from IDTools. Preserve all original rights.
Do not use reference images as textures or include them in asset packs.

## Whole-object macro reference pass

The identifiers below refer to the production manifest. These are modelling
notes, not claims of implemented geometry. Keep the same object through the
shot. Check attachments, undersides, joints and life stages even when the
nearest feature is a flower. Retain existing geometry wherever evidence or
optical resolution is insufficient.

- **Scarlet pimpernel** (macro-pimpernel, macro-stem, macro-sprout,
  pimpernel-filaments, pimpernel-pollen). Follow the seed through smooth
  triangular cotyledons with rounded ends, smooth spreading stems, opposite
  stalkless leaves and slender curved pedicels. Keep the five pointed sepals
  distinct from the petal bases. Restrict obvious violet hair to filaments.
  Use the hydrated pollen dimensions only as a scale proxy for exposed powder.
  Check the 3–5 mm spherical capsule and its lid against the seed-bearing
  stage. Need direct microscopy before assigning cell patterns to root,
  underside, stigma or seed coat. Avoid copying anther roughness to the style.
- **Spring draba** (macro-draba). Compare branching hairs around the rosette
  and lower stem against the bare upper stalk. Preserve the notches in the
  four petals, small sepals, flat fruit, valves and remaining partition.
  Verify seed relief separately. No pimpernel hair or pollen preset.
- **California poppy** (macro-poppy). Compare finely divided basal foliage,
  smaller upper leaves and stem junctions, the enclosing bud cap, open cup,
  stamens and long narrow fruit. Keep as field geometry in this take.
- **Early hair-grass and annual bluegrass** (macro-hair-grass,
  macro-bluegrass). Track sheath to blade, blade fold, tip, ligule and
  flowering head independently. Keep the fine compact hair-grass head
  distinct from bluegrass. Use juvenile forms in the clearing. Do not grow
  mature heads to add texture.
- **Female bumblebee** (macro-worker, macro-fur). Review antenna segments,
  eyes, mouthparts, thoracic pile, wing bases, veins, leg joints, tibial
  baskets, feet and abdominal plates. Branched hairs can retain loose pollen.
  Keep bare cuticle and packed loads separate. The hair images include other
  castes and species. Do not infer worker hair counts or facet pitch from them.
- **Ground and water** (macro-soil, macro-grain, macro-wet-stone,
  macro-drops). Follow a clod from crust to fractured face, pore and embedded
  grain. Use quartz microscopy as a shape analogue only. Preserve stone
  rounding and fracture relief beneath surface water. Distinguish darkening
  within porous material from a reflective film. Review the contact line,
  spreading rim, recoil and leaf motion together. No universal contact angle
  or measured optical constants follow from these sources.

### Shot budget

Only the featured pimpernel reproductive surfaces currently request macro.
The common 0.249 mm anther scale is a provisional proxy for this group.
Require 14 resolved pixels of radius at delivery resolution. Check each
organ separately against the frame and axial focus distance. The five-second
768 × 432, 24 fps study at 123–128 seconds used macro in 48 of 120 frames
versus 78 before gating. This measures selection only. Recheck at UHD and
inspect transitions before expanding to another object. Leave other assets
on their authored levels until a focus sweep and matched cost comparison
justify finer detail.

## Pimpernel surface study · 2026-12-16

1. Compared habit, node, sprout, open flower and capsule plates to the existing
   growth path. Retained the spreading branches, paired leaves, persistent
   calyx and lid release. No new time or load measurements.
2. Use pimpernel-stem-anatomy for the four-sided shoot and inherited blade
   attachments. Keep relief in the same longitudinal and transverse coordinates
   through growth. Use the existing drying front to change wall transmission.
3. Pimpernel-tubercles supports stellate coat bumps and a quieter hilum.
   Pimpernel-margin and pimpernel-gland-heads support the tiny pigmented tips
   along the margin. A dry mount does not establish fresh colour. The 52 µm
   gland length, vein spacing, seed pattern frequency, wall and tissue
   thickness, absorption, diffusion lengths and roughness are visual estimates.
   Root shading shares the shoot grid. No inferred root hairs or stomata.

Tenets for review: compare matched 768 × 432 stills with 2× linear sampling at
47, 55, 71, 81, 84, 125.5, 126, 126.7, 127, 199, 206, 211, 212.6, 215, 219 and
222 s. The 125–128 s approach also has a 72-frame motion study. The petal
folds, seed surface and drying seam are visible. A first UHD crop showed
angular grains, prompting a finer pollen silhouette above three pixels.
The revised 126.7 s UHD instantaneous frame took 6.12 s locally. Timing
excludes scene setup and encoding. Concurrent test load and instrumentation
confound the short runs. Repeat on the target device before budgeting.

The lens estimates camera movement over 1/60 s with a stationary subject.
It cannot infer motion of individual deforming or falling parts. Thin tissue
uses local diffusion, not measured volumetric transport. Clear height-field
caustics are a separate numerical control, not applied to opaque plant parts.

### UHD review predictions before iteration 1

At 3840 × 2160 with 2× linear raster sampling, inspect the original camera.
At 47 s expect irregular star-like seed bumps with a smoother attachment
(pimpernel-tubercles). At 81 s expect leaf veins to follow the blade
without metallic glare (macro-stem, inferred gloss). At 125.5 s look for
individual marginal glands, with no fringe across the petal faces
(pimpernel-margin). At 126.7 s expect fine powder and tapered violet hairs.
Without a calibrated optical reference, predict that overlapping hairs
remain distinct and cast attached shadows without stepped edges or halos.
At 211 s expect a fine continuous lid seam without a broad dark belt
(pimpernel-capsule, seam width inferred). Repeat failing views unchanged.

At native scale, first refocus exposed evenly polished-looking pollen.
Before refining the surface, predict subtle variation in the silhouette,
three subdued furrows and less light where a grain meets its support.
Use pimpernel-pollen for aperture count and approximate hydrated size.
The furrow depth, dryness, contact shading and coat contrast are inferred.

### UHD observations · 2026-12-16

Both passes used the same deterministic local native CPU scene, 3840 × 2160,
7680 × 4320 internal raster, production camera transforms, single instant
per still, normal lighting, DOF and shadow resolve. No temporal accumulation.
A used the original aim distance and pupil. B moved focus towards the seed
by 0.24 mm, anthers by 0.87 mm and capsule by 1.45 mm at peak. Peak pupil
multipliers were 0.28, 0.24 and 0.33 respectively. Smoothly eased across
the two boards. The seed and flower views include the final surface refinement.

| Time | Evidence at 1:1 | Local A / B seconds |
| --- | --- | --- |
| 47 | Coat remains streaky. Compare density and UV stretch with pimpernel-coat before accepting. | 1.824 / 1.867 |
| 81 | Control view. Veins follow the blade with no broad glare. Edge appears angular. | 1.287 / 1.357 |
| 125.5 | Glands difficult to distinguish against the background. Check the outer rim in a stationary side view. | 2.834 / 2.993 |
| 126.7 | Powder silhouette now rounded. Hairs separate but look coarse and the anther has radial pinching. Grain clumping and contact shadows need review. | 5.020 / 5.038 |
| 211 | Visible narrow seam, but the wall lacks fine mottling compared with pimpernel-capsule. | 2.339 / 2.461 |

Shared issue: using blur to select polygon roundness left sharp angular
edges on blurred surfaces. Use filtered density for particle activation and
pre-blur delivery size for contour subdivision. Review blur coverage at
depth discontinuities separately. Measured peak resident memory about
3.95 GiB per process. Timings exclude setup and output, one sample per
view, with varying background load. No selection counters or GPU measurements.
The 72-frame 768 × 432 preview at 24 fps checks framing and the focus join
only. Native motion, reverse angles and production shutter review remain open.
