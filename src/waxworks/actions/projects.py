"""Application operations for maintained production sources; Git stays manual."""

from __future__ import annotations

from pathlib import Path

from waxworks.production.manager import ProductionManager


class ProjectActions:
    """Shared project workflows; CLI presentation and parsing are caller-owned."""

    def __init__(self, manager: ProductionManager):
        self.manager = manager

    def list(self) -> list[dict]:
        """Inventory registered/unregistered sources without executing their code."""
        return [
            {k: v for k, v in row.items() if k != "manifest"}
            for row in self.manager.discover()
        ]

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
        return dict(
            valid=all(r["valid"] and (not strict or not r["warnings"]) for r in rows),
            productions=rows,
        )

    def init(
        self, ident: str, title: str, author: str, visibility: str = "private"
    ) -> dict:
        """Create a private-by-default scaffold; collisions/invalid inputs raise ValueError."""
        return self.manager.create(ident, title, author, visibility)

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
