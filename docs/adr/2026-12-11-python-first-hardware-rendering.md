# Python-first authoring with interchangeable accelerated execution

## Decision

Keep authoring, orchestration and public interfaces in Python. Prototype behavior
in Python; use profiled native C kernels and hardware rendering behind typed,
constructor-injected interfaces. Favor responsive local GPU execution for rendering,
with explicit capabilities, budgets and backend comparisons.

## Context and alternatives

Waxworks needs an inspectable original modelling pipeline without long render
waits. A software-only production renderer risks unnecessary latency; rewriting
the whole suite in native code would increase complexity before measurements
justify it. Binding authoring directly to one GPU backend would prevent meaningful
comparison and hardware-independent testing.

## Consequences and validation

Python reference paths support offline correctness tests. Accelerated paths share
scene semantics and are assessed with explicit numeric/image tolerances and
synchronized end-to-end timing. Missing GPU capability cannot silently select a
slow fallback. Backend and GPU API selection remain open, and no new runtime
backend is implemented yet. See [PERF-01–08](../requirements/rendering-performance.md).
