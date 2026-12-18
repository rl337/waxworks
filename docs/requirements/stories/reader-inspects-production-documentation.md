# Mina Ashton: production librarian workflow

- ID: `reader_inspects_production_documentation`
- Persona: `mina_ashton` — Mina Ashton
- Role: Production librarian

## Narrative

As Mina, I follow a production permalink to learn how a film was made and which
experiments worked. I inspect actual stills with timestamps and edition details,
then follow executable API examples when I reproduce a technique. A renamed film
must not break the card URL. I keep a QR code separate for later video assembly.

## Acceptance

- DOC-STORY-1: Public guides and API references expose executable contracts, stable links and installed CLI behaviour; the normal gate builds and validates them.
- DOC-STORY-2: An official production card includes its title, synopsis, notes, timestamped stills, experiments and render/audio editions; renaming preserves its permalink.
- DOC-STORY-3: QR artwork encodes the canonical HTTPS card URL with quiet zone intact and separate logo; live-page and final-video scan checks remain explicit.
- DOC-STORY-4: Curated pages exclude private source trees and do not claim deployment from a local build; credits/end-card sections are optional.

## Implementation

- `docs/sphinx`
- `scripts/check_documentation.py`

## Evidence and limits

- `tests/test_documentation_gate.py`
- `tests/fixtures/documentation-api.json`
- `tests/fixtures/documentation-urls.json`

Documentation and local URL checks are automated. A real production card exists; live deployment and QR-bearing final video acceptance require their own evidence. No Waxworks/Submediant adapter is claimed.

Use temporary fixture outputs or ignored build/ for checks; retain authored sources.

## DOC-09 · Reed Bed

As Mina, I can reach production 002 from the index and the object gallery,
trace each caption to a real source frame, distinguish studies from available
assets and see which picture and sound editions have been approved. The public
checkout must resolve the production without a private source tree or host.
