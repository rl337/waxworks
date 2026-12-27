"""Workspace paths for source checkouts and installed distributions."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def repo_root() -> Path:
    """Use MECHA_WORKSPACE, this source checkout, or the caller's directory.

    An installed wheel must never write run state into site-packages.
    """
    configured = os.environ.get("MECHA_WORKSPACE")
    if configured:
        return Path(configured).expanduser().resolve()
    candidate = Path(__file__).resolve().parents[2]
    if (candidate / "pyproject.toml").is_file() and (candidate / "src/waxworks").is_dir():
        return candidate
    return Path.cwd()


def default_generator_store() -> Path:
    return repo_root() / "build" / "mechaharness" / "generator-runs.json"


def default_workspace() -> Path:
    return repo_root()


@dataclass(frozen=True)
class RepoRoot:
    """Injectable repository root path."""

    path: Path


@dataclass(frozen=True)
class WorkspaceRoot:
    """Injectable workspace root (tools / relative paths)."""

    path: Path
