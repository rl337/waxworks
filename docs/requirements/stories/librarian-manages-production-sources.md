# Manage production source locations

- ID: `librarian_manages_production_sources`
- Persona: `mina_ashton` — production archivist
- Supporting perspectives: Fangore (injected service), Pete (safe filesystem operation)

As Mina, I want to find First Light and Riverbed Resonance by name, see what their
sources depend on, and know whether a production can move between private and
public source roots. I want an explicit move to retain source bytes and stable
identity while leaving all Git decisions to me.

## Acceptance

1. Discover registered, malformed and unregistered source directories without code execution.
2. Create a documented standard private scaffold; validate paths, dependencies and metadata.
3. Preview and apply a portable production's private/public round trip through pyiv CLI,
   preserving bytes, ID, card URL, Git metadata and generated outputs.
4. Reject unsafe paths, collisions, stale previews, duplicate IDs, cycles, private
   dependencies, unreviewed public inputs and declared non-portable legacy sources.
5. Register the two real productions in place; report actual migration blockers,
   without claiming public briefs contain their working sources.

Implementation: `waxworks.production.project`, `waxworks.production.manager`,
`waxworks.commands.projects`, Config hooks. Tests: `tests/test_production_management.py`.
Actual private manifests are reviewed separately; CI uses synthetic owned sources.
