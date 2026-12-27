# Tutorial-led native mesh foundations

CSG ownership only: superseded by [clean-mesh CSG](2026-12-27-clean-mesh-csg.md).
The original decision below is retained as history; its other decisions stand.

Richard requests reusable Waxworks capabilities as the Blender Studio modelling
tutorial proceeds, with Remnant integration afterwards. Existing private repair
and primitive-character drafts are paused, not adopted as core capabilities.

Initial direct lesson inspection establishes spheres, cylinders and static object
transforms. The primary investigated MeshObject, Mesh, WeightedMesh, Rod/Shell,
the action/CLI contract and documentation gates before consulting Astra.

Adopt dedicated typed sphere/cylinder MeshObjects and typed MeshTransform values,
evaluated through AssetActions.mesh. Reuse the explicit lathe
kernel only after closed-topology/winding tests. Do not introduce a document,
selection, sculpt or polygon-cage abstraction before the next operation defines
its requirements. Tutorial fidelity and usability remain separate from numerical
mesh validity. No Blender integration or studio geometry is introduced.

Use explicit assets mesh-sphere and mesh-cylinder commands at the current CLI's
supported dispatch depth. Domain objects remain injector-agnostic; application
actions are shared through WaxworksConfig. Multi-part composition belongs in the
example recipe, with separate overlapping parts rather than implied union.

Astra recommended this minimal increment and warned about pole duplication,
reflection winding, rotation order, transform composition/shear, and static
geometry versus binding semantics. Following Richard's functional API request,
put operations on the evaluated Mesh, with a stable waxworks.mesh import.
Methods eagerly return independent geometry; the existing mutable builder
contract is retained. Recipes describe construction; Mesh describes evaluated
geometry. No competing lazy wrapper API is advertised. Chaining preserves order
without promising matrix decomposition or skeleton/weight transport.

Richard also requests potential GPU offload for large workloads, citing Reed
Bed. Reuse its resident-source/compact-parameter lesson, not the production CUDA
kernel's uniform scaling, millimetre conversion or row-vector convention. Its
87.44MB readback/14.88s wall versus1.87ms device work shows why materialization
must remain measured. Existing GPU source/transport files are unchanged.

Use MeshBatchService with a constructor-injected MeshTransformKernel, a binary64
CPU reference and Config substitution. Capture and validate unique source objects
within each request, compile one row-major3x4 column-vector matrix per instance
in metres, then execute one numerical request. Mesh methods share the same CPU
arithmetic. Return independent Mesh containers; no indefinite source cache,
custom GPU buffer layout, device handles or operation graph is introduced.
Actual GPU implementation remains open. Measure shared/distinct sources,
validation, matrix preparation, numerical execution, output allocation and JSON
encoding on identical inputs. Deadline/cancellation checks cover large inputs.

Keep a capability ledger. Full lesson review, component editing, subdivision,
brushes, remeshing, editor usability and later chapters remain open. Boolean/CSG
ownership stays with Efficio; no implicit workaround changes that boundary.
