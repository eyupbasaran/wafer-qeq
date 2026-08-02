'''Production-facing execution-contract builder and independent verifier.

This layer is hash-bound to device IR v2 but remains host-side evidence.  It
does not authenticate a compiler tree, emit CSL, or represent an execution.
'''

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib

from .device_codec import (
    device_execution_contract_sha256,
    device_profile_sha256,
    device_schedule_sha256,
    encode_descriptor_values_bytes,
    encode_operation_descriptor_bytes,
    image_contract_sha256,
)
from .device_ir import (
    MAX_DEVICE_INTEGER,
    AggregateBarrierProtocol,
    AggregateBarrierStage,
    BarrierParticipant,
    BarrierTransition,
    CompileRectangle,
    CompiledImageContract,
    DescriptorLayout,
    DescriptorValue,
    DeviceExecutionContract,
    DeviceProgramProfile,
    DeviceSchedule,
    NamedDigest,
    OperationDescriptor,
    PeResourceOwnership,
    PeRouteBinding,
    RankCoordinateBinding,
)


EXECUTION_CONTRACT_SCOPE = 'wse-device-execution-contract-v1-host-static'
EXECUTION_CONTRACT_NONCLAIMS = (
    'route-template strings are not compiler-authenticated route facts',
    'descriptor bytes are generated but are not bound to a compiled symbol',
    'no CSL source, compiler acceptance, or simulator execution is represented',
    'no physical WSE-3 legality, timing, power, or performance is established',
)


AGGREGATE_BARRIER_TRANSITIONS = tuple(
    sorted(
        (
            BarrierTransition('armed', 'issue', 'draining'),
            BarrierTransition('draining', 'receive_complete', 'draining'),
            BarrierTransition('draining', 'release', 'released'),
            BarrierTransition('draining', 'send_complete', 'draining'),
            BarrierTransition('idle', 'arm', 'armed'),
            BarrierTransition('idle', 'finish_empty', 'complete'),
            BarrierTransition('released', 'advance', 'idle'),
            BarrierTransition('released', 'finish', 'complete'),
        ),
        key=lambda item: (item.state, item.event),
    )
)


class DeviceExecutionContractError(ValueError):
    '''Raised when execution-contract construction lacks a required fact.'''


class DeviceExecutionContractViolation(ValueError):
    '''Raised when an execution-contract invariant is not established.'''


@dataclass(frozen=True, slots=True)
class BarrierEvent:
    stage_index: int | None
    event: str
    operation_id: str | None = None

    def __post_init__(self) -> None:
        if self.stage_index is not None:
            if (
                not isinstance(self.stage_index, int)
                or isinstance(self.stage_index, bool)
                or self.stage_index < 0
            ):
                raise ValueError('barrier event stage_index is invalid')
        allowed = {
            'advance',
            'arm',
            'finish',
            'finish_empty',
            'issue',
            'receive_complete',
            'release',
            'send_complete',
        }
        if self.event not in allowed:
            raise ValueError('barrier event kind is invalid')
        completion = self.event in {'receive_complete', 'send_complete'}
        if completion:
            if not isinstance(self.operation_id, str) or not self.operation_id:
                raise ValueError('completion event must name an operation')
        elif self.operation_id is not None:
            raise ValueError('non-completion event cannot name an operation')


@dataclass(frozen=True, slots=True)
class DeviceExecutionVerificationReport:
    execution_contract_sha256: str
    device_schedule_sha256: str
    device_profile_sha256: str
    image_contract_sha256: str
    scope: str
    rank_count: int
    pe_route_count: int
    resource_ownership_count: int
    imported_resource_count: int
    descriptor_record_count: int
    descriptor_blob_sha256: str
    barrier_stage_count: int
    compiler_binding_verified: bool
    simulator_launch_eligible: bool
    nonclaims: tuple[str, ...] = EXECUTION_CONTRACT_NONCLAIMS


def _construction_fail(message: str) -> None:
    raise DeviceExecutionContractError(message)


def _fail(message: str) -> None:
    raise DeviceExecutionContractViolation(message)


def _op_descriptor_values(
    operation: object,
    allocations: dict[str, object],
) -> dict[str, int]:
    send = allocations[getattr(operation, 'send_buffer_storage_id')]
    receive = allocations[getattr(operation, 'receive_buffer_storage_id')]
    return {
        'abstract_batch_index': getattr(operation, 'abstract_batch_index'),
        'epoch': getattr(operation, 'epoch'),
        'payload_words': getattr(operation, 'payload_words'),
        'receive_buffer_byte_offset': getattr(receive, 'byte_offset'),
        'receiver_rank': getattr(operation, 'receiver_pe'),
        'send_buffer_byte_offset': getattr(send, 'byte_offset'),
        'slot': getattr(operation, 'slot'),
    }


def _build_barrier_stages(
    device: DeviceSchedule,
) -> tuple[AggregateBarrierStage, ...]:
    grouped: dict[tuple[int, int], list[object]] = defaultdict(list)
    for operation in device.operations:
        grouped[(operation.epoch, operation.slot)].append(operation)
    stages: list[AggregateBarrierStage] = []
    for stage_index, ((epoch, slot), operations) in enumerate(
        sorted(grouped.items())
    ):
        roles: dict[int, set[str]] = defaultdict(set)
        stage_tasks: dict[int, set[int]] = defaultdict(set)
        for operation in operations:
            roles[operation.sender_pe].add('send')
            roles[operation.receiver_pe].add('receive')
            stage_tasks[operation.receiver_pe].add(operation.stage_task_id)
        participants = tuple(
            BarrierParticipant(
                pe=pe,
                roles=tuple(sorted(roles[pe])),
                stage_task_ids=tuple(sorted(stage_tasks[pe])),
            )
            for pe in sorted(roles)
        )
        stages.append(
            AggregateBarrierStage(
                stage_index=stage_index,
                epoch=epoch,
                slot=slot,
                operation_ids=tuple(
                    sorted(operation.operation_id for operation in operations)
                ),
                participants=participants,
            )
        )
    return tuple(stages)


def build_device_execution_contract(
    device: DeviceSchedule,
    *,
    device_profile: DeviceProgramProfile,
    image_contract: CompiledImageContract,
    contract_id: str,
    owner: str,
    compile_rectangle: CompileRectangle,
    rank_coordinates: tuple[RankCoordinateBinding, ...],
    pe_routes: tuple[PeRouteBinding, ...],
    resource_ownership: tuple[PeResourceOwnership, ...],
    descriptor_layout: DescriptorLayout,
    provenance_digests: tuple[NamedDigest, ...],
) -> DeviceExecutionContract:
    '''Materialize descriptors and aggregate barriers from explicit facts.'''

    allocations = {
        allocation.storage_id: allocation
        for allocation in device.storage_allocations
    }
    indices: Counter[str] = Counter()
    descriptors: list[OperationDescriptor] = []
    for operation in device.operations:
        try:
            allocation = allocations[operation.descriptor_storage_id]
            expected = _op_descriptor_values(operation, allocations)
        except KeyError as error:
            _construction_fail(
                f'operation {operation.operation_id!r} lacks descriptor inputs'
            )
            raise AssertionError('unreachable') from error
        if allocation.compiler_symbol is None:
            _construction_fail(
                f'descriptor {allocation.storage_id!r} lacks a compiler symbol'
            )
        values = tuple(
            sorted(
                (
                    DescriptorValue(field.field_name, expected[field.semantic])
                    for field in descriptor_layout.fields
                ),
                key=lambda item: item.field_name,
            )
        )
        record_bytes = encode_descriptor_values_bytes(
            descriptor_layout, values
        )
        descriptors.append(
            OperationDescriptor(
                operation_id=operation.operation_id,
                owner_pe=operation.sender_pe,
                descriptor_storage_id=allocation.storage_id,
                table_symbol=allocation.compiler_symbol,
                record_index=indices[allocation.storage_id],
                values=values,
                record_sha256=hashlib.sha256(record_bytes).hexdigest(),
            )
        )
        indices[allocation.storage_id] += 1

    protocol = AggregateBarrierProtocol(
        protocol_id=image_contract.state_machine_template,
        initial_state='idle',
        terminal_state='complete',
        transitions=AGGREGATE_BARRIER_TRANSITIONS,
        stages=_build_barrier_stages(device),
    )
    return DeviceExecutionContract(
        contract_id=contract_id,
        owner=owner,
        device_schedule_sha256=device_schedule_sha256(device),
        device_profile_sha256=device_profile_sha256(device_profile),
        image_contract_sha256=image_contract_sha256(image_contract),
        compile_rectangle=compile_rectangle,
        rank_coordinates=rank_coordinates,
        pe_routes=pe_routes,
        resource_ownership=resource_ownership,
        descriptor_layout=descriptor_layout,
        operation_descriptors=tuple(
            sorted(descriptors, key=lambda item: item.operation_id)
        ),
        barrier_protocol=protocol,
        provenance_digests=provenance_digests,
    )


def _physical_direction(
    first: RankCoordinateBinding,
    second: RankCoordinateBinding,
) -> str:
    delta = (second.fabric_x - first.fabric_x, second.fabric_y - first.fabric_y)
    directions = {
        (1, 0): 'east',
        (-1, 0): 'west',
        (0, 1): 'south',
        (0, -1): 'north',
    }
    try:
        return directions[delta]
    except KeyError:
        _fail(
            f'fabric endpoints {first.rank}, {second.rank} are not adjacent'
        )
    raise AssertionError('unreachable')


def _verify_rank_mapping(
    contract: DeviceExecutionContract,
    profile: DeviceProgramProfile,
) -> dict[int, RankCoordinateBinding]:
    expected_ranks = set(range(profile.mesh.pe_count))
    observed = {item.rank: item for item in contract.rank_coordinates}
    if set(observed) != expected_ranks:
        _fail('rank-coordinate map must cover every logical rank exactly')
    rectangle = contract.compile_rectangle
    max_x = rectangle.origin_x + rectangle.width
    max_y = rectangle.origin_y + rectangle.height
    if max_x > MAX_DEVICE_INTEGER or max_y > MAX_DEVICE_INTEGER:
        _fail('compile rectangle exceeds checked-integer range')
    fabric_coordinates: set[tuple[int, int]] = set()
    for rank, binding in observed.items():
        logical_x, logical_y = profile.mesh.coordinates(rank)
        if (binding.logical_x, binding.logical_y) != (logical_x, logical_y):
            _fail(f'rank {rank} has a noncanonical logical coordinate')
        if not (
            rectangle.origin_x <= binding.fabric_x < max_x
            and rectangle.origin_y <= binding.fabric_y < max_y
        ):
            _fail(f'rank {rank} lies outside the compile rectangle')
        coordinate = (binding.fabric_x, binding.fabric_y)
        if coordinate in fabric_coordinates:
            _fail('two logical ranks map to one fabric coordinate')
        fabric_coordinates.add(coordinate)
    return observed


def _verify_routes(
    contract: DeviceExecutionContract,
    device: DeviceSchedule,
    profile: DeviceProgramProfile,
    image: CompiledImageContract,
    rank_map: dict[int, RankCoordinateBinding],
) -> None:
    if image.actual_route_bindings != profile.route_bindings:
        _fail('image route ledger differs from the device profile')
    routes = {
        (item.sender_pe, item.receiver_pe): item for item in contract.pe_routes
    }
    operation_edges = {
        (operation.sender_pe, operation.receiver_pe)
        for operation in device.operations
    }
    if set(routes) != operation_edges:
        _fail('PE-route ledger differs from exact operation edges')
    permitted = set(profile.route_bindings)
    for operation in device.operations:
        route = routes[(operation.sender_pe, operation.receiver_pe)]
        exact = (
            operation.direction,
            operation.color_id,
            operation.sender_output_queue,
            operation.receiver_input_queue,
        )
        actual = (
            route.direction,
            route.color_id,
            route.sender_output_queue,
            route.receiver_input_queue,
        )
        if actual != exact:
            _fail('PE route differs from its operation route tuple')
        if route.owner != profile.owner:
            _fail('PE route is not owned by the device profile owner')
        if route.direction != _physical_direction(
            rank_map[route.sender_pe], rank_map[route.receiver_pe]
        ):
            _fail('PE route direction differs from fabric placement')
        if not any(
            binding.direction == route.direction
            and binding.color_id == route.color_id
            and binding.sender_output_queue == route.sender_output_queue
            and binding.receiver_input_queue == route.receiver_input_queue
            for binding in permitted
        ):
            _fail('PE route tuple is absent from the device profile')


def _profile_roles(
    profile: DeviceProgramProfile,
) -> dict[tuple[str, int], tuple[str, ...]]:
    roles: dict[tuple[str, int], tuple[str, ...]] = {}
    for item in profile.queues:
        roles[('queue', item.queue_id)] = (item.role,)
    for item in profile.tasks:
        roles[('task', item.task_id)] = (item.role,)
    for item in profile.dsrs:
        roles[('dsr', item.dsr_id)] = item.roles
    for item in profile.microthreads:
        roles[('microthread', item.ut_id)] = (item.permitted_operation,)
    for item in profile.route_bindings:
        roles.setdefault(
            ('color', item.color_id), ('route_receive', 'route_send')
        )
    return roles


def _verify_resource_ownership(
    contract: DeviceExecutionContract,
    device: DeviceSchedule,
    profile: DeviceProgramProfile,
    image: CompiledImageContract,
) -> int:
    for name, actual, permitted in (
        ('queues', image.actual_queues, profile.queues),
        ('tasks', image.actual_tasks, profile.tasks),
        ('DSRs', image.actual_dsrs, profile.dsrs),
        ('microthreads', image.actual_microthreads, profile.microthreads),
    ):
        if actual != permitted:
            _fail(f'image {name} ledger differs from the device profile')
    permitted_roles = _profile_roles(profile)
    import_names = {item.name for item in image.import_digests}
    claims = {
        (item.pe, item.resource_kind, item.resource_id): item
        for item in contract.resource_ownership
    }
    imported = 0
    for claim in contract.resource_ownership:
        try:
            profile.mesh.require_pe(claim.pe)
        except ValueError as error:
            _fail(f'resource claim uses an invalid PE: {error}')
        if claim.owner_kind == 'import':
            imported += 1
            if claim.import_name not in import_names:
                _fail('import-owned resource names an unhashed import')
            if claim.schedule_allocatable:
                _fail('import-owned resource is schedule-allocatable')
            continue
        if claim.owner != profile.owner:
            _fail('backend resource claim has the wrong owner')
        key = (claim.resource_kind, claim.resource_id)
        if key not in permitted_roles:
            _fail('backend resource claim is absent from the profile')
        if claim.roles != permitted_roles[key]:
            _fail('backend resource roles differ from the profile')

    def require(pe: int, kind: str, resource_id: int, role: str) -> None:
        try:
            claim = claims[(pe, kind, resource_id)]
        except KeyError:
            _fail(
                f'operation lacks {kind} {resource_id} ownership on PE {pe}'
            )
        if (
            claim.owner_kind != 'backend'
            or claim.owner != profile.owner
            or not claim.schedule_allocatable
            or role not in claim.roles
        ):
            _fail(
                f'operation cannot allocate {kind} {resource_id} on PE {pe}'
            )

    for operation in device.operations:
        require(
            operation.sender_pe,
            'color',
            operation.color_id,
            'route_send',
        )
        require(
            operation.receiver_pe,
            'color',
            operation.color_id,
            'route_receive',
        )
        require(
            operation.sender_pe,
            'queue',
            operation.sender_output_queue,
            'send',
        )
        require(
            operation.receiver_pe,
            'queue',
            operation.receiver_input_queue,
            'receive',
        )
        require(
            operation.sender_pe,
            'task',
            operation.send_task_id,
            'send',
        )
        require(
            operation.receiver_pe,
            'task',
            operation.receive_task_id,
            'receive',
        )
        require(
            operation.receiver_pe,
            'task',
            operation.stage_task_id,
            'stage',
        )
        for resource_id, role in (
            (operation.send_dest_dsr_id, 'send_destination'),
            (operation.send_source_dsr_id, 'send_source'),
        ):
            require(operation.sender_pe, 'dsr', resource_id, role)
        for resource_id, role in (
            (operation.receive_dest_dsr_id, 'receive_destination'),
            (operation.receive_source_dsr_id, 'receive_source'),
        ):
            require(operation.receiver_pe, 'dsr', resource_id, role)
        require(
            operation.sender_pe,
            'microthread',
            operation.send_ut_id,
            'send',
        )
    return imported


def _verify_descriptors(
    contract: DeviceExecutionContract,
    device: DeviceSchedule,
    profile: DeviceProgramProfile,
) -> str:
    layout = contract.descriptor_layout
    if layout.layout_id != device.descriptor_layout_version:
        _fail('descriptor layout identity differs from the device schedule')
    scalar_sizes = {item.name: item.size_bytes for item in profile.scalar_types}
    if layout.storage_scalar_type not in scalar_sizes:
        _fail('descriptor storage scalar type is absent from the profile')
    if layout.record_size_bytes % scalar_sizes[layout.storage_scalar_type]:
        _fail('descriptor record is not a whole number of storage scalars')
    if layout.alignment_bytes < profile.minimum_alignment_bytes:
        _fail('descriptor layout alignment is below the profile minimum')
    operations = {item.operation_id: item for item in device.operations}
    records = {
        item.operation_id: item for item in contract.operation_descriptors
    }
    if set(records) != set(operations):
        _fail('descriptor records differ from exact device operations')
    allocations = {
        item.storage_id: item for item in device.storage_allocations
    }
    table_slots: set[tuple[str, int]] = set()
    blob = hashlib.sha256()
    semantic_by_name = {
        field.field_name: field.semantic for field in layout.fields
    }
    for operation_id in sorted(operations):
        operation = operations[operation_id]
        record = records[operation_id]
        if (
            record.owner_pe != operation.sender_pe
            or record.descriptor_storage_id
            != operation.descriptor_storage_id
        ):
            _fail('descriptor owner or storage differs from its operation')
        try:
            allocation = allocations[record.descriptor_storage_id]
        except KeyError:
            _fail('descriptor record references unknown storage')
        if (
            allocation.kind != 'descriptor'
            or allocation.pe != record.owner_pe
            or allocation.scalar_type != layout.storage_scalar_type
        ):
            _fail('descriptor table allocation is incompatible')
        if (
            allocation.compiler_symbol is None
            or record.table_symbol != allocation.compiler_symbol
        ):
            _fail('descriptor table symbol is not storage-bound')
        if allocation.descriptor_count is None:
            _fail('descriptor table lacks a declared record capacity')
        if record.record_index >= allocation.descriptor_count:
            _fail('descriptor record index exceeds table capacity')
        record_end = (record.record_index + 1) * layout.record_size_bytes
        if record_end > MAX_DEVICE_INTEGER or record_end > allocation.size_bytes:
            _fail('descriptor record exceeds table storage')
        if allocation.byte_offset % layout.alignment_bytes:
            _fail('descriptor table is misaligned for its concrete layout')
        slot = (record.descriptor_storage_id, record.record_index)
        if slot in table_slots:
            _fail('descriptor table slot is reused')
        table_slots.add(slot)
        expected_semantics = _op_descriptor_values(operation, allocations)
        observed = {item.field_name: item.value for item in record.values}
        expected = {
            name: expected_semantics[semantic]
            for name, semantic in semantic_by_name.items()
        }
        if observed != expected:
            _fail('descriptor values differ from operation and storage facts')
        try:
            record_bytes = encode_operation_descriptor_bytes(layout, record)
        except (TypeError, ValueError) as error:
            _fail(f'descriptor binary encoding failed: {error}')
        digest = hashlib.sha256(record_bytes).hexdigest()
        if digest != record.record_sha256:
            _fail('descriptor record digest binding failed')
        encoded_id = operation_id.encode('utf-8')
        blob.update(len(encoded_id).to_bytes(8, 'little'))
        blob.update(encoded_id)
        blob.update(len(record_bytes).to_bytes(8, 'little'))
        blob.update(record_bytes)
    return blob.hexdigest()


def canonical_barrier_trace(
    protocol: AggregateBarrierProtocol,
) -> tuple[BarrierEvent, ...]:
    if not protocol.stages:
        return (BarrierEvent(None, 'finish_empty'),)
    events: list[BarrierEvent] = []
    for index, stage in enumerate(protocol.stages):
        events.extend(
            (
                BarrierEvent(stage.stage_index, 'arm'),
                BarrierEvent(stage.stage_index, 'issue'),
            )
        )
        events.extend(
            BarrierEvent(stage.stage_index, 'send_complete', operation_id)
            for operation_id in stage.operation_ids
        )
        events.extend(
            BarrierEvent(stage.stage_index, 'receive_complete', operation_id)
            for operation_id in stage.operation_ids
        )
        events.append(BarrierEvent(stage.stage_index, 'release'))
        events.append(
            BarrierEvent(
                stage.stage_index,
                'finish' if index + 1 == len(protocol.stages) else 'advance',
            )
        )
    return tuple(events)


def replay_aggregate_barrier(
    protocol: AggregateBarrierProtocol,
    events: tuple[BarrierEvent, ...],
) -> None:
    '''Fail closed on duplicate, foreign, skipped, or premature completions.'''

    if protocol.transitions != AGGREGATE_BARRIER_TRANSITIONS:
        _fail('aggregate barrier transition table is not the supported v1 table')
    if protocol.initial_state != 'idle' or protocol.terminal_state != 'complete':
        _fail('aggregate barrier endpoints are not the supported v1 states')
    transitions = {
        (item.state, item.event): item.next_state
        for item in protocol.transitions
    }
    if not isinstance(events, tuple):
        _fail('aggregate barrier events must be a tuple')
    state = protocol.initial_state
    stage_position = 0
    send_seen: set[str] = set()
    receive_seen: set[str] = set()
    for event in events:
        if not isinstance(event, BarrierEvent):
            _fail('aggregate barrier trace contains an invalid event')
        if not protocol.stages:
            if event.stage_index is not None or event.event != 'finish_empty':
                _fail('empty barrier protocol accepts only finish_empty')
            expected_operations: set[str] = set()
        else:
            if stage_position >= len(protocol.stages):
                _fail('aggregate barrier trace continues past the last stage')
            stage = protocol.stages[stage_position]
            if event.stage_index != stage.stage_index:
                _fail('aggregate barrier event targets the wrong stage')
            expected_operations = set(stage.operation_ids)
        try:
            next_state = transitions[(state, event.event)]
        except KeyError:
            _fail(
                f'aggregate barrier event {event.event!r} is invalid in '
                f'state {state!r}'
            )
        if event.event == 'send_complete':
            assert event.operation_id is not None
            if event.operation_id not in expected_operations:
                _fail('send completion is not a member of the active stage')
            if event.operation_id in send_seen:
                _fail('send completion is duplicated')
            send_seen.add(event.operation_id)
        elif event.event == 'receive_complete':
            assert event.operation_id is not None
            if event.operation_id not in expected_operations:
                _fail('receive completion is not a member of the active stage')
            if event.operation_id in receive_seen:
                _fail('receive completion is duplicated')
            receive_seen.add(event.operation_id)
        elif event.event == 'release':
            if send_seen != expected_operations:
                _fail('aggregate barrier releases before all sends complete')
            if receive_seen != expected_operations:
                _fail('aggregate barrier releases before all receives complete')
        elif event.event in {'advance', 'finish'}:
            if state != 'released':
                _fail('aggregate barrier advances without release')
            if event.event == 'advance':
                if stage_position + 1 >= len(protocol.stages):
                    _fail('aggregate barrier advances past the final stage')
                stage_position += 1
                send_seen.clear()
                receive_seen.clear()
            elif stage_position + 1 != len(protocol.stages):
                _fail('aggregate barrier finishes before the final stage')
        state = next_state
    if state != protocol.terminal_state:
        _fail('aggregate barrier trace does not reach terminal completion')


def _verify_barrier(
    contract: DeviceExecutionContract,
    device: DeviceSchedule,
    image: CompiledImageContract,
) -> None:
    protocol = contract.barrier_protocol
    if protocol.protocol_id != image.state_machine_template:
        _fail('barrier protocol identity differs from the image template')
    expected_stages = _build_barrier_stages(device)
    if protocol.stages != expected_stages:
        _fail('aggregate barrier membership differs from device operations')
    replay_aggregate_barrier(protocol, canonical_barrier_trace(protocol))


def verify_device_execution_contract(
    contract: DeviceExecutionContract,
    *,
    device_schedule: DeviceSchedule,
    device_profile: DeviceProgramProfile,
    image_contract: CompiledImageContract,
) -> DeviceExecutionVerificationReport:
    '''Verify the host-static production contract without elevating claims.'''

    device_digest = device_schedule_sha256(device_schedule)
    profile_digest = device_profile_sha256(device_profile)
    image_digest = image_contract_sha256(image_contract)
    if contract.device_schedule_sha256 != device_digest:
        _fail('execution contract is bound to another device schedule')
    if contract.device_profile_sha256 != profile_digest:
        _fail('execution contract is bound to another device profile')
    if contract.image_contract_sha256 != image_digest:
        _fail('execution contract is bound to another image contract')
    if image_contract.profile_sha256 != profile_digest:
        _fail('image contract is bound to another device profile')
    if contract.owner != device_profile.owner:
        _fail('execution contract owner differs from the device profile')
    rank_map = _verify_rank_mapping(contract, device_profile)
    _verify_routes(
        contract,
        device_schedule,
        device_profile,
        image_contract,
        rank_map,
    )
    imported = _verify_resource_ownership(
        contract,
        device_schedule,
        device_profile,
        image_contract,
    )
    descriptor_blob_digest = _verify_descriptors(
        contract, device_schedule, device_profile
    )
    _verify_barrier(contract, device_schedule, image_contract)
    return DeviceExecutionVerificationReport(
        execution_contract_sha256=device_execution_contract_sha256(contract),
        device_schedule_sha256=device_digest,
        device_profile_sha256=profile_digest,
        image_contract_sha256=image_digest,
        scope=EXECUTION_CONTRACT_SCOPE,
        rank_count=len(contract.rank_coordinates),
        pe_route_count=len(contract.pe_routes),
        resource_ownership_count=len(contract.resource_ownership),
        imported_resource_count=imported,
        descriptor_record_count=len(contract.operation_descriptors),
        descriptor_blob_sha256=descriptor_blob_digest,
        barrier_stage_count=len(contract.barrier_protocol.stages),
        compiler_binding_verified=False,
        simulator_launch_eligible=False,
    )
