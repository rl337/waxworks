"""Seekable, metre/second weather state shared by future environment consumers."""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

from waxworks.production.checkpoints import digest


@dataclass(frozen=True)
class WeatherKey:
    """A key in seconds: world XYZ wind m/s, rain mm/hour, cloud fraction 0..1."""

    seconds: float
    wind: tuple[float, float, float]
    rain_mm_hour: float
    cloud: float

    def __post_init__(self):
        if not isinstance(self.wind, tuple) or len(self.wind) != 3 or not all(math.isfinite(x) for x in
                                         (self.seconds, *self.wind, self.rain_mm_hour, self.cloud)):
            raise ValueError('Weather values must be finite; wind must have three components')
        if self.seconds < 0 or self.rain_mm_hour < 0 or not 0 <= self.cloud <= 1:
            raise ValueError('Invalid weather time, rain or cloud fraction')


@dataclass(frozen=True)
class WeatherState:
    """Sampled wind, rain, clouds and integrated rainfall since timeline origin."""

    wind: tuple[float, float, float]
    rain_mm_hour: float
    cloud: float
    accumulated_rain_mm: float


@dataclass(frozen=True)
class WeatherTimeline:
    """Immutable, random-access weather; Z up, +X right, +Y forward in world space.

    Piecewise-linear controls and analytic rainfall integration avoid dependence
    on frame order, render FPS or resume point. A seeded smooth spatial gust
    modulates wind strength without reversing its authored direction. This is an
    art-directed field, not a fluid solver. Surface absorption/drainage is not yet
    modelled; accumulated rainfall is an input to that future material response.
    """

    keys: tuple[WeatherKey, ...]
    seed: int = 0
    gust_fraction: float = .25
    patch_metres: float = 3.0
    gust_seconds: float = 2.0

    def __post_init__(self):
        if not isinstance(self.keys, tuple) or not self.keys or self.keys[0].seconds != 0:
            raise ValueError('Timeline must begin at zero')
        if any(b.seconds <= a.seconds for a, b in zip(self.keys, self.keys[1:])):
            raise ValueError('Weather keys must be strictly ordered')
        if type(self.seed) is not int or not all(math.isfinite(x) for x in
                                               (self.gust_fraction, self.patch_metres, self.gust_seconds)):
            raise ValueError('Invalid weather seed or gust settings')
        if not 0 <= self.gust_fraction < 1 or self.patch_metres <= 0 or self.gust_seconds <= 0:
            raise ValueError('Invalid gust amplitude or scale')

    @property
    def fingerprint(self) -> str:
        """Versioned dependency key for environment-sensitive caches."""
        return digest({'weather_schema': 1, **asdict(self)})

    def sample(self, seconds: float, position: tuple[float, float, float] = (0, 0, 0)) -> WeatherState:
        """Evaluate at arbitrary nonnegative time and world position without mutation."""
        if len(position) != 3 or not all(math.isfinite(x) for x in (seconds, *position)) or seconds < 0:
            raise ValueError('Expected finite nonnegative time and world XYZ position')
        rain_total = 0.
        current = self.keys[-1]
        wind, rain, cloud = current.wind, current.rain_mm_hour, current.cloud
        for a, b in zip(self.keys, self.keys[1:]):
            span = b.seconds - a.seconds
            elapsed = min(span, max(0., seconds - a.seconds))
            slope = (b.rain_mm_hour - a.rain_mm_hour) / span
            rain_total += (a.rain_mm_hour * elapsed + .5 * slope * elapsed**2) / 3600
            if a.seconds <= seconds < b.seconds:
                u = elapsed / span
                wind = tuple(x + (y - x) * u for x, y in zip(a.wind, b.wind))
                rain = a.rain_mm_hour + slope * elapsed
                cloud = a.cloud + (b.cloud - a.cloud) * u
        rain_total += max(0., seconds - current.seconds) * current.rain_mm_hour / 3600
        phase = (self.seed % 104729) * .61803398875
        x, y, z = (v / self.patch_metres for v in position)
        t = seconds / self.gust_seconds
        gust = 1 + self.gust_fraction * (math.sin(t + x + .7*y + .3*z + phase)
                                       + .5*math.sin(1.73*t - .4*x + y + phase*2)) / 1.5
        return WeatherState(tuple(v * gust for v in wind), rain, cloud, rain_total)
