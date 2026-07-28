'''Strict canonical codecs for WaferQEq abstract schedule artifacts.'''

from __future__ import annotations

import json
from typing import Any

from .ir import (
    IR_VERSION,
    PROFILE_SCHEMA,
    SCHEDULE_SCHEMA,
    WORKLOAD_SCHEMA,
    AbstractProfile,
    Edge,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    encode_abstract_profile_bytes,
    encode_schedule_bytes,
    encode_workload_bytes,
    workload_sha256,
)


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate JSON field {key!r}')
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f'non-finite JSON constant {value!r} is forbidden')


def _parse(payload: bytes) -> dict[str, Any]:
    if not isinstance(payload, bytes):
        raise TypeError('canonical payload must be bytes')
    try:
        decoded = payload.decode('ascii')
    except UnicodeDecodeError as error:
        raise ValueError('canonical payload must be ASCII') from error
    try:
        record = json.loads(
            decoded,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as error:
        raise ValueError('invalid canonical JSON') from error
    if not isinstance(record, dict):
        raise ValueError('top-level JSON value must be an object')
    return record


def _require_fields(
    record: dict[str, Any], expected: set[str], context: str
) -> None:
    observed = set(record)
    if observed != expected:
        raise ValueError(
            f'{context} fields differ: '
            f'missing={sorted(expected - observed)}, '
            f'unknown={sorted(observed - expected)}'
        )


def _provenance(value: object, context: str) -> tuple[tuple[str, str], ...]:
    if not isinstance(value, dict):
        raise ValueError(f'{context} provenance must be an object')
    entries: list[tuple[str, str]] = []
    for key, item in value.items():
        if not isinstance(key, str) or not key:
            raise ValueError(f'{context} provenance key must be nonempty')
        if not isinstance(item, str) or not item:
            raise ValueError(f'{context} provenance value must be nonempty')
        entries.append((key, item))
    return tuple(sorted(entries))


def _workload(record: object) -> WorkloadIR:
    if not isinstance(record, dict):
        raise ValueError('workload must be an object')
    _require_fields(
        record,
        {
            'schema',
            'version',
            'kind',
            'label',
            'mesh',
            'demands',
            'provenance',
        },
        'workload',
    )
    if record['schema'] != WORKLOAD_SCHEMA or record['version'] != IR_VERSION:
        raise ValueError('unsupported workload schema or version')
    if record['kind'] != 'workload':
        raise ValueError('workload kind is invalid')
    mesh = record['mesh']
    if not isinstance(mesh, dict):
        raise ValueError('mesh must be an object')
    _require_fields(mesh, {'width', 'height'}, 'mesh')
    from .ir import MeshSpec

    mesh_spec = MeshSpec(width=mesh['width'], height=mesh['height'])
    demand_records = record['demands']
    if not isinstance(demand_records, list):
        raise ValueError('demands must be an array')
    demands: list[ValueDemand] = []
    for item in demand_records:
        if not isinstance(item, dict):
            raise ValueError('demand must be an object')
        _require_fields(
            item,
            {'value_id', 'source_pe', 'terminal_pes', 'payload_words'},
            'demand',
        )
        terminals = item['terminal_pes']
        if not isinstance(terminals, list):
            raise ValueError('terminal_pes must be an array')
        demands.append(
            ValueDemand(
                value_id=item['value_id'],
                source_pe=item['source_pe'],
                terminal_pes=tuple(terminals),
                payload_words=item['payload_words'],
            )
        )
    return WorkloadIR(
        mesh=mesh_spec,
        demands=tuple(demands),
        label=record['label'],
        provenance=_provenance(record['provenance'], 'workload'),
        schema=record['schema'],
        version=record['version'],
    )


def decode_abstract_profile_bytes(payload: bytes) -> AbstractProfile:
    record = _parse(payload)
    _require_fields(
        record,
        {
            'schema',
            'version',
            'kind',
            'profile_id',
            'slots_per_epoch',
            'max_batch_words',
            'max_outgoing_batches_per_pe_slot',
            'max_incoming_batches_per_pe_slot',
            'max_resident_words_per_pe',
            'resource_capacities',
        },
        'abstract profile',
    )
    if record['schema'] != PROFILE_SCHEMA or record['version'] != IR_VERSION:
        raise ValueError('unsupported abstract profile schema or version')
    if record['kind'] != 'abstract-profile':
        raise ValueError('abstract profile kind is invalid')
    capacities = record['resource_capacities']
    if not isinstance(capacities, dict):
        raise ValueError('resource_capacities must be an object')
    profile = AbstractProfile(
        profile_id=record['profile_id'],
        slots_per_epoch=record['slots_per_epoch'],
        max_batch_words=record['max_batch_words'],
        max_outgoing_batches_per_pe_slot=(
            record['max_outgoing_batches_per_pe_slot']
        ),
        max_incoming_batches_per_pe_slot=(
            record['max_incoming_batches_per_pe_slot']
        ),
        max_resident_words_per_pe=record['max_resident_words_per_pe'],
        resource_capacities=tuple(sorted(capacities.items())),
        schema=record['schema'],
        version=record['version'],
    )
    if encode_abstract_profile_bytes(profile) != payload:
        raise ValueError('abstract profile bytes are not canonical')
    return profile


def decode_workload_bytes(payload: bytes) -> WorkloadIR:
    workload = _workload(_parse(payload))
    if encode_workload_bytes(workload) != payload:
        raise ValueError('workload bytes are not canonical')
    return workload


def decode_schedule_bytes(payload: bytes) -> ScheduleIR:
    record = _parse(payload)
    _require_fields(
        record,
        {
            'schema',
            'version',
            'kind',
            'algorithm',
            'abstract_profile_sha256',
            'workload',
            'workload_sha256',
            'trees',
            'batches',
            'provenance',
        },
        'schedule',
    )
    if record['schema'] != SCHEDULE_SCHEMA or record['version'] != IR_VERSION:
        raise ValueError('unsupported schedule schema or version')
    if record['kind'] != 'schedule':
        raise ValueError('schedule kind is invalid')
    workload = _workload(record['workload'])
    if record['workload_sha256'] != workload_sha256(workload):
        raise ValueError('embedded workload digest mismatch')
    tree_records = record['trees']
    if not isinstance(tree_records, list):
        raise ValueError('trees must be an array')
    trees: list[MulticastTree] = []
    for item in tree_records:
        if not isinstance(item, dict):
            raise ValueError('tree must be an object')
        _require_fields(
            item,
            {'value_id', 'root_pe', 'terminal_pes', 'edges'},
            'tree',
        )
        terminals = item['terminal_pes']
        edges = item['edges']
        if not isinstance(terminals, list) or not isinstance(edges, list):
            raise ValueError('tree terminals and edges must be arrays')
        edge_tuples: list[Edge] = []
        for edge in edges:
            if not isinstance(edge, list) or len(edge) != 2:
                raise ValueError('tree edge must be a two-element array')
            edge_tuples.append((edge[0], edge[1]))
        trees.append(
            MulticastTree(
                value_id=item['value_id'],
                root_pe=item['root_pe'],
                terminal_pes=tuple(terminals),
                edges=tuple(edge_tuples),
            )
        )
    batch_records = record['batches']
    if not isinstance(batch_records, list):
        raise ValueError('batches must be an array')
    batches: list[TransferBatch] = []
    for item in batch_records:
        if not isinstance(item, dict):
            raise ValueError('batch must be an object')
        _require_fields(
            item,
            {
                'epoch',
                'slot',
                'sender_pe',
                'receiver_pe',
                'value_ids',
                'send_resource',
                'receive_resource',
            },
            'batch',
        )
        values = item['value_ids']
        if not isinstance(values, list):
            raise ValueError('batch value_ids must be an array')
        batches.append(
            TransferBatch(
                epoch=item['epoch'],
                slot=item['slot'],
                sender_pe=item['sender_pe'],
                receiver_pe=item['receiver_pe'],
                value_ids=tuple(values),
                send_resource=item['send_resource'],
                receive_resource=item['receive_resource'],
            )
        )
    schedule = ScheduleIR(
        workload=workload,
        trees=tuple(trees),
        batches=tuple(batches),
        abstract_profile_sha256=record['abstract_profile_sha256'],
        algorithm=record['algorithm'],
        provenance=_provenance(record['provenance'], 'schedule'),
        schema=record['schema'],
        version=record['version'],
    )
    if encode_schedule_bytes(schedule) != payload:
        raise ValueError('schedule bytes are not canonical')
    return schedule
