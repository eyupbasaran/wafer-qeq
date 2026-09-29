'''Versioned deterministic IR for abstract WSE multicast schedules.

The schema separates a logical multicast workload, a trusted abstract machine
profile, and a schedule that references the profile by content hash. Device
CSL resources and storage allocation are intentionally outside v1.
'''

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any


WORKLOAD_SCHEMA = 'waferqeq.wse-multicast-workload'
SCHEDULE_SCHEMA = 'waferqeq.wse-multicast-schedule'
PROFILE_SCHEMA = 'waferqeq.abstract-link-slot-profile'
IR_SCHEMA = SCHEDULE_SCHEMA
IR_VERSION = 1
MAX_IR_PE_COUNT = 1_000_000
MAX_IR_VALUES = 1_000_000
MAX_IR_BATCHES = 10_000_000
MAX_IR_EPOCHS = 1_000_000

Edge = tuple[int, int]
Provenance = tuple[tuple[str, str], ...]
ResourceCapacities = tuple[tuple[str, int], ...]


def _is_int(value: object) -> bool:
    return type(value) is int


def _require_nonnegative_int(name: str, value: object) -> None:
    if not _is_int(value) or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer')


def _require_positive_int(name: str, value: object) -> None:
    if not _is_int(value) or value <= 0:
        raise ValueError(f'{name} must be a positive integer')


def _require_sha256(name: str, value: object) -> None:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in '0123456789abcdef' for character in value)
    ):
        raise ValueError(f'{name} must be a lowercase SHA-256 digest')


def _validate_provenance(provenance: Provenance) -> None:
    if type(provenance) is not tuple:
        raise TypeError('provenance must be a tuple')
    keys: list[str] = []
    for entry in provenance:
        if (
            type(entry) is not tuple
            or len(entry) != 2
            or not all(type(value) is str and value for value in entry)
        ):
            raise ValueError('provenance entries must be nonempty string pairs')
        keys.append(entry[0])
    if provenance != tuple(sorted(provenance)):
        raise ValueError('provenance entries must be sorted')
    if len(keys) != len(set(keys)):
        raise ValueError('provenance keys must be unique')


def _validate_resource_capacities(capacities: ResourceCapacities) -> None:
    if type(capacities) is not tuple or not capacities:
        raise ValueError('resource_capacities must be a nonempty tuple')
    names: list[str] = []
    for entry in capacities:
        if type(entry) is not tuple or len(entry) != 2:
            raise ValueError('resource capacities must be name/capacity pairs')
        name, capacity = entry
        if type(name) is not str or not name:
            raise ValueError('resource names must be nonempty strings')
        _require_positive_int(f'resource capacity {name}', capacity)
        names.append(name)
    if capacities != tuple(sorted(capacities)):
        raise ValueError('resource capacities must be sorted')
    if len(names) != len(set(names)):
        raise ValueError('resource names must be unique')


@dataclass(frozen=True, slots=True)
class MeshSpec:
    '''A row-major rectangular PE mesh.'''

    width: int
    height: int

    def __post_init__(self) -> None:
        _require_positive_int('mesh width', self.width)
        _require_positive_int('mesh height', self.height)
        if self.width * self.height > MAX_IR_PE_COUNT:
            raise ValueError('mesh exceeds the v1 verifier PE limit')

    @property
    def pe_count(self) -> int:
        return self.width * self.height

    def rank(self, x: int, y: int) -> int:
        if not (0 <= x < self.width and 0 <= y < self.height):
            raise ValueError('mesh coordinate is out of range')
        return y * self.width + x

    def coordinates(self, pe: int) -> tuple[int, int]:
        self.require_pe(pe)
        y, x = divmod(pe, self.width)
        return x, y

    def require_pe(self, pe: int) -> None:
        if not _is_int(pe) or not (0 <= pe < self.pe_count):
            raise ValueError(f'PE {pe!r} is outside the mesh')

    def manhattan(self, first: int, second: int) -> int:
        first_x, first_y = self.coordinates(first)
        second_x, second_y = self.coordinates(second)
        return abs(first_x - second_x) + abs(first_y - second_y)

    def is_adjacent(self, first: int, second: int) -> bool:
        return self.manhattan(first, second) == 1


@dataclass(frozen=True, slots=True)
class AbstractProfile:
    '''Externally trusted limits for the abstract link/slot execution model.'''

    profile_id: str
    slots_per_epoch: int
    max_batch_words: int
    max_outgoing_batches_per_pe_slot: int
    max_incoming_batches_per_pe_slot: int
    max_resident_words_per_pe: int
    resource_capacities: ResourceCapacities
    version: int = IR_VERSION
    schema: str = PROFILE_SCHEMA

    def __post_init__(self) -> None:
        if (
            type(self.schema) is not str
            or self.schema != PROFILE_SCHEMA
            or type(self.version) is not int
            or self.version != IR_VERSION
        ):
            raise ValueError('unsupported abstract profile schema or version')
        if type(self.profile_id) is not str or not self.profile_id:
            raise ValueError('profile_id must be nonempty')
        _require_positive_int('slots_per_epoch', self.slots_per_epoch)
        _require_positive_int('max_batch_words', self.max_batch_words)
        _require_positive_int(
            'max_outgoing_batches_per_pe_slot',
            self.max_outgoing_batches_per_pe_slot,
        )
        _require_positive_int(
            'max_incoming_batches_per_pe_slot',
            self.max_incoming_batches_per_pe_slot,
        )
        _require_positive_int(
            'max_resident_words_per_pe', self.max_resident_words_per_pe
        )
        _validate_resource_capacities(self.resource_capacities)


@dataclass(frozen=True, slots=True)
class ValueDemand:
    '''One logical value and the exact PEs that require it.'''

    value_id: int
    source_pe: int
    terminal_pes: tuple[int, ...]
    payload_words: int

    def __post_init__(self) -> None:
        _require_nonnegative_int('value_id', self.value_id)
        _require_nonnegative_int('source_pe', self.source_pe)
        _require_positive_int('payload_words', self.payload_words)
        if type(self.terminal_pes) is not tuple or not self.terminal_pes:
            raise ValueError('terminal_pes must be a nonempty tuple')
        for pe in self.terminal_pes:
            _require_nonnegative_int('terminal PE', pe)
        if self.terminal_pes != tuple(sorted(set(self.terminal_pes))):
            raise ValueError('terminal_pes must be sorted and unique')
        if self.source_pe not in self.terminal_pes:
            raise ValueError('terminal_pes must include source_pe')


@dataclass(frozen=True, slots=True)
class WorkloadIR:
    '''Exact persistent multicast demand graph for one placement.'''

    mesh: MeshSpec
    demands: tuple[ValueDemand, ...]
    label: str
    provenance: Provenance = ()
    schema: str = WORKLOAD_SCHEMA
    version: int = IR_VERSION

    def __post_init__(self) -> None:
        if (
            type(self.schema) is not str
            or self.schema != WORKLOAD_SCHEMA
            or type(self.version) is not int
            or self.version != IR_VERSION
        ):
            raise ValueError('unsupported workload IR schema or version')
        if type(self.mesh) is not MeshSpec:
            raise TypeError('mesh must be a MeshSpec')
        MeshSpec.__post_init__(self.mesh)
        if type(self.label) is not str or not self.label:
            raise ValueError('workload label must be nonempty')
        if type(self.demands) is not tuple or not self.demands:
            raise ValueError('demands must be a nonempty tuple')
        if len(self.demands) > MAX_IR_VALUES:
            raise ValueError('workload exceeds the v1 value limit')
        if not all(type(demand) is ValueDemand for demand in self.demands):
            raise TypeError('demands must contain ValueDemand objects')
        for demand in self.demands:
            ValueDemand.__post_init__(demand)
        expected_ids = tuple(range(len(self.demands)))
        observed_ids = tuple(demand.value_id for demand in self.demands)
        if observed_ids != expected_ids:
            raise ValueError('demands must be in contiguous value_id order')
        for demand in self.demands:
            self.mesh.require_pe(demand.source_pe)
            for pe in demand.terminal_pes:
                self.mesh.require_pe(pe)
        _validate_provenance(self.provenance)


@dataclass(frozen=True, slots=True)
class MulticastTree:
    '''One directed mesh arborescence rooted at a value source PE.'''

    value_id: int
    root_pe: int
    terminal_pes: tuple[int, ...]
    edges: tuple[Edge, ...]

    def __post_init__(self) -> None:
        _require_nonnegative_int('tree value_id', self.value_id)
        _require_nonnegative_int('tree root_pe', self.root_pe)
        if type(self.terminal_pes) is not tuple:
            raise TypeError('tree terminal_pes must be a tuple')
        for pe in self.terminal_pes:
            _require_nonnegative_int('tree terminal PE', pe)
        if self.terminal_pes != tuple(sorted(set(self.terminal_pes))):
            raise ValueError('tree terminal_pes must be sorted and unique')
        if self.root_pe not in self.terminal_pes:
            raise ValueError('tree terminal_pes must include root_pe')
        if type(self.edges) is not tuple:
            raise TypeError('tree edges must be a tuple')
        for edge in self.edges:
            if (
                type(edge) is not tuple
                or len(edge) != 2
                or not all(_is_int(pe) and pe >= 0 for pe in edge)
            ):
                raise ValueError('tree edges must contain nonnegative PE pairs')
        if self.edges != tuple(sorted(set(self.edges))):
            raise ValueError('tree edges must be sorted and unique')


@dataclass(frozen=True, slots=True)
class TransferBatch:
    '''Values sharing one directed adjacent link in one abstract slot.'''

    epoch: int
    slot: int
    sender_pe: int
    receiver_pe: int
    value_ids: tuple[int, ...]
    send_resource: str = 'send0'
    receive_resource: str = 'recv0'

    def __post_init__(self) -> None:
        _require_nonnegative_int('batch epoch', self.epoch)
        if self.epoch >= MAX_IR_EPOCHS:
            raise ValueError('batch epoch exceeds the v1 verifier limit')
        _require_nonnegative_int('batch slot', self.slot)
        _require_nonnegative_int('batch sender_pe', self.sender_pe)
        _require_nonnegative_int('batch receiver_pe', self.receiver_pe)
        if type(self.value_ids) is not tuple or not self.value_ids:
            raise ValueError('batch value_ids must be a nonempty tuple')
        for value_id in self.value_ids:
            _require_nonnegative_int('batch value_id', value_id)
        if self.value_ids != tuple(sorted(set(self.value_ids))):
            raise ValueError('batch value_ids must be sorted and unique')
        if type(self.send_resource) is not str or not self.send_resource:
            raise ValueError('send_resource must be nonempty')
        if type(self.receive_resource) is not str or not self.receive_resource:
            raise ValueError('receive_resource must be nonempty')

    @property
    def sort_key(self) -> tuple[object, ...]:
        return (
            self.epoch,
            self.slot,
            self.sender_pe,
            self.receiver_pe,
            self.value_ids,
            self.send_resource,
            self.receive_resource,
        )


@dataclass(frozen=True, slots=True)
class ScheduleIR:
    '''An abstract multicast schedule bound to one external profile digest.'''

    workload: WorkloadIR
    trees: tuple[MulticastTree, ...]
    batches: tuple[TransferBatch, ...]
    abstract_profile_sha256: str
    algorithm: str
    provenance: Provenance = ()
    schema: str = SCHEDULE_SCHEMA
    version: int = IR_VERSION

    def __post_init__(self) -> None:
        if (
            type(self.schema) is not str
            or self.schema != SCHEDULE_SCHEMA
            or type(self.version) is not int
            or self.version != IR_VERSION
        ):
            raise ValueError('unsupported schedule IR schema or version')
        if type(self.workload) is not WorkloadIR:
            raise TypeError('workload must be a WorkloadIR')
        WorkloadIR.__post_init__(self.workload)
        if type(self.algorithm) is not str or not self.algorithm:
            raise ValueError('schedule algorithm must be nonempty')
        _require_sha256('abstract_profile_sha256', self.abstract_profile_sha256)
        if type(self.trees) is not tuple:
            raise TypeError('trees must be a tuple')
        if not all(type(tree) is MulticastTree for tree in self.trees):
            raise TypeError('trees must contain MulticastTree objects')
        for tree in self.trees:
            MulticastTree.__post_init__(tree)
        if tuple(tree.value_id for tree in self.trees) != tuple(
            range(len(self.workload.demands))
        ):
            raise ValueError('trees must be in contiguous value_id order')
        if type(self.batches) is not tuple:
            raise TypeError('batches must be a tuple')
        if len(self.batches) > MAX_IR_BATCHES:
            raise ValueError('schedule exceeds the v1 batch limit')
        if not all(type(batch) is TransferBatch for batch in self.batches):
            raise TypeError('batches must contain TransferBatch objects')
        for batch in self.batches:
            TransferBatch.__post_init__(batch)
        if len(self.batches) != len(set(self.batches)):
            raise ValueError('batches must be unique')
        if self.batches != tuple(
            sorted(self.batches, key=lambda batch: batch.sort_key)
        ):
            raise ValueError('batches must be in canonical order')
        _validate_provenance(self.provenance)


def abstract_profile_record(profile: AbstractProfile) -> dict[str, Any]:
    if type(profile) is not AbstractProfile:
        raise TypeError('profile must be exactly an AbstractProfile')
    AbstractProfile.__post_init__(profile)
    return {
        'schema': profile.schema,
        'version': profile.version,
        'kind': 'abstract-profile',
        'profile_id': profile.profile_id,
        'slots_per_epoch': profile.slots_per_epoch,
        'max_batch_words': profile.max_batch_words,
        'max_outgoing_batches_per_pe_slot': profile.max_outgoing_batches_per_pe_slot,
        'max_incoming_batches_per_pe_slot': profile.max_incoming_batches_per_pe_slot,
        'max_resident_words_per_pe': profile.max_resident_words_per_pe,
        'resource_capacities': {
            name: capacity for name, capacity in profile.resource_capacities
        },
    }


def workload_record(workload: WorkloadIR) -> dict[str, Any]:
    if type(workload) is not WorkloadIR:
        raise TypeError('workload must be exactly a WorkloadIR')
    WorkloadIR.__post_init__(workload)
    return {
        'schema': workload.schema,
        'version': workload.version,
        'kind': 'workload',
        'label': workload.label,
        'mesh': {'width': workload.mesh.width, 'height': workload.mesh.height},
        'demands': [
            {
                'value_id': demand.value_id,
                'source_pe': demand.source_pe,
                'terminal_pes': list(demand.terminal_pes),
                'payload_words': demand.payload_words,
            }
            for demand in workload.demands
        ],
        'provenance': {key: value for key, value in workload.provenance},
    }


def schedule_record(schedule: ScheduleIR) -> dict[str, Any]:
    if type(schedule) is not ScheduleIR:
        raise TypeError('schedule must be exactly a ScheduleIR')
    ScheduleIR.__post_init__(schedule)
    return {
        'schema': schedule.schema,
        'version': schedule.version,
        'kind': 'schedule',
        'algorithm': schedule.algorithm,
        'abstract_profile_sha256': schedule.abstract_profile_sha256,
        'workload': workload_record(schedule.workload),
        'workload_sha256': workload_sha256(schedule.workload),
        'trees': [
            {
                'value_id': tree.value_id,
                'root_pe': tree.root_pe,
                'terminal_pes': list(tree.terminal_pes),
                'edges': [list(edge) for edge in tree.edges],
            }
            for tree in schedule.trees
        ],
        'batches': [
            {
                'epoch': batch.epoch,
                'slot': batch.slot,
                'sender_pe': batch.sender_pe,
                'receiver_pe': batch.receiver_pe,
                'value_ids': list(batch.value_ids),
                'send_resource': batch.send_resource,
                'receive_resource': batch.receive_resource,
            }
            for batch in schedule.batches
        ],
        'provenance': {key: value for key, value in schedule.provenance},
    }


def _canonical_bytes(record: dict[str, Any]) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(',', ':'),
        ensure_ascii=True,
        allow_nan=False,
    ).encode('ascii')


def encode_abstract_profile_bytes(profile: AbstractProfile) -> bytes:
    return _canonical_bytes(abstract_profile_record(profile))


def encode_workload_bytes(workload: WorkloadIR) -> bytes:
    return _canonical_bytes(workload_record(workload))


def encode_schedule_bytes(schedule: ScheduleIR) -> bytes:
    return _canonical_bytes(schedule_record(schedule))


def abstract_profile_sha256(profile: AbstractProfile) -> str:
    return hashlib.sha256(encode_abstract_profile_bytes(profile)).hexdigest()


def workload_sha256(workload: WorkloadIR) -> str:
    return hashlib.sha256(encode_workload_bytes(workload)).hexdigest()


def schedule_sha256(schedule: ScheduleIR) -> str:
    return hashlib.sha256(encode_schedule_bytes(schedule)).hexdigest()
