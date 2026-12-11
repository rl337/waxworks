"""``waxworks recipes`` — list DurableGraphGenerator catalog ids."""

from __future__ import annotations

from mechaharness.durable_graph_generator import DurableGraphGenerator
from pyiv.command import CLICommand


class RecipesCommand(CLICommand):
    """List MechaHarness / Waxworks Agentic Recipes available to generator.

    Invoked through the pyiv command runner with parsed arguments and an injector.
    See the generated CLI reference for options and the action examples for usage.
    """
    @classmethod
    def get_name(cls) -> str:
        """Return the stable command token used by the public CLI parser."""
        return "recipes"

    @classmethod
    def get_description(cls) -> str:
        """Return the operator-facing summary displayed in command help."""
        return "List MechaHarness / Waxworks Agentic Recipes available to generator"

    def run(self) -> None:
        """Execute RecipesCommand with parsed arguments and injected services; emit output and set the exit code."""
        if self.injector is None:
            raise RuntimeError("RecipesCommand requires an injector")
        gen = self.injector.inject(DurableGraphGenerator)
        recipes = gen.list_recipes()
        for recipe in recipes:
            soft = ",".join(recipe.soft_points) if recipe.soft_points else "-"
            ver = recipe.version or "-"
            print(f"{recipe.recipe_id}\tv{ver}\tsoft=[{soft}]")
        print(f"# {len(recipes)} recipes")
        self._exit_code = 0
