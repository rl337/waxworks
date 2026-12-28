"""CLI adapter for captured polygon-angle normal evaluation."""

import argparse
import json
import sys
from pathlib import Path

from pyiv.command import CLICommand

from waxworks.actions import AssetActions
from waxworks.mesh import MeshTopologyBudget, MeshTopologyStopped, PolygonNormals


class MeshNormalsCommand(CLICommand):
    """Evaluate polygon-normal JSON through AssetActions.evaluate_normals."""

    @classmethod
    def get_name(cls):
        """Return the assets child command token."""
        return "mesh-normals"

    @classmethod
    def get_description(cls):
        """Return parser help for explicit polygon normal evaluation."""
        return "Evaluate polygon normals with explicit smooth/flat faces and sharp fans (JSON)"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser):
        """Declare captured recipe input and cooperative wall seconds."""
        parser.add_argument("--input", type=Path, required=True)
        parser.add_argument("--max-seconds", type=float, default=10)

    def run(self):
        """Parse/capture JSON, call the injected action and print complete result."""
        try:
            budget = MeshTopologyBudget(max_seconds=self.args.max_seconds)
            recipe = PolygonNormals.from_dict(
                json.loads(self.args.input.read_text()), budget=budget
            )
            result = self.injector.inject(AssetActions).evaluate_normals(
                recipe, budget=budget
            )
        except (ValueError, TypeError, KeyError, OSError, MeshTopologyStopped) as exc:
            print(str(exc), file=sys.stderr)
            self._exit_code = 1
            return
        print(json.dumps(result.to_dict(), allow_nan=False))
        self._exit_code = 0
