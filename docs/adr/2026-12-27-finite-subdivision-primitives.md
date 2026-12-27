# Finite subdivision primitives without changing sampled contracts

Status: accepted for MESH-26, Harlan Jessop primitive blockout story criteria27–28.

New authoring should use sparse cages, deferred modifiers and explicit real
allocation. Existing sampled UVSphere, Cylinder and QuadSphere have exact radius,
ordering, codec and production contracts. Replacing their implementations would
break those meanings even with mathematically correct subdivision. Keep them
compatible and add semantic SubdivisionBox/Sphere/Cylinder plus the preferred
`assets primitive` entry point. No maintained tutorial or actor source migration.

The first reference kernel is finite uniform CPU Catmull–Clark, closed consistently
oriented manifold plain triangle/quad cages,0..6levels and infinite sharp edges.
Dart, crease and corner rules and child-edge propagation are explicit. Captured
recipes are immutable, count logical topology before allocation and preserve old
vertex identities/named groups. New IDs enter a group only when explicitly named.
Each intermediate/output and normal-split delivery obeys topology/membership and
cooperative wall/cancellation budgets. Bounds are not hard native preemption or
a single aggregate resident-memory cap. Input and output arrays may coexist.

Actions receive a SubdivisionKernel through Config and recapture injected
results to validate counts, topology, sharp-edge IDs and named correspondence.
Numerical backend accuracy requires separate qualification. Domain recipes contain no
injector or kernel state and direct evaluation explicitly uses the CPU reference.
Canonical closed geometry is separate from crease-normal delivery fans. Existing
area-weighted normal export works on these splits. PolygonMesh materialization
has no edge-crease field: evaluation.subdivision_modifier preserves creases automatically; alternatively
result.sharp_edges must be retained explicitly for a subsequent modifier. No silent crease inference from vertex groups.

Box controls preserve exact dimensions when fully sharp. Smooth cube sphere
controls specify a cage circumradius, not exact sphere radius. Cylinder controls
specify radial cage size and total height; sharp-rim triangle-fan caps preserve
height, while sparse rings shrink. Show actual4/6/8behavior before selecting
production controls. The public MeshObject adapter rounds requested spans to a
finite power-of-two level; explicit levels are preferred.

Astra consultation recommended this bounded slice and retained sampled contracts.
Independent stencils, extraordinary neighborhoods, crease cases, nested/transform
invariance, ownership/groups, codec/budget/cancellation, actual caps, shared injected
action/CLI and GLB normal readback are in tests/test_subdivision.py. Visual and
benchmark receipts are separate local evidence; full gate result is recorded on
execution, not implied by this ADR.

GPU kernels, adaptive/cache/stencil reuse, limit evaluation/normals, open boundaries,
semi-sharp creases, face-varying paint, extrusion and CSG remain future work.
OpenSubdiv3.8 is the mechanism/reference baseline; this slice does not claim full
Blender operator parity. No third-party runtime or modelling source assets added.
