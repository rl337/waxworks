"""Discoverable explicit-mesh API with eager edits and named deferred modifiers.

MeshObject recipes live in waxworks.models. Materialize all their named parts,
then use Mesh.translated/rotated/scaled/transformed. This namespace preserves the
existing Mesh implementation location without imposing a legacy import on callers.
PolygonMesh modifier methods distinguish logical IDs from explicit materialize()
allocation; existing eager geometry methods retain their return contracts.
"""

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.corner_normal_mesh import CornerNormalMesh
from waxworks.models.cylinder_caps import CenterFanCaps, CylinderCaps, PolygonCaps
from waxworks.models.mesh_batch import (
    MeshBatchBudget,
    MeshInstance,
    MeshTransformStopped,
)
from waxworks.models.mesh_brush import (
    BrushDab,
    BrushStrokeFailed,
    BrushStrokePath,
    BrushStrokeResult,
    CreaseBrush,
    ScrapeBrush,
    SculptBrush,
    SmoothBrush,
)
from waxworks.models.mesh_comparison import (
    MeshAssessmentStatus,
    MeshComparisonAssessment,
    MeshComparisonGoal,
    MeshComparisonIntent,
    MeshComparisonMeasurement,
    MeshEvidenceScope,
    MeshIdentityEvidence,
    MeshIdentityRequirement,
    MeshMeasurementKind,
    MeshObjectKind,
    MeshValidityEvidence,
)
from waxworks.models.mesh_edit_context import MeshEdit
from waxworks.models.mesh_modifiers import AffineMesh, MirroredMesh
from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_selection import VertexBox, VertexIndices, VertexSet
from waxworks.models.mesh_surface import (
    CreaseStroke,
    DrawStroke,
    FairingStroke,
    GrabStroke,
    HookStroke,
    PythonSurfaceKernel,
    ScrapeStroke,
    SmoothResponse,
    SmoothStroke,
    SurfaceDistance,
    SurfaceKernel,
    SurfaceNormalWeight,
    SurfaceResult,
    SurfaceStroke,
)
from waxworks.models.mesh_tessellation import (
    BoundaryOnlyTessellation,
    TessellationResult,
)
from waxworks.models.mesh_transform import MeshTransform
from waxworks.models.mesh_union import (
    ManifoldUnionKernel,
    MeshUnion,
    MeshUnionBudget,
    MeshUnionError,
    MeshUnionKernel,
    MeshUnionResult,
    MeshUnionStopped,
    UnionOperand,
)
from waxworks.models.polygon_mesh import (
    LoopCutBudget,
    LoopCutStopped,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
)
from waxworks.models.polygon_normals import (
    PolygonNormalEvaluation,
    PolygonNormalKernel,
    PolygonNormals,
    PythonPolygonNormalKernel,
)
from waxworks.models.quad_sphere import QuadSphereMesh
from waxworks.models.subdivision_surface import (
    PythonSubdivisionKernel,
    SubdivisionEvaluation,
    SubdivisionKernel,
    SubdivisionSurface,
)

__all__ = [
    "MeshEdit",
    "MeshAssessmentStatus",
    "MeshComparisonAssessment",
    "MeshComparisonGoal",
    "MeshComparisonIntent",
    "MeshComparisonMeasurement",
    "MeshEvidenceScope",
    "MeshIdentityEvidence",
    "MeshIdentityRequirement",
    "MeshMeasurementKind",
    "MeshObjectKind",
    "MeshValidityEvidence",

    "PolygonNormals", "PolygonNormalKernel", "PythonPolygonNormalKernel", "PolygonNormalEvaluation",
    "FairingStroke",
    "DrawStroke",
    "SurfaceStroke", "SmoothStroke", "SmoothResponse", "ScrapeStroke", "GrabStroke", "HookStroke", "CreaseStroke",
    "SurfaceKernel", "PythonSurfaceKernel", "SurfaceResult",
    "BrushDab", "BrushStrokeFailed", "BrushStrokePath", "BrushStrokeResult",
    "SculptBrush", "SmoothBrush", "CreaseBrush", "ScrapeBrush", "SurfaceDistance", "SurfaceNormalWeight",
    "CylinderCaps", "CenterFanCaps", "PolygonCaps",
    "BoundaryOnlyTessellation", "TessellationResult",
    "CornerNormalMesh", "MeshUnion", "UnionOperand", "MeshUnionBudget",
    "MeshUnionKernel", "ManifoldUnionKernel", "MeshUnionResult",
    "MeshUnionError", "MeshUnionStopped",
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
