# Rain cave — five-minute audiovisual scene

> Current direction: abandoned riverside shed after a long-ago party. Preserve
> Submediant v4 sound IDs, dimensions and 216-second contact timing; placements
> are now art-directed clusters rather than the original grid. M0 is reopened
> for layout/camera review. Timber, roof sheets and shared seating are greybox.
> Release times are recomputed from roof height. Roof-edge anchoring, natural
> clutter, exact mesh contacts, audio panning/reverb and wetting remain pending.



## Creative direction

A pebbly beach is scattered with many bottles and tins. Wind across the bottles
creates a soft drone. The camera retreats from the beach, revealing that we are
inside a shallow cave. Several bottles lie on their sides; drops begin falling
from the roof onto their glass surfaces and nearby tins. The camera pans up to
show droplets forming on the ceiling. Rain builds, the drops accelerate, and the
song reaches a climax. Rain then subsides, the remaining resonances decay, and
eventually everything is silent.

This replaces the earlier 24-second, no-music study. Build the scene now; align
fine timing with Submediant's completed score later. All timings below are editable.

## Provisional 300-second structure

| Time | Picture | Sound relationship |
| --- | --- | --- |
| 0–55 s | Low beach view: pebbles, many bottles and tins at household scale | Soft wind-driven bottle drones; sparse weather |
| 55–100 s | Smooth physical camera pullback through entrance, revealing shallow cave | Exterior sound gains distance; sheltered details emerge |
| 100–155 s | Sideways bottles and open tins; first ceiling drops and impacts | Individual glass and metal contacts become identifiable |
| 155–205 s | Camera pans up to ceiling beads forming and releasing faster | Rain and drip density rise; preserve source correspondence offscreen |
| 205–250 s | Camera returns to impact area, with beach visible beyond | Accelerating patterns meet the song's climax; exact peak follows score |
| 250–292 s | Rain eases; fewer drops; still vessels and wet pebbles | Thin the texture, then let last impacts and reverberation decay |
| 292–300 s | Quiet hold in cave | Provisional final silence; no persistent surf or wind bed |

The final camera return and eight-second silence are staging proposals, not locked
score requirements. Start with one continuous camera path; add cuts only if useful.

## Layout and assets

Metres, Z up. Entrance Y=0; sea/beach towards negative Y; cave towards positive Y.
Initial cave envelope: 4 m wide, 5 m deep, 2.8 m high. Beach blockout: 12 × 16 m.
Use seeded, art-directed scattering: many pebble instances and roughly 120 beach
vessels initially. These are density-study counts, not final production targets.
Keep a clear route for the camera. Avoid visibly floating or intersecting hero
objects; background collision clean-up remains a separate gate.

Build a small reusable family of open, hollow bottles and tins, then vary size,
colour, orientation, weathering and fill. Foreground bottles on their sides receive
external glass impacts; upright tins receive rim/interior impacts. Do not replace
those contacts with water-in-jar sounds. Keep open mouths visible where relevant.
Wind drones are assigned from the score/studies, not inferred from every bottle.

Retain legacy source IDs rain_tin, rain_lid, wind_jar, wind_tin, drip_jar and drip_tin
where those objects are retained. Additional sideways heroes use drip_bottle_01–03.
The first blockout includes these three and drip_tin; remaining legacy props are pending.

## Build now; synchronise later

Build geometry, material families, object IDs, droplet emitters/targets, camera
control points, and section-level intensity envelopes now. Store section timing
separately from spatial data. Camera moves and weather envelopes use normalised
section progress, so a longer phrase does not require remodelling.

Treat wind, exterior rain, roof wetness, drip rate and musical tempo as distinct
controls. Roof drips may lag rainfall; no instant one-to-one mapping is implied.
Droplets accumulate, detach, fall and make contact. For hero events, derive release
time from the chosen impact time and fall duration. Sideways bottles require body
contact targets, not mouth targets. Initial effects are authored, not fluid simulation.

Proposed timing: 24 fps, 48 kHz audio, frame 1 at time zero. A 300-second result is
7,200 frames; one frame spans 2,000 audio samples. Preserve sample-accurate sound
onsets and subframe event times rather than rounding all audio to picture frames.
Final duration, tempo map and cue times remain pending Submediant's score.

Each discrete event carries event ID, source ID, release/impact times, world-space
contact point, surface/material, excitation type and audio variant. Continuous
wind sources use intervals/envelopes. Keep direct sources, exterior weather and
cave reflections in separate stems. No substitute foley is generated here.

## Production milestones

1. Environment blockout and camera route: beach, cave, scatter, hero placements.
2. Silent low-cost animatic of the complete arc; review pacing and source visibility.
3. One falling-drop/glass-contact study, then a tin contact; add ceiling bead growth.
4. Wet-material and lighting studies, including glass; renderer capability checks.
5. Import score markers/stems and adjust sections, event rates, camera and climax.
6. Review synchronisation, mix perspective, render budget and final silence; render
   checkpointed frame ranges, then assemble picture and sound.

Authoring sources live under local-assets/productions/rain_cave; generated outputs
under build/scenes/rain_cave. Preview geometry is deliberately coarse. Metal remains
the preferred production renderer, but full scene optics/animation/audio assembly
are not yet implemented. Set measured render budgets before final-resolution work.

## Depth of field — strong creative direction

Use pronounced shallow depth of field throughout. Focus is an authored camera
track, separate from camera motion and section timing, so it can be retimed to
the score. This is planned rendering behaviour, not an implemented capability.

- Beach: begin close to a bottle mouth or a small group of vessels in focus.
  Foreground pebbles and distant bottles fall strongly out of focus. Shift focus
  between selected drone sources; do not try to keep the whole beach readable.
- Cave reveal: carry focus with the beach briefly as the camera retreats, then
  rack to the nearby sideways bottles. Allow a short, less shallow passage if
  needed to establish the cave entrance and spatial relationship.
- First drips: favour a sharp receiving surface and the last part of the drop's
  fall. Let the impact remain readable through the initial splash or vibration.
  Use separate focus pulls to introduce other glass and metal voices.
- Ceiling pan: rack from the vessels to a specific growing bead, then follow its
  release in a dedicated detail shot if useful. Do not hunt focus after every
  background drop; visual emphasis should follow selected musical events.
- Build and climax: increase the activity within the focused region rather than
  making every layer sharp. Occasional broader focus can reveal the ensemble,
  followed by a deliberate return to one source.
- Decay: settle on the last active vessel or drop and hold focus through its
  resonance and the final silence. Avoid idle autofocus or constant focus motion.

Store focal length, sensor dimensions, aperture/f-number, focus target ID and
optional world-space target/offset, plus transition timing on each camera track.
Use physical scene scale. Choose aperture by visual review after framing; no
single f-number is locked for the entire film. Large focus changes should be
smooth and deliberate, without unintended changes in framing.

Prefer finite-aperture camera sampling for final images: glass, overlapping
silhouettes, foreground occlusion and bright wet highlights need correct blur.
Any depth-buffer preview approximation must be labelled and reviewed for halos,
transparent-surface depth errors and temporal shimmer. Budget enough sampling
for stable bokeh across moving droplets; a sharp still does not validate a shot.

First DOF acceptance study: one foreground pebble, a bottle receiving a drop,
and wet background highlights. Review a short animated focus pull at final
viewing size before applying the effect across the five-minute sequence.

## Implementation plan

See [PRODUCTION_PLAN.md](PRODUCTION_PLAN.md) for asset work, camera/timeline code,
beach scattering, droplets, wet surfaces, renderer upgrades and ordered review gates.
