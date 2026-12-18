# Dace Tsutsuma: look-development artist workflow

- ID: `artist_inspects_public_galleries`
- Persona: `dace_tsutsuma` — Dace Tsutsuma
- Role: Look-development artist

## Narrative

As Dace, I open the public object and material galleries to choose a reusable
surface. I compare consistent samples, inspect source and attribution, and download
the corresponding GLB and texture. If my browser cannot preview it, I still need
an honest fallback and usable links. I do not want private objects appearing here.

## Acceptance

- GALLERY-STORY-1: Every supported public object/material has a preview, source, status, attribution and matching download links; private inputs are excluded.
- GALLERY-STORY-2: Common sample geometry and lighting make material variation comparable; fallbacks disclose approximations.
- GALLERY-STORY-3: Rigged entries require real multi-frame motion evidence and reduced-motion alternatives; static or numerical checks cannot count as visual rig review.

## Implementation

- `scripts/build_gallery.py`
- `docs/sphinx`

## Evidence and limits

- `tests/test_object_gallery.py`
- `tests/test_material_bake.py`
- `scripts/check_documentation.py`

Gallery structure and material data have automated checks. Browser appearance, importer parity and future rigged-entry visual review remain separate gates.

Use temporary fixture outputs or ignored build/ for checks; retain authored sources.

## Production inspection · GAL-06 through GAL-08

As Dace, I can find a specific bottle used in a film, follow its label to
the source texture and see other productions using that texture. I can hold
age constant while changing exposure, inspect the same damage at macro scale,
scrub backwards and restore the approved bottle. A static browser still
shows the production variant, provenance and download links.

Pending evidence includes real production manifests, combined filters,
pagination, viewer teardown, deterministic ageing and browser inspection.

## GAL-09 · One model definition for reference and inspection

As Dace, I can open a longneck, compare a new and exposed label, hold its
seed fixed while moving between ages, and inspect the same glass at higher
detail. Reset returns to the starting study. I can distinguish the optional
study from the bare bottle shipped in the container GLB. A declared control
must appear with the same defaults in pydoc, the detail page and pack source.

## GAL-10 · Inspect and reuse a production decal

As Dace, a packaging artist, I can inspect each original public label at full
resolution, see its production and usage status, and try it on any compatible
specimen. Switching labels preserves age and damage. Removing the label leaves
bare stock. A tin never offers bottle artwork. Unsupported objects have no picker.
Once loaded, switching between compatible designs must work even if the preview server stops.

## GAL-11 · Scrub a living specimen

As Dace, a botanical artist, I can open each of Reed Bed's five plant species,
scrub its age in days, and return to the very same specimen. I can inspect
a flowering shoot and its fruit close up and return to the whole plant at
the same age. I see the scale and renderer and can distinguish a studio
inspection from an original frame of the film.

## GAL-12 · Curate a view and a build

As Dace, a gallery curator, I can add an overhead camera to a family without
changing a template. I can switch views at the same age and inspect inherited
bottle crops. A Reed Bed gallery includes the bee, while a plants collection
includes all declared public plants regardless of production. Unknown builds
fail without writing output. Changing gallery membership cannot publish a
private project or change the membership of an asset pack.
The container pack filter shows exactly the public objects in that pack and
clearing it restores all cards. I can build that selection directly.

## GAL-13 · Understand a binding

As Dace, I can read the annotation contract in pydoc, distinguish a compatible
label from a required one, find the object that uses a sheet and browse
the pack filter inherited from its parent.

## GAL-03–08 · Compare production variants

As Dace, I can intersect production, pack, collection and status on a
shareable page, follow actual bindings in both directions and try compatible
surfaces without changing the source. I can inspect the three First Light
props, every scored Riverbed placement and Reed Bed wildlife and terrain.
I can step through rig poses without starting an animation.

### GAL-06–08 · Surface comparisons on production meshes

As Dace I can change a supported finish on the same posed prop, keep my
camera and pose, then restore the authored finish. Optional finishes remain
outside Requires. I can compare Reed Bed grains at fixed positions through
five moisture samples and inspect the soil's albedo, height and roughness.
