"""Reproducible storm studies. Distances in km, time in seconds, angles in radians."""

import json
from dataclasses import asdict, dataclass, replace
from math import cos, isfinite, radians, sin, sqrt, tau
from typing import Annotated

from waxworks.models.detail import FullDetailObject
from waxworks.models.exhibition import Dependency, Exhibit


@Exhibit(gallery=False)
@dataclass(frozen=True)
class StormCell(FullDetailObject):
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
    mist_density: float = 1
    dust_density: float = 1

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
        if not 0.3 <= self.base_km <= 2.5 or self.base_km + self.depth_km > 15:
            raise ValueError("Storm outside study altitude range")
        if (
            not 3 <= self.distance_km <= 40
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
            "mist_density",
            "dust_density",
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


def condensation_height_km(temperature_c, dewpoint_c):
    """Estimate a surface parcel's lifting condensation level above ground."""
    if (
        not all(isfinite(x) for x in (temperature_c, dewpoint_c))
        or dewpoint_c > temperature_c
    ):
        raise ValueError("Expected finite temperature at or above dew point")
    return 0.125 * (temperature_c - dewpoint_c)


@Exhibit(gallery=False)
@dataclass(frozen=True)
class StormApproach:
    """Fixed-camera study. Seconds are atmospheric time, not playback time."""

    initial: Annotated[StormCell, Dependency("Initial storm state")] = StormCell(
        base_km=1.625,
        depth_km=8.6,
        distance_km=23,
        center_km=0.75,
        drift_m_s=-1.2,
        rise_m_s=9,
        rotation_rad_s=0.0018,
        radius_km=3.25,
        shelf_km=6.1,
        anvil_km=10.4,
        flare_km=2.1,
        tilt=0.66,
        bands=1.0,
        band_spacing_km=1.1,
        texture=1.3,
        billows=1.15,
        background=0,
        rain=1.16,
        rain_offset_km=1.65,
        sun_x=-0.415,
        sun_z=0.32,
        haze=0.75,
        sun_strength=0.65,
    )
    speed_m_s: float = 18

    def sample(self, seconds):
        if (
            not isfinite(seconds)
            or seconds < 0
            or not isfinite(self.speed_m_s)
            or self.speed_m_s <= 0
        ):
            raise ValueError("Invalid approach time or speed")
        return replace(
            self.initial,
            distance_km=self.initial.distance_km - 0.001 * self.speed_m_s * seconds,
        )

    def base_row(self, seconds):
        """Nominal base at the tower axis, in fractions of frame height."""
        cell = self.sample(seconds)
        return 0.72 - cell.base_km / (0.91125 * cell.distance_km)


@Exhibit(gallery=False)
@dataclass(frozen=True)
class SolarCycle:
    """Rotate the initial west-facing camera ray about Earth's polar axis."""

    latitude: float = 39.8

    def direction(self, cell, elapsed):
        """Unit vector in north, west, up coordinates at elapsed weather seconds."""
        lat = radians(self.latitude)
        a, b = cos(lat), sin(lat)
        x, z = cell.sun_x, cell.sun_z
        length = sqrt(1 + x * x + z * z)
        phase = tau * (elapsed % 86400) / 86400
        c, s = cos(phase), sin(phase)
        axial = a * x + b * z
        return (
            (x * c + b * s + a * axial * (1 - c)) / length,
            (c + (a * z - b * x) * s) / length,
            (z * c - a * s + b * axial * (1 - c)) / length,
        )

    def full_moon(self, cell, elapsed):
        """Idealised opposition over one day, with horizontal irradiance weight."""
        x, y, z = self.direction(cell, elapsed)
        return (-x, -y, -z), max(0.0, -z)

    def lighting(self, cell, elapsed):
        """Return projected evening light and a separate diffuse daylight weight."""
        x, y, z = self.direction(cell, elapsed)

        def smooth(v):
            u = max(0, min(1, v))
            return u * u * (3 - 2 * u)

        daylight = smooth((z + 0.22) / 0.46)
        beam = smooth(z / 0.16) * smooth(y / 0.5)
        return replace(
            cell,
            sun_x=max(-1, min(1, x / max(0.1, y))),
            sun_z=max(0.001, min(1, z / max(0.1, y))),
            sun_strength=cell.sun_strength * beam,
        ), daylight


@Exhibit(gallery=False)
@dataclass(frozen=True)
class StormOpening(FullDetailObject):
    """Wide shot in screen seconds, before the zoom into the wet hollow."""

    initial: Annotated[StormCell, Dependency("Initial storm state")] = StormApproach().initial
    duration: int = 38
    rate: int = 40
    solar: Annotated[SolarCycle, Dependency("Daylight cycle")] = SolarCycle()

    def sample(self, seconds):
        if not 0 <= seconds <= self.duration:
            raise ValueError("Outside opening shot")

        def ramp(a, b):
            u = min(1, max(0, (seconds - a) / (b - a)))
            return u * u * (3 - 2 * u)

        cover = ramp(1, 13) * (1 - ramp(29, 37))
        cell = replace(
            self.initial,
            distance_km=26 - 20 * ramp(0, 30),
            haze=self.initial.haze * cover,
        )
        return self.solar.lighting(cell, seconds * self.rate)[0]


@Exhibit(gallery=False)
@dataclass(frozen=True)
class LightningFlash(FullDetailObject):
    """A fixed source in camera-space km with an authored exposure envelope."""

    frame: int
    x: float
    y: float
    z: float
    grounded: bool
    gain: float = 1.0

    def strength(self, frame):
        envelope = (
            (0.22, 0.65, 1.0, 0.82, 0.56, 0.38, 0.27, 0.18, 0.1, 0.05, 0.02)
            if not self.grounded
            else (0.18, 1.0, 0.36, 0.16, 0.58, 0.24, 0.10, 0.04)
        )
        index = frame - self.frame
        return self.gain * envelope[index] if 0 <= index < len(envelope) else 0.0

    def thunder_frame(self, rate=40, fps=24):
        """Nearest presentation frame for the first sound at 343 m/s."""
        distance = (self.x**2 + self.y**2 + (0 if self.grounded else self.z**2)) ** 0.5
        return self.frame + round(distance * 1000 * fps / (343 * rate))


def opening_flashes():
    """Visible events selected for the 40x shot. Heights and distances in km."""
    # Frame, horizontal camera slope, height above ground, peak exposure.
    # The main tower lights first, followed by both flanks and the low base.
    cues = (
        (249, 0.17, 5.4, 0.28),
        (301, 0.04, 4.6, 0.32),
        (337, 0.2, 4.1, 0.51),
        (361, -0.58, 3.4, 0.29),
        (390, 0.36, 4.5, 0.41),
        (407, 0.10, 3.8, 0.34),
        (424, -0.57, 3.7, 0.47),
        (439, -0.12, 3.2, 0.32),
        (466, 0.57, 3.5, 0.25),
        (479, 0.28, 3.6, 0.48),
        (491, -0.25, 3.1, 0.29),
        (503, -0.55, 2.8, 0.24),
        (516, 0.12, 3.3, 0.39),
        (528, 0.45, 2.8, 0.32),
        (539, -0.34, 2.9, 0.42),
        (553, -0.08, 2.6, 0.23),
        (566, 0.51, 2.6, 0.36),
        (578, 0.27, 2.3, 0.26),
        (589, -0.43, 2.6, 0.44),
        (602, 0.12, 2.5, 0.31),
        (614, 0.37, 2.2, 0.24),
        (638, -0.37, 2.4, 0.30),
        (650, 0.42, 2.5, 0.38),
        (667, -0.03, 2.4, 0.27),
        (685, 0.56, 2.6, 0.34),
        (708, 0.31, 2.5, 0.21),
        (739, 0.48, 2.3, 0.22),
    )
    flashes = [
        LightningFlash(452, -2.8, 10.6, 1.64, True),
        LightningFlash(626, 0.92, 5.9, 1.64, True),
    ]
    for frame, slope, height, gain in cues:
        cell = StormOpening().sample(frame / 24)
        distance = cell.distance_km - min(2.8, cell.distance_km * 0.31)
        flashes.append(
            LightningFlash(frame, slope * distance, distance, height, False, gain)
        )
    return tuple(sorted(flashes, key=lambda event: event.frame))


OPENING_FLASHES = opening_flashes()
