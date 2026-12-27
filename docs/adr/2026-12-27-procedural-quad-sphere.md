# Procedural quad sphere and an explicit starting-state reconstruction

Status: accepted capability design; tutorial visual agreement remains separate.
Requirements: MESH-17–18, PERF-01, PERF-03–08, DEV-05, DEV-10, DOC-02–04.
Story: modeller_builds_primitive_blockout, persona harlan_jessop.

The directly inspected first tutorial state is a prepared object named Quad
Sphere, with24578vertices/24576quads/49152triangles and unit object TRS. Its
preparation recipe and absolute radius are not demonstrated in the inspected
sequence. A later482vertex UV sphere illustrates transforms and is a different
object. Counts do not identify the original vertex placement or algorithm.

Add the semantic QuadSphere primitive with an explicitly documented regular cube
grid and radial normalization. Shared lexicographic boundary keys define stable
logical IDs without persistent XYZ records. QuadSphereMesh is its immutable
deferred value, using existing logical/materialized terminology and limits.
Eager mesh/control_mesh evaluate that same recipe. Affine composition accepts the
new explicit source kind, streaming positions only at materialization. Named
generation remains opt-in and bounded. No generic operation graph is introduced.

Astra advised against inferring Catmull–Clark from counts alone. General
subdivision/spherize capabilities are therefore not added speculatively. This
primitive is a transparent mathematical reconstruction of observed topology and
visible form, not a claim to recover an unseen source recipe. The private study
uses radius1 as an authored normalization; source camera, shading, radius and
point placement retain explicit qualification. Uncut wire layout and silhouette
must be compared before claiming tutorial fidelity.

The native inspection request's8192triangle/64Mwork limits reject this full mesh.
Keep those guards unchanged. The existing WebGL material renderer already
supports its actual buffers; the private production composes that renderer into
an explicit browser preview with a640²canvas,49152triangles,147456expanded draw
corners,49152wire-edge ceiling and10second draw budget. Verify the real context,
full draw count and successful pixels. No fallback, hidden LOD or native Metal
inspection validation is implied. Canonical polygon/GLB output retains all faces.

Tests qualify seams, closed connected vertex links, winding, Euler count, valence,
radius, named sets, deferred allocation guards, recipe/affine/eager equivalence,
resource stops and action/CLI behavior. Browser/visual evidence is separate.
Original lecture media stays in private reference cache; no studio geometry,
video or images enter the core package or public guide. The discarded earlier
scene remains deleted and no actor geometry is imported.
