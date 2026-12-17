"""Operator commands replacing standalone repository script entry points."""
from __future__ import annotations

import argparse
from pathlib import Path

from pyiv.command import CLICommand, Command

from waxworks.actions import OperatorActions


class DocumentationCommand(CLICommand):
    """Run the existing documentation gate through the project command tree."""
    @classmethod
    def get_name(cls) -> str:
        return "documentation"

    @classmethod
    def get_description(cls) -> str:
        return "Build and validate documentation (checkout required)"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--source-only", action="store_true")

    def run(self) -> None:
        self._exit_code = self.injector.inject(OperatorActions).documentation(self.args.source_only)


class DistributionCommand(CLICommand):
    """Validate already built distribution artifacts."""
    @classmethod
    def get_name(cls) -> str:
        return "distribution"

    @classmethod
    def get_description(cls) -> str:
        return "Validate built wheel and sdist artifacts (checkout required)"

    def run(self) -> None:
        self._exit_code = self.injector.inject(OperatorActions).distribution()


class AllChecksCommand(CLICommand):
    """Run the shared local and CI verification pipeline."""
    @classmethod
    def get_name(cls) -> str:
        return "all"

    @classmethod
    def get_description(cls) -> str:
        return "Run lint, tests, distribution and documentation checks"

    def run(self) -> None:
        self._exit_code = self.injector.inject(OperatorActions).all_checks()


class CheckCommand(Command):
    """Developer verification subcommands."""
    @classmethod
    def get_name(cls) -> str:
        return "check"

    @classmethod
    def get_description(cls) -> str:
        return "Run repository validation tools"

    @classmethod
    def get_subcommands(cls) -> list[type[Command]]:
        return [AllChecksCommand, DocumentationCommand, DistributionCommand]

    def execute(self) -> int:
        for child in self.get_subcommands():
            if child.get_name() == self.args.subcommand:
                return child(self.args, injector=self.injector).execute()
        return 2


class RenderStudyCommand(CLICommand):
    """Render the constant-surface Python/Metal comparison study."""
    @classmethod
    def get_name(cls) -> str:
        return "render-study"

    @classmethod
    def get_description(cls) -> str:
        return "Render a constant-surface material study"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--metal", action="store_true")
        parser.add_argument("--output", type=Path, default=Path("build/render-study"))

    def run(self) -> None:
        self._exit_code = self.injector.inject(OperatorActions).render_study(self.args.output, self.args.metal)


class ProductionCommand(CLICommand):
    """Delegate private production tasks to their local pyiv command tree."""
    @classmethod
    def get_name(cls) -> str:
        return "production"

    @classmethod
    def get_description(cls) -> str:
        return "Run a local production subcommand (local assets required)"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("arguments", nargs=argparse.REMAINDER, help="Local task and options; use help to list tasks")

    def run(self) -> None:
        self._exit_code = self.injector.inject(OperatorActions).production(self.args.arguments)


class GalleryCommand(CLICommand):
    """Build a standalone public gallery by production or collection."""

    @classmethod
    def get_name(cls):
        return "gallery"

    @classmethod
    def get_description(cls):
        return "Build a named public gallery from a source checkout"

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("--build", required=True, help="production:ID, collection:ID or pack:ID")
        parser.add_argument("--output", type=Path, required=True, help="Fresh output directory")

    def run(self):
        try:
            ids=self.injector.inject(OperatorActions).gallery(self.args.output,build=self.args.build)
        except (ValueError,OSError) as error:
            print(f"gallery: {error}")
            self._exit_code=1
            return
        print(f"{len(ids)} objects in {self.args.output / 'index.html'}")
        self._exit_code=0
