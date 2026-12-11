# Architecture

Waxworks separates reusable domain objects from local execution and presentation.
The [parameterized-asset model](architecture/parameterized-assets.md) produces
validated game manifests and scene-look documents. Curated containers and office
objects share typed parameters; the HTML preview renders container meshes locally.

`WaxworksConfig` owns bindings for pyiv commands, the asset catalog, and a local
MechaHarness generator. `ParameterizedAssetLocalWork` receives its catalog through
constructor injection. Only Waxworks recipes are registered by default. Guidance
is supplied by the caller through local CLI start/resume operations. No inference
provider is configured; accidental model calls fail rather than reach a service.

Core geometry and motion are authored from scratch using explicit parameters.
Film and human-pose extraction are outside core scope. A future plugin may supply
authored-compatible artifacts, but no plugin interface is implemented yet.

There is no graphics-application adapter or MCP integration. New rendering and
animation work should preserve explicit specifications, bounded operations,
checkpoints, cancellation, provenance, and structural plus visual review. See the
[roadmap](roadmap.md) and [development workflow](requirements/development-workflow.md).

Authoring and APIs remain Python-first. Native C kernels require profiling evidence;
GPU rendering implementations will sit behind typed injected contracts so they can
be compared with Python reference implementations. See the
[performance contract](requirements/rendering-performance.md) and
[decision record](adr/2026-12-11-python-first-hardware-rendering.md).
