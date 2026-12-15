"""Project bindings for First Light."""

from waxworks.di import ProjectConfig as BaseProjectConfig
from waxworks.di import TimelineRenderer
from waxworks.production.manager import ProductionManager
from waxworks.rendering.metal_renderer import MetalRenderer


class MastheadRenderer(TimelineRenderer):
    """First Light has one authored still at frame zero."""

    frame_count = 1
    project_id = "first-light"

    def __init__(self, manager: ProductionManager):
        self.manager = manager

    def command(self):
        return self.manager.source(self.project_id, "render_masthead.py"), ["--reuse-photons"]


class ProjectConfig(BaseProjectConfig):
    """Use the shared Metal renderer and the injected optimisation policy."""

    def get_renderer_class(self):
        return MetalRenderer

    def get_timeline_renderer_class(self):
        return MastheadRenderer
