"""Geometry-independent smooth dielectric parameters, in metres and linear RGB.

This contract is consumed by the local optical study and scene tracer. It does
not add support to the existing inspection Metal backend. Roughness, dispersion
and participating-volume scattering are not implemented by this contract.
"""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class DielectricMaterial:
    """A transparent medium, independent of bottle shape or renderer.

    Args:
        ior: Positive finite refractive index relative to vacuum.
        absorption_per_m: Three nonnegative finite Beer–Lambert coefficients.

    Raises:
        ValueError: If coefficients or index are outside their valid domain.

    >>> from waxworks.rendering.dielectric import DielectricMaterial
    >>> material = DielectricMaterial(1.52, (850., 180., 1100.))
    >>> tuple(round(v, 3) for v in material.transmittance(.004))
    (0.033, 0.487, 0.012)
    >>> material.transmittance(0)
    (1.0, 1.0, 1.0)
    """

    ior: float = 1.52
    absorption_per_m: tuple[float, float, float] = (.5, .2, .1)

    def __post_init__(self) -> None:
        if not math.isfinite(self.ior) or self.ior <= 0:
            raise ValueError("ior must be finite and positive")
        if len(self.absorption_per_m) != 3 or any(
            not math.isfinite(v) or v < 0 for v in self.absorption_per_m
        ):
            raise ValueError("absorption requires three finite nonnegative coefficients")

    def transmittance(self, distance_m: float) -> tuple[float, float, float]:
        """Return linear RGB transmission across a nonnegative finite path.

        Raises ValueError for a negative or nonfinite distance. No side effects.
        """
        if not math.isfinite(distance_m) or distance_m < 0:
            raise ValueError("distance must be finite and nonnegative")
        return tuple(math.exp(-v * distance_m) for v in self.absorption_per_m)


# Shared shader equations; geometry traversal is supplied by each renderer.
DIELECTRIC_GLSL = """
float dielectricFresnel(float ci,float a,float b){
 float eta=a/b,ct2=1.-eta*eta*(1.-ci*ci);
 if(ct2<=0.)return 1.;
 float ct=sqrt(ct2),rs=(a*ci-b*ct)/(a*ci+b*ct),rp=(b*ci-a*ct)/(b*ci+a*ct);
 return .5*(rs*rs+rp*rp);
}
vec3 dielectricTransmission(vec3 sigma,float metres){return exp(-sigma*metres);}
"""

# Artist-authored RGB presets, not measured spectral glass data.
CLEAR_GLASS = DielectricMaterial()
AMBER_GLASS = DielectricMaterial(1.52, (18., 75., 210.))
GREEN_GLASS = DielectricMaterial(1.52, (850., 180., 1100.))
WATER = DielectricMaterial(1.333, (.15, .035, .015))
