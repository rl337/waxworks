"""CLI entrypoint: pyiv CommandRunner + WaxworksConfig injector."""

from __future__ import annotations

import os
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import List, Optional

from pyiv.command import CommandRunner

from waxworks.commands import ROOT_COMMANDS
from waxworks.di import WaxworksConfig, build_injector


@contextmanager
def _project_paths(directories, defaults):
    """Expose trusted collections for this command and its child interpreters only.

    Append in declaration order so installed dependencies keep precedence.
    The production manager uses the same roots for metadata-only discovery.
    Never change the parent shell or persist paths between embedded CLI calls.
    """
    inherited_dirs = os.environ.get("WAXWORKS_PROJECT_DIRS", "").split(os.pathsep)
    supplied = [Path(p).expanduser().resolve() for p in directories]
    supplied.extend(Path(p).expanduser().resolve() for p in inherited_dirs if p)
    supplied = list(dict.fromkeys(supplied))
    for path in supplied:
        if not path.is_dir() or os.pathsep in str(path):
            raise ValueError(f"Invalid project directory: {path}")
    roots = list(map(str, supplied))
    original = sys.path[:]
    saved = {k: os.environ.get(k) for k in ("PYTHONPATH", "WAXWORKS_PROJECT_DIRS")}
    try:
        sys.path.extend(p for p in roots if p not in sys.path)
        inherited = saved["PYTHONPATH"].split(os.pathsep) if saved["PYTHONPATH"] else []
        os.environ["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(inherited + roots))
        # Child workspaces discover their own defaults. Only propagate extra roots.
        os.environ["WAXWORKS_PROJECT_DIRS"] = os.pathsep.join(
            p for p in roots if p not in defaults
        )
        yield
    finally:
        sys.path[:] = original
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def main(
    argv: Optional[List[str]] = None, *, config: WaxworksConfig | None = None
) -> int:
    """Dispatch arguments via pyiv; optionally use an explicit host/test Config."""
    config = config or WaxworksConfig()
    runner = CommandRunner(config=config)
    parser = runner.create_parser(
        prog="waxworks",
        description="Local modelling tools and durable asset recipes",
        commands=ROOT_COMMANDS,
    )
    workspace = config.get_production_workspace()
    # Missing collections are normal in fresh workspaces and public-only clones.
    defaults = [
        str(p.resolve())
        for p in (workspace.directory("public"), workspace.directory("private"))
        if p.is_dir()
    ]
    parser.add_argument(
        "--project-dir",
        action="append",
        default=defaults,
        metavar="DIR",
        help="Add a trusted collection (repeatable). Defaults to productions/ and "
        "local-assets/productions/ under the workspace when present.",
    )
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    command_class = ROOT_COMMANDS.get(args.command)
    if command_class is None:
        parser.error(f"Unknown command: {args.command}")
        return 2

    for directory in args.project_dir:
        if not Path(directory).expanduser().is_dir() or os.pathsep in directory:
            parser.error(f"Invalid project directory {directory!r}")
    with _project_paths(args.project_dir, defaults):
        injector = build_injector(config)
        command = command_class(args, injector=injector)
        return command.execute()


def cli() -> None:
    """Console-script entry used by ``[project.scripts] waxworks``."""
    raise SystemExit(main())


if __name__ == "__main__":
    cli()
