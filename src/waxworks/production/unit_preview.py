"""Thin unit/render/layout coordinator for the existing idle-preview protocol."""

from abc import ABC, abstractmethod

from waxworks.actions.units import UnitActions


class UnitRenderer(ABC):
    """Production-owned bounded renderer; owns source-frame checkpoints and recovery."""

    @abstractmethod
    def render_batch(self, root, production, unit, level, actions, stop):
        """Render a bounded batch; publish_unit only after all source frames verify.

        root and actions share an execution machine. Respect stop.is_set(),
        preserve completed frames, and poll it before publishing completion.
        This method never assembles review movies or changes the edit.
        """


class UnitPreview:
    """Use one level barrier without changing the shared preview scheduler.

    Inject an action and a production-owned renderer. next_height only reads;
    render_batch does exactly one pending unit/render/layout operation. Shared
    queue-compatible levels should use 480/1080; no parallel execution is implied.
    """

    def __init__(self, root, production, program, actions: UnitActions, renderer: UnitRenderer):
        self.root, self.production, self.program = root, production, program
        self.actions, self.renderer = actions, renderer

    def next_height(self):
        """Return first unfinished preview height, or None after layout completion."""
        return self.actions.status(self.root, self.production, self.program)["height"]

    def render_batch(self, stop):
        """Execute one current operation; propagate failure/cancellation for the operator."""
        if stop.is_set():
            return
        row = self.actions.status(self.root, self.production, self.program)
        if row["stage"] == "complete":
            return
        level = next(q for q in self.production.levels if q.height == row["height"])
        if row["stage"] == "unit":
            unit = next(u for u in self.production.units if u.id == row["unit"])
            self.renderer.render_batch(self.root, self.production, unit, level, self.actions, stop)
        elif row["stage"] == "render":
            self.actions.render_pass(self.root, self.production, self.program, level.height, stop=stop.is_set)
        else:
            self.actions.layout_pass(self.root, self.production, self.program, level.height, stop=stop.is_set)
