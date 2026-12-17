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
