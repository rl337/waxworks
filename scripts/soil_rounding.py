"""Shared-edge Loop stencils for batches of closed soil particles."""

from functools import lru_cache

import numpy as np


@lru_cache(maxsize=8)
def stencil(topology, levels):
    """Compose a linear map from cage vertices to shared refined vertices."""
    faces = np.asarray(topology)
    weights = np.eye(faces.max() + 1)
    for _ in range(levels):
        neighbors = [set() for _ in weights]
        edges = {}
        for face in faces:
            for a, b, c in (face, face[[1, 2, 0]], face[[2, 0, 1]]):
                neighbors[a].add(b)
                neighbors[b].add(a)
                edges.setdefault(tuple(sorted((a, b))), []).append(c)
        output = []
        for i, adjacent in enumerate(neighbors):
            n = len(adjacent)
            beta = (5 / 8 - (3 / 8 + np.cos(2 * np.pi / n) / 4) ** 2) / n
            output.append(
                (1 - n * beta) * weights[i] + beta * weights[sorted(adjacent)].sum(0)
            )
        mid = {}
        for (a, b), opposite in edges.items():
            if len(opposite) != 2:
                raise ValueError("Expected a closed particle cage")
            mid[a, b] = mid[b, a] = len(output)
            output.append(
                (3 * (weights[a] + weights[b]) + weights[opposite].sum(0)) / 8
            )
        children = []
        for a, b, c in faces:
            x, y, z = mid[a, b], mid[b, c], mid[c, a]
            children.extend([(a, x, z), (b, y, x), (c, z, y), (x, y, z)])
        weights = np.asarray(output)
        faces = np.asarray(children)
    return weights, faces


def rounded(batch, levels):
    """Round identically indexed cages, compensating for subdivision shrinkage."""
    flat = batch.reshape(len(batch), -1, 3)
    _, indices, faces = np.unique(
        flat[0], axis=0, return_index=True, return_inverse=True
    )
    topology = tuple(map(tuple, faces.reshape(-1, 3)))
    weights, faces = stencil(topology, levels)
    cage = flat[:, indices]
    center = cage.mean(axis=1, keepdims=True)
    local = cage - center
    smooth = weights @ local

    def rms(points):
        return np.sqrt((points**2).sum(2).mean(1))[:, None, None]

    # Match the approximate envelope of the old faceted clods.
    smooth *= (0.9 if len(indices) > 4 else 0.72) * rms(local) / rms(smooth)
    if len(indices) > 4:
        # Keep an uneven, weathered outline. Use cage-relative coordinates
        # so the same lobes stay on the clod throughout the simulation.
        direction = smooth / rms(smooth)
        x, y, z = direction.transpose(2, 0, 1)
        phase = local[:, 0, :1] / rms(local)[:, 0, :]
        ripple = np.sin(3.8 * x + phase) * np.sin(4.5 * y - 2 * z) + 0.55 * np.sin(
            5 * z + 2 * y + phase
        )
        smooth *= 1 + 0.073 * ripple[:, :, None]
    triangles = smooth[:, faces]
    normal = np.cross(
        triangles[:, :, 1] - triangles[:, :, 0], triangles[:, :, 2] - triangles[:, :, 0]
    )
    normal *= np.where((normal * triangles[:, :, 0]).sum(2, keepdims=True) < 0, -1, 1)
    shared = np.zeros_like(smooth)
    for i, face in enumerate(faces):
        shared[:, face] += normal[:, i, None, :]
    shared /= np.maximum(np.linalg.norm(shared, axis=2, keepdims=True), 1e-18)
    return (triangles + center[:, None]).astype("<f4"), np.rint(
        shared[:, faces] * 127
    ).astype("i1")


def refine(centres, offsets):
    """Choose detail once per take so camera motion never switches meshes."""
    near = (np.abs(centres[:, 0]) < 6) & (np.abs(centres[:, 1]) < 3.5)
    groups = []
    for selected, level in ((near, 2), (~near, 1)):
        ids = np.flatnonzero(selected)
        if not len(ids):
            continue
        for start in (0, 20):
            batch = (
                offsets[ids, :20]
                if start == 0
                else offsets[ids, 20:].reshape(-1, 4, 3, 3)
            )
            tri, norm = rounded(batch, level)
            parent = ids[:, None] * offsets.shape[1] + np.arange(
                start, 20 if start == 0 else offsets.shape[1]
            )
            groups.append(
                (
                    tri.reshape(-1, 3, 3),
                    norm.reshape(-1, 3, 3),
                    np.repeat(parent, 4**level),
                )
            )
    return tuple(np.concatenate(v) for v in zip(*groups))
