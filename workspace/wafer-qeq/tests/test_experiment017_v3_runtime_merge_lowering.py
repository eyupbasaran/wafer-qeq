"""Source-level lowering gates for the Experiment017 strict-pair merges.

These tests use a synthetic device image contract. They do not compile CSL,
run Fabric Simulator, or establish physical WSE-3 behavior.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pytest

from waferqeq_compiler.device_ir import NamedDigest
from waferqeq_compiler.device_lower import lower_schedule_structure
from waferqeq_compiler.device_verify import verify_device_schedule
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


ROOT = Path(__file__).resolve().parents[1]
DEVICE_TEST_PATH = ROOT / "tests" / "test_device_lower.py"
SPEC = importlib.util.spec_from_file_location(
    "experiment017_device_test_support",
    DEVICE_TEST_PATH,
)
assert SPEC is not None and SPEC.loader is not None
device_support = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = device_support
SPEC.loader.exec_module(device_support)


def _strict_pair_fixture(state: str) -> tuple[ScheduleIR, AbstractProfile]:
    abstract = AbstractProfile(
        profile_id=f"experiment017-strict-pair-{state.lower()}-lowering-v1",
        slots_per_epoch=1,
        max_batch_words=4,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=8,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(width=3, height=3),
        demands=(
            ValueDemand(0, 4, (0, 4), 2),
            ValueDemand(1, 5, (0, 5), 2),
        ),
        label=f"experiment017-strict-pair-{state.lower()}-lowering",
        provenance=(("scope", "synthetic-structural-test-only"),),
    )
    if state == "II":
        trees = (
            MulticastTree(0, 4, (0, 4), ((1, 0), (4, 1))),
            MulticastTree(1, 5, (0, 5), ((1, 0), (2, 1), (5, 2))),
        )
        batches = (
            TransferBatch(0, 0, 4, 1, (0,)),
            TransferBatch(0, 0, 5, 2, (1,)),
            TransferBatch(1, 0, 2, 1, (1,)),
            TransferBatch(2, 0, 1, 0, (0, 1)),
        )
    elif state == "AA":
        trees = (
            MulticastTree(0, 4, (0, 4), ((3, 0), (4, 3))),
            MulticastTree(1, 5, (0, 5), ((3, 0), (4, 3), (5, 4))),
        )
        batches = (
            TransferBatch(0, 0, 5, 4, (1,)),
            TransferBatch(1, 0, 4, 3, (0, 1)),
            TransferBatch(2, 0, 3, 0, (0, 1)),
        )
    else:
        raise AssertionError(state)
    return (
        ScheduleIR(
            workload=workload,
            trees=trees,
            batches=batches,
            abstract_profile_sha256=abstract_profile_sha256(abstract),
            algorithm=f"experiment017-strict-pair-{state.lower()}-fixture",
            provenance=(("scope", "synthetic-structural-test-only"),),
        ),
        abstract,
    )


def _lower_strict_pair(state: str):
    logical, abstract = _strict_pair_fixture(state)
    profile = device_support._device_profile(logical.workload.mesh)
    image = device_support._synthetic_image(profile)
    device = lower_schedule_structure(
        logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        plan=device_support._plan(profile),
        provenance_digests=(
            NamedDigest(
                "fixture-generator",
                device_support._digest(
                    f"experiment017-strict-pair-{state.lower()}"
                ),
            ),
        ),
    )
    return device, logical, abstract, profile, image


@pytest.mark.parametrize("state", ["II", "AA"])
def test_source_distinct_merge_schedules_lower_and_verify(state: str) -> None:
    device, logical, abstract, profile, image = _lower_strict_pair(state)
    report = verify_device_schedule(
        device,
        logical_schedule=logical,
        abstract_profile=abstract,
        device_profile=profile,
        image_contract=image,
        allow_synthetic_test_fixture=True,
    )
    assert report.operation_count == len(logical.batches)
    assert not report.image_binding_verified
    assert not report.simulator_launch_eligible

    packed = tuple(
        operation
        for operation in device.operations
        if len(operation.pack_lanes) == 2
    )
    assert packed
    allocations = {
        allocation.storage_id: allocation
        for allocation in device.storage_allocations
    }
    if state == "II":
        assert len(packed) == 1
        assert packed[0].sender_pe == 1
        assert {
            allocations[lane.source_storage_id].kind
            for lane in packed[0].pack_lanes
        } == {"transit_slot"}
    else:
        assert len(packed) == 2
        assert packed[0].sender_pe == 4
        assert [
            allocations[lane.source_storage_id].kind
            for lane in packed[0].pack_lanes
        ] == ["resident_value", "transit_slot"]
        assert packed[1].sender_pe == 3
        assert {
            allocations[lane.source_storage_id].kind
            for lane in packed[1].pack_lanes
        } == {"transit_slot"}
