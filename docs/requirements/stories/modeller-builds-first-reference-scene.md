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

6. Harlan records the Pass 0 inventory and the three research passes under
   [SCENE-09 through SCENE-13](../reference-scene-workflow.md#iterative-reference-research).
   For example, if the lamp moves and the bottle caustic no longer matches
   the predicted footprint, he reopens the affected lamp, glass and tabletop
   checks. He searches for evidence about the discrepancy, records the
   expected footprint before rendering and compares matched views with Dace.
   Drawer travel retains its prior evidence unless the change affects it.
   The pass remains open until each applicable check has supporting evidence.

7. Before a visual refinement, Harlan locates the exact supporting image or
   sequence in the reference collection, inspects its quality for the feature
   and view being changed, and records an attributed entry-to-change mapping.
   Missing or inadequate evidence leaves the refinement open. Individual image
   and short text selections retain source identity and terms alongside original
   curation notes. A matched comparison supports acceptance; a valid link alone
   does not. See SCENE-14.

Implementation/evidence: [Scene 001 brief](../../../scenes/001_tasklight/SCENE_BRIEF.md).
The first modelling pass implements 1–4 with remaining fidelity review recorded;
criterion 5 is pending renderer capabilities. Criterion 6 requires a dated
review record before acceptance. Automated story coverage checks the mapping
only.
Criterion 7 is an agent/librarian workflow requirement; collection deposit,
evidence adequacy and visual agreement need actual production records and are
not implemented as an automatic core research or library API.
