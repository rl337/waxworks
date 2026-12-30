Functional mesh modelling
=========================

``MeshObject`` is a recipe that generates one or more parts at a chosen
resolution. ``Mesh`` holds evaluated static geometry and offers the operations
currently available on it. Use :class:`waxworks.mesh.Mesh` as the discovery point.
Methods return independent geometry; legacy builders may still mutate their
input lists. The operations themselves leave those inputs unchanged.

Construct, then edit
--------------------

.. doctest::

   >>> from waxworks.actions import AssetActions
   >>> from waxworks.di import build_injector
   >>> from waxworks.models import UVSphere, Cylinder
   >>> from waxworks.mesh import Mesh, MeshTransform
   >>> actions = build_injector().inject(AssetActions)
   >>> sphere, = actions.mesh(UVSphere(radius_m=.12), segments=24)
   >>> shaped = sphere.scaled((1, 2, .5)).rotated((0, 0, 10)).translated((.15, 0, .2))
   >>> round(max(v[2] for v in shaped.vertices), 2)
   0.26
   >>> max(v[2] for v in sphere.vertices)
   0.12
   >>> [method for method in ('translated', 'rotated', 'scaled', 'transformed') if hasattr(Mesh, method)]
   ['translated', 'rotated', 'scaled', 'transformed']

The unpacking asserts that this primitive produces one part; do not silently
discard other parts of a multi-part recipe. Coordinates are metres, right-handed
Z up. Sphere topology has welded poles and a welded longitude seam. The name
``UVSphere`` describes its latitude/longitude topology; no texture UV coordinates
are supplied. Cylinders are capped and centered on the Z axis.

Transforms default to the coordinate origin; explicit pivots are described below. A ``MeshTransform`` applies local
XYZ scale, then right-handed rotations about fixed X, Y and Z axes in that order,
then world translation. A chain executes eagerly in its written order. Rotating
an already translated mesh rotates its position about the origin. Negative scale
reflects the geometry and reverses triangle winding when needed. Singular,
nonfinite, collapsed or overflowing geometry fails explicitly. Static operations
do not transform skin weights, skeletons or undeclared richer attributes.

CLI construction uses the same action::

   waxworks assets mesh-sphere --radius-m .12 --segments 24 --scale 1 2 .5 --translate-m .15 0 .2
   waxworks assets mesh-cylinder --radius-m .075 --height-m .18 --segments 24

.. _separate-overlapping-primitives:

Independent primitive parts
---------------------------

Primitive actions return independent parts. Test construction, transforms and
export with isolated geometry; these examples are infrastructure evidence.
The rejected tutorial head scene and its reconstruction scripts have been deleted
at the user's instruction. Documentation builds do not recreate that scene.
The fresh follow-along belongs to its private production study and must follow
demonstrated tutorial states with timestamped source/result comparisons.

Bulk execution and GPU preparation
----------------------------------

Large workloads use one batch action. It snapshots each shared source once per
request and sends geometry plus compiled per-instance transforms to an injected
kernel. Mesh methods do not locate Config or select a GPU. The current kernel is
the binary64 CPU reference. A GPU renderer does not imply a GPU geometry kernel.

.. doctest::

   >>> from waxworks.mesh import MeshInstance, MeshBatchBudget
   >>> result = actions.transform_meshes(
   ...     [sphere],
   ...     [MeshInstance(0), MeshInstance(0, MeshTransform(translation_m=(.3, 0, 0)))],
   ...     budget=MeshBatchBudget(max_seconds=10))
   >>> result.source_count, result.instance_count
   (1, 2)
   >>> result.capabilities.backend, result.capabilities.precision, result.capabilities.gpu_execution
   ('python', 'binary64', False)
   >>> result.meshes[0].vertices == sphere.vertices
   True

The service owns capture, validation, matrix preparation and independent output
allocation. It checks geometry/work limits, cooperative deadlines and cancellation, returning
no partial successful batch. Source mutation during capture is unsupported. It
keeps no indefinite source-validation cache. The service cannot preempt a blocking
native kernel; it rejects late results. Kernels receive row-major 3x4 matrices
applied to column vectors ``(x,y,z,1)`` in metres; there is no implicit millimetre
conversion. Override ``WaxworksConfig.get_mesh_transform_kernel_class`` to supply
a qualified implementation. Backend failures propagate without fallback.

For the CLI, write a JSON object with ``sources`` (``Mesh.to_dict()`` values) and
``instances`` (``source_index`` plus optional ``transform``). Then run::

   waxworks assets transform-meshes --input batch.json --max-seconds 30

Result JSON contains meshes, actual backend/precision, counts and service stage
timings. Input JSON parsing and final JSON encoding are outside that service wall
budget. The input file is bounded to 64 MiB. The script below measures encoding
separately, along with repeated-source and distinct-source cases::

   python scripts/benchmark_mesh_transforms.py

Packing, upload, readback and residency require a future GPU implementation;
no GPU speedup is claimed. Returned mutable meshes still require allocation and
validation even if their arithmetic later moves to a GPU. Extrusion, sculpting, remeshing, polygon cages and subdivision remain separate
capabilities to build as the tutorial reaches them. No unavailable method stubs
are exposed as working tools.

Select vertices and reshape a region
------------------------------------

Pass a typed selector to the same eager mesh methods. ``None`` selects all;
``VertexIndices(())`` selects none. Indices are sorted and deduplicated, and
booleans/negative/out-of-range IDs fail. An inclusive ``VertexBox`` uses evaluated
XYZ metre coordinates before the operation. Zero-width boxes can select a ring
or plane. Each operation captures and validates its own source, then resolves
selection against that same snapshot.

.. doctest::

   >>> from waxworks.mesh import VertexBox, VertexIndices
   >>> jaw, = actions.mesh(Cylinder(.075, .18), segments=24)
   >>> bottom = jaw.selected_vertices(VertexBox((-.1, -.1, -.09), (.1, .1, -.09)))
   >>> len(bottom.indices)
   25
   >>> tapered = jaw.scaled((.55, .7, 1), vertices=bottom, pivot_m=(0, 0, -.09))
   >>> round(max(abs(v[0]) for v in tapered.vertices if v[2] == -.09), 5)
   0.04125
   >>> all(jaw.vertices[i] == tapered.vertices[i] for i in range(len(jaw.vertices)) if i not in bottom.indices)
   True
   >>> tapered.triangles == jaw.triangles
   True

``pivot_m`` is in the evaluated mesh's coordinate frame; its default is the
origin. Scale, then fixed X/Y/Z rotation act about that pivot, then translation
is applied. ``transformed(MeshTransform(...), vertices=..., pivot_m=...)`` combines
those operations. ``translated`` accepts ``vertices``; ``rotated`` and ``scaled``
also accept ``pivot_m``. No center or centroid is inferred.

``selected_vertices`` returns immutable IDs, not captured geometry or an editing
session. They retain membership by array position through these topology-preserving
transforms. Supply them again for each selected edit. Applying the same box to a
changed mesh resolves it again and may select different vertices. Applying saved
IDs to a different mesh only checks range, not semantic correspondence. No future
topology-change tracking is implied.

All unselected coordinates remain exact, including the sign of zero. Every result
has fresh geometry containers. Empty selection returns a fresh unchanged mesh
after normal parameter validation. An odd-reflection transform on a proper subset
is rejected; a selector resolving to all vertices uses the usual winding reversal.
All output faces, including those spanning the region boundary, are checked for
collapse. These checks do not establish freedom from folds, self-intersection or
poor surface shape.

The original comparison below starts from a new cylinder, tapers only its bottom
ring and leaves the top unchanged. It reads no actor geometry or teaching media.
Running it produces matched front/oblique/side before/after views, JSON and GLBs
under ``build/examples/region-edit`` using the explicit CPU renderer.

:download:`Download the original region-edit example <examples/region_edit.py>`.

.. doctest::

   >>> import runpy
   >>> region_example = runpy.run_path('docs/sphinx/examples/region_edit.py')
   >>> before, after, ids = region_example['build_study'](actions)
   >>> len(before.triangles), len(after.triangles), len(ids.indices)
   (96, 96, 25)

The same selectors cross the batch action as explicit component data. Kernels
receive canonical vertex IDs, never Python predicates. Repeated immutable masks
are shared within a request, and the total stored IDs are bounded by its output
vertex limit. Selection preparation is included in the preparation timing.
A backend must declare ``selected vertex transforms`` support; legacy static-only
kernels are rejected before execution. The service verifies unselected output
coordinates rather than trusting that declaration.

.. doctest::

   >>> selected_result = actions.transform_meshes([jaw], [MeshInstance(
   ...     0, MeshTransform(scale=(.55, .7, 1)), vertices=bottom, pivot_m=(0, 0, -.09))])
   >>> selected_result.meshes[0].to_dict() == tapered.to_dict()
   True

CLI instance objects accept ``pivot_m`` and ``vertices``. A selector is either
``null`` (all), ``{"indices": [0, 2]}`` (empty array means none), or
``{"minimum_m": [-.1, -.1, -.09], "maximum_m": [.1, .1, -.09]}``.
These native tools implement hard vertex selection and affine region transforms;
soft selection, cuts, topology editing and interactive editor behavior remain open.

Named sets and repeatable edits
-------------------------------

Mesh-owned named sets preserve regions through supported edits. Construction
copies the mapping and normalizes members to immutable ``VertexIndices``. Up to
1024 sets, 128 nonblank characters per name and 1,000,000 total memberships are
supported per mesh. Legacy geometry lists remain mutable; direct vertex deletion
or reordering bypasses the supported correspondence rules. Directly replacing a
mapping value with a raw list is rejected at capture; use the functional methods.

.. doctest::

   >>> from waxworks.mesh import VertexSet
   >>> named = jaw.with_vertex_set('bottom', bottom)
   >>> named.vertex_set_names()
   ('bottom',)
   >>> named.vertex_set('bottom') == bottom
   True
   >>> shaped = named.scaled((.55, .7, 1), vertices=VertexSet('bottom'),
   ...     pivot_m=(0, 0, -.09), vertex_set_name='edited')
   >>> shaped.vertex_set('edited') == bottom
   True
   >>> named.vertex_set_names()
   ('bottom',)

``VertexSet('bottom')`` resolves the current membership from the operation's
snapshot. ``mesh.vertex_set('bottom')`` retrieves fixed IDs for reuse or set
algebra. Neither establishes correspondence with another mesh. Unknown source
names fail. The available names are returned in sorted order.

``with_vertex_set(name, selector)`` and optional operation capture accumulate by
union when the destination already exists. ``membership='remove'`` subtracts
participating vertices. A supplied missing name starts empty and is retained,
even after a removal. Omission creates no set. Identity edits and vertices that
stay at a pivot still participate. Selection resolves before destination updates,
so an operation can select and remove membership from the same set safely.

.. doctest::

   >>> a, b = VertexIndices((1, 3)), VertexIndices((3, 4))
   >>> (a | b).indices, (a & b).indices, (a - b).indices, (a ^ b).indices
   ((1, 3, 4), (3,), (1,), (1, 4))
   >>> a.union(b) == a | b
   True
   >>> a.intersection(b) == a & b
   True
   >>> a.difference(b) == a - b
   True
   >>> a.symmetric_difference(b) == a ^ b
   True
   >>> cleared = shaped.translated((0, 0, 0), vertices=VertexSet('edited'),
   ...     vertex_set_name='edited', membership='remove')
   >>> cleared.vertex_set('edited').indices
   ()
   >>> cleared.vertex_set('bottom') == bottom
   True

Set algebra returns transient memberships until explicitly named. It preserves
both operands and bounds the result during the merge. There is no unary
complement: an index set has no mesh universe. Inversion of membership does not
invert the geometry selection or establish a persistent complement group.
Naming a new primitive is supported by the existing shared action; the recipe's
``mesh`` method remains unchanged:

.. doctest::

   >>> generated, = actions.mesh(Cylinder(), 12, vertex_set_name='created')
   >>> len(generated.vertex_set('created').indices)
   26
   >>> plain, = actions.mesh(Cylinder(), 12)
   >>> plain.vertex_set_names()
   ()

Batch instances accept ``VertexSet``, ``vertex_set_name`` and ``membership``.
Names and membership changes stay on the host; kernels receive captured geometry
and canonical selected IDs. ``MeshBatchBudget.max_vertex_set_memberships`` bounds
unique captured inputs plus every output after membership updates. Its default
and ceiling are 1,000,000. ``max_vertex_sets`` similarly bounds set entries,
including empty sets, with default and ceiling 16,384. Budgets fail before kernel
execution when output metadata would exceed them. Results expose input/output
membership counts. No GPU execution is implied by this data boundary.

.. doctest::

   >>> tracked = actions.transform_meshes([named], [MeshInstance(0,
   ...     vertices=VertexSet('bottom'), vertex_set_name='edited')])
   >>> tracked.meshes[0].vertex_set('edited') == bottom
   True
   >>> tracked.input_vertex_set_memberships, tracked.output_vertex_set_memberships
   (25, 50)
   >>> import json
   >>> restored = Mesh(**json.loads(json.dumps(shaped.to_dict())))
   >>> restored.vertex_set('bottom') == bottom
   True

Mesh JSON includes an optional ``vertex_sets`` mapping of names to integer arrays;
empty mappings are omitted for compatibility. Existing CLI instance selectors
accept ``{"name": "bottom"}``, with optional ``vertex_set_name`` and ``membership``.
Primitive commands also accept ``--vertex-set-name`` and ``--membership``::

   waxworks assets mesh-cylinder --segments 24 --vertex-set-name created
   waxworks assets transform-meshes --input named.json --max-set-memberships 1000000 --max-vertex-sets 16384

GLB output preserves sets in each mesh's ``extras.waxworks_vertex_sets``. IDs index
that mesh's single primitive POSITION accessor; each source member maps to all
copies after UV vertex splitting. Geometry, UV correspondence and metadata use
one snapshot. These are Waxworks extras, requiring explicit support in external
editors. OBJ emits a fixed comment reporting membership omission; retain JSON
for source membership. These sets are hard selections. Float influences, colour,
face materials and face-corner shading remain separate domains.

Delete vertices with explicit correspondence
--------------------------------------------

``deleted_vertices(selector)`` removes selected vertices and all incident triangles.
Survivors and remaining faces retain order and winding. Isolated surviving vertices
remain, every set is remapped, and empty named sets stay present. The operation
performs no hole filling or orphan cleanup. Input is bounded to 1M vertices and
2M triangles. Removing every valid face fails the nonempty mesh contract.

.. doctest::

   >>> patch = Mesh('patch', 'clay',
   ...     [(0,0,0), (1,0,0), (0,1,0), (1,1,0), (2,1,0)],
   ...     [(0,1,2), (0,3,4)], {'g': [1,4], 'h': [0,3]})
   >>> cut = actions.delete_mesh_vertices(patch, VertexIndices((1,)), vertex_set_name='deleted')
   >>> cut.triangles
   [(0, 2, 3)]
   >>> cut.vertex_set('g').indices, cut.vertex_set('h').indices
   ((3,), (0, 2))
   >>> cut.vertex_set('deleted').indices
   ()
   >>> len(patch.vertices), len(cut.vertices)
   (5, 4)

Pure deletion has no affected output IDs to capture. Its destination therefore
preserves existing remapped members or creates an explicit empty set. It cannot
store a history of deleted vertices. Geometry and metadata return together, with
no source mutation or partial result on failure. Deletion may open a surface;
finite noncollapsed triangles do not establish watertightness or deformation quality.

The CLI uses the same action, accepting a bounded JSON request containing
``source`` (Mesh JSON), ``vertices`` (indices/box/name or null), optional
``vertex_set_name`` and ``membership``::

   waxworks assets delete-mesh-vertices --input delete.json

Loop cutting, subdivision and welding need their own topology-correspondence
contracts before adoption. The implemented deletion establishes remapping for
that one operation without claiming those later tutorial tools.

Explicit polygons and closed loop cuts
--------------------------------------

``PolygonMesh`` stores authoritative triangle/quad cycles and qualified convex
planar n-gons. It is distinct
from the evaluated triangle ``Mesh`` used for rendering and export. A loop cut
uses those quad connections; Waxworks never guesses them from delivery triangles.
``Cylinder.control_mesh`` constructs fresh editable geometry from dimensions;
the existing ``Cylinder.mesh`` delivery path remains unchanged.

.. doctest::

   >>> from waxworks.mesh import PolygonMesh, LoopCutBudget
   >>> cage = Cylinder(.075, .18).control_mesh(24).with_vertex_set('original')
   >>> len(cage.vertices), len(cage.faces), len(cage.triangulated().triangles)
   (50, 72, 96)
   >>> lower = next(i for i,p in enumerate(cage.vertices) if p == (.075, 0, -.09))
   >>> upper = next(i for i,p in enumerate(cage.vertices) if p == (.075, 0, .09))
   >>> cut = actions.loop_cut_mesh(cage, (lower, upper), fraction=.5, vertex_set_name='jaw_loop')
   >>> len(cut.vertices), len(cut.faces), len(cut.triangulated().triangles)
   (74, 96, 144)
   >>> cut.vertices[:50] == cage.vertices
   True
   >>> cut.vertex_set('original').indices == tuple(range(50))
   True
   >>> cut.vertex_set('jaw_loop').indices == tuple(range(50, 74))
   True
   >>> shaped = cut.scaled((.8, .8, 1), vertices=VertexSet('jaw_loop'))
   >>> shaped.vertices[:50] == cage.vertices
   True
   >>> restored_cage = PolygonMesh(**json.loads(json.dumps(cut.to_dict())))
   >>> restored_cage.to_dict() == cut.to_dict()
   True

``seed_edge=(a,b)`` is directed. Fraction f in (0,1) puts the new point at
``(1-f)*a + f*b`` on that edge, then transports corresponding endpoints around
the strip. Reversing the seed and using ``1-f`` yields the same cut geometry.
New vertices append in sorted undirected-edge order. Original indices and
memberships stay exact. Each crossed edge gets one shared point used by both
incident cut faces, including the closing seam. New points join a set only under
an explicit destination. An existing destination unions them; removal subtracts
new IDs, normally leaving old membership unchanged. A missing removal destination
becomes an explicit empty set. An unnamed cut creates no set.

The initial operation supports one closed, unbranched strip through simple,
strictly convex, planar quads. Planarity tolerance is
``max(1e-12 metres, span * 1e-9)``, where span is the largest component displacement
from the first corner. Traversed nonplanar/concave quads, triangle termination,
boundaries, nonmanifold or inconsistent winding, repeated faces and twisted
closure fail explicitly. All incident faces of every split edge must participate.
A later edit can make a previously eligible strip ineligible for another cut.
General open strips, sliding modes, smoothing and subdivision remain separate.

Outside the cut, nonplanar quads have an explicit piecewise-planar interpretation:
fan triangles anchored at v0, using diagonal v0-v2. Full reflection reverses the
cycle while keeping that anchor and diagonal. Polygon transforms and set methods
follow the existing functional contract and preserve authoritative cycles.
Source mutation during capture is unsupported; changes after capture cannot
change that operation. Valid incidence and supported faces do not establish
freedom from self-intersections or globally outward orientation.

``LoopCutBudget`` bounds input and output independently, and its wall deadline
includes capture, incidence, traversal, generation and output validation. Default
limits are 10 seconds, 100,000 vertices, 100,000 faces, 200,000 delivery triangles
and 1,000,000 memberships. Ceilings are 300 seconds, 1M vertices, 1M faces, 2M
triangles and 1M memberships. Three/four-corner records bound incidence storage;
1024 sets and 128 characters per name remain the per-mesh limits. Output counts
and membership growth are checked before generation. Cancellation/deadlines are
cooperative and raise ``LoopCutStopped`` without a partial result. Execution is CPU.

The CLI uses the same action. Request JSON contains ``source`` (polygon JSON
with ``faces``), ``seed_edge`` and optional ``fraction``, ``vertex_set_name`` and
``membership``. Parsing/encoding are outside the cut's execution budget; input is
limited to64MiB::

   waxworks assets loop-cut --input cut.json --max-seconds 10 --max-vertices 100000 --max-faces 100000

The downloadable original study starts from a new cylinder, inserts and names a
ring, then shapes it. It writes polygon JSON, delivered GLBs, matched native CPU
views and an original SVG of control edges. The diagram distinguishes control
edges from delivery triangulation diagonals. Teaching references are credited in
the project capability ledger; no course geometry or imagery is included.

:download:`Download the original loop-cut example <examples/loop_cut.py>`.

.. doctest::

   >>> loop_example = runpy.run_path('docs/sphinx/examples/loop_cut.py')
   >>> original, inserted, reshaped, edge = loop_example['build_study'](actions)
   >>> len(original.vertices), len(inserted.vertices), len(inserted.vertex_set('jaw_loop').indices)
   (26, 38, 12)
   >>> inserted.vertex_set('original') == original.vertex_set('original')
   True

Run it to write ``build/examples/loop-cut``. The example is a geometric construction
study. Anatomical shape, a finished head, rigged deformation and production
integration have separate acceptance requirements.


.. _logical-and-materialized-vertices:

Plane cuts and explicit virtual modifiers
-----------------------------------------

Use ``bisected`` for an evaluated topology edit and ``symmetry_modifier`` for a
captured half with deferred reflected positions. Method names containing
``modifier`` return immutable recipes; they do not disguise evaluated positions
as a lazy mutable list. ``materialize()`` allocates an independent editable
``PolygonMesh``. ``triangulated()`` explicitly allocates concrete delivery geometry.
The existing ``transformed``/``scaled``/``rotated``/``translated`` methods remain
eager. Compatible new operations should prefer modifiers.

.. doctest::

   >>> from waxworks.mesh import MeshPlane, MeshTransform, MirroredMesh, AffineMesh
   >>> primitive = Cylinder(.1, .2).control_mesh(12).with_vertex_set('original')
   >>> clipped = actions.bisect_mesh(primitive, MeshPlane((.075, 0, 0)), keep='negative', vertex_set_name='cut')
   >>> min(p[0] for p in clipped.vertices) < 0 and max(p[0] for p in clipped.vertices) <= .075
   True
   >>> virtual = actions.symmetry_modifier(clipped, vertex_set_name='generated_side')
   >>> isinstance(virtual, MirroredMesh)
   True
   >>> virtual.logical_vertex_count > virtual.stored_vertex_count
   True
   >>> hasattr(virtual, 'vertices'), hasattr(virtual, 'scaled')
   (False, False)
   >>> moved = virtual.transform_modifier(MeshTransform(scale=(.9, 1, 1)))
   >>> isinstance(moved, AffineMesh) and moved.stored_vertex_count == virtual.stored_vertex_count
   True
   >>> moved.logical_vertex_set('cut') == virtual.logical_vertex_set('cut')
   True
   >>> editable = actions.materialize_mesh(moved)
   >>> len(editable.vertices) == moved.logical_vertex_count
   True
   >>> editable.vertex_set('generated_side') == moved.logical_vertex_set('generated_side')
   True
   >>> MirroredMesh.from_dict(json.loads(json.dumps(virtual.to_dict()))).to_dict() == virtual.to_dict()
   True
   >>> AffineMesh.from_dict(json.loads(json.dumps(moved.to_dict()))).materialize().to_dict() == editable.to_dict()
   True

``MeshPlane(point_m, normal)`` uses evaluated metre coordinates, right-handed
Z-up, with a normalized finite nonzero normal. Default is X=0. Bisect keeps
``positive`` or ``negative`` relative to that normal. Finite nonnegative
``tolerance_m`` defaults to 1e-9 metres. Points within the slab are snapped once;
shared source edges generate one intersection, with finite projection checked.
Oblique-plane coordinates retain floating-point residuals. Retained source
memberships follow their remapped indices, and deleted members disappear. New
intersections and cap centres inherit no sets. An explicit destination captures
cut-boundary participants, new cap points and snapped survivors. Missing cuts
produce fresh unchanged geometry and an empty affected set. Exact tangency makes
no duplicate cap; a filled cut leaving no off-plane surface fails.

Filled bisect requires a closed consistently oriented manifold. The default ``cap_mode="convex"`` supports exactly one connected simple convex
loop, retaining collinear boundary
vertices; its fan points against the boundary winding. Holes, multiple loops,
ambiguous coincident vertices and unsupported crossed quads fail explicitly.
``fill=False`` permits open input/output and makes no repair. Consistent topology
alone does not certify a globally outward or self-intersection-free surface.

Symmetry captures the chosen half, discards the target, removes plane-only faces
and reuses shared seam IDs. Retained-half vertices come first; reflected non-seam
IDs append in retained order. Reflected winding keeps each face's v0 anchor and
fan diagonal. Source/seam named sets remap; new mirror IDs inherit none. An
explicit destination captures generated mirror IDs, seam participants and new or
snapped retained points. Repeating symmetry is geometrically idempotent; old
mirror-side metadata can disappear when that half is discarded and regenerated.
No automatic left/right name conversion is performed.

The retained half, seam map, logical sets and ordered affine matrices are immutable
owned values. Mutating a source after capture or one materialization cannot change
the recipe or another result. ``logical_vertex_set_names()`` and
``logical_vertex_set(name)`` query the eventual output's IDs without evaluating XYZ.
``stored_vertex_count`` counts retained coordinate records once; it excludes maps,
faces, metadata and temporary logical topology validation and is not a byte or
speed estimate. Validation can require storage proportional to logical output.

Full-mesh affine modifiers compose up to64 ordered TRS/pivot steps without
expanding coordinates. After reflection they stay in that original reflection
frame, then transform the result. Nonuniform scaling after reflection is not
replaced by an ordinary reflection about an adjusted plane. Negative scale parity
controls winding. Actual coordinate overflow or collapsed faces fail at
materialization, even when a deferred recipe's finite matrix was accepted. This
qualifies actual surface geometry, not full matrix rank or conditioning: underflow
of an unused axis on a planar source can leave all faces valid.
Selected edits and capture names are intentionally unsupported on affine modifiers;
materialize explicitly before selecting/editing vertices. Bisect, loop cuts and
deletion also remain evaluated topology boundaries in this increment.

``MeshTopologyBudget`` has the same bounds/defaults as ``LoopCutBudget``. Complete
logical output and named memberships are bounded before accepting a modifier;
materialization rechecks its caller's budget before XYZ expansion. Deadlines and
cancellation cover generation/validation cooperatively, raising
``MeshTopologyStopped`` without partial output. No mutable evaluated cache or GPU
execution is implied. Versioned ``waxworks.mirror/1`` and ``waxworks.affine/1``
recipes revalidate captured geometry, seam and logical topology on loading; cached
counts and validation flags are not accepted. Retained-half and logical named-set
stores are each bounded by the membership limit, independently. The arithmetic
seam guard is 64 ULPs of the maximum absolute retained coordinate, a
translation-dependent numerical allowance rather than a modelling weld radius.
Distinct seam points within the supported guard are rejected, never merged. Plane
normal re-normalization can change last bits on loading; logical IDs remain exact,
while numerical geometry is qualified within floating-point tolerance rather than
promising a bitwise-identical oblique reflection.

The CLI calls the same Config-owned actions. Each request file is at most64MiB;
parsing/encoding are outside operation budgets::

   waxworks assets bisect-mesh --input cut-request.json
   waxworks assets symmetry-modifier --input symmetry-request.json
   waxworks assets materialize-mesh --input mirror-recipe.json

Bisect requests contain ``source``, ``plane`` and optional ``keep``, ``fill``,
``tolerance_m``, ``vertex_set_name`` and ``membership``. Symmetry requests contain
``source`` and optional ``plane``, ``source_side``, ``tolerance_m``,
``vertex_set_name`` and ``membership``. Materialize takes the versioned recipe
itself. Its load and materialization each have the declared budget. Output is
explicitly a recipe or a polygon mesh, never an ambiguous array with deferred IDs.

Bisect/modifier delivery is exercised on neutral fixtures through the shared
application actions and CLI. See ``tests/test_mesh_bisect.py``,
``tests/test_mesh_modifiers.py`` and ``tests/test_primitive_modelling_acceptance.py``.
These checks qualify tools independently of any tutorial scene. The rejected
head-scene example, geometry and regeneration paths have been removed. Direct
source tutorial captures remain private attributed reference records; successful
infrastructure checks do not imply visual agreement with the tutorial.


.. _procedural-quad-spheres:

Procedural quad spheres
-----------------------

``QuadSphere`` is a separate semantic primitive. Its documented mapping samples
regular cube-face grids, shares every edge/corner by logical boundary-grid ID,
radially normalizes those positions and scales by ``radius_m``. This differs from
UVSphere's latitude/longitude layout. ``divisions`` counts cells per cube edge;
no Catmull–Clark or hidden source-template reconstruction is implied.

.. doctest::

   >>> from waxworks.models import QuadSphere
   >>> from waxworks.mesh import QuadSphereMesh
   >>> sphere_recipe = actions.quad_sphere_modifier(radius_m=1, divisions=64)
   >>> sphere_recipe.stored_vertex_count, sphere_recipe.logical_vertex_count
   (0, 24578)
   >>> sphere_recipe.logical_face_count, sphere_recipe.logical_triangle_count
   (24576, 49152)
   >>> sphere_recipe.logical_vertex_set_names()
   ()
   >>> small = QuadSphere(.2).mesh_modifier(divisions=4, vertex_set_name='sphere')
   >>> polygons = actions.materialize_mesh(small)
   >>> len(polygons.vertices), len(polygons.faces), len(small.logical_vertex_set('sphere').indices)
   (98, 96, 98)
   >>> QuadSphereMesh.from_dict(json.loads(json.dumps(small.to_dict()))).materialize().to_dict() == polygons.to_dict()
   True
   >>> placed = small.transform_modifier(MeshTransform(translation_m=(.3, 0, 0)))
   >>> placed.stored_vertex_count, placed.logical_vertex_count
   (0, 98)
   >>> placed.logical_vertex_set('sphere') == small.logical_vertex_set('sphere')
   True

For n divisions, counts are6n²+2 vertices,6n² quads and12n² delivery triangles.
Every cube-face seam uses shared IDs. Eight corners have valence3 and all other
vertices valence4. Logical IDs enumerate boundary keys(i,j,k) lexicographically,
with each component0..n. Faces enumerate-X,+X,-Y,+Y,-Z,+Z, then their increasing
local grid coordinates. All faces point outwards. Vertex radii agree within
floating-point tolerance; planar polygon interiors lie inside the ideal sphere.

``mesh_modifier`` supports builtin integer divisions1..256 subject to the caller's
``MeshTopologyBudget``. Default output limits accept128divisions but reject256;
explicit larger limits remain bounded by the common hard ceilings. Radius is
positive finite metres. Extreme finite input can still fail coordinate/face
validation when materialized. Count/empty-set queries allocate no XYZ records.
Parameters and optional named memberships still consume storage. Generation names
are opt-in; removal creates an empty explicit set and unnamed creation adds none.

``control_mesh(divisions=...)`` explicitly materializes that same recipe.
The legacy ``mesh(segments)`` returns one triangle part, with ``segments`` meaning
cube-edge divisions12..256. It uses the common hard geometry ceilings and30seconds
per construction/evaluation phase. Existing ``AssetActions.mesh`` and the eager
CLI share this semantic construction; they do not contain a second sphere builder.

Versioned ``waxworks.quad-sphere/1`` records include explicit
``mapping='radial-cube-grid'``, radius, divisions and logical named sets. Loading
rechecks parameters and logical limits, with no trusted cached counts or evaluated
positions. Affine modifiers preserve that procedural source and stream its points
only during explicit evaluation. No general node graph or serializer registry is
introduced.

CLI allocation boundaries are visible::

   waxworks assets quad-sphere-modifier --radius-m 1 --divisions 64
   waxworks assets materialize-mesh --input sphere-recipe.json
   waxworks assets mesh-quad-sphere --radius-m 1 --segments 64

The private Remnant first-sphere study compares against actual native lesson
frames. Verified source topology counts do not identify its hidden preparation
algorithm, exact vertex placement or radius. The reconstruction's radius1 is an
authored comparison normalization. Native wire/form comparisons and their limits
are recorded separately from infrastructure tests; no tutorial pixel/vertex parity
or completed lesson is asserted. The full49,152triangle object is previewed through
the existing explicitly selected WebGL renderer, with actual draw counts checked.
This does not change or bypass the native inspection renderer's8192triangle/64M
work guard. No implicit decimation or renderer fallback occurs. Member video and
source/result composite captures stay in the private reference/build caches.


.. _centre-visible-bisect-caps:

Centre-visible bisect caps
--------------------------

``bisected(..., cap_mode='star')`` and ``AssetActions.bisect_mesh`` explicitly
accept a non-convex cut loop only when each edge is strictly visible from the
existing arithmetic boundary-vertex mean. The mean is computed relative to a
boundary origin and projected to the plane; no alternative centre is searched.
This is narrower than accepting all star-shaped polygons. Default ``convex``
behavior remains unchanged, including its rejection of concave boundaries.

In a translated plane frame, radial vectors are normalized before predicates.
Adjacent signed wedges must have a consistent sign and magnitude above1e-12;
principal radial angles must total one revolution within1e-8radians. These are
numerical ambiguity guards, not a geometric smoothing tolerance. Zero/ambiguous
wedges, a mean outside the visibility kernel, repeated points and crossed or
multiple loops reject. Final face, shared-edge and connected-link validation
still applies. ``MeshTopologyBudget`` covers the new linear-time guard as part of
the existing operation deadline/output limits. No cap point is allocated until
preflight passes. Cap centres/new points inherit no sets without explicit naming.

Modes are validated for every request. With ``fill=False``, either valid mode has
no capping effect. This is not a general polygon triangulator, hole filler,
self-intersection repair or GPU operation. Crossed nonplanar quads remain unsupported by default. Explicit conversion of
their documented delivery surface is allowed:

.. doctest::

   >>> from waxworks.mesh import PolygonMesh, MeshPlane
   >>> from waxworks.models import QuadSphere
   >>> cage = QuadSphere(1).control_mesh(divisions=12, vertex_set_name='sphere')
   >>> surface = PolygonMesh.from_mesh(cage.triangulated())
   >>> temple = actions.bisect_mesh(surface, MeshPlane((.79, 0, 0)), keep='negative', cap_mode='star', vertex_set_name='temple')
   >>> max(p[0] for p in temple.vertices)
   0.79
   >>> all(abs(temple.vertices[i][0] - .79) < 1e-12 for i in temple.vertex_set('temple').indices)
   True
   >>> set(temple.vertex_set('sphere').indices).isdisjoint(temple.vertex_set('temple').indices)
   True
   >>> len(cage.vertices), len(cage.faces)
   (866, 864)

The conversion is explicit topology allocation, not recovered quad intent or an
implicit modifier. It preserves the original triangulated surface positions and
uses those pieces for clipping; the cut result may contain3/4vertex faces.
The existing JSON CLI request accepts ``"cap_mode": "star"`` through the same
injected action. ``tests/test_mesh_star_cap.py`` and the primitive modelling
acceptance test qualify this capability independently from private tutorial views.


.. _injectable-sphere-layouts:

Injectable sphere layouts and local cuts
----------------------------------------

``QuadSphere`` accepts a constructor-supplied ``QuadSphereLayout``. The primitive
owns radius, resolution, topology and IDs. The strategy captures immutable state
and evaluates cube-boundary points to unit XYZ. RadialCubeLayout preserves legacy
radial projection; SpherifiedCubeLayout uses the explicit analytical component
formula a*sqrt(1-b²/2-c²/2+b²c²/3). Neither claims the hidden tutorial template.
The resulting quads need not be planar. No automatic named-set transfer occurs
when a caller constructs a different layout.

.. doctest::

   >>> from waxworks.models import RadialCubeLayout, SpherifiedCubeLayout
   >>> radial = QuadSphere(1, RadialCubeLayout()).mesh_modifier(divisions=4)
   >>> alternate = QuadSphere(1, SpherifiedCubeLayout()).mesh_modifier(divisions=4)
   >>> radial.materialize().faces == alternate.materialize().faces
   True
   >>> radial.materialize().vertices == alternate.materialize().vertices
   False
   >>> radial.to_dict()['kind'], alternate.to_dict()['kind']
   ('waxworks.quad-sphere/1', 'waxworks.quad-sphere/2')
   >>> alternate.stored_vertex_count
   0
   >>> QuadSphereMesh.from_dict(alternate.to_dict()).to_dict() == alternate.to_dict()
   True

``AssetActions`` receives its application default layout through constructor
injection. Override ``WaxworksConfig.get_quad_sphere_layout_class`` to rebind it;
explicit ``quad_sphere_modifier(layout=...)`` overrides that default. Direct
``QuadSphere`` keeps its explicit radial default and never looks up Config.
The eager/deferred quad-sphere CLI accepts ``--layout radial|spherified``; omission
uses the injected application default. ``AssetActions.mesh(model: MeshObject)``
already accepts polymorphic primitive implementations without a global registry.

Custom strategies must capture independent immutable deterministic state and
return finite unit XYZ. They are trusted Python extensions, not a sandbox; arbitrary custom callbacks
are not preemptible under the cooperative operation budget.
Only known built-ins persist through the closed codec; unsupported custom
persistence fails without serializing class names/callbacks. Legacy radial /1
records remain exact. /2 carries an explicit versioned layout. Affine loading
uses the same shared deadline. Geometry runs on CPU; future GPU kernels would
need explicit support for the captured definition, not arbitrary Python callbacks.

For cutting, ``quad_mode='planar'`` remains the strict default. Explicit
``piecewise`` converts only crossed quads to their documented v0-v2 delivery
pieces, retains all unaffected cycles and shares internal-diagonal intersections
within their source face. Actual source-edge intersections remain shared across
faces. At most two temporary jobs per captured face are planned; normal input,
output, membership and cooperative time limits still apply. The request's source,
plane and mode describe the conversion; per-face provenance attributes are not
added. Crossed output need not remain quads. No global remesh or layout switch.

.. doctest::

   >>> source = QuadSphere(1).control_mesh(divisions=12, vertex_set_name='sphere')
   >>> local_cut = actions.bisect_mesh(source, MeshPlane((.79, 0, 0)), keep='negative', cap_mode='star', quad_mode='piecewise', vertex_set_name='temple')
   >>> max(p[0] for p in local_cut.vertices), any(len(f) == 4 for f in local_cut.faces)
   (0.79, True)
   >>> len(source.vertices), len(source.faces)
   (866, 864)

JSON bisect requests accept ``quad_mode`` through the same injected action.
Capability tests compare local cuts with explicit triangulation, unchanged quads,
named-set remapping and reflections. Tutorial views remain separate evidence.


.. _captured-binary-union:

Captured binary solid union
---------------------------

Install ``waxworks[csg]`` for the pinned local CPU Boolean dependency. Development
checks install it through ``dev``. Evaluation never downloads dependencies or
falls back to a different kernel. The native operation is a captured binary
union; intersection, difference, cavity inputs and ambiguous contacts remain
unsupported. No Blender or Efficio runtime is imported.

.. doctest::

   >>> from waxworks.models.primitives import Box
   >>> solid = Box(size_m=(2, 2, 2)).control_mesh()
   >>> recipe = solid.union_modifier(solid.translated((1, 0, 0)), vertex_set_name='intersection')
   >>> result = actions.union_meshes(recipe)
   >>> result.to_dict()['diagnostics']['output_qualification']['net_volume_m3']
   12.0
   >>> result.to_dict()['diagnostics']['version']
   '4.0.0'

``UnionOperand`` owns a labelled snapshot, source corner normals and optional
protected source IDs. ``MeshUnion`` owns two operands and name-collision policy;
``MeshUnionResult.materialize()`` explicitly allocates canonical triangles.
Names remain unchanged when unambiguous. Equal names reject by default; explicit
``collision_policy='namespace'`` prefixes only collisions with operand labels and
returns an original-name map. Surviving membership requires source-face/vertex
evidence; removed IDs disappear and empty groups remain. Generated vertices join
no old set automatically. ``vertex_set_name`` explicitly captures them. Protection
is a separate requirement: removing a protected vertex rejects the operation.

``MeshUnionBudget`` bounds input/output counts, memberships and wall seconds.
The injected ``ManifoldUnionKernel`` executes native evaluation and independent
qualification in a fresh supervised child using bounded JSON. Cancellation or
deadline terminates/reaps the child; cleanup may add up to two seconds. Temporary
files are removed. No hard peak-memory limit is claimed. Diagnostics report actual
kernel version/path, shell volumes, per-shell quality, embedded intersection and
sampled inside/outside checks. A failed/unqualified result never becomes a selected
mesh. ``assets union-meshes`` reads a versioned recipe through the same action.

The result's ``shaded_mesh()`` returns a captured ``CornerNormalMesh``. It preserves
normalized source shading per face corner; the two operands' normals are not
averaged across their new interface. Four interior normal-field samples per output triangle and visible source samples
must agree within0.01radian; this is sampled evidence, not a global bound.
Source normal partitions are preserved and
unsupported coalesced correspondence rejects explicitly. ``encode_glb`` and the
local preview consume these normals; other plain-Mesh operations reject the
wrapper rather than silently drop shading. Export splits all corners, expands
named sets and stores ``extras.waxworks_canonical_vertex_ids``. These intentional
render splits do not change welded geometry. ``CornerNormalMesh.from_smooth_mesh``
captures existing area-weighted shading from a mesh that already splits IDs at
creases. Plain Mesh export behavior remains unchanged.

The first union supports one outward genus-zero shell per operand, a common
material role, and valid disconnected output solids. No hidden repair/remeshing
or explicit simplification is applied. Source face partitions remain; the result
is not claimed globally minimal, a sparse subdivision cage, retopology or an
acting rig. General paint/UV/binding transport and economical cleanup remain open.


.. _surface-plane-displacement:

Surface boundaries and explicit displacement
--------------------------------------------

``PolygonMesh.split_by_plane`` and ``AssetActions.split_mesh_by_plane`` insert a
conforming boundary while retaining both sides of a closed surface. Unlike a
filled bisect, they create no interior cap. Unlike ``loop_cut``, they do not
require or infer a quad strip. Old IDs and memberships remain; shared edge
intersections append without inherited memberships. Optional capture includes
new intersections, snapped points and existing plane vertices incident to both
sides. Tangent/missed planes capture none unless snapping moves an old point.
Coplanar faces remain once. Crossed quads require planar convex faces unless
``quad_mode='piecewise'`` explicitly selects their existing delivery diagonal.

``PolygonMesh.displaced`` and ``AssetActions.displace_mesh`` accept one XYZ metre
vector per source vertex. Unselected vectors must be zero; selection participation
determines optional membership even for zero motion. Faces and indices remain
unchanged. The tool rejects malformed vectors, nonfinite results and collapsed
delivery triangles; it does not certify absence of folds or self-intersections.
Both tools capture independently, use ``MeshTopologyBudget``, and return no
partial result on invalid input or cooperative cancellation/deadline. They use
CPU geometry, without files, implicit subdivision, CSG or GPU execution.

.. doctest::

   >>> cage = Cylinder(.1, .2).control_mesh(12)
   >>> split = actions.split_mesh_by_plane(cage, MeshPlane(normal=(0, 0, 1)), vertex_set_name='support')
   >>> len(split.vertices) - len(cage.vertices), len(split.vertex_set('support').indices)
   (12, 12)
   >>> shifts = [(0, 0, .01)] * len(split.vertices)
   >>> moved = actions.displace_mesh(split, shifts, vertex_set_name='moved')
   >>> moved.faces == split.faces, len(moved.vertex_set('moved').indices) == len(split.vertices)
   (True, True)

JSON commands ``assets split-mesh-by-plane`` and ``assets displace-mesh`` invoke
the same actions. Their request/budget options appear in generated CLI help.


.. _ring-profile-sphere-control:

Ring-profile sphere control meshes
----------------------------------

``UVSphere.control_mesh(segments)`` uses the same circular radius profile and
vertex order as its established triangle delivery. Longitude divisions are
``segments`` and latitude divisions ``segments//2``. A cylinder has constant
ring radius; the sphere's circular profile reaches zero at both endpoints.
Between nonzero rings, planar quad bands share vertices. Each zero-radius ring
becomes one welded pole with triangle fans, avoiding degenerate quads. Its
``triangulated()`` preserves the old exact triangle sequence and coordinates.

.. doctest::

   >>> from waxworks.models import UVSphere
   >>> globe = UVSphere(1).control_mesh(24, vertex_set_name='sphere')
   >>> globe.triangulated().vertices == UVSphere(1).mesh(24)[0].vertices
   True
   >>> oriented = globe.transform_modifier(MeshTransform(rotation_degrees=(0, 90, 0)))
   >>> sideways = oriented.materialize()
   >>> strict_cut = actions.bisect_mesh(sideways, MeshPlane((.79, 0, 0)), keep='negative', vertex_set_name='temple')
   >>> max(p[0] for p in strict_cut.vertices)
   0.79
   >>> all(abs(strict_cut.vertices[i][0] - .79) < 1e-12 for i in strict_cut.vertex_set('temple').indices)
   True

Here the transverse cut needs neither piecewise quad handling nor star caps;
default planar/convex checks suffice. Tests also cover cuts on an existing ring.
Optional generation naming follows existing add/remove semantics; no name adds
no groups. Primitive selection uses MeshObject polymorphism rather than forcing
latitude topology into the cube-specific coordinate strategy.

The latitude bands are quads and the poles are triangles. This sampled sphere is
not an evaluated subdivision surface. Generic subdivision, limit evaluation,
creases and sharp-cap behavior remain separate capabilities. Rotated poles change
edge concentration, so source wire/solid comparison remains required. The native
source template is not claimed recovered. See ``tests/test_uv_sphere_control.py``.

Planned constructive solid geometry
-----------------------------------

Waxworks permits deferred constructive solid geometry (CSG) when explicit
evaluation produces a qualified triangle mesh. This is an accepted design
condition; there is currently no CSG modifier, Boolean action or CLI command.
The existing plane bisect is a separate implemented operation.

A future result must qualify triangle data, the canonical solid boundary and
fidelity to the requested operation independently. Checks include nondegenerate
faces, manifold edges and vertex links, consistent inside/outside orientation,
self-intersections, internal interfaces and boundary correspondence. Volume
checks alone do not prove a correct union. Multiple solids, cavity shells and
successful empty results need explicit semantics. Render-only sharp-normal or
UV splits remain distinct from canonical connectivity.

The first planned slice is a bounded local union of captured closed meshes,
qualified against small known-outcome fixtures before the tutorial head assembly.
Sources stay unchanged; named vertex sets require evidenced correspondence and
an explicit operand-name collision policy. Backend selection, result types,
attribute transport and public interfaces remain open. Clean CSG triangles do
not establish subdivision edge flow or acting-level deformation quality.

Economical interfaces and source paint
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Clean output also means nonredundant interface loops, edges and faces within
measured surface and attribute error bounds. Preserve necessary curvature,
creases, landmarks and paint boundaries. No globally minimum triangle count is
promised, and simplification must not hide an incorrect Boolean.

For an opaque blue sphere unioned with a red box, the retained surfaces should
keep their source paint and intended normal behavior without accidental purple
faces. A welded geometric vertex at a hard colour boundary may require separate
face-corner attributes or render-only vertex splits. Those splits do not justify
duplicate canonical faces or loose geometric seams. Field interpolation and
new/cut-surface ownership require explicit rules; categorical or discontinuous
values must not be averaged. Geometry, source constraints and actual exported
shading need independent evidence. These capabilities remain planned.

Blender behavior as a decision default
--------------------------------------

When otherwise equally suitable modelling choices meet the user's requirements
and existing Waxworks contracts, prefer documented Blender behavior. This is the
current MESH-25 decision policy, not a universal compatibility claim. Use one
declared Blender reference version per operation and record reasons for material
deviations. Existing defaults retain their normal compatibility and test gates.

Correspondence concerns geometry, attributes and selection semantics. Waxworks
keeps its functional Python API, explicit evaluation and constructor injection;
matching behavior does not require Blender's UI or runtime. Operator comparisons
need versioned inputs/settings, exact topology or membership where appropriate,
and declared coordinate tolerances. Similar names or images alone do not prove
parity. Unsupported or unverified operations remain labelled accordingly.

Following Blender tutorials
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Tutorial execution requires the project's ``blender-tutorial-equivalence`` skill.
Identify the actual tool and translate relevant UI state into expected behavior:
radius units, strength/pressure, falloff, plane controls, pinch/magnify, stroke
sampling, temporary modifiers, symmetry and topology settings. Friendly brush
names and equally numbered controls do not establish an equivalent operation.

Reuse a mapping that covers the required version, parameters, input assumptions
and delivery policy. Otherwise investigate and qualify the missing behavior on
simple inputs, implementing a reusable capability or explicit option where needed,
before executing dependent tutorial work. Keep raw response separate from input
calibration, caps, guards and accommodation. Unknown instructor paths remain
unknown even when the tool response is qualified.

Maintain general mappings in the skill's tool map and source-specific evidence
in the private production. Preserve failed comparisons and scope limits.
Explicitly authorized native alternatives remain alternatives; accepted historical
studies do not acquire parity claims. This is a modelling workflow obligation,
not an automatic compatibility detector or a Blender runtime dependency.

Sparse subdivision primitives
-----------------------------

The explicit raw-cage APIs start with a sparse editable cage and a deferred
surface. Preferred shape-intent constructors are described below.
The preferred general command is ``waxworks assets primitive --shape cylinder
--ring-vertices 6 --levels 2``. Add ``--glb build/cylinder.glb`` for an explicit
neutral-material export. It returns the captured recipe and evaluated geometry,
counts and measured CPU time. The old sampled sphere/cylinder commands keep their
exact layout, radius and ordering contracts; maintained productions are unchanged.

.. doctest::

   >>> from waxworks.models import SubdivisionBox, SubdivisionSphere, SubdivisionCylinder
   >>> cylinder = SubdivisionCylinder(cage_radius_m=.1, height_m=.2, ring_vertices=6)
   >>> surface = cylinder.subdivision_modifier(levels=2, vertex_set_name='refined')
   >>> surface.stored_vertex_count, surface.logical_vertex_count
   (14, 242)
   >>> evaluated = surface.evaluate()
   >>> len(evaluated.materialize().vertices), len(evaluated.triangulated().vertices)
   (242, 290)
   >>> surface.logical_vertex_set('refined').indices[:3]
   (14, 15, 16)
   >>> len(surface.control_mesh().vertices)  # independent original cage
   14

``stored_vertex_count`` counts authored XYZ records. ``logical_vertex_count`` is
an exact finite canonical count without allocating those XYZ samples. Evaluation
allocates them; normal-fan delivery splits may allocate more render vertices.
Named original IDs retain identity and updated positions. New points inherit no
groups automatically. Optional names capture generated IDs with union/subtract
semantics, independently of sharp edges. Capture and materialization are owned
copies, and the versioned recipe codec stores no kernel or evaluated cache.

The CPU reference applies standard Catmull–Clark face/edge/smooth masks, a smooth
one-edge dart mask, two-edge crease mask and fixed three-or-more-edge corners.
It supports explicit infinite sharpness on closed manifold triangle/quad cages,
levels0..6. Triangle source faces become quads after one level. Invalid/richer
inputs fail explicitly; topology/membership/deadline/cancellation limits bound
capture, intermediate geometry and output. There is no automatic repair.

A sharp box preserves exact dimensions. ``SubdivisionSphere.cage_radius_m`` is
the circumradius of its eight cube controls; refinement produces a shrinking
sphere-like rounded form, not an analytic sphere. ``SubdivisionCylinder`` uses
4..64vertices per control ring and planar triangle-fan caps, with infinite-sharp
rims. Its rings shrink while total height stays fixed. Four controls remain a
coarse circular approximation; choosing six or eight should follow measured
silhouette requirements. No compensation or radial projection is hidden.

Canonical geometry stays welded; crease-separated delivery fans provide ordinary
area-weighted finite-mesh normals to the preview/GLB exporter. ``materialize()``
returns only editable PolygonMesh geometry. Prefer the evaluation's
``subdivision_modifier`` continuation to preserve creases automatically, or pass
``evaluated.sharp_edges`` explicitly when refining materialized geometry. A direct nested example is:

.. doctest::

   >>> first = SubdivisionBox().subdivision_modifier(levels=1).evaluate()
   >>> again = first.subdivision_modifier(levels=1)  # preserves creases automatically
   >>> again.logical_vertex_count
   98

Actions receive ``SubdivisionKernel`` through ``WaxworksConfig``. Override
``get_subdivision_kernel_class`` explicitly to qualify another implementation;
direct domain evaluation uses the documented CPU reference. The action validates
injected result topology, counts, valid crease IDs and named correspondence;
numerical accuracy still needs independent kernel qualification. This is a finite
reference path, not GPU acceleration, adaptive tessellation, limit sampling or
analytic limit normals. Semi-sharp creases, face-varying paint/UVs, continuous
CSG surfaces and acting-level deformation require further implementation.

The design follows the distinctions and sparse-topology guidance in
`OpenSubdiv 3.8 subdivision surfaces <https://opensubdiv.org/docs/subdivision_surfaces.html>`_
and `modeling tips <https://opensubdiv.org/docs/mod_notes.html>`_. It does not claim
universal Blender/OpenSubdiv output parity or import either runtime.

Shape intent and coordinate domains
-----------------------------------

Use the preferred ``waxworks.models.primitives`` namespace to describe the object
you intend, rather than manually enlarging a cage to compensate for shrinkage.
``Sphere(radius_m)`` derives a26-control spherical approximation;
``Cylinder(radius_m,height_m)`` derives circular rings while preserving height;
``Box(size_m)`` uses literal XYZ dimensions. Box defaults to sharp edges.

.. doctest::

   >>> from waxworks.models.primitives import Sphere, Cylinder, Box
   >>> head = Sphere(radius_m=1)
   >>> head.subdivision_modifier().control_vertex_count
   26
   >>> head.subdivision_modifier().levels
   3
   >>> jaw = Cylinder(radius_m=.78125, height_m=1.5625, ring_vertices=8)
   >>> round(jaw.control_radius_m, 6)  # derived authoring data, not its intended radius
   0.865359
   >>> jaw.radius_m
   0.78125
   >>> Box(size_m=(2, 4, 6)).subdivision_modifier().control_vertex_count
   8

The fixed sphere profile derives from an independent unit-sphere fit, with
8corner/12edge/6axis control orbits. Constructors use the qualified coefficients
without running an optimizer. Cylinder compensation derives from a finite cubic
crease ring, using exact closest points on its segments. The actual whole side
surface, cap normals and height are independently tested. Neither constructor
projects evaluated geometry back onto an analytical primitive.

These are nominal shape dimensions with measured approximation error. At the
following finite levels, unit shapes have these conservative maximum absolute
radial-error bounds over delivered triangle surfaces (cylinder side only):

.. list-table::
   :header-rows: 1

   * - Level
     - Sphere
     - Cylinder, 8-point rings
   * - 0
     - 23.39%
     - 10.77%
   * - 1
     - 5.34%
     - 2.66%
   * - 2
     - 1.17%
     - 0.63%
   * - 3
     - 0.325%
     - 0.121%
   * - 4
     - 0.384%
     - 0.153%
   * - 5
     - 0.45%
     - 0.17%
   * - 6
     - 0.45%
     - 0.17%

Level0 displays the authoring cage, not the intended visible object. More
refinement converges toward the same limit; it does not refit the cage to keep
radius exact. At level3 the sphere's projected contour error is below0.16%,
while the full triangle-interior error is larger. A level3 cylinder's radial
error is below1.7%,0.33%,0.13% with4,6,8controls per ring respectively. Radius
scaling scales absolute error; cylinder height remains an independent input.

``assets primitive --shape sphere --radius-m 1`` and ``--shape cylinder
--radius-m .78125 --height-m 1.5625`` use this semantic path, defaultlevel3.
The box defaults to2levels. Explicit ``--cage-radius-m`` selects the retained raw
sphere/cylinder path, defaultlevel2. Nominal/cage radius options are mutually
exclusive. Existing sampled root imports and captured recipes keep their exact
behavior; ``waxworks.models.Cylinder`` remains the sampled compatibility class.
Actions use the selected model's default when ``levels=None``.

Object-local and world coordinate frames are separate from the control/evaluated/
delivery point domains. The cage and surface may use the same world basis while
having different positions, bounds and indices. Place objects using intended
parameters and verify actual evaluated surfaces. Never infer visible radius,
alignment, contacts or a Boolean interface from the larger cage's bounds.

For the tutorial, the order is sparse primitive -> subdivision -> demonstrated
world-space cuts -> crease-aware delivery. Its future CSG operands are those
**evaluated cut surfaces in the common world frame**, not control cages.
A future generic Boolean may use another explicitly declared common operation
frame; the tutorial's world frame is not a universal numerical requirement. Cage
sets, evaluated cap/object sets and remapped delivery sets have explicit domains.
The cap rim is currently edited through cut parameters or explicit materialization;
it is not a sparse control loop. This does not implement a generic lazy Boolean
or change the established clean-CSG qualification requirements.


Polygon caps and deferred delivery
------------------------------------------

The sampled cylinder's default centre-fan caps retain their historical IDs and
face order. Choose ``PolygonCaps`` explicitly for two authored convex n-gons:

.. doctest::

   >>> from waxworks.models import Cylinder
   >>> from waxworks.mesh import PolygonCaps, BoundaryOnlyTessellation
   >>> cap = Cylinder(1, 2).control_mesh(32, cap_layout=PolygonCaps())
   >>> cap = cap.with_vertex_set("neck")
   >>> pending = cap.tessellation_modifier()
   >>> pending.logical_vertex_count, pending.logical_face_count, pending.logical_triangle_count
   (64, 34, 124)
   >>> from waxworks.actions import AssetActions
   >>> from waxworks.di import WaxworksConfig, build_injector
   >>> result = build_injector(WaxworksConfig()).inject(AssetActions).tessellate_mesh(pending)
   >>> len(result.materialize().vertex_set("neck").indices)
   64
   >>> len(result.face_sources), result.face_sources.count(0)
   (124, 30)
   >>> BoundaryOnlyTessellation.from_dict(pending.to_dict()).to_dict() == pending.to_dict()
   True

``assets tessellate-mesh --input recipe.json`` evaluates that same captured recipe
and prints triangle geometry, source-face correspondence and source identity.
Capture retains authored coordinates and polygon cycles; delivery allocation is
explicit. It may use temporary validation triangles, but stores no delivery mesh.
No new vertices or inherited memberships are introduced. Render-only normal/UV
splits are separate from authored vertex counts.

Faces of five through256corners must be simple, strictly convex and planar.
The relative plane guard is1e-10 plus a coordinate precision guard; strict
half-plane guard is1e-12 plus precision. Degenerate, concave, crossed, collinear,
nonplanar or insufficient-precision boundaries reject atomically. Existing
triangle/quad diagonals and nonplanar-quad semantics remain unchanged. The v0fan
is deterministic, not an optimal-quality triangulation. General holes, central
rings and field interpolation are unsupported. Unqualified loop-cut, bisect,
plane-split, symmetry and subdivision operations reject n-gons; explicitly
materialize triangle delivery when triangle editing is intended. Subdivision
must not silently replace an authored polygon cage with its rendering triangles.


Native refinement and surface strokes
------------------------------------------

``AssetActions.refine_mesh`` executes conforming midpoint edge refinement through
an injected ``SurfaceKernel``. Explicit triangle input is required. The result
preserves original positions/IDs, appends shared-edge points, reports parent edges
and source faces, and creates membership only under an explicit destination.
Optional ``vertices=VertexIndices(...)`` makes an edge eligible only when both
endpoints are selected. Generated midpoints inherit eligibility for later passes,
without joining named sets automatically. Faces incident to a split edge use its
shared midpoint even when another vertex is unselected. No extra closure points
are allocated. Empty selection is identity; omission retains global behavior.
The result reports ``maximum_eligible_edge_m`` and
``eligible_overlong_edges_remaining`` separately from whole-mesh quality. A
selective result may retain long edges outside the eligible region.

It preserves the piecewise-linear surface; it does not collapse short edges,
remove bad triangles, or implement constant-detail remeshing/Dyntopo.

``AssetActions.sculpt_mesh`` accepts typed ``SmoothStroke``, ``ScrapeStroke``,
``DrawStroke``, ``GrabStroke`` or ``CreaseStroke``. Radius is a seed-connected edge-path distance
in metres. Support and cubic falloff freeze at the input; protected vertices and
optional input-normal restrictions exclude participants. No automatic symmetry
is supplied. Compose deliberate strokes and protect a shared seam to prevent
unintended double application. The native Draw deposits height along an explicit brush normal; it has no strip tip or
Clay Strips parity. Grab is falloff translation, not a
qualified Elastic Deform implementation. UI brush strengths are not interchangeable.

Smooth uses uniform-neighbor Jacobi steps and generally shrinks volume. Its
behavior depends on tessellation density; quality/volume diagnostics report the
actual change. Scrape uses an explicit plane and moves only positive-side points
toward it. Crease combines tangential pinch with normal inset about the seed.
Every stroke caps total displacement, checks finite/noncollapsed locally oriented
faces with bounded line search, preserves old sets and optionally captures all
participants including zero-strength edits. These guards are not a global
self-intersection certificate. Unsupported attributes reject. Recompute normals
explicitly after sculpting; earlier Boolean shading/fidelity is historical.

.. doctest::

   >>> from waxworks.models.primitives import Box
   >>> from waxworks.mesh import PolygonMesh, SmoothStroke
   >>> from waxworks.actions import AssetActions
   >>> from waxworks.di import WaxworksConfig, build_injector
   >>> actions = build_injector(WaxworksConfig()).inject(AssetActions)
   >>> original = PolygonMesh.from_mesh(Box(size_m=(2, 2, 2)).control_mesh().triangulated())
   >>> refined = actions.refine_mesh(original, target_edge_m=1)
   >>> refined.to_dict()["diagnostics"]["after"]["max_edge_m"] <= 1.000000001
   True
   >>> from waxworks.mesh import VertexIndices
   >>> local = actions.refine_mesh(original, target_edge_m=1.1, vertices=VertexIndices([0, 1]))
   >>> local.to_dict()["diagnostics"]["generated_vertices"]
   1
   >>> local.materialize().vertices[:8] == original.vertices
   True
   >>> local.to_dict()["diagnostics"]["eligible_overlong_edges_remaining"]
   0
   >>> stroke = SmoothStroke(seed_vertex=0, radius_m=10, strength=.1, max_displacement_m=.05)
   >>> sculpt = actions.sculpt_mesh(refined.materialize(), stroke)
   >>> sculpt.to_dict()["diagnostics"]["max_displacement_m"] <= .050000001
   True

``assets refine-mesh --input polygons.json --target-edge-m 0.1`` and
``assets sculpt-mesh --input triangles.json --stroke stroke.json`` share those
actions. ``refine-mesh --vertices 0 1`` selects eligible endpoints; an empty
``--vertices`` selects none. JSON results contain independent geometry, lineage
and diagnostics.
Both use ``MeshTopologyBudget`` count/deadline/cancellation bounds. Refinement
preflights expansion and depth; strokes preserve source state on failure. The
standard-library Python reference binding can be overridden via
``WaxworksConfig.get_surface_kernel_class``. This establishes no GPU speed claim.


Recorded brush dabs
~~~~~~~~~~~~~~~~~~~

``AssetActions.sculpt_stroke`` accepts an immutable ``BrushStrokePath`` containing
up to256 explicit ``BrushDab`` samples and a ``SmoothBrush``, ``ScrapeBrush``,
``PlaneScrapeBrush`` or
``CreaseBrush``.
Coordinates/radii are evaluated XYZ metres. Each dab recomputes its spatial sphere
on the current mesh, then freezes support for its guarded iterations. Spatial
support can reach disconnected surfaces; explicitly protect unwanted vertex IDs.
The optional continuous front-face influence uses normalized area-weighted input
geometric vertex normals, independently of display shading.

Scrape samples triangles with centroids inside the dab sphere and positive facing
toward its supplied orientation. Positive projected area weights the centre and
normal; protected geometry contributes to sampling. There is no radial weight in
this estimator. Empty/cancelling samples reject, even when a large triangle crosses
a small footprint without placing its centroid inside. Centroid sampling is
triangulation-dependent. The sampled plane, count and area appear in the receipt.
Smooth uses the existing native Jacobi averaging. These brushes do not imply Blender
strength scheduling, boundary handling or adaptive topology.

``PlaneScrapeBrush`` instead takes one explicit ``MeshPlane`` in the same evaluated
metre coordinate frame as the mesh. Every dab reuses that plane, even after the
surface changes. The plane normal supplies removal direction and front-facing
influence; an optional conflicting dab normal rejects. Receipts report
``target_plane`` and ``plane_source='explicit'`` without claiming a sampled plane.
This adapter uses the existing one-sided ``ScrapeStroke`` and path safeguards.
Region selection and plane authorship remain explicit. Finite strength/coverage
may leave different residual heights; continuity and attachment require their
own geometric and visual qualification.

The requested response is one-sided. Default native motion caps and scalar
backtracking retain it; a custom accommodation policy may adjust eligible
neighbors unless it separately enforces the plane-side constraint. Assess the
delivered geometry as well as the request when using such a policy.

.. doctest::

   >>> from waxworks.mesh import MeshPlane, PlaneScrapeBrush, BrushDab, BrushStrokePath
   >>> fixed = PlaneScrapeBrush(plane=MeshPlane(normal=(0,0,1)))
   >>> fixed_path = BrushStrokePath(fixed, (BrushDab((0,0,1), 3, .1),))
   >>> fixed_path.to_dict()['brush']['parameters']['plane']['normal']
   [0.0, 0.0, 1.0]

.. doctest::

   >>> from waxworks.mesh import BrushDab, BrushStrokePath, SmoothBrush
   >>> path = BrushStrokePath(SmoothBrush(max_displacement_m=.02), (
   ...     BrushDab((0, 0, 1), radius_m=3, strength=.1),
   ...     BrushDab((.2, 0, 1), radius_m=3, strength=.1)))
   >>> worked = actions.sculpt_stroke(original, path, vertex_set_name="worked")
   >>> len(worked.to_dict()["dabs"])
   2
   >>> worked.materialize().vertex_set("worked").indices == tuple(range(8))
   True
   >>> BrushStrokePath.from_dict(path.to_dict()).to_dict() == path.to_dict()
   True

The existing ``assets sculpt-mesh --stroke path.json`` also accepts the versioned
``waxworks.brush-path/1`` recipe. One cumulative count/deadline/cancellation budget
covers capture and all dabs. Failure returns no accepted partial result and leaves
the input unchanged. The final immutable result has compact per-dab receipts,
without intermediate mesh retention. Local guards remain separate from global
intersection validation. No cursor resampling or hidden UI state is inferred.


``CreaseBrush`` is a thin adapter to the existing ``CreaseStroke``. Each dab
requires an outward orientation; its supplied centre and orientation define the
plane. ``inset_m`` is a nonnegative normal inset in metres, and ``pinch`` is a
fraction in[0,1] contracting tangential offsets toward that centre. Both are
split across the dab's iterations. This is native geometry, not Blender Crease
strength equivalence. Zero pinch forms a normal-inset valley only. The caller
supplies surface attachment explicitly; no projection is inferred. Overlapping
dabs/passes accumulate, so measure depth, width and end behavior on a fixture.

.. doctest::

   >>> from waxworks.mesh import CreaseBrush
   >>> valley = BrushStrokePath(CreaseBrush(inset_m=.01, pinch=.05), (
   ...     BrushDab((0, 0, 1), 3, .25, (0, 0, 1)),))
   >>> creased = actions.sculpt_stroke(original, valley)
   >>> creased.to_dict()["dabs"][0]["stroke_type"]
   'CreaseStroke'


Geometric normals for brush influence
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Normal-dependent brush influence uses geometric input normals independently of
renderer shading. ``SurfaceVertexNormal.AREA`` retains the legacy triangle-area
sums. Explicit ``ANGLE`` instead accumulates each delivered triangle's unit
normal weighted by its corner angle. On a planar cap, changing only a diagonal
can change area-weighted influence; angle weighting preserves the demonstrated
corner-normal contribution and fixed-plane point response. This is not general
retessellation invariance: neighbour smoothing, centroid-footprint plane sampling
and the subsequently delivered surface can still differ.

The option changes estimated normals used by angular eligibility/weighting;
caller-supplied directions and local Scrape plane sampling remain unchanged.
Zero/cancelling sums exclude normal-filtered points without an invented direction.
Legacy recipes omit the default; stroke and brush JSON retain explicit opt-in.

.. doctest::

   >>> from waxworks.mesh import SurfaceVertexNormal, ScrapeBrush
   >>> angled = ScrapeBrush(front_faces_only=True,
   ...     normal_estimation=SurfaceVertexNormal.ANGLE)
   >>> recipe = BrushStrokePath(angled, (BrushDab((0, 0, 1), 3, .2, (0, 0, 1)),))
   >>> recipe.to_dict()['brush']['parameters']['normal_estimation'] == 'angle'
   True

Geometric Smooth stencil
~~~~~~~~~~~~~~~~~~~~~~~~

``SmoothStencil.UNIFORM`` keeps the existing arithmetic neighbour mean.
Explicit ``MEAN_VALUE`` instead weights the two edges at each incident corner
by ``tan(angle/2) / edge_length`` and normalizes their summed contributions.
An interior vertex of an irregular planar disk remains stationary, so smoothing
does not redistribute already-flat samples merely because their spacing is
uneven. Nonplanar banks still move; curved surfaces can shrink and remain
sampling dependent. The surface kernel requires closed, oriented topology.

Weights are recomputed from accepted geometry each substep using stable
half-angle evaluation and logarithmic normalization. Undefined corners reject;
there is no alternate uniform fallback. Protection, radial falloff, total dab
motion caps and independent delivery guards retain their meanings. Positive
weights alone do not certify valid geometry or intersections. The stencil is
independent of rendered normals and strength scheduling. The native scheduled
mean-value combination does not inherit the recorded uniform-stencil vendor
response qualification.

.. doctest::

   >>> from waxworks.mesh import SmoothStencil, SmoothBrush, SmoothResponse
   >>> brush = SmoothBrush(stencil=SmoothStencil.MEAN_VALUE,
   ...     response=SmoothResponse.SCHEDULED_LAPLACIAN)
   >>> path = BrushStrokePath(brush, (BrushDab((0, 0, 0), 1, .3),))
   >>> path.to_dict()['brush']['parameters']['stencil'] == 'mean-value'
   True
   >>> BrushStrokePath.from_dict(path.to_dict()) == path
   True

Scheduled Laplacian response
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``SmoothResponse.SCHEDULED_LAPLACIAN`` is an explicit alternative on both
``SmoothStroke`` and ``SmoothBrush``. For strength s, the budget B=4*s*s gives
floor(B) full Jacobi substeps followed by a nonzero fractional remainder.
Zero strength performs one no-op support capture. The fixed centre and radius
define a spatial sphere; all unprotected vertices are reconsidered and cubic
falloff is recalculated from current accepted positions at every substep.
Capture membership unions these participants, including zero-motion ones.

Require ``iterations=1`` and Euclidean support without normal filtering. The
legacy response and its serialized defaults remain unchanged. The total movement
cap remains relative to the dab input. Receipts record the actual schedule,
per-step support counts, cap interventions and accepted guard fractions.
Guarded/capped outputs are distinct from an unmodified measured response.

.. doctest::

   >>> from waxworks.mesh import SmoothResponse
   >>> measured = BrushStrokePath(SmoothBrush(
   ...     response=SmoothResponse.SCHEDULED_LAPLACIAN,
   ...     max_displacement_m=.02), (BrushDab((0, 0, 1), 3, .6),))
   >>> result = actions.sculpt_stroke(original, measured)
   >>> len(result.to_dict()["dabs"][0]["diagnostics"]["substep_strengths"])
   2
   >>> result.to_dict()["dabs"][0]["diagnostics"]["response"]
   'scheduled-laplacian'

Original closed-corner fixtures measure Blender5.2.2 Laplacian Sculpt Smooth under
an explicitly warmed background procedure, fixed topology, binary masks, spherical
Smooth falloff and disabled pressure/symmetry. Alternate sampling/diagonals and a
three-dab sequence are held out. Blender's ``unprojected_size`` is a diameter in
that version; the adapter doubles Waxworks' radius. The retained cold-first
background anomaly remains unexplained. This is no claim about historical brush
versions, open boundaries, adaptive topology, angular modes or whole-head form.
The normal repository gate reads numerical fixtures without invoking Blender.


Explicit ordered diagonal replacement
--------------------------------------

``PolygonMesh.flipped_edges`` and ``AssetActions.flip_mesh_edges`` execute an
ordered current-edge list with an explicit ``MeshPlane``. The first public slice
requires a closed outward-oriented triangle solid. Each affected quad must
project consistently and strictly convexly, and its replacement diagonal must
be absent. Full input and flip-only output solid checks still apply. This uses
the local ``surface`` extra and CPU; the plane is not a global chart certificate.

Keep all vertex coordinates, IDs, named memberships and triangle counts exact.
Two deterministic face slots are rewritten per step; their geometric surfaces
change. ``EdgeFlipResult.face_ancestors`` contains composed source-face ancestor
sets, not material weights. Actual steps retain both parent cycles. Recompute
normals for the new cycles. Stationary vertices do not preserve the represented
surface or establish a distance bound.

Requests are ordered, not deduplicated. Later steps may name newly inserted
diagonals. Missing, protected or otherwise invalid steps fail the entire call;
there is no search, substitution, skipped step or partial success. Pass existing
``protected_edges`` and ``fixed_faces`` source storage slots explicitly. An empty
sequence returns a fresh validated identity. Up to10000 raw pairs, a one-million
composed-ancestor membership ceiling and ``MeshTopologyBudget`` bound the work.
The action captures and independently replays the exact result; the injected
kernel owns complete static solid qualification. Unsupported providers fail
explicitly. No files, automatic conditioning, shading or attribute transport.

``assets flip-mesh-edges --input mesh.json --edges ordered.json --normal 0 0 1``
reads ordered JSON pairs and prints the result, geometry and lineage. Optional
``--protected-edges`` reads another JSON pair list; ``--fixed-faces`` names
immutable source slots. The same cumulative deadline covers the complete action.

.. doctest::

   >>> from waxworks.mesh import PolygonMesh, MeshPlane, PythonSurfaceKernel
   >>> points = [(x,y,z) for z in (-.2,0) for x,y in ((0,0),(1,0),(1,.1),(0,1))]
   >>> faces = [(4,5,7),(5,6,7),(0,3,1),(1,3,2)]
   >>> for i in range(4):
   ...     j = (i+1)%4
   ...     faces += [(i,j,j+4),(i,j+4,i+4)]
   >>> cage = PolygonMesh('prism', 'example', points, faces, {'top':[4,5,6,7]})
   >>> rewrite = cage.flipped_edges([(5,7)], kernel=PythonSurfaceKernel(), plane=MeshPlane(normal=(0,0,1)))
   >>> rewrite.materialize().vertices == cage.vertices
   True
   >>> rewrite.face_ancestors[:2]
   ((0, 1), (0, 1))
   >>> rewrite.materialize().to_dict()['vertex_sets']
   {'top': [4, 5, 6, 7]}

Explicit conditioning and geometric fairing
---------------------------------------------

``AssetActions.collapse_mesh`` and ``assets collapse-mesh`` require closed triangle
solids and the local ``surface`` NumPy extra. Endpoint collapse uses the full
simplicial link condition, local orientation/area guards and independent complete
static input/output solid qualification. A surviving endpoint retains its exact
original position. Every original point represented by that endpoint must remain
within ``tolerance_m`` of it. This is an original-point bound, not a Hausdorff or
shape-minimality certificate. Protected endpoints survive; two protected endpoints
cannot merge. Count-limited qualified partial results are reported separately.

Pass ``edges=[(a, b)]`` to target only existing captured source edges. Omit the
argument (or pass ``None``) for existing global cleanup; ``edges=[]`` performs no
collapse and returns a fresh, validated identity. Reversed/duplicate pairs
canonicalize after a bounded raw request check. An invalid, protected or too-long
target never authorizes a shorter neighbor. Deleted endpoints are not retargeted
to survivors. A surviving requested edge uses the current geometry checks.

``assets collapse-mesh --input mesh.json --tolerance-m .02 --edges edges.json``
reads a JSON pair list. ``requested_edges`` and ``edge_target_outcomes`` use source
IDs; the latter records ``collapsed``, ``not-short``, ``protected``,
``rejected-by-validity-checks``, ``removed-by-another-target-collapse`` or
``count-limit``. Count-limited targets are not certified otherwise admissible.
With explicit selection, remaining-short-edge diagnostics cover that selection
only. ``collapse_steps`` records actual removed/retained source endpoints.
The action and functional method capture and verify returned targeting, geometry,
face ancestry and memberships independently of the injected kernel. Existing
injected implementations keep their old invocation when selection is omitted;
unsupported targeting fails explicitly without global fallback.

The result records ``old_to_new``, deleted IDs and ancestry. Named sets retain only
surviving members; deleted members disappear without passing membership through
ancestry. Empty names survive. Optional capture records surviving changed-face
participants. Do not silently insert cleanup into refinement or tessellation.

``FairingStroke`` is an alternative to uniform-neighbor Smooth for uneven
triangulation. It uses positive lumped area mass and complete cotangent FEM
stiffness, including negative edge weights, in ``(M + dt K) delta = -dt K x``.
Support freezes at the input and excluded/protected points are fixed. There is
no spatial post-solve blend. ``strength`` is scalar; total displacement caps and
local backtracking apply separately. ``time_step_m2`` is squared metres per step.
Jacobi-PCG has explicit iteration/residual bounds, with an independently recomputed
raw proposal residual. Diagnostics distinguish solver residuals from accepted
motion. Fairing generally shrinks; it does not preserve volume, features or ensure
global nonintersection. Nonconvergence fails atomically. NumPy is required only
for fairing/collapse; basic refinement and explicit strokes remain Python.

.. doctest::

   >>> from waxworks.mesh import FairingStroke
   >>> fair = actions.sculpt_mesh(original, FairingStroke(seed_vertex=0, radius_m=10,
   ...     strength=.2, time_step_m2=.001, max_displacement_m=.01))
   >>> fair.to_dict()["diagnostics"]["max_displacement_m"] <= .010000001
   True

Static solid qualification remains conservative for nonadjacent near contacts.
For an otherwise rejected shared-edge/shared-point pair, an exact dyadic plane
certificate can prove separation away from that shared feature. It uses the
original finite coordinates before subtraction. Degenerate planes, mixed/zero
signs and unshared contacts do not gain that exemption. This is a narrow predicate
correction, not a clearance or reduced-tolerance claim.


Polygon-angle normals and smoothing fans
----------------------------------------

``PolygonMesh.normal_modifier`` captures authored polygons, exact smooth/flat face
state and explicit sharp edges. It stores no delivery triangles or normal buffer.
Evaluation uses unit Newell polygon normals and corner-angle weights before v0-fan
triangle delivery. Existing ``CornerNormalMesh.from_smooth_mesh`` and preview
fallbacks retain their area-weighted behavior; this is an explicit new policy.

.. doctest::

   >>> from waxworks.models.primitives import Box
   >>> from waxworks.mesh import PolygonNormals
   >>> from waxworks.actions import AssetActions
   >>> from waxworks.di import WaxworksConfig, build_injector
   >>> actions = build_injector(WaxworksConfig()).inject(AssetActions)
   >>> cage = Box(size_m=(2, 2, 2)).control_mesh().with_vertex_set("control")
   >>> recipe = cage.normal_modifier(smooth_faces=False)
   >>> recipe.logical_vertex_count, recipe.logical_face_count, recipe.logical_triangle_count
   (8, 6, 12)
   >>> shaded = actions.evaluate_normals(recipe)
   >>> len(shaded.materialize().canonical_mesh().vertices)
   8
   >>> len(set(shaded.corner_fans))
   24
   >>> restored = PolygonNormals.from_dict(recipe.to_dict())
   >>> actions.evaluate_normals(restored).to_dict() == shaded.to_dict()
   True

``smooth_faces=True`` broadcasts to all polygons; otherwise provide an exact bool
sequence in polygon order. ``sharp_edges`` contains unique existing undirected
canonical vertex pairs. Fans follow face-corner connectivity: flat faces, marked
edges, open boundaries and inconsistent winding stop connections. Vertex-only
contacts stay separate. A single sharp edge in a closed cyclic fan can leave a
connecting path around the other side; it does not necessarily split that fan.
Winding seams are reported and are not repaired. Edges used by more than two faces
reject. Flat faces use their polygon normal at every delivery corner.

Triangles, convex projected quads (including nonplanar quads) and existing qualified
strictly convex planar n-gons are supported. Nonplanar quads keep their established
v0 delivery diagonal; the polygon normal differs from its triangle geometric
normals. Corner angles are unsigned in[0,pi]. Reflex, folded or ambiguous corners
reject. Locally scaled Newell accumulation and normal/triangle orientation guards
use relative1e-12 thresholds, not world-space area cutoffs. A fan whose weighted
sum is at most1e-12 of accumulated angles rejects rather than choosing a fallback.
These are finite polygon normals, not exact subdivision limit normals.

Capture and each evaluation have separate ``MeshTopologyBudget`` bounds. Evaluation
and independent kernel-output validation share a deadline/cancellation callback.
Validation reconstructs the requested fan partition and polygon-angle sums;
backend normals must agree within1e-6per component, in addition to being unit
vectors within1e-6. Blocking kernels cannot be forcibly preempted.
Hard ceilings are100k canonical vertices,200k triangles/600k delivery corners and
1M expanded named memberships; lower caller limits apply. Invalid data/results
raise ``ValueError`` and cooperative stops raise ``MeshTopologyStopped`` atomically.
The injected ``PolygonNormalKernel`` is selected by
``WaxworksConfig.get_polygon_normal_kernel_class``. The Python reference requires
no NumPy, graphics application or network. No GPU performance claim is supplied.

The result preserves exact canonical coordinates, delivery indices and named sets,
including empty names, and supplies polygon/corner/fan lineage. Geometry/policy
hashes are separate; the source hash binds both. ``materialize()`` returns fresh
``CornerNormalMesh`` delivery. Export may split render corners without creating
new canonical/control vertices. Unsupported richer attributes reject. Face flags
and edges belong to the captured normal modifier; automatic transport through
later topology edits is unimplemented.

``assets mesh-normals --input normals.json`` evaluates that captured recipe through
the same action. Keep subdivision controls and shading sharpness separate:

.. doctest::

   >>> surface = cage.subdivision_modifier(levels=1)
   >>> evaluated = actions.evaluate_subdivision(surface).materialize()
   >>> all(len(face) == 4 for face in evaluated.faces)
   True
   >>> normal_recipe = evaluated.normal_modifier(smooth_faces=True)
   >>> output = actions.evaluate_normals(normal_recipe).materialize()
   >>> len(cage.vertices), len(output.canonical_mesh().vertices)
   (8, 26)

The cage remains source data; finite evaluated polygons precede normal generation
and triangulation. Subdivision crease edges are not automatically normal-fan
separators: pass an explicit policy in the evaluated domain. A CSG/sculpt triangle
mesh already has triangle ownership; normal evaluation cannot recover prior quads
or an economical cage. Actual tutorial shading, camera and visual agreement need
separate attributed comparisons and do not follow from these fixtures.


For a nonlinear displacement field, refinement must precede evaluation of the
field at the new original-space samples. Refining an already displaced surface
preserves its existing piecewise-linear errors. The local-refinement tests use
an original thin prism and a known quadratic height function: compare delivered
normals with its analytic differential and heights with interior samples. These
qualify representation behavior, not a source character or a general maximum
error certificate. Private studies must also inspect transition faces and retain
independent final-solid and visual checks.


Explicit shared-edge splitting
--------------------------------

``AssetActions.split_mesh_edges(source, edges)`` splits requested existing edges
exactly once. Pass a bounded list/tuple of builtin integer ID pairs. Reversed and
duplicate requests canonicalize after raw-count validation. Each edge receives
one shared midpoint; conforming triangle templates allocate no additional points.
Original coordinates, order, IDs and named sets remain exact. New membership is
opt-in, and result ancestry records parent edges and source faces. Empty input is
an independent identity. Input must satisfy the existing closed triangle surface
boundary; richer attributes are not silently transported. The checked action
verifies the returned midpoints, canonical memberships, owners, orientation and
represented source surface even with a replacement kernel.

.. doctest::

   >>> split = actions.split_mesh_edges(original, [(0, 1), (1, 0)], vertex_set_name="samples")
   >>> split.to_dict()["diagnostics"]["generated_vertices"]
   1
   >>> split.materialize().vertices[:8] == original.vertices
   True
   >>> split.materialize().vertex_set("samples").indices
   (8,)

``assets split-mesh-edges --input triangles.json --edges edge-pairs.json`` runs
the same checked action. Count preflight, cooperative cancellation and the full
capture/kernel/validation time share a bounded operation. Unsupported or invalid
requests fail without output. This operation is not a recursive remesher or an
automatic character repair. It lets an independently qualified recipe request
specific samples and reassess its own error after every pass.

Declare what a mesh comparison means
------------------------------------

``MeshComparisonIntent`` separates prescribed material-point correspondence from
surface-form agreement. The former requires material distance and a bound mapping
identity; the latter requires both directed surface distances. A normal projection
is only a diagnostic. Neither a small projected residual nor a large tangential
residual establishes the nearest distance to a bounded target surface.

.. doctest::

   >>> from waxworks.mesh import MeshComparisonIntent, MeshComparisonGoal, MeshObjectKind
   >>> intent = MeshComparisonIntent(
   ...     goal=MeshComparisonGoal.SURFACE_FORM, domain="jaw / neutral / world metres",
   ...     object_kind=MeshObjectKind.OPEN_PATCH, position_tolerance_m=0.001)
   >>> assessment = intent.assess(candidate_hash="a"*64, target_hash="b"*64,
   ...     baseline_hash="c"*64, measurements=())
   >>> assessment.status.value
   'incomplete'
   >>> assessment.missing[:2]
   ('candidate-to-target-distance', 'target-to-candidate-distance')

Supply typed ``MeshComparisonMeasurement``, ``MeshValidityEvidence`` and
``MeshIdentityEvidence`` receipts to assess measured results. Bind each to the
exact candidate/target and region/frame domain; bind identity to the expected
baseline and material evidence to ``mapping_hash``. Metre tolerances are explicit;
convert study units before constructing evidence. Optional normal criteria require
the appropriate geometric-normal domain. Shading normals and original-normal
rotation cannot substitute. Object kind must match the intent: producer checks
must concern the declared open patch or closed solid.

``MeshIdentityRequirement.PRESERVE`` requires existing IDs and named sets to remain
intact, while allowing coordinates to move. ``EXPLICIT_REMAP`` permits changed
identity only with an actual correspondence receipt/hash, a verified remap and
verified named-set treatment. Selecting it performs no remeshing or remapping.

The assessment checks declarations, not their truth or producing algorithms.
Validity and identity checks remain separate from similarity. A demonstrated
violation returns ``fail`` while retaining missing evidence; absent requirements
return ``incomplete``. A passing assessment retains ``sampled`` scope whenever any
required receipt is sampled. Exclusions and unmatched observations keep coverage
incomplete. This API does not estimate distances, certify surfaces, edit meshes,
choose a backend or establish production visual acceptance.

Selection-based functional editing
----------------------------------

``PolygonMesh.edit()`` captures a ``MeshEdit`` value with all vertices initially
selected. Each selection, transform or naming step returns a new context; earlier
branches remain usable. This is eager functional editing. ``materialize()``
returns a fresh polygon mesh, and does not execute a deferred command graph.
Edits act on the explicit source coordinates. A control cage is edited in cage
coordinates; the context does not infer effective subdivision-surface positions.

.. doctest::

   >>> from waxworks.mesh import PolygonMesh, VertexIndices, VertexSet
   >>> panel = PolygonMesh("panel", "clay",
   ...     [(0,0,0), (1,0,0), (0,1,0)], [(0,1,2)], {"tip": [1]})
   >>> selected = panel.edit().select(VertexSet("tip"))
   >>> raised = selected.translated((0,0,.2)).store_selection("worked")
   >>> raised.materialize().vertices[1]
   (1.0, 0.0, 0.2)
   >>> selected.materialize().vertices[1], panel.vertices[1]
   ((1, 0, 0), (1, 0, 0))
   >>> raised.selected_vertices().indices
   (1,)
   >>> raised.materialize().vertex_set("worked").indices
   (1,)

``select()`` replaces the active IDs, using existing ``VertexIndices``,
``VertexSet``, ``VertexBox`` or ``None`` selectors. Names and boxes resolve when
selected against that context's geometry. Transforms and ``store_selection()``
retain those resolved IDs. Set storage uses existing add/union or remove rules;
it never silently expands the active selection. Existing ``VertexIndices`` set
algebra composes selections without a second expression language.

``translated()``, ``scaled()`` and ``rotated()`` reuse existing validation, units,
reflection behavior and source-preserving geometry. Scale/rotation pivots are
explicit evaluated-coordinate metres, defaulting to the origin. There is no
implicit selection median or view/local coordinate frame. Empty selection remains
a fresh no-op. No group is implicitly created by an edit.

A qualified loop cut deliberately selects just its newly created loop:

.. doctest::

   >>> from waxworks.models import Cylinder
   >>> cage = Cylinder(1, 2).control_mesh(12)
   >>> cut = cage.edit().loop_cut((1, 13), fraction=.4, vertex_set_name="support")
   >>> cut.selected_vertices().indices
   (26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37)
   >>> shaped = cut.scaled((.8,.8,1), pivot_m=(0,0,-.2)).materialize()
   >>> shaped.vertices[:26] == cage.vertices
   True
   >>> shaped.vertex_set("support").indices == cut.selected_vertices().indices
   True

The current seed edge determines traversal independently of the active vertex
selection. Existing-name capture union/removal is separate from new-loop selection.
All old IDs/coordinates and memberships remain intact. ``LoopCutBudget`` bounds
capture, the underlying cut and result validation with cooperative cancellation/
deadline checks. Only qualified closed planar quad strips are supported; this
does not qualify loop cutting on an evaluated sculpted or Boolean-cut jaw.

``AssetActions.edit_mesh()`` exposes the same context to application workflows.
The existing CLI loop-cut command and this context delegate to the same polygon
operation. There is no serialized edit-command language or new CLI chain parser.
Materialize before handing a result to existing subdivision, symmetry, CSG,
shading or service-backed modifier actions. Those explicit boundaries remain.
General topology remapping, brush paths, semantic ridge/valley construction,
undo/history persistence and GPU execution are separate work.


The design target for subsequent intentions is a recipe that reads like concise
modelling narration: create and place a mass, trim its planes, add support, taper
an identified region, then blend a specified feature. Keep named dimensions and
reference measurements separate from that readable sequence. The current edit
context supplies selection-based operators; general feature verbs require their
own geometry implementation and evidence before becoming public operations.


Explicit falloff hook updates
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``HookStroke`` applies one explicit metric drag with transverse contraction or
expansion. ``magnify=0.5`` is neutral. Optional uniformly spaced radial samples
use linear interpolation on normalized radius; endpoints must be exactly1/0.
The caller composes current-state updates and supplies each centre. No cursor
projection, automatic symmetry, elastic continuum or source brush parity is
implied. Existing caps and guards report when they modify the requested response.

.. doctest::

   >>> from waxworks.mesh import HookStroke, SurfaceDistance
   >>> hook = HookStroke(seed_vertex=0, centre_m=(0, 0, 1),
   ...     distance_mode=SurfaceDistance.EUCLIDEAN,
   ...     radius_m=2, translation_m=(0, 0.02, 0),
   ...     falloff_samples=(1, 0.5, 0))
   >>> HookStroke.from_dict(hook.to_dict()) == hook
   True

Explicit Clay Strips and brush heads
------------------------------------

``ClayStripsStroke`` operates on a supplied plane and orthonormal frame. The
nominal ``radius_m`` is a lateral half-width, unchanged when the brush head is
replaced. A signed offset and inversion define the active normal-depth band.
Its parabolic depth response multiplies lateral head influence once. This is
one native dab through ``AssetActions.sculpt_mesh`` and the existing JSON CLI;
plane estimation, pressure, cursor interpolation and topology are not inferred.

``RoundedSquareBrushHead`` retains a full inner square with rounded corners and
an explicit edge curve. ``GaussianBrushHead`` is optional: with its defaults,
sigma is half the nominal radius and support extends to1.5times that radius.
A cubic taper over the final half-sigma makes both value and first radial
derivative vanish at the cutoff. Changing heads can change integrated influence;
peak normalization does not equalize displaced volume. Compare strength and
spacing separately. These options currently apply to explicit Clay Strips;
legacy stroke defaults and serialized identities stay unchanged.

.. doctest::

   >>> from waxworks.mesh import ClayStripsStroke, GaussianBrushHead, SurfaceDistance
   >>> strip = ClayStripsStroke(seed_vertex=0, radius_m=.1,
   ...     centre_m=(0,0,0), normal_m=(0,0,1), tangent_m=(1,0,0),
   ...     plane_offset_m=.018, distance_mode=SurfaceDistance.EUCLIDEAN,
   ...     brush_head=GaussianBrushHead())
   >>> strip.brush_head.support_extent
   1.5
   >>> strip.brush_head.influence(1.1, 0) > 0
   True

Original synthetic Blender5.2.2 fixture measurements qualify the explicit response
at every prefix, including a held-out grid. Their coherent orthographic viewport
and explicit supplied-location configuration are part of that evidence. They do
not establish arbitrary viewport reconstruction, historical strength equivalence,
local-plane policies, auto-smoothing, adaptive topology or character acceptance.


Inward shells with supplied directions
--------------------------------------

One open triangle/quad disk can become a fixed-outer shell. Supply explicit
unit outward directions and thickness in metres; the modifier retains the outer
coordinates and appends inward-offset copies. It reverses inner faces and closes
one boundary with quads. New IDs inherit no old groups. This is useful for radial
sphere halves and planar patches; automatic normals and general Solidify parity
are outside this contract. The surface extra supplies static solid validation.

.. doctest::

   >>> from waxworks.mesh import PolygonMesh
   >>> patch = PolygonMesh('patch', 'clay', [(0,0,0),(1,0,0),(0,1,0)], [(0,1,2)])
   >>> shell = patch.inward_shell_modifier(thickness_m=.02, directions=[(0,0,1)]*3)
   >>> shell.stored_vertex_count, shell.logical_vertex_count
   (3, 6)
   >>> shell.materialize().vertices[-1]
   (0.0, 1.0, -0.02)

Use ``AssetActions.evaluate_shell`` to execute the same captured operation in
application workflows. CPU only; no CLI adapter is supplied for this narrow
increment. Materialization rejects degenerate, inward or intersecting output
under the existing static predicate. Offsetting by a displacement length does
not establish constant shortest-distance thickness or other-object clearance.

Scoped area-plane Scrape
-------------------------

``AreaScrapeBrush`` represents active vertex-sampled planing dabs. The caller
supplies a view-facing direction, sampling radius factors, curve and overlap
factor. Its footprint is centred on the sampled plane, with squared UI strength.
``accumulate=False`` retains original gesture samples across a brush path;
``True`` samples accepted current geometry. Existing ``ScrapeBrush`` remains the
face-centroid estimator, and ``PlaneScrapeBrush`` retains an authored fixed plane.

The offline original slab fixtures cover a migrated installed reference subset:
one-sided height1/depth0, no pressure, stabilization, tilt or adaptive topology.
They do not reconstruct interactive spacing or the instructor's cursor events.
Caps and geometric delivery safeguards are separately observable.
