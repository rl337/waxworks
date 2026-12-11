"""Interactive game-asset manifest derived from a bound instance."""

from __future__ import annotations

from typing import Any

from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.asset_instance import (
    AssetInstance,
    collapse_to_blockout,
    resolve_instance,
)
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.vocabulary import (
    CONSTRUCTION_MODES,
    HANDEDNESS,
    SCHEMA_GAME_ASSET,
    SOURCE_UP_AXIS,
    TARGET_UP_AXIS,
)


def game_asset_manifest(
    definition: AssetDefinition,
    overrides: dict[str, Any],
    *,
    construction: str,
    brief: str = "",
) -> dict[str, Any]:
    """Compile one interactive asset. Geometry is a construct plan, not bytes."""
    if construction not in CONSTRUCTION_MODES:
        raise AssetCompileError(
            "unknown_guidance",
            f"construction must be one of {sorted(CONSTRUCTION_MODES)}",
        )
    instance = resolve_instance(definition, overrides)
    if construction == "primitive_blockout":
        instance = collapse_to_blockout(instance)
    payload: dict[str, Any] = {
        "schema": SCHEMA_GAME_ASSET,
        "asset_id": definition.asset_id,
        "label": definition.label,
        "summary": definition.summary,
        "construction": construction,
        "parameters": instance.parameters,
        "parts": [part.to_dict() for part in instance.parts],
        "bounds_m": {
            "min": list(instance.bounds_min_m),
            "max": list(instance.bounds_max_m),
        },
        "collision": {
            "shape": "box",
            "space": "asset_local",
            "min_m": list(instance.bounds_min_m),
            "max_m": list(instance.bounds_max_m),
        },
        "interactions": [
            _interaction(definition, instance, item.interaction_id)
            for item in definition.interactions
        ],
        "export": {
            "format": "glb",
            "geometry": "construct_plan",
            "source_up_axis": SOURCE_UP_AXIS,
            "target_up_axis": TARGET_UP_AXIS,
            "handedness": HANDEDNESS,
            "bytes": None,
        },
    }
    if brief:
        payload["brief"] = brief
    return payload


def _interaction(
    definition: AssetDefinition,
    instance: AssetInstance,
    interaction_id: str,
) -> dict[str, Any]:
    spec = next(
        item for item in definition.interactions if item.interaction_id == interaction_id
    )
    part_id = spec.part_id
    if instance.parts[0].part_id == "blockout" and len(instance.parts) == 1:
        part_id = "blockout"
    state_value: Any | None = None
    if spec.state_parameter is not None:
        state_value = instance.parameters[spec.state_parameter]
    return {
        "interaction_id": spec.interaction_id,
        "kind": spec.kind,
        "part_id": part_id,
        "prompt": spec.prompt,
        "state_parameter": spec.state_parameter,
        "state_value": state_value,
    }
