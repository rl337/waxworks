# Distributable asset packs

- **PACK-01:** GLB is the primary delivery format. OBJ is an explicit optional,
  geometry-only export. Pack membership must be curated; never scan local-assets.
- **PACK-02:** Preserve source geometry, triangle winding, named parts and material
  roles. Convert source metres/Z up to glTF metres/Y up using (x, z, -y).
- **PACK-03:** Preserve authored base colour, roughness, metalness, opacity and IOR.
  Use KHR_materials_ior for IOR; consumers without that extension may use defaults.
  List unsupported shading explicitly. No fabricated image textures, rigs or animation.
- **PACK-04:** Include editable shape/parameter/look definitions, relevant generator
  source snapshots, tool version, resolution, attribution, dimension references,
  licenses and payload hashes. Source snapshots require the matching Waxworks
  package; they are not a vendored standalone copy of every dependency.
- **PACK-05:** Original objects are CC BY 4.0; software snapshots are MIT. Preserve
  third-party references without bundling unlicensed reference media. No automatic
  publishing, Git operation, or private-source promotion is part of a build.
- **PACK-06:** Builds must produce identical bytes for identical source/version/input
  on the same implementation, with fixed archive order, timestamps and permissions.
  Invalid input or a pre-publication failure must preserve an existing destination.
- **PACK-07:** Verify archive contents and hashes, decoded geometry and material
  properties, source definitions, licensing, optional OBJ behavior and injected
  implementation selection. Visual importer checks and full Khronos-validator
  conformance are separate evidence; do not claim either from structural tests.

## Current scope

`waxworks assets build-pack` exports six container models with resolved mesh
geometry. Other catalog assets currently have construction plans, not supported
export meshes. Per-object GLBs contain geometry and PBR materials; camera/world
settings remain in source definitions. Surface detail is baked to embedded linear
metallic/roughness PNGs with box-projected UVs; green modulates roughness and blue
preserves metalness. Source bump controls roughness contrast, not normal offsets.
Glass and amber export authored transmission via KHR_materials_transmission;
unsupported importers fall back to opaque. The browser preview approximates depth-sorted surface transparency without
refraction or volume absorption; intersecting transparent geometry remains approximate. Normal maps, displacement, decals, rigs and animation remain
unsupported; chart seams may be visible. Shader extras are provenance, not code.

- **PACK-10:** Materials MUST use glTF metallic/roughness PBR properties and
  supported extensions. Bake procedural surface detail into portable image maps;
  never require custom executable shaders to display exports. Document colour
  spaces, channels, UV conventions and unsupported features. Preview and export
  MUST share baked pixel data and material values. Test decoded images and UVs.
- **PACK-11:** Every public container material MUST appear in the materials gallery
  on a common sample mesh with identical lighting, labelled fallback, PBR settings,
  downloadable GLB, texture, source definition and CC BY attribution. Keep the
  preview's approximate lighting distinct from glTF importer visual verification.


Build: `waxworks assets build-pack --include-obj`
Default: `build/asset-packs/waxworks-containers.zip`.
Verification: `tests/test_asset_pack.py`, installed-wheel smoke, `./run_checks.sh`.
Workflow: [parameterized assets](../../.cursor/skills/parameterized-assets/SKILL.md).

## Manual release policy

- **PACK-08:** Asset release builds and publication MUST only be initiated by
  `workflow_dispatch` or an explicit local build command. Pushes, PRs and tags
  MUST NOT automatically publish objects. Ordinary tests may build temporary packs.
- **PACK-09:** The manual workflow MUST default to artifact-only mode. Publication
  requires selecting `publish`, a new `assets-vMAJOR.MINOR.PATCH` tag, successful
  checks and artifact checksum verification. Run only from this repository's main
  branch. Publish the tested source commit, never silently move an existing tag.

Workflow: `.github/workflows/asset-pack-release.yml`. It must reach the default
branch before GitHub's manual trigger is available. No dispatch or release has
been performed during local implementation. GitHub execution remains unverified.
