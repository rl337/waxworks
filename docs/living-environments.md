# Living Environments · path to a continuous take

The proposed cut lasts 210 seconds at 24 fps (5,040 frames, numbered 0–5,039).
The subject starts and ends on soil within a 15 mm field of view. Pull back to
600 mm as plants mature. Show a large fuzzy bumblebee near real time, then
stay with one flower as it becomes a fruit. The final seeds land beside the
opening landmark. Keep one continuous camera and separate clocks for biology,
wind, contact and falling seeds. Sound follows presentation time.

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

### Next milestone · Seed swelling, germination and early growth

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

### Follow-on asset work

1. Carry the final rooted pose into later maturation and branching. Retain
   the seed model and soil landmark for the closing composition.
2. After C, adapt the growth stages to spring draba and stagger the two
   species, then add low hair-grass and juvenile bluegrass. Record whether
   each reference is direct, same genus, same family or inferred.
3. After D, groom the featured bumblebee. Prioritise believable feet, silhouette,
   antennae and pollen. Add a smaller visitor only if the cut has room.
4. After E, match the opening seed family to the closing capsule. Test the
   combined patch before increasing particle counts.

## 4 · Animation and delivery

| Screen seconds | Action and review point |
| --- | --- |
| 0–45 | Seed swelling, germination and early growth on damp soil. Pull back through the first true leaves. |
| 45–90 | Mature the patch at staggered rates. Leave the landing area clear. |
| 90–120 | White flowers give way to scarlet. Hold the wide view before the push. |
| 120–150 | Reserve about 20 seconds for the featured bee. Ease growth down before landing, then resume on the same flower. |
| 150–190 | Follow the curving stalk into capsule ripening. Line up the descent. |
| 190–210 | Open the lid, retime only the short fall, and hold after settling. |

Review a full low-resolution silent cut before locking sound cues. Build sound
from Submediant sources into the shared build tree. After F, verify the 210 s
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
