"""Bounded, local artifact exchange; never execute a producer or mutate Git."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

from waxworks.production.handoff_model import (
    Artifact,
    ArtifactKey,
    Handoff,
    relative_path,
)
from waxworks.production.manager import ProductionManager
from waxworks.production.project import _safe, _scoped_path

_METADATA_LIMIT = 8_000_000
_PAYLOAD_LIMIT = 4 * 1024**3


def _bytes(path: Path) -> bytes:
    _safe(path, path.parent)
    if not path.is_file() or path.stat().st_size > _METADATA_LIMIT:
        raise ValueError("Missing or oversized handoff metadata")
    with path.open("rb") as stream:
        data = stream.read(_METADATA_LIMIT + 1)
    if len(data) > _METADATA_LIMIT:
        raise ValueError("Handoff metadata budget exceeded")
    return data


def _hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _json(value) -> bytes:
    return (
        json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()


def _file(root: Path, relative: str) -> Path:
    relative_path(relative)
    if any(
        p.startswith(".") or p in {"credentials.json", "node_modules"}
        for p in Path(relative).parts
    ):
        raise ValueError("Hidden or credential paths are not artifacts")
    path = _safe(root / relative, root)
    if not path.is_file() or path.stat().st_size > _PAYLOAD_LIMIT:
        raise ValueError("Missing, special or oversized artifact payload")
    return path


def _portable_json(value):
    """Reject host filesystem locators in new authored JSON, including map keys."""
    from waxworks.production.project import relative_path as local_path

    if isinstance(value, dict):
        for key, item in value.items():
            _portable_json(key)
            _portable_json(item)
    elif isinstance(value, list):
        for item in value:
            _portable_json(item)
    elif isinstance(value, str):
        if value.startswith(("https://", "http://")):
            return
        if value.startswith(("$project/", "$build/")):
            local_path(value.split("/", 1)[1])
        elif (
            value.startswith(("/", "~/", "$", "file:"))
            or "\\" in value
            or re.match(r"^[A-Za-z]:[/\\]", value)
            or ".." in value.split("/")
        ):
            raise ValueError("Non-portable path in authored JSON")


def _merge(nodes: dict, graph: Handoff) -> None:
    for artifact in graph.artifacts:
        old = nodes.get(artifact.key.identity)

        def immutable(value):
            data = value.to_dict()
            return {k: v for k, v in data.items() if k not in {"path", "root"}}

        if old is not None and immutable(old) != immutable(artifact):
            raise ValueError("Conflicting immutable artifact identity")
        nodes[artifact.key.identity] = artifact
    if len(nodes) > 1024:
        raise ValueError("Production artifact inventory budget exceeded")


def _closure(nodes: dict, roots: tuple[ArtifactKey, ...]) -> Handoff:
    selected = {}

    def visit(key, depth=0):
        if depth > 64:
            raise ValueError("Handoff ancestry depth exceeded")
        if key.identity in selected:
            return
        node = nodes.get(key.identity)
        if node is None or node.key != key:
            raise ValueError("Missing or mismatched artifact parent")
        selected[key.identity] = node
        for parent in node.parents:
            visit(parent, depth + 1)

    for root in roots:
        visit(root)
    graph = Handoff(roots, tuple(selected.values()))
    graph.validate()
    return graph


class ProductionHandoffs:
    """Manage immutable private source receipts and explicit build exports.

    Inject a ProductionManager. Payloads are capped at 4 GiB per exchange,
    metadata at 8 MB, and graphs at 1024 nodes. Operations raise ValueError or
    OSError on invalid input. No networking, rendering or producer execution.
    """

    def __init__(self, manager: ProductionManager):
        self.manager = manager

    def _root(self, ident: str, *, write=False) -> Path:
        row = self.manager.get(ident)
        if write and row["visibility"] != "private":
            raise ValueError("Record or consume in a private working production first")
        return self.manager.source(ident)

    def _directory(self, root):
        return _safe(root / "editions" / "exchanges", root)

    @contextmanager
    def _lock(self):
        # Shared with source relocation so a managed move cannot race an import.
        with self.manager._lock():
            yield

    def _load(self, root):
        nodes, payloads, receipts = {}, {}, []
        directory = self._directory(root)
        if not directory.exists():
            return nodes, payloads, receipts
        entries = sorted(directory.iterdir())
        if len(entries) > 1024:
            raise ValueError("Receipt count budget exceeded")
        for entry in entries:
            _safe(entry, root)
            if not entry.is_dir():
                raise ValueError("Unexpected receipt entry")
            raw = _bytes(entry / "handoff.json")
            digest = hashlib.sha256(raw).hexdigest()
            if entry.name != digest:
                raise ValueError("Changed saved handoff descriptor")
            graph = Handoff.from_dict(json.loads(raw))
            receipt = json.loads(_bytes(entry / "receipt.json"))
            expected = {"schema", "handoff_sha256", "payloads"}
            if (
                not isinstance(receipt, dict)
                or set(receipt) != expected
                or receipt["schema"] != "waxworks.handoff-receipt/1"
                or receipt["handoff_sha256"] != digest
            ):
                raise ValueError("Invalid saved receipt")
            rows = receipt["payloads"]
            if not isinstance(rows, list) or len(rows) != len(graph.roots):
                raise ValueError("Incomplete root payload closure")
            keys = []
            for row in rows:
                if not isinstance(row, dict) or set(row) != {"key", "path"}:
                    raise ValueError("Invalid receipt payload")
                key = ArtifactKey.from_dict(row["key"])
                path = _file(entry, row["path"])
                if _hash(path) != key.sha256:
                    raise ValueError("Corrupt saved payload: " + key.id)
                keys.append(key)
                payloads[key.identity] = path
            if keys != list(graph.roots):
                raise ValueError("Receipt roots differ from descriptor")
            _merge(nodes, graph)
            receipts.append(digest)
        return nodes, payloads, receipts

    def inspect(self, ident: str) -> dict:
        """Verify every saved receipt and return identities; never read foreign roots."""
        nodes, payloads, receipts = self._load(self._root(ident))
        return dict(
            valid=True,
            receipts=receipts,
            artifacts=[n.to_dict() for n in nodes.values()],
            verified_payloads=len(payloads),
            ancestry_only_records=len(nodes.keys() - payloads.keys()),
        )

    def verify(
        self,
        descriptor: Path,
        producer_root: Path,
        producer_build_root: Path | None = None,
    ) -> dict:
        """Verify selected bytes against a bounded descriptor; return its review digest.

        Roots are explicit machine-local arguments. Only selected root payloads
        are hashed; ancestor metadata is validated, not claimed as verified bytes.
        """
        raw = _bytes(Path(descriptor).absolute())
        graph = Handoff.from_dict(json.loads(raw))
        sources = self._sources(
            graph, Path(producer_root).absolute(), producer_build_root
        )
        return dict(
            sha256=hashlib.sha256(raw).hexdigest(),
            roots=[k.to_dict() for k in graph.roots],
            payload_bytes=sum(p.stat().st_size for p in sources),
            ancestry_only_records=len(graph.artifacts) - len(graph.roots),
            timing=graph.validate(),
            adapter=graph.adapter,
        )

    def _sources(self, graph, root, build_root):
        if len({(k.producer, k.project) for k in graph.roots}) != 1:
            raise ValueError("Selected roots must belong to one producer/project")
        nodes = {n.key.identity: n for n in graph.artifacts}
        paths, total = [], 0
        for key in graph.roots:
            node = nodes[key.identity]
            if node.root == "build" and build_root is None:
                raise ValueError("Explicit producer build root required")
            base = root if node.root == "project" else Path(build_root).absolute()
            path = _file(base, node.path)
            total += path.stat().st_size
            if total > _PAYLOAD_LIMIT:
                raise ValueError("Exchange payload budget exceeded")
            if _hash(path) != key.sha256:
                raise ValueError("Changed producer output: " + key.id)
            paths.append(path)
        return paths

    def _save(self, root, graph, raw, sources):
        nodes, _, receipts = self._load(root)
        if len(receipts) >= 1024:
            raise ValueError("Receipt count budget exceeded")
        _merge(nodes, graph)
        if len(raw) > _METADATA_LIMIT:
            raise ValueError("Handoff metadata budget exceeded")
        digest = hashlib.sha256(raw).hexdigest()
        directory = self._directory(root)
        destination = directory / digest
        if destination.exists():
            raise ValueError("Receipt already exists")
        directory.mkdir(parents=True, exist_ok=True)
        # Stage outside the discovered receipt namespace, on the same filesystem.
        with tempfile.TemporaryDirectory(prefix=".handoff-", dir=root) as temporary:
            stage = Path(temporary) / "receipt"
            stage.mkdir()
            rows = []
            for index, (key, source) in enumerate(
                zip(graph.roots, sources, strict=True)
            ):
                name = f"payload-{index}"
                with source.open("rb") as src, (stage / name).open("xb") as dst:
                    copied = 0
                    while chunk := src.read(1024 * 1024):
                        copied += len(chunk)
                        if copied > _PAYLOAD_LIMIT:
                            raise ValueError("Growing payload exceeds budget")
                        dst.write(chunk)
                if _hash(stage / name) != key.sha256:
                    raise ValueError("Producer changed during import")
                rows.append(dict(key=key.to_dict(), path=name))
            (stage / "handoff.json").write_bytes(raw)
            (stage / "receipt.json").write_bytes(
                _json(
                    dict(
                        schema="waxworks.handoff-receipt/1",
                        handoff_sha256=digest,
                        payloads=rows,
                    )
                )
            )
            if destination.exists():
                raise ValueError("Receipt destination collision")
            os.rename(stage, destination)
        return dict(
            sha256=digest,
            receipt=str(destination.relative_to(root)),
            roots=[k.to_dict() for k in graph.roots],
            ancestry_only_records=len(graph.artifacts) - len(graph.roots),
        )

    def consume(
        self,
        ident: str,
        descriptor: Path,
        producer_root: Path,
        expected_digest: str,
        producer_build_root: Path | None = None,
    ) -> dict:
        """Snapshot a reviewed handoff into a private production, atomically.

        A stale digest, conflicting identity or changed bytes raises ValueError.
        Receipts contain no machine-specific producer paths. Git stays manual.
        """
        with self._lock():
            root = self._root(ident, write=True)
            raw = _bytes(Path(descriptor).absolute())
            if hashlib.sha256(raw).hexdigest() != expected_digest:
                raise ValueError("Handoff changed since review")
            graph = Handoff.from_dict(json.loads(raw))
            if any(
                n.role.lower()
                in {"reference", "reference-media", "downloaded-reference"}
                for n in graph.artifacts
            ):
                raise ValueError(
                    "Downloaded references belong in build/reference caches"
                )
            paths = self._sources(
                graph, Path(producer_root).absolute(), producer_build_root
            )
            return self._save(root, graph, raw, paths)

    def record(
        self,
        ident: str,
        source: str,
        edition: str,
        artifact_id: str,
        role: str,
        format: str,
        *,
        parents=(),
        clock=None,
        space=None,
        storage="project",
        coverage_policy="full",
    ) -> dict:
        """Pin authored bytes as a new Waxworks edition with explicitly selected parents.

        Source is relative to the production (or build for storage='build').
        Generated outputs stay in build; this operation intentionally snapshots
        only explicitly selected interchange payloads into maintained editions.
        """
        with self._lock():
            root = self._root(ident, write=True)
            if storage not in ("project", "build"):
                raise ValueError("Unknown source storage")
            if role.lower() in {"reference", "reference-media", "downloaded-reference"}:
                raise ValueError("Downloaded references are not authored artifacts")
            parent = root if storage == "project" else self.manager.build_path(ident)
            path = _file(parent, _scoped_path(source, storage))
            if path.suffix.lower() == ".json" or format.split(";")[0] == "application/json":
                _portable_json(json.loads(_bytes(path)))
            nodes, _, _ = self._load(root)
            key = ArtifactKey("waxworks", ident, edition, artifact_id, _hash(path))
            if key.identity in nodes:
                raise ValueError(
                    "Artifact edition already exists; choose a new edition"
                )
            # The portable locator addresses the saved root payload, not a mutable source.
            node = Artifact(
                key,
                "payload-0",
                role,
                format,
                tuple(parents),
                clock,
                space,
                coverage_policy,
            )
            nodes[key.identity] = node
            graph = _closure(nodes, (key,))
            report = self._save(root, graph, _json(graph.to_dict()), [path])
            return dict(artifact=node.to_dict(), **report)

    def export(self, ident: str, selectors: list[str], output: Path) -> dict:
        """Write a new self-contained handoff directory beneath build.

        Selectors are edition/artifact tokens belonging to this Waxworks project.
        Output contains handoff.json and payloads; pass it as producer_root to the
        consumer. Existing outputs are never overwritten. Serialization is stable.
        """
        with self._lock():
            root = self._root(ident)
            nodes, payloads, _ = self._load(root)
            roots = []
            for selector in selectors:
                parts = selector.split("/")
                if len(parts) != 2:
                    raise ValueError("Select edition/artifact")
                node = nodes.get(("waxworks", ident, *parts))
                if node is None or node.key.identity not in payloads:
                    raise ValueError("Unknown local artifact: " + selector)
                roots.append(node.key)
            graph = _closure(nodes, tuple(roots))
            # Export locators are deterministic and relative to the new bundle.
            exported = []
            from dataclasses import replace

            for node in graph.artifacts:
                if node.key in roots:
                    node = replace(
                        node, path=f"payload-{roots.index(node.key)}", root="project"
                    )
                exported.append(node)
            graph = Handoff(tuple(roots), tuple(exported))
            graph.validate()
            build = self.manager.workspace.root / "build"
            output = Path(output)
            output = (
                output if output.is_absolute() else self.manager.workspace.root / output
            )
            if ".." in output.parts:
                raise ValueError("Unsafe output path")
            _safe(output, build)
            if output.exists():
                raise ValueError("Output already exists")
            output.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(
                prefix=".export-", dir=output.parent
            ) as temporary:
                stage = Path(temporary) / "bundle"
                stage.mkdir()
                for index, key in enumerate(roots):
                    shutil.copyfile(payloads[key.identity], stage / f"payload-{index}")
                    if _hash(stage / f"payload-{index}") != key.sha256:
                        raise ValueError("Saved payload changed during export")
                raw = _json(graph.to_dict())
                (stage / "handoff.json").write_bytes(raw)
                if output.exists():
                    raise ValueError("Output destination collision")
                os.rename(stage, output)
            return dict(
                path=str(output / "handoff.json"),
                producer_root=str(output),
                sha256=hashlib.sha256(raw).hexdigest(),
            )
