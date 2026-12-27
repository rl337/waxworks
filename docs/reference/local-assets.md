# Local production objects

Keep personal mesh sources, procedural generators, scene specifications, authored
motion, maintained source meshes, materials and provenance notes here. Use `meshes/`, `shaders/`, `textures/`, `decals/`, and `bundles/` for reusable assets;
`scenes/`, `animations/`, and `productions/` hold authored compositions. Use `build/assets/<project>/<run>/`
in the outer Waxworks checkout for generated previews, exports and renders.

Waxworks ignores this entire directory, including this README. This folder can be its own
independent Git repository; it is not a submodule and has no GitHub remote.
For a new checkout, initialize it explicitly:

```bash
git init -b main local-assets
git -C local-assets status
```

Track and commit sources intentionally using `git -C local-assets ...`.
The outer repository's ignore rules do not apply inside this separate repository:
keep credentials in the outer `.env/` and generated outputs in the outer `build/`.
Local Git history is not an off-machine backup. Configure a private backup only
when explicitly requested; do not inherit Waxworks's GitHub origin.

Share selected originals by copying reviewed assets and provenance to `assets/`,
reproducible demonstrations to `examples/`, or small regression cases to
`tests/fixtures/`. Do not force-add local sources into Waxworks or move originals
as part of promotion. Existing work in ignored `projects/` retains its paths.

See [production workspace requirements](../requirements/asset-workspaces.md).

For whole-production source management, use `waxworks projects`. Explicit validated
production relocation is separate from selected-asset promotion above. See
[production structure](production-structure.md); Git operations remain manual.
