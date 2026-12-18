"""Asset application workflows, independent of CLI arguments and output streams."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from waxworks.asset_pack.pack_builder import AssetPackBuilder
from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.compile_foundry_request import compile_foundry_request
from waxworks.assets.meta_object import SceneLook
from waxworks.rendering.backends import WebGLBackend


class AssetActions:
    """Compose real catalog, compilation, look, preview and export operations."""

    def __init__(self, catalog: AssetCatalog, packs: AssetPackBuilder, webgl: WebGLBackend):
        self.webgl = webgl
        self.catalog = catalog
        self.packs = packs

    def list(self) -> dict:
        """Return curated asset/scene IDs; no filesystem writes."""
        return dict(
            assets=[a.asset_id for a in self.catalog.assets],
            scenes=[s.scene_id for s in self.catalog.scenes],
        )

    def show(self, *, asset_id: str | None = None, scene_id: str | None = None) -> dict:
        """Return one definition; ambiguous/unknown selectors raise AssetCompileError."""
        if bool(asset_id) == bool(scene_id):
            raise AssetCompileError(
                "ambiguous_request",
                "show needs exactly one of --asset-id or --scene-id",
            )
        return (
            self.catalog.asset(asset_id).to_dict()
            if asset_id
            else self.catalog.scene(scene_id).to_dict()
        )

    def instantiate(self, request: dict[str, Any]) -> dict:
        """Compile typed/JSON source inputs into a manifest; invalid inputs raise AssetCompileError."""
        return compile_foundry_request(self.catalog, request)

    def bumblebee(self, **overrides):
        """Bind a reusable detailed bee without loading the renderer."""
        from waxworks.assets.asset_instance import resolve_instance
        from waxworks.environment.bumblebee import Bumblebee

        return Bumblebee(resolve_instance(self.catalog.asset("waxworks.bumblebee"), overrides))

    def export_bee(self, output: Path, overrides: dict, *, pose=None) -> Path:
        """Write a named, coloured, static GLB using a validated Bombus definition."""
        from waxworks.asset_pack.bee_glb import encode_bee
        from waxworks.environment.bumblebee import BeePose
        from waxworks.production.checkpoints import atomic_bytes

        if output.suffix.lower() != ".glb":
            raise ValueError("Expected a .glb destination")
        data = encode_bee(self.bumblebee(**overrides), pose or BeePose())
        atomic_bytes(output, data)
        return output

    def preview(self, output: Path, segments: int = 64) -> Path:
        """Write an offline mesh viewer and OBJs; invalid dimensions raise ValueError."""
        return self.webgl.preview(self.catalog, output, segments)

    def build_pack(
        self, output: Path, *, segments: int = 64, include_obj: bool = False
    ) -> Path:
        """Build an attributed GLB ZIP without publication; IO/validation errors propagate."""
        return self.packs.build(output, segments=segments, include_obj=include_obj)

    def produce_look(
        self, look: SceneLook, scene_manifest: dict, overrides: dict | None = None
    ) -> dict:
        """Produce a look document using its public parameter contract; no render or writes."""
        return look.produce(scene_manifest, overrides)
