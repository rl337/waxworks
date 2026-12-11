"""Closed vocabularies for the foundry asset model."""

from __future__ import annotations

PARAMETER_KINDS = frozenset({"number", "integer", "boolean", "choice"})
PRIMITIVES = frozenset({"box", "cylinder", "uv_sphere", "cone"})
INTERACTION_KINDS = frozenset({"use", "toggle", "pickup", "sit", "trigger", "inspect"})
CONSTRUCTION_MODES = frozenset({"primitive_blockout", "parametric_detail"})

SCHEMA_GAME_ASSET = "waxworks.game_asset/1"
SCHEMA_GAME_SCENE = "waxworks.game_scene/1"
# Look document from SceneLook.produce. Not part of the game manifest.
SCHEMA_SCENE_OBJECTS = "waxworks.scene_objects/1"

# Authored lengths are meters in a Z-up, right-handed frame.
# glTF export is declared as Y-up; this package records the plan, not bytes.
SOURCE_UP_AXIS = "z"
TARGET_UP_AXIS = "y"
HANDEDNESS = "right"
