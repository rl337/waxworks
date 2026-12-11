# Harlan instantiates a reusable asset

| Field | Value |
|-------|--------|
| id | `foundry_operator_instantiates_asset` |
| persona | `harlan_jessop` — Harlan Jessop |
| role | Asset modeller |
| title | Place a parameterized asset into a scene as a game object |

## Narrative

As Harlan Jessop, I want to describe a prop once and place measured variants in a scene, so I can preserve its proportions and interactions without redrawing it.

I start with a catalog lamp, set its height and lit state, and inspect the resolved parts and bounds. I place two lamps with different positions. I try an unknown parameter and an invalid dimension and expect a clear rejection, not a partial result. When I choose blockout instead of detail, I retain the bounds and the interaction intent. My output is a construction manifest, not a published mesh.

## Acceptance criteria

- H-01: Named overrides appear in the manifest with explicit metre units and Z-up coordinates.
- H-02: Multiple placements retain their identities, transforms, and resolved parameters.
- H-03: Invalid parameters and forbidden archive IDs fail closed.
- H-04: Blockout preserves bounds and retargets interactions; export bytes remain null.

## Implementation

- `src/waxworks/assets/` definitions, binding, scenes, manifests
- `waxworks assets instantiate`
- Recipe `waxworks.parameterized_asset`
- Catalog hook `WaxworksConfig.get_asset_catalog`

## Validation

- `tests/fixtures/parameterized_assets/`
- `tests/test_parameterized_assets.py`
- `tests/test_asset_commands.py`
- `tests/test_waxworks_smoke.py`

Persona: [Waxworks cast](../../personas.md).

Implementation and verification status: [story plan](../../story-implementation-plan.md).
