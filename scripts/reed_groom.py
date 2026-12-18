"""A single contact stroke on the lead worker, in body-local mm."""

from dataclasses import replace

import numpy as np

from waxworks.environment.bumblebee import leg


def stroke(bee, pose, t, loose_pollen):
    """Return the posed worker and an optional (aggregate index, centre)."""
    if t < 7.5:
        return pose, None
    p = bee.instance.parameters
    scale = p["length_m"] * 1000 / 16
    pile = next(part for part in bee.body if part.name == "thorax/pile")
    grains = loose_pollen(pile.triangles * scale, 291).reshape(-1, 24, 3).mean(1)
    index = np.linalg.norm(grains - scale * np.array([0.6, 2.8, 3.8]), axis=1).argmin()
    source = grains[index]

    def surface(pair, name):
        for part in leg(pair, 1, pose, p):
            if part.name == name:
                return part.triangles.reshape(-1, 3) * scale

    load = surface(2, "hind1/pollen")
    if load is None:
        return pose, None
    # Outermost vertex at handoff on the 17 by 32 basket surface.
    # Keep its topology index when the hind tibia rotates in flight.
    rim = load[2156]
    if t >= 8.75:
        return pose, (index, rim)
    if pose.feet is None:
        return pose, None

    def ease(start, end):
        u = np.clip((t - start) / (end - start), 0, 1)
        return u * u * (3 - 2 * u)

    # The tarsus translates rigidly with its toe. Match the inward vertex.
    brush = surface(1, "middle1/tarsus0")
    point = brush[brush[:, 1].argmin()]
    u = ease(7.875, 8.375)
    target = (1 - u) * source + u * rim
    target[1] += 0.42 * np.sin(np.pi * u)
    weight = ease(7.5, 7.875) * (1 - ease(8.375, 8.75))
    feet = list(pose.feet)
    feet[4] = tuple(np.asarray(feet[4]) + weight * (target - point) / 1000)
    return replace(pose, feet=tuple(feet)), (index, target) if t >= 7.875 else None
