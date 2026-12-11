"""``waxworks info`` — workspace / host summary."""

from __future__ import annotations

from pyiv.command import CLICommand

from waxworks import __version__
from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.di import RepoRoot, WorkspaceRoot
from waxworks.paths import default_generator_store


class InfoCommand(CLICommand):
    """Show waxworks version, workspace, and generator store paths.

    Invoked through the pyiv command runner with parsed arguments and an injector.
    See the generated CLI reference for options and the action examples for usage.
    """
    @classmethod
    def get_name(cls) -> str:
        """Return the stable command token used by the public CLI parser."""
        return "info"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing summary displayed in command help."""
        return "Show waxworks version, workspace, and generator store paths"

    def run(self) -> None:
        """Execute InfoCommand with parsed arguments and injected services; emit output and set the exit code."""
        root = "(unset)"
        workspace = "(unset)"
        if self.injector is not None:
            root = str(self.injector.inject(RepoRoot).path)
            workspace = str(self.injector.inject(WorkspaceRoot).path)
        asset_count = 0
        scene_count = 0
        if self.injector is not None:
            catalog = self.injector.inject(AssetCatalog)
            asset_count = len(catalog.assets)
            scene_count = len(catalog.scenes)
        print(f"waxworks {__version__}")
        print(f"repo_root: {root}")
        print(f"workspace: {workspace}")
        print(f"generator_store: {default_generator_store()}")
        print("product: parameterized assets, scene instances, game manifests")
        print(f"catalog_assets: {asset_count}")
        print(f"catalog_scenes: {scene_count}")
        print("orchestrator: MechaHarness DurableGraphGenerator")
        print("execution: local only; no inference provider configured")
        print("entrypoint: waxworks (CLI)")
        self._exit_code = 0
