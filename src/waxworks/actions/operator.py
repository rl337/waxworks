"""Local operational actions; host services remain constructor-injected."""

from __future__ import annotations

from pathlib import Path

from waxworks import __version__
from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.paths import RepoRoot, WorkspaceRoot, default_generator_store
from waxworks.repository_tasks import RepositoryTasks


class OperatorActions:
    """Run existing checkout workflows, preserving their exit results and artifacts."""

    def __init__(self, tasks: RepositoryTasks, root: RepoRoot):
        self.tasks = tasks
        self.root = root

    def documentation(self, source_only: bool = False) -> int:
        """Run the real documentation gate; builds files and returns its exit status."""
        return self.tasks.documentation(self.root.path, source_only)

    def distribution(self) -> int:
        """Validate built wheel/sdist artifacts; return status or propagate missing-input errors."""
        return self.tasks.distribution(self.root.path)

    def all_checks(self) -> int:
        """Run the shared local/CI gate; writes build evidence and returns child exit status."""
        return self.tasks.all_checks(self.root.path)

    def production(self, arguments: list[str]) -> int:
        """Invoke a real installed local production task; empty/help requests list tasks."""
        return self.tasks.production(
            self.root.path,
            ["--help"] if not arguments or arguments == ["help"] else arguments,
        )

    def story_coverage(self) -> dict:
        """Return actual coverage errors without mistaking structural validity for acceptance."""
        return self.tasks.story_coverage(self.root.path)

    def gallery(self, output: Path, *, build: str | None = None) -> set[str]:
        """Build public gallery sources or one standalone named gallery.

        With build set to production:ID, collection:ID or pack:ID, write a standalone
        index and manifest into a fresh output directory. Return included IDs.
        Unknown builds raise ValueError. Existing files are never replaced.
        """
        return self.tasks.gallery(self.root.path, output, build=build)

    def render_study(self, output: Path, metal: bool = False) -> int:
        """Run the explicit CPU/Metal study; write images/reports, propagate GPU failures."""
        from waxworks.rendering.material_study import run_study

        return run_study(output, metal)


class InfoActions:
    """Inspect the host without invoking a renderer or inference provider."""

    def __init__(self, root: RepoRoot, workspace: WorkspaceRoot, catalog: AssetCatalog):
        self.root, self.workspace, self.catalog = root, workspace, catalog

    def show(self) -> dict:
        """Return version, locations and capabilities; no filesystem mutation."""
        return dict(
            version=__version__,
            repo_root=str(self.root.path),
            workspace=str(self.workspace.path),
            generator_store=str(default_generator_store()),
            product="parameterized assets, scene instances, game manifests",
            catalog_assets=len(self.catalog.assets),
            catalog_scenes=len(self.catalog.scenes),
            orchestrator="MechaHarness DurableGraphGenerator",
            execution="local only; no inference provider configured",
            entrypoint="waxworks (CLI)",
        )
