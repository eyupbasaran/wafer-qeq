'''Fail-closed verification for abstract multicast schedule IR.

This module deliberately separates logical multicast semantics from limits
supplied by an externally reviewed, content-hash-bound abstract profile. It
does not claim CSL image or physical WSE legality.
'''

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, replace

from .ir import (
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
)


UNVERIFIED_WSE_FEATURES = (
    'active_and_envelope_masks',
    'buffers_and_pending_receives',
    'colors_and_router_configuration',
    'descriptor_and_local_memory_bytes',
    'dsrs_and_microthreads',
    'packing_and_terminal_deposition_slots',
    'queues_and_task_ids',
    'storage_allocation_and_liveness',
)


class ScheduleViolation(ValueError):
    '''Raised when abstract schedule semantics or profile limits are violated.'''


@dataclass(frozen=True, slots=True)
class TreeVerificationReport:
    value_count: int
    tree_edge_count: int
    nodes_by_value: tuple[frozenset[int], ...]
    depths_by_value: tuple[tuple[tuple[int, int], ...], ...]


@dataclass(frozen=True, slots=True)
class VerificationReport:
    schedule_sha256: str
    scope: str
    abstract_profile_id: str | None
    abstract_profile_sha256: str | None
    abstract_resources_verified: bool
    unverified_wse_features: tuple[str, ...]
    value_count: int
    tree_edge_count: int
    batch_count: int
    epoch_count: int
    used_step_count: int
    delivered_memberships: int
    transit_only_memberships: int
    maximum_resident_values_on_one_pe: int
    maximum_resident_words_on_one_pe: int
    maximum_batch_words: int


@dataclass(slots=True)
class _SemanticState:
    report: VerificationReport
    batches_by_step: dict[tuple[int, int], tuple[object, ...]]
    batch_words: dict[object, int]


def _fail(message: str) -> None:
    raise ScheduleViolation(message)


def _validate_tree(
    workload: WorkloadIR,
    tree: MulticastTree,
    value_id: int,
) -> tuple[frozenset[int], tuple[tuple[int, int], ...]]:
    mesh = workload.mesh
    demand = workload.demands[value_id]
    if tree.value_id != value_id:
        _fail(f'tree {value_id} has a mismatched value_id')
    if tree.root_pe != demand.source_pe:
        _fail(f'tree {value_id} root differs from its demand source')
    if tree.terminal_pes != demand.terminal_pes:
        _fail(f'tree {value_id} terminals differ from its exact demand')
    try:
        mesh.require_pe(tree.root_pe)
        for terminal in tree.terminal_pes:
            mesh.require_pe(terminal)
    except ValueError as error:
        _fail(f'tree {value_id} uses an invalid PE: {error}')

    nodes = {tree.root_pe}
    indegree: Counter[int] = Counter()
    children: dict[int, list[int]] = defaultdict(list)
    for sender, receiver in tree.edges:
        try:
            mesh.require_pe(sender)
            mesh.require_pe(receiver)
        except ValueError as error:
            _fail(f'tree {value_id} uses an invalid PE: {error}')
        if not mesh.is_adjacent(sender, receiver):
            _fail(f'tree {value_id} contains non-adjacent edge {(sender, receiver)}')
        nodes.update((sender, receiver))
        indegree[receiver] += 1
        children[sender].append(receiver)

    if indegree[tree.root_pe] != 0:
        _fail(f'tree {value_id} root has an incoming edge')
    for node in nodes:
        if node != tree.root_pe and indegree[node] != 1:
            _fail(f'tree {value_id} node {node} does not have exactly one parent')
    if len(tree.edges) != len(nodes) - 1:
        _fail(f'tree {value_id} does not have arborescence edge count')

    depths = {tree.root_pe: 0}
    frontier = [tree.root_pe]
    while frontier:
        sender = frontier.pop()
        for receiver in children[sender]:
            if receiver in depths:
                _fail(f'tree {value_id} contains a directed cycle')
            depths[receiver] = depths[sender] + 1
            frontier.append(receiver)
    if set(depths) != nodes:
        _fail(f'tree {value_id} is disconnected or contains a detached cycle')
    missing = set(demand.terminal_pes) - set(depths)
    if missing:
        _fail(f'tree {value_id} misses terminals {sorted(missing)}')
    return frozenset(nodes), tuple(sorted(depths.items()))


def verify_multicast_trees(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
) -> TreeVerificationReport:
    '''Verify exact rooted adjacent-link arborescences independent of batches.'''

    if not isinstance(trees, tuple):
        _fail('trees must be a tuple')
    if len(trees) != len(workload.demands):
        _fail('trees must contain one entry per workload demand')
    nodes: list[frozenset[int]] = []
    depths: list[tuple[tuple[int, int], ...]] = []
    for value_id, tree in enumerate(trees):
        if not isinstance(tree, MulticastTree):
            _fail(f'tree {value_id} is not a MulticastTree')
        tree_nodes, tree_depths = _validate_tree(workload, tree, value_id)
        nodes.append(tree_nodes)
        depths.append(tree_depths)
    return TreeVerificationReport(
        value_count=len(workload.demands),
        tree_edge_count=sum(len(tree.edges) for tree in trees),
        nodes_by_value=tuple(nodes),
        depths_by_value=tuple(depths),
    )


def _analyze_semantics(schedule: ScheduleIR) -> _SemanticState:
    mesh = schedule.workload.mesh
    tree_report = verify_multicast_trees(schedule.workload, schedule.trees)
    tree_edges = {
        (tree.value_id, sender, receiver)
        for tree in schedule.trees
        for sender, receiver in tree.edges
    }
    scheduled_edges: Counter[tuple[int, int, int]] = Counter()
    batch_words: dict[object, int] = {}
    batches_by_epoch: dict[int, list[object]] = defaultdict(list)
    batches_by_step_mutable: dict[tuple[int, int], list[object]] = defaultdict(list)

    for batch in schedule.batches:
        try:
            mesh.require_pe(batch.sender_pe)
            mesh.require_pe(batch.receiver_pe)
        except ValueError as error:
            _fail(f'batch uses an invalid PE: {error}')
        if not mesh.is_adjacent(batch.sender_pe, batch.receiver_pe):
            _fail(
                'batch contains non-adjacent link '
                f'{(batch.sender_pe, batch.receiver_pe)}'
            )
        words = 0
        for value_id in batch.value_ids:
            if value_id >= len(schedule.workload.demands):
                _fail(f'batch references unknown value {value_id}')
            edge = (value_id, batch.sender_pe, batch.receiver_pe)
            if edge not in tree_edges:
                _fail(f'batch schedules edge {edge} absent from its tree')
            scheduled_edges[edge] += 1
            words += schedule.workload.demands[value_id].payload_words
        batch_words[batch] = words
        batches_by_epoch[batch.epoch].append(batch)
        batches_by_step_mutable[(batch.epoch, batch.slot)].append(batch)

    missing_edges = sorted(tree_edges - set(scheduled_edges))
    if missing_edges:
        _fail(f'tree edge is not scheduled: {missing_edges[0]}')
    duplicate_edges = sorted(
        edge for edge, count in scheduled_edges.items() if count != 1
    )
    if duplicate_edges:
        _fail(f'tree edge is scheduled more than once: {duplicate_edges[0]}')

    occupied_epochs = tuple(sorted(batches_by_epoch))
    if occupied_epochs != tuple(range(len(occupied_epochs))):
        _fail('occupied epochs must be canonical and contiguous from zero')

    resident: list[set[int]] = [set() for _ in range(mesh.pe_count)]
    for demand in schedule.workload.demands:
        resident[demand.source_pe].add(demand.value_id)

    for epoch in occupied_epochs:
        epoch_start = tuple(frozenset(values) for values in resident)
        additions: set[tuple[int, int]] = set()
        for batch in batches_by_epoch[epoch]:
            for value_id in batch.value_ids:
                if value_id not in epoch_start[batch.sender_pe]:
                    _fail(
                        f'epoch {epoch} sends value {value_id} from PE '
                        f'{batch.sender_pe} before it is resident'
                    )
                delivery = (batch.receiver_pe, value_id)
                if value_id in epoch_start[batch.receiver_pe] or delivery in additions:
                    _fail(
                        f'epoch {epoch} delivers value {value_id} to PE '
                        f'{batch.receiver_pe} more than once'
                    )
                additions.add(delivery)
        for receiver_pe, value_id in additions:
            resident[receiver_pe].add(value_id)

    for demand in schedule.workload.demands:
        observed = {
            pe for pe, values in enumerate(resident) if demand.value_id in values
        }
        missing = set(demand.terminal_pes) - observed
        if missing:
            _fail(
                f'final schedule misses value {demand.value_id} terminals '
                f'{sorted(missing)}'
            )
        expected_nodes = set(tree_report.nodes_by_value[demand.value_id])
        if observed != expected_nodes:
            _fail(
                f'value {demand.value_id} residency differs from tree nodes: '
                f'observed={sorted(observed)}, expected={sorted(expected_nodes)}'
            )

    resident_counts = [len(values) for values in resident]
    resident_words = [
        sum(schedule.workload.demands[value_id].payload_words for value_id in values)
        for values in resident
    ]
    required_memberships = sum(
        len(demand.terminal_pes) for demand in schedule.workload.demands
    )
    delivered_memberships = sum(resident_counts)
    report = VerificationReport(
        schedule_sha256=schedule_sha256(schedule),
        scope='abstract-multicast-semantics-v1',
        abstract_profile_id=None,
        abstract_profile_sha256=None,
        abstract_resources_verified=False,
        unverified_wse_features=(
            'abstract_resource_profile',
            *UNVERIFIED_WSE_FEATURES,
        ),
        value_count=len(schedule.workload.demands),
        tree_edge_count=tree_report.tree_edge_count,
        batch_count=len(schedule.batches),
        epoch_count=len(occupied_epochs),
        used_step_count=len(batches_by_step_mutable),
        delivered_memberships=delivered_memberships,
        transit_only_memberships=delivered_memberships - required_memberships,
        maximum_resident_values_on_one_pe=max(resident_counts, default=0),
        maximum_resident_words_on_one_pe=max(resident_words, default=0),
        maximum_batch_words=max(batch_words.values(), default=0),
    )
    return _SemanticState(
        report=report,
        batches_by_step={
            step: tuple(batches)
            for step, batches in batches_by_step_mutable.items()
        },
        batch_words=batch_words,
    )


def verify_semantics(schedule: ScheduleIR) -> VerificationReport:
    '''Verify only the abstract tree, transfer, and epoch-barrier semantics.'''

    return _analyze_semantics(schedule).report


def _verify_profile_resources(
    schedule: ScheduleIR,
    profile: AbstractProfile,
    state: _SemanticState,
) -> VerificationReport:
    profile_digest = abstract_profile_sha256(profile)
    if schedule.abstract_profile_sha256 != profile_digest:
        _fail(
            'schedule abstract profile digest does not match supplied profile'
        )
    capacities = dict(profile.resource_capacities)
    for batch, words in state.batch_words.items():
        if batch.slot >= profile.slots_per_epoch:
            _fail(
                f'batch slot {batch.slot} exceeds profile slots_per_epoch '
                f'{profile.slots_per_epoch}'
            )
        if words > profile.max_batch_words:
            _fail(
                f'batch uses {words} words but profile limit is '
                f'{profile.max_batch_words}'
            )
        send_name = f'sender:{batch.send_resource}'
        receive_name = f'receiver:{batch.receive_resource}'
        if send_name not in capacities:
            _fail(f'batch references unknown abstract resource {send_name!r}')
        if receive_name not in capacities:
            _fail(f'batch references unknown abstract resource {receive_name!r}')

    for step, batches in state.batches_by_step.items():
        directed_links: set[tuple[int, int]] = set()
        resource_uses: Counter[tuple[int, str]] = Counter()
        outgoing: Counter[int] = Counter()
        incoming: Counter[int] = Counter()
        for batch in batches:
            link = (batch.sender_pe, batch.receiver_pe)
            if link in directed_links:
                _fail(f'step {step} reuses directed link {link}')
            directed_links.add(link)
            resource_uses[(batch.sender_pe, f'sender:{batch.send_resource}')] += 1
            resource_uses[(batch.receiver_pe, f'receiver:{batch.receive_resource}')] += 1
            outgoing[batch.sender_pe] += 1
            incoming[batch.receiver_pe] += 1
        for (pe, resource_name), count in resource_uses.items():
            if count > capacities[resource_name]:
                _fail(
                    f'step {step} uses {resource_name!r} {count} times on PE '
                    f'{pe}, exceeding capacity {capacities[resource_name]}'
                )
        if outgoing and max(outgoing.values()) > (
            profile.max_outgoing_batches_per_pe_slot
        ):
            _fail(f'step {step} exceeds profile per-PE outgoing capacity')
        if incoming and max(incoming.values()) > (
            profile.max_incoming_batches_per_pe_slot
        ):
            _fail(f'step {step} exceeds profile per-PE incoming capacity')

    if (
        state.report.maximum_resident_words_on_one_pe
        > profile.max_resident_words_per_pe
    ):
        _fail(
            f'maximum resident words '
            f'{state.report.maximum_resident_words_on_one_pe} exceeds profile '
            f'limit {profile.max_resident_words_per_pe}'
        )
    return replace(
        state.report,
        scope='abstract-link-slot-v1',
        abstract_profile_id=profile.profile_id,
        abstract_profile_sha256=profile_digest,
        abstract_resources_verified=True,
        unverified_wse_features=UNVERIFIED_WSE_FEATURES,
    )


def verify_abstract_resources(
    schedule: ScheduleIR,
    *,
    profile: AbstractProfile,
) -> VerificationReport:
    '''Verify semantic schedule use against a hash-bound abstract profile.'''

    state = _analyze_semantics(schedule)
    return _verify_profile_resources(schedule, profile, state)


def verify_schedule(
    schedule: ScheduleIR,
    *,
    profile: AbstractProfile,
) -> VerificationReport:
    '''Verify abstract semantics and externally supplied profile constraints.'''

    return verify_abstract_resources(schedule, profile=profile)
