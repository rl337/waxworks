"""Deterministic production payload comparison and portable archive staging.

Recipes and semantic geometry validators are supplied by the production adapter.
This module does not discover or execute private sources.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import zipfile
from pathlib import Path, PurePosixPath


def canonical_json(value: object) -> bytes:
    """Serialize authored JSON deterministically; reject non-finite values."""
    return (json.dumps(value, sort_keys=True, ensure_ascii=False,
                       allow_nan=False, separators=(",", ":")) + "\n").encode("utf-8")


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _safe_path(name: str) -> bool:
    parts = name.split("/")
    return bool(name) and not any(
        part in ("", ".", "..", "local-assets", ".git") for part in parts
    ) and not any(c in name for c in ("\\", ":", "\x00")) and not PurePosixPath(name).is_absolute()


def inspect_payload(root: Path) -> dict:
    """Verify exact inventory, resource hashes and declared dependency closure.

    Manifest schema: waxworks.production_pack/1. Resources are keyed by
    pack-relative paths, each with sha256, bytes and dependency paths.
    The manifest itself is hashed separately, not self-referential.
    """
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("payload must be a real directory")
    actual = set()
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"symlink forbidden: {path}")
        if path.is_file():
            name = path.relative_to(root).as_posix()
            if not _safe_path(name):
                raise ValueError(f"unsafe path: {name}")
            actual.add(name)
        elif not path.is_dir():
            raise ValueError(f"unsupported filesystem entry: {path}")
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("schema") != "waxworks.production_pack/1":
        raise ValueError("unsupported production manifest schema")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", manifest.get("production_id", "")):
        raise ValueError("invalid production id")
    files = manifest["files"]
    if not files or set(files) | {"manifest.json"} != actual or "manifest.json" in files:
        raise ValueError("manifest inventory mismatch")
    folded = [name.casefold() for name in actual]
    if len(set(folded)) != len(folded):
        raise ValueError("case-insensitive filename collision")
    for name, record in sorted(files.items()):
        if not _safe_path(name):
            raise ValueError(f"unsafe resource: {name}")
        data = (root / name).read_bytes()
        if record["sha256"] != _digest(data) or record["bytes"] != len(data):
            raise ValueError(f"resource integrity failure: {name}")
        refs = record["dependencies"]
        if not isinstance(refs, list) or any(not isinstance(ref, str) or ref not in files for ref in refs):
            raise ValueError(f"unresolved dependency: {name}")
    return manifest


def compare_payloads(previous: Path, candidate: Path, accepted_manifest: dict) -> dict:
    """Compare actual generated payloads after verifying previous acceptance."""
    old, new = inspect_payload(previous), inspect_payload(candidate)
    if canonical_json(old) != canonical_json(accepted_manifest):
        raise ValueError("previous export does not reproduce accepted manifest")
    if old["production_id"] != new["production_id"]:
        raise ValueError("production identity mismatch")
    a, b = old["files"], new["files"]
    return {
        "production_id": new["production_id"],
        "changed": canonical_json(old) != canonical_json(new),
        "added": sorted(set(b) - set(a)),
        "removed": sorted(set(a) - set(b)),
        "modified": sorted(name for name in set(a) & set(b) if a[name] != b[name]),
        "previous_sha256": _digest(canonical_json(old)),
        "candidate_sha256": _digest(canonical_json(new)),
    }


def stage_archive(root: Path, destination: Path, *, max_bytes: int = 100_000_000) -> dict:
    """Stage a deterministic compressed archive after structural verification.

    Call only after semantic validation and the changed-output decision.
    Never publishes and preserves existing destination on failure.
    """
    manifest = inspect_payload(root)
    root, destination = Path(root), Path(destination)
    if destination.resolve().is_relative_to(root.resolve()):
        raise ValueError("archive must be outside payload")
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=destination.parent, prefix=".production-")
    os.close(fd)
    try:
        with zipfile.ZipFile(temporary, "w") as archive:
            for name in sorted(set(manifest["files"]) | {"manifest.json"}):
                data = canonical_json(manifest) if name == "manifest.json" else (root / name).read_bytes()
                if name != "manifest.json" and _digest(data) != manifest["files"][name]["sha256"]:
                    raise ValueError(f"payload changed during packaging: {name}")
                info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        size = Path(temporary).stat().st_size
        if size > max_bytes:
            raise ValueError(f"archive exceeds approved size budget: {size} > {max_bytes}")
        report = {"bytes": size, "sha256": _digest(Path(temporary).read_bytes()),
                  "resource_bytes": sum(record["bytes"] for record in manifest["files"].values())}
        os.replace(temporary, destination)
        return report
    finally:
        Path(temporary).unlink(missing_ok=True)
