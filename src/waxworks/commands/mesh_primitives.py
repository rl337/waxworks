"""CLI adapters for typed primitive models and static object transforms."""

import argparse
import json
import sys
from pathlib import Path

from pyiv.command import CLICommand

from waxworks.actions import AssetActions
from waxworks.mesh import (
    Mesh,
    MeshBatchBudget,
    MeshInstance,
    MeshTransformStopped,
    VertexBox,
    VertexIndices,
    VertexSet,
)
from waxworks.models import Cylinder, MeshTransform, UVSphere


class MeshSphereCommand(CLICommand):
    """Build a sphere through AssetActions.mesh and print JSON; no files written."""

    @classmethod
    def get_name(cls) -> str:
        """Return the explicit assets subcommand token."""
        return "mesh-sphere"

    @classmethod
    def get_description(cls) -> str:
        """Return the CLI help summary."""
        return "Build a metric sphere with optional static transforms (JSON)"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Declare metric dimensions, resolution and local-origin transform flags."""
        parser.add_argument("--radius-m", type=float, default=0.1)
        parser.add_argument("--segments", type=int, default=64)
        parser.add_argument(
            "--translate-m",
            type=float,
            nargs=3,
            default=(0, 0, 0),
            metavar=("X", "Y", "Z"),
        )
        parser.add_argument(
            "--rotate-deg",
            type=float,
            nargs=3,
            default=(0, 0, 0),
            metavar=("X", "Y", "Z"),
            help="Fixed X, then Y, then Z rotation, after local scale",
        )
        parser.add_argument(
            "--scale", type=float, nargs=3, default=(1, 1, 1), metavar=("X", "Y", "Z")
        )
        parser.add_argument("--vertex-set-name", default=None)
        parser.add_argument("--membership", choices=("add", "remove"), default="add")

    def _model(self, actions):
        return UVSphere(self.args.radius_m)

    def run(self) -> None:
        """Parse typed inputs, call the injected action and serialize its result."""
        try:
            transform = MeshTransform(
                tuple(self.args.translate_m),
                tuple(self.args.rotate_deg),
                tuple(self.args.scale),
            )
            actions = self.injector.inject(AssetActions)
            parts = actions.mesh(
                self._model(actions),
                self.args.segments,
                transform=transform,
                vertex_set_name=self.args.vertex_set_name,
                membership=self.args.membership,
            )
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps([p.to_dict() for p in parts], indent=2, allow_nan=False))
        self._exit_code = 0


class MeshCylinderCommand(MeshSphereCommand):
    """Build a centered capped Z-cylinder through the shared mesh action."""

    @classmethod
    def get_name(cls) -> str:
        """Return the explicit assets subcommand token."""
        return "mesh-cylinder"

    @classmethod
    def get_description(cls) -> str:
        """Return the CLI help summary."""
        return "Build a metric capped cylinder with static transforms (JSON)"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Add cylinder height to the common primitive arguments."""
        super().add_args(parser)
        parser.add_argument("--height-m", type=float, default=0.2)

    def _model(self, actions):
        return Cylinder(self.args.radius_m, self.args.height_m)


class MeshQuadSphereCommand(MeshSphereCommand):
    """Allocate one quad-sphere's triangle delivery through AssetActions.mesh."""

    @classmethod
    def get_name(cls):
        """Return the explicit eager quad-sphere token."""
        return "mesh-quad-sphere"

    @classmethod
    def get_description(cls):
        """Describe cube-edge resolution explicitly."""
        return "Allocate a quad sphere; segments counts cells per cube edge"

    @classmethod
    def add_args(cls, parser):
        """Add an optional typed layout choice; omitted uses the injected default."""
        super().add_args(parser)
        parser.add_argument("--layout", choices=("radial", "spherified"))

    def _model(self, actions):
        from waxworks.models import QuadSphere

        return QuadSphere(
            self.args.radius_m,
            actions.quad_sphere_layout
            if self.args.layout is None
            else _sphere_layout(self.args.layout),
        )


class TransformMeshesCommand(CLICommand):
    """Parse a static source/instance JSON request and call the batch action.

    Input contains sources (Mesh.to_dict values) and instances (source_index,
    optional transform with translation_m/rotation_degrees/scale, pivot_m and
    vertices). vertices is null/all, {"indices": [...]} or
    {"minimum_m": [x,y,z], "maximum_m": [x,y,z]}. At most64MiB.
    JSON parsing precedes the declared execution wall budget. Output includes
    evaluated meshes, actual backend and service stage seconds. No file writes.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the bulk-transform command token."""
        return "transform-meshes"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing help summary."""
        return "Transform a JSON batch of source meshes and instances"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Declare bounded JSON input and operation resource limits."""
        parser.add_argument("--input", type=Path, required=True)
        parser.add_argument("--max-seconds", type=float, default=30.0)
        parser.add_argument("--max-vertices", type=int, default=1_000_000)
        parser.add_argument("--max-triangles", type=int, default=2_000_000)
        parser.add_argument("--max-set-memberships", type=int, default=1_000_000)
        parser.add_argument("--max-vertex-sets", type=int, default=16_384)

    def run(self) -> None:
        """Parse typed source/instance values, execute the action and format JSON."""
        try:
            if self.args.input.stat().st_size > 64 * 1024**2:
                raise ValueError("Batch input exceeds64MiB")
            doc = json.loads(self.args.input.read_text())
            if not isinstance(doc, dict) or set(doc) != {"sources", "instances"}:
                raise ValueError("Expected sources and instances")
            sources = [Mesh(**record) for record in doc["sources"]]
            instances = []
            for record in doc["instances"]:
                if set(record) - {
                    "source_index",
                    "transform",
                    "vertices",
                    "pivot_m",
                    "vertex_set_name",
                    "membership",
                }:
                    raise ValueError("Unknown instance field")
                selector = _selector(record.get("vertices"))
                instances.append(
                    MeshInstance(
                        record["source_index"],
                        MeshTransform(**record.get("transform", {})),
                        vertices=selector,
                        pivot_m=record.get("pivot_m", (0, 0, 0)),
                        vertex_set_name=record.get("vertex_set_name"),
                        membership=record.get("membership", "add"),
                    )
                )
            budget = MeshBatchBudget(
                self.args.max_seconds,
                self.args.max_vertices,
                self.args.max_triangles,
                max_vertex_set_memberships=self.args.max_set_memberships,
                max_vertex_sets=self.args.max_vertex_sets,
            )
            result = self.injector.inject(AssetActions).transform_meshes(
                sources, instances, budget=budget
            )
        except (ValueError, TypeError, KeyError, OSError, MeshTransformStopped) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(result.to_dict(), indent=2, allow_nan=False))
        self._exit_code = 0


def _selector(record):
    if record is None:
        return None
    if type(record) is not dict:
        raise ValueError("Expected a vertex selector object")
    if set(record) == {"indices"}:
        return VertexIndices(record["indices"])
    if set(record) == {"minimum_m", "maximum_m"}:
        return VertexBox(**record)
    if set(record) == {"name"}:
        return VertexSet(record["name"])
    raise ValueError("Unknown vertex selector fields")


class DeleteMeshVerticesCommand(CLICommand):
    """Parse bounded JSON, delete selected vertices through AssetActions, print JSON.

    Request has source (Mesh.to_dict), vertices (indices/box/name or null/all),
    optional vertex_set_name and membership (add/remove). At most 64 MiB input;
    no files are written. Pure triangle deletion performs no hole repair.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the explicit assets deletion command token."""
        return "delete-mesh-vertices"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing deletion summary."""
        return "Delete vertices and incident triangles from a JSON mesh"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Declare one bounded request file."""
        parser.add_argument("--input", type=Path, required=True)

    def run(self) -> None:
        """Parse typed data, invoke the shared action and format the resulting mesh."""
        try:
            if self.args.input.stat().st_size > 64 * 1024**2:
                raise ValueError("Deletion input exceeds 64 MiB")
            record = json.loads(self.args.input.read_text())
            if type(record) is not dict or set(record) - {
                "source",
                "vertices",
                "vertex_set_name",
                "membership",
            }:
                raise ValueError("Unknown deletion request fields")
            result = self.injector.inject(AssetActions).delete_mesh_vertices(
                Mesh(**record["source"]),
                _selector(record.get("vertices")),
                vertex_set_name=record.get("vertex_set_name"),
                membership=record.get("membership", "add"),
            )
        except (ValueError, TypeError, KeyError, OSError) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(result.to_dict(), indent=2, allow_nan=False))
        self._exit_code = 0


class LoopCutMeshCommand(CLICommand):
    """Parse a bounded polygon request, call AssetActions.loop_cut_mesh, print JSON.

    Input has source (PolygonMesh.to_dict), seed_edge [a,b], optional fraction,
    vertex_set_name and membership. Parsing/JSON output are outside the operation
    budget. At most64MiB input. No files, imported mesh or GPU work are performed.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the explicit loop-cut command token."""
        return "loop-cut"

    @classmethod
    def get_description(cls) -> str:
        """Return the supported topology operation summary."""
        return "Insert a named or unnamed loop in a closed planar quad strip"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Declare polygon request and bounded execution limits."""
        parser.add_argument("--input", type=Path, required=True)
        parser.add_argument("--max-seconds", type=float, default=10.0)
        parser.add_argument("--max-vertices", type=int, default=100_000)
        parser.add_argument("--max-faces", type=int, default=100_000)
        parser.add_argument("--max-triangles", type=int, default=200_000)
        parser.add_argument("--max-set-memberships", type=int, default=1_000_000)

    def run(self) -> None:
        """Parse typed polygons/budget, invoke the injected action and print output."""
        from waxworks.mesh import LoopCutBudget, LoopCutStopped, PolygonMesh

        try:
            if self.args.input.stat().st_size > 64 * 1024**2:
                raise ValueError("Loop-cut input exceeds64MiB")
            record = json.loads(self.args.input.read_text())
            if type(record) is not dict or set(record) - {
                "source",
                "seed_edge",
                "fraction",
                "vertex_set_name",
                "membership",
            }:
                raise ValueError("Unknown loop-cut request fields")
            result = self.injector.inject(AssetActions).loop_cut_mesh(
                PolygonMesh(**record["source"]),
                record["seed_edge"],
                fraction=record.get("fraction", 0.5),
                vertex_set_name=record.get("vertex_set_name"),
                membership=record.get("membership", "add"),
                budget=LoopCutBudget(
                    max_seconds=self.args.max_seconds,
                    max_vertices=self.args.max_vertices,
                    max_faces=self.args.max_faces,
                    max_triangles=self.args.max_triangles,
                    max_vertex_set_memberships=self.args.max_set_memberships,
                ),
            )
        except (ValueError, TypeError, KeyError, OSError, LoopCutStopped) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(result.to_dict(), indent=2, allow_nan=False))
        self._exit_code = 0


class BisectMeshCommand(LoopCutMeshCommand):
    """Parse a polygon plane request and emit evaluated PolygonMesh JSON.

    Input: source, plane {point_m, normal}; optional keep, fill, cap_mode, quad_mode, tolerance_m,
    vertex_set_name, membership. At most64MiB. Parsing/encoding are outside the
    operation budget. No files are written; the result contains actual XYZ.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the evaluated plane-cut token."""
        return "bisect-mesh"

    @classmethod
    def get_description(cls) -> str:
        """Return the allocation-explicit help summary."""
        return "Bisect polygons and allocate the resulting editable mesh (JSON)"

    def _execute(self, actions, record, budget):
        from waxworks.mesh import MeshPlane, PolygonMesh

        if set(record) - {
            "source",
            "plane",
            "keep",
            "fill",
            "cap_mode",
            "quad_mode",
            "tolerance_m",
            "vertex_set_name",
            "membership",
        }:
            raise ValueError("Unknown bisect request fields")
        return actions.bisect_mesh(
            PolygonMesh(**record["source"]),
            MeshPlane(**record["plane"]),
            keep=record.get("keep", "positive"),
            fill=record.get("fill", True),
            cap_mode=record.get("cap_mode", "convex"),
            quad_mode=record.get("quad_mode", "planar"),
            tolerance_m=record.get("tolerance_m", 1e-9),
            vertex_set_name=record.get("vertex_set_name"),
            membership=record.get("membership", "add"),
            budget=budget,
        )

    def run(self) -> None:
        """Parse typed request/budget, call the shared action and encode its value."""
        from waxworks.mesh import MeshTopologyBudget, MeshTopologyStopped

        try:
            if self.args.input.stat().st_size > 64 * 1024**2:
                raise ValueError("Mesh request exceeds64MiB")
            record = json.loads(self.args.input.read_text())
            if type(record) is not dict:
                raise ValueError("Expected a mesh request object")
            budget = MeshTopologyBudget(
                self.args.max_seconds,
                self.args.max_vertices,
                self.args.max_faces,
                self.args.max_triangles,
                self.args.max_set_memberships,
            )
            result = self._execute(self.injector.inject(AssetActions), record, budget)
        except (ValueError, TypeError, KeyError, OSError, MeshTopologyStopped) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(result.to_dict(), indent=2, allow_nan=False))
        self._exit_code = 0


class UnionMeshCommand(CLICommand):
    """Evaluate a bounded captured /1 union recipe and print qualified JSON.

    Input file at most64MiB. No geometry/source files are overwritten; supervised
    temporary worker files are removed. Invalid/unsupported inputs exit1, as do
    cancellation/deadline failures; no partial result is printed.
    """

    @classmethod
    def get_name(cls):
        """Return the binary union command token."""
        return "union-meshes"

    @classmethod
    def get_description(cls):
        """Return the local union help summary."""
        return "Evaluate a captured binary solid union with named-set lineage"

    @classmethod
    def add_args(cls,parser):
        """Declare bounded recipe input and supervised execution counts/time."""
        parser.add_argument('--input',type=Path,required=True)
        parser.add_argument('--max-seconds',type=float,default=60)
        parser.add_argument('--max-vertices',type=int,default=20000)
        parser.add_argument('--max-triangles',type=int,default=40000)
        parser.add_argument('--max-set-memberships',type=int,default=1000000)

    def run(self):
        """Capture the recipe, invoke injected union action, emit qualified result."""
        from waxworks.mesh import MeshUnion, MeshUnionBudget, MeshUnionStopped

        try:
            if self.args.input.stat().st_size>64*1024**2:
                raise ValueError('Union recipe exceeds64MiB')
            recipe=MeshUnion.from_dict(json.loads(self.args.input.read_text()))
            budget=MeshUnionBudget(self.args.max_seconds,self.args.max_vertices,
                                   self.args.max_triangles,self.args.max_set_memberships)
            result=self.injector.inject(AssetActions).union_meshes(recipe,budget=budget)
        except (ValueError,TypeError,KeyError,OSError,MeshUnionStopped) as exc:
            print(str(exc),file=sys.stderr)
            self._exit_code=1
            return
        print(json.dumps(result.to_dict(),indent=2,allow_nan=False))
        self._exit_code=0


class DisplaceMeshCommand(BisectMeshCommand):
    """Parse source polygons and indexed metre vectors; emit independent geometry.

    Input: source, displacements_m; optional vertices, vertex_set_name,membership.
    Same bounded file/budget/error contract as bisect-mesh. No files written.
    """

    @classmethod
    def get_name(cls):
        """Return the explicit displacement command token."""
        return "displace-mesh"

    @classmethod
    def get_description(cls):
        """Return the metre-vector edit summary."""
        return "Displace selected polygon vertices by indexed metre vectors (JSON)"

    def _execute(self, actions, record, budget):
        from waxworks.mesh import PolygonMesh

        if set(record) - {"source", "displacements_m", "vertices",
                          "vertex_set_name", "membership"}:
            raise ValueError("Unknown displacement request fields")
        return actions.displace_mesh(PolygonMesh(**record["source"]),
            record["displacements_m"], vertices=_selector(record.get("vertices")),
            vertex_set_name=record.get("vertex_set_name"),
            membership=record.get("membership", "add"), budget=budget)


class SplitMeshByPlaneCommand(BisectMeshCommand):
    """Parse a bounded surface split request; emit polygons retaining both sides.

    Input: source, plane; optional quad_mode, tolerance_m, vertex_set_name,
    membership. Same file/budget/error contract as bisect-mesh; no cap or files.
    """

    @classmethod
    def get_name(cls):
        """Return the explicit surface-split command token."""
        return "split-mesh-by-plane"

    @classmethod
    def get_description(cls):
        """Return the surface-retention help summary."""
        return "Insert a plane boundary retaining both surface sides (JSON)"

    def _execute(self, actions, record, budget):
        from waxworks.mesh import MeshPlane, PolygonMesh

        if set(record) - {"source", "plane", "quad_mode", "tolerance_m",
                          "vertex_set_name", "membership"}:
            raise ValueError("Unknown surface split request fields")
        return actions.split_mesh_by_plane(PolygonMesh(**record["source"]),
            MeshPlane(**record["plane"]), quad_mode=record.get("quad_mode", "planar"),
            tolerance_m=record.get("tolerance_m", 1e-9),
            vertex_set_name=record.get("vertex_set_name"),
            membership=record.get("membership", "add"), budget=budget)


class SymmetryModifierCommand(BisectMeshCommand):
    """Emit a versioned virtual mirror recipe; reflected XYZ is not allocated.

    Input: source PolygonMesh; optional plane, source_side, tolerance_m,
    vertex_set_name and membership. Use materialize-mesh explicitly for XYZ.
    Same bounded file/resource/error contract as bisect-mesh.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the explicitly deferred symmetry token."""
        return "symmetry-modifier"

    @classmethod
    def get_description(cls) -> str:
        """Return the logical-geometry help summary."""
        return "Create a virtual symmetry recipe without reflected XYZ allocation"

    def _execute(self, actions, record, budget):
        from waxworks.mesh import MeshPlane, PolygonMesh

        if set(record) - {
            "source",
            "plane",
            "source_side",
            "tolerance_m",
            "vertex_set_name",
            "membership",
        }:
            raise ValueError("Unknown symmetry-modifier request fields")
        return actions.symmetry_modifier(
            PolygonMesh(**record["source"]),
            MeshPlane(**record.get("plane", {})),
            source_side=record.get("source_side", "positive"),
            tolerance_m=record.get("tolerance_m", 1e-9),
            vertex_set_name=record.get("vertex_set_name"),
            membership=record.get("membership", "add"),
            budget=budget,
        )


class MaterializeMeshCommand(BisectMeshCommand):
    """Load a versioned mirror/affine/quad-sphere recipe and allocate polygon XYZ.

    Input is the recipe itself, not a source wrapper. At most64MiB. Each load and
    materialization has the declared budget; JSON parsing/encoding is outside it.
    No generic modifier graph, code execution or files written.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the explicit allocation command token."""
        return "materialize-mesh"

    @classmethod
    def get_description(cls) -> str:
        """Return the allocation-boundary help summary."""
        return "Allocate an editable polygon mesh from a mirror, affine or quad-sphere recipe"

    def _execute(self, actions, record, budget):
        from waxworks.mesh import AffineMesh, MirroredMesh, QuadSphereMesh

        if record.get("kind") == "waxworks.mirror/1":
            source = MirroredMesh.from_dict(record, budget=budget)
        elif record.get("kind") == "waxworks.affine/1":
            source = AffineMesh.from_dict(record, budget=budget)
        elif record.get("kind") in ("waxworks.quad-sphere/1", "waxworks.quad-sphere/2"):
            source = QuadSphereMesh.from_dict(record, budget=budget)
        else:
            raise ValueError("Expected a supported versioned mesh modifier recipe")
        return actions.materialize_mesh(source, budget=budget)


class QuadSphereModifierCommand(CLICommand):
    """Create a bounded procedural quad-sphere JSON recipe; no evaluated XYZ."""

    @classmethod
    def get_name(cls):
        """Return the explicit deferred primitive token."""
        return "quad-sphere-modifier"

    @classmethod
    def get_description(cls):
        """Return the logical sphere construction summary."""
        return "Create a radial cube-grid sphere recipe without allocating positions"

    @classmethod
    def add_args(cls, parser):
        """Declare metric radius, cube-edge divisions, naming and logical limits."""
        parser.add_argument("--radius-m", type=float, default=0.1)
        parser.add_argument("--divisions", type=int, default=64)
        parser.add_argument("--layout", choices=("radial", "spherified"))
        parser.add_argument("--vertex-set-name")
        parser.add_argument("--membership", choices=("add", "remove"), default="add")
        parser.add_argument("--max-seconds", type=float, default=10)
        parser.add_argument("--max-vertices", type=int, default=100000)
        parser.add_argument("--max-faces", type=int, default=100000)
        parser.add_argument("--max-triangles", type=int, default=200000)
        parser.add_argument("--max-set-memberships", type=int, default=1000000)

    def run(self):
        """Call the injected semantic factory action, then encode its recipe."""
        from waxworks.mesh import MeshTopologyBudget, MeshTopologyStopped

        try:
            budget = MeshTopologyBudget(
                self.args.max_seconds,
                self.args.max_vertices,
                self.args.max_faces,
                self.args.max_triangles,
                self.args.max_set_memberships,
            )
            value = self.injector.inject(AssetActions).quad_sphere_modifier(
                radius_m=self.args.radius_m,
                divisions=self.args.divisions,
                layout=None
                if self.args.layout is None
                else _sphere_layout(self.args.layout),
                vertex_set_name=self.args.vertex_set_name,
                membership=self.args.membership,
                budget=budget,
            )
        except (ValueError, MeshTopologyStopped) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(value.to_dict(), indent=2, allow_nan=False))
        self._exit_code = 0


def _sphere_layout(name):
    from waxworks.models.sphere_layout import RadialCubeLayout, SpherifiedCubeLayout

    return RadialCubeLayout() if name == "radial" else SpherifiedCubeLayout()


class SubdivisionPrimitiveCommand(CLICommand):
    """Preferred new primitive workflow: sparse recipe, explicit finite evaluation.

    JSON includes the deferred recipe and CPU result. --glb explicitly writes a
    neutral delivery file. Existing sampled primitive commands retain contracts.
    """

    @classmethod
    def get_name(cls):
        """Return the preferred general primitive command token."""
        return "primitive"

    @classmethod
    def get_description(cls):
        """Describe sparse control geometry and explicit refinement."""
        return "Build a sparse subdivision primitive and evaluate finite geometry"

    @classmethod
    def add_args(cls, parser):
        """Declare cage dimensions, refinement levels and bounded CPU options."""
        parser.add_argument("--shape", choices=("box", "sphere", "cylinder"), required=True)
        parser.add_argument("--size-m", type=float, nargs=3, default=(.2,.2,.2), help="Box cage total XYZ size")
        radius = parser.add_mutually_exclusive_group()
        radius.add_argument("--radius-m", type=float, help="Nominal sphere/cylinder radius; derives the control cage")
        radius.add_argument("--cage-radius-m", type=float, help="Explicit raw control radius; old8-point sphere or cylinder")
        parser.add_argument("--height-m", type=float, default=.2)
        parser.add_argument("--ring-vertices", type=int, default=8)
        parser.add_argument("--levels", type=int, default=None, help="Finite levels; curved shapes3, box/raw cages2")
        parser.add_argument("--vertex-set-name")
        parser.add_argument("--membership", choices=("add", "remove"), default="add")
        parser.add_argument("--max-seconds", type=float, default=10.)
        parser.add_argument("--max-vertices", type=int, default=100000)
        parser.add_argument("--glb", type=Path)

    def run(self):
        """Call shared capture, injected evaluation and optional export actions."""
        from waxworks.models import (
            SubdivisionCylinder,
            SubdivisionSphere,
        )
        from waxworks.models.polygon_mesh import MeshTopologyBudget, MeshTopologyStopped
        from waxworks.models.primitives import Box, Cylinder, Sphere
        try:
            if self.args.radius_m is not None and self.args.shape == "box":
                raise ValueError("--radius-m describes a sphere or cylinder; use --size-m for a box")
            if self.args.shape == "box":
                model = Box(tuple(self.args.size_m))
            elif self.args.shape == "sphere":
                model = (Sphere(.1 if self.args.radius_m is None else self.args.radius_m)
                         if self.args.cage_radius_m is None else SubdivisionSphere(self.args.cage_radius_m))
            else:
                model = (Cylinder(.1 if self.args.radius_m is None else self.args.radius_m, self.args.height_m, self.args.ring_vertices)
                         if self.args.cage_radius_m is None else SubdivisionCylinder(self.args.cage_radius_m, self.args.height_m, self.args.ring_vertices))
            budget = MeshTopologyBudget(max_seconds=self.args.max_seconds, max_vertices=self.args.max_vertices)
            actions = self.injector.inject(AssetActions)
            recipe = actions.subdivision_primitive(model, levels=self.args.levels,
                vertex_set_name=self.args.vertex_set_name, membership=self.args.membership, budget=budget)
            result = actions.evaluate_subdivision(recipe, budget=budget)
            record = dict(recipe=recipe.to_dict(), result=result.to_dict(budget=budget))
            if self.args.glb:
                record["glb"] = str(actions.export_subdivision(result, self.args.glb, budget=budget))
        except (ValueError, MeshTopologyStopped, OSError) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(record, indent=2, allow_nan=False))
        self._exit_code = 0


class TessellateMeshCommand(CLICommand):
    """Evaluate a captured boundary-only polygon tessellation JSON recipe."""

    @classmethod
    def get_name(cls):
        """Return the supported assets command token."""
        return "tessellate-mesh"

    @classmethod
    def get_description(cls):
        """Return parser-generated help for explicit polygon delivery."""
        return "Evaluate boundary-only polygon tessellation with face lineage (JSON)"

    @classmethod
    def add_args(cls, parser):
        """Declare recipe input and cooperative seconds; no output files written."""
        parser.add_argument("--input", type=Path, required=True)
        parser.add_argument("--max-seconds", type=float, default=10)

    def run(self):
        """Parse typed recipe, call the shared action and print delivered geometry."""
        from waxworks.mesh import (
            BoundaryOnlyTessellation,
            MeshTopologyBudget,
            MeshTopologyStopped,
        )

        try:
            budget = MeshTopologyBudget(max_seconds=self.args.max_seconds)
            recipe = BoundaryOnlyTessellation.from_dict(
                json.loads(self.args.input.read_text()), budget=budget
            )
            result = self.injector.inject(AssetActions).tessellate_mesh(
                recipe, budget=budget
            )
        except (ValueError, TypeError, KeyError, OSError, MeshTopologyStopped) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(result.to_dict(), allow_nan=False))
        self._exit_code = 0
