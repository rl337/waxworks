"""First-match renderer selection, from measured silicon to portable APIs.

The chain inspects cheap device evidence before constructing anything. A
handler declines by returning false from accepts. Once selected it inherits
ordinary rendering from its parent, overriding only the measured differences.
An execution error is not a decline. Explicit requests never change APIs.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from time import perf_counter

from waxworks.rendering.devices import (
    Backend,
    Delivery,
    Device,
    Discovery,
    Execution,
    NvidiaAdapter,
    Selection,
)
from waxworks.rendering.hardware import WebGLPolicy
from waxworks.rendering.metal_optimization import MetalOptimizationPolicy, MetalPlan
from waxworks.rendering.metal_renderer import MetalRenderer
from waxworks.rendering.opengl_renderer import OpenGLRenderer
from waxworks.rendering.python_renderer import PythonRenderer
from waxworks.rendering.render_contract import RenderUnavailable, _checkpoint


class GenericRendererBackend(Execution):
    """Shared capability and output contract. The reference implementation is CPU."""
    temporal_engine = "cpu"


    api = Backend.CPU
    local_optimizations: tuple[str, ...] = ()

    @classmethod
    def supported_optimizations(cls) -> dict[str, type]:
        """Map documented optimisation IDs to their defining backend classes.

        Walk from base to leaf so a refinement can redeclare an inherited
        entry. Each call returns independent metadata without probing a device.
        Support describes available paths. Inspect the actual job plan for
        activation, since a handler can serve several unrelated workloads.

        >>> M5Backend.supported_optimizations()["metal-refit"].__name__
        'MetalBackend'
        >>> "snow-tiles" in MetalBackend.supported_optimizations()
        False
        """
        return {
            key: owner
            for owner in reversed(cls.__mro__)
            for key in vars(owner).get("local_optimizations", ())
        }

    def __init__(self, renderer: PythonRenderer):
        self.renderer = renderer

    @classmethod
    def accepts(cls, device: Device) -> bool:
        """Decline other APIs and unavailable devices before instantiation."""
        return device.detected and device.backend == cls.api

    def execute(self, request, policy):
        """Use the bound renderer and verify the image belongs to the request."""
        missing = set(policy.requires).difference(
            self.renderer.capabilities().supported
        )
        if missing:
            raise RenderUnavailable(f"{self.api} lacks {sorted(missing)}")
        image = self.renderer.render(request)
        if (
            image.backend != self.api
            or (image.width, image.height) != (request.width, request.height)
            or len(image.rgba) != 4 * request.width * request.height
        ):
            raise RuntimeError(
                "Renderer returned inconsistent image provenance or dimensions"
            )
        return Delivery(image, "local")


class HardwareAcceleration(GenericRendererBackend):
    """Specialise an API by device family without changing its portable implementation."""

    family = None

    @classmethod
    def accepts(cls, device):
        """Require a positive family match for a specialised handler."""
        return super().accepts(device) and (
            cls.family is None or device.profile == cls.family
        )


class MetalBackend(HardwareAcceleration):
    """Metal inspection and conservative shader selection for unmeasured devices."""
    temporal_engine = "metal"


    api = Backend.METAL
    local_optimizations = (
        "metal-runtime",
        "metal-strips",
        "metal-refit",
        "metal-reuse",
        "metal-poll",
    )

    def __init__(self, renderer: MetalRenderer):
        self.renderer = renderer

    def snowdrift(self, device, **settings):
        """Use the scalar reference when no measured specialisation applies."""
        return MetalPlan()


class M5Backend(MetalBackend):
    """Inherit Metal inspection and delegate the measured workload to its policy."""

    family = "m5"
    local_optimizations = (
        "snow-tiles",
        "snow-ao",
        "snow-pose",
        "snow-lanes",
        "snow-specialization",
        "snow-dispatch",
    )

    def __init__(self, renderer: MetalRenderer, policy: MetalOptimizationPolicy):
        super().__init__(renderer)
        self.policy = policy

    def snowdrift(self, device, **settings):
        """The injected policy still checks model, dimensions, samples and features."""
        return self.policy.snowdrift(device, **settings)


class CudaBackend(HardwareAcceleration):
    """Shared NVIDIA transport, device launch and checked readback."""
    temporal_engine = "cuda"


    api = Backend.CUDA
    local_optimizations = (
        "optical-batch",
        "optical-resume",
    )

    def __init__(self, adapter: NvidiaAdapter):
        self.adapter = adapter

    def optical_api(self, optix_ready: bool) -> Backend:
        """Stay on portable CUDA unless a measured child selects another API."""
        return self.api

    def execute(self, request, policy):
        """Keep one transport and its checksum validation for both NVIDIA paths."""
        return self.adapter.execute(request, policy)


class GB10Backend(CudaBackend):
    """Prefer OptiX for the 128-sample Riverbed optical batch when available.

    On GB10, frame 192 at 3840x2160 traced in 2.244 s versus 8.162 s for
    CUDA. Cold jobs took 9.703 and 15.004 s. The peak difference was four
    RGB8 levels. Keep explicit requests exact and preserve verified hits.
    This result does not justify different block sizes on unrelated GPUs.
    """

    family = "gb10"
    local_optimizations = (
        "gb10-optix",
    )

    def optical_api(self, optix_ready: bool) -> Backend:
        """Delegate to CUDA unless the OptiX runtime and inputs are present."""
        return Backend.OPTIX if optix_ready else super().optical_api(optix_ready)


class OptixBackend(CudaBackend):
    """Explicit ray-tracing jobs retain the NVIDIA transport and OptiX launch."""

    api = Backend.OPTIX
    local_optimizations = (
        "optix-replay",
    )


class OpenGLBackend(HardwareAcceleration):
    """Desktop OpenGL requires a real offscreen context."""

    api = Backend.OPENGL
    local_optimizations = (
        "gl-strips",
    )

    def __init__(self, renderer: OpenGLRenderer):
        self.renderer = renderer


class WebGLBackend(HardwareAcceleration):
    """Generate browser work. Only the browser can create its WebGL context."""

    api = Backend.WEBGL
    local_optimizations = (
        "webgl-indices",
    )

    def __init__(self, policy: WebGLPolicy):
        self.policy = policy

    def preview(self, catalog, output, segments):
        """Pass the WebGL policy to the portable self-contained viewer."""
        from waxworks.mesh_preview.container_preview import write_container_preview

        return write_container_preview(catalog, output, segments, policy=self.policy)

    def execute(self, request, policy):
        raise RenderUnavailable("WebGL requires the browser preview")


class BackendFactory:
    """Host boundary for constructing only the winning handler in the active graph."""

    def create(self, handler):
        raise NotImplementedError


class BackendChain:
    """Ask handlers in specificity order. Project configs may override the chain.

    Keep factories lazy so generic CUDA never allocates a Metal renderer and
    an explicit CPU result requires no GPU discovery. A browser context is
    outside this synchronous inspection contract.
    """

    handlers = (
        M5Backend,
        GB10Backend,
        MetalBackend,
        CudaBackend,
        OptixBackend,
        OpenGLBackend,
        WebGLBackend,
        GenericRendererBackend,
    )

    def __init__(self, factory: BackendFactory):
        self.factory = factory

    def resolve(self, device: Device) -> GenericRendererBackend:
        """Delegate a declined request to the next handler without running it."""
        return self.select((device.backend,), lambda api: device)

    def select(self, allowed, probe) -> GenericRendererBackend:
        """Match all eligible families before portable APIs. Probe each API once.

        A device is evidence, not a renderer. No rejected constructor runs.
        Query the next API only when a higher priority handler has declined.
        """
        observations = {}
        for handler in self.handlers:
            api = handler.api
            if api not in allowed:
                continue
            if api not in observations:
                observations[api] = probe(api)
            if handler.accepts(observations[api]):
                return self.factory.create(handler)
        detail = "; ".join(f"{api}: {d.detail}" for api, d in observations.items())
        raise RenderUnavailable(detail or "No eligible renderer backend")


@dataclass(frozen=True)
class InspectionDefaults:
    """Eligible APIs for automatic inspection, independent of device inventory."""

    apis: tuple[Backend, ...] = (Backend.METAL, Backend.CUDA)


class LocalExecution(Execution):
    """Use a single end-to-end budget. Only automatic mode permits fallback."""

    def __init__(
        self, discovery: Discovery, chain: BackendChain, defaults: InspectionDefaults
    ):
        self.defaults = defaults
        self.discovery, self.chain = discovery, chain

    def execute(self, request, policy: Selection):
        """Never infer remote silicon from the local machine or an SSH alias."""
        start = perf_counter()
        request.validate()
        _checkpoint(request, start)

        def probe(api):
            _checkpoint(request, start)
            if policy.target.host:
                return Device(api, True, "remote worker")
            if api == Backend.OPTIX:
                return replace(self.discovery.probe(Backend.CUDA), backend=api)
            return self.discovery.probe(api)

        automatic = policy.backend == Backend.AUTO
        allowed = set(self.defaults.apis) if automatic else {policy.backend}
        failures = []
        while allowed:
            try:
                selected = self.chain.select(allowed, probe)
            except RenderUnavailable as exc:
                if not (automatic and policy.allow_cpu):
                    raise
                failures.append(str(exc))
                selected = self.chain.select((Backend.CPU,), probe)
            api = selected.api
            _checkpoint(request, start)
            try:
                delivery = selected.execute(
                    replace(
                        request,
                        max_seconds=request.max_seconds - (perf_counter() - start),
                    ),
                    replace(policy, backend=api, allow_cpu=False),
                )
                _checkpoint(request, start)
                return replace(
                    delivery, fallback="; ".join(failures) or delivery.fallback
                )
            except RenderUnavailable as exc:
                _checkpoint(request, start)
                if not automatic or api == Backend.CPU:
                    raise
                failures.append(str(exc))
                allowed.remove(api)
                if not allowed and policy.allow_cpu:
                    allowed.add(Backend.CPU)
        raise RenderUnavailable("; ".join(failures))
