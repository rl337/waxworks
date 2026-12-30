"""Public unit/render/layout adapter; private production task delegation stays separate."""

import json
import sys
from pathlib import Path

from pyiv.command import CLICommand

from waxworks.actions import UnitActions
from waxworks.production.unit_encoding import EncoderProgram
from waxworks.production.units import UnitProduction


class UnitsCommand(CLICommand):
    """Inspect pending work or assemble an existing production's verified footage."""

    @classmethod
    def get_name(cls):
        """Return the public command namespace."""
        return "units"

    @classmethod
    def get_description(cls):
        """Return CLI help for the unit assembly boundary."""
        return "Inspect units or assemble render/layout passes from verified local footage"

    @classmethod
    def add_args(cls, parser):
        """Declare maintained-plan, local-root, codec pin and bounded assembly arguments."""
        parser.add_argument("operation", choices=("status", "render-pass", "layout-pass"))
        parser.add_argument("plan", type=Path, help="Maintained unit-production JSON")
        parser.add_argument("--root", type=Path, required=True, help="Local generated footage/run root")
        parser.add_argument("--encoder", required=True, help="Explicit absolute FFmpeg executable path")
        parser.add_argument("--encoder-sha256", required=True, help="Pinned FFmpeg executable SHA-256")
        parser.add_argument("--height", type=int, help="Required preview height for assembly")
        parser.add_argument("--budget-seconds", type=float, default=120)

    def run(self):
        """Parse inputs, call injected actions and print JSON; errors set a nonzero exit."""
        try:
            production = UnitProduction.from_dict(json.loads(self.args.plan.read_text()))
            program = EncoderProgram(self.args.encoder, self.args.encoder_sha256)
            action = self.injector.inject(UnitActions)
            if self.args.operation == "status":
                result = action.status(self.args.root, production, program, budget_seconds=self.args.budget_seconds)
            else:
                if self.args.height is None:
                    raise ValueError("Assembly requires --height")
                method = action.render_pass if self.args.operation == "render-pass" else action.layout_pass
                result = method(self.args.root, production, program, self.args.height, budget_seconds=self.args.budget_seconds)
            print(json.dumps(result, indent=2, sort_keys=True))
            self._exit_code = 0
        except (ValueError, OSError, RuntimeError) as exc:
            print("units: " + str(exc), file=sys.stderr)
            self._exit_code = 1
