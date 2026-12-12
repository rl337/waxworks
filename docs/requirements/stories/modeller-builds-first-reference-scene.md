# Harlan builds the first reference-led scene

- ID: `modeller_builds_first_reference_scene`
- Persona: `harlan_jessop` — Harlan Jessop
- Role: Scene modeller

As Harlan, I want to build an industrial desk, task lamp and hollow bottle from
specific product references, so one finished scene exercises the entire asset
workflow. I record known dimensions and guesses, model editable components,
assign original materials, demonstrate real moving parts and review the assembled
scene. Dace lights the bottle with the lamp; Peter checks the motion. The final
Metal render shows refraction and a caustic on the desktop.

## Acceptance

1. Each object has a product reference and a dimension/estimate ledger.
2. Lamp and bottle stand on the real tabletop; geometry respects authored units.
3. Drawers slide, lamp articulation preserves link lengths, and the light follows
   the shade and switch. The hollow glass material volume is closed but its mouth
   remains open. Invalid control values fail explicitly.
4. Mesh/material exports, original textures, source hashes, pose tracks and actual
   rig motion demonstrations are available with a static alternative.
5. Native Metal optical stills and motion satisfy the first-scene brief, including
   feature-isolation checks for caustics. Browser inspection alone does not pass.

Implementation/evidence: [Scene 001 brief](../../../scenes/001_tasklight/SCENE_BRIEF.md).
The first modelling pass implements 1–4 with remaining fidelity review recorded;
criterion 5 is pending renderer capabilities, not passed or waived.
