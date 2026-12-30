"""Explicit revision B: two-phase feasibility restoration with hard balls.

The original SLSQP attempt and its rejected iterate remain separate. This method
finds witnesses only; it does not minimize the correction objective or establish
infeasibility. Exact closed-ball boundary solutions may be unreachable here.
"""

from time import perf_counter

import numpy as np

from waxworks.models._brush_accommodation import _interior_ball_coordinates


def restore_the_requested_target(problem, *, phase_seconds=90, maximum_evaluations=100, cancel_check=None):
    """Find a bounded witness with a two-phase optional SciPy restoration.

    ``problem`` captures metre-based geometry/intent. Each phase has the given
    wall-time and function-evaluation limits; inner LSMR products check the same
    deadline. The original geometric assessment decides acceptance. Return
    candidate XYZ and diagnostics including phases, constraints and hard-ball
    conditioning. Failure is inconclusive. No pressure, file or source mutation.
    Optional cancel_check runs during residual/Jacobian/LSMR work and may stop
    execution by raising. SciPy must be provisioned locally by the caller; its
    absence raises ValueError.
    """
    try:
        from scipy.optimize import least_squares
        from scipy.sparse import csr_matrix
        from scipy.sparse.linalg import LinearOperator
    except ImportError as exc:
        raise ValueError(
            "Experimental restoration requires caller-provisioned local SciPy"
        ) from exc
    if cancel_check is not None:
        cancel_check()
    start = perf_counter()
    n = len(problem.faces)
    e = len(problem.pairs)
    k = len(problem.weights) * 3
    counts = [n, n, e, len(problem.free), len(problem.original), k, k]
    offsets = np.r_[0, np.cumsum(counts)]
    scales = np.concatenate(
        [np.full(count, 1 / np.sqrt(max(1, count))) for count in counts]
    )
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
    zero = np.zeros(problem.dimension)
    initial = problem.evaluate(zero)
    motion_bound = float(
        np.max(
            np.linalg.norm(problem.requested - problem.motion_origin, axis=1) + problem.caps
        )
    )
    from waxworks.models._sculpt_tolerances import motion_cap_roundoff
    motion_tolerance = motion_cap_roundoff(problem.maximum_motion)
    if motion_bound > problem.maximum_motion + motion_tolerance:
        return problem.requested.copy(), dict(
            passed=False,
            status="unsupported: hard motion bound not established",
            motion_bound_m=motion_bound,
            physical_motion_cap_m=problem.maximum_motion,
            motion_bound_tolerance_m=motion_tolerance,
        )
    if np.any(initial[~dependent] < -1e-7):
        return problem.requested.copy(), dict(
            passed=False, status="fixed context violates original constraints"
        )
    phases = []
    phase_states = []
    parameters = zero
    history = []
    phase_start = start
    current_z = zero
    try:
        if problem.assess(zero)["feasible"]:
            return problem.requested.copy(), dict(
                passed=True,
                status="direct-proposal-feasible",
                assessment=problem.assess(zero),
                pressure_scale=1.0,
                motion_bound_m=motion_bound,
                physical_motion_cap_m=problem.maximum_motion,
                motion_bound_tolerance_m=motion_tolerance,
            )
        stage1 = np.ones(len(initial), bool)
        stage1[offsets[2] : offsets[5]] = False
        for name, chosen in [
            ("orientation-quality-response", stage1 & dependent),
            ("all-original-constraints", dependent),
        ]:
            phase_start = perf_counter()
            indices = np.flatnonzero(chosen)
            calls = 0

            def checkpoint():
                if cancel_check is not None:
                    cancel_check()
                if (
                    perf_counter() - phase_start > phase_seconds
                    or perf_counter() - start > 2 * phase_seconds
                ):
                    raise TimeoutError("Restoration phase/total budget")

            def residual(u):
                nonlocal calls, current_z
                checkpoint()
                current_z, _ = _interior_ball_coordinates(problem, u)
                g = problem.evaluate(current_z)
                calls += 1
                checkpoint()
                history.append(
                    dict(
                        phase=name,
                        evaluation=calls,
                        minimum_original_constraint=float(g.min()),
                        maximum_parameter_norm=float(
                            np.linalg.norm(u.reshape(-1, 3), axis=1).max(initial=0)
                        ),
                    )
                )
                return scales[indices] * np.minimum(g[indices], 0)

            def jacobian(u):
                checkpoint()
                z, D = _interior_ball_coordinates(problem, u)
                g, J = problem.evaluate(z, jacobian=True)
                checkpoint()
                J = np.einsum(
                    "rni,nij->rnj", J.reshape(len(g), len(problem.free), 3), D
                ).reshape(len(g), problem.dimension)
                selected = J[indices] * (scales[indices] * (g[indices] < 0))[:, None]
                matrix = csr_matrix(selected)
                checkpoint()

                def mv(x):
                    checkpoint()
                    value = matrix @ x
                    checkpoint()
                    return value

                def rmv(x):
                    checkpoint()
                    value = matrix.T @ x
                    checkpoint()
                    return value

                return LinearOperator(matrix.shape, matvec=mv, rmatvec=rmv, dtype=float)

            result = least_squares(
                residual,
                parameters,
                jac=jacobian,
                method="trf",
                tr_solver="lsmr",
                bounds=(-100.0, 100.0),
                tr_options=dict(maxiter=200, atol=1e-10, btol=1e-10, regularize=True),
                max_nfev=maximum_evaluations,
                ftol=1e-12,
                xtol=1e-12,
                gtol=1e-12,
            )
            parameters = result.x
            current_z, _ = _interior_ball_coordinates(problem, parameters)
            g = problem.evaluate(current_z)
            prerequisite = np.r_[g[: 2 * n], g[offsets[5] :]]
            phases.append(
                dict(
                    name=name,
                    solver_success=bool(result.success),
                    solver_message=result.message,
                    evaluations=result.nfev,
                    cost=float(result.cost),
                    seconds=perf_counter() - phase_start,
                    minimum_prerequisite=float(prerequisite.min(initial=0)),
                )
            )
            phase_states.append(
                dict(
                    name=name,
                    positions=problem.positions(current_z).tolist(),
                    assessment=problem.assess(current_z),
                )
            )
            if (
                name == "orientation-quality-response"
                and prerequisite.min(initial=0) < -1e-7
            ):
                break
            if problem.assess(current_z)["feasible"]:
                break
        assessment = problem.assess(current_z)
        norms = np.linalg.norm(parameters.reshape(-1, 3), axis=1)
        return problem.positions(current_z), dict(
            passed=assessment["feasible"],
            status="feasible-restoration-witness"
            if assessment["feasible"]
            else "no-feasible-restoration-witness",
            assessment=assessment,
            phases=phases,
            phase_states=phase_states,
            history=history,
            seconds=perf_counter() - start,
            pressure_scale=1.0,
            initial_states=1,
            continuation_only=True,
            motion_bound_m=motion_bound,
            physical_motion_cap_m=problem.maximum_motion,
            motion_bound_tolerance_m=motion_tolerance,
            maximum_parameter_norm=float(norms.max(initial=0)),
            minimum_ball_derivative_condition_ratio=float(
                np.min(1 / (1 + norms**2), initial=1)
            ),
            global_optimality_claim=False,
            closed_ball_boundary_reachable=False,
            category_counts=counts,
        )
    except (ValueError, TimeoutError) as exc:
        return problem.positions(current_z), dict(
            passed=False,
            status="restoration-stopped",
            error=str(exc),
            phases=phases,
            history=history,
            seconds=perf_counter() - start,
            pressure_scale=1.0,
            initial_states=1,
        )
