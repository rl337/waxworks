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
  Promotion MUST be an explicit reviewed copy with author/source, licence,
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
