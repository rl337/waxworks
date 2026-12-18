"""Checkout-only developer task execution; never accepts arbitrary script paths."""
from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path

from waxworks.production.manager import ProductionManager


class RepositoryTasks:
    """Execute fixed repository tools; package-only installs fail explicitly."""

    def __init__(self, productions: ProductionManager):
        self.productions = productions

    def all_checks(self, root: Path) -> int:
        """Run the fixed, shared local/CI validation pipeline in this checkout."""
        return subprocess.call(["bash", str(root / "run_checks.sh")], cwd=root)

    def documentation(self, root: Path, source_only: bool = False) -> int:
        """Validate documentation in a checkout, optionally checking sources only."""
        module = runpy.run_path(str(root / "scripts/check_documentation.py"))
        module["main"](source_only=source_only)
        return 0

    def distribution(self, root: Path) -> int:
        """Validate existing wheel/sdist artifacts in the checkout's build/dist."""
        module = runpy.run_path(str(root / "scripts/check_distribution.py"))
        module["main"]()
        return 0

    def production(self, root: Path, arguments: list[str]) -> int:
        """Dispatch the private production pyiv tree if present in this checkout."""
        try:
            entry = self.productions.source("riverbed-resonance", "operations/cli.py")
        except ValueError as exc:
            raise RuntimeError("This checkout has no local production command entry point") from exc
        return subprocess.call([sys.executable, str(entry), *arguments], cwd=root)

    def story_coverage(self, root: Path) -> dict:
        """Check real story/requirement coverage without executing linked evidence."""
        module = runpy.run_path(str(root / "scripts/check_story_coverage.py"))
        errors = module["check"](root)
        actions = runpy.run_path(str(root / "scripts/check_action_coverage.py"))
        errors.extend(actions["check"](root))
        return {"valid": not errors, "errors": errors}

    def gallery(self, root: Path, output: Path, *, build=None) -> set[str]:
        """Build the real public object/material gallery in an explicit output directory."""
        module = runpy.run_path(str(root / "scripts/build_gallery.py"))
        if build is not None:
            from scripts.gallery_builds import build_selection
            return build_selection(root, output, build)
        return module["build_gallery"](output)
