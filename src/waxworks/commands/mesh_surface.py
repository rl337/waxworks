"""JSON CLI adapters for injected native surface refinement and strokes."""

import argparse
import json
import sys
from pathlib import Path

from pyiv.command import CLICommand

from waxworks.actions import AssetActions
from waxworks.mesh import (
    BrushStrokePath,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    SurfaceStroke,
    VertexIndices,
)


class RefineMeshCommand(CLICommand):
    """Refine closed explicit triangle polygons through AssetActions.refine_mesh."""

    @classmethod
    def get_name(cls):
        """Return the assets child command token."""
        return "refine-mesh"

    @classmethod
    def get_description(cls):
        """Return parser help describing conforming edge refinement."""
        return "Refine closed triangle edges with explicit lineage (JSON)"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser):
        """Declare polygon JSON, target length, capture and bounded work flags."""
        parser.add_argument("--input", type=Path, required=True)
        parser.add_argument("--target-edge-m", type=float, required=True)
        parser.add_argument(
            "--vertices",
            type=int,
            nargs="*",
            help="Eligible vertex IDs; both endpoints select an edge; empty selects none",
        )
        parser.add_argument("--max-passes", type=int, default=8)
        parser.add_argument("--max-seconds", type=float, default=10)
        parser.add_argument("--vertex-set-name")
        parser.add_argument("--membership", choices=("add", "remove"), default="add")

    def _execute(self, actions, source, budget):
        return actions.refine_mesh(
            source,
            target_edge_m=self.args.target_edge_m,
            vertices=None
            if self.args.vertices is None
            else VertexIndices(self.args.vertices),
            max_passes=self.args.max_passes,
            vertex_set_name=self.args.vertex_set_name,
            membership=self.args.membership,
            budget=budget,
        )

    def run(self):
        """Parse explicit polygons, call the shared action and print result JSON."""
        try:
            source = PolygonMesh(**json.loads(self.args.input.read_text()))
            budget = MeshTopologyBudget(max_seconds=self.args.max_seconds)
            result = self._execute(self.injector.inject(AssetActions), source, budget)
        except (ValueError, TypeError, KeyError, OSError, MeshTopologyStopped) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(result.to_dict(), allow_nan=False))
        self._exit_code = 0


class SculptMeshCommand(RefineMeshCommand):
    """Replay typed native stroke JSON through AssetActions.sculpt_mesh."""

    @classmethod
    def get_name(cls):
        """Return the native sculpt assets child command token."""
        return "sculpt-mesh"

    @classmethod
    def get_description(cls):
        """Return parser help describing explicit native surface strokes."""
        return "Apply a native surface stroke or sampled brush path (JSON)"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser):
        """Declare polygon/stroke JSON, capture and cooperative seconds."""
        parser.add_argument("--input", type=Path, required=True)
        parser.add_argument("--stroke", type=Path, required=True)
        parser.add_argument("--max-seconds", type=float, default=10)
        parser.add_argument("--vertex-set-name")
        parser.add_argument("--membership", choices=("add", "remove"), default="add")

    def _execute(self, actions, source, budget):
        record=json.loads(self.args.stroke.read_text())
        if isinstance(record,dict) and record.get("schema")=="waxworks.brush-path/1":
            return actions.sculpt_stroke(source,BrushStrokePath.from_dict(record),vertex_set_name=self.args.vertex_set_name,membership=self.args.membership,budget=budget)
        stroke = SurfaceStroke.from_dict(record)
        return actions.sculpt_mesh(
            source,
            stroke,
            vertex_set_name=self.args.vertex_set_name,
            membership=self.args.membership,
            budget=budget,
        )


class CollapseMeshCommand(RefineMeshCommand):
    """Condition short edges through the shared static-solid-qualified action."""

    @classmethod
    def get_name(cls):
        """Return the endpoint-collapse assets command token."""
        return "collapse-mesh"

    @classmethod
    def get_description(cls):
        """Return help describing bounded endpoint topology conditioning."""
        return "Collapse short triangle edges with explicit survivor maps (JSON)"

    @classmethod
    def add_args(cls, parser):
        """Declare source, tolerance, limits, protection and optional capture."""
        parser.add_argument("--input", type=Path, required=True)
        parser.add_argument("--tolerance-m", type=float, required=True)
        parser.add_argument("--edges", type=Path,
                            help="Optional JSON source-edge allowlist; empty selects none")
        parser.add_argument("--max-collapses", type=int, default=512)
        parser.add_argument("--max-seconds", type=float, default=10)
        parser.add_argument("--protected-vertices", type=int, nargs="*", default=[])
        parser.add_argument("--vertex-set-name")
        parser.add_argument("--membership", choices=("add", "remove"), default="add")

    def _execute(self, actions, source, budget):
        from waxworks.mesh import VertexIndices

        return actions.collapse_mesh(
            source,
            tolerance_m=self.args.tolerance_m,
            max_collapses=self.args.max_collapses,
            edges=None if self.args.edges is None else json.loads(self.args.edges.read_text()),
            protected_vertices=VertexIndices(self.args.protected_vertices),
            vertex_set_name=self.args.vertex_set_name,
            membership=self.args.membership,
            budget=budget,
        )


class SplitMeshEdgesCommand(RefineMeshCommand):
    """Split explicit edge-pair JSON once through AssetActions.split_mesh_edges."""

    @classmethod
    def get_name(cls):
        """Return the explicit shared-edge command token."""
        return "split-mesh-edges"

    @classmethod
    def get_description(cls):
        """Return help describing one-pass conforming edge splits."""
        return "Split explicit triangle edges once with shared midpoints (JSON)"

    @classmethod
    def add_args(cls, parser):
        """Declare source/edge-pair files, capture and bounded work."""
        parser.add_argument("--input", type=Path, required=True)
        parser.add_argument("--edges", type=Path, required=True)
        parser.add_argument("--max-seconds", type=float, default=10)
        parser.add_argument("--vertex-set-name")
        parser.add_argument("--membership", choices=("add", "remove"), default="add")

    def _execute(self, actions, source, budget):
        return actions.split_mesh_edges(
            source,
            json.loads(self.args.edges.read_text()),
            vertex_set_name=self.args.vertex_set_name,
            membership=self.args.membership,
            budget=budget,
        )


class FlipMeshEdgesCommand(RefineMeshCommand):
    """Replay ordered current-edge JSON through AssetActions.flip_mesh_edges."""

    @classmethod
    def get_name(cls):
        """Return the explicit edge-flip assets command token."""
        return 'flip-mesh-edges'

    @classmethod
    def get_description(cls):
        """Return help describing bounded explicit projected quad rewrites."""
        return 'Execute ordered projected triangle-edge flips with lineage (JSON)'

    @classmethod
    def add_args(cls,parser):
        """Declare source/sequence, metric plane, protection and cooperative budget."""
        parser.add_argument('--input',type=Path,required=True)
        parser.add_argument('--edges',type=Path,required=True)
        parser.add_argument('--normal',type=float,nargs=3,required=True)
        parser.add_argument('--point-m',type=float,nargs=3,default=(0,0,0))
        parser.add_argument('--protected-edges',type=Path)
        parser.add_argument('--fixed-faces',type=int,nargs='*',default=[])
        parser.add_argument('--max-seconds',type=float,default=10)

    def _execute(self,actions,source,budget):
        from waxworks.mesh import MeshPlane
        return actions.flip_mesh_edges(source,json.loads(self.args.edges.read_text()),plane=MeshPlane(point_m=self.args.point_m,normal=self.args.normal),protected_edges=() if self.args.protected_edges is None else json.loads(self.args.protected_edges.read_text()),fixed_faces=self.args.fixed_faces,budget=budget)
