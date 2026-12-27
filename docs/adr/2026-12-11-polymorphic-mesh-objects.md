# Polymorphic mesh objects inspired by Efficio

CSG ownership only: superseded by [clean-mesh CSG](2026-12-27-clean-mesh-csg.md).
The original decision below is retained as history; its other decisions stand.

## Decision

Use semantic inheritance and typed parameterized constructors for Waxworks models.
The public object contract produces explicit mesh geometry. Use composition for
owned parts and keep numerical helpers internal. CSG remains exclusively outside
Waxworks's scope.

## Context and alternatives

Efficio's object/family/concrete-instance separation is a useful sibling pattern.
Waxworks currently centralizes container differences in name-based helper branches.
Extending that dispatcher would make new object types require unrelated edits.
A class per fixed-size preset would instead duplicate geometry and overconstrain
parameters. Semantic families with parameterized instances avoid both problems.

## Consequences

Preview and export share resolved objects; validation and material roles remain
explicit. Migration must preserve existing container geometry while removing name
checks. Subdivision requires an editable topology contract, not simply a renamed
triangle buffer. No Efficio/CadQuery dependency is added.

See [mesh object requirements](../requirements/mesh-object-model.md) for the
proposed hierarchy and staged acceptance plan. Implementation is pending.
