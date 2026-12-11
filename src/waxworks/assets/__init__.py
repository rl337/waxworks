"""Parameterized assets, scene instances, and interactive game manifests."""

from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.builtin_catalog import builtin_catalog
from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.compile_foundry_request import compile_foundry_request
from waxworks.assets.meta_object import Camera, Light, SceneLook, Shader, Texture, World
from waxworks.assets.minimalist_office_look import produce_minimalist_office

__all__ = [
    "AssetCatalog",
    "AssetCompileError",
    "AssetDefinition",
    "Camera",
    "Light",
    "SceneLook",
    "Shader",
    "Texture",
    "World",
    "builtin_catalog",
    "compile_foundry_request",
    "produce_minimalist_office",
]
