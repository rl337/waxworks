"""CLI entrypoint: pyiv CommandRunner + WaxworksConfig injector."""

from __future__ import annotations

import sys
from typing import List, Optional

from pyiv.command import CommandRunner

from waxworks.commands import ROOT_COMMANDS
from waxworks.di import WaxworksConfig, build_injector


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
    args = parser.parse_args(argv if argv is not None else sys.argv[1:])
    command_class = ROOT_COMMANDS.get(args.command)
    if command_class is None:
        parser.error(f"Unknown command: {args.command}")
        return 2

    injector = build_injector(config)
    command = command_class(args, injector=injector)
    return command.execute()


def cli() -> None:
    """Console-script entry used by ``[project.scripts] waxworks``."""
    raise SystemExit(main())


if __name__ == "__main__":
    cli()
