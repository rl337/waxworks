"""``waxworks assets`` — list, show, and instantiate parameterized assets."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from pyiv.command import CLICommand, Command

from waxworks.actions import AssetActions
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.vocabulary import CONSTRUCTION_MODES
from waxworks.commands.mesh_normals import MeshNormalsCommand
from waxworks.commands.mesh_primitives import (
    BisectMeshCommand,
    DeleteMeshVerticesCommand,
    DisplaceMeshCommand,
    LoopCutMeshCommand,
    MaterializeMeshCommand,
    MeshCylinderCommand,
    MeshQuadSphereCommand,
    MeshSphereCommand,
    QuadSphereModifierCommand,
    SplitMeshByPlaneCommand,
    SubdivisionPrimitiveCommand,
    SymmetryModifierCommand,
    TessellateMeshCommand,
    TransformMeshesCommand,
    UnionMeshCommand,
)
from waxworks.commands.mesh_surface import (
    CollapseMeshCommand,
    FlipMeshEdgesCommand,
    RefineMeshCommand,
    SculptMeshCommand,
    SplitMeshEdgesCommand,
)


def _print_json(payload: Any) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def _fail(command: CLICommand, exc: AssetCompileError) -> None:
    print(f"{exc.code}: {exc}", file=sys.stderr)
    command._exit_code = 1


class AssetsListCommand(CLICommand):
    """List curated asset definitions and scenes.

    Invoked through the pyiv command runner with parsed arguments and an injector.
    See the generated CLI reference for options and the action examples for usage.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the stable command token used by the public CLI parser."""
        return "list"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing summary displayed in command help."""
        return "List curated asset definitions and scenes"

    def run(self) -> None:
        """Execute AssetsListCommand with parsed arguments and injected services; emit output and set the exit code."""
        _print_json(self.injector.inject(AssetActions).list())
        self._exit_code = 0


class AssetsShowCommand(CLICommand):
    """Print one asset definition or scene.

    Invoked through the pyiv command runner with parsed arguments and an injector.
    See the generated CLI reference for options and the action examples for usage.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the stable command token used by the public CLI parser."""
        return "show"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing summary displayed in command help."""
        return "Print one asset definition or scene"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Declare public arguments, defaults, and validation on the supplied argparse parser."""
        parser.add_argument("--asset-id", default=None)
        parser.add_argument("--scene-id", default=None)

    def run(self) -> None:
        """Execute AssetsShowCommand with parsed arguments and injected services; emit output and set the exit code."""
        try:
            payload = self.injector.inject(AssetActions).show(
                asset_id=self.args.asset_id, scene_id=self.args.scene_id
            )
        except AssetCompileError as exc:
            _fail(self, exc)
            return
        _print_json(payload)
        self._exit_code = 0


class AssetsInstantiateCommand(CLICommand):
    """Bind parameters or a scene and print a game manifest.

    Invoked through the pyiv command runner with parsed arguments and an injector.
    See the generated CLI reference for options and the action examples for usage.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the stable command token used by the public CLI parser."""
        return "instantiate"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing summary displayed in command help."""
        return "Bind parameters or a scene and print a game manifest"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Declare public arguments, defaults, and validation on the supplied argparse parser."""
        parser.add_argument("--asset-id", default=None)
        parser.add_argument("--scene-id", default=None)
        parser.add_argument(
            "--definition",
            default=None,
            help="JSON file containing an asset definition",
        )
        parser.add_argument(
            "--scene",
            default=None,
            help="JSON file containing a scene composition",
        )
        parser.add_argument(
            "--param",
            action="append",
            default=[],
            metavar="KEY=VALUE",
            help="Parameter override (repeatable). Used with a single asset.",
        )
        parser.add_argument(
            "--construction",
            choices=sorted(CONSTRUCTION_MODES),
            default="parametric_detail",
        )
        parser.add_argument("--brief", default="")

    def run(self) -> None:
        """Execute AssetsInstantiateCommand with parsed arguments and injected services; emit output and set the exit code."""
        try:
            request: dict[str, Any] = {
                "construction": self.args.construction,
                "brief": self.args.brief,
                "parameters": _parse_params(self.args.param),
            }
            if self.args.asset_id:
                request["asset_id"] = self.args.asset_id
            if self.args.scene_id:
                request["scene_id"] = self.args.scene_id
            if self.args.definition:
                request["definition"] = _read_json(self.args.definition)
            if self.args.scene:
                request["scene"] = _read_json(self.args.scene)
            manifest = self.injector.inject(AssetActions).instantiate(request)
        except AssetCompileError as exc:
            _fail(self, exc)
            return
        _print_json(manifest)
        self._exit_code = 0


class AssetsPreviewCommand(CLICommand):
    """Build an offline container mesh inspector and OBJ files.

    Invoked through the pyiv command runner with parsed arguments and an injector.
    See the generated CLI reference for options and the action examples for usage.
    """

    @classmethod
    def get_name(cls) -> str:
        """Return the stable command token used by the public CLI parser."""
        return "preview-containers"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing summary displayed in command help."""
        return "Build an offline container mesh inspector and OBJ files"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Declare public arguments, defaults, and validation on the supplied argparse parser."""
        parser.add_argument("--output", default="build/container_study")
        parser.add_argument("--segments", type=int, choices=range(12, 257), default=64)

    def run(self) -> None:
        """Execute AssetsPreviewCommand with parsed arguments and injected services; emit output and set the exit code."""
        path = self.injector.inject(AssetActions).preview(
            Path(self.args.output), self.args.segments
        )
        print(path.resolve())
        self._exit_code = 0


class AssetsBuildPackCommand(CLICommand):
    """Build an attributed container GLB pack, optionally including OBJ geometry."""

    @classmethod
    def get_name(cls) -> str:
        """Return the public build action token."""
        return "build-pack"

    @classmethod
    def get_description(cls) -> str:
        """Describe the action in generated CLI help."""
        return "Build six container GLBs, source definitions and CC BY attribution"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        """Declare archive path, mesh resolution and optional OBJ export."""
        parser.add_argument(
            "--output", default="build/asset-packs/waxworks-containers.zip"
        )
        parser.add_argument("--segments", type=int, choices=range(12, 257), default=64)
        parser.add_argument("--include-obj", action="store_true")

    def run(self) -> None:
        """Build through the injected service and report the archive or an error."""
        try:
            path = self.injector.inject(AssetActions).build_pack(
                Path(self.args.output),
                segments=self.args.segments,
                include_obj=self.args.include_obj,
            )
        except (ValueError, OSError) as exc:
            print(f"asset_pack: {exc}", file=sys.stderr)
            self._exit_code = 1
            return
        print(path.resolve())
        self._exit_code = 0


class ExportBeeCommand(CLICommand):
    """Export a Bombus mesh with articulated parts in the requested pose."""

    @classmethod
    def get_name(cls):
        """Return the stable asset subcommand."""
        return "export-bee"

    @classmethod
    def get_description(cls):
        """Summarise the exporter in CLI help."""
        return "Export a coloured bumblebee GLB (requires NumPy)"

    @classmethod
    def add_args(cls, parser):
        """Accept the same parameter syntax as instantiate."""
        parser.add_argument("--output", type=Path, required=True)
        parser.add_argument("--param", action="append", default=[], metavar="KEY=VALUE")

    def run(self):
        """Bind and export through the asset action."""
        try:
            path = self.injector.inject(AssetActions).export_bee(
                self.args.output, _parse_params(self.args.param)
            )
        except (ValueError, OSError, ImportError) as exc:
            print(f"export-bee: {exc}", file=sys.stderr)
            self._exit_code = 1
            return
        print(path.resolve())
        self._exit_code = 0


class AssetsCommand(Command):
    """Parent: ``waxworks assets <list|show|instantiate>``."""

    @classmethod
    def get_name(cls) -> str:
        """Return the stable command token used by the public CLI parser."""
        return "assets"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing summary displayed in command help."""
        return "Parameterized assets, scene instances, and game manifests"

    @classmethod
    def get_subcommands(cls) -> list[type[Command]]:
        """Return the supported child command classes in help order."""
        return [
            AssetsListCommand,
            AssetsShowCommand,
            AssetsInstantiateCommand,
            AssetsPreviewCommand,
            AssetsBuildPackCommand,
            ExportBeeCommand,
            SubdivisionPrimitiveCommand,
            MeshSphereCommand,
            MeshQuadSphereCommand,
            QuadSphereModifierCommand,
            MeshCylinderCommand,
            TransformMeshesCommand,
            DeleteMeshVerticesCommand,
            LoopCutMeshCommand,
            BisectMeshCommand,
            UnionMeshCommand,
            DisplaceMeshCommand,
            TessellateMeshCommand,
            MeshNormalsCommand,
            CollapseMeshCommand,
            FlipMeshEdgesCommand,
            RefineMeshCommand,
            SplitMeshEdgesCommand,
            SculptMeshCommand,
            SplitMeshByPlaneCommand,
            SymmetryModifierCommand,
            MaterializeMeshCommand,
        ]

    def execute(self) -> int:
        """Dispatch the selected child command; return its exit status, or 2 for an unknown command."""
        name = getattr(self.args, "subcommand", None)
        for command_cls in type(self).get_subcommands():
            if command_cls.get_name() == name or name in command_cls.get_aliases():
                return command_cls(self.args, injector=self.injector).execute()
        return 2


def _parse_params(items: list[str]) -> dict[str, str]:
    params: dict[str, str] = {}
    for item in items:
        if "=" not in item:
            raise AssetCompileError(
                "bad_type", f"invalid --param {item!r}; expected KEY=VALUE"
            )
        key, value = item.split("=", 1)
        if not key:
            raise AssetCompileError("bad_type", f"invalid --param {item!r}")
        if key in params:
            raise AssetCompileError("bad_type", f"duplicate parameter {key!r}")
        params[key] = value
    return params


def _read_json(path: str) -> Any:
    file_path = Path(path)
    try:
        raw = file_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise AssetCompileError(
            "bad_type", f"cannot read {path}: {exc.strerror}"
        ) from exc
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AssetCompileError(
            "bad_type", f"invalid JSON in {path}: {exc.msg}"
        ) from exc
