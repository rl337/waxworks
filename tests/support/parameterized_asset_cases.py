"""Load parameterized-asset compile cases and check their expect blocks."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

from waxworks.assets.builtin_catalog import builtin_catalog
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.compile_foundry_request import compile_foundry_request

_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "parameterized_assets"
_EXPECTED_CASES = 18
_TOLERANCE = 1e-6


def iter_cases() -> Iterator[dict[str, Any]]:
    files = sorted(_FIXTURES.glob("*.json"))
    if len(files) != _EXPECTED_CASES:
        raise AssertionError(
            f"expected {_EXPECTED_CASES} parameterized-asset fixtures, found {len(files)}"
        )
    seen: list[str] = []
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("id") != path.stem:
            raise AssertionError(f"{path.name} id must match the filename stem")
        seen.append(data["id"])
        yield data
    if len(seen) != len(set(seen)):
        raise AssertionError("parameterized-asset fixture ids must be unique")


def assert_case(case: Mapping[str, Any]) -> None:
    expect = case["expect"]
    case_id = str(case["id"])
    try:
        manifest = compile_foundry_request(builtin_catalog(), case["request"])
    except AssetCompileError as exc:
        if expect.get("ok"):
            raise AssertionError(f"{case_id}: unexpected {exc.code}: {exc}") from exc
        assert exc.code == expect["error_code"], (
            f"{case_id}: error {exc.code} != {expect['error_code']}"
        )
        return
    if not expect.get("ok"):
        raise AssertionError(f"{case_id}: expected {expect['error_code']}, compiled")
    _assert_manifest(case_id, manifest, expect)


def _assert_manifest(case_id: str, manifest: Mapping[str, Any], expect: Mapping[str, Any]) -> None:
    for key in ("schema", "asset_id", "scene_id", "construction"):
        if key in expect:
            assert manifest[key] == expect[key], f"{case_id} {key}"
    if "part_ids" in expect:
        assert [part["part_id"] for part in manifest["parts"]] == expect["part_ids"], (
            f"{case_id} part_ids"
        )
    if "bounds_min_m" in expect:
        _close(case_id, "bounds_min_m", manifest["bounds_m"]["min"], expect["bounds_min_m"])
    if "bounds_max_m" in expect:
        _close(case_id, "bounds_max_m", manifest["bounds_m"]["max"], expect["bounds_max_m"])
    if "interaction_ids" in expect:
        assert [
            item["interaction_id"] for item in manifest["interactions"]
        ] == expect["interaction_ids"], f"{case_id} interaction_ids"
    if "interaction_parts" in expect:
        actual = {
            item["interaction_id"]: item["part_id"] for item in manifest["interactions"]
        }
        assert actual == expect["interaction_parts"], f"{case_id} interaction_parts"
    if "parameters" in expect:
        for name, value in expect["parameters"].items():
            assert manifest["parameters"][name] == value, f"{case_id} parameter {name}"
    if "placement_ids" in expect:
        assert [
            item["placement_id"] for item in manifest["placements"]
        ] == expect["placement_ids"], f"{case_id} placement_ids"
    if "placement_parameters" in expect:
        for placement_id, subset in expect["placement_parameters"].items():
            placement = next(
                item
                for item in manifest["placements"]
                if item["placement_id"] == placement_id
            )
            for name, value in subset.items():
                assert placement["asset"]["parameters"][name] == value, (
                    f"{case_id} {placement_id} {name}"
                )


def _close(case_id: str, label: str, actual: list[float], expected: list[float]) -> None:
    assert len(actual) == len(expected), f"{case_id} {label} length"
    for got, want in zip(actual, expected):
        assert abs(float(got) - float(want)) <= _TOLERANCE, (
            f"{case_id} {label}: {actual} != {expected}"
        )
