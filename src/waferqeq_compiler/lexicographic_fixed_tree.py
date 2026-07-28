'''Exact lexicographic fixed-tree CMPS truth oracles.

The primary MILP oracle proves minimum epochs, then minimum total batches,
and chooses its model-column-order witness.  On tiny development cases, the
separate exhaustive dynamic program proves the full fixed-tree A2 selection:
epochs, total batches, maximum directed-link batches, and exact semantic bytes
after the payload-hop and transit-residency invariants fixed by the supplied
trees.  Both paths are scoped to the hash-bound abstract profile; neither
proves variable-tree, CSL, simulator, or physical WSE claims.
'''

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
import hashlib
from itertools import permutations
import json
import math
from typing import Any

from .a2_semantic_encoding import (
    encode_semantic_state_parts_bytes,
    semantic_batch_record,
    semantic_tree_record,
)
from .exact_fixed_tree import (
    FixedTreeMilpIncomplete,
    FixedTreeMilpOptions,
    FixedTreeMilpResult,
    FixedTreeMilpSoundnessError,
    _IntegerModel,
    _IntegerRow,
    _build_model,
    _decode_schedule,
    _hash_integer_model,
    _replay_integer_rows,
    _rounded_witness,
    _run_milp,
    _solver_versions,
    _witness_sha256,
    fixed_tree_milp_certificate_sha256,
    fixed_tree_sha256,
    solve_fixed_tree_milp,
)
from .ir import (
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from .verify import VerificationReport, verify_multicast_trees, verify_schedule


LEXICOGRAPHIC_FIXED_TREE_SCHEMA = (
    'waferqeq.fixed-tree-lexicographic-milp-certificate'
)
LEXICOGRAPHIC_FIXED_TREE_VERSION = 1
LEXICOGRAPHIC_FIXED_TREE_SCOPE = (
    'abstract-link-slot-fixed-workload-fixed-trees-v1'
)
LEXICOGRAPHIC_FIXED_TREE_OBJECTIVE = (
    'min-epochs-then-batches-then-canonical-binary-witness-v1'
)
LEXICOGRAPHIC_EPOCH_BATCH_OBJECTIVE = (
    'min-contiguous-occupied-epochs-then-active-directed-link-batches-v1'
)
EXHAUSTIVE_FIXED_TREE_A2_OBJECTIVE = (
    'min-epochs-then-total-batches-then-maximum-directed-link-batches-'
    'then-exact-semantic-state-bytes-v1'
)
LEXICOGRAPHIC_BATCH_OPTIMALITY_SCOPE = (
    'minimum-batch-count-conditioned-on-proven-minimum-epoch-count-for-'
    'fixed-workload-fixed-trees-under-hash-bound-abstract-profile-v1'
)
LEXICOGRAPHIC_FULL_OPTIMALITY_SCOPE = (
    'minimum-epochs-then-minimum-batches-at-E-star-then-model-column-order-'
    'canonical-witness-for-fixed-workload-fixed-trees-under-hash-bound-'
    'abstract-profile-v1'
)
EXHAUSTIVE_LEXICOGRAPHIC_SCOPE = (
    'complete-fixed-tree-event-state-enumeration-under-abstract-profile-v1'
)
CANONICAL_WITNESS_METHOD = (
    'model-column-order-prefer-zero-iterative-feasibility-fixing-v1'
)


class LexicographicAgreementError(ValueError):
    '''Independent exact paths disagree or use different inputs.'''


def _canonical_bytes(record: Any) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def _require_sha256(name: str, value: object) -> None:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in '0123456789abcdef' for character in value)
    ):
        raise ValueError(f'{name} must be a lowercase SHA-256 digest')


def _require_nonnegative_integer(name: str, value: object) -> None:
    if type(value) is not int or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer')


@dataclass(frozen=True, slots=True)
class LexicographicBatchMilpCertificate:
    '''Three-stage numerical proof plus exact canonical witness replay.'''

    workload_sha256: str
    trees_sha256: str
    abstract_profile_sha256: str
    incumbent_schedule_sha256: str
    epoch_certificate_sha256: str
    epoch_stage_model_sha256: str
    fixed_horizon_base_model_sha256: str
    batch_stage_model_sha256: str
    batch_optimal_witness_sha256: str
    canonical_base_model_sha256: str
    canonical_final_model_sha256: str
    canonical_variable_order_sha256: str
    canonical_decision_trace_sha256: str
    witness_sha256: str
    schedule_sha256: str
    optimal_epoch_count: int
    optimal_batch_count: int
    event_count: int
    directed_link_count: int
    slots_per_epoch: int
    variable_count: int
    constraint_count: int
    nonzero_count: int
    scipy_version: str
    highs_version: str
    epoch_solver_status: int
    batch_solver_status: int
    batch_solver_message: str
    batch_solver_node_count: int
    epoch_primal_bound_hex: str
    epoch_dual_bound_hex: str
    epoch_mip_gap_hex: str
    batch_primal_bound_hex: str
    batch_dual_bound_hex: str
    batch_mip_gap_hex: str
    canonicalization_completed: bool
    canonicalization_method: str
    canonical_feasibility_query_count: int
    canonical_zero_decision_count: int
    canonical_one_decision_count: int
    integer_rows_replayed: bool
    verifier_replayed: bool
    verification_scope: str
    unverified_wse_features: tuple[str, ...]
    formal_proof: bool = False
    solver_proof_kind: str = (
        'highs-numerical-branch-and-bound-plus-exact-integer-witness-replay'
    )
    objective: str = LEXICOGRAPHIC_FIXED_TREE_OBJECTIVE
    optimality_scope: str = LEXICOGRAPHIC_FULL_OPTIMALITY_SCOPE
    scope: str = LEXICOGRAPHIC_FIXED_TREE_SCOPE
    schema: str = LEXICOGRAPHIC_FIXED_TREE_SCHEMA
    version: int = LEXICOGRAPHIC_FIXED_TREE_VERSION

    def __post_init__(self) -> None:
        for name in (
            'workload_sha256',
            'trees_sha256',
            'abstract_profile_sha256',
            'incumbent_schedule_sha256',
            'epoch_certificate_sha256',
            'epoch_stage_model_sha256',
            'fixed_horizon_base_model_sha256',
            'batch_stage_model_sha256',
            'batch_optimal_witness_sha256',
            'canonical_base_model_sha256',
            'canonical_final_model_sha256',
            'canonical_variable_order_sha256',
            'canonical_decision_trace_sha256',
            'witness_sha256',
            'schedule_sha256',
        ):
            _require_sha256(name, getattr(self, name))
        for name in (
            'optimal_epoch_count',
            'optimal_batch_count',
            'event_count',
            'directed_link_count',
            'slots_per_epoch',
            'variable_count',
            'constraint_count',
            'nonzero_count',
            'batch_solver_node_count',
            'canonical_feasibility_query_count',
            'canonical_zero_decision_count',
            'canonical_one_decision_count',
        ):
            _require_nonnegative_integer(name, getattr(self, name))
        if self.epoch_solver_status != 0 or self.batch_solver_status != 0:
            raise ValueError('optimal certificate has a nonzero stage status')
        if self.canonicalization_completed is not True:
            raise ValueError('optimal certificate lacks canonicalization')
        if self.canonicalization_method != CANONICAL_WITNESS_METHOD:
            raise ValueError('canonical witness method changed')
        if (
            self.canonical_feasibility_query_count != self.variable_count
            or self.canonical_zero_decision_count
            + self.canonical_one_decision_count
            != self.variable_count
        ):
            raise ValueError('canonical decision counts are incomplete')
        expected_bounds = (
            (self.epoch_primal_bound_hex, self.optimal_epoch_count),
            (self.epoch_dual_bound_hex, self.optimal_epoch_count),
            (self.batch_primal_bound_hex, self.optimal_batch_count),
            (self.batch_dual_bound_hex, self.optimal_batch_count),
        )
        if any(float.fromhex(value) != expected for value, expected in expected_bounds):
            raise ValueError('stage bounds disagree with certified objectives')
        if (
            float.fromhex(self.epoch_mip_gap_hex) != 0.0
            or float.fromhex(self.batch_mip_gap_hex) != 0.0
        ):
            raise ValueError('optimal certificate has a nonzero MIP gap')
        if (
            self.integer_rows_replayed is not True
            or self.verifier_replayed is not True
            or self.formal_proof is not False
        ):
            raise ValueError('lexicographic MILP replay boundary changed')
        if self.objective != LEXICOGRAPHIC_FIXED_TREE_OBJECTIVE:
            raise ValueError('lexicographic objective changed')
        if self.optimality_scope != LEXICOGRAPHIC_FULL_OPTIMALITY_SCOPE:
            raise ValueError('lexicographic optimality scope changed')
        if self.scope != LEXICOGRAPHIC_FIXED_TREE_SCOPE:
            raise ValueError('lexicographic model scope changed')
        if (
            self.schema != LEXICOGRAPHIC_FIXED_TREE_SCHEMA
            or self.version != LEXICOGRAPHIC_FIXED_TREE_VERSION
        ):
            raise ValueError('unsupported lexicographic certificate schema')


def lexicographic_batch_certificate_record(
    certificate: LexicographicBatchMilpCertificate,
) -> dict[str, object]:
    return {
        'schema': certificate.schema,
        'version': certificate.version,
        'scope': certificate.scope,
        'objective': certificate.objective,
        'optimality_scope': certificate.optimality_scope,
        'formal_proof': certificate.formal_proof,
        'solver_proof_kind': certificate.solver_proof_kind,
        'workload_sha256': certificate.workload_sha256,
        'fixed_tree_set_sha256': certificate.trees_sha256,
        'abstract_profile_sha256': certificate.abstract_profile_sha256,
        'epoch_model_sha256': certificate.epoch_stage_model_sha256,
        'batch_model_sha256': certificate.batch_stage_model_sha256,
        'optimal_epoch_count': certificate.optimal_epoch_count,
        'optimal_batch_count': certificate.optimal_batch_count,
        'epoch_solver_status': certificate.epoch_solver_status,
        'batch_solver_status': certificate.batch_solver_status,
        'epoch_primal_bound_hex': certificate.epoch_primal_bound_hex,
        'epoch_dual_bound_hex': certificate.epoch_dual_bound_hex,
        'batch_primal_bound_hex': certificate.batch_primal_bound_hex,
        'batch_dual_bound_hex': certificate.batch_dual_bound_hex,
        'integer_row_replay_passed': certificate.integer_rows_replayed,
        'independent_schedule_verification_passed': (
            certificate.verifier_replayed
        ),
        'schedule_sha256': certificate.schedule_sha256,
        'inputs': {
            'workload_sha256': certificate.workload_sha256,
            'trees_sha256': certificate.trees_sha256,
            'abstract_profile_sha256': certificate.abstract_profile_sha256,
            'incumbent_schedule_sha256': certificate.incumbent_schedule_sha256,
        },
        'stage_one': {
            'epoch_certificate_sha256': certificate.epoch_certificate_sha256,
            'epoch_stage_model_sha256': certificate.epoch_stage_model_sha256,
            'proven_minimum_epoch_count': certificate.optimal_epoch_count,
            'solver_status': certificate.epoch_solver_status,
            'primal_bound_hex': certificate.epoch_primal_bound_hex,
            'dual_bound_hex': certificate.epoch_dual_bound_hex,
            'mip_gap_hex': certificate.epoch_mip_gap_hex,
        },
        'stage_two': {
            'fixed_horizon_base_model_sha256': (
                certificate.fixed_horizon_base_model_sha256
            ),
            'batch_stage_model_sha256': certificate.batch_stage_model_sha256,
            'batch_optimal_witness_sha256': (
                certificate.batch_optimal_witness_sha256
            ),
            'proven_minimum_batch_count_at_fixed_epochs': (
                certificate.optimal_batch_count
            ),
            'solver_status': certificate.batch_solver_status,
            'solver_message': certificate.batch_solver_message,
            'solver_node_count': certificate.batch_solver_node_count,
            'primal_bound_hex': certificate.batch_primal_bound_hex,
            'dual_bound_hex': certificate.batch_dual_bound_hex,
            'mip_gap_hex': certificate.batch_mip_gap_hex,
        },
        'stage_three': {
            'canonicalization_completed': (
                certificate.canonicalization_completed
            ),
            'canonicalization_method': certificate.canonicalization_method,
            'canonical_base_model_sha256': (
                certificate.canonical_base_model_sha256
            ),
            'canonical_final_model_sha256': (
                certificate.canonical_final_model_sha256
            ),
            'canonical_variable_order_sha256': (
                certificate.canonical_variable_order_sha256
            ),
            'canonical_decision_trace_sha256': (
                certificate.canonical_decision_trace_sha256
            ),
            'feasibility_query_count': (
                certificate.canonical_feasibility_query_count
            ),
            'zero_decision_count': certificate.canonical_zero_decision_count,
            'one_decision_count': certificate.canonical_one_decision_count,
            'witness_sha256': certificate.witness_sha256,
            'schedule_sha256': certificate.schedule_sha256,
        },
        'dimensions': {
            'event_count': certificate.event_count,
            'directed_link_count': certificate.directed_link_count,
            'slots_per_epoch': certificate.slots_per_epoch,
            'variable_count': certificate.variable_count,
            'constraint_count': certificate.constraint_count,
            'nonzero_count': certificate.nonzero_count,
        },
        'solver': {
            'name': 'scipy.optimize.milp/HiGHS',
            'scipy_version': certificate.scipy_version,
            'highs_version': certificate.highs_version,
            'requested_mip_rel_gap_hex': float(0.0).hex(),
        },
        'replay': {
            'integer_rows_replayed': certificate.integer_rows_replayed,
            'verifier_replayed': certificate.verifier_replayed,
            'verification_scope': certificate.verification_scope,
            'unverified_wse_features': list(certificate.unverified_wse_features),
        },
    }


def lexicographic_batch_certificate_sha256(
    certificate: LexicographicBatchMilpCertificate,
) -> str:
    return hashlib.sha256(
        _canonical_bytes(lexicographic_batch_certificate_record(certificate))
    ).hexdigest()


@dataclass(frozen=True, slots=True)
class LexicographicFixedTreeMilpResult:
    '''Three-stage result; capped never means infeasible or fully optimal.'''

    status: str
    workload_sha256: str
    trees_sha256: str
    abstract_profile_sha256: str
    incumbent_schedule_sha256: str
    epoch_result: FixedTreeMilpResult | None
    proven_batch_count: int | None
    schedule: ScheduleIR | None
    verification: VerificationReport | None
    batch_certificate: LexicographicBatchMilpCertificate | None
    capped_phase: str | None
    canonicalization_queries_completed: int
    batch_stage_solver_status: int | None
    batch_stage_primal_bound_hex: str | None
    batch_stage_dual_bound_hex: str | None
    batch_stage_mip_gap_hex: str | None
    batch_stage_node_count: int | None
    batch_stage_integer_incumbent_objective: int | None
    diagnostic_message: str
    objective: str = LEXICOGRAPHIC_FIXED_TREE_OBJECTIVE
    scope: str = LEXICOGRAPHIC_FIXED_TREE_SCOPE

    def __post_init__(self) -> None:
        for name in (
            'workload_sha256',
            'trees_sha256',
            'abstract_profile_sha256',
            'incumbent_schedule_sha256',
        ):
            _require_sha256(name, getattr(self, name))
        if self.status not in {'optimal', 'capped'}:
            raise ValueError('lexicographic MILP status is invalid')
        if not self.diagnostic_message:
            raise ValueError('lexicographic MILP diagnostic is absent')
        if self.objective != LEXICOGRAPHIC_FIXED_TREE_OBJECTIVE:
            raise ValueError('lexicographic result objective changed')
        if self.scope != LEXICOGRAPHIC_FIXED_TREE_SCOPE:
            raise ValueError('lexicographic result scope changed')
        _require_nonnegative_integer(
            'canonicalization_queries_completed',
            self.canonicalization_queries_completed,
        )
        for name in (
            'batch_stage_node_count',
            'batch_stage_integer_incumbent_objective',
        ):
            value = getattr(self, name)
            if value is not None:
                _require_nonnegative_integer(name, value)
        for name in (
            'batch_stage_primal_bound_hex',
            'batch_stage_dual_bound_hex',
            'batch_stage_mip_gap_hex',
        ):
            value = getattr(self, name)
            if value is not None and not math.isfinite(float.fromhex(value)):
                raise ValueError(f'{name} must encode a finite float')
        if self.batch_stage_solver_status is not None and (
            not isinstance(self.batch_stage_solver_status, int)
            or isinstance(self.batch_stage_solver_status, bool)
        ):
            raise ValueError('batch_stage_solver_status must be an integer')
        if self.status == 'optimal':
            if (
                self.epoch_result is None
                or self.schedule is None
                or self.verification is None
                or self.batch_certificate is None
                or self.proven_batch_count is None
                or self.capped_phase is not None
            ):
                raise ValueError('optimal lexicographic result is incomplete')
            certificate = self.batch_certificate
            selected_digest = schedule_sha256(self.schedule)
            if self.verification.schedule_sha256 != selected_digest:
                raise ValueError('verification refers to a different schedule')
            if certificate.schedule_sha256 != selected_digest:
                raise ValueError('batch certificate refers to a different schedule')
            if certificate.workload_sha256 != self.workload_sha256:
                raise ValueError('batch certificate refers to a different workload')
            if certificate.trees_sha256 != self.trees_sha256:
                raise ValueError('batch certificate refers to different trees')
            if (
                certificate.abstract_profile_sha256
                != self.abstract_profile_sha256
            ):
                raise ValueError('batch certificate refers to a different profile')
            if (
                certificate.epoch_certificate_sha256
                != fixed_tree_milp_certificate_sha256(
                    self.epoch_result.certificate
                )
            ):
                raise ValueError('batch stage refers to a different epoch proof')
            if (
                certificate.optimal_epoch_count
                != self.epoch_result.certificate.optimal_epoch_count
                or certificate.optimal_epoch_count
                != self.verification.epoch_count
                or certificate.optimal_batch_count
                != self.verification.batch_count
                or certificate.optimal_batch_count != self.proven_batch_count
                or certificate.canonical_feasibility_query_count
                != self.canonicalization_queries_completed
            ):
                raise ValueError('lexicographic objectives disagree')
            if any(
                value is not None
                for value in (
                    self.batch_stage_solver_status,
                    self.batch_stage_primal_bound_hex,
                    self.batch_stage_dual_bound_hex,
                    self.batch_stage_mip_gap_hex,
                    self.batch_stage_node_count,
                    self.batch_stage_integer_incumbent_objective,
                )
            ):
                raise ValueError('optimal result contains capped diagnostics')
        else:
            if any(
                value is not None
                for value in (
                    self.schedule,
                    self.verification,
                    self.batch_certificate,
                )
            ):
                raise ValueError('capped result contains an optimality claim')
            if self.capped_phase not in {
                'epoch',
                'batch',
                'canonicalization',
            }:
                raise ValueError('capped result phase is invalid')
            if self.capped_phase == 'epoch':
                if self.epoch_result is not None or self.proven_batch_count is not None:
                    raise ValueError('epoch-capped result overclaims proof')
            elif self.capped_phase == 'batch':
                if self.epoch_result is None or self.proven_batch_count is not None:
                    raise ValueError('batch-capped result proof boundary changed')
                if self.batch_stage_solver_status is None:
                    raise ValueError('batch-capped result lacks diagnostics')
            elif (
                self.epoch_result is None
                or self.proven_batch_count is None
            ):
                raise ValueError(
                    'canonicalization-capped result lacks E/B proofs'
                )
            elif (
                self.batch_stage_solver_status != 0
                or self.batch_stage_integer_incumbent_objective
                != self.proven_batch_count
            ):
                raise ValueError(
                    'canonicalization cap lacks its completed batch proof'
                )

    @property
    def epoch_optimality_proven(self) -> bool:
        return self.epoch_result is not None

    @property
    def batch_optimality_at_epoch_proven(self) -> bool:
        return self.proven_batch_count is not None

    @property
    def canonicalization_completed(self) -> bool:
        return self.status == 'optimal'

    @property
    def optimal_epoch_count(self) -> int | None:
        return (
            None
            if self.epoch_result is None
            else self.epoch_result.certificate.optimal_epoch_count
        )

    @property
    def optimal_batch_count(self) -> int | None:
        return self.proven_batch_count


def lexicographic_milp_result_record(
    result: LexicographicFixedTreeMilpResult,
) -> dict[str, object]:
    return {
        'scope': result.scope,
        'objective': result.objective,
        'status': result.status,
        'inputs': {
            'workload_sha256': result.workload_sha256,
            'trees_sha256': result.trees_sha256,
            'abstract_profile_sha256': result.abstract_profile_sha256,
            'incumbent_schedule_sha256': result.incumbent_schedule_sha256,
        },
        'completed_proofs': {
            'epoch_optimality': result.epoch_optimality_proven,
            'batch_optimality_at_proven_epoch': (
                result.batch_optimality_at_epoch_proven
            ),
            'canonical_witness': result.canonicalization_completed,
        },
        'optimal_epoch_count': result.optimal_epoch_count,
        'optimal_batch_count': result.optimal_batch_count,
        'schedule_sha256': (
            schedule_sha256(result.schedule)
            if result.schedule is not None
            else None
        ),
        'epoch_certificate_sha256': (
            fixed_tree_milp_certificate_sha256(
                result.epoch_result.certificate
            )
            if result.epoch_result is not None
            else None
        ),
        'batch_certificate_sha256': (
            lexicographic_batch_certificate_sha256(result.batch_certificate)
            if result.batch_certificate is not None
            else None
        ),
        'capped_phase': result.capped_phase,
        'capped_reason': (
            result.diagnostic_message if result.status == 'capped' else None
        ),
        'canonicalization_queries_completed': (
            result.canonicalization_queries_completed
        ),
        'capped_batch_stage_diagnostics': {
            'solver_status': result.batch_stage_solver_status,
            'numerical_primal_incumbent_hex': (
                result.batch_stage_primal_bound_hex
            ),
            'numerical_dual_lower_bound_hex': (
                result.batch_stage_dual_bound_hex
            ),
            'numerical_relative_gap_hex': result.batch_stage_mip_gap_hex,
            'node_count': result.batch_stage_node_count,
            'exact_integer_incumbent_objective': (
                result.batch_stage_integer_incumbent_objective
            ),
            'proof_status': 'diagnostic-only-not-an-optimality-certificate',
            'formal_certificate': False,
        },
        'diagnostic_message': result.diagnostic_message,
        'claim_boundary': {
            'fixed_workload_and_trees': True,
            'abstract_profile_only': True,
            'numerical_milp_not_formal_proof': True,
            'capped_means_infeasible': False,
            'variable_tree_optimality_claimed': False,
            'csl_or_physical_wse_claimed': False,
        },
    }


def lexicographic_milp_result_sha256(
    result: LexicographicFixedTreeMilpResult,
) -> str:
    return hashlib.sha256(
        _canonical_bytes(lexicographic_milp_result_record(result))
    ).hexdigest()


def _batch_objective_model(
    artifacts: Any,
    *,
    optimal_epoch_count: int,
) -> _IntegerModel:
    objective = [0] * len(artifacts.integer_model.variable_names)
    for column in artifacts.z_columns.values():
        objective[column] = 1
    fixed_epoch_row = _IntegerRow(
        name='fixed-proven-optimal-epoch-count',
        coefficients=tuple(
            (column, 1)
            for _epoch, column in sorted(artifacts.y_columns.items())
        ),
        lower=optimal_epoch_count,
        upper=optimal_epoch_count,
    )
    return _IntegerModel(
        variable_names=artifacts.integer_model.variable_names,
        objective=tuple(objective),
        rows=artifacts.integer_model.rows + (fixed_epoch_row,),
    )


def _fixed_batch_count_model(
    batch_model: _IntegerModel,
    artifacts: Any,
    *,
    optimal_batch_count: int,
) -> _IntegerModel:
    return _IntegerModel(
        variable_names=batch_model.variable_names,
        objective=(0,) * len(batch_model.variable_names),
        rows=batch_model.rows
        + (
            _IntegerRow(
                name='fixed-proven-optimal-batch-count',
                coefficients=tuple(
                    (column, 1)
                    for column in sorted(artifacts.z_columns.values())
                ),
                lower=optimal_batch_count,
                upper=optimal_batch_count,
            ),
        ),
    )


def _fixed_binary_model(
    model: _IntegerModel,
    *,
    column: int,
    value: int,
    position: int,
) -> _IntegerModel:
    return _IntegerModel(
        variable_names=model.variable_names,
        objective=model.objective,
        rows=model.rows
        + (
            _IntegerRow(
                name=(
                    f'canonical-fix:{position}:{model.variable_names[column]}'
                ),
                coefficients=((column, 1),),
                lower=value,
                upper=value,
            ),
        ),
    )


class _CanonicalizationIncomplete(RuntimeError):
    def __init__(self, message: str, queries_completed: int) -> None:
        super().__init__(message)
        self.queries_completed = queries_completed


@dataclass(frozen=True, slots=True)
class _CanonicalWitness:
    final_model: _IntegerModel
    witness: tuple[int, ...]
    variable_order_sha256: str
    decision_trace_sha256: str
    query_count: int
    zero_count: int
    one_count: int


@dataclass(frozen=True, slots=True)
class _MilpDiagnostics:
    solver_status: int
    primal_bound_hex: str | None
    dual_bound_hex: str | None
    mip_gap_hex: str | None
    node_count: int | None
    integer_incumbent_objective: int | None


def _optional_finite_hex(value: object) -> str | None:
    if value is None:
        return None
    try:
        candidate = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return candidate.hex() if math.isfinite(candidate) else None


def _milp_diagnostics(
    model: _IntegerModel,
    solver_result: Any,
    options: FixedTreeMilpOptions,
) -> _MilpDiagnostics:
    incumbent_objective: int | None = None
    try:
        witness = _rounded_witness(
            model,
            getattr(solver_result, 'x', None),
            tolerance=options.integrality_tolerance,
        )
        incumbent_objective = _replay_integer_rows(model, witness)
    except FixedTreeMilpSoundnessError:
        pass
    raw_nodes = getattr(solver_result, 'mip_node_count', None)
    node_count = (
        int(raw_nodes)
        if isinstance(raw_nodes, (int, float))
        and not isinstance(raw_nodes, bool)
        and math.isfinite(float(raw_nodes))
        and raw_nodes >= 0
        else None
    )
    return _MilpDiagnostics(
        solver_status=int(solver_result.status),
        primal_bound_hex=_optional_finite_hex(
            getattr(solver_result, 'fun', None)
        ),
        dual_bound_hex=_optional_finite_hex(
            getattr(solver_result, 'mip_dual_bound', None)
        ),
        mip_gap_hex=_optional_finite_hex(
            getattr(solver_result, 'mip_gap', None)
        ),
        node_count=node_count,
        integer_incumbent_objective=incumbent_objective,
    )


def _canonicalize_fixed_objectives(
    model: _IntegerModel,
    options: FixedTreeMilpOptions,
    *,
    query_limit: int | None,
) -> _CanonicalWitness:
    '''Prefer zero in model-column order using one feasibility MILP per bit.'''

    variable_order_sha256 = hashlib.sha256(
        _canonical_bytes(
            {
                'method': CANONICAL_WITNESS_METHOD,
                'variable_names': list(model.variable_names),
            }
        )
    ).hexdigest()
    current = model
    decisions: list[int] = []
    trace: list[dict[str, object]] = []
    query_count = 0
    for position, variable_name in enumerate(model.variable_names):
        if query_limit is not None and query_count >= query_limit:
            raise _CanonicalizationIncomplete(
                'canonical feasibility-query limit reached',
                query_count,
            )
        candidate = _fixed_binary_model(
            current,
            column=position,
            value=0,
            position=position,
        )
        candidate_hash = _hash_integer_model(candidate)
        solver_result = _run_milp(candidate, options)
        query_count += 1
        status = int(solver_result.status)
        if status == 0 and bool(solver_result.success):
            gap = float(solver_result.mip_gap)
            primal = float(solver_result.fun)
            dual = float(solver_result.mip_dual_bound)
            if (
                not math.isfinite(gap)
                or gap != 0.0
                or not math.isfinite(primal)
                or not math.isfinite(dual)
                or primal != 0.0
                or dual != 0.0
            ):
                raise _CanonicalizationIncomplete(
                    'canonical zero-feasibility query lacked zero-gap bounds',
                    query_count,
                )
            candidate_witness = _rounded_witness(
                candidate,
                solver_result.x,
                tolerance=options.integrality_tolerance,
            )
            if _replay_integer_rows(candidate, candidate_witness) != 0:
                raise FixedTreeMilpSoundnessError(
                    'canonical feasibility witness has nonzero objective'
                )
            decision = 0
            current = candidate
        elif status == 2 and not bool(solver_result.success):
            decision = 1
            current = _fixed_binary_model(
                current,
                column=position,
                value=1,
                position=position,
            )
        else:
            raise _CanonicalizationIncomplete(
                'HiGHS did not decide canonical zero feasibility: '
                f'status={status}, message={solver_result.message}',
                query_count,
            )
        decisions.append(decision)
        trace.append(
            {
                'position': position,
                'variable_name': variable_name,
                'try_zero_model_sha256': candidate_hash,
                'try_zero_solver_status': status,
                'fixed_value': decision,
                'fixed_prefix_model_sha256': _hash_integer_model(current),
            }
        )
    witness = tuple(decisions)
    if _replay_integer_rows(current, witness) != 0:
        raise FixedTreeMilpSoundnessError(
            'canonical witness fails its exact fixed-objective model'
        )
    decision_trace_sha256 = hashlib.sha256(
        _canonical_bytes(
            {
                'method': CANONICAL_WITNESS_METHOD,
                'variable_order_sha256': variable_order_sha256,
                'decisions': trace,
            }
        )
    ).hexdigest()
    return _CanonicalWitness(
        final_model=current,
        witness=witness,
        variable_order_sha256=variable_order_sha256,
        decision_trace_sha256=decision_trace_sha256,
        query_count=query_count,
        zero_count=witness.count(0),
        one_count=witness.count(1),
    )


def _capped_milp_result(
    *,
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    incumbent: ScheduleIR,
    phase: str,
    message: str,
    epoch_result: FixedTreeMilpResult | None,
    proven_batch_count: int | None = None,
    canonicalization_queries_completed: int = 0,
    batch_stage_diagnostics: _MilpDiagnostics | None = None,
) -> LexicographicFixedTreeMilpResult:
    return LexicographicFixedTreeMilpResult(
        status='capped',
        workload_sha256=workload_sha256(workload),
        trees_sha256=fixed_tree_sha256(workload, trees),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        incumbent_schedule_sha256=schedule_sha256(incumbent),
        epoch_result=epoch_result,
        proven_batch_count=proven_batch_count,
        schedule=None,
        verification=None,
        batch_certificate=None,
        capped_phase=phase,
        canonicalization_queries_completed=(
            canonicalization_queries_completed
        ),
        batch_stage_solver_status=(
            None
            if batch_stage_diagnostics is None
            else batch_stage_diagnostics.solver_status
        ),
        batch_stage_primal_bound_hex=(
            None
            if batch_stage_diagnostics is None
            else batch_stage_diagnostics.primal_bound_hex
        ),
        batch_stage_dual_bound_hex=(
            None
            if batch_stage_diagnostics is None
            else batch_stage_diagnostics.dual_bound_hex
        ),
        batch_stage_mip_gap_hex=(
            None
            if batch_stage_diagnostics is None
            else batch_stage_diagnostics.mip_gap_hex
        ),
        batch_stage_node_count=(
            None
            if batch_stage_diagnostics is None
            else batch_stage_diagnostics.node_count
        ),
        batch_stage_integer_incumbent_objective=(
            None
            if batch_stage_diagnostics is None
            else batch_stage_diagnostics.integer_incumbent_objective
        ),
        diagnostic_message=message,
    )


def _empty_batch_certificate(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    incumbent: ScheduleIR,
    epoch_result: FixedTreeMilpResult,
) -> LexicographicBatchMilpCertificate:
    model_hash = hashlib.sha256(
        _canonical_bytes(
            {
                'schema': LEXICOGRAPHIC_FIXED_TREE_SCHEMA,
                'version': LEXICOGRAPHIC_FIXED_TREE_VERSION,
                'stage': 'batch-at-fixed-zero-epochs',
                'empty_event_set': True,
            }
        )
    ).hexdigest()
    witness_hash = _witness_sha256(model_hash, ())
    variable_order_hash = hashlib.sha256(
        _canonical_bytes(
            {
                'method': CANONICAL_WITNESS_METHOD,
                'variable_names': [],
            }
        )
    ).hexdigest()
    decision_trace_hash = hashlib.sha256(
        _canonical_bytes(
            {
                'method': CANONICAL_WITNESS_METHOD,
                'variable_order_sha256': variable_order_hash,
                'decisions': [],
            }
        )
    ).hexdigest()
    verification = epoch_result.verification
    epoch_certificate = epoch_result.certificate
    return LexicographicBatchMilpCertificate(
        workload_sha256=workload_sha256(workload),
        trees_sha256=fixed_tree_sha256(workload, trees),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        incumbent_schedule_sha256=schedule_sha256(incumbent),
        epoch_certificate_sha256=fixed_tree_milp_certificate_sha256(
            epoch_result.certificate
        ),
        epoch_stage_model_sha256=epoch_result.certificate.model_sha256,
        fixed_horizon_base_model_sha256=model_hash,
        batch_stage_model_sha256=model_hash,
        batch_optimal_witness_sha256=witness_hash,
        canonical_base_model_sha256=model_hash,
        canonical_final_model_sha256=model_hash,
        canonical_variable_order_sha256=variable_order_hash,
        canonical_decision_trace_sha256=decision_trace_hash,
        witness_sha256=witness_hash,
        schedule_sha256=schedule_sha256(epoch_result.schedule),
        optimal_epoch_count=0,
        optimal_batch_count=0,
        event_count=0,
        directed_link_count=0,
        slots_per_epoch=profile.slots_per_epoch,
        variable_count=0,
        constraint_count=0,
        nonzero_count=0,
        scipy_version=epoch_certificate.scipy_version,
        highs_version=epoch_certificate.highs_version,
        epoch_solver_status=epoch_certificate.solver_status,
        batch_solver_status=0,
        batch_solver_message='analytical empty fixed-tree event set',
        batch_solver_node_count=0,
        epoch_primal_bound_hex=epoch_certificate.primal_objective_hex,
        epoch_dual_bound_hex=epoch_certificate.dual_bound_hex,
        epoch_mip_gap_hex=epoch_certificate.mip_gap_hex,
        batch_primal_bound_hex=float(0.0).hex(),
        batch_dual_bound_hex=float(0.0).hex(),
        batch_mip_gap_hex=float(0.0).hex(),
        canonicalization_completed=True,
        canonicalization_method=CANONICAL_WITNESS_METHOD,
        canonical_feasibility_query_count=0,
        canonical_zero_decision_count=0,
        canonical_one_decision_count=0,
        integer_rows_replayed=True,
        verifier_replayed=True,
        verification_scope=verification.scope,
        unverified_wse_features=verification.unverified_wse_features,
    )


def solve_fixed_tree_lexicographic_milp(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    incumbent: ScheduleIR,
    options: FixedTreeMilpOptions | None = None,
    canonicalization_query_limit: int | None = None,
) -> LexicographicFixedTreeMilpResult:
    '''Prove min epochs, min batches at E*, then a canonical witness.

    A solver limit returns ``status='capped'`` without an infeasibility or
    unfinished-stage optimality claim. Replay failures still raise.
    '''

    active_options = FixedTreeMilpOptions() if options is None else options
    if type(active_options) is not FixedTreeMilpOptions:
        raise TypeError('options must be exactly FixedTreeMilpOptions')
    FixedTreeMilpOptions.__post_init__(active_options)
    if canonicalization_query_limit is not None and (
        not isinstance(canonicalization_query_limit, int)
        or isinstance(canonicalization_query_limit, bool)
        or canonicalization_query_limit < 0
    ):
        raise ValueError(
            'canonicalization_query_limit must be a nonnegative integer'
        )
    try:
        epoch_result = solve_fixed_tree_milp(
            workload,
            trees,
            profile,
            incumbent=incumbent,
            options=active_options,
        )
    except FixedTreeMilpIncomplete as error:
        return _capped_milp_result(
            workload=workload,
            trees=trees,
            profile=profile,
            incumbent=incumbent,
            phase='epoch',
            message=str(error),
            epoch_result=None,
        )

    optimal_epochs = epoch_result.certificate.optimal_epoch_count
    if optimal_epochs == 0:
        certificate = _empty_batch_certificate(
            workload,
            trees,
            profile,
            incumbent,
            epoch_result,
        )
        return LexicographicFixedTreeMilpResult(
            status='optimal',
            workload_sha256=workload_sha256(workload),
            trees_sha256=fixed_tree_sha256(workload, trees),
            abstract_profile_sha256=abstract_profile_sha256(profile),
            incumbent_schedule_sha256=schedule_sha256(incumbent),
            epoch_result=epoch_result,
            proven_batch_count=0,
            schedule=epoch_result.schedule,
            verification=epoch_result.verification,
            batch_certificate=certificate,
            capped_phase=None,
            canonicalization_queries_completed=0,
            batch_stage_solver_status=None,
            batch_stage_primal_bound_hex=None,
            batch_stage_dual_bound_hex=None,
            batch_stage_mip_gap_hex=None,
            batch_stage_node_count=None,
            batch_stage_integer_incumbent_objective=None,
            diagnostic_message=(
                'analytical zero-epoch zero-batch canonical optimum'
            ),
        )

    base_artifacts = _build_model(
        workload,
        trees,
        profile,
        horizon=optimal_epochs,
    )
    batch_model = _batch_objective_model(
        base_artifacts,
        optimal_epoch_count=optimal_epochs,
    )
    batch_model_sha256 = _hash_integer_model(batch_model)
    artifacts = replace(
        base_artifacts,
        integer_model=batch_model,
        model_sha256=batch_model_sha256,
    )
    solver_result = _run_milp(batch_model, active_options)
    batch_diagnostics = _milp_diagnostics(
        batch_model,
        solver_result,
        active_options,
    )
    if int(solver_result.status) != 0 or not bool(solver_result.success):
        return _capped_milp_result(
            workload=workload,
            trees=trees,
            profile=profile,
            incumbent=incumbent,
            phase='batch',
            message=(
                'HiGHS did not prove the fixed-epoch batch optimum: '
                f'status={solver_result.status}, message={solver_result.message}'
            ),
            epoch_result=epoch_result,
            batch_stage_diagnostics=batch_diagnostics,
        )
    gap = float(solver_result.mip_gap)
    if not math.isfinite(gap) or gap != 0.0:
        return _capped_milp_result(
            workload=workload,
            trees=trees,
            profile=profile,
            incumbent=incumbent,
            phase='batch',
            message=f'HiGHS returned an invalid batch MIP gap: {gap!r}',
            epoch_result=epoch_result,
            batch_stage_diagnostics=batch_diagnostics,
        )
    witness = _rounded_witness(
        batch_model,
        solver_result.x,
        tolerance=active_options.integrality_tolerance,
    )
    optimal_batches = _replay_integer_rows(batch_model, witness)
    primal = float(solver_result.fun)
    dual = float(solver_result.mip_dual_bound)
    tolerance = active_options.integrality_tolerance
    if (
        not math.isfinite(primal)
        or not math.isfinite(dual)
        or abs(primal - optimal_batches) > tolerance
        or abs(dual - optimal_batches) > tolerance
    ):
        raise FixedTreeMilpSoundnessError(
            'batch-stage solver bounds disagree with exact witness objective'
        )
    batch_optimal_witness_hash = _witness_sha256(
        batch_model_sha256,
        witness,
    )
    canonical_base_model = _fixed_batch_count_model(
        batch_model,
        artifacts,
        optimal_batch_count=optimal_batches,
    )
    canonical_base_model_sha256 = _hash_integer_model(
        canonical_base_model
    )
    try:
        canonical = _canonicalize_fixed_objectives(
            canonical_base_model,
            active_options,
            query_limit=canonicalization_query_limit,
        )
    except _CanonicalizationIncomplete as error:
        return _capped_milp_result(
            workload=workload,
            trees=trees,
            profile=profile,
            incumbent=incumbent,
            phase='canonicalization',
            message=(
                'E* and B* were proven, but canonicalization did not '
                f'complete: {error}'
            ),
            epoch_result=epoch_result,
            proven_batch_count=optimal_batches,
            canonicalization_queries_completed=error.queries_completed,
            batch_stage_diagnostics=batch_diagnostics,
        )
    canonical_final_model_sha256 = _hash_integer_model(
        canonical.final_model
    )
    canonical_witness_hash = _witness_sha256(
        canonical_final_model_sha256,
        canonical.witness,
    )
    canonical_artifacts = replace(
        artifacts,
        integer_model=canonical.final_model,
        model_sha256=canonical_final_model_sha256,
    )
    decoded = _decode_schedule(
        workload=workload,
        trees=trees,
        profile=profile,
        artifacts=canonical_artifacts,
        witness=canonical.witness,
        witness_sha256=canonical_witness_hash,
        objective=optimal_epochs,
    )
    schedule = replace(
        decoded,
        algorithm='fixed-tree-three-stage-lexicographic-highs-v1',
        provenance=tuple(
            sorted(
                (
                    ('batch_model_sha256', batch_model_sha256),
                    (
                        'canonical_decision_trace_sha256',
                        canonical.decision_trace_sha256,
                    ),
                    (
                        'canonical_final_model_sha256',
                        canonical_final_model_sha256,
                    ),
                    ('canonicalization_method', CANONICAL_WITNESS_METHOD),
                    ('objective', LEXICOGRAPHIC_FIXED_TREE_OBJECTIVE),
                    ('optimal_batch_count', str(optimal_batches)),
                    ('optimal_epoch_count', str(optimal_epochs)),
                    ('solver', 'scipy.optimize.milp/HiGHS'),
                    ('witness_sha256', canonical_witness_hash),
                )
            )
        ),
    )
    verification = verify_schedule(schedule, profile=profile)
    if verification.epoch_count != optimal_epochs:
        raise FixedTreeMilpSoundnessError(
            'batch-stage schedule does not use the fixed epoch optimum'
        )
    if verification.batch_count != optimal_batches:
        raise FixedTreeMilpSoundnessError(
            'batch-stage schedule disagrees with exact batch objective'
        )
    active_batches = sum(
        canonical.witness[column]
        for column in canonical_artifacts.z_columns.values()
    )
    if active_batches != optimal_batches:
        raise FixedTreeMilpSoundnessError(
            'active batch variables disagree with replayed objective'
        )
    scipy_version, highs_version = _solver_versions()
    certificate = LexicographicBatchMilpCertificate(
        workload_sha256=workload_sha256(workload),
        trees_sha256=fixed_tree_sha256(workload, trees),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        incumbent_schedule_sha256=schedule_sha256(incumbent),
        epoch_certificate_sha256=fixed_tree_milp_certificate_sha256(
            epoch_result.certificate
        ),
        epoch_stage_model_sha256=epoch_result.certificate.model_sha256,
        fixed_horizon_base_model_sha256=base_artifacts.model_sha256,
        batch_stage_model_sha256=batch_model_sha256,
        batch_optimal_witness_sha256=batch_optimal_witness_hash,
        canonical_base_model_sha256=canonical_base_model_sha256,
        canonical_final_model_sha256=canonical_final_model_sha256,
        canonical_variable_order_sha256=(
            canonical.variable_order_sha256
        ),
        canonical_decision_trace_sha256=(
            canonical.decision_trace_sha256
        ),
        witness_sha256=canonical_witness_hash,
        schedule_sha256=schedule_sha256(schedule),
        optimal_epoch_count=optimal_epochs,
        optimal_batch_count=optimal_batches,
        event_count=len(artifacts.events),
        directed_link_count=len(artifacts.links),
        slots_per_epoch=profile.slots_per_epoch,
        variable_count=len(batch_model.variable_names),
        constraint_count=len(batch_model.rows),
        nonzero_count=batch_model.nonzero_count,
        scipy_version=scipy_version,
        highs_version=highs_version,
        epoch_solver_status=epoch_result.certificate.solver_status,
        batch_solver_status=int(solver_result.status),
        batch_solver_message=str(solver_result.message),
        batch_solver_node_count=int(solver_result.mip_node_count),
        epoch_primal_bound_hex=(
            epoch_result.certificate.primal_objective_hex
        ),
        epoch_dual_bound_hex=epoch_result.certificate.dual_bound_hex,
        epoch_mip_gap_hex=epoch_result.certificate.mip_gap_hex,
        batch_primal_bound_hex=primal.hex(),
        batch_dual_bound_hex=dual.hex(),
        batch_mip_gap_hex=gap.hex(),
        canonicalization_completed=True,
        canonicalization_method=CANONICAL_WITNESS_METHOD,
        canonical_feasibility_query_count=canonical.query_count,
        canonical_zero_decision_count=canonical.zero_count,
        canonical_one_decision_count=canonical.one_count,
        integer_rows_replayed=True,
        verifier_replayed=True,
        verification_scope=verification.scope,
        unverified_wse_features=verification.unverified_wse_features,
    )
    return LexicographicFixedTreeMilpResult(
        status='optimal',
        workload_sha256=workload_sha256(workload),
        trees_sha256=fixed_tree_sha256(workload, trees),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        incumbent_schedule_sha256=schedule_sha256(incumbent),
        epoch_result=epoch_result,
        proven_batch_count=optimal_batches,
        schedule=schedule,
        verification=verification,
        batch_certificate=certificate,
        capped_phase=None,
        canonicalization_queries_completed=canonical.query_count,
        batch_stage_solver_status=None,
        batch_stage_primal_bound_hex=None,
        batch_stage_dual_bound_hex=None,
        batch_stage_mip_gap_hex=None,
        batch_stage_node_count=None,
        batch_stage_integer_incumbent_objective=None,
        diagnostic_message=(
            'both zero-gap objective stages and ordered feasibility '
            'canonicalization passed exact rows and verifier replay'
        ),
    )


@dataclass(frozen=True, slots=True)
class FixedTreeExhaustiveOptions:
    max_events: int = 16
    max_layer_states: int = 250_000
    max_epoch_action_combinations: int = 2_000_000
    max_slot_subsets_per_state: int = 1_000_000

    def __post_init__(self) -> None:
        for name in (
            'max_events',
            'max_layer_states',
            'max_epoch_action_combinations',
            'max_slot_subsets_per_state',
        ):
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise ValueError(f'{name} must be a positive integer')


@dataclass(frozen=True, slots=True)
class _ExactEvent:
    value_id: int
    sender_pe: int
    receiver_pe: int
    payload_words: int
    parent_index: int | None

    @property
    def link(self) -> tuple[int, int]:
        return self.sender_pe, self.receiver_pe


@dataclass(frozen=True, slots=True)
class _ExactBatch:
    slot: int
    sender_pe: int
    receiver_pe: int
    value_ids: tuple[int, ...]
    send_resource: str
    receive_resource: str

    @property
    def key(self) -> tuple[object, ...]:
        return (
            self.slot,
            self.sender_pe,
            self.receiver_pe,
            self.value_ids,
            self.send_resource,
            self.receive_resource,
        )


@dataclass(frozen=True, slots=True)
class _SlotOption:
    event_mask: int
    batches: tuple[_ExactBatch, ...]

    @property
    def key(self) -> tuple[object, ...]:
        return self.event_mask, tuple(batch.key for batch in self.batches)


@dataclass(frozen=True, slots=True)
class _EpochAction:
    event_mask: int
    batches: tuple[_ExactBatch, ...]
    link_batch_counts: tuple[int, ...]

    @property
    def key(self) -> tuple[object, ...]:
        return tuple(batch.key for batch in self.batches)

    def semantic_bytes(self, *, epoch: int) -> bytes:
        return encode_semantic_state_parts_bytes(
            trees=(),
            batches=(
                semantic_batch_record(
                    epoch=epoch,
                    slot=batch.slot,
                    sender_pe=batch.sender_pe,
                    receiver_pe=batch.receiver_pe,
                    value_ids=batch.value_ids,
                    send_resource=batch.send_resource,
                    receive_resource=batch.receive_resource,
                )
                for batch in self.batches
            ),
        )


def _tree_semantic_records(
    trees: tuple[MulticastTree, ...],
) -> tuple[dict[str, object], ...]:
    return tuple(
        semantic_tree_record(
            value_id=tree.value_id,
            root_pe=tree.root_pe,
            terminal_pes=tree.terminal_pes,
            edges=tree.edges,
        )
        for tree in trees
    )


def _semantic_path_bytes(
    trees: tuple[MulticastTree, ...],
    path: tuple[_EpochAction, ...],
) -> bytes:
    return encode_semantic_state_parts_bytes(
        trees=_tree_semantic_records(trees),
        batches=(
            semantic_batch_record(
                epoch=epoch,
                slot=batch.slot,
                sender_pe=batch.sender_pe,
                receiver_pe=batch.receiver_pe,
                value_ids=batch.value_ids,
                send_resource=batch.send_resource,
                receive_resource=batch.receive_resource,
            )
            for epoch, action in enumerate(path)
            for batch in action.batches
        ),
    )


def _semantic_schedule_bytes(schedule: ScheduleIR) -> bytes:
    return encode_semantic_state_parts_bytes(
        trees=_tree_semantic_records(schedule.trees),
        batches=(
            semantic_batch_record(
                epoch=batch.epoch,
                slot=batch.slot,
                sender_pe=batch.sender_pe,
                receiver_pe=batch.receiver_pe,
                value_ids=batch.value_ids,
                send_resource=batch.send_resource,
                receive_resource=batch.receive_resource,
            )
            for batch in schedule.batches
        ),
    )


class _ExhaustiveCap(RuntimeError):
    def __init__(self, reason: str, generated: int = 0) -> None:
        super().__init__(reason)
        self.reason = reason
        self.generated = generated


def _fixed_tree_events(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
) -> tuple[tuple[_ExactEvent, ...], int, int]:
    tree_report = verify_multicast_trees(workload, trees)
    resident_words = [0] * workload.mesh.pe_count
    for demand, nodes in zip(workload.demands, tree_report.nodes_by_value):
        for pe in nodes:
            resident_words[pe] += demand.payload_words
    maximum_resident_words = max(resident_words, default=0)
    raw = tuple(
        sorted(
            (
                tree.value_id,
                sender,
                receiver,
                workload.demands[tree.value_id].payload_words,
            )
            for tree in trees
            for sender, receiver in tree.edges
        )
    )
    incoming = {
        (value_id, receiver): index
        for index, (value_id, _sender, receiver, _payload) in enumerate(raw)
    }
    events: list[_ExactEvent] = []
    for value_id, sender, receiver, payload in raw:
        tree = trees[value_id]
        parent_index = (
            None
            if sender == tree.root_pe
            else incoming.get((value_id, sender))
        )
        if sender != tree.root_pe and parent_index is None:
            raise FixedTreeMilpSoundnessError(
                'verified fixed tree lacks a parent event'
            )
        events.append(
            _ExactEvent(
                value_id=value_id,
                sender_pe=sender,
                receiver_pe=receiver,
                payload_words=payload,
                parent_index=parent_index,
            )
        )
    return (
        tuple(events),
        maximum_resident_words,
        max((event.payload_words for event in events), default=0),
    )


def _resource_inventory(
    profile: AbstractProfile,
    prefix: str,
) -> tuple[str, ...]:
    marker = f'{prefix}:'
    result: list[str] = []
    for name, capacity in profile.resource_capacities:
        if name.startswith(marker) and name[len(marker) :]:
            result.extend([name[len(marker) :]] * capacity)
    return tuple(result)


def _slot_option(
    event_indices: tuple[int, ...],
    events: tuple[_ExactEvent, ...],
    profile: AbstractProfile,
) -> _SlotOption | None:
    by_link: dict[tuple[int, int], list[int]] = defaultdict(list)
    event_mask = 0
    for event_index in event_indices:
        event = events[event_index]
        by_link[event.link].append(event_index)
        event_mask |= 1 << event_index
    if any(
        sum(events[index].payload_words for index in indices)
        > profile.max_batch_words
        for indices in by_link.values()
    ):
        return None
    links = tuple(sorted(by_link))
    outgoing = Counter(sender for sender, _receiver in links)
    incoming = Counter(receiver for _sender, receiver in links)
    send_inventory = _resource_inventory(profile, 'sender')
    receive_inventory = _resource_inventory(profile, 'receiver')
    if any(
        count > profile.max_outgoing_batches_per_pe_slot
        or count > len(send_inventory)
        for count in outgoing.values()
    ):
        return None
    if any(
        count > profile.max_incoming_batches_per_pe_slot
        or count > len(receive_inventory)
        for count in incoming.values()
    ):
        return None
    batches: list[_ExactBatch] = []
    outgoing_rank: Counter[int] = Counter()
    incoming_rank: Counter[int] = Counter()
    for sender, receiver in links:
        batches.append(
            _ExactBatch(
                slot=0,
                sender_pe=sender,
                receiver_pe=receiver,
                value_ids=tuple(
                    sorted(
                        events[index].value_id
                        for index in by_link[(sender, receiver)]
                    )
                ),
                send_resource=send_inventory[outgoing_rank[sender]],
                receive_resource=receive_inventory[incoming_rank[receiver]],
            )
        )
        outgoing_rank[sender] += 1
        incoming_rank[receiver] += 1
    return _SlotOption(event_mask=event_mask, batches=tuple(batches))


def _slot_options(
    ready: tuple[int, ...],
    events: tuple[_ExactEvent, ...],
    profile: AbstractProfile,
    *,
    subset_cap: int,
) -> tuple[_SlotOption, ...]:
    subset_count = (1 << len(ready)) - 1
    if subset_count > subset_cap:
        raise _ExhaustiveCap(
            'slot-subset cap exceeded: '
            f'required={subset_count}, cap={subset_cap}',
            0,
        )
    result: list[_SlotOption] = []
    for local_mask in range(1, 1 << len(ready)):
        selected = tuple(
            ready[bit]
            for bit in range(len(ready))
            if local_mask & (1 << bit)
        )
        option = _slot_option(selected, events, profile)
        if option is not None:
            result.append(option)
    return tuple(sorted(result, key=lambda option: option.key))


def _epoch_actions_exhaustive(
    completed_mask: int,
    events: tuple[_ExactEvent, ...],
    profile: AbstractProfile,
    *,
    directed_links: tuple[tuple[int, int], ...],
    subset_cap: int,
    combination_cap: int,
) -> tuple[tuple[_EpochAction, ...], int]:
    ready = tuple(
        index
        for index, event in enumerate(events)
        if not completed_mask & (1 << index)
        and (
            event.parent_index is None
            or completed_mask & (1 << event.parent_index)
        )
    )
    options = _slot_options(
        ready,
        events,
        profile,
        subset_cap=subset_cap,
    )
    link_index = {
        link: index for index, link in enumerate(directed_links)
    }
    canonical_by_state: dict[
        tuple[int, tuple[int, ...]],
        _EpochAction,
    ] = {}
    selected: list[_SlotOption] = []
    combination_visits = 0

    def visit(start: int, selected_mask: int) -> None:
        nonlocal combination_visits
        if selected:
            for slot_assignment in permutations(selected):
                combination_visits += 1
                if combination_visits > combination_cap:
                    raise _ExhaustiveCap(
                        'epoch-action combination cap exceeded',
                        combination_visits,
                    )
                batches = tuple(
                    sorted(
                        (
                            replace(batch, slot=slot)
                            for slot, option in enumerate(
                                slot_assignment
                            )
                            for batch in option.batches
                        ),
                        key=lambda batch: batch.key,
                    )
                )
                counts = [0] * len(directed_links)
                for batch in batches:
                    counts[
                        link_index[(batch.sender_pe, batch.receiver_pe)]
                    ] += 1
                link_batch_counts = tuple(counts)
                candidate = _EpochAction(
                    selected_mask,
                    batches,
                    link_batch_counts,
                )
                state = (selected_mask, link_batch_counts)
                previous = canonical_by_state.get(state)
                if (
                    previous is None
                    or candidate.semantic_bytes(epoch=0)
                    < previous.semantic_bytes(epoch=0)
                ):
                    canonical_by_state[state] = candidate
        if len(selected) == profile.slots_per_epoch:
            return
        for option_index in range(start, len(options)):
            option = options[option_index]
            if option.event_mask & selected_mask:
                continue
            selected.append(option)
            visit(option_index + 1, selected_mask | option.event_mask)
            selected.pop()

    visit(0, 0)
    return (
        tuple(
            canonical_by_state[state]
            for state in sorted(canonical_by_state)
        ),
        combination_visits,
    )


@dataclass(frozen=True, slots=True)
class FixedTreeLexicographicExhaustiveResult:
    status: str
    workload_sha256: str
    trees_sha256: str
    abstract_profile_sha256: str
    schedule: ScheduleIR | None
    verification: VerificationReport | None
    optimal_epoch_count: int | None
    optimal_batch_count: int | None
    optimal_maximum_directed_link_batches: int | None
    explored_layer_state_count: int
    expanded_layer_state_count: int
    generated_epoch_action_combination_count: int
    frontier_state_counts: tuple[int, ...]
    capped_reason: str | None
    full_fixed_tree_a2_objective_oracle: bool = True
    objective: str = EXHAUSTIVE_FIXED_TREE_A2_OBJECTIVE
    scope: str = EXHAUSTIVE_LEXICOGRAPHIC_SCOPE

    def __post_init__(self) -> None:
        for name in (
            'workload_sha256',
            'trees_sha256',
            'abstract_profile_sha256',
        ):
            _require_sha256(name, getattr(self, name))
        if type(self.status) is not str or self.status not in {
            'optimal',
            'infeasible',
            'capped',
        }:
            raise ValueError('exhaustive lexicographic status is invalid')
        for name in (
            'explored_layer_state_count',
            'expanded_layer_state_count',
            'generated_epoch_action_combination_count',
        ):
            _require_nonnegative_integer(name, getattr(self, name))
        if (
            type(self.frontier_state_counts) is not tuple
            or any(
                type(value) is not int or value < 0
                for value in self.frontier_state_counts
            )
        ):
            raise ValueError(
                'frontier_state_counts must be a tuple of nonnegative integers'
            )
        if self.capped_reason is not None and type(self.capped_reason) is not str:
            raise TypeError('capped_reason must be exactly str or None')
        if (
            type(self.objective) is not str
            or self.objective != EXHAUSTIVE_FIXED_TREE_A2_OBJECTIVE
        ):
            raise ValueError('exhaustive objective changed')
        if self.full_fixed_tree_a2_objective_oracle is not True:
            raise ValueError(
                'exhaustive result lost full fixed-tree A2 objective scope'
            )
        if (
            type(self.scope) is not str
            or self.scope != EXHAUSTIVE_LEXICOGRAPHIC_SCOPE
        ):
            raise ValueError('exhaustive proof scope changed')
        if self.status == 'optimal':
            if (
                type(self.schedule) is not ScheduleIR
                or type(self.verification) is not VerificationReport
                or self.optimal_epoch_count is None
                or self.optimal_batch_count is None
                or self.optimal_maximum_directed_link_batches is None
                or self.capped_reason is not None
            ):
                raise ValueError('optimal exhaustive result is incomplete')
            _require_nonnegative_integer(
                'optimal_epoch_count',
                self.optimal_epoch_count,
            )
            _require_nonnegative_integer(
                'optimal_batch_count',
                self.optimal_batch_count,
            )
            _require_nonnegative_integer(
                'optimal_maximum_directed_link_batches',
                self.optimal_maximum_directed_link_batches,
            )
            ScheduleIR.__post_init__(self.schedule)
            exact_schedule_sha256 = schedule_sha256(self.schedule)
            observed_link_counts = Counter(
                (batch.sender_pe, batch.receiver_pe)
                for batch in self.schedule.batches
            )
            if (
                self.workload_sha256
                != workload_sha256(self.schedule.workload)
                or self.trees_sha256
                != fixed_tree_sha256(
                    self.schedule.workload,
                    self.schedule.trees,
                )
                or self.abstract_profile_sha256
                != self.schedule.abstract_profile_sha256
                or self.verification.schedule_sha256
                != exact_schedule_sha256
                or self.verification.abstract_profile_sha256
                != self.abstract_profile_sha256
                or self.verification.epoch_count != self.optimal_epoch_count
                or self.verification.batch_count != self.optimal_batch_count
                or max(observed_link_counts.values(), default=0)
                != self.optimal_maximum_directed_link_batches
            ):
                raise ValueError(
                    'exhaustive schedule and directed-link objectives disagree'
                )
        elif any(
            value is not None
            for value in (
                self.schedule,
                self.verification,
                self.optimal_epoch_count,
                self.optimal_batch_count,
                self.optimal_maximum_directed_link_batches,
            )
        ):
            raise ValueError('non-optimal exhaustive result contains a claim')
        if self.status == 'capped' and not self.capped_reason:
            raise ValueError('capped exhaustive result lacks a reason')
        if self.status != 'capped' and self.capped_reason is not None:
            raise ValueError('uncapped exhaustive result has a cap reason')

def exhaustive_lexicographic_result_record(
    result: FixedTreeLexicographicExhaustiveResult,
) -> dict[str, object]:
    if type(result) is not FixedTreeLexicographicExhaustiveResult:
        raise TypeError(
            'result must be exactly FixedTreeLexicographicExhaustiveResult'
        )
    FixedTreeLexicographicExhaustiveResult.__post_init__(result)
    return {
        'scope': result.scope,
        'objective': result.objective,
        'status': result.status,
        'inputs': {
            'workload_sha256': result.workload_sha256,
            'trees_sha256': result.trees_sha256,
            'abstract_profile_sha256': result.abstract_profile_sha256,
        },
        'optimal_epoch_count': result.optimal_epoch_count,
        'optimal_batch_count': result.optimal_batch_count,
        'optimal_maximum_directed_link_batches': (
            result.optimal_maximum_directed_link_batches
        ),
        'full_fixed_tree_a2_objective_oracle': (
            result.full_fixed_tree_a2_objective_oracle
        ),
        'schedule_sha256': (
            schedule_sha256(result.schedule)
            if result.schedule is not None
            else None
        ),
        'explored_layer_state_count': result.explored_layer_state_count,
        'expanded_layer_state_count': result.expanded_layer_state_count,
        'generated_epoch_action_combination_count': (
            result.generated_epoch_action_combination_count
        ),
        'frontier_state_counts': list(result.frontier_state_counts),
        'capped_reason': result.capped_reason,
        'proof_method': (
            'complete-layered-fixed-tree-event-and-directed-link-vector-'
            'dynamic-programming-v2'
        ),
        'witness_selection': (
            'minimum-total-batches-then-minimum-maximum-directed-link-'
            'batches-then-exact-a2-semantic-state-bytes-v2'
        ),
        'claim_boundary': {
            'fixed_workload_and_trees': True,
            'abstract_profile_only': True,
            'full_fixed_tree_a2_objective_oracle': (
                result.full_fixed_tree_a2_objective_oracle
            ),
            'payload_word_hops_fixed_tree_invariant': True,
            'transit_resident_words_fixed_tree_invariant': True,
            'capped_means_infeasible': False,
            'variable_tree_optimality_claimed': False,
            'milp_canonical_witness_identity_claimed': False,
            'csl_or_physical_wse_claimed': False,
        },
    }


def exhaustive_lexicographic_result_sha256(
    result: FixedTreeLexicographicExhaustiveResult,
) -> str:
    return hashlib.sha256(
        _canonical_bytes(exhaustive_lexicographic_result_record(result))
    ).hexdigest()


def _exhaustive_terminal_result(
    *,
    status: str,
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    explored: int,
    expanded: int,
    generated: int,
    frontier_counts: tuple[int, ...],
    reason: str | None,
) -> FixedTreeLexicographicExhaustiveResult:
    return FixedTreeLexicographicExhaustiveResult(
        status=status,
        workload_sha256=workload_sha256(workload),
        trees_sha256=fixed_tree_sha256(workload, trees),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        schedule=None,
        verification=None,
        optimal_epoch_count=None,
        optimal_batch_count=None,
        optimal_maximum_directed_link_batches=None,
        explored_layer_state_count=explored,
        expanded_layer_state_count=expanded,
        generated_epoch_action_combination_count=generated,
        frontier_state_counts=frontier_counts,
        capped_reason=reason if status == 'capped' else None,
    )


def _schedule_from_actions(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    actions: tuple[_EpochAction, ...],
) -> ScheduleIR:
    batches = tuple(
        sorted(
            (
                TransferBatch(
                    epoch=epoch,
                    slot=batch.slot,
                    sender_pe=batch.sender_pe,
                    receiver_pe=batch.receiver_pe,
                    value_ids=batch.value_ids,
                    send_resource=batch.send_resource,
                    receive_resource=batch.receive_resource,
                )
                for epoch, action in enumerate(actions)
                for batch in action.batches
            ),
            key=lambda batch: batch.sort_key,
        )
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=batches,
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='fixed-tree-exhaustive-full-a2-objective-dp-v2',
        provenance=(
            ('objective', EXHAUSTIVE_FIXED_TREE_A2_OBJECTIVE),
            (
                'proof',
                'complete-layered-event-mask-link-vector-dynamic-program',
            ),
        ),
    )
    verify_schedule(schedule, profile=profile)
    return schedule


def solve_fixed_tree_lexicographic_exhaustive(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    options: FixedTreeExhaustiveOptions | None = None,
) -> FixedTreeLexicographicExhaustiveResult:
    '''Independently prove the lexicographic optimum for a tiny fixed tree.'''

    active_options = FixedTreeExhaustiveOptions() if options is None else options
    if type(active_options) is not FixedTreeExhaustiveOptions:
        raise TypeError('options must be exactly FixedTreeExhaustiveOptions')
    FixedTreeExhaustiveOptions.__post_init__(active_options)
    events, maximum_resident_words, maximum_payload = _fixed_tree_events(
        workload,
        trees,
    )
    if len(events) > active_options.max_events:
        return _exhaustive_terminal_result(
            status='capped',
            workload=workload,
            trees=trees,
            profile=profile,
            explored=1,
            expanded=0,
            generated=0,
            frontier_counts=(1,),
            reason=(
                f'event count {len(events)} exceeds cap '
                f'{active_options.max_events}'
            ),
        )
    if (
        maximum_resident_words > profile.max_resident_words_per_pe
        or maximum_payload > profile.max_batch_words
        or (
            events
            and (
                not _resource_inventory(profile, 'sender')
                or not _resource_inventory(profile, 'receiver')
            )
        )
    ):
        return _exhaustive_terminal_result(
            status='infeasible',
            workload=workload,
            trees=trees,
            profile=profile,
            explored=1,
            expanded=0,
            generated=0,
            frontier_counts=(1,),
            reason=None,
        )
    if not events:
        schedule = _schedule_from_actions(workload, trees, profile, ())
        verification = verify_schedule(schedule, profile=profile)
        return FixedTreeLexicographicExhaustiveResult(
            status='optimal',
            workload_sha256=workload_sha256(workload),
            trees_sha256=fixed_tree_sha256(workload, trees),
            abstract_profile_sha256=abstract_profile_sha256(profile),
            schedule=schedule,
            verification=verification,
            optimal_epoch_count=0,
            optimal_batch_count=0,
            optimal_maximum_directed_link_batches=0,
            explored_layer_state_count=1,
            expanded_layer_state_count=0,
            generated_epoch_action_combination_count=0,
            frontier_state_counts=(1,),
            capped_reason=None,
        )

    directed_links = tuple(sorted({event.link for event in events}))
    zero_vector = (0,) * len(directed_links)
    goal = (1 << len(events)) - 1
    current: dict[
        tuple[int, tuple[int, ...]],
        tuple[_EpochAction, ...],
    ] = {(0, zero_vector): ()}
    explored = 1
    expanded = 0
    generated = 0
    frontier_counts = [1]
    depth = 0
    while current:
        next_by_mask: dict[
            int,
            tuple[
                int,
                dict[tuple[int, ...], tuple[_EpochAction, ...]],
            ],
        ] = {}
        for state_key in sorted(current):
            expanded += 1
            state, cumulative_vector = state_key
            path = current[state_key]
            try:
                actions, visits = _epoch_actions_exhaustive(
                    state,
                    events,
                    profile,
                    directed_links=directed_links,
                    subset_cap=active_options.max_slot_subsets_per_state,
                    combination_cap=(
                        active_options.max_epoch_action_combinations
                        - generated
                    ),
                )
            except _ExhaustiveCap as error:
                generated += error.generated
                return _exhaustive_terminal_result(
                    status='capped',
                    workload=workload,
                    trees=trees,
                    profile=profile,
                    explored=explored,
                    expanded=expanded,
                    generated=generated,
                    frontier_counts=tuple(frontier_counts),
                    reason=error.reason,
                )
            generated += visits
            for action in actions:
                next_state = state | action.event_mask
                next_vector = tuple(
                    before + increment
                    for before, increment in zip(
                        cumulative_vector,
                        action.link_batch_counts,
                        strict=True,
                    )
                )
                candidate_cost = sum(next_vector)
                candidate_path = path + (action,)
                previous_mask = next_by_mask.get(next_state)
                if (
                    previous_mask is None
                    or candidate_cost < previous_mask[0]
                ):
                    next_by_mask[next_state] = (
                        candidate_cost,
                        {next_vector: candidate_path},
                    )
                    continue
                if candidate_cost > previous_mask[0]:
                    continue
                retained_paths = previous_mask[1]
                previous_path = retained_paths.get(next_vector)
                if (
                    previous_path is None
                    or _semantic_path_bytes(trees, candidate_path)
                    < _semantic_path_bytes(trees, previous_path)
                ):
                    retained_paths[next_vector] = candidate_path
        next_layer = {
            (event_mask, vector): retained_paths[vector]
            for event_mask in sorted(next_by_mask)
            for vector in sorted(next_by_mask[event_mask][1])
            for retained_paths in (next_by_mask[event_mask][1],)
        }
        depth += 1
        frontier_counts.append(len(next_layer))
        explored += len(next_layer)
        if len(next_layer) > active_options.max_layer_states:
            return _exhaustive_terminal_result(
                status='capped',
                workload=workload,
                trees=trees,
                profile=profile,
                explored=explored,
                expanded=expanded,
                generated=generated,
                frontier_counts=tuple(frontier_counts),
                reason=(
                    'retained layer-state cap exceeded: '
                    f'retained={len(next_layer)}, '
                    f'cap={active_options.max_layer_states}'
                ),
            )
        goal_entries = tuple(
            (vector, path)
            for (event_mask, vector), path in next_layer.items()
            if event_mask == goal
        )
        if goal_entries:
            optimal_vector, path = min(
                goal_entries,
                key=lambda item: (
                    sum(item[0]),
                    max(item[0], default=0),
                    _semantic_path_bytes(trees, item[1]),
                ),
            )
            optimal_batches = sum(optimal_vector)
            optimal_maximum_link_batches = max(
                optimal_vector,
                default=0,
            )
            schedule = _schedule_from_actions(workload, trees, profile, path)
            verification = verify_schedule(schedule, profile=profile)
            observed_link_counts = Counter(
                (batch.sender_pe, batch.receiver_pe)
                for batch in schedule.batches
            )
            if (
                verification.epoch_count != depth
                or verification.batch_count != optimal_batches
                or max(observed_link_counts.values(), default=0)
                != optimal_maximum_link_batches
                or _semantic_schedule_bytes(schedule)
                != _semantic_path_bytes(trees, path)
            ):
                raise FixedTreeMilpSoundnessError(
                    'exhaustive DP reconstruction disagrees with objectives'
                )
            return FixedTreeLexicographicExhaustiveResult(
                status='optimal',
                workload_sha256=workload_sha256(workload),
                trees_sha256=fixed_tree_sha256(workload, trees),
                abstract_profile_sha256=abstract_profile_sha256(profile),
                schedule=schedule,
                verification=verification,
                optimal_epoch_count=depth,
                optimal_batch_count=optimal_batches,
                optimal_maximum_directed_link_batches=(
                    optimal_maximum_link_batches
                ),
                explored_layer_state_count=explored,
                expanded_layer_state_count=expanded,
                generated_epoch_action_combination_count=generated,
                frontier_state_counts=tuple(frontier_counts),
                capped_reason=None,
            )
        current = next_layer

    return _exhaustive_terminal_result(
        status='infeasible',
        workload=workload,
        trees=trees,
        profile=profile,
        explored=explored,
        expanded=expanded,
        generated=generated,
        frontier_counts=tuple(frontier_counts),
        reason=None,
    )


@dataclass(frozen=True, slots=True)
class LexicographicAgreementReport:
    '''Hash-bound agreement between the MILP and exhaustive proof paths.'''

    workload_sha256: str
    trees_sha256: str
    abstract_profile_sha256: str
    optimal_epoch_count: int
    optimal_batch_count: int
    milp_result_sha256: str
    exhaustive_result_sha256: str
    milp_schedule_sha256: str
    exhaustive_schedule_sha256: str
    objectives_agree: bool = True
    schedules_need_not_match: bool = True
    scope: str = (
        'independent-milp-and-complete-event-state-dp-objective-agreement-v1'
    )

    def __post_init__(self) -> None:
        for name in (
            'workload_sha256',
            'trees_sha256',
            'abstract_profile_sha256',
            'milp_result_sha256',
            'exhaustive_result_sha256',
            'milp_schedule_sha256',
            'exhaustive_schedule_sha256',
        ):
            _require_sha256(name, getattr(self, name))
        _require_nonnegative_integer(
            'optimal_epoch_count', self.optimal_epoch_count
        )
        _require_nonnegative_integer(
            'optimal_batch_count', self.optimal_batch_count
        )
        if self.objectives_agree is not True:
            raise ValueError('agreement report cannot encode disagreement')
        if self.schedules_need_not_match is not True:
            raise ValueError('agreement report schedule boundary changed')


def lexicographic_agreement_record(
    report: LexicographicAgreementReport,
) -> dict[str, object]:
    return {
        'scope': report.scope,
        'inputs': {
            'workload_sha256': report.workload_sha256,
            'trees_sha256': report.trees_sha256,
            'abstract_profile_sha256': report.abstract_profile_sha256,
        },
        'objective': LEXICOGRAPHIC_EPOCH_BATCH_OBJECTIVE,
        'optimal_epoch_count': report.optimal_epoch_count,
        'optimal_batch_count': report.optimal_batch_count,
        'milp_result_sha256': report.milp_result_sha256,
        'exhaustive_result_sha256': report.exhaustive_result_sha256,
        'milp_schedule_sha256': report.milp_schedule_sha256,
        'exhaustive_schedule_sha256': report.exhaustive_schedule_sha256,
        'objectives_agree': report.objectives_agree,
        'schedules_need_not_match': report.schedules_need_not_match,
        'claim_boundary': {
            'both_oracles_completed_optimally': True,
            'fixed_workload_and_trees': True,
            'abstract_profile_only': True,
            'formal_solver_proof_claimed': False,
            'schedule_identity_required': False,
            'csl_or_physical_wse_claimed': False,
        },
    }


def lexicographic_agreement_sha256(
    report: LexicographicAgreementReport,
) -> str:
    return hashlib.sha256(
        _canonical_bytes(lexicographic_agreement_record(report))
    ).hexdigest()


def verify_lexicographic_agreement(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    milp_result: LexicographicFixedTreeMilpResult,
    exhaustive_result: FixedTreeLexicographicExhaustiveResult,
) -> LexicographicAgreementReport:
    '''Replay both optimal results and require equal objective pairs.'''

    if milp_result.status != 'optimal':
        raise LexicographicAgreementError('MILP result is not optimal')
    if exhaustive_result.status != 'optimal':
        raise LexicographicAgreementError('exhaustive result is not optimal')
    expected_inputs = (
        workload_sha256(workload),
        fixed_tree_sha256(workload, trees),
        abstract_profile_sha256(profile),
    )
    if (
        milp_result.workload_sha256,
        milp_result.trees_sha256,
        milp_result.abstract_profile_sha256,
    ) != expected_inputs:
        raise LexicographicAgreementError(
            'MILP result is bound to different inputs'
        )
    if (
        exhaustive_result.workload_sha256,
        exhaustive_result.trees_sha256,
        exhaustive_result.abstract_profile_sha256,
    ) != expected_inputs:
        raise LexicographicAgreementError(
            'exhaustive result is bound to different inputs'
        )
    milp_schedule = milp_result.schedule
    exhaustive_schedule = exhaustive_result.schedule
    if milp_schedule is None or exhaustive_schedule is None:
        raise LexicographicAgreementError(
            'optimal result is missing its schedule'
        )
    for name, schedule in (
        ('MILP', milp_schedule),
        ('exhaustive', exhaustive_schedule),
    ):
        if schedule.workload != workload or schedule.trees != trees:
            raise LexicographicAgreementError(
                f'{name} schedule is bound to different inputs'
            )
    milp_replay = verify_schedule(milp_schedule, profile=profile)
    exhaustive_replay = verify_schedule(exhaustive_schedule, profile=profile)
    if milp_replay != milp_result.verification:
        raise LexicographicAgreementError(
            'MILP verifier replay differs from the stored report'
        )
    if exhaustive_replay != exhaustive_result.verification:
        raise LexicographicAgreementError(
            'exhaustive verifier replay differs from the stored report'
        )
    milp_objective = (
        milp_result.optimal_epoch_count,
        milp_result.optimal_batch_count,
    )
    exhaustive_objective = (
        exhaustive_result.optimal_epoch_count,
        exhaustive_result.optimal_batch_count,
    )
    if milp_objective != (
        milp_replay.epoch_count,
        milp_replay.batch_count,
    ):
        raise LexicographicAgreementError(
            'MILP objective differs from verifier replay'
        )
    if exhaustive_objective != (
        exhaustive_replay.epoch_count,
        exhaustive_replay.batch_count,
    ):
        raise LexicographicAgreementError(
            'exhaustive objective differs from verifier replay'
        )
    if milp_objective != exhaustive_objective:
        raise LexicographicAgreementError(
            'MILP and exhaustive objective pairs disagree'
        )
    epochs, batches = milp_objective
    if epochs is None or batches is None:
        raise LexicographicAgreementError('optimal objective is absent')
    return LexicographicAgreementReport(
        workload_sha256=expected_inputs[0],
        trees_sha256=expected_inputs[1],
        abstract_profile_sha256=expected_inputs[2],
        optimal_epoch_count=epochs,
        optimal_batch_count=batches,
        milp_result_sha256=lexicographic_milp_result_sha256(milp_result),
        exhaustive_result_sha256=(
            exhaustive_lexicographic_result_sha256(exhaustive_result)
        ),
        milp_schedule_sha256=schedule_sha256(milp_schedule),
        exhaustive_schedule_sha256=schedule_sha256(exhaustive_schedule),
    )


__all__ = [
    'CANONICAL_WITNESS_METHOD',
    'EXHAUSTIVE_FIXED_TREE_A2_OBJECTIVE',
    'EXHAUSTIVE_LEXICOGRAPHIC_SCOPE',
    'LEXICOGRAPHIC_BATCH_OPTIMALITY_SCOPE',
    'LEXICOGRAPHIC_EPOCH_BATCH_OBJECTIVE',
    'LEXICOGRAPHIC_FIXED_TREE_OBJECTIVE',
    'LEXICOGRAPHIC_FULL_OPTIMALITY_SCOPE',
    'LEXICOGRAPHIC_FIXED_TREE_SCHEMA',
    'LEXICOGRAPHIC_FIXED_TREE_SCOPE',
    'LEXICOGRAPHIC_FIXED_TREE_VERSION',
    'FixedTreeExhaustiveOptions',
    'FixedTreeLexicographicExhaustiveResult',
    'LexicographicAgreementError',
    'LexicographicAgreementReport',
    'LexicographicBatchMilpCertificate',
    'LexicographicFixedTreeMilpResult',
    'exhaustive_lexicographic_result_record',
    'exhaustive_lexicographic_result_sha256',
    'lexicographic_agreement_record',
    'lexicographic_agreement_sha256',
    'lexicographic_batch_certificate_record',
    'lexicographic_batch_certificate_sha256',
    'lexicographic_milp_result_record',
    'lexicographic_milp_result_sha256',
    'solve_fixed_tree_lexicographic_exhaustive',
    'solve_fixed_tree_lexicographic_milp',
    'verify_lexicographic_agreement',
]
