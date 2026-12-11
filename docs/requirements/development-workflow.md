# Development workflow

Adapted from the sibling MechaHarness project's user-story, case-matrix, DI, and
agentic-recipe guidance. Waxworks uses its own local commands and story paths.

- **DEV-01:** Changed user-visible behavior MUST have a stable persona story with
  an operational narrative, implementation pointers, and validation evidence. Select
  its stable identity from `../personas.md` and state the role separately; preserve
  source identity and mark new responsibilities as local adaptations.
- **DEV-02:** Acceptance MUST use public entry points and observable outcomes;
  unit tests alone MUST NOT be presented as complete end-to-end validation.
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
to local pytest checks. Model inference and general scene rendering are unimplemented.
