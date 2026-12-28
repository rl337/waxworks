# Explicit mesh comparison intentions

Status: accepted for evidence assessment (MESH-36, primitive-blockout criteria55–56).

A sampled nonlinear deformation can produce reversed or poor delivered triangles
while its continuous restricted differential remains regular. Material-point
residuals also contain tangential displacement: they answer a correspondence
question, not automatically the visual surface-distance question. Increasing
refinement solely to satisfy an unstated comparison goal can therefore spend a
large allocation budget without resolving the modelling intent.

Use immutable `MeshComparisonIntent` and typed external evidence. Require an
explicit goal, region/frame domain, patch/solid context and metre tolerance.
Prescribed material correspondence binds the mapping and material metrics;
surface form requires both directed distances. Normal projections and original
normal rotations are diagnostic. Normal-angle criteria use the appropriate
geometric-normal domain. Assess finite/nondegenerate, topology, declared object
orientation, intersections and canonical identity separately. Old/new normal
rotation alone is not a validity failure.

Bind exact candidate, target, expected baseline and applicable mapping identities.
Identity preservation concerns element IDs and named sets, allowing moved
coordinates. Explicit remapping requires a real correspondence receipt/hash and
verified identity/membership treatment; the policy does not provide a remesher.
Unknown requirements remain incomplete, demonstrated failures take precedence and
all missing reasons survive. Preserve sampled scope and coverage limitations.

This is a pure evidence policy. Producers own measurements and verification;
the value objects neither read their receipts nor certify their truth. No mesh
operator/default, renderer, sampler or production geometry changes. No distance
estimator or automatic repair is introduced. Public synthetic secant-map and
policy regressions run offline; private full-head excerpts and source-specific
findings remain in the production. The private replay consumes the policy with
explicit options, so missing surface metrics cannot silently pass.

Astra reviewed the distinction, validity/identity separation and artifact-role
binding before implementation. Its follow-up review requested explicit context
and expected baseline/mapping binding; these are included in the contract/tests.
