"""Deterministic artistic weathering in object space. Time is in years."""

import math
from dataclasses import dataclass, replace
from random import Random
from typing import Annotated

from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.models.base import MeshObject, validate_segments
from waxworks.models.detail import AdaptableDetailObject, DetailLevel, DetailProfile
from waxworks.models.exhibition import Control, Dependency, Exhibit


@dataclass(frozen=True)
class BottleStudy:
    """Optional ageing study. This is an artistic response, not a service-life prediction.

    >>> from waxworks.models.containers.weathering import BottleStudy
    >>> BottleStudy(age_years=10.0, exposure=0.0).wear
    0.0
    """

    age_years: Annotated[
        float, Control("Age", (0.0, 2.0, 5.0, 10.0, 20.0), "years", True)
    ] = 0.0
    exposure: Annotated[float, Control("Exposure", (0.0, 0.5, 1.0), "fraction")] = 1.0
    seed: Annotated[int, Control("Specimen", (17, 43))] = 17
    detail: Annotated[str, Control("Detail", ("full", "macro"))] = "full"

    def __post_init__(self):
        for value in (self.age_years, self.exposure):
            if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
                raise ValueError("Expected finite nonnegative age and exposure")
        if (
            self.exposure > 1
            or type(self.seed) is not int
            or self.detail not in ("full", "macro")
        ):
            raise ValueError(
                "Expected exposure up to 1, integer seed and full or macro detail"
            )

    @property
    def wear(self):
        """Return a saturating wear fraction, independent of mesh resolution."""
        return min(1.0, self.age_years * self.exposure / 20)

    def evaluate(self, bottle):
        """Evaluate a new snapshot without changing the source model."""
        return WeatheredBottle(bottle, self)


@Exhibit(gallery=False)
@dataclass(frozen=True)
class PaperLabel(MeshObject):
    """A wrapped paper sheet with a persistent edge and crack pattern."""

    bottle: Annotated[MeshObject, Dependency("Underlying container geometry")]
    study: Annotated[BottleStudy, Dependency("Bound ageing parameters")]

    def cells(self):
        """Yield retained cells in a fixed 48 by 36 paper grid in row order."""
        rng = Random(self.study.seed)
        wear = self.study.wear
        for y in range(36):
            for x in range(48):
                edge = min(x, 47 - x, y, 35 - y)
                crack = abs(x - 14 - 3 * math.sin(y * 0.36 + self.study.seed)) < 0.7
                threshold = (
                    0.02
                    + 0.28 * rng.random()
                    + 0.45 * min(1, edge / 9)
                    + 0.25
                    * (0.5 + 0.5 * math.sin(x * 0.48 + y * 0.31 + self.study.seed))
                )
                if wear < threshold * (0.32 if crack else 1):
                    yield x, y

    def mesh(self, segments=64):
        """Return an outward-facing curved sheet in metres, or no mesh after loss."""
        validate_segments(segments)
        paper = Mesh("paper_label", "label_paper")
        indices = {}

        def vertex(x, y):
            if (x, y) not in indices:
                angle = (x / 48 - 0.5) * 2.34
                z = 0.115 + 0.325 * y / 36
                b = self.bottle
                lift = (
                    0.003
                    * self.study.wear
                    * max(0, 1 - min(x, 48 - x, y, 36 - y) / 5) ** 2
                )
                radius = b.radius_at(z) + 0.00016 + lift
                indices[x, y] = len(paper.vertices)
                paper.vertices.append(
                    (
                        radius * math.sin(angle),
                        -radius * math.cos(angle),
                        z * b.height_m,
                    )
                )
            return indices[x, y]

        for x, y in self.cells():
            a, b, c, d = (
                vertex(x, y),
                vertex(x + 1, y),
                vertex(x + 1, y + 1),
                vertex(x, y + 1),
            )
            paper.triangles.extend(((a, b, c), (a, c, d)))
        return [paper] if paper.triangles else []


@Exhibit(gallery=False)
@dataclass(frozen=True)
class WeatheredBottle(MeshObject, AdaptableDetailObject):
    """A bottle snapshot with a detachable paper component and glass wear."""

    bottle: Annotated[MeshObject, Dependency("Underlying container geometry")]
    study: Annotated[BottleStudy, Dependency("Bound ageing parameters")]
    detail_profile = DetailProfile(((0, DetailLevel.FULL), (240, DetailLevel.MACRO)))

    @property
    def label(self):
        """Return the owned paper component at this age."""
        return PaperLabel(self.bottle, self.study)

    @property
    def roughness(self):
        """Approximate glass roughness for the inspection material."""
        return 0.08 + 0.57 * self.study.wear

    def pits(self):
        """Yield persistent engraved marks as angle, height fraction and depth in metres."""
        rng = Random(self.study.seed + 107)
        for _ in range(240):
            angle = rng.uniform(-math.pi, math.pi)
            z = rng.uniform(0.055, 0.46)
            depth = self.study.wear - rng.random()
            if depth > 0:
                yield angle, z, min(0.00048, self.bottle.wall_m * 0.25) * depth

    def mesh(self, segments=64):
        """Build a fresh shell and paper. Macro resolves pits on the outside only."""
        validate_segments(segments)
        source = self.bottle
        macro = self.study.detail == "macro"
        if macro:
            segments = max(128, segments)
            rings = dict(source.profile)
            for _, z, _ in self.pits():
                rings[z] = source.radius_at(z) * 2 / source.diameter_m
            source = replace(source, profile=tuple(sorted(rings.items())))
        parts = source.mesh(segments)
        if macro and source.radial_profile is None:
            outer = parts[0].vertices
            indices = {z: i for i, (z, _) in enumerate(source.profile)}
            for angle, z, depth in self.pits():
                index = (
                    1
                    + indices[z] * segments
                    + round(angle * segments / math.tau) % segments
                )
                x, y, h = outer[index]
                scale = 1 - depth / math.hypot(x, y)
                outer[index] = (x * scale, y * scale, h)
        return parts + self.label.mesh(segments)
