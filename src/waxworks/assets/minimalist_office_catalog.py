"""Measurable objects for the minimalist-office still life.

The reference photograph is ``scenes/minimalist_office/reference.jpg``.
The catalog describes parameters and placements independently of a renderer.
Asset origins sit on the floor, or on the desk
top for objects that rest there. Z is up.
"""

from __future__ import annotations

from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.interaction_spec import InteractionSpec
from waxworks.assets.parameter_spec import ParameterSpec
from waxworks.assets.part_spec import PartSpec
from waxworks.assets.scene_composition import Placement, SceneComposition


def _length(name: str, description: str, default: float, low: float, high: float) -> ParameterSpec:
    return ParameterSpec(
        name=name,
        kind="number",
        description=description,
        default=default,
        minimum=low,
        maximum=high,
        unit="m",
    )


def _box(
    part_id: str,
    material_role: str,
    size_x: str,
    size_y: str,
    size_z: str,
    center_z: str,
    center_x: str = "0",
    center_y: str = "0",
    primitive: str = "box",
) -> PartSpec:
    return PartSpec(
        part_id=part_id,
        primitive=primitive,
        size_x=size_x,
        size_y=size_y,
        size_z=size_z,
        center_x=center_x,
        center_y=center_y,
        center_z=center_z,
        material_role=material_role,
    )


def room_shell_definition() -> AssetDefinition:
    """White plaster room with a concrete floor and a doorway in the back wall."""
    return AssetDefinition(
        asset_id="waxworks.room_shell",
        label="Room shell",
        summary="A plain room: floor, three walls, and a doorway opening.",
        parameters=(
            _length("width_m", "Interior width along X.", 5.4, 3.0, 12.0),
            _length("depth_m", "Interior depth along Y.", 6.2, 3.0, 14.0),
            _length("height_m", "Wall height.", 2.85, 2.2, 4.0),
            _length("door_width_m", "Doorway width.", 0.96, 0.7, 1.6),
            _length("door_height_m", "Doorway height.", 2.18, 1.8, 2.6),
            _length("wall_thickness_m", "Wall thickness.", 0.12, 0.05, 0.3),
        ),
        parts=(
            _box("floor", "concrete", "width_m", "depth_m", "0.04", "-0.02"),
            _box(
                "back_wall",
                "plaster",
                "width_m",
                "wall_thickness_m",
                "height_m",
                "height_m / 2",
                center_y="depth_m / 2",
            ),
            _box(
                "left_wall",
                "plaster",
                "wall_thickness_m",
                "depth_m",
                "height_m",
                "height_m / 2",
                center_x="-(width_m / 2)",
            ),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="inspect_room",
                kind="inspect",
                part_id="floor",
                prompt="Look around the room",
            ),
        ),
    )


def reeded_door_definition() -> AssetDefinition:
    """Dark door with a reeded glass panel, set in the doorway."""
    return AssetDefinition(
        asset_id="waxworks.reeded_door",
        label="Reeded door",
        summary="A dark door whose upper panel is vertical reeded glass.",
        parameters=(
            _length("width_m", "Door width.", 0.9, 0.6, 1.4),
            _length("height_m", "Door height.", 2.12, 1.8, 2.5),
            _length("thickness_m", "Door thickness.", 0.045, 0.02, 0.08),
        ),
        parts=(
            _box(
                "slab",
                "painted_metal",
                "width_m",
                "thickness_m",
                "height_m",
                "height_m / 2",
            ),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="open_door",
                kind="use",
                part_id="slab",
                prompt="Open the door",
            ),
        ),
    )


def industrial_desk_definition() -> AssetDefinition:
    """Metal-framed desk with a ribbed front panel and an open kneehole."""
    return AssetDefinition(
        asset_id="waxworks.industrial_desk",
        label="Industrial desk",
        summary="A worn metal desk with a ribbed front and four legs.",
        parameters=(
            _length("width_m", "Top width along X.", 1.42, 0.8, 2.2),
            _length("depth_m", "Top depth along Y.", 0.72, 0.45, 1.2),
            _length("height_m", "Top surface height.", 0.76, 0.6, 1.0),
            _length("top_thickness_m", "Thickness of the top.", 0.035, 0.015, 0.08),
            _length("apron_height_m", "Height of the ribbed front.", 0.34, 0.15, 0.6),
        ),
        parts=(
            _box(
                "top",
                "worn_metal",
                "width_m",
                "depth_m",
                "top_thickness_m",
                "height_m - top_thickness_m / 2",
            ),
            _box(
                "apron",
                "ribbed_metal",
                "width_m * 0.94",
                "0.025",
                "apron_height_m",
                "height_m - top_thickness_m - apron_height_m / 2",
                center_y="-(depth_m / 2) + 0.03",
            ),
            _box(
                "leg",
                "worn_metal",
                "0.045",
                "0.045",
                "height_m - top_thickness_m",
                "(height_m - top_thickness_m) / 2",
                center_x="width_m / 2 - 0.08",
                center_y="depth_m / 2 - 0.08",
            ),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="inspect_desk",
                kind="inspect",
                part_id="top",
                prompt="Inspect the desk",
            ),
        ),
        constraints=("height_m - top_thickness_m - apron_height_m - 0.2",),
    )


def plywood_chair_definition() -> AssetDefinition:
    """Molded plywood chair seen behind the desk."""
    return AssetDefinition(
        asset_id="waxworks.plywood_chair",
        label="Plywood chair",
        summary="A molded plywood shell on wooden legs.",
        parameters=(
            _length("width_m", "Shell width.", 0.48, 0.35, 0.7),
            _length("depth_m", "Seat depth.", 0.46, 0.3, 0.7),
            _length("seat_height_m", "Seat height.", 0.46, 0.35, 0.6),
            _length("back_height_m", "Rise of the back above the seat.", 0.38, 0.2, 0.6),
        ),
        parts=(
            _box(
                "shell",
                "plywood",
                "width_m",
                "depth_m",
                "0.02",
                "seat_height_m",
            ),
            _box(
                "leg",
                "wood",
                "0.035",
                "0.035",
                "seat_height_m",
                "seat_height_m / 2",
                center_x="width_m / 2 - 0.06",
                center_y="depth_m / 2 - 0.06",
            ),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="sit",
                kind="sit",
                part_id="shell",
                prompt="Sit in the chair",
            ),
        ),
    )


def water_bottle_definition() -> AssetDefinition:
    """Tall clear bottle with a blue cap, standing on the desk."""
    return AssetDefinition(
        asset_id="waxworks.water_bottle",
        label="Water bottle",
        summary="A clear bottle with a blue cap and a paper label.",
        parameters=(
            _length("height_m", "Overall height.", 0.33, 0.15, 0.5),
            _length("radius_m", "Body radius.", 0.045, 0.02, 0.08),
        ),
        parts=(
            _box(
                "body",
                "glass",
                "radius_m * 2",
                "radius_m * 2",
                "height_m * 0.78",
                "height_m * 0.39",
                primitive="cylinder",
            ),
            _box(
                "cap",
                "plastic",
                "radius_m",
                "radius_m",
                "height_m * 0.08",
                "height_m * 0.96",
                primitive="cylinder",
            ),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="inspect_bottle",
                kind="inspect",
                part_id="body",
                prompt="Inspect the bottle",
            ),
        ),
    )


def tumbler_definition() -> AssetDefinition:
    """Short drinking glass beside the bottle."""
    return AssetDefinition(
        asset_id="waxworks.tumbler",
        label="Tumbler",
        summary="A short clear drinking glass.",
        parameters=(
            _length("height_m", "Glass height.", 0.095, 0.05, 0.2),
            _length("radius_m", "Glass radius.", 0.036, 0.02, 0.08),
        ),
        parts=(
            _box(
                "cup",
                "glass",
                "radius_m * 2",
                "radius_m * 2",
                "height_m",
                "height_m / 2",
                primitive="cylinder",
            ),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="pickup",
                kind="pickup",
                part_id="cup",
                prompt="Pick up the glass",
            ),
        ),
    )


def task_lamp_definition() -> AssetDefinition:
    """Small metal task lamp on the right of the desk."""
    return AssetDefinition(
        asset_id="waxworks.task_lamp",
        label="Task lamp",
        summary="A small metal desk lamp with a conical shade.",
        parameters=(
            _length("height_m", "Height to the shade.", 0.34, 0.15, 0.6),
            _length("base_size_m", "Width of the base.", 0.09, 0.04, 0.2),
            ParameterSpec(
                name="lit",
                kind="boolean",
                description="Whether the lamp is switched on.",
                default=False,
            ),
        ),
        parts=(
            _box(
                "base",
                "metal",
                "base_size_m",
                "base_size_m * 0.7",
                "0.025",
                "0.0125",
            ),
            _box(
                "stem",
                "metal",
                "0.012",
                "0.012",
                "height_m * 0.7",
                "height_m * 0.4",
                primitive="cylinder",
            ),
            _box(
                "shade",
                "metal",
                "0.07",
                "0.07",
                "0.045",
                "height_m",
                primitive="cone",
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
    )


def desk_tray_definition() -> AssetDefinition:
    """Low black objects beside the lamp base."""
    return AssetDefinition(
        asset_id="waxworks.desk_tray",
        label="Desk tray",
        summary="A low black tray and a small box on the desk.",
        parameters=(
            _length("width_m", "Tray width.", 0.16, 0.06, 0.4),
            _length("depth_m", "Tray depth.", 0.1, 0.04, 0.3),
            _length("height_m", "Tray height.", 0.028, 0.01, 0.08),
        ),
        parts=(
            _box("tray", "plastic", "width_m", "depth_m", "height_m", "height_m / 2"),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="inspect_tray",
                kind="inspect",
                part_id="tray",
                prompt="Inspect the tray",
            ),
        ),
    )


def counter_run_definition() -> AssetDefinition:
    """White counter cut off by the right edge of the frame."""
    return AssetDefinition(
        asset_id="waxworks.counter_run",
        label="Counter",
        summary="A plain white counter.",
        parameters=(
            _length("width_m", "Counter width.", 1.8, 0.6, 4.0),
            _length("depth_m", "Counter depth.", 0.62, 0.3, 1.2),
            _length("height_m", "Counter height.", 0.92, 0.7, 1.2),
        ),
        parts=(
            _box("body", "laminate", "width_m", "depth_m", "height_m", "height_m / 2"),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="inspect_counter",
                kind="inspect",
                part_id="body",
                prompt="Inspect the counter",
            ),
        ),
    )


def wall_switch_definition() -> AssetDefinition:
    """Small switch plate on the left wall."""
    return AssetDefinition(
        asset_id="waxworks.wall_switch",
        label="Wall switch",
        summary="A small square switch plate.",
        parameters=(
            _length("width_m", "Plate width.", 0.08, 0.04, 0.16),
            _length("height_m", "Plate height.", 0.08, 0.04, 0.16),
        ),
        parts=(
            _box("plate", "plastic", "0.012", "width_m", "height_m", "height_m / 2"),
        ),
        interactions=(
            InteractionSpec(
                interaction_id="toggle_switch",
                kind="toggle",
                part_id="plate",
                prompt="Flip the switch",
            ),
        ),
    )


def minimalist_office_scene() -> SceneComposition:
    """Placements matched to the reference photograph."""
    return SceneComposition(
        scene_id="waxworks.minimalist_office",
        label="Minimalist office",
        summary=(
            "White room still life from scenes/minimalist_office/reference.jpg: "
            "desk, chair, bottle, glass, lamp, and counter."
        ),
        placements=(
            Placement(
                "room",
                "waxworks.room_shell",
                {
                    "width_m": 4.5,
                    "depth_m": 6.95,
                    "height_m": 2.6,
                    "door_width_m": 1.24,
                    "door_height_m": 2.24,
                },
                location_m=(0.35, 0.475, 0.0),
            ),
            Placement(
                "door",
                "waxworks.reeded_door",
                {"width_m": 1.1, "height_m": 2.14},
                location_m=(0.0, 3.88, 0.0),
            ),
            Placement(
                "desk",
                "waxworks.industrial_desk",
                {
                    "width_m": 1.34,
                    "depth_m": 0.68,
                    "height_m": 0.74,
                    "apron_height_m": 0.26,
                },
                location_m=(-0.14, 1.64, 0.0),
            ),
            Placement(
                "chair",
                "waxworks.plywood_chair",
                {"width_m": 0.46, "back_height_m": 0.55, "seat_height_m": 0.44},
                location_m=(-0.32, 2.04, 0.0),
            ),
            Placement(
                "bottle",
                "waxworks.water_bottle",
                {"height_m": 0.31, "radius_m": 0.038},
                location_m=(-0.44, 1.77, 0.74),
            ),
            Placement(
                "tumbler",
                "waxworks.tumbler",
                {"height_m": 0.11, "radius_m": 0.042},
                location_m=(-0.64, 1.64, 0.74),
            ),
            Placement("lamp", "waxworks.task_lamp", {}, location_m=(0.18, 1.74, 0.74)),
            Placement("tray", "waxworks.desk_tray", {}, location_m=(-0.06, 1.84, 0.74)),
            Placement(
                "counter",
                "waxworks.counter_run",
                {"width_m": 1.6, "depth_m": 0.55, "height_m": 0.74},
                location_m=(1.20, 0.85, 0.0),
            ),
            Placement("switch", "waxworks.wall_switch", {}, location_m=(-1.82, 0.9, 1.22)),
        ),
    )


MINIMALIST_OFFICE_ASSETS = (
    room_shell_definition(),
    reeded_door_definition(),
    industrial_desk_definition(),
    plywood_chair_definition(),
    water_bottle_definition(),
    tumbler_definition(),
    task_lamp_definition(),
    desk_tray_definition(),
    counter_run_definition(),
    wall_switch_definition(),
)
