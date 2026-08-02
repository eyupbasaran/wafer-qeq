'''Fail-closed static verifier for the WSE device schedule IR v2 draft.

The default path requires a compiler-origin receipt.  Tests may explicitly
enable a synthetic fixture contract; that mode never reports image binding or
simulator-launch eligibility.
'''

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

from .device_codec import (
    device_profile_sha256,
    device_schedule_sha256,
    image_contract_sha256,
    operation_set_sha256,
)
from .device_ir import (
    COMPILER_RECEIPT_KIND,
    DEVICE_NONCLAIMS,
    MAX_DEVICE_INTEGER,
    TEST_RECEIPT_KIND,
    CompiledImageContract,
    DeviceProgramProfile,
    DeviceSchedule,
    DeviceTransferOperation,
    DsrResource,
    StorageAllocation,
)
from .ir import (
    AbstractProfile,
    ScheduleIR,
    schedule_sha256,
    workload_sha256,
)
from .verify import verify_abstract_resources


class DeviceScheduleViolation(ValueError):
    '''Raised when one static IR-v2 invariant is not established.'''


@dataclass(frozen=True, slots=True)
class DeviceVerificationReport:
    device_schedule_sha256: str
    logical_schedule_sha256: str
    device_profile_sha256: str
    image_contract_sha256: str
    scope: str
    compiler_receipt_verified: bool
    image_binding_verified: bool
    simulator_launch_eligible: bool
    operation_count: int
    storage_allocation_count: int
    terminal_slot_count: int
    maximum_payload_words: int
    maximum_pending_receives: int
    minimum_remaining_memory_bytes: int
    memory_safety_margin_percent: int
    nonclaims: tuple[str, ...] = DEVICE_NONCLAIMS


def _fail(message: str) -> None:
    raise DeviceScheduleViolation(message)


def _checked_product(first: int, second: int, context: str) -> int:
    result = first * second
    if result > MAX_DEVICE_INTEGER:
        _fail(f'{context} exceeds checked-integer range')
    return result


def _checked_add(first: int, second: int, context: str) -> int:
    result = first + second
    if result > MAX_DEVICE_INTEGER:
        _fail(f'{context} exceeds checked-integer range')
    return result


def _direction(schedule: ScheduleIR, sender: int, receiver: int) -> str:
    sender_x, sender_y = schedule.workload.mesh.coordinates(sender)
    receiver_x, receiver_y = schedule.workload.mesh.coordinates(receiver)
    delta = (receiver_x - sender_x, receiver_y - sender_y)
    directions = {
        (1, 0): 'east',
        (-1, 0): 'west',
        (0, 1): 'south',
        (0, -1): 'north',
    }
    try:
        return directions[delta]
    except KeyError:
        _fail(f'operation edge {(sender, receiver)} is not adjacent')
    raise AssertionError('unreachable')


def _opposite(direction: str) -> str:
    return {
        'east': 'west',
        'west': 'east',
        'north': 'south',
        'south': 'north',
    }[direction]


def _verify_hashes(
    device: DeviceSchedule,
    logical: ScheduleIR,
    profile: DeviceProgramProfile,
    image: CompiledImageContract,
) -> tuple[str, str, str, str]:
    if profile.mesh != logical.workload.mesh:
        _fail('device profile mesh differs from the logical workload mesh')
    logical_digest = schedule_sha256(logical)
    workload_digest = workload_sha256(logical.workload)
    profile_digest = device_profile_sha256(profile)
    image_digest = image_contract_sha256(image)
    if device.logical_schedule_sha256 != logical_digest:
        _fail('logical schedule digest binding failed')
    if device.workload_sha256 != workload_digest:
        _fail('workload digest binding failed')
    if device.device_profile_sha256 != profile_digest:
        _fail('device profile digest binding failed')
    if device.image_contract_sha256 != image_digest:
        _fail('compiled image contract digest binding failed')
    if image.profile_sha256 != profile_digest:
        _fail('image contract is bound to a different device profile')
    if device.envelope_sha256 != operation_set_sha256(
        device.envelope_policy_id, device.envelope_operation_ids
    ):
        _fail('envelope digest binding failed')
    if device.active_set_sha256 != operation_set_sha256(
        device.active_set_policy_id, device.active_operation_ids
    ):
        _fail('active-set digest binding failed')
    return (
        logical_digest,
        profile_digest,
        image_digest,
        device_schedule_sha256(device),
    )


def _verify_image_contract(
    image: CompiledImageContract,
    profile: DeviceProgramProfile,
    *,
    allow_synthetic_test_fixture: bool,
) -> bool:
    if image.architecture_id != profile.architecture_id:
        _fail('image architecture differs from the profile')
    if image.sdk_identity != profile.sdk_identity:
        _fail('image SDK identity differs from the profile')
    if image.entrypoint_template not in profile.permitted_entrypoints:
        _fail('image entrypoint template is not permitted by the profile')
    if image.state_machine_template not in profile.permitted_state_machines:
        _fail('image state-machine template is not permitted by the profile')
    ledgers = (
        ('routes', image.actual_route_bindings, profile.route_bindings),
        ('queues', image.actual_queues, profile.queues),
        ('tasks', image.actual_tasks, profile.tasks),
        ('DSRs', image.actual_dsrs, profile.dsrs),
        ('microthreads', image.actual_microthreads, profile.microthreads),
    )
    for name, actual, permitted in ledgers:
        if actual != permitted:
            _fail(f'image {name} ledger differs from the profile')
    for collection, context in (
        (profile.queues, 'queue'),
        (profile.tasks, 'task'),
        (profile.dsrs, 'DSR'),
        (profile.microthreads, 'microthread'),
    ):
        for resource in collection:
            if resource.owner != profile.owner:
                _fail(f'{context} is not owned by the device profile')

    artifact_names = {item.name for item in image.artifact_digests}
    compiler_receipt = image.receipt_kind == COMPILER_RECEIPT_KIND
    if compiler_receipt:
        required = {'binary', 'compiled-tree', 'out-json', 'receipt', 'routes'}
        missing = required - artifact_names
        if missing:
            _fail(f'compiler image contract misses artifacts {sorted(missing)}')
        receipt_digest = {
            item.name: item.sha256 for item in image.artifact_digests
        }['receipt']
        if image.compile_receipt_sha256 != receipt_digest:
            _fail('compiler receipt digest differs from receipt artifact')
        _fail(
            'trusted compiler artifact audit is required; serialized image '
            'fields cannot establish compiler origin'
        )
    elif not (
        allow_synthetic_test_fixture and image.receipt_kind == TEST_RECEIPT_KIND
    ):
        _fail('a compiler-origin receipt is required by the default verifier')
    return False


def _verify_storage(
    device: DeviceSchedule,
    logical: ScheduleIR,
    profile: DeviceProgramProfile,
    image: CompiledImageContract,
) -> dict[str, StorageAllocation]:
    allocations: dict[str, StorageAllocation] = {}
    scalar_sizes = {item.name: item.size_bytes for item in profile.scalar_types}
    address_spaces = {item.name: item for item in profile.address_spaces}
    kind_bytes: Counter[tuple[int, str]] = Counter()
    descriptor_counts: Counter[int] = Counter()
    descriptor_bytes: Counter[int] = Counter()
    allocation_high_water: Counter[tuple[int, str]] = Counter()
    by_region: dict[tuple[int, str], list[StorageAllocation]] = defaultdict(list)
    for allocation in device.storage_allocations:
        if allocation.storage_id in allocations:
            _fail(f'duplicate storage ID {allocation.storage_id!r}')
        allocations[allocation.storage_id] = allocation
        try:
            profile.mesh.require_pe(allocation.pe)
        except ValueError as error:
            _fail(f'storage allocation uses an invalid PE: {error}')
        if allocation.kind not in profile.permitted_storage_kinds:
            _fail(f'storage kind {allocation.kind!r} is not profile-owned')
        if allocation.scalar_type not in scalar_sizes:
            _fail(f'unknown scalar type {allocation.scalar_type!r}')
        try:
            address_space = address_spaces[allocation.address_space]
        except KeyError:
            _fail(
                f'storage {allocation.storage_id!r} uses an unknown '
                'physical address space'
            )
        expected_size = _checked_product(
            allocation.element_count,
            scalar_sizes[allocation.scalar_type],
            f'storage {allocation.storage_id} byte size',
        )
        if allocation.size_bytes != expected_size:
            _fail(f'storage {allocation.storage_id!r} has inconsistent size')
        if (
            allocation.alignment_bytes < profile.minimum_alignment_bytes
            or allocation.alignment_bytes & (allocation.alignment_bytes - 1)
        ):
            _fail(f'storage {allocation.storage_id!r} has invalid alignment')
        if allocation.byte_offset % allocation.alignment_bytes:
            _fail(f'storage {allocation.storage_id!r} is misaligned')
        if allocation.descriptor_offset is not None:
            if allocation.descriptor_offset % allocation.alignment_bytes:
                _fail(f'storage {allocation.storage_id!r} descriptor is misaligned')
            descriptor_end = _checked_add(
                allocation.descriptor_offset,
                allocation.size_bytes,
                f'storage {allocation.storage_id} descriptor end',
            )
            if descriptor_end > profile.max_descriptor_bytes_per_pe:
                _fail(f'storage {allocation.storage_id!r} descriptor is out of range')
        end = _checked_add(
            allocation.byte_offset,
            allocation.size_bytes,
            f'storage {allocation.storage_id} end address',
        )
        if end > address_space.capacity_bytes:
            _fail(f'storage {allocation.storage_id!r} exceeds its address space')
        if end > profile.total_local_memory_bytes:
            _fail(f'storage {allocation.storage_id!r} exceeds local memory')
        value_kind = allocation.kind in {
            'resident_value',
            'terminal_slot',
            'transit_slot',
        }
        if value_kind != (allocation.value_id is not None):
            _fail(
                f'storage {allocation.storage_id!r} has invalid value binding'
            )
        if allocation.value_id is not None:
            if allocation.value_id >= len(logical.workload.demands):
                _fail(f'storage {allocation.storage_id!r} names unknown value')
        if (allocation.kind == 'descriptor') != (
            allocation.descriptor_count is not None
        ):
            _fail(
                f'storage {allocation.storage_id!r} has invalid descriptor count'
            )
        kind_bytes[(allocation.pe, allocation.kind)] += allocation.size_bytes
        footprint_key = (allocation.pe, address_space.alias_class)
        allocation_high_water[footprint_key] = max(
            allocation_high_water[footprint_key],
            end,
        )
        by_region[(allocation.pe, address_space.alias_class)].append(allocation)
        if allocation.kind == 'descriptor':
            assert allocation.descriptor_count is not None
            descriptor_counts[allocation.pe] += allocation.descriptor_count
            descriptor_bytes[allocation.pe] += allocation.size_bytes

    limits = {
        'pack_buffer': profile.max_pack_buffer_bytes,
        'receive_buffer': profile.max_receive_buffer_bytes,
        'terminal_slot': profile.max_terminal_slot_bytes,
        'transit_slot': profile.max_transit_buffer_bytes,
    }
    for (pe, kind), count in kind_bytes.items():
        if kind in limits and count > limits[kind]:
            _fail(f'PE {pe} {kind} bytes exceed the profile limit')
    for pe, count in descriptor_counts.items():
        if count > profile.max_descriptors_per_pe:
            _fail(f'PE {pe} descriptor count exceeds the profile limit')
    for pe, count in descriptor_bytes.items():
        if count > profile.max_descriptor_bytes_per_pe:
            _fail(f'PE {pe} descriptor bytes exceed the profile limit')

    for region, items in by_region.items():
        for index, first in enumerate(items):
            first_end = first.byte_offset + first.size_bytes
            for second in items[index + 1 :]:
                if second.byte_offset >= first_end:
                    continue
                second_end = second.byte_offset + second.size_bytes
                byte_overlap = (
                    first.byte_offset < second_end
                    and second.byte_offset < first_end
                )
                life_overlap = (
                    first.lifetime_start_step <= second.lifetime_end_step
                    and second.lifetime_start_step <= first.lifetime_end_step
                )
                if byte_overlap and life_overlap:
                    _fail(
                        f'storage allocations overlap in region {region}: '
                        f'{first.storage_id!r}, {second.storage_id!r}'
                    )

    receipts = {item.pe: item for item in image.memory_receipts}
    expected_pes = set(range(profile.mesh.pe_count))
    if set(receipts) != expected_pes:
        _fail('compiler memory receipts must cover every profile PE exactly')
    required_margin = (
        profile.total_local_memory_bytes * profile.memory_safety_margin_percent
        + 99
    ) // 100
    allocation_footprint_bytes: Counter[int] = Counter()
    for (pe, _), high_water in allocation_high_water.items():
        allocation_footprint_bytes[pe] += high_water
    for pe, receipt in receipts.items():
        components = (
            receipt.code_bytes
            + receipt.static_data_bytes
            + receipt.stack_bytes
            + receipt.descriptor_bytes
            + receipt.remaining_bytes
        )
        if receipt.total_bytes != profile.total_local_memory_bytes:
            _fail(f'PE {pe} compiler memory total differs from the profile')
        if components != receipt.total_bytes:
            _fail(f'PE {pe} compiler memory receipt does not balance')
        if allocation_footprint_bytes[pe] > receipt.static_data_bytes:
            _fail(f'PE {pe} allocations exceed compiler-reported static data')
        if descriptor_bytes[pe] > receipt.descriptor_bytes:
            _fail(f'PE {pe} descriptors exceed the compiler receipt')
        if receipt.remaining_bytes < required_margin:
            _fail(f'PE {pe} violates the required 30 percent memory margin')
    return allocations


def _range_fits(
    allocation: StorageAllocation,
    word_offset: int,
    word_count: int,
    scalar_bytes: int,
    context: str,
) -> None:
    end_words = _checked_add(word_offset, word_count, f'{context} word range')
    end_bytes = _checked_product(end_words, scalar_bytes, f'{context} byte range')
    if end_bytes > allocation.size_bytes:
        _fail(f'{context} exceeds storage {allocation.storage_id!r}')


def _verify_terminal_slots(
    device: DeviceSchedule,
    logical: ScheduleIR,
    profile: DeviceProgramProfile,
    allocations: dict[str, StorageAllocation],
) -> dict[tuple[int, int], object]:
    expected = {
        (demand.value_id, pe)
        for demand in logical.workload.demands
        for pe in demand.terminal_pes
    }
    observed: dict[tuple[int, int], object] = {}
    local_slots: set[tuple[int, int]] = set()
    scalar_sizes = {item.name: item.size_bytes for item in profile.scalar_types}
    for slot in device.terminal_slots:
        key = (slot.value_id, slot.terminal_pe)
        if key in observed:
            _fail(f'duplicate terminal slot for {key}')
        if (slot.terminal_pe, slot.local_slot) in local_slots:
            _fail('terminal local_slot is reused on one PE')
        local_slots.add((slot.terminal_pe, slot.local_slot))
        if slot.value_id >= len(logical.workload.demands):
            _fail('terminal slot names an unknown value')
        demand = logical.workload.demands[slot.value_id]
        if slot.terminal_pe not in demand.terminal_pes:
            _fail('terminal slot is not an abstract demand')
        if slot.word_count != demand.payload_words:
            _fail('terminal slot word count differs from its demand')
        try:
            allocation = allocations[slot.storage_id]
        except KeyError:
            _fail('terminal slot references unknown storage')
        permitted_kind = (
            allocation.kind == 'terminal_slot'
            or (
                slot.terminal_pe == demand.source_pe
                and allocation.kind == 'resident_value'
            )
        )
        if (
            allocation.pe != slot.terminal_pe
            or not permitted_kind
            or allocation.value_id != slot.value_id
        ):
            _fail('terminal slot storage binding is invalid')
        _range_fits(
            allocation,
            slot.word_offset,
            slot.word_count,
            scalar_sizes[allocation.scalar_type],
            'terminal slot',
        )
        observed[key] = slot
    if set(observed) != expected:
        _fail('terminal-slot map differs from the exact abstract demands')
    return observed


def _require_resource(
    mapping: dict[int, object],
    resource_id: int,
    *,
    role: str,
    context: str,
) -> object:
    try:
        resource = mapping[resource_id]
    except KeyError:
        _fail(f'{context} references unknown resource {resource_id}')
    if getattr(resource, 'role', None) != role:
        _fail(f'{context} resource {resource_id} has the wrong role')
    return resource


def _require_dsr(
    mapping: dict[int, DsrResource],
    resource_id: int,
    role: str,
) -> DsrResource:
    try:
        resource = mapping[resource_id]
    except KeyError:
        _fail(f'operation references unknown DSR {resource_id}')
    if role not in resource.roles:
        _fail(f'DSR {resource_id} is not authorized for {role}')
    return resource


def _verify_operation(
    operation: DeviceTransferOperation,
    logical: ScheduleIR,
    abstract_profile: AbstractProfile,
    profile: DeviceProgramProfile,
    allocations: dict[str, StorageAllocation],
    terminal_slots: dict[tuple[int, int], object],
    prior_destinations: dict[
        tuple[int, int, str, int, int, str], int
    ],
    descriptor_uses: Counter[str],
) -> None:
    batch = logical.batches[operation.abstract_batch_index]
    exact = (
        operation.epoch,
        operation.slot,
        operation.sender_pe,
        operation.receiver_pe,
    )
    if exact != (batch.epoch, batch.slot, batch.sender_pe, batch.receiver_pe):
        _fail('device operation differs from its canonical v1 batch')
    expected_direction = _direction(
        logical, operation.sender_pe, operation.receiver_pe
    )
    if operation.direction != expected_direction:
        _fail('operation direction differs from its adjacent v1 edge')
    value_ids = tuple(lane.value_id for lane in operation.pack_lanes)
    if value_ids != batch.value_ids:
        _fail('operation lane value order differs from its v1 batch')
    expected_words = sum(
        logical.workload.demands[value_id].payload_words
        for value_id in batch.value_ids
    )
    if operation.payload_words != expected_words:
        _fail('operation payload words differ from its v1 batch')
    lengths = (
        operation.installed_send_words,
        operation.installed_receive_words,
        operation.installed_unpack_words,
    )
    if any(length != expected_words for length in lengths):
        _fail('installed DSD lengths differ from the packed payload')
    if expected_words > profile.max_payload_words:
        _fail('operation payload exceeds the profile limit')
    if expected_words > profile.max_dynamic_dsd_words:
        _fail('operation dynamic DSD length exceeds the profile limit')

    step_width = abstract_profile.slots_per_epoch
    operation_step = operation.epoch * step_width + operation.slot
    scalar_sizes = {item.name: item.size_bytes for item in profile.scalar_types}
    lane_offset = 0
    tree = logical.trees
    for lane in operation.pack_lanes:
        demand = logical.workload.demands[lane.value_id]
        if lane.batch_word_offset != lane_offset:
            _fail('pack lanes do not partition the payload without gaps')
        if lane.word_count != demand.payload_words:
            _fail('pack lane word count differs from its demand')
        lane_offset += lane.word_count
        try:
            source = allocations[lane.source_storage_id]
            destination = allocations[lane.destination_storage_id]
        except KeyError:
            _fail('pack lane references unknown storage')
        if (
            source.pe != operation.sender_pe
            or source.value_id != lane.value_id
            or source.kind
            not in {'resident_value', 'terminal_slot', 'transit_slot'}
            or source.scalar_type != profile.fabric_scalar_type
        ):
            _fail('pack lane source is not value-resident on its sender')
        if (
            destination.pe != operation.receiver_pe
            or destination.value_id != lane.value_id
            or destination.scalar_type != profile.fabric_scalar_type
        ):
            _fail('pack lane destination value or PE binding is invalid')
        _range_fits(
            source,
            lane.source_word_offset,
            lane.word_count,
            scalar_sizes[source.scalar_type],
            'pack lane source',
        )
        _range_fits(
            destination,
            lane.destination_word_offset,
            lane.word_count,
            scalar_sizes[destination.scalar_type],
            'pack lane destination',
        )
        for item, context in ((source, 'source'), (destination, 'destination')):
            if not (
                item.lifetime_start_step <= operation_step
                <= item.lifetime_end_step
            ):
                _fail(f'pack lane {context} storage is outside its lifetime')

        edges = tree[lane.value_id].edges
        receiver_is_terminal = operation.receiver_pe in demand.terminal_pes
        receiver_is_transit = any(
            sender == operation.receiver_pe for sender, _ in edges
        )
        if receiver_is_terminal and receiver_is_transit:
            expected_kind = 'terminal_and_transit'
            expected_storage_kind = 'terminal_slot'
        elif receiver_is_terminal:
            expected_kind = 'terminal'
            expected_storage_kind = 'terminal_slot'
        elif receiver_is_transit:
            expected_kind = 'transit'
            expected_storage_kind = 'transit_slot'
        else:
            _fail('lane receiver is neither terminal nor transit in its tree')
        if (
            lane.destination_kind != expected_kind
            or destination.kind != expected_storage_kind
        ):
            _fail('pack lane destination role differs from its verified tree')
        if receiver_is_terminal:
            slot = terminal_slots[(lane.value_id, operation.receiver_pe)]
            if (
                slot.storage_id != lane.destination_storage_id
                or slot.word_offset != lane.destination_word_offset
            ):
                _fail('terminal lane differs from the terminal-slot map')

        if operation.sender_pe == demand.source_pe:
            source_slot = terminal_slots[
                (lane.value_id, demand.source_pe)
            ]
            if (
                source.kind != 'resident_value'
                or source_slot.storage_id != source.storage_id
                or source_slot.word_offset != lane.source_word_offset
                or source_slot.word_count != lane.word_count
            ):
                _fail(
                    'root transmission differs from its source terminal '
                    'resident storage range'
                )
        else:
            key = (
                lane.value_id,
                operation.sender_pe,
                source.storage_id,
                lane.source_word_offset,
                lane.word_count,
                source.scalar_type,
            )
            received_epoch = prior_destinations.get(key)
            if received_epoch is None:
                _fail('non-root transmission has no prior deposited value')
            if received_epoch >= operation.epoch:
                _fail('value is forwarded without strict epoch separation')

    if lane_offset != operation.payload_words:
        _fail('pack lanes do not cover the complete payload')

    for storage_id, pe, kind, byte_limit, context in (
        (
            operation.send_buffer_storage_id,
            operation.sender_pe,
            'pack_buffer',
            profile.max_pack_buffer_bytes,
            'send buffer',
        ),
        (
            operation.receive_buffer_storage_id,
            operation.receiver_pe,
            'receive_buffer',
            profile.max_receive_buffer_bytes,
            'receive buffer',
        ),
    ):
        try:
            allocation = allocations[storage_id]
        except KeyError:
            _fail(f'{context} references unknown storage')
        required_bytes = _checked_product(
            operation.payload_words,
            scalar_sizes[profile.fabric_scalar_type],
            f'{context} payload bytes',
        )
        if (
            allocation.pe != pe
            or allocation.kind != kind
            or allocation.scalar_type != profile.fabric_scalar_type
            or allocation.size_bytes < required_bytes
            or allocation.size_bytes > byte_limit
        ):
            _fail(f'{context} allocation is invalid or undersized')
        if not (
            allocation.lifetime_start_step <= operation_step
            <= allocation.lifetime_end_step
        ):
            _fail(f'{context} is outside its declared lifetime')
    try:
        descriptor = allocations[operation.descriptor_storage_id]
    except KeyError:
        _fail('operation descriptor references unknown storage')
    if descriptor.pe != operation.sender_pe or descriptor.kind != 'descriptor':
        _fail('operation descriptor storage binding is invalid')
    if not (
        descriptor.lifetime_start_step <= operation_step
        <= descriptor.lifetime_end_step
    ):
        _fail('operation descriptor is outside its declared lifetime')
    descriptor_uses[descriptor.storage_id] += 1

    expected_dependencies = tuple(
        sorted(
            (
                f'receive:{operation.pending_receive_token}',
                f'send:{operation.operation_id}',
            )
        )
    )
    if operation.completion_dependencies != expected_dependencies:
        _fail('stage barrier omits a required send or receive completion')


def _verify_resources_and_capacities(
    device: DeviceSchedule,
    profile: DeviceProgramProfile,
) -> int:
    routes = {
        (
            item.direction,
            item.color_id,
            item.sender_output_queue,
            item.receiver_input_queue,
        ): item
        for item in profile.route_bindings
    }
    queues = {item.queue_id: item for item in profile.queues}
    tasks = {item.task_id: item for item in profile.tasks}
    dsrs = {item.dsr_id: item for item in profile.dsrs}
    uts = {item.ut_id: item for item in profile.microthreads}
    usage: Counter[tuple[tuple[int, int], int, str, int]] = Counter()
    pending: Counter[tuple[tuple[int, int], int]] = Counter()
    tokens: set[str] = set()
    active_buffers: set[tuple[tuple[int, int], int, str, str]] = set()
    for operation in device.operations:
        step = (operation.epoch, operation.slot)
        for pe, kind, storage_id in (
            (
                operation.sender_pe,
                'pack',
                operation.send_buffer_storage_id,
            ),
            (
                operation.receiver_pe,
                'receive',
                operation.receive_buffer_storage_id,
            ),
        ):
            buffer_key = (step, pe, kind, storage_id)
            if buffer_key in active_buffers:
                _fail(
                    f'step {step} reuses {kind} buffer {storage_id!r} '
                    f'on PE {pe}'
                )
            active_buffers.add(buffer_key)
        route_key = (
            operation.direction,
            operation.color_id,
            operation.sender_output_queue,
            operation.receiver_input_queue,
        )
        if route_key not in routes:
            _fail('operation route/color/queue tuple is not profile-owned')
        send_queue = _require_resource(
            queues,
            operation.sender_output_queue,
            role='send',
            context='sender queue',
        )
        receive_queue = _require_resource(
            queues,
            operation.receiver_input_queue,
            role='receive',
            context='receiver queue',
        )
        if (
            send_queue.direction != operation.direction
            or receive_queue.direction != _opposite(operation.direction)
            or send_queue.color_id != operation.color_id
            or receive_queue.color_id != operation.color_id
        ):
            _fail('queue direction or color binding is incompatible')
        send_task = _require_resource(
            tasks, operation.send_task_id, role='send', context='send task'
        )
        receive_task = _require_resource(
            tasks,
            operation.receive_task_id,
            role='receive',
            context='receive task',
        )
        stage_task = _require_resource(
            tasks, operation.stage_task_id, role='stage', context='stage task'
        )
        if {
            operation.send_task_id,
            operation.receive_task_id,
            operation.stage_task_id,
        } & set(profile.reserved_task_ids):
            _fail('operation uses a reserved task ID')

        dsr_roles = (
            (
                operation.send_dest_dsr_id,
                'send_destination',
                operation.sender_pe,
            ),
            (operation.send_source_dsr_id, 'send_source', operation.sender_pe),
            (
                operation.receive_dest_dsr_id,
                'receive_destination',
                operation.receiver_pe,
            ),
            (
                operation.receive_source_dsr_id,
                'receive_source',
                operation.receiver_pe,
            ),
        )
        per_operation_dsr: dict[tuple[int, int], list[str]] = defaultdict(list)
        for dsr_id, role, pe in dsr_roles:
            resource = _require_dsr(dsrs, dsr_id, role)
            per_operation_dsr[(pe, dsr_id)].append(role)
            usage[(step, pe, 'dsr', dsr_id)] += 0
            if len(per_operation_dsr[(pe, dsr_id)]) > 1:
                if not resource.allow_same_operation_alias:
                    _fail('operation aliases DSR roles without permission')
        for pe, dsr_id in per_operation_dsr:
            usage[(step, pe, 'dsr', dsr_id)] += 1

        try:
            ut = uts[operation.send_ut_id]
        except KeyError:
            _fail('operation references unknown send microthread')
        if ut.permitted_operation != 'send':
            _fail('microthread is not authorized for send')

        usage[(step, operation.sender_pe, 'route', operation.color_id)] += 1
        usage[
            (step, operation.receiver_pe, 'route', operation.color_id)
        ] += 1
        usage[
            (step, operation.sender_pe, 'queue', send_queue.queue_id)
        ] += 1
        usage[
            (step, operation.receiver_pe, 'queue', receive_queue.queue_id)
        ] += 1
        usage[(step, operation.sender_pe, 'task', send_task.task_id)] += 1
        usage[
            (step, operation.receiver_pe, 'task', receive_task.task_id)
        ] += 1
        usage[(step, operation.receiver_pe, 'task', stage_task.task_id)] += 1
        usage[(step, operation.sender_pe, 'ut', ut.ut_id)] += 1
        if operation.pending_receive_token in tokens:
            _fail('pending receive token is reused')
        tokens.add(operation.pending_receive_token)
        pending[(step, operation.receiver_pe)] += 1

    capacities: dict[tuple[str, int], int] = {}
    for item in profile.route_bindings:
        key = ('route', item.color_id)
        capacities[key] = min(
            capacities.get(key, item.capacity), item.capacity
        )
    for item in profile.queues:
        capacities[('queue', item.queue_id)] = item.capacity
    for item in profile.tasks:
        capacities[('task', item.task_id)] = item.capacity
    for item in profile.dsrs:
        capacities[('dsr', item.dsr_id)] = item.capacity
    for item in profile.microthreads:
        capacities[('ut', item.ut_id)] = item.capacity
    for (_, pe, kind, resource_id), count in usage.items():
        capacity = capacities[(kind, resource_id)]
        if count > capacity:
            _fail(
                f'PE {pe} {kind} {resource_id} use {count} exceeds '
                f'capacity {capacity}'
            )
    maximum_pending = max(pending.values(), default=0)
    if maximum_pending > profile.max_pending_receives:
        _fail('pending receive count exceeds the profile limit')
    return maximum_pending


def verify_device_schedule(
    device: DeviceSchedule,
    *,
    logical_schedule: ScheduleIR,
    abstract_profile: AbstractProfile,
    device_profile: DeviceProgramProfile,
    image_contract: CompiledImageContract,
    allow_synthetic_test_fixture: bool = False,
) -> DeviceVerificationReport:
    '''Verify static v1-to-v2 lowering and compiler-image constraints.

    The opt-in synthetic mode is solely for deterministic unit fixtures.  Its
    report is never eligible for simulator launch and never verifies an image
    binding.
    '''

    verify_abstract_resources(logical_schedule, profile=abstract_profile)
    logical_digest, profile_digest, image_digest, device_digest = _verify_hashes(
        device, logical_schedule, device_profile, image_contract
    )
    compiler_receipt = _verify_image_contract(
        image_contract,
        device_profile,
        allow_synthetic_test_fixture=allow_synthetic_test_fixture,
    )

    operation_ids = tuple(operation.operation_id for operation in device.operations)
    if device.envelope_operation_ids != tuple(sorted(operation_ids)):
        _fail('compile-time envelope differs from the operation ledger')
    if not set(device.active_operation_ids) <= set(device.envelope_operation_ids):
        _fail('runtime active set is not a subset of the compiled envelope')
    if device.active_operation_ids != tuple(sorted(operation_ids)):
        _fail('active set does not execute the complete referenced v1 schedule')
    if len(device.operations) != len(logical_schedule.batches):
        _fail('device operation count differs from canonical v1 batch count')

    allocations = _verify_storage(
        device, logical_schedule, device_profile, image_contract
    )
    terminal_slots = _verify_terminal_slots(
        device, logical_schedule, device_profile, allocations
    )
    descriptor_uses: Counter[str] = Counter()
    prior_destinations: dict[
        tuple[int, int, str, int, int, str], int
    ] = {}
    for operation in device.operations:
        _verify_operation(
            operation,
            logical_schedule,
            abstract_profile,
            device_profile,
            allocations,
            terminal_slots,
            prior_destinations,
            descriptor_uses,
        )
        for lane in operation.pack_lanes:
            key = (
                lane.value_id,
                operation.receiver_pe,
                lane.destination_storage_id,
                lane.destination_word_offset,
                lane.word_count,
                allocations[lane.destination_storage_id].scalar_type,
            )
            if key in prior_destinations:
                _fail('one destination storage is deposited more than once')
            prior_destinations[key] = operation.epoch
    for storage_id, count in descriptor_uses.items():
        descriptor_count = allocations[storage_id].descriptor_count
        if descriptor_count is None or count > descriptor_count:
            _fail('operation count exceeds its descriptor table allocation')
    maximum_pending = _verify_resources_and_capacities(device, device_profile)

    minimum_remaining = min(
        receipt.remaining_bytes for receipt in image_contract.memory_receipts
    )
    image_binding = compiler_receipt
    return DeviceVerificationReport(
        device_schedule_sha256=device_digest,
        logical_schedule_sha256=logical_digest,
        device_profile_sha256=profile_digest,
        image_contract_sha256=image_digest,
        scope=(
            'wse-device-static-v2'
            if compiler_receipt
            else 'wse-device-structure-v2-synthetic-test-fixture'
        ),
        compiler_receipt_verified=compiler_receipt,
        image_binding_verified=image_binding,
        simulator_launch_eligible=image_binding,
        operation_count=len(device.operations),
        storage_allocation_count=len(device.storage_allocations),
        terminal_slot_count=len(device.terminal_slots),
        maximum_payload_words=max(
            (operation.payload_words for operation in device.operations),
            default=0,
        ),
        maximum_pending_receives=maximum_pending,
        minimum_remaining_memory_bytes=minimum_remaining,
        memory_safety_margin_percent=device_profile.memory_safety_margin_percent,
    )
