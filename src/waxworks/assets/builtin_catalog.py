"""Curated definitions shipped with Waxworks.

These are the first parameterized assets. They are greenfield primitives,
measured in meters, and they do not reference the Untitled/N14E archive.
"""

from __future__ import annotations

from waxworks.assets.asset_catalog import AssetCatalog
from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.interaction_spec import InteractionSpec
from waxworks.assets.minimalist_office_catalog import (
    MINIMALIST_OFFICE_ASSETS,
    minimalist_office_scene,
)
from waxworks.assets.parameter_spec import ParameterSpec
from waxworks.assets.part_spec import PartSpec
from waxworks.assets.scene_composition import Placement, SceneComposition


def builtin_catalog() -> AssetCatalog:
    """Return the foundry's curated asset and scene catalog."""
    from waxworks.assets.bumblebee_definition import bumblebee_definition
    from waxworks.assets.container_catalog import container_scene, container_shapes

    return AssetCatalog(
        assets=(desk_lamp_definition(), crate_definition(), *MINIMALIST_OFFICE_ASSETS, bumblebee_definition(),
                *(shape.definition() for shape in container_shapes())),
        scenes=(lamp_pair_scene(), minimalist_office_scene(), container_scene()),
    )


def desk_lamp_definition() -> AssetDefinition:
    """A measurable desk lamp: base, stem, shade, and a light toggle."""
    return AssetDefinition(
        asset_id="waxworks.desk_lamp",
        label="Desk lamp",
        summary="A desk lamp whose height, base, and shade are parameters.",
        parameters=(
            ParameterSpec(
                name="height_m",
                kind="number",
                description="Overall height from the floor to the top of the shade.",
                default=0.45,
                minimum=0.25,
                maximum=0.9,
                unit="m",
            ),
            ParameterSpec(
                name="base_radius_m",
                kind="number",
                description="Radius of the foot.",
                default=0.08,
                minimum=0.04,
                maximum=0.2,
                unit="m",
            ),
            ParameterSpec(
                name="shade_radius_m",
                kind="number",
                description="Radius of the shade opening.",
                default=0.12,
                minimum=0.05,
                maximum=0.3,
                unit="m",
            ),
            ParameterSpec(
                name="shade_height_m",
                kind="number",
                description="Height of the shade.",
                default=0.10,
                minimum=0.04,
                maximum=0.25,
                unit="m",
            ),
            ParameterSpec(
                name="lit",
                kind="boolean",
                description="Whether the lamp is switched on.",
                default=False,
            ),
        ),
        parts=(
            PartSpec(
                part_id="base",
                primitive="cylinder",
                size_x="base_radius_m * 2",
                size_y="base_radius_m * 2",
                size_z="0.015",
                center_z="0.0075",
                material_role="metal",
            ),
            PartSpec(
                part_id="stem",
                primitive="cylinder",
                size_x="base_radius_m * 0.35",
                size_y="base_radius_m * 0.35",
                size_z="height_m - shade_height_m - 0.015",
                center_z="0.015 + (height_m - shade_height_m - 0.015) / 2",
                material_role="metal",
            ),
            PartSpec(
                part_id="shade",
                primitive="cone",
                size_x="shade_radius_m * 2",
                size_y="shade_radius_m * 2",
                size_z="shade_height_m",
                center_z="height_m - shade_height_m / 2",
                material_role="lamp_shade",
            ),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="toggle_light",
                kind="toggle",
                part_id="shade",
                prompt="Toggle the lamp",
                state_parameter="lit",
            ),
        ),
        constraints=("height_m - shade_height_m - 0.04",),
    )


def crate_definition() -> AssetDefinition:
    """A crate that can be picked up. ``open`` is gameplay state."""
    return AssetDefinition(
        asset_id="waxworks.crate",
        label="Crate",
        summary="A wooden crate sized by width, depth, and height.",
        parameters=(
            ParameterSpec(
                name="width_m",
                kind="number",
                description="Size along X.",
                default=0.4,
                minimum=0.1,
                maximum=2.0,
                unit="m",
            ),
            ParameterSpec(
                name="depth_m",
                kind="number",
                description="Size along Y.",
                default=0.3,
                minimum=0.1,
                maximum=2.0,
                unit="m",
            ),
            ParameterSpec(
                name="height_m",
                kind="number",
                description="Size along Z.",
                default=0.25,
                minimum=0.1,
                maximum=2.0,
                unit="m",
            ),
            ParameterSpec(
                name="open",
                kind="boolean",
                description="Whether the lid is open.",
                default=False,
            ),
        ),
        parts=(
            PartSpec(
                part_id="body",
                primitive="box",
                size_x="width_m",
                size_y="depth_m",
                size_z="height_m",
                center_z="height_m / 2",
                material_role="wood",
            ),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="toggle_lid",
                kind="toggle",
                part_id="body",
                prompt="Open or close the crate",
                state_parameter="open",
            ),
            InteractionSpec(
                interaction_id="pickup",
                kind="pickup",
                part_id="body",
                prompt="Pick up the crate",
            ),
        ),
    )


def lamp_pair_scene() -> SceneComposition:
    """Two desk lamps on the ground plane, with different parameter bindings."""
    return SceneComposition(
        scene_id="waxworks.lamp_pair",
        label="Lamp pair",
        summary="Two desk lamps placed left and right, one of them switched on.",
        placements=(
            Placement(
                placement_id="lamp_left",
                asset_id="waxworks.desk_lamp",
                parameters={},
                location_m=(-0.4, 0.0, 0.0),
            ),
            Placement(
                placement_id="lamp_right",
                asset_id="waxworks.desk_lamp",
                parameters={"height_m": 0.62, "shade_radius_m": 0.14, "lit": True},
                location_m=(0.4, 0.0, 0.0),
            ),
        ),
    )
