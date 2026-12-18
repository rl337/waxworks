"""Project bindings for Riverbed Resonance."""

from waxworks.di import ProjectConfig as BaseProjectConfig
from waxworks.di import TimelineRenderer
from waxworks.rendering.metal_renderer import MetalRenderer


class FilmRenderer(TimelineRenderer):
    """Launch the same local worker used for this film's measured frames."""


    project_id = "riverbed-resonance"

    def create(self, scene, options, package):
        """Construct the native renderer inside the Metal worker after snapshot setup."""
        from gpu_backend import optimized_backend

        return optimized_backend(scene, options)(package)

    def command(self):
        return self.manager.source(self.project_id, "native_pipeline/study.py"), [
            "--samples",
            "128",
            "--no-adaptive",
            "--fast-rays",
            "--draw-lists",
            "--surface-cache",
            "--gpu-debris",
            "--inflight",
            "1",
        ]


class ProjectConfig(BaseProjectConfig):
    """Use the shared Metal renderer and the injected optimisation policy."""

    def get_renderer_class(self):
        return MetalRenderer

    def get_timeline_renderer_class(self):
        return FilmRenderer
