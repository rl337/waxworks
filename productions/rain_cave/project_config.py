"""Project bindings for Riverbed Resonance."""

from waxworks.di import ProjectConfig as BaseProjectConfig
from waxworks.di import TimelineRenderer
from waxworks.production.manager import ProductionManager
from waxworks.rendering.metal_renderer import MetalRenderer


class FilmRenderer(TimelineRenderer):
    """Launch the same local worker used for this film's measured frames."""

    def __init__(self, manager: ProductionManager):
        self.manager = manager

    frame_count = 5184

    def create(self, scene, options, package):
        """Construct the native renderer inside the Metal worker after snapshot setup."""
        from gpu_backend import optimized_backend

        return optimized_backend(scene, options)(package)

    def benchmark(self, job, frames):
        output = self.manager.build_path("riverbed-resonance", "benchmarks/" + job)
        return self.manager.source("riverbed-resonance", "native_pipeline/study.py"), [
            "--output",
            str(output),
            "--samples",
            "128",
            "--no-adaptive",
            "--fast-rays",
            "--draw-lists",
            "--surface-cache",
            "--gpu-debris",
            "--inflight",
            "1",
            "--benchmark-frames",
            *map(str, frames),
        ]


class ProjectConfig(BaseProjectConfig):
    """Use the shared Metal renderer and the injected optimisation policy."""

    def get_renderer_class(self):
        return MetalRenderer

    def get_timeline_renderer_class(self):
        return FilmRenderer
