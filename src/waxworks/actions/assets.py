"""Asset application workflows, independent of CLI arguments and output streams."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from waxworks.asset_pack.pack_builder import AssetPackBuilder
from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.compile_foundry_request import compile_foundry_request
from waxworks.assets.meta_object import SceneLook
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.base import MeshObject
from waxworks.models.mesh_batch import (
    MeshBatchBudget,
    MeshBatchResult,
    MeshBatchService,
    MeshInstance,
)
from waxworks.models.mesh_modifiers import AffineMesh, MirroredMesh
from waxworks.models.mesh_plane import MeshPlane
from waxworks.models.mesh_transform import MeshTransform
from waxworks.models.polygon_mesh import LoopCutBudget, PolygonMesh
from waxworks.models.quad_sphere import QuadSphere, QuadSphereMesh
from waxworks.models.sphere_layout import QuadSphereLayout
from waxworks.rendering.backends import WebGLBackend


class AssetActions:
    """Compose real catalog, compilation, look, preview and export operations."""

    def __init__(self, catalog: AssetCatalog, packs: AssetPackBuilder, webgl: WebGLBackend, transforms: MeshBatchService, quad_sphere_layout: QuadSphereLayout):
        self.webgl = webgl
        self.catalog = catalog
        self.packs = packs
        self.transforms = transforms
        self.quad_sphere_layout = quad_sphere_layout

    def list(self) -> dict:
        """Return curated asset/scene IDs; no filesystem writes."""
        return dict(
            assets=[a.asset_id for a in self.catalog.assets],
            scenes=[s.scene_id for s in self.catalog.scenes],
        )

    def mesh(self, model: MeshObject, segments: int = 64, *, transform: MeshTransform | None = None, vertex_set_name: str | None = None, membership: str = "add") -> list[Mesh]:
        """Evaluate a typed static model to fresh metric, Z-up triangle parts.

        Args:
            model: A MeshObject recipe.
            segments: Integer resolution from 12 to 256, forwarded to the model.
            transform: Optional MeshTransform applied eagerly to each result.
            vertex_set_name: Optional explicit name capturing all generated part
                vertices. Each part owns its set; omission creates no set.
            membership: add unions; remove subtracts, retaining an empty new set.

        Returns:
            Nonempty named Mesh parts; no files, renderer or catalog lookup.

        Raises:
            ValueError: Unsupported model, empty parts or invalid model inputs.
            Model-specific validation errors propagate. This does not merge,
            rig or certify collision freedom of the returned parts.
        """
        from waxworks.models.base import validate_segments

        if not isinstance(model, MeshObject):
            raise ValueError("Expected a MeshObject")
        validate_segments(segments)
        parts = model.mesh(segments)
        if not parts or any(not isinstance(p, Mesh) or not p.vertices or not p.triangles for p in parts):
            raise ValueError("Model must return nonempty Mesh parts")
        return [p.transformed(transform if transform is not None else MeshTransform(), vertex_set_name=vertex_set_name, membership=membership) for p in parts]

    def delete_mesh_vertices(self, source: Mesh, vertices, *, vertex_set_name: str | None = None, membership: str = "add") -> Mesh:
        """Delete selected vertices and incident faces through the core Mesh contract.

        Selectors are VertexIndices/Box/Set or None/all. Preserve units, material,
        survivor order and remapped named sets; retain isolated vertices and empty
        sets. Invalid/nonempty-contract-breaking output raises ValueError without
        modifying source. No hole repair, renderer, files or kernel is invoked.
        Optional destination membership has no surviving affected IDs for pure
        deletion, so it preserves the remapped destination or creates it empty.
        """
        if type(source) is not Mesh:
            raise ValueError("Expected a plain Mesh source")
        return source.deleted_vertices(vertices, vertex_set_name=vertex_set_name, membership=membership)

    def transform_meshes(self, sources: list[Mesh], instances: list[MeshInstance], *, budget: MeshBatchBudget | None = None) -> MeshBatchResult:
        """Snapshot and transform many static mesh instances through the injected kernel.

        Sources and offsets use metres/Z-up; instances index source slots and hold
        MeshTransform values. The result identifies the actual backend, precision,
        counts and elapsed stage seconds. No files, remote execution or implicit
        GPU selection occur. ValueError rejects malformed/oversized inputs;
        MeshTransformStopped reports deadline/cancellation. Kernel errors propagate.
        Output meshes are independent; the source and sibling results are unchanged
        by later output mutation. Default limits come from a new MeshBatchBudget.
        """
        return self.transforms.transform(sources, instances, budget)

    def loop_cut_mesh(self, source: PolygonMesh, seed_edge: tuple[int, int], *, fraction: float = .5, vertex_set_name: str | None = None, membership: str = "add", budget: LoopCutBudget | None = None) -> PolygonMesh:
        """Insert a closed planar quad-strip loop through the shared polygon API.

        Positions are metres/Z-up. fraction is relative to the directed seed
        edge and lies strictly in(0,1). Old IDs/sets remain unchanged; optional
        destination captures new IDs with add/remove semantics. Explicitly
        triangulate the returned editable mesh for render/export. Invalid or
        unsupported topology/budgets raise ValueError; cancellation/deadline
        raises LoopCutStopped. No source mutation, files, GPU or network work.
        """
        if type(source) is not PolygonMesh:
            raise ValueError("Expected an explicit PolygonMesh source")
        return source.loop_cut(seed_edge, fraction=fraction, vertex_set_name=vertex_set_name, membership=membership, budget=budget)

    def bisect_mesh(self, source: PolygonMesh, plane: MeshPlane, *, keep="positive", fill=True, cap_mode="convex", quad_mode="planar", tolerance_m=1e-9, vertex_set_name=None, membership="add", budget=None) -> PolygonMesh:
        """Execute a bounded evaluated polygon bisect through the shared mesh API.

        Metres/Z-up, explicit plane/kept side, optional one cap. cap_mode is
        convex by default or explicit star (strict fan about boundary mean); see
        PolygonMesh.bisected for qualification/limits. quad_mode defaults to planar;
        explicit piecewise clips local delivery triangles, keeping untouched
        quads. This
        allocates editable geometry and remaps sets, with optional affected-ID
        capture. MeshTopologyBudget bounds input/output and cooperative time.
        ValueError rejects invalid/unsupported input; MeshTopologyStopped reports
        deadline/cancellation. No files, source mutation, renderer or GPU work.
        """
        if type(source) is not PolygonMesh:
            raise ValueError("Expected an explicit PolygonMesh source")
        return source.bisected(plane, keep=keep, fill=fill, cap_mode=cap_mode, quad_mode=quad_mode, tolerance_m=tolerance_m, vertex_set_name=vertex_set_name, membership=membership, budget=budget)

    def symmetry_modifier(self, source: PolygonMesh, plane: MeshPlane | None = None, *, source_side="positive", tolerance_m=1e-9, vertex_set_name=None, membership="add", budget=None) -> MirroredMesh:
        """Build a captured mirror recipe without allocating reflected XYZ.

        Metres/Z-up; default plane X=0. Capture/clip the chosen half and validate
        logical closed topology. Named source sets remap; new mirror IDs inherit
        none. Explicitly materialize_mesh for editable positions. Logical output
        limits apply now; ValueError/MeshTopologyStopped follow the core method.
        No source mutation, files, renderer, GPU or evaluated-position cache.
        """
        if type(source) is not PolygonMesh:
            raise ValueError("Expected an explicit PolygonMesh source")
        return source.symmetry_modifier(plane, source_side=source_side, tolerance_m=tolerance_m, vertex_set_name=vertex_set_name, membership=membership, budget=budget)

    def quad_sphere_modifier(self, *, radius_m=.1, divisions=64, layout: QuadSphereLayout | None = None, vertex_set_name=None, membership="add", budget=None) -> QuadSphereMesh:
        """Create a strategy-selected quad-sphere recipe without evaluated XYZ.

        Radius is positive finite metres; divisions1..256 counts cube-edge cells.
        Omitted layout uses the constructor-injected default; an explicit
        QuadSphereLayout overrides it. The model captures layout.snapshot().
        Complete output and optional named generation obey MeshTopologyBudget.
        ValueError rejects invalid input/limits; MeshTopologyStopped reports
        cooperative cancellation/deadline. No files, source geometry or GPU work.
        """
        return QuadSphere(radius_m, self.quad_sphere_layout if layout is None else layout).mesh_modifier(divisions=divisions,vertex_set_name=vertex_set_name,membership=membership,budget=budget)

    def materialize_mesh(self, source: MirroredMesh | AffineMesh | QuadSphereMesh, *, budget=None) -> PolygonMesh:
        """Explicitly allocate an independent editable mesh from a typed modifier.

        Caller MeshTopologyBudget bounds complete output, generation and actual
        coordinate/face validation. ValueError rejects wrong types, overflow or
        collapse; MeshTopologyStopped reports cooperative deadline/cancellation.
        No partial output, persistent cache, files, renderer or GPU work.
        """
        if type(source) not in (MirroredMesh, AffineMesh, QuadSphereMesh):
            raise ValueError("Expected MirroredMesh, AffineMesh or QuadSphereMesh")
        return source.materialize(budget=budget)

    def show(self, *, asset_id: str | None = None, scene_id: str | None = None) -> dict:
        """Return one definition; ambiguous/unknown selectors raise AssetCompileError."""
        if bool(asset_id) == bool(scene_id):
            raise AssetCompileError(
                "ambiguous_request",
                "show needs exactly one of --asset-id or --scene-id",
            )
        return (
            self.catalog.asset(asset_id).to_dict()
            if asset_id
            else self.catalog.scene(scene_id).to_dict()
        )

    def instantiate(self, request: dict[str, Any]) -> dict:
        """Compile typed/JSON source inputs into a manifest; invalid inputs raise AssetCompileError."""
        return compile_foundry_request(self.catalog, request)

    def preview(self, output: Path, segments: int = 64) -> Path:
        """Write an offline mesh viewer and OBJs; invalid dimensions raise ValueError."""
        return self.webgl.preview(self.catalog, output, segments)

    def build_pack(
        self, output: Path, *, segments: int = 64, include_obj: bool = False
    ) -> Path:
        """Build an attributed GLB ZIP without publication; IO/validation errors propagate."""
        return self.packs.build(output, segments=segments, include_obj=include_obj)

    def produce_look(
        self, look: SceneLook, scene_manifest: dict, overrides: dict | None = None
    ) -> dict:
        """Produce a look document using its public parameter contract; no render or writes."""
        return look.produce(scene_manifest, overrides)
