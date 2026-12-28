"""Pimpernel pollen in linear RGB and millimetres, shared with the visitor."""

DRY_RGB = (1.0, 0.61, 0.059)
RADIUS_MM = (0.0105, 0.0125)


def basket_fraction(fill, balance, sign):
    """Redistribute paired fill without exceeding either basket's capacity."""
    return fill + sign * balance * min(fill, 1 - fill)
