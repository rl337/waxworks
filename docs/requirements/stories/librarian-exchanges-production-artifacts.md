# Exchange pinned production artifacts

- ID: `librarian_exchanges_production_artifacts`
- Persona: `mina_ashton` — cross-project provenance steward

As Mina, I want a score, our camera/layout exports and the resulting spatial mix
to retain their exact editions and relationships. I can keep working after the
other checkout disappears and tell a damaged input from an intact older version.

## Acceptance

1. Through shared actions, initialize private fixtures, consume a score, record
   a camera output using that score, export it, and consume a spatial mix whose
   parents include that camera. No foreign script executes.
2. Delete the producer fixture and validate saved payloads. Corrupt one saved
   payload and report failure; reject a stale expected digest and identity reuse.
3. Accept different audio/picture rates, explicit frame origins/offsets and
   coordinate transforms; reject missing parents, cycles and incompatible extents.
4. Export the same edition deterministically. Reject links, traversal, special
   files and incomplete imports without exposing an accepted receipt.
5. Exercise actual Riverbed exports separately under ignored build paths; preserve
   accepted film/score bytes. CI uses original tiny fixtures, no sibling checkout.

Implementation: `waxworks.production.handoff_model`, `waxworks.production.handoffs`,
`waxworks.actions.projects`, `waxworks.commands.projects`.
Evidence: `tests/test_production_handoffs.py`. Numerical/schema checks do not prove
lip sync, physical coordinates or audible quality. Publication snapshots/cards
are follow-up capabilities. Test temporary workspaces are removed after the walk.
