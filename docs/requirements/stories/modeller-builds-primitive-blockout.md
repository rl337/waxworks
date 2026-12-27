# Modeller builds a primitive blockout

- ID: `modeller_builds_primitive_blockout`
- Persona: `harlan_jessop`
- Requirements: MESH-01, MESH-02, MESH-04, MESH-05, MESH-06, MESH-07, MESH-08,
  MESH-10, MESH-11, MESH-12, MESH-13, MESH-14, MESH-15, MESH-16, MESH-17, MESH-18, MESH-19, MESH-20, MESH-21, MESH-22, DEV-05, DEV-10, DOC-02, DOC-03, DOC-04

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
