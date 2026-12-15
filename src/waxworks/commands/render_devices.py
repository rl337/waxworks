"""Local device inventory adapter."""

import json
from dataclasses import asdict

from pyiv.command import CLICommand

from waxworks.actions import RenderActions


class RenderDevicesCommand(CLICommand):
    """Print local runtime observations as JSON."""

    @classmethod
    def get_name(cls):
        """Return the CLI command token."""
        return "render-devices"

    @classmethod
    def get_description(cls):
        """Describe inventory scope in command help."""
        return "Inspect local graphics runtimes without rendering"

    def run(self):
        """Format discovery results without choosing a backend."""
        print(
            json.dumps(
                [dict(asdict(d),profile=d.profile) for d in self.injector.inject(RenderActions).devices()]
            )
        )
        self._exit_code = 0
