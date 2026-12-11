"""Explicit inference boundary for deterministic, in-process execution."""

from __future__ import annotations

from mechaharness.core.types import CompletionRequest, CompletionResponse
from mechaharness.inference.base import InferenceStrategy


class LocalExecutionOnly(InferenceStrategy):
    """Reject inference calls instead of silently selecting a remote provider.

    Asset recipes use local compilation and caller-supplied guidance. A future
    local model backend can be bound explicitly through WaxworksConfig.
    """

    name = "local_execution_only"

    def describe(self) -> dict:
        return {"name": self.name, "network": False, "inference": False}

    async def complete(self, request: CompletionRequest) -> CompletionResponse:
        raise RuntimeError("No inference backend is configured for local-only Waxworks")
