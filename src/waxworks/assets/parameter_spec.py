"""Typed knobs on a parameterized asset."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.vocabulary import PARAMETER_KINDS
from waxworks.models.exhibition import Exhibit

_NAME = re.compile(r"^[a-z][a-z0-9_]*$")
_TRUE = frozenset({"true", "1", "yes"})
_FALSE = frozenset({"false", "0", "no"})


def _ident(value: object, *, what: str) -> str:
    if not isinstance(value, str) or _NAME.fullmatch(value) is None:
        raise AssetCompileError(
            "bad_type",
            f"{what} must be a lowercase identifier, got {value!r}",
        )
    return value


@Exhibit(gallery=False)
@dataclass(frozen=True)
class ParameterSpec:
    """One authored knob. Every parameter has a default so a placement can omit it."""

    name: str
    kind: str
    description: str
    default: Any
    minimum: float | None = None
    maximum: float | None = None
    unit: str | None = None
    choices: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible ParameterSpec description, preserving authored parameters and units."""
        payload: dict[str, Any] = {
            "name": self.name,
            "kind": self.kind,
            "description": self.description,
            "default": self.default,
        }
        if self.minimum is not None:
            payload["minimum"] = self.minimum
        if self.maximum is not None:
            payload["maximum"] = self.maximum
        if self.unit is not None:
            payload["unit"] = self.unit
        if self.choices:
            payload["choices"] = list(self.choices)
        return payload

    @staticmethod
    def from_dict(raw: Mapping[str, Any]) -> ParameterSpec:
        """Parse a ParameterSpec mapping; raise AssetCompileError for invalid fields or constraints."""
        if not isinstance(raw, Mapping):
            raise AssetCompileError("bad_type", "parameter must be an object")
        name = _ident(raw.get("name"), what="parameter name")
        kind = raw.get("kind")
        if kind not in PARAMETER_KINDS:
            raise AssetCompileError(
                "bad_type",
                f"parameter {name!r} kind must be one of {sorted(PARAMETER_KINDS)}",
            )
        description = raw.get("description")
        if not isinstance(description, str) or not description.strip():
            raise AssetCompileError(
                "bad_type", f"parameter {name!r} needs a description"
            )
        unit = raw.get("unit")
        if unit is not None and (not isinstance(unit, str) or not unit.strip()):
            raise AssetCompileError("bad_type", f"parameter {name!r} unit must be a string")
        if name.endswith("_m") and (kind != "number" or unit != "m"):
            raise AssetCompileError(
                "bad_type",
                f"parameter {name!r} is a length and must be kind number with unit m",
            )
        if unit == "m" and not name.endswith("_m"):
            raise AssetCompileError(
                "bad_type",
                f"parameter {name!r} uses unit m so its name must end in _m",
            )
        choices_raw = raw.get("choices") or []
        if not isinstance(choices_raw, (list, tuple)):
            raise AssetCompileError("bad_type", f"parameter {name!r} choices must be a list")
        choices = tuple(str(item) for item in choices_raw)
        if kind == "choice":
            if len(choices) < 2 or len(set(choices)) != len(choices):
                raise AssetCompileError(
                    "bad_type",
                    f"parameter {name!r} needs at least two distinct choices",
                )
        elif choices:
            raise AssetCompileError(
                "bad_type", f"parameter {name!r} is not a choice and cannot list choices"
            )
        minimum = _optional_limit(raw.get("minimum"), name=name, field="minimum")
        maximum = _optional_limit(raw.get("maximum"), name=name, field="maximum")
        if kind in {"boolean", "choice"} and (minimum is not None or maximum is not None):
            raise AssetCompileError(
                "bad_type",
                f"parameter {name!r} cannot have minimum or maximum",
            )
        if minimum is not None and maximum is not None and minimum > maximum:
            raise AssetCompileError(
                "bad_type", f"parameter {name!r} minimum exceeds maximum"
            )
        spec = ParameterSpec(
            name=name,
            kind=str(kind),
            description=description.strip(),
            default=raw.get("default"),
            minimum=minimum,
            maximum=maximum,
            unit=unit,
            choices=choices,
        )
        coerced = coerce_parameter(spec, spec.default)
        if kind == "integer" and isinstance(spec.default, bool):
            raise AssetCompileError("bad_type", f"parameter {name!r} default must be an integer")
        if kind == "integer" and not isinstance(coerced, int):
            raise AssetCompileError("bad_type", f"parameter {name!r} default must be an integer")
        return ParameterSpec(
            name=spec.name,
            kind=spec.kind,
            description=spec.description,
            default=coerced,
            minimum=spec.minimum,
            maximum=spec.maximum,
            unit=spec.unit,
            choices=spec.choices,
        )


def _optional_limit(raw: object, *, name: str, field: str) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise AssetCompileError(
            "bad_type", f"parameter {name!r} {field} must be a number"
        )
    return float(raw)


def coerce_parameter(spec: ParameterSpec, raw: object) -> Any:
    """Coerce a CLI string or JSON value onto ``spec``."""
    if spec.kind == "number":
        if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
            raise AssetCompileError(
                "bad_type", f"parameter {spec.name!r} must be a number"
            )
        try:
            value = float(raw)
        except ValueError as exc:
            raise AssetCompileError(
                "bad_type", f"parameter {spec.name!r} must be a number"
            ) from exc
        _check_range(spec, value)
        return value
    if spec.kind == "integer":
        value = _coerce_int(spec, raw)
        _check_range(spec, float(value))
        return value
    if spec.kind == "boolean":
        if isinstance(raw, bool):
            return raw
        if isinstance(raw, str) and raw.strip().lower() in _TRUE | _FALSE:
            return raw.strip().lower() in _TRUE
        raise AssetCompileError(
            "bad_type", f"parameter {spec.name!r} must be a boolean"
        )
    if isinstance(raw, str) and raw in spec.choices:
        return raw
    raise AssetCompileError(
        "bad_choice",
        f"parameter {spec.name!r} must be one of {list(spec.choices)}",
    )


def _coerce_int(spec: ParameterSpec, raw: object) -> int:
    if isinstance(raw, bool) or isinstance(raw, str) and not _int_text(raw):
        raise AssetCompileError(
            "bad_type", f"parameter {spec.name!r} must be an integer"
        )
    if isinstance(raw, str):
        return int(raw.strip())
    if isinstance(raw, int):
        return raw
    if isinstance(raw, float) and raw.is_integer():
        return int(raw)
    raise AssetCompileError(
        "bad_type", f"parameter {spec.name!r} must be an integer"
    )


def _int_text(raw: str) -> bool:
    text = raw.strip()
    text = text.removeprefix("-")
    return text.isdigit() and text != ""


def _check_range(spec: ParameterSpec, value: float) -> None:
    if spec.minimum is not None and value < spec.minimum:
        raise AssetCompileError(
            "out_of_range",
            f"parameter {spec.name!r} {value} is below {spec.minimum}",
        )
    if spec.maximum is not None and value > spec.maximum:
        raise AssetCompileError(
            "out_of_range",
            f"parameter {spec.name!r} {value} is above {spec.maximum}",
        )


def bind_parameters(
    parameters: tuple[ParameterSpec, ...],
    raw: Mapping[str, Any],
) -> dict[str, Any]:
    """Apply overrides onto defaults. Unknown names fail closed."""
    known = {spec.name: spec for spec in parameters}
    unknown = sorted(set(raw) - set(known))
    if unknown:
        raise AssetCompileError(
            "unknown_parameter",
            f"unknown parameter {unknown[0]!r}",
        )
    bound: dict[str, Any] = {}
    for spec in parameters:
        if spec.name in raw:
            bound[spec.name] = coerce_parameter(spec, raw[spec.name])
        else:
            bound[spec.name] = spec.default
    return bound


def numeric_values(
    parameters: tuple[ParameterSpec, ...],
    bound: Mapping[str, Any],
) -> dict[str, float]:
    """Values an expression may name. Booleans and choices stay out."""
    numbers: dict[str, float] = {}
    for spec in parameters:
        if spec.kind in {"number", "integer"}:
            numbers[spec.name] = float(bound[spec.name])
    return numbers
