'''Immutable host-side schemas for the WSE device schedule IR v2 draft.

These records describe static lowering and compiler-image evidence.  They do
not represent a Fabric Simulator execution receipt and cannot establish
physical WSE-3 performance.
'''

from __future__ import annotations

from dataclasses import dataclass

from .ir import MeshSpec


DEVICE_IR_VERSION = 2
DEVICE_PROFILE_SCHEMA = 'waferqeq.wse-device-program-profile'
IMAGE_CONTRACT_SCHEMA = 'waferqeq.wse-compiled-image-contract'
DEVICE_SCHEDULE_SCHEMA = 'waferqeq.wse-device-schedule'
DEVICE_EXECUTION_CONTRACT_SCHEMA = 'waferqeq.wse-device-execution-contract'
DEVICE_EXECUTION_CONTRACT_VERSION = 1
TEST_RECEIPT_KIND = 'synthetic-test-fixture'
COMPILER_RECEIPT_KIND = 'compiler'
MAX_DEVICE_INTEGER = (1 << 63) - 1

Direction = str


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _nonnegative(name: str, value: object) -> None:
    if not _is_int(value) or value < 0 or value > MAX_DEVICE_INTEGER:
        raise ValueError(f'{name} must be a bounded nonnegative integer')


def _positive(name: str, value: object) -> None:
    if not _is_int(value) or value <= 0 or value > MAX_DEVICE_INTEGER:
        raise ValueError(f'{name} must be a bounded positive integer')


def _text(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise ValueError(f'{name} must be a nonempty string')


def _sha256(name: str, value: object) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in '0123456789abcdef' for character in value)
    ):
        raise ValueError(f'{name} must be a lowercase SHA-256 digest')


def _tuple(name: str, value: object) -> None:
    if not isinstance(value, tuple):
        raise TypeError(f'{name} must be a tuple')


def _canonical(
    name: str,
    values: tuple[object, ...],
    *,
    key: object | None = None,
    allow_empty: bool = False,
) -> None:
    _tuple(name, values)
    if not allow_empty and not values:
        raise ValueError(f'{name} must be nonempty')
    sort_key = key if callable(key) else lambda item: item
    if values != tuple(sorted(values, key=sort_key)):
        raise ValueError(f'{name} must be in canonical order')
    if len(values) != len(set(values)):
        raise ValueError(f'{name} must contain unique entries')


def _unique_keys(name: str, values: tuple[object, ...], key: object) -> None:
    if not callable(key):
        raise TypeError('semantic key must be callable')
    observed = tuple(key(item) for item in values)
    if len(observed) != len(set(observed)):
        raise ValueError(f'{name} must have unique semantic keys')


@dataclass(frozen=True, slots=True)
class NamedDigest:
    name: str
    sha256: str

    def __post_init__(self) -> None:
        _text('digest name', self.name)
        _sha256(f'digest {self.name}', self.sha256)


@dataclass(frozen=True, slots=True)
class ScalarType:
    name: str
    size_bytes: int

    def __post_init__(self) -> None:
        _text('scalar type name', self.name)
        _positive('scalar type size_bytes', self.size_bytes)


@dataclass(frozen=True, slots=True)
class AddressSpaceResource:
    name: str
    alias_class: str
    capacity_bytes: int

    def __post_init__(self) -> None:
        _text('address-space name', self.name)
        _text('address-space alias_class', self.alias_class)
        _positive('address-space capacity_bytes', self.capacity_bytes)


@dataclass(frozen=True, slots=True)
class RouteBinding:
    direction: Direction
    color_id: int
    sender_output_queue: int
    receiver_input_queue: int
    capacity: int = 1

    def __post_init__(self) -> None:
        if self.direction not in {'east', 'north', 'south', 'west'}:
            raise ValueError('route direction is invalid')
        _nonnegative('route color_id', self.color_id)
        _nonnegative('route sender_output_queue', self.sender_output_queue)
        _nonnegative('route receiver_input_queue', self.receiver_input_queue)
        _positive('route capacity', self.capacity)


@dataclass(frozen=True, slots=True)
class QueueResource:
    queue_id: int
    owner: str
    role: str
    direction: str
    color_id: int
    capacity: int = 1

    def __post_init__(self) -> None:
        _nonnegative('queue_id', self.queue_id)
        _text('queue owner', self.owner)
        if self.role not in {'receive', 'send', 'sync'}:
            raise ValueError('queue role is invalid')
        if self.direction not in {'east', 'local', 'north', 'south', 'west'}:
            raise ValueError('queue direction is invalid')
        _nonnegative('queue color_id', self.color_id)
        _positive('queue capacity', self.capacity)


@dataclass(frozen=True, slots=True)
class TaskResource:
    task_id: int
    owner: str
    role: str
    capacity: int = 1

    def __post_init__(self) -> None:
        _nonnegative('task_id', self.task_id)
        _text('task owner', self.owner)
        if self.role not in {'receive', 'send', 'stage'}:
            raise ValueError('task role is invalid')
        _positive('task capacity', self.capacity)


@dataclass(frozen=True, slots=True)
class DsrResource:
    dsr_id: int
    owner: str
    roles: tuple[str, ...]
    capacity: int = 1
    allow_same_operation_alias: bool = False

    def __post_init__(self) -> None:
        _nonnegative('dsr_id', self.dsr_id)
        _text('DSR owner', self.owner)
        _canonical('DSR roles', self.roles)
        allowed = {
            'receive_destination',
            'receive_source',
            'send_destination',
            'send_source',
        }
        if not set(self.roles) <= allowed:
            raise ValueError('DSR role is invalid')
        _positive('DSR capacity', self.capacity)
        if not isinstance(self.allow_same_operation_alias, bool):
            raise TypeError('allow_same_operation_alias must be bool')


@dataclass(frozen=True, slots=True)
class MicrothreadResource:
    ut_id: int
    owner: str
    permitted_operation: str
    capacity: int = 1

    def __post_init__(self) -> None:
        _nonnegative('ut_id', self.ut_id)
        _text('microthread owner', self.owner)
        if self.permitted_operation != 'send':
            raise ValueError('only send microthreads are supported by v2')
        _positive('microthread capacity', self.capacity)


@dataclass(frozen=True, slots=True)
class DeviceProgramProfile:
    profile_id: str
    owner: str
    architecture_id: str
    sdk_identity: str
    mesh: MeshSpec
    scalar_types: tuple[ScalarType, ...]
    address_spaces: tuple[AddressSpaceResource, ...]
    fabric_scalar_type: str
    minimum_alignment_bytes: int
    route_bindings: tuple[RouteBinding, ...]
    queues: tuple[QueueResource, ...]
    tasks: tuple[TaskResource, ...]
    dsrs: tuple[DsrResource, ...]
    microthreads: tuple[MicrothreadResource, ...]
    reserved_task_ids: tuple[int, ...]
    permitted_storage_kinds: tuple[str, ...]
    permitted_entrypoints: tuple[str, ...]
    permitted_state_machines: tuple[str, ...]
    max_pending_receives: int
    max_payload_words: int
    max_dynamic_dsd_words: int
    max_pack_buffer_bytes: int
    max_receive_buffer_bytes: int
    max_transit_buffer_bytes: int
    max_terminal_slot_bytes: int
    max_descriptors_per_pe: int
    max_descriptor_bytes_per_pe: int
    total_local_memory_bytes: int
    memory_safety_margin_percent: int = 30
    version: int = DEVICE_IR_VERSION
    schema: str = DEVICE_PROFILE_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != DEVICE_PROFILE_SCHEMA or self.version != DEVICE_IR_VERSION:
            raise ValueError('unsupported device profile schema or version')
        for name, value in (
            ('profile_id', self.profile_id),
            ('owner', self.owner),
            ('architecture_id', self.architecture_id),
            ('sdk_identity', self.sdk_identity),
        ):
            _text(name, value)
        if not isinstance(self.mesh, MeshSpec):
            raise TypeError('mesh must be a MeshSpec')
        _canonical('scalar_types', self.scalar_types, key=lambda item: item.name)
        _unique_keys('scalar_types', self.scalar_types, lambda item: item.name)
        _canonical(
            'address_spaces', self.address_spaces, key=lambda item: item.name
        )
        _unique_keys(
            'address_spaces', self.address_spaces, lambda item: item.name
        )
        _text('fabric_scalar_type', self.fabric_scalar_type)
        if self.fabric_scalar_type not in {
            item.name for item in self.scalar_types
        }:
            raise ValueError('fabric_scalar_type is absent from scalar_types')
        _positive('minimum_alignment_bytes', self.minimum_alignment_bytes)
        if self.minimum_alignment_bytes & (self.minimum_alignment_bytes - 1):
            raise ValueError('minimum_alignment_bytes must be a power of two')
        _canonical(
            'route_bindings',
            self.route_bindings,
            key=lambda item: (
                item.direction,
                item.color_id,
                item.sender_output_queue,
                item.receiver_input_queue,
            ),
        )
        _unique_keys(
            'route_bindings',
            self.route_bindings,
            lambda item: (
                item.direction,
                item.color_id,
                item.sender_output_queue,
                item.receiver_input_queue,
            ),
        )
        _canonical('queues', self.queues, key=lambda item: item.queue_id)
        _canonical('tasks', self.tasks, key=lambda item: item.task_id)
        _canonical('dsrs', self.dsrs, key=lambda item: item.dsr_id)
        _canonical('microthreads', self.microthreads, key=lambda item: item.ut_id)
        _canonical('reserved_task_ids', self.reserved_task_ids, allow_empty=True)
        _canonical('permitted_storage_kinds', self.permitted_storage_kinds)
        _canonical('permitted_entrypoints', self.permitted_entrypoints)
        _canonical('permitted_state_machines', self.permitted_state_machines)
        required_kinds = {
            'descriptor',
            'pack_buffer',
            'receive_buffer',
            'resident_value',
            'status',
            'terminal_slot',
            'transit_slot',
        }
        if not required_kinds <= set(self.permitted_storage_kinds):
            raise ValueError('profile omits a required storage kind')
        for name in (
            'max_pending_receives',
            'max_payload_words',
            'max_dynamic_dsd_words',
            'max_pack_buffer_bytes',
            'max_receive_buffer_bytes',
            'max_transit_buffer_bytes',
            'max_terminal_slot_bytes',
            'max_descriptors_per_pe',
            'max_descriptor_bytes_per_pe',
            'total_local_memory_bytes',
        ):
            _positive(name, getattr(self, name))
        if self.memory_safety_margin_percent != 30:
            raise ValueError('IR v2 requires the initial 30 percent memory margin')
        ids = [item.queue_id for item in self.queues]
        if len(ids) != len(set(ids)):
            raise ValueError('queue IDs must be unique')
        ids = [item.task_id for item in self.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError('task IDs must be unique')
        ids = [item.dsr_id for item in self.dsrs]
        if len(ids) != len(set(ids)):
            raise ValueError('DSR IDs must be unique')
        ids = [item.ut_id for item in self.microthreads]
        if len(ids) != len(set(ids)):
            raise ValueError('microthread IDs must be unique')
        if set(item.task_id for item in self.tasks) & set(self.reserved_task_ids):
            raise ValueError('owned tasks collide with reserved task IDs')
        alias_capacities: dict[str, set[int]] = {}
        for item in self.address_spaces:
            alias_capacities.setdefault(item.alias_class, set()).add(
                item.capacity_bytes
            )
            if item.capacity_bytes > self.total_local_memory_bytes:
                raise ValueError('address space exceeds total local memory')
        if any(len(values) != 1 for values in alias_capacities.values()):
            raise ValueError('aliased address spaces must have equal capacity')


@dataclass(frozen=True, slots=True)
class CompileParameter:
    name: str
    value_type: str
    value: str

    def __post_init__(self) -> None:
        _text('compile parameter name', self.name)
        _text('compile parameter type', self.value_type)
        _text('compile parameter value', self.value)


@dataclass(frozen=True, slots=True)
class CompilerMemoryReceipt:
    pe: int
    code_bytes: int
    static_data_bytes: int
    stack_bytes: int
    descriptor_bytes: int
    remaining_bytes: int
    total_bytes: int

    def __post_init__(self) -> None:
        _nonnegative('memory receipt PE', self.pe)
        for name in (
            'code_bytes',
            'static_data_bytes',
            'stack_bytes',
            'descriptor_bytes',
            'remaining_bytes',
        ):
            _nonnegative(name, getattr(self, name))
        _positive('memory receipt total_bytes', self.total_bytes)


@dataclass(frozen=True, slots=True)
class CompiledImageContract:
    profile_sha256: str
    architecture_id: str
    sdk_identity: str
    compiler_version: str
    normalized_command: tuple[str, ...]
    normalized_options: tuple[str, ...]
    source_digests: tuple[NamedDigest, ...]
    import_digests: tuple[NamedDigest, ...]
    parameters: tuple[CompileParameter, ...]
    exports: tuple[str, ...]
    artifact_digests: tuple[NamedDigest, ...]
    complete_tree_sha256: str
    entrypoint_template: str
    state_machine_template: str
    actual_route_bindings: tuple[RouteBinding, ...]
    actual_queues: tuple[QueueResource, ...]
    actual_tasks: tuple[TaskResource, ...]
    actual_dsrs: tuple[DsrResource, ...]
    actual_microthreads: tuple[MicrothreadResource, ...]
    memory_receipts: tuple[CompilerMemoryReceipt, ...]
    receipt_kind: str
    compile_receipt_sha256: str | None
    version: int = DEVICE_IR_VERSION
    schema: str = IMAGE_CONTRACT_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != IMAGE_CONTRACT_SCHEMA or self.version != DEVICE_IR_VERSION:
            raise ValueError('unsupported image contract schema or version')
        _sha256('profile_sha256', self.profile_sha256)
        _sha256('complete_tree_sha256', self.complete_tree_sha256)
        for name, value in (
            ('architecture_id', self.architecture_id),
            ('sdk_identity', self.sdk_identity),
            ('compiler_version', self.compiler_version),
            ('entrypoint_template', self.entrypoint_template),
            ('state_machine_template', self.state_machine_template),
        ):
            _text(name, value)
        _tuple('normalized_command', self.normalized_command)
        if not self.normalized_command or not all(
            isinstance(item, str) and item for item in self.normalized_command
        ):
            raise ValueError('normalized_command must contain nonempty strings')
        _tuple('normalized_options', self.normalized_options)
        if not all(
            isinstance(item, str) and item for item in self.normalized_options
        ):
            raise ValueError('normalized_options must contain nonempty strings')
        _canonical(
            'source_digests', self.source_digests, key=lambda item: item.name
        )
        _unique_keys(
            'source_digests', self.source_digests, lambda item: item.name
        )
        _canonical(
            'import_digests',
            self.import_digests,
            key=lambda item: item.name,
            allow_empty=True,
        )
        _unique_keys(
            'import_digests', self.import_digests, lambda item: item.name
        )
        _canonical('parameters', self.parameters, key=lambda item: item.name)
        _unique_keys('parameters', self.parameters, lambda item: item.name)
        _canonical('exports', self.exports)
        _canonical(
            'artifact_digests', self.artifact_digests, key=lambda item: item.name
        )
        _unique_keys(
            'artifact_digests', self.artifact_digests, lambda item: item.name
        )
        _canonical(
            'actual_route_bindings',
            self.actual_route_bindings,
            key=lambda item: (
                item.direction,
                item.color_id,
                item.sender_output_queue,
                item.receiver_input_queue,
            ),
        )
        _canonical(
            'actual_queues', self.actual_queues, key=lambda item: item.queue_id
        )
        _canonical('actual_tasks', self.actual_tasks, key=lambda item: item.task_id)
        _canonical('actual_dsrs', self.actual_dsrs, key=lambda item: item.dsr_id)
        _canonical(
            'actual_microthreads',
            self.actual_microthreads,
            key=lambda item: item.ut_id,
        )
        _canonical(
            'memory_receipts',
            self.memory_receipts,
            key=lambda item: item.pe,
        )
        _unique_keys(
            'memory_receipts', self.memory_receipts, lambda item: item.pe
        )
        _unique_keys(
            'actual_route_bindings',
            self.actual_route_bindings,
            lambda item: (
                item.direction,
                item.color_id,
                item.sender_output_queue,
                item.receiver_input_queue,
            ),
        )
        _unique_keys(
            'actual_queues', self.actual_queues, lambda item: item.queue_id
        )
        _unique_keys(
            'actual_tasks', self.actual_tasks, lambda item: item.task_id
        )
        _unique_keys(
            'actual_dsrs', self.actual_dsrs, lambda item: item.dsr_id
        )
        _unique_keys(
            'actual_microthreads',
            self.actual_microthreads,
            lambda item: item.ut_id,
        )
        if self.receipt_kind not in {COMPILER_RECEIPT_KIND, TEST_RECEIPT_KIND}:
            raise ValueError('receipt_kind is invalid')
        if self.compile_receipt_sha256 is not None:
            _sha256('compile_receipt_sha256', self.compile_receipt_sha256)
        if self.receipt_kind == COMPILER_RECEIPT_KIND:
            if self.compile_receipt_sha256 is None:
                raise ValueError('compiler receipt digest is required')


@dataclass(frozen=True, slots=True)
class StorageAllocation:
    storage_id: str
    pe: int
    kind: str
    value_id: int | None
    descriptor_count: int | None
    scalar_type: str
    element_count: int
    size_bytes: int
    alignment_bytes: int
    address_space: str
    byte_offset: int
    lifetime_start_step: int
    lifetime_end_step: int
    compiler_symbol: str | None = None
    descriptor_offset: int | None = None

    def __post_init__(self) -> None:
        _text('storage_id', self.storage_id)
        _nonnegative('storage PE', self.pe)
        _text('storage kind', self.kind)
        if self.value_id is not None:
            _nonnegative('storage value_id', self.value_id)
        if self.descriptor_count is not None:
            _positive('storage descriptor_count', self.descriptor_count)
        _text('storage scalar_type', self.scalar_type)
        _positive('storage element_count', self.element_count)
        _positive('storage size_bytes', self.size_bytes)
        _positive('storage alignment_bytes', self.alignment_bytes)
        _text('storage address_space', self.address_space)
        _nonnegative('storage byte_offset', self.byte_offset)
        _nonnegative('storage lifetime_start_step', self.lifetime_start_step)
        _nonnegative('storage lifetime_end_step', self.lifetime_end_step)
        if self.lifetime_end_step < self.lifetime_start_step:
            raise ValueError('storage lifetime end precedes start')
        if (self.compiler_symbol is None) == (self.descriptor_offset is None):
            raise ValueError(
                'storage must name exactly one compiler symbol or descriptor offset'
            )
        if self.compiler_symbol is not None:
            _text('compiler_symbol', self.compiler_symbol)
        if self.descriptor_offset is not None:
            _nonnegative('descriptor_offset', self.descriptor_offset)


@dataclass(frozen=True, slots=True)
class TerminalSlot:
    value_id: int
    terminal_pe: int
    local_slot: int
    word_offset: int
    word_count: int
    storage_id: str
    consumer_id: str

    def __post_init__(self) -> None:
        for name in ('value_id', 'terminal_pe', 'local_slot', 'word_offset'):
            _nonnegative(name, getattr(self, name))
        _positive('terminal word_count', self.word_count)
        _text('terminal storage_id', self.storage_id)
        _text('terminal consumer_id', self.consumer_id)


@dataclass(frozen=True, slots=True)
class PackLane:
    value_id: int
    source_storage_id: str
    source_word_offset: int
    batch_word_offset: int
    word_count: int
    destination_storage_id: str
    destination_word_offset: int
    destination_kind: str

    def __post_init__(self) -> None:
        _nonnegative('lane value_id', self.value_id)
        _text('lane source_storage_id', self.source_storage_id)
        _nonnegative('lane source_word_offset', self.source_word_offset)
        _nonnegative('lane batch_word_offset', self.batch_word_offset)
        _positive('lane word_count', self.word_count)
        _text('lane destination_storage_id', self.destination_storage_id)
        _nonnegative('lane destination_word_offset', self.destination_word_offset)
        if self.destination_kind not in {
            'terminal',
            'terminal_and_transit',
            'transit',
        }:
            raise ValueError('lane destination_kind is invalid')


@dataclass(frozen=True, slots=True)
class DeviceTransferOperation:
    operation_id: str
    abstract_batch_index: int
    epoch: int
    slot: int
    sender_pe: int
    receiver_pe: int
    direction: Direction
    payload_words: int
    installed_send_words: int
    installed_receive_words: int
    installed_unpack_words: int
    pack_lanes: tuple[PackLane, ...]
    color_id: int
    sender_output_queue: int
    receiver_input_queue: int
    send_task_id: int
    receive_task_id: int
    stage_task_id: int
    send_dest_dsr_id: int
    send_source_dsr_id: int
    receive_dest_dsr_id: int
    receive_source_dsr_id: int
    send_ut_id: int
    send_buffer_storage_id: str
    receive_buffer_storage_id: str
    descriptor_storage_id: str
    pending_receive_token: str
    completion_dependencies: tuple[str, ...]

    def __post_init__(self) -> None:
        _text('operation_id', self.operation_id)
        for name in (
            'abstract_batch_index',
            'epoch',
            'slot',
            'sender_pe',
            'receiver_pe',
            'color_id',
            'sender_output_queue',
            'receiver_input_queue',
            'send_task_id',
            'receive_task_id',
            'stage_task_id',
            'send_dest_dsr_id',
            'send_source_dsr_id',
            'receive_dest_dsr_id',
            'receive_source_dsr_id',
            'send_ut_id',
        ):
            _nonnegative(name, getattr(self, name))
        for name in (
            'payload_words',
            'installed_send_words',
            'installed_receive_words',
            'installed_unpack_words',
        ):
            _positive(name, getattr(self, name))
        if self.direction not in {'east', 'north', 'south', 'west'}:
            raise ValueError('operation direction is invalid')
        _canonical(
            'pack_lanes',
            self.pack_lanes,
            key=lambda item: (item.batch_word_offset, item.value_id),
        )
        for name in (
            'send_buffer_storage_id',
            'receive_buffer_storage_id',
            'descriptor_storage_id',
            'pending_receive_token',
        ):
            _text(name, getattr(self, name))
        _canonical('completion_dependencies', self.completion_dependencies)


@dataclass(frozen=True, slots=True)
class DeviceSchedule:
    workload_sha256: str
    logical_schedule_sha256: str
    device_profile_sha256: str
    image_contract_sha256: str
    backend_algorithm: str
    descriptor_layout_version: str
    envelope_policy_id: str
    active_set_policy_id: str
    envelope_operation_ids: tuple[str, ...]
    active_operation_ids: tuple[str, ...]
    envelope_sha256: str
    active_set_sha256: str
    storage_allocations: tuple[StorageAllocation, ...]
    terminal_slots: tuple[TerminalSlot, ...]
    operations: tuple[DeviceTransferOperation, ...]
    provenance_digests: tuple[NamedDigest, ...]
    version: int = DEVICE_IR_VERSION
    schema: str = DEVICE_SCHEDULE_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != DEVICE_SCHEDULE_SCHEMA or self.version != DEVICE_IR_VERSION:
            raise ValueError('unsupported device schedule schema or version')
        for name in (
            'workload_sha256',
            'logical_schedule_sha256',
            'device_profile_sha256',
            'image_contract_sha256',
            'envelope_sha256',
            'active_set_sha256',
        ):
            _sha256(name, getattr(self, name))
        for name in (
            'backend_algorithm',
            'descriptor_layout_version',
            'envelope_policy_id',
            'active_set_policy_id',
        ):
            _text(name, getattr(self, name))
        _canonical(
            'envelope_operation_ids',
            self.envelope_operation_ids,
            allow_empty=True,
        )
        _canonical(
            'active_operation_ids',
            self.active_operation_ids,
            allow_empty=True,
        )
        _canonical(
            'storage_allocations',
            self.storage_allocations,
            key=lambda item: (item.pe, item.byte_offset, item.storage_id),
        )
        _canonical(
            'terminal_slots',
            self.terminal_slots,
            key=lambda item: (item.value_id, item.terminal_pe, item.local_slot),
        )
        _canonical(
            'operations',
            self.operations,
            key=lambda item: item.abstract_batch_index,
            allow_empty=True,
        )
        _canonical(
            'provenance_digests',
            self.provenance_digests,
            key=lambda item: item.name,
        )
        _unique_keys(
            'provenance_digests',
            self.provenance_digests,
            lambda item: item.name,
        )
        _unique_keys(
            'storage_allocations',
            self.storage_allocations,
            lambda item: item.storage_id,
        )
        _unique_keys(
            'terminal_slots',
            self.terminal_slots,
            lambda item: (item.value_id, item.terminal_pe),
        )
        _unique_keys(
            'operations', self.operations, lambda item: item.operation_id
        )
        indices = tuple(item.abstract_batch_index for item in self.operations)
        if indices != tuple(range(len(indices))):
            raise ValueError('operations must use contiguous abstract batch indices')


DESCRIPTOR_SEMANTICS = frozenset(
    {
        'abstract_batch_index',
        'epoch',
        'payload_words',
        'receive_buffer_byte_offset',
        'receiver_rank',
        'send_buffer_byte_offset',
        'slot',
    }
)


@dataclass(frozen=True, slots=True)
class CompileRectangle:
    '''Absolute fabric rectangle occupied by one logical device program.'''

    origin_x: int
    origin_y: int
    width: int
    height: int

    def __post_init__(self) -> None:
        _nonnegative('compile rectangle origin_x', self.origin_x)
        _nonnegative('compile rectangle origin_y', self.origin_y)
        _positive('compile rectangle width', self.width)
        _positive('compile rectangle height', self.height)


@dataclass(frozen=True, slots=True)
class RankCoordinateBinding:
    '''One explicit logical-rank to absolute-fabric-coordinate binding.'''

    rank: int
    logical_x: int
    logical_y: int
    fabric_x: int
    fabric_y: int

    def __post_init__(self) -> None:
        for name in (
            'rank',
            'logical_x',
            'logical_y',
            'fabric_x',
            'fabric_y',
        ):
            _nonnegative(name, getattr(self, name))


@dataclass(frozen=True, slots=True)
class PeRouteBinding:
    '''Endpoint-scoped static route and queue selection for one directed edge.'''

    sender_pe: int
    receiver_pe: int
    direction: Direction
    color_id: int
    sender_output_queue: int
    receiver_input_queue: int
    sender_route_template: str
    receiver_route_template: str
    owner: str

    def __post_init__(self) -> None:
        _nonnegative('PE-route sender_pe', self.sender_pe)
        _nonnegative('PE-route receiver_pe', self.receiver_pe)
        if self.sender_pe == self.receiver_pe:
            raise ValueError('PE route must connect distinct endpoints')
        if self.direction not in {'east', 'north', 'south', 'west'}:
            raise ValueError('PE-route direction is invalid')
        _nonnegative('PE-route color_id', self.color_id)
        _nonnegative(
            'PE-route sender_output_queue', self.sender_output_queue
        )
        _nonnegative(
            'PE-route receiver_input_queue', self.receiver_input_queue
        )
        _text('PE-route sender_route_template', self.sender_route_template)
        _text('PE-route receiver_route_template', self.receiver_route_template)
        _text('PE-route owner', self.owner)


@dataclass(frozen=True, slots=True)
class PeResourceOwnership:
    '''Ownership and schedule-allocation policy for one resource on one PE.'''

    pe: int
    resource_kind: str
    resource_id: int
    owner_kind: str
    owner: str
    roles: tuple[str, ...]
    schedule_allocatable: bool
    import_name: str | None = None

    def __post_init__(self) -> None:
        _nonnegative('PE-resource PE', self.pe)
        if self.resource_kind not in {
            'color',
            'dsr',
            'microthread',
            'queue',
            'task',
        }:
            raise ValueError('PE-resource kind is invalid')
        _nonnegative('PE-resource resource_id', self.resource_id)
        if self.owner_kind not in {'backend', 'import'}:
            raise ValueError('PE-resource owner_kind is invalid')
        _text('PE-resource owner', self.owner)
        _canonical('PE-resource roles', self.roles)
        allowed_roles = {
            'color': {'route_receive', 'route_send'},
            'dsr': {
                'receive_destination',
                'receive_source',
                'send_destination',
                'send_source',
            },
            'microthread': {'send'},
            'queue': {'receive', 'send', 'sync'},
            'task': {'receive', 'send', 'stage'},
        }[self.resource_kind]
        if not set(self.roles) <= allowed_roles:
            raise ValueError('PE-resource role is invalid for its kind')
        if not isinstance(self.schedule_allocatable, bool):
            raise TypeError('schedule_allocatable must be bool')
        if self.owner_kind == 'import':
            if self.import_name is None:
                raise ValueError('import-owned resource must name its import')
            _text('PE-resource import_name', self.import_name)
            if self.schedule_allocatable:
                raise ValueError('import-owned resource cannot be allocatable')
        elif self.import_name is not None:
            raise ValueError('backend-owned resource cannot name an import')


@dataclass(frozen=True, slots=True)
class DescriptorField:
    '''One fixed-width unsigned little-endian descriptor field.'''

    field_name: str
    semantic: str
    byte_offset: int
    encoding: str

    def __post_init__(self) -> None:
        _text('descriptor field_name', self.field_name)
        if self.semantic not in DESCRIPTOR_SEMANTICS:
            raise ValueError('descriptor semantic is invalid')
        _nonnegative('descriptor byte_offset', self.byte_offset)
        if self.encoding not in {'u16le', 'u32le', 'u64le'}:
            raise ValueError('descriptor encoding is invalid')

    @property
    def width_bytes(self) -> int:
        return {'u16le': 2, 'u32le': 4, 'u64le': 8}[self.encoding]


@dataclass(frozen=True, slots=True)
class DescriptorLayout:
    '''Concrete binary descriptor record layout consumed by generated CSL.'''

    layout_id: str
    record_size_bytes: int
    alignment_bytes: int
    storage_scalar_type: str
    fields: tuple[DescriptorField, ...]

    def __post_init__(self) -> None:
        _text('descriptor layout_id', self.layout_id)
        _positive('descriptor record_size_bytes', self.record_size_bytes)
        _positive('descriptor alignment_bytes', self.alignment_bytes)
        if self.alignment_bytes & (self.alignment_bytes - 1):
            raise ValueError('descriptor alignment must be a power of two')
        if self.record_size_bytes % self.alignment_bytes:
            raise ValueError('descriptor record size must satisfy alignment')
        _text('descriptor storage_scalar_type', self.storage_scalar_type)
        _canonical(
            'descriptor fields',
            self.fields,
            key=lambda item: (item.byte_offset, item.field_name),
        )
        _unique_keys(
            'descriptor fields', self.fields, lambda item: item.field_name
        )
        _unique_keys(
            'descriptor semantics', self.fields, lambda item: item.semantic
        )
        if {item.semantic for item in self.fields} != DESCRIPTOR_SEMANTICS:
            raise ValueError('descriptor layout must define exact v1 semantics')
        prior_end = 0
        for field in self.fields:
            if field.byte_offset % field.width_bytes:
                raise ValueError('descriptor field is naturally misaligned')
            if field.byte_offset < prior_end:
                raise ValueError('descriptor fields overlap')
            prior_end = field.byte_offset + field.width_bytes
            if prior_end > self.record_size_bytes:
                raise ValueError('descriptor field exceeds its record')


@dataclass(frozen=True, slots=True)
class DescriptorValue:
    field_name: str
    value: int

    def __post_init__(self) -> None:
        _text('descriptor value field_name', self.field_name)
        _nonnegative('descriptor value', self.value)


@dataclass(frozen=True, slots=True)
class OperationDescriptor:
    '''One operation's canonical descriptor table record binding.'''

    operation_id: str
    owner_pe: int
    descriptor_storage_id: str
    table_symbol: str
    record_index: int
    values: tuple[DescriptorValue, ...]
    record_sha256: str

    def __post_init__(self) -> None:
        _text('descriptor operation_id', self.operation_id)
        _nonnegative('descriptor owner_pe', self.owner_pe)
        _text('descriptor storage_id', self.descriptor_storage_id)
        _text('descriptor table_symbol', self.table_symbol)
        _nonnegative('descriptor record_index', self.record_index)
        _canonical(
            'descriptor values', self.values, key=lambda item: item.field_name
        )
        _unique_keys(
            'descriptor values', self.values, lambda item: item.field_name
        )
        _sha256('descriptor record_sha256', self.record_sha256)


@dataclass(frozen=True, slots=True)
class BarrierParticipant:
    '''One PE's role and stage-task assignment in an aggregate barrier.'''

    pe: int
    roles: tuple[str, ...]
    stage_task_ids: tuple[int, ...]

    def __post_init__(self) -> None:
        _nonnegative('barrier participant PE', self.pe)
        _canonical('barrier participant roles', self.roles)
        if not set(self.roles) <= {'receive', 'send'}:
            raise ValueError('barrier participant role is invalid')
        _canonical(
            'barrier participant stage_task_ids',
            self.stage_task_ids,
            allow_empty=True,
        )
        if ('receive' in self.roles) != bool(self.stage_task_ids):
            raise ValueError(
                'receive participants must name their stage task IDs'
            )


@dataclass(frozen=True, slots=True)
class AggregateBarrierStage:
    '''Exact send/receive membership of one aggregate device-step barrier.'''

    stage_index: int
    epoch: int
    slot: int
    operation_ids: tuple[str, ...]
    participants: tuple[BarrierParticipant, ...]

    def __post_init__(self) -> None:
        _nonnegative('barrier stage_index', self.stage_index)
        _nonnegative('barrier epoch', self.epoch)
        _nonnegative('barrier slot', self.slot)
        _canonical('barrier operation_ids', self.operation_ids)
        _canonical(
            'barrier participants', self.participants, key=lambda item: item.pe
        )
        _unique_keys(
            'barrier participants', self.participants, lambda item: item.pe
        )


@dataclass(frozen=True, slots=True)
class BarrierTransition:
    state: str
    event: str
    next_state: str

    def __post_init__(self) -> None:
        _text('barrier transition state', self.state)
        _text('barrier transition event', self.event)
        _text('barrier transition next_state', self.next_state)


@dataclass(frozen=True, slots=True)
class AggregateBarrierProtocol:
    protocol_id: str
    initial_state: str
    terminal_state: str
    transitions: tuple[BarrierTransition, ...]
    stages: tuple[AggregateBarrierStage, ...]

    def __post_init__(self) -> None:
        _text('barrier protocol_id', self.protocol_id)
        _text('barrier initial_state', self.initial_state)
        _text('barrier terminal_state', self.terminal_state)
        _canonical(
            'barrier transitions',
            self.transitions,
            key=lambda item: (item.state, item.event),
        )
        _unique_keys(
            'barrier transitions',
            self.transitions,
            lambda item: (item.state, item.event),
        )
        _canonical(
            'barrier stages',
            self.stages,
            key=lambda item: item.stage_index,
            allow_empty=True,
        )
        indices = tuple(item.stage_index for item in self.stages)
        if indices != tuple(range(len(indices))):
            raise ValueError('barrier stages must use contiguous indices')


@dataclass(frozen=True, slots=True)
class DeviceExecutionContract:
    '''Hash-bound placement, endpoint, descriptor, and barrier contract.'''

    contract_id: str
    owner: str
    device_schedule_sha256: str
    device_profile_sha256: str
    image_contract_sha256: str
    compile_rectangle: CompileRectangle
    rank_coordinates: tuple[RankCoordinateBinding, ...]
    pe_routes: tuple[PeRouteBinding, ...]
    resource_ownership: tuple[PeResourceOwnership, ...]
    descriptor_layout: DescriptorLayout
    operation_descriptors: tuple[OperationDescriptor, ...]
    barrier_protocol: AggregateBarrierProtocol
    provenance_digests: tuple[NamedDigest, ...]
    version: int = DEVICE_EXECUTION_CONTRACT_VERSION
    schema: str = DEVICE_EXECUTION_CONTRACT_SCHEMA

    def __post_init__(self) -> None:
        if (
            self.schema != DEVICE_EXECUTION_CONTRACT_SCHEMA
            or self.version != DEVICE_EXECUTION_CONTRACT_VERSION
        ):
            raise ValueError('unsupported device execution contract')
        _text('execution contract_id', self.contract_id)
        _text('execution owner', self.owner)
        for name in (
            'device_schedule_sha256',
            'device_profile_sha256',
            'image_contract_sha256',
        ):
            _sha256(name, getattr(self, name))
        _canonical(
            'rank_coordinates',
            self.rank_coordinates,
            key=lambda item: item.rank,
        )
        _unique_keys(
            'rank_coordinates', self.rank_coordinates, lambda item: item.rank
        )
        _canonical(
            'PE routes',
            self.pe_routes,
            key=lambda item: (item.sender_pe, item.receiver_pe),
            allow_empty=True,
        )
        _unique_keys(
            'PE routes',
            self.pe_routes,
            lambda item: (item.sender_pe, item.receiver_pe),
        )
        _canonical(
            'resource ownership',
            self.resource_ownership,
            key=lambda item: (item.pe, item.resource_kind, item.resource_id),
            allow_empty=True,
        )
        _unique_keys(
            'resource ownership',
            self.resource_ownership,
            lambda item: (item.pe, item.resource_kind, item.resource_id),
        )
        _canonical(
            'operation descriptors',
            self.operation_descriptors,
            key=lambda item: item.operation_id,
            allow_empty=True,
        )
        _unique_keys(
            'operation descriptors',
            self.operation_descriptors,
            lambda item: item.operation_id,
        )
        _canonical(
            'execution provenance_digests',
            self.provenance_digests,
            key=lambda item: item.name,
        )
        _unique_keys(
            'execution provenance_digests',
            self.provenance_digests,
            lambda item: item.name,
        )


DEVICE_NONCLAIMS = (
    'no Fabric Simulator execution is represented',
    'no physical WSE-3 timing, power, or performance is established',
    'static verification alone is not a device-legality claim',
)
