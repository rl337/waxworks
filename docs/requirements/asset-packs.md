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
settings remain in source definitions. Procedural grain/bump remains source data,
not baked textures, so exported shading is smoother than the custom preview.
Glass stays opaque as authored. There are no authored image textures, decals,
rigs or animation in this first pack. A broader exporter and procedural texture
baking are future work; shader extras are provenance, not an executable glTF shader.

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
