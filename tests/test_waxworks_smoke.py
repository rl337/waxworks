"""Offline smoke tests for the waxworks host and parameterized-asset recipe."""

from __future__ import annotations

from pathlib import Path

import pytest
from mechaharness.durable_graph_generator import ScriptedDriver
from mechaharness.harness.pass_through import PassThroughHarness
from mechaharness.inference.mock import MockInferenceStrategy

from waxworks.assets.vocabulary import SCHEMA_GAME_ASSET
from waxworks.di import WaxworksConfig, build_generator
from waxworks.recipes.parameterized_asset import ParameterizedAssetTemplate


class _TestConfig(WaxworksConfig):
    def get_inference_class(self):  # type: ignore[override]
        return MockInferenceStrategy

    def get_harness_class(self):  # type: ignore[override]
        return PassThroughHarness


def test_parameterized_asset_in_catalog(tmp_path: Path) -> None:
    store = tmp_path / "runs.json"
    gen = build_generator(_TestConfig(generator_store=store))
    ids = {recipe.recipe_id for recipe in gen.list_recipes()}
    assert ParameterizedAssetTemplate.name in ids
    assert "waxworks.prop_scaffold" not in ids


@pytest.mark.parametrize(
    ("choice", "part_ids"),
    [
        ("primitive_blockout", ["blockout"]),
        ("parametric_detail", ["base", "stem", "shade"]),
    ],
)
def test_parameterized_asset_scripted_guidance(
    tmp_path: Path, choice: str, part_ids: list[str]
) -> None:
    store = tmp_path / "runs.json"
    gen = build_generator(_TestConfig(generator_store=store))
    driver = ScriptedDriver(gen)
    yields = driver.run(
        ParameterizedAssetTemplate.name,
        {"asset_id": "waxworks.desk_lamp", "parameters": {"lit": True}},
        responses=[{"request_id": "", "choice_id": choice}],
        expected_kinds=["advice_requested", "completed"],
        controller_id="test",
    )
    completed = yields[-1]
    assert completed.kind == "completed"
    manifest = completed.payload["manifest"]
    assert manifest["schema"] == SCHEMA_GAME_ASSET
    assert manifest["construction"] == choice
    assert [part["part_id"] for part in manifest["parts"]] == part_ids
    assert manifest["parameters"]["lit"] is True
    expected_part = "shade" if choice == "parametric_detail" else "blockout"
    assert manifest["interactions"][0]["part_id"] == expected_part


def test_cli_info_exits_zero() -> None:
    from waxworks.cli import main

    assert main(["info"]) == 0
