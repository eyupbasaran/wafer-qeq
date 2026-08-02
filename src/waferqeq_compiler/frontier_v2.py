'''Deterministic backward causal-frontier scheduling for fixed trees.

The scheduler assigns fixed-tree operations from leaves toward roots over a
bounded ALAP horizon.  Reverse readiness is frozen at every epoch boundary,
so a parent can be scheduled only in an earlier epoch than all of its
children.  Capacity-bounded packing and one-slot b-matching are delegated to
independently tested narrow primitives.  Their local exactness does not imply
global horizon or batch-count optimality.
'''

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace

from .bmatching import (
    BMATCHING_ALGORITHM,
    CapacityCandidate,
    CapacityMatch,
    select_capacity_matching,
)
from .frontier import TreeOperation, build_tree_operations
from .ir import (
    MAX_IR_EPOCHS,
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    WorkloadIR,
    abstract_profile_sha256,
)
from .packing import (
    PACKING_ALGORITHM,
    PackCandidate,
    PackCandidateSet,
    PackingItem,
    PackingLimits,
    generate_pack_candidates,
)
from .verify import VerificationReport, verify_multicast_trees, verify_schedule


BACKWARD_FRONTIER_ALGORITHM = 'fixed-tree-backward-causal-frontier-v2'
BACKWARD_FRONTIER_SCOPE = (
    'abstract-profile-fixed-placement-fixed-trees-bounded-horizon-heuristic'
)
DUE_FIRST_BMATCHING_ADMISSION = (
    'due-first-stagewise-capacity-bmatching-v1'
)
REVERSE_URGENCY_GREEDY_ADMISSION = 'reverse-urgency-greedy-admission-v1'
ADMISSION_POLICIES = (
    DUE_FIRST_BMATCHING_ADMISSION,
    REVERSE_URGENCY_GREEDY_ADMISSION,
)
OperationKey = tuple[int, int, int]
Link = tuple[int, int]


DEFAULT_A11_PACKING_LIMITS = PackingLimits(
    max_exact_capacity_words=4096,
    max_exact_items=4096,
    max_exact_transitions=1_048_576,
    max_candidates=4096,
)


@dataclass(frozen=True, slots=True)
class BackwardSchedulerConfig:
    '''Deterministic A1.1 construction controls with no wall-time switch.'''

    packing_limits: PackingLimits = DEFAULT_A11_PACKING_LIMITS
    admission_policy: str = DUE_FIRST_BMATCHING_ADMISSION
    algorithm_id: str = BACKWARD_FRONTIER_ALGORITHM

    def __post_init__(self) -> None:
        if not isinstance(self.packing_limits, PackingLimits):
            raise TypeError('packing_limits must be PackingLimits')
        if self.admission_policy not in ADMISSION_POLICIES:
            raise ValueError('unsupported backward admission policy')
        if self.algorithm_id != BACKWARD_FRONTIER_ALGORITHM:
            raise ValueError('unsupported backward frontier algorithm')


@dataclass(frozen=True, slots=True)
class BackwardPrimitiveAudit:
    '''Counters and exact claim boundaries for one construction attempt.'''

    packing_call_count: int
    packing_exact_mode_call_count: int
    packing_complete_exact_frontier_call_count: int
    packing_fallback_call_count: int
    packing_selected_payload_optimal_call_count: int
    packing_candidate_truncation_count: int
    packing_fallback_reasons: tuple[str, ...]
    admission_policy: str
    admission_slot_count: int
    admission_candidate_count: int
    admission_selected_count: int
    bmatching_primitive_call_count: int
    greedy_admission_call_count: int
    packing_algorithm: str = PACKING_ALGORITHM
    bmatching_algorithm: str = BMATCHING_ALGORITHM
    global_horizon_optimality_claimed: bool = False
    global_batch_count_optimality_claimed: bool = False

    def __post_init__(self) -> None:
        counters = (
            self.packing_call_count,
            self.packing_exact_mode_call_count,
            self.packing_complete_exact_frontier_call_count,
            self.packing_fallback_call_count,
            self.packing_selected_payload_optimal_call_count,
            self.packing_candidate_truncation_count,
            self.admission_slot_count,
            self.admission_candidate_count,
            self.admission_selected_count,
            self.bmatching_primitive_call_count,
            self.greedy_admission_call_count,
        )
        if any(
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
            for value in counters
        ):
            raise ValueError('primitive audit counters must be nonnegative integers')
        if (
            self.packing_exact_mode_call_count
            + self.packing_fallback_call_count
            != self.packing_call_count
        ):
            raise ValueError('packing mode counts do not cover all calls')
        if (
            self.packing_complete_exact_frontier_call_count
            > self.packing_exact_mode_call_count
        ):
            raise ValueError('complete exact frontiers exceed exact-mode calls')
        if (
            self.packing_selected_payload_optimal_call_count
            > self.packing_exact_mode_call_count
        ):
            raise ValueError('payload-optimal selections exceed exact frontiers')
        if self.admission_selected_count > self.admission_candidate_count:
            raise ValueError('admission selected count exceeds candidate count')
        if self.packing_call_count != self.admission_candidate_count:
            raise ValueError('one-pack-per-directed-link accounting changed')
        if self.packing_candidate_truncation_count > self.packing_call_count:
            raise ValueError('packing truncations exceed packing calls')
        if bool(self.packing_fallback_reasons) != (
            self.packing_fallback_call_count > 0
        ):
            raise ValueError('packing fallback reasons disagree with calls')
        if self.packing_fallback_reasons != tuple(
            sorted(set(self.packing_fallback_reasons))
        ):
            raise ValueError('packing fallback reasons are not canonical')
        if self.packing_algorithm != PACKING_ALGORITHM:
            raise ValueError('primitive audit packing identity is invalid')
        if self.bmatching_algorithm != BMATCHING_ALGORITHM:
            raise ValueError('primitive audit b-matching identity is invalid')
        if self.admission_policy not in ADMISSION_POLICIES:
            raise ValueError('primitive audit admission policy is invalid')
        if self.admission_policy == DUE_FIRST_BMATCHING_ADMISSION:
            if self.greedy_admission_call_count != 0:
                raise ValueError('exact admission audit contains greedy calls')
            if not (
                self.admission_slot_count
                <= self.bmatching_primitive_call_count
                <= 2 * self.admission_slot_count
            ):
                raise ValueError('two-stage b-matching call count is invalid')
        elif self.bmatching_primitive_call_count != 0:
            raise ValueError('greedy admission audit contains b-matching calls')
        elif self.greedy_admission_call_count != self.admission_slot_count:
            raise ValueError('greedy admission calls differ from used slots')
        if (
            self.global_horizon_optimality_claimed
            or self.global_batch_count_optimality_claimed
        ):
            raise ValueError('primitive audit makes an unsupported global claim')

    @property
    def admission_objective_algorithmically_exact(self) -> bool:
        '''The combined admission policy is heuristic for both portfolio arms.'''

        return False

    @property
    def bmatching_stages_algorithmically_exact(self) -> bool:
        '''Whether the arm invokes exact b-matching for each conditional stage.'''

        return self.admission_policy == DUE_FIRST_BMATCHING_ADMISSION


@dataclass(frozen=True, slots=True)
class BackwardFailureTrace:
    '''Deterministic bounded-search failure; never an infeasibility proof.'''

    kind: str
    message: str
    horizon: int
    epoch: int
    remaining_operation_count: int
    reverse_ready_operation_count: int
    missed_operation_keys: tuple[OperationKey, ...]
    missed_operation_links: tuple[Link, ...]
    missed_sender_pes: tuple[int, ...]
    missed_receiver_pes: tuple[int, ...]
    memory_overflow_pes: tuple[int, ...]

    def __post_init__(self) -> None:
        if not self.kind or not self.message:
            raise ValueError('backward failure trace identity is incomplete')
        for name, value in (
            ('horizon', self.horizon),
            ('epoch', self.epoch),
            ('remaining_operation_count', self.remaining_operation_count),
            ('reverse_ready_operation_count', self.reverse_ready_operation_count),
        ):
            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 0
            ):
                raise ValueError(f'{name} must be a nonnegative integer')
        if 'infeasible' in self.message.lower():
            raise ValueError('heuristic failure text must not claim infeasibility')


@dataclass(frozen=True, slots=True)
class BackwardAttempt:
    '''One independently verified schedule or one bounded heuristic failure.'''

    status: str
    horizon: int
    schedule: ScheduleIR | None
    verification: VerificationReport | None
    failure: BackwardFailureTrace | None
    operation_count: int
    scheduled_operation_count: int
    primitive_audit: BackwardPrimitiveAudit
    scope: str = BACKWARD_FRONTIER_SCOPE

    def __post_init__(self) -> None:
        if self.status not in {'feasible', 'failed'}:
            raise ValueError('backward attempt status is invalid')
        if self.scope != BACKWARD_FRONTIER_SCOPE:
            raise ValueError('backward attempt scope is invalid')
        if (
            not isinstance(self.horizon, int)
            or isinstance(self.horizon, bool)
            or self.horizon < 0
        ):
            raise ValueError('backward attempt horizon is invalid')
        if (
            not isinstance(self.operation_count, int)
            or isinstance(self.operation_count, bool)
            or self.operation_count < 0
            or not isinstance(self.scheduled_operation_count, int)
            or isinstance(self.scheduled_operation_count, bool)
            or not 0 <= self.scheduled_operation_count <= self.operation_count
        ):
            raise ValueError('backward attempt operation counts are invalid')
        if self.status == 'feasible':
            if self.schedule is None or self.verification is None:
                raise ValueError('feasible backward attempt is incomplete')
            if self.failure is not None:
                raise ValueError('feasible backward attempt has a failure trace')
            if self.scheduled_operation_count != self.operation_count:
                raise ValueError('feasible backward attempt omits operations')
            assert self.schedule is not None
            assert self.verification is not None
            if self.schedule.algorithm != BACKWARD_FRONTIER_ALGORITHM:
                raise ValueError('feasible backward attempt algorithm changed')
            if self.verification.epoch_count > self.horizon:
                raise ValueError('feasible backward attempt exceeds its horizon')
            if (
                self.verification.batch_count
                != self.primitive_audit.admission_selected_count
            ):
                raise ValueError('verified batches differ from admission audit')
            if (
                self.verification.used_step_count
                != self.primitive_audit.admission_slot_count
            ):
                raise ValueError('verified steps differ from admission audit')
            if dict(self.schedule.provenance).get('admission_policy') != (
                self.primitive_audit.admission_policy
            ):
                raise ValueError('schedule provenance differs from admission audit')
        elif self.schedule is not None or self.verification is not None:
            raise ValueError('failed backward attempt contains a schedule')
        elif self.failure is None:
            raise ValueError('failed backward attempt lacks a trace')


@dataclass(frozen=True, slots=True)
class _LinkPack:
    candidate_id: int
    link: Link
    operation_ids: tuple[int, ...]
    value_ids: tuple[int, ...]
    payload_words: int
    due_operation_count: int
    due_payload_words: int
    maximum_earliest_epoch: int
    sum_earliest_epochs: int

    @property
    def matching_priority(self) -> tuple[int, ...]:
        return (
            -self.due_operation_count,
            -self.due_payload_words,
            -self.maximum_earliest_epoch,
            -self.sum_earliest_epochs,
            -self.payload_words,
            -len(self.operation_ids),
        )


@dataclass(slots=True)
class _AuditAccumulator:
    admission_policy: str
    packing_call_count: int = 0
    packing_exact_mode_call_count: int = 0
    packing_complete_exact_frontier_call_count: int = 0
    packing_fallback_call_count: int = 0
    packing_selected_payload_optimal_call_count: int = 0
    packing_candidate_truncation_count: int = 0
    packing_fallback_reasons: set[str] | None = None
    admission_slot_count: int = 0
    admission_candidate_count: int = 0
    admission_selected_count: int = 0
    bmatching_primitive_call_count: int = 0
    greedy_admission_call_count: int = 0

    def __post_init__(self) -> None:
        if self.packing_fallback_reasons is None:
            self.packing_fallback_reasons = set()

    def freeze(self) -> BackwardPrimitiveAudit:
        assert self.packing_fallback_reasons is not None
        return BackwardPrimitiveAudit(
            packing_call_count=self.packing_call_count,
            packing_exact_mode_call_count=(
                self.packing_exact_mode_call_count
            ),
            packing_complete_exact_frontier_call_count=(
                self.packing_complete_exact_frontier_call_count
            ),
            packing_fallback_call_count=self.packing_fallback_call_count,
            packing_selected_payload_optimal_call_count=(
                self.packing_selected_payload_optimal_call_count
            ),
            packing_candidate_truncation_count=(
                self.packing_candidate_truncation_count
            ),
            packing_fallback_reasons=tuple(
                sorted(self.packing_fallback_reasons)
            ),
            admission_policy=self.admission_policy,
            admission_slot_count=self.admission_slot_count,
            admission_candidate_count=self.admission_candidate_count,
            admission_selected_count=self.admission_selected_count,
            bmatching_primitive_call_count=self.bmatching_primitive_call_count,
            greedy_admission_call_count=self.greedy_admission_call_count,
        )


def _resource_inventory(
    profile: AbstractProfile,
    prefix: str,
) -> tuple[tuple[str, int], ...]:
    marker = f'{prefix}:'
    return tuple(
        (name[len(marker) :], capacity)
        for name, capacity in profile.resource_capacities
        if name.startswith(marker) and name[len(marker) :]
    )


def _failure_trace(
    kind: str,
    message: str,
    horizon: int,
    epoch: int,
    remaining: tuple[TreeOperation, ...],
    missed: tuple[TreeOperation, ...],
    *,
    reverse_ready_count: int,
    memory_overflow_pes: tuple[int, ...] = (),
) -> BackwardFailureTrace:
    return BackwardFailureTrace(
        kind=kind,
        message=message,
        horizon=horizon,
        epoch=epoch,
        remaining_operation_count=len(remaining),
        reverse_ready_operation_count=reverse_ready_count,
        missed_operation_keys=tuple(
            operation.key
            for operation in sorted(missed, key=lambda entry: entry.key)
        ),
        missed_operation_links=tuple(
            sorted({operation.link for operation in missed})
        ),
        missed_sender_pes=tuple(
            sorted({operation.sender_pe for operation in missed})
        ),
        missed_receiver_pes=tuple(
            sorted({operation.receiver_pe for operation in missed})
        ),
        memory_overflow_pes=memory_overflow_pes,
    )


def _preflight_failure(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    operations: tuple[TreeOperation, ...],
    profile: AbstractProfile,
    horizon: int,
) -> BackwardFailureTrace | None:
    report = verify_multicast_trees(workload, trees)
    oversized = tuple(
        operation
        for operation in operations
        if operation.payload_words > profile.max_batch_words
    )
    if oversized:
        return _failure_trace(
            'preflight-payload',
            'a fixed-tree operation exceeds maximum batch words',
            horizon,
            0,
            operations,
            oversized,
            reverse_ready_count=0,
        )

    resident_words = [0] * workload.mesh.pe_count
    for demand, nodes in zip(workload.demands, report.nodes_by_value):
        for pe in nodes:
            resident_words[pe] += demand.payload_words
    overflow_pes = tuple(
        pe
        for pe, words in enumerate(resident_words)
        if words > profile.max_resident_words_per_pe
    )
    if overflow_pes:
        return _failure_trace(
            'preflight-memory',
            'fixed-tree persistent residency exceeds profile memory',
            horizon,
            0,
            operations,
            (),
            reverse_ready_count=0,
            memory_overflow_pes=overflow_pes,
        )
    if operations and not _resource_inventory(profile, 'sender'):
        return _failure_trace(
            'preflight-sender-resource',
            'profile has no named sender resource',
            horizon,
            0,
            operations,
            operations,
            reverse_ready_count=0,
        )
    if operations and not _resource_inventory(profile, 'receiver'):
        return _failure_trace(
            'preflight-receiver-resource',
            'profile has no named receiver resource',
            horizon,
            0,
            operations,
            operations,
            reverse_ready_count=0,
        )
    return None


def _scheduler_pack_key(
    candidate: PackCandidate,
    operations_by_id: tuple[TreeOperation, ...],
    *,
    epoch: int,
) -> tuple[CapacityMatch, ...]:
    selected = tuple(
        operations_by_id[operation_id]
        for operation_id in candidate.operation_ids
    )
    due = tuple(
        operation for operation in selected if operation.earliest_epoch == epoch
    )
    return (
        -len(due),
        -sum(operation.payload_words for operation in due),
        candidate.unused_words,
        -sum(operation.earliest_epoch for operation in selected),
        -len(selected),
        candidate.operation_keys,
        candidate.operation_ids,
    )


def _select_link_pack(
    link_operations: tuple[TreeOperation, ...],
    operations_by_id: tuple[TreeOperation, ...],
    *,
    candidate_id: int,
    epoch: int,
    profile: AbstractProfile,
    config: BackwardSchedulerConfig,
    audit: _AuditAccumulator,
) -> _LinkPack:
    items = tuple(
        PackingItem(
            operation_id=operation.operation_id,
            operation_key=operation.key,
            payload_words=operation.payload_words,
            priority=(
                -int(operation.earliest_epoch == epoch),
                -operation.earliest_epoch,
            ),
        )
        for operation in sorted(link_operations, key=lambda entry: entry.key)
    )
    candidate_set: PackCandidateSet = generate_pack_candidates(
        items,
        capacity_words=profile.max_batch_words,
        limits=config.packing_limits,
    )
    audit.packing_call_count += 1
    if candidate_set.single_batch_objective_optimal:
        audit.packing_exact_mode_call_count += 1
        if candidate_set.returned_payload_frontier_complete:
            audit.packing_complete_exact_frontier_call_count += 1
    else:
        audit.packing_fallback_call_count += 1
        assert candidate_set.fallback_reason is not None
        assert audit.packing_fallback_reasons is not None
        audit.packing_fallback_reasons.add(candidate_set.fallback_reason)
    if candidate_set.candidates_truncated:
        audit.packing_candidate_truncation_count += 1
    if not candidate_set.candidates:
        raise AssertionError('nonempty link frontier produced no pack candidate')
    selected = min(
        candidate_set.candidates,
        key=lambda candidate: _scheduler_pack_key(
            candidate,
            operations_by_id,
            epoch=epoch,
        ),
    )
    if (
        candidate_set.single_batch_objective_optimal
        and selected.payload_words == candidate_set.optimal_payload_words
    ):
        audit.packing_selected_payload_optimal_call_count += 1
    selected_operations = tuple(
        operations_by_id[operation_id]
        for operation_id in selected.operation_ids
    )
    due = tuple(
        operation
        for operation in selected_operations
        if operation.earliest_epoch == epoch
    )
    link = selected_operations[0].link
    if any(operation.link != link for operation in selected_operations):
        raise AssertionError('packing primitive crossed directed links')
    return _LinkPack(
        candidate_id=candidate_id,
        link=link,
        operation_ids=tuple(
            sorted(operation.operation_id for operation in selected_operations)
        ),
        value_ids=tuple(
            sorted(operation.value_id for operation in selected_operations)
        ),
        payload_words=sum(
            operation.payload_words for operation in selected_operations
        ),
        due_operation_count=len(due),
        due_payload_words=sum(operation.payload_words for operation in due),
        maximum_earliest_epoch=max(
            operation.earliest_epoch for operation in selected_operations
        ),
        sum_earliest_epochs=sum(
            operation.earliest_epoch for operation in selected_operations
        ),
    )


def _active_capacity_maps(
    candidates: tuple[CapacityCandidate, ...],
    *,
    profile: AbstractProfile,
    send_inventory: tuple[tuple[str, int], ...],
    receive_inventory: tuple[tuple[str, int], ...],
) -> tuple[
    dict[int, int],
    dict[int, int],
    dict[tuple[int, str], int],
    dict[tuple[int, str], int],
]:
    active_senders = tuple(sorted({candidate.sender_pe for candidate in candidates}))
    active_receivers = tuple(
        sorted({candidate.receiver_pe for candidate in candidates})
    )
    return (
        {
            pe: profile.max_outgoing_batches_per_pe_slot
            for pe in active_senders
        },
        {
            pe: profile.max_incoming_batches_per_pe_slot
            for pe in active_receivers
        },
        {
            (pe, resource): capacity
            for pe in active_senders
            for resource, capacity in send_inventory
        },
        {
            (pe, resource): capacity
            for pe in active_receivers
            for resource, capacity in receive_inventory
        },
    )


def _due_first_bmatching_admission(
    candidates: tuple[CapacityCandidate, ...],
    pack_by_id: dict[int, _LinkPack],
    *,
    profile: AbstractProfile,
    send_inventory: tuple[tuple[str, int], ...],
    receive_inventory: tuple[tuple[str, int], ...],
    audit: _AuditAccumulator,
) -> tuple[object, ...]:
    due = tuple(
        candidate
        for candidate in candidates
        if pack_by_id[candidate.candidate_id].due_operation_count > 0
    )
    non_due = tuple(
        candidate
        for candidate in candidates
        if pack_by_id[candidate.candidate_id].due_operation_count == 0
    )
    all_caps = _active_capacity_maps(
        candidates,
        profile=profile,
        send_inventory=send_inventory,
        receive_inventory=receive_inventory,
    )

    selected: list[CapacityMatch] = []
    if due:
        due_result = select_capacity_matching(
            due,
            sender_capacities=all_caps[0],
            receiver_capacities=all_caps[1],
            sender_resource_capacities=all_caps[2],
            receiver_resource_capacities=all_caps[3],
        )
        audit.bmatching_primitive_call_count += 1
        selected.extend(due_result.matches)

    if non_due:
        sender_uses: dict[int, int] = defaultdict(int)
        receiver_uses: dict[int, int] = defaultdict(int)
        sender_resource_uses: dict[tuple[int, str], int] = defaultdict(int)
        receiver_resource_uses: dict[tuple[int, str], int] = defaultdict(int)
        for match in selected:
            sender_uses[match.sender_pe] += 1
            receiver_uses[match.receiver_pe] += 1
            if match.sender_resource is not None:
                sender_resource_uses[
                    (match.sender_pe, match.sender_resource)
                ] += 1
            if match.receiver_resource is not None:
                receiver_resource_uses[
                    (match.receiver_pe, match.receiver_resource)
                ] += 1
        non_due_caps = _active_capacity_maps(
            non_due,
            profile=profile,
            send_inventory=send_inventory,
            receive_inventory=receive_inventory,
        )
        sender_capacities = {
            pe: max(0, capacity - sender_uses[pe])
            for pe, capacity in non_due_caps[0].items()
        }
        receiver_capacities = {
            pe: max(0, capacity - receiver_uses[pe])
            for pe, capacity in non_due_caps[1].items()
        }
        sender_resources = {
            key: max(0, capacity - sender_resource_uses[key])
            for key, capacity in non_due_caps[2].items()
        }
        receiver_resources = {
            key: max(0, capacity - receiver_resource_uses[key])
            for key, capacity in non_due_caps[3].items()
        }
        residual_result = select_capacity_matching(
            non_due,
            sender_capacities=sender_capacities,
            receiver_capacities=receiver_capacities,
            sender_resource_capacities=sender_resources,
            receiver_resource_capacities=receiver_resources,
        )
        audit.bmatching_primitive_call_count += 1
        selected.extend(residual_result.matches)
    return tuple(sorted(selected, key=lambda match: match.candidate_id))


def _reverse_urgency_greedy_admission(
    candidates: tuple[CapacityCandidate, ...],
    *,
    profile: AbstractProfile,
    send_inventory: tuple[tuple[str, int], ...],
    receive_inventory: tuple[tuple[str, int], ...],
    audit: _AuditAccumulator,
) -> tuple[CapacityMatch, ...]:
    outgoing: dict[int, int] = defaultdict(int)
    incoming: dict[int, int] = defaultdict(int)
    send_uses: dict[tuple[int, str], int] = defaultdict(int)
    receive_uses: dict[tuple[int, str], int] = defaultdict(int)
    selected: list[CapacityMatch] = []
    for candidate in sorted(
        candidates,
        key=lambda entry: (entry.priority[2], entry.candidate_id),
    ):
        if (
            outgoing[candidate.sender_pe]
            >= profile.max_outgoing_batches_per_pe_slot
            or incoming[candidate.receiver_pe]
            >= profile.max_incoming_batches_per_pe_slot
        ):
            continue
        send_resource = next(
            (
                name
                for name, capacity in send_inventory
                if send_uses[(candidate.sender_pe, name)] < capacity
            ),
            None,
        )
        receive_resource = next(
            (
                name
                for name, capacity in receive_inventory
                if receive_uses[(candidate.receiver_pe, name)] < capacity
            ),
            None,
        )
        if send_resource is None or receive_resource is None:
            continue
        selected.append(
            CapacityMatch(
                candidate_id=candidate.candidate_id,
                sender_pe=candidate.sender_pe,
                receiver_pe=candidate.receiver_pe,
                sender_resource=send_resource,
                receiver_resource=receive_resource,
            )
        )
        outgoing[candidate.sender_pe] += 1
        incoming[candidate.receiver_pe] += 1
        send_uses[(candidate.sender_pe, send_resource)] += 1
        receive_uses[(candidate.receiver_pe, receive_resource)] += 1
    audit.greedy_admission_call_count += 1
    return tuple(sorted(selected, key=lambda match: match.candidate_id))


def _slot_batches(
    ready: tuple[TreeOperation, ...],
    operations_by_id: tuple[TreeOperation, ...],
    *,
    epoch: int,
    slot: int,
    profile: AbstractProfile,
    config: BackwardSchedulerConfig,
    audit: _AuditAccumulator,
) -> tuple[tuple[TransferBatch, ...], tuple[int, ...]]:
    by_link: dict[Link, list[TreeOperation]] = defaultdict(list)
    for operation in ready:
        by_link[operation.link].append(operation)
    packs = tuple(
        _select_link_pack(
            tuple(link_operations),
            operations_by_id,
            candidate_id=candidate_id,
            epoch=epoch,
            profile=profile,
            config=config,
            audit=audit,
        )
        for candidate_id, (_, link_operations) in enumerate(
            sorted(by_link.items())
        )
    )
    candidates = tuple(
        CapacityCandidate(
            candidate_id=pack.candidate_id,
            sender_pe=pack.link[0],
            receiver_pe=pack.link[1],
            priority=pack.matching_priority,
        )
        for pack in packs
    )
    if len(packs) != len({pack.link for pack in packs}):
        raise AssertionError('slot frontier contains duplicate directed links')
    send_inventory = _resource_inventory(profile, 'sender')
    receive_inventory = _resource_inventory(profile, 'receiver')
    pack_by_id = {pack.candidate_id: pack for pack in packs}
    audit.admission_slot_count += 1
    audit.admission_candidate_count += len(candidates)
    if config.admission_policy == DUE_FIRST_BMATCHING_ADMISSION:
        matches = _due_first_bmatching_admission(
            candidates,
            pack_by_id,
            profile=profile,
            send_inventory=send_inventory,
            receive_inventory=receive_inventory,
            audit=audit,
        )
    elif config.admission_policy == REVERSE_URGENCY_GREEDY_ADMISSION:
        matches = _reverse_urgency_greedy_admission(
            candidates,
            profile=profile,
            send_inventory=send_inventory,
            receive_inventory=receive_inventory,
            audit=audit,
        )
    else:
        raise AssertionError('unsupported admission policy escaped validation')
    audit.admission_selected_count += len(matches)
    batches: list[TransferBatch] = []
    operation_ids: list[int] = []
    for match in matches:
        pack = pack_by_id[match.candidate_id]
        if match.sender_resource is None or match.receiver_resource is None:
            raise AssertionError('named resource assignment is absent')
        batches.append(
            TransferBatch(
                epoch=epoch,
                slot=slot,
                sender_pe=pack.link[0],
                receiver_pe=pack.link[1],
                value_ids=pack.value_ids,
                send_resource=match.sender_resource,
                receive_resource=match.receiver_resource,
            )
        )
        operation_ids.extend(pack.operation_ids)
    return (
        tuple(sorted(batches, key=lambda batch: batch.sort_key)),
        tuple(sorted(operation_ids)),
    )


def _failed_attempt(
    *,
    horizon: int,
    operations: tuple[TreeOperation, ...],
    scheduled_operation_count: int,
    failure: BackwardFailureTrace,
    audit: _AuditAccumulator,
) -> BackwardAttempt:
    return BackwardAttempt(
        status='failed',
        horizon=horizon,
        schedule=None,
        verification=None,
        failure=failure,
        operation_count=len(operations),
        scheduled_operation_count=scheduled_operation_count,
        primitive_audit=audit.freeze(),
    )


def attempt_fixed_tree_horizon_backward(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    horizon: int,
    config: BackwardSchedulerConfig | None = None,
) -> BackwardAttempt:
    '''Attempt one ALAP horizon without interpreting failure as infeasibility.'''

    if (
        not isinstance(horizon, int)
        or isinstance(horizon, bool)
        or horizon < 0
    ):
        raise ValueError('horizon must be a nonnegative integer')
    if horizon > MAX_IR_EPOCHS:
        raise ValueError('horizon exceeds the v1 schedule epoch limit')
    active_config = config or BackwardSchedulerConfig()
    if not isinstance(active_config, BackwardSchedulerConfig):
        raise TypeError('config must be BackwardSchedulerConfig')
    operations = build_tree_operations(workload, trees)
    if tuple(operation.operation_id for operation in operations) != tuple(
        range(len(operations))
    ):
        raise AssertionError('tree operation IDs are not contiguous')
    audit = _AuditAccumulator(active_config.admission_policy)
    preflight = _preflight_failure(
        workload,
        trees,
        operations,
        profile,
        horizon,
    )
    if preflight is not None:
        return _failed_attempt(
            horizon=horizon,
            operations=operations,
            scheduled_operation_count=0,
            failure=preflight,
            audit=audit,
        )

    children_by_operation: list[list[int]] = [
        [] for _ in operations
    ]
    for operation in operations:
        if operation.parent_operation_id is not None:
            children_by_operation[operation.parent_operation_id].append(
                operation.operation_id
            )
    unscheduled_child_count = [
        len(children) for children in children_by_operation
    ]
    remaining = set(range(len(operations)))
    reverse_ready = {
        operation_id
        for operation_id, child_count in enumerate(unscheduled_child_count)
        if child_count == 0
    }
    batches: list[TransferBatch] = []
    scheduled_count = 0
    for epoch in range(horizon - 1, -1, -1):
        remaining_operations = tuple(
            operations[operation_id] for operation_id in sorted(remaining)
        )
        expired = tuple(
            operation
            for operation in remaining_operations
            if operation.earliest_epoch > epoch
        )
        if expired:
            failure = _failure_trace(
                'earliest-window-missed',
                'an unscheduled operation is past its backward placement window',
                horizon,
                epoch,
                remaining_operations,
                expired,
                reverse_ready_count=len(reverse_ready),
            )
            return _failed_attempt(
                horizon=horizon,
                operations=operations,
                scheduled_operation_count=scheduled_count,
                failure=failure,
                audit=audit,
            )

        epoch_ready = set(reverse_ready)
        selected_this_epoch: list[int] = []
        for slot in range(profile.slots_per_epoch):
            ready_operations = tuple(
                operations[operation_id]
                for operation_id in sorted(epoch_ready)
            )
            if not ready_operations:
                break
            slot_batches, selected = _slot_batches(
                ready_operations,
                operations,
                epoch=epoch,
                slot=slot,
                profile=profile,
                config=active_config,
                audit=audit,
            )
            if not selected:
                break
            batches.extend(slot_batches)
            for operation_id in selected:
                if operation_id not in epoch_ready or operation_id not in remaining:
                    raise AssertionError('slot selection is outside reverse frontier')
                epoch_ready.remove(operation_id)
                remaining.remove(operation_id)
                selected_this_epoch.append(operation_id)
                scheduled_count += 1

        missed = tuple(
            operations[operation_id]
            for operation_id in sorted(remaining)
            if operations[operation_id].earliest_epoch >= epoch
        )
        if missed:
            remaining_operations = tuple(
                operations[operation_id]
                for operation_id in sorted(remaining)
            )
            failure = _failure_trace(
                'earliest-window-missed',
                'slot resources left a due operation unscheduled',
                horizon,
                epoch,
                remaining_operations,
                missed,
                reverse_ready_count=len(epoch_ready),
            )
            return _failed_attempt(
                horizon=horizon,
                operations=operations,
                scheduled_operation_count=scheduled_count,
                failure=failure,
                audit=audit,
            )
        if remaining and not selected_this_epoch:
            remaining_operations = tuple(
                operations[operation_id]
                for operation_id in sorted(remaining)
            )
            failure = _failure_trace(
                'reverse-frontier-stalled',
                'no reverse-ready operation acquired abstract slot resources',
                horizon,
                epoch,
                remaining_operations,
                remaining_operations,
                reverse_ready_count=len(reverse_ready),
            )
            return _failed_attempt(
                horizon=horizon,
                operations=operations,
                scheduled_operation_count=scheduled_count,
                failure=failure,
                audit=audit,
            )

        reverse_ready.difference_update(selected_this_epoch)
        for operation_id in selected_this_epoch:
            parent = operations[operation_id].parent_operation_id
            if parent is None:
                continue
            unscheduled_child_count[parent] -= 1
            if unscheduled_child_count[parent] < 0:
                raise AssertionError('reverse child count became negative')
            if unscheduled_child_count[parent] == 0:
                if parent not in remaining:
                    raise AssertionError('completed parent became reverse ready')
                reverse_ready.add(parent)
        if not remaining:
            break

    if remaining:
        remaining_operations = tuple(
            operations[operation_id] for operation_id in sorted(remaining)
        )
        failure = _failure_trace(
            'horizon-exhausted',
            'bounded horizon ended before all operations were scheduled',
            horizon,
            horizon,
            remaining_operations,
            remaining_operations,
            reverse_ready_count=len(reverse_ready),
        )
        return _failed_attempt(
            horizon=horizon,
            operations=operations,
            scheduled_operation_count=scheduled_count,
            failure=failure,
            audit=audit,
        )

    minimum_epoch = min((batch.epoch for batch in batches), default=0)
    occupied_epochs = tuple(sorted({batch.epoch for batch in batches}))
    if occupied_epochs and occupied_epochs != tuple(
        range(occupied_epochs[0], occupied_epochs[-1] + 1)
    ):
        raise AssertionError('backward schedule occupied epochs are not dense')
    canonical_batches = tuple(
        sorted(
            (
                replace(batch, epoch=batch.epoch - minimum_epoch)
                for batch in batches
            ),
            key=lambda batch: batch.sort_key,
        )
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=canonical_batches,
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm=BACKWARD_FRONTIER_ALGORITHM,
        provenance=tuple(
            sorted(
                (
                    ('canonical_epoch_shift', str(minimum_epoch)),
                    ('admission_policy', active_config.admission_policy),
                    ('epoch_readiness', 'reverse-frontier-frozen-at-epoch-start'),
                    ('matching_algorithm', BMATCHING_ALGORITHM),
                    ('packing_algorithm', PACKING_ALGORITHM),
                    ('requested_horizon', str(horizon)),
                    ('search_direction', 'backward-alap'),
                )
            )
        ),
    )
    verification = verify_schedule(schedule, profile=profile)
    return BackwardAttempt(
        status='feasible',
        horizon=horizon,
        schedule=schedule,
        verification=verification,
        failure=None,
        operation_count=len(operations),
        scheduled_operation_count=scheduled_count,
        primitive_audit=audit.freeze(),
    )


__all__ = [
    'ADMISSION_POLICIES',
    'BACKWARD_FRONTIER_ALGORITHM',
    'BACKWARD_FRONTIER_SCOPE',
    'DEFAULT_A11_PACKING_LIMITS',
    'DUE_FIRST_BMATCHING_ADMISSION',
    'REVERSE_URGENCY_GREEDY_ADMISSION',
    'BackwardAttempt',
    'BackwardFailureTrace',
    'BackwardPrimitiveAudit',
    'BackwardSchedulerConfig',
    'attempt_fixed_tree_horizon_backward',
]
