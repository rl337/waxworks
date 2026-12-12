# Parameterized mesh object model

## Scope and source of inspiration

Adapted from the sibling Efficio working tree: `efficio/objects/base.py`,
`objects/gears/base.py`, `objects/primitives.py`, and its parameterized-objects
workflow. Reuse the design principles, not Efficio's CSG implementation or units.
Waxworks remains metres, right-handed Z up internally.

- **MESH-01:** Waxworks MUST construct explicit mesh topology. No CSG solids,
  boolean construction trees or CAD backend dependencies. Subdivision-surface
  modelling belongs here; Efficio owns constructive solid geometry.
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
