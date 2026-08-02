"""Immutable authority model for the descriptor-driven 2D host bridge.

This module is intentionally host-only.  It binds already-verified logical,
device-schedule, and execution-contract authorities to the Experiment 016 ABI;
it does not emit CSL or establish compiler, simulator, hardware, or performance
claims.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

from ..abi import (
    BUFFER_POISON,
    TERMINAL_POISON,
    TRANSIT_POISON,
    UNUSED_POISON,
    ArenaRegionKind,
    DeviceProgram,
    Direction,
)


BINDING_SCHEMA = "waferqeq.experiment016.descriptor-2d-v2.program-binding"
BINDING_VERSION = 1
BINDING_DIGEST_SCHEMA = b"waferqeq.experiment016.descriptor-2d-v2.binding.v1"

DESCRIPTOR_2D_V2_NONCLAIMS = (
    "no CSL source was emitted",
    "no compiler receipt was established",
    "no Fabric Simulator execution was performed",
    "no WSE hardware execution was performed",
    "no cycle, throughput, scaling, or performance claim is authorized",
)

_POISON_WORDS = frozenset(
    {TRANSIT_POISON, TERMINAL_POISON, BUFFER_POISON, UNUSED_POISON}
)
_U32_MAX = (1 << 32) - 1


class Descriptor2DV2Error(ValueError):
    """The descriptor-driven 2D binding is malformed."""


def _integer(name: str, value: object, *, positive: bool = False) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise Descriptor2DV2Error(f"{name} must be an integer")
    if value < (1 if positive else 0) or value > _U32_MAX:
        qualifier = "positive u32" if positive else "u32"
        raise Descriptor2DV2Error(f"{name} must be a {qualifier}")
    return value


def _text(name: str, value: object) -> str:
    if not isinstance(value, str) or not value:
        raise Descriptor2DV2Error(f"{name} must be nonempty text")
    return value


def _sha256(name: str, value: object) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise Descriptor2DV2Error(f"{name} must be a lowercase SHA-256")
    return value


@dataclass(frozen=True, slots=True, order=True)
class SourceValueV2:
    """Exact source words for one logical value."""

    value_id: int
    words: tuple[int, ...]

    def __post_init__(self) -> None:
        _integer("source value_id", self.value_id)
        if not isinstance(self.words, tuple) or not self.words:
            raise Descriptor2DV2Error("source words must be a nonempty tuple")
        for index, word in enumerate(self.words):
            _integer(f"source word {index}", word)
            if word in _POISON_WORDS:
                raise Descriptor2DV2Error(
                    f"source value {self.value_id} collides with an ABI poison"
                )


@dataclass(frozen=True, slots=True, order=True)
class StorageBindingV2:
    """One exact DeviceSchedule storage-to-arena mapping."""

    storage_id: str
    pe: int
    kind: ArenaRegionKind
    word_offset: int
    word_count: int
    value_token: int

    def __post_init__(self) -> None:
        _text("storage_id", self.storage_id)
        _integer("storage PE", self.pe)
        if not isinstance(self.kind, ArenaRegionKind):
            raise Descriptor2DV2Error("storage kind must be an ArenaRegionKind")
        _integer("storage word_offset", self.word_offset)
        _integer("storage word_count", self.word_count, positive=True)
        _integer("storage value_token", self.value_token, positive=True)


@dataclass(frozen=True, slots=True, order=True)
class StageBindingV2:
    """One aggregate-barrier stage and its exact operation membership."""

    stage_index: int
    epoch: int
    slot: int
    operation_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        _integer("stage_index", self.stage_index)
        _integer("stage epoch", self.epoch)
        _integer("stage slot", self.slot)
        if not isinstance(self.operation_ids, tuple) or not self.operation_ids:
            raise Descriptor2DV2Error("stage operation_ids must be nonempty")
        if tuple(sorted(self.operation_ids)) != self.operation_ids:
            raise Descriptor2DV2Error("stage operation_ids must be canonical")
        if any(not isinstance(item, str) or not item for item in self.operation_ids):
            raise Descriptor2DV2Error("stage operation IDs must be nonempty text")


@dataclass(frozen=True, slots=True, order=True)
class OperationBindingV2:
    """Exact schedule/descriptor/action identity for one transfer operation."""

    operation_id: str
    abstract_batch_index: int
    operation_token: int
    stage_index: int
    sender_rank: int
    receiver_rank: int
    direction: Direction
    send_buffer_storage_id: str
    receive_buffer_storage_id: str
    descriptor_storage_id: str
    descriptor_record_sha256: str
    value_tokens: tuple[int, ...]

    def __post_init__(self) -> None:
        for name in (
            "operation_id",
            "send_buffer_storage_id",
            "receive_buffer_storage_id",
            "descriptor_storage_id",
        ):
            _text(name, getattr(self, name))
        for name in (
            "abstract_batch_index",
            "stage_index",
            "sender_rank",
            "receiver_rank",
        ):
            _integer(name, getattr(self, name))
        _integer("operation_token", self.operation_token, positive=True)
        if not isinstance(self.direction, Direction):
            raise Descriptor2DV2Error("operation direction must be a Direction")
        _sha256("descriptor_record_sha256", self.descriptor_record_sha256)
        if not isinstance(self.value_tokens, tuple) or not self.value_tokens:
            raise Descriptor2DV2Error("operation value_tokens must be nonempty")
        for token in self.value_tokens:
            _integer("operation value token", token, positive=True)


@dataclass(frozen=True, slots=True)
class ProgramBindingV2:
    """Content-addressed bridge from compiler IR to a host DeviceProgram."""

    logical_schedule_sha256: str
    abstract_profile_sha256: str
    device_profile_sha256: str
    image_contract_sha256: str
    device_schedule_sha256: str
    execution_contract_sha256: str
    source_values: tuple[SourceValueV2, ...]
    storage_bindings: tuple[StorageBindingV2, ...]
    stage_bindings: tuple[StageBindingV2, ...]
    operation_bindings: tuple[OperationBindingV2, ...]
    device_program: DeviceProgram
    device_program_sha256: str
    compiler_binding_verified: bool = False
    fabric_simulator_executed: bool = False
    simulator_launch_eligible: bool = False
    performance_claim_eligible: bool = False
    nonclaims: tuple[str, ...] = DESCRIPTOR_2D_V2_NONCLAIMS
    version: int = BINDING_VERSION
    schema: str = BINDING_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != BINDING_SCHEMA or self.version != BINDING_VERSION:
            raise Descriptor2DV2Error("unsupported descriptor 2D binding")
        for name in (
            "logical_schedule_sha256",
            "abstract_profile_sha256",
            "device_profile_sha256",
            "image_contract_sha256",
            "device_schedule_sha256",
            "execution_contract_sha256",
            "device_program_sha256",
        ):
            _sha256(name, getattr(self, name))
        for name in (
            "source_values",
            "storage_bindings",
            "stage_bindings",
            "operation_bindings",
        ):
            if not isinstance(getattr(self, name), tuple):
                raise Descriptor2DV2Error(f"{name} must be an immutable tuple")
        if tuple(sorted(self.source_values)) != self.source_values:
            raise Descriptor2DV2Error("source_values must be canonical")
        if tuple(sorted(self.storage_bindings)) != self.storage_bindings:
            raise Descriptor2DV2Error("storage_bindings must be canonical")
        if tuple(sorted(self.stage_bindings)) != self.stage_bindings:
            raise Descriptor2DV2Error("stage_bindings must be canonical")
        if tuple(sorted(self.operation_bindings)) != self.operation_bindings:
            raise Descriptor2DV2Error("operation_bindings must be canonical")
        for name, values, key in (
            ("source_values", self.source_values, lambda item: item.value_id),
            (
                "storage_bindings",
                self.storage_bindings,
                lambda item: item.storage_id,
            ),
            (
                "stage_bindings",
                self.stage_bindings,
                lambda item: item.stage_index,
            ),
            (
                "operation_bindings",
                self.operation_bindings,
                lambda item: item.operation_id,
            ),
        ):
            keys = tuple(key(item) for item in values)
            if len(set(keys)) != len(keys):
                raise Descriptor2DV2Error(f"{name} contains duplicate identities")
        if not isinstance(self.device_program, DeviceProgram):
            raise Descriptor2DV2Error("device_program must be a DeviceProgram")
        if any(
            (
                self.compiler_binding_verified,
                self.fabric_simulator_executed,
                self.simulator_launch_eligible,
                self.performance_claim_eligible,
            )
        ):
            raise Descriptor2DV2Error("phase 1 cannot elevate execution claims")
        if self.nonclaims != DESCRIPTOR_2D_V2_NONCLAIMS:
            raise Descriptor2DV2Error("phase 1 nonclaims are not exact")


def program_binding_sha256(binding: ProgramBindingV2) -> str:
    """Hash every transducer input digest, mapping, source word, and program."""

    record = {
        "schema": binding.schema,
        "version": binding.version,
        "logical_schedule_sha256": binding.logical_schedule_sha256,
        "abstract_profile_sha256": binding.abstract_profile_sha256,
        "device_profile_sha256": binding.device_profile_sha256,
        "image_contract_sha256": binding.image_contract_sha256,
        "device_schedule_sha256": binding.device_schedule_sha256,
        "execution_contract_sha256": binding.execution_contract_sha256,
        "device_program_sha256": binding.device_program_sha256,
        "source_values": [
            {"value_id": item.value_id, "words": list(item.words)}
            for item in binding.source_values
        ],
        "storage_bindings": [
            {
                "storage_id": item.storage_id,
                "pe": item.pe,
                "kind": int(item.kind),
                "word_offset": item.word_offset,
                "word_count": item.word_count,
                "value_token": item.value_token,
            }
            for item in binding.storage_bindings
        ],
        "stage_bindings": [
            {
                "stage_index": item.stage_index,
                "epoch": item.epoch,
                "slot": item.slot,
                "operation_ids": list(item.operation_ids),
            }
            for item in binding.stage_bindings
        ],
        "operation_bindings": [
            {
                "operation_id": item.operation_id,
                "abstract_batch_index": item.abstract_batch_index,
                "operation_token": item.operation_token,
                "stage_index": item.stage_index,
                "sender_rank": item.sender_rank,
                "receiver_rank": item.receiver_rank,
                "direction": int(item.direction),
                "send_buffer_storage_id": item.send_buffer_storage_id,
                "receive_buffer_storage_id": item.receive_buffer_storage_id,
                "descriptor_storage_id": item.descriptor_storage_id,
                "descriptor_record_sha256": item.descriptor_record_sha256,
                "value_tokens": list(item.value_tokens),
            }
            for item in binding.operation_bindings
        ],
        "claims": {
            "compiler_binding_verified": binding.compiler_binding_verified,
            "fabric_simulator_executed": binding.fabric_simulator_executed,
            "simulator_launch_eligible": binding.simulator_launch_eligible,
            "performance_claim_eligible": binding.performance_claim_eligible,
        },
        "nonclaims": list(binding.nonclaims),
    }
    payload = json.dumps(
        record, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")
    digest = hashlib.sha256()
    digest.update(BINDING_DIGEST_SCHEMA + b"\0")
    digest.update(payload)
    return digest.hexdigest()
