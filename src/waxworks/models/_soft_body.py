"""Internal CPU XPBD projections for deformable meshes.

Positions are metres, inverse masses kg⁻¹, time in seconds. A sweep updates
positions and constraint multipliers in place. Zero each multiplier once
per time step, then retain it across sweeps. Zero inverse mass pins a node.
Inputs are prevalidated indexed buffers. Functions also accept nested lists.
"""

from math import sqrt


def stretch(p, w, edges, target, compliance, lam, dt, tension):
    """Apply bilateral springs or tension-only membrane links (m/N)."""
    for i in range(len(edges)):
        a, b = edges[i]
        x = p[a][0] - p[b][0]
        y = p[a][1] - p[b][1]
        z = p[a][2] - p[b][2]
        length = sqrt(x * x + y * y + z * z)
        if length < 1e-14 or w[a] + w[b] == 0:
            continue
        alpha = compliance[i] / (dt * dt)
        delta = (target[i] - length - alpha * lam[i]) / (w[a] + w[b] + alpha)
        if tension:
            delta = min(delta, -lam[i])
        lam[i] += delta
        for j, v in enumerate((x, y, z)):
            correction = v * delta / length
            p[a][j] += w[a] * correction
            p[b][j] -= w[b] * correction


def preserve(p, w, cells, rest, compliance, lam, dt):
    """Constrain signed tetrahedral volumes in m³. Compliance is m⁵/N."""
    for i in range(len(cells)):
        a, b, c, d = cells[i]
        u = tuple3_sub(p, b, a)
        v = tuple3_sub(p, c, a)
        t = tuple3_sub(p, d, a)
        gb = cross_sixth(v, t)
        gc = cross_sixth(t, u)
        gd = cross_sixth(u, v)
        ga = (-gb[0] - gc[0] - gd[0], -gb[1] - gc[1] - gd[1], -gb[2] - gc[2] - gd[2])
        gradients = (ga, gb, gc, gd)
        volume = u[0] * gb[0] + u[1] * gb[1] + u[2] * gb[2]
        denom = 0.0
        for k in range(4):
            g = gradients[k]
            denom += w[cells[i][k]] * (g[0] ** 2 + g[1] ** 2 + g[2] ** 2)
        if denom == 0:
            continue
        alpha = compliance[i] / (dt * dt)
        delta = (rest[i] - volume - alpha * lam[i]) / (denom + alpha)
        lam[i] += delta
        for k in range(4):
            node = cells[i][k]
            for j in range(3):
                p[node][j] += w[node] * delta * gradients[k][j]


def tuple3_sub(p, b, a):
    return (p[b][0] - p[a][0], p[b][1] - p[a][1], p[b][2] - p[a][2])


def cross_sixth(a, b):
    return (
        (a[1] * b[2] - a[2] * b[1]) / 6,
        (a[2] * b[0] - a[0] * b[2]) / 6,
        (a[0] * b[1] - a[1] * b[0]) / 6,
    )


def contact(p, w, indices, weights, normals, gap, compliance, lam, dt):
    """Unilateral point/triangle contact. Weights are (1, -b0, -b1, -b2).

    Supply unit normals toward the point, separation in m, compliance in
    m/N. Frictionless corrections distribute reaction to the triangle.
    """
    for i in range(len(indices)):
        distance = 0.0
        denom = 0.0
        for k in range(4):
            node = indices[i][k]
            c = weights[i][k]
            denom += w[node] * c * c
            for j in range(3):
                distance += c * p[node][j] * normals[i][j]
        if denom == 0:
            continue
        alpha = compliance[i] / (dt * dt)
        delta = max(-lam[i], (gap[i] - distance - alpha * lam[i]) / (denom + alpha))
        lam[i] += delta
        for k in range(4):
            node = indices[i][k]
            for j in range(3):
                p[node][j] += delta * w[node] * weights[i][k] * normals[i][j]
