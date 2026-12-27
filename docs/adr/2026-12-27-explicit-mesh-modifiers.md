# Explicit logical mesh modifiers and evaluated topology boundaries

Status: accepted design; delivery evidence is recorded separately.
Requirements: MESH-16–17, DEV-05, DEV-10, DOC-02–04.
Story: modeller_builds_primitive_blockout, persona harlan_jessop.

The tutorial needs plane clipping and symmetry on fresh primitive geometry. The
user also requested virtual mirrored vertices, explicit logical versus allocated
API terminology, and modifier operations wherever compatible. Astra reviewed
the design before implementation; the primary retains ownership and validation.

`PolygonMesh.symmetry_modifier()` returns an immutable `MirroredMesh` owning a
captured retained half, plane, seam map and deterministic logical IDs. It defers
reflected positions. `transform_modifier()` returns an immutable `AffineMesh`
with ordered composed full-mesh matrices. It preserves logical topology and
keeps transforms after reflection in their original order. Nonuniform affine
transformation does not replace reflection with a moved Euclidean plane.

Logical counts/sets are explicit. There is no disguised mutable `vertices`
property on deferred values. `materialize()` allocates a fresh `PolygonMesh`;
`triangulated()` is explicit delivery allocation. Existing eager operations keep
their contract. Selected editing, bisect, loop cutting and deletion require
explicit concrete geometry in this increment. Their topology can genuinely
change; a later deferred contract needs its own count/selection semantics.

Bisect captures and classifies once, shares edge intersections and supports an
optional single convex cap preserving collinear boundary IDs. Symmetry consumes
the private uncapped half plan, removes plane-only faces, reverses reflected
winding and reuses seam IDs. New vertices gain no inherited memberships. Source
groups remap and empty named groups survive. Geometry and metadata idempotence
are distinct when a mirror side is discarded and regenerated.

Budgets apply to full logical expansion and metadata before allocation, then to
materialization/validation. Temporary topology validation may expand connectivity;
retained-coordinate counts are not byte or speed claims. Versioned recipes own
their source and revalidate topology/seam rather than trust cached flags. There
is no global cache, arbitrary modifier graph, device handle or provider registry.

Rejected alternatives: lazy mutable vertex lists; silently changing established
eager methods; allocating reflected positions when only logical queries are
needed; automatic bilateral set propagation; general Boolean repair; a universal
modifier graph before supported operation contracts are established.

Validation uses direct topology/volume checks, logical allocation guards, source
ownership, recipe/CLI round trips, eager affine comparisons and fresh matched
views. General subdivision, GPU execution, finished anatomy, actor integration
and proof against all surface self-intersections remain outside this increment.
