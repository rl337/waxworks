"""Reproducible storm studies. Distances in km, time in seconds, angles in radians."""

import json
from dataclasses import asdict, dataclass, replace
from math import isfinite


@dataclass(frozen=True)
class StormCell:
    """Controls for a tilted updraft, its outflow and optical environment.

    The sun coordinates are projected slopes relative to forward distance.
    Rotation is radians per second. Tilt is horizontal km per vertical km.

    >>> StormCell.from_json(StormCell().to_json()) == StormCell()
    True
    """

    seed: int = 19
    base_km: float = 1
    depth_km: float = 2.98
    radius_km: float = 1.57
    center_km: float = 0.15
    distance_km: float = 7.9
    drift_m_s: float = 8
    rise_m_s: float = 17
    tilt: float = 0.28
    rotation_rad_s: float = 0.003
    shelf_km: float = 2.44
    anvil_km: float = 3.74
    flare_km: float = 1.74
    texture: float = 1
    bands: float = 0
    band_spacing_km: float = 0.58
    background: float = 1
    opacity: float = 0.84
    rain: float = 1
    rain_offset_km: float = 1.29
    sun_x: float = -0.151
    sun_z: float = 0.386
    haze: float = 1
    billows: float = 0
    sun_strength: float = 1

    def __post_init__(self):
        if type(self.seed) is not int or not 0 <= self.seed < 2**32:
            raise ValueError("Expected an unsigned 32-bit seed")
        for key, value in asdict(self).items():
            if key == "seed":
                continue
            if (
                type(value) not in (float, int)
                or not isfinite(value)
                or abs(value) > 100
            ):
                raise ValueError(key)
        for key in (
            "depth_km",
            "radius_km",
            "distance_km",
            "shelf_km",
            "anvil_km",
            "band_spacing_km",
        ):
            if getattr(self, key) <= 0:
                raise ValueError(key)
        if not 0.3 <= self.base_km <= 2.5 or self.base_km + self.depth_km > 5.1:
            raise ValueError("Storm outside study altitude range")
        if (
            not 3 <= self.distance_km <= 9
            or not 0 < self.sun_z <= 1
            or abs(self.sun_x) > 1
        ):
            raise ValueError("Outside study view")
        for key in (
            "texture",
            "bands",
            "background",
            "opacity",
            "rain",
            "haze",
            "billows",
            "sun_strength",
        ):
            if not 0 <= getattr(self, key) <= 2:
                raise ValueError(key)

    def to_json(self):
        return json.dumps(asdict(self), indent=2) + "\n"

    @classmethod
    def from_json(cls, text):
        values = json.loads(text)
        if not isinstance(values, dict):
            raise ValueError("Expected a storm object")
        return cls(**values)


def presets():
    cell = StormCell()
    return {
        "sunlight": cell,
        "shelf": replace(
            cell,
            base_km=0.86,
            depth_km=2.2,
            shelf_km=3.8,
            background=0.36,
            billows=0.54,
            radius_km=2.33,
            tilt=0.45,
            sun_x=-0.36,
            sun_z=0.24,
            rain=1.6,
        ),
        "striated": replace(
            cell,
            base_km=1.32,
            depth_km=2.72,
            center_km=-0.35,
            radius_km=1.86,
            tilt=0.09,
            rotation_rad_s=0.012,
            background=0.044,
            billows=0.32,
            sun_strength=0.61,
            texture=0.57,
            bands=1.54,
            band_spacing_km=0.58,
            anvil_km=2.8,
            shelf_km=2.12,
            sun_x=-0.39,
            sun_z=0.33,
            haze=0.4,
        ),
        "anvil": replace(
            cell,
            base_km=1.18,
            depth_km=2.68,
            center_km=-1.33,
            radius_km=1.46,
            tilt=0.36,
            shelf_km=2.48,
            anvil_km=4.9,
            flare_km=1.4,
            background=0.047,
            billows=1.02,
            sun_strength=0.52,
            sun_x=0.08,
            sun_z=0.26,
            rain=1.5,
        ),
    }
