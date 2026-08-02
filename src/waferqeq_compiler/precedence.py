'''Canonical fixed-batch precedence proofs for abstract schedule IR.

The proof scope is deliberately narrow.  It keeps every TransferBatch exactly
as represented in a ScheduleIR and derives only epoch-barrier dependencies
caused by consecutive edges of the same value tree.  It does not prove that
the trees, values, or batch grouping are optimal, and it makes no CSL,
physical-cycle, or WSE-hardware claim.
'''

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import hashlib
import heapq
import json
from typing import Any

from .ir import Edge, ScheduleIR, schedule_sha256
from .verify import verify_semantics


FIXED_BATCH_PRECEDENCE_SCOPE = 'fixed-batches-epoch-barrier-v1'
PRECEDENCE_CERTIFICATE_SCHEMA = (
    'waferqeq.fixed-batch-precedence-certificate'
)
PRECEDENCE_CERTIFICATE_VERSION = 1


class PrecedenceCertificateViolation(ValueError):
    '''Raised when a fixed-batch precedence proof cannot be replayed.'''


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_nonnegative_int(name: str, value: object) -> None:
    if not _is_int(value) or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer')


def _require_sha256(name: str, value: object) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in '0123456789abcdef' for character in value)
    ):
        raise ValueError(f'{name} must be a lowercase SHA-256 digest')


@dataclass(frozen=True, slots=True)
class BatchDependency:
    '''One direct batch-DAG edge and every value that witnesses it.'''

    predecessor_batch_id: int
    successor_batch_id: int
    witness_value_ids: tuple[int, ...]

    def __post_init__(self) -> None:
        _require_nonnegative_int(
            'predecessor_batch_id', self.predecessor_batch_id
        )
        _require_nonnegative_int(
            'successor_batch_id', self.successor_batch_id
        )
        if self.predecessor_batch_id == self.successor_batch_id:
            raise ValueError('a batch dependency cannot be a self-edge')
        if (
            not isinstance(self.witness_value_ids, tuple)
            or not self.witness_value_ids
        ):
            raise ValueError('witness_value_ids must be a nonempty tuple')
        for value_id in self.witness_value_ids:
            _require_nonnegative_int('witness value_id', value_id)
        if self.witness_value_ids != tuple(
            sorted(set(self.witness_value_ids))
        ):
            raise ValueError(
                'witness_value_ids must be sorted and unique'
            )

    @property
    def sort_key(self) -> tuple[int, int]:
        return self.predecessor_batch_id, self.successor_batch_id


@dataclass(frozen=True, slots=True)
class FixedBatchDependencyGraph:
    '''The complete canonical direct-dependency DAG for fixed batches.'''

    schedule_sha256: str
    batch_count: int
    dependencies: tuple[BatchDependency, ...]
    scope: str = FIXED_BATCH_PRECEDENCE_SCOPE

    def __post_init__(self) -> None:
        _require_sha256('schedule_sha256', self.schedule_sha256)
        _require_nonnegative_int('batch_count', self.batch_count)
        if self.scope != FIXED_BATCH_PRECEDENCE_SCOPE:
            raise ValueError('unsupported fixed-batch precedence scope')
        if not isinstance(self.dependencies, tuple):
            raise TypeError('dependencies must be a tuple')
        if not all(
            isinstance(dependency, BatchDependency)
            for dependency in self.dependencies
        ):
            raise TypeError(
                'dependencies must contain BatchDependency objects'
            )
        keys = tuple(
            dependency.sort_key for dependency in self.dependencies
        )
        if keys != tuple(sorted(set(keys))):
            raise ValueError(
                'batch dependencies must be in canonical unique order'
            )
        for predecessor, successor in keys:
            if predecessor >= self.batch_count or successor >= self.batch_count:
                raise ValueError('batch dependency references unknown batch')


@dataclass(frozen=True, slots=True)
class CausalDependencyWitness:
    '''One independently replayable reason for a path edge.'''

    predecessor_batch_id: int
    successor_batch_id: int
    value_id: int
    predecessor_edge: Edge
    successor_edge: Edge

    def __post_init__(self) -> None:
        _require_nonnegative_int(
            'predecessor_batch_id', self.predecessor_batch_id
        )
        _require_nonnegative_int(
            'successor_batch_id', self.successor_batch_id
        )
        _require_nonnegative_int('value_id', self.value_id)
        if self.predecessor_batch_id == self.successor_batch_id:
            raise ValueError('a causal witness cannot use one batch twice')
        for name, edge in (
            ('predecessor_edge', self.predecessor_edge),
            ('successor_edge', self.successor_edge),
        ):
            if (
                not isinstance(edge, tuple)
                or len(edge) != 2
                or not all(_is_int(pe) and pe >= 0 for pe in edge)
            ):
                raise ValueError(
                    f'{name} must be a nonnegative integer PE pair'
                )
        if self.predecessor_edge[1] != self.successor_edge[0]:
            raise ValueError(
                'causal witness edges must be consecutive through one PE'
            )


@dataclass(frozen=True, slots=True)
class FixedBatchPrecedenceCertificate:
    '''A digest-bound canonical longest-path witness for exact batches.'''

    schedule_sha256: str
    batch_count: int
    dependency_edge_count: int
    path_batch_ids: tuple[int, ...]
    path_witnesses: tuple[CausalDependencyWitness, ...]
    scope: str = FIXED_BATCH_PRECEDENCE_SCOPE
    schema: str = PRECEDENCE_CERTIFICATE_SCHEMA
    version: int = PRECEDENCE_CERTIFICATE_VERSION

    def __post_init__(self) -> None:
        _require_sha256('schedule_sha256', self.schedule_sha256)
        _require_nonnegative_int('batch_count', self.batch_count)
        _require_nonnegative_int(
            'dependency_edge_count', self.dependency_edge_count
        )
        if self.scope != FIXED_BATCH_PRECEDENCE_SCOPE:
            raise ValueError('unsupported fixed-batch precedence scope')
        if (
            self.schema != PRECEDENCE_CERTIFICATE_SCHEMA
            or self.version != PRECEDENCE_CERTIFICATE_VERSION
        ):
            raise ValueError(
                'unsupported fixed-batch precedence certificate schema'
            )
        if not isinstance(self.path_batch_ids, tuple):
            raise TypeError('path_batch_ids must be a tuple')
        for batch_id in self.path_batch_ids:
            _require_nonnegative_int('path batch_id', batch_id)
            if batch_id >= self.batch_count:
                raise ValueError('path references unknown batch')
        if len(self.path_batch_ids) != len(set(self.path_batch_ids)):
            raise ValueError('a precedence path cannot repeat a batch')
        if self.batch_count and not self.path_batch_ids:
            raise ValueError('a nonempty batch graph requires a path')
        if not isinstance(self.path_witnesses, tuple):
            raise TypeError('path_witnesses must be a tuple')
        if not all(
            isinstance(witness, CausalDependencyWitness)
            for witness in self.path_witnesses
        ):
            raise TypeError(
                'path_witnesses must contain CausalDependencyWitness objects'
            )
        expected_witness_count = max(0, len(self.path_batch_ids) - 1)
        if len(self.path_witnesses) != expected_witness_count:
            raise ValueError(
                'path must contain one witness per consecutive batch pair'
            )
        for index, witness in enumerate(self.path_witnesses):
            expected_pair = self.path_batch_ids[index : index + 2]
            observed_pair = (
                witness.predecessor_batch_id,
                witness.successor_batch_id,
            )
            if observed_pair != expected_pair:
                raise ValueError(
                    'path witness batch IDs differ from the represented path'
                )

    @property
    def path_length_batches(self) -> int:
        return len(self.path_batch_ids)

    @property
    def minimum_causal_epochs(self) -> int:
        return self.path_length_batches


@dataclass(frozen=True, slots=True)
class FixedBatchPrecedenceReport:
    '''Result of independently rebuilding and replaying a certificate.'''

    schedule_sha256: str
    certificate_sha256: str
    scope: str
    batch_count: int
    dependency_edge_count: int
    path_batch_ids: tuple[int, ...]
    path_length_batches: int
    minimum_causal_epochs: int


def _operation_batch_map(
    schedule: ScheduleIR,
) -> dict[tuple[int, int, int], int]:
    operations: dict[tuple[int, int, int], int] = {}
    for batch_id, batch in enumerate(schedule.batches):
        for value_id in batch.value_ids:
            operation = (
                value_id,
                batch.sender_pe,
                batch.receiver_pe,
            )
            if operation in operations:
                raise PrecedenceCertificateViolation(
                    f'operation {operation} occurs in more than one batch'
                )
            operations[operation] = batch_id
    return operations


def build_fixed_batch_dependency_graph(
    schedule: ScheduleIR,
) -> FixedBatchDependencyGraph:
    '''Rebuild every direct epoch-barrier dependency from schedule semantics.'''

    if not isinstance(schedule, ScheduleIR):
        raise TypeError('schedule must be a ScheduleIR')
    verify_semantics(schedule)
    operations = _operation_batch_map(schedule)
    dependency_values: dict[tuple[int, int], set[int]] = defaultdict(set)

    for tree in schedule.trees:
        parent_by_node = {
            receiver: sender for sender, receiver in tree.edges
        }
        for sender, receiver in tree.edges:
            if sender == tree.root_pe:
                continue
            if sender not in parent_by_node:
                raise PrecedenceCertificateViolation(
                    f'tree value {tree.value_id} has no parent edge for '
                    f'nonroot sender {sender}'
                )
            predecessor_edge = (parent_by_node[sender], sender)
            predecessor_operation = (
                tree.value_id,
                *predecessor_edge,
            )
            successor_operation = (
                tree.value_id,
                sender,
                receiver,
            )
            try:
                predecessor_batch = operations[predecessor_operation]
                successor_batch = operations[successor_operation]
            except KeyError as error:
                raise PrecedenceCertificateViolation(
                    f'tree operation is absent from fixed batches: {error}'
                ) from error
            if predecessor_batch == successor_batch:
                raise PrecedenceCertificateViolation(
                    'consecutive tree edges occur in one fixed batch'
                )
            dependency_values[
                predecessor_batch, successor_batch
            ].add(tree.value_id)

    dependencies = tuple(
        BatchDependency(
            predecessor_batch_id=predecessor,
            successor_batch_id=successor,
            witness_value_ids=tuple(sorted(value_ids)),
        )
        for (predecessor, successor), value_ids in sorted(
            dependency_values.items()
        )
    )
    return FixedBatchDependencyGraph(
        schedule_sha256=schedule_sha256(schedule),
        batch_count=len(schedule.batches),
        dependencies=dependencies,
    )


def _canonical_longest_path(
    graph: FixedBatchDependencyGraph,
) -> tuple[int, ...]:
    '''Return a deterministic longest path or fail if dependencies cycle.'''

    if graph.batch_count == 0:
        return ()
    successors: list[list[int]] = [
        [] for _ in range(graph.batch_count)
    ]
    indegree = [0] * graph.batch_count
    for dependency in graph.dependencies:
        predecessor = dependency.predecessor_batch_id
        successor = dependency.successor_batch_id
        successors[predecessor].append(successor)
        indegree[successor] += 1
    for entries in successors:
        entries.sort()

    ready = [batch_id for batch_id, count in enumerate(indegree) if count == 0]
    heapq.heapify(ready)
    depth = [1] * graph.batch_count
    predecessor_on_path: list[int | None] = [None] * graph.batch_count
    visited = 0
    while ready:
        batch_id = heapq.heappop(ready)
        visited += 1
        for successor in successors[batch_id]:
            candidate_depth = depth[batch_id] + 1
            current_predecessor = predecessor_on_path[successor]
            if (
                candidate_depth > depth[successor]
                or (
                    candidate_depth == depth[successor]
                    and (
                        current_predecessor is None
                        or batch_id < current_predecessor
                    )
                )
            ):
                depth[successor] = candidate_depth
                predecessor_on_path[successor] = batch_id
            indegree[successor] -= 1
            if indegree[successor] == 0:
                heapq.heappush(ready, successor)
    if visited != graph.batch_count:
        raise PrecedenceCertificateViolation(
            'fixed-batch dependency graph contains a directed cycle'
        )

    maximum_depth = max(depth)
    endpoint = min(
        batch_id
        for batch_id, batch_depth in enumerate(depth)
        if batch_depth == maximum_depth
    )
    reversed_path: list[int] = []
    while endpoint is not None:
        reversed_path.append(endpoint)
        endpoint = predecessor_on_path[endpoint]
    result = tuple(reversed(reversed_path))
    if len(result) != maximum_depth:
        raise PrecedenceCertificateViolation(
            'internal longest-path reconstruction failure'
        )
    return result


def _path_witnesses(
    schedule: ScheduleIR,
    graph: FixedBatchDependencyGraph,
    path: tuple[int, ...],
) -> tuple[CausalDependencyWitness, ...]:
    dependency_by_edge = {
        dependency.sort_key: dependency
        for dependency in graph.dependencies
    }
    result: list[CausalDependencyWitness] = []
    for predecessor, successor in zip(path, path[1:]):
        dependency = dependency_by_edge.get((predecessor, successor))
        if dependency is None:
            raise PrecedenceCertificateViolation(
                'longest path references a missing dependency'
            )
        value_id = dependency.witness_value_ids[0]
        predecessor_batch = schedule.batches[predecessor]
        successor_batch = schedule.batches[successor]
        result.append(
            CausalDependencyWitness(
                predecessor_batch_id=predecessor,
                successor_batch_id=successor,
                value_id=value_id,
                predecessor_edge=(
                    predecessor_batch.sender_pe,
                    predecessor_batch.receiver_pe,
                ),
                successor_edge=(
                    successor_batch.sender_pe,
                    successor_batch.receiver_pe,
                ),
            )
        )
    return tuple(result)


def build_fixed_batch_precedence_certificate(
    schedule: ScheduleIR,
) -> FixedBatchPrecedenceCertificate:
    '''Build the canonical longest-path proof for one exact batch grouping.'''

    graph = build_fixed_batch_dependency_graph(schedule)
    path = _canonical_longest_path(graph)
    return FixedBatchPrecedenceCertificate(
        schedule_sha256=graph.schedule_sha256,
        batch_count=graph.batch_count,
        dependency_edge_count=len(graph.dependencies),
        path_batch_ids=path,
        path_witnesses=_path_witnesses(schedule, graph, path),
    )


def fixed_batch_precedence_certificate_record(
    certificate: FixedBatchPrecedenceCertificate,
) -> dict[str, Any]:
    '''Return the canonical JSON-compatible proof record.'''

    return {
        'schema': certificate.schema,
        'version': certificate.version,
        'kind': 'fixed-batch-precedence-certificate',
        'scope': certificate.scope,
        'schedule_sha256': certificate.schedule_sha256,
        'batch_count': certificate.batch_count,
        'dependency_edge_count': certificate.dependency_edge_count,
        'path_batch_ids': list(certificate.path_batch_ids),
        'path_length_batches': certificate.path_length_batches,
        'minimum_causal_epochs': certificate.minimum_causal_epochs,
        'path_witnesses': [
            {
                'predecessor_batch_id': witness.predecessor_batch_id,
                'successor_batch_id': witness.successor_batch_id,
                'value_id': witness.value_id,
                'predecessor_edge': list(witness.predecessor_edge),
                'successor_edge': list(witness.successor_edge),
            }
            for witness in certificate.path_witnesses
        ],
    }


def encode_fixed_batch_precedence_certificate_bytes(
    certificate: FixedBatchPrecedenceCertificate,
) -> bytes:
    '''Encode a certificate into deterministic finite ASCII JSON bytes.'''

    return json.dumps(
        fixed_batch_precedence_certificate_record(certificate),
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def fixed_batch_precedence_certificate_sha256(
    certificate: FixedBatchPrecedenceCertificate,
) -> str:
    return hashlib.sha256(
        encode_fixed_batch_precedence_certificate_bytes(certificate)
    ).hexdigest()


def verify_fixed_batch_precedence_certificate(
    schedule: ScheduleIR,
    certificate: FixedBatchPrecedenceCertificate,
) -> FixedBatchPrecedenceReport:
    '''Independently rebuild the DAG and replay the exact longest-path proof.'''

    if not isinstance(schedule, ScheduleIR):
        raise TypeError('schedule must be a ScheduleIR')
    if not isinstance(certificate, FixedBatchPrecedenceCertificate):
        raise TypeError(
            'certificate must be a FixedBatchPrecedenceCertificate'
        )
    observed_schedule_digest = schedule_sha256(schedule)
    if certificate.schedule_sha256 != observed_schedule_digest:
        raise PrecedenceCertificateViolation(
            'certificate schedule digest does not match supplied schedule'
        )

    graph = build_fixed_batch_dependency_graph(schedule)
    expected_path = _canonical_longest_path(graph)
    expected_witnesses = _path_witnesses(schedule, graph, expected_path)
    if certificate.batch_count != graph.batch_count:
        raise PrecedenceCertificateViolation(
            'certificate batch count differs from replayed graph'
        )
    if certificate.dependency_edge_count != len(graph.dependencies):
        raise PrecedenceCertificateViolation(
            'certificate dependency count differs from replayed graph'
        )
    if certificate.path_batch_ids != expected_path:
        raise PrecedenceCertificateViolation(
            'certificate path is not the canonical longest path'
        )
    if certificate.path_witnesses != expected_witnesses:
        raise PrecedenceCertificateViolation(
            'certificate causal witnesses differ from independent replay'
        )

    return FixedBatchPrecedenceReport(
        schedule_sha256=observed_schedule_digest,
        certificate_sha256=(
            fixed_batch_precedence_certificate_sha256(certificate)
        ),
        scope=FIXED_BATCH_PRECEDENCE_SCOPE,
        batch_count=graph.batch_count,
        dependency_edge_count=len(graph.dependencies),
        path_batch_ids=expected_path,
        path_length_batches=len(expected_path),
        minimum_causal_epochs=len(expected_path),
    )
