"""Local work that compiles a parameterized asset or scene after guidance."""

from __future__ import annotations

from typing import Any

from mechaharness.durable_graph_generator import GeneratorRunRecord
from mechaharness.generator_local_work import GeneratorLocalWork

from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.compile_foundry_request import compile_foundry_request

RECIPE_ID = "waxworks.parameterized_asset"
_GUIDANCE_POINT = "external_guidance"
_DEFAULT_CONSTRUCTION = "primitive_blockout"


class ParameterizedAssetLocalWork(GeneratorLocalWork):
    """Turn a ``waxworks.parameterized_asset`` run into a game manifest.

    Other recipes keep the previous no-op completion so the host can still
    list MechaHarness templates.
    """

    def __init__(self, catalog: AssetCatalog) -> None:
        self._catalog = catalog

    def run(self, record: GeneratorRunRecord) -> dict[str, Any]:
        """Execute ParameterizedAssetLocalWork with parsed arguments and injected services; emit output and set the exit code."""
        if record.recipe_id != RECIPE_ID:
            return {"result": "ok"}
        raw = dict(record.inputs)
        if not any(raw.get(key) for key in ("asset_id", "scene_id", "definition", "scene")):
            raw["asset_id"] = "waxworks.desk_lamp"
        raw["construction"] = _construction_choice(record)
        try:
            manifest = compile_foundry_request(self._catalog, raw)
        except AssetCompileError as exc:
            return {"result": "failed", "error": f"{exc.code}: {exc}"}
        return {
            "result": "ok",
            "construction": manifest["construction"],
            "manifest": manifest,
        }


def _construction_choice(record: GeneratorRunRecord) -> str:
    for entry in reversed(record.guidance_history):
        request = entry.get("request") or {}
        if request.get("context_version") != _GUIDANCE_POINT:
            continue
        response = entry.get("response") or {}
        choice = response.get("choice_id")
        if isinstance(choice, str) and choice:
            return choice
    raw = record.inputs.get("construction")
    if isinstance(raw, str) and raw:
        return raw
    return _DEFAULT_CONSTRUCTION
