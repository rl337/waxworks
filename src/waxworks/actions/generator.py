"""Durable recipe actions shared by interactive hosts and the CLI."""

from __future__ import annotations

from typing import Any

from mechaharness.durable_graph_generator import DurableGraphGenerator, GuidanceResponse


class GeneratorActions:
    """Execute local recipes with persisted guidance, sequence and idempotency controls."""

    def __init__(self, generator: DurableGraphGenerator):
        self.generator = generator

    def list(self) -> list:
        """Return recipe descriptors; no run is created or advanced."""
        return self.generator.list_recipes()

    def start(
        self,
        recipe_id: str,
        inputs: dict[str, Any],
        *,
        run_id: str | None = None,
        controller_id: str = "waxworks-cli",
    ):
        """Persist/start a local recipe and return its guidance/completion yield."""
        return self.generator.start(
            recipe_id, inputs, run_id=run_id, controller_id=controller_id
        )

    def resume(
        self,
        run_id: str,
        *,
        expected_sequence: int,
        request_id: str = "",
        choice_id: str | None = None,
        text: str | None = None,
        controller_id: str = "waxworks-cli",
        idempotency_key: str | None = None,
    ):
        """Resume with optional guidance; preserve sequence/idempotency rejection semantics."""
        response = (
            GuidanceResponse(
                request_id=request_id or "", choice_id=choice_id, text=text
            )
            if choice_id or text or request_id
            else None
        )
        return self.generator.resume(
            run_id,
            response,
            expected_sequence=expected_sequence,
            request_id=request_id or None,
            idempotency_key=idempotency_key,
            controller_id=controller_id,
        )

    def inspect(self, run_id: str):
        """Read persisted run state without advancing it; unknown IDs fail explicitly."""
        return self.generator.inspect(run_id)

    def cancel(
        self,
        run_id: str,
        *,
        controller_id: str = "waxworks-cli",
        expected_sequence: int | None = None,
    ):
        """Persist cancellation with optional sequence guard and return the resulting yield."""
        return self.generator.cancel(
            run_id, controller_id=controller_id, expected_sequence=expected_sequence
        )
