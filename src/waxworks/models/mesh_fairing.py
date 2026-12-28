"""Internal sparse cotangent FEM displacement solve; no dense matrix or caches."""


def _system(points, faces, free, time_step_m2, checkpoint):
    import numpy as np

    checkpoint()
    p = np.asarray(points, dtype=float)
    f = np.asarray(faces, dtype=int)
    tri = p[f]
    cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    double_area = np.linalg.norm(cross, axis=1)
    if not np.isfinite(double_area).all() or np.any(double_area <= 0):
        raise ValueError("Invalid fairing element area")
    count = len(p)
    mass = np.bincount(
        f.ravel(), weights=np.repeat(double_area / 6, 3), minlength=count
    )
    aa = []
    bb = []
    ww = []
    for i in range(3):
        checkpoint()
        u = tri[:, (i + 1) % 3] - tri[:, i]
        v = tri[:, (i + 2) % 3] - tri[:, i]
        cot = np.einsum("ij,ij->i", u, v) / double_area / 2
        aa.append(f[:, (i + 1) % 3])
        bb.append(f[:, (i + 2) % 3])
        ww.append(cot)
    aa = np.concatenate(aa)
    bb = np.concatenate(bb)
    ww = np.concatenate(ww)
    fixed = np.ones(count, dtype=bool)
    fixed[list(free)] = False
    diagonal = mass + time_step_m2 * (
        np.bincount(aa, weights=ww, minlength=count)
        + np.bincount(bb, weights=ww, minlength=count)
    )
    if not np.isfinite(diagonal).all() or np.any(mass <= 0) or np.any(diagonal <= 0):
        raise ValueError("Invalid fairing mass/preconditioner")

    def stiffness(x):
        difference = ww[:, None] * (x[aa] - x[bb])
        return np.column_stack(
            [
                np.bincount(aa, weights=difference[:, k], minlength=count)
                - np.bincount(bb, weights=difference[:, k], minlength=count)
                for k in range(x.shape[1])
            ]
        )

    def apply(x):
        result = mass[:, None] * x + time_step_m2 * stiffness(x)
        result[fixed] = 0
        return result

    rhs = -time_step_m2 * stiffness(p)
    rhs[fixed] = 0
    scale = float(np.ptp(p, axis=0).max())
    absolute_floor = scale**3 * 1e-25
    if not np.isfinite(absolute_floor) or absolute_floor <= 0:
        raise ValueError("Invalid fairing coordinate scale")
    return (
        apply,
        rhs,
        diagonal,
        dict(
            fixed=fixed,
            negative_element_weights=int((ww < 0).sum()),
            absolute_residual_floor=absolute_floor,
            matrix_edges=len(ww),
            mass=mass,
        ),
    )


def fairing_displacement(
    points,
    faces,
    free,
    *,
    time_step_m2,
    relative_tolerance,
    max_iterations,
    checkpoint,
    zero_strength=False,
):
    try:
        import numpy as np
    except ImportError as exc:
        raise ValueError(
            "Implicit fairing requires the installed local surface extra (NumPy)"
        ) from exc
    apply, rhs, diagonal, meta = _system(points, faces, free, time_step_m2, checkpoint)
    delta = np.zeros_like(rhs)
    initial = np.linalg.norm(rhs, axis=0)
    floor = meta["absolute_residual_floor"]
    thresholds = relative_tolerance * initial + floor
    if zero_strength or time_step_m2 == 0 or not len(free):
        return delta.tolist(), dict(
            iterations=0,
            independently_recomputed=not zero_strength,
            skipped_zero_strength=zero_strength,
            identity=True,
            negative_element_weights=meta["negative_element_weights"],
            absolute_residual_norms=initial.tolist() if zero_strength else [0, 0, 0],
            rhs_norms=initial.tolist(),
            residual_thresholds=thresholds.tolist(),
            raw_proposal_only=True,
        )
    r = rhs.copy()
    z = r / diagonal[:, None]
    p = z.copy()
    rz = np.einsum("ij,ij->j", r, z)
    active = initial > thresholds
    iterations = 0
    for iteration in range(max_iterations):
        if not active.any():
            break
        if iteration % 8 == 0:
            checkpoint()
        q = apply(p)
        pq = np.einsum("ij,ij->j", p, q)
        if not np.isfinite(pq).all() or np.any(pq[active] <= 0):
            raise ValueError("Fairing system lost positive definiteness")
        alpha = np.zeros(3)
        alpha[active] = rz[active] / pq[active]
        delta += p * alpha
        r -= q * alpha
        iterations = iteration + 1
        residual = np.linalg.norm(r, axis=0)
        active = residual > 0.1 * thresholds
        if not active.any():
            break
        z = r / diagonal[:, None]
        next_rz = np.einsum("ij,ij->j", r, z)
        beta = np.zeros(3)
        beta[active] = next_rz[active] / rz[active]
        p = z + p * beta
        p[:, ~active] = 0
        p[meta["fixed"]] = 0
        rz = next_rz
    checkpoint()
    actual = rhs - apply(delta)
    norms = np.linalg.norm(actual, axis=0)
    if np.any(norms > thresholds) or not np.isfinite(delta).all():
        raise ValueError(
            "Fairing solver did not converge to independently checked residual"
        )
    delta[meta["fixed"]] = 0
    return delta.tolist(), dict(
        iterations=iterations,
        independently_recomputed=True,
        negative_element_weights=meta["negative_element_weights"],
        absolute_residual_norms=norms.tolist(),
        rhs_norms=initial.tolist(),
        residual_thresholds=thresholds.tolist(),
        raw_proposal_only=True,
        matrix_edges=meta["matrix_edges"],
        identity=False,
    )
