"""Public-service component checks for local execution and catalog injection."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from mechaharness.core.types import CompletionRequest
from mechaharness.durable_graph_generator import ScriptedDriver

from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.di import WaxworksConfig, build_generator
from waxworks.local_execution import LocalExecutionOnly
from waxworks.recipes.parameterized_asset import ParameterizedAssetTemplate


class EmptyCatalogConfig(WaxworksConfig):
    def get_asset_catalog(self) -> AssetCatalog:
        return AssetCatalog(assets=(), scenes=())


@pytest.mark.parametrize("config_class, succeeds", [(WaxworksConfig, True), (EmptyCatalogConfig, False)])
def test_local_recipe_uses_bound_catalog(tmp_path: Path, config_class, succeeds: bool) -> None:
    generator = build_generator(config_class(generator_store=tmp_path / "runs.json"))
    assert {r.recipe_id for r in generator.list_recipes()} == {ParameterizedAssetTemplate.name}
    result = ScriptedDriver(generator).run(
        ParameterizedAssetTemplate.name,
        {"asset_id": "waxworks.desk_lamp"},
        responses=[{"request_id": "", "choice_id": "parametric_detail"}],
        expected_kinds=["advice_requested", "completed" if succeeds else "failed"],
        controller_id="local-acceptance",
    )[-1]
    if succeeds:
        assert result.payload["manifest"]["schema"] == "waxworks.game_asset/1"
    else:
        assert result.payload["result"] == "failed"
        assert "unknown_asset" in result.payload["error"]


def test_unconfigured_inference_fails_explicitly() -> None:
    with pytest.raises(RuntimeError, match="No inference backend"):
        asyncio.run(LocalExecutionOnly().complete(CompletionRequest(model="unused", messages=[])))

