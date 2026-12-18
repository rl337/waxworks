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
viewers and twelve explicitly labelled part-bounds blockouts. Production rig studies are separate from the construction catalog.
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

- **GAL-09:** Discover annotated models through the public catalog only.
  Use typed declarations for gallery and pack eligibility, sampled values,
  units and defaults. Render those declarations into pydoc and generated
  detail pages. Never execute a docstring or infer release approval from
  an annotation. Preserve the original exported mesh and identify studies.

- **GAL-10:** Expose original public decal artwork as individually addressable gallery objects
  with production, attribution and usage status. Use typed applies_to declarations
  on exhibits such as decals and textures. Match subclasses and exclude unlisted
  targets. Generate both directions of navigation from that match. Keep the
  selected artwork independent of temporal sampling, production defaults and GLBs.

- **GAL-11:** Generate bounded Reed Bed plant studies from the production age
  model and native renderer. Preserve specimen identity, report age and scale,
  cache disposable renders, and support static viewing without JavaScript.

- **GAL-12:** Declare presentation views and gallery build membership separately
  from object controls and pack eligibility. Generate camera, framing, detail
  and availability choices from the same declaration as the renderer. Support
  production and cross-production collection builds with a membership manifest.
  Each public pack declaration also supplies a pack filter and build without a
  second annotation. Gallery selection never expands the pack itself.

- **GAL-13:** Every new or changed object must explicitly declare or inherit
  appropriate exhibition metadata, including internal-only status for parts.
  Document controls, views, compatibility, membership and owned dependencies
  in pydoc. Check the curated inventory and retain reverse dependency links.

GAL-06–08 acceptance includes independent filters and twelve cards per page,
stable placement IDs, direct and reverse dependency links and separate optional
compatibility links. Keep production defaults intact when changing a preview.

GAL-08 comparisons preserve camera, pose and placement across finishes.
Show the original binding first. A procedural texture study labels its
channels and units. Optional finishes never become required pack members.
