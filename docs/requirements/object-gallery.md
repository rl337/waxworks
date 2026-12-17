# Public object gallery

- GAL-01: Every non-private object MUST be represented in the website gallery.
  Catalog additions must appear automatically; public file-based assets must gain
  gallery entries when introduced. Private local-assets must never be scanned.
- GAL-02: Each entry MUST identify the object, show a preview, link its source
  definition and state its implementation status. Approximate blockouts must be
  labelled; do not present construction plans as finished meshes.
- GAL-03: Each rigged object MUST include animated GIFs demonstrating its rig
  controls and deformation working, with named motions, timing and provenance.
  A still image or numerical rig test alone does not satisfy this requirement.
  Provide a static alternative and a way to avoid autoplay for reduced-motion users.
- GAL-04: Publication checks MUST verify gallery coverage, preview/source links
  and, when rigs exist, non-empty multi-frame GIFs and their declared rig examples.
  Visual review must separately check that movement demonstrates the actual rig.
- GAL-05: Include attribution and license information; exclude private sources.

Current gallery covers all 18 catalog assets: six detailed containers with material
viewers and twelve explicitly labelled part-bounds blockouts. No rigs exist yet.
Public type directories currently contain guidance only, not additional objects.

Workflow: `.cursor/skills/parameterized-assets/SKILL.md`.

## Production library target

- **GAL-06:** Derive Objects, Meshes, Materials and Textures from verified
  production manifests. Keep existing gallery URLs. Default to the latest
  officially released production, with All, production, tag and status filters.
  Identify shared variants and link both directions between assets and uses.
  Keep unverified legacy entries visible under All with accurate status.
- **GAL-07:** Start with 12 static cards per page. Load geometry on demand.
  Use at most one active viewer, release resources on navigation and retain
  metadata, source and download links without WebGL.
- **GAL-08:** Offer supported detail levels, age, exposure and timeline controls
  independently. Preserve seed and specimen identity while scrubbing. Reset
  restores the production variant. Show unsupported controls and fallbacks
  honestly. Exploratory changes MUST NOT modify accepted exports or hashes.

These are acceptance targets. See the [migration plan](../production-asset-library-handoff.md).
