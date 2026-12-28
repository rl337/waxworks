# Riverbed Resonance

Managed production ID: `riverbed-resonance`.

This source tree retains its legacy layout so existing render jobs and source
editions keep working. `production.json` declares source roles, dependencies,
provenance and relocation/publication blockers. Run `waxworks projects validate
riverbed-resonance` to inspect them. The public scene brief and production card are
separate curated documentation; generated outputs remain under outer `build/`.

Active source paths resolve through production IDs and the workspace boundary.
Copied-source startup/import checks cover renamed directories and public-root depth;
this is not a new full render. Frozen score/edition paths are provenance only.
Downloaded reference media lives under outer build/references; see production.json
for permalinks and modelling purposes. Git operations remain manual. These authored production sources are public.
Software is MIT and original artwork is CC BY 4.0; retain bundled third-party
software notices. Downloaded references and generated deliveries are not sources.

## Rebuilding audio

Build the camera-following mix from the original Submediant project sources
for edition `v5-riverbed-camera-03`. Place its 216-second stereo 48 kHz master
at `build/productions/riverbed-resonance/handoff-v5-camera/master.wav` in
the Waxworks workspace. Sequence assembly also accepts `--audio PATH`.
Review export and muxing require audio. Source validation does not.

Keep rendered audio out of Git. The frozen handoff scripts and
`delivery-history.json` document the original delivery. They do not replace
the producer project or guarantee a byte-identical rebuild.
