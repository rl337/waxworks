"""Backend-independent bounded still-image inspection contracts."""
from __future__ import annotations

import math
import struct
import zlib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from threading import Event
from time import perf_counter

from waxworks.assets.meta_object import SceneLook
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.rendering.macro_lens import LensSample


class RenderUnavailable(RuntimeError):
    """The selected renderer cannot access its required runtime or device."""


class RenderStopped(RuntimeError):
    """Cancellation or a wall-clock budget stopped work; no image is returned."""


@dataclass(frozen=True)
class RenderCapabilities:
    """Inspectable feature/device/precision contract, independent of device availability."""

    backend: str
    device_requirement: str
    precision: str
    output: str = 'RGBA8 sRGB / PNG'
    supported: tuple[str, ...] = ('perspective', 'smooth normals', 'constant PBR inspection',
                                   'headlight', 'checkerboard', 'nearest-surface transparency')
    unsupported: tuple[str, ...] = ('textures', 'authored lights', 'clipping', 'shadows',
                                     'refraction', 'layered transparency', 'animation')


@dataclass(frozen=True)
class RenderRequest:
    """A static scene in metres, right-handed Z up, with a SceneLook camera.

    Width/height are pixels (1..1024). max_seconds is an end-to-end wall budget,
    including cold setup; max_work bounds pixel × triangle operations (<=64M).
    At most 8192 triangles and 100000 vertices are accepted per request.
    This inspection contract explicitly uses constant material values, a camera
    headlight and world ambient strength/exposure. Textures and authored lights
    are rejected; remove them deliberately to request a constant-surface study.
    Perspective uses lens/sensor dimensions and a fixed 1 mm near plane.
    Geometry crossing either clipping plane is rejected, not silently clipped.
    An optional lens_sample offsets a single view in metres around the focus plane.
    No animation, shadows, refraction or multi-layer transparency is supported.
    """

    meshes: tuple[Mesh, ...]
    look: SceneLook
    width: int = 128
    height: int = 128
    max_seconds: float = 30.0
    max_work: int = 64_000_000
    cancellation: Event = field(default_factory=Event, compare=False, repr=False)
    lens_sample: LensSample | None = None

    def validate(self) -> None:
        """Reject invalid dimensions/budgets and unsupported look features with ValueError."""
        if any(type(v) is not int or not 1 <= v <= 1024 for v in (self.width, self.height)):
            raise ValueError('Render dimensions must be integers in 1..1024')
        if not math.isfinite(self.max_seconds) or not 0 < self.max_seconds <= 300:
            raise ValueError('max_seconds must be finite and in (0, 300]')
        if type(self.max_work) is not int or not 1 <= self.max_work <= 64_000_000:
            raise ValueError('max_work must be in 1..64000000')
        if sum(len(m.vertices) for m in self.meshes) > 100_000:
            raise ValueError('Vertex budget exceeded (100000 maximum)')
        count = sum(len(m.triangles) for m in self.meshes)
        if count > 8192:
            raise ValueError('Triangle budget exceeded (8192 maximum)')
        if not self.meshes or self.width*self.height*count > self.max_work:
            raise ValueError('Empty scene or pixel/triangle work budget exceeded')
        if self.look.textures or self.look.lights:
            raise ValueError('Inspection renderer supports constant surfaces and headlight only; textures/lights unsupported')


@dataclass(frozen=True)
class RenderResult:
    """Top-down RGBA8 sRGB bytes, backend/device identity and measured stage seconds.

    Pixels include a 20-pixel grey checkerboard. Timings include completed device
    work and readback; PNG encoding is separately caller-timed. No fallback occurs.
    """

    width: int
    height: int
    rgba: bytes
    backend: str
    device: str
    timings: dict[str, float]

    def png_bytes(self) -> bytes:
        """Encode deterministic RGBA PNG bytes in memory; no filesystem side effects.

        >>> from waxworks.rendering.render_contract import RenderResult
        >>> image = RenderResult(1, 1, bytes([255, 0, 0, 255]), 'python', 'CPU', {})
        >>> image.png_bytes()[:8]
        b'\\x89PNG\\r\\n\\x1a\\n'
        """
        def chunk(kind, payload):
            return struct.pack('>I', len(payload)) + kind + payload + struct.pack('>I', zlib.crc32(kind+payload))
        rows = b''.join(b'\0'+self.rgba[y*self.width*4:(y+1)*self.width*4] for y in range(self.height))
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', self.width, self.height, 8, 6, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


class Renderer(ABC):
    """Injectable local still renderer; implementations must never silently fall back."""

    @abstractmethod
    def capabilities(self) -> RenderCapabilities:
        """Describe features and device requirements without allocating graphics resources."""

    @abstractmethod
    def render(self, request: RenderRequest) -> RenderResult:
        """Render the bounded request or raise ValueError, RenderStopped or RenderUnavailable."""


class RenderService:
    """Application consumer constructed with the Renderer selected by WaxworksConfig."""

    def __init__(self, renderer: Renderer):
        self.renderer = renderer

    def render(self, request: RenderRequest) -> RenderResult:
        """Delegate the same authored request to the injected backend without substitution."""
        return self.renderer.render(request)


def _checkpoint(request, started):
    if request.cancellation.is_set():
        raise RenderStopped('Render cancelled')
    if perf_counter()-started > request.max_seconds:
        raise RenderStopped('Render wall-clock budget exceeded')
