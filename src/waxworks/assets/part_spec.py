"""Named primitive parts whose sizes are dimension expressions."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.vocabulary import PRIMITIVES
from waxworks.models.exhibition import Exhibit

_PART_ID = re.compile(r"^[a-z][a-z0-9_]*$")


@Exhibit(gallery=False)
@dataclass(frozen=True)
class PartSpec:
    """A primitive in asset-local space. Origin is the ground center, Z up.

    ``size_*`` is the full axis-aligned extent in meters (diameter for
    round primitives, not radius). ``center_*`` is the part center.
    """

    part_id: str
    primitive: str
    size_x: str
    size_y: str
    size_z: str
    center_z: str
    material_role: str
    center_x: str = "0"
    center_y: str = "0"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible PartSpec description, preserving authored parameters and units."""
        return {
            "part_id": self.part_id,
            "primitive": self.primitive,
            "size_x": self.size_x,
            "size_y": self.size_y,
            "size_z": self.size_z,
            "center_x": self.center_x,
            "center_y": self.center_y,
            "center_z": self.center_z,
            "material_role": self.material_role,
        }

    @staticmethod
    def from_dict(raw: Mapping[str, Any]) -> PartSpec:
        """Parse a PartSpec mapping; raise AssetCompileError for invalid fields or constraints."""
        if not isinstance(raw, Mapping):
            raise AssetCompileError("bad_type", "part must be an object")
        part_id = raw.get("part_id")
        if not isinstance(part_id, str) or _PART_ID.fullmatch(part_id) is None:
            raise AssetCompileError(
                "bad_type", f"part_id must be a lowercase identifier, got {part_id!r}"
            )
        primitive = raw.get("primitive")
        if primitive not in PRIMITIVES:
            raise AssetCompileError(
                "bad_type",
                f"part {part_id!r} primitive must be one of {sorted(PRIMITIVES)}",
            )
        material_role = raw.get("material_role")
        if not isinstance(material_role, str) or not material_role.strip():
            raise AssetCompileError(
                "bad_type", f"part {part_id!r} needs a material_role"
            )
        return PartSpec(
            part_id=part_id,
            primitive=str(primitive),
            size_x=_expr(raw.get("size_x"), part_id, "size_x"),
            size_y=_expr(raw.get("size_y"), part_id, "size_y"),
            size_z=_expr(raw.get("size_z"), part_id, "size_z"),
            center_x=_expr(raw.get("center_x", "0"), part_id, "center_x"),
            center_y=_expr(raw.get("center_y", "0"), part_id, "center_y"),
            center_z=_expr(raw.get("center_z"), part_id, "center_z"),
            material_role=material_role.strip(),
        )


def _expr(raw: object, part_id: str, field: str) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise AssetCompileError(
            "bad_expr", f"part {part_id!r} {field} must be a dimension expression"
        )
    return raw.strip()
