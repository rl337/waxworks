# Exact clearance refinement for ambiguous triangle rejection

Status: accepted narrow implementation; full production repair acceptance separate.
Story: `modeller_builds_primitive_blockout`, criterion45. Requirements: MESH-33,
MESH-36. No public interface or tolerance change.

The existing floating-point plane/segment predicate can falsely reject separated
nonshared near-parallel triangles. An original neutral fixture reproduces the
failure at1e-10m; the same physical triangle pair can pass at a larger tolerance.
Changing the tolerance is not a correction. A separate private production fixture
retains the motivating pair without adding character geometry to the main repo.

Refine only an otherwise rejecting nonshared pair with a sufficient exact
clearance certificate. Convert finite stored binary coordinates to rational
numbers before arithmetic. Test at most17axes from face normals, edge cross
products and in-plane edge normals. Ignore zero axes. Accept only when the
projection gap is positive and its square strictly exceeds tolerance squared
times axis length squared. Any such axis certifies physical clearance beyond
the unchanged tolerance. No axis found remains inconclusive and retains the
original rejection; this is not a complete distance estimator.

Retain shared-feature policy, topology/degeneracy checks, caller cancellation and
cumulative deadlines. Check capture and every axis, report certificate counts,
and keep the independent private verifier independent. Regression coverage
includes an original reproducer, scale/order variants, dyadic below/equal/above
clearance thresholds, crossing/overlap/touching/degenerate cases and cancellation.
Tests fail before the correction and pass after it. Full-head input validation,
subsequent topology edits and visible form require their own evidence.

A subsequent complete-input check exposed a separate shared-vertex case. Two
face-plane sign tests are insufficient when the intersection rays point in
opposite directions. Extend the existing exact shared-feature helper with
zero-gap support-plane confinement on the remaining15axes. Require exactly one
or two canonical shared IDs and exact support sets, with no epsilon. If a plane
places the triangles in opposite closed half-spaces and either supporting face
contains only shared vertices, every intersection lies in that canonical shared
feature. This is an open-interior separation proof, not positive clearance.
Preserve duplicate-face, winding, incidence and link checks. Original opposite-ray,
valid shared-edge, overlap, different-ID coincidence and cancellation tests cover
this distinct certificate. The complete unchanged private head now passes with
three positive-clearance and one support-confinement certificates at the same
numerical tolerance. Actual production geometry and selection remain unchanged.
