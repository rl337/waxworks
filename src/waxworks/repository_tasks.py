"""Checkout-only developer task execution; never accepts arbitrary script paths."""
from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path


class RepositoryTasks:
    """Execute fixed repository tools; package-only installs fail explicitly."""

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
        entry = root / "local-assets/productions/rain_cave/operations/cli.py"
        if not entry.is_file():
            raise RuntimeError("This checkout has no local production command entry point")
        return subprocess.call([sys.executable, str(entry), *arguments], cwd=root)
