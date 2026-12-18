"""Random-access meadow specimens. Geometry uses millimetres and local origins."""

from dataclasses import dataclass, replace
from math import isfinite

import numpy as np

from waxworks.environment import (
    pimpernel,
    pimpernel_fruit,
    pimpernel_growth,
    spring_draba,
)
from waxworks.environment.california_poppy import Poppy
from waxworks.environment.plant_detail import MeadowPlant
from waxworks.environment.plant_patch import grass, patch_seed
from waxworks.models.detail import AdaptableDetailObject
from waxworks.models.exhibition import Exhibit


@Exhibit(gallery=False)
@dataclass(frozen=True)
class Plant(AdaptableDetailObject):
    """Days since emergence, matching PlantSite.age. Negative ages have no shoot."""

    species: str
    age_days: float
    seed: int = 1

    @property
    def detail_profile(self):
        if self.species == "poppy":
            from waxworks.environment.california_poppy import Poppy

            return Poppy.detail_profile
        return MeadowPlant.detail_profile

    def __post_init__(self):
        if self.species not in ("poppy", "pimpernel", "draba", "poa", "aira"):
            raise ValueError("Unknown meadow species")
        if not isfinite(self.age_days):
            raise ValueError("Age must be finite")

    def at(self, age_days):
        return replace(self, age_days=age_days)

    def parts(self, *, detail=True, light=1.0):
        """Return the existing organ records, preserving their surface attributes."""
        age = self.age_days
        if age < 0:
            return ()
        rng = np.random.default_rng(self.seed)
        if self.species == "poppy":
            return tuple(Poppy.sample(self.seed).plant(age + 5, light, detail))
        if self.species == "pimpernel":
            # Authoring curves are in study seconds. Keep all three handoffs.
            if age < 5.26:
                return tuple(
                    pimpernel.pose(
                        np.interp(
                            age, [0, 0.245, 1.613, 2.981, 5.26], [2.46, 3, 7, 10, 15]
                        )
                    )
                )
            if age < 138.63:
                return tuple(
                    pimpernel_growth.pose(
                        np.interp(
                            age, [5.26, 8.26, 73.52, 131.32, 138.63], [0, 0, 12, 22, 24]
                        )
                    )
                )
            return tuple(
                pimpernel_fruit.pose(np.interp(age, [138.63, 140.16, 169], [0, 5, 24]))
            )
        if self.species == "draba":
            stage = np.interp(
                age, [0, 7, 86, 137, 139, 170], [0.85, 1, 4.55, 6.9, 9.15, 23]
            )
            return tuple(spring_draba.draba(rng, 53, stage, sparse=not detail))
        grain = patch_seed(self.species, self.seed)
        stage = np.interp(age, [0, 6, 72, 135, 172], [1, 3.8, 10, 13, 34])
        organs, crown = grain.growth(stage, grass=True)
        organs.append(grain.shell())
        organs.extend(grass(rng, self.species == "poa", stage, crown=crown))
        return tuple(organs)
