# Rain and wind preview

The whole-shot WebGL review now includes brighter directional sun, moving procedural
cloud shadows driven by the rain-rate track, impact-driven ground wetness, surface
beads/runoff, wind-driven plant motion and airborne plant fragments.

## Weather data

`weather_details.py` exports a deterministic 64 × 64 deposition grid over the central
12 × 12 metres at 2 Hz. Ground-impact events add coverage, with a 180-second decay
time. The shader combines that coverage with fine mottling, darker soil and reduced
roughness. Dry initial coverage is exactly zero. This is a deposition approximation,
not a water-depth or infiltration solver.

Runoff uses the exported container profiles and board/block/sill bounds. Surface
bead density now follows the same six-second smoothed rainfall estimate for every
container, independently of note-hit frequency. Each container has at most one
small run, or two during heavier rain, with deterministic staggered phases.
Bead radius is 1.1–1.6 mm, elongation 1.35, with opacity fades; runs stay close to
the actual outer profile. Each ledge has at most one intermittent 1.3 mm bead.
The overall geometry budget remains 120 beads. Scored falling drops and impact
sample times are unchanged. These are surface-animation proxies, not a
mass-conserving fluid simulation or fully refractive water volumes.

Debris uses a separate baked particle system: 96 leaves, 72 plant fragments and
192 dust motes. See DEBRIS_PARTICLES.md for family responses and eddy controls.

`wind-motion.json` shares the plant wind field with debris. Drone root-voicing cues
turn a persistent rightward wind toward the foreground over 1.2 seconds. This is an
artistic synchronization to the score; pitch is not being inferred from wind speed.

## Cached review

Use **Bake from current time** to cache 4 or 12 seconds (or request the rest of the
shot). Cached playback uses the original audio clock at 12 fps, 960 × 540. Each baked frame combines the selected 32/64/128/256/512 lens and shutter samples with
two glass paths per sample. Linear half-float HDR accumulation precedes tone mapping.
See OPTICAL_CAMERA.md for the lens and shutter model.

Frames are stored in browser IndexedDB. Each bake stops at 128 MiB or on quota
failure and retains completed frames. This is a per-bake budget, not a total cache
quota. Settings for aperture and glass diagnostics are part of the cache key.
Live review still traces at lower sample counts; baking costs more time up front.
The environment reflection probe remains static, while direct cloud illumination
and ground darkening also affect the simplified opaque receivers inside glass paths.

## Verification

A 48-frame segment from 8–12 seconds completed and played from the cache. Browser
shader compilation succeeded; the 100-second tin close-up shows clinging droplets.
Plant checks cover deterministic replay, coherent gusts, bounded bend, rain impulses
and preservation of scored impacts. Repository checks pass. Full-shot cache baking
and photoreal production acceptance remain outstanding.

## Cloud and porous-surface revision

Cloud shadows move from the opening frame, reach full coverage at 18 s, remain
overcast through the main rain, and open from 188–216 s. Direct sunlight falls
to 10% under full cover, with a modest diffuse sky increase; cloud movement is
independent of individual note hits. This is an authored preview envelope.
Concrete uses spreading stochastic absorption patches and up to 43% darkening,
retaining high roughness; wood darkens along grain and gains a restrained film.
Both retain accumulated weather history when the sky clears. This approximates
porous uptake, not a solved moisture diffusion or scaffold rain-occlusion model.
Rain point diameter and minimum pixel size are reduced; persistent 12-second
contact dots now last 0.65 s. Note impact times and counts remain unchanged.
The reflected environment cube remains a static opening capture.
