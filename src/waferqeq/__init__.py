"""Numerical foundations for the WaferQEq research project."""

from .direct import solve_dual_direct, solve_kkt
from .lammps_export import (
    SourceEvidenceValidation,
    validate_source_evidence_against_trajectory,
)
from .observables import QEqComparison, QEqMetrics, compare_to_oracle, evaluate_solution
from .pcg import FusedPCGResult, fused_pcg, solve_dual_pcg
from .problem import QEqProblem
from .solution import QEqSolution

__all__ = [
    "FusedPCGResult",
    "QEqMetrics",
    "QEqComparison",
    "QEqProblem",
    "QEqSolution",
    "SourceEvidenceValidation",
    "evaluate_solution",
    "compare_to_oracle",
    "fused_pcg",
    "solve_dual_direct",
    "solve_dual_pcg",
    "solve_kkt",
    "validate_source_evidence_against_trajectory",
]
