'''Strict canonical JSON codecs for WSE device schedule IR v2 artifacts.'''

from __future__ import annotations

from dataclasses import fields, is_dataclass
import hashlib
import json
from typing import Any, TypeVar

from .device_ir import (
    AggregateBarrierProtocol,
    AggregateBarrierStage,
    AddressSpaceResource,
    BarrierParticipant,
    BarrierTransition,
    CompileParameter,
    CompileRectangle,
    CompiledImageContract,
    CompilerMemoryReceipt,
    DescriptorField,
    DescriptorLayout,
    DescriptorValue,
    DeviceExecutionContract,
    DeviceProgramProfile,
    DeviceSchedule,
    DeviceTransferOperation,
    DsrResource,
    MicrothreadResource,
    NamedDigest,
    OperationDescriptor,
    PackLane,
    PeResourceOwnership,
    PeRouteBinding,
    QueueResource,
    RankCoordinateBinding,
    RouteBinding,
    ScalarType,
    StorageAllocation,
    TaskResource,
    TerminalSlot,
)
from .ir import MeshSpec


T = TypeVar('T')
OPERATION_SET_SCHEMA = 'waferqeq.wse-device-operation-set'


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
        text = payload.decode('ascii')
    except UnicodeDecodeError as error:
        raise ValueError('canonical payload must be ASCII') from error
    try:
        record = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as error:
        raise ValueError('invalid canonical JSON') from error
    if not isinstance(record, dict):
        raise ValueError('top-level JSON value must be an object')
    return record


def _plain(value: object) -> object:
    if is_dataclass(value):
        return {
            field.name: _plain(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, tuple):
        return [_plain(item) for item in value]
    if value is None or isinstance(value, (bool, int, str)):
        return value
    raise TypeError(f'unsupported canonical value {type(value).__name__}')


def _canonical_bytes(record: dict[str, object]) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def _top_record(value: object, kind: str) -> dict[str, object]:
    record = _plain(value)
    if not isinstance(record, dict):
        raise TypeError('top-level IR object must encode as an object')
    return {'kind': kind, **record}


def device_profile_record(profile: DeviceProgramProfile) -> dict[str, object]:
    return _top_record(profile, 'device-profile')


def image_contract_record(image: CompiledImageContract) -> dict[str, object]:
    return _top_record(image, 'compiled-image-contract')


def device_schedule_record(schedule: DeviceSchedule) -> dict[str, object]:
    return _top_record(schedule, 'device-schedule')


def device_execution_contract_record(
    contract: DeviceExecutionContract,
) -> dict[str, object]:
    return _top_record(contract, 'device-execution-contract')


def encode_device_profile_bytes(profile: DeviceProgramProfile) -> bytes:
    return _canonical_bytes(device_profile_record(profile))


def encode_image_contract_bytes(image: CompiledImageContract) -> bytes:
    return _canonical_bytes(image_contract_record(image))


def encode_device_schedule_bytes(schedule: DeviceSchedule) -> bytes:
    return _canonical_bytes(device_schedule_record(schedule))


def encode_device_execution_contract_bytes(
    contract: DeviceExecutionContract,
) -> bytes:
    return _canonical_bytes(device_execution_contract_record(contract))


def device_profile_sha256(profile: DeviceProgramProfile) -> str:
    return hashlib.sha256(encode_device_profile_bytes(profile)).hexdigest()


def image_contract_sha256(image: CompiledImageContract) -> str:
    return hashlib.sha256(encode_image_contract_bytes(image)).hexdigest()


def device_schedule_sha256(schedule: DeviceSchedule) -> str:
    return hashlib.sha256(encode_device_schedule_bytes(schedule)).hexdigest()


def device_execution_contract_sha256(
    contract: DeviceExecutionContract,
) -> str:
    return hashlib.sha256(
        encode_device_execution_contract_bytes(contract)
    ).hexdigest()


def encode_descriptor_values_bytes(
    layout: DescriptorLayout,
    values: tuple[DescriptorValue, ...],
) -> bytes:
    '''Encode one zero-padded descriptor record in canonical little endian.'''

    if not isinstance(values, tuple):
        raise TypeError('descriptor values must be a tuple')
    value_map = {item.field_name: item.value for item in values}
    if len(value_map) != len(values):
        raise ValueError('descriptor value names must be unique')
    expected = {item.field_name for item in layout.fields}
    if set(value_map) != expected:
        raise ValueError('descriptor values differ from the concrete layout')
    result = bytearray(layout.record_size_bytes)
    widths = {'u16le': 2, 'u32le': 4, 'u64le': 8}
    for field in layout.fields:
        width = widths[field.encoding]
        value = value_map[field.field_name]
        if value >= 1 << (8 * width):
            raise ValueError(
                f'descriptor field {field.field_name!r} exceeds '
                f'{field.encoding}'
            )
        result[field.byte_offset : field.byte_offset + width] = value.to_bytes(
            width, byteorder='little', signed=False
        )
    return bytes(result)


def encode_operation_descriptor_bytes(
    layout: DescriptorLayout,
    descriptor: OperationDescriptor,
) -> bytes:
    return encode_descriptor_values_bytes(layout, descriptor.values)


def operation_set_sha256(policy_id: str, operation_ids: tuple[str, ...]) -> str:
    if not isinstance(policy_id, str) or not policy_id:
        raise ValueError('operation-set policy ID must be nonempty')
    if not isinstance(operation_ids, tuple):
        raise TypeError('operation IDs must be a tuple')
    record: dict[str, object] = {
        'schema': OPERATION_SET_SCHEMA,
        'version': 2,
        'policy_id': policy_id,
        'operation_ids': list(operation_ids),
    }
    return hashlib.sha256(_canonical_bytes(record)).hexdigest()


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


def _object(value: object, context: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError(f'{context} must be an object')
    return value


def _array(value: object, context: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f'{context} must be an array')
    return value


def _build(
    cls: type[T],
    value: object,
    context: str,
    *,
    scalar_tuples: tuple[str, ...] = (),
    nested: dict[str, tuple[type[object], object]] | None = None,
    single: dict[str, tuple[type[object], object]] | None = None,
) -> T:
    record = _object(value, context)
    expected = {field.name for field in fields(cls)}
    _require_fields(record, expected, context)
    kwargs = dict(record)
    for name in scalar_tuples:
        kwargs[name] = tuple(_array(kwargs[name], f'{context}.{name}'))
    for name, (nested_cls, builder) in (nested or {}).items():
        items = _array(kwargs[name], f'{context}.{name}')
        kwargs[name] = tuple(
            builder(nested_cls, item, f'{context}.{name}[{index}]')
            for index, item in enumerate(items)
        )
    for name, (nested_cls, builder) in (single or {}).items():
        kwargs[name] = builder(nested_cls, kwargs[name], f'{context}.{name}')
    return cls(**kwargs)


def _simple(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(cls, value, context)


def _dsr(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(cls, value, context, scalar_tuples=('roles',))


def _profile(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        scalar_tuples=(
            'reserved_task_ids',
            'permitted_storage_kinds',
            'permitted_entrypoints',
            'permitted_state_machines',
        ),
        nested={
            'scalar_types': (ScalarType, _simple),
            'address_spaces': (AddressSpaceResource, _simple),
            'route_bindings': (RouteBinding, _simple),
            'queues': (QueueResource, _simple),
            'tasks': (TaskResource, _simple),
            'dsrs': (DsrResource, _dsr),
            'microthreads': (MicrothreadResource, _simple),
        },
        single={'mesh': (MeshSpec, _simple)},
    )


def _image(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        scalar_tuples=('normalized_command', 'normalized_options', 'exports'),
        nested={
            'source_digests': (NamedDigest, _simple),
            'import_digests': (NamedDigest, _simple),
            'parameters': (CompileParameter, _simple),
            'artifact_digests': (NamedDigest, _simple),
            'actual_route_bindings': (RouteBinding, _simple),
            'actual_queues': (QueueResource, _simple),
            'actual_tasks': (TaskResource, _simple),
            'actual_dsrs': (DsrResource, _dsr),
            'actual_microthreads': (MicrothreadResource, _simple),
            'memory_receipts': (CompilerMemoryReceipt, _simple),
        },
    )


def _operation(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        scalar_tuples=('completion_dependencies',),
        nested={'pack_lanes': (PackLane, _simple)},
    )


def _schedule(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        scalar_tuples=('envelope_operation_ids', 'active_operation_ids'),
        nested={
            'storage_allocations': (StorageAllocation, _simple),
            'terminal_slots': (TerminalSlot, _simple),
            'operations': (DeviceTransferOperation, _operation),
            'provenance_digests': (NamedDigest, _simple),
        },
    )


def _descriptor_layout(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        nested={'fields': (DescriptorField, _simple)},
    )


def _operation_descriptor(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        nested={'values': (DescriptorValue, _simple)},
    )


def _barrier_participant(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        scalar_tuples=('roles', 'stage_task_ids'),
    )


def _pe_resource(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(cls, value, context, scalar_tuples=('roles',))


def _barrier_stage(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        scalar_tuples=('operation_ids',),
        nested={'participants': (BarrierParticipant, _barrier_participant)},
    )


def _barrier_protocol(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        nested={
            'transitions': (BarrierTransition, _simple),
            'stages': (AggregateBarrierStage, _barrier_stage),
        },
    )


def _execution_contract(
    cls: type[T],
    value: object,
    context: str,
) -> T:
    return _build(
        cls,
        value,
        context,
        nested={
            'rank_coordinates': (RankCoordinateBinding, _simple),
            'pe_routes': (PeRouteBinding, _simple),
            'resource_ownership': (PeResourceOwnership, _pe_resource),
            'operation_descriptors': (
                OperationDescriptor,
                _operation_descriptor,
            ),
            'provenance_digests': (NamedDigest, _simple),
        },
        single={
            'compile_rectangle': (CompileRectangle, _simple),
            'descriptor_layout': (DescriptorLayout, _descriptor_layout),
            'barrier_protocol': (
                AggregateBarrierProtocol,
                _barrier_protocol,
            ),
        },
    )


def _without_kind(
    record: dict[str, Any],
    *,
    expected_kind: str,
    context: str,
) -> dict[str, Any]:
    if 'kind' not in record:
        raise ValueError(f'{context} kind is missing')
    if record['kind'] != expected_kind:
        raise ValueError(f'{context} kind is invalid')
    return {key: value for key, value in record.items() if key != 'kind'}


def decode_device_profile_bytes(payload: bytes) -> DeviceProgramProfile:
    record = _without_kind(
        _parse(payload),
        expected_kind='device-profile',
        context='device profile',
    )
    profile = _profile(DeviceProgramProfile, record, 'device profile')
    if encode_device_profile_bytes(profile) != payload:
        raise ValueError('device profile bytes are not canonical')
    return profile


def decode_image_contract_bytes(payload: bytes) -> CompiledImageContract:
    record = _without_kind(
        _parse(payload),
        expected_kind='compiled-image-contract',
        context='compiled image contract',
    )
    image = _image(CompiledImageContract, record, 'compiled image contract')
    if encode_image_contract_bytes(image) != payload:
        raise ValueError('compiled image contract bytes are not canonical')
    return image


def decode_device_schedule_bytes(payload: bytes) -> DeviceSchedule:
    record = _without_kind(
        _parse(payload),
        expected_kind='device-schedule',
        context='device schedule',
    )
    schedule = _schedule(DeviceSchedule, record, 'device schedule')
    if encode_device_schedule_bytes(schedule) != payload:
        raise ValueError('device schedule bytes are not canonical')
    return schedule


def decode_device_execution_contract_bytes(
    payload: bytes,
) -> DeviceExecutionContract:
    record = _without_kind(
        _parse(payload),
        expected_kind='device-execution-contract',
        context='device execution contract',
    )
    contract = _execution_contract(
        DeviceExecutionContract,
        record,
        'device execution contract',
    )
    if encode_device_execution_contract_bytes(contract) != payload:
        raise ValueError('device execution contract bytes are not canonical')
    return contract
