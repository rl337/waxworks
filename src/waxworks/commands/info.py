"""``waxworks info`` — workspace / host summary."""

from __future__ import annotations

from pyiv.command import CLICommand

from waxworks.actions import InfoActions


class InfoCommand(CLICommand):
    """Show waxworks version, workspace, and generator store paths.

    Invoked through the pyiv command runner with parsed arguments and an injector.
    See the generated CLI reference for options and the action examples for usage.
    """
    @classmethod
    def get_name(cls) -> str:
        """Return the stable command token used by the public CLI parser."""
        return "info"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing summary displayed in command help."""
        return "Show waxworks version, workspace, and generator store paths"

    def run(self) -> None:
        """Execute InfoCommand with parsed arguments and injected services; emit output and set the exit code."""
        data = self.injector.inject(InfoActions).show()
        print(f"waxworks {data.pop('version')}")
        for name, value in data.items():
            print(f'{name}: {value}')
        self._exit_code = 0
