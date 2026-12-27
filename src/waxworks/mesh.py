"""Discoverable explicit-mesh API with eager edits and named deferred modifiers.

MeshObject recipes live in waxworks.models. Materialize all their named parts,
then use Mesh.translated/rotated/scaled/transformed. This namespace preserves the
existing Mesh implementation location without imposing a legacy import on callers.
PolygonMesh modifier methods distinguish logical IDs from explicit materialize()
allocation; existing eager geometry methods retain their return contracts.
"""

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.mesh_batch import (
    MeshBatchBudget,
    MeshInstance,
    MeshTransformStopped,
)
from waxworks.models.mesh_modifiers import AffineMesh, MirroredMesh
from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_selection import VertexBox, VertexIndices, VertexSet
from waxworks.models.mesh_transform import MeshTransform
from waxworks.models.polygon_mesh import (
    LoopCutBudget,
    LoopCutStopped,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
)
from waxworks.models.quad_sphere import QuadSphereMesh
from waxworks.models.subdivision_surface import (
    PythonSubdivisionKernel,
    SubdivisionEvaluation,
    SubdivisionKernel,
    SubdivisionSurface,
)

__all__ = [
    "SubdivisionSurface",
    "SubdivisionKernel",
    "PythonSubdivisionKernel",
    "SubdivisionEvaluation",
    "Mesh",
    "MeshTransform",
    "VertexBox",
    "VertexIndices",
    "VertexSet",
    "PolygonMesh",
    "MeshPlane",
    "MirroredMesh",
    "AffineMesh",
    "QuadSphereMesh",
    "MeshTopologyBudget",
    "MeshTopologyStopped",
    "LoopCutBudget",
    "LoopCutStopped",
    "MeshBatchBudget",
    "MeshInstance",
    "MeshTransformStopped",
]
