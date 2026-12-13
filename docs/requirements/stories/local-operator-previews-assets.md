# Pete previews assets locally

| Field | Value |
| --- | --- |
| id | `local_operator_previews_assets` |
| persona | `pete` — Pete |
| role | Local production engineer |
| title | Inspect reusable assets locally without an external application or service |

## Narrative

As Pete, I want to install Waxworks and inspect useful geometry on my own machine, so I can prepare production work without depending on a running service.

I list the catalog, generate the container study, and open its portable viewer. I expect all six OBJ meshes and their scene data beside the viewer. I run the installed package from outside its checkout to check that its resources travel with it. For a guided asset run, I supply the construction choice locally and inspect the completed manifest.

## Acceptance criteria

- P-01: The installed console entry point works outside the checkout.
- P-02: Preview generation produces six OBJ meshes, renamed scene data, and fully embedded HTML/JavaScript resources.
- P-03: Caller-guided compilation works locally; unconfigured inference fails explicitly.
- P-04: Retired with removal of film/pose extraction; this ID must not be reused.
- P-05: Browser playback/interaction works without a server; this requires browser evidence beyond file-generation tests.

## Implementation

- `waxworks assets preview-containers` and packaged HTML/JavaScript resources
- `waxworks.parameterized_asset` through local CLI or `ScriptedDriver`
- `WaxworksConfig` constructor injection and `LocalExecutionOnly`

## Validation

- `tests/test_local_execution.py`: default recipe completion, rebound catalog rejection,
  disabled inference
- `tests/test_container_mesh.py`: mesh and preview outputs
- `scripts/check_distribution.py`: installed wheel entry point and resources outside
  the checkout; six OBJ files, renamed schema, fully embedded viewer
- `./run_checks.sh`: shared local/CI gate

Interactive visual inspection requires separate evidence.

Persona: [Waxworks cast](../../personas.md).

Implementation and verification status: [story plan](../../story-implementation-plan.md).

## Local workspace and check hygiene

- P-06 (ENV-01–04, VAL-01–04): Run the documented shared gate without committed
  credentials or a private workstation; examples use placeholders, secrets remain
  under .env, and generated evidence stays under ignored build/.
- P-07 (ASSET-01–06): Installed resources and public fixtures remain usable while
  private production sources, environments and caches stay out of packages and
  container build contexts. Failures leave authored work intact.

Evidence: `tests/test_asset_workspaces.py`, `scripts/check_distribution.py`,
`run_checks.sh` and `.github/workflows/docs.yml`. These are source/package checks,
not a claim that every possible secret or machine-specific dependency is detected.
