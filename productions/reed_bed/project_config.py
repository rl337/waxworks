"""Reed Bed production bindings."""

import os

from waxworks.di import ProjectConfig as BaseProjectConfig
from waxworks.di import TimelineRenderer
from waxworks.rendering.devices import NvidiaTarget
from waxworks.rendering.metal_renderer import MetalRenderer


class ReedBedTimeline(TimelineRenderer):
    """Full UHD cycle from the opening storm through seed return."""

    project_id = "reed-bed"

    @property
    def spark_host(self):
        """Resolve an optional, operator-selected rendering destination."""
        return NvidiaTarget(os.getenv("WAXWORKS_SPARK_HOST") or None).host

    def idle_preview(self):
        """Provide the cached 24 fps preview pipeline to the local watcher."""
        if not self.spark_host:
            raise ValueError("Set WAXWORKS_SPARK_HOST to use Reed Bed previews")
        from reed_idle import ReedPreview

        return ReedPreview()

    def command(self):
        return self.manager.workspace.root / "scripts/reed_timeline.py", []


class ProjectConfig(BaseProjectConfig):
    def get_renderer_class(self):
        return MetalRenderer

    def get_timeline_renderer_class(self):
        return ReedBedTimeline
