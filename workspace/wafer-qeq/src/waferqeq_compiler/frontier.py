'''Deterministic fixed-tree causal-frontier scheduling.

This module is a scalable heuristic, not an infeasibility or optimality
oracle.  It schedules only operations ready at the start of an epoch, packs
co-travelling ready values, and checks every returned ScheduleIR with the
independent v1 verifier.
'''

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from .ir import (
    MAX_IR_EPOCHS,
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    WorkloadIR,
    abstract_profile_sha256,
)
from .verify import VerificationReport, verify_multicast_trees, verify_schedule


FRONTIER_ALGORITHM = 'fixed-tree-causal-frontier-v1'
OperationKey = tuple[int, int, int]
Link = tuple[int, int]


@dataclass(frozen=True, slots=True)
class TreeOperation:
    '''One fixed-tree value-edge operation and its causal ranks.'''

    operation_id: int
    value_id: int
    sender_pe: int
    receiver_pe: int
    payload_words: int
    parent_operation_id: int | None
    earliest_epoch: int
    remaining_tail_epochs: int

    @property
    def key(self) -> OperationKey:
        return self.value_id, self.sender_pe, self.receiver_pe

    @property
    def link(self) -> Link:
        return self.sender_pe, self.receiver_pe

    def latest_epoch(self, horizon: int) -> int:
        return horizon - 1 - self.remaining_tail_epochs


@dataclass(frozen=True, slots=True)
class FrontierFailureTrace:
    '''A deterministic heuristic failure explanation, never an infeasibility proof.'''

    kind: str
    message: str
    horizon: int
    epoch: int
    remaining_operation_count: int
    ready_operation_count: int
    missed_operation_keys: tuple[OperationKey, ...]
    missed_operation_links: tuple[Link, ...]
    missed_sender_pes: tuple[int, ...]
    missed_receiver_pes: tuple[int, ...]
    memory_overflow_pes: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class FrontierAttempt:
    '''Result of one bounded-horizon causal-frontier construction.'''

    status: str
    horizon: int
    schedule: ScheduleIR | None
    verification: VerificationReport | None
    failure: FrontierFailureTrace | None
    operation_count: int
    scheduled_operation_count: int

    def __post_init__(self) -> None:
        if self.status not in {'feasible', 'failed'}:
            raise ValueError('frontier attempt status is invalid')
        if self.status == 'feasible':
            if self.schedule is None or self.verification is None:
                raise ValueError('feasible frontier attempt is incomplete')
            if self.failure is not None:
                raise ValueError('feasible frontier attempt has a failure trace')
        elif self.schedule is not None or self.verification is not None:
            raise ValueError('failed frontier attempt contains a schedule')
        elif self.failure is None:
            raise ValueError('failed frontier attempt lacks a failure trace')


@dataclass(frozen=True, slots=True)
class _PackCandidate:
    link: Link
    operation_ids: tuple[int, ...]
    value_ids: tuple[int, ...]
    words: int
    priority: tuple[object, ...]


def build_tree_operations(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
) -> tuple[TreeOperation, ...]:
    '''Build the canonical value-edge DAG for independently verified trees.'''

    report = verify_multicast_trees(workload, trees)
    operation_keys = tuple(
        sorted(
            (
                tree.value_id,
                sender,
                receiver,
            )
            for tree in trees
            for sender, receiver in tree.edges
        )
    )
    operation_id_by_key = {
        operation_key: operation_id
        for operation_id, operation_key in enumerate(operation_keys)
    }
    result: list[TreeOperation] = []
    for tree, depth_entries in zip(trees, report.depths_by_value):
        depths = dict(depth_entries)
        parent_by_node = {
            receiver: sender for sender, receiver in tree.edges
        }
        children: dict[int, list[int]] = defaultdict(list)
        for sender, receiver in tree.edges:
            children[sender].append(receiver)
        for entries in children.values():
            entries.sort()

        tail_by_node = {node: 0 for node in depths}
        for node, _ in sorted(
            depths.items(),
            key=lambda entry: (-entry[1], entry[0]),
        ):
            if children[node]:
                tail_by_node[node] = max(
                    1 + tail_by_node[child] for child in children[node]
                )

        for sender, receiver in tree.edges:
            key = (tree.value_id, sender, receiver)
            if sender == tree.root_pe:
                parent_id = None
            else:
                parent = parent_by_node[sender]
                parent_id = operation_id_by_key[
                    (tree.value_id, parent, sender)
                ]
            result.append(
                TreeOperation(
                    operation_id=operation_id_by_key[key],
                    value_id=tree.value_id,
                    sender_pe=sender,
                    receiver_pe=receiver,
                    payload_words=workload.demands[
                        tree.value_id
                    ].payload_words,
                    parent_operation_id=parent_id,
                    earliest_epoch=depths[receiver] - 1,
                    remaining_tail_epochs=tail_by_node[receiver],
                )
            )
    return tuple(sorted(result, key=lambda operation: operation.operation_id))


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


def _preflight_failure(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    operations: tuple[TreeOperation, ...],
    profile: AbstractProfile,
    horizon: int,
) -> FrontierFailureTrace | None:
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
        return FrontierFailureTrace(
            kind='preflight-memory',
            message='fixed-tree persistent residency exceeds profile memory',
            horizon=horizon,
            epoch=0,
            remaining_operation_count=len(operations),
            ready_operation_count=0,
            missed_operation_keys=(),
            missed_operation_links=(),
            missed_sender_pes=(),
            missed_receiver_pes=(),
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
        )
    if operations and not _resource_inventory(profile, 'receiver'):
        return _failure_trace(
            'preflight-receiver-resource',
            'profile has no named receiver resource',
            horizon,
            0,
            operations,
            operations,
        )
    return None


def _failure_trace(
    kind: str,
    message: str,
    horizon: int,
    epoch: int,
    remaining: tuple[TreeOperation, ...],
    missed: tuple[TreeOperation, ...],
    *,
    ready_count: int = 0,
) -> FrontierFailureTrace:
    return FrontierFailureTrace(
        kind=kind,
        message=message,
        horizon=horizon,
        epoch=epoch,
        remaining_operation_count=len(remaining),
        ready_operation_count=ready_count,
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
        memory_overflow_pes=(),
    )


def _greedy_pack(
    ordered: tuple[TreeOperation, ...],
    capacity: int,
) -> tuple[TreeOperation, ...]:
    chosen: list[TreeOperation] = []
    words = 0
    for operation in ordered:
        if words + operation.payload_words <= capacity:
            chosen.append(operation)
            words += operation.payload_words
    return tuple(chosen)


def _pack_priority(
    operations: tuple[TreeOperation, ...],
    *,
    epoch: int,
    horizon: int,
) -> tuple[object, ...]:
    slacks = tuple(
        operation.latest_epoch(horizon) - epoch for operation in operations
    )
    zero_slack = sum(slack == 0 for slack in slacks)
    near_slack = sum(slack <= 1 for slack in slacks)
    words = sum(operation.payload_words for operation in operations)
    return (
        -zero_slack,
        -near_slack,
        min(slacks),
        -sum(operation.remaining_tail_epochs for operation in operations),
        -len(operations),
        -words,
        tuple(operation.key for operation in operations),
    )


def _pack_candidates(
    operations: tuple[TreeOperation, ...],
    *,
    epoch: int,
    horizon: int,
    capacity: int,
) -> tuple[_PackCandidate, ...]:
    deadline_order = tuple(
        sorted(
            operations,
            key=lambda operation: (
                operation.latest_epoch(horizon),
                -operation.remaining_tail_epochs,
                -operation.payload_words,
                operation.key,
            ),
        )
    )
    orders = (
        deadline_order,
        tuple(
            sorted(
                operations,
                key=lambda operation: (
                    -operation.remaining_tail_epochs,
                    operation.latest_epoch(horizon),
                    -operation.payload_words,
                    operation.key,
                ),
            )
        ),
        tuple(
            sorted(
                operations,
                key=lambda operation: (
                    -operation.payload_words,
                    operation.latest_epoch(horizon),
                    -operation.remaining_tail_epochs,
                    operation.key,
                ),
            )
        ),
    )
    groups = {
        tuple(operation.operation_id for operation in _greedy_pack(order, capacity))
        for order in orders
    }
    groups.add((deadline_order[0].operation_id,))
    by_id = {
        operation.operation_id: operation for operation in operations
    }
    result: list[_PackCandidate] = []
    for operation_ids in sorted(groups):
        group = tuple(by_id[operation_id] for operation_id in operation_ids)
        canonical_group = tuple(sorted(group, key=lambda entry: entry.key))
        result.append(
            _PackCandidate(
                link=canonical_group[0].link,
                operation_ids=tuple(
                    operation.operation_id for operation in canonical_group
                ),
                value_ids=tuple(
                    operation.value_id for operation in canonical_group
                ),
                words=sum(
                    operation.payload_words for operation in canonical_group
                ),
                priority=_pack_priority(
                    canonical_group,
                    epoch=epoch,
                    horizon=horizon,
                ),
            )
        )
    return tuple(sorted(result, key=lambda candidate: candidate.priority))


def _choose_resource(
    pe: int,
    inventory: tuple[tuple[str, int], ...],
    uses: Counter[tuple[int, str]],
) -> str | None:
    for name, capacity in inventory:
        if uses[(pe, name)] < capacity:
            return name
    return None


def _slot_batches(
    ready: tuple[TreeOperation, ...],
    *,
    epoch: int,
    slot: int,
    horizon: int,
    profile: AbstractProfile,
) -> tuple[tuple[TransferBatch, ...], tuple[int, ...]]:
    by_link: dict[Link, list[TreeOperation]] = defaultdict(list)
    for operation in ready:
        by_link[operation.link].append(operation)

    candidates = tuple(
        min(
            _pack_candidates(
                tuple(sorted(link_operations, key=lambda entry: entry.key)),
                epoch=epoch,
                horizon=horizon,
                capacity=profile.max_batch_words,
            ),
            key=lambda candidate: candidate.priority,
        )
        for _, link_operations in sorted(by_link.items())
    )
    ordered_candidates = tuple(
        sorted(
            candidates,
            key=lambda candidate: (
                candidate.priority,
                candidate.link,
                candidate.value_ids,
            ),
        )
    )

    send_inventory = _resource_inventory(profile, 'sender')
    receive_inventory = _resource_inventory(profile, 'receiver')
    outgoing: Counter[int] = Counter()
    incoming: Counter[int] = Counter()
    send_uses: Counter[tuple[int, str]] = Counter()
    receive_uses: Counter[tuple[int, str]] = Counter()
    batches: list[TransferBatch] = []
    selected: list[int] = []
    for candidate in ordered_candidates:
        sender, receiver = candidate.link
        if outgoing[sender] >= profile.max_outgoing_batches_per_pe_slot:
            continue
        if incoming[receiver] >= profile.max_incoming_batches_per_pe_slot:
            continue
        send_resource = _choose_resource(
            sender,
            send_inventory,
            send_uses,
        )
        receive_resource = _choose_resource(
            receiver,
            receive_inventory,
            receive_uses,
        )
        if send_resource is None or receive_resource is None:
            continue
        batches.append(
            TransferBatch(
                epoch=epoch,
                slot=slot,
                sender_pe=sender,
                receiver_pe=receiver,
                value_ids=candidate.value_ids,
                send_resource=send_resource,
                receive_resource=receive_resource,
            )
        )
        selected.extend(candidate.operation_ids)
        outgoing[sender] += 1
        incoming[receiver] += 1
        send_uses[(sender, send_resource)] += 1
        receive_uses[(receiver, receive_resource)] += 1
    return (
        tuple(sorted(batches, key=lambda batch: batch.sort_key)),
        tuple(sorted(selected)),
    )


def attempt_fixed_tree_horizon(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    horizon: int,
    enforce_deadlines: bool = True,
) -> FrontierAttempt:
    '''Attempt one horizon without making a claim when the heuristic fails.'''

    if not isinstance(horizon, int) or isinstance(horizon, bool) or horizon < 0:
        raise ValueError('horizon must be a nonnegative integer')
    if horizon > MAX_IR_EPOCHS:
        raise ValueError('horizon exceeds the v1 schedule epoch limit')
    operations = build_tree_operations(workload, trees)
    preflight = _preflight_failure(
        workload,
        trees,
        operations,
        profile,
        horizon,
    )
    if preflight is not None:
        return FrontierAttempt(
            status='failed',
            horizon=horizon,
            schedule=None,
            verification=None,
            failure=preflight,
            operation_count=len(operations),
            scheduled_operation_count=0,
        )

    remaining = {operation.operation_id for operation in operations}
    completed_epoch: dict[int, int] = {}
    batches: list[TransferBatch] = []
    for epoch in range(horizon):
        remaining_operations = tuple(
            operations[operation_id] for operation_id in sorted(remaining)
        )
        if enforce_deadlines:
            expired = tuple(
                operation
                for operation in remaining_operations
                if operation.latest_epoch(horizon) < epoch
            )
            if expired:
                failure = _failure_trace(
                    'deadline-missed',
                    'an unscheduled operation is past its causal tail deadline',
                    horizon,
                    epoch,
                    remaining_operations,
                    expired,
                )
                return FrontierAttempt(
                    'failed',
                    horizon,
                    None,
                    None,
                    failure,
                    len(operations),
                    len(completed_epoch),
                )

        epoch_ready = {
            operation.operation_id
            for operation in remaining_operations
            if operation.parent_operation_id is None
            or completed_epoch.get(operation.parent_operation_id, epoch) < epoch
        }
        ready_at_start_count = len(epoch_ready)
        made_progress = False
        for slot in range(profile.slots_per_epoch):
            ready_operations = tuple(
                operations[operation_id]
                for operation_id in sorted(epoch_ready)
            )
            if not ready_operations:
                break
            slot_batches, selected = _slot_batches(
                ready_operations,
                epoch=epoch,
                slot=slot,
                horizon=horizon,
                profile=profile,
            )
            if not selected:
                break
            batches.extend(slot_batches)
            for operation_id in selected:
                epoch_ready.remove(operation_id)
                remaining.remove(operation_id)
                completed_epoch[operation_id] = epoch
            made_progress = True

        if enforce_deadlines:
            missed = tuple(
                operations[operation_id]
                for operation_id in sorted(remaining)
                if operations[operation_id].latest_epoch(horizon) <= epoch
            )
            if missed:
                remaining_operations = tuple(
                    operations[operation_id]
                    for operation_id in sorted(remaining)
                )
                failure = _failure_trace(
                    'deadline-missed',
                    'slot resources left a due operation unscheduled',
                    horizon,
                    epoch,
                    remaining_operations,
                    missed,
                    ready_count=ready_at_start_count,
                )
                return FrontierAttempt(
                    'failed',
                    horizon,
                    None,
                    None,
                    failure,
                    len(operations),
                    len(completed_epoch),
                )
        if not remaining:
            break
        if not made_progress:
            remaining_operations = tuple(
                operations[operation_id]
                for operation_id in sorted(remaining)
            )
            failure = _failure_trace(
                'frontier-stalled',
                'no ready operation could acquire abstract slot resources',
                horizon,
                epoch,
                remaining_operations,
                remaining_operations,
                ready_count=ready_at_start_count,
            )
            return FrontierAttempt(
                'failed',
                horizon,
                None,
                None,
                failure,
                len(operations),
                len(completed_epoch),
            )

    if remaining:
        remaining_operations = tuple(
            operations[operation_id] for operation_id in sorted(remaining)
        )
        failure = _failure_trace(
            'horizon-exhausted',
            'the bounded horizon ended before all operations were scheduled',
            horizon,
            horizon,
            remaining_operations,
            remaining_operations,
        )
        return FrontierAttempt(
            'failed',
            horizon,
            None,
            None,
            failure,
            len(operations),
            len(completed_epoch),
        )

    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=tuple(sorted(batches, key=lambda batch: batch.sort_key)),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm=FRONTIER_ALGORITHM,
        provenance=(
            ('deadline_policy', 'causal-tail' if enforce_deadlines else 'none'),
            ('requested_horizon', str(horizon)),
        ),
    )
    verification = verify_schedule(schedule, profile=profile)
    return FrontierAttempt(
        status='feasible',
        horizon=horizon,
        schedule=schedule,
        verification=verification,
        failure=None,
        operation_count=len(operations),
        scheduled_operation_count=len(completed_epoch),
    )
