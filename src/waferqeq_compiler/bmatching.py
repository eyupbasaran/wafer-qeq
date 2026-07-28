'''Exact deterministic capacity matching for one independent batch slot.

This module solves only a static bipartite candidate-selection problem.  It
does not choose batch contents, enforce causal epochs, optimize a full
schedule, establish device legality, or predict physical performance.
'''

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import heapq


BMATCHING_ALGORITHM = 'deterministic-ssap-bipartite-b-matching-v1'
BMATCHING_SCOPE = (
    'one-slot-maximum-cardinality-sender-receiver-capacity-matching-with-'
    'lexicographic-priority-and-fungible-per-pe-named-resources'
)


def _require_nonnegative_integer(name: str, value: object) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
    ):
        raise ValueError(f'{name} must be a nonnegative integer')


@dataclass(frozen=True, slots=True)
class CapacityCandidate:
    '''One distinct directed-link batch candidate for a single slot.'''

    candidate_id: int
    sender_pe: int
    receiver_pe: int
    priority: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        _require_nonnegative_integer('candidate_id', self.candidate_id)
        _require_nonnegative_integer('sender_pe', self.sender_pe)
        _require_nonnegative_integer('receiver_pe', self.receiver_pe)
        if not isinstance(self.priority, tuple) or any(
            not isinstance(entry, int) or isinstance(entry, bool)
            for entry in self.priority
        ):
            raise ValueError('candidate priority must be a tuple of integers')


@dataclass(frozen=True, slots=True)
class CapacityMatch:
    '''One selected candidate and its canonical optional resource assignment.'''

    candidate_id: int
    sender_pe: int
    receiver_pe: int
    sender_resource: str | None
    receiver_resource: str | None


@dataclass(frozen=True, slots=True)
class CapacityMatchingResult:
    '''Exact result for the narrow static matching scope declared above.'''

    matches: tuple[CapacityMatch, ...]
    candidate_count: int
    cardinality: int
    encoded_priority_cost: int
    algorithm: str = BMATCHING_ALGORITHM
    scope: str = BMATCHING_SCOPE
    algorithmically_exact: bool = True
    formal_proof: bool = False

    def __post_init__(self) -> None:
        if self.algorithm != BMATCHING_ALGORITHM or self.scope != BMATCHING_SCOPE:
            raise ValueError('capacity matching result identity is invalid')
        _require_nonnegative_integer('candidate_count', self.candidate_count)
        _require_nonnegative_integer('cardinality', self.cardinality)
        _require_nonnegative_integer(
            'encoded_priority_cost', self.encoded_priority_cost
        )
        if self.cardinality != len(self.matches):
            raise ValueError('matching cardinality differs from selected matches')
        if self.cardinality > self.candidate_count:
            raise ValueError('matching cardinality exceeds candidate count')
        if tuple(match.candidate_id for match in self.matches) != tuple(
            sorted(match.candidate_id for match in self.matches)
        ):
            raise ValueError('capacity matches are not canonically ordered')
        if len({match.candidate_id for match in self.matches}) != self.cardinality:
            raise ValueError('capacity matching repeats a candidate')
        if self.algorithmically_exact is not True or self.formal_proof is not False:
            raise ValueError('capacity matching claim boundary is invalid')

    @property
    def selected_candidate_ids(self) -> tuple[int, ...]:
        return tuple(match.candidate_id for match in self.matches)


@dataclass(slots=True)
class _ResidualEdge:
    to: int
    reverse_index: int
    capacity: int
    cost: int


def _capacity_map(
    values: Mapping[int, int],
    *,
    name: str,
) -> dict[int, int]:
    if not isinstance(values, Mapping):
        raise TypeError(f'{name} must be a mapping')
    result: dict[int, int] = {}
    for pe, capacity in values.items():
        _require_nonnegative_integer(f'{name} PE', pe)
        _require_nonnegative_integer(f'{name} capacity', capacity)
        result[pe] = capacity
    return result


def _resource_capacity_map(
    values: Mapping[tuple[int, str], int] | None,
    *,
    name: str,
    pe_capacities: Mapping[int, int],
) -> dict[tuple[int, str], int]:
    if values is None:
        return {}
    if not isinstance(values, Mapping):
        raise TypeError(f'{name} must be a mapping or None')
    result: dict[tuple[int, str], int] = {}
    for key, capacity in values.items():
        if (
            not isinstance(key, tuple)
            or len(key) != 2
            or not isinstance(key[1], str)
            or not key[1]
        ):
            raise ValueError(f'{name} keys must be (pe, nonempty-name) tuples')
        pe, resource = key
        _require_nonnegative_integer(f'{name} PE', pe)
        if pe not in pe_capacities:
            raise ValueError(f'{name} references a PE without base capacity')
        _require_nonnegative_integer(f'{name} capacity', capacity)
        result[(pe, resource)] = capacity
    return result


def _add_edge(
    graph: list[list[_ResidualEdge]],
    sender: int,
    receiver: int,
    capacity: int,
    cost: int,
) -> int:
    forward_index = len(graph[sender])
    reverse_index = len(graph[receiver])
    graph[sender].append(
        _ResidualEdge(receiver, reverse_index, capacity, cost)
    )
    graph[receiver].append(
        _ResidualEdge(sender, forward_index, 0, -cost)
    )
    return forward_index


def _minimum_cost_maximum_flow(
    graph: list[list[_ResidualEdge]],
    source: int,
    sink: int,
) -> tuple[int, int]:
    '''Successive shortest augmenting paths with deterministic Dijkstra ties.'''

    node_count = len(graph)
    potential = [0] * node_count
    flow = 0
    total_cost = 0
    while True:
        distances: list[int | None] = [None] * node_count
        previous_node = [-1] * node_count
        previous_edge = [-1] * node_count
        distances[source] = 0
        queue: list[tuple[int, int]] = [(0, source)]
        while queue:
            distance, node = heapq.heappop(queue)
            if distances[node] != distance:
                continue
            for edge_index, edge in enumerate(graph[node]):
                if edge.capacity <= 0:
                    continue
                reduced_cost = (
                    edge.cost + potential[node] - potential[edge.to]
                )
                if reduced_cost < 0:
                    raise AssertionError('negative reduced cost in SSAP residual graph')
                candidate_distance = distance + reduced_cost
                current_distance = distances[edge.to]
                if (
                    current_distance is None
                    or candidate_distance < current_distance
                ):
                    distances[edge.to] = candidate_distance
                    previous_node[edge.to] = node
                    previous_edge[edge.to] = edge_index
                    heapq.heappush(
                        queue,
                        (candidate_distance, edge.to),
                    )
        if distances[sink] is None:
            break
        for node, distance in enumerate(distances):
            if distance is not None:
                potential[node] += distance

        augmentation: int | None = None
        node = sink
        path_cost = 0
        while node != source:
            parent = previous_node[node]
            edge_index = previous_edge[node]
            if parent < 0 or edge_index < 0:
                raise AssertionError('SSAP predecessor chain is incomplete')
            edge = graph[parent][edge_index]
            augmentation = (
                edge.capacity
                if augmentation is None
                else min(augmentation, edge.capacity)
            )
            path_cost += edge.cost
            node = parent
        assert augmentation is not None and augmentation > 0

        node = sink
        while node != source:
            parent = previous_node[node]
            edge_index = previous_edge[node]
            edge = graph[parent][edge_index]
            edge.capacity -= augmentation
            graph[node][edge.reverse_index].capacity += augmentation
            node = parent
        flow += augmentation
        total_cost += augmentation * path_cost
    return flow, total_cost


def _canonical_resource_assignments(
    selected: tuple[CapacityCandidate, ...],
    capacities: Mapping[tuple[int, str], int],
    *,
    sender_side: bool,
) -> dict[int, str | None]:
    assignments = {candidate.candidate_id: None for candidate in selected}
    resources_by_pe: dict[int, list[str]] = defaultdict(list)
    for (pe, resource), capacity in sorted(capacities.items()):
        resources_by_pe[pe].extend([resource] * capacity)
    candidates_by_pe: dict[int, list[CapacityCandidate]] = defaultdict(list)
    for candidate in selected:
        pe = candidate.sender_pe if sender_side else candidate.receiver_pe
        candidates_by_pe[pe].append(candidate)
    for pe, candidates_at_pe in sorted(candidates_by_pe.items()):
        if pe not in resources_by_pe:
            continue
        ordered_candidates = sorted(
            candidates_at_pe,
            key=lambda candidate: (candidate.priority, candidate.candidate_id),
        )
        slots = resources_by_pe[pe]
        if len(ordered_candidates) > len(slots):
            raise AssertionError('selected matching exceeds named resources')
        for candidate, resource in zip(ordered_candidates, slots):
            assignments[candidate.candidate_id] = resource
    return assignments


def select_capacity_matching(
    candidates: Sequence[CapacityCandidate],
    *,
    sender_capacities: Mapping[int, int],
    receiver_capacities: Mapping[int, int],
    sender_resource_capacities: Mapping[tuple[int, str], int] | None = None,
    receiver_resource_capacities: Mapping[tuple[int, str], int] | None = None,
) -> CapacityMatchingResult:
    '''Return the exact deterministic matching for the declared one-slot scope.

    The objective first maximizes cardinality.  Among maximum-cardinality
    selections it lexicographically prefers inclusion in ascending
    ``(priority, candidate_id)`` order.  Named resources are optional,
    fungible pools local to one PE; their assignments are returned
    canonically.  The implementation uses successive shortest augmenting
    paths and no external solver.

    With ``K`` selected candidates, ``V`` residual nodes, and ``E`` residual
    edges, the flow phase is ``O(K E log V)`` shortest-path operations.  Exact
    lexicographic tie-breaking uses ``O(N)``-bit integer costs for ``N``
    candidates, so this narrow engine does not claim constant-word costs.
    '''

    if not isinstance(candidates, Sequence):
        raise TypeError('candidates must be a sequence')
    canonical_candidates = tuple(candidates)
    if any(
        not isinstance(candidate, CapacityCandidate)
        for candidate in canonical_candidates
    ):
        raise TypeError('candidate sequence contains an invalid entry')
    candidate_ids = tuple(
        candidate.candidate_id for candidate in canonical_candidates
    )
    if len(set(candidate_ids)) != len(candidate_ids):
        raise ValueError('candidate_id values must be unique')

    send_capacities = _capacity_map(
        sender_capacities,
        name='sender_capacities',
    )
    receive_capacities = _capacity_map(
        receiver_capacities,
        name='receiver_capacities',
    )
    for candidate in canonical_candidates:
        if candidate.sender_pe not in send_capacities:
            raise ValueError('candidate sender lacks a declared capacity')
        if candidate.receiver_pe not in receive_capacities:
            raise ValueError('candidate receiver lacks a declared capacity')
    send_resources = _resource_capacity_map(
        sender_resource_capacities,
        name='sender_resource_capacities',
        pe_capacities=send_capacities,
    )
    receive_resources = _resource_capacity_map(
        receiver_resource_capacities,
        name='receiver_resource_capacities',
        pe_capacities=receive_capacities,
    )
    if not canonical_candidates:
        return CapacityMatchingResult((), 0, 0, 0)

    ordered = tuple(
        sorted(
            canonical_candidates,
            key=lambda candidate: (candidate.priority, candidate.candidate_id),
        )
    )
    candidate_count = len(ordered)
    tie_ceiling = 1 << (candidate_count - 1)
    cost_by_id = {
        candidate.candidate_id: (
            tie_ceiling - (1 << (candidate_count - 1 - rank))
        )
        for rank, candidate in enumerate(ordered)
    }

    next_node = 1
    source = 0
    sender_in: dict[int, int] = {}
    sender_out: dict[int, int] = {}
    sender_resource_nodes: dict[tuple[int, str], int] = {}
    receiver_in: dict[int, int] = {}
    receiver_out: dict[int, int] = {}
    receiver_resource_nodes: dict[tuple[int, str], int] = {}
    active_senders = sorted({candidate.sender_pe for candidate in ordered})
    active_receivers = sorted({candidate.receiver_pe for candidate in ordered})
    for pe in active_senders:
        sender_in[pe], sender_out[pe] = next_node, next_node + 1
        next_node += 2
        for key in sorted(key for key in send_resources if key[0] == pe):
            sender_resource_nodes[key] = next_node
            next_node += 1
    for pe in active_receivers:
        receiver_in[pe], receiver_out[pe] = next_node, next_node + 1
        next_node += 2
        for key in sorted(key for key in receive_resources if key[0] == pe):
            receiver_resource_nodes[key] = next_node
            next_node += 1
    sink = next_node
    graph: list[list[_ResidualEdge]] = [[] for _ in range(sink + 1)]

    for pe in active_senders:
        resource_keys = sorted(
            key for key in sender_resource_nodes if key[0] == pe
        )
        if resource_keys:
            for key in resource_keys:
                capacity = send_resources[key]
                resource_node = sender_resource_nodes[key]
                _add_edge(graph, source, resource_node, capacity, 0)
                _add_edge(graph, resource_node, sender_in[pe], capacity, 0)
        else:
            _add_edge(
                graph,
                source,
                sender_in[pe],
                send_capacities[pe],
                0,
            )
        _add_edge(
            graph,
            sender_in[pe],
            sender_out[pe],
            send_capacities[pe],
            0,
        )

    candidate_edges: dict[int, tuple[int, int]] = {}
    for candidate in ordered:
        node = sender_out[candidate.sender_pe]
        edge_index = _add_edge(
            graph,
            node,
            receiver_in[candidate.receiver_pe],
            1,
            cost_by_id[candidate.candidate_id],
        )
        candidate_edges[candidate.candidate_id] = (node, edge_index)

    for pe in active_receivers:
        _add_edge(
            graph,
            receiver_in[pe],
            receiver_out[pe],
            receive_capacities[pe],
            0,
        )
        resource_keys = sorted(
            key for key in receiver_resource_nodes if key[0] == pe
        )
        if resource_keys:
            for key in resource_keys:
                capacity = receive_resources[key]
                resource_node = receiver_resource_nodes[key]
                _add_edge(graph, receiver_out[pe], resource_node, capacity, 0)
                _add_edge(graph, resource_node, sink, capacity, 0)
        else:
            _add_edge(
                graph,
                receiver_out[pe],
                sink,
                receive_capacities[pe],
                0,
            )

    cardinality, encoded_cost = _minimum_cost_maximum_flow(
        graph,
        source,
        sink,
    )
    selected = tuple(
        candidate
        for candidate in ordered
        if graph[candidate_edges[candidate.candidate_id][0]][
            candidate_edges[candidate.candidate_id][1]
        ].capacity
        == 0
    )
    if len(selected) != cardinality:
        raise AssertionError('residual matching cardinality is inconsistent')
    sender_assignments = _canonical_resource_assignments(
        selected,
        send_resources,
        sender_side=True,
    )
    receiver_assignments = _canonical_resource_assignments(
        selected,
        receive_resources,
        sender_side=False,
    )
    by_id = {candidate.candidate_id: candidate for candidate in selected}
    matches = tuple(
        CapacityMatch(
            candidate_id=candidate_id,
            sender_pe=by_id[candidate_id].sender_pe,
            receiver_pe=by_id[candidate_id].receiver_pe,
            sender_resource=sender_assignments[candidate_id],
            receiver_resource=receiver_assignments[candidate_id],
        )
        for candidate_id in sorted(by_id)
    )
    return CapacityMatchingResult(
        matches=matches,
        candidate_count=candidate_count,
        cardinality=cardinality,
        encoded_priority_cost=encoded_cost,
    )
