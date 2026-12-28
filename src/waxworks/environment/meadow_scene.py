"""Immutable declarations shared by all the cameras in a meadow shot."""

from dataclasses import dataclass

from waxworks.models.detail import SceneRole


@dataclass(frozen=True)
class MeadowScene:
    flowers: SceneRole = SceneRole.AUTO
    grass: SceneRole = SceneRole.AUTO
    poppies: SceneRole = SceneRole.AUTO
    workers: SceneRole = SceneRole.AUTO
    subject: SceneRole = SceneRole.FOREGROUND

    def __post_init__(self):
        if not all(isinstance(role, SceneRole) for role in vars(self).values()):
            raise ValueError("Each meadow group needs a SceneRole")
