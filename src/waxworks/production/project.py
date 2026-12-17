"""Production metadata: stable identity, local source layout and declared dependencies."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlsplit


def _safe(path: Path, boundary: Path) -> Path:
    """Reject every symlink component, including a nonexistent path's parents."""
    if not path.is_relative_to(boundary):
        raise ValueError(f"Path escapes workspace: {path}")
    for part in (path, *path.parents):
        if part.is_symlink():
            raise ValueError(f"Symlinks are not managed: {part}")
    return path


def _text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be nonempty text")
    return value


def relative_path(value: object) -> str:
    """Validate a canonical relative POSIX path without traversal or backslashes."""
    text = _text(value, "path")
    path = PurePosixPath(text)
    if (
        path.is_absolute()
        or "$" in text
        or any(part.startswith("~") for part in text.split("/"))
        or any(ord(c) < 32 for c in text)
        or "\\" in text
        or ":" in text
        or any(p in ("", ".", "..") for p in text.split("/"))
    ):
        raise ValueError(f"Unsafe relative path: {text}")
    return text


_DISPOSABLE = {
    "build", "cache", "caches", ".cache", "__pycache__", ".pytest_cache",
    ".ruff_cache", ".mypy_cache",
}


def _scoped_path(value: object, scope: str) -> str:
    """Strip only the expected parent token, never expand shell variables."""
    return relative_path(_text(value, "path").removeprefix(f"${scope}/"))


def _source_path(value: object) -> str:
    path = relative_path(value)
    if any(part.casefold() in _DISPOSABLE for part in path.split("/")):
        raise ValueError(f"Generated build or cache path is disposable: {path}")
    return path


def production_id(value: object) -> str:
    """Validate a permanent, lowercase hyphenated production identifier.

    >>> production_id('riverbed-resonance')
    'riverbed-resonance'
    """
    if (
        not isinstance(value, str)
        or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value)
        or len(value) > 80
    ):
        raise ValueError(
            "ID must be lowercase letters/digits separated by hyphens (max 80 characters)"
        )
    return value


@dataclass(frozen=True)
class ProductionWorkspace:
    """Checkout boundary; public productions/ and private local-assets/productions/.

    Roots are explicit and do not depend on the process working directory. Git
    metadata, documentation publication and generated artifacts are not managed.
    """

    root: Path

    def __post_init__(self):
        if not self.root.is_absolute() or ".." in self.root.parts:
            raise ValueError("Expected an absolute workspace root without traversal")

    def output_path(self, ident: str, relative: str = "") -> Path:
        """Resolve a production output without creating directories or reading sources.

        Workers with a staged input bundle can resolve the same layout as the host.
        The manager additionally checks registration. Invalid IDs, traversal and
        symlink ancestors raise ValueError.

        >>> from pathlib import Path
        >>> from waxworks.production.project import ProductionWorkspace
        >>> w = ProductionWorkspace(Path.cwd().resolve())
        >>> w.output_path("example", "$build/preview").relative_to(w.root).as_posix()
        'build/productions/example/preview'
        """
        parent = self.root / "build" / "productions" / production_id(ident)
        suffix = _scoped_path(relative, "build") if relative else ""
        return _safe(parent / suffix, self.root)

    def directory(self, visibility: str) -> Path:
        """Return a production root for public/private, rejecting other scopes."""
        if visibility not in ("public", "private"):
            raise ValueError("Visibility must be public or private")
        return self.root / (
            "productions" if visibility == "public" else "local-assets/productions"
        )


@dataclass(frozen=True)
class ProductionManifest:
    """Version-one source manifest, independent of current public/private location.

    ``paths`` maps source/assets/notes/scores/editions roles to existing paths
    within the production (roles may be omitted for legacy layouts). Dependencies
    use production IDs or workspace/private-root-relative paths; they are
    references, never copied by a move. Units are metres, right-handed Z-up.
    ``relocation.ready`` is the author's portability declaration, not static
    proof that arbitrary scripts are relocatable. ``publication.reviewed``
    records review of redistribution rights; it never publishes or runs Git.
    """

    data: dict[str, Any]

    @classmethod
    def parse(cls, data: object) -> ProductionManifest:
        """Validate the JSON schema and return metadata; raise ValueError on errors."""
        required = {
            "schema",
            "id",
            "title",
            "kind",
            "status",
            "author",
            "licenses",
            "units",
            "coordinates",
            "layout",
            "paths",
            "dependencies",
            "relocation",
            "publication",
        }
        optional = {
            "gallery_release_order",
            "active",
            "description",
            "card",
            "frame_rate",
            "duration_seconds",
            "references",
            "inputs",
        }
        if (
            not isinstance(data, dict)
            or not required <= data.keys()
            or set(data) - required - optional
        ):
            raise ValueError(
                f"Manifest needs {sorted(required)}; unknown fields are rejected"
            )
        order = data.get("gallery_release_order", 1)
        if type(order) is not int or order < 1:
            raise ValueError("gallery_release_order must be a positive integer")
        if type(data.get("active", False)) is not bool:
            raise ValueError("active must be a boolean")
        if data["schema"] != "waxworks.production/1":
            raise ValueError("Unsupported production schema")
        production_id(data["id"])
        for key in ("title", "author"):
            _text(data[key], key)
        for key, choices in [
            ("kind", ("still", "film", "study")),
            ("status", ("draft", "active", "complete", "archived")),
            ("layout", ("standard", "legacy")),
        ]:
            if data[key] not in choices:
                raise ValueError(f"Invalid {key}: expected {choices}")
        if data["units"] != "metres" or data["coordinates"] != "right-handed-z-up":
            raise ValueError("Expected metres and right-handed-z-up")
        if not isinstance(data["licenses"], dict) or set(data["licenses"]) != {
            "software",
            "artwork",
        }:
            raise ValueError("licenses needs software and artwork identifiers")
        for key, value in data["licenses"].items():
            _text(value, f"licenses.{key}")
        paths = data["paths"]
        if not isinstance(paths, dict) or set(paths) - {
            "source",
            "assets",
            "notes",
            "scores",
            "editions",
        }:
            raise ValueError("Unknown production path role")
        for path in paths.values():
            _source_path(_scoped_path(path, "project"))
        if data["layout"] == "standard" and set(paths) != {
            "source",
            "assets",
            "notes",
            "scores",
            "editions",
        }:
            raise ValueError(
                "Standard layout needs source/assets/notes/scores/editions"
            )
        references = data.get("references", [])
        if not isinstance(references, list):
            raise ValueError("references must be a list")
        reference_ids = set()
        for reference in references:
            if (
                not isinstance(reference, dict)
                or not {"id", "permalink", "purpose"} <= reference.keys()
                or set(reference)
                - {"id", "permalink", "purpose", "download_url", "cache_path"}
            ):
                raise ValueError("Reference needs id, permalink and purpose")
            key = production_id(reference["id"])
            if key in reference_ids:
                raise ValueError("Duplicate reference ID")
            reference_ids.add(key)
            _text(reference["purpose"], "reference purpose")
            for field in ("permalink", "download_url"):
                if field not in reference:
                    continue
                url = urlsplit(_text(reference[field], field))
                if (
                    url.scheme not in ("http", "https")
                    or not url.hostname
                    or url.username
                    or url.password
                ):
                    raise ValueError(
                        "References require public HTTP(S) URLs without credentials"
                    )
            if "cache_path" in reference:
                cache = relative_path(reference["cache_path"])
                if not cache.startswith(f"references/{data['id']}/"):
                    raise ValueError(
                        "Reference cache_path must be build-relative references/<production-id>/..."
                    )
        inputs = data.get("inputs", [])
        if not isinstance(inputs, list) or len(inputs) > 1024:
            raise ValueError("Expected bounded maintained input list")
        seen = set()
        for item in inputs:
            if not isinstance(item, dict) or set(item) != {"path", "role", "sha256"}:
                raise ValueError("Input needs path, role and sha256")
            path = _source_path(_scoped_path(item["path"], "project"))
            if path in seen or any(
                part.startswith(".") or part.casefold() == "references"
                for part in Path(path).parts
            ):
                raise ValueError("Unsafe, duplicate or generated input path")
            seen.add(path)
            _text(item["role"], "input role")
            if not isinstance(item["sha256"], str) or not re.fullmatch(
                "[0-9a-f]{64}", item["sha256"]
            ):
                raise ValueError("Input requires SHA-256")
        dependencies = data["dependencies"]
        if not isinstance(dependencies, list):
            raise ValueError("dependencies must be a list")
        for dep in dependencies:
            if not isinstance(dep, dict) or set(dep) != {"scope", "target", "purpose"}:
                raise ValueError("Each dependency needs scope, target and purpose")
            _text(dep["purpose"], "dependency purpose")
            if dep["scope"] == "production":
                production_id(dep["target"])
            elif dep["scope"] == "build":
                raise ValueError(
                    "Build outputs are disposable, not source dependencies; use build_path"
                )
            elif dep["scope"] in ("workspace", "private"):
                _source_path(dep["target"])
                if dep["scope"] == "workspace" and dep["target"].split("/")[0] in (
                    "local-assets",
                    "build",
                    ".env",
                    ".git",
                    "productions",
                ):
                    raise ValueError(
                        "Use production IDs or explicit private scope; metadata and credentials are not dependencies"
                    )
                if (
                    dep["scope"] == "private"
                    and dep["target"].split("/")[0] == "productions"
                ):
                    raise ValueError(
                        "Use a production ID for cross-production dependencies"
                    )
            else:
                raise ValueError("Unknown dependency scope")
        for key, flag in [("relocation", "ready"), ("publication", "reviewed")]:
            value = data[key]
            if (
                not isinstance(value, dict)
                or set(value) != {flag, "notes"}
                or type(value[flag]) is not bool
            ):
                raise ValueError(f"{key} needs boolean {flag} and notes")
            _text(value["notes"], f"{key}.notes")
        if "card" in data:
            card = relative_path(data["card"])
            if not card.startswith("productions/") or not card.endswith(".html"):
                raise ValueError("card must be a relative productions/*.html permalink")
        for key in ("frame_rate", "duration_seconds"):
            if key in data:
                import math

                value = data[key]
                if (
                    type(value) not in (int, float)
                    or not math.isfinite(value)
                    or value <= 0
                ):
                    raise ValueError(f"{key} must be finite and positive")
        return cls(data)
