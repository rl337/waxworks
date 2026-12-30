# Modeller builds a primitive blockout

- ID: `modeller_builds_primitive_blockout`
- Persona: `harlan_jessop`
- Requirements: MESH-01, MESH-02, MESH-04, MESH-05, MESH-06, MESH-07, MESH-08,
  MESH-10, MESH-11, MESH-12, MESH-13, MESH-14, MESH-15, MESH-16, MESH-17, MESH-18, MESH-19, MESH-20, MESH-21, MESH-22, MESH-23, MESH-24, MESH-25, MESH-26, MESH-27, MESH-28, MESH-29, MESH-35, MESH-36, MESH-37, MESH-38, MESH-39, MESH-40, DEV-05, DEV-10, DOC-02, DOC-03, DOC-04

As Harlan, building original geometry while following a modelling lesson, I want
reusable sphere/cylinder primitives and static transforms in Waxworks so that I
can reproduce the construction step without importing a previous character mesh.
I inspect separate parts, select vertices explicitly and reshape regions before
requesting a merged surface.

## Acceptance criteria

1. Through the asset application action I evaluate a latitude/longitude sphere
   and a capped Z-axis cylinder with positive metric dimensions. Both are centered
   at the origin, deterministic, closed and outward, with welded seams/poles.
2. I scale about the local origin, rotate about fixed X, then Y, then Z axes in
   degrees, then translate in world metres. Eager mesh methods preserve fresh part
   identities and source data. Reflection reverses winding; malformed, singular,
   nonfinite or overflowing evaluations fail explicitly.
3. The CLI's sphere and cylinder mesh subcommands parse the same typed models,
   call the shared action, and emit a JSON mesh that matches API evaluation.
4. I qualify independent primitives, transforms and export with small neutral
   fixtures. Generic tool examples do not stand in for a faithful tutorial scene.
   A fresh private follow-along reproduces only directly demonstrated states.
5. The capability ledger records unsupported topology editing, sculpting,
   subdivision, remeshing and inspection UI separately. No course-completion or
   production-integration claim follows from the first construction step.
6. I can evaluate many instances from one captured mesh through a kernel selected
   by Config without changing modelling inputs. The bulk CLI uses that action.
   Results preserve order, reflection winding and independent output containers.
   Invalid counts, nonfinite geometry, cancellation and deadlines return no
   partial result. Stage timing and precision identify the backend actually used.
   A CPU batch is not a GPU implementation; comparable end-to-end benchmarks
   distinguish numeric execution from validation, output allocation and encoding.
7. I can select vertex indices or an inclusive metric box and transform only
   that region about an explicit pivot. Selection resolves against the same
   snapshot as the edit. Saved immutable IDs retain membership through later
   source changes, not geometry or identity. Unselected coordinates and indices remain
   unchanged; outputs own fresh containers. Empty selections are explicit no-ops.
   Invalid indices, collapsed output and partial reflections fail without a result.
8. Selected transforms work through the existing batch action and JSON CLI with
   captured geometry and explicit component data. Unsupported kernels decline
   before execution. An original before/after primitive example demonstrates the
   regional change in matched views, without reusing an actor or tutorial mesh.
9. Named-set increment: I can preserve a region under an explicit name
   and derive new memberships with union, intersection, difference and symmetric
   difference on the same mesh. Creation, edit, deletion and selection operations
   accept an optional destination set name. With no name, new vertices join no
   named sets, even when their source vertices were members. Existing memberships
   survive supported edits through explicit correspondence. Unknown source names
   and blank names fail without modifying source geometry or metadata.
10. Membership updates: supplying an existing name unions affected vertices
    into that set. Inverted membership instead removes affected members; it changes
    neither the edit selection nor unrelated memberships. For G={1,3} and A={3,4},
    adding yields {1,3,4} and removing yields {1}. A missing destination starts
    empty and its explicit name remains present even when the result is empty.
    Identity edits and vertices stationary at a pivot still participate. Selecting
    from and updating the same set uses its input membership. Deletion removes
    deleted vertices from every set and remaps surviving indices: with five input
    vertices, deleting vertex 1 changes group {1,4} to {3} and unrelated group
    {0,3} to {0,2}. The original mesh and metadata remain unchanged on success or
    failure.
11. I can name freshly generated parts through the asset action, round-trip named
    sets through JSON, and resolve named selections through the same batch action
    and CLI as explicit indices. Outputs preserve independent set mappings.
    Metadata limits cover captured inputs and all resulting memberships after
    updates. Invalid modes/names, missing source sets, budget overflow and malformed
    metadata fail explicitly without a partial result.
12. I can delete selected vertices and incident triangles from an explicit triangle
    mesh. Surviving vertices, including isolated ones, keep their order; surviving
    faces keep order and winding. Every group follows the old-to-new indices and
    empty groups remain present. There is no hole repair or orphan cleanup.
    Removing all valid faces fails under the existing nonempty mesh contract.
13. Starting with a fresh cylinder's explicit quad sides, I insert a closed loop
    through a directed seed edge at a chosen fraction. Original vertices and
    named sets remain exact; new points are shared across adjacent faces and
    become members only when I supply a destination name. Reused names union,
    removal follows the existing membership rule, and unnamed cuts register none.
    I can reshape the new named ring, cut again, and explicitly triangulate the
    same polygon surface for preview/export. Polygon JSON retains future editing.
14. Face ordering and complemented reversed seed direction yield the same cut
    geometry. Pure supported cuts preserve surface area and volume. Unsupported
    strips/quads, invalid parameters and resource/cancellation stops return no
    partial mesh. Tests cover closure conformity, existing sets, independent
    outputs, repeat cuts, reflection diagonals, action/CLI agreement and a matched
    before/after original primitive comparison linked to WRREF0039.
15. On fresh neutral closed fixtures I bisect with an explicit plane, keep a chosen side
    and optionally fill a single convex cut boundary. Shared edge points and caps
    remain conforming. Original memberships follow surviving vertices; new IDs
    gain membership only under an explicit name. Plane-boundary and snapped
    participants can be captured using add/remove semantics. A missing cut returns
    fresh unchanged geometry; removing everything fails. Tangency/coplanar faces
    produce no duplicate cap. Filled operations reject open or unsupported caps.
16. I symmetrize a closed part from an explicit source half, obtain reflected
    winding and shared seam indices, and preserve remapped source/seam groups.
    Deleted target memberships are removed; generated mirror vertices do not
    inherit groups. Geometry is symmetric on repeated application, while target
    capture membership can be replaced by regeneration. Tests cover tolerance,
    cap/seam incidence, collinear boundaries, snapshot ownership, resource stops,
    JSON/action/CLI/export agreement. WRREF0040 supplies mechanism references;
    tutorial visual agreement is a separate requirement. No production rig or
    motion is used.
17. I create symmetry and full-mesh affine modifiers using explicitly named
    methods. Logical vertex counts/sets are queryable without allocating mirror
    or transformed positions. Stored coordinate counts describe the captured
    source, not memory usage. Ordered affine steps compose without evaluating
    positions. I explicitly materialize fresh editable meshes or triangulate for
    delivery; selected/topology edits do not silently force allocation. Recipe
    round trips preserve logical IDs, seam sharing, winding and named sets.
    Mutating sources or one materialization cannot affect the recipe or another
    result. Logical expansion limits apply before allocation; extreme transform
    failures are rejected at materialization without a partial result.

18. When the user discards a tutorial attempt, remove its scene sources,
    regeneration paths, meshes, recipes, renders and local archived copies without
    keeping a backup. Preserve reusable infrastructure, legitimate tutorial
    references and unrelated assets. Restart on fresh geometry following the
    demonstrated construction/order; show attributed timestamped source captures
    beside each resulting step. Unknown or missing operations remain explicit.

19. I construct a quad sphere as a distinct semantic primitive, with explicit
    cube-face divisions, radius and radial cube-grid mapping. Count/set queries
    remain deferred, materialization preserves shared seams and deterministic IDs,
    and all faces are outward quads with eight valence-three vertices and all
    others valence four. Named generation is opt-in. Recipe/affine/CLI and full
    geometry/export checks agree. A private tutorial comparison uses the actual
    full-resolution mesh and source frame, labels camera/radius normalization
    and does not claim knowledge of the source's hidden preparation algorithm.

Criteria 7–8 are the region-edit increment. Actual gate and visual outcomes are
recorded in build/region-edit-receipt.json. They do not imply topology-changing
tools or a UI.

Criteria 9–12 are the named-set increment, implemented through the same mesh
methods and asset actions. Actual checks and preserved-input evidence are recorded
in build/named-sets-receipt.json; the traceability map alone is not acceptance.

20. I can explicitly select a filled centre-visible fan with `cap_mode="star"`
    through the same mesh/action/JSON CLI. The default still rejects concave
    caps. One qualified concave boundary yields a closed, correctly wound cap
    with shared boundary IDs and named-set remapping. A candidate mean outside
    its kernel, crossed/multiple boundaries, zero/ambiguous wedges or resource
    stops fail without output. A triangulated fresh quad sphere exercises the
    real tutorial-cut case without altering its pre-cut positions/surface.

21. I can inject radial or spherified cube coordinate strategies into the same
    QuadSphere primitive, or rebind the application default through Config.
    Coordinate distribution changes while topology/IDs/counts remain stable.
    Deferred snapshots survive caller changes; legacy radial recipes reproduce
    exactly, known layouts persist, unsupported custom persistence fails.
22. I can explicitly use piecewise bisect on a quad control mesh. Uncrossed quads
    remain unchanged; crossed faces follow their established delivery diagonal.
    The cut agrees with explicit triangulated input, shares internal diagonal
    intersections within a source face and preserves remapped named sets.
    Planar/default behavior, strict cap checks and resource stops remain intact.

23. I can construct a sphere from a circular ring-radius profile with zero-radius
    welded endpoints, quad latitude bands and triangle pole fans. Its explicit
    triangle delivery matches the established UVSphere exactly. Rotating its axis
    sideways supports conforming on-ring and between-ring cuts using the default
    planar/convex cutter, with named-set participation and unchanged controls.
    The study distinguishes this cage from actual subdivision evaluation.

24. Planned CSG increment: I request an operation on captured closed solids and
    explicitly evaluate it to a qualified canonical triangle mesh. I receive
    separate data/topology/fidelity evidence, declared tolerances, component and
    cavity reports, honest metadata correspondence and bounded execution.
    Legitimate empty results are explicit; unsupported or failed cases cannot
    masquerade as clean meshes. A future shared action/CLI walk first qualifies
    known-outcome overlap, disjoint, containment, cavity and empty fixtures, with
    tangency/coincidence either qualified or explicitly rejected. The tutorial
    sphere–jaw union must produce the intended single solid without an internal
    interface, preserve immutable operands and be compared against actual lesson
    frames. Render delivery must preserve the canonical surface. Deformation
    acceptance is separate. Criterion40 implements the binary-union subset;
    cavity inputs, difference/intersection and successful-empty results remain
    planned and are not covered by that narrower acceptance.

25. Planned economical/painted CSG increment: my blue sphere and red box
    retain their source-surface shape requirements and paint after union. No
    unrequested purple faces or normal averaging cross the interface. I can
    inspect conforming nonredundant loops, edges and faces, measured geometry/
    field error, and the actual exported shading. Necessary curvature, hard
    creases, paint seams and protected constraints survive any declared
    simplification. Canonical welded connectivity remains distinct from
    per-corner attributes/render-only splits. Unsupported field semantics or
    conflicting constraints fail explicitly. No vertex-paint transport, CSG
    minimality check or passing render fixture is implemented yet.

26. For a new modelling choice with equally suitable alternatives, I receive
    the documented Blender behavior under MESH-25, with a declared reference
    version. Any intentional deviation has a reason in the affected contract or
    implementation notes. My explicit named-set and other requirements retain
    priority; existing defaults do not migrate implicitly. Compatibility evidence
    records geometry, units, transforms, settings and observable results rather
    than relying only on similar screenshots or tool names. The decision policy
    is current guidance; parity claims remain qualified operation by operation.

    When following a Blender tutorial, I use the required tool-equivalence skill
    to translate the actual operation and UI settings into their modelling effect.
    I reuse a qualified mapping within its declared scope; if needed behavior is
    missing, I investigate, implement and qualify it on simple inputs before
    dependent tutorial execution. My tool map records version/control/adapter
    scope, evidence and limits. Native alternatives, raw response, guarded delivery
    and unrecovered teacher gestures remain distinct. Missing mappings block
    dependent execution without blocking tool development. This is workflow
    guidance; coverage checks do not certify operator equivalence.

27. I author new box, sphere-like and cylinder primitives from sparse cages,
    retain an immutable deferred subdivision recipe, inspect control/evaluated
    counts and explicitly evaluate through the injected application action/CLI.
    Standard finite Catmull–Clark and infinite creases produce closed oriented
    results, including triangle-to-quad and extraordinary-vertex cases. Old
    logical IDs and named sets survive; generated IDs join only explicit groups.
    Captured source edits, malformed topology, unsupported attributes, limits and
    cancellation cannot mutate inputs or return partial success. Versioned recipe
    round trips and nested evaluation agree.
28. I compare actual4/6/8cylinder cages, cap behavior and finite-level shrinkage,
    and inspect full geometry with sharp-normal splits through GLB readback and
    matched previews. The preferred primitive command uses subdivision; existing
    sampled commands/classes and frozen tutorial/actor sources remain exact.
    Canonical and render counts are explicit. This migration does not certify
    paint transport, GPU evaluation, exact analytical spheres or CSG integration.

29. A new private tutorial edition can adopt the qualified subdivision primitives
    at the existing temple-cut/jaw-bottom checkpoint. Fit sparse control cages
    against inspected attributed lesson frames in the established normalization;
    report silhouette/landmark errors in matched views without independently
    rescaling each result. Preserve the four named selection purposes through
    explicit sparse-cage re-creation and subsequent supported index remapping;
    do not claim one-to-one correspondence with the old dense topology. Retain
    original source inputs, operation order, separate components and current cut
    planes. Show the actual tutorial frame beside the evaluated result and the
    editable cage. Validate closure, orientation, sharp cap/plane behavior,
    named groups, serialized recipes, actual GLB buffers and bounded execution.
    Source-frame/comparison pixels stay in the private reference/build caches;
    original source/curation lives in the private production. Source recipe
    identity, exact hidden Blender settings and user aesthetic approval remain
    separate from numerical/structural acceptance.

30. I construct a semantic `Sphere(radius_m=...)` using a fixed qualified
    26-control unit-cage profile scaled to my nominal radius. Box dimensions
    remain literal. Independently reconstruct its bounded fit and qualify
    finite-level delivered geometry/contours, deterministic radius scaling and
    invalid dimensions. Preferred CLI sphere construction uses this radius;
    explicit raw cage construction and saved recipes retain exact behavior.
    Mutually exclusive nominal/cage radius options reject conflicts. The tutorial
    edition reuses these core primitives with qualified cages. Cylinder takes
    intended radius/height and Box takes its dimensions. Alignment and future
    tutorial CSG use evaluated world-space surfaces rather than cage bounds;
    recorded cage/evaluated/delivery memberships remain distinct domains.

31. The next private tutorial edition applies only the demonstrated back bisect
    to the evaluated jaw. Freeze the selected sparse primitive recipe, object
    placement, head/temple and previous bottom plane. Inspect the actual settled
    jaw operation separately from later sphere cuts; record estimated plane,
    retained side and source settings/uncertainty. Preserve survivor positions,
    remap named sets and explicitly complete old/new whole-cap selections after
    intersections create new IDs. Reconstruct top/bottom/back crease boundaries
    from actual cap-face incidence. Keep canonical geometry exact through
    level-zero normal delivery. Verify closed topology, orientation, halfspace,
    cap planes/normals, volume decrease, selection correspondence and actual GLB
    readback. Rebuild from maintained sources with declared budgets, preserve
    the parent edition, and show matching before/after source frames beside the
    full evaluated result. Later sphere cuts, sculpting and joining stay separate.

32. Continue with only the settled sphere-bottom bisect, keeping the upper head.
    Pin and reconstruct the jaw-back parent from maintained sources; keep its jaw,
    cages, placement and existing planes exact. Infer the horizontal plane from
    attributed settled source frames, separating transient wrong-side previews.
    Preserve old vertices/faces and named selections, explicitly capture the new
    bottom cap and recompute crease rims. Check disjoint temple/bottom caps,
    unchanged temple surface, closure, orientation, reduced volume, halfspace,
    sharp delivery normals and actual GLB buffers. Compare the held-out visible
    endpoint within declared annotation uncertainty; show source/result before
    and after without fitting either camera again. Later profile cuts and joining
    remain excluded. Private numerical and visual receipts are separate from the
    public core gate and user aesthetic approval.

33. Continue with the next single demonstrated Cylinder profile bisect in Bottom
    Orthographic, keeping its main body and the existing sphere exact. Infer the
    plane in that view's declared world basis; do not reuse side-view pixel axes.
    Pin and rebuild the sphere-bottom parent from maintained sources. Keep sparse
    cages, object placement and previous cut planes fixed. Preserve survivor
    geometry and old selections, explicitly complete truncated cap groups, name
    the new profile cap and recompute actual crease rims. Verify flat cap normals,
    shared top/bottom corners, source-edge intersections, manifold vertex links,
    positive reduced volume and GLB buffers. Show matched before/after tutorial
    frames with plane uncertainty and unfitted endpoint checks. Later sphere
    cuts, the opposite profile, symmetry and joining remain separate operations.
    Numerical checks do not establish exact source topology or aesthetic approval.

34. Continue with the separately demonstrated Quad Sphere profile cut, using the
    settled sphere line rather than the nearby jaw line. Pin and reconstruct the
    preceding jaw-profile edition. Keep jaw, cages, placement and old planes
    exact. Verify the new plane's relationships against actual old cap geometry;
    complete clipped temple membership and preserve the entire disjoint bottom
    cap. Explicitly name the new sphere-profile-cut and derive crease rims from
    cap-face incidence. Qualify shared temple/profile normals, retained surface
    cycles, new intersections and fill points, topology/volume and actual GLB
    data. Fit only the settled line before construction and reserve its endpoints
    for checks; show matched source/result before/after and distinguish any
    additional front confirmation or supplementary inspection camera. Preserve
    prior editions and controls; later cuts, symmetry and joining stay separate.

35. Continue the lesson's Symmetrize sequence on Cylinder then Quad Sphere,
    selecting the settled +X-to−X direction after the demonstrated wrong default.
    Retain typed logical mirror recipes without reflected position allocation
    until explicit validation/export. Preserve retained-side memberships and
    explicitly author any bilateral-purpose group completion in logical IDs;
    mirrored vertices never inherit sets automatically. Preserve sparse primitive
    cages and prior editions. Verify retained surfaces, reflected winding, shared
    seam uniqueness, logical/stored/materialized counts, recipe round trips,
    explicit cap groups, smooth seam normals and sharp cap normals, topology and
    GLB data. Show source/result before, jaw-only and complete symmetry states.
    Later loop cuts, shaping and joining remain separately qualified operations.

36. The whole selected course is a standalone native-Waxworks follow-along.
    Maintain an attributed observed chapter/lesson inventory and restartable
    progress ledger through sculpting, body/outfit, expression tests, retopology
    and bonus production work. Separate pages inventoried, media inspected,
    capabilities implemented, numerical/export checks and visual acceptance.
    Develop missing reusable operations through their own story/action contracts,
    preserving the Waxworks/Efficio boundary and user data. Use bounded local
    references and actual lesson comparisons; no bulk course/asset download,
    prebuilt actor substitution, hidden Blender dependency or unobserved shaping.
    Completion requires every selected lesson's intended deliverable and evidence;
    a green core suite or partial head blockout is not whole-course completion.

37. Maintain private-project humanoid-building notes in Waxworks terminology as the
    course proceeds. Describe shape intent, coordinate/index domains, explicit
    region correspondence, continuity and later deformation purposes. Preserve
    source-application commands in attributed reference notes and distinguish
    qualified capabilities from planned sculpting, anatomy and retopology. A
    future agent can locate the private guide from the modelling workflow without
    treating the current study as an accepted production character.

38. I can insert an explicit plane boundary while retaining both sides of a
    closed surface through the shared action and CLI. Old IDs/sets survive;
    source edges share newly appended intersections without automatic membership.
    The result has no internal cap, preserves represented area/volume within its
    declared tolerance, and remains closed. Through-vertex, tangent, missed and
    coplanar cases have explicit membership behavior. Unsupported input, resource
    limits and cancellation leave the source untouched. A private jaw study
    distinguishes this native surface split from the tutorial's sparse quad loop
    cut and verifies the resulting shaping boundary against the source.

39. I can supply captured per-vertex metre displacements through the action/CLI,
    with explicit regional selection. Unselected vectors must be zero, selection
    participants determine membership even at zero motion, and faces/IDs remain.
    Malformed vectors, overflow, collapsed triangles and bounded stops return no
    result and leave the original unchanged. A privately authored lower-jaw field
    uses this tool; its source correspondence and visual acceptance are separate.

40. Through one native captured binary-union action and JSON CLI, I join two
    closed outward solids without changing either source. I distinguish canonical
    topology from corner-normal delivery. Surviving named memberships follow
    source-face/vertex evidence, deleted members disappear, empty names remain,
    ambiguous name collisions fail unless explicitly namespaced, and generated
    vertices acquire membership only under an explicit capture name. Protected
    source IDs must survive or the operation rejects the conflict. The result
    reports shell volumes, face provenance, quality, bounded timings and sampled
    operation fidelity. Independent intersection/topology checks qualify the
    actual result; a missing dependency, unsupported attributes, invalid solid,
    contact ambiguity, limit, deadline or cancellation returns no selected mesh.
    Actual source shading crosses the union through corner normals, without
    flattening curved surfaces. The private head comparison stops at the settled
    union, before the next neck/sculpt operation. Economical simplification,
    arbitrary paint/UV transport and acting-rig acceptance remain separate.

41. I can continue the private tutorial with its separately created neck cylinder,
    using the demonstrated radial resolution and placement order. Keep the
    qualified head, its corner shading and named memberships fixed. Separate
    source settings from image-estimated normalized dimensions, use evaluated
    world coordinates, and disclose cap triangulation differences. Capture
    placement as a logical transform before explicitly allocating geometry.
    Preserve a head-only control and compare the settled neck in side and front
    views against attributed frames. This step does not join the neck, edit the
    head, or establish an acting rig. Private receipts establish the tutorial
    comparison; existing primitive/modifier tests establish reusable behavior.

42. I can author a cylinder with explicit polygon caps while preserving the old
    centre-fan default. Qualified simple strictly convex planar faces contain
    3..256 boundary vertices, with legacy triangle/quad rules unchanged. Capture
    a versioned boundary-only tessellation modifier without allocating delivery
    coordinates. Evaluating through the shared action/CLI returns independent
    triangle geometry and source-face correspondence with no additional vertices.
    Preserve named sets and authored IDs exactly. Invalid faces, unsupported
    operators, resource stops and cancellation leave the source untouched.
    Affine/selected edits requalify changed n-gons; unqualified bisect, split,
    symmetry, loop-cut and subdivision paths reject them explicitly.

43. I can migrate the private neck to64rim vertices,34authored faces and124delivery
    triangles through explicit old/new correspondence, retaining the flat cap
    surface and named memberships. The previous edition remains intact and the
    qualified head geometry/shading is exact. Show actual source/result views,
    decode export buffers and perform a source-only reconstruction.

44. I can follow the remainder of the current primitive-head lesson from observed
    jaw edits through surface-density preparation and the demonstrated sculpt
    operations. Each new native operation has bounded shared-action evidence,
    explicit named-set correspondence and source-preserving failure. Keep the
    neck separate where the source does, record source estimates and algorithm
    differences, and show actual matched before/after frames. Completion requires
    the final lesson deliverable and evidence, not just reviewing its media.

45. I can condition pathological short edges before the private sculpt replay
    through bounded endpoint collapse, with an explicit original-point tolerance,
    protected IDs and deterministic retention. Require manifold link conditions,
    local geometry and complete independent static intersection qualification.
    Remap surviving named memberships, remove deleted ones, preserve empty names
    and report ancestry separately. Compare actual quality, movement, volume and
    visible form before accepting cleanup; a count-limited qualified partial
    result is distinct from satisfying every possible short edge or failed work.
    A fuzzy nonshared near-parallel triangle rejection can be refined only by
    an exact certificate of clearance strictly greater than the unchanged
    tolerance. Qualify original separated, crossing, overlapping and touching
    pairs, strict threshold boundaries and cancellation. Failure to find a
    certificate retains rejection; it is not a complete distance computation.
    For exactly one or two shared canonical vertices, an exact zero-gap support
    plane may instead certify that any intersection is confined to that shared
    feature. Distinguish this from positive clearance; retain rejection of
    interior overlap, duplicate faces and coincident points with different IDs.
    I can restrict collapse through an explicit source-edge list in the mesh,
    application action and JSON CLI. Empty selects none; omitted preserves global
    cleanup. Reversed/duplicate existing pairs normalize; malformed/nonexistent
    edges fail atomically. A shorter unrequested neighbor is never substituted.
    If an earlier collapse deletes a target endpoint, that target is not moved
    to the survivor. Report each target outcome, including protected, too-long,
    invalid and count-limited targets, with the actual membership correspondence.

46. I can use a bounded native geometric fairing stroke when graph-neighbor
    smoothing is inadequate on uneven tessellation. Explicit fixed support,
    squared-metre step, sparse iteration limit and residual tolerance determine
    the operation. Verify obtuse-element positive definiteness, planar fixed
    boundary, rigid/scaled equivariance, protection, zero steps and atomic solver
    failure. Report raw proposal residuals separately from actual scalar strength,
    displacement limits/backtracking and visual/quality effects. Accept no new
    private head edition until its geometry and reference comparisons pass.

47. I can capture a polygon-normal modifier with explicit per-face smooth/flat
    state and existing sharp-edge pairs, evaluate through the shared injected
    action/CLI, and obtain corner-angle-weighted smooth fans or flat polygon
    normals without changing canonical geometry or named vertex sets. Preserve
    source-face/corner/fan correspondence and deterministic independent results.
    Malformed flags/edges, invalid polygons, undefined fans, limits and cooperative
    stops leave source state untouched; legacy normal defaults remain exact.

48. I can qualify normal behavior on unequal face areas, coplanar retessellation
    next to a bend, authored quad delivery diagonals, flat/smooth mixtures and
    explicit sharp fans. Retain sparse subdivision controls and evaluate finite
    subdivided polygons before generating delivery normals. Check closure/geometry,
    normal transforms, sets and actual GLB buffers; distinguish finite surface
    normals from exact limit normals or a recovered CSG/sculpt cage.

49. I can compare the fixed private head and neck under explicit normal policies
    against actual attributed tutorial frames. All positions, topology and named
    memberships remain exact; report source shading/camera uncertainty and useful
    normal changes separately from remaining geometric defects. No automatic sharp
    jaw rule, new sculpting or course advancement follows from numerical success.

50. I can make a private, reference-guided local correction to the tutorial jaw
    through the existing indexed-displacement action. Keep the source neck,
    topology, old named sets and outside-support vertices exact. Record authored
    feature correspondences, bounded movement, geometric-quality and independent
    intersection checks; compare held-out measurements and matched smooth views.
    The private study does not introduce a general fitting API or establish exact
    tutorial brush parity, visual acceptance or course advancement automatically.


51. Before tuning a character surface, I can measure a named, versioned reference
    operator on original small meshes and replay its numeric results through the
    shared surface action without requiring that application at test time. The
    first fixture set isolates Mesh Smooth's selected-point response with pinned
    neighbours on regular, uneven, sliver and ridge patches. Check strength and
    iteration response, exact protected vertices, topology, named memberships and
    source immutability. Record analytical invariants and sampling sensitivity.
    This narrow comparison does not establish sculpt-brush, whole-support,
    implicit-fairing or subdivision parity, or select a character smoothing knob.

52. I can refine only edges whose two endpoints are in an explicit input vertex
    selection, with eligibility propagated to generated midpoints. Incident
    partially unselected faces split conformingly; this is edge eligibility,
    not a promise of unchanged outside faces. Existing vertices/IDs/sets remain
    exact and generated membership is opt-in. Empty selection is identity and
    omitted selection preserves global behavior. Report eligible-region target
    completion separately from whole-mesh edge lengths, with atomic invalid
    selection, count/depth/cancellation failure. On a synthetic long-thin strip,
    reevaluating a known nonlinear deformation after refinement must converge to
    its analytic normal/height oracle while preserving fixed feature landmarks.
    Refining already-deformed triangles is a negative control. Real head patches
    and source-derived geometry remain private validation, not generic fixtures.

53. I can reproduce a tiny folded fan with pinned bank/corner landmarks, check a
    raw frozen-metric proposal against an independently assembled small FEM
    system, and test coherent chart orientation, displacement bounds and metric
    timestep scaling. Keep the guarded FairingStroke behavior unchanged. An
    explicit private authoring decision may bake a qualified raw proposal and
    apply it through indexed displacement only after local qualification, then
    run complete-surface static/transition/visual checks. Raw solver convergence
    and a response plateau do not establish reference likeness or automatic
    repair. Preserve failed smoothing and normal-only projection controls.

54. I can explicitly split a bounded collection of existing undirected triangle
    edges once through the shared action and CLI. Canonicalize duplicate/reversed
    pairs, allocate one midpoint per edge and conform all incident faces without
    extra closure points. Preserve original coordinates/IDs/sets and the original
    piecewise-linear surface, return complete face/edge ancestry, and capture new
    membership only under an explicit name. Empty input is identity; nonexistent,
    malformed, unsupported or over-budget inputs fail atomically. Check shared
    boundary, multi-edge face patterns and explicit stop behavior. This gives
    private error-directed sampling precise edge requests without claiming a
    general automatic remesher or character correction.

55. I can extract representative failed full-head descendants into compact private
    regression fixtures without changing the mesh or advancing the failed solve.
    Retain complete midpoint ancestry, original owner geometry, frozen field
    inputs, piecewise-linear offsets, selection rules and comparable ancestor
    measurements. Independently check field derivatives by polynomial branch,
    reconstruct coordinates/offsets and barycentric ownership, and separate input
    parameter conditioning from restricted surface deformation and normal
    uncertainty. A large angle with an unresolved tangent error is indeterminate,
    not an automatic geometry failure. Private fixtures reproduce offline without
    Blender or the complete head; synthetic diagnostic controls and preservation
    checks are distinct from a qualified head correction.

56. I can explicitly choose material correspondence or surface form as the goal
    of a mesh comparison. Typed measurements bind units, input/target hashes,
    domain, coverage, unmatched/excluded observations and producing receipts.
    Material residuals and local normal projections cannot substitute for both
    directed surface distances. Similarity remains separate from object validity,
    mapped orientation and canonical identity/named-set handling. Unknown required
    evidence remains incomplete; demonstrated violations fail with all missing
    evidence still reported. A remap option permits identity changes only with
    verified correspondence/provenance and named-set treatment. Assessment records
    its sampled/certified scope without computing a surface estimator or running
    a remesher. Existing callers retain their historical correspondence contract.


57. I can demonstrate a rounded geometric corner using an explicitly authored
    quad control strip, feature path and two ordered banks, then evaluate it
    through the existing subdivision action. Hard and rounded variants retain
    the same cage and named sets; protected controls stay exact. State the
    profile-width semantics and supported straight geometry. Compare finite
    levels and downstream triangulation without claiming arbitrary cage-topology
    invariance. This first private recipe is evidence for the authoring intention,
    not a general surface-path operator, sculpt remesher or accepted jaw repair.

58. I can start an alternative functional edit context from an existing polygon
    mesh, select named/indexed/box regions and retain the resolved selection across
    translation, explicit-pivot scaling/rotation and explicit named-set storage.
    Every operation returns an independent context; the source and earlier branches
    remain usable. Initial selection is all; empty selection is a fresh geometry
    no-op. A named selector resolves when selected, not after later set changes.
    Final materialization returns independent polygons. Existing mesh operations
    and their errors remain authoritative. No global UI state, action discovery,
    implicit median pivot, persistent command log or general topology remapping.
    A teacher-action inventory distinguishes observed gestures, inferred purpose,
    current support/substitution and unreviewed gaps across the course.
    A qualified closed-strip loop cut replaces selection with only its newly
    appended IDs, independently of prior selection and named-set union/removal.
    Subsequent transforms shape that loop; old coordinates/IDs/groups stay exact.
    Unsupported topology or budget stops leave all earlier contexts intact.
    The intended recipe should read like a concise modelling narration, with
    reference measurements and implementation details kept outside its main
    operation sequence. Readable names must describe actual qualified work;
    unsupported feature intentions remain explicit gaps.

59. I replay the primitive-head lesson from its qualified clean blockout using
    narration-readable intentions, explicit named selections and qualified native
    operations. Preserve the separate neck and existing named memberships, qualify
    protected join blending on small fixtures first and retain actual intermediate
    geometry/operation receipts. Compare actual attributed source frames beside
    native stages and matched inspection views. Stop unqualified geometry and keep
    substitutions, incomplete features and visual acceptance separate from replay
    execution. Old studies and actor controls/contact sources remain unchanged.

60. I can correct a modelling intention at the first demonstrated divergence,
    rather than compensating with later edits. Measure its target plane/profile
    and blend extent from the attributed reference before selecting controls.
    Isolate a clipped edit into small replayable geometry with its frozen proposal,
    active/protected vertices and limiting element; preserve guard semantics until
    a qualified correction exists. Keep neck geometry and named memberships or
    explicit verified correspondence, and show matched before/after flat, smooth
    and silhouette views. Propagate the narration, measurable outcome, invariant
    and checkpoint pattern to the modelling skill and private construction guide.
    A private regional fairing alternative must first qualify its complete chart
    and halo, including projected overlap and branch coverage, then demonstrate
    affine invariance, curved-form retention alongside corrugation reduction and
    protected genuine features on compact fixtures. Freeze its formulation and
    parameters before a bounded real-patch trial. Preserve canonical named sets,
    neck and the original section/view comparisons; numerical qualification does
    not imply recovered tutorial actions or an accepted head repair.
    A boundary-preserving regional intention declares exact incident-facet
    preservation or a bounded actual inside/outside facet relationship. The
    exact collar protects both incident facets against topology and displacement;
    the relationship policy fixes outside geometry and both face cycles, then
    independently checks the permitted dihedral change. Keep genuine feature
    edge/incident-facet protection explicit and distinct. Qualify
    flip-only and displacement-only seam fixtures before applying it to the
    character. Determine editable-support feasibility before solving; retain all
    original defect faces, use only a declared bounded expansion inside the
    qualified chart, and merge overlapping supports before solving. Check the
    collar's inner interface as well as the original perimeter so a seam cannot
    merely move inward. Accepted neighboring repairs and all named sets remain
    exact; insufficient domain is explicit rather than a reduced test population.
    When explicitly redesigning the regional construction, distinguish genuine
    protected landmarks and outer banks from artificial boundaries introduced by
    diagnostic extraction. Freeze the redesigned semantic domain before solving,
    retain every original diagnostic population and declare disconnected editable
    components accurately. A connected surface may contain separate editable
    lobes around a held prominence. Prove on small fixtures that releasing an
    artificial interior hold improves the shape without releasing a real feature.
    Keep the prior failed local experiments and their guards unchanged.
    A replacement surface may explicitly relinquish fidelity to old interior
    samples and be constructed from the retained banks by bounded minimum
    bending. Declare its zero-screening objective, assess rank/conditioning and
    verify feasibility/KKT without hidden regularization. Solver convergence is
    separate from angular, form, profile, transition and complete-solid acceptance.
    Explicit reference-guided profile goals retain their raw source values,
    calibration offsets and authored heights separately. Freeze sample locations
    and test feasibility before construction; do not clip or discard incompatible
    goals. Declare whether preserving an intentional sharp feature retains its
    curve and normal-fan partition or also its incident tissue orientations.
    A curve-only policy freezes the verified feature classification, retains
    nonfeature transition guards and reports changed intentional-edge angles.
    Small-fixture and numerical passes do not qualify a regional after-state;
    failed constructions remain local diagnostics with the selected mesh exact.
    A fine-first brush experiment explicitly refines a known source, authors the
    detailed result, then encodes and reconstructs that result. Separate unchanged
    preparation, acceptable authoring and faithful representation. Ordered
    midpoint ancestry may retain post-authoring original-index positions plus
    generated-point vector residuals; preserve the fine topology, exact old named
    memberships and protected coordinates. Verify independent fine-only detail,
    moved second-level parents, reconstruction error and derived normals. Reject
    mismatched ancestry, topology, identities, nonfinite data or budgets. This
    internal proof is not inverse subdivision, lossy compression, animation detail
    transport, an automatic pressure repair or accepted character geometry.
    A target-preserving accommodation experiment freezes the requested field,
    explicit core/aggregate response measurements, correction footprint and
    budgets before solving. Corrections are relative to the proposal: other
    brush-affected points keep their requested positions and genuinely protected
    points remain exact. Correction freedom fades at its boundary. Independently
    check target fidelity, cumulative motion, all touched faces and incident-edge
    transitions; qualified small fixtures precede any character retry. Retain
    infeasible or unsuccessful attempts without pressure reduction, support
    expansion or target changes. A local witness does not qualify an unchecked
    full proposal or a subsequent multi-dab path.
    An earlier-stroke audit distinguishes an inherited defect, a new delivered
    geometric artifact, an intended sharp feature and a reduced trial. Verify
    chronological input/output identities and exact native replay before blaming
    a stroke. Freeze the first demonstrated artifact's original proposal,
    protection, response measurements and complete correction halo; qualify the
    historical replay on compact regression fixtures before accommodation. Show
    matched input, original result and accommodated result, retaining unsuccessful
    attempts and later selected geometry. Historical findings alone do not
    authorize replacing the current character or replaying every later stroke.
    A fresh sculpt replay starts from the maintained primitive construction and
    re-executes the modelling intentions through the requested facial stage.
    It does not seed construction from a previously evaluated character or replay
    old corrective vertex displacements as new strokes. Qualify the explicitly
    selected delivery policy on small multi-stroke fixtures before using it;
    separate requested deformation, accommodation and any pressure reduction.
    Keep the existing selected scene unchanged and preserve the independently
    constructed neck and named selections or verified topology correspondence.
    Compare fixed cross-section planes at every modelling step, including input,
    requested and delivered geometry. Saved source states are exact-stage targets
    only where their temporal identity is established; otherwise label them as
    stage-separated guides. A stopped prefix is not a completed fresh head.
    An early broad-form correction verifies that the intention's starting state,
    effective brush coverage and positional holds suit that stage. A supplemental
    pass for a later surface is not an early-stage recipe. Isolate a protection
    ablation from the revised coverage branch, start both from the same qualified
    input and retain the quality policy. Preserve memberships separately from
    positional holds. Require improved broad form before downstream feature replay.
    Resource qualification may explicitly raise the internal unknown-point
    allowance above its unchanged 300-point default, up to 768. Retain the
    2048-point/triangle context bounds, exact equation counts and a conservative
    512MiB working-storage estimate before matrix allocation. Verify that
    allocation admission does not alter targets, derivatives or constraints;
    retain the failed lower-budget trial and measured process memory separately.
    A bounded private intention controller can stop dabbing at a frozen measured
    limit. Check complete bilateral passes, all regional targets and independent
    preservation guards. Distinguish target reached, stalled, budget exhausted
    and rejected. Do not promote a partial pass or treat stopped execution as
    success. Reuse action admission receipts; do not repeat expensive validation
    just to decide whether another pass is worthwhile. Generic/public API
    exposure remains separate from this production pilot.
    A preparation repair isolates inherited creases, collapse amplification,
    connectivity-dependent brush response and shading in separate small cases.
    Retain authored planar-face ancestry when simplification changes its support;
    bounded plane restoration may be lifted through verified midpoint ancestry
    while preserving existing point IDs and named memberships. Qualify the exact
    collapse case and a controlled fan/connectivity comparison before head use.
    Coplanar flips preserve the represented surface only with verified convex
    coverage; noncoplanar seam changes need their own explicit form assessment.

61. I can execute a recorded bounded path of Smooth or local-plane Scrape dabs
    through the same injected action and CLI. Dabs recompute support/plane on the
    current surface; their order is observable. Protect explicit IDs and preserve
    existing named sets, immutable branches and legacy stroke recipes. Verify
    tilted planes, uneven planar delivery, continuous angular influence and
    later-dab failure/cancellation on original small meshes. One cumulative budget
    covers the whole path. Native smoothing, centroid plane sampling and fixed
    topology remain explicit limitations; source brush parity is separate.
    Normal-dependent influence can explicitly choose triangle-corner angle
    estimation while retaining legacy area estimation by default. A controlled
    coplanar diagonal change must preserve that angle-normal contribution and
    its fixed-plane point response; this does not certify arbitrary retessellation
    invariance of smoothing, sampled planes or delivered surface geometry.
    An opt-in mean-value Smooth stencil can keep a valid irregular planar
    interior one-ring stationary while rounding its nonplanar bank. Separate
    cap-normal motion from tangential drift, capture the first artifact-producing
    raw substep with complete neighbour context, and qualify the correction on
    original cap/bank and thin-ring fixtures before replay. Retain uniform
    averaging as the unchanged default. Keep stencil choice independent of
    strength scheduling; the alternative is a native combination, not an
    extension of the measured vendor-response qualification. Verify positive
    normalized weights, rigid/scale equivariance, meaningful bank rounding,
    protection, actual set continuity and explicit rejection of undefined rings.
    Geometric guards and whole-object visual review remain independent.

    An explicit fixed-plane Scrape brush can reuse one caller-declared metric
    plane across a sampled path. Every dab retains that plane while recomputing
    current support; centres, radii and strengths do not resample its target.
    The plane normal defines positive-side removal and facing influence. Reject
    conflicting optional dab orientations, preserve atomic failure/cancellation
    and serialize the plane with the recipe. Qualify planar fixed points,
    protrusion removal without filling or overshoot, equivalence to explicit
    strokes, coordinate covariance and immutable inputs through the shared action
    and CLI. Region selection and plane authorship remain explicit intentions;
    finite coverage does not guarantee complete planarity or smooth attachment.
    Local sampled-plane Scrape and legacy recipe identities stay unchanged.
    An explicit vertex-sampled Area Scrape variant can use separate normal and
    centre radii, view-facing samples, sampled-plane footprint, squared UI
    strength with declared overlap, and a sampled falloff. Original-gesture
    sampling and current-surface accumulation are explicit path choices. One dab
    is one active update, without implicit cursor events. Qualify original and
    held-out measured fixtures, immutable replay, protection and set continuity;
    retain legacy defaults and report raw versus guarded delivery separately.

62. I can qualify sculpt refinement on a small original joined-mass fixture before
    editing the head. Record the measured reference sculpt operator/version,
    exact mesh, brush, footprint, samples and achieved displacement; distinguish
    sculpt Smooth from Edit Mode smoothing and unrecovered tutorial response.
    Compare crease reduction, protected silhouette/landmarks and density effects
    separately from numerical parity. Isolate nonlocal crossings into small
    fixtures and qualify bounded endpoint rejection/backtracking with frozen
    proposals and separated/contacting controls. Do not imply swept-path safety
    or select a head replacement from small-fixture or mechanical passes alone.

63. I can explicitly select a scheduled Laplacian Smooth response through the
    existing stroke, brush path, action and CLI. It uses a squared-strength budget
    of up to four weighted Jacobi substeps with spatial influence recalculated
    from current positions. Legacy fixed-weight Jacobi and recipe identities stay
    unchanged. Record the schedule, participant union and safeguards. Qualify
    measured fixed-topology regular/uneven/density/diagonal and short-path cases;
    keep unsupported normals, boundary modes, adaptive topology, historical parity,
    nonlocal safety and head visual acceptance explicit.

64. I can execute an explicitly oriented native Crease brush along a recorded
    sampled path through the existing action and CLI. Its plane uses the dab
    centre and supplied outward normal; inset and tangential pinch retain the
    existing stroke semantics. Qualify zero/nonzero pinch, moving footprints,
    overlap across two passes, preservation and atomic failure. Before a head
    trial, measure the resulting valley extent, depth, width and endpoint fade
    on regular and uneven rounded fixtures. Keep source landmarks distinct from
    native surface attachment and predicted overlap distinct from achieved depth.
    An inset-only valley does not establish vendor Crease equivalence or replace
    the broader mass shaping that precedes the instructor's final crease work.

65. I can apply an explicit incremental native falloff hook through the shared
    sculpt action and CLI. Its current centre, drag vector, radius, transverse
    contraction/expansion and optional immutable radial sample curve are explicit.
    Qualify neutral, contraction, expansion, zero drag, covariance, successive
    current-state updates, curve convergence, protection, replay and safeguards.
    Keep reference brush identification, numeric response and recovered teacher
    gestures distinct. A missing drag or unsupported operation blocks the
    dependent tutorial replay rather than silently substituting a different tool.

66. I can use an explicitly framed Clay Strips stroke through the existing sculpt
    action and CLI, with its plane centre, normal, tangent, signed offset, gain,
    inversion and nominal half-width recorded. Its rounded-square brush head
    remains the default; an optional Gaussian head declares its width and finite,
    continuous tail beyond the nominal radius. Head influence and normal-depth
    response remain separate. Qualify every prefix against original measured
    fixtures and a fresh held-out grid, with fixed tolerances, protected IDs,
    serialization, bounds and legacy-stroke regression. Screen/plane sampling,
    historical vendor parity, adaptive topology and tutorial likeness remain
    separately qualified private work.

## CSG implementation status

MESH-23–24 and criteria24–25 record the user's revised architectural condition.
Criterion40 implements the captured binary-union subset through a supervised
local kernel and shared action/CLI. Cavity inputs, difference/intersection,
general paint/UV transport and economical simplification remain unqualified.
See docs/adr/2026-12-27-native-binary-mesh-union.md. Independent solid/lineage/
normal/export fixtures establish runtime evidence; documentation checks alone
establish contract consistency only.

67. As Harlan, I can capture one open triangle/quad disk as an inward shell,
    supply unit offset directions and metric thickness, inspect logical counts,
    then explicitly evaluate it through AssetActions. The outer geometry and old
    sets remain exact; inner IDs are appended and named only when requested.
    Planar and spherical cases close with outward rims, while malformed fields,
    unsupported topology, collapse, intersections and exhausted budgets fail
    without mutating inputs. tests/test_mesh_inward_shell.py qualifies MESH-39;
    tutorial eye placement and likeness remain private visual evidence.

## Implementation and evidence

Implementation: `UVSphere`/`Cylinder`, `waxworks.mesh.Mesh` functional methods,
typed `MeshTransform`, `MeshBatchService` with an injected kernel, and
`AssetActions.mesh/transform_meshes`. CLI adapters expose mesh-sphere,
mesh-cylinder and transform-meshes. Evidence: tests/test_mesh_primitives.py,
tests/test_mesh_transform.py, tests/test_mesh_batch.py and
tests/test_primitive_modelling_acceptance.py; the executable documentation example
and scripts/benchmark_mesh_transforms.py provide replayable demonstrations.
Explicit VertexIndices/VertexBox selectors, selected_vertices and pivoted region
edits extend the same eager and batch paths. Evidence also includes
tests/test_mesh_selection.py and the region_edit.py example. Actual gate results
remain in build receipts. Full tutorial, general topology editing/subdivision, GPU
geometry execution and production integration stay open.

Named-set evidence: tests/test_named_vertex_sets.py and the action/CLI walk in
tests/test_primitive_modelling_acceptance.py. The executable region-edit example
now preserves its bottom selection by name and captures the edited vertices.
General loop tools, subdivision, welding, soft selection and shading domains remain open.

Criteria 13–14 are the current loop-cut increment; actual execution and visual
results are recorded in build/loop-cut-receipt.json. The first
slice is a closed planar quad strip, not general loop-tool or subdivision parity.

Criteria15–17 qualify the reusable bisect/modifier infrastructure. The first
head scene was explicitly discarded by the user, including its source and
rendered copies. Its reconstruction paths and scene-specific acceptance are
removed. Current reset evidence belongs in build/tutorial-restart-receipt.json;
tutorial fidelity must be demonstrated afresh rather than inferred from tool tests.

67. I can execute an explicit ordered sequence of projected triangle-edge flips
    through the mesh method, shared application action and JSON CLI. Existing
    source positions, IDs, counts and named sets stay exact; two deterministic
    face slots change per step with honest composed two-parent lineage. Inserted
    diagonals may be requested later. Protect selected edges and fixed faces;
    reject malformed, nonconvex, missing, duplicate-diagonal or exhausted work
    atomically. Require closed oriented solid input/output and a supplied metric
    plane for local quad qualification, not a global height chart. Validate
    injected results against the exact captured sequence. Small closed fixtures
    prove mechanics; private patch conditioning and visual repair remain separate.
