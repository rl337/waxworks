# Explicit ordered projected edge flips

Status: accepted narrow contract. Story `modeller_builds_primitive_blockout`,
criterion67, MESH-40. Private character repair has separate acceptance evidence.

An ill-conditioned triangle diagonal can produce a strong facet artifact despite
a regular underlying height field. Endpoint collapse changes vertex identity and
cannot express the intention to replace that diagonal while retaining the points.

Expose `PolygonMesh.flipped_edges`, `AssetActions.flip_mesh_edges`, optional
`SurfaceKernel.flip_edges` and `assets flip-mesh-edges`. The caller supplies an
ordered bounded list of current vertex-ID pairs and a metric `MeshPlane`. Later
requests may name diagonals inserted earlier. There is no automatic Delaunay
selection, request deduplication, skipping, neighboring-edge substitution or
partial success. An empty sequence returns a freshly validated identity.

The first implementation accepts closed outward-oriented triangle solids. Each
affected quad must have four distinct points, consistent nonzero projection and
a strictly convex projected boundary; the replacement diagonal must be absent.
Exact rational signs operate on the captured finite projected coordinates. The
plane qualifies local quads, not a global height-field chart. Protected existing
edges and fixed source face slots are explicit. Full input and flip-only output
solid checks remain authoritative; projected convexity alone is insufficient.

Keep every vertex coordinate, ID and named membership exact, as well as triangle
count. Rewrite two deterministic face slots at each step. Slots are storage
locations, not persistent geometric surfaces. Record both parent faces and
compose ancestor sets back to the source under a one-million-membership ceiling.
Ancestry describes operations, not material interpolation or a normal mapping.
Recompute normals for changed cycles. Stationary vertices do not imply an
unchanged piecewise-linear surface or bounded distance to it.

Capture immutable inputs before delegation. Independently replay the exact
sequence and compare complete returned geometry, memberships, steps, source hash
and ancestry. The injected kernel owns complete static solid qualification;
caller replay is not another global intersection certificate. Capture, checks,
execution and returned-result verification share a cooperative deadline and
cancellation event. Failure never changes the source or returns a partial mesh.

Private recipe planning may choose a sequence on small qualified patches. It
must measure its own form and whole-surface deviation and preserve fixed banks.
That planner is not a new public remesher, brush or source-fitting API. No vendor
parity, minimum topology, GPU execution, attribute transport or character
acceptance follows from the executor's original regression fixtures.
