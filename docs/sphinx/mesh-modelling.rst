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

``PolygonMesh`` stores authoritative triangle/quad face cycles. It is distinct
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
