'''Exact exhaustive synthesis for tiny abstract multicast schedules.

The oracle searches monotone value-residency states.  A transition is one
causal epoch containing up to the profile slot count.  Every legal adjacent
link transfer, packing subset, slot conflict pattern, and transit delivery is
enumerated.  Breadth-first search therefore proves minimum epoch count for the
fixed placement represented by WorkloadIR, or proves infeasibility when the
finite state space is exhausted.
'''

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import itertools
import json
import math

from .ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from .verify import verify_schedule


ORACLE_SCHEMA = 'waferqeq.exact-abstract-schedule-oracle'
ORACLE_VERSION = 1
MAX_EXACT_PES = 8
MAX_EXACT_VALUES = 8
LOGICAL_PROBLEM_SCHEMA = 'waferqeq.logical-sparse-exchange-problem'

State = tuple[int, ...]


class OracleSearchLimit(RuntimeError):
    '''Raised without an optimality claim when an explicit search cap is hit.'''


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


@dataclass(frozen=True, slots=True)
class LogicalValueDemand:
    value_id: int
    source_vertex: int
    terminal_vertices: tuple[int, ...]
    payload_words: int

    def __post_init__(self) -> None:
        if not _is_int(self.value_id) or self.value_id < 0:
            raise ValueError('logical value_id must be a nonnegative integer')
        if not _is_int(self.source_vertex) or self.source_vertex < 0:
            raise ValueError('source_vertex must be a nonnegative integer')
        if not _is_int(self.payload_words) or self.payload_words <= 0:
            raise ValueError('payload_words must be a positive integer')
        if not isinstance(self.terminal_vertices, tuple) or not self.terminal_vertices:
            raise ValueError('terminal_vertices must be a nonempty tuple')
        if any(not _is_int(vertex) or vertex < 0 for vertex in self.terminal_vertices):
            raise ValueError('terminal vertices must be nonnegative integers')
        if self.terminal_vertices != tuple(sorted(set(self.terminal_vertices))):
            raise ValueError('terminal_vertices must be sorted and unique')
        if self.source_vertex not in self.terminal_vertices:
            raise ValueError('terminal_vertices must include source_vertex')


@dataclass(frozen=True, slots=True)
class LogicalExchangeProblem:
    mesh: MeshSpec
    vertex_count: int
    demands: tuple[LogicalValueDemand, ...]
    label: str
    version: int = ORACLE_VERSION
    schema: str = LOGICAL_PROBLEM_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != LOGICAL_PROBLEM_SCHEMA or self.version != ORACLE_VERSION:
            raise ValueError('unsupported logical problem schema or version')
        if not isinstance(self.mesh, MeshSpec):
            raise TypeError('logical problem mesh must be a MeshSpec')
        if not _is_int(self.vertex_count) or not (
            1 <= self.vertex_count <= MAX_EXACT_PES
        ):
            raise ValueError(f'vertex_count must be in 1..{MAX_EXACT_PES}')
        if self.vertex_count > self.mesh.pe_count:
            raise ValueError('vertex_count exceeds available mesh PEs')
        if not isinstance(self.demands, tuple) or not self.demands:
            raise ValueError('logical demands must be a nonempty tuple')
        if len(self.demands) > MAX_EXACT_VALUES:
            raise ValueError('logical problem exceeds exact value limit')
        if not all(isinstance(demand, LogicalValueDemand) for demand in self.demands):
            raise TypeError('logical demands must contain LogicalValueDemand objects')
        if tuple(demand.value_id for demand in self.demands) != tuple(
            range(len(self.demands))
        ):
            raise ValueError('logical demands must use contiguous value IDs')
        for demand in self.demands:
            if demand.source_vertex >= self.vertex_count or any(
                vertex >= self.vertex_count
                for vertex in demand.terminal_vertices
            ):
                raise ValueError('logical demand references an unknown vertex')
        if not isinstance(self.label, str) or not self.label:
            raise ValueError('logical problem label must be nonempty')


@dataclass(frozen=True, slots=True)
class ExactPlacementResult:
    status: str
    placement: tuple[int, ...] | None
    oracle_result: ExactOracleResult | None
    logical_problem_sha256: str
    abstract_profile_sha256: str
    evaluated_placement_count: int
    feasible_placement_count: int
    total_explored_state_count: int
    total_expanded_state_count: int
    total_generated_epoch_action_count: int
    placement_results_sha256: str
    scope: str = 'injective-placement-route-pack-slot-epoch-v1'

    def __post_init__(self) -> None:
        if self.status not in {'optimal', 'infeasible'}:
            raise ValueError('placement result status is invalid')
        if self.status == 'optimal':
            if self.placement is None or self.oracle_result is None:
                raise ValueError('optimal placement result is incomplete')
            if self.oracle_result.status != 'optimal':
                raise ValueError('chosen placement oracle result is not optimal')
        elif self.placement is not None or self.oracle_result is not None:
            raise ValueError('infeasible placement result cannot contain a choice')

    @property
    def schedule(self) -> ScheduleIR | None:
        return self.oracle_result.schedule if self.oracle_result is not None else None

    @property
    def optimal_epoch_count(self) -> int | None:
        return (
            self.oracle_result.optimal_epoch_count
            if self.oracle_result is not None
            else None
        )


@dataclass(frozen=True, slots=True)
class ExactOracleResult:
    status: str
    schedule: ScheduleIR | None
    optimal_epoch_count: int | None
    workload_sha256: str
    abstract_profile_sha256: str
    explored_state_count: int
    expanded_state_count: int
    generated_epoch_action_count: int
    frontier_state_counts: tuple[int, ...]
    frontier_sha256: tuple[str, ...]
    scope: str = 'fixed-placement-route-pack-slot-epoch-v1'
    schema: str = ORACLE_SCHEMA
    version: int = ORACLE_VERSION

    def __post_init__(self) -> None:
        if self.status not in {'optimal', 'infeasible'}:
            raise ValueError('oracle status must be optimal or infeasible')
        if self.status == 'optimal':
            if self.schedule is None or self.optimal_epoch_count is None:
                raise ValueError('optimal result requires schedule and objective')
        elif self.schedule is not None or self.optimal_epoch_count is not None:
            raise ValueError('infeasible result cannot contain a schedule')


@dataclass(frozen=True, slots=True)
class _PackedBatch:
    sender_pe: int
    receiver_pe: int
    value_ids: tuple[int, ...]

    @property
    def key(self) -> tuple[object, ...]:
        return self.sender_pe, self.receiver_pe, self.value_ids

    @property
    def deliveries(self) -> tuple[tuple[int, int], ...]:
        return tuple((self.receiver_pe, value_id) for value_id in self.value_ids)


@dataclass(frozen=True, slots=True)
class _AssignedBatch:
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


EpochAction = tuple[_AssignedBatch, ...]


def _frontier_digest(states: tuple[State, ...]) -> str:
    payload = json.dumps(
        [list(state) for state in states],
        separators=(',', ':'),
        ensure_ascii=True,
    ).encode('ascii')
    return hashlib.sha256(payload).hexdigest()


def oracle_result_record(result: ExactOracleResult) -> dict[str, object]:
    return {
        'schema': result.schema,
        'version': result.version,
        'scope': result.scope,
        'status': result.status,
        'workload_sha256': result.workload_sha256,
        'abstract_profile_sha256': result.abstract_profile_sha256,
        'schedule_sha256': (
            schedule_sha256(result.schedule) if result.schedule is not None else None
        ),
        'optimal_epoch_count': result.optimal_epoch_count,
        'explored_state_count': result.explored_state_count,
        'expanded_state_count': result.expanded_state_count,
        'generated_epoch_action_count': result.generated_epoch_action_count,
        'frontier_state_counts': list(result.frontier_state_counts),
        'frontier_sha256': list(result.frontier_sha256),
        'proof_method': 'complete-breadth-first-enumeration-of-monotone-residency-states',
    }


def oracle_result_sha256(result: ExactOracleResult) -> str:
    payload = json.dumps(
        oracle_result_record(result),
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')
    return hashlib.sha256(payload).hexdigest()


def _directed_links(workload: WorkloadIR) -> tuple[tuple[int, int], ...]:
    mesh = workload.mesh
    links: list[tuple[int, int]] = []
    for sender in range(mesh.pe_count):
        sender_x, sender_y = mesh.coordinates(sender)
        neighbors: list[int] = []
        if sender_x > 0:
            neighbors.append(mesh.rank(sender_x - 1, sender_y))
        if sender_x + 1 < mesh.width:
            neighbors.append(mesh.rank(sender_x + 1, sender_y))
        if sender_y > 0:
            neighbors.append(mesh.rank(sender_x, sender_y - 1))
        if sender_y + 1 < mesh.height:
            neighbors.append(mesh.rank(sender_x, sender_y + 1))
        links.extend((sender, receiver) for receiver in sorted(neighbors))
    return tuple(links)


def _resource_inventory(
    profile: AbstractProfile,
    prefix: str,
) -> tuple[str, ...]:
    expanded: list[str] = []
    marker = f'{prefix}:'
    for name, capacity in profile.resource_capacities:
        if name.startswith(marker) and name[len(marker):]:
            expanded.extend([name[len(marker):]] * capacity)
    return tuple(expanded)


def _resident_words(workload: WorkloadIR, state: State) -> tuple[int, ...]:
    result = [0] * workload.mesh.pe_count
    for demand, resident_mask in zip(workload.demands, state):
        for pe in range(workload.mesh.pe_count):
            if resident_mask & (1 << pe):
                result[pe] += demand.payload_words
    return tuple(result)


def _initial_state(workload: WorkloadIR) -> State:
    return tuple(1 << demand.source_pe for demand in workload.demands)


def _terminal_masks(workload: WorkloadIR) -> State:
    return tuple(
        sum(1 << pe for pe in demand.terminal_pes)
        for demand in workload.demands
    )


def _is_goal(state: State, terminal_masks: State) -> bool:
    return all(
        resident_mask & terminal_mask == terminal_mask
        for resident_mask, terminal_mask in zip(state, terminal_masks)
    )


def _batch_subsets(
    ready_values: tuple[int, ...],
    workload: WorkloadIR,
    max_batch_words: int,
) -> tuple[tuple[int, ...], ...]:
    result: list[tuple[int, ...]] = []
    for count in range(1, len(ready_values) + 1):
        for values in itertools.combinations(ready_values, count):
            words = sum(workload.demands[value].payload_words for value in values)
            if words <= max_batch_words:
                result.append(values)
    return tuple(result)


def _slot_configurations(
    workload: WorkloadIR,
    profile: AbstractProfile,
    state: State,
    terminal_masks: State,
) -> tuple[tuple[_PackedBatch, ...], ...]:
    send_resources = _resource_inventory(profile, 'sender')
    receive_resources = _resource_inventory(profile, 'receiver')
    send_capacity = min(
        profile.max_outgoing_batches_per_pe_slot,
        len(send_resources),
    )
    receive_capacity = min(
        profile.max_incoming_batches_per_pe_slot,
        len(receive_resources),
    )
    if send_capacity == 0 or receive_capacity == 0:
        return ()

    resident_words = _resident_words(workload, state)
    link_options: list[tuple[tuple[int, int], tuple[tuple[int, ...], ...]]] = []
    for sender, receiver in _directed_links(workload):
        ready = tuple(
            value_id
            for value_id, resident_mask in enumerate(state)
            if resident_mask & (1 << sender)
            and not resident_mask & (1 << receiver)
            and resident_mask & terminal_masks[value_id]
            != terminal_masks[value_id]
        )
        options = _batch_subsets(ready, workload, profile.max_batch_words)
        if options:
            link_options.append(((sender, receiver), options))

    canonical_by_delta: dict[State, tuple[_PackedBatch, ...]] = {}

    def visit(
        link_index: int,
        chosen: list[_PackedBatch],
        outgoing: Counter[int],
        incoming: Counter[int],
        deliveries: set[tuple[int, int]],
        added_words: Counter[int],
        delta_masks: list[int],
    ) -> None:
        if link_index == len(link_options):
            if not chosen:
                return
            delta = tuple(delta_masks)
            candidate = tuple(sorted(chosen, key=lambda batch: batch.key))
            previous = canonical_by_delta.get(delta)
            if previous is None or tuple(batch.key for batch in candidate) < tuple(
                batch.key for batch in previous
            ):
                canonical_by_delta[delta] = candidate
            return

        visit(
            link_index + 1,
            chosen,
            outgoing,
            incoming,
            deliveries,
            added_words,
            delta_masks,
        )
        (sender, receiver), options = link_options[link_index]
        if outgoing[sender] >= send_capacity or incoming[receiver] >= receive_capacity:
            return
        for values in options:
            new_deliveries = tuple((receiver, value_id) for value_id in values)
            if any(delivery in deliveries for delivery in new_deliveries):
                continue
            words = sum(workload.demands[value_id].payload_words for value_id in values)
            if (
                resident_words[receiver]
                + added_words[receiver]
                + words
                > profile.max_resident_words_per_pe
            ):
                continue
            batch = _PackedBatch(sender, receiver, values)
            chosen.append(batch)
            outgoing[sender] += 1
            incoming[receiver] += 1
            added_words[receiver] += words
            for delivery in new_deliveries:
                deliveries.add(delivery)
                delta_masks[delivery[1]] |= 1 << receiver
            visit(
                link_index + 1,
                chosen,
                outgoing,
                incoming,
                deliveries,
                added_words,
                delta_masks,
            )
            for delivery in new_deliveries:
                deliveries.remove(delivery)
                delta_masks[delivery[1]] &= ~(1 << receiver)
            added_words[receiver] -= words
            outgoing[sender] -= 1
            incoming[receiver] -= 1
            chosen.pop()

    visit(
        0,
        [],
        Counter(),
        Counter(),
        set(),
        Counter(),
        [0] * len(workload.demands),
    )
    return tuple(
        canonical_by_delta[delta]
        for delta in sorted(canonical_by_delta)
    )


def _assign_resources(
    batches: tuple[_PackedBatch, ...],
    slot: int,
    profile: AbstractProfile,
) -> tuple[_AssignedBatch, ...]:
    send_inventory = _resource_inventory(profile, 'sender')
    receive_inventory = _resource_inventory(profile, 'receiver')
    send_assignment: dict[int, str] = {}
    receive_assignment: dict[int, str] = {}
    outgoing: dict[int, list[int]] = defaultdict(list)
    incoming: dict[int, list[int]] = defaultdict(list)
    for index, batch in enumerate(batches):
        outgoing[batch.sender_pe].append(index)
        incoming[batch.receiver_pe].append(index)
    for indices in outgoing.values():
        if len(indices) > len(send_inventory):
            raise AssertionError('slot configuration exceeds send resources')
        for index, resource in zip(sorted(indices), send_inventory):
            send_assignment[index] = resource
    for indices in incoming.values():
        if len(indices) > len(receive_inventory):
            raise AssertionError('slot configuration exceeds receive resources')
        for index, resource in zip(sorted(indices), receive_inventory):
            receive_assignment[index] = resource
    return tuple(
        _AssignedBatch(
            slot=slot,
            sender_pe=batch.sender_pe,
            receiver_pe=batch.receiver_pe,
            value_ids=batch.value_ids,
            send_resource=send_assignment[index],
            receive_resource=receive_assignment[index],
        )
        for index, batch in enumerate(batches)
    )


def _epoch_actions(
    workload: WorkloadIR,
    profile: AbstractProfile,
    state: State,
    terminal_masks: State,
) -> tuple[tuple[State, EpochAction], ...]:
    configs = _slot_configurations(workload, profile, state, terminal_masks)
    if not configs:
        return ()
    resident_words = _resident_words(workload, state)
    canonical_by_state: dict[State, EpochAction] = {}

    def combine(
        start: int,
        selected: list[tuple[_PackedBatch, ...]],
        deliveries: set[tuple[int, int]],
        added_words: Counter[int],
        delta_masks: list[int],
    ) -> None:
        if selected:
            next_state = tuple(
                resident_mask | delta
                for resident_mask, delta in zip(state, delta_masks)
            )
            assigned = tuple(
                assigned_batch
                for slot, config in enumerate(selected)
                for assigned_batch in _assign_resources(config, slot, profile)
            )
            action = tuple(sorted(assigned, key=lambda batch: batch.key))
            previous = canonical_by_state.get(next_state)
            if previous is None or tuple(batch.key for batch in action) < tuple(
                batch.key for batch in previous
            ):
                canonical_by_state[next_state] = action
        if len(selected) == profile.slots_per_epoch:
            return
        for config_index in range(start, len(configs)):
            config = configs[config_index]
            config_deliveries = tuple(
                delivery for batch in config for delivery in batch.deliveries
            )
            if any(delivery in deliveries for delivery in config_deliveries):
                continue
            config_words: Counter[int] = Counter()
            for receiver, value_id in config_deliveries:
                config_words[receiver] += workload.demands[value_id].payload_words
            if any(
                resident_words[receiver]
                + added_words[receiver]
                + words
                > profile.max_resident_words_per_pe
                for receiver, words in config_words.items()
            ):
                continue
            selected.append(config)
            for receiver, value_id in config_deliveries:
                deliveries.add((receiver, value_id))
                delta_masks[value_id] |= 1 << receiver
            added_words.update(config_words)
            combine(
                config_index + 1,
                selected,
                deliveries,
                added_words,
                delta_masks,
            )
            added_words.subtract(config_words)
            for receiver, value_id in config_deliveries:
                deliveries.remove((receiver, value_id))
                delta_masks[value_id] &= ~(1 << receiver)
            selected.pop()

    combine(
        0,
        [],
        set(),
        Counter(),
        [0] * len(workload.demands),
    )
    return tuple(
        (next_state, canonical_by_state[next_state])
        for next_state in sorted(canonical_by_state)
    )


def _reconstruct_schedule(
    workload: WorkloadIR,
    profile: AbstractProfile,
    goal_state: State,
    parents: dict[State, tuple[State, EpochAction]],
) -> ScheduleIR:
    reverse_actions: list[EpochAction] = []
    state = goal_state
    while state in parents:
        previous, action = parents[state]
        reverse_actions.append(action)
        state = previous
    actions = tuple(reversed(reverse_actions))
    edges_by_value: list[set[tuple[int, int]]] = [
        set() for _ in workload.demands
    ]
    transfers: list[TransferBatch] = []
    for epoch, action in enumerate(actions):
        for batch in action:
            transfers.append(
                TransferBatch(
                    epoch=epoch,
                    slot=batch.slot,
                    sender_pe=batch.sender_pe,
                    receiver_pe=batch.receiver_pe,
                    value_ids=batch.value_ids,
                    send_resource=batch.send_resource,
                    receive_resource=batch.receive_resource,
                )
            )
            for value_id in batch.value_ids:
                edges_by_value[value_id].add(
                    (batch.sender_pe, batch.receiver_pe)
                )
    trees = tuple(
        MulticastTree(
            value_id=demand.value_id,
            root_pe=demand.source_pe,
            terminal_pes=demand.terminal_pes,
            edges=tuple(sorted(edges_by_value[demand.value_id])),
        )
        for demand in workload.demands
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=tuple(sorted(transfers, key=lambda batch: batch.sort_key)),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='exact-exhaustive-residency-bfs-v1',
        provenance=(
            ('objective', 'minimum-causal-epochs'),
            ('oracle_schema', ORACLE_SCHEMA),
            ('oracle_version', str(ORACLE_VERSION)),
        ),
    )
    verify_schedule(schedule, profile=profile)
    return schedule


def synthesize_exact_schedule(
    workload: WorkloadIR,
    *,
    profile: AbstractProfile,
    max_states: int = 250_000,
    max_epoch_actions: int = 2_000_000,
) -> ExactOracleResult:
    '''Prove the minimum abstract causal epochs for one fixed placement.

    Search caps are safety valves only.  Crossing one raises OracleSearchLimit
    and produces no feasibility or optimality claim.
    '''

    if workload.mesh.pe_count > MAX_EXACT_PES:
        raise ValueError(f'exact oracle supports at most {MAX_EXACT_PES} PEs')
    if len(workload.demands) > MAX_EXACT_VALUES:
        raise ValueError(
            f'exact oracle supports at most {MAX_EXACT_VALUES} values'
        )
    if max_states <= 0 or max_epoch_actions <= 0:
        raise ValueError('oracle search caps must be positive')
    profile_digest = abstract_profile_sha256(profile)
    initial = _initial_state(workload)
    terminal_masks = _terminal_masks(workload)
    if any(
        words > profile.max_resident_words_per_pe
        for words in _resident_words(workload, initial)
    ):
        return ExactOracleResult(
            status='infeasible',
            schedule=None,
            optimal_epoch_count=None,
            workload_sha256=workload_sha256(workload),
            abstract_profile_sha256=profile_digest,
            explored_state_count=1,
            expanded_state_count=0,
            generated_epoch_action_count=0,
            frontier_state_counts=(1,),
            frontier_sha256=(_frontier_digest((initial,)),),
        )
    if _is_goal(initial, terminal_masks):
        schedule = _reconstruct_schedule(workload, profile, initial, {})
        return ExactOracleResult(
            status='optimal',
            schedule=schedule,
            optimal_epoch_count=0,
            workload_sha256=workload_sha256(workload),
            abstract_profile_sha256=profile_digest,
            explored_state_count=1,
            expanded_state_count=0,
            generated_epoch_action_count=0,
            frontier_state_counts=(1,),
            frontier_sha256=(_frontier_digest((initial,)),),
        )

    visited = {initial}
    parents: dict[State, tuple[State, EpochAction]] = {}
    frontier = (initial,)
    expanded = 0
    generated_actions = 0
    frontier_counts: list[int] = []
    frontier_digests: list[str] = []
    depth = 0
    while frontier:
        frontier = tuple(sorted(frontier))
        frontier_counts.append(len(frontier))
        frontier_digests.append(_frontier_digest(frontier))
        next_states: set[State] = set()
        for state in frontier:
            expanded += 1
            actions = _epoch_actions(workload, profile, state, terminal_masks)
            generated_actions += len(actions)
            if generated_actions > max_epoch_actions:
                raise OracleSearchLimit(
                    f'epoch-action cap exceeded after {expanded} states'
                )
            for next_state, action in actions:
                if next_state in visited:
                    continue
                visited.add(next_state)
                parents[next_state] = (state, action)
                next_states.add(next_state)
                if len(visited) > max_states:
                    raise OracleSearchLimit(
                        f'state cap exceeded at depth {depth + 1}'
                    )
        depth += 1
        goals = tuple(
            state for state in sorted(next_states)
            if _is_goal(state, terminal_masks)
        )
        if goals:
            goal = goals[0]
            schedule = _reconstruct_schedule(workload, profile, goal, parents)
            if len({batch.epoch for batch in schedule.batches}) != depth:
                raise AssertionError('reconstructed schedule depth mismatch')
            frontier_counts.append(len(next_states))
            frontier_digests.append(_frontier_digest(tuple(sorted(next_states))))
            return ExactOracleResult(
                status='optimal',
                schedule=schedule,
                optimal_epoch_count=depth,
                workload_sha256=workload_sha256(workload),
                abstract_profile_sha256=profile_digest,
                explored_state_count=len(visited),
                expanded_state_count=expanded,
                generated_epoch_action_count=generated_actions,
                frontier_state_counts=tuple(frontier_counts),
                frontier_sha256=tuple(frontier_digests),
            )
        frontier = tuple(next_states)

    return ExactOracleResult(
        status='infeasible',
        schedule=None,
        optimal_epoch_count=None,
        workload_sha256=workload_sha256(workload),
        abstract_profile_sha256=profile_digest,
        explored_state_count=len(visited),
        expanded_state_count=expanded,
        generated_epoch_action_count=generated_actions,
        frontier_state_counts=tuple(frontier_counts),
        frontier_sha256=tuple(frontier_digests),
    )


def logical_problem_record(problem: LogicalExchangeProblem) -> dict[str, object]:
    return {
        'schema': problem.schema,
        'version': problem.version,
        'kind': 'logical-exchange-problem',
        'label': problem.label,
        'vertex_count': problem.vertex_count,
        'mesh': {
            'width': problem.mesh.width,
            'height': problem.mesh.height,
        },
        'demands': [
            {
                'value_id': demand.value_id,
                'source_vertex': demand.source_vertex,
                'terminal_vertices': list(demand.terminal_vertices),
                'payload_words': demand.payload_words,
            }
            for demand in problem.demands
        ],
    }


def logical_problem_sha256(problem: LogicalExchangeProblem) -> str:
    payload = json.dumps(
        logical_problem_record(problem),
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')
    return hashlib.sha256(payload).hexdigest()


def _placed_workload(
    problem: LogicalExchangeProblem,
    placement: tuple[int, ...],
) -> WorkloadIR:
    if len(placement) != problem.vertex_count:
        raise ValueError('placement length differs from vertex_count')
    if len(set(placement)) != len(placement):
        raise ValueError('placement must be injective')
    for pe in placement:
        problem.mesh.require_pe(pe)
    problem_digest = logical_problem_sha256(problem)
    placement_text = ','.join(str(pe) for pe in placement)
    return WorkloadIR(
        mesh=problem.mesh,
        demands=tuple(
            ValueDemand(
                value_id=demand.value_id,
                source_pe=placement[demand.source_vertex],
                terminal_pes=tuple(
                    sorted(placement[vertex] for vertex in demand.terminal_vertices)
                ),
                payload_words=demand.payload_words,
            )
            for demand in problem.demands
        ),
        label=f'{problem.label}|placement={placement_text}',
        provenance=(
            ('logical_problem_sha256', problem_digest),
            ('placement_vertex_to_pe', placement_text),
        ),
    )


def exact_placement_result_record(
    result: ExactPlacementResult,
) -> dict[str, object]:
    return {
        'scope': result.scope,
        'status': result.status,
        'logical_problem_sha256': result.logical_problem_sha256,
        'abstract_profile_sha256': result.abstract_profile_sha256,
        'placement': list(result.placement) if result.placement is not None else None,
        'schedule_sha256': (
            schedule_sha256(result.schedule) if result.schedule is not None else None
        ),
        'optimal_epoch_count': result.optimal_epoch_count,
        'evaluated_placement_count': result.evaluated_placement_count,
        'feasible_placement_count': result.feasible_placement_count,
        'total_explored_state_count': result.total_explored_state_count,
        'total_expanded_state_count': result.total_expanded_state_count,
        'total_generated_epoch_action_count': (
            result.total_generated_epoch_action_count
        ),
        'placement_results_sha256': result.placement_results_sha256,
        'proof_method': 'all-injective-placements-plus-exact-fixed-placement-oracle',
    }


def exact_placement_result_sha256(result: ExactPlacementResult) -> str:
    payload = json.dumps(
        exact_placement_result_record(result),
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')
    return hashlib.sha256(payload).hexdigest()


def synthesize_exact_placement_schedule(
    problem: LogicalExchangeProblem,
    *,
    profile: AbstractProfile,
    max_placements: int = 100_000,
    max_states_per_placement: int = 250_000,
    max_epoch_actions_per_placement: int = 2_000_000,
) -> ExactPlacementResult:
    '''Jointly prove the best injective placement and abstract schedule.'''

    placement_count = math.perm(problem.mesh.pe_count, problem.vertex_count)
    if max_placements <= 0 or placement_count > max_placements:
        raise OracleSearchLimit(
            f'placement count {placement_count} exceeds cap {max_placements}'
        )
    entries: list[dict[str, object]] = []
    best: tuple[tuple[object, ...], tuple[int, ...], ExactOracleResult] | None = None
    feasible_count = 0
    total_explored = 0
    total_expanded = 0
    total_actions = 0
    for placement in itertools.permutations(
        range(problem.mesh.pe_count),
        problem.vertex_count,
    ):
        workload = _placed_workload(problem, placement)
        oracle = synthesize_exact_schedule(
            workload,
            profile=profile,
            max_states=max_states_per_placement,
            max_epoch_actions=max_epoch_actions_per_placement,
        )
        total_explored += oracle.explored_state_count
        total_expanded += oracle.expanded_state_count
        total_actions += oracle.generated_epoch_action_count
        schedule_digest = (
            schedule_sha256(oracle.schedule) if oracle.schedule is not None else None
        )
        entries.append(
            {
                'placement': list(placement),
                'status': oracle.status,
                'optimal_epoch_count': oracle.optimal_epoch_count,
                'schedule_sha256': schedule_digest,
                'oracle_result_sha256': oracle_result_sha256(oracle),
            }
        )
        if oracle.status == 'optimal':
            feasible_count += 1
            assert oracle.optimal_epoch_count is not None
            assert schedule_digest is not None
            key = (oracle.optimal_epoch_count, schedule_digest, placement)
            if best is None or key < best[0]:
                best = (key, placement, oracle)
    entries_payload = json.dumps(
        entries,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')
    entries_digest = hashlib.sha256(entries_payload).hexdigest()
    common = {
        'logical_problem_sha256': logical_problem_sha256(problem),
        'abstract_profile_sha256': abstract_profile_sha256(profile),
        'evaluated_placement_count': placement_count,
        'feasible_placement_count': feasible_count,
        'total_explored_state_count': total_explored,
        'total_expanded_state_count': total_expanded,
        'total_generated_epoch_action_count': total_actions,
        'placement_results_sha256': entries_digest,
    }
    if best is None:
        return ExactPlacementResult(
            status='infeasible',
            placement=None,
            oracle_result=None,
            **common,
        )
    _, placement, oracle = best
    return ExactPlacementResult(
        status='optimal',
        placement=placement,
        oracle_result=oracle,
        **common,
    )
