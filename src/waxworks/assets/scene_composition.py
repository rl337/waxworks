"""A scene is a list of placed, parameterized asset instances."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any

from waxworks.assets.archive_guard import assert_catalog_id_allowed
from waxworks.assets.compile_error import AssetCompileError
from waxworks.models.exhibition import Dependency, Exhibit

_SCENE_ID = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
_PLACEMENT_ID = re.compile(r"^[a-z][a-z0-9_]*$")


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Placement:
    """One instance in a scene. Location is the asset origin in meters, Z up."""

    placement_id: str
    asset_id: str
    parameters: dict[str, Any]
    location_m: tuple[float, float, float] = (0.0, 0.0, 0.0)
    rotation_deg: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible Placement description, preserving authored parameters and units."""
        return {
            "placement_id": self.placement_id,
            "asset_id": self.asset_id,
            "parameters": dict(self.parameters),
            "location_m": list(self.location_m),
            "rotation_deg": list(self.rotation_deg),
        }

    @staticmethod
    def from_dict(raw: Mapping[str, Any]) -> Placement:
        """Parse a Placement mapping; raise AssetCompileError for invalid fields or constraints."""
        if not isinstance(raw, Mapping):
            raise AssetCompileError("bad_type", "placement must be an object")
        placement_id = raw.get("placement_id")
        asset_id = raw.get("asset_id")
        if not isinstance(placement_id, str) or _PLACEMENT_ID.fullmatch(placement_id) is None:
            raise AssetCompileError(
                "bad_type",
                f"placement_id must be a lowercase identifier, got {placement_id!r}",
            )
        if not isinstance(asset_id, str) or _SCENE_ID.fullmatch(asset_id) is None:
            raise AssetCompileError(
                "bad_type",
                f"placement {placement_id!r} asset_id must be a dotted lowercase id",
            )
        assert_catalog_id_allowed(placement_id)
        assert_catalog_id_allowed(asset_id)
        parameters = raw.get("parameters") or {}
        if not isinstance(parameters, Mapping):
            raise AssetCompileError(
                "bad_type", f"placement {placement_id!r} parameters must be an object"
            )
        return Placement(
            placement_id=placement_id,
            asset_id=asset_id,
            parameters=dict(parameters),
            location_m=_vec(raw.get("location_m", [0, 0, 0]), placement_id, "location_m"),
            rotation_deg=_vec(
                raw.get("rotation_deg", [0, 0, 0]), placement_id, "rotation_deg"
            ),
        )


@Exhibit(gallery=False)
@dataclass(frozen=True)
class SceneComposition:
    """Named arrangement of asset instances. It does not embed mesh bytes."""

    scene_id: str
    label: str
    summary: str
    placements: Annotated[tuple[Placement, ...], Dependency("Configured scene placements")]

    def __post_init__(self) -> None:
        if not isinstance(self.scene_id, str) or _SCENE_ID.fullmatch(self.scene_id) is None:
            raise AssetCompileError(
                "bad_type",
                f"scene_id must be a dotted lowercase id, got {self.scene_id!r}",
            )
        assert_catalog_id_allowed(self.scene_id)
        if not self.label.strip() or not self.summary.strip():
            raise AssetCompileError("bad_type", f"{self.scene_id} needs a label and summary")
        if not self.placements:
            raise AssetCompileError("bad_type", f"{self.scene_id} needs at least one placement")
        ids = [item.placement_id for item in self.placements]
        if len(ids) != len(set(ids)):
            raise AssetCompileError(
                "duplicate_placement",
                f"{self.scene_id} has a duplicate placement id",
            )

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible SceneComposition description, preserving authored parameters and units."""
        return {
            "scene_id": self.scene_id,
            "label": self.label,
            "summary": self.summary,
            "placements": [item.to_dict() for item in self.placements],
        }

    @staticmethod
    def from_dict(raw: Mapping[str, Any]) -> SceneComposition:
        """Parse a SceneComposition mapping; raise AssetCompileError for invalid fields or constraints."""
        if not isinstance(raw, Mapping):
            raise AssetCompileError("bad_type", "scene must be an object")
        placements_raw = raw.get("placements")
        if not isinstance(placements_raw, list):
            raise AssetCompileError("bad_type", "scene placements must be a list")
        label = raw.get("label")
        summary = raw.get("summary")
        if not isinstance(label, str) or not isinstance(summary, str):
            raise AssetCompileError("bad_type", "scene needs a label and summary")
        scene_id = raw.get("scene_id")
        if not isinstance(scene_id, str):
            raise AssetCompileError("bad_type", "scene_id must be a string")
        return SceneComposition(
            scene_id=scene_id,
            label=label.strip(),
            summary=summary.strip(),
            placements=tuple(Placement.from_dict(item) for item in placements_raw),
        )


def _vec(raw: object, placement_id: str, field: str) -> tuple[float, float, float]:
    if not isinstance(raw, (list, tuple)) or len(raw) != 3:
        raise AssetCompileError(
            "bad_type",
            f"placement {placement_id!r} {field} must be three numbers",
        )
    values: list[float] = []
    for item in raw:
        if isinstance(item, bool) or not isinstance(item, (int, float)):
            raise AssetCompileError(
                "bad_type",
                f"placement {placement_id!r} {field} must be three numbers",
            )
        values.append(float(item))
    return (values[0], values[1], values[2])
