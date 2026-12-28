# Software and asset licensing

- **LIC-01:** Waxworks software and software documentation MUST use MIT, with the
  project LICENSE included in source and wheel distributions and package metadata.
- **LIC-02:** Original project-authored creative assets MUST use CC BY 4.0 under
  LICENSE-ASSETS.md, covering meshes, shaders/material artwork, textures, decals,
  scenes, animation and bundles. Library/kernel implementation code remains MIT.
  Identify mixed code/artwork boundaries in the component's provenance notes.
- **LIC-03:** Distributed assets MUST record author/attribution, source, license
  identifier and link, and modifications. Preserve component notices in bundles.
  Third-party material MUST retain its actual terms; unknown rights block promotion.
  This policy does not relicense independently authored user inputs or outputs.
- **LIC-04:** Local sources and private remotes MUST remain distinct from public
  distribution. Licensing does not authorize committing, pushing or publishing.

The CC license version selected here is Attribution 4.0 International. See
[the asset notice](../../LICENSE-ASSETS.md) and [MIT license](../../LICENSE).
Workflow: [parameterized assets](../../.cursor/skills/parameterized-assets/SKILL.md).

The optional pinned Manifold4.0.0 CSG dependency is third-party Apache-2.0 software,
credited to its authors/contributors; its upstream wheel includes LICENSE and
AUTHORS. It is not vendored or relicensed by Waxworks. See the
[upstream versioned license](https://github.com/elalish/manifold/blob/v4.0.0/LICENSE)
and [package release](https://pypi.org/project/manifold3d/4.0.0/). NumPy retains
its own third-party terms. Original authored geometry and cached tutorial media
retain their separate provenance and licensing boundaries.
