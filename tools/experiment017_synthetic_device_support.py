"""Experiment 017 synthetic device support for structural development lowering.

The objects built here reproduce the narrow fixture contract used by the
device-lowering conformance tests.  They are host-side structural scaffolding:
they do not generate CSL, authenticate compiler output, execute a runtime or
Fabric Simulator, establish device legality, or establish physical WSE-3
behavior or performance.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib

from waferqeq_compiler.device_codec import device_profile_sha256
from waferqeq_compiler.device_ir import (
    TEST_RECEIPT_KIND,
    AddressSpaceResource,
    CompileParameter,
    CompiledImageContract,
    CompilerMemoryReceipt,
    DeviceProgramProfile,
    DsrResource,
    MicrothreadResource,
    NamedDigest,
    QueueResource,
    RouteBinding,
    ScalarType,
    TaskResource,
)
from waferqeq_compiler.device_lower import UniformDeviceLoweringPlan
from waferqeq_compiler.ir import MeshSpec


DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE = (
    "wse-device-structure-v2-synthetic-test-fixture"
)
DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS = (
    "no CSL source or executable is generated",
    "no compiler-origin or compiled-image binding is established",
    "no runtime or Fabric Simulator execution is represented",
    "no device-legality claim is established",
    "no physical WSE-3 behavior or performance is established",
)


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _device_profile(mesh: MeshSpec) -> DeviceProgramProfile:
    return DeviceProgramProfile(
        profile_id="device-lowering-synthetic-profile",
        owner="fixture-backend",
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
            QueueResource(10, "fixture-backend", "send", "east", 0, 2),
            QueueResource(11, "fixture-backend", "send", "west", 1, 2),
            QueueResource(12, "fixture-backend", "send", "south", 2, 2),
            QueueResource(13, "fixture-backend", "send", "north", 3, 2),
            QueueResource(20, "fixture-backend", "receive", "west", 0, 2),
            QueueResource(21, "fixture-backend", "receive", "east", 1, 2),
            QueueResource(22, "fixture-backend", "receive", "north", 2, 2),
            QueueResource(23, "fixture-backend", "receive", "south", 3, 2),
        ),
        tasks=(
            TaskResource(30, "fixture-backend", "send", 2),
            TaskResource(31, "fixture-backend", "receive", 2),
            TaskResource(32, "fixture-backend", "stage", 2),
        ),
        dsrs=(
            DsrResource(
                50,
                "fixture-backend",
                ("send_destination", "send_source"),
                2,
                True,
            ),
            DsrResource(
                51,
                "fixture-backend",
                ("receive_destination", "receive_source"),
                2,
                True,
            ),
        ),
        microthreads=(MicrothreadResource(60, "fixture-backend", "send", 2),),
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
        source_digests=(
            NamedDigest("synthetic-fixture.csl", _digest("source")),
        ),
        import_digests=(),
        parameters=(
            CompileParameter("mesh_height", "u16", str(profile.mesh.height)),
            CompileParameter("mesh_width", "u16", str(profile.mesh.width)),
        ),
        exports=("fixture_entry",),
        artifact_digests=(
            NamedDigest("synthetic-structure-ledger", _digest("ledger")),
        ),
        complete_tree_sha256=_digest("synthetic-tree"),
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


def _lowering_plan(
    profile: DeviceProgramProfile,
) -> UniformDeviceLoweringPlan:
    return UniformDeviceLoweringPlan(
        backend_algorithm="structural-uniform-route-fixture-v1",
        descriptor_layout_version="opaque-32-byte-fixture-v0",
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


@dataclass(frozen=True, slots=True)
class DevelopmentSyntheticDeviceSupport:
    """Frozen inputs for synthetic-only structural lowering and verification."""

    mesh: MeshSpec
    device_profile: DeviceProgramProfile
    image_contract: CompiledImageContract
    lowering_plan: UniformDeviceLoweringPlan
    scope: str = DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
    evidence_eligible: bool = False
    nonclaims: tuple[str, ...] = DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS

    def __post_init__(self) -> None:
        if type(self.mesh) is not MeshSpec:
            raise TypeError("mesh must be an exact MeshSpec")
        MeshSpec.__post_init__(self.mesh)
        if type(self.device_profile) is not DeviceProgramProfile:
            raise TypeError("device_profile must be an exact DeviceProgramProfile")
        if type(self.image_contract) is not CompiledImageContract:
            raise TypeError(
                "image_contract must be an exact CompiledImageContract"
            )
        if type(self.lowering_plan) is not UniformDeviceLoweringPlan:
            raise TypeError(
                "lowering_plan must be an exact UniformDeviceLoweringPlan"
            )
        DeviceProgramProfile.__post_init__(self.device_profile)
        CompiledImageContract.__post_init__(self.image_contract)
        UniformDeviceLoweringPlan.__post_init__(self.lowering_plan)
        if self.device_profile.mesh != self.mesh:
            raise ValueError("device profile is bound to a different mesh")
        if (
            self.image_contract.profile_sha256
            != device_profile_sha256(self.device_profile)
        ):
            raise ValueError("synthetic image is bound to a different profile")
        if self.image_contract.receipt_kind != TEST_RECEIPT_KIND:
            raise ValueError("development support requires a synthetic receipt")
        if self.image_contract.compile_receipt_sha256 is not None:
            raise ValueError("synthetic support cannot name a compiler receipt")
        for actual, expected in (
            (
                self.image_contract.actual_route_bindings,
                self.device_profile.route_bindings,
            ),
            (self.image_contract.actual_queues, self.device_profile.queues),
            (self.image_contract.actual_tasks, self.device_profile.tasks),
            (self.image_contract.actual_dsrs, self.device_profile.dsrs),
            (
                self.image_contract.actual_microthreads,
                self.device_profile.microthreads,
            ),
        ):
            if actual != expected:
                raise ValueError(
                    "synthetic image resource ledger differs from its profile"
                )
        if self.lowering_plan.routes != self.device_profile.route_bindings:
            raise ValueError("lowering plan routes differ from the profile")
        if self.scope != DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE:
            raise ValueError("synthetic support scope is invalid")
        if self.evidence_eligible is not False:
            raise ValueError("synthetic device support is never evidence eligible")
        if self.nonclaims != DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS:
            raise ValueError("synthetic support nonclaims are invalid")


def build_development_synthetic_device_support(
    mesh: MeshSpec,
) -> DevelopmentSyntheticDeviceSupport:
    """Build deterministic synthetic-only support for one exact mesh."""

    if type(mesh) is not MeshSpec:
        raise TypeError("mesh must be an exact MeshSpec")
    MeshSpec.__post_init__(mesh)
    profile = _device_profile(mesh)
    return DevelopmentSyntheticDeviceSupport(
        mesh=mesh,
        device_profile=profile,
        image_contract=_synthetic_image(profile),
        lowering_plan=_lowering_plan(profile),
    )


__all__ = [
    "DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS",
    "DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE",
    "DevelopmentSyntheticDeviceSupport",
    "build_development_synthetic_device_support",
]
