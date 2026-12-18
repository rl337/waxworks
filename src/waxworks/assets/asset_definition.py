"""A reusable parameterized asset: knobs, parts, interactions, constraints."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any

from waxworks.assets.archive_guard import assert_catalog_id_allowed
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.interaction_spec import InteractionSpec
from waxworks.assets.parameter_spec import ParameterSpec
from waxworks.assets.part_spec import PartSpec
from waxworks.models.exhibition import Dependency, Exhibit

_ASSET_ID = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


@Exhibit(gallery=False)
@dataclass(frozen=True)
class AssetDefinition:
    """Authored asset. Binding parameters produces one instance."""

    asset_id: str
    label: str
    summary: str
    parameters: Annotated[tuple[ParameterSpec, ...], Dependency("Editable parameter schema")]
    parts: Annotated[tuple[PartSpec, ...], Dependency("Authored parts")]
    interactions: Annotated[tuple[InteractionSpec, ...], Dependency("Authored interaction rules")] = ()
    constraints: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        validate_asset_definition(self)
        # Defaults must themselves compile. Local import avoids a cycle with
        # the resolver, which names this class.
        from waxworks.assets.asset_instance import resolve_instance

        resolve_instance(self, {})

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible AssetDefinition description, preserving authored parameters and units."""
        payload: dict[str, Any] = {
            "asset_id": self.asset_id,
            "label": self.label,
            "summary": self.summary,
            "parameters": [spec.to_dict() for spec in self.parameters],
            "parts": [part.to_dict() for part in self.parts],
            "interactions": [item.to_dict() for item in self.interactions],
        }
        if self.constraints:
            payload["constraints"] = list(self.constraints)
        return payload

    @staticmethod
    def from_dict(raw: Mapping[str, Any]) -> AssetDefinition:
        """Parse a AssetDefinition mapping; raise AssetCompileError for invalid fields or constraints."""
        if not isinstance(raw, Mapping):
            raise AssetCompileError("bad_type", "asset definition must be an object")
        parameters_raw = raw.get("parameters")
        parts_raw = raw.get("parts")
        interactions_raw = raw.get("interactions") or []
        constraints_raw = raw.get("constraints") or []
        if not isinstance(parameters_raw, list) or not parameters_raw:
            raise AssetCompileError("bad_type", "asset definition needs parameters")
        if not isinstance(parts_raw, list) or not parts_raw:
            raise AssetCompileError("bad_type", "asset definition needs parts")
        if not isinstance(interactions_raw, list) or not isinstance(constraints_raw, list):
            raise AssetCompileError("bad_type", "interactions and constraints must be lists")
        constraints: list[str] = []
        for item in constraints_raw:
            if not isinstance(item, str) or not item.strip():
                raise AssetCompileError("bad_expr", "constraints must be dimension expressions")
            constraints.append(item.strip())
        return AssetDefinition(
            asset_id=_asset_id(raw.get("asset_id")),
            label=_text(raw.get("label"), "label"),
            summary=_text(raw.get("summary"), "summary"),
            parameters=tuple(ParameterSpec.from_dict(item) for item in parameters_raw),
            parts=tuple(PartSpec.from_dict(item) for item in parts_raw),
            interactions=tuple(InteractionSpec.from_dict(item) for item in interactions_raw),
            constraints=tuple(constraints),
        )


def _asset_id(raw: object) -> str:
    if not isinstance(raw, str) or _ASSET_ID.fullmatch(raw) is None:
        raise AssetCompileError(
            "bad_type",
            f"asset_id must be a dotted lowercase id, got {raw!r}",
        )
    assert_catalog_id_allowed(raw)
    return raw


def _text(raw: object, field: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise AssetCompileError("bad_type", f"asset definition needs a {field}")
    return raw.strip()


def validate_asset_definition(definition: AssetDefinition) -> None:
    """Shape checks that do not evaluate expressions."""
    _asset_id(definition.asset_id)
    names = [spec.name for spec in definition.parameters]
    if len(names) != len(set(names)):
        raise AssetCompileError("bad_type", f"{definition.asset_id} has duplicate parameters")
    part_ids = [part.part_id for part in definition.parts]
    if len(part_ids) != len(set(part_ids)):
        raise AssetCompileError("bad_type", f"{definition.asset_id} has duplicate parts")
    interaction_ids = [item.interaction_id for item in definition.interactions]
    if len(interaction_ids) != len(set(interaction_ids)):
        raise AssetCompileError(
            "bad_type", f"{definition.asset_id} has duplicate interactions"
        )
    known_parts = set(part_ids)
    by_name = {spec.name: spec for spec in definition.parameters}
    for item in definition.interactions:
        if item.part_id not in known_parts:
            raise AssetCompileError(
                "unknown_part",
                f"interaction {item.interaction_id!r} names unknown part {item.part_id!r}",
            )
        if item.state_parameter is None:
            continue
        spec = by_name.get(item.state_parameter)
        if spec is None:
            raise AssetCompileError(
                "unknown_parameter",
                f"interaction {item.interaction_id!r} names unknown state parameter "
                f"{item.state_parameter!r}",
            )
        if spec.kind not in {"boolean", "choice"}:
            raise AssetCompileError(
                "bad_type",
                f"state parameter {item.state_parameter!r} must be boolean or choice",
            )
    for part in definition.parts:
        assert_catalog_id_allowed(part.part_id)
    for item in definition.interactions:
        assert_catalog_id_allowed(item.interaction_id)
