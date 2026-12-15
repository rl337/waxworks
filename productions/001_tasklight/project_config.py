"""Project bindings for First Light."""

from waxworks.di import ProjectConfig as BaseProjectConfig
from waxworks.rendering.metal_renderer import MetalRenderer


class ProjectConfig(BaseProjectConfig):
    """Use the shared Metal renderer and the injected optimisation policy."""

    def get_renderer_class(self):
        return MetalRenderer
