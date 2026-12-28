# Living Environments · path to a continuous take

The working cut lasts 240 seconds at 24 fps (5,760 frames, numbered 0–5,759).
A cluster of storms crosses last year’s stubble. One uninterrupted camera moves
from the flooded plain to a germinating seed, through spring bloom and
visiting bees, then back out across this year’s dry stand. Keep a distinctive fork in a
crack and a worn stone visible on the way down and on the way back out.
See [the timed treatment](#4--animation-and-delivery) and the
[provisional Submediant cue sheet](reed-bed-cues.csv) with [lightning and thunder frames](reed-bed-lightning.csv).

[Eight stories and their acceptance criteria](requirements/living-environments.md)
define the target. The weather timeline, inspection renderer, production paths
and checkpoint machinery are existing foundations. None establishes that the
film can yet be rendered. Each step below produces evidence for the next.

## 1 · Build capabilities in small increments

| Order | Story | Build first | Disposable render test and decision |
| --- | --- | --- | --- |
| A | LIVE-01, 02, 06 | Rate curves, subframe sampling, camera target and lens control | Drop a marker through depth marks. Compare fixed and tracking views, then a focus pull with a foreground blocker. Require a readable fall and sharp impact. |
| B | LIVE-03, 04 | Persistent IDs, branching surfaces, growth and shared wind, local contacts | Push a flexible tapered shoot through the same loose, damp and crusted patch. Compare settled poses before and after seeking. Keep a fixed side view to distinguish growth from camera motion. |
| C | LIVE-03, 07 | Instancing, distance detail and animated geometry updates | Sweep from 15 to 600 mm across four stand-in growth habits. Compare silhouettes, shadows and reflections at shutter time. Reject detail popping or sliding roots. |
| D | LIVE-05 | Joint constraints, flexible stem, rooted strands, wing blur and pollen contacts | Land a weighted articulated stand-in on a spring. Check foot slip, stem recovery, hair compression and pollen transfer against backlight. A fly-by is a creative fallback requiring review. |
| E | LIVE-06, 04 | Capsule articulation, particle release and persistent soil | Compare two flat valves with a separate opening cap. Release angular solids over the patch from B. Check velocity continuity, collisions and final resting poses. |
| F | LIVE-07, 08 | Checkpoint all dynamic state, bound work, report unsupported features | Interrupt and resume a motion strip. Compare decoded frames with uninterrupted output. Price each shot from matching-quality samples before committing to a full run. |

Each implementation should expose the operation through shared actions, map
its story to acceptance tests, and save reviewable frames and measurements.
Use the Python baseline first. A production backend needs measured parity.
Keep experiments under the ignored production build directory. Record seed,
units, camera, rates, backend, quality, peak memory and elapsed time for each
production benchmark. Review failed trials before promoting any geometry.

## 2 · First exploration results

The [bumblebee study](research/bumblebee-study.md) covers the six worker patterns, pose controls and measured flower contact in the LIVE-05 trials.

Run `python scripts/seed_drop_study.py` in the installed development environment.
Review `build/productions/reed-bed/drop-study/report.json` and adjacent PNGs.
The CPU inspection renderer receives independent static 320 × 180 meshes.
A 1.3 mm sphere falls 40 mm from rest under 9.81 m/s², with a hard stop at
contact. The last sample is clamped to the endpoint. No drag or bounce.

| View | Playback | Frames including endpoints | Measured width | Vertical centre, pixels |
| --- | --- | ---: | ---: | --- |
| 90 mm fixed | real time | 4 | 4 px | 18, 49, 140, 160 |
| 90 mm fixed | 12× slower | 28 | 4 px | 18 to 160 |
| 15 mm tracking | 12× slower | 28 | 28 px | 90 throughout |
| 15 mm eased, scale marks | 6× slower | 15 | 28 px | 90 to 154 |
| 15 mm eased, scale marks | 12× slower | 28 | 28 px | 90 to 154 |

Fifteen repeated samples matched the original PNG hashes. The real-time version
jumps 91 pixels between adjacent frames. Slowing the fall helps timing but
leaves a tiny subject. Exact tracking enlarges it but removes all sense of
descent against a screen-fixed background. Stationary marks every 5 mm and a
camera that slows over the last 6 mm give the eye a reference. The marker
stays large and reaches the lower edge without leaving frame. Use the 12×
version for the first blocking pass. The scale ticks and final line are
visual references only. Next, test a true landing surface and rotation,
shutter samples and a focus pull on the production backend. These trials
provide no depth of field, deformation, contact, GPU throughput or
final-quality evidence.

## 3 · Asset work after the experiments

### First plant milestone · Seed swelling, germination and early growth

Follow one scarlet pimpernel on the chosen damp bed in a single take.
The current shoot study starts with plant geometry already under the soil.
This milestone begins above ground with a visible resting seed and ends
when its first true leaves have expanded and the next growth is visible.

| Beat | What the viewer should see |
| --- | --- |
| Swelling | The seed takes up water, changes shape and stays in contact with the same grains. |
| Germination | The coat splits and the first root enters the soil. Follow its path in a separate diagnostic view where the soil hides it. |
| Emergence | The shoot rises, displaces nearby crumbs and unfolds its seed leaves (cotyledons). Keep the coat visible until it settles or is naturally obscured. |
| Early growth | The stem lengthens and distinct true leaves expand from the growing tip. Ease the camera back to keep the plant and its soil landmark in view. |

Review the whole transition together using the [plant growth criteria](requirements/stories/modeller-grows-plants.md).
Use one biological timeline with variable rates. Keep the film’s opening
time allocation provisional until the continuous render has been reviewed.

### Next integration studies

1. Use the [Chico foothill study](research/foothills.md) for the composition. Render matched wide views of the cracked plain, peak bloom and dry
   stand. Choose terrain landmarks and camera height before populating
   the horizon. Extend the four-species patch with seeded clusters, gaps
   and staggered ages. Count visible individuals and check silhouette,
   memory and detail transitions at the horizon and at ground level.
2. Hold the wide frame as three cells form, overlap and disperse. Track the wetting
   front from first contact to connected pools. Keep the same water
   level at the start of the zoom. Let the water drain around the worn
   stone to reveal a partly buried seed already present in the dry shot.
3. Compare the two time modes on one patch in a silent preview. Then
   test a handoff between two workers in the crowd and a final handoff
   to one identified pimpernel. Keep the selected plant and its neighbours
   in the same simulation through seed release and drying.
4. Assemble the low-resolution take. Check the full time budget before
   increasing particle, hair or plant density.

## 4 · Animation and delivery

### Two ways to read time

**Real time.** Hold the daylight trend steady. Let gusts pass across the
field at normal speed. Reserve this pace for pollinator visits and the last gust.

**Time-lapse.** Sweep sunlight and shadows across the terrain. Roll from
warm low light to cool dim skylight and back over several screen seconds.
Use broad changes in colour and direction, avoiding abrupt full-screen
flashes. Keep detail in the dark ground. Shorten the wind rhythm and let
leaves flutter around their stems with a little motion blur. Sample a
shared gust field at each plant, keeping roots fixed. Compress visible
gusts less than biological time to avoid flicker. Keep a recognisable
rhythm across rain, growth and senescence even under cloud cover.

Ease rates at the boundaries. Resolve the final growth cycle into steady
daylight before a bee enters close focus. Resume the light sweep after
the last visitor clears the chosen flower. Keep sound on presentation
time. Review the changes muted before adding audio.

### The first green reveal

Let the audience discover how many seeds germinated together only when the
camera clears the first leaves. Preserve each neighbour’s age and position
through the lift. Match the opening ridge, stone and camera bearing before
starting the pan. Give this view the longest still moment of the growth
sequence. Save mass flowering for later.

Keep moonlit soil and the seedling readable through all seven nights.
Let moving shadows and shifts in colour carry most of the rhythm. At the
reveal, favour dense growth in damp seams and leave bare patches on stony
rises. Keep a few open gaps where standing water delayed emergence.

Use elapsed biological time for solar phase. The first week is a blocking
estimate. If the leaf pairs need longer, advance the clock and show the
extra days. Never force bloom on day nine. During the passage through
winter, integrate fast daylight cycles over the shutter when individual
days become unreadable. Keep the seasonal tilt and advancing growth visible.
Return to countable sunrises around bud formation. Maintain the same time
and lighting across the transition to real speed.

### Working cut

Times are start-inclusive and end-exclusive. The camera never cuts.

| Screen time | Mode | Picture and camera |
| --- | --- | --- |
| 0:00–0:10 | Time-lapse | Open on a mostly clear sky. Hold wide as one distant tower rises over the saddle. Beyond a clear apron of cracked clay, dense patches of broken grass, empty pimpernel cups and pale draba partitions flicker in the wind. A forked stem leans over the worn stone. |
| 0:10–0:19 | Time-lapse | Two flanking cells build alongside the first as it crosses the far ridge. Bursts of light spread inside different clouds. A fork briefly connects the bank to the bench. Scattered dark spots join along the cracks. |
| 0:19–0:29 | Time-lapse | A sliver of sunlight catches the wet seams. Overlapping cells fill almost the entire sky. Local glows overlap the rain rhythm. A closer fork lights the wet bench. Sheet flow carries loose chaff downhill and gathers in shallow pools on either side of the stone. |
| 0:29–0:38 | Time-lapse | The downpour joins the pools and bows the brittle stems. Sunlight returns through widening gaps. One last muffled flash lights the retreating cloud. The last wisps drift away. Hold the clear sky and its reflection on the wet ground. |
| 0:38–0:46 | Time-lapse | Follow the last drips into the reflected sky. Descend to the worn stone as the first night falls. Find one scarlet pimpernel seed wedged against the fork in the crack. |
| 0:46–0:58 | Time-lapse | Through the first dawn and into day three, keep the seed sharp. Watch the coat part and the root turn into the soil. Let neighbouring shoots move at the edge of focus. |
| 0:58–1:14 | Time-lapse | Track the same stem upward. Read the cotyledons and the next one or two pairs of leaves. Keep the horizon hidden behind the rising leaves until roughly day seven. |
| 1:14–1:20 | Time-lapse | Lift past a leaf edge into the light. Pull back to the opening saddle. Hold the matched view for two seconds as the eye finds a green plain broken by puddles and bare clay. |
| 1:20–1:30 | Time-lapse | Pan across the plain through two complete days. Let long shadows travel along the slopes and young grass bend in waves. Begin descending at the second morning. |
| 1:30–1:48 | Time-lapse | Slip between grass blades. Follow successive rosettes and rising flower stalks through the intervening weeks. Use the canopy to frame moving patches of light. Find a single draba cluster. |
| 1:48–2:00 | Time-lapse | Stay with one developing bud as its cupped sepals part and the folded white petals straighten. Other buds remain closed. Ease into real time in morning light before the first visit. |
| 2:00–2:08 | Real | Pull back from the white draba, cross the mixed canopy and settle on the scarlet pimpernel grown from our opening seed. |
| 2:08–2:18 | Real | A single worker inspects the pimpernel. Widen for the full swing, then come close as she relaxes and brushes pollen. |
| 2:18–2:24 | Real | Trail the same worker closely across the low canopy towards a golden California poppy. |
| 2:24–2:29 | Real | She lands inside the cup, which gives slightly and rebounds. Stay with her as she works the anthers. |
| 2:29–2:38 | Real | Hold over the second flower for two seconds as our worker pulls ahead. Pan and rise to reveal the other bees, then accelerate after her towards the poppy patch. |
| 2:38–2:46 | Real | Catch up beside her. She veers away from an occupied cup and finds an open one. A second worker follows into the patch. |
| 2:46–2:56 | Real | Settle at rim height. The newcomer lands behind our worker. The cup dips again. A brief push dislodges our worker, who catches herself and banks towards a neighbouring bloom. |
| 2:56–3:06 | Real | Follow her past two workers sharing a broad cup. They jostle and both depart. Hold the empty cup through the rebound, then pick up our worker beyond it. |
| 3:06–3:18 | Real | Descend with her to the scarlet pimpernel. Let her leave frame and stay on the flower as the seasonal clock resumes. |
| 3:18–3:38 | Time-lapse | The corolla drops, the stalk bows and the capsule swells and ripens. Preserve the nearby draba and grasses as they age. |
| 3:38–3:48 | Time-lapse | The lid opens. Hold a readable seed trajectory to soil contact within the accelerated sequence. The parent browns. |
| 3:48–3:53 | Time-lapse | Rise past the newly emptied capsule. Pull back through a patchwork of straw and lingering green. Recover the opening camera position, orientation and lens while colour still remains. |
| 3:53–3:58 | Time-lapse | Lock the camera. Watch the last green retreat into the damp seams and disappear. Grasses slump, clay pales and cracks reopen around the stone. New stalks settle into last year’s silhouette. |
| 3:58–4:00 | Real | Hold the same frame. One gust bends a fresh forked stem over the crack where the new seed landed. Let it spring back against the dry plain. |

Review a full low-resolution silent cut before locking sound cues. Build sound
from Submediant sources into the shared build tree. After F, verify the 240 s
mix, run matching-quality hero samples and agree the wall-time budget. Render
in recoverable ranges, decode the assembled film, inspect transitions and the
last frame, then record provenance and review outcomes. Publication is separate.

## Macro camera study · LIVE-02

Run `python scripts/macro_camera_study.py` with the repository package installed,
Clang and imageio-ffmpeg available. Outputs go under
`build/productions/reed-bed/macro/`. The six-second shot uses a 15 mm field,
a 1.3 mm copper marker, 1 mm graduations, a moving striped occluder and a
rear target. The camera slides laterally while focus moves from the stripe
to the rear target and back to the marker. At four seconds the marker drops
40 mm under gravity at 12× slow motion. Camera descent eases over the final
6 mm. Contact is a hard stop. The marker's projected diameter is about 55 px.

- The shared mesh projection accepts a finite aperture offset and compensates
  for it at the selected axial focus distance. The CPU mesh test compares
  opposing pupil positions at three depths and checks the projected width
  across a 15–600–15 mm sweep. The mesh renderer still renders one sample
  per call.
- The clip uses a separate analytic CPU test scene, with ideal perspective
  and fixed framing at the marker plane. Its circular pupil radius is 1.9 mm.
  Each frame averages 192 linear-light rays per pixel with camera and subject
  motion sampled across the shutter. Five repeated frames must match their
  original uncompressed hashes. The report records those hashes.
- Compare shutters.png left to right at frame 119 for 0°, 60° and 180°.
  Watch the ruler during tracking. The centre of the marker has little
  screen motion until the final ease, so blur belongs mainly on the scenery.
- The 600 mm excursion is a separate projection test. The clip does not
  demonstrate real lens breathing, autofocus, shadow fidelity, production
  mesh throughput, or Metal parity. Before asset work, repeat with a tilted
  mesh crossing the focus plane, a moving target in depth and contact geometry.

## Emergence cross-section · LIVE-03, LIVE-04 and LIVE-07

Run `python scripts/emergence_study.py` with Waxworks, NumPy, Pillow,
imageio-ffmpeg and Clang. The ignored output directory is
`build/productions/reed-bed/emergence/`. The 144-frame comparison uses
a study-only CPU rasteriser reading the same triangle packets prepared
for ray geometry. The Python inspection renderer independently checks
four poses per treatment. Metal inspection attempts the same requests.
Read the report for device availability, pixel differences and timing.
A matching inspection frame would still leave the film renderer untested.

Each 8 mm section starts with the same 97 grain centres and radii. The
prescribed shoot drives circular contact constraints in the XZ plane.
Grains fall under retimed gravity. Weak pairs and a connected surface with
a shear failure limit stand in for damp and crusted material. These are
illustrative constraints, not moisture measurements. The fixed-topology
stem and leaves deform in 3D. Grain rotation, root feedback, wetting,
out-of-plane escape and self-shadowing remain open.

| Trial | Peak lift | Largest final shift | Broken bonds |
| --- | ---: | ---: | ---: |
| Loose | 4.21 mm | 0.61 mm | 0 |
| Damp pairs | 0.56 mm | 0.78 mm | 0 |
| Crust | 4.21 mm | 0.86 mm | 5 |

In this placement a grain rides the unfolding leaves and falls off in the
loose and crust cases. The paired bed opens to the side. Earlier trials
produced an implausibly suspended chain until the shear limit was introduced.
Peak disk overlap remains about 0.015 mm. This measures contact proxies,
not true mesh separation. Saved particle tracks support pose replay, not
an interrupted solver restart.

### LIVE-07 moving shadows and reflections

Run `PYTHONPATH=src python scripts/moving_ray_study.py` with clang, NumPy
and imageio-ffmpeg. The six-second diagnostic places an angled mirror on
the right and a teal shadow receiver behind the soil. Both use the same
sampled triangles as the camera. The final frame holds the last pose.
The clip and measurements go under `build/productions/reed-bed/rays/`.

For 3,548 triangles over 144 frames at 640×360, median CPU refit took
5.67 ms and tracing took 29.98 ms on the study host. Nine frames matched
fresh builds byte for byte. All 75,264 camera, light, reflected and grazing
probes matched exhaustive traversal using the same triangle routine.
Three backward seeks reproduced the original frame hashes.

With the operations watcher running, submit the required-device check
from the checkout root.

```sh
.venv/bin/python productions/rain_cave/operations/watcher.py --submit moving-rays --timeout-seconds 300
```

The worker runs `waxworks production moving-rays --job-id ID` and writes to
`build/productions/reed-bed/rays/metal/ID/`. Missing Metal fails this job.
On Apple M5 Max all 144 poses and three backward seeks matched exhaustive
CPU triangle IDs. Maximum depth error was 5.59 nm against a 100 nm limit.
Use double precision for CPU intersection products and break equal float32
depth ties by triangle ID so traversal order cannot change the colour.

### Native mesh delivery

The watcher version of `moving-rays` now renders the clip on Metal and
checks every RGB frame against the CPU cutaway. On M5 Max the largest
discrepancy exceeding three channel levels affected three pixels out of
230,400. Nine fresh builds had zero pixels over that threshold relative
to refits. Three backward seeks matched native frame hashes. Median GPU
time for refit plus shading at 640×360 was 0.58 ms. This excludes mesh
preparation, uploads, readback, checkpointing and encoding.

Use the existing operations watcher with NumPy, Pillow, imageio-ffmpeg
and Metal bindings available in the checkout environment. To exercise
a controlled stop and resume, replace ID with the first job's identifier.

```sh
worker=productions/rain_cave/operations/watcher.py
.venv/bin/python "$worker" --submit moving-mesh --timeout-seconds 300 -- --limit 12
.venv/bin/python "$worker" --submit moving-mesh --timeout-seconds 300 -- --resume-id ID
```

Omit the limit for a complete run. The first job owns the directory
`build/productions/reed-bed/motion/ID/`. Verified delivery reused 12 PNGs,
rendered the other 132 and encoded 144 frames at 1280×720, 24 fps.
Each frame averages four midpoint poses in linear light after decoding
the shader's square-root RGB8 output. The last frame holds the final pose.
The renderer shares the vertex buffer between shading and acceleration.
This cutaway uses an orthographic camera, opaque flat colours, one
directional light and a planar mirror. The full film still needs a
perspective macro camera, 3D soil, production materials and scale tests.

### Composite soil and perspective emergence

Reed Bed uses the damp, cohesive treatment by default. The moving-camera
study keeps the matte materials and uses the same weak bonds and lateral
slip resistance as the middle panel of the locked-camera comparison.
The render report records the treatment, initial link count and broken links.

Run the following with the operations watcher active.

```sh
.venv/bin/python productions/rain_cave/operations/watcher.py --submit soil-macro --timeout-seconds 300
```

The worker writes a six-second 720p preview and measurements beneath
`build/productions/reed-bed/macro/ID/`. Each pixel samples 64 pupil
positions and soft lighting directions. The focus target rises with the
shoot while the horizontal field expands from 5 to 11.6 mm. The camera
test projects the whole plant through the pullback to check headroom.

The central 363 clods use sphere contacts in three dimensions with a
prescribed shoot, damped motion and four steps per frame. The surrounding
bed is static. Crumbs, sand, mineral pebbles, forked twigs, fine roots
and torn leaf pieces have separate geometry. Each fragment follows one
supporting aggregate. Long pieces can intersect neighbours because the
study omits independent rotation, bending and debris collisions. This is
a generic emergence proxy with an accelerated simulation clock. Species
morphology, seed coat separation and measured soil properties remain open.

The matte soil pass uses texture origins in metres attached to the moving
aggregates. Clods blend the face normal towards a radial normal before
applying relief at 86, 27 and 11 micrometre lattice spacings. Crumbs use
the same texture with weaker bumps. Organic fragments and minerals use
the gentlest setting. Bump shading leaves contact geometry, silhouettes
and the seedling material unchanged. The specular weight for soil and
debris is 0.003, down from 0.075.

The rounded soil pass applies Loop subdivision to the rendered cages
after placing debris. It leaves the solver radii and contact tracks alone.
Near clods and attached crumbs use two levels. Distant clods and sand
use one. The split uses the initial positions for the entire shot to
avoid shape changes during the pullback. Small variations in local radius
break up the rounded outlines. Metal interpolates shared area-weighted
normals before applying the original bump textures. Secondary rays still
start from an offset along the geometric normal.

At 720p on the M5 Max, 1,839,340 triangles took a median 25.67 ms of
GPU time per frame versus 25.02 ms for the earlier matte pass. These
measurements exclude host preparation, transfers and video encoding.

### Water-worn pebbles

Riverbed Resonance and the macro bed share the deterministic stone generator
in `waxworks.environment.river_stones`. The original production imports remain
available through `productions/rain_cave/pebbles.py`. The pale foreground
stone uses the flat family, index 16, at subdivision level four. Remove the
riverbed placement offset before scaling to 0.61 mm long. All 50 stones
use welded, area-weighted normals, with level two on the background stones.
The macro palette and surface relief remain local to the soil study.

### Locked-camera soil comparison

Submit `soil-comparison` through the operations watcher. The worker writes
`comparison.mp4` and `report.json` in the job directory under
`build/productions/reed-bed/soil-comparison/`. Three panels share the
settled bed, prescribed shoot, surface colours, light, lens and timing.
Frame zero must match pixel for pixel before encoding.

Dry uses the original loose solver. Both alternatives resist small lateral
slips. Damp adds sparse weak links throughout the bed. Crust connects
nearby surface particles with a stronger shear limit and leaves the deeper
bed unbonded. A failed link stays broken. These are qualitative proxies
for soil behaviour. Neither water content nor bulk density is calibrated.
The report measures each moving clod's greatest distance from its initial
position and takes the median within each starting horizontal radius
band (inner below 1 mm, outer at least 2 mm). The fixed surround is
excluded. Sphere overlap is reported separately as a solver limitation.

### Scarlet pimpernel · seed to first true leaves

The first single-plant study compresses the opening into 15 seconds
at 24 fps. It leaves the 240-second film plan unchanged. With the Metal
watcher running, submit the following from the checkout.

```sh
.venv/bin/python productions/rain_cave/operations/watcher.py --submit germination --timeout-seconds 360
```

Append `-- --proof` for twenty stills. The full run writes the 720p
pullback, a synchronized locked view and a seven-second root section
under `build/productions/reed-bed/germination/ID/`. The section spans
seconds 2–9 and hides foreground clods by initial centre to expose the
radicle. It samples the same poses and damp-bed tracks. The two main
views revisit frames 263, 127, 55 and 196 and compare raw pixel hashes
before accepting the clips.

| Screen time | Evidence and interpretation |
| --- | --- |
| 0–3 s | [IDTools](https://idtools.org/id/weed-tool/key/GrapeSeedKey/Media/Html/fact_sheets/Ana-arv.html) informed the dark angular seed and approximately 1.26 mm length. Swelling by 14.5% is an artistic estimate. |
| 3–7 s | [Primula vulgaris, figure 6](https://purews.inbo.be/ws/portalfiles/portal/5612152/Jacquemyn_etal_2009_JEcol.pdf#page=17) supplies family-level sequencing. The seam, coat peeling and settling, hook and root trajectory are inferred. |
| 7–11 s | [Lysimachia tyrrhenia, p. 48](https://obv-na.fr/ofsa/ressources/6_conservation/Etude_Lysimachia_tyrrhenia_VF.pdf#page=49) informs the paired cotyledon pose by analogy. |
| 11–15 s | [UC IPM scarlet pimpernel](https://ipm.ucanr.edu/weeds-identification-gallery/scarlet-pimpernel/) informs the opposite leaves and growing tip. Use the final rooted pose as the starting point for later growth. |

The [AOSA seedling guide, Primrose Family II](https://analyzeseeds.com/wp-content/uploads/download-manager-files/2023-AOSA-Rules-Volume-4.pdf#page=126)
lists scarlet pimpernel as an epigeal dicot with reserves in leaf-like
cotyledons and endosperm. The model combines that reserve volume into two
pale lobes for the macro shot. Their rounded outer faces use the same
tapered profile as the coat and their inner faces meet across a narrow
gap. Expansion beyond the closed coat capacity drives a tear from the
radicle end. Both halves share a deterministic jagged fracture and sample
the opposite lip for smooth shading before separation.

From about 5 to 7 seconds, the halves ride up on the expanding seed leaves.
As the lobes flatten, the halves slip off at slightly different times.
Three contact proxies on each half follow it through lifting and landing.
These times and the slip paths are authored for the shot. After the
true leaves expand, the same seed leaves curl, discolour and drop at
slightly different times. Packing, senescence timing and trajectories are
reconstructions. There is no separate endosperm mesh or nutrient simulation.

Each opposite pair attaches just inside the stem surface on either side
of a node. A rounded growing tip continues above the pair. Review the
silhouette at seven and ten seconds for exposed open tube ends. The grasses
in the wide study use separate sheath and blade growth controls.

The root and shoot share one indexed mesh. Procedural weights move from
100% root at ring 30 to 100% shoot at ring 47. A cubic Hermite blend
matches both tangents on the guide curve. Ring radii are independent.
The same weights blend colour. The damp solver uses the weighted collar
and root to move contact proxies. The growth path drives the soil in one
direction. Root deflection from obstacles, exact coat fracture and measured
water uptake remain open. Seeking reuses stored soil poses, not a solver
restart. Each frame samples one growth instant with multiple lens rays.

#### A reusable straight mesh and guide curve

`WeightedMesh` stores one indexed surface with overlapping vertex groups.
Each group has an array of scalar weights in `vertex_weights`.
A displacement can use a mask independently. A material blend normalizes
only the masks participating in that blend. The `face_regions` identify triangle ranges.
Adjacent regions share vertices and vertex normals. The macro shader
uses barycentric coordinates to interpolate `corner_attributes` at the ray hit.
The four channels encode linear RGB and a foliage lighting weight.

`CurveDeformer` maps each distinct rest Z to one guide curve sample. Author
the object straight along +Z. Animate `guide_curve` positions and
`cross_section_scale` independently. A reference direction at one curve sample fixes roll.
Parallel transport carries the local axes in both directions so every
pose can be reconstructed without the previous frame. A reversed segment
or an ambiguous roll reference fails explicitly.

The study uses 90 rings of 16 vertices from root to growing tip. The
straight rest shape is cached once, with the shoot mask gradually shaping
the round root into a four-sided stalk. Rings 70, 82 and 89 carry the
leaf attachments. The coat and leaf blades remain separate surfaces.
The solver consumes the same path as the mesh. This deformer follows an
authored growth curve and does not solve for plant forces.

### Curve deformation terminology for code and posts

For a general audience, use this description.

> I modelled the root and stem as one straight mesh. As the plant grows,
> a curve deformer bends that mesh along an animated guide curve. Vertex
> weights soften the change from a round root to a four-sided stem and
> blend the colours across the same stretch of tissue.

| Term | Meaning in Waxworks | Reference |
| --- | --- | --- |
| Rest mesh, rest position | The original mesh and each vertex's coordinates before deformation. | [Houdini Rest Position](https://www.sidefx.com/docs/houdini/nodes/sop/rest.html) |
| Curve deformer | A direct deformation of existing geometry along a guide curve. Use the product's own name when discussing a particular application. | [Blender Curve Modifier](https://docs.blender.org/manual/en/latest/modeling/modifiers/deform/curve.html), [Maya Curve Warp](https://help.autodesk.com/cloudhelp/2022/ENU/Maya-CharacterAnimation/files/GUID-C3C6DF01-C240-4668-ADFD-27762257C5A8.htm), [Houdini Path Deform](https://www.sidefx.com/docs/houdini/nodes/sop/pathdeform.html) |
| Parallel transport frame | The local orientation carried along the curve from an initial up vector. It limits unwanted twisting. | [Houdini Curve Animate](https://www.sidefx.com/docs/houdini/nodes/sop/curveanimate.html) |
| Vertex weights, weight masks | Scalar values on vertices that control the influence of an operation. In this study a function generates the weights. Weight painting is the brush-based authoring technique. | [Blender Weight Paint](https://docs.blender.org/manual/en/5.2/sculpt_paint/weight_paint/introduction.html) |
| Vertex attributes, face corners | Values shared at a vertex can be copied to each incident triangle corner for rendering. Independent corner values can instead represent a seam. In USD, interpolation describes this distinction. | [OpenUSD primvars](https://openusd.org/release/user_guides/primvars.html) |
| Barycentric interpolation | The shader combines three corner values at the ray hit to get a continuous colour and material response. | [Metal Shading Language specification](https://developer.apple.com/metal/Metal-Shading-Language-Specification.pdf) |

Use **sweep** when generating a surface from a profile along a path
([Houdini Sweep](https://www.sidefx.com/docs/houdini/nodes/sop/sweep.html)).
Reserve **spline IK** for a bone chain constrained to a curve
([Blender Spline IK](https://docs.blender.org/manual/en/3.0/animation/constraints/tracking/spline_ik.html)).
Use **skin weights** for the influence of joints on a skinned mesh
([Maya smooth skinning](https://help.autodesk.com/cloudhelp/2018/ENU/MayaLT-CharacterAnimation/files/GUID-59BB9F41-8B3E-446F-83D3-9EE6810D17D1.htm)).
The pimpernel scene deforms vertices directly and has no skeleton.

### Scarlet pimpernel branching and closed buds

The Metal study continues the same rooted seedling for 24 seconds at 24 fps.
Run the worker as for germination and submit either the sparse proof or the take.

```sh
.venv/bin/python productions/rain_cave/operations/watcher.py --submit vegetative-growth --timeout-seconds 480 -- --proof
.venv/bin/python productions/rain_cave/operations/watcher.py --submit vegetative-growth --timeout-seconds 480
```

The take writes `vegetative.mp4` (576 frames) and `seed-to-buds.mp4`
(936 frames) under `build/productions/reed-bed/vegetative-growth/ID/`.
Both use one expanded bed generated from source. The same simulated soil
centres persist after germination. Compare `handoff.png` with `pose-000.png`
to inspect the join. The final move favours two closed buds over the lower
branches. The sparse proof covers that move and the join without encoding.

The [UC IPM photographs](https://ipm.ucanr.edu/weeds-identification-gallery/scarlet-pimpernel/)
guide the spreading habit, opposite leaf pairs, square stems and axillary
pedicels. The model alternates successive leaf pairs by about a quarter turn.
The main guide curve continues the seedling's indexed root and stem.
Each lateral shoot starts at a sampled node. Its separate swept surface
overlaps the main stem at the junction. Folded leaves expand around the
midrib and develop arched lateral veins. Five sepals surround the same five folded lobes
that later open. The Metal renderer rebuilds the acceleration structure for each
pose as the small folded organs expand.

Internode lengths, branching order, bud timing, pigment changes, wind and
the bend under foliage load are art directed. The study has no leaf collision
solver, force simulation or calibrated transmission model. It stops before
anthesis. Inspect overlapping leaves, the calyx and silhouette against the
reference photographs again when adding open flowers.

### Flower to seed and four-species composition studies

Run the worker as for germination. The proof renders three patch views and
twenty-one reproductive poses. Omit the trailing `-- --proof` to encode both clips.

```sh
.venv/bin/python productions/rain_cave/operations/watcher.py --submit fruit-study --timeout-seconds 480 -- --proof
```

The output directory is `build/productions/reed-bed/fruit-study/ID/`.
It contains the two takes, review frames and a report of seed landing heights.
The renderer rebuilds the outer terrain from source. It reuses the initial
soil positions to place litter and the settled positions to render the bed.

#### Reproductive shoot

`fruit.mp4` continues from the last rendered growth pose for 24 seconds.
Four pedicels follow the original axils. Five scarlet lobes spread around
a darker eye, five anthers and a central style. Each local flower clock uses the
same sequence. From 7.25 to 10.8 seconds the end of the pedicel bends
until the flower faces downwards. At 10.8 seconds the spent corolla carries away the five
stamens with their anthers and filament hairs. The style stays with the
small ovary inside the five sepals. Axial swelling starts at 11.46 seconds,
then the pedicel elongates and bends further at 11.94 seconds and the capsule broadens
at 12 seconds. These are presentation times for the featured flower.
Pollination is implied and the interval to shedding is inferred.
The featured capsule separates along a transverse seam. Its distal lid
detaches and the proximal bowl remains on the plant. See the
[UC IPM photographs](https://ipm.ucanr.edu/weeds-identification-gallery/scarlet-pimpernel/)
and [capsule detail in figure 3](https://www.jardibotanic-gombren.cat/docs/ANAGALLIS%20ARVENSIS.pdf).

Check 5.8 seconds for lobe separation, 15.5 for the blushed capsule and
19.5 for the exposed seeds. The packing test bounds twelve irregular seeds
inside a 4.2 mm capsule and checks pairwise clearance. The descent uses
12× slow motion. The landing model samples the terrain under a 0.46 mm
contact envelope at each endpoint. Lateral scatter, cap motion and bounce
are choreographed. There is no coupled collision solver or bee visit in
this take. The leaves hold their final vegetative pose while their pigment ages.
The fixed-camera proof `leaf-age.png` compares the lower leaves at the
start of the fruit study, at the blushed capsule (frame 371) and at seed
release (frame 504).

The [species description by Prigge and Gibson](https://www.smmflowers.org/mobile/ANF-descriptions/Anagallis_arvensis_UCLA_SantaMonicas.pdf)
describes five lobes joined at the base and circumscissile dehiscence.
Each folded lobe retains its identity and material coordinates through
opening, wrinkling, browning and abscission. The spent corolla tumbles as
one whorl after sliding clear of the moving ovary. A short shared tube
connects the bases of the five lobes. The stamens are fused to the corolla tube at the base.
The decision to keep the ring intact through shedding is an animation hypothesis. The reference establishes
the attachment during bloom, without documenting how the dried flower falls.
The ovary is present during bloom. Axial and radial growth run on separate
curves to express swelling at the flower base, then the skin contracts as
it dries. These proportions are exaggerated for legibility. The central
placenta and developing ovules are omitted.

The [Makaques gallery](http://www.makaques.com/gallery.php?sp=1523)
photographs supplied for the study inform the cream shell, pink shading
near the pedicel, amber lid and bent remnant of the style. The style travels
with the lid. The thin shell appearance is a surface shading approximation.
The colour sequence is inferred from the photographs.

The [IDTools seed description](https://idtools.org/id/weed-tool/key/GrapeSeedKey/Media/Html/fact_sheets/Ana-arv.html)
describes dark seeds with three to five sides and raised scales. The
germinating seed and the twelve released seeds share a tapered profile
and a deterministic field of irregular bumps. The opening close-up uses
a denser grid split into two halves. The released seeds are smaller
(1.11 mm long versus 1.26 mm) to fit the capsule.

Drying is staged independently for each sepal, the pedicel and the
capsule. Sepal tips and exposed edges turn straw-coloured first, with some
green persisting at each attachment. Inspect frames 371, 396, 420 and 445
for the colour progression from the style end of the capsule towards
the stalk. These drying fronts are inferred for the shot. The shader
blends the green tissue lighting response continuously as pigment changes.

The two capsule halves share equatorial positions and normals until lid
release. The [IDTools fruit description](https://idtools.org/id/weed-tool/key/GrapeSeedKey/Media/Html/fact_sheets/Ana-arv.html)
places this opening near the equator. Keep the lengthwise opening for
spring draba. Review the bud at 39 seconds, petal withdrawal at 47 seconds
and corolla fall just before 50 seconds in the joined study.

#### Mixed planting

`patch.mp4` is a separate 24-second study at 24 fps, with one pimpernel,
five spring drabas, seven early hair-grass tufts and three juvenile annual
bluegrass clumps. Look for the difference between the fine rolled blades
and the broader folded grass blades. Both stay below the flowering stems.
The white [spring draba](https://www.minnesotawildflowers.info/flower/spring-whitlow-grass)
flowers have four cleft petals and six anthers. The grass references are
[early hair-grass](https://linnet.geog.ubc.ca/Atlas/Atlas.aspx?sciname=Aira+praecox)
and [annual bluegrass](https://ipm.ucanr.edu/weeds-identification-gallery/annual-bluegrass/).

This small planting tests silhouette, colour and sightlines. Rebuild just
this clip by passing `-- --patch-only` to the fruit study. Each grass leaf
is a continuous surface from a split basal sheath to a free blade. Staggered
elongation precedes opening above the collar. Hair-grass keeps a narrow
[inrolled blade](https://www.nzflora.info/factsheet/Taxon/Aira-praecox.html)
and bluegrass spreads into a broader fold. The timing is inferred.
The two grasses remain vegetative. Older blades droop and lose green
at their tips while younger blades continue to unfold.

Follow the first draba from its seed through paired seed leaves and a
basal rosette (0–4 s). The bare flower stalk rises and the lowest flowers
open first (4–10 s). Watch the lower fruits expand while the upper flowers
are still open (10–14 s). The camera follows one flattened fruit, a
silicle, as it dries. Around 18–19 s its two valves peel back lengthwise
and the seeds fall away from the persistent central partition. The final
pullback shows the dry drabas among flowering pimpernel and green tufts.

For a closer look at anthesis, the fruit study's `--proof` mode writes
`draba-opening.mp4`. It tracks one flower in profile and from above for
four seconds, with its local axis held upright. Each curved sepal pivots
outwards between a pair of petals. The petal tips bend back, then straighten.
The longitudinal relief and colour variations follow the petal surface.
In the patch, compare two open flowers on the first raceme with its
partly open flowers and smaller buds at 9.5 seconds. Intervals between
openings and offsets between plants are artistic timing choices.

The [Burke Herbarium description](https://burkeherbarium.org/imagecollection/taxon.php?Taxon=Draba+verna)
and the spring draba photographs above inform the dimensions and flower
arrangement. Additional photographic comparisons for this study include

- [OregonFlora](https://oregonflora.org/taxa/index.php?taxon=4648) and
  [Go Botany](https://gobotany.nativeplanttrust.org/species/draba/verna/)
  for the compact cluster of hairy green buds, rounded pairs of white
  lobes, green pistil and six yellow anthers. Look at 9 seconds.
- [Wildflowers of the National Capital Region](https://www.wotncr.org/wildflowers/draba_verna.html)
  for the fine ridges on the white lobes, the pale textured stigma and
  the grooved yellow anthers. Six curved filaments rise around the ovary
  from the receptacle. The ridge heights and pollen detail are inferred.
- [Michigan State University MISIN](https://www.misin.msu.edu/facts/514)
  for the hairy leaf margins at 4 seconds and a fruit with a broad gap
  between the seed rows.
- [Awkward Botany](https://awkwardbotany.com/2018/05/23/tiny-plants-draba-verna/)
  for a crowded opened chamber. Look at 18.5 seconds for the russet seeds
  and pale funicles connecting them to the rim. The cutaway informs the
  packing, not the motion of the valves.
- [Adam Schneider](https://adamschneider.net/photos/2021-03-cc/?p=20210331-162207)
  for the papery septa on straw-coloured stalks among later green fruits.
  At 20–21 seconds the Metal shader traces through the septum, with
  slight scattering and less transmission near its edges. Seeds, valves
  and the narrow rim remain solid. The shader follows up to two sheets.
- [Draba verna gallery](https://en.wikipedia.org/wiki/Draba_verna) for
  the wine-coloured leaf margins, mottled fruit and forked hairs. The
  hairs bind to triangles with barycentric weights. The rosette uses the
  same leaf shader as pimpernel for vein relief and diffuse transmission.

At about 11 seconds the first flower sheds each sepal after petal fall.
The bare fruit bases in these photographs guide the final silhouette.
The release order and timing are inferred.

The cotyledons, timing, and 12 or 24 seeds per chamber (24 or 48 per
fruit) are modelling choices. Falling parts use a local soil
height estimate. They can intersect individual clods or neighbouring plants.

#### Rest-space shading and petal contact

In the macro renderer a deforming triangle can supply three rest positions
in metres. The ray hit's barycentric coordinates interpolate that position
for pigment noise, fine grain and relief. The shader transforms the height
gradient into the deformed tangent plane and limits the slope on folds.
Soil beyond this triangle prefix keeps its original per-clod texture origin.
The study binds named organs at fixed reference poses, including the coat
before swelling and each seed before release. The same rest positions must
follow those corners after a seek or a change of draw order.

Pimpernel blades carry cell coordinates in the three unused origin fields
of bound surfaces. The signed row count encodes triangle orientation.
The mature membrane dips between lateral veins by about 2.2% of the
local half-width. The folds taper out at the midrib and margin. The
`corrugation` argument on `blade` controls this depth. The Metal shader
reconstructs the raised midrib and lateral veins in the same blade space,
modulates the specular lobe with fine relief and samples light through the
opposite face. This thin-sheet approximation uses a 72 micrometre mean
diffusion distance, truncated at triangle edges. Pale tissue transmits
more light and raised veins attenuate it. This is an artistic approximation
of subsurface scattering. The colour clock for each blade starts at emergence, including the
two pairs already present in the seedling shot. Young foliage stays green.
Older blades lose green pigment in uneven fronts advancing from their
tips, with local variation around the veins. Pigment changes continue
while the geometry holds during flowering and speed up during ripening.
Each seek evaluates the original green pigment at absolute age.

The [pimpernel field guide](https://www.iewf.org/weedid/Anagallis_arvensis.htm)
notes leaf dieback during seed maturation. The tip-to-base progression
is a visual analogy from [Arabidopsis senescence](https://pmc.ncbi.nlm.nih.gov/articles/PMC3707545/).
Localised brown margins are a separate, optional visual effect inspired by
[UC IPM leaf scorch](https://ipm.ucanr.edu/home-and-landscape/leaf-scorch/).
The timing and extent are artistic choices. The study does not model
water transport or diagnose a nutrient deficiency.

The fruit study renders a small texture test on Metal before starting the
take. It moves a planar sample and its camera together. The pigment and
grain tests also resize the sample. The report records mean absolute RGB
differences in 8-bit levels, with a world-space control for each comparison.
The bound cases must stay below 0.25 levels and each control must exceed 1.

As petals senesce, integrated strip rotations produce lengthwise curl
and transverse pleats. An area constraint corrects residual stretching
before contact. Radial support planes around the ovary keep the lobes
outside its shoulders. The ring starts from rest. The component of gravity along
the inclined style drives a 2.1 mm slide. Free fall inherits the exit
velocity and uses the same slowed gravity as the seeds. Tumble is
choreographed after clearance. The path ends at an approximate ground
height outside the close-up. Wind and aerodynamic drag are omitted. Regression tests
measure triangle area against the open pose and test clearance against
an enclosing fruit cylinder and the individual sepal faces during release.

The petals acquire their scarlet pigment inside the closed bud. The
sepals peel back over the first 1.65 seconds of local flower time.
The first petal starts opening 0.65 seconds into that motion. Both layers
use the same pedicel frame and inherit the bud scale at the handoff.
A triangle intersection regression checks the opening at shot frame times
for each of the four flowers, including their staggered start times.

From calyx opening through petal withdrawal, each flower solves contact
between two deformable layers in its local coordinate frame. Projected
quad bounds cover both triangles of each cell. The contact envelope uses
0.06 mm of clearance. The softer petal takes 80% of the separation and
the sepal takes 20%. A cantilever approximation distributes deflection
towards the free edge. The calyx relaxes over 0.44 seconds after release.
These are artistic settings. Each pose starts from
the authored motion, so evaluation order cannot change the outcome.
This is a one-sided, quasi-static shell constraint. It assumes the petals
remain outside the calyx and does not solve petal self-contact, friction,
inertia or collisions with the rest of the plant.

For the 63-second review cut inspect 0:47 and 0:47.5, corresponding to
`fruit-192.png` and `fruit-204.png`. Look for green sepal tips crossing
the scarlet surface and for abrupt motion as the edges separate.

## Shared terrain and planting layout

Run `python scripts/grassland_layout.py` to regenerate the four matched
views, overhead landmark checks, landform counts and landmark triangles
under `build/productions/reed-bed/world/`. The season sheet reads dry,
first week, bloom and straw in row order. The overhead views span
90 mm, 18 mm and 4 mm. All lighting and colour in these views belong to the
inspection script.

The origin is the fork under the hero pimpernel. Terrain and geometry
use metres with positive Z up and the camera looking along positive Y.
The camera stands at (0, −3, 1.2) with a shifted horizon. The procedural
Chico bench is fictional. Sample the same height function at every scale.
A coarse tile cannot resolve the crack. Refine near the seed before using
triangle contacts. Plant positions mark the soil surface. The intact coat
uses a separate vertical offset resolved against the height field.

The 10 by 6 metre strip spans [−5, 5) by [−1, 5). One-metre tiles use
independent random streams and candidate IDs. The first site of tile
(0, 0) is reserved for the hero. Establishment and emergence offsets use
an illustrative retention field. Connecting the storm contact history to
soil water and testing emergence against that history remain open.
The inspection view blends simple marks into distant statistical cover.
It does not instantiate full plants across the plain. Dry stems stand in
for litter. The camera move, plant meshes, wind and bee flights still
need integration.

### Dry mineral surface

The layout script samples the same unlit soil material at each scale.
Rotated noise layers describe compact dust and friable aggregates. Bounded
irregular grain profiles add scattered sand and flecks of darker minerals.
The pixel footprint fades fine detail before it aliases. The material
returns linear reflectance, roughness and relief in metres. Derive normals
from the combined terrain and relief. Keep individual moving grains from
the soil contact study for displacement by roots and rain.

Compare each overhead view with its `-reverse.jpg` companion under opposing
side light. These CPU checks approximate occlusion from heights within the
crop. They omit organic litter and do not alter collision geometry.

### Fracture and clay paint

The inspection script exports a connected 90 by 51 mm patch in
`crevice.npz` with vertices in metres, indexed faces and one editable
`clay` value per vertex. Zero keeps loose dust. One exposes packed clay
with 94 percent less bump relief. The fork follows the same height field
as the wide terrain, with five micrometre sampling near the seed. The
scalar paint blends albedo, roughness and bump independently of light.
The 18 mm `clay.png` shows the interpolated weights. The seed uses the
triangle surface for contact. The overhead shadow sweep includes terrain
outside the two smaller crops. Bump relief remains shading detail.

### Dormant seed surface

The dry layout carries seven attributes per coat corner in
`landmarks.npz` under `coat_attributes`. They are the original local XYZ
in metres, linear RGB from the testa profile and initial clearance above
the fracture in metres. Interpolate these on the original faces. Dust
uses two oblique projections in resting coordinates. The underlying
pigment estimates recesses and clearance biases deposition toward the
ground. This is an authored dry deposit. Rain washing and transfer of
loose grains during germination remain separate work.

### Macro ground handoff

Run `python scripts/seed_bench.py` for a 14-second overhead inspection of
opening seconds 24–38. The diagnostic moves from 18 to 5 mm during the
shower so the wetting is visible. Keep the production descent at 38 s.
Outputs are regenerated in `build/productions/reed-bed/bench/`.

Across the broad terrain use the filtered mineral material. At the fork,
taper the extra grains towards the edge of an 18 by 10 mm ellipse.
`grains.npz` contains individually indexed cages, centres and reflectance.
Use the soil study's rounding pass for the final triangles. Project these
once onto the resting crevice and retain unlit elevation and material
channels. The overhead inspection blends a filtered map with the full
resolution projection between 24 and 8 micrometres per pixel. This checks
registration with a fixed viewing direction. The moving production camera
will need actual mesh visibility for parallax and root-driven displacement.

The nearest centre sample of the opening's rain history supplies one
dimensionless dose for the whole patch. This is a proxy for local rain
because the painted storm foreground has no surveyed world correspondence.
Wetting darkens grit and clay at different rates and reveals the coat's
underlying pigment. The shallow water level, ring normals and drainage
are illustrative. No sediment transport or germination runs in this pass.

### Soil material continuity and support

The simulation and inspection patch share the five original clod colours.
The dry endpoint adds pale mineral dust. The procedural material uses
the frequency-weighted dry mean. The fully damp mesh endpoint restores
the original linear palette with its 0.69 scale. The comparison panels
now start from identical positions with distinct dry and damp colours.
The storm trace drives the blend in the bench preview. The physical
renderer can receive a wetness callback per frame and treatment.

Scatter finer grains along the fork floor and place one aggregate under
the former clay contact. The preview raises the intact coat to first
contact against the upper envelope of the rounded grains and terrain
at 9.375 micrometre sample spacing. Check `under.png` for the projected
footprint and support ring and `seat.npz` for sampled clearance. This
is vertical placement at a fixed orientation. Dynamic rolling, grain
displacement and moisture-dependent bonding remain separate steps.

### Continuous inspection from clearing rain to first bloom

Run from the checkout with the study dependencies (NumPy, Pillow,
imageio-ffmpeg, OpenCV Python and clang) and the project on PYTHONPATH.

```sh
PYTHONPATH=src python scripts/bench_take.py --start 29 --end 128 --name living
python scripts/bench_light_review.py build/productions/reed-bed/take/living.mp4
```

The silent 576 × 324 preview starts at production second 29. Subtract 29
from the working cut for player times. Use --step 24 for one sample per
second during layout. The review reads all 2,376 decoded frames at 24 fps.
It compares mean luma and the largest change in any of 16 × 9 regions.
Inspect outliers visually as moving leaves also change those numbers.
These checks do not measure viewer comfort directly.

The camera pivots out of the existing storm plate through the reflection
and takes up the seeded bench in millimetres. Warped cells at 32 and 188 mm add
connected fissures. Standing water fades out over the last 293 mm and is
absent within 123 mm of the fork. This is a drainage mask. Washed-in fines
form an irregular pocket around the lower coat. The radicle now enters the
raised bed without stretching. The small damp bed uses local separation
constraints.

Each half follows the cotyledons up to its release. From there the take
samples an independent rigid-body trajectory, with initial slip and spin
chosen for the shot. The solver advances gravity at 9.81 m/s² in 0.32 ms
steps. It uses the lowest clearance against the terrain triangles and a
snapshot of nearby grit, vertical impulses, friction and angular damping.
The trajectory plays slowly enough to see both contacts in the time-lapse.
Wet sediment accumulation is staged. The solver does not model fluid
transport, shell-to-shell contact or collisions with the growing shoot.
The surrounding stones are static. Eighty metre-square tiles
supply repeatable plant sites. Grass and background rosettes use simplified
meshes. The second close view follows the first pedicel of draba site
`-1/0/1137`. The seasonal interval of 130 days is a staging choice.

The solar direction uses the opening latitude. The grade keeps a blue fill
at night and rolls off bright petals. During seconds 92–106 the lighting
uses a low-contrast approximation of average daylight across many days.
Individual solar phases resume as the bud takes focus. The final second
holds daylight for the first bee. Local shadows use screen-space depth.
The sky, water, grass, shadows and seasonal exposure are layout treatments.
Rebuild the opening plate and seed bench after upstream recipe changes.

### Checking the storm camera tilt

The storm uses the terrain rendered from the starting camera as a foreground
texture. The sky and distant hills stay on the storm plate. An exposure
ratio and high-frequency residual approximate the rain over the reprojected
soil. Hold the optical centre fixed from 38 to 40.4 seconds. Match rays
through the bottom of the wide texture before moving towards the seed.

Run `PYTHONPATH=src python scripts/bench_join_review.py` to inspect the
two passes side by side at quarter speed. Black areas in the left pass are
outside the source image. The mean absolute RGB difference covers only
shared foreground rays in source rows 281–321. It excludes the sky, the
distant horizon and any pixels beyond the image bounds.

The solar clock holds the storm's last sun direction through second 43.
Once the camera has passed the water, twilight gives way to the first night.
The puddle shader uses a broad warm sky lobe, a narrower reflected solar
highlight and a Schlick approximation for the water surface. The sky lobe
is art-directed. The first week's seven nights remain unchanged in count.

In wide views the depth buffer recovers each terrain sample's world position
for three scales of clay cracks. Their contrast falls with pixel footprint,
vegetation cover and highlights. These shaded seams supplement the geometric
fissures and sediment at the seed. They have no collision geometry.

### Establishment and moving air

The study now scatters three batches of 1,800 candidates per square metre
before habitat thinning. The first batch retains its original positions.
The illustrative mix is 31% draba, 24% pimpernel, 24% Aira and 21% Poa.
The grass proxies spread through tillers and stay low under the scapes.
Neighbouring rosettes and draba buds are simplified for the moving shot.

Rain retention, basin outlines, nearby clay seams and a broad soil pattern
contribute to an art-directed fertility index. It biases emergence time,
size and mature leaf colour. Each site still has individual variation.
The puddle mask and clay fractures share coordinates with the terrain.
The index represents conditions for this shot, not a measured nutrient
distribution or a simulation of dissolved minerals.

Gusts travel along curved paths with a common downwind component. Each
ellipsoid fades over its lifetime. Overlapping velocities add along the
local path tangents. The renderer interpolates three nested grids at
6 and 35 mm above soil and applies more bending towards blade tips.
The far cover and nearby plants use the same fields. This models
kinematic bending without an elastic recovery simulation.

For a fixed view with only the air clock advancing, run

```sh
PYTHONPATH=src python scripts/bench_take.py --hold-scene 103.6 --start 72 --end 84 --name gusts
```


### Worker and poppy blocking

Run `PYTHONPATH=src python scripts/bench_bee_sequence.py` with the continuous
study dependencies. The silent 30-second board starts at the working cut's
2:08 mark. It is a standalone staging study. Keep the arch rig for the first
contact, but match its stem height and camera to the opening seed's plant
before joining the shots. The second stop reuses the pollen gesture with a
provisional foot placement and damped stem response. Its dip is an artistic
estimate. Flight paths, clustered poppies, low foliage and background
workers are blocking geometry. The flower and bee clocks here are local to
the study. No grass contact or final optical shading is evaluated here.

The [California poppy study](research/california-poppy.md) covers growth,
variation, reference photographs and the stem comparison.

### Specimens by age

Use fractional days since emergence, the same convention as PlantSite.age.
A negative age returns no above-ground geometry. The poppy rig counts from
wetting internally, so the adapter adds its five-day emergence offset.

```python
from waxworks.environment.plant_age import Plant

plant = Plant("poppy", age_days=137, seed=1)
flowering = plant.parts()
dry = plant.at(180).parts()
```

Choose poppy, pimpernel, draba, poa or aira. The same seed retains plant
identity when sampling out of order. Parts retain each rig's native surface
attributes and local millimetre coordinates. The age curves are staging
estimates. Existing study rigs hold their final pose beyond their last
keyframe. A poppy loses individual leaves over six days each, with staggered
onsets 18–32 days after first bloom. The stems persist through the dry season.
The inspection camera and bee landing still use their own shot clocks.

Run `PYTHONPATH=src python scripts/bench_poppy_age.py` to inspect the
fertility mask, selected sites and the same plant at six ages.

See the [poppy patch encounter study](research/bumblebee-study.md#encounters-in-the-poppy-patch) for movement references and staging limits.

## Reed Bed timeline and storm comparisons

The registered Reed Bed timeline and the motion movie share the 3840 × 2160
renderer at 24 fps over frames 0–5471. Mount the private production in the
watcher checkout. Run a small selection first. Each benchmark warms the
first frame once and then renders every selected frame four times.

```sh
python -m waxworks.cli production watch -- --timeout-seconds 600 --submit timeline-render -- --project reed-bed --frames 397 2016 3264 4145 4752 5471
python -m waxworks.cli production watch -- --timeout-seconds 600 --submit timeline-render -- --project reed-bed --benchmark --frames 397
```

| Absolute frames | Current work | Useful probes |
| --- | --- | --- |
| 0–695 | SparkStation CUDA cloud volume, illumination and mist, local precipitation and composition | 0, 397, 420 |
| 696–911 | Same CUDA passes with local wide terrain | 696, 730, 911 |
| 912–3071 | Native CPU growth, soil, pan, meadow | 912, 1321, 2016, 2352 |
| 3072–4751 | Native CPU flight, contact, two-worker poppy encounter | 3264, 3720, 4145 |
| 4752–5471 | Native CPU fruit, seed fall and return | 4752, 5112, 5471 |

The final blend prepares a lossless opening frame on CUDA outside the frame
clock. A missing sky plate for the terrain also needs the configured worker.
The motion pass uses coat C at density 2, a stabilised camera, 16 wing poses
during flight and a 4 × 4 strand grid inside the 2 × 2 spatial grid. The
adaptive shutter uses one to eight scene samples per frame. Keep the same
proxy inputs and compare schedule digests before comparing implementations.

Look under `build/productions/reed-bed/benchmarks/<job-id>/timeline/` for
`benchmark.json`, `frames.jsonl` and verified PNGs. Compare pixel hashes
and timing per scene sample. The frame clock includes CUDA preparation,
transport and local composition on each invocation. Count each CUDA batch
once. The movie can pair adjacent shutter samples across output frames,
while a single-frame benchmark cannot. Report setup, warmup, PNG output
and movie encoding separately. Ordinary runs write under `renders/`.

The explicit `--board` and `--instant` worker modes retain the 198-second
576 × 324 study. The dedicated `reed-volume` command keeps its bounded
CUDA diagnostics, including morning and aerosol studies. These use separate
quality settings and cannot establish production performance.

### Atmosphere studies

Append one of these options to the watcher command above. These studies use
a fixed wide camera and do not alter the production handoff.

- `--mist` keeps the sunset view through frame 911. The low layer drifts in
  world space. A second ray estimates direct sunlight at each view sample.
  The half-resolution pass outputs scattered RGB and transmittance. Streaks
  use the integrated light as a proxy for illumination at the drop.
- `--morning` replays the weather with the Chico solar model advanced by
  16.25 hours. It suppresses lightning. A table integrates refraction, one
  internal reflection and Fresnel losses over a spherical drop for three
  refractive indices. Sunlit rain determines the primary bow's strength.
  This is a directional scattering approximation with artistic exposure.
- `--air-study` takes `--frames 0 1 2 3`. It freezes the opening landscape
  and sun for mist, clear air, early dust and stronger dust. The ground stays
  identical even in the mist panel so that changes in visibility are isolated.

### Seasonal lighting direction

Keep water vapour, suspended droplets and airborne mineral grains distinct.
[Humidity can increase aerosol scattering](https://www.sciencedirect.com/science/article/pii/S1352231016305404)
before fog forms. [Rain scavenging](https://acp.copernicus.org/articles/22/11381/2022/)
depends on particle size. As the rain retreats, let isolated low banks of mist
evaporate and reveal the hills. Hold the sharp horizon while the surface is
still damp. When wind returns, lift dust first from exposed bare patches.
[Soil moisture and cover](https://www.nrcs.usda.gov/sites/default/files/2024-06/Wind_Erosion-FS-24.pdf)
affect entrainment. [Dust absorption](https://acp.copernicus.org/articles/19/15503/2019/)
varies with composition, so keep the warm bias adjustable.

The study uses authored moisture and wind weights, a grey extinction term,
RGB scattering and a painted terrain depth approximation. It does not solve
humidity, condensation or erosion. For the seasonal shot drive those weights
from retained soil water, local plant cover and wind before matching the
opening silhouette.

### 4K draft

The cycle job renders 228 seconds including the return to dry soil. The
film job renders the first 198 seconds through the bee departure. Mount the private project in the watcher checkout. For fresh proofs
run sky before proof. Cycle and film can run independently.

```sh
python -m waxworks.cli production watch -- --submit reed-draft -- --mode sky
python -m waxworks.cli production watch -- --submit reed-draft -- --mode proof
python -m waxworks.cli production watch -- --submit reed-draft -- --mode cycle
```

Each completed second in the quality build directory has 24 frames. The
encoder checks its frame count before renaming it. Repeating film resumes
an interrupted run. Use a fresh quality directory after changing the scene,
renderer or quality settings. The film job joins the 198 sections in order,
checks all 4,752 frames and publishes reed-bed-4k.mp4. It is silent.

- The cloud renderer integrates 432 samples on each of four sky rays per
  pixel. Two frames including the 960 × 540 illumination and 1920 × 1080
  mist passes fit the transport ceiling. The painted ridge and precipitation
  history retain their study resolution. The film uses the west-facing
  sunset pass, with the morning bow reserved for a separate shot.
- Local plant and pollinator passes rasterise 7680 × 4320 and average
  coverage before display conversion. Screen-space contact shading and
  defocus run at output resolution. The hero bee uses full coat density.
  Distant bees and flowers still use simplified geometry.
- Cycle continues the visited pimpernel through abscission, fruit set,
  opening and the slowed seed fall. The last 30 seconds use a cleared
  seed bed and a colour transition to straw. The last six seconds blend
  the pullback into the first frame. This is a draft transition. The final
  output reed-bed-cycle-4k.mp4 must decode to 5,472 frames at 24 fps.
  The separate board command retains its 198-second timeline.

### Reed Bed depth of field

Growth, pollinator visits and the return use the same depth filter in
`scripts/reed_lens.py` for each shutter sample. Supply linear RGB and
axial depth after resolving supersampling. Measure depth and focus in
millimetres and projection in output pixels. At fixed horizontal framing,
doubling the width doubles the blur radius. The wide storm plate retains
deep focus.

The default pupil radius is 1.6% of focus distance, capped at 1.8 mm.
The Gaussian approximation matches the variance of a circular aperture.
Separate near and far colour weights limit spill across the focus plane.
A single depth buffer cannot reveal surfaces hidden behind a silhouette.
Use `tests/test_reed_lens.py` to check blur widths after changes to
pyramid filtering, sampling or the camera projection.

### Reed Bed exposure · LIVE-01

The board and 4K motion job automatically check the instantaneous draft
before rendering. A new, replaced or removed second triggers measurement
of its intervals and both neighbouring transitions. Unchanged intervals
reuse cached results. Each job holds one schedule until it finishes.
The 198-second board uses the same prefix as the 228-second cycle.
Missing footage uses the cap until the next job sees the completed file.
For a forced scan run `PYTHONPATH=src .venv/bin/python scripts/reed_exposure.py`.
The production build keeps the schedule in `motion/exposure.json`.
Use `--instant` for comparisons. CUDA board diagnostics retain instantaneous
samples. The 4K motion job uses paired CUDA requests for the storm.

At 24 fps a 144-degree exposure spans 1/60 second. Track features on
640 × 360 images and measure travel in output pixels. Take the greater of
the global 95th percentile and the busiest supported tile's 90th percentile.
Allow three pixels per sample during exposure, doubling to at most eight.
Use the higher level from the two adjacent intervals across second boundaries.
Missing or lost tracks select eight. Pin the first frame at 0, 29, 38, 128
and 198 seconds. Smooth the visitor camera symmetrically and budget 16 wing
poses per output frame during flight. The draft averages decoded RGB after
undoing its display curve. Clipped highlights cannot be recovered.

For a bounded test run
`python -m waxworks.cli production watch -- --submit reed-draft -- --mode motion --seconds 84 136`.
Omit the seconds for a resumed 228-second cycle. The final blend samples frame zero directly. The motion directory separates outputs by source,
plate and schedule digest. Check 5,472 frames at 24 fps and review the
handoffs before acceptance. The longer cue sheet still requires a new ending.

The exposure clock converts each delivery index into absolute presentation
seconds. Scene evaluation and CUDA batches consume these timestamps directly.
A frame with eight samples still advances playback by exactly 1/24 second.
Each shutter closes before the next one opens. The sampling rate varies
within a second while the movie and soundtrack retain their original timing.
