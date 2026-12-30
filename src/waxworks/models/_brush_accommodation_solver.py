"""Internal bounded optional-SciPy adapter for the main accommodation geometry.

There is one initial point and one correction allowance. Failed requests do not
trigger pressure reduction, support expansion or another optimizer formulation.
"""

from time import perf_counter

import numpy as np


def accommodate_the_requested_target(problem, *, seconds=120, iterations=200):
    """Try one captured problem with caller-provisioned SciPy SLSQP.

    Return candidate XYZ metres and a receipt; only ``passed`` reflects the
    independently checked constraints. A failed attempt leaves the request
    unaccepted and proves no impossibility. ``seconds`` bounds callback-observed
    wall time; ``iterations`` bounds outer iterations. No files or mesh mutation.
    Missing optional SciPy raises ValueError; no installation is attempted.
    """
    try:
        from scipy.optimize import minimize
    except ImportError as exc:
        raise ValueError(
            "Experimental accommodation requires caller-provisioned local SciPy"
        ) from exc
    start = perf_counter()
    zero = np.zeros(problem.dimension)
    values = problem.evaluate(zero)
    face = (problem.lookup[problem.faces] >= 0).any(1)
    turn = face[problem.pairs].any(1)
    response = np.repeat(np.any(problem.weights[:, problem.free] != 0, axis=1), 3)
    dependent = np.r_[
        face,
        face,
        turn,
        np.ones(len(problem.free), bool),
        problem.lookup >= 0,
        response,
        response,
    ]
    if np.any(values[~dependent] < -1e-7):
        return problem.requested.copy(), dict(
            passed=False,
            status="Fixed context violates policy outside accommodation freedom",
            seconds=perf_counter() - start,
            assessment=problem.assess(zero),
            iterations=0,
        )
    if values.min(initial=0) >= -1e-7:
        return problem.requested.copy(), dict(
            passed=True,
            status="direct-proposal-feasible",
            assessment=problem.assess(zero),
            seconds=perf_counter() - start,
            iterations=0,
            pressure_scale=1.0,
            starts=1,
        )
    history = []

    def checkpoint(z):
        if perf_counter() - start > seconds:
            raise TimeoutError("Accommodation solve budget")
        history.append(
            dict(
                objective=problem.objective(z),
                minimum_constraint=float(problem.evaluate(z).min()),
            )
        )

    try:
        result = minimize(
            problem.objective,
            zero,
            jac=problem.objective_gradient,
            method="SLSQP",
            bounds=[(-1.0, 1.0)] * problem.dimension,
            constraints=[
                dict(
                    type="ineq",
                    fun=lambda z: problem.evaluate(z)[dependent],
                    jac=lambda z: problem.evaluate(z, jacobian=True)[1][dependent],
                )
            ],
            callback=checkpoint,
            options=dict(ftol=1e-10, maxiter=iterations),
        )
        assessment = problem.assess(result.x)
        positions = problem.positions(result.x)
        receipt = dict(
            passed=assessment["feasible"],
            status="feasible-witness"
            if assessment["feasible"]
            else "no-feasible-witness-found",
            assessment=assessment,
            solver_success=bool(result.success),
            solver_message=result.message,
            iterations=int(result.nit),
            seconds=perf_counter() - start,
            history=history,
            variables=problem.dimension,
            all_constraints=len(values),
            variable_constraints=int(dependent.sum()),
            pressure_scale=1.0,
            starts=1,
            global_optimality_claim=False,
        )
        return positions, receipt
    except (ValueError, TimeoutError) as exc:
        return problem.requested.copy(), dict(
            passed=False,
            status="bounded-attempt-stopped",
            error=str(exc),
            seconds=perf_counter() - start,
            history=history,
            pressure_scale=1.0,
            starts=1,
            global_optimality_claim=False,
        )


def extract_complete_correction_halo(vertices, requested, faces, domain):
    """Extract corrected faces and all incident-edge context from supplied data.

    Inputs are indexed triangle arrays and a frozen correction-ID collection.
    Return original/requested coordinates, local faces and canonical ID maps.
    This prepares data, not a surface-validity certificate. Callers retain the
    complete bounded source and independently check the assembled result.
    """
    f = np.asarray(faces, int)
    domain = set(domain)
    touched = np.isin(f, list(domain)).any(1)
    edges = {
        tuple(sorted((int(a), int(b))))
        for row in f[touched]
        for a, b in zip(row, np.roll(row, -1))
    }
    slots = sorted(
        i
        for i, row in enumerate(f)
        if any(
            tuple(sorted((int(a), int(b)))) in edges
            for a, b in zip(row, np.roll(row, -1))
        )
    )
    ids = sorted(set(int(k) for row in f[slots] for k in row))
    lookup = {k: i for i, k in enumerate(ids)}
    return dict(
        global_ids=ids,
        global_face_ids=slots,
        original=np.asarray(vertices)[ids].tolist(),
        requested=np.asarray(requested)[ids].tolist(),
        faces=[[lookup[int(k)] for k in f[slot]] for slot in slots],
    )
