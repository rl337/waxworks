"""Parameterized, mesh-only model families."""

from waxworks.models.base import MeshObject
from waxworks.models.detail import (
    AdaptableDetailObject,
    DetailContext,
    DetailLevel,
    DetailProfile,
    SceneRole,
)
from waxworks.models.mesh_primitives import Cylinder, UVSphere
from waxworks.models.mesh_transform import MeshTransform
from waxworks.models.quad_sphere import QuadSphere
from waxworks.models.rod_shell import Rod, Shell
from waxworks.models.sphere_layout import (
    QuadSphereLayout,
    RadialCubeLayout,
    SpherifiedCubeLayout,
)
from waxworks.models.subdivision_primitives import (
    Sphere,
    SubdivisionBox,
    SubdivisionCylinder,
    SubdivisionPrimitive,
    SubdivisionSphere,
)

__all__ = [
    "QuadSphereLayout",
    "RadialCubeLayout",
    "SpherifiedCubeLayout",
    "AdaptableDetailObject",
    "DetailContext",
    "DetailLevel",
    "DetailProfile",
    "SceneRole",
    "Sphere",
    "SubdivisionPrimitive",
    "SubdivisionBox",
    "SubdivisionSphere",
    "SubdivisionCylinder",
    "MeshObject",
    "Rod",
    "Shell",
    "Cylinder",
    "UVSphere",
    "QuadSphere",
    "MeshTransform",
]
