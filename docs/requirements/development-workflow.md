# Development workflow

Adapted from the sibling MechaHarness project's user-story, case-matrix, DI, and
agentic-recipe guidance. Waxworks uses its own local commands and story paths.

- **DEV-01:** Every new feature or changed user-visible behavior MUST have a stable persona story with
  an operational narrative, implementation pointers, and validation evidence. Select
  its stable identity from `../personas.md` and state the role separately; preserve
  source identity and mark new responsibilities as local adaptations.
- **DEV-02:** Story acceptance MUST invoke shared application actions and assert
  observable outcomes. Public-service unit tests and CLI adapter tests alone MUST
  NOT be presented as complete story validation. Use real files and workflows;
  isolate environment-specific collaborators through constructor-injected bindings.
- **DEV-03:** Tests SHOULD use the lightest suitable case table or fixture matrix.
  Interpreters MUST NOT branch by case ID or duplicate production control flow.
- **DEV-04:** Deterministic host checks decide acceptance. Advisory model judgments
  MUST NOT override required failing gates or hide missing evidence.
- **DEV-05:** Config MUST bind shared services; composed services MUST consume them
  through injection, not sibling Config getters, global registries, or lazy caches.
  Provider configuration belongs to the owning injectable. Use DI doubles in tests.
- **DEV-06:** Development MUST preserve observed working invariants through scoped
  execution, verification, diagnosis, bounded revision, and an evidence-backed outcome.

Workflow skills: `user-stories`, `acceptance-tests`, `data-driven-tests`,
`di-config-ownership`, `development-lifecycle`, and `agentic-recipes` under
`.cursor/skills/`. MechaHarness's generated-suite commands and HTTP/live story
modes are not imported. Existing Waxworks stories live under `stories/` and link
to local pytest checks. Default model inference and a general public scene renderer remain unimplemented.

- **DEV-07:** Features MUST be story-driven before implementation, including API,
  CLI, rendering, performance, workflow, documentation and publication behaviour.
  Select an existing persona and explicit role; define inputs, actions, observable
  success/failure outcomes, source preservation and cleanup. Extend an existing
  story for the same outcome; use a new stable ID for a distinct outcome.
- **DEV-08:** Every active normative requirement ID MUST appear explicitly in
  `story-coverage.json`, mapped to existing persona stories with acceptance criteria,
  real evidence paths and stated gaps. New requirement documents/IDs, unknown stories,
  unselected personas and broken evidence links MUST fail the local/CI gate.
  Retired or index documents need an explicit exclusion reason. No wildcard coverage.
- **DEV-09:** Feature PRs MUST identify affected story IDs, requirement IDs and
  changed acceptance/evidence. Refactors and fixes MAY reuse stories but MUST explain
  the preserved outcome. Coverage is not acceptance: automated structure checks do
  not prove semantic completeness, live publication, GPU parity or visual quality.
  Unrun, stale or private-only evidence MUST remain explicit; never invent passed tests.

- **DEV-10:** Implemented story capabilities MUST expose constructor-injected
  application actions shared by CLI adapters and story acceptance tests. Actions
  MUST execute real workflows, return values and raise domain errors without
  depending on command parsers, terminal output or a service locator. CLI layers
  parse/convert arguments and format results; they MUST NOT duplicate workflow
  logic. Unit tests MAY invoke public services directly. Action-to-story coverage
  MUST distinguish implemented operations from planned capabilities with no action.
