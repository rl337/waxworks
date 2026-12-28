# Explicit short-edge conditioning and implicit geometric fairing

Status: implemented MESH-33/34, story criteria45–46; advised and independently
reviewed by Astra. Native interpretation, not Blender operator parity.

Uniform graph averaging on the qualified union's uneven triangles visibly
underperformed. Midpoint refinement alone preserves those poor shapes. Add a
separate deterministic endpoint-collapse action with full simplicial links,
protected endpoints, cumulative original-point cluster bounds and complete static
input/output qualification. Compact once; remap surviving groups only, dropping
deleted memberships while preserving empty names. Ancestry is a separate report.
No hidden repair in subdivision/refinement, no Hausdorff or global minimality claim.

Use positive lumped mass and complete cotangent element stiffness for implicit
fairing on frozen support. Keep negative cotangents; complete element energy is
positive semidefinite. Solve M+dtK with bounded Jacobi-PCG, independently recompute
the raw displacement residual, and reject nonconvergence. Use scalar strength,
then separate displacement caps/local orientation backtracking. Do not distort the
solve with a post-solve spatial falloff. Report actual fractions, volume, aspect
and edge distributions. No volume, feature or global collision guarantee.

The conservative static predicate falsely rejected some thin triangles that
shared a real canonical feature. A narrowly triggered exact Fraction certificate
uses original finite coordinates before subtraction to prove that nonshared
vertices lie strictly on one side of the other nondegenerate plane. Apply only
to shared-one/two-ID pairs after a fuzzy rejection. Zero/mixed signs, coplanar
overlaps and unshared near contacts remain conservative. This does not weaken
clearance tolerances. Adversarial crossing/degeneracy/translated-scale fixtures
qualify this change. Keep default qualification receipts stable unless optional
predicate statistics are explicitly requested.

Private failed trials remain disposable diagnostics. Only geometry, export,
source comparisons, installed source-only replay and final public checks may
support accepting the new private lesson edition. Preserve the separate neck,
source uncertainties, declared brush substitutions and private guide ownership.
