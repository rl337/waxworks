"""Validate and relocate source productions without invoking Git or build scripts."""

from __future__ import annotations

import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path

from waxworks.production.framing import PortraitTrack, validate_shots
from waxworks.production.project import (
    _DISPOSABLE,
    ProductionManifest,
    ProductionWorkspace,
    _safe,
    _scoped_path,
    production_id,
    relative_path,
)

_FORBIDDEN = {
    ".git",
    ".env",
    ".venv",
    "node_modules",
    ".ds_store",
    *_DISPOSABLE,
}
_SECRET_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".pyc"}


_DEFAULT_CONFIG = '''"""Project-local renderer bindings."""

from waxworks.di import ProjectConfig as BaseProjectConfig
from waxworks.rendering.metal_renderer import MetalRenderer


class ProjectConfig(BaseProjectConfig):
    """Override renderer selection here for this production."""

    def get_renderer_class(self):
        return MetalRenderer
'''


def _ensure_collection(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    entry = directory / "__init__.py"
    if not entry.exists():
        with entry.open("x") as stream:
            stream.write('"""Waxworks project collection."""\n')


def _inventory(root: Path, *, hashes: bool = True) -> tuple[list[dict], list[str]]:
    files, problems = [], []
    # Never descend through links or nested repository/virtual-environment trees.
    for parent, dirs, names in os.walk(root, followlinks=False):
        for name in list(dirs):
            p = Path(parent) / name
            if p.is_symlink() or name.casefold() in _FORBIDDEN or name.startswith(".env."):
                problems.append(p.relative_to(root).as_posix())
                dirs.remove(name)
            else:
                files.append(
                    {
                        "path": p.relative_to(root).as_posix() + "/",
                        "sha256": None,
                        "bytes": 0,
                    }
                )
        for name in names:
            p = Path(parent) / name
            if (
                p.is_symlink()
                or not p.is_file()
                or name.casefold() in _FORBIDDEN
                or name.startswith(".env.")
                or p.suffix in _SECRET_SUFFIXES
                or p.suffix.lower() in {".wav", ".flac", ".mp3", ".ogg", ".m4a", ".aiff", ".aac", ".opus"}
                or name == "credentials.json"
            ):
                problems.append(p.relative_to(root).as_posix())
                continue
            sha = None
            if hashes:
                with p.open("rb") as stream:
                    sha = hashlib.file_digest(stream, "sha256").hexdigest()
            files.append(
                {
                    "path": p.relative_to(root).as_posix(),
                    "sha256": sha,
                    "bytes": p.stat().st_size,
                }
            )
    return sorted(files, key=lambda row: row["path"]), sorted(problems)


class ProductionManager:
    """Constructor-injected production inventory and filesystem-only operations.

    Moves are previews unless apply=True. No operation executes source code,
    stages files, edits ignore rules, commits, pushes or publishes documentation.
    Same-filesystem rename keeps bytes intact; collisions, linked paths, unknown
    rights, private dependency leaks and declared portability blockers fail closed.
    Git history is untouched: moving public files private does not erase history.
    """

    def __init__(self, workspace: ProductionWorkspace):
        self.workspace = ProductionWorkspace(Path(workspace.root).resolve())

    def discover(self) -> list[dict]:
        """List both roots, including unregistered or malformed directories."""
        rows = []
        roots = {self.workspace.directory(v): v for v in ("public", "private")}
        for item in os.environ.get("WAXWORKS_PROJECT_DIRS", "").split(os.pathsep):
            if item:
                roots.setdefault(Path(item).resolve(), "external")
        for root, visibility in roots.items():
            _safe(root, root if visibility == "external" else self.workspace.root)
            if not root.exists():
                continue
            for path in sorted(root.iterdir()):
                if path.name == "__pycache__" or (not path.is_dir() and not path.is_symlink()):
                    continue
                row = {
                    "path": str(path),
                    "visibility": visibility,
                    "id": None,
                    "state": "unregistered",
                }
                try:
                    _safe(path, root)
                    manifest = path / "production.json"
                    if manifest.exists():
                        _safe(manifest, root)
                        data = ProductionManifest.parse(
                            json.loads(manifest.read_text())
                        ).data
                        row.update(
                            id=data["id"],
                            title=data["title"],
                            kind=data["kind"],
                            status=data["status"],
                            active=data.get("active", False) and data["status"] not in ("complete", "archived"),
                            state="registered",
                            manifest=data,
                        )
                except (ValueError, OSError) as exc:
                    row.update(state="invalid", error=str(exc))
                rows.append(row)
        return rows

    def get(self, ident: str) -> dict:
        """Resolve a stable ID; reject missing or duplicate identities."""
        production_id(ident)
        matches = [r for r in self.discover() if r["id"] == ident]
        if len(matches) != 1:
            raise ValueError(f"Expected one production {ident!r}; found {len(matches)}")
        return matches[0]

    def source(self, ident: str, relative: str = "") -> Path:
        """Resolve an existing source by stable ID, independent of directory name.

        Optional relative is a POSIX path optionally prefixed by $project/ within the production. Missing
        files, duplicate IDs, traversal and symlinks raise ValueError. No files
        are created or executed; public/private relocation is resolved each call.
        """
        root = Path(self.get(ident)["path"])
        path = root / _scoped_path(relative, "project") if relative else root
        _safe(path, root)
        if not path.exists():
            raise ValueError(f"Missing production source: {path}")
        return path

    def build_path(self, ident: str, relative: str = "") -> Path:
        """Resolve disposable output by stable ID, without requiring or creating it.

        An optional $build/ prefix selects this same root across moves. Reject unknown IDs,
        traversal and symlink ancestors. Callers own rebuilding and cache identity.
        """
        self.get(ident)
        return self.workspace.output_path(ident, relative)

    def dependency(
        self, ident: str, scope: str, target: str, relative: str = ""
    ) -> Path:
        """Resolve a declared maintained dependency, rejecting undeclared inputs.

        Production targets are stable IDs; workspace/private targets are bounded
        paths from the manifest. Optional relative selects a contained file.
        Missing files, symlinks, traversal, build scope and private dependencies
        of public sources raise ValueError. No filesystem changes are performed.
        """
        row = self.get(ident)
        if not any(
            d["scope"] == scope and d["target"] == target
            for d in row["manifest"]["dependencies"]
        ):
            raise ValueError(f"Undeclared dependency: {scope}:{target}")
        if scope == "production":
            dependency = self.get(target)
            if row["visibility"] == "public" and dependency["visibility"] != "public":
                raise ValueError("Public production depends on private source")
            return self.source(target, relative)
        if scope not in ("workspace", "private"):
            raise ValueError("Resolve maintained inputs, not generated build outputs")
        if scope == "private" and row["visibility"] == "public":
            raise ValueError("Public production depends on private source")
        base = self.workspace.root / ("local-assets" if scope == "private" else "")
        path = base / relative_path(target)
        if relative:
            path /= relative_path(relative)
        _safe(path, self.workspace.root)
        if not path.exists():
            raise ValueError(f"Missing dependency: {path}")
        return path

    def validate(self, ident: str) -> dict:
        """Check declared files, graph dependencies and source hygiene without execution.

        Build outputs are not source dependencies and are never required here. Private legacy
        productions may validate with relocation/publication warnings. Move checks
        impose the additional destination constraints. Unknown dependencies and
        cycles fail; this does not statically prove Python-script portability.
        """
        return self._validate(ident)

    def _validate(self, ident, visibility=None):
        row = dict(self.get(ident))
        if visibility is not None:
            row["visibility"] = visibility
        path = Path(row["path"])
        errors, warnings = [], []

        def inspect(current):
            path, data = Path(current["path"]), current["manifest"]
            error_start, warning_start = len(errors), len(warnings)
            for name in ["README.md", *data["paths"].values()]:
                try:
                    target = _safe(path / _scoped_path(name, "project"), path)
                    if not target.exists():
                        errors.append(f"Missing declared path: {name}")
                    elif name == "README.md" and not target.is_file():
                        errors.append("README.md must be a file")
                    elif (
                        data["layout"] == "standard"
                        and name != "README.md"
                        and not target.is_dir()
                    ):
                        errors.append(
                            f"Standard source role must be a directory: {name}"
                        )
                except ValueError as exc:
                    errors.append(str(exc))
            framing = path / "shot-framing.json"
            if data["layout"] == "standard" or framing.exists():
                try:
                    metadata = json.loads(_safe(framing, path).read_text())
                    timing = path / "timing.json"
                    sections = (
                        json.loads(_safe(timing, path).read_text()).get("sections")
                        if timing.is_file()
                        else None
                    )
                    shots = validate_shots(
                        metadata,
                        allow_empty=data["status"] == "draft"
                        and not data.get("duration_seconds")
                        and not sections,
                    )
                    if sections is not None:
                        if [s["start_frame"] for s in sections] != [
                            s["start_frame"] for s in shots
                        ]:
                            raise ValueError(
                                "Expected one subject for each timed section"
                            )
                        if metadata.get("aspect") == [9, 16]:
                            PortraitTrack.from_shots(metadata, sections)
                except (
                    OSError,
                    ValueError,
                    TypeError,
                    KeyError,
                    AttributeError,
                ) as exc:
                    errors.append(f"shot-framing.json: {exc}")
            for item in data.get("inputs", []):
                try:
                    source = _safe(path / _scoped_path(item["path"], "project"), path)
                    if not source.is_file():
                        raise ValueError("Missing maintained input: " + item["path"])
                    with source.open("rb") as stream:
                        if (
                            hashlib.file_digest(stream, "sha256").hexdigest()
                            != item["sha256"]
                        ):
                            raise ValueError(
                                "Changed maintained input: " + item["path"]
                            )
                except (ValueError, OSError) as exc:
                    errors.append(str(exc))
            inventory, hygiene = _inventory(path, hashes=False)
            cached_names = {
                Path(r["cache_path"]).name
                for r in data.get("references", [])
                if "cache_path" in r
            }
            for item in inventory:
                relative = Path(item["path"])
                if relative.name in cached_names or (
                    "references" in relative.parts
                    and relative.suffix.lower()
                    in {
                        ".jpg",
                        ".jpeg",
                        ".png",
                        ".webp",
                        ".gif",
                        ".pdf",
                        ".mp4",
                        ".wav",
                    }
                ):
                    errors.append(
                        f"Reference media belongs under build/, not sources: {relative}"
                    )
            if hygiene:
                warnings.append(
                    "Excluded runtime/metadata/linked paths present: "
                    + ", ".join(hygiene)
                )
                if current["visibility"] == "public":
                    errors.append(
                        "Public source tree contains unsafe or generated files"
                    )
            if not data["relocation"]["ready"]:
                warnings.append("Relocation blocked: " + data["relocation"]["notes"])
            if not data["publication"]["reviewed"]:
                warnings.append(
                    "Publication rights not reviewed: " + data["publication"]["notes"]
                )
                if current["visibility"] == "public":
                    errors.append("Public source requires a publication rights review")
            if current["visibility"] == "public" and any(
                v.lower() in ("unknown", "unreviewed", "tbd")
                for v in data["licenses"].values()
            ):
                errors.append("Public source has unknown licence terms")
            errors[error_start:] = [
                f"{current['id']}: {item}" for item in errors[error_start:]
            ]
            warnings[warning_start:] = [
                f"{current['id']}: {item}" for item in warnings[warning_start:]
            ]

        visited = set()

        def visit(current, stack):
            if current["id"] in stack:
                errors.append(
                    "Dependency cycle: " + " -> ".join([*stack, current["id"]])
                )
                return
            if current["id"] in visited:
                return
            visited.add(current["id"])
            inspect(current)
            for dep in current["manifest"]["dependencies"]:
                scope, target = dep["scope"], dep["target"]
                try:
                    if scope == "production":
                        other = self.get(target)
                        if (
                            current["visibility"] == "public"
                            and other["visibility"] != "public"
                        ):
                            errors.append(
                                f"Public production {current['id']} depends on private production {target}"
                            )
                        visit(other, [*stack, current["id"]])
                    else:
                        base = (
                            self.workspace.root
                            / {
                                "workspace": "",
                                "private": "local-assets",
                            }[scope]
                        )
                        resolved = _safe(base / target, self.workspace.root)
                        if scope == "private" and current["visibility"] == "public":
                            errors.append(
                                f"Public production {current['id']} depends on private input {target}"
                            )
                        if not resolved.exists():
                            errors.append(f"Missing {scope} dependency: {target}")
                except (ValueError, OSError) as exc:
                    errors.append(str(exc))

        visit(row, [])
        return {
            "id": ident,
            "path": str(path),
            "visibility": row["visibility"],
            "valid": not errors,
            "errors": errors,
            "warnings": warnings,
        }

    @contextmanager
    def _lock(self):
        path = _safe(
            self.workspace.root / "build/production-management.lock",
            self.workspace.root,
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError as exc:
            raise ValueError(
                f"Management lock exists: {path}; check for an active writer before removing a stale lock"
            ) from exc
        try:
            with os.fdopen(fd, "w") as stream:
                stream.write(str(os.getpid()))
            yield
        finally:
            path.unlink()

    def set_active(self, ident: str, active: bool) -> dict:
        """Atomically select a managed project. Reject external or finished activation."""
        from tempfile import NamedTemporaryFile

        with self._lock():
            row = self.get(ident)
            data = row["manifest"]
            if row["visibility"] == "external":
                raise ValueError("External projects are read-only")
            if active and data["status"] in ("complete", "archived"):
                raise ValueError("Reopen the production before activating previews")
            data["active"] = active
            ProductionManifest.parse(data)
            path = Path(row["path"]) / "production.json"
            with NamedTemporaryFile("w", dir=path.parent, delete=False) as stream:
                temp = Path(stream.name)
                json.dump(data, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
            try:
                temp.chmod(path.stat().st_mode)
                temp.replace(path)
            finally:
                temp.unlink(missing_ok=True)
            return {"id": ident, "active": active}

    def create(
        self, ident: str, title: str, author: str, visibility: str = "private", kind: str = "study"
    ) -> dict:
        """Create a standard empty source package; default private, no Git changes.

        The scaffold is source/, assets/, notes/, scores/, editions/, README.md
        project_config.py and production.json. Only original scaffold content is rights-reviewed;
        authors must update that declaration when adding third-party material.
        """
        production_id(ident)
        data = {
            "schema": "waxworks.production/1",
            "id": ident,
            "title": title,
            "kind": kind,
            "active": kind == "film",
            "status": "draft",
            "author": author,
            "licenses": {"software": "MIT", "artwork": "CC-BY-4.0"},
            "units": "metres",
            "coordinates": "right-handed-z-up",
            "layout": "standard",
            "paths": {
                name: name
                for name in ("source", "assets", "notes", "scores", "editions")
            },
            "dependencies": [],
            "references": [],
            "relocation": {"ready": True, "notes": "Relative self-contained scaffold."},
            "publication": {
                "reviewed": True,
                "notes": "Original empty scaffold only; reassess when adding content.",
            },
        }
        ProductionManifest.parse(data)
        with self._lock():
            if any(r["id"] == ident for r in self.discover()):
                raise ValueError("Production ID already exists")
            path = _safe(
                self.workspace.directory(visibility) / ident, self.workspace.root
            )
            _ensure_collection(path.parent)
            path.mkdir()  # Never overwrite a directory, including an unregistered one.
            try:
                for folder in data["paths"]:
                    (path / folder).mkdir()
                    (path / folder / "README.md").write_text(
                        f"# {folder.title()}\n\nMaintained {folder}; generated outputs belong under outer build/.\n"
                    )
                (path / "README.md").write_text(
                    f"# {title}\n\nProduction ID: `{ident}`.\n\nGenerated outputs: `build/productions/{ident}/`. Git is managed manually.\n"
                )
                (path / "shot-framing.json").write_text('{"shots": []}\n')
                (path / "project_config.py").write_text(_DEFAULT_CONFIG)
                (path / "production.json").write_text(json.dumps(data, indent=2) + "\n")
            except BaseException:
                # Preserve partial sources for diagnosis; never recursively delete user files.
                raise
        return self.get(ident)

    def move(
        self,
        ident: str,
        visibility: str,
        *,
        apply: bool = False,
        expected_digest: str | None = None,
    ) -> dict:
        """Preview or atomically relocate a complete production, never its dependencies.

        An optional expected_digest pins a reviewed preview to the exact tree.
        Apply revalidates under an exclusive management lock and refuses cross-
        filesystem moves. Public dependents block making their input private.
        Existing output directories and permanent documentation URLs stay fixed.
        """
        if apply:
            with self._lock():
                return self._move(ident, visibility, True, expected_digest)
        return self._move(ident, visibility, False, expected_digest)

    def _move(self, ident, visibility, apply, expected_digest):
        row = self.get(ident)
        if row["visibility"] == "external":
            raise ValueError("External project roots are read-only")
        source = Path(row["path"])
        target = _safe(
            self.workspace.directory(visibility) / source.name, self.workspace.root
        )
        check = self._validate(ident, visibility)
        files, hygiene = _inventory(source)
        digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        errors = list(check["errors"])
        data = row["manifest"]
        if visibility == row["visibility"]:
            errors.append("Production is already in that visibility")
        if target.exists():
            errors.append("Destination already exists")
        if not data["relocation"]["ready"]:
            errors.append(
                "Production is not relocatable: " + data["relocation"]["notes"]
            )
        if hygiene:
            errors.append(
                "Remove runtime/metadata/linked files before moving: "
                + ", ".join(hygiene)
            )
        if visibility == "public":
            if not data["publication"]["reviewed"]:
                errors.append("Publication rights review is incomplete")
            for dep in data["dependencies"]:
                try:
                    private = dep["scope"] == "private" or (
                        dep["scope"] == "production"
                        and self.get(dep["target"])["visibility"] != "public"
                    )
                    if private:
                        errors.append(
                            "Public move would retain a private dependency: "
                            + dep["target"]
                        )
                except ValueError as exc:
                    errors.append(str(exc))
        else:
            for other in self.discover():
                if other["visibility"] == "public" and other["state"] != "registered":
                    errors.append("Cannot verify public dependents: " + other["path"])
                if (
                    other["state"] == "registered"
                    and other["visibility"] == "public"
                    and other["id"] != ident
                ):
                    if any(
                        d["scope"] == "production" and d["target"] == ident
                        for d in other["manifest"]["dependencies"]
                    ):
                        errors.append(
                            "Public dependent must be moved/updated first: "
                            + other["id"]
                        )
        if expected_digest is not None and digest != expected_digest:
            errors.append("Production changed since the reviewed move plan")
        plan = {
            "id": ident,
            "source": str(source),
            "destination": str(target),
            "to": visibility,
            "digest": digest,
            "files": files,
            "bytes": sum(f["bytes"] for f in files),
            "can_move": not errors,
            "errors": errors,
            "applied": False,
            "git": "manual; history, index and remotes are untouched",
        }
        if apply:
            if errors:
                raise ValueError("; ".join(errors))
            _ensure_collection(target.parent)
            if source.stat().st_dev != target.parent.stat().st_dev:
                raise ValueError("Cross-filesystem move refused; source is unchanged")
            target.mkdir()  # Exclusive reservation: never replace an existing empty directory.
            try:
                source.rename(target)
            except BaseException:
                target.rmdir()
                raise
            plan["applied"] = True
        return plan
