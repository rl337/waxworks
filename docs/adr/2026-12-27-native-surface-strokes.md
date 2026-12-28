# Native surface refinement and seed-connected strokes

Status: implemented bounded MESH-31/32 slice. Astra advised staged implementation.

The current primitive-head lesson proceeds beyond explicit cuts into dynamic
surface preparation and brushes. Implement a native interpretation without a
Blender runtime, hidden mesh import or premature general sculpt-engine claim.

SurfaceKernel is constructor-injected into AssetActions through WaxworksConfig;
PythonSurfaceKernel is the standard-library reference. Actions/CLI share actual
refinement/stroke execution. Domain functional methods require an explicit kernel.
No provider registry, silent backend fallback, files or GPU claim.

Refinement creates conforming shared-edge midpoints, retains original IDs/XYZ,
source-face owners and parent-edge lineage, and preserves the piecewise-linear
surface. Output size/depth/time/memberships are bounded. It does not collapse
short edges or repair poor triangle quality. Report actual quality distributions.

Native strokes use frozen seed-connected geodesic edge-path support, optional
input-normal restriction and explicit protected IDs. Cubic falloff multiplies
strength. Smooth uses uniform-neighbor Jacobi averaging; Scrape a supplied plane;
Grab falloff translation; Crease tangential pinch plus normal inset. Bound total
motion and locally oriented/noncollapsed triangles with bounded line search.
No automatic symmetry or global intersection certificate; qualify head outputs
independently. Old sets survive and explicit destination captures participation.

Smoothing shrinks and depends on density. Midpoint refinement and Grab are not
Blender Dyntopo and Elastic Deform. Private source/UI values remain observations;
authored approximate strokes and algorithm substitutions must be identified.
Current Boolean surface/normal correspondence is invalid after sculpting. Keep
historical recipes, explicitly recompute delivery normals, and reject richer
attributes without a transport contract. Tests qualify native semantics; source
comparisons qualify the private lesson outcome separately.
