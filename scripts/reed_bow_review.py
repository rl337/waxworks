"""Independent meridional ray reference for the primary bow, on a unit drop."""

import numpy as np


def primary_ray(impact, index):
    """Return entry, bounce and exit positions plus path directions."""
    impact = np.asarray(impact, dtype=float)
    if not np.all((impact >= 0) & (impact < 1)) or not 1 < index < 2:
        raise ValueError("Expected impact in [0,1) and water-like refractive index")

    def dot(a, b):
        return (a * b).sum(-1, keepdims=True)

    def transmit(ray, inward, ratio):
        tangential = ratio * (ray - dot(ray, inward) * inward)
        return tangential + np.sqrt(1 - dot(tangential, tangential)) * inward

    entry = np.stack((-np.sqrt(1 - impact**2), impact), axis=-1)
    inside = transmit(np.array([1, 0]), -entry, 1 / index)
    bounce = entry - 2 * dot(entry, inside) * inside
    reflected = inside - 2 * dot(inside, bounce) * bounce
    exit_point = bounce - 2 * dot(bounce, reflected) * reflected
    outgoing = transmit(reflected, exit_point, index)
    return (entry, bounce, exit_point), (inside, reflected, outgoing)


def ray_edges():
    """Angular maxima in degrees, measured from the antisolar axis."""
    b = np.linspace(0, 0.99999, 50001)
    edges = []
    for index in (1.331, 1.335, 1.341):
        _, (_, _, out) = primary_ray(b, index)
        edges.append(np.degrees(np.arctan2(abs(out[:, 1]), -out[:, 0])).max())
    return np.array(edges)
