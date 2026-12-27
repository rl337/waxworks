# Parameterized mesh object model

## Scope and source of inspiration

Adapted from the sibling Efficio working tree: `efficio/objects/base.py`,
`objects/gears/base.py`, `objects/primitives.py`, and its parameterized-objects
workflow. Reuse the design principles; do not implicitly import Efficio's runtime or units.
Waxworks remains metres, right-handed Z up internally.

- **MESH-01:** Waxworks MUST resolve modelling operations to explicit mesh
  topology. Deferred constructive solid geometry (CSG) is permitted when its
  evaluated triangle surface satisfies MESH-23. Authoring recipes MUST remain
  distinct from evaluated geometry, with explicit evaluation and no source
  mutation. Subdivision-surface modelling also belongs here. A CSG recipe alone
  MUST NOT be presented as a clean mesh, subdivision cage or rigged asset.
- **MESH-02:** Model objects MUST share an abstract `MeshObject` contract. Concrete
  objects implement `mesh()` polymorphically. Domain classes MUST be categorized
  by what they represent, not collected into general helper modules.
- **MESH-03:** Shared behavior MUST live in meaningful parent classes. Never select
  construction behavior from asset-name prefixes or special-case catalog IDs.
  Low-level numerical operations may be internal helpers; they are not the public
  object model. Avoid creating a subclass solely to name a fixed dimension preset.
- **MESH-04:** Generic constructors MUST expose typed physical parameters. Standards
  may fix only dimensions actually prescribed by that standard. Reference-inspired
  profiles are presets, not certified standards. Fully specified instances belong
  at scene, example, fixture or export use sites; no mutable global instances.
- **MESH-05:** Validation MUST precede construction and export. Preserve existing
  ParameterSpec bounds, constraints and explicit errors while connecting constructor
  parameters to catalog bindings. Do not maintain conflicting validation systems.
- **MESH-06:** Inheritance expresses an is-a relationship; child objects compose an
  assembly. A can is a container; a lid belongs to a can. Shared modifiers such as
  subdivision MUST operate on the mesh contract rather than branch on model names.
- **MESH-07:** Keep editable topology distinct from triangulated delivery geometry.
  Future subdivision needs control meshes, edge adjacency and crease semantics;
  do not claim the current triangle meshes are subdivision-ready cage models.
- **MESH-08:** Preview and GLB/OBJ export MUST consume the same resolved object mesh.
  Constructor overrides must reach both without losing units, material roles,
  provenance or authored source parameters. Rendering backends remain injected
  services; domain objects remain injector-agnostic.
- **MESH-09:** Rod and Shell MUST implement MeshObject. Preserve the centreline
  and section dimensions or bonded surface and thickness separately from the
  generated mesh. Reject collapsed inputs before export.

- **MESH-10:** Tutorial-led development MUST identify the actual modelling
  operations used, qualify reusable native capabilities before production
  integration, and distinguish unreviewed lessons from implemented/tested tools.
  Actor-specific reconstruction, overlapping primitives and triangle delivery
  MUST NOT stand in for generic editing, geometry union or a subdivision cage.
- **MESH-11:** Public primitive construction and static object transforms MUST
  have typed metric inputs, deterministic topology, explicit origin/axis/order,
  source-preserving evaluation and invalid-input errors. Reflections MUST retain
  outward triangle winding. CLI and acceptance tests MUST use the same application
  action; static transforms do not imply rig/binding or editor-document support.
  Evaluated meshes MUST expose available operations as eager, nonmutating methods
  returning independent geometry. Parameterized recipes remain distinct from
  evaluated mesh values; legacy mutable builders need not become immutable.
- **MESH-12:** Bulk geometry execution MUST use explicit captured sources and
  instance parameters behind a constructor-injected kernel contract. Capture
  mutable inputs before validation/execution, share source snapshots within a
  request, and retain independent mutable outputs. Bound work/cancellation and
  report actual precision/backend plus validation, preparation, completed kernel,
  output allocation and total costs. GPU support or speedup MUST NOT be inferred
  from the availability of a GPU renderer or fast device-only timings.

- **MESH-13:** Vertex-region edits MUST use explicit typed indices or metric
  bounds, resolve against captured geometry, preserve unselected coordinates
  and topology, and return independent geometry. Pivots and empty/all selections
  MUST have explicit semantics. Reject invalid indices, collapsed output and
  partial reflections. Batch component data MUST cross the injected kernel
  boundary without callbacks; unsupported operations MUST fail before execution.
  This does not imply polygon editing, collision-free surfaces or an editor UI.

- **MESH-14:** Named vertex sets MUST be explicit mesh-owned membership data.
  Set union, intersection, difference and symmetric difference MUST produce
  canonical independent memberships; combining sets alone MUST NOT register a
  named set. Mesh operations creating, editing, deleting or selecting vertices
  MUST accept an optional explicit destination set name. Omitting the name MUST
  perform no explicit membership update; newly created vertices MUST
  NOT automatically join any named set, including sets containing their source
  vertices. Existing memberships MUST survive supported edits through explicit
  index correspondence. For a supplied destination G and affected vertices A,
  normal membership MUST produce G union A; inverted membership MUST produce
  G minus A. An existing destination MUST accumulate rather than be replaced.
  Inversion MUST affect membership only, not geometric selection, membership
  toggling or a persistent complement state. A supplied destination MUST exist
  in the result; a missing destination starts empty, including removal mode.
  Empty named sets MUST be retained. Blank names and unknown source names MUST
  fail explicitly.

  A MUST describe documented operation participation, not coordinate differences:
  transforms include their resolved selection even for identity edits or vertices
  stationary at a pivot. Source selections MUST resolve against the input snapshot
  before membership changes. Topology changes MUST remove deleted vertices from
  every set and remap survivors before applying destination membership changes
  to affected output vertices. Purely deleted vertices have no output membership
  and MUST NOT be confused with newly compacted indices. Geometry and metadata
  MUST complete together without mutating the input. General correspondence for
  loop cuts, subdivision and welding requires separate operation contracts;
  deletion correspondence does not qualify those tools.

- **MESH-15:** Loop cutting MUST use explicit editable polygon faces, separate
  from triangulated delivery. The initial operation MUST follow a closed,
  unbranched strip of simple convex planar quads through opposite edges. Fraction
  MUST be relative to the directed seed edge; endpoint correspondence MUST remain
  consistent around closure. Unsupported boundaries, triangle termination,
  nonmanifold/inconsistently wound edges, repeated or twisted traversal and
  nonplanar/concave traversed quads MUST fail without a partial result.
  Existing vertices and named memberships MUST retain their indices and values.
  New edge points MUST be shared conformingly by both incident cut faces and gain
  membership only under an explicit destination name, using MESH-14 add/remove
  semantics. Preflight output vertices, faces, triangulation and metadata before
  generation; bound capture/incidence/traversal with deadlines and cancellation.
  Preserve deterministic triangulation and its diagonal through reflections.
  General open strips, subdivision, smoothing and shader attributes need separate
  contracts; no reconstruction of quad intent from triangle delivery is allowed.

- **MESH-16:** Plane bisect and symmetry MUST operate on captured explicit faces
  with a finite normalized plane in evaluated metre coordinates. Classify/snap
  each vertex once, share intersections by source edge, remap retained named
  memberships and remove deleted members. New intersections, cap centres and
  mirrored vertices MUST NOT inherit membership without explicit capture.
  Filled bisect MUST require a closed consistently wound manifold input and one
  simple convex cut boundary by default (or the explicit MESH-19 fan mode),
  preserve collinear boundary vertices and oppose
  boundary winding in its cap. Unsupported holes, multiple caps and ambiguous
  boundaries MUST fail without partial output. Symmetry MUST retain a selected
  source half, discard the target half, remove plane-only faces, reflect winding
  correctly and reuse seam indices; no proximity-based global weld is allowed.
  Closed seam incidence MUST be validated. Source-side membership remains on
  source vertices; no bilateral group expansion or name conversion is implicit.
  Tolerance-induced motion, affected membership, no-op/tangent cases and metadata
  behavior under repeated symmetry MUST be documented and tested. Bound planning,
  geometry, cap construction and metadata with cancellation/deadlines. These are
  mesh-editing operations, not a CSG or general repair engine.

- **MESH-17:** Compatible operations SHOULD remain immutable modifiers rather
  than allocate evaluated positions. Public modifier methods MUST say
  `modifier`; deferred values MUST distinguish `logical_vertex_count`,
  `stored_vertex_count` and `logical_vertex_set` from actual editable geometry.
  They MUST NOT expose a disguised mutable `vertices` array or silently allocate
  one for an editing operation. `materialize()` MUST explicitly allocate a fresh
  `PolygonMesh`; `triangulated()` is an explicit delivery allocation boundary.
  Mirror recipes MUST own captured source-half positions and deterministic
  logical correspondence, share seam IDs, and defer reflected XYZ allocation.
  Full-mesh affine modifiers MUST compose ordered matrices without position
  expansion, preserve IDs/sets and reflection winding, and remain after any
  preceding reflection in its original coordinate frame. Existing eager APIs
  MUST keep their behavior. Bisect, loop cut, deletion and selected editing
  remain explicit evaluated boundaries until separately supported as modifiers.
  Logical expansion and metadata MUST be bounded before accepting a recipe;
  materialization MUST recheck the caller's limits, actual coordinates and face
  degeneracy, with no partial result or mutable evaluated cache. Versioned
  recipes MUST validate their owned sources, seam and topology on loading rather
  than trust cached counts or success flags. Stored-coordinate counts are not
  claims about bytes, validation memory, speed or GPU support.

- **MESH-18:** A quad-sphere primitive MUST document its mathematical mapping,
  radius units and resolution independently of a UV sphere. It MUST construct
  shared closed all-quad topology from scratch, with deterministic logical IDs,
  outward winding and explicit deferred/materialized entry points. Cube-face
  divisions n MUST yield 6n²+2 vertices, 6n² quads and 12n² delivery triangles.
  Logical limits and optional named membership MUST be checked before position
  expansion; count/empty-set queries MUST NOT evaluate coordinates. All eager
  paths MUST evaluate the same recipe. Reference counts or unit object scale
  MUST NOT be presented as proof of hidden source point placement or radius.
  Tutorial fidelity requires a separate source/result comparison and declared
  camera/scale and construction uncertainty.

- **MESH-19:** Filled bisect MAY accept explicit `cap_mode="star"` for one
  boundary strictly visible from the existing deterministic arithmetic mean of
  boundary vertices. Default `convex` behavior MUST remain unchanged. Star mode
  MUST validate strict consistent radial wedges and exactly one polar revolution
  in a translated/scaled plane frame; zero/ambiguous wedges, centres outside the
  visibility kernel, repeated points, crossed/multiple boundaries and holes MUST
  fail without partial output. No centre search, smoothing or general polygon
  triangulation is implied. Preserve source shape, winding, sets, shared boundary
  IDs and cooperative resource stops. Crossed nonplanar quads remain unsupported in default planar mode;
  callers MAY explicitly triangulate their documented delivery surface before
  cutting, recording the topology conversion rather than claiming quad parity.

- **MESH-20:** Quad-sphere coordinate distribution MUST be an explicitly
  constructor-supplied, captured strategy over shared cube-boundary topology.
  Config MUST bind the application default; explicit callers override it without
  domain injector lookups. Radial behavior and /1 recipes MUST remain exact.
  Built-in radial and spherified strategies MUST retain finite unit radius,
  shared IDs/counts, deterministic versioned persistence and bounded deferred
  evaluation. Custom snapshots MUST be independently owned/deterministic;
  unsupported persistence MUST fail explicitly without serializing callbacks.
  Primitive selection remains polymorphic through MeshObject, not a global registry.

- **MESH-21:** Bisect MAY explicitly use `quad_mode="piecewise"` to clip crossed
  quads through their documented v0–v2 delivery surface while retaining unaffected
  quad cycles. Default planar restrictions MUST remain unchanged. Source-edge
  intersections MUST remain shared; an internal-diagonal intersection MUST be
  scoped to its source face and shared only between its two delivery pieces.
  Preserve actual surface, named-set correspondence, budgets and cap checks.
  No global remesh, automatic layout change or promise of all-quad output is allowed.

- **MESH-22:** A latitude/longitude sphere control mesh MUST use the same
  sampled ring profile and vertex ordering as its established triangle delivery.
  Adjacent nonzero-radius rings MUST form planar quad bands; zero-radius ends
  MUST be welded poles with triangle fans rather than collapsed quads. Optional
  naming MUST remain explicit. Axis rotation and a transverse cut MUST work with
  existing affine/planar/convex contracts. This construction MUST NOT be labelled
  an evaluated subdivision surface or an all-quad sphere. Generic limit-surface,
  crease and pole-subdivision behavior remain separate capabilities.

- **MESH-23:** CSG evaluation MUST qualify the canonical indexed triangle surface
  at three separate levels: valid data, a valid solid boundary, and fidelity to
  the requested operation. Coordinates MUST be finite, indices valid, triangle
  areas finite and positive, and duplicate faces absent. Positive-area triangles
  MUST also satisfy a declared numerical-quality threshold based on relevant
  operand/component scales; a large scene extent MUST NOT erase small features.
  Edge and vertex links MUST be manifold; winding, inside/outside and
  nested cavity shells MUST be consistent. Prohibited self-intersections,
  overlapping face interiors and retained internal operand surfaces MUST be
  absent. Adjacent coplanar triangles are permitted. Operation fidelity MUST
  include independent inside/outside and retained-surface/boundary checks;
  volume alone MUST NOT certify the Boolean result.

  Components, shell orientation/nesting, signed shell-volume contributions and
  net solid volume MUST be reported against the requested
  outcome. Legitimate disconnected solids and empty intersections/subtractions
  MUST be distinguished from numerical failure; empty success MUST NOT create
  dummy geometry to satisfy the current nonempty Mesh contract. Fragments MUST
  NOT be deleted, surfaces smoothed or geometry remeshed implicitly. Unsupported
  degeneracy, unqualified results, exceeded limits and cancellation MUST produce
  explicit outcomes distinct from empty success. Partial geometry MAY be retained
  as labelled diagnostics but MUST NOT be returned as a qualified solid.
  Capture, evaluation, validation and
  delivery MUST be bounded and measured; blocking native kernels MUST NOT claim
  cooperative cancellation without an effective execution boundary.

  Metadata MUST use evidenced source correspondence: preserve demonstrably
  retained source membership, remove discarded members and capture generated
  intersection vertices only through an explicit name under MESH-14. Operand
  set-name collisions MUST have an explicit policy; unrelated equal names MUST
  NOT silently merge. Unsupported attributes and ambiguous correspondence MUST
  be reported before claiming preservation. Render-only normal/UV splits MUST
  preserve the canonical surface and MUST NOT be mistaken for its topology.
  Clean CSG triangles MUST NOT imply deformation quality, subdivision edge flow
  or rigging acceptance. The initial backend, result types and public actions
  remain planned until independently implemented and verified.

- **MESH-24:** CSG output MUST be economical within declared surface, feature
  and attribute error bounds, while meeting the retained source shapes' authored
  requirements. Interfaces MUST have conforming nonredundant loops, edges and
  faces, without duplicate faces, internal operand interfaces, loose geometry,
  unnecessary repeated splits or avoidable sliver triangles. Required triangle
  diagonals, curvature samples, protected landmarks, hard creases and attribute
  seams MUST NOT be removed merely to reduce counts. Minimality MUST be measured
  against declared tolerances and protected constraints, not claimed as a global
  optimum. Any simplification MUST be explicit, qualified and included in the
  execution budget; it MUST NOT conceal a failed Boolean.

  Retained source surfaces MUST carry evidenced paint/constraint-field provenance.
  Interpolation MUST follow each field's declared semantics within its source;
  categorical values and hard seams MUST NOT be averaged. An opaque constant-blue
  sphere and constant-red box union MUST retain the appropriate source colour on
  each surface without unrequested purple faces. Generated/cut surfaces MUST have
  an explicit attribute ownership rule or report unsupported evaluation. Required
  source constraints MUST be preserved or their conflict reported explicitly.
  Normal behavior MUST follow declared smooth regions and hard creases; newly
  created adjacency MUST NOT cause unintended normal or colour averaging.
  Compatible smooth regions MUST NOT acquire a crease solely from operand identity.

  Canonical welded topology MUST remain separate from face-corner attributes or
  render-only vertex splits needed for discontinuous paint, UVs or normals. Such
  attribute splits MUST NOT create duplicate canonical faces or unconnected seams.
  Qualification MUST check geometry, interface redundancy, protected shape/field
  error, stored/exported attributes and actual shading separately, including the
  blue-sphere/red-box fixture with a protected painted feature near the seam.
  Before/after cleanup counts and quality measures MUST accompany error bounds.
  Vertex painting, CSG attribute transport and minimality qualification
  remain planned; current named sets or GLB export do not establish them.

- **MESH-25:** When alternatives are otherwise equally suitable and satisfy the
  task's explicit requirements and established Waxworks contracts, mesh modelling
  decisions MUST prefer documented Blender behavior. This is a behavioral
  tie-breaker for new decisions and explicit revisions, not automatic migration
  of delivered defaults or a universal compatibility claim. Each operation MUST
  use a declared, coherent Blender reference version; a tutorial's demonstrated
  version MAY supply that baseline. Material version differences and intentional
  deviations MUST be recorded with the affected contract or implementation notes.
  Unknown semantics MUST NOT be guessed or presented as compatible. Qualification
  MUST record inputs, units/frame, transforms, settings and expected results,
  comparing topology/membership exactly where appropriate and coordinates within
  declared tolerances. Screenshots alone MUST NOT certify precise correspondence.
  Semantic correspondence does not require Blender UI or runtime integration and
  MUST preserve the established functional API, explicit evaluation and dependency
  injection contracts. Existing behavior changes require their normal tests,
  compatibility assessment and documentation; specific user requirements retain
  priority. Do not require an exhaustive Blender audit where no tie exists.

- **MESH-26:** Preferred new primitive authoring MUST use sparse captured
  subdivision cages with explicit finite Catmull–Clark evaluation. Keep control,
  evaluated and delivery counts distinct. The initial CPU reference MUST accept
  closed consistently oriented manifold triangle/quad cages, validate vertex
  links, and define smooth/dart/two-edge crease/corner rules for infinite sharp
  edges with correct child-edge propagation. Preserve source snapshots and old
  logical vertex identities; generated points gain named membership only under
  explicit MESH-14 capture. Bound planning, intermediate/final geometry and
  cancellation. Unsupported boundaries, fractional creases, richer attributes
  or subdivision modes MUST fail explicitly rather than silently approximate.
  Primitive cage dimensions, shrinkage, cap design and crease policy MUST be
  documented. Shared action/CLI evaluation and GLB delivery MUST agree, keeping
  canonical topology distinct from sharp-normal delivery splits. Retain sampled
  primitives/recipe kinds and their exact regression evidence for compatibility;
  do not relabel them subdivision or weaken old topology/radius assertions.
  Finite refinement MUST NOT imply direct limit evaluation, adaptive tessellation,
  GPU execution, face-varying paint transport or a qualified CSG control cage.

Follow the [capability ledger](../modelling-tutorial-capabilities.md) and
[modelling workflow](../../.cursor/skills/parameterized-assets/SKILL.md).

- **MESH-27:** Preferred subdivision primitives MUST accept the intended shape
  parameters (sphere radius, cylinder radius/height, box dimensions) and derive
  their sparse control cages from declared,
  reproducible approximation profile. Keep the control-coordinate radius as an
  explicit low-level contract rather than silently reinterpreting old raw-cage
  constructors/recipes. Box dimensions MUST continue to describe its requested
  box. Fixed sphere-profile coefficients and cylinder compensation MUST derive from an independent unit
  sphere objective, not private tutorial pixels; constructor calls MUST NOT run
  a fit. Document finite-level surface/contour error, scale behavior and the
  difference between nominal radius and exact analytical radius. Preferred CLI
  sphere/cylinder construction MUST expose radius intent; an explicit old cage path
  remains available, with conflicting radius options rejected. New tutorial
  adoption MUST use the semantic radius while preserving its qualified cage,
  modifier order and selection domains. Object-local/world transforms MUST be
  distinguished from control/evaluated/delivery point domains even when they
  share a coordinate basis. Alignment, contacts and tutorial CSG operands MUST
  use the intended dimensions and actual evaluated surfaces, never substitute
  control-cage extents. Record the stage/frame at operation boundaries; future
  joins consume the evaluated cut surfaces in their common world frame.
  See the parameterized-assets workflow.

## Planned hierarchy

`MeshObject` defines the common construction and validation boundary.
`Container` owns shared dimensions and wall constraints. `ProfiledContainer`
implements hollow profile-based topology. Its families include `Can`, `Bottle`
and `OpenTin`; `SwingTopBottle` extends `Bottle` through owned closure parts.
A `Jar` belongs under Container when its actual neck/closure requirements are
specified; no placeholder jar implementation is required now.

`CanLid`, `PullTab`, `WireBail`, `Stopper` and `Gasket` are parameterized component
objects. Concrete 250/330 mL can and bottle reference profiles remain catalog
presets; capacity labels alone do not define standardized geometry.

## Migration and acceptance

1. Capture existing six meshes at default and changed dimensions/resolutions.
2. Introduce the base contract and container families; replace name-based branches
   with polymorphic methods and component composition. Retain `build_container`
   temporarily as a compatibility adapter that delegates to objects.
3. Move preview/export consumers to the object contract, preserving source snapshots
   and pack reproducibility. Expose parameter overrides through the public export
   action instead of leaving them available only to internal callers.
4. Verify geometry/topology, dimensions, material roles, failure behavior and pack
   decoding. Add a new subtype without editing a central dispatcher to demonstrate
   polymorphism. Verify custom parameters through both preview and export.
5. Design subdivision cage semantics separately with meaningful topology tests.

The six container presets now construct Container/ProfiledContainer families with
polymorphic mesh() methods. CanLid and PullTab are composed components; SwingClosure
currently owns the wire/stopper/gasket assembly as one component. build_container
is a compatibility adapter. Preview and pack export invoke the model contract.
The numerical lathe/sweep kernels remain internal implementation helpers.

Subdivision cage topology, individually parameterized closure subparts, and public
pack parameter overrides remain future work. No CSG or subdivision backend was
introduced. Regression fixtures cover six models at two resolutions and two sizes;
existing manifold, volume and decoded GLB tests remain required.

Workflow: [parameterized assets](../../.cursor/skills/parameterized-assets/SKILL.md).
