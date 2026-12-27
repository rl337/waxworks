# Injected sphere coordinate layouts and explicit local piecewise cuts

Status: accepted design; tutorial layout resemblance remains visual evidence.
Requirements: MESH-19–21, DEV-05, DEV-10, DOC-02–04.
Story: modeller_builds_primitive_blockout, persona harlan_jessop.

The user requested multiple vertex layouts and injectable strategies rather than
hardwiring primitive construction to a single distribution. Keep the current
QuadSphere primitive and cube-boundary topology. Inject QuadSphereLayout as a
constructor collaborator. Its snapshot returns independently captured immutable
state; its polymorphic unit_point maps a cube-boundary coordinate to unit XYZ.
Built-in frozen RadialCubeLayout and SpherifiedCubeLayout are their own snapshots.
Only coordinates vary; radius scaling occurs once outside the strategy.

AssetActions receives its application default through constructor injection;
WaxworksConfig owns the class binding. Explicit action/model/CLI layout choices
override it. Direct QuadSphere construction retains radial defaults. Primitive
selection is already injectable through MeshObject; do not create a global
primitive registry or generic factory. Domain objects never locate Config.

Evaluation is genuinely polymorphic. Persistence separately uses a closed codec:
legacy /1 radial records/coordinates stay exact; /2 records explicitly capture a
supported layout definition. Unknown custom Python strategies can evaluate if
they obey the immutable snapshot/unit-point contract, but unsupported persistence
fails instead of saving class names/callbacks. This is a trusted extension point,
not a sandbox or arbitrary-Python GPU interface. GPU kernels remain future typed
backends with explicit support/failure contracts. No geometry-offload claim.

The second built-in uses an analytical cube-to-sphere map, not an inferred
Catmull–Clark/template recipe. Compare actual source wireframes before describing
it as closer to Blender. Different layouts do not guarantee planar quads or cut
compatibility. No hidden source-template identity is asserted from matching counts.

Separately add quad_mode="piecewise" to bisect, with planar as unchanged default.
Capture once, keep unaffected quad cycles, and split crossed quads through their
existing v0–v2 delivery interpretation. Clip those pieces with shared original
vertex classification. Actual source edges share intersections. Internal diagonal
keys include the source face, so another edge with the same endpoints cannot be
silently welded. At most two temporary jobs per captured face are generated.
The source/request/plane/mode record is provenance; no new per-face attribute or
quad reconstruction is implied. Local cut output may contain triangles/quads.

Cap guards stay explicit, including opt-in centre-visible star mode. This
supersedes the earlier scene plan to triangulate the whole sphere first; that
path remains independently tested as the geometric reference. Retain the original
jaw placement and sphere control. Reproduce one unilateral temple cut; no
unobserved mirror or later jaw cut. Astra advised on both boundaries. Independent
review and actual gate/view evidence are recorded in the final build receipt.
