"""Ordered float32 host reference for Experiment 006 M1.

The scalar reduction order mirrors the vendored rectangle allreduce: each
eastmost PE starts with its local value and then receives west-to-east peers;
the southeast PE likewise starts with its row partial and then receives the
northern row partials. Sparse row products visit fixed ELL slots in
ascending-column order. Every arithmetic
result is rounded to float32 explicitly; no BLAS reduction is used.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys

import numpy as np

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parents[1]
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
if str(_REPO_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "src"))

from preprocess import HEIGHT, N_ATOMS, WIDTH, PreparedFrame  # noqa: E402
from waferqeq.direct import solve_kkt  # noqa: E402
from waferqeq.observables import energy  # noqa: E402
from waferqeq.problem import QEqProblem  # noqa: E402

RHS_STATUS = {
    0: "converged",
    1: "max_iterations",
    2: "nonpositive_curvature",
    3: "nonpositive_rho",
    4: "bad_diagonal",
    5: "false_recursive_convergence",
    6: "nonfinite_state",
}
Q_STATUS = {
    0: "valid",
    1: "unreliable_constraint_denominator",
    2: "linear_solve_failed",
    3: "nonfinite_reconstruction",
    4: "charge_check_failed",
    5: "not_attempted",
}


class M1ReferenceError(RuntimeError):
    """A fail-closed numerical or convergence failure."""


@dataclass(frozen=True, slots=True)
class FirstUpdateAnchors:
    rho: tuple[float, float]
    p_h_p: tuple[float, float]
    alpha: tuple[float, float]
    residual2: tuple[float, float]
    rho_new: tuple[float, float]
    beta: tuple[float, float]


@dataclass(frozen=True, slots=True)
class M1ReferenceResult:
    auxiliary: np.ndarray
    charges: np.ndarray
    lagrange_multiplier: float
    recursive_residual2: tuple[float, float]
    fresh_residual2: tuple[float, float]
    rhs_norm2: tuple[float, float]
    threshold2: tuple[float, float]
    iterations: tuple[int, int]
    synchronized_iterations: int
    replacement_counts: tuple[int, int]
    metrics: np.ndarray
    stats: np.ndarray
    first_update: FirstUpdateAnchors


@dataclass(frozen=True, slots=True)
class OneUpdateReference:
    x: np.ndarray
    residual: np.ndarray
    p_next: np.ndarray
    ap: np.ndarray
    diagnostics: np.ndarray
    anchors: FirstUpdateAnchors


@dataclass(frozen=True, slots=True)
class M1GateLimits:
    charge_max_error_vs_rounded_kkt: float = 1.0e-4
    charge_max_error_vs_source: float = 1.0e-4
    neutrality_error: float = 2.0e-5
    stationarity_inf: float = 5.0e-4
    scaled_kkt_backward_error: float = 5.0e-6
    energy_error_vs_rounded_kkt: float = 2.0e-4
    dipole_error_vs_rounded_kkt: float = 5.0e-4


@dataclass(frozen=True, slots=True)
class M1GateReport:
    charge_max_error_vs_rounded_kkt: float
    charge_rmse_vs_rounded_kkt: float
    charge_max_error_vs_source: float
    neutrality_error: float
    stationarity_inf: float
    scaled_kkt_backward_error: float
    energy_error_vs_rounded_kkt: float
    dipole_error_vs_rounded_kkt: float


def _f32(value: float | np.floating) -> np.float32:
    return np.float32(value)


def _require_finite(name: str, array: np.ndarray | np.floating | float) -> None:
    if not np.all(np.isfinite(array)):
        raise M1ReferenceError(f"nonfinite {name}")


def _rank_arrays(prepared: PreparedFrame) -> tuple[np.ndarray, ...]:
    diag = prepared.diag.reshape(N_ATOMS).astype(np.float32, copy=True)
    row_length = prepared.row_length.reshape(N_ATOMS).astype(np.int64, copy=False)
    columns = prepared.columns.reshape(N_ATOMS, -1).astype(np.int64, copy=False)
    values = prepared.values.reshape(N_ATOMS, -1).astype(np.float32, copy=False)
    return diag, row_length, columns, values


def _mesh_sum(local: np.ndarray) -> np.float32:
    """Mirror the vendored last-PE accumulator order exactly in float32."""

    values = np.asarray(local, dtype=np.float32).reshape(HEIGHT, WIDTH)
    row_partials = np.zeros(HEIGHT, dtype=np.float32)
    for py in range(HEIGHT):
        # The last PE owns the receive accumulator. The allreduce then routes
        # PE 0, PE 1, ..., PE width-2 into it in that order.
        partial = np.float32(values[py, WIDTH - 1])
        for px in range(WIDTH - 1):
            partial = _f32(partial + values[py, px])
        row_partials[py] = partial
    # Column reduction is identical: the bottom row partial is the initial
    # accumulator, followed by rows 0, 1, ..., height-2.
    total = np.float32(row_partials[HEIGHT - 1])
    for py in range(HEIGHT - 1):
        total = _f32(total + row_partials[py])
    return total


def _mesh_dot(left: np.ndarray, right: np.ndarray) -> np.float32:
    products = np.empty(N_ATOMS, dtype=np.float32)
    for rank in range(N_ATOMS):
        products[rank] = _f32(left[rank] * right[rank])
    return _mesh_sum(products)


def _spmv(prepared: PreparedFrame, vectors: np.ndarray) -> np.ndarray:
    diag, row_length, columns, values = _rank_arrays(prepared)
    x = np.asarray(vectors, dtype=np.float32)
    if x.shape != (N_ATOMS, 2):
        raise ValueError("vectors must have shape (105,2)")
    result = np.zeros_like(x)
    for rank in range(N_ATOMS):
        for rhs in range(2):
            total = _f32(diag[rank] * x[rank, rhs])
            for slot in range(int(row_length[rank])):
                column = int(columns[rank, slot])
                product = _f32(values[rank, slot] * x[column, rhs])
                total = _f32(total + product)
            result[rank, rhs] = total
    return result


def frame0_initial_and_rhs(prepared: PreparedFrame) -> tuple[np.ndarray, np.ndarray]:
    """Return source predictor starts normalized to ``H t = +1`` and RHS."""

    index = prepared.frame_index
    arrays = prepared.evidence.arrays
    initial = np.column_stack(
        (arrays["source_s_start"][index], arrays["wafer_t_start"][index])
    ).astype(np.float32)
    rhs = prepared.expected_rhs.reshape(N_ATOMS, 2).astype(np.float32, copy=True)
    _require_finite("initial predictor", initial)
    _require_finite("right-hand sides", rhs)
    if prepared.source_timestep == 0 and np.any(initial != np.float32(0.0)):
        raise M1ReferenceError("frame-zero predictor is not exactly zero")
    return initial, rhs


def one_update_ordered_f32(prepared: PreparedFrame) -> OneUpdateReference:
    """Return all ordered frame-zero state after exactly one PCG update."""

    diag, _, _, _ = _rank_arrays(prepared)
    _require_finite("diagonal", diag)
    if np.any(diag <= np.float32(0.0)):
        raise M1ReferenceError("Jacobi diagonal is nonpositive")
    inverse_diagonal = np.empty_like(diag)
    for rank in range(N_ATOMS):
        inverse_diagonal[rank] = _f32(np.float32(1.0) / diag[rank])

    x, rhs = frame0_initial_and_rhs(prepared)
    initial_ax = _spmv(prepared, x)
    residual = np.empty_like(rhs)
    z = np.empty_like(rhs)
    for rank in range(N_ATOMS):
        for column in range(2):
            residual[rank, column] = _f32(
                rhs[rank, column] - initial_ax[rank, column]
            )
            z[rank, column] = _f32(
                inverse_diagonal[rank] * residual[rank, column]
            )
    direction = z.copy()
    rho = np.asarray(
        [_mesh_dot(residual[:, column], z[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    ap = _spmv(prepared, direction)
    curvature = np.asarray(
        [_mesh_dot(direction[:, column], ap[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    if np.any(~np.isfinite(rho)) or np.any(rho <= np.float32(0.0)):
        raise M1ReferenceError("invalid initial rho")
    if np.any(~np.isfinite(curvature)) or np.any(curvature <= np.float32(0.0)):
        raise M1ReferenceError("invalid first-update curvature")
    alpha = np.empty(2, dtype=np.float32)
    for column in range(2):
        alpha[column] = _f32(rho[column] / curvature[column])
        for rank in range(N_ATOMS):
            x[rank, column] = _f32(
                x[rank, column] + _f32(alpha[column] * direction[rank, column])
            )
            residual[rank, column] = _f32(
                residual[rank, column] - _f32(alpha[column] * ap[rank, column])
            )
            z[rank, column] = _f32(
                inverse_diagonal[rank] * residual[rank, column]
            )
    residual2 = np.asarray(
        [
            _mesh_dot(residual[:, column], residual[:, column])
            for column in range(2)
        ],
        dtype=np.float32,
    )
    rho_new = np.asarray(
        [_mesh_dot(residual[:, column], z[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    if np.any(~np.isfinite(rho_new)) or np.any(rho_new <= np.float32(0.0)):
        raise M1ReferenceError("invalid first-update new rho")
    beta = np.empty(2, dtype=np.float32)
    p_next = np.empty_like(direction)
    for column in range(2):
        beta[column] = _f32(rho_new[column] / rho[column])
        for rank in range(N_ATOMS):
            p_next[rank, column] = _f32(
                z[rank, column] + _f32(beta[column] * direction[rank, column])
            )
    for name, array in (
        ("x one-update", x),
        ("residual one-update", residual),
        ("p_next one-update", p_next),
        ("Ap one-update", ap),
    ):
        _require_finite(name, array)
    diagnostics = np.concatenate(
        (rho, curvature, alpha, residual2, rho_new, beta)
    ).astype(np.float32)
    anchors = FirstUpdateAnchors(
        rho=tuple(float(value) for value in rho),
        p_h_p=tuple(float(value) for value in curvature),
        alpha=tuple(float(value) for value in alpha),
        residual2=tuple(float(value) for value in residual2),
        rho_new=tuple(float(value) for value in rho_new),
        beta=tuple(float(value) for value in beta),
    )
    return OneUpdateReference(
        x=x,
        residual=residual,
        p_next=p_next,
        ap=ap,
        diagnostics=diagnostics,
        anchors=anchors,
    )


def solve_ordered_f32(
    prepared: PreparedFrame,
    *,
    rtol: float = 1.0e-6,
    atol: float = 1.0e-7,
    max_iterations: int = 512,
    replace_interval: int = 8,
    total_charge: float = 0.0,
    denominator_safety_factor: float = 8.0,
) -> M1ReferenceResult:
    """Run deterministic, independently masked, fused two-RHS Jacobi-PCG."""

    if not np.isfinite(rtol) or not np.isfinite(atol) or rtol < 0.0 or atol < 0.0:
        raise ValueError("rtol and atol must be finite and nonnegative")
    if max_iterations < 0 or max_iterations > 32767:
        raise ValueError("max_iterations must be in [0,32767]")
    if replace_interval <= 0:
        raise ValueError("replace_interval must be positive")
    if not np.isfinite(total_charge):
        raise ValueError("total_charge must be finite")
    if (
        not np.isfinite(denominator_safety_factor)
        or denominator_safety_factor <= 0.0
    ):
        raise ValueError("denominator_safety_factor must be finite and positive")

    diag, _, _, _ = _rank_arrays(prepared)
    _require_finite("diagonal", diag)
    if np.any(diag <= np.float32(0.0)):
        raise M1ReferenceError("Jacobi diagonal is nonpositive")
    inverse_diagonal = np.empty_like(diag)
    for rank in range(N_ATOMS):
        inverse_diagonal[rank] = _f32(np.float32(1.0) / diag[rank])
    _require_finite("inverse diagonal", inverse_diagonal)

    x, rhs = frame0_initial_and_rhs(prepared)
    ax = _spmv(prepared, x)
    residual = np.empty_like(rhs)
    for rank in range(N_ATOMS):
        for column in range(2):
            residual[rank, column] = _f32(rhs[rank, column] - ax[rank, column])
    z = np.empty_like(residual)
    for rank in range(N_ATOMS):
        for column in range(2):
            z[rank, column] = _f32(inverse_diagonal[rank] * residual[rank, column])
    direction = z.copy()

    rhs_norm2 = np.array(
        [_mesh_dot(rhs[:, column], rhs[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    threshold2 = np.empty(2, dtype=np.float32)
    for column in range(2):
        rhs_norm = _f32(np.sqrt(rhs_norm2[column]))
        threshold = _f32(_f32(atol) + _f32(_f32(rtol) * rhs_norm))
        threshold2[column] = _f32(threshold * threshold)
    recursive2 = np.array(
        [_mesh_dot(residual[:, column], residual[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    rho = np.array(
        [_mesh_dot(residual[:, column], z[:, column]) for column in range(2)],
        dtype=np.float32,
    )
    initial_rho = rho.copy()
    for name, array in (
        ("rhs norms", rhs_norm2),
        ("thresholds", threshold2),
        ("residuals", recursive2),
        ("rho", rho),
    ):
        _require_finite(name, array)

    active = recursive2 > threshold2
    iterations = np.zeros(2, dtype=np.int64)
    replacements = np.zeros(2, dtype=np.int64)
    first_update: FirstUpdateAnchors | None = None
    synchronized_iterations = 0

    for iteration in range(1, max_iterations + 1):
        if not np.any(active):
            break
        synchronized_iterations = iteration
        for column in range(2):
            if active[column] and rho[column] <= np.float32(0.0):
                raise M1ReferenceError(f"nonpositive rho for RHS {column}")
            if not active[column]:
                direction[:, column] = np.float32(0.0)

        ap = _spmv(prepared, direction)
        curvature = np.array(
            [_mesh_dot(direction[:, column], ap[:, column]) for column in range(2)],
            dtype=np.float32,
        )
        alpha = np.zeros(2, dtype=np.float32)
        for column in range(2):
            if not active[column]:
                continue
            if not np.isfinite(curvature[column]) or curvature[column] <= np.float32(0.0):
                raise M1ReferenceError(f"nonpositive curvature for RHS {column}")
            alpha[column] = _f32(rho[column] / curvature[column])
            if not np.isfinite(alpha[column]):
                raise M1ReferenceError(f"nonfinite alpha for RHS {column}")
            for rank in range(N_ATOMS):
                x[rank, column] = _f32(
                    x[rank, column] + _f32(alpha[column] * direction[rank, column])
                )
                residual[rank, column] = _f32(
                    residual[rank, column] - _f32(alpha[column] * ap[rank, column])
                )
            iterations[column] = iteration
        _require_finite("updated solution", x)
        _require_finite("updated residual", residual)

        # The PE zeroes every collective lane before each reduction and only
        # contributes residual2 for RHSs that were active for this update.
        # A converged RHS therefore reports +0.0 during later synchronized
        # updates of its partner; do not recompute an inactive diagnostic.
        recursive2 = np.zeros(2, dtype=np.float32)
        for column in range(2):
            if active[column]:
                recursive2[column] = _mesh_dot(
                    residual[:, column], residual[:, column]
                )
        candidate = active & (recursive2 <= threshold2)
        periodic = active & (iteration % replace_interval == 0)
        # A single dual SpMV traverses the sparse matrix for both RHSs. If
        # either RHS needs replacement, refresh and restart every active RHS
        # in that same traversal so the host and device synchronization model
        # remains identical.
        refresh = active.copy() if np.any(candidate | periodic) else np.zeros(2, bool)
        restarted = np.zeros(2, dtype=np.bool_)
        if np.any(refresh):
            fresh_ax = _spmv(prepared, x)
            fresh = np.empty_like(rhs)
            for rank in range(N_ATOMS):
                for column in range(2):
                    fresh[rank, column] = _f32(
                        rhs[rank, column] - fresh_ax[rank, column]
                    )
            for column in range(2):
                if not refresh[column]:
                    continue
                residual[:, column] = fresh[:, column].astype(np.float32)
                replacements[column] += 1
                fresh2 = _mesh_dot(residual[:, column], residual[:, column])
                if not np.isfinite(fresh2):
                    raise M1ReferenceError(f"nonfinite fresh residual for RHS {column}")
                # The PE assigns the completed refresh collective back to its
                # residual2 state before applying convergence logic.  Keep the
                # host diagnostic scalar synchronized with the refreshed
                # residual vector, including when this refresh converges the
                # RHS and no subsequent update occurs.
                recursive2[column] = fresh2
                if candidate[column]:
                    if fresh2 > threshold2[column]:
                        raise M1ReferenceError(
                            f"false recursive convergence for RHS {column}"
                        )
                    active[column] = False
                else:
                    restarted[column] = True

        rho_new = np.zeros(2, dtype=np.float32)
        beta = np.zeros(2, dtype=np.float32)
        for column in range(2):
            if not active[column]:
                direction[:, column] = np.float32(0.0)
                continue
            for rank in range(N_ATOMS):
                z[rank, column] = _f32(
                    inverse_diagonal[rank] * residual[rank, column]
                )
            rho_new[column] = _mesh_dot(residual[:, column], z[:, column])
            if not np.isfinite(rho_new[column]) or rho_new[column] <= np.float32(0.0):
                raise M1ReferenceError(f"nonpositive new rho for RHS {column}")
            if restarted[column]:
                direction[:, column] = z[:, column]
            else:
                beta[column] = _f32(rho_new[column] / rho[column])
                if not np.isfinite(beta[column]):
                    raise M1ReferenceError(f"nonfinite beta for RHS {column}")
                for rank in range(N_ATOMS):
                    direction[rank, column] = _f32(
                        z[rank, column]
                        + _f32(beta[column] * direction[rank, column])
                    )
            rho[column] = rho_new[column]
        _require_finite("search direction", direction)

        if iteration == 1:
            first_update = FirstUpdateAnchors(
                rho=tuple(float(value) for value in (
                    initial_rho[0],
                    initial_rho[1],
                )),
                p_h_p=tuple(float(value) for value in curvature),
                alpha=tuple(float(value) for value in alpha),
                residual2=tuple(float(value) for value in recursive2),
                rho_new=tuple(float(value) for value in rho_new),
                beta=tuple(float(value) for value in beta),
            )

    if first_update is None:
        raise M1ReferenceError("frame-zero smoke converged without a diagnostic update")

    final_ax = _spmv(prepared, x)
    final_residual = np.empty_like(rhs)
    for rank in range(N_ATOMS):
        for column in range(2):
            final_residual[rank, column] = _f32(
                rhs[rank, column] - final_ax[rank, column]
            )
    final_fresh2 = np.array(
        [
            _mesh_dot(final_residual[:, column], final_residual[:, column])
            for column in range(2)
        ],
        dtype=np.float32,
    )
    _require_finite("final fresh residual", final_fresh2)
    # The mandatory final recomputation is authoritative. In particular, an
    # RHS whose recursive residual missed the test on the last allowed update
    # is promoted to converged when this fresh residual passes.
    active &= final_fresh2 > threshold2
    if np.any(active):
        raise M1ReferenceError(
            f"maximum iterations reached with active mask {active.tolist()}"
        )
    if np.any(final_fresh2 > threshold2):
        raise M1ReferenceError("mandatory final fresh residual exceeds tolerance")

    sum_s = _mesh_sum(x[:, 0])
    sum_t = _mesh_sum(x[:, 1])
    sum_abs_t = _mesh_sum(np.abs(x[:, 1]).astype(np.float32))
    unit_roundoff = np.float32(2.0**-24)
    gamma_n = _f32(
        _f32(np.float32(N_ATOMS) * unit_roundoff)
        / _f32(np.float32(1.0) - _f32(np.float32(N_ATOMS) * unit_roundoff))
    )
    denominator_guard = _f32(
        _f32(denominator_safety_factor) * _f32(gamma_n * sum_abs_t)
    )
    for name, value in (
        ("sum_s", sum_s),
        ("sum_t", sum_t),
        ("sum_abs_t", sum_abs_t),
        ("denominator guard", denominator_guard),
    ):
        _require_finite(name, value)
    if sum_t <= np.float32(0.0) or abs(float(sum_t)) <= float(denominator_guard):
        raise M1ReferenceError("unreliable charge-constraint denominator")
    lagrange = _f32(_f32(sum_s - _f32(total_charge)) / sum_t)
    _require_finite("lagrange multiplier", lagrange)
    charges = np.empty(N_ATOMS, dtype=np.float32)
    for rank in range(N_ATOMS):
        charges[rank] = _f32(
            x[rank, 0] - _f32(lagrange * x[rank, 1])
        )
    _require_finite("charges", charges)
    charge_sum = _mesh_sum(charges)
    charge_residual = _f32(abs(float(_f32(charge_sum - _f32(total_charge)))))

    metrics = np.zeros(16, dtype=np.float32)
    metrics[0] = lagrange
    metrics[1:3] = recursive2
    metrics[3:5] = final_fresh2
    metrics[5:7] = rhs_norm2
    metrics[7:9] = threshold2
    metrics[9] = sum_s
    metrics[10] = sum_t
    metrics[11] = sum_abs_t
    metrics[12] = charge_sum
    metrics[13] = denominator_guard
    metrics[14] = charge_residual
    stats = np.zeros(8, dtype=np.uint32)
    stats[0] = synchronized_iterations
    stats[1:3] = iterations.astype(np.uint32)
    stats[3:5] = 0
    stats[5] = 0
    stats[6:8] = replacements.astype(np.uint32)
    return M1ReferenceResult(
        auxiliary=x,
        charges=charges,
        lagrange_multiplier=float(lagrange),
        recursive_residual2=tuple(float(value) for value in recursive2),
        fresh_residual2=tuple(float(value) for value in final_fresh2),
        rhs_norm2=tuple(float(value) for value in rhs_norm2),
        threshold2=tuple(float(value) for value in threshold2),
        iterations=tuple(int(value) for value in iterations),
        synchronized_iterations=synchronized_iterations,
        replacement_counts=tuple(int(value) for value in replacements),
        metrics=metrics,
        stats=stats,
        first_update=first_update,
    )


def rounded_problem(prepared: PreparedFrame, *, total_charge: float = 0.0) -> QEqProblem:
    """Build an FP64 KKT problem from the exact f32 sparse device inputs."""

    diag, row_length, columns, values = _rank_arrays(prepared)
    hessian = np.zeros((N_ATOMS, N_ATOMS), dtype=np.float64)
    for rank in range(N_ATOMS):
        hessian[rank, rank] = float(diag[rank])
        for slot in range(int(row_length[rank])):
            hessian[rank, int(columns[rank, slot])] = float(values[rank, slot])
    rhs = prepared.expected_rhs.reshape(N_ATOMS, 2).astype(np.float32)
    frame = prepared.trajectory.frames[prepared.frame_index]
    return QEqProblem(
        hessian=hessian,
        electronegativity=(-rhs[:, 0]).astype(np.float64),
        total_charge=float(np.float32(total_charge)),
        positions=frame.problem.positions,
        label=f"cho105-frame-{prepared.frame_index}-rounded-f32",
    )


def validate_candidate(
    prepared: PreparedFrame,
    charges: np.ndarray,
    lagrange_multiplier: float,
    *,
    limits: M1GateLimits | None = None,
    total_charge: float = 0.0,
) -> M1GateReport:
    """Apply independent rounded-KKT, source, and observable gates."""

    gates = limits or M1GateLimits()
    q = np.asarray(charges, dtype=np.float64)
    if q.shape != (N_ATOMS,) or not np.all(np.isfinite(q)):
        raise M1ReferenceError("candidate charges are malformed or nonfinite")
    if not np.isfinite(lagrange_multiplier):
        raise M1ReferenceError("candidate multiplier is nonfinite")
    problem = rounded_problem(prepared, total_charge=total_charge)
    oracle = solve_kkt(problem)
    source = prepared.trajectory.frames[prepared.frame_index].source_charges
    delta = q - oracle.charges
    source_delta = q - source
    stationarity = (
        problem.hessian @ q
        + problem.electronegativity
        + float(lagrange_multiplier)
    )
    backward_scale = (
        float(np.linalg.norm(problem.hessian, ord=np.inf))
        * float(np.linalg.norm(q, ord=np.inf))
        + float(np.linalg.norm(problem.electronegativity, ord=np.inf))
        + abs(float(lagrange_multiplier))
    )
    scaled_backward_error = float(np.linalg.norm(stationarity, ord=np.inf)) / max(
        backward_scale, np.finfo(np.float64).tiny
    )
    candidate_energy = energy(problem, q)
    oracle_energy = energy(problem, oracle.charges)
    positions = problem.positions
    assert positions is not None
    dipole_error = float(np.linalg.norm(delta @ positions))
    report = M1GateReport(
        charge_max_error_vs_rounded_kkt=float(np.max(np.abs(delta))),
        charge_rmse_vs_rounded_kkt=float(np.sqrt(np.mean(delta * delta))),
        charge_max_error_vs_source=float(np.max(np.abs(source_delta))),
        neutrality_error=abs(float(np.sum(q) - problem.total_charge)),
        stationarity_inf=float(np.linalg.norm(stationarity, ord=np.inf)),
        scaled_kkt_backward_error=scaled_backward_error,
        energy_error_vs_rounded_kkt=abs(candidate_energy - oracle_energy),
        dipole_error_vs_rounded_kkt=dipole_error,
    )
    checks = (
        (
            "charge error versus rounded KKT",
            report.charge_max_error_vs_rounded_kkt,
            gates.charge_max_error_vs_rounded_kkt,
        ),
        (
            "charge error versus source",
            report.charge_max_error_vs_source,
            gates.charge_max_error_vs_source,
        ),
        ("neutrality error", report.neutrality_error, gates.neutrality_error),
        ("KKT stationarity", report.stationarity_inf, gates.stationarity_inf),
        (
            "scaled KKT backward error",
            report.scaled_kkt_backward_error,
            gates.scaled_kkt_backward_error,
        ),
        (
            "energy error",
            report.energy_error_vs_rounded_kkt,
            gates.energy_error_vs_rounded_kkt,
        ),
        (
            "dipole error",
            report.dipole_error_vs_rounded_kkt,
            gates.dipole_error_vs_rounded_kkt,
        ),
    )
    for name, observed, limit in checks:
        if not np.isfinite(observed) or observed > limit:
            raise M1ReferenceError(f"{name} gate failed: {observed} > {limit}")
    return report
