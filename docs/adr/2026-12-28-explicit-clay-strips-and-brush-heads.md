# Explicit Clay Strips response and optional lateral brush heads

Status: implemented narrow operation; tutorial form acceptance remains separate.
Requirements: MESH-38, MESH-36, MESH-37; modeller_builds_primitive_blockout criterion66.

## Context

A sculpting intention needs an actual geometry response. World-space dab locations
alone did not specify the external measurement: an operator flag recalculated
locations from mouse input, and background view properties could disagree with
cached matrices. Importing that viewport state into a mesh object would make the
operation difficult to reproduce and unsuitable for another execution kernel.

The modeller also requested an optional Gaussian influence with a tail beyond
the nominal brush radius. Influence shape, pressure/strength, path and spacing
are distinct authoring decisions.

## Decision

Expose one immutable `ClayStripsStroke` through the existing injected surface
kernel, action and JSON CLI. Its explicit plane point, unit normal and
perpendicular tangent define the frame. Metric plane offset, radius, gain and
inversion define a bounded signed parabolic depth response. No hidden sampler,
pressure scheduler, viewport or stroke-history policy enters the public type.

A typed `BrushHead` controls lateral influence. The default rounded square uses
an explicit edge curve. The opt-in Gaussian keeps the original radius semantics:
default sigma=.5radius, cutoff3sigma=1.5radius, with a C1 taper at the boundary.
Head influence and normal-depth response each apply once. Validate head bounds
and finite influence; include corners and tails in conservative support bounds.
Existing caps, local orientation safeguards and named-set behavior remain intact.
Legacy stroke defaults and serialized identities do not change.

Keep per-dab plane capture, source cursor interpretation and topology preparation
in the private concrete recipe until independently qualified. The current heads
apply to explicit Clay Strips; other brushes are not implicitly migrated.

## Evidence and consequences

`tests/test_clay_strips.py` covers analytical heads/tails, support bounds,
validation, preservation, covariance, safeguards, serialization and real
application/CLI execution. Thirty original external response prefixes include a
held-out grid; normal test runs consume maintained numeric fixtures without
Blender or network access. Existing surface/path tests retain legacy behavior.

A small-fixture response pass does not accept a character application. The private
full-strength square trial triggers resolution-dependent safeguarding; the optional
Gaussian first pass has verified static endpoints but remains too shallow/broad
relative to the source. Neither historical Blender parity, automatic smoothing,
Dyntopo, cursor reconstruction nor completed tutorial work is inferred.

The private application also qualified an optional exact-clearance refinement of
its own static verifier, with actual small pair fixtures and negative controls.
That does not alter the core CSG predicates or establish export/continuous-motion
safety. Further native path policy or shared verifier work requires its own scope.
