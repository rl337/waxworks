"""Filesystem-only production management, separate from private rendering jobs."""

from __future__ import annotations

import argparse
import json
import sys

from pyiv.command import CLICommand, Command

from waxworks.production.manager import ProductionManager


class _ProjectAction(CLICommand):
    def run(self):
        try:
            result, code = self.action(self.injector.inject(ProductionManager))
            print(json.dumps(result, indent=2, sort_keys=True))
            self._exit_code = code
        except (ValueError, OSError) as exc:
            print(f"production: {exc}", file=sys.stderr)
            self._exit_code = 1


class ProjectsList(_ProjectAction):
    """Inventory public/private roots, including unregistered legacy directories."""

    @classmethod
    def get_name(cls):
        return "list"

    @classmethod
    def get_description(cls):
        return "List production IDs, locations and registration state"

    def action(self, manager):
        return [
            {k: v for k, v in row.items() if k != "manifest"}
            for row in manager.discover()
        ], 0


class ProjectsShow(_ProjectAction):
    """Inspect one production by its permanent ID."""

    @classmethod
    def get_name(cls):
        return "show"

    @classmethod
    def get_description(cls):
        return "Show one production manifest and source location"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser):
        parser.add_argument("id")

    def action(self, manager):
        return manager.get(self.args.id), 0


class ProjectsValidate(_ProjectAction):
    """Validate one or all productions without executing their code."""

    @classmethod
    def get_name(cls):
        return "validate"

    @classmethod
    def get_description(cls):
        return "Validate manifest, declared paths, dependencies and source hygiene"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser):
        parser.add_argument("id", nargs="?")
        parser.add_argument(
            "--strict",
            action="store_true",
            help="Treat warnings/unregistered directories as failures",
        )

    def action(self, manager):
        if self.args.id:
            rows = [manager.validate(self.args.id)]
        else:
            rows = []
            for row in manager.discover():
                if row["state"] == "registered":
                    try:
                        rows.append(manager.validate(row["id"]))
                    except ValueError as exc:
                        rows.append(
                            {
                                "id": row["id"],
                                "valid": False,
                                "errors": [str(exc)],
                                "warnings": [],
                            }
                        )
                else:
                    rows.append(
                        {
                            "path": row["path"],
                            "valid": row["state"] == "unregistered",
                            "errors": [row["error"]] if "error" in row else [],
                            "warnings": ["Unregistered production"]
                            if row["state"] == "unregistered"
                            else [],
                        }
                    )
        passed = all(
            r["valid"] and (not self.args.strict or not r["warnings"]) for r in rows
        )
        return {"valid": passed, "productions": rows}, 0 if passed else 1


class ProjectsInit(_ProjectAction):
    """Create a standard source scaffold without initializing Git."""

    @classmethod
    def get_name(cls):
        return "init"

    @classmethod
    def get_description(cls):
        return "Create a production scaffold (private by default)"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser):
        parser.add_argument("id")
        parser.add_argument("--title", required=True)
        parser.add_argument("--author", required=True)
        parser.add_argument(
            "--visibility", choices=["public", "private"], default="private"
        )

    def action(self, manager):
        return manager.create(
            self.args.id, self.args.title, self.args.author, self.args.visibility
        ), 0


class ProjectsMove(_ProjectAction):
    """Preview or apply an explicit source relocation; Git remains manual."""

    @classmethod
    def get_name(cls):
        return "move"

    @classmethod
    def get_description(cls):
        return "Plan a public/private move; --apply performs it without Git operations"

    @classmethod
    def add_args(cls, parser: argparse.ArgumentParser):
        parser.add_argument("id")
        parser.add_argument("--to", choices=["public", "private"], required=True)
        parser.add_argument("--apply", action="store_true")
        parser.add_argument(
            "--expect-digest", help="Reject changes since a previously reviewed plan"
        )

    def action(self, manager):
        result = manager.move(
            self.args.id,
            self.args.to,
            apply=self.args.apply,
            expected_digest=self.args.expect_digest,
        )
        return result, 0 if result["can_move"] else 1


class ProjectsCommand(Command):
    """Manage maintained productions through the registered pyiv command tree."""

    @classmethod
    def get_name(cls):
        """Return the stable projects command token."""
        return "projects"

    @classmethod
    def get_description(cls):
        """Describe filesystem production management in CLI help."""
        return (
            "Create, inspect, validate and move productions; Git operations are manual"
        )

    @classmethod
    def get_subcommands(cls):
        """Return the explicitly registered management actions."""
        return [
            ProjectsList,
            ProjectsShow,
            ProjectsValidate,
            ProjectsInit,
            ProjectsMove,
        ]

    def execute(self):
        """Dispatch one action through the existing injector."""
        for child in self.get_subcommands():
            if child.get_name() == self.args.subcommand:
                return child(self.args, injector=self.injector).execute()
        return 2
