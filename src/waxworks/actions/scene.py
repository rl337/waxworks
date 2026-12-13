"""Application operations for authored geometry, optical studies and weather."""

from __future__ import annotations

from waxworks.environment.weather import WeatherState, WeatherTimeline
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.base import MeshObject
from waxworks.rendering.dielectric import DielectricMaterial
from waxworks.rendering.render_contract import (
    RenderRequest,
    RenderResult,
    RenderService,
)


class SceneActions:
    """Evaluate authored objects without terminal IO or implicit device selection."""

    def __init__(self, renderer: RenderService):
        self.renderer = renderer

    def mesh(self, model: MeshObject, segments: int = 64) -> list[Mesh]:
        """Build fresh mesh parts in metres/Z-up; invalid parameters raise ValueError."""
        return model.mesh(segments)

    def transmission(
        self, material: DielectricMaterial, distance_m: float
    ) -> tuple[float, float, float]:
        """Evaluate material absorption along a glass path in metres; no rendering claim."""
        return material.transmittance(distance_m)

    def weather(
        self,
        timeline: WeatherTimeline,
        seconds: float,
        position: tuple[float, float, float] = (0, 0, 0),
    ) -> WeatherState:
        """Sample deterministic weather at world metres/time seconds; invalid inputs fail."""
        return timeline.sample(seconds, position)

    def render(self, request: RenderRequest) -> RenderResult:
        """Render through the injected backend with request budgets and cancellation intact."""
        return self.renderer.render(request)
