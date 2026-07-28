'''Deterministic bounded portfolio over A1.1 backward fixed-tree schedulers.

The portfolio evaluates declared admission policies at bounded horizons and
selects only independently verified schedules.  Candidate order is
lexicographic in occupied epochs, batch count, used steps, requested horizon,
schedule digest, and policy identity.  Selection is exact only over the
explicitly evaluated bounded portfolio.  A failed construction is a heuristic
failure, never an infeasibility proof.
'''

from __future__ import annotations

from dataclasses import dataclass

from .batch_bounds import (
    FixedTreeBatchLowerBoundReport,
    compute_fixed_tree_batch_lower_bounds,
)
from .bounds import LowerBoundReport, compute_lower_bounds
from .frontier import build_tree_operations
from .frontier_v2 import (
    ADMISSION_POLICIES,
    DEFAULT_A11_PACKING_LIMITS,
    BackwardAttempt,
    BackwardPrimitiveAudit,
    BackwardSchedulerConfig,
    attempt_fixed_tree_horizon_backward,
)
from .ir import (
    MAX_IR_EPOCHS,
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    WorkloadIR,
    schedule_sha256,
    workload_sha256,
)
from .packing import PackingLimits
from .precedence import (
    FixedBatchPrecedenceCertificate,
    FixedBatchPrecedenceReport,
    build_fixed_batch_precedence_certificate,
    fixed_batch_precedence_certificate_sha256,
    verify_fixed_batch_precedence_certificate,
)
from .search_audit import fixed_tree_set_sha256
from .verify import VerificationReport


A11_PORTFOLIO_ALGORITHM = 'fixed-tree-backward-frontier-portfolio-a1.1-v2'
A11_SELECTION_SCOPE = (
    'verified-schedules-from-evaluated-bounded-requested-horizon-and-'
    'admission-policy-portfolio-only-v1'
)
A11_SELECTION_OBJECTIVE = (
    'min-occupied-epochs-then-batches-then-used-steps-then-requested-'
    'horizon-then-schedule-sha256-then-policy-over-evaluated-bounded-'
    'portfolio-v2'
)
DEFAULT_A11_SECONDARY_SLACK_HORIZONS = 4

SECONDARY_WINDOW_COMPLETED = 'completed'
SECONDARY_WINDOW_TRUNCATED_BY_CONFIGURED_CAP = (
    'truncated-by-configured-horizon-cap'
)
SECONDARY_WINDOW_TRUNCATED_BY_IR_LIMIT = 'truncated-by-ir-epoch-limit'
SECONDARY_WINDOW_NOT_OPENED = 'not-opened-no-feasible-attempt'
SECONDARY_WINDOW_STATUSES = (
    SECONDARY_WINDOW_COMPLETED,
    SECONDARY_WINDOW_TRUNCATED_BY_CONFIGURED_CAP,
    SECONDARY_WINDOW_TRUNCATED_BY_IR_LIMIT,
    SECONDARY_WINDOW_NOT_OPENED,
)

SEARCH_CAP_CONFIGURED = 'configured-max-horizon-expansions'
SEARCH_CAP_IR_LIMIT = 'max-ir-epochs'
SEARCH_CAP_REASONS = (SEARCH_CAP_CONFIGURED, SEARCH_CAP_IR_LIMIT)

_FEASIBLE_STOP_REASON_BY_WINDOW_STATUS = {
    SECONDARY_WINDOW_COMPLETED: 'bounded-secondary-window-completed',
    SECONDARY_WINDOW_TRUNCATED_BY_CONFIGURED_CAP: (
        'bounded-secondary-window-truncated-by-configured-cap'
    ),
    SECONDARY_WINDOW_TRUNCATED_BY_IR_LIMIT: (
        'bounded-secondary-window-truncated-by-ir-limit'
    ),
}


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in '0123456789abcdef' for character in value)
    )


@dataclass(frozen=True, slots=True)
class A11SearchConfig:
    '''Deterministic horizon and policy portfolio; no wall-time budget.'''

    max_horizon_expansions: int = 64
    secondary_slack_horizons: int = DEFAULT_A11_SECONDARY_SLACK_HORIZONS
    admission_policies: tuple[str, ...] = ADMISSION_POLICIES
    packing_limits: PackingLimits = DEFAULT_A11_PACKING_LIMITS
    algorithm_id: str = A11_PORTFOLIO_ALGORITHM

    def __post_init__(self) -> None:
        if (
            not isinstance(self.max_horizon_expansions, int)
            or isinstance(self.max_horizon_expansions, bool)
            or self.max_horizon_expansions < 0
        ):
            raise ValueError('max_horizon_expansions must be nonnegative')
        if (
            not isinstance(self.secondary_slack_horizons, int)
            or isinstance(self.secondary_slack_horizons, bool)
            or self.secondary_slack_horizons < 0
        ):
            raise ValueError('secondary_slack_horizons must be nonnegative')
        if (
            not isinstance(self.admission_policies, tuple)
            or not self.admission_policies
            or self.admission_policies
            != tuple(dict.fromkeys(self.admission_policies))
            or any(policy not in ADMISSION_POLICIES for policy in self.admission_policies)
        ):
            raise ValueError('admission_policies must be unique supported policies')
        if not isinstance(self.packing_limits, PackingLimits):
            raise TypeError('packing_limits must be PackingLimits')
        if self.algorithm_id != A11_PORTFOLIO_ALGORITHM:
            raise ValueError('unsupported A1.1 portfolio algorithm')


@dataclass(frozen=True, slots=True)
class A11AttemptRecord:
    '''Canonical summary of one policy/horizon construction attempt.'''

    attempt_index: int
    requested_horizon: int
    admission_policy: str
    status: str
    failure_kind: str | None
    epoch_count: int | None
    batch_count: int | None
    used_step_count: int | None
    schedule_sha256: str | None
    primitive_audit: BackwardPrimitiveAudit

    def __post_init__(self) -> None:
        if (
            not isinstance(self.attempt_index, int)
            or isinstance(self.attempt_index, bool)
            or self.attempt_index < 0
        ):
            raise ValueError('attempt index must be nonnegative')
        if (
            not isinstance(self.requested_horizon, int)
            or isinstance(self.requested_horizon, bool)
            or self.requested_horizon < 0
        ):
            raise ValueError('requested horizon must be nonnegative')
        if self.admission_policy not in ADMISSION_POLICIES:
            raise ValueError('attempt admission policy is unsupported')
        if self.status == 'feasible':
            if self.failure_kind is not None:
                raise ValueError('feasible attempt has a failure kind')
            if any(
                value is None
                for value in (
                    self.epoch_count,
                    self.batch_count,
                    self.used_step_count,
                    self.schedule_sha256,
                )
            ):
                raise ValueError('feasible attempt summary is incomplete')
            assert self.epoch_count is not None
            if self.epoch_count > self.requested_horizon:
                raise ValueError('attempt epochs exceed requested horizon')
            assert self.batch_count is not None
            assert self.used_step_count is not None
            if self.batch_count < 0 or self.used_step_count < 0:
                raise ValueError('feasible attempt metrics must be nonnegative')
            if not _is_sha256(self.schedule_sha256):
                raise ValueError('feasible attempt schedule digest is invalid')
        elif self.status == 'failed':
            if not self.failure_kind:
                raise ValueError('failed attempt lacks a failure kind')
            if any(
                value is not None
                for value in (
                    self.epoch_count,
                    self.batch_count,
                    self.used_step_count,
                    self.schedule_sha256,
                )
            ):
                raise ValueError('failed attempt contains schedule metrics')
        else:
            raise ValueError('attempt status is invalid')
        if self.primitive_audit.admission_policy != self.admission_policy:
            raise ValueError('attempt policy differs from primitive audit')


@dataclass(frozen=True, slots=True)
class A11ClaimBoundary:
    '''Machine-readable exclusions for the A1.1 host-side result.'''

    abstract_profile_only: bool = True
    fixed_placement_and_trees: bool = True
    bounded_evaluated_portfolio_selection_optimality_claimed: bool = True
    heuristic_failure_proves_infeasibility: bool = False
    general_schedule_optimality_claimed: bool = False
    batch_count_optimality_claimed: bool = False
    global_variable_tree_optimality_claimed: bool = False
    csl_image_legality_claimed: bool = False
    fabric_simulator_execution_claimed: bool = False
    physical_wse_performance_claimed: bool = False

    def __post_init__(self) -> None:
        if (
            self.abstract_profile_only is not True
            or self.fixed_placement_and_trees is not True
            or self.bounded_evaluated_portfolio_selection_optimality_claimed
            is not True
            or self.heuristic_failure_proves_infeasibility is not False
            or self.general_schedule_optimality_claimed is not False
            or self.batch_count_optimality_claimed is not False
            or self.global_variable_tree_optimality_claimed is not False
            or self.csl_image_legality_claimed is not False
            or self.fabric_simulator_execution_claimed is not False
            or self.physical_wse_performance_claimed is not False
        ):
            raise ValueError('A1.1 claim boundary changed')


@dataclass(frozen=True, slots=True)
class A11CompileResult:
    '''Selected verifier-backed incumbent plus bounds and causal certificate.'''

    status: str
    schedule: ScheduleIR | None
    verification: VerificationReport | None
    lower_bounds: LowerBoundReport
    batch_lower_bounds: FixedTreeBatchLowerBoundReport
    precedence_certificate: FixedBatchPrecedenceCertificate | None
    precedence_report: FixedBatchPrecedenceReport | None
    attempts: tuple[A11AttemptRecord, ...]
    selected_admission_policy: str | None
    selected_requested_horizon: int | None
    first_feasible_requested_horizon: int | None
    last_evaluated_requested_horizon: int | None
    search_horizon_cap: int
    search_horizon_cap_reason: str
    secondary_slack_horizons: int
    secondary_horizon_target: int | None
    secondary_horizon_window_status: str
    matched_epoch_lower_bound: bool
    stop_reason: str
    operation_count: int
    selection_objective: str = A11_SELECTION_OBJECTIVE
    selection_scope: str = A11_SELECTION_SCOPE
    claim_boundary: A11ClaimBoundary = A11ClaimBoundary()

    def __post_init__(self) -> None:
        if self.selection_objective != A11_SELECTION_OBJECTIVE:
            raise ValueError('A1.1 selection objective changed')
        if self.selection_scope != A11_SELECTION_SCOPE:
            raise ValueError('A1.1 selection scope changed')
        if (
            not isinstance(self.operation_count, int)
            or isinstance(self.operation_count, bool)
            or self.operation_count < 0
        ):
            raise ValueError('A1.1 operation count is invalid')
        if (
            not isinstance(self.search_horizon_cap, int)
            or isinstance(self.search_horizon_cap, bool)
            or not 0 <= self.search_horizon_cap <= MAX_IR_EPOCHS
        ):
            raise ValueError('A1.1 search horizon cap is invalid')
        if self.search_horizon_cap_reason not in SEARCH_CAP_REASONS:
            raise ValueError('A1.1 search horizon cap reason is invalid')
        if (
            not isinstance(self.secondary_slack_horizons, int)
            or isinstance(self.secondary_slack_horizons, bool)
            or self.secondary_slack_horizons < 0
        ):
            raise ValueError('A1.1 secondary slack is invalid')
        if self.secondary_horizon_window_status not in (
            SECONDARY_WINDOW_STATUSES
        ):
            raise ValueError('A1.1 secondary-window status is invalid')
        optional_horizons = (
            self.selected_requested_horizon,
            self.first_feasible_requested_horizon,
            self.last_evaluated_requested_horizon,
            self.secondary_horizon_target,
        )
        if any(
            value is not None
            and (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 0
            )
            for value in optional_horizons
        ):
            raise ValueError('A1.1 result contains an invalid horizon')
        if tuple(record.attempt_index for record in self.attempts) != tuple(
            range(len(self.attempts))
        ):
            raise ValueError('A1.1 attempt indices are not contiguous')
        if any(
            attempt.requested_horizon > self.search_horizon_cap
            for attempt in self.attempts
        ):
            raise ValueError('A1.1 attempt exceeds the search horizon cap')
        observed_last = (
            self.attempts[-1].requested_horizon if self.attempts else None
        )
        if self.last_evaluated_requested_horizon != observed_last:
            raise ValueError('A1.1 last evaluated horizon is inconsistent')
        epoch_lower_bound = self.lower_bounds.minimum_abstract_profile_epochs
        if epoch_lower_bound is None:
            raise ValueError('A1.1 result lacks an epoch lower bound')
        observed_horizons = tuple(
            sorted({attempt.requested_horizon for attempt in self.attempts})
        )
        if observed_horizons:
            assert self.last_evaluated_requested_horizon is not None
            expected_horizons = tuple(
                range(
                    epoch_lower_bound,
                    self.last_evaluated_requested_horizon + 1,
                )
            )
            if observed_horizons != expected_horizons:
                raise ValueError('A1.1 evaluated horizons are not contiguous')
            policy_orders = tuple(
                tuple(
                    attempt.admission_policy
                    for attempt in self.attempts
                    if attempt.requested_horizon == horizon
                )
                for horizon in observed_horizons
            )
            if any(order != policy_orders[0] for order in policy_orders[1:]):
                raise ValueError('A1.1 policy portfolio differs across horizons')
        if any(
            attempt.status == 'feasible'
            and (
                attempt.epoch_count is None
                or attempt.epoch_count < epoch_lower_bound
            )
            for attempt in self.attempts
        ):
            raise ValueError('A1.1 feasible attempt is below the epoch bound')
        if self.operation_count != self.batch_lower_bounds.tree_edge_operation_count:
            raise ValueError('A1.1 operation count differs from batch-bound input')
        if (
            self.lower_bounds.workload_sha256
            != self.batch_lower_bounds.workload_sha256
        ):
            raise ValueError(
                'epoch bounds refer to different workload or batch bounds '
                'refer to different workload'
            )
        if (
            self.lower_bounds.abstract_profile_id
            != self.batch_lower_bounds.abstract_profile_id
        ):
            raise ValueError(
                'epoch bounds use a different profile ID or batch bounds '
                'use a different profile ID'
            )
        if (
            self.lower_bounds.abstract_profile_sha256
            != self.batch_lower_bounds.abstract_profile_sha256
        ):
            raise ValueError(
                'epoch bounds refer to different profile or batch bounds '
                'refer to different profile'
            )
        if (
            self.lower_bounds.fixed_tree_set_sha256
            != self.batch_lower_bounds.fixed_tree_set_sha256
        ):
            raise ValueError(
                'epoch bounds refer to different fixed trees or batch bounds '
                'refer to different fixed trees'
            )
        if self.status == 'feasible':
            if any(
                value is None
                for value in (
                    self.schedule,
                    self.verification,
                    self.precedence_certificate,
                    self.precedence_report,
                    self.selected_admission_policy,
                    self.selected_requested_horizon,
                    self.first_feasible_requested_horizon,
                    self.last_evaluated_requested_horizon,
                    self.secondary_horizon_target,
                )
            ):
                raise ValueError('feasible A1.1 result is incomplete')
            assert self.schedule is not None
            assert self.verification is not None
            assert self.precedence_certificate is not None
            assert self.precedence_report is not None
            assert self.selected_admission_policy is not None
            assert self.selected_requested_horizon is not None
            assert self.first_feasible_requested_horizon is not None
            assert self.last_evaluated_requested_horizon is not None
            assert self.secondary_horizon_target is not None
            feasible_attempts = tuple(
                attempt
                for attempt in self.attempts
                if attempt.status == 'feasible'
            )
            if not feasible_attempts:
                raise ValueError('feasible A1.1 result has no feasible attempt')
            selected_digest = schedule_sha256(self.schedule)
            if self.verification.schedule_sha256 != selected_digest:
                raise ValueError(
                    'verification refers to a different selected schedule'
                )
            if (
                self.verification.abstract_profile_sha256
                != self.schedule.abstract_profile_sha256
            ):
                raise ValueError(
                    'verification refers to a different selected profile'
                )
            if self.verification.batch_count != len(self.schedule.batches):
                raise ValueError(
                    'verification batch count differs from selected schedule'
                )
            certificate = self.precedence_certificate
            precedence = self.precedence_report
            if certificate.schedule_sha256 != selected_digest:
                raise ValueError(
                    'precedence certificate refers to a different schedule'
                )
            if precedence.schedule_sha256 != selected_digest:
                raise ValueError(
                    'precedence report refers to a different schedule'
                )
            expected_certificate_digest = (
                fixed_batch_precedence_certificate_sha256(certificate)
            )
            if precedence.certificate_sha256 != expected_certificate_digest:
                raise ValueError(
                    'precedence report refers to a different certificate'
                )
            if (
                certificate.batch_count != len(self.schedule.batches)
                or precedence.batch_count != certificate.batch_count
            ):
                raise ValueError(
                    'precedence batch counts differ from selected schedule'
                )
            if (
                precedence.scope != certificate.scope
                or precedence.dependency_edge_count
                != certificate.dependency_edge_count
                or precedence.path_batch_ids != certificate.path_batch_ids
                or precedence.path_length_batches
                != certificate.path_length_batches
                or precedence.minimum_causal_epochs
                != certificate.minimum_causal_epochs
            ):
                raise ValueError(
                    'precedence report differs from its certificate'
                )
            try:
                replayed_precedence = (
                    verify_fixed_batch_precedence_certificate(
                        self.schedule,
                        certificate,
                    )
                )
            except ValueError as error:
                raise ValueError(
                    'precedence certificate fails independent replay '
                    'against selected schedule'
                ) from error
            if precedence != replayed_precedence:
                raise ValueError(
                    'precedence report differs from independent replay'
                )
            expected_first = min(
                attempt.requested_horizon for attempt in feasible_attempts
            )
            if self.first_feasible_requested_horizon != expected_first:
                raise ValueError('A1.1 first feasible horizon is inconsistent')
            expected_target = (
                expected_first + self.secondary_slack_horizons
            )
            if self.secondary_horizon_target != expected_target:
                raise ValueError('A1.1 secondary horizon target is inconsistent')
            expected_last = min(expected_target, self.search_horizon_cap)
            if self.last_evaluated_requested_horizon != expected_last:
                raise ValueError('A1.1 secondary horizon window is incomplete')
            if expected_target <= self.search_horizon_cap:
                expected_window_status = SECONDARY_WINDOW_COMPLETED
            elif self.search_horizon_cap_reason == SEARCH_CAP_IR_LIMIT:
                expected_window_status = SECONDARY_WINDOW_TRUNCATED_BY_IR_LIMIT
            else:
                expected_window_status = (
                    SECONDARY_WINDOW_TRUNCATED_BY_CONFIGURED_CAP
                )
            if self.secondary_horizon_window_status != expected_window_status:
                raise ValueError('A1.1 secondary-window status is inconsistent')
            if self.stop_reason != _FEASIBLE_STOP_REASON_BY_WINDOW_STATUS[
                expected_window_status
            ]:
                raise ValueError('feasible A1.1 stop reason is invalid')
            expected_match = self.verification.epoch_count == epoch_lower_bound
            if self.matched_epoch_lower_bound != expected_match:
                raise ValueError('epoch lower-bound match flag is inconsistent')
            if (
                self.verification.batch_count
                < self.batch_lower_bounds.strongest_batch_count_lower_bound
            ):
                raise ValueError('verified batches are below the batch lower bound')
            bound_workload_sha256 = workload_sha256(self.schedule.workload)
            bound_profile_sha256 = self.schedule.abstract_profile_sha256
            bound_tree_set_sha256 = fixed_tree_set_sha256(
                self.schedule.workload,
                self.schedule.trees,
            )
            if (
                self.batch_lower_bounds.workload_sha256
                != bound_workload_sha256
            ):
                raise ValueError('batch bounds refer to a different workload')
            if (
                self.batch_lower_bounds.abstract_profile_sha256
                != bound_profile_sha256
            ):
                raise ValueError('batch bounds refer to a different profile')
            if (
                self.batch_lower_bounds.fixed_tree_set_sha256
                != bound_tree_set_sha256
            ):
                raise ValueError('batch bounds refer to different fixed trees')
            if (
                self.batch_lower_bounds.abstract_profile_id
                != self.verification.abstract_profile_id
            ):
                raise ValueError('batch bounds use a different profile ID')
            if self.lower_bounds.workload_sha256 != bound_workload_sha256:
                raise ValueError('epoch bounds refer to a different workload')
            if (
                self.lower_bounds.abstract_profile_sha256
                != bound_profile_sha256
            ):
                raise ValueError('epoch bounds refer to a different profile')
            if (
                self.lower_bounds.fixed_tree_set_sha256
                != bound_tree_set_sha256
            ):
                raise ValueError('epoch bounds refer to different fixed trees')
            if (
                self.lower_bounds.abstract_profile_id
                != self.verification.abstract_profile_id
            ):
                raise ValueError('epoch bounds use a different profile ID')
            expected_attempt = min(
                feasible_attempts,
                key=_attempt_record_selection_key,
            )
            if (
                expected_attempt.admission_policy
                != self.selected_admission_policy
                or expected_attempt.requested_horizon
                != self.selected_requested_horizon
                or expected_attempt.schedule_sha256 != selected_digest
                or expected_attempt.epoch_count != self.verification.epoch_count
                or expected_attempt.batch_count != self.verification.batch_count
                or expected_attempt.used_step_count
                != self.verification.used_step_count
            ):
                raise ValueError(
                    'selected schedule is not the bounded-portfolio minimum'
                )
        elif self.status == 'no-incumbent':
            if any(
                value is not None
                for value in (
                    self.schedule,
                    self.verification,
                    self.precedence_certificate,
                    self.precedence_report,
                    self.selected_admission_policy,
                    self.selected_requested_horizon,
                    self.first_feasible_requested_horizon,
                    self.secondary_horizon_target,
                )
            ):
                raise ValueError('no-incumbent A1.1 result contains evidence')
            if self.matched_epoch_lower_bound:
                raise ValueError('no-incumbent result matches a lower bound')
            if self.stop_reason != 'bounded-portfolio-exhausted':
                raise ValueError('no-incumbent stop reason is invalid')
            if any(attempt.status == 'feasible' for attempt in self.attempts):
                raise ValueError('no-incumbent result contains a feasible attempt')
            if (
                self.secondary_horizon_window_status
                != SECONDARY_WINDOW_NOT_OPENED
            ):
                raise ValueError('no-incumbent secondary window was opened')
            expected_last = (
                self.search_horizon_cap
                if self.search_horizon_cap >= epoch_lower_bound
                else None
            )
            if self.last_evaluated_requested_horizon != expected_last:
                raise ValueError('no-incumbent search did not exhaust its cap')
        else:
            raise ValueError('A1.1 compile status is invalid')


def a11_search_configuration_record(config: A11SearchConfig) -> dict[str, object]:
    '''Return a canonical JSON-compatible record of all search switches.'''

    return {
        'algorithm_id': config.algorithm_id,
        'selection_objective': A11_SELECTION_OBJECTIVE,
        'selection_scope': A11_SELECTION_SCOPE,
        'max_horizon_expansions': config.max_horizon_expansions,
        'secondary_slack_horizons': config.secondary_slack_horizons,
        'admission_policies': list(config.admission_policies),
        'packing_limits': {
            'max_exact_capacity_words': (
                config.packing_limits.max_exact_capacity_words
            ),
            'max_exact_items': config.packing_limits.max_exact_items,
            'max_exact_transitions': (
                config.packing_limits.max_exact_transitions
            ),
            'max_candidates': config.packing_limits.max_candidates,
        },
        'horizon_policy': (
            'epoch-lower-bound-upward-to-first-feasible-then-secondary-'
            'slack-within-total-configured-and-ir-cap-v2'
        ),
        'schedule_digest_tie_break_preceded_by_requested_horizon': True,
        'selection_optimality_scope': (
            'evaluated-bounded-verified-candidates-only'
        ),
        'failed_attempt_is_infeasibility_proof': False,
        'milp_used': False,
    }


def _attempt_record(
    attempt: BackwardAttempt,
    *,
    attempt_index: int,
    admission_policy: str,
) -> A11AttemptRecord:
    if attempt.status == 'feasible':
        assert attempt.schedule is not None
        assert attempt.verification is not None
        return A11AttemptRecord(
            attempt_index=attempt_index,
            requested_horizon=attempt.horizon,
            admission_policy=admission_policy,
            status='feasible',
            failure_kind=None,
            epoch_count=attempt.verification.epoch_count,
            batch_count=attempt.verification.batch_count,
            used_step_count=attempt.verification.used_step_count,
            schedule_sha256=schedule_sha256(attempt.schedule),
            primitive_audit=attempt.primitive_audit,
        )
    assert attempt.failure is not None
    return A11AttemptRecord(
        attempt_index=attempt_index,
        requested_horizon=attempt.horizon,
        admission_policy=admission_policy,
        status='failed',
        failure_kind=attempt.failure.kind,
        epoch_count=None,
        batch_count=None,
        used_step_count=None,
        schedule_sha256=None,
        primitive_audit=attempt.primitive_audit,
    )


def _selection_key(attempt: BackwardAttempt) -> tuple[object, ...]:
    assert attempt.schedule is not None
    assert attempt.verification is not None
    return (
        attempt.verification.epoch_count,
        attempt.verification.batch_count,
        attempt.verification.used_step_count,
        attempt.horizon,
        schedule_sha256(attempt.schedule),
        attempt.primitive_audit.admission_policy,
    )


def _attempt_record_selection_key(
    attempt: A11AttemptRecord,
) -> tuple[object, ...]:
    if attempt.status != 'feasible':
        raise ValueError('cannot rank a failed A1.1 attempt')
    assert attempt.epoch_count is not None
    assert attempt.batch_count is not None
    assert attempt.used_step_count is not None
    assert attempt.schedule_sha256 is not None
    return (
        attempt.epoch_count,
        attempt.batch_count,
        attempt.used_step_count,
        attempt.requested_horizon,
        attempt.schedule_sha256,
        attempt.admission_policy,
    )


def compile_fixed_trees_a11(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    config: A11SearchConfig | None = None,
) -> A11CompileResult:
    '''Select exactly over a bounded verified portfolio, never globally.'''

    active_config = config or A11SearchConfig()
    if not isinstance(active_config, A11SearchConfig):
        raise TypeError('config must be A11SearchConfig')
    operations = build_tree_operations(workload, trees)
    lower_bounds = compute_lower_bounds(workload, trees=trees, profile=profile)
    lower_bound = lower_bounds.minimum_abstract_profile_epochs
    if lower_bound is None:
        raise AssertionError('profile-aware fixed-tree epoch bound is absent')
    batch_lower_bounds = compute_fixed_tree_batch_lower_bounds(
        workload,
        trees,
        profile,
    )
    attempts: list[A11AttemptRecord] = []
    feasible_attempts: list[BackwardAttempt] = []
    first_feasible_horizon: int | None = None
    secondary_horizon_target: int | None = None
    configured_horizon_cap = (
        lower_bound + active_config.max_horizon_expansions
    )
    if configured_horizon_cap <= MAX_IR_EPOCHS:
        maximum_horizon = configured_horizon_cap
        search_cap_reason = SEARCH_CAP_CONFIGURED
    else:
        maximum_horizon = MAX_IR_EPOCHS
        search_cap_reason = SEARCH_CAP_IR_LIMIT
    for horizon in range(lower_bound, maximum_horizon + 1):
        feasible_at_horizon: list[BackwardAttempt] = []
        for policy in active_config.admission_policies:
            attempt = attempt_fixed_tree_horizon_backward(
                workload,
                trees,
                profile,
                horizon=horizon,
                config=BackwardSchedulerConfig(
                    packing_limits=active_config.packing_limits,
                    admission_policy=policy,
                ),
            )
            attempts.append(
                _attempt_record(
                    attempt,
                    attempt_index=len(attempts),
                    admission_policy=policy,
                )
            )
            if attempt.status == 'feasible':
                assert attempt.verification is not None
                if attempt.verification.epoch_count < lower_bound:
                    raise AssertionError(
                        'verified A1.1 schedule is below the epoch lower bound'
                    )
                feasible_at_horizon.append(attempt)
                feasible_attempts.append(attempt)
        if feasible_at_horizon and first_feasible_horizon is None:
            first_feasible_horizon = horizon
            secondary_horizon_target = (
                horizon + active_config.secondary_slack_horizons
            )
        if (
            secondary_horizon_target is not None
            and horizon >= min(secondary_horizon_target, maximum_horizon)
        ):
            break

    last_evaluated_horizon = (
        attempts[-1].requested_horizon if attempts else None
    )
    if not feasible_attempts:
        return A11CompileResult(
            status='no-incumbent',
            schedule=None,
            verification=None,
            lower_bounds=lower_bounds,
            batch_lower_bounds=batch_lower_bounds,
            precedence_certificate=None,
            precedence_report=None,
            attempts=tuple(attempts),
            selected_admission_policy=None,
            selected_requested_horizon=None,
            first_feasible_requested_horizon=None,
            last_evaluated_requested_horizon=last_evaluated_horizon,
            search_horizon_cap=maximum_horizon,
            search_horizon_cap_reason=search_cap_reason,
            secondary_slack_horizons=(
                active_config.secondary_slack_horizons
            ),
            secondary_horizon_target=None,
            secondary_horizon_window_status=SECONDARY_WINDOW_NOT_OPENED,
            matched_epoch_lower_bound=False,
            stop_reason='bounded-portfolio-exhausted',
            operation_count=len(operations),
        )

    selected = min(feasible_attempts, key=_selection_key)
    assert first_feasible_horizon is not None
    assert secondary_horizon_target is not None
    if secondary_horizon_target <= maximum_horizon:
        secondary_window_status = SECONDARY_WINDOW_COMPLETED
    elif search_cap_reason == SEARCH_CAP_IR_LIMIT:
        secondary_window_status = SECONDARY_WINDOW_TRUNCATED_BY_IR_LIMIT
    else:
        secondary_window_status = (
            SECONDARY_WINDOW_TRUNCATED_BY_CONFIGURED_CAP
        )
    assert selected.schedule is not None
    assert selected.verification is not None
    certificate = build_fixed_batch_precedence_certificate(selected.schedule)
    precedence_report = verify_fixed_batch_precedence_certificate(
        selected.schedule,
        certificate,
    )
    matched = selected.verification.epoch_count == lower_bound
    return A11CompileResult(
        status='feasible',
        schedule=selected.schedule,
        verification=selected.verification,
        lower_bounds=lower_bounds,
        batch_lower_bounds=batch_lower_bounds,
        precedence_certificate=certificate,
        precedence_report=precedence_report,
        attempts=tuple(attempts),
        selected_admission_policy=(
            selected.primitive_audit.admission_policy
        ),
        selected_requested_horizon=selected.horizon,
        first_feasible_requested_horizon=first_feasible_horizon,
        last_evaluated_requested_horizon=last_evaluated_horizon,
        search_horizon_cap=maximum_horizon,
        search_horizon_cap_reason=search_cap_reason,
        secondary_slack_horizons=active_config.secondary_slack_horizons,
        secondary_horizon_target=secondary_horizon_target,
        secondary_horizon_window_status=secondary_window_status,
        matched_epoch_lower_bound=matched,
        stop_reason=_FEASIBLE_STOP_REASON_BY_WINDOW_STATUS[
            secondary_window_status
        ],
        operation_count=len(operations),
    )


__all__ = [
    'A11_PORTFOLIO_ALGORITHM',
    'A11_SELECTION_OBJECTIVE',
    'A11_SELECTION_SCOPE',
    'A11AttemptRecord',
    'A11ClaimBoundary',
    'A11CompileResult',
    'A11SearchConfig',
    'DEFAULT_A11_SECONDARY_SLACK_HORIZONS',
    'a11_search_configuration_record',
    'compile_fixed_trees_a11',
]
