# Local Waxworks suite

## Requirements

- **WX-01:** Operator entry points MUST use the `waxworks` pyiv CLI and
  `WaxworksConfig` with constructor-injected services.
- **WX-02:** Work MUST execute locally. Do not introduce MCP servers or Blender
  integration. Default CLI execution MUST NOT select a remote inference provider.
- **WX-03:** Durable asset recipes MUST use MechaHarness `DurableGraphGenerator`.
  The shipped `waxworks.parameterized_asset` recipe pauses for caller guidance
  through local start/resume commands, then compiles the chosen construction mode.
- **WX-04:** Keep candidate artifacts distinct from curated/published outputs.
  Model confidence alone is not acceptance evidence.
- **WX-05:** Do not import or republish Untitled/N14E assets. Legacy model archives
  remain outside this repository.
- **WX-06:** Preserve typed meta objects and their parameter/docstring contracts.
  Physical definitions use `WaxworksConfig.get_asset_catalog`; service composition
  uses injection, not sibling Config getters.

See [parameterized assets](parameterized-assets.md),
[development workflow](development-workflow.md), and the
[local recipe workflow](../../.cursor/skills/agentic-recipes/SKILL.md).
