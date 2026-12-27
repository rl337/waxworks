# Ring-profile sphere control mesh and sideways strict cut

Status: accepted construction/comparison; generic subdivision evaluation remains open.
Requirements: MESH-22, DEV-05, DEV-10, DOC-02–04.
Story: modeller_builds_primitive_blockout, persona harlan_jessop.

The user proposed latitude/longitude quads, rotating the poles sideways for the
cuts, and described it as the cylinder's ring construction with zero-radius ends.
UVSphere already supplies an analytical circular ring-radius profile to lathe.
Expose UVSphere.control_mesh with that same profile/vertex ordering, explicit
planar quad bands and triangle fans at one welded vertex per zero-radius end.
Do not infer quads from arbitrary delivery triangles or change old delivery.
The constructor reuses mesh positions and the shared profile; its explicit fan
triangulation matches the established coordinates, order and winding exactly.

Keep this topology separate from QuadSphereLayout, whose contract fixes cube-
boundary connectivity. Existing MeshObject polymorphism chooses the primitive.
Rotate using the existing affine modifier, explicitly materialize, then cut with
default planar/convex handling. Parallel rings are scaled copies, so adjacent
band faces are planar trapezoids. A transverse cut gives a convex polygonal cap.
This advantage is scoped to this construction/aligned cut, not arbitrary edits.

The private study uses128longitude/64latitude divisions, radius1, Y90 rotation,
the same x≈0.79R source-estimated plane and unchanged jaw. Source comparisons do
not identify it as the original template. Cube layouts/local-cut outputs remain
explicit comparisons; the selected ring-head output uses the simpler strict cut.
Astra recommended this bounded test before a general Catmull–Clark framework.

This is a sampled analytical sphere, not evaluated subdivision and not all-quads.
A true subdivision modifier requires separately defined limit approximation,
triangle-pole behavior and sharp cap/crease semantics. Do not relabel this
construction as subdivision-ready or implement smoothing solely for terminology.
Tests cover closure, planar bands, exact legacy delivery, orientation/recipe,
on-ring and between-ring cuts, memberships and shared action/CLI behavior.
