"""Physical invariants for the geometry-independent optical material."""
import math

import pytest

from waxworks.rendering.dielectric import DielectricMaterial


@pytest.mark.parametrize("sigma", [(0., 0., 0.), (.5, .2, .1), (18., 75., 210.), (850., 180., 1100.)])
def test_absorption_composes_across_separated_glass_walls(sigma):
    material = DielectricMaterial(absorption_per_m=sigma)
    first = material.transmittance(.002)
    second = material.transmittance(.003)
    assert tuple(a*b for a, b in zip(first, second)) == pytest.approx(material.transmittance(.005))
    assert material.ior == 1.52


@pytest.mark.parametrize("ior,sigma", [(0, (0, 0, 0)), (math.nan, (0, 0, 0)), (1.52, (-1, 0, 0)), (1.52, (math.inf, 0, 0))])
def test_invalid_medium_rejected(ior, sigma):
    with pytest.raises(ValueError):
        DielectricMaterial(ior, sigma)


def test_green_retains_green_and_darkens_with_distance():
    material = DielectricMaterial(1.52, (850., 180., 1100.))
    thin, thick = material.transmittance(.004), material.transmittance(.020)
    assert thin[1] > thin[0] > thin[2]
    assert all(b < a for a, b in zip(thin, thick))
