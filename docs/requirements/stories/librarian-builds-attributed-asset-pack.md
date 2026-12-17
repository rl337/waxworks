# Mina Ashton builds an attributed asset pack

| Field | Value |
| --- | --- |
| id | `librarian_builds_attributed_asset_pack` |
| persona | `mina_ashton` — Mina Ashton |
| role | Asset librarian and distribution maintainer |

As Mina Ashton, I want a reproducible pack of our original objects that other tools
can load with their materials. I build the curated containers as GLB, optionally
add OBJ compatibility copies, inspect licenses and source definitions, and verify
that exported geometry and materials match the authored inputs before release.

- PACK-STORY-1: Public CLI builds six attributed GLBs with matching geometry and PBR values.
- PACK-STORY-2: OBJ is absent by default and present only when requested.
- PACK-STORY-3: Source definitions, version, licenses and hashes allow inspection;
  repeat builds are identical and failed builds preserve a prior output.
- PACK-STORY-4: Private sources remain excluded, shading limitations are explicit,
  and building never publishes the archive.

Implemented and numerically verified in `tests/test_asset_pack.py`; source/wheel
checks use the same packaged builder. Third-party importer visual review and the
full Khronos validator have not been run. No pixel-parity claim is made.
See [pack requirements](../asset-packs.md).

## Portable material and release follow-through

As Mina, I also need baked surface detail to travel with my objects and a deliberate
release step, so a routine build cannot accidentally publish my work.

- PACK-STORY-5 (PACK-10): Decode exported maps and UVs; verify shared preview/export
  pixels, colour channels, PBR values and documented unsupported effects.
- PACK-STORY-6 (PACK-08–09): Local tests and automatic CI never publish a pack;
  manual release defaults to artifact-only, validates checksums and refuses tag reuse.

Evidence: `tests/test_material_bake.py`, `tests/test_asset_pack.py`,
`.github/workflows/asset-pack-release.yml`. Material data checks are implemented;
third-party visual parity and an actual release dispatch remain separate evidence.

## Production editions · PACK-12 through PACK-17

As Mina, I can compare a regenerated accepted edition against a candidate.
An unchanged payload needs no new archive. A changed one must identify the
added, removed and modified resources. Missing dependencies, invalid paths,
corrupt content or an unreproducible baseline block the release. A failed
archive build preserves the existing destination.

The payload tests exercise structural comparison and deterministic staging.
Production extraction, semantic equivalence, review, previous archive recovery
and manual release orchestration still need end-to-end evidence.

## GAL-09 · Model metadata

As Mina, I can compare an annotated model's study controls in the gallery
and the packaged recipe. The default GLB remains the accepted catalog shape.

## PACK-18 · Resolve configured dependencies

As Mina, I can trace an exported object's actual constituents, including
nested and repeated labels. Optional absent members contribute nothing.
A First Light label selection includes Issues and excludes Concern. A
Riverbed Resonance selection includes the seven configured atlas inputs.
A repeated object ends only its branch. The root stays excluded and later
siblings are still visited. Missing resources and ambiguous bindings must fail before
publishing any selection. Production geometry archives remain separate work.

## PACK-12–18 · Review independent production releases

As the asset librarian I run one manual comparison for both public editions,
inspect changed files and hashes, and approve the exact batch before publishing.
A repeated build produces no ZIP. Corrupt retained archives or a mismatched
approval stop the batch. Bound artwork travels with each production.
