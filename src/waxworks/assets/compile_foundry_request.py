"""Compile a foundry request into an asset manifest or a scene manifest."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

from waxworks.assets.archive_guard import assert_catalog_id_allowed
from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.game_asset_manifest import game_asset_manifest
from waxworks.assets.scene_composition import SceneComposition
from waxworks.assets.vocabulary import (
    CONSTRUCTION_MODES,
    HANDEDNESS,
    SCHEMA_GAME_SCENE,
    SOURCE_UP_AXIS,
)


def compile_foundry_request(
    catalog: AssetCatalog,
    raw: Mapping[str, Any],
) -> dict[str, Any]:
    """Bind one asset, or place a scene of assets, and return its manifest.

    Provide exactly one of ``asset_id``, ``scene_id``, ``definition``, or
    ``scene``. ``construction`` is ``parametric_detail`` (named parts) or
    ``primitive_blockout`` (one bounds box). Lengths are meters, Z up.

    Args:
        catalog: Curated definitions and scenes allowed for this operation.
        raw: One target plus optional parameters, construction mode, and brief.

    Returns:
        A JSON-compatible game_asset/1 or game_scene/1 dictionary. Export bytes
        remain null; compilation does not write files or produce a mesh.

    Raises:
        AssetCompileError: Invalid target, parameters, constraints, or archive ID.

    >>> from waxworks.assets.compile_foundry_request import AssetCompileError, compile_foundry_request
    >>> from waxworks.assets import builtin_catalog
    >>> result = compile_foundry_request(builtin_catalog(), {"asset_id": "waxworks.desk_lamp"})
    >>> result["schema"], result["export"]["bytes"]
    ('waxworks.game_asset/1', None)
    >>> try:
    ...     compile_foundry_request(builtin_catalog(), {})
    ... except AssetCompileError as error:
    ...     print(error.code)
    missing_target
    """
    if not isinstance(raw, Mapping):
        raise AssetCompileError("bad_type", "foundry request must be an object")
    construction = _construction(raw.get("construction", "parametric_detail"))
    brief = _brief(raw.get("brief", ""))
    definition = _definition(raw.get("definition"))
    scene = _scene(raw.get("scene"))
    asset_id = _optional_str(raw.get("asset_id"), field="asset_id")
    scene_id = _optional_str(raw.get("scene_id"), field="scene_id")
    parameters = _object(raw.get("parameters"), field="parameters")

    selected = sum(
        item is not None for item in (definition, scene, asset_id, scene_id)
    )
    if selected == 0:
        raise AssetCompileError(
            "missing_target",
            "request needs asset_id, scene_id, definition, or scene",
        )
    if selected > 1:
        raise AssetCompileError(
            "ambiguous_request",
            "request must name exactly one of asset_id, scene_id, definition, or scene",
        )
    if (scene is not None or scene_id is not None) and parameters:
        raise AssetCompileError(
            "parameters_not_allowed",
            "scene placements carry their own parameters",
        )
    if asset_id is not None:
        assert_catalog_id_allowed(asset_id)
        definition = catalog.asset(asset_id)
    if scene_id is not None:
        assert_catalog_id_allowed(scene_id)
        scene = catalog.scene(scene_id)
    if definition is not None:
        return game_asset_manifest(
            definition,
            parameters,
            construction=construction,
            brief=brief,
        )
    assert scene is not None
    return _scene_manifest(catalog, scene, construction=construction, brief=brief)


def _scene_manifest(
    catalog: AssetCatalog,
    scene: SceneComposition,
    *,
    construction: str,
    brief: str,
) -> dict[str, Any]:
    placements: list[dict[str, Any]] = []
    for placement in scene.placements:
        definition = catalog.asset(placement.asset_id)
        placements.append(
            {
                "placement_id": placement.placement_id,
                "location_m": list(placement.location_m),
                "rotation_deg": list(placement.rotation_deg),
                "asset": game_asset_manifest(
                    definition,
                    placement.parameters,
                    construction=construction,
                    brief="",
                ),
            }
        )
    payload: dict[str, Any] = {
        "schema": SCHEMA_GAME_SCENE,
        "scene_id": scene.scene_id,
        "label": scene.label,
        "summary": scene.summary,
        "construction": construction,
        "up_axis": SOURCE_UP_AXIS,
        "handedness": HANDEDNESS,
        "placements": placements,
    }
    if brief:
        payload["brief"] = brief
    return payload


def _construction(raw: object) -> str:
    if not isinstance(raw, str) or raw not in CONSTRUCTION_MODES:
        raise AssetCompileError(
            "unknown_guidance",
            f"construction must be one of {sorted(CONSTRUCTION_MODES)}",
        )
    return raw


def _brief(raw: object) -> str:
    if raw is None:
        return ""
    if not isinstance(raw, str):
        raise AssetCompileError("bad_type", "brief must be a string")
    return raw.strip()


def _optional_str(raw: object, *, field: str) -> str | None:
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        raise AssetCompileError("bad_type", f"{field} must be a string")
    return raw


def _definition(raw: object) -> AssetDefinition | None:
    parsed = _maybe_json(raw)
    if parsed is None:
        return None
    if not isinstance(parsed, Mapping):
        raise AssetCompileError("bad_type", "definition must be an object")
    return AssetDefinition.from_dict(parsed)


def _scene(raw: object) -> SceneComposition | None:
    parsed = _maybe_json(raw)
    if parsed is None:
        return None
    if not isinstance(parsed, Mapping):
        raise AssetCompileError("bad_type", "scene must be an object")
    return SceneComposition.from_dict(parsed)


def _object(raw: object, *, field: str) -> dict[str, Any]:
    parsed = _maybe_json(raw)
    if parsed is None:
        return {}
    if not isinstance(parsed, Mapping):
        raise AssetCompileError("bad_type", f"{field} must be an object")
    return dict(parsed)


def _maybe_json(raw: object) -> object:
    if raw is None:
        return None
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return None
        if text[0] in "{[":
            try:
                return json.loads(text)
            except json.JSONDecodeError as exc:
                raise AssetCompileError("bad_type", f"invalid JSON: {exc.msg}") from exc
        return raw
    return raw
