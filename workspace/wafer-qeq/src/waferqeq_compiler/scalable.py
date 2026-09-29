'''Bounded scalable search over fixed-tree causal-frontier schedules.'''

from __future__ import annotations

from dataclasses import dataclass

from .bounds import LowerBoundReport, compute_lower_bounds
from .frontier import (
    FRONTIER_ALGORITHM,
    FrontierAttempt,
    attempt_fixed_tree_horizon,
    build_tree_operations,
)
from .ir import (
    MAX_IR_EPOCHS,
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from .precedence import (
    FixedBatchPrecedenceCertificate,
    FixedBatchPrecedenceReport,
    build_fixed_batch_precedence_certificate,
    verify_fixed_batch_precedence_certificate,
)
from .search_audit import (
    SearchAttemptAudit,
    SearchAudit,
    fixed_tree_set_sha256,
    search_configuration_sha256,
)
from .verify import VerificationReport


@dataclass(frozen=True, slots=True)
class ScalableSearchConfig:
    '''Deterministic A1 search limits; wall-time budgets are intentionally later.'''

    max_horizon_attempts: int = 64
    stop_after_first_failed_descent: bool = True
    algorithm_id: str = FRONTIER_ALGORITHM

    def __post_init__(self) -> None:
        if (
            not isinstance(self.max_horizon_attempts, int)
            or isinstance(self.max_horizon_attempts, bool)
            or self.max_horizon_attempts < 0
        ):
            raise ValueError('max_horizon_attempts must be nonnegative')
        if not isinstance(
            self.stop_after_first_failed_descent, bool
        ):
            raise TypeError(
                'stop_after_first_failed_descent must be boolean'
            )
        if not isinstance(self.algorithm_id, str) or not self.algorithm_id:
            raise ValueError('algorithm_id must be nonempty')
        if self.algorithm_id != FRONTIER_ALGORITHM:
            raise ValueError('A1 supports only the frozen frontier algorithm')


@dataclass(frozen=True, slots=True)
class ScalableCompileResult:
    '''Verified incumbent plus lower bound, precedence proof, and search audit.'''

    status: str
    schedule: ScheduleIR | None
    verification: VerificationReport | None
    lower_bounds: LowerBoundReport
    precedence_certificate: FixedBatchPrecedenceCertificate | None
    precedence_report: FixedBatchPrecedenceReport | None
    audit: SearchAudit
    matched_lower_bound: bool

    def __post_init__(self) -> None:
        if self.status not in {'feasible', 'no-incumbent'}:
            raise ValueError('scalable compile result status is invalid')
        if self.status == 'feasible':
            if (
                self.schedule is None
                or self.verification is None
                or self.precedence_certificate is None
                or self.precedence_report is None
            ):
                raise ValueError('feasible scalable result is incomplete')
        elif any(
            entry is not None
            for entry in (
                self.schedule,
                self.verification,
                self.precedence_certificate,
                self.precedence_report,
            )
        ):
            raise ValueError('no-incumbent result contains schedule evidence')
        if self.matched_lower_bound and self.status != 'feasible':
            raise ValueError('no-incumbent result cannot match a lower bound')


def scalable_search_configuration_record(
    config: ScalableSearchConfig,
) -> dict[str, object]:
    return {
        'algorithm_id': config.algorithm_id,
        'max_horizon_attempts': config.max_horizon_attempts,
        'stop_after_first_failed_descent': (
            config.stop_after_first_failed_descent
        ),
        'initial_incumbent_policy': (
            'causal-frontier-operation-count-horizon-without-deadline-pruning'
        ),
        'descent_policy': 'one-epoch-at-a-time-causal-tail-deadlines',
        'milp_used': False,
    }


def _attempt_audit(
    attempt: FrontierAttempt,
    *,
    attempt_index: int,
    phase: str,
) -> SearchAttemptAudit:
    if attempt.status == 'feasible':
        assert attempt.schedule is not None
        assert attempt.verification is not None
        return SearchAttemptAudit(
            attempt_index=attempt_index,
            phase=phase,
            requested_horizon=attempt.horizon,
            status='feasible',
            epoch_count=attempt.verification.epoch_count,
            batch_count=attempt.verification.batch_count,
            schedule_sha256=schedule_sha256(attempt.schedule),
            failure_kind=None,
            remaining_operation_count=0,
        )
    assert attempt.failure is not None
    return SearchAttemptAudit(
        attempt_index=attempt_index,
        phase=phase,
        requested_horizon=attempt.horizon,
        status='failed',
        epoch_count=None,
        batch_count=None,
        schedule_sha256=None,
        failure_kind=attempt.failure.kind,
        remaining_operation_count=(
            attempt.failure.remaining_operation_count
        ),
    )


def _audit(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    config: ScalableSearchConfig,
    lower_bound: int,
    operation_count: int,
    attempts: list[SearchAttemptAudit],
    *,
    status: str,
    stop_reason: str,
    incumbent: FrontierAttempt | None,
) -> SearchAudit:
    incumbent_schedule_digest = None
    incumbent_epoch_count = None
    if incumbent is not None:
        assert incumbent.schedule is not None
        assert incumbent.verification is not None
        incumbent_schedule_digest = schedule_sha256(incumbent.schedule)
        incumbent_epoch_count = incumbent.verification.epoch_count
    return SearchAudit(
        workload_sha256=workload_sha256(workload),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        fixed_tree_set_sha256=fixed_tree_set_sha256(workload, trees),
        configuration_sha256=search_configuration_sha256(
            scalable_search_configuration_record(config)
        ),
        lower_bound_epochs=lower_bound,
        operation_count=operation_count,
        status=status,
        stop_reason=stop_reason,
        incumbent_schedule_sha256=incumbent_schedule_digest,
        incumbent_epoch_count=incumbent_epoch_count,
        attempts=tuple(attempts),
    )


def _assert_incumbent_respects_lower_bound(
    incumbent: FrontierAttempt,
    lower_bound: int,
) -> None:
    '''Fail closed if independently verified evidence contradicts a bound.'''

    if incumbent.status != 'feasible':
        return
    assert incumbent.verification is not None
    if incumbent.verification.epoch_count < lower_bound:
        raise AssertionError(
            'verified incumbent epoch count is below the computed lower bound'
        )


def compile_fixed_trees(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    config: ScalableSearchConfig | None = None,
) -> ScalableCompileResult:
    '''Build an incumbent and descend horizons without false infeasibility claims.'''

    active_config = config or ScalableSearchConfig()
    operations = build_tree_operations(workload, trees)
    lower_bounds = compute_lower_bounds(
        workload,
        trees=trees,
        profile=profile,
    )
    lower_bound = lower_bounds.minimum_abstract_profile_epochs
    if lower_bound is None:
        raise AssertionError('profile-aware fixed-tree bound is absent')

    initial = attempt_fixed_tree_horizon(
        workload,
        trees,
        profile,
        horizon=min(len(operations), MAX_IR_EPOCHS),
        enforce_deadlines=False,
    )
    attempts = [
        _attempt_audit(
            initial,
            attempt_index=0,
            phase='initial-incumbent',
        )
    ]
    if initial.status == 'failed':
        audit = _audit(
            workload,
            trees,
            profile,
            active_config,
            lower_bound,
            len(operations),
            attempts,
            status='no-incumbent',
            stop_reason='initial-frontier-attempt-failed',
            incumbent=None,
        )
        return ScalableCompileResult(
            status='no-incumbent',
            schedule=None,
            verification=None,
            lower_bounds=lower_bounds,
            precedence_certificate=None,
            precedence_report=None,
            audit=audit,
            matched_lower_bound=False,
        )

    incumbent = initial
    assert incumbent.verification is not None
    _assert_incumbent_respects_lower_bound(incumbent, lower_bound)
    target = incumbent.verification.epoch_count - 1
    descent_attempts = 0
    stop_reason = 'matched-lower-bound'
    while target >= lower_bound:
        if descent_attempts >= active_config.max_horizon_attempts:
            stop_reason = 'horizon-attempt-limit'
            break
        candidate = attempt_fixed_tree_horizon(
            workload,
            trees,
            profile,
            horizon=target,
            enforce_deadlines=True,
        )
        attempts.append(
            _attempt_audit(
                candidate,
                attempt_index=len(attempts),
                phase='horizon-descent',
            )
        )
        descent_attempts += 1
        if candidate.status == 'feasible':
            _assert_incumbent_respects_lower_bound(candidate, lower_bound)
            incumbent = candidate
            assert incumbent.verification is not None
            target = incumbent.verification.epoch_count - 1
            continue
        stop_reason = 'heuristic-horizon-failure'
        if active_config.stop_after_first_failed_descent:
            break
        target -= 1
    else:
        stop_reason = 'horizon-range-exhausted-without-proof'

    assert incumbent.schedule is not None
    assert incumbent.verification is not None
    certificate = build_fixed_batch_precedence_certificate(
        incumbent.schedule
    )
    precedence_report = verify_fixed_batch_precedence_certificate(
        incumbent.schedule,
        certificate,
    )
    matched_lower_bound = (
        incumbent.verification.epoch_count == lower_bound
    )
    if matched_lower_bound:
        stop_reason = 'matched-lower-bound'
    audit = _audit(
        workload,
        trees,
        profile,
        active_config,
        lower_bound,
        len(operations),
        attempts,
        status='feasible',
        stop_reason=stop_reason,
        incumbent=incumbent,
    )
    return ScalableCompileResult(
        status='feasible',
        schedule=incumbent.schedule,
        verification=incumbent.verification,
        lower_bounds=lower_bounds,
        precedence_certificate=certificate,
        precedence_report=precedence_report,
        audit=audit,
        matched_lower_bound=matched_lower_bound,
    )
