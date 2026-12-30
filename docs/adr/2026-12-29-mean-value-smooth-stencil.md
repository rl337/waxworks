# Explicit mean-value smoothing stencil

Status: implemented as an opt-in native stencil; production visual acceptance
requires its measured comparison, not this decision record.

The first requested uniform-neighbour Smooth step on an unevenly triangulated
planar cap moves interior samples tangentially despite their already-flat
surface. When the adjoining bank also moves, this can fold or sharply turn
delivered facets. Accommodation acts afterward and cannot supply the missing
linear-precision property of the requested stencil.

Add `SmoothStencil.UNIFORM` and `MEAN_VALUE` independently of `SmoothResponse`.
Retain uniform averaging, serialization and receipts by default. Mean-value
weights sum incident corner `tan(theta/2)/edge_length` contributions, with stable
half-angle branches and log normalization. They are positive, reproduce a valid
interior planar disk's centre, and still move curved banks. Recompute them on
each accepted substep input. Undefined geometry rejects without a replacement
direction or stencil. Neither positivity nor planar precision certifies general
retessellation invariance, noninversion, collision or vendor parity.

Implicit cotangent fairing changes the footprint, units and operation semantics.
Explicit signed cotangent averaging adds negative weights and a different
stability contract. Mean-value averaging is the narrower positive-weight choice
for this native authoring intention. Existing geometric safeguards remain active.

Qualify through public actions using original closed planar-cap/bank fixtures,
affine planar heights, rigid/scale changes, analytic nonplanar weights, thin
rings, malformed geometry, locality/protection, legacy receipt equality and
stroke/brush/CLI round trips. Keep actual captured production patches private.
An extract must contain every recomputed point's complete one-ring; synthetic
closure is held and cannot enter those rings. A subsequent substep requires the
correctly updated neighbour geometry, not an artificially fixed truncated halo.

Requirements: MESH-32, MESH-37, MESH-38; modeller-builds-primitive-blockout
criterion 61. Evidence: `tests/test_mesh_smooth_stencil.py` plus unchanged
scheduled-Smooth and delivery fixtures. Test and visual receipts remain distinct.
