"""Gameplay hooks attached to a part."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.vocabulary import INTERACTION_KINDS
from waxworks.models.exhibition import Exhibit

_ID = re.compile(r"^[a-z][a-z0-9_]*$")


@Exhibit(gallery=False)
@dataclass(frozen=True)
class InteractionSpec:
    """Something a game runtime can do to a part.

    ``state_parameter`` names a boolean or choice parameter this interaction
    reads and writes (a toggle's on/off bit, a mode). Pickup and inspect
    leave it empty.
    """

    interaction_id: str
    kind: str
    part_id: str
    prompt: str
    state_parameter: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible InteractionSpec description, preserving authored parameters and units."""
        payload: dict[str, Any] = {
            "interaction_id": self.interaction_id,
            "kind": self.kind,
            "part_id": self.part_id,
            "prompt": self.prompt,
        }
        if self.state_parameter is not None:
            payload["state_parameter"] = self.state_parameter
        return payload

    @staticmethod
    def from_dict(raw: Mapping[str, Any]) -> InteractionSpec:
        """Parse a InteractionSpec mapping; raise AssetCompileError for invalid fields or constraints."""
        if not isinstance(raw, Mapping):
            raise AssetCompileError("bad_type", "interaction must be an object")
        interaction_id = raw.get("interaction_id")
        part_id = raw.get("part_id")
        if not isinstance(interaction_id, str) or _ID.fullmatch(interaction_id) is None:
            raise AssetCompileError(
                "bad_type",
                f"interaction_id must be a lowercase identifier, got {interaction_id!r}",
            )
        if not isinstance(part_id, str) or _ID.fullmatch(part_id) is None:
            raise AssetCompileError(
                "bad_type",
                f"interaction {interaction_id!r} part_id is invalid",
            )
        kind = raw.get("kind")
        if kind not in INTERACTION_KINDS:
            raise AssetCompileError(
                "bad_type",
                f"interaction {interaction_id!r} kind must be one of {sorted(INTERACTION_KINDS)}",
            )
        prompt = raw.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            raise AssetCompileError(
                "bad_type", f"interaction {interaction_id!r} needs a prompt"
            )
        state = raw.get("state_parameter")
        if state is not None and (not isinstance(state, str) or _ID.fullmatch(state) is None):
            raise AssetCompileError(
                "bad_type",
                f"interaction {interaction_id!r} state_parameter is invalid",
            )
        return InteractionSpec(
            interaction_id=interaction_id,
            kind=str(kind),
            part_id=part_id,
            prompt=prompt.strip(),
            state_parameter=state,
        )
