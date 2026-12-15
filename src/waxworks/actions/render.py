"""Explicit rendering policy and independent motion/ray operations."""

from waxworks.environment.mesh_motion import MeshInterval
from waxworks.rendering.devices import (
    Backend,
    Delivery,
    Device,
    Discovery,
    Execution,
    Selection,
)
from waxworks.rendering.moving_geometry import RayGeometry
from waxworks.rendering.optical_batch import (
    OpticalBatch,
    OpticalDelivery,
    OpticalExecution,
)
from waxworks.rendering.ray_query import (
    Decision,
    GeometryBuilder,
    MotionSampler,
    Ray,
    RayResolver,
    Verification,
)
from waxworks.rendering.render_contract import RenderRequest


class RenderActions:
    """Discover runtimes, render an inspection request or resolve a motion ray.

    >>> from waxworks.actions import RenderActions
    >>> from waxworks.rendering.devices import Backend, Selection
    >>> from waxworks.di import build_injector
    >>> from waxworks.rendering.material_study import study_request
    >>> actions = build_injector().inject(RenderActions)
    >>> actions.render(study_request(size=8), Selection(Backend.CPU)).image.backend
    'python'
    """

    def __init__(
        self,
        discovery: Discovery,
        execution: Execution,
        optics: OpticalExecution,
        sampler: MotionSampler,
        geometry: GeometryBuilder,
        resolver: RayResolver,
    ):
        self.optics = optics
        self.discovery, self.execution = discovery, execution
        self.sampler, self.geometry, self.resolver = sampler, geometry, resolver

    def devices(self) -> tuple[Device, ...]:
        """Inspect runtime visibility without rendering or contacting remote hosts."""
        return tuple(self.discovery.probe(b) for b in Backend if b != Backend.AUTO)

    def render(
        self, request: RenderRequest, policy: Selection = Selection()
    ) -> Delivery:
        """Execute an inspection job or propagate unavailable, invalid or stopped errors."""
        return self.execution.execute(request, policy)

    def pose(
        self, motion: MeshInterval, seconds: float, previous: RayGeometry | None = None
    ) -> RayGeometry:
        """Build or refit a snapshot at absolute seconds. Invalid poses raise ValueError."""
        return self.geometry.prepare(self.sampler.sample(motion, seconds), previous)

    def trace(
        self, pose: RayGeometry, ray: Ray, policy: Verification = Verification()
    ) -> Decision:
        """Resolve a single ray in metres. Excess exact work raises RenderStopped."""
        return self.resolver.resolve(pose, ray, policy)

    def optical(self, batch: OpticalBatch, policy: Selection) -> OpticalDelivery:
        """Trace 128 samples per pixel with local auto selection or explicit CUDA or OptiX.

        Return verified RGB frames and timings. Unsupported features and worker
        errors raise RenderUnavailable. Cancellation or a deadline raises RenderStopped.
        """
        return self.optics.execute(batch, policy)
