# Debris particle effects

`debris-effects.json` authors independent leaf, plant-fragment and dust families,
plus three local eddies. Each family owns its count, drag, settling response,
gravity multiplier, spin, bounce, size range and opacity. These are art-directed
preview coefficients, not calibrated aerodynamic material measurements.

| Family | Count | Behaviour |
| --- | ---: | --- |
| Leaves | 96 | Broad tumbling particles with orientation-dependent flutter/lift |
| Plant fragments | 72 | Lower air coupling, faster settling and stronger ground bounce |
| Dust | 192 | Strong air coupling, weak settling, low opacity, no leaf flutter |

All families receive the same injected `NoiseWind` used by the grasses, including
score-driven wind-direction cues. Eddy velocities add to that shared field.
Each eddy has a centre, radius, axis, angular speed, axial flow (`lift`) and timed
strength keys. Current authored zones are the wall-side curl, a horizontal-axis
roll beneath the plank, and a rising swirl beside the reeds. This is a prescribed
velocity field, not a CFD solution or geometry-generated turbulence.

The fixed 120 Hz simulation runs 12 seconds before frame zero. It exports 60 Hz
position/orientation samples for the full 216-second shot (149.3 MB, 360 particles).
At frame zero 261 particles are airborne: 65 leaves, 4 fragments, 192 dust motes.
A bounded upwind emitter replaces expired/out-of-bounds particles. Generation IDs
prevent interpolation across respawns; birth opacity fades in. Replay and scrubbing
are deterministic. The browser interpolates the baked samples and draws small
meshes; it does not rerun the simulation per frame.

Three preview checkboxes isolate the families. The rendered-frame cache includes
these toggles in its key. Ground contact is implemented; collisions with containers,
blocks, boards and building walls remain future work. Dust is discrete translucent
particles, not a volumetric scattering field. Leaves have three varied blade profiles, curls, midribs, side veins, dry colour
variation and petioles. Fragments are tapered three-dimensional stems/splinters.
Dust uses camera-facing radial meshes with transparent edges. Leaf surfaces tumble
as a unit; flexible deformation and detailed botanical textures remain future work.

Rebuild: `.venv/bin/python local-assets/productions/rain_cave/debris_particles.py`.
The whole-scene builder also calls this export. Verification: `check_debris.py`
checks deterministic replay, opening activity, eddy circulation/locality, different
family responses and finite full-shot samples. Browser opening frame and family
toggles inspected; repository checks pass.

The wind-speed multiplier is now 1.8 (previously 4.0), eddy angular speeds are
55% of their previous values, spin is reduced to 55%, and speed is capped at
3 m/s. Lifetimes are 14–24 seconds. The simulation retains distinct family drag
and gravity. Fine motion is cached at 60 Hz and interpolated for shutter-time
samples; see OPTICAL_CAMERA.md.
