"""One internal numerical comparison envelope; never extra correction capacity."""


def motion_cap_roundoff(cap_m):
    """Return the existing relative/absolute metre envelope for motion checks."""
    return cap_m * 1e-12 + 1e-15
