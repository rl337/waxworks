# Rain cave realism milestones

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



## Agreed target

Match the realism of our accepted Tasklight masthead, then preserve that quality
in motion. We are not setting a new requirement to be indistinguishable from live
photography. DOF is an artistic choice after shot planning, not a way to hide
unfinished hero objects.

Visual baseline: [masthead-scene001.png](../../docs/sphinx/_static/brand/masthead-scene001.png).
Reference SHA-256: `c71599e111d8894d674614634dbc29520445556c7b553bd783766a12638be99e`.

Use this fixed image for glass readability, material separation, soft contact
shadows, restrained highlights, smooth silhouettes and visible transmitted light.
Cave lighting should retain its own mood; matching the benchmark does not mean
copying the desk lighting or its brightness. Water motion, cave rock and rain have
no direct masthead equivalent and require their own motion review.

## Review method

At each gate, retain the source/configuration, renderer identity, seed, stills or
clip, and remaining defects. Compare at the intended display size and comparable
object size in pixels; also inspect full-resolution crops for faults. Judge moving
material over several seconds rather than approving a single attractive frame.

Review first without DOF. After M5, retain a sharp diagnostic version alongside
the final lens treatment. Do not use a blur pass to conceal geometry or sampling
faults. A successful export or passing math test does not mean visual acceptance.

Metal remains the preferred production backend; WebGL remains an explicitly
labelled preview. Image-quality acceptance and native-backend readiness are separate:
a good WebGL frame can establish the look without claiming that Metal can render it.
Port reusable scene/material definitions through the existing injected interfaces;
avoid maintaining unrelated versions of the bottle or water model for each backend.

## M0 — Lock the shot and the visual reference

Deliver the full silent 300-second animatic with beach pullback, cave reveal,
ceiling pan, climax, decay and silence. Review key framings and continuous travel;
remove accidental pauses at camera keys. Focal length remains independently animated.

Pass when scale, composition, camera clearance and the sequence are approved.
Timing remains retimeable for Submediant. The existing animatic is a first pass,
not a signed-off camera path. Masthead baseline selection is agreed.

## M1 — Match the masthead in three small still studies

Build a sideways hollow glass bottle, an open tin, and a dry/wet stone pair under
one coherent cave-entrance lighting setup. Reuse the masthead's working optics and
surface treatment where applicable. Add bevels, rim/base thickness, controlled
roughness and restrained imperfections only where they improve the comparison.

Pass when:

- Glass reads as a hollow material with thickness, refraction and absorption;
  no visible lathe bands, jagged rim, missing faces or opaque-looking fill.
- Metal has readable rolled edges and reflections, without looking like plastic.
- Objects sit on their support surfaces with convincing contact shadows.
- Wet stone and beads read through reflections and surface response, not only tint.
- Transmitted light responds to lighting and object placement; effects remain
  attached to the scene rather than looking painted on.
- At the same object size in pixels, the studies are at least as convincing as
  the masthead. Preserve the reference comparison for review.

Start with the glass still. Native renderer gaps include scene capacity, authored
lights, materials/textures, shadows and dielectric transport. Implement the bounded
subset needed for this test before scaling to the whole environment. Benchmark
caustic cost/quality on this small setup; do not require a new general fluid solver
or exhaustive optical effects to pass the agreed appearance target.

## M2 — Make water convincing in motion

Deliver two 5–10-second clips: a roof-fed bead hitting the sideways bottle and a
drop striking the tin interior. Show attachment, growth, necking, release, flight,
contact, splash and residual water. Add surface-anchored beads or short rivulets.

Pass when drops have an observable source; impacts occur at the surface without
teleporting or tunnelling; splashes have plausible scale; remaining water adheres
and follows gravity. No abrupt unexplained disappearance or wetness reset. Keep
contact angle/surface tension distinct from viscosity. Deterministic authored
motion is acceptable if it passes visual review; full fluid simulation is optional.

Dependencies: M1 materials. Contact events remain score-independent and retimeable.

## M3 — Bring the visible environment to the same level

Finish the camera-visible beach, rock shell, ceiling and vessel clusters. Use varied
stone families and density, supporting contacts, irregular cave forms, roof drainage
anchors, plausible vessel orientations and consistent material scale. Resolve
visible intersections and obvious repeated patterns. Light the interior from the
entrance with readable detail and a believable falloff into the cave.

Deliver beach, cave entrance and ceiling stills plus a traversal preview. Pass when
hero areas meet M1 quality and background detail supports the image without floating
objects, texture repetition, faceting or popping. Allocate detail according to the
reviewed camera route, including areas that later become sharp.

Dependencies: M0 camera review and M1 material/lighting baseline.

## M4 — Build the complete weather progression

Deliver the full five-minute preview with sparse early drips, increasing roof
activity and rain, climax, taper and final stillness. Keep exterior rainfall,
roof runoff and musical contacts separately controllable. Roof response may lag
rainfall; wet surfaces should remain wet after rain stops.

Pass when changes feel continuous, emitter patterns do not visibly loop, water
accumulation does not reset, and the ending allows the intended decay. Extend the
M2 behaviour to hero contacts; use cheaper representations for distant rain.

Dependencies: M2 and M3. Provisional timing does not wait for the score.

## M5 — Finish the lens treatment and stability in motion

After approving the whole shot, author focus targets, focus pulls and aperture.
Maintain independent focal-length animation. Add shutter-time sampling for falling
water and camera motion. Tune antialiasing and sampling for glass edges, wet glints,
small droplets and out-of-focus highlights.

Pass when focus guides attention without hiding important action; foreground
occlusion and transparent objects behave convincingly; moving highlights and
silhouettes do not crawl, flicker, smear or disappear. Review beach, glass impact,
ceiling and peak-rain clips at delivery size. Screen-space preview DOF does not
establish production lens acceptance.

Dependencies: M0 and M4. Final framing changes require renewed camera clearance checks.

## M6 — Conform to Submediant

Import the finished score's sections and contact cues. Retime camera and weather
without rebuilding geometry; solve drop release times from desired impact times.
Keep sound and visible impacts tied to the same event identity and subframe time.

Pass when hero impacts align with audible attacks, the climax works with the camera
and rain, and the final silence includes ambience and reverb tails. Recheck M2/M5
clips after retiming. This milestone waits for the score; M0–M5 need not.

## M7 — Render and accept the complete film

First render representative glass, wide beach, ceiling, peak-rain and shallow-DOF
clips on the production backend. Record resolution, samples, frame time, memory,
noise and temporal defects. Choose final settings from measured quality and cost.

Pass when these clips retain the approved look, native capabilities are verified,
frame-range resume reproduces results, and the assembled film has no missing frames,
colour-transform changes, flashes or sync drift. Keep linear image masters and
configuration hashes; approve the complete film at normal playback speed.

At 24 fps, 300 seconds is 7,200 frames. Illustrative compute costs are 20 hours at
10 seconds/frame or 120 hours at 60 seconds/frame, before retries and encoding;
these are arithmetic examples, not performance forecasts.

## Current position

M0 has an initial greybox; M1 has approximate WebGL studies. Neither is visually
approved. The existing deterministic drip cues help M4 planning but do not complete
M2 or M4. Next concrete deliverable: one glass still matching the masthead.
