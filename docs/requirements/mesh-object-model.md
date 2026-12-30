# Parameterized mesh object model

## Scope and source of inspiration

Adapted from the sibling Efficio working tree: `efficio/objects/base.py`,
`objects/gears/base.py`, `objects/primitives.py`, and its parameterized-objects
workflow. Reuse the design principles; do not implicitly import Efficio's runtime or units.
Waxworks remains metres, right-handed Z up internally.

- **MESH-28:** Surface plane splitting MUST retain both sides of a captured closed
  explicit triangle/quad surface, share each source-edge intersection once, and
  create no cap or internal interface. Preserve old IDs and memberships, append
  intersections without inherited membership, and retain outward winding.
  Declare planar versus piecewise crossed-quad interpretation, snapping tolerance,
  optional affected-set capture, and bounded atomic failure. This is an evaluated
  topology edit, not a quad-strip loop cut, topology reduction or CSG.
- **MESH-29:** Explicit polygon displacement MUST capture one finite metric XYZ
  vector per source vertex, require zero vectors outside the declared selection,
  preserve topology/IDs/unselected positions and use selection participation for
  optional named membership. Reject invalid lengths, nonfinite results, collapsed
  delivery faces and resource stops atomically. Indexed validity alone does not
  certify absence of folds, inversions or self-intersections.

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

  Blender tutorial execution MUST use the
  [tool-equivalence workflow](../../.cursor/skills/blender-tutorial-equivalence/SKILL.md).
  Before a dependent operation, interpret the actual tool and relevant UI
  controls, and reuse or establish a versioned, scoped mapping to a qualified
  Waxworks capability. Missing behavior MUST be understood, implemented when
  necessary and qualified before dependent execution; a similar name or matching
  strength value is insufficient. Separate input calibration, raw response,
  delivery safeguards and unknown instructor gestures. Maintain a reusable tool
  map and production evidence; retain failed comparisons and declared exclusions.
  Reuse applicable evidence rather than requalifying every invocation. Explicitly
  authorized native alternatives MUST remain labelled alternatives, without
  retroactively invalidating accepted historical work or implying equivalence.
  This is an agent workflow requirement, not an implemented runtime parity gate.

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


- **MESH-30:** Explicit polygon caps MAY use simple strictly convex planar n-gons
  of5..256corners, with stable authored IDs/sets and bounded validation. Existing
  triangle/quad semantics and sampled primitive defaults MUST remain unchanged.
  A captured versioned boundary-only tessellation recipe MUST distinguish stored
  authored topology, logical delivery counts and explicit allocation. Evaluation
  MUST return n-2triangles per face, no added vertices, source-face correspondence
  and unchanged memberships; it MUST be deterministic and source-independent.
  Planarity/convexity, count/deadline/cancellation and unsupported-operator errors
  MUST be atomic. Unqualified operators MUST reject n-gons deliberately. Central
  rings, concavity, holes, n-gon subdivision and field transport remain separate.

- **MESH-31:** Native sculpt preparation MAY refine a closed triangle surface
  through conforming shared-edge midpoint splits. Preserve the represented
  piecewise-linear surface, original IDs and named sets; generated IDs acquire
  membership only under explicit capture. Return parent-edge/source-face lineage,
  count/quality diagnostics and bounded atomic outcomes. This is refinement,
  not collapse remeshing, topology reduction or Blender Dyntopo parity.
  Optional explicit VertexIndices select eligible edges by both endpoints.
  Shared midpoints propagate eligibility; incident unselected faces split for
  conformity without extra closure midpoints. Preserve old IDs/sets exactly;
  generated eligibility does not imply named membership. Completion concerns
  eligible edges only, with eligible and whole-mesh lengths reported separately.
  Omitted selection retains global refinement; empty selection is identity.
- **MESH-32:** Bounded native Smooth/Scrape/Draw/Grab/Crease strokes MUST use explicit
  typed metric parameters and connected surface support, preserve topology and
  unselected/protected vertices, cap total displacement and reject local face
  inversions/collapse atomically. State smoothing weights/shrinkage, scrape-plane
  side/falloff and crease pinch/inset semantics. Preserve IDs/sets; optional names
  capture participation. Recompute delivery normals explicitly after geometry
  changes. Unsupported attributes MUST reject; original Boolean correspondence
  remains history, not current normal/surface fidelity. No Elastic Deform or
  dynamic-collapse parity claim follows from native falloff displacement.

- **MESH-33:** Bounded endpoint short-edge collapse MAY condition closed triangle
  surfaces before refinement. Require full simplicial link compatibility and
  valid affected/final links, reject duplicate/collapsed/inverted output and
  globally qualify the complete static solid before success. Deterministic
  endpoint retention and original-point cluster radius bound MUST prevent
  accumulated point drift. Protection guarantees vertex survival/position, not
  unchanged incident faces. Compact once with explicit survivor/deleted/ancestry
  maps. Named sets remap survivors only, remove deleted members and keep empty
  names; no automatic inheritance from deleted points. Optional capture names
  record surviving vertices in changed faces. Distinguish completed eligibility,
  qualified partial count stop and atomic failure; report remaining short edges.
  An explicit source-edge allowlist MAY restrict eligibility: omitted means all,
  empty means none. Canonicalize bounded existing source pairs once. Never
  substitute an unrequested incident edge or retarget a deleted endpoint to its
  survivor. Report requested edges, actual ancestry and per-target outcomes;
  targeting does not override tolerance, protection or validity qualification.
  This is not a global Hausdorff, minimality, bilateral symmetry or Dyntopo proof.

- **MESH-34:** Native implicit cotangent fairing MUST assemble a symmetric FEM
  stiffness and positive lumped mass with explicit fixed/protected support.
  Preserve complete element contributions, including negative cotangent weights.
  Bound sparse solver memory, iterations, time and failure; independently
  recompute the final linear residual before accepting a proposal. Apply only
  declared scalar strength, total displacement cap and local validity safeguards;
  report those changes separately from raw solver residuals. Support MUST enter
  the solve, not a post-solve spatial gradient. Define squared-metre time steps,
  zero-step behavior, rigid/scaled equivariance and planar-interior limits.
  This remains native geometry fairing, not Blender Smooth parity, collision
  freedom, volume preservation or generally zero tangential motion.


- **MESH-35:** Polygon-based normal evaluation MUST calculate unit polygon normals
  and corner-angle-weighted smooth fans before delivery triangulation. Explicit
  smooth/flat face flags and authored sharp-edge pairs MUST define shading domains
  independently of canonical geometry or subdivision crease geometry. Capture
  source polygons and policy as a deferred immutable recipe; evaluate through an
  injected bounded kernel shared by application action and CLI. Preserve canonical
  coordinates, face delivery order, IDs and named memberships, including empty
  sets. Output explicit delivery corner normals, face/corner/fan correspondence
  and source identity. Validate unsupported geometry, flags, connectivity, counts,
  expanded memberships, cancellation/deadline and undefined normals atomically.
  Existing smooth-builder/default-renderer contracts MUST remain unchanged.
  Qualified finite-subdivision tests MUST evaluate retained polygons before
  triangle delivery; do not infer a recovered cage or limit normals from evaluated
  CSG/sculpt triangles. Tutorial shading states and visual acceptance stay separate
  from mathematical fixtures and source implementation observations.


Operator tuning evidence for MESH-25/MESH-32 must name the reference operation,
version, settings and input coordinates. Use small original meshes and independent
numeric results before selecting a production parameter. Selected-point response
fixtures do not establish whole-brush or implicit-fairing equivalence. Offline
regression tests consume numeric data; the modelling core and test gate do not
invoke or require Blender.


MESH-31 also permits explicit one-pass edge-pair refinement. Validate bounded raw
requests before canonicalization, require existing edges, allocate exactly one
shared midpoint per edge and no unrequested closure points. Preserve the original
piecewise-linear surface and canonical coordinates/sets, with face/edge lineage.
The shared action independently verifies kernel results; the CLI calls that action.
This does not establish automatic error estimation or character shape acceptance.


- **MESH-36:** Mesh comparison MUST require explicit material-correspondence or
  surface-form intent, region/frame domain, typed patch/solid context, metric
  tolerance and identity policy. Assess typed supplied receipts without implying
  geometry measurement or certificate verification. Bind artifact identities,
  expected baseline, prescribed mapping where applicable, units, coverage and
  producer receipt. Surface form requires both directed surface distances;
  normal projection and material residuals MUST NOT substitute. Optional normal
  criteria distinguish material geometric normals from matched geometric normals;
  shading and original-normal rotation are not substitutes. Separate finite,
  nondegenerate, topology, object orientation and intersection qualification from
  similarity; material correspondence also checks prescribed-map orientation.
  PRESERVE concerns canonical IDs/sets, not unchanged coordinates; EXPLICIT_REMAP
  requires correspondence/provenance and verified named-set treatment for changes.
  Missing evidence remains incomplete; demonstrated violations fail while keeping
  missing reasons. Sampled passes retain their scope and exclusions/unmatched
  observations prevent complete coverage. No remesher, distance estimator,
  automatic repair or production visual acceptance follows from this contract.


- **MESH-37:** An alternative immutable polygon edit context MAY retain a captured
  mesh and explicit canonical selection across existing functional operations.
  Initial selection is all; selecting replaces it against current geometry/sets.
  Named references resolve at selection time. Transforms and explicit set storage
  retain active IDs, established units/pivots, union/removal membership and atomic
  error semantics. Source, earlier branches and returned materializations MUST be
  independent. Empty selection remains an explicit fresh no-op. Reuse qualified
  operators; do not introduce an alternate geometry engine, hidden UI state,
  executor registry, persistence format or implicit pivot/solver. Expose deferred
  versus eager behavior explicitly and keep service-backed modifiers on their
  existing typed action boundary. Tutorial action inventories MUST distinguish
  observation, inferred intention, implemented native support and unrecovered or
  unreviewed work. See the reference-led-visual-improvement skill.


MESH-37 additionally supports the already-qualified append-only closed-strip loop
cut: current seed IDs determine traversal independently of active selection, and
success explicitly selects exactly the newly appended loop IDs. Named capture
add/remove is independent of that active selection, including existing names.
Prior geometry/IDs/memberships and contexts remain exact; unsupported strips and
budget/cancellation failures are atomic. This does not imply general topology
selection transport or loop cutting on evaluated sculpt meshes.


Intention API design under MESH-37 SHOULD let an ordinary modelling recipe read
like a concise narration of the demonstrated construction: create/place a mass,
trim a plane, add support, shape a region and blend an identified feature. Separate
named dimensions/reference measurements from the readable operation sequence.
Use precise modelling verbs with typed targets and observable geometric meaning;
fluent spelling alone is not feature authoring. Composite intentions must execute
qualified constituent work and expose relevant controls/invariants. Do not invent
a natural-language parser, hide an unsupported algorithm behind a readable name or
claim recovered narration/stroke parameters that were not inspected.


- **MESH-38:** Native sculpt intentions MAY execute explicitly sampled immutable
  Smooth/Scrape brush paths through the injected surface kernel and shared action
  and CLI. Bound dab counts and use one cumulative capture/execution deadline.
  Recompute spatial support and a Scrape plane from current geometry before each
  dab, then freeze them within that dab. Define plane sampling, orientation,
  strength, displacement limits, protected IDs and optional continuous front-face
  weighting explicitly. Preserve legacy stroke defaults and record identities.
  Keep local orientation safeguards; reject unsupported or empty plane samples
  without an axis fallback. A failed/cancelled path MUST return no accepted partial
  mesh and MUST preserve input geometry and memberships. Return an independent
  final snapshot and bounded per-dab receipts. No inferred cursor resampling,
  pressure, adaptive topology, global collision certificate or vendor brush parity
  follows from this native slice. Qualify original small fixtures before head use.
  Normal-dependent influence MAY opt into geometric triangle-corner angle
  estimation. Keep area estimation as the unchanged default, renderer normals
  independent, and zero/cancelling normals without a fallback direction. Plane
  sampling and supplied stroke directions retain their existing semantics.
  See the parameterized-assets and reference-led-visual-improvement skills.

  Internal accommodation allocation defaults to300unknown points and permits
  an explicit allowance up to768, with at most2048context points/triangles.
  Check actual equation dimensions and conservative working-storage estimates
  before dense allocation; the working-storage ceiling is512MiB. Larger admission
  MUST preserve the same mathematical problem, bounds, response and quality
  predicates. Report measured process memory separately from this estimate.


MESH-38 also supports explicit fixed-plane Scrape paths. A caller-owned metric
plane remains constant across dabs and supplies removal direction/facing; an
optional conflicting dab orientation MUST reject rather than replace that plane.
Use the existing one-sided Scrape stroke, bounds and atomic path execution.
Record a supplied target plane separately from locally sampled geometry and
serialize it with the brush recipe. Plane authorship/region selection remain
explicit; finite coverage does not guarantee exact planarity, preserved curvature
or continuous attachment. Default locally sampled Scrape remains unchanged.

MESH-38 additionally permits an explicit scheduled Laplacian Smooth response. For
strength s, schedule floor(4*s*s) full Jacobi substeps and any nonzero remainder;
zero strength captures support with one no-op. Reconsider every unprotected vertex
in the fixed Euclidean sphere and recompute cubic falloff from current accepted
positions at every substep. Capture the union, including supported zero-motion
vertices. Require iterations=1 and reject angular/geodesic variants until qualified.
Keep the total displacement cap relative to dab input and report cap/guard changes
separately from unmodified measured response. Preserve legacy defaults/identities.
Warm external numeric fixtures qualify the specified configuration only. Endpoint
contact experiments and visual effectiveness remain separate from this response.

Smooth MAY explicitly choose positive mean-value one-ring weights instead of
uniform neighbour averaging. Use geometric corner half-angle weights divided by
edge length, normalized with finite stable arithmetic. Recompute them on the
current accepted geometry each substep; undefined contributions reject without a
uniform fallback. Planar linear precision applies to a valid interior disk, not
an open boundary or arbitrary nonplanar ring. Preserve legacy defaults and recipe
identities; propagate the typed option through strokes, brushes, action and CLI.
The native scheduled/mean-value combination does not inherit the recorded
uniform-stencil Blender-response qualification. Small fixtures must demonstrate
planar drift removal and useful bank rounding before production use; positive
weights do not replace orientation, quality or intersection checks.


MESH-38 also supports sampled native Crease: an oriented dab defines the plane
through its explicit centre, with nonnegative metric inset and pinch fraction
in[0,1]. Execute existing CreaseStroke semantics, without a second geometry
engine or implicit surface projection. Qualify zero/nonzero pinch and immutable
path replay. An inset-only valley and overlapping passes require achieved shape
measurements; neither establishes vendor response or preceding broad shaping.


MESH-38 permits a narrow explicit native falloff hook (criterion65). HookStroke
requires one incremental update, an explicit Euclidean centre and metric drag;
transverse contraction/expansion and optional bounded uniform radial samples are
local controls. Retain legacy stroke defaults. Qualify current-state sequences,
curve convergence, zero motion, covariance, preservation and guard interventions.
Separate source brush identity and measured numeric response from recovered
teacher gestures; do not invent an unobserved drag from a final shape residual.

MESH-38 additionally supports one explicit Clay Strips dab through the existing
surface action/CLI (criterion66). Plane centre, normal, perpendicular tangent,
nominal lateral half-width, signed offset, gain and inversion MUST be explicit.
Footprint heads are immutable typed options: a rounded square with an explicit
edge curve, or an opt-in Gaussian with documented sigma/radius relation and a C1
finite cutoff beyond the nominal radius. Normal-depth response is independent
of lateral influence and applies once. Support bounds MUST cover square corners,
Gaussian tails and the signed depth band. Preserve legacy defaults and recipe
identities. Qualify each measured prefix and held-out original fixture before
head use; viewport state, local-plane sampling, pressure, topology and tutorial
likeness remain distinct. Neither a Gaussian choice nor a human-readable
intention name may silently substitute for an observed tutorial brush.


  Explicit AreaScrapeBrush additionally qualifies vertex-sampled plane centres
  and angle-normal sums, independent sampling radii, sampled-plane footprints,
  declared overlap and squared UI strength. Original-gesture sampling versus
  current accepted geometry is explicit; one native dab is one active update.
  Optional sampled Scrape falloff retains legacy defaults and recipes. External
  qualification is scoped to maintained original numerical fixtures, not a core
  Blender dependency, interactive event reconstruction or historical parity.

- **MESH-39:** A captured inward-shell modifier MAY thicken one consistently
  oriented manifold triangle/quad disk with exactly one simple boundary loop.
  Require explicit finite unit outward offset directions per vertex and positive
  thickness in metres. Retain outer coordinates, IDs and historical memberships;
  append inward-offset vertices without implicit membership, reverse inner faces
  and close the boundary with quads. Report logical versus allocated counts and
  deterministic correspondence. Bound capture, metadata, output and evaluation
  with MeshTopologyBudget and cancellation. Reject invalid topology, unsuitable
  directions, degenerate/inverted or self-intersecting output atomically. No
  automatic normals, even-thickness correction, adjustable offset, GPU, arbitrary
  Solidify parity or constant shortest-distance thickness claim. Qualify planar
  and spherical fixtures through the application action before creative use.

- **MESH-40:** Explicit projected edge flips MAY rewrite two triangle face slots
  per ordered current-edge request on closed oriented solids. Capture source,
  plane, requests, protected edges and fixed faces under bounded work. Require
  strict projected convexity/consistent orientation, an absent new diagonal and
  valid current adjacency. Execute the complete sequence or fail atomically;
  never search, skip steps or substitute edges. Preserve every vertex coordinate,
  ID, count and named membership. Face slots are not geometric face identities:
  record two-parent rewrites and bounded composed source-ancestor sets. Qualify
  input/output solids, invalidate normals, and independently verify injected
  sequence/geometry/lineage results. Surface similarity needs separate evidence;
  fixed vertices do not guarantee an unchanged piecewise-linear surface. This
  does not introduce a Delaunay search, remesher or open-patch production mode.
