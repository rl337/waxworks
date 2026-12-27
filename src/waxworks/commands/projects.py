"""Filesystem-only production management, separate from private rendering jobs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pyiv.command import CLICommand, Command

from waxworks.actions import ProjectActions


class _ProjectAction(CLICommand):
    def run(self):
        try:
            result, code = self.action(self.injector.inject(ProjectActions))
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

    @classmethod
    def add_args(cls, parser):
        parser.add_argument(
            "--active", action="store_true", help="Only active managed productions"
        )

    def action(self, manager):
        return (manager.list(active=True) if self.args.active else manager.list()), 0


class ProjectsActivate(_ProjectAction):
    """Select a trusted production for idle previews."""

    @classmethod
    def get_name(cls):
        return "activate"

    @classmethod
    def get_description(cls):
        return "Enable idle previews for a trusted production"

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("id")

    def action(self, manager):
        return manager.set_active(self.args.id, True), 0


class ProjectsDeactivate(ProjectsActivate):
    """Stop scheduling previews and preserve cached frames."""

    @classmethod
    def get_name(cls):
        return "deactivate"

    @classmethod
    def get_description(cls):
        return "Suspend previews without clearing cache"

    def action(self, manager):
        return manager.set_active(self.args.id, False), 0


class ProjectsStatus(_ProjectAction):
    """Resolve trusted project configs and report injection independently of hardware."""

    @classmethod
    def get_name(cls):
        return "status"

    @classmethod
    def get_description(cls):
        return (
            "Check pyiv injection for one or all trusted projects (loads Python code)"
        )

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("id", nargs="?")

    def action(self, manager):
        rows = manager.status(self.args.id)
        failed = any(not row["injectable"] for row in rows)
        return (rows[0] if self.args.id else rows), int(failed)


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
        return manager.show(self.args.id), 0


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
        result = manager.validate(self.args.id, strict=self.args.strict)
        return result, 0 if result["valid"] else 1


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
        parser.add_argument(
            "--kind", choices=["study", "still", "film"], default="study"
        )
        parser.add_argument("--title", required=True)
        parser.add_argument("--author", required=True)
        parser.add_argument(
            "--visibility", choices=["public", "private"], default="private"
        )

    def action(self, manager):
        return manager.init(
            self.args.id,
            self.args.title,
            self.args.author,
            self.args.visibility,
            self.args.kind,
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


class ProjectsArtifact(_ProjectAction):
    """Record one immutable authored artifact using neutral JSON declarations."""

    @classmethod
    def get_name(cls):
        return "artifact"

    @classmethod
    def get_description(cls):
        return "Record an immutable artifact edition"

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("id")
        parser.add_argument("artifact_id")
        parser.add_argument("source")
        for name in ("edition", "role", "format"):
            parser.add_argument("--" + name, required=True)
        for name in ("parents", "clock", "space"):
            parser.add_argument(
                "--" + name, type=json.loads, help="Inline neutral-schema JSON"
            )
        parser.add_argument(
            "--storage", choices=["project", "build"], default="project"
        )
        parser.add_argument(
            "--coverage-policy", choices=["full", "overlap"], default="full"
        )

    def action(self, manager):
        a = self.args
        return manager.artifact_record(
            a.id,
            a.source,
            a.edition,
            a.artifact_id,
            a.role,
            a.format,
            parents=a.parents or (),
            clock=a.clock,
            space=a.space,
            storage=a.storage,
            coverage_policy=a.coverage_policy,
        ), 0


class ProjectsHandoff(_ProjectAction):
    """Parse handoff operations and delegate to shared project actions."""

    @classmethod
    def get_name(cls):
        return "handoff"

    @classmethod
    def get_description(cls):
        return "Verify, consume, inspect or export pinned artifact handoffs"

    @classmethod
    def add_args(cls, parser):
        sub = parser.add_subparsers(dest="handoff_operation", required=True)
        for name in ("verify", "consume"):
            child = sub.add_parser(name)
            if name == "consume":
                child.add_argument("id")
                child.add_argument("--expect-digest", required=True)
            child.add_argument("--handoff", type=Path, required=True)
            child.add_argument("--producer-root", type=Path, required=True)
            child.add_argument("--producer-build-root", type=Path)
        child = sub.add_parser("inspect")
        child.add_argument("id")
        child = sub.add_parser("export")
        child.add_argument("id")
        child.add_argument("--artifact", action="append", required=True)
        child.add_argument("--output", type=Path, required=True)

    def action(self, manager):
        a = self.args
        if a.handoff_operation == "verify":
            return manager.handoff_verify(
                a.handoff, a.producer_root, a.producer_build_root
            ), 0
        if a.handoff_operation == "consume":
            return manager.handoff_consume(
                a.id, a.handoff, a.producer_root, a.expect_digest, a.producer_build_root
            ), 0
        if a.handoff_operation == "inspect":
            return manager.handoff_inspect(a.id), 0
        return manager.handoff_export(a.id, a.artifact, a.output), 0


class ProjectsBuildPath(_ProjectAction):
    """Expose the stable shared build root without creating output."""

    @classmethod
    def get_name(cls):
        return "build-path"

    @classmethod
    def get_description(cls):
        return "Resolve disposable output by production ID"

    @classmethod
    def add_args(cls, parser):
        parser.add_argument("id")
        parser.add_argument("relative", nargs="?", default="")

    def action(self, manager):
        return {"path": str(manager.build_path(self.args.id, self.args.relative))}, 0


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
            ProjectsActivate,
            ProjectsDeactivate,
            ProjectsStatus,
            ProjectsShow,
            ProjectsValidate,
            ProjectsInit,
            ProjectsMove,
            ProjectsBuildPath,
            ProjectsArtifact,
            ProjectsHandoff,
        ]

    def execute(self):
        """Dispatch one action through the existing injector."""
        for child in self.get_subcommands():
            if child.get_name() == self.args.subcommand:
                return child(self.args, injector=self.injector).execute()
        return 2
