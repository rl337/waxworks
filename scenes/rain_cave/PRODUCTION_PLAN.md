# Rain cave production plan

> Status update — 2026-12-12: native Metal rendering now runs through a
> user-started worker on the Apple M5 Max. The 216-second film has partial
> checkpoints; its final MP4 is not complete. Normal quality is 128 optical
> samples (visually accepted for the opening comparison); High is 256.
> Hardware-ray refinement passed the probe gate and its 85-frame comparison is
> still in progress. Older milestone/status notes below are historical and may
> describe earlier WebGL/greybox limitations. Later shots still need review.

## Current implementation checkpoint — 2026-12-12

The active scene is the abandoned riverside scaffold, with **216 seconds** of
Submediant v4 audio. Earlier cave/300-second descriptions below are historical
planning context. No realism milestone has been visually signed off.

| Gate | Implemented evidence | Remaining acceptance work |
| --- | --- | --- |
| M0 | Continuous cubic camera travel, independent focal-length keys, full timeline scrubbing | Approve framing and complete mesh camera-clearance review |
| M1 | Existing isolated glass/tin optical studies; full-scene material palette and shadows | Full-scene glass transmission/caustics, wet-stone comparison at masthead quality |
| M2 | Nearest overhead deck anchors, solved release times, growing drop and splash sprites | Necking mesh, surface-following rivulets, retained volume, exact impact collision review |
| M3 | Scaffold feet/clamps/wall ties, wood/masonry/metal/stone shaders, river strip, 1,579 pebbles | Rounded terrain and bank, settled decorative clutter, material refinement and optical glass |
| M4 | All 6,393 score/weather events; causal accumulated wetness persisting into decay | Spatial wetting, pooling and connected drainage; final rain motion review |
| M5 | Optional eight-sample finite-aperture mesh preview; 2560×1440 buffer | Final focus design after shot approval, linear HDR accumulation, shutter sampling, transparent optics and droplet DOF |
| M6 | Original v4 audition audio drives playback; all 1,094 vessel impact samples preserved | Spatial audio remix/reverb for changed placement and audiovisual review |
| M7 | Capability probe and numerical validation reports | Production renderer/sequence exporter and final clips; Metal device unavailable to this process |

Metal probe returned `platform=Darwin`, `device=null`. This does not mean the Mac
has no GPU. The execution process cannot access it. No native render or backend
parity is claimed. WebGL is explicitly the preview backend.

The preview's surface shaders, shadow filtering, drop sprites and wetness response
are artistic approximations. Whole-scene bottles are opaque material stand-ins;
the isolated glass study retains its separate optical implementation. Aperture
samples use per-sample depth buffers; display-space accumulation and sharp rain
sprites are limitations, not production DOF acceptance. Wetness is a causal scene
field, not conserved fluid volume. The original stereo score is unmodified and
has not been spatially remixed for new object locations.

Verification: `validate_review.py`, `check_environment.py` and `./run_checks.sh`
pass. Browser checks cover shadows/materials, aperture rendering, score seeking
and playback starting at 84 seconds, and the existing glass study. No browser
shader errors were reported. Numerical success is not visual milestone acceptance.

Local sources: `local-assets/productions/rain_cave/`. Reports and preview assets:
`build/scenes/rain_cave/`. Start the preview at `http://127.0.0.1:8772/`.


> Current direction: abandoned riverside shed after a long-ago party. Preserve
> Submediant v4 sound IDs, dimensions and 216-second contact timing; placements
> are now art-directed clusters rather than the original grid. M0 is reopened
> for layout/camera review. Timber, roof sheets and shared seating are greybox.
> Release times are recomputed from roof height. Roof-edge anchoring, natural
> clutter, exact mesh contacts, audio panning/reverb and wetting remain pending.



Status: greybox and impact prototypes exist; visual milestones below remain unapproved.
Goal: an approximately five-minute audiovisual shot matching the accepted Tasklight
masthead’s level of realism, shaped to
Submediant's score once supplied. Establish the complete camera move and zooms
first. Add focus pulls and tune depth of field afterwards.

## Current starting point and gaps

- A seeded local blockout contains 1,600 pebbles, 120 beach vessels, three sideways
  cave bottles and one cave tin. OBJ geometry, layout and provisional timing exist.
- Hollow container models and smooth lathed profiles are reusable. Local Tasklight
  studies demonstrate liquid surfaces, rig deformation and optical photon tracing.
- These studies are not a production renderer. Native RenderRequest currently
  limits scenes to 8,192 triangles and 1,024-pixel dimensions and rejects authored
  lights and textures. The cave blockout already has 217,266 triangles.
- The shared camera has static focal length and sensor width. It lacks time tracks,
  a finite-aperture camera model, shutter integration and a production focus system.
- Animation playback, production frame scheduling and the Submediant interchange
  adapter remain to be implemented. Do not advertise a prototype as completed support.

## Visual assets to build

| Asset | First useful version | Near-photoreal finish |
| --- | --- | --- |
| Beach | Uneven terrain and seeded pebble instances; camera corridor | Several stone families, varied shapes/scale, contact settling, fine roughness and mineral variation; wet/dry transitions |
| Cave | Shallow shell, entrance, ledges, ceiling drainage routes | Sculpted fracture/erosion forms, thickness at entrance, medium-scale relief, close-up displacement, damp patches and mineral streaks |
| Bottles | Reuse hollow profiles; upright and sideways presets | Correct lips/bases/walls, subtle manufacturing irregularity, absorption, clean smooth normals, selective grime and surface water |
| Tins/lids | Open shells with rims and separate lids | Beads, seams, rolled edges, dents, aged coatings, restrained corrosion; independently authored contact surfaces |
| Water | Hero beads, falling drops, impact patches and puddles | Attached-bead silhouettes, rivulets, surface films, splash droplets, ripples and wetting response |
| Lighting | Exterior sky/overcast source and cave exposure study | Light transport from entrance, contact shadows, glass reflections/refraction and wet highlights; rain-density progression |

Concentrate geometry and texture detail where the camera passes close, including
surfaces revealed by later focus pulls. DOF guides attention; it cannot repair
wrong silhouettes, floating objects, repetitive scatter or incorrect light transport.
No blanket subdivision increase across thousands of instances.

## Code workstreams

### 1. Time evaluation and camera choreography

Implement typed keyframes and tracks evaluated at arbitrary seconds, independent
of playback rate. Position uses a smooth spatial spline; a separate distance/time
curve controls speed so moving a control point does not arbitrarily change pacing.
Orientation uses quaternion interpolation or an explicit look-at track with roll
and stable up-vector handling. Avoid flips when tilting toward the ceiling.

Camera owns animated focal_length_mm, aperture_f_number, focus distance or target,
sensor dimensions, exposure/shutter settings and clipping planes. Preserve the
existing static camera API through a static/default track adapter. Focal length
changes perspective field of view and ray generation, not post-render image scale.

Store scene poses, camera path, section durations and event schedule separately.
Retiming sections changes timing without modifying geometry. Record a stable seed.
Check camera clearance against the cave, beach and vessels. Provide timeline
scrubbing and cheap low-resolution previews before implementing final DOF.

Acceptance: deterministic evaluation at out-of-order times; endpoint continuity;
no orientation flips; constant-speed path test; correct field of view for known
lens/sensor values; no near-plane intersections on the complete reviewed path.

### 2. Pebbly beach and vessel placement

Introduce terrain/rock mesh objects, reusable geometry instances, a seeded surface
scatter definition and typed placement exclusions. Use density/size/orientation
fields, minimum separation and support queries rather than uniform random dots.
Cluster vessels plausibly while protecting hero compositions and the camera route.

Use a cheap settling/collision pass or bounded authored corrections: stone/stone,
vessel/stone and vessel/vessel contacts. Preserve placements when only render
quality changes. Support mesh levels of detail, frustum culling and instanced
acceleration structures; transitions must not pop during camera motion.

Acceptance: identical seed gives identical IDs/transforms; no hero penetration;
no visible repeating rock pattern; silhouettes remain stable across LOD changes.

### 3. Droplet formation, flight and impacts

Author roof emitters with surface anchors, accumulation state, release thresholds
and independently retimeable rate envelopes. Keep exterior rain, roof runoff and
musical tempo separate; allow delayed roof response and staggered emitter activity.

Start with a deterministic authored droplet system, not a full fluid solver:
volume/shape growth, necking at detachment, gravity-driven flight, collision queries
and impact events. For scored hero hits, solve release time from desired contact
time and trajectory; do not teleport a falling drop to repair sync.

Use swept collision tests/substeps to avoid tunnelling through thin glass or tin.
Impacts carry surface normal, speed, contact position, object/source ID and event
ID. Sideways bottles receive body hits; upright tin hits distinguish rim, wall and
bottom. Sparse hero splashes get explicit droplets and ripple geometry; background
rain uses a separate cheaper representation.

Acceptance: each hero drop reaches its intended surface at its scheduled time;
release precedes contact by the computed flight time; simulation is deterministic
when resuming checkpoints; visible and audio contact use the same event record.

### 4. Water on surfaces

Add a composable WetSurface state: coverage, film thickness, drying history and
surface runoff direction. Sample it in the material to modify layered reflection,
roughness and substrate appearance. Glass receives a water interface, not a generic
darkening multiplier. Pebbles, metal and porous rock need different wet responses.

Large beads and rivulets require geometry where they change silhouette or refraction.
Smaller water detail can use surface textures/normal fields. Anchor droplets in
surface coordinates so they do not swim when objects or cameras move. Add
contact-angle and surface-tension controls; viscosity affects motion/damping rather
than being used as the sole control of equilibrium bead shape. Track accumulated
water sufficiently to avoid inexplicable jumps in wetness or fill level.

Acceptance: water stays attached; runoff follows local slope; rivulets join without
obvious discontinuities; impacts update wetness; dry/wet comparisons read under the
actual scene lighting. Detailed coupled fluid behaviour is an optional later tier.

### 5. Production rendering and DOF

Retain constructor-injected renderer interfaces and explicit capability reporting.
Create a production rendering contract rather than silently relaxing the inspection
renderer's bounds. Add instancing/BVH acceleration, authored light sampling,
shadows, textured material evaluation, multilayer dielectric transport and linear
HDR output. Metal remains preferred; WebGL remains a labelled preview path.

Evaluate path tracing with robust light sampling for the final renderer. Ordinary
camera-path sampling alone may converge poorly for glass caustics; benchmark a
compatible photon/light-tracing strategy on a small scene before adopting it.
Prototype caustics must share transforms, normals and materials with visible geometry.

After full-shot review, add a finite-aperture lens model and aperture sampling;
author focus tracks and aperture changes. Integrate shutter-time sampling for
rain and moving drops. Use stable sampling and conservative denoising so small
highlights, bokeh and water do not shimmer or disappear between frames. Any
screen-space DOF is preview-only and must disclose transparent-depth limitations.

Acceptance studies: dry/wet stone; hollow bottle; drop on glass; bead on metal;
foreground occlusion with shallow DOF; animated focus/zoom pull with bright wet
highlights. Review moving sequences at delivery size, not just stills. Record
reference comparisons and frame-time/memory measurements without claiming unrun parity.

### 6. Submediant handoff and render production

Propose 24 fps and 48 kHz, with frame 1 at time zero. Preserve subframe/sample timing
for sound; 300 seconds is 7,200 picture frames. Import score section/tempo markers
and source stems when available, then tune camera speeds, zooms, emitter rates,
individual contacts, climax and final decay. Wind sources use continuous envelopes.

Keep direct sounds, exterior rain/wind and cave reflections separate. Final silence
includes ambience and reverb tails. Do not derive unsupported tones from geometry
or generate replacement foley for Submediant's studies.

Implement frame-range jobs with deterministic scene evaluation, checkpoints,
cancellation, progress, bounded memory and resumable image sequences. Render
geometry/material/time configuration hashes with each job. Assemble audio/video
only after picture and sample/time mapping validate. Preserve linear masters and
apply one consistent display transform for reviews and delivery.

## Ordered milestones and review gates

The acceptance target is **as real as the accepted documentation masthead**, carried
through a moving scene. This replaces an open-ended pursuit of photographic
indistinguishability. See [REALISM_MILESTONES.md](REALISM_MILESTONES.md) for the
reference, deliverables, dependencies and pass conditions.

| Milestone | Deliverable | Current state |
| --- | --- | --- |
| M0 — Shot and reference lock | Reviewed full animatic and fixed masthead comparison | First animatic exists; review pending |
| M1 — Masthead-quality stills | Glass, tin and wet stone close-ups under cave lighting | Approximate glass/tin prototypes only |
| M2 — Convincing water motion | Roof bead, detachment, impact, splash and attached wetting | Ballistic cues exist; formation/wetting unfinished |
| M3 — Finished visible environment | Beach, cave, settled vessels and coherent lighting | Greybox only |
| M4 — Full weather arc | Five-minute preview with building rain and natural decay | Provisional drip cues only |
| M5 — Lens and temporal finish | Focus pulls, DOF, shutter and stable moving highlights | Deferred until shot review |
| M6 — Score conformity | Submediant events aligned with contact and scene sections | Waiting for score; earlier work can proceed |
| M7 — Final render | Reviewed clips, measured budget and resumable full sequence | Not started |

## Immediate next implementation slice

Compare the current cave glass study with the accepted masthead. Reuse its proven
bottle profile, normals, absorption and material behaviour where compatible, then
bring one glass close-up to the same visual standard under cave entrance lighting.
Record renderer gaps separately from appearance defects. This is the first M1
proof; do not expand detail across the whole beach before it passes.
