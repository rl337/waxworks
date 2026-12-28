"""Illustrative contact constraints for the locked-camera soil comparison."""

import numpy as np


class Bonds:
    """Retain the settled separation of neighbours until enough local shear."""

    def __init__(self, mode, p, r):
        a, b = np.triu_indices(len(r), 1)
        gap = np.linalg.norm(p[a] - p[b], axis=1) - r[a] - r[b]
        if mode == "damp":
            # Sparse, weak links through the bed.
            keep = (gap < 0.018) & (np.random.default_rng(734).random(len(a)) < 0.48)
            self.strength, self.limit = 0.105, 0.085
        elif mode == "crust":
            # A denser skin only across the exposed layer.
            surface = p[:, 2] + r > -0.32
            keep = surface[a] & surface[b] & (gap < 0.125)
            self.strength, self.limit = 0.29, 0.115
        else:
            raise ValueError("Unknown soil treatment")
        self.a, self.b = a[keep], b[keep]
        self.rest = p[self.a] - p[self.b]
        self.active = np.ones(len(self.a), bool)
        degree = np.bincount(np.r_[self.a, self.b], minlength=len(r))
        self.weight = self.strength / np.maximum(degree[self.a], degree[self.b])

    def solve(self, p):
        delta = p[self.a] - p[self.b] - self.rest
        self.active &= (delta * delta).sum(1) < self.limit**2
        correction = delta * (self.active * self.weight)[:, None]
        np.add.at(p, self.a, -correction)
        np.add.at(p, self.b, correction)
