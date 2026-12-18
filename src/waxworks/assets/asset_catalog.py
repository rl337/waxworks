"""Explicit catalog of asset definitions and scenes.

Hosts supply a catalog through ``WaxworksConfig.get_asset_catalog``. This is a
value the injector holds, not a process-wide register function.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.scene_composition import SceneComposition
from waxworks.models.exhibition import Dependency, Exhibit


@Exhibit(gallery=False)
@dataclass(frozen=True)
class AssetCatalog:
    """Curated definitions a foundry run is allowed to instantiate."""

    assets: Annotated[tuple[AssetDefinition, ...], Dependency("Curated asset definitions")]
    scenes: Annotated[tuple[SceneComposition, ...], Dependency("Curated scene definitions")]

    def __post_init__(self) -> None:
        asset_ids = [item.asset_id for item in self.assets]
        if len(asset_ids) != len(set(asset_ids)):
            raise AssetCompileError("bad_type", "catalog has a duplicate asset id")
        scene_ids = [item.scene_id for item in self.scenes]
        if len(scene_ids) != len(set(scene_ids)):
            raise AssetCompileError("bad_type", "catalog has a duplicate scene id")

    def asset(self, asset_id: str) -> AssetDefinition:
        """Resolve a curated dotted asset ID; raise AssetCompileError with unknown_asset when absent."""
        for item in self.assets:
            if item.asset_id == asset_id:
                return item
        raise AssetCompileError("unknown_asset", f"unknown asset {asset_id!r}")

    def scene(self, scene_id: str) -> SceneComposition:
        """Resolve a curated dotted scene ID; raise AssetCompileError with unknown_scene when absent."""
        for item in self.scenes:
            if item.scene_id == scene_id:
                return item
        raise AssetCompileError("unknown_scene", f"unknown scene {scene_id!r}")

    def with_assets(self, extra: tuple[AssetDefinition, ...]) -> AssetCatalog:
        """Return a new catalog with additional definitions appended."""
        return AssetCatalog(assets=self.assets + extra, scenes=self.scenes)

    def with_scenes(self, extra: tuple[SceneComposition, ...]) -> AssetCatalog:
        """Return a new catalog with additional scenes appended."""
        return AssetCatalog(assets=self.assets, scenes=self.scenes + extra)
