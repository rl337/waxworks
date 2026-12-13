# Rain cave review status

> Status update — 2026-12-12: native Metal rendering now runs through a
> user-started worker on the Apple M5 Max. The 216-second film has partial
> checkpoints; its final MP4 is not complete. Normal quality is 128 optical
> samples (visually accepted for the opening comparison); High is 256.
> Hardware-ray refinement passed the probe gate and its 85-frame comparison is
> still in progress. Older milestone/status notes below are historical and may
> describe earlier WebGL/greybox limitations. Later shots still need review.

> Current direction: abandoned riverside shed after a long-ago party. Preserve
> Submediant v4 sound IDs, dimensions and 216-second contact timing; placements
> are now art-directed clusters rather than the original grid. M0 is reopened
> for layout/camera review. Timber, roof sheets and shared seating are greybox.
> Release times are recomputed from roof height. Roof-edge anchoring, natural
> clutter, exact mesh contacts, audio panning/reverb and wetting remain pending.



The first greybox camera pass is available. The two impact studies are prototypes,
not accepted photoreal proof shots. No final score, DOF, or production frames have
been rendered.

## Review

Run from the repository root:

```sh
.venv/bin/python local-assets/productions/rain_cave/build_review.py
.venv/bin/python local-assets/productions/rain_cave/validate_review.py
.venv/bin/python -m http.server 8772 --bind 127.0.0.1 --directory build/scenes/rain_cave
```

Open http://127.0.0.1:8772/. Scene sources are local-only under
`local-assets/productions/rain_cave`; generated files remain under `build/`.
These scripts are an experimental scene preview, not a public rendering API.

- Whole shot: 300 seconds, sampled at 24 fps, with independently animated focal
  length. Scrub with the timeline or Seconds field; 10x playback takes 30 seconds.
- Sequence: beach, cave reveal, first drips, ceiling build, climax, decay, silence.
- Blockout: 124 vessels, 1,600 pebbles, cave shell, 184,562 triangles.
- 2,905 deterministic drip cues from 16 emitters. Hero contact heights come from
  vertical intersections with the actual vessel triangles. Other emitters land
  on the ground. These are pacing cues, not a water simulation or Foley sync.
- Glass and tin studies: four seconds each; contact at exactly 2 seconds. The tin
  camera looks down far enough to expose the interior impact point.

## Verification

Browser checks covered beach framing, cave reveal, ceiling cues, both impact
studies, exact time input and mode switching. No browser errors were reported.
Numerical checks cover camera bounds within the analytic cave envelope, frame
continuity, view-direction validity, focal-length bounds, ballistic contact,
intensity increase and binary stream sizes. They do not establish collision-free
camera travel through scattered objects.

Repository `run_checks.sh` passed: 122 tests, package build, documentation build,
104 documentation tests and contract/link checks. The local preview numerical
checks are separate and passed.

## Remaining before acceptance

1. Review composition and pacing throughout the full shot. Camera interpolation
   currently eases to a stop at each key; decide where continuous travel is better.
2. Improve cave shape and pebble coverage, resolve scatter collisions and add
   convincing contact shading. Greybox objects intentionally have simple detail.
3. Replace approximate close-up optics with production light transport, textured
   metal/glass/stone, physically coherent surface wetting and resolved highlights.
   The current WebGL studies use analytic shapes, environment-only specular
   reflection, limited refraction bounces and authored splash particles. They do
   not establish caustic accuracy, fluid-volume conservation or photoreal quality.
4. Add roof-fed bead formation and continuous rivulets; current close-up drops
   begin growing at a fixed point without a visible roof attachment.
5. Bring the production Metal renderer to the capability and scene-size level
   needed for these shots. WebGL is temporary review infrastructure.
6. Tune focal distance/aperture after the camera path is approved. Retarget cues
   to Submediant events after the score arrives.

## Quality target

The agreed target is the realism of the accepted Tasklight masthead, maintained in
motion. Follow [REALISM_MILESTONES.md](REALISM_MILESTONES.md) for acceptance gates;
the prototypes above have not yet met that baseline.

## Long-neck glass revision

The glass close-up now has three independently selectable reference-based shapes,
three glass absorption presets and three original fictional beer labels:
Subtidal Amber Ale, Tidemark Pilsner and Low Lantern Pale Lager. Clean SVG label
sources are under the local scene directory. All scene bottles now use the
long-neck family; the full animatic remains greybox and does not yet display
finished labels or the three detailed shape profiles. Its layout records glass
and label choices for the environment pass.

The close-up adds continuous shoulder/neck curves, a thickened crown finish with
lip, undercut and lower collar, sharper boundary tracing, explicit glass-path
absorption, four camera samples per pixel at 1280×720 and filtered CPU light-path
caustics. Brown absorption reuses Tasklight's artistic coefficients; green/clear
are new artistic presets. It is still a WebGL preview, not Metal production parity.

Reference ledger: `local-assets/productions/rain_cave/references/sources.json`.
The three Ardagh product drawings supply overall heights, diameters, label-panel
heights and finish designations. Shoulder controls, taper, lip radii, wall and bore
are estimates and not certified manufacturing dimensions. Reference documents stay
local and are not redistributed as project-owned assets.

Validation: all three profiles pass empty-bore, solid-base, thick-lip and normal
orientation checks. All nine shape/colour light maps have nonzero deposits; clear
transmits more integrated energy than the coloured variants, with the intended
channel ordering. Browser checks cover colour/label changes and crown detail.
Reflections remain environment approximations, caustics use a fixed directional
light and filtered density, and fine optical edge noise is still visible in the
magnified mouth view. No claim of completed M1 visual approval.

Additional local checks:

```sh
.venv/bin/python local-assets/productions/rain_cave/check_glass_study.py
```

## Scaffold, riverside setting and party layout — initial implementation

The next three environment tasks now have a local mesh blockout:

- `scaffold_assembly.py` exposes width, depth, bay count, level heights, frame
  material, bracing, missing deck bays, exposure months and seed. Timber and metal
  aging responses are constructor-injected. Each component exports its exposure
  and response. Decks use the warped, checked timber geometry from the aging study.
- The building flank has a loading opening, sill and flood mark. A pebble bank
  meets a separate river strip; a bench, block ledge and fallen board provide
  resting surfaces. Water and masonry remain greybox representations.
- Thirty sounded props keep their handoff identities and dimensions but now form
  irregular clusters. Four fallen bottles and twelve caps add unscored debris.
  All 1,094 vessel impact frames are retained, with contact positions translated
  and drop release times recalculated for the new placements.

Sources: `local-assets/productions/rain_cave/`. Preview: `http://127.0.0.1:8772/`.
The whole-shot camera now pulls back in front of the scaffold, avoiding the lower
platform that blocked the former cave camera at 84 seconds. It remains provisional.

Validation: assembly variants have finite, indexed meshes and unique component
names; sounded vessel footprints are separated; review export and trajectory
validation pass. Repository checks pass. The current export contains 1,579 pebbles,
30 sounded vessels and 5,185 camera samples over the 216-second handoff.

These are built prototypes, not masthead-quality milestone acceptance. Remaining
work includes scaffold couplers/feet/ties, detailed masonry and river terrain,
material rendering, comprehensive collision review, physical runoff attachment,
and the final camera and focus pass. The river strip is not simulated water.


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


## Focused glass integration — first preview pass

The full-scene WebGL pass now renders opaque geometry first, copies that colour
buffer, then renders visible glass with screen-space refraction, Fresnel reflection
and Beer–Lambert absorption. Each aperture sample receives its own opaque snapshot.
The active render target is never sampled directly. Depth keeps foreground opaque
objects in front of the bottles. Browser review at 12 seconds shows the ground and
pebbles through amber, green and clear bodies; aperture on/off produced no reported
shader errors.

This is a bounded thin-wall approximation: fixed IOR 1.52, estimated two 2 mm walls,
normal-dependent optical distance and a 60 mm projected refraction offset scale.
It is not the final glass milestone. It cannot reconstruct hidden background,
compound transmission through overlapping bottles or glass caustics. Glass still
casts opaque shadow-map silhouettes. Absorption presets are selected from the
existing material colours; they need explicit per-object optical parameters before
production use. The remaining work stays focused on glass before runoff or blur.
