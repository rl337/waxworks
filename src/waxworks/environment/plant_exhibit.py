"""Public Reed Bed specimen choices, expressed in model days since emergence."""

from dataclasses import dataclass, replace
from typing import Annotated

from waxworks.models.exhibition import Control, Exhibit, NativeView


@dataclass(frozen=True)
class Season:
    """Inspect the same specimen at a sampled biological age, independent of film time."""

    age_days: Annotated[
        int,
        Control(
            "Age", (3, 32, 98, 132, 137, 141, 153, 162, 169), "days", temporal=True
        ),
    ] = 137


@Exhibit(
    study=Season,
    productions=("reed-bed",),
    collections=("plants",),
    views=(
        NativeView("whole", "Whole plant"),
        NativeView("detail", "Flower & fruit", organ=True, minimum_day=132),
        NativeView("overhead", "Top down", elevation=90),
    ),
)
@dataclass(frozen=True)
class PlantExhibit:
    """One public specimen with a fixed seed and optional reproductive detail."""

    species: str
    title: str
    latin: str
    focus: str = ""
    seed: int = 1
    cover_day: int = 137

    def cameras(self, day):
        """Return eligible native cameras at a sampled age in days."""
        return tuple(
            v
            for v in self.__exhibit__.views
            if isinstance(v, NativeView)
            and day >= v.minimum_day
            and (not v.organ or self.focus)
        )

    def specimen(self, age_days):
        """Return the production model at this age in days, without rendering."""
        from waxworks.environment.plant_age import Plant

        return Plant(self.species, 0, self.seed).at(age_days)


@replace(PlantExhibit.__exhibit__, collections=("plants", "grasses"))
class GrassExhibit(PlantExhibit):
    """Grasses share the seasonal cameras and have their own collection."""


def meadow():
    """Return the five authored species in display order."""
    return (
        PlantExhibit(
            "pimpernel",
            "Scarlet pimpernel",
            "Lysimachia arvensis",
            "bud1-",
            cover_day=141,
        ),
        PlantExhibit("draba", "Spring draba", "Draba verna", "raceme0/", cover_day=141),
        PlantExhibit(
            "poppy", "California poppy", "Eschscholzia californica", "receptacle"
        ),
        GrassExhibit("poa", "Annual bluegrass", "Poa annua"),
        GrassExhibit("aira", "Early hair-grass", "Aira praecox"),
    )
