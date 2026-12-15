"""Separate runtime discovery from eligibility for a particular rendering task."""

from __future__ import annotations

import platform
import re
import shutil
import subprocess
from ctypes.util import find_library
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from waxworks.rendering.hardware import profile
from waxworks.rendering.render_contract import (
    RenderRequest,
    RenderResult,
)


class Backend(StrEnum):
    """Requested execution technology. AUTO is a policy, never a device."""

    AUTO = "auto"
    CPU = "python"
    METAL = "metal"
    CUDA = "cuda"
    OPTIX = "optix"
    OPENGL = "opengl"
    WEBGL = "webgl"


@dataclass(frozen=True)
class Device:
    """Local runtime evidence. A detected GPU alone cannot provide a renderer."""

    backend: Backend
    detected: bool
    detail: str

    @property
    def profile(self) -> str | None:
        """Expose a device family only for detected devices."""
        return profile(self.backend, self.detail) if self.detected else None


@dataclass(frozen=True)
class NvidiaTarget:
    """Optional SSH destination and local pinned OptiX header archive.

    A missing host runs locally. Construction never connects or downloads.

    >>> from waxworks.rendering.devices import NvidiaTarget
    >>> NvidiaTarget().host is None
    True
    """

    host: str | None = None
    headers: Path | None = None

    def __post_init__(self):
        if self.host is not None and not re.fullmatch(
            r"(?:[a-zA-Z0-9_][a-zA-Z0-9_.-]*@)?[a-zA-Z0-9][a-zA-Z0-9.-]*", self.host
        ):
            raise ValueError("Expected [user@]hostname")


@dataclass(frozen=True)
class Selection:
    """Immutable inspection policy. Only auto can opt into software fallback.

    >>> from waxworks.rendering.devices import Selection
    >>> Selection().allow_cpu
    False
    """

    backend: Backend = Backend.AUTO
    allow_cpu: bool = False
    requires: tuple[str, ...] = ()
    target: NvidiaTarget = NvidiaTarget()

    def __post_init__(self):
        if not isinstance(self.backend, Backend) or type(self.allow_cpu) is not bool:
            raise ValueError("Expected a Backend and boolean fallback policy")
        local_auto = self.backend == Backend.AUTO and self.target.host is None
        if (
            self.target != NvidiaTarget()
            and not local_auto
            and self.backend not in (Backend.CUDA, Backend.OPTIX)
        ):
            raise ValueError("NVIDIA targets require an explicit NVIDIA backend")
        if self.allow_cpu and self.backend != Backend.AUTO:
            raise ValueError("Fallback applies only to automatic selection")


@dataclass(frozen=True)
class Delivery:
    """Completed image, executor and explicit fallback reason, if any."""

    image: RenderResult
    executor: str
    fallback: str | None = None


class Discovery:
    """Probe runtime visibility on demand without opening a graphics window."""

    def probe(self, backend: Backend) -> Device:
        """Inspect one local technology. NVIDIA inventory uses a bounded subprocess."""
        if backend == Backend.CPU:
            return Device(backend, True, platform.machine())
        if backend == Backend.METAL:
            try:
                import Metal

                device = Metal.MTLCreateSystemDefaultDevice()
                if device is not None:
                    return Device(backend, True, str(device.name()))
            except (ImportError, OSError) as exc:
                return Device(backend, False, str(exc))
            return Device(backend, False, "No visible Metal device")
        if backend == Backend.CUDA:
            tool = shutil.which("nvidia-smi")
            if tool:
                try:
                    names = subprocess.check_output(
                        [tool, "--query-gpu=name", "--format=csv,noheader"],
                        stderr=subprocess.DEVNULL,
                        text=True,
                        timeout=2,
                    ).strip()
                    if names and names != "No devices were found":
                        return Device(backend, True, "NVIDIA inventory only: " + names)
                except (OSError, subprocess.SubprocessError) as exc:
                    return Device(backend, False, str(exc))
            return Device(backend, False, "No NVIDIA inventory")
        if backend == Backend.OPTIX:
            lib = find_library("nvoptix")
            return Device(backend, bool(lib), lib or "OptiX library not found")
        if backend == Backend.OPENGL:
            from waxworks.rendering.opengl_renderer import probe_opengl

            return Device(backend, *probe_opengl())
        if backend == Backend.WEBGL:
            return Device(backend, False, "Requires browser context")
        raise ValueError("AUTO is not a device")


class Execution:
    """Execution boundary for a bounded inspection request."""

    def execute(self, request: RenderRequest, policy: Selection) -> Delivery:
        """Return an image with provenance or raise RenderUnavailable."""
        raise NotImplementedError


class NvidiaAdapter(Execution):
    """Injectable execution contract for the two NVIDIA inspection pipelines."""
