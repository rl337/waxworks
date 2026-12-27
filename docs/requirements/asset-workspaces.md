# Asset production workspaces

Adapted from Submediant's `docs/requirements/music-workspaces.md` and local-music
layout. Waxworks separates distributable assets, private maintained sources, and
rebuildable outputs.

- **ASSET-01:** New personal production assets MUST live under `local-assets/`:
  original mesh sources, procedural definitions, authored scene/motion files,
  maintained meshes, materials and provenance notes. Existing `projects/` work
  MUST retain its paths unless relocation is explicitly requested.
- **ASSET-02:** Waxworks Git MUST ignore all nested local-object files including the
  workspace README. Docker contexts and source/wheel distributions MUST exclude
  local objects and their Git metadata. Never force-add private work or register
  this workspace as a submodule. Public docs MUST NOT include its contents.
- **ASSET-03:** `local-assets/` MAY hold its own independent Git repository;
  initialize that repository on request with no remote. Commit operations must
  target the intended repository explicitly. Do not copy the outer GitHub origin
  or publish local sources. Local history alone is not an off-machine backup.
- **ASSET-04:** Intentionally distributed source meshes and provenance belong in
  `assets/`, reproducible original demos in `examples/`, and minimal fixtures in
  `tests/fixtures/`. Built-in procedural definitions remain in `src/waxworks/`.
  Asset promotion MUST be an explicit reviewed copy with author/source, licence,
  modifications, units and intended use; preserve the local original.
- **ASSET-05:** Derived previews, renders and exports MUST use outer `build/`,
  preferably `build/assets/<project>/<run>/`. Credentials MUST use outer `.env/`.
  The nested repo's ignore rules MUST NOT be assumed to match the outer repo.
- **ASSET-06:** CI and tests MUST work without private production sources.
  Tests MUST prove nested local sources are ignored, shared examples/fixtures
  remain addable, and outer `git add .` does not stage private sources or a gitlink.

Workflow: [parameterized assets](../../.cursor/skills/parameterized-assets/SKILL.md).
Verification: `tests/test_asset_workspaces.py` and distribution checks through
`./run_checks.sh`. Initializing local Git does not commit or publish anything.

## Asset types and composition

Shared `assets/` and private `local-assets/` MUST support `meshes/`, `shaders/`,
`textures/`, `decals/` and `bundles/`, each with `<asset-id>/` source directories.
Composite assets SHOULD reference reusable components by explicit relative path
rather than duplicate them. A decal may reference texture and shader sources.
Private `scenes/`, `animations/` and `productions/` hold authored compositions.
This layout defines source organization, not a new runtime loader or decal API.

Unlike Submediant's README exception, the entire nested Git directory is ignored;
shared instructions live in `docs/reference/local-assets.md`. This prevents outer
Git from treating the private repository as an embedded repository or gitlink.

## Scene editions and release artwork

- **ASSET-07 — Reproducible scene editions:** Each retained scene edition MUST
  identify immutable scene and renderer revisions, authored inputs, seeds, units,
  coordinate conventions, frame rate/range, resolution and quality settings.
  Preserve score/composition, sample-precise timeline, original synthesis-source
  references or snapshots, audio identity/hashes and compact validation records.
  Distinguish upstream published release, declared package version, commit and
  archival date; an archival version label MUST NOT imply it generated older
  audio. Record unknown generation versions explicitly. Generated films/audio
  remain build artifacts by default; maintain sources outside disposable build
  paths, with licensed provenance and an explicitly authorized source remote.
- **ASSET-08 — Masthead editions:** Preserve accepted prior artwork. Each new
  edition MUST have a versioned image and composition record naming the contributed
  asset, source scene edition, dimensions, placement, material/label parameters,
  lighting/camera settings or pinned source revision, renderer and licence.
  Reused photon/texture bakes MUST record hashes and relevant dependency keys and
  pass invalidation checks (PERF-11). Do not overwrite the prior image or depend
  on an unidentified file in `build/`. Review the rendered composition at website
  size with its logo overlay before updating the public page. Source promotion
  and publication MUST remain explicit and separate from rendering.

Acceptance anchors: recover an edition's score and source revision without its
original build directory; distinguish recorded-version metadata from generation
provenance; rebuild a masthead from its pinned inputs and validated caches; verify
that the previous artwork remains available and the site uses the new edition.

Current gap: the first rain-film edition pins sources and score hashes, but the
masthead's explicitly reused photon bake lacks complete dependency metadata.
Rebuild/invalidation proof remains incomplete; the existence of its image is not
that proof. Requirements describe the intended contract, not completed migration.

Workflows: [production rendering](../../.cursor/skills/production-rendering/SKILL.md)
and [parameterized assets](../../.cursor/skills/parameterized-assets/SKILL.md).

## Managed production relocation

Complete source productions use `productions/` and `local-assets/productions/`
under [PROD-01–07](production-management.md). An explicit `projects move --apply`
relocates a validated production as requested, rather than copying selected assets.
This is distinct from ASSET-04 asset promotion. Git work remains manual; old public
history and deployments are not removed. Legacy sources keep their paths until
relocation readiness is proven.

Downloaded research/reference media is not maintained creative source: PROD-09 in
[production management](production-management.md) requires manifest permalinks and
purpose notes, with media cached only under outer `build/references/`. This applies
to both public and private repositories, independent of redistribution rights.
