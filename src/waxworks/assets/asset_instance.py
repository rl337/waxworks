"""Bind parameters and resolve part geometry in asset-local meters."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Annotated, Any

from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.dimension_expr import evaluate_dimension
from waxworks.assets.parameter_spec import bind_parameters, numeric_values
from waxworks.models.exhibition import Dependency, Exhibit


@Exhibit(gallery=False)
@dataclass(frozen=True)
class ResolvedPart:
    """One primitive after expressions are evaluated. Sizes are full extents."""

    part_id: str
    primitive: str
    size_m: tuple[float, float, float]
    center_m: tuple[float, float, float]
    material_role: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible ResolvedPart description, preserving authored parameters and units."""
        return {
            "part_id": self.part_id,
            "primitive": self.primitive,
            "size_m": list(self.size_m),
            "center_m": list(self.center_m),
            "material_role": self.material_role,
        }


@Exhibit(gallery=False)
@dataclass(frozen=True)
class AssetInstance:
    """One bound asset. ``bounds_m`` is the axis-aligned union of its parts."""

    asset_id: str
    parameters: dict[str, Any]
    parts: Annotated[tuple[ResolvedPart, ...], Dependency("Bound geometry components")]
    bounds_min_m: tuple[float, float, float]
    bounds_max_m: tuple[float, float, float]


def resolve_instance(
    definition: AssetDefinition,
    overrides: Mapping[str, Any],
) -> AssetInstance:
    """Evaluate parts from ``overrides`` filled by definition defaults."""
    bound = bind_parameters(definition.parameters, overrides)
    numbers = numeric_values(definition.parameters, bound)
    for expr in definition.constraints:
        value = evaluate_dimension(expr, numbers)
        if value <= 0.0:
            raise AssetCompileError(
                "constraint",
                f"{definition.asset_id} constraint {expr!r} evaluated to {value}",
            )
    parts: list[ResolvedPart] = []
    for spec in definition.parts:
        size = (
            evaluate_dimension(spec.size_x, numbers),
            evaluate_dimension(spec.size_y, numbers),
            evaluate_dimension(spec.size_z, numbers),
        )
        if min(size) <= 0.0:
            raise AssetCompileError(
                "non_positive_size",
                f"part {spec.part_id!r} size {size} must be positive",
            )
        center = (
            evaluate_dimension(spec.center_x, numbers),
            evaluate_dimension(spec.center_y, numbers),
            evaluate_dimension(spec.center_z, numbers),
        )
        parts.append(
            ResolvedPart(
                part_id=spec.part_id,
                primitive=spec.primitive,
                size_m=size,
                center_m=center,
                material_role=spec.material_role,
            )
        )
    bounds_min, bounds_max = _union_bounds(parts)
    return AssetInstance(
        asset_id=definition.asset_id,
        parameters=bound,
        parts=tuple(parts),
        bounds_min_m=bounds_min,
        bounds_max_m=bounds_max,
    )


def collapse_to_blockout(instance: AssetInstance) -> AssetInstance:
    """Replace named parts with one box that matches the instance bounds."""
    size = tuple(
        instance.bounds_max_m[i] - instance.bounds_min_m[i] for i in range(3)
    )
    center = tuple(
        (instance.bounds_min_m[i] + instance.bounds_max_m[i]) / 2.0 for i in range(3)
    )
    if min(size) <= 0.0:
        raise AssetCompileError(
            "non_positive_size",
            f"{instance.asset_id} blockout size {size} must be positive",
        )
    size_m = (size[0], size[1], size[2])
    center_m = (center[0], center[1], center[2])
    block = ResolvedPart(
        part_id="blockout",
        primitive="box",
        size_m=size_m,
        center_m=center_m,
        material_role="blockout",
    )
    return AssetInstance(
        asset_id=instance.asset_id,
        parameters=instance.parameters,
        parts=(block,),
        bounds_min_m=instance.bounds_min_m,
        bounds_max_m=instance.bounds_max_m,
    )


def _union_bounds(
    parts: list[ResolvedPart],
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    mins = [float("inf"), float("inf"), float("inf")]
    maxs = [float("-inf"), float("-inf"), float("-inf")]
    for part in parts:
        for axis in range(3):
            half = part.size_m[axis] / 2.0
            low = part.center_m[axis] - half
            high = part.center_m[axis] + half
            mins[axis] = min(mins[axis], low)
            maxs[axis] = max(maxs[axis], high)
    return (mins[0], mins[1], mins[2]), (maxs[0], maxs[1], maxs[2])
