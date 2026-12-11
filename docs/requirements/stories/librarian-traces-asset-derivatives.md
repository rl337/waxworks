# Mina Ashton: asset librarian workflow

| Field | Value |
| --- | --- |
| id | `librarian_traces_asset_derivatives` |
| persona | `mina_ashton` — Mina Ashton |
| role | Asset librarian |

## Narrative

As Mina Ashton, I want to trace a preview or exported mesh back to its authored source, so I can reuse the correct asset and explain where it came from. I inspect a derivative’s source identity, parameters, and provenance, then replace the derivative without losing the original. I keep private production
sources in their own local Git repository and explicitly copy reviewed originals
into the shared catalog when I choose to distribute them.

## Acceptance criteria

- LIBRARIAN_TRACES_ASSET_DERIVATIVES-1: Derivative identifies source hash, parameters, schema/tool versions, and its own hash.
- LIBRARIAN_TRACES_ASSET_DERIVATIVES-2: Changed source content is detected; missing provenance is labelled unknown, never invented.
- LIBRARIAN_TRACES_ASSET_DERIVATIVES-3: Rebuilding a derivative preserves the source and does not imply rights clearance.

- LIBRARIAN_TRACES_ASSET_DERIVATIVES-4: Local sources remain trackable in their own
  repository but absent from outer staging; shared assets/examples remain addable.

## Current status

The workspace separation is implemented and tested by `tests/test_asset_workspaces.py`.
Reference provenance notes exist; a durable derivative lineage contract is not implemented.

## Planned implementation

Add a typed artifact manifest shared with the revision service, with an injected filesystem and explicit source/output roots.

## Verification plan

Round-trip the manifest, tamper with a source, rebuild a derivative, and assert source preservation. Proposed test: tests/test_artifact_provenance.py.

Proposed test files above do not exist yet. See the [ordered plan](../../story-implementation-plan.md) and [persona catalogue](../../personas.md).
