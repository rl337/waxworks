"""Waxworks MechaHarness graph templates (Agentic Recipes)."""

from __future__ import annotations

from waxworks.recipes.parameterized_asset import ParameterizedAssetTemplate

WAXWORKS_GRAPH_TEMPLATES = {
    ParameterizedAssetTemplate.name: ParameterizedAssetTemplate,
}

__all__ = ["WAXWORKS_GRAPH_TEMPLATES", "ParameterizedAssetTemplate"]
