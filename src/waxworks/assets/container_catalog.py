"""Reference-led container shapes. Dimensions are metres; profiles are estimates.

Profiles store (height fraction, radius fraction). They describe the exterior;
wall thickness is a visual modelling assumption, not measured acoustic data.
No count is part of an asset: instances belong to SceneComposition.
"""

from __future__ import annotations

from dataclasses import dataclass

from waxworks.assets.asset_definition import AssetDefinition
from waxworks.assets.asset_instance import resolve_instance
from waxworks.assets.part_spec import PartSpec
from waxworks.assets.scene_composition import Placement, SceneComposition
from waxworks.models.containers import (
    Bottle,
    Can,
    Container,
    OpenTin,
    ProfiledContainer,
    SwingTopBottle,
)
from waxworks.models.containers.parameters import CONTAINER_CONSTRAINTS, dimension_specs
from waxworks.models.exhibition import Exhibit


@Exhibit(gallery=False)
@dataclass(frozen=True)
class ContainerShape:
    key: str
    label: str
    diameter_m: float
    height_m: float
    wall_m: float
    role: str
    profile: tuple[tuple[float, float], ...]
    source: str
    features: str
    model_class: type[Container] = ProfiledContainer

    def model(self, parameters=None) -> Container:
        """Bind overrides with existing validation and construct the typed family."""
        p = resolve_instance(self.definition(), parameters or {}).parameters
        return self.model_class(profile=self.profile, role=self.role, **p)

    @property
    def asset_id(self) -> str:
        return f"waxworks.{self.key}"

    def definition(self) -> AssetDefinition:
        return AssetDefinition(
            asset_id=self.asset_id,
            label=self.label,
            summary=self.features,
            parameters=dimension_specs(self.diameter_m, self.height_m, self.wall_m),
            parts=(
                PartSpec(
                    "body",
                    "cylinder",
                    "diameter_m",
                    "diameter_m",
                    "height_m",
                    "height_m / 2",
                    self.role,
                ),
            ),
            constraints=CONTAINER_CONSTRAINTS,
        )


def container_shapes() -> tuple[ContainerShape, ...]:
    """Fresh immutable values, not a mutable process-wide registry."""
    can = (
        (0, 0.78),
        (0.015, 0.86),
        (0.035, 0.88),
        (0.065, 0.98),
        (0.10, 1),
        (0.86, 1),
        (0.91, 0.97),
        (0.95, 0.86),
        (0.97, 0.85),
        (0.98, 0.88),
        (0.995, 0.88),
        (1, 0.86),
    )
    longneck = (
        (0, 0.87),
        (0.012, 0.97),
        (0.035, 1),
        (0.48, 1),
        (0.54, 0.98),
        (0.60, 0.87),
        (0.67, 0.66),
        (0.73, 0.49),
        (0.80, 0.42),
        (0.93, 0.41),
        (0.94, 0.46),
        (0.955, 0.46),
        (0.96, 0.41),
        (0.98, 0.46),
        (1, 0.46),
    )
    swing = (
        (0, 0.86),
        (0.015, 0.96),
        (0.04, 1),
        (0.53, 1),
        (0.59, 0.97),
        (0.65, 0.87),
        (0.71, 0.69),
        (0.77, 0.52),
        (0.84, 0.43),
        (0.93, 0.43),
        (0.945, 0.50),
        (0.97, 0.50),
        (0.98, 0.46),
        (1, 0.46),
    )
    bordeaux = (
        (0, 0.90),
        (0.015, 0.98),
        (0.035, 1),
        (0.63, 1),
        (0.67, 0.98),
        (0.70, 0.92),
        (0.74, 0.74),
        (0.78, 0.51),
        (0.81, 0.38),
        (0.88, 0.36),
        (0.91, 0.39),
        (0.925, 0.39),
        (0.935, 0.36),
        (0.95, 0.39),
        (0.965, 0.39),
        (0.98, 0.36),
        (1, 0.36),
    )
    tin = [(0, 0.97), (0.01, 1), (0.025, 1), (0.04, 0.97), (0.15, 0.97)]
    for z in (0.22, 0.30, 0.38, 0.46, 0.54, 0.62, 0.70, 0.78):
        tin.extend(
            (
                (z - 0.015, 0.97),
                (z - 0.005, 0.987),
                (z + 0.005, 0.987),
                (z + 0.015, 0.97),
            )
        )
    tin.extend(((0.91, 0.97), (0.96, 0.97), (0.975, 1), (0.992, 1), (1, 0.985)))
    orora = "https://www.ororabeverage.com/sites/default/files/2024-09/Orora_Beverage_Cans_Brochure_Sep_2024.pdf"
    return (
        ContainerShape(
            "can_slim_250",
            "250 mL slim can",
            0.053,
            0.134,
            0.00015,
            "aluminium",
            can,
            orora,
            "Tapered heel, necked shoulder, rolled seam, open drinking aperture and pull tab.",
            model_class=Can,
        ),
        ContainerShape(
            "can_standard_330",
            "330 mL standard can",
            0.066,
            0.115,
            0.00015,
            "aluminium",
            can,
            orora,
            "Wide cylindrical body, recessed end, rolled seam and pull tab.",
            model_class=Can,
        ),
        ContainerShape(
            "bottle_longneck_330",
            "330 mL longneck",
            0.0603,
            0.2265,
            0.0022,
            "amber",
            longneck,
            "https://sbi4beer.com/wp-content/uploads/2020/12/Longneck-33cl-190g-LW-0340643-TS.pdf",
            "Rounded shoulder, tapered long neck, crown lip and open bore.",
            model_class=Bottle,
        ),
        ContainerShape(
            "bottle_swing_500",
            "500 mL swing-top",
            0.0697,
            0.265,
            0.0028,
            "glass",
            swing,
            "https://www.croxsons.com/our-products/500ml-maurer-swing-top/",
            "Broad shoulder, short neck, wire bail and ceramic stopper swung aside.",
            model_class=SwingTopBottle,
        ),
        ContainerShape(
            "bottle_bordeaux_750",
            "750 mL Bordeaux",
            0.0763,
            0.297,
            0.0025,
            "green",
            bordeaux,
            "https://www.croxsons.com/our-products/750ml-traditional-bordeaux/",
            "Straight body, high shoulder and narrow BVS-style neck rings; open mouth.",
            model_class=Bottle,
        ),
        ContainerShape(
            "tin_open_73_110",
            "Open food tin · 73 × 110",
            0.073,
            0.110,
            0.00022,
            "tinplate",
            tuple(tin),
            "https://www.envases.mx/en/products/food/o73-3pc-round-2/",
            "Eight shallow reinforcing beads, rolled rim, closed bottom and fully open top.",
            model_class=OpenTin,
        ),
    )


def container_scene() -> SceneComposition:
    return SceneComposition(
        "waxworks.container_study",
        "Container shape study",
        "One of each reference shape at a shared physical scale.",
        tuple(
            Placement(s.key, s.asset_id, {}, ((i - 2.5) * 0.125, 0, 0))
            for i, s in enumerate(container_shapes())
        ),
    )
