'''Deterministic structural lowering from schedule IR v1 to device IR v2.

This module is deliberately narrower than a CSL backend.  It materializes the
storage, lane, operation, and resource ledgers that a future backend must emit,
but it does not generate CSL, authenticate compiler artifacts, or represent a
Fabric Simulator execution.

The first lowering policy is uniform by direction.  That is sufficient for the
small line and branch conformance fixtures.  It intentionally cannot certify
the coordinate-parity routes used by the hand-written CHO105 kernel; those
require the PE-scoped route model described in the backend design document.
'''

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .device_codec import (
    device_profile_sha256,
    image_contract_sha256,
    operation_set_sha256,
)
from .device_ir import (
    CompiledImageContract,
    DeviceProgramProfile,
    DeviceSchedule,
    DeviceTransferOperation,
    NamedDigest,
    PackLane,
    RouteBinding,
    StorageAllocation,
    TerminalSlot,
)
from .ir import (
    AbstractProfile,
    MeshSpec,
    ScheduleIR,
    schedule_sha256,
    workload_sha256,
)
from .verify import verify_schedule


STRUCTURAL_LOWERING_SCOPE = 'wse-device-structure-v2-uniform-route'
STRUCTURAL_LOWERING_NONCLAIMS = (
    'no CSL source or executable is generated',
    'no compiler-origin or compiled-image binding is established',
    'no Fabric Simulator execution or cycle count is represented',
    'no physical WSE-3 timing, power, or performance is established',
)


class DeviceLoweringError(ValueError):
    '''Raised when the narrow structural lowering contract is not satisfied.'''


def _nonempty(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise DeviceLoweringError(f'{name} must be a nonempty string')


def _positive(name: str, value: object) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value <= 0
    ):
        raise DeviceLoweringError(f'{name} must be a positive integer')


@dataclass(frozen=True, slots=True)
class UniformDeviceLoweringPlan:
    '''One explicit resource assignment for every used compass direction.

    This is a conformance-fixture policy, not the production WSE routing model.
    Each used direction must have exactly one selected route binding.
    '''

    backend_algorithm: str
    descriptor_layout_version: str
    envelope_policy_id: str
    active_set_policy_id: str
    address_space: str
    descriptor_scalar_type: str
    descriptor_record_bytes: int
    alignment_bytes: int
    routes: tuple[RouteBinding, ...]
    send_task_id: int
    receive_task_id: int
    stage_task_id: int
    send_dest_dsr_id: int
    send_source_dsr_id: int
    receive_dest_dsr_id: int
    receive_source_dsr_id: int
    send_ut_id: int

    def __post_init__(self) -> None:
        for name in (
            'backend_algorithm',
            'descriptor_layout_version',
            'envelope_policy_id',
            'active_set_policy_id',
            'address_space',
            'descriptor_scalar_type',
        ):
            _nonempty(name, getattr(self, name))
        _positive('descriptor_record_bytes', self.descriptor_record_bytes)
        _positive('alignment_bytes', self.alignment_bytes)
        if self.alignment_bytes & (self.alignment_bytes - 1):
            raise DeviceLoweringError('alignment_bytes must be a power of two')
        if not isinstance(self.routes, tuple) or not self.routes:
            raise DeviceLoweringError('routes must be a nonempty tuple')
        if not all(isinstance(item, RouteBinding) for item in self.routes):
            raise DeviceLoweringError('routes must contain RouteBinding objects')
        expected = tuple(sorted(self.routes, key=lambda item: item.direction))
        if self.routes != expected:
            raise DeviceLoweringError('routes must be in direction order')
        directions = tuple(item.direction for item in self.routes)
        if len(directions) != len(set(directions)):
            raise DeviceLoweringError(
                'uniform lowering permits one route per direction'
            )
        for name in (
            'send_task_id',
            'receive_task_id',
            'stage_task_id',
            'send_dest_dsr_id',
            'send_source_dsr_id',
            'receive_dest_dsr_id',
            'receive_source_dsr_id',
            'send_ut_id',
        ):
            value = getattr(self, name)
            if (
                not isinstance(value, int)
                or isinstance(value, bool)
                or value < 0
            ):
                raise DeviceLoweringError(
                    f'{name} must be a nonnegative integer'
                )


def _direction(mesh: MeshSpec, sender: int, receiver: int) -> str:
    sender_x, sender_y = mesh.coordinates(sender)
    receiver_x, receiver_y = mesh.coordinates(receiver)
    delta = (receiver_x - sender_x, receiver_y - sender_y)
    try:
        return {
            (1, 0): 'east',
            (-1, 0): 'west',
            (0, 1): 'south',
            (0, -1): 'north',
        }[delta]
    except KeyError as error:
        raise DeviceLoweringError(
            f'logical edge {(sender, receiver)} is not adjacent'
        ) from error


def _require_role(
    resources: dict[int, object],
    resource_id: int,
    *,
    role: str,
    context: str,
) -> None:
    try:
        resource = resources[resource_id]
    except KeyError as error:
        raise DeviceLoweringError(
            f'{context} references unknown resource {resource_id}'
        ) from error
    if getattr(resource, 'role', None) != role:
        raise DeviceLoweringError(f'{context} resource has the wrong role')


def _validate_plan(
    plan: UniformDeviceLoweringPlan,
    profile: DeviceProgramProfile,
    image: CompiledImageContract,
) -> tuple[dict[str, RouteBinding], dict[str, int]]:
    profile_digest = device_profile_sha256(profile)
    if image.profile_sha256 != profile_digest:
        raise DeviceLoweringError('image is bound to a different device profile')
    if image.architecture_id != profile.architecture_id:
        raise DeviceLoweringError('image architecture differs from the profile')
    if image.sdk_identity != profile.sdk_identity:
        raise DeviceLoweringError('image SDK identity differs from the profile')
    for name, actual, permitted in (
        ('routes', image.actual_route_bindings, profile.route_bindings),
        ('queues', image.actual_queues, profile.queues),
        ('tasks', image.actual_tasks, profile.tasks),
        ('DSRs', image.actual_dsrs, profile.dsrs),
        ('microthreads', image.actual_microthreads, profile.microthreads),
    ):
        if actual != permitted:
            raise DeviceLoweringError(
                f'image {name} ledger differs from the device profile'
            )

    profile_routes = set(profile.route_bindings)
    if any(route not in profile_routes for route in plan.routes):
        raise DeviceLoweringError('plan selects a route absent from the profile')
    routes = {item.direction: item for item in plan.routes}

    queue_ids = {item.queue_id for item in profile.queues}
    for route in plan.routes:
        if (
            route.sender_output_queue not in queue_ids
            or route.receiver_input_queue not in queue_ids
        ):
            raise DeviceLoweringError('plan route references an unknown queue')

    tasks = {item.task_id: item for item in profile.tasks}
    _require_role(
        tasks, plan.send_task_id, role='send', context='send task'
    )
    _require_role(
        tasks, plan.receive_task_id, role='receive', context='receive task'
    )
    _require_role(
        tasks, plan.stage_task_id, role='stage', context='stage task'
    )
    if {
        plan.send_task_id,
        plan.receive_task_id,
        plan.stage_task_id,
    } & set(profile.reserved_task_ids):
        raise DeviceLoweringError('plan selects a reserved task ID')

    dsrs = {item.dsr_id: item for item in profile.dsrs}
    for resource_id, role in (
        (plan.send_dest_dsr_id, 'send_destination'),
        (plan.send_source_dsr_id, 'send_source'),
        (plan.receive_dest_dsr_id, 'receive_destination'),
        (plan.receive_source_dsr_id, 'receive_source'),
    ):
        try:
            resource = dsrs[resource_id]
        except KeyError as error:
            raise DeviceLoweringError(
                f'plan references unknown DSR {resource_id}'
            ) from error
        if role not in resource.roles:
            raise DeviceLoweringError(
                f'DSR {resource_id} is not authorized for {role}'
            )

    microthreads = {item.ut_id: item for item in profile.microthreads}
    try:
        microthread = microthreads[plan.send_ut_id]
    except KeyError as error:
        raise DeviceLoweringError(
            f'plan references unknown microthread {plan.send_ut_id}'
        ) from error
    if microthread.permitted_operation != 'send':
        raise DeviceLoweringError('plan microthread is not authorized for send')

    scalar_sizes = {item.name: item.size_bytes for item in profile.scalar_types}
    if plan.descriptor_scalar_type not in scalar_sizes:
        raise DeviceLoweringError('descriptor scalar type is absent from profile')
    descriptor_scalar_bytes = scalar_sizes[plan.descriptor_scalar_type]
    if plan.descriptor_record_bytes % descriptor_scalar_bytes:
        raise DeviceLoweringError(
            'descriptor bytes must be divisible by descriptor scalar size'
        )
    if plan.alignment_bytes < profile.minimum_alignment_bytes:
        raise DeviceLoweringError('plan alignment is below the profile minimum')
    spaces = {item.name: item.capacity_bytes for item in profile.address_spaces}
    if plan.address_space not in spaces:
        raise DeviceLoweringError('plan address space is absent from profile')
    return routes, scalar_sizes


def lower_schedule_structure(
    logical_schedule: ScheduleIR,
    *,
    abstract_profile: AbstractProfile,
    device_profile: DeviceProgramProfile,
    image_contract: CompiledImageContract,
    plan: UniformDeviceLoweringPlan,
    provenance_digests: tuple[NamedDigest, ...],
) -> DeviceSchedule:
    '''Lower a verified v1 schedule into deterministic structural device IR.

    The returned object still requires independent ``verify_device_schedule``.
    With the current fail-closed image verifier, only explicit synthetic test
    fixtures can pass structural verification; no returned object is
    simulator-launch eligible.
    '''

    verify_schedule(logical_schedule, profile=abstract_profile)
    if logical_schedule.workload.mesh != device_profile.mesh:
        raise DeviceLoweringError(
            'logical schedule mesh differs from the device profile mesh'
        )
    routes, scalar_sizes = _validate_plan(
        plan, device_profile, image_contract
    )
    mesh = logical_schedule.workload.mesh
    fabric_type = device_profile.fabric_scalar_type
    fabric_scalar_bytes = scalar_sizes[fabric_type]
    descriptor_scalar_bytes = scalar_sizes[plan.descriptor_scalar_type]
    descriptor_elements = (
        plan.descriptor_record_bytes // descriptor_scalar_bytes
    )
    address_capacity = next(
        item.capacity_bytes
        for item in device_profile.address_spaces
        if item.name == plan.address_space
    )
    last_step = max(
        (
            batch.epoch * abstract_profile.slots_per_epoch + batch.slot
            for batch in logical_schedule.batches
        ),
        default=0,
    )
    offsets = [0 for _ in range(mesh.pe_count)]
    allocations: list[StorageAllocation] = []

    def allocate(
        *,
        storage_id: str,
        pe: int,
        kind: str,
        scalar_type: str,
        element_count: int,
        value_id: int | None = None,
        descriptor_count: int | None = None,
    ) -> str:
        scalar_bytes = scalar_sizes[scalar_type]
        size_bytes = element_count * scalar_bytes
        offset = (
            (offsets[pe] + plan.alignment_bytes - 1)
            // plan.alignment_bytes
            * plan.alignment_bytes
        )
        end = offset + size_bytes
        if end > address_capacity or end > device_profile.total_local_memory_bytes:
            raise DeviceLoweringError(
                f'structural allocations exceed local memory on PE {pe}'
            )
        offsets[pe] = end
        compiler_symbol = 'wq_' + storage_id.replace('-', '_')
        allocations.append(
            StorageAllocation(
                storage_id=storage_id,
                pe=pe,
                kind=kind,
                value_id=value_id,
                descriptor_count=descriptor_count,
                scalar_type=scalar_type,
                element_count=element_count,
                size_bytes=size_bytes,
                alignment_bytes=plan.alignment_bytes,
                address_space=plan.address_space,
                byte_offset=offset,
                lifetime_start_step=0,
                lifetime_end_step=last_step,
                compiler_symbol=compiler_symbol,
            )
        )
        return storage_id

    value_storage: dict[tuple[int, int], str] = {}
    terminal_slots: list[TerminalSlot] = []
    terminal_slot_counts: Counter[int] = Counter()
    for demand, tree in zip(
        logical_schedule.workload.demands,
        logical_schedule.trees,
        strict=True,
    ):
        nodes = {tree.root_pe}
        for sender, receiver in tree.edges:
            nodes.update((sender, receiver))
        for pe in sorted(nodes):
            if pe == demand.source_pe:
                kind = 'resident_value'
            elif pe in demand.terminal_pes:
                kind = 'terminal_slot'
            else:
                kind = 'transit_slot'
            storage_id = allocate(
                storage_id=f'value-v{demand.value_id:08d}-pe{pe:08d}',
                pe=pe,
                kind=kind,
                scalar_type=fabric_type,
                element_count=demand.payload_words,
                value_id=demand.value_id,
            )
            value_storage[(demand.value_id, pe)] = storage_id
            if pe in demand.terminal_pes:
                terminal_slots.append(
                    TerminalSlot(
                        value_id=demand.value_id,
                        terminal_pe=pe,
                        local_slot=terminal_slot_counts[pe],
                        word_offset=0,
                        word_count=demand.payload_words,
                        storage_id=storage_id,
                        consumer_id=f'consumer-pe{pe:08d}',
                    )
                )
                terminal_slot_counts[pe] += 1

    operations: list[DeviceTransferOperation] = []
    for index, batch in enumerate(logical_schedule.batches):
        operation_id = f'op-{index:08d}'
        payload_words = sum(
            logical_schedule.workload.demands[value_id].payload_words
            for value_id in batch.value_ids
        )
        if payload_words > device_profile.max_payload_words:
            raise DeviceLoweringError('batch payload exceeds the device profile')
        if payload_words > device_profile.max_dynamic_dsd_words:
            raise DeviceLoweringError(
                'batch payload exceeds the dynamic DSD limit'
            )
        payload_bytes = payload_words * fabric_scalar_bytes
        if payload_bytes > device_profile.max_pack_buffer_bytes:
            raise DeviceLoweringError('batch exceeds the pack-buffer limit')
        if payload_bytes > device_profile.max_receive_buffer_bytes:
            raise DeviceLoweringError('batch exceeds the receive-buffer limit')

        send_buffer = allocate(
            storage_id=f'pack-op{index:08d}',
            pe=batch.sender_pe,
            kind='pack_buffer',
            scalar_type=fabric_type,
            element_count=payload_words,
        )
        receive_buffer = allocate(
            storage_id=f'receive-op{index:08d}',
            pe=batch.receiver_pe,
            kind='receive_buffer',
            scalar_type=fabric_type,
            element_count=payload_words,
        )
        descriptor = allocate(
            storage_id=f'descriptor-op{index:08d}',
            pe=batch.sender_pe,
            kind='descriptor',
            scalar_type=plan.descriptor_scalar_type,
            element_count=descriptor_elements,
            descriptor_count=1,
        )

        lanes: list[PackLane] = []
        batch_word_offset = 0
        for value_id in batch.value_ids:
            demand = logical_schedule.workload.demands[value_id]
            tree = logical_schedule.trees[value_id]
            receiver_terminal = batch.receiver_pe in demand.terminal_pes
            receiver_transit = any(
                sender == batch.receiver_pe for sender, _ in tree.edges
            )
            if receiver_terminal and receiver_transit:
                destination_kind = 'terminal_and_transit'
            elif receiver_terminal:
                destination_kind = 'terminal'
            elif receiver_transit:
                destination_kind = 'transit'
            else:
                raise DeviceLoweringError(
                    'batch receiver is neither terminal nor transit'
                )
            lanes.append(
                PackLane(
                    value_id=value_id,
                    source_storage_id=value_storage[
                        (value_id, batch.sender_pe)
                    ],
                    source_word_offset=0,
                    batch_word_offset=batch_word_offset,
                    word_count=demand.payload_words,
                    destination_storage_id=value_storage[
                        (value_id, batch.receiver_pe)
                    ],
                    destination_word_offset=0,
                    destination_kind=destination_kind,
                )
            )
            batch_word_offset += demand.payload_words

        direction = _direction(mesh, batch.sender_pe, batch.receiver_pe)
        try:
            route = routes[direction]
        except KeyError as error:
            raise DeviceLoweringError(
                f'no uniform route binding for direction {direction}'
            ) from error
        pending_token = f'receive-{operation_id}'
        operations.append(
            DeviceTransferOperation(
                operation_id=operation_id,
                abstract_batch_index=index,
                epoch=batch.epoch,
                slot=batch.slot,
                sender_pe=batch.sender_pe,
                receiver_pe=batch.receiver_pe,
                direction=direction,
                payload_words=payload_words,
                installed_send_words=payload_words,
                installed_receive_words=payload_words,
                installed_unpack_words=payload_words,
                pack_lanes=tuple(lanes),
                color_id=route.color_id,
                sender_output_queue=route.sender_output_queue,
                receiver_input_queue=route.receiver_input_queue,
                send_task_id=plan.send_task_id,
                receive_task_id=plan.receive_task_id,
                stage_task_id=plan.stage_task_id,
                send_dest_dsr_id=plan.send_dest_dsr_id,
                send_source_dsr_id=plan.send_source_dsr_id,
                receive_dest_dsr_id=plan.receive_dest_dsr_id,
                receive_source_dsr_id=plan.receive_source_dsr_id,
                send_ut_id=plan.send_ut_id,
                send_buffer_storage_id=send_buffer,
                receive_buffer_storage_id=receive_buffer,
                descriptor_storage_id=descriptor,
                pending_receive_token=pending_token,
                completion_dependencies=tuple(
                    sorted(
                        (
                            f'receive:{pending_token}',
                            f'send:{operation_id}',
                        )
                    )
                ),
            )
        )

    operation_ids = tuple(
        sorted(operation.operation_id for operation in operations)
    )
    return DeviceSchedule(
        workload_sha256=workload_sha256(logical_schedule.workload),
        logical_schedule_sha256=schedule_sha256(logical_schedule),
        device_profile_sha256=device_profile_sha256(device_profile),
        image_contract_sha256=image_contract_sha256(image_contract),
        backend_algorithm=plan.backend_algorithm,
        descriptor_layout_version=plan.descriptor_layout_version,
        envelope_policy_id=plan.envelope_policy_id,
        active_set_policy_id=plan.active_set_policy_id,
        envelope_operation_ids=operation_ids,
        active_operation_ids=operation_ids,
        envelope_sha256=operation_set_sha256(
            plan.envelope_policy_id, operation_ids
        ),
        active_set_sha256=operation_set_sha256(
            plan.active_set_policy_id, operation_ids
        ),
        storage_allocations=tuple(
            sorted(
                allocations,
                key=lambda item: (item.pe, item.byte_offset, item.storage_id),
            )
        ),
        terminal_slots=tuple(
            sorted(
                terminal_slots,
                key=lambda item: (
                    item.value_id,
                    item.terminal_pe,
                    item.local_slot,
                ),
            )
        ),
        operations=tuple(operations),
        provenance_digests=provenance_digests,
    )
