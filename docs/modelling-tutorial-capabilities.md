# Tutorial-led modelling capabilities

The current exercise is to implement reusable modelling tools in Waxworks while
following Blender Studio's *Stylized Character Workflow*, then use those tools
in an original production. Remnant integration is paused. An actor-specific
numerical recipe does not establish a general modelling capability.

**Historical temple checkpoint:** the fresh private Remnant study reproduced one
filled unilateral temple cut, keeping negative X and the earlier jaw placement
(WRREF0045). Plane x≈0.79R is source-image estimated, not a recovered numeric tool
value. The user then proposed a sideways latitude/longitude ring sphere. Its
planar bands pass the default convex/planar cut, and ring-head.glb is the selected
output (WRREF0047). This is a sampled sphere with triangle poles, not evaluated
subdivision or the recovered original Blender template.

Captured radial/spherified cube strategies remain constructor-injected with
Config-owned action defaults and explicit overrides; radial /1 recipes stay
exact. Their source wire match remains open. The local piecewise cube cutter and
centre-visible fan are independently qualified alternatives; they are not needed
for this aligned ring-sphere cut. No automatic mirror, jaw cut, neck or joining.

Julien Kaspar / Blender Studio / Blender Foundation are credited for the teaching
reference. Original source:
https://studio.blender.org/training/stylized-character-workflow/
This ledger contains original analysis and source locators, not copied lessons,
transcripts, studio meshes or imagery. Access to member lessons is separate from
redistribution rights. No Blender runtime or integration is introduced.

## How a lesson advances

1. Inspect the lesson's actual operations, in lesson order. Record exact source
   selections, input state, geometric intent, expected result and uncertainty.
2. Map each operation to a reusable Waxworks type/action. Distinguish domain
   geometry, editing/topology, inspection/rendering and interactive UI behavior.
3. Implement missing behavior with typed inputs, validation, examples and tests.
   Exercise the same application action through CLI and acceptance evidence.
4. Reproduce the step on new original geometry. Keep numerical/structural tests
   separate from visual agreement and usability review.
5. Advance only through supported operations; retain gaps and architectural
   decisions. Integrate into Remnant after the required workflow is qualified.
6. At every visual handoff, show the actual attributed source screencap and exact
   lesson timestamp beside our result in a comparable view. Follow the lesson's
   demonstrated construction and order. Do not add primitives, anatomy or shape
   choices to fill a gap. Mark unreadable parameters unknown; inspect them before
   dependent work. A generic capability demo does not establish tutorial fidelity.

## Inspected starting point

The course's preparatory goals/research/setup lessons remain to be reviewed in
full. Initial selected operation inspection is **not** a completed course audit.
Chapter1 lesson04, [Sculpting a Primitive Head Shape](https://studio.blender.org/training/stylized-character-workflow/5d3a1bb1d4efee8f4fb28c06/):
opening head construction overview; about02:50 surface-preview setup;03:40
sphere and numeric axis transforms;04:07 cylinder jaw placement/scale.
Follow-up samples at05:26–05:40 establish selected-object ownership and a cut
jaw cylinder, not exact selected-ring scaling.06:34 shows the selected jaw;
07:27–07:44 illustrates modifiers/Boolean concepts on other primitives. Embedded player433x244, sufficient for broad operations,
not exact tool settings or edge/brush fidelity. Later operations need direct
sequence review before their implementation can be declared tutorial-equivalent.

The private reference collection's WRREF0034–36 records related body/garment
selections and their scope. They are workflow evidence, not anatomical dimensions,
source-person calibration or a finished acting mesh.

| Capability | Current status | Remaining qualification |
| --- | --- | --- |
| Retained-surface plane boundary | MESH-28 explicit closed-surface split, shared intersections and append-only IDs, action/CLI, optional named capture | Allocates evaluated geometry; not a sparse quad-strip loop, CSG, simplifier or deferred operation |
| Indexed polygon displacement | MESH-29 captured metre vectors, regional selection, immutable action/CLI and bounded validation | No automatic deformation field, rig/attribute transport or fold-free certificate; private shaping requires independent evidence |
| Quad-sphere primitive | MESH-18 semantic QuadSphere and deferred QuadSphereMesh, shared eager/recipe builder, action/CLI, opt-in sets and bounded affine serialization | Mathematical mapping is explicit; source template placement/preparation fidelity remains open; CPU geometry only |
| Sphere/cylinder primitives | Implemented UVSphere/Cylinder models and action/CLI paths; closed outward metric geometry tested | Texture UVs and richer editing topology remain separate |
| Object translation/rotation/nonuniform scale | Implemented eager Mesh.translated/rotated/scaled/transformed methods, typed MeshTransform and action/CLI agreement | Static geometry only; legacy Mesh builders remain mutable |
| Bulk static transforms | Implemented captured sources, explicit instances, Config-injected CPU binary64 kernel and cooperative budgets | GPU geometry execution and resident output representation remain open |
| Component selection and edit transforms | Implemented typed VertexIndices/VertexBox, eager selected edits, explicit pivots and CPU batch/CLI paths | Soft selection and interactive selection remain open; evaluated bisect and closed loop cuts are separate qualified operations |
| Duplication and assembly | Existing composition in individual object families | Generic replayable modelling workflow; not implied by copying Python arrays |
| Polygon editing and subdivision | Explicit PolygonMesh triangle/quad cycles, deterministic delivery and closed planar quad-strip loop insertion | Finite closed-cage Catmull–Clark is now implemented below; open strips, adaptive/limit subdivision and other topology operations remain open |
| Mesh symmetry and full affine modifiers | Immutable mirror/affine recipes, explicit logical counts/sets, concrete materialization and delivery | General modifier graph, selected deferred edits, GPU evaluation remain open |
| Plane bisect | Evaluated polygon cuts with optional single convex cap and remapped named sets | Multiple/holed caps, general repair and CSG remain unsupported |
| Sculpt brushes, smoothing, masks, sculpt symmetry | Weighted displacement is only a numerical foundation | Stroke/falloff/selection behavior and visual tests; remains open |
| Remeshing and geometry joining | Captured binary union is qualified separately; generic remeshing/retopology remains open | Preserve topology, source fields and validation; no automatic cage reconstruction |
| Boolean operations mentioned by the course | Captured MeshUnion, local pinned CPU kernel, supervised bounded evaluation, independent solid/fidelity checks, explicit named correspondence and corner-normal export | Binary union only; cavity inputs, other Boolean operations, paint/UV/rig transport and economical cleanup remain unqualified |
| Matcap/surface inspection | Native renderer and mesh previews exist | Demonstrate equivalent form inspection; not full editor UI parity |
| Later expression, retopology and finish tools | Chapters not fully reviewed | Operation inventory and acceptance remain unreviewed |

This table is an evidence ledger, not a commitment to clone Blender's interface
or a claim that every operation is known. An API geometry tool does not imply a
working interactive brush, selection UI, undo history or persistent edit document.

## Production status

The two private Liam shirt repair trials remain rejected. A subsequent fresh
primitive actor draft was paused before validation after the user's tools-first
direction. No actor default, existing rig, controls, motion or contact acceptance
was changed. Tutorial capability development takes priority over private mesh
integration. See [mesh requirements](requirements/mesh-object-model.md).


## First implemented slice and measured limits

The supported editing entry point is `waxworks.mesh.Mesh`. Materialize all parts
from a MeshObject recipe, then chain real nonmutating methods. No placeholder
selection/sculpt/subdivision methods are advertised. Large workloads use
AssetActions.transform_meshes with MeshInstance data and a kernel selected by
Config. Mesh methods do not discover providers. Typed source snapshots and
compiled metre/column-vector matrices permit a later backend without Python
modelling callbacks crossing that boundary. Actual GPU execution is unimplemented.

The primitive/static-transform infrastructure is covered by the story's listed
tests, source/guide doctests, wheel smoke, CLI/API/artifact and URL checks. The
current reset receipt is build/tutorial-restart-receipt.json. The former head
scene has been removed from documentation and normal build regeneration.

The final CPU benchmark uses identical shapes/transforms at12and32segments,
shared versus distinct sources,1/32/256instances and three repeated samples.
For256shared32segment spheres (123392outputvertices,245760triangles), median eager
transformation0.7703s versus batch0.3709s gives2.077x. Maximum positional difference
is0m. One reported batch spends0.0331s in arithmetic and0.3351s in output validation
and allocation; JSON encoding is separate at0.1041s. A separate allocation run
records44,619,660Python-tracked peak bytes, not system or GPU peak memory.
Source hashes for that earlier measured revision and raw samples are in
build/benchmarks/mesh-transforms/final-cpu-batch/results.json. These measurements
establish a scoped CPU batching gain, not GPU performance or a universal threshold.

Reed Bed's ResidentGeometry is the architectural precedent for shared sources and
compact pose records. Its recorded fast device execution but expensive readback
motivates measuring total materialization costs. Do not reuse its production
millimetre conversion/row-vector kernel convention as this modelling contract.
The current source recipe, static edit value and batch execution roles are
separate; future primitive generation and topology-changing kernels need their
own contracts and measured parity.

## Explicit region-edit increment

WRREF0038 attributes the follow-up selection samples and their detail limits.
The public Mesh methods accept explicit vertex selectors and evaluated-coordinate
pivots. selected_vertices returns immutable membership IDs, not a geometry-bound
selection session. Each edit captures its own source before resolving a box.
Full, empty and partial selections remain distinct; odd partial reflections fail.
All faces are checked and injected backends must preserve unselected coordinates
exactly, including signed zero. This does not certify surface quality or collision
freedom. See the region-edit ADR and public guide for the full contract.

The increment's82focused tests passed, including existing primitive/static/batch
regressions and new selection cases. Actual integrated gate results are recorded
in build/region-edit-full-checks.log and build/region-edit-receipt.json. The original
24-segment cylinder comparison uses25bottom vertices and96unchanged triangles;
front/oblique views were inspected and show a tapered bottom with the top fixed.
Side review and final receipts are recorded in the build evidence. No actor mesh,
rig control, foot contact or production default is changed. New region benchmarks
retain their own source hashes and scope; prior static numbers above remain
evidence only for the earlier revision. GPU geometry execution remains open.

## Named selections and deletion

Named vertex sets are now owned Mesh metadata. VertexSet resolves from the same
snapshot as an edit; vertex_set retrieves fixed immutable IDs. Set algebra is
available as named methods and |, &, -, ^. Creating a named destination accumulates
by union, removal subtracts, unnamed operations register no sets, and identity
edits still participate. Geometry and metadata return together. Constructor/JSON
normalization and strict snapshot capture have separate responsibilities.

The existing original cylinder example now names its bottom region, reshapes it
through VertexSet and captures edited membership. JSON preserves the sets and
GLB extras remap them through UV duplication. OBJ reports omission. External
editor interpretation is separate. The surface shape stays the same as the prior
region-edit example; this increment adds semantic membership, not anatomy.

Explicit triangle deletion removes selected vertices and incident faces, preserves
survivor/face order, keeps isolated survivors and remaps all sets including empty
ones. It supplies a concrete topology correspondence example. Loop cutting,
subdivision, welding and shader-domain attributes still require separate contracts.
WeightedMesh influence fields remain separate. Metadata stays on the host during
batch execution, with aggregate membership and set-entry limits checked before
kernel work; no GPU geometry execution is implemented.

Astra's design and independent implementation review found no remaining blocker
after capture/export corrections. Current checks and source/actor preservation
are recorded in build/named-sets-receipt.json and build/named-sets-full-checks.log.
The earlier measurements above apply to their earlier source hashes. The benchmark
script also accepts --named to measure current named-source/output capture at the
same declared resolutions and instance counts; actual new measurements belong in
its separate build receipt. Tutorial-wide and production integration remain open.

## Closed quad-strip loop-cut increment

WRREF0039 records direct jaw-loop tutorial frames around7:11–7:20 and native
290×310official manual before/placement diagrams. They establish the topology
operation, not exact settings or anatomy. Use PolygonMesh as authoritative editable
faces and explicitly triangulated Mesh for delivery; never infer quads from the
render triangles. Cylinder.control_mesh is fresh construction and its delivered
positions/triangles match the untouched legacy generator at12/24/32segments.

The initial loop traverses closed unbranched planar convex quad strips. Directed
seed fractions transport endpoint correspondence; one shared point is appended
per split edge. Old IDs/sets stay exact. Optional names capture only new IDs using
existing add/remove semantics; no new points inherit existing memberships. Open
strips, triangle termination, warped/concave traversed quads and inconsistent,
nonmanifold or twisted traversal fail. Tolerance, resource limits and cancellation
are explicit in the public guide. This is CPU topology, not subdivision or GPU
execution. A later edit can make another cut ineligible.

Astra advised and independently reviewed the contract/implementation. Numeric
tolerance-boundary and post-capture mutation checks complement seam conformity,
area/volume, seed reversal, face order, repeated cuts, JSON/action/CLI and naming
regressions. Actual integrated gate and measured offline budget evidence are in
build/loop-cut-receipt.json and build/loop-cut-full-checks.log. The original
12-sided cylinder example shows before, inserted and shaped states in matched
native CPU views, plus an SVG of actual control edges without delivery diagonals.
Source credits and library-stage status remain separate from original software
and visual review. No Remnant actor, controls, motion or contact source changes.


## Plane cuts and deferred symmetry

WRREF0040 records inspected temple/back/profile/jaw frames at305.40,331.21,
350.26,372.61,394.14 and399.11seconds in Julien Kaspar's primitive-head lesson,
plus native official bisect and symmetry manual figures. The player establishes
broad operations, not recovered dimensions or anatomical fidelity. The reference
library entry retains creators, terms, locators and original usage notes; no
third-party figures, source meshes, transcript or video are redistributed.

MESH-16–17 now distinguish evaluated `bisected` from `symmetry_modifier` and
`transform_modifier`. Reflected positions remain virtual; logical IDs/counts/sets
are queryable independently of stored coordinate records. Full affine steps compose
without allocating positions, remaining in their order after reflection. Explicit
`materialize` produces fresh editable geometry; `triangulated` allocates delivery.
The existing eager APIs keep their behavior. Cuts, loop insertion and selected
edits still require concrete geometry. A generic graph and GPU execution remain
unimplemented.

Filled cuts support one convex boundary and retain collinear boundary vertices.
Logical symmetry shares seam IDs and reverses reflected winding. Existing sets
remap, deleted members disappear and generated points inherit none. Source and
logical metadata stores are independently bounded; counts do not estimate bytes.
Recipe loading revalidates seam/topology under one cooperative deadline. Actual
floating-point geometry is validated when materialized, including deferred
coordinate overflow/collapse; no global self-intersection proof is claimed.

Astra advised on design and independently reviewed the implementation. Its shared
nested-deadline concern was addressed and given a deterministic regression.
The user subsequently instructed deletion of the first scene, not archival.
That scene's sources, rendered views, meshes, recipes and regeneration paths are
removed. Neutral fixtures retain infrastructure evidence. Current reset outcomes
are recorded in build/tutorial-restart-receipt.json. Liam's actor sources remain
protected; the new private study imports no actor geometry. Canonical local staging
does not imply authoritative Chappeau archive.

## Fresh procedural first sphere

Astra advised on the narrow semantic primitive and independently reviewed its
implementation contract. No general subdivision algorithm is inferred from source
counts. Stable shared boundary IDs define a closed quad surface; named creation
remains opt-in, and logical queries retain no evaluated coordinates. CPU
materialization, canonical polygon JSON and GLB retain the full geometry.

The private preview explicitly uses the existing WebGL renderer, with the actual
49,152 triangles / 147,456 expanded corners checked on ANGLE/Metal. No decimation
or fallback occurs. This does not change the native inspection renderer's 8192
triangle / 64M work guard or establish GPU geometry execution or a speedup.
Independent artifact read-back, actual gate outcomes, budgets and protected actor
hashes are recorded in build/quad-sphere-receipt.json. The reference entry and
canonical local-stage receipt distinguish our original contribution from private
source media and authoritative Chappeau registration.

## Purpose-scoped jaw placement

WRREF0044 records native front/side frames and the sphere's immediate use.
The private study reuses the existing capability contracts; no new core public API
is required. Sphere coordinate/topology and set payloads remain exact, components
are closed and separate, and their overlap matches primitive blocking intent.
The offline production verifier reads both GLB components back with the explicit
Z-up to glTF Y-up conversion, checking indices, positions and named sets. Actual
front/side WebGL captures verify both full meshes. Build/verification and source
identities are recorded in build/jaw-placement-receipt.json. Core checks are
reported separately from this private visual acceptance. No actor source changes.

## Injected layouts and the single temple cut

MESH-19–21 qualify strict centre-visible fan caps, captured coordinate strategies
and explicit local piecewise bisect. Actual source/result views and original
curation are WRREF0045–46. The scene retains22,716uncut quad cycles and its prior
jaw placement, with one positive-X temple cap. No symmetry or later jaw cut is
invented. Full source point-layout identity remains unknown. Actual verification,
gate, source hashes and local library-stage status belong in
build/temple-cut-receipt.json. Preview split normals and canonical averaged GLB
normals have separate shading behavior; geometry agreement does not certify an
identical exported appearance. GPU geometry/subdivision/actor integration remain
open. No new media download or Blender integration is introduced.

## Sideways ring-profile alternative

MESH-22 exposes UVSphere's authoritative quad bands and welded triangle poles
through the same analytical profile as its legacy triangle delivery. The selected
private cut uses128longitudes/64latitudes, radius1 and Y90 rotation; default planar
handling and convex fill suffice at the same source-estimated temple plane. The
selected sphere has6530vertices/13056triangles after cutting, plus the unchanged
128triangle jaw. Actual full draw/read-back, actor hashes and final gate are in
build/temple-cut-receipt.json. Original reference and rotated control-grid/solid
comparisons are WRREF0047. True subdivision evaluation, crease/cap semantics and
original-template point placement remain open.

## Captured binary union and remaining clean-mesh CSG

The user's revised boundary allows deferred CSG when evaluation produces a clean
explicit triangle surface (MESH-01/MESH-23). The inspected teaching sequence uses
Boolean Union at09:30–10:00; equal operand vertex counts are unnecessary for that
method. The first implementation is a bounded local CPU binary union after
backend/terms review and known-outcome fixture qualification. MeshUnion captures
the sources; AssetActions.union_meshes uses a constructor-injected kernel and a
supervised JSON worker. Data, solid topology, embedded intersections, source
lineage, sampled operation fidelity and normal-field error are checked separately.
Disjoint output uses complete per-source-triangle area coverage as well. Named
sets retain evidenced surviving IDs; generated IDs join only an explicit capture.
CornerNormalMesh preserves actual shading through the supported export/preview.
Plain Mesh behavior remains unchanged. Cavity inputs and other Boolean operations
remain unsupported; two nonempty union operands cannot yield successful empty output.
See [the boundary decision](adr/2026-12-27-clean-mesh-csg.md) and
[criterion40](requirements/stories/modeller-builds-primitive-blockout.md) and
[native implementation decision](adr/2026-12-27-native-binary-mesh-union.md).

MESH-24 adds the user's economical-topology and source-paint requirement: clean
nonredundant interfaces, protected shape/field constraints, and no unrequested
purple faces or incorrect normal interpolation in the blue-sphere/red-box case.
Canonical geometry and discontinuous per-corner/render attributes remain
separate. Simplification needs declared errors; a globally minimal triangulation
is not promised. Vertex painting, transport and rendered fixture acceptance are
planned and are not supplied by the limited neutral-material union API.


## Implemented sparse subdivision foundation (MESH-26)

`SubdivisionBox`, `SubdivisionSphere` and `SubdivisionCylinder` now own sparse
cages with explicit `subdivision_modifier(levels=...)`, bounded finite CPU
Catmull–Clark evaluation and sharp-edge propagation. `PolygonMesh` exposes the
same deferred operation. `assets primitive` is the preferred new authoring entry;
legacy sampled commands retain exact contracts. Application actions receive the
kernel through constructor injection. Normal-fan delivery splitting preserves
canonical closure and sharp caps. See `tests/test_subdivision.py` and the public
guide. Existing historical "unimplemented" notes above describe those editions.

Sphere-like cube cages and circular cylinder rings shrink; cage radius is not an
analytic evaluated sphere/cylinder radius. Actual4/6/8caps, independent stencils,
GLB normals and named logical groups are tested. No GPU, adaptive refinement,
limit sampling/normals, semi-sharp edges, face-varying paint or CSG integration.
The tutorial/actor source edition is unchanged; a capability demo is not a newly
accepted tutorial step or acting-level deformation result.


## Shape parameters and tutorial adoption (MESH-27)

Preferred `waxworks.models.primitives` constructors Sphere(radius_m),
Cylinder(radius_m,height_m) and Box(size_m) now derive their control cages from
shape intent. Raw/sampled constructors remain compatible. Curved shapes use a
qualified finitelevel3 profile by default; errors at other levels are explicit.
See tests/test_primitive_intent.py and the public guide for surface/contour
qualification, scaling and CLI nominal/raw paths.

The private tutorial adopts semantic primitives in a new source edition, with
26head+18jaw controls, subdivision before fixed demonstrated cuts, distinct
cage/evaluated/delivery memberships and actual source-frame comparisons. Its
structural, GLB, static-intersection and browser receipts are private production
evidence, separate from the core gate. Future CSG aligns/consumes evaluated cut
world-space surfaces, not control-cage extents; joining has not been implemented
or performed by this edition. Hidden original template identity remains open.


## Jaw back-cut tutorial continuation (criterion31)

The private follow-along can reconstruct the selected44-control source edition,
verify parent canonical identity, and apply the demonstrated jaw back bisect via
AssetActions.bisect_mesh. The source sequence348s/350s bounds one jaw operation;
later sphere cuts are separate. Existing native capabilities suffice. No generic
CSG, new primitive layout or post-cut subdivision is introduced.

Consecutive cuts need explicit whole-cap selection completion and incidence-based
top/bottom/back crease reconstruction. Cut intersections and interior cap-fill
points have different correspondence. Retained surface cycles, volume decrease,
cap corner normals and actual GLB buffers are independently checked in the
private verifier. Matched source/result and supplementary cap views are separate
browser evidence. Numerical/private run receipts remain distinct from public
component tests and do not claim exact original template/operator recovery.


## Separate neck tutorial placement (criterion41)

The private course neck step uses the existing nominal sampled Cylinder and
captured affine modifier with explicit materialization. The observed source is
a finite32-sided capped cylinder, so a raw compensated subdivision cage is not
used as a nominal surface. Fan-cap triangulation differs explicitly. No new core
mesh operation is required. Exact qualified-head geometry/shading/set identity,
source side/front placement and actual export/renderer checks are private edition
evidence; they do not establish later joining, sculpting or rig acceptance.


## Polygon delivery and native primitive-head completion tools (MESH-30–34)

Explicit polygon caps and deferred boundary-only tessellation preserve authored
rim IDs and names; the private neck now has64vertices,34faces and124delivery
triangles. Bounded conforming refinement, endpoint collapse and typed native
surface strokes share application actions/CLI. Geometric fairing supplements
uniform-neighbor averaging with an implicit cotangent solve and measured residuals.

The private current-lesson replay records jaw corrections, explicit conditioning,
refinement, fairing/Scrape, underside Draw, Grab, Crease and finishing Scrape.
These are declared native interpretations: refinement is not Dyntopo, Draw is not
Clay Strips, Grab is not Elastic Deform. Unknown cursor pressure/path and source
orbit cameras remain explicit. Private geometry/export/visual/cold-build receipts
qualify the lesson separately from reusable tests. This is a primitive blockout;
whole-course, acting rig, retopology and GPU sculpt capabilities remain open.


## Polygon normal domains (MESH-35)

Captured PolygonNormals now retains authored face ownership, explicit smooth/flat
face state and sharp-edge smoothing fans before triangle delivery. Typed injected
execution and the shared action/CLI preserve canonical IDs/sets and return corner
lineage and separate geometry/policy identities. Existing default area shading is
unchanged. Independent unequal-area, retessellation, flat/sharp, open/dart/winding,
malformed-kernel and actual export fixtures qualify this limited behavior.

Finite-subdivision fixtures evaluate quad surfaces before normals and delivery,
retaining the8/26vertex box/sphere cages. This does not recover prior polygons or
limit normals in an already evaluated CSG/sculpt head. Tutorial Dyntopo flat/smooth
state, shape agreement and production visual acceptance remain separate evidence.


## Explicit sampled sculpt paths (MESH-38)

SmoothBrush and ScrapeBrush execute ordered spatial dabs through the injected
surface kernel. The application action and existing sculpt-mesh CLI share the
versioned recipe. Support and the local Scrape plane are recomputed per dab, with
optional continuous front-face influence. Budgets cover the whole atomic path;
receipts contain compact diagnostics rather than intermediate meshes. Original
fixtures qualify mechanics, not Blender brush-strength/boundary equivalence.
Cursor interpolation, adaptive split/collapse and later course brushes remain gaps.


## Scheduled Smooth qualification (MESH-38, criteria62–63)

Explicit SCHEDULED_LAPLACIAN retains the legacy Jacobi default and shares the
existing stroke/brush/action/CLI. Measured closed-corner fixed-topology fixtures
qualify its squared-strength schedule and current-position radial weights, with
density, alternate diagonal and three-dab holdouts. Protection and per-dab caps
remain explicit. The warmed Blender5.2.2 procedure and unresolved cold-first
anomaly are recorded, without historical or general brush parity. Private
endpoint acceptance of the isolated Scrape crossing is experimental; no public
collision option, swept-path guarantee or new accepted head follows.


## Explicit moving Crease paths (MESH-38, criterion64)

CreaseBrush now forwards an oriented sampled path to the existing native
CreaseStroke. Inset, tangential pinch, protection, per-dab budgets and guards
retain those semantics. Zero/nonzero pinch, rotation, composition, CLI and atomic
failure tests qualify the adapter. Rounded two-pass valley studies measure
actual extent/width/depth and cumulative overlap separately. They do not qualify
Blender Crease strength, Elastic Hook or completed head form.


Criterion65 adds explicit native falloff HookStroke through sculpt_mesh and its
existing CLI. Source-named brushes require actual type/curve inspection; custom
falloff and transverse pinch differ from a simple Grab. Core tests qualify the
original numeric contract. Private external brush measurements, source-specific
controls and the corrected observed-action chain remain separate. Missing source
drag paths do not authorize inferred head motion or tutorial completion.
