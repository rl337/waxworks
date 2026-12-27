"""Application operations for maintained production sources; Git stays manual."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from waxworks.production.handoff_model import (
    ArtifactClock,
    ArtifactKey,
    CoordinateFrame,
)
from waxworks.production.handoffs import ProductionHandoffs
from waxworks.production.manager import ProductionManager


class ProjectInjectionStatus(ABC):
    """Allow project actions to probe injection without importing the host config."""

    @abstractmethod
    def status(self, ident: str) -> dict:
        """Report whether the project config resolves in its own graph."""


class ProjectActions:
    """Shared project workflows; CLI presentation and parsing are caller-owned."""

    def __init__(self, manager: ProductionManager, handoffs: ProductionHandoffs,
                 injection: ProjectInjectionStatus):
        self.injection = injection
        self.manager = manager
        self.handoffs = handoffs

    def list(self, *, active: bool = False) -> list[dict]:
        """Inventory registered/unregistered sources without executing their code."""
        return [
            {k: v for k, v in row.items() if k != "manifest"}
            for row in self.manager.discover()
            if not active or (row.get("active") and row["visibility"] != "external")
        ]

    def set_active(self, ident: str, active: bool) -> dict:
        """Write a preview flag by ID and return the selection. Invalid targets raise ValueError."""
        return self.manager.set_active(ident, active)

    def status(self, ident: str | None = None) -> list[dict]:
        """Probe trusted configs independently, keeping ordinary inventory code-free.

        A successful probe verifies pyiv can resolve the selected config. It
        does not require an available GPU, working assets or a film timeline.
        """
        rows = self.list() if ident is None else [{"id": ident}]
        for row in rows:
            if row["id"]:
                row.update(self.injection.status(row["id"]))
            else:
                row.update(injectable=False, injection_error=row.get("error", "Missing manifest"))
        return rows

    def show(self, ident: str) -> dict:
        """Return one unique manifest/location; invalid or missing IDs raise ValueError."""
        return self.manager.get(ident)

    def validate(self, ident: str | None = None, *, strict: bool = False) -> dict:
        """Validate one/all sources; strict treats warnings as failure, without writes."""
        if ident:
            rows = [self.manager.validate(ident)]
        else:
            rows = []
            for row in self.manager.discover():
                if row["state"] == "registered":
                    try:
                        rows.append(self.manager.validate(row["id"]))
                    except ValueError as exc:
                        rows.append(
                            dict(
                                id=row["id"],
                                valid=False,
                                errors=[str(exc)],
                                warnings=[],
                            )
                        )
                else:
                    rows.append(
                        dict(
                            path=row["path"],
                            valid=row["state"] == "unregistered",
                            errors=[row["error"]] if "error" in row else [],
                            warnings=["Unregistered production"]
                            if row["state"] == "unregistered"
                            else [],
                        )
                    )
        for row in rows:
            if row.get("id") and row["valid"]:
                try:
                    row["handoffs"] = self.handoffs.inspect(row["id"])
                except (ValueError, OSError) as exc:
                    row["valid"] = False
                    row["errors"].append(str(exc))
        return dict(
            valid=all(r["valid"] and (not strict or not r["warnings"]) for r in rows),
            productions=rows,
        )

    def init(
        self, ident: str, title: str, author: str, visibility: str = "private", kind: str = "study"
    ) -> dict:
        """Create a private-by-default scaffold; collisions/invalid inputs raise ValueError."""
        return self.manager.create(ident, title, author, visibility, kind)

    def move(
        self,
        ident: str,
        visibility: str,
        *,
        apply: bool = False,
        expected_digest: str | None = None,
    ) -> dict:
        """Preview or explicitly apply a guarded source move; never operate on Git."""
        return self.manager.move(
            ident, visibility, apply=apply, expected_digest=expected_digest
        )

    def source(self, ident: str, relative: str = "") -> Path:
        """Locate an existing source safely after renames; invalid inputs raise ValueError."""
        return self.manager.source(ident, relative)

    def dependency(
        self, ident: str, scope: str, target: str, relative: str = ""
    ) -> Path:
        """Locate declared maintained inputs, rejecting private leaks and undeclared paths."""
        return self.manager.dependency(ident, scope, target, relative)

    def handoff_verify(
        self,
        descriptor: Path,
        producer_root: Path,
        producer_build_root: Path | None = None,
    ) -> dict:
        """Verify selected foreign bytes and return the descriptor digest; no writes."""
        return self.handoffs.verify(descriptor, producer_root, producer_build_root)

    def handoff_consume(
        self,
        ident: str,
        descriptor: Path,
        producer_root: Path,
        expected_digest: str,
        producer_build_root: Path | None = None,
    ) -> dict:
        """Copy a reviewed handoff into private sources; reject changed bytes/digest."""
        return self.handoffs.consume(
            ident, descriptor, producer_root, expected_digest, producer_build_root
        )

    def handoff_inspect(self, ident: str) -> dict:
        """Verify stored receipt bytes offline and return artifact provenance."""
        return self.handoffs.inspect(ident)

    def handoff_export(self, ident: str, selectors: list[str], output: Path) -> dict:
        """Export selected edition/artifact tokens to a new self-contained build folder."""
        return self.handoffs.export(ident, selectors, output)

    def artifact_record(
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
        storage: str = "project",
        coverage_policy: str = "full",
    ) -> dict:
        """Snapshot an authored interchange artifact; mappings use the neutral schema.

        Parents are key mappings, clock and space are optional schema mappings.
        Values are validated before writing; invalid input raises ValueError.
        """
        return self.handoffs.record(
            ident,
            source,
            edition,
            artifact_id,
            role,
            format,
            parents=tuple(ArtifactKey.from_dict(p) for p in parents),
            clock=ArtifactClock.from_dict(clock) if clock is not None else None,
            space=CoordinateFrame.from_dict(space) if space is not None else None,
            storage=storage,
            coverage_policy=coverage_policy,
        )

    def build_path(self, ident: str, relative: str = "") -> Path:
        """Resolve shared disposable output by ID; never create or require a cache."""
        return self.manager.build_path(ident, relative)
