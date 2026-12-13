---
name: di-config-ownership
description: Bind shared services through WaxworksConfig and constructor injection. Use for service composition, Config hooks, provider settings, side-effect boundaries, and DI test doubles.
---

# DI config ownership

Adapted from MechaHarness `.cursor/skills/di-config-ownership/SKILL.md` and
`.cursor/rules/di-first.mdc`. See `docs/requirements/development-workflow.md` (DEV-05).

Config binds; types inject. Settings is not a provider bag.

1. Name the injectable that owns each setting and dependency.
2. Register shared services in `WaxworksConfig.configure()`, calling
   `super().configure()`. Hooks declare a class or explicit override instance.
3. Composed services receive collaborators through constructor injection, or
   a registered factory's `injector.inject(T)`. Never call a sibling `get_*`
   hook to fetch a collaborator.
4. Prefer class bindings so the injector constructs dependencies. Use explicit
   instances for authored values and supplied host/test overrides.
5. Use DI scopes for service reuse. No `getattr`/`hasattr` lazy service caches,
   global injector, service locator, or global string registry.
6. Keep provider-specific configuration on its owning injectable. Do not put
   service instances, look catalogs, or lane/provider knobs onto Settings.
7. Fail on missing wiring. Do not silently construct fallback collaborators.
8. Rebind external edges in tests; prove a composed service receives the rebound
   dependency. Do not patch globals when an injectable seam exists.

Textures, shaders, lights, cameras, and worlds remain typed domain objects composed
in Python. They are not injectable backend-name registries or physical mesh assets.
The local execution boundary remains in force; importing this workflow does not
introduce remote providers or servers.

For rendering or geometry acceleration, follow
`docs/requirements/rendering-performance.md` (PERF-01–08). Keep authoring and
reference behavior in Python; profile before introducing C kernels. Inject typed
renderer/kernel contracts through Config, with explicit capability and failure
semantics. Compare the same scenes, timing, quality and output settings; record
GPU-completed work and end-to-end time, not just submission latency. Keep numerical
and visual tolerances explicit and GPU acceptance separate from offline CI.

Native render consumers use the default Metal binding through RenderService.
Reserve WebGL for gallery/browser preview rendering and browser verification.
Select PythonRenderer explicitly through a Config override for reference tests or
requested CPU execution; never silently fall back after a Metal device failure.
Keep GPU-independent tests explicit about their reference binding.

DEV-10: CLI commands inject application actions selected by WaxworksConfig hooks.
Actions consume typed services through their constructors and return values or
raise domain errors. They never receive argparse namespaces or locate an injector.
Keep formatting in CLI adapters; bind replacements through the same Config hooks
used by action acceptance tests. Domain services remain independently unit-testable.
