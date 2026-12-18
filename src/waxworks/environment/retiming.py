"""Random-access retiming for growth and physical motion, independent of FPS."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class RateCurve:
    """Integrate smooth rate ramps against presentation time in seconds.

    Each pair gives a presentation second and a nonnegative rate in domain
    seconds per screen second. Equal rates hold speed. Two zero rates pause.
    Beyond the last key the final speed continues. Invalid keys raise ValueError.
    Construct separate curves for age, wind and dynamics as needed.

    >>> age = RateCurve(((0, 100), (2, 0), (4, 0)))
    >>> age.sample(2) == age.sample(3.5) == 100
    True
    """

    keys: tuple[tuple[float, float], ...]

    def __post_init__(self):
        if not isinstance(self.keys, tuple) or not self.keys:
            raise ValueError("Expected a nonempty immutable rate curve")
        previous = -1
        for key in self.keys:
            if (
                not isinstance(key, tuple)
                or len(key) != 2
                or any(
                    type(v) not in (int, float) or not isfinite(v) or v < 0 for v in key
                )
            ):
                raise ValueError("Expected finite nonnegative time and rate")
            if key[0] <= previous or (previous == -1 and key[0] != 0):
                raise ValueError("Rate keys must increase from zero")
            previous = key[0]

    def sample(self, seconds: float) -> float:
        """Return elapsed domain seconds, rejecting negative or nonfinite times.

        >>> RateCurve(((0, 0.5),)).sample(3)
        1.5
        """
        if not isfinite(seconds) or seconds < 0:
            raise ValueError("Expected finite nonnegative presentation seconds")
        elapsed = 0.0
        for (start, a), (end, b) in zip(self.keys, self.keys[1:]):
            span = end - start
            if seconds < end:
                u = (seconds - start) / span
                # Analytic integral of cubic smoothstep. No prior frame state.
                return elapsed + span * u * (a + (b - a) * u**2 * (1 - u / 2))
            elapsed += span * (a + b) / 2
        last, rate = self.keys[-1]
        return elapsed + (seconds - last) * rate
