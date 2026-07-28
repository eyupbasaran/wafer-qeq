'''Canonical non-optimality audit records for scalable CMPS search.

An audit binds inputs, configuration, attempts, and the returned incumbent.
It is replay metadata, not a proof that a failed horizon is infeasible or that
the incumbent is globally optimal.
'''

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any

from .ir import (
    MAX_IR_EPOCHS,
    MulticastTree,
    WorkloadIR,
    workload_sha256,
)


SEARCH_AUDIT_SCHEMA = 'waferqeq.cmps-scalable-search-audit'
SEARCH_AUDIT_VERSION = 1
SEARCH_AUDIT_SCOPE = 'fixed-placement-fixed-trees-heuristic-search-v1'
_FEASIBLE_STOP_REASONS = frozenset(
    {
        'matched-lower-bound',
        'horizon-attempt-limit',
        'heuristic-horizon-failure',
        'horizon-range-exhausted-without-proof',
    }
)


def _canonical_bytes(record: Any) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def _require_sha256(name: str, value: str) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in '0123456789abcdef' for character in value)
    ):
        raise ValueError(f'{name} must be a lowercase SHA-256 digest')


def _require_nonnegative_integer(name: str, value: object) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
    ):
        raise ValueError(f'{name} must be a nonnegative integer')


def fixed_tree_set_sha256(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
) -> str:
    '''Digest fixed trees without importing the exact MILP implementation.'''

    record = {
        'workload_sha256': workload_sha256(workload),
        'trees': [
            {
                'value_id': tree.value_id,
                'root_pe': tree.root_pe,
                'terminal_pes': list(tree.terminal_pes),
                'edges': [list(edge) for edge in tree.edges],
            }
            for tree in trees
        ],
    }
    return hashlib.sha256(_canonical_bytes(record)).hexdigest()


def search_configuration_sha256(record: dict[str, object]) -> str:
    return hashlib.sha256(_canonical_bytes(record)).hexdigest()


@dataclass(frozen=True, slots=True)
class SearchAttemptAudit:
    attempt_index: int
    phase: str
    requested_horizon: int
    status: str
    epoch_count: int | None
    batch_count: int | None
    schedule_sha256: str | None
    failure_kind: str | None
    remaining_operation_count: int

    def __post_init__(self) -> None:
        _require_nonnegative_integer('attempt_index', self.attempt_index)
        if self.phase not in {'initial-incumbent', 'horizon-descent'}:
            raise ValueError('search attempt phase is invalid')
        _require_nonnegative_integer(
            'requested_horizon', self.requested_horizon
        )
        if self.status not in {'feasible', 'failed'}:
            raise ValueError('search attempt status is invalid')
        _require_nonnegative_integer(
            'remaining_operation_count',
            self.remaining_operation_count,
        )
        if self.status == 'feasible':
            if (
                self.epoch_count is None
                or self.batch_count is None
                or self.schedule_sha256 is None
            ):
                raise ValueError('feasible audit attempt is incomplete')
            if self.failure_kind is not None:
                raise ValueError('feasible audit attempt has a failure kind')
            _require_nonnegative_integer('epoch_count', self.epoch_count)
            _require_nonnegative_integer('batch_count', self.batch_count)
            if self.epoch_count > self.requested_horizon:
                raise ValueError(
                    'feasible audit epoch count exceeds requested horizon'
                )
            if self.remaining_operation_count != 0:
                raise ValueError(
                    'feasible audit attempt has remaining operations'
                )
            _require_sha256('attempt schedule_sha256', self.schedule_sha256)
        else:
            if (
                self.epoch_count is not None
                or self.batch_count is not None
                or self.schedule_sha256 is not None
                or not isinstance(self.failure_kind, str)
                or not self.failure_kind
            ):
                raise ValueError('failed audit attempt is inconsistent')


@dataclass(frozen=True, slots=True)
class SearchAudit:
    workload_sha256: str
    abstract_profile_sha256: str
    fixed_tree_set_sha256: str
    configuration_sha256: str
    lower_bound_epochs: int
    operation_count: int
    status: str
    stop_reason: str
    incumbent_schedule_sha256: str | None
    incumbent_epoch_count: int | None
    attempts: tuple[SearchAttemptAudit, ...]
    scope: str = SEARCH_AUDIT_SCOPE
    schema: str = SEARCH_AUDIT_SCHEMA
    version: int = SEARCH_AUDIT_VERSION

    def __post_init__(self) -> None:
        if (
            self.schema != SEARCH_AUDIT_SCHEMA
            or self.version != SEARCH_AUDIT_VERSION
            or self.scope != SEARCH_AUDIT_SCOPE
        ):
            raise ValueError('unsupported scalable search audit identity')
        for name, digest in (
            ('workload_sha256', self.workload_sha256),
            ('abstract_profile_sha256', self.abstract_profile_sha256),
            ('fixed_tree_set_sha256', self.fixed_tree_set_sha256),
            ('configuration_sha256', self.configuration_sha256),
        ):
            _require_sha256(name, digest)
        _require_nonnegative_integer(
            'lower_bound_epochs', self.lower_bound_epochs
        )
        _require_nonnegative_integer('operation_count', self.operation_count)
        if self.status not in {'feasible', 'no-incumbent'}:
            raise ValueError('search audit status is invalid')
        valid_stop_reasons = _FEASIBLE_STOP_REASONS | {
            'initial-frontier-attempt-failed'
        }
        if (
            not isinstance(self.stop_reason, str)
            or self.stop_reason not in valid_stop_reasons
        ):
            raise ValueError('search audit stop_reason is invalid')
        if not isinstance(self.attempts, tuple) or not self.attempts:
            raise ValueError('search audit requires a nonempty attempt sequence')
        if any(
            not isinstance(attempt, SearchAttemptAudit)
            for attempt in self.attempts
        ):
            raise TypeError('search audit attempts have an invalid type')
        if tuple(
            attempt.attempt_index for attempt in self.attempts
        ) != tuple(range(len(self.attempts))):
            raise ValueError('search attempts must have contiguous indices')
        if self.attempts[0].phase != 'initial-incumbent' or any(
            attempt.phase != 'horizon-descent'
            for attempt in self.attempts[1:]
        ):
            raise ValueError('search attempt phases are not canonical')
        expected_initial_horizon = min(
            self.operation_count,
            MAX_IR_EPOCHS,
        )
        if self.attempts[0].requested_horizon != expected_initial_horizon:
            raise ValueError('initial search horizon is inconsistent')
        if any(
            attempt.remaining_operation_count > self.operation_count
            for attempt in self.attempts
        ):
            raise ValueError(
                'attempt remaining count exceeds the operation count'
            )
        for previous, attempt in zip(
            self.attempts,
            self.attempts[1:],
        ):
            previous_target = (
                previous.epoch_count
                if previous.status == 'feasible'
                else previous.requested_horizon
            )
            assert previous_target is not None
            if attempt.requested_horizon != previous_target - 1:
                raise ValueError('search horizon descent is inconsistent')
            if attempt.requested_horizon < self.lower_bound_epochs:
                raise ValueError('search descended below the lower bound')
        if self.status == 'feasible':
            if self.stop_reason not in _FEASIBLE_STOP_REASONS:
                raise ValueError(
                    'feasible search audit has an inconsistent stop reason'
                )
            if (
                self.incumbent_schedule_sha256 is None
                or self.incumbent_epoch_count is None
            ):
                raise ValueError('feasible search audit lacks an incumbent')
            _require_sha256(
                'incumbent_schedule_sha256',
                self.incumbent_schedule_sha256,
            )
            _require_nonnegative_integer(
                'incumbent_epoch_count',
                self.incumbent_epoch_count,
            )
            if self.attempts[0].status != 'feasible':
                raise ValueError(
                    'feasible search audit lacks an initial incumbent'
                )
            feasible_attempts = tuple(
                attempt
                for attempt in self.attempts
                if attempt.status == 'feasible'
            )
            last_feasible = feasible_attempts[-1]
            if (
                last_feasible.schedule_sha256
                != self.incumbent_schedule_sha256
                or last_feasible.epoch_count != self.incumbent_epoch_count
            ):
                raise ValueError(
                    'search audit incumbent differs from its last feasible attempt'
                )
            if self.lower_bound_epochs > self.incumbent_epoch_count:
                raise ValueError('search audit lower bound exceeds incumbent')
            if self.stop_reason == 'matched-lower-bound':
                if (
                    self.incumbent_epoch_count != self.lower_bound_epochs
                    or self.attempts[-1].status != 'feasible'
                ):
                    raise ValueError(
                        'matched-lower-bound stop reason is inconsistent'
                    )
            elif self.stop_reason == 'heuristic-horizon-failure':
                if (
                    self.incumbent_epoch_count <= self.lower_bound_epochs
                    or self.attempts[-1].status != 'failed'
                ):
                    raise ValueError(
                        'heuristic failure stop reason is inconsistent'
                    )
            elif self.stop_reason == (
                'horizon-range-exhausted-without-proof'
            ):
                if (
                    self.incumbent_epoch_count <= self.lower_bound_epochs
                    or self.attempts[-1].status != 'failed'
                    or self.attempts[-1].requested_horizon
                    != self.lower_bound_epochs
                ):
                    raise ValueError(
                        'horizon exhaustion stop reason is inconsistent'
                    )
            elif self.incumbent_epoch_count <= self.lower_bound_epochs:
                raise ValueError('horizon-attempt-limit stop reason is inconsistent')
        else:
            if (
                self.incumbent_schedule_sha256 is not None
                or self.incumbent_epoch_count is not None
            ):
                raise ValueError(
                    'no-incumbent search audit contains an incumbent'
                )
            if (
                self.stop_reason != 'initial-frontier-attempt-failed'
                or len(self.attempts) != 1
                or self.attempts[0].status != 'failed'
            ):
                raise ValueError('no-incumbent search audit is inconsistent')


def search_attempt_audit_record(
    attempt: SearchAttemptAudit,
) -> dict[str, object]:
    return {
        'attempt_index': attempt.attempt_index,
        'phase': attempt.phase,
        'requested_horizon': attempt.requested_horizon,
        'status': attempt.status,
        'epoch_count': attempt.epoch_count,
        'batch_count': attempt.batch_count,
        'schedule_sha256': attempt.schedule_sha256,
        'failure_kind': attempt.failure_kind,
        'remaining_operation_count': attempt.remaining_operation_count,
    }


def search_audit_record(audit: SearchAudit) -> dict[str, object]:
    return {
        'schema': audit.schema,
        'version': audit.version,
        'kind': 'scalable-search-audit',
        'scope': audit.scope,
        'claim_boundary': {
            'fixed_placement': True,
            'fixed_trees': True,
            'heuristic_failure_is_infeasibility_proof': False,
            'optimality_claimed': False,
            'device_legality_claimed': False,
            'physical_performance_claimed': False,
        },
        'workload_sha256': audit.workload_sha256,
        'abstract_profile_sha256': audit.abstract_profile_sha256,
        'fixed_tree_set_sha256': audit.fixed_tree_set_sha256,
        'configuration_sha256': audit.configuration_sha256,
        'lower_bound_epochs': audit.lower_bound_epochs,
        'operation_count': audit.operation_count,
        'status': audit.status,
        'stop_reason': audit.stop_reason,
        'incumbent_schedule_sha256': audit.incumbent_schedule_sha256,
        'incumbent_epoch_count': audit.incumbent_epoch_count,
        'attempts': [
            search_attempt_audit_record(attempt) for attempt in audit.attempts
        ],
    }


def encode_search_audit_bytes(audit: SearchAudit) -> bytes:
    return _canonical_bytes(search_audit_record(audit))


def search_audit_sha256(audit: SearchAudit) -> str:
    return hashlib.sha256(encode_search_audit_bytes(audit)).hexdigest()
