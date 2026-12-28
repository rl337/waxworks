# Explicit sampled sculpt brushes under modelling intentions

Status: implemented bounded MESH-38 slice, with native fixture qualification.

A fixed seeded deformation cannot represent the changing support and plane of a
moving sculpt brush. Keep narration-level modelling intentions in production
recipes and introduce a small native execution layer: immutable Smooth/Scrape
settings, explicit ordered dabs and one constructor-injected application action.
The existing sculpt-mesh command dispatches the versioned brush-path recipe to
that action. Existing single-stroke defaults and serialized identities survive.

Each dab recomputes a spatial footprint on current geometry. Scrape estimates a
local plane from centroid samples with positive projected-area weights relative
to the supplied orientation. Plane sampling has no radial falloff. Protected
geometry still affects the estimate. Samples with arbitrarily small positive
facing are included; a normal sum at most1e-12 of total weight rejects. There is
no empty-plane axis fallback. Freeze support/plane inside a dab's guarded steps.
Use optional continuous geometric front-face weighting, independently of shading.

One cumulative deadline and count limits cover capture, all dabs and final
snapshot. Limit paths to256 dabs; receipts contain aggregate diagnostics and at
most64 step fractions, without participant arrays or intermediate meshes. A
failed later dab yields no accepted partial result. Returned materializations
and recipes are independent of the input and earlier branches.

Do not add UI state, automatic cursor spacing, an operation registry, general
history or remeshing to this increment. Native Jacobi Smooth can shrink and is
sampling-dependent. Centroid plane estimation is not triangulation-independent.
Original tilted/corner/uneven/support/order/failure fixtures establish native
mechanics. Recorded source paths and Blender brush/boundary/topology equivalence
remain separate qualification work. Adaptive split/collapse will be considered
only against measured failures rather than hidden inside these brush semantics.
