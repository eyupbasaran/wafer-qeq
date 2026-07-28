'''Independent fixed-tree time-expanded MILP for abstract schedule IR.

The optimizer in this module proves only the minimum contiguous epoch count
for one already placed workload, one fixed set of multicast trees, and one
hash-bound :class:`AbstractProfile`.  A verifier-accepted incumbent is
mandatory: its epoch count supplies a constructive finite horizon, so no
potentially better schedule is excluded by the time expansion.

SciPy/HiGHS uses floating-point branch-and-bound.  Consequently the solver's
optimality result is paired with an exact replay of the rounded binary witness
against the original integer rows and an independent ``verify_schedule`` call.
This is a numerical MILP certificate, not a formal proof of WSE legality.
'''

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import math
from typing import Any, Iterable

from .ir import (
    MAX_IR_EPOCHS,
    AbstractProfile,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from .verify import (
    VerificationReport,
    verify_multicast_trees,
    verify_schedule,
)


FIXED_TREE_MILP_SCHEMA = (
    'waferqeq.fixed-tree-time-expanded-milp-certificate'
)
FIXED_TREE_MILP_VERSION = 1
FIXED_TREE_MILP_SCOPE = (
    'abstract-link-slot-fixed-workload-fixed-trees-v1'
)
FIXED_TREE_OPTIMALITY_SCOPE = (
    'minimum-contiguous-epoch-count-for-fixed-workload-fixed-trees-'
    'under-hash-bound-abstract-profile-v1'
)
FIXED_TREE_MODEL_SCHEMA = 'waferqeq.fixed-tree-time-expanded-binary-model'
FIXED_TREE_WITNESS_SCHEMA = 'waferqeq.fixed-tree-time-expanded-witness'
MAX_EXACT_DOUBLE_INTEGER = 2**53 - 1


class FixedTreeMilpError(RuntimeError):
    '''Base error for exact fixed-tree scheduling failures.'''


class FixedTreeMilpIncomplete(FixedTreeMilpError):
    '''The numerical solver did not prove a zero-gap optimum.'''


class FixedTreeMilpSoundnessError(FixedTreeMilpError):
    '''Solver output failed exact model or independent verifier replay.'''


@dataclass(frozen=True, slots=True)
class FixedTreeMilpOptions:
    '''Supported deterministic SciPy/HiGHS controls.

    ``mip_rel_gap`` is deliberately not configurable: an exact result always
    requests zero relative gap.  A time or node limit may be useful for
    diagnostics, but hitting either raises :class:`FixedTreeMilpIncomplete`.
    '''

    presolve: bool = True
    time_limit_seconds: float | None = None
    node_limit: int | None = None
    integrality_tolerance: float = 1e-7

    def __post_init__(self) -> None:
        if type(self.presolve) is not bool:
            raise TypeError('presolve must be an exact boolean')
        if self.time_limit_seconds is not None:
            if (
                type(self.time_limit_seconds) not in {int, float}
                or not math.isfinite(float(self.time_limit_seconds))
                or self.time_limit_seconds <= 0
            ):
                raise ValueError('time_limit_seconds must be positive and finite')
        if self.node_limit is not None:
            if type(self.node_limit) is not int or self.node_limit <= 0:
                raise ValueError('node_limit must be a positive exact integer')
        if (
            type(self.integrality_tolerance) not in {int, float}
            or not math.isfinite(float(self.integrality_tolerance))
            or not (0 < self.integrality_tolerance <= 1e-6)
        ):
            raise ValueError(
                'integrality_tolerance must be in the interval (0, 1e-6]'
            )


@dataclass(frozen=True, slots=True)
class FixedTreeMilpCertificate:
    '''Content-addressable certificate for one exact abstract result.'''

    workload_sha256: str
    trees_sha256: str
    abstract_profile_sha256: str
    incumbent_schedule_sha256: str
    model_sha256: str
    witness_sha256: str
    schedule_sha256: str
    horizon_epochs: int
    optimal_epoch_count: int
    batch_count: int
    event_count: int
    directed_link_count: int
    slots_per_epoch: int
    variable_count: int
    constraint_count: int
    nonzero_count: int
    maximum_static_resident_words: int
    maximum_event_payload_words: int
    scipy_version: str
    highs_version: str
    solver_status: int
    solver_message: str
    solver_node_count: int
    primal_objective_hex: str
    dual_bound_hex: str
    mip_gap_hex: str
    integer_rows_replayed: bool
    verifier_replayed: bool
    verification_scope: str
    unverified_wse_features: tuple[str, ...]
    formal_proof: bool = False
    solver_proof_kind: str = (
        'highs-numerical-branch-and-bound-plus-exact-integer-witness-replay'
    )
    optimality_scope: str = FIXED_TREE_OPTIMALITY_SCOPE
    scope: str = FIXED_TREE_MILP_SCOPE
    schema: str = FIXED_TREE_MILP_SCHEMA
    version: int = FIXED_TREE_MILP_VERSION


@dataclass(frozen=True, slots=True)
class FixedTreeMilpResult:
    schedule: ScheduleIR
    verification: VerificationReport
    certificate: FixedTreeMilpCertificate


@dataclass(frozen=True, slots=True)
class _Event:
    value_id: int
    sender_pe: int
    receiver_pe: int
    payload_words: int
    earliest_epoch: int
    latest_epoch: int
    parent_index: int | None

    @property
    def link(self) -> tuple[int, int]:
        return self.sender_pe, self.receiver_pe

    @property
    def key(self) -> tuple[int, int, int]:
        return self.value_id, self.sender_pe, self.receiver_pe


@dataclass(frozen=True, slots=True)
class _IntegerRow:
    name: str
    coefficients: tuple[tuple[int, int], ...]
    lower: int | None
    upper: int | None


@dataclass(frozen=True, slots=True)
class _IntegerModel:
    variable_names: tuple[str, ...]
    objective: tuple[int, ...]
    rows: tuple[_IntegerRow, ...]

    @property
    def nonzero_count(self) -> int:
        return sum(len(row.coefficients) for row in self.rows)


@dataclass(slots=True)
class _ModelArtifacts:
    integer_model: _IntegerModel
    model_sha256: str
    events: tuple[_Event, ...]
    links: tuple[tuple[int, int], ...]
    sender_resources: tuple[tuple[str, int], ...]
    receiver_resources: tuple[tuple[str, int], ...]
    x_columns: dict[tuple[int, int, int], int]
    z_columns: dict[tuple[int, int, int], int]
    send_columns: dict[tuple[int, int, int, int], int]
    receive_columns: dict[tuple[int, int, int, int], int]
    y_columns: dict[int, int]
    events_by_link_step: dict[tuple[int, int, int], tuple[int, ...]]


class _ModelBuilder:
    def __init__(self) -> None:
        self.variable_names: list[str] = []
        self.objective: list[int] = []
        self.rows: list[_IntegerRow] = []

    def variable(self, name: str, objective: int = 0) -> int:
        column = len(self.variable_names)
        self.variable_names.append(name)
        self.objective.append(objective)
        return column

    def row(
        self,
        name: str,
        terms: Iterable[tuple[int, int]],
        *,
        lower: int | None = None,
        upper: int | None = None,
    ) -> None:
        combined: dict[int, int] = {}
        for column, coefficient in terms:
            if not isinstance(coefficient, int):
                raise TypeError('integer model coefficients must be integers')
            combined[column] = combined.get(column, 0) + coefficient
        coefficients = tuple(
            (column, coefficient)
            for column, coefficient in sorted(combined.items())
            if coefficient
        )
        if lower is None and upper is None:
            raise ValueError('integer model row must have at least one bound')
        for bound in (lower, upper):
            if bound is not None and not isinstance(bound, int):
                raise TypeError('integer model bounds must be integers')
        self.rows.append(_IntegerRow(name, coefficients, lower, upper))

    def finish(self) -> _IntegerModel:
        return _IntegerModel(
            variable_names=tuple(self.variable_names),
            objective=tuple(self.objective),
            rows=tuple(self.rows),
        )


def _canonical_bytes(record: Any) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def fixed_tree_sha256(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
) -> str:
    '''Digest fixed trees independently of any event schedule.'''

    record = {
        'schema': 'waferqeq.fixed-multicast-trees',
        'version': 1,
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


def fixed_tree_milp_certificate_record(
    certificate: FixedTreeMilpCertificate,
) -> dict[str, Any]:
    return {
        'schema': certificate.schema,
        'version': certificate.version,
        'scope': certificate.scope,
        'optimality_scope': certificate.optimality_scope,
        'formal_proof': certificate.formal_proof,
        'solver_proof_kind': certificate.solver_proof_kind,
        'inputs': {
            'workload_sha256': certificate.workload_sha256,
            'trees_sha256': certificate.trees_sha256,
            'abstract_profile_sha256': certificate.abstract_profile_sha256,
            'incumbent_schedule_sha256': certificate.incumbent_schedule_sha256,
        },
        'artifacts': {
            'model_sha256': certificate.model_sha256,
            'witness_sha256': certificate.witness_sha256,
            'schedule_sha256': certificate.schedule_sha256,
        },
        'dimensions': {
            'horizon_epochs': certificate.horizon_epochs,
            'optimal_epoch_count': certificate.optimal_epoch_count,
            'batch_count': certificate.batch_count,
            'event_count': certificate.event_count,
            'directed_link_count': certificate.directed_link_count,
            'slots_per_epoch': certificate.slots_per_epoch,
            'variable_count': certificate.variable_count,
            'constraint_count': certificate.constraint_count,
            'nonzero_count': certificate.nonzero_count,
            'maximum_static_resident_words': (
                certificate.maximum_static_resident_words
            ),
            'maximum_event_payload_words': (
                certificate.maximum_event_payload_words
            ),
        },
        'solver': {
            'name': 'scipy.optimize.milp/HiGHS',
            'scipy_version': certificate.scipy_version,
            'highs_version': certificate.highs_version,
            'status': certificate.solver_status,
            'message': certificate.solver_message,
            'node_count': certificate.solver_node_count,
            'primal_objective_hex': certificate.primal_objective_hex,
            'dual_bound_hex': certificate.dual_bound_hex,
            'mip_gap_hex': certificate.mip_gap_hex,
            'requested_mip_rel_gap_hex': float(0.0).hex(),
        },
        'replay': {
            'integer_rows_replayed': certificate.integer_rows_replayed,
            'verifier_replayed': certificate.verifier_replayed,
            'verification_scope': certificate.verification_scope,
            'unverified_wse_features': list(
                certificate.unverified_wse_features
            ),
        },
    }


def fixed_tree_milp_certificate_sha256(
    certificate: FixedTreeMilpCertificate,
) -> str:
    return hashlib.sha256(
        _canonical_bytes(fixed_tree_milp_certificate_record(certificate))
    ).hexdigest()


def _hash_integer_model(model: _IntegerModel) -> str:
    digest = hashlib.sha256()
    digest.update(
        _canonical_bytes(
            {
                'schema': FIXED_TREE_MODEL_SCHEMA,
                'version': FIXED_TREE_MILP_VERSION,
                'binary_variables': True,
                'variable_count': len(model.variable_names),
                'constraint_count': len(model.rows),
            }
        )
    )
    digest.update(b'\n')
    for column, (name, objective) in enumerate(
        zip(model.variable_names, model.objective)
    ):
        digest.update(
            _canonical_bytes(
                {
                    'column': column,
                    'name': name,
                    'lower': 0,
                    'upper': 1,
                    'integrality': 1,
                    'objective': objective,
                }
            )
        )
        digest.update(b'\n')
    for index, row in enumerate(model.rows):
        digest.update(
            _canonical_bytes(
                {
                    'row': index,
                    'name': row.name,
                    'coefficients': [list(term) for term in row.coefficients],
                    'lower': row.lower,
                    'upper': row.upper,
                }
            )
        )
        digest.update(b'\n')
    return digest.hexdigest()


def _validate_exact_double_conversion(model: _IntegerModel) -> None:
    for coefficient in model.objective:
        if abs(coefficient) > MAX_EXACT_DOUBLE_INTEGER:
            raise FixedTreeMilpError(
                'objective coefficient exceeds exact IEEE-754 integer range'
            )
    for row in model.rows:
        absolute_activity = sum(
            abs(coefficient) for _column, coefficient in row.coefficients
        )
        if absolute_activity > MAX_EXACT_DOUBLE_INTEGER:
            raise FixedTreeMilpError(
                f'row {row.name!r} can exceed exact IEEE-754 integer range'
            )
        for bound in (row.lower, row.upper):
            if bound is not None and abs(bound) > MAX_EXACT_DOUBLE_INTEGER:
                raise FixedTreeMilpError(
                    f'row {row.name!r} bound exceeds exact IEEE-754 range'
                )


def _resource_sets(
    profile: AbstractProfile,
) -> tuple[tuple[tuple[str, int], ...], tuple[tuple[str, int], ...]]:
    sender: list[tuple[str, int]] = []
    receiver: list[tuple[str, int]] = []
    for full_name, capacity in profile.resource_capacities:
        if full_name.startswith('sender:') and full_name != 'sender:':
            sender.append((full_name[len('sender:') :], capacity))
        elif full_name.startswith('receiver:') and full_name != 'receiver:':
            receiver.append((full_name[len('receiver:') :], capacity))
    return tuple(sender), tuple(receiver)


def _maximum_static_resident_words(
    workload: WorkloadIR,
    nodes_by_value: tuple[frozenset[int], ...],
) -> int:
    resident = [0] * workload.mesh.pe_count
    for demand, nodes in zip(workload.demands, nodes_by_value):
        for pe in nodes:
            resident[pe] += demand.payload_words
    return max(resident, default=0)


def _events(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    *,
    horizon: int,
) -> tuple[_Event, ...]:
    raw: list[tuple[int, int, int, int]] = []
    incoming: dict[tuple[int, int], tuple[int, int, int]] = {}
    children: dict[tuple[int, int], list[int]] = {}
    depths_by_value: list[dict[int, int]] = []

    tree_report = verify_multicast_trees(workload, trees)
    for tree, depth_entries in zip(trees, tree_report.depths_by_value):
        depths = dict(depth_entries)
        depths_by_value.append(depths)
        child_map: dict[int, list[int]] = {}
        for sender, receiver in tree.edges:
            raw.append(
                (
                    tree.value_id,
                    sender,
                    receiver,
                    workload.demands[tree.value_id].payload_words,
                )
            )
            incoming[(tree.value_id, receiver)] = (
                tree.value_id,
                sender,
                receiver,
            )
            child_map.setdefault(sender, []).append(receiver)
        for node, descendants in child_map.items():
            children[(tree.value_id, node)] = descendants

    raw.sort()
    raw_index = {
        (value_id, sender, receiver): index
        for index, (value_id, sender, receiver, _) in enumerate(raw)
    }

    subtree_max_depth: dict[tuple[int, int], int] = {}
    for tree, depths in zip(trees, depths_by_value):
        for node, depth in sorted(
            depths.items(), key=lambda item: item[1], reverse=True
        ):
            maximum = depth
            for child in children.get((tree.value_id, node), ()):
                maximum = max(
                    maximum,
                    subtree_max_depth[(tree.value_id, child)],
                )
            subtree_max_depth[(tree.value_id, node)] = maximum

    result: list[_Event] = []
    for value_id, sender, receiver, payload in raw:
        tree = trees[value_id]
        depths = depths_by_value[value_id]
        earliest = depths[receiver] - 1
        tail = subtree_max_depth[(value_id, receiver)] - depths[receiver]
        latest = horizon - 1 - tail
        if earliest > latest:
            raise FixedTreeMilpSoundnessError(
                'verified incumbent horizon contradicts fixed-tree precedence'
            )
        parent_key = (
            None
            if sender == tree.root_pe
            else incoming.get((value_id, sender))
        )
        if sender != tree.root_pe and parent_key is None:
            raise FixedTreeMilpSoundnessError(
                'validated tree lacks a parent event for a non-root sender'
            )
        result.append(
            _Event(
                value_id=value_id,
                sender_pe=sender,
                receiver_pe=receiver,
                payload_words=payload,
                earliest_epoch=earliest,
                latest_epoch=latest,
                parent_index=(
                    None if parent_key is None else raw_index[parent_key]
                ),
            )
        )
    return tuple(result)


def _build_model(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    horizon: int,
) -> _ModelArtifacts:
    events = _events(workload, trees, horizon=horizon)
    links = tuple(sorted({event.link for event in events}))
    link_index = {link: index for index, link in enumerate(links)}
    sender_resources, receiver_resources = _resource_sets(profile)
    builder = _ModelBuilder()

    x_columns: dict[tuple[int, int, int], int] = {}
    x_by_event: list[list[tuple[int, int, int]]] = [
        [] for _ in events
    ]
    x_by_epoch: list[list[int]] = [[] for _ in range(horizon)]
    active_link_steps: dict[
        tuple[int, int, int], list[tuple[int, int]]
    ] = {}
    for event_index, event in enumerate(events):
        for epoch in range(event.earliest_epoch, event.latest_epoch + 1):
            for slot in range(profile.slots_per_epoch):
                column = builder.variable(
                    f'x:{event_index}:{epoch}:{slot}'
                )
                x_columns[(event_index, epoch, slot)] = column
                x_by_event[event_index].append((epoch, slot, column))
                x_by_epoch[epoch].append(column)
                link = link_index[event.link]
                active_link_steps.setdefault(
                    (link, epoch, slot), []
                ).append((event_index, column))

    z_columns: dict[tuple[int, int, int], int] = {}
    send_columns: dict[tuple[int, int, int, int], int] = {}
    receive_columns: dict[tuple[int, int, int, int], int] = {}
    outgoing_steps: dict[tuple[int, int, int], list[tuple[int, int]]] = {}
    incoming_steps: dict[tuple[int, int, int], list[tuple[int, int]]] = {}
    for link, epoch, slot in sorted(active_link_steps):
        z_column = builder.variable(
            f'z:{link}:{epoch}:{slot}'
        )
        z_columns[(link, epoch, slot)] = z_column
        sender_pe, receiver_pe = links[link]
        outgoing_steps.setdefault(
            (sender_pe, epoch, slot), []
        ).append((link, z_column))
        incoming_steps.setdefault(
            (receiver_pe, epoch, slot), []
        ).append((link, z_column))
        for resource in range(len(sender_resources)):
            send_columns[(link, epoch, slot, resource)] = builder.variable(
                f'as:{link}:{epoch}:{slot}:{resource}'
            )
        for resource in range(len(receiver_resources)):
            receive_columns[(link, epoch, slot, resource)] = builder.variable(
                f'ar:{link}:{epoch}:{slot}:{resource}'
            )

    y_columns = {
        epoch: builder.variable(f'y:{epoch}', objective=1)
        for epoch in range(horizon)
    }

    for event_index, _event in enumerate(events):
        terms = [
            (column, 1)
            for _epoch, _slot, column in x_by_event[event_index]
        ]
        builder.row(
            f'event-once:{event_index}',
            terms,
            lower=1,
            upper=1,
        )

    for key in sorted(active_link_steps):
        link, epoch, slot = key
        z_column = z_columns[key]
        event_columns = active_link_steps[key]
        for event_index, column in event_columns:
            builder.row(
                f'activate:{event_index}:{epoch}:{slot}',
                ((column, 1), (z_column, -1)),
                upper=0,
            )
        builder.row(
            f'nonempty-batch:{link}:{epoch}:{slot}',
            (
                [(z_column, 1)]
                + [(column, -1) for _, column in event_columns]
            ),
            upper=0,
        )
        payloads = [
            events[event_index].payload_words
            for event_index, _ in event_columns
        ]
        divisor = profile.max_batch_words
        for payload in payloads:
            divisor = math.gcd(divisor, payload)
        scaled_limit = profile.max_batch_words // divisor
        scaled_payloads = [payload // divisor for payload in payloads]
        if max((scaled_limit, *scaled_payloads), default=0) > (
            MAX_EXACT_DOUBLE_INTEGER
        ):
            raise FixedTreeMilpError(
                'scaled payload coefficient exceeds exact IEEE-754 integer range'
            )
        builder.row(
            f'batch-words:{link}:{epoch}:{slot}',
            (
                [
                    (column, scaled_payload)
                    for (_, column), scaled_payload in zip(
                        event_columns, scaled_payloads
                    )
                ]
                + [(z_column, -scaled_limit)]
            ),
            upper=0,
        )
        builder.row(
            f'sender-choice:{link}:{epoch}:{slot}',
            (
                [
                    (send_columns[(link, epoch, slot, resource)], 1)
                    for resource in range(len(sender_resources))
                ]
                + [(z_column, -1)]
            ),
            lower=0,
            upper=0,
        )
        builder.row(
            f'receiver-choice:{link}:{epoch}:{slot}',
            (
                [
                    (
                        receive_columns[
                            (link, epoch, slot, resource)
                        ],
                        1,
                    )
                    for resource in range(len(receiver_resources))
                ]
                + [(z_column, -1)]
            ),
            lower=0,
            upper=0,
        )

    mesh = workload.mesh
    for epoch in range(horizon):
        for slot in range(profile.slots_per_epoch):
            for pe in range(mesh.pe_count):
                outgoing = outgoing_steps.get((pe, epoch, slot), ())
                incoming = incoming_steps.get((pe, epoch, slot), ())
                if outgoing:
                    builder.row(
                        f'outgoing:{pe}:{epoch}:{slot}',
                        ((column, 1) for _link, column in outgoing),
                        upper=profile.max_outgoing_batches_per_pe_slot,
                    )
                if incoming:
                    builder.row(
                        f'incoming:{pe}:{epoch}:{slot}',
                        ((column, 1) for _link, column in incoming),
                        upper=profile.max_incoming_batches_per_pe_slot,
                    )
                for resource, (_, capacity) in enumerate(sender_resources):
                    terms = [
                        (
                            send_columns[
                                (link, epoch, slot, resource)
                            ],
                            1,
                        )
                        for link, _column in outgoing
                    ]
                    if terms:
                        builder.row(
                            f'sender-resource:{pe}:{epoch}:{slot}:{resource}',
                            terms,
                            upper=capacity,
                        )
                for resource, (_, capacity) in enumerate(receiver_resources):
                    terms = [
                        (
                            receive_columns[
                                (link, epoch, slot, resource)
                            ],
                            1,
                        )
                        for link, _column in incoming
                    ]
                    if terms:
                        builder.row(
                            f'receiver-resource:{pe}:{epoch}:{slot}:{resource}',
                            terms,
                            upper=capacity,
                        )

    for event_index, event in enumerate(events):
        if event.parent_index is None:
            continue
        for epoch in range(horizon):
            terms: list[tuple[int, int]] = []
            for candidate_epoch in range(epoch + 1):
                for slot in range(profile.slots_per_epoch):
                    column = x_columns.get(
                        (event_index, candidate_epoch, slot)
                    )
                    if column is not None:
                        terms.append((column, 1))
            for candidate_epoch in range(epoch):
                for slot in range(profile.slots_per_epoch):
                    column = x_columns.get(
                        (event.parent_index, candidate_epoch, slot)
                    )
                    if column is not None:
                        terms.append((column, -1))
            builder.row(
                f'precedence:{event_index}:{epoch}',
                terms,
                upper=0,
            )

    event_count = len(events)
    for epoch in range(horizon):
        epoch_columns = x_by_epoch[epoch]
        builder.row(
            f'epoch-upper:{epoch}',
            (
                [(column, 1) for column in epoch_columns]
                + [(y_columns[epoch], -event_count)]
            ),
            upper=0,
        )
        builder.row(
            f'epoch-nonempty:{epoch}',
            (
                [(y_columns[epoch], 1)]
                + [(column, -1) for column in epoch_columns]
            ),
            upper=0,
        )
        if epoch + 1 < horizon:
            builder.row(
                f'epoch-contiguous:{epoch}',
                (
                    (y_columns[epoch + 1], 1),
                    (y_columns[epoch], -1),
                ),
                upper=0,
            )

    integer_model = builder.finish()
    return _ModelArtifacts(
        integer_model=integer_model,
        model_sha256=_hash_integer_model(integer_model),
        events=events,
        links=links,
        sender_resources=sender_resources,
        receiver_resources=receiver_resources,
        x_columns=x_columns,
        z_columns=z_columns,
        send_columns=send_columns,
        receive_columns=receive_columns,
        y_columns=y_columns,
        events_by_link_step={
            key: tuple(event_index for event_index, _column in entries)
            for key, entries in active_link_steps.items()
        },
    )


def _solver_versions() -> tuple[str, str]:
    import scipy

    highs_version = 'unknown'
    try:
        from scipy.optimize._highspy import _core as highs_core

        highs_version = '.'.join(
            str(value)
            for value in (
                highs_core.HIGHS_VERSION_MAJOR,
                highs_core.HIGHS_VERSION_MINOR,
                highs_core.HIGHS_VERSION_PATCH,
            )
        )
    except (AttributeError, ImportError):
        pass
    return scipy.__version__, highs_version


def _run_milp(
    model: _IntegerModel,
    options: FixedTreeMilpOptions,
    *,
    display_solver_log: bool = False,
) -> Any:
    _validate_exact_double_conversion(model)
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import coo_array

    row_indices: list[int] = []
    column_indices: list[int] = []
    data: list[float] = []
    lower: list[float] = []
    upper: list[float] = []
    for row_index, row in enumerate(model.rows):
        for column, coefficient in row.coefficients:
            row_indices.append(row_index)
            column_indices.append(column)
            data.append(float(coefficient))
        lower.append(-np.inf if row.lower is None else float(row.lower))
        upper.append(np.inf if row.upper is None else float(row.upper))
    matrix = coo_array(
        (
            np.asarray(data, dtype=np.float64),
            (
                np.asarray(row_indices, dtype=np.int64),
                np.asarray(column_indices, dtype=np.int64),
            ),
        ),
        shape=(len(model.rows), len(model.variable_names)),
    ).tocsc()
    solver_options: dict[str, object] = {
        'disp': display_solver_log,
        'presolve': options.presolve,
        'mip_rel_gap': 0.0,
    }
    if options.time_limit_seconds is not None:
        solver_options['time_limit'] = float(options.time_limit_seconds)
    if options.node_limit is not None:
        solver_options['node_limit'] = options.node_limit
    return milp(
        c=np.asarray(model.objective, dtype=np.float64),
        integrality=np.ones(len(model.variable_names), dtype=np.uint8),
        bounds=Bounds(
            np.zeros(len(model.variable_names), dtype=np.float64),
            np.ones(len(model.variable_names), dtype=np.float64),
        ),
        constraints=LinearConstraint(
            matrix,
            np.asarray(lower, dtype=np.float64),
            np.asarray(upper, dtype=np.float64),
        ),
        options=solver_options,
    )


def _rounded_witness(
    model: _IntegerModel,
    values: Any,
    *,
    tolerance: float,
) -> tuple[int, ...]:
    if values is None or len(values) != len(model.variable_names):
        raise FixedTreeMilpSoundnessError(
            'optimal solver result lacks a complete variable witness'
        )
    witness: list[int] = []
    for column, value in enumerate(values):
        candidate = float(value)
        if not math.isfinite(candidate):
            raise FixedTreeMilpSoundnessError(
                f'solver variable {column} is not finite'
            )
        rounded = round(candidate)
        if rounded not in (0, 1) or abs(candidate - rounded) > tolerance:
            raise FixedTreeMilpSoundnessError(
                f'solver variable {column} is not unambiguously binary'
            )
        witness.append(int(rounded))
    return tuple(witness)


def _replay_integer_rows(
    model: _IntegerModel,
    witness: tuple[int, ...],
) -> int:
    for row in model.rows:
        activity = sum(
            coefficient * witness[column]
            for column, coefficient in row.coefficients
        )
        if row.lower is not None and activity < row.lower:
            raise FixedTreeMilpSoundnessError(
                f'integer replay violates lower bound of row {row.name!r}'
            )
        if row.upper is not None and activity > row.upper:
            raise FixedTreeMilpSoundnessError(
                f'integer replay violates upper bound of row {row.name!r}'
            )
    return sum(
        coefficient * witness[column]
        for column, coefficient in enumerate(model.objective)
    )


def _witness_sha256(
    model_sha256: str,
    witness: tuple[int, ...],
) -> str:
    digest = hashlib.sha256()
    digest.update(FIXED_TREE_WITNESS_SCHEMA.encode('ascii'))
    digest.update(b'\0')
    digest.update(model_sha256.encode('ascii'))
    digest.update(b'\0')
    digest.update(bytes(witness))
    return digest.hexdigest()


def _decode_schedule(
    *,
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    artifacts: _ModelArtifacts,
    witness: tuple[int, ...],
    witness_sha256: str,
    objective: int,
) -> ScheduleIR:
    batches: list[TransferBatch] = []
    for (link_index, epoch, slot), column in sorted(
        artifacts.z_columns.items()
    ):
        if witness[column] == 0:
            continue
        value_ids = tuple(
            sorted(
                artifacts.events[event_index].value_id
                for event_index in artifacts.events_by_link_step[
                    (link_index, epoch, slot)
                ]
                if witness[
                    artifacts.x_columns[(event_index, epoch, slot)]
                ]
                == 1
            )
        )
        selected_sender = [
            resource
            for resource in range(len(artifacts.sender_resources))
            if witness[
                artifacts.send_columns[
                    (link_index, epoch, slot, resource)
                ]
            ]
            == 1
        ]
        selected_receiver = [
            resource
            for resource in range(len(artifacts.receiver_resources))
            if witness[
                artifacts.receive_columns[
                    (link_index, epoch, slot, resource)
                ]
            ]
            == 1
        ]
        if len(selected_sender) != 1 or len(selected_receiver) != 1:
            raise FixedTreeMilpSoundnessError(
                'active batch lacks unique decoded resource assignments'
            )
        sender_pe, receiver_pe = artifacts.links[link_index]
        batches.append(
            TransferBatch(
                epoch=epoch,
                slot=slot,
                sender_pe=sender_pe,
                receiver_pe=receiver_pe,
                value_ids=value_ids,
                send_resource=artifacts.sender_resources[
                    selected_sender[0]
                ][0],
                receive_resource=artifacts.receiver_resources[
                    selected_receiver[0]
                ][0],
            )
        )
    return ScheduleIR(
        workload=workload,
        trees=trees,
        batches=tuple(sorted(batches, key=lambda batch: batch.sort_key)),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='fixed-tree-time-expanded-scipy-highs-v1',
        provenance=tuple(
            sorted(
                (
                    ('integer_model_sha256', artifacts.model_sha256),
                    ('optimal_epoch_count', str(objective)),
                    ('solver', 'scipy.optimize.milp/HiGHS'),
                    ('witness_sha256', witness_sha256),
                )
            )
        ),
    )


def _empty_result(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    incumbent: ScheduleIR,
    *,
    maximum_static_resident_words: int,
) -> FixedTreeMilpResult:
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='fixed-tree-empty-event-set-v1',
        provenance=(('proof', 'analytical-empty-fixed-tree-event-set'),),
    )
    verification = verify_schedule(schedule, profile=profile)
    model_hash = hashlib.sha256(
        _canonical_bytes(
            {
                'schema': FIXED_TREE_MODEL_SCHEMA,
                'version': FIXED_TREE_MILP_VERSION,
                'empty_event_set': True,
            }
        )
    ).hexdigest()
    witness_hash = _witness_sha256(model_hash, ())
    scipy_version, highs_version = _solver_versions()
    certificate = FixedTreeMilpCertificate(
        workload_sha256=workload_sha256(workload),
        trees_sha256=fixed_tree_sha256(workload, trees),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        incumbent_schedule_sha256=schedule_sha256(incumbent),
        model_sha256=model_hash,
        witness_sha256=witness_hash,
        schedule_sha256=schedule_sha256(schedule),
        horizon_epochs=0,
        optimal_epoch_count=0,
        batch_count=0,
        event_count=0,
        directed_link_count=0,
        slots_per_epoch=profile.slots_per_epoch,
        variable_count=0,
        constraint_count=0,
        nonzero_count=0,
        maximum_static_resident_words=maximum_static_resident_words,
        maximum_event_payload_words=0,
        scipy_version=scipy_version,
        highs_version=highs_version,
        solver_status=0,
        solver_message='analytical empty fixed-tree event set',
        solver_node_count=0,
        primal_objective_hex=float(0.0).hex(),
        dual_bound_hex=float(0.0).hex(),
        mip_gap_hex=float(0.0).hex(),
        integer_rows_replayed=True,
        verifier_replayed=True,
        verification_scope=verification.scope,
        unverified_wse_features=verification.unverified_wse_features,
    )
    return FixedTreeMilpResult(schedule, verification, certificate)


def solve_fixed_tree_milp(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    incumbent: ScheduleIR,
    options: FixedTreeMilpOptions | None = None,
) -> FixedTreeMilpResult:
    '''Prove and return the minimum-epoch fixed-tree abstract schedule.

    ``incumbent`` is not a hint.  It is mandatory evidence of a feasible
    finite horizon and must independently verify against exactly ``workload``,
    ``trees``, and ``profile``.
    '''

    if options is None:
        options = FixedTreeMilpOptions()
    if type(options) is not FixedTreeMilpOptions:
        raise TypeError('options must be exactly FixedTreeMilpOptions')
    FixedTreeMilpOptions.__post_init__(options)
    tree_report = verify_multicast_trees(workload, trees)
    if incumbent.workload != workload:
        raise ValueError('incumbent workload differs from the exact-model input')
    if incumbent.trees != trees:
        raise ValueError('incumbent trees differ from the exact-model input')
    incumbent_verification = verify_schedule(incumbent, profile=profile)
    horizon = incumbent_verification.epoch_count
    if horizon >= MAX_IR_EPOCHS:
        raise ValueError('incumbent horizon exceeds the v1 epoch limit')

    maximum_static_resident_words = _maximum_static_resident_words(
        workload, tree_report.nodes_by_value
    )
    if maximum_static_resident_words > profile.max_resident_words_per_pe:
        raise ValueError('fixed-tree resident words exceed the abstract profile')
    event_payloads = [
        workload.demands[tree.value_id].payload_words
        for tree in trees
        for _ in tree.edges
    ]
    maximum_event_payload = max(event_payloads, default=0)
    if maximum_event_payload > profile.max_batch_words:
        raise ValueError(
            'an indivisible fixed-tree event exceeds max_batch_words'
        )
    sender_resources, receiver_resources = _resource_sets(profile)
    if event_payloads and (not sender_resources or not receiver_resources):
        raise ValueError(
            'nonempty fixed trees require sender and receiver profile resources'
        )
    if not event_payloads:
        if horizon != 0:
            raise FixedTreeMilpSoundnessError(
                'verified empty fixed trees unexpectedly occupy epochs'
            )
        return _empty_result(
            workload,
            trees,
            profile,
            incumbent,
            maximum_static_resident_words=maximum_static_resident_words,
        )
    if horizon <= 0:
        raise FixedTreeMilpSoundnessError(
            'verified nonempty fixed trees have a zero epoch horizon'
        )

    artifacts = _build_model(
        workload,
        trees,
        profile,
        horizon=horizon,
    )
    result = _run_milp(artifacts.integer_model, options)
    if int(result.status) != 0 or not bool(result.success):
        raise FixedTreeMilpIncomplete(
            'HiGHS did not prove a zero-gap optimum: '
            f'status={result.status}, message={result.message}'
        )
    gap = float(result.mip_gap)
    if not math.isfinite(gap) or gap != 0.0:
        raise FixedTreeMilpIncomplete(
            f'HiGHS returned a nonzero or invalid MIP gap: {gap!r}'
        )
    witness = _rounded_witness(
        artifacts.integer_model,
        result.x,
        tolerance=options.integrality_tolerance,
    )
    objective = _replay_integer_rows(artifacts.integer_model, witness)
    primal = float(result.fun)
    dual = float(result.mip_dual_bound)
    tolerance = options.integrality_tolerance
    if (
        not math.isfinite(primal)
        or not math.isfinite(dual)
        or abs(primal - objective) > tolerance
        or abs(dual - objective) > tolerance
    ):
        raise FixedTreeMilpSoundnessError(
            'solver objective or dual bound disagrees with exact witness objective'
        )
    witness_hash = _witness_sha256(artifacts.model_sha256, witness)
    schedule = _decode_schedule(
        workload=workload,
        trees=trees,
        profile=profile,
        artifacts=artifacts,
        witness=witness,
        witness_sha256=witness_hash,
        objective=objective,
    )
    verification = verify_schedule(schedule, profile=profile)
    if verification.epoch_count != objective:
        raise FixedTreeMilpSoundnessError(
            'verifier epoch count disagrees with exact model objective'
        )
    active_batch_count = sum(
        witness[column] for column in artifacts.z_columns.values()
    )
    if verification.batch_count != active_batch_count:
        raise FixedTreeMilpSoundnessError(
            'verifier batch count disagrees with exact model witness'
        )

    scipy_version, highs_version = _solver_versions()
    certificate = FixedTreeMilpCertificate(
        workload_sha256=workload_sha256(workload),
        trees_sha256=fixed_tree_sha256(workload, trees),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        incumbent_schedule_sha256=schedule_sha256(incumbent),
        model_sha256=artifacts.model_sha256,
        witness_sha256=witness_hash,
        schedule_sha256=schedule_sha256(schedule),
        horizon_epochs=horizon,
        optimal_epoch_count=objective,
        batch_count=verification.batch_count,
        event_count=len(artifacts.events),
        directed_link_count=len(artifacts.links),
        slots_per_epoch=profile.slots_per_epoch,
        variable_count=len(artifacts.integer_model.variable_names),
        constraint_count=len(artifacts.integer_model.rows),
        nonzero_count=artifacts.integer_model.nonzero_count,
        maximum_static_resident_words=maximum_static_resident_words,
        maximum_event_payload_words=maximum_event_payload,
        scipy_version=scipy_version,
        highs_version=highs_version,
        solver_status=int(result.status),
        solver_message=str(result.message),
        solver_node_count=int(result.mip_node_count),
        primal_objective_hex=primal.hex(),
        dual_bound_hex=dual.hex(),
        mip_gap_hex=gap.hex(),
        integer_rows_replayed=True,
        verifier_replayed=True,
        verification_scope=verification.scope,
        unverified_wse_features=verification.unverified_wse_features,
    )
    return FixedTreeMilpResult(schedule, verification, certificate)
