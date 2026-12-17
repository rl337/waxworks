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
  requires selecting `publish`, the reviewed report digest and a fresh per-production tag, successful
  checks and artifact checksum verification. Run only from this repository's main
  branch. Publish the tested source commit, never silently move an existing tag.

Workflow: `.github/workflows/asset-pack-release.yml`. It must reach the default
branch before GitHub's manual trigger is available. No dispatch or release has
been performed during local implementation. GitHub execution remains unverified.

## Production-scoped releases (target contract)

- **PACK-12:** Replace the cumulative catalog release with one self-contained,
  versioned pack per released production. Initially register First Light
  (original masthead) and Riverbed Resonance (Scene v1); do not create an
  all-productions archive. A single explicit local command or manual workflow
  evaluates every registered production. Routine CI and documentation builds
  must not generate or publish release packs; bounded temporary test fixtures
  remain permitted. Publication is a separate explicit decision.
- **PACK-13:** Each production has a maintained Python recipe exercising current
  public APIs with its originally accepted parameters, seeds and authored inputs.
  Generate concrete objects, meshes, materials, textures, decals, scene
  composition, camera/light tracks, rigs and animation data as applicable.
  Preserve original provenance and immutable approved baselines independently
  of the recipe. Promote private inputs only through explicit licensed review.
  Do not substitute catalog approximations or include rendered movies.
- **PACK-14:** All runtime resource references must resolve inside each pack
  using portable relative paths or manifest IDs. Include schema versions,
  units, coordinate conventions, dependency graph, hashes, licenses, and
  generator/API documentation references (informational, not runtime dependencies).
  Deduplicate identical resources within a pack; never require another pack
  or a network fetch to reconstruct the scene data. Retain GLB delivery where
  supported and document renderer/runtime requirements and unsupported features.
- **PACK-15:** Validate decoded final exported geometry, surface attributes,
  transforms, material/texture assignments, rig pose samples and dependency
  closure against independently approved production baselines. Allow only
  explicitly versioned numerical tolerances and geometric equivalence; visual
  tests are supplementary for optical/shading behaviour, not mandatory
  exhaustive turntables. Fail closed on structural or regression failures.
  Intentional changes require explicit production approval and a new retained
  baseline; never automatically refresh expected results or waive integrity.
- **PACK-16:** Every explicitly triggered release build must regenerate each
  registered production twice, once from the previous accepted release source
  revision and once from the candidate revision, in isolated reproducible
  environments with their respective pinned recipes and toolchains. Compare
  canonical unpacked export payloads directly, not predicted dependencies,
  timestamps, Git diffs or ZIP container bytes. Exports must be deterministic
  for identical inputs; canonicalize ordering, serialization and incidental
  metadata, but retain meaningful geometry, scene, material, texture, rig,
  animation, schema and licensing changes. Record source revision and build
  timestamps separately from the content comparison identity. Verify the
  reconstructed previous payload against its accepted manifest/hashes; fail
  closed if it cannot be reproduced. Validate every candidate against the
  approved production baseline and structural contract, even when unchanged.
  Generate a new ZIP only for a new production or a changed canonical payload;
  retain the previously accepted archive and provenance for unchanged outputs.
  Report changed, unchanged, new and failed productions, with per-resource
  differences and hashes. Missing/corrupt retained archives require explicit
  recovery from verified equivalent payloads; do not silently publish a partial
  or failing release. A first production without a previous baseline requires
  explicit initial acceptance. Maintain explicit, automatically generated dependency graphs and content
  fingerprints for documentation, impact analysis and diagnostics, including
  transitive generator/API, mesh, material, texture, decal and scene references.
  Publish the public-safe graph with production and asset documentation, with
  forward dependencies and reverse production usage links. Validate graph
  references against the exported manifest; exclude private paths and sources.
  Dependency predictions must never skip generation or validation in a release
  build; actual canonical output comparison determines changed packs.
- **PACK-17:** Target at most 100 MB (100,000,000 bytes) compressed per production
  pack; exceeding the target requires explicit approval, not silent fidelity
  reduction. Report compressed/uncompressed size, duplication and growth.
  Prefer scene tracks/instancing to per-frame geometry when faithful.

The manual production workflow uses scripts/production_release.py and
scripts/pack_scene.py. First publication and intentional updates require
review of the exact candidate report. A successful build alone does not
establish visual acceptance. Third-party visual review, live GitHub
publication and historical recovery remain separate evidence.

- **PACK-18:** Annotate owned model and resource fields with Dependency.
  Traverse configured values recursively in authored order, deduplicate shared
  nodes by identity and stop at repeats while continuing sibling branches. Include dependencies in the requesting pack
  without requiring duplicate membership. Compatibility alone is insufficient.
  Resolve resource paths through the public production manager.
