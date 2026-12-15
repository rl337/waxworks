"""Weathered clay and rigid seed coat contacts. Distances in mm, time in seconds."""

import numpy as np

from waxworks.environment.grassland import field


def smooth(x):
    u = np.clip(x, 0, 1)
    return u * u * (3 - 2 * u)


def seams(x, y, scale):
    """Distance to warped Voronoi boundaries, with irregular cell centres."""
    u = (
        x / scale
        + 0.36
        + 0.08 * np.sin(y * 6 / scale)
        + 0.025 * np.sin(x * 23 / scale + y * 16 / scale)
    )
    v = (
        y / scale
        + 0.41
        + 0.07 * np.sin(x * 7 / scale)
        + 0.018 * np.sin(y * 28 / scale - x * 13 / scale)
    )
    i, j = np.floor(u), np.floor(v)
    first = second = np.full_like(u, 8.0)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            phase = (i + a) * 19.73 + (j + b) * 47.52
            d = (u - i - a - 0.48 - 0.29 * np.sin(phase)) ** 2 + (
                v - j - b - 0.45 - 0.31 * np.sin(phase * 2.32)
            ) ** 2
            second = np.minimum(second, np.maximum(first, d))
            first = np.minimum(first, d)
    return np.sqrt(second) - np.sqrt(first)


def weather(x, y, z, pitch):
    """Inputs in mm. Soften subpixel fissures and keep their dark interiors."""
    r = np.hypot(x, y)
    shade = np.ones_like(x)
    for scale, width, depth in [(32, 1.05, 1.2), (188, 3.8, 4.6)]:
        pick = (r < scale * 18) & (r > scale * 0.093)
        d = seams(x[pick], y[pick], scale) * scale
        w = width * (0.92 + 0.26 * np.sin((x[pick] + y[pick]) * 11 / scale))
        blur = np.maximum(w, pitch[pick] * 1.2)
        fade = smooth((r[pick] / scale - 0.093) * 7) * smooth(
            (18 - r[pick] / scale) / 8
        )
        line = fade * (1 - smooth(d / blur)) * w / blur
        z[pick] -= depth * line
        shade[pick] *= 1 - 0.82 * line
    # Rain-washed fines fill the bottom of the fork around the seed.
    inner = r < 6.0
    a, b = x[inner], y[inner]
    u = a + 0.29 - 0.17 * (b + 0.11) + 0.051 * np.sin(8 * b)
    v = b + 0.11 + 0.072 * np.sin(6 * a)
    rough = 0.027 * field(a, b, 0.14, 32) + 0.042 * field(a, b, 0.43, 58)
    q = np.hypot(u, 0.81 * v)
    bank = 0.098 - 0.364 * np.exp(-2.6 * q * q) + rough
    bank += 0.148 * np.exp(
        -(((b + 0.58 + 0.08 * np.sin(5 * a)) / 0.24) ** 2) - ((a + 0.36) / 0.56) ** 2
    )
    blend = 1 - smooth(
        (np.hypot(0.92 * u, 0.68 * v) - 1.32 + 0.13 * np.sin(6 * a + 4 * b)) / 1.65
    )
    z[inner] += (bank - z[inner]) * blend
    shade[inner] *= 1 - 0.34 * np.exp(-2 * q * q)
    return shade, smooth((r - 123) / 170)


class Bed:
    """Piecewise planar terrain plus a fine local height map of mineral grains."""

    def __init__(self, grid):
        self.axis = grid[len(grid) // 2, :, 0].astype(float)
        self.z = grid[:, :, 2].astype(float)
        self.surface = None

    def floor(self, xy):
        x, y = xy.T
        i, j = np.clip(np.searchsorted(self.axis, xy) - 1, 0, len(self.axis) - 2).T
        u = (x - self.axis[i]) / (self.axis[i + 1] - self.axis[i])
        v = (y - self.axis[j]) / (self.axis[j + 1] - self.axis[j])
        f = np.maximum(u + v - 1, 0)
        return (
            (1 - u - v + f) * self.z[j, i]
            + (u - f) * self.z[j, i + 1]
            + (v - f) * self.z[j + 1, i]
            + f * self.z[j + 1, i + 1]
        )

    def grains(self, triangles):
        from grassland_layout import raster

        self.surface = np.full((800, 800), -10.0)
        raster(self.surface, triangles.reshape(-1, 3, 3), 0.01)

    def height(self, xy):
        z = self.floor(xy)
        if self.surface is not None:
            i, j = np.rint(400 + xy * [100, -100]).astype(int).T
            inside = (i >= 0) & (i < 800) & (j >= 0) & (j < 800)
            z[inside] = np.maximum(z[inside], self.surface[j[inside], i[inside]])
        return z


def rotate(w):
    angle = np.linalg.norm(w)
    x, y, z = w / max(1e-15, angle)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * k + (1 - np.cos(angle)) * (k @ k)


class Shell:
    """Unit mass thin shell with low restitution and Coulomb friction on wet grit."""

    dt = 0.00032

    def __init__(self, tri, sign, bed):
        points = np.unique(tri.reshape(-1, 3), axis=0)
        pos = points.mean(0)
        self.local = tri - pos
        points -= pos
        covariance = points.T @ points / len(points)
        inv = np.linalg.inv(np.trace(covariance) * np.eye(3) - covariance)
        # Slip off opposite cotyledons before gravity dominates.
        vel = np.array([-5.0, sign * 21.0, -3.0])
        spin = np.array([-sign * 39.0, 12.0, sign * 6.0])
        rot = np.eye(3)
        self.states = [(pos, rot)]
        for _ in range(1250):
            vel[2] -= 9810 * self.dt
            pos = pos + vel * self.dt
            rot = rotate(spin * self.dt) @ rot
            world = points @ rot.T + pos
            gaps = world[:, 2] - bed.height(world[:, :2])
            k = gaps.argmin()
            if gaps[k] < 0:
                pos[2] -= gaps[k]
                arm = world[k] - pos
                inertia = rot @ inv @ rot.T
                speed = vel + np.cross(spin, arm)
                if speed[2] < 0:
                    normal = np.array([0.0, 0.0, 1.0])
                    lever = np.cross(arm, normal)
                    impulse = -1.09 * speed[2] / (1 + lever @ inertia @ lever)
                    tangent = speed.copy()
                    tangent[2] = 0
                    force = normal * impulse - tangent * min(
                        0.32, 0.64 * impulse / max(np.linalg.norm(tangent), 1e-9)
                    )
                    vel += force
                    spin += inertia @ np.cross(arm, force)
                spin *= 0.94
                vel *= 0.96
            self.states.append((pos, rot))
            # Sleep when no part has travelled a grain radius in ten ms.
            if len(self.states) > 32 and gaps[k] <= 0:
                previous, orientation = self.states[-32]
                change = (
                    np.linalg.norm(pos - previous)
                    + np.linalg.norm(rot - orientation) * 0.8
                )
                if change < 0.018:
                    break
        else:
            raise RuntimeError("Seed coat did not settle")
        world = points @ rot.T + pos
        self.clearance = np.min(world[:, 2] - bed.height(world[:, :2]))

    def sample(self, seconds):
        s = np.clip(seconds / self.dt, 0, len(self.states) - 1)
        i = min(int(s), len(self.states) - 2)
        a, r = self.states[i]
        b, q = self.states[i + 1]
        u = s - i
        return self.local @ ((1 - u) * r + u * q).T + a + u * (b - a)
