"""Deterministic synthetic conformance fixtures for the 2D host bridge.

The fixtures create no CSL, compiler receipt, simulator run, hardware evidence,
or performance evidence.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib

from waferqeq_compiler.device_codec import device_profile_sha256
from waferqeq_compiler.device_execution import build_device_execution_contract
from waferqeq_compiler.device_ir import (
    TEST_RECEIPT_KIND,
    AddressSpaceResource,
    CompileParameter,
    CompileRectangle,
    CompiledImageContract,
    CompilerMemoryReceipt,
    DescriptorField,
    DescriptorLayout,
    DeviceExecutionContract,
    DeviceProgramProfile,
    DeviceSchedule,
    DsrResource,
    MicrothreadResource,
    NamedDigest,
    PeResourceOwnership,
    PeRouteBinding,
    QueueResource,
    RankCoordinateBinding,
    RouteBinding,
    ScalarType,
    TaskResource,
)
from waferqeq_compiler.device_lower import (
    UniformDeviceLoweringPlan,
    lower_schedule_structure,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
)

from .lower import lower_descriptor_program_v2
from .model import ProgramBindingV2, SourceValueV2


CONFORMANCE_KINDS = ("line", "branch", "congested")


@dataclass(frozen=True, slots=True)
class ConformanceFixtureV2:
    """All independently hash-bound inputs and the resulting host binding."""

    kind: str
    logical_schedule: ScheduleIR
    abstract_profile: AbstractProfile
    device_profile: DeviceProgramProfile
    image_contract: CompiledImageContract
    device_schedule: DeviceSchedule
    execution_contract: DeviceExecutionContract
    source_values: tuple[SourceValueV2, ...]
    binding: ProgramBindingV2


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _abstract_profile() -> AbstractProfile:
    return AbstractProfile(
        profile_id="descriptor-2d-v2-synthetic-abstract",
        slots_per_epoch=2,
        max_batch_words=64,
        max_outgoing_batches_per_pe_slot=2,
        max_incoming_batches_per_pe_slot=2,
        max_resident_words_per_pe=128,
        resource_capacities=(
            ("receiver:recv0", 2),
            ("sender:send0", 2),
        ),
    )


def _logical_fixture(kind: str) -> tuple[ScheduleIR, AbstractProfile]:
    abstract = _abstract_profile()
    if kind == "line":
        mesh = MeshSpec(width=3, height=1)
        demands = (ValueDemand(0, 0, (0, 2), 2),)
        trees = (MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),)
        batches = (
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(1, 0, 1, 2, (0,)),
        )
    elif kind == "branch":
        mesh = MeshSpec(width=2, height=2)
        demands = (ValueDemand(0, 0, (0, 1, 2), 2),)
        trees = (MulticastTree(0, 0, (0, 1, 2), ((0, 1), (0, 2))),)
        batches = (
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(0, 0, 0, 2, (0,)),
        )
    elif kind == "congested":
        mesh = MeshSpec(width=3, height=1)
        demands = (
            ValueDemand(0, 0, (0, 1), 2),
            ValueDemand(1, 0, (0, 1), 3),
            ValueDemand(2, 2, (1, 2), 2),
            ValueDemand(3, 2, (1, 2), 3),
        )
        trees = tuple(
            MulticastTree(
                demand.value_id,
                demand.source_pe,
                demand.terminal_pes,
                (((0, 1),) if demand.source_pe == 0 else ((2, 1),)),
            )
            for demand in demands
        )
        batches = (
            TransferBatch(0, 0, 0, 1, (0, 1)),
            TransferBatch(0, 0, 2, 1, (2, 3)),
        )
    else:
        raise ValueError(f"unknown conformance fixture {kind!r}")
    workload = WorkloadIR(
        mesh=mesh,
        demands=demands,
        label=f"descriptor-2d-v2-{kind}-fixture",
        provenance=(("scope", "synthetic-host-conformance-only"),),
    )
    return (
        ScheduleIR(
            workload=workload,
            trees=trees,
            batches=batches,
            abstract_profile_sha256=abstract_profile_sha256(abstract),
            algorithm=f"descriptor-2d-v2-{kind}-fixture",
            provenance=(("scope", "synthetic-host-conformance-only"),),
        ),
        abstract,
    )


def _device_profile(mesh: MeshSpec) -> DeviceProgramProfile:
    return DeviceProgramProfile(
        profile_id="descriptor-2d-v2-synthetic-profile",
        owner="descriptor-2d-v2-fixture",
        architecture_id="synthetic-mesh",
        sdk_identity="no-sdk-synthetic-test",
        mesh=mesh,
        scalar_types=(ScalarType("f32", 4), ScalarType("u8", 1)),
        address_spaces=(AddressSpaceResource("local", "local-sram", 10_000),),
        fabric_scalar_type="f32",
        minimum_alignment_bytes=4,
        route_bindings=(
            RouteBinding("east", 0, 10, 20, 2),
            RouteBinding("north", 3, 13, 23, 2),
            RouteBinding("south", 2, 12, 22, 2),
            RouteBinding("west", 1, 11, 21, 2),
        ),
        queues=(
            QueueResource(10, "descriptor-2d-v2-fixture", "send", "east", 0, 2),
            QueueResource(11, "descriptor-2d-v2-fixture", "send", "west", 1, 2),
            QueueResource(12, "descriptor-2d-v2-fixture", "send", "south", 2, 2),
            QueueResource(13, "descriptor-2d-v2-fixture", "send", "north", 3, 2),
            QueueResource(20, "descriptor-2d-v2-fixture", "receive", "west", 0, 2),
            QueueResource(21, "descriptor-2d-v2-fixture", "receive", "east", 1, 2),
            QueueResource(22, "descriptor-2d-v2-fixture", "receive", "north", 2, 2),
            QueueResource(23, "descriptor-2d-v2-fixture", "receive", "south", 3, 2),
        ),
        tasks=(
            TaskResource(30, "descriptor-2d-v2-fixture", "send", 2),
            TaskResource(31, "descriptor-2d-v2-fixture", "receive", 2),
            TaskResource(32, "descriptor-2d-v2-fixture", "stage", 2),
        ),
        dsrs=(
            DsrResource(
                50,
                "descriptor-2d-v2-fixture",
                ("send_destination", "send_source"),
                2,
                True,
            ),
            DsrResource(
                51,
                "descriptor-2d-v2-fixture",
                ("receive_destination", "receive_source"),
                2,
                True,
            ),
        ),
        microthreads=(MicrothreadResource(60, "descriptor-2d-v2-fixture", "send", 2),),
        reserved_task_ids=(40,),
        permitted_storage_kinds=(
            "descriptor",
            "pack_buffer",
            "receive_buffer",
            "resident_value",
            "status",
            "terminal_slot",
            "transit_slot",
        ),
        permitted_entrypoints=("fixture-entrypoint",),
        permitted_state_machines=("strict-epoch-barrier",),
        max_pending_receives=2,
        max_payload_words=64,
        max_dynamic_dsd_words=64,
        max_pack_buffer_bytes=512,
        max_receive_buffer_bytes=512,
        max_transit_buffer_bytes=512,
        max_terminal_slot_bytes=512,
        max_descriptors_per_pe=128,
        max_descriptor_bytes_per_pe=512,
        total_local_memory_bytes=10_000,
    )


def _synthetic_image(
    profile: DeviceProgramProfile,
) -> CompiledImageContract:
    receipts = tuple(
        CompilerMemoryReceipt(
            pe=pe,
            code_bytes=1_000,
            static_data_bytes=4_000,
            stack_bytes=500,
            descriptor_bytes=500,
            remaining_bytes=4_000,
            total_bytes=10_000,
        )
        for pe in range(profile.mesh.pe_count)
    )
    return CompiledImageContract(
        profile_sha256=device_profile_sha256(profile),
        architecture_id=profile.architecture_id,
        sdk_identity=profile.sdk_identity,
        compiler_version="synthetic-test-no-compiler",
        normalized_command=("cslc", "synthetic-fixture.csl"),
        normalized_options=(),
        source_digests=(NamedDigest("synthetic-fixture.csl", _digest("source-v2")),),
        import_digests=(),
        parameters=(
            CompileParameter("mesh_height", "u16", str(profile.mesh.height)),
            CompileParameter("mesh_width", "u16", str(profile.mesh.width)),
        ),
        exports=("fixture_entry",),
        artifact_digests=(
            NamedDigest("synthetic-structure-ledger", _digest("ledger-v2")),
        ),
        complete_tree_sha256=_digest("synthetic-tree-v2"),
        entrypoint_template="fixture-entrypoint",
        state_machine_template="strict-epoch-barrier",
        actual_route_bindings=profile.route_bindings,
        actual_queues=profile.queues,
        actual_tasks=profile.tasks,
        actual_dsrs=profile.dsrs,
        actual_microthreads=profile.microthreads,
        memory_receipts=receipts,
        receipt_kind=TEST_RECEIPT_KIND,
        compile_receipt_sha256=None,
    )


def _plan(profile: DeviceProgramProfile) -> UniformDeviceLoweringPlan:
    return UniformDeviceLoweringPlan(
        backend_algorithm="descriptor-2d-v2-structural-fixture",
        descriptor_layout_version="descriptor-2d-v2-u32-layout",
        envelope_policy_id="exact-operation-ledger-v1",
        active_set_policy_id="all-active-v1",
        address_space="local",
        descriptor_scalar_type="u8",
        descriptor_record_bytes=32,
        alignment_bytes=4,
        routes=profile.route_bindings,
        send_task_id=30,
        receive_task_id=31,
        stage_task_id=32,
        send_dest_dsr_id=50,
        send_source_dsr_id=50,
        receive_dest_dsr_id=51,
        receive_source_dsr_id=51,
        send_ut_id=60,
    )


def _placement(
    profile: DeviceProgramProfile,
) -> tuple[CompileRectangle, tuple[RankCoordinateBinding, ...]]:
    rectangle = CompileRectangle(origin_x=17, origin_y=29, width=8, height=8)
    ranks = tuple(
        RankCoordinateBinding(
            rank=rank,
            logical_x=profile.mesh.coordinates(rank)[0],
            logical_y=profile.mesh.coordinates(rank)[1],
            fabric_x=17 + profile.mesh.coordinates(rank)[0],
            fabric_y=29 + profile.mesh.coordinates(rank)[1],
        )
        for rank in range(profile.mesh.pe_count)
    )
    return rectangle, ranks


def _pe_routes(
    device: DeviceSchedule, profile: DeviceProgramProfile
) -> tuple[PeRouteBinding, ...]:
    by_edge = {}
    for operation in device.operations:
        by_edge[(operation.sender_pe, operation.receiver_pe)] = PeRouteBinding(
            sender_pe=operation.sender_pe,
            receiver_pe=operation.receiver_pe,
            direction=operation.direction,
            color_id=operation.color_id,
            sender_output_queue=operation.sender_output_queue,
            receiver_input_queue=operation.receiver_input_queue,
            sender_route_template=(
                f"tx-{operation.direction}-color-{operation.color_id}"
            ),
            receiver_route_template=(
                f"rx-{operation.direction}-color-{operation.color_id}"
            ),
            owner=profile.owner,
        )
    return tuple(by_edge[key] for key in sorted(by_edge))


def _resource_ownership(
    device: DeviceSchedule, profile: DeviceProgramProfile
) -> tuple[PeResourceOwnership, ...]:
    profile_roles: dict[tuple[str, int], tuple[str, ...]] = {}
    for item in profile.queues:
        profile_roles[("queue", item.queue_id)] = (item.role,)
    for item in profile.tasks:
        profile_roles[("task", item.task_id)] = (item.role,)
    for item in profile.dsrs:
        profile_roles[("dsr", item.dsr_id)] = item.roles
    for item in profile.microthreads:
        profile_roles[("microthread", item.ut_id)] = (item.permitted_operation,)
    for item in profile.route_bindings:
        profile_roles[("color", item.color_id)] = (
            "route_receive",
            "route_send",
        )
    keys: set[tuple[int, str, int]] = set()
    for operation in device.operations:
        keys.update(
            {
                (operation.sender_pe, "color", operation.color_id),
                (operation.receiver_pe, "color", operation.color_id),
                (
                    operation.sender_pe,
                    "queue",
                    operation.sender_output_queue,
                ),
                (
                    operation.receiver_pe,
                    "queue",
                    operation.receiver_input_queue,
                ),
                (operation.sender_pe, "task", operation.send_task_id),
                (operation.receiver_pe, "task", operation.receive_task_id),
                (operation.receiver_pe, "task", operation.stage_task_id),
                (operation.sender_pe, "dsr", operation.send_dest_dsr_id),
                (operation.sender_pe, "dsr", operation.send_source_dsr_id),
                (
                    operation.receiver_pe,
                    "dsr",
                    operation.receive_dest_dsr_id,
                ),
                (
                    operation.receiver_pe,
                    "dsr",
                    operation.receive_source_dsr_id,
                ),
                (
                    operation.sender_pe,
                    "microthread",
                    operation.send_ut_id,
                ),
            }
        )
    return tuple(
        PeResourceOwnership(
            pe=pe,
            resource_kind=kind,
            resource_id=resource_id,
            owner_kind="backend",
            owner=profile.owner,
            roles=profile_roles[(kind, resource_id)],
            schedule_allocatable=True,
        )
        for pe, kind, resource_id in sorted(keys)
    )


def _descriptor_layout(device: DeviceSchedule) -> DescriptorLayout:
    return DescriptorLayout(
        layout_id=device.descriptor_layout_version,
        record_size_bytes=32,
        alignment_bytes=4,
        storage_scalar_type="u8",
        fields=(
            DescriptorField("abstract_batch_index", "abstract_batch_index", 0, "u32le"),
            DescriptorField("epoch", "epoch", 4, "u32le"),
            DescriptorField("slot", "slot", 8, "u32le"),
            DescriptorField("receiver_rank", "receiver_rank", 12, "u32le"),
            DescriptorField("payload_words", "payload_words", 16, "u32le"),
            DescriptorField(
                "send_buffer_byte_offset",
                "send_buffer_byte_offset",
                20,
                "u32le",
            ),
            DescriptorField(
                "receive_buffer_byte_offset",
                "receive_buffer_byte_offset",
                24,
                "u32le",
            ),
        ),
    )


def _source_values(schedule: ScheduleIR) -> tuple[SourceValueV2, ...]:
    return tuple(
        SourceValueV2(
            value_id=demand.value_id,
            words=tuple(
                0x10000000 | (demand.value_id << 8) | (index + 1)
                for index in range(demand.payload_words)
            ),
        )
        for demand in schedule.workload.demands
    )


def build_conformance_fixture_v2(kind: str) -> ConformanceFixtureV2:
    """Build one exact synthetic line, branch, or congested host fixture."""

    if kind not in CONFORMANCE_KINDS:
        raise ValueError(f"kind must be one of {CONFORMANCE_KINDS}")
    logical, abstract = _logical_fixture(kind)
    profile = _device_profile(logical.workload.mesh)
    image = _synthetic_image(profile)
    device = lower_schedule_structure(
        logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        plan=_plan(profile),
        provenance_digests=(
            NamedDigest("descriptor-2d-v2-fixture", _digest(f"fixture:{kind}")),
        ),
    )
    rectangle, ranks = _placement(profile)
    contract = build_device_execution_contract(
        device,
        device_profile=profile,
        image_contract=image,
        contract_id=f"synthetic-{kind}-descriptor-2d-v2-contract",
        owner=profile.owner,
        compile_rectangle=rectangle,
        rank_coordinates=ranks,
        pe_routes=_pe_routes(device, profile),
        resource_ownership=_resource_ownership(device, profile),
        descriptor_layout=_descriptor_layout(device),
        provenance_digests=(
            NamedDigest(
                "descriptor-2d-v2-execution-fixture",
                _digest(f"execution:{kind}"),
            ),
        ),
    )
    sources = _source_values(logical)
    binding = lower_descriptor_program_v2(
        logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        device_schedule=device,
        execution_contract=contract,
        source_values=sources,
    )
    return ConformanceFixtureV2(
        kind=kind,
        logical_schedule=logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        device_schedule=device,
        execution_contract=contract,
        source_values=sources,
        binding=binding,
    )
