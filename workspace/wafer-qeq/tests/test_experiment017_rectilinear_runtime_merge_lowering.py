"""Core-wide synthetic DeviceScheduleIR lowering gates for Experiment 017.

These tests lower exact abstract schedules through synthetic image contracts.
They do not generate or compile CSL, execute a runtime or Fabric Simulator,
establish device legality, or establish physical WSE-3 behavior.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import importlib.util
import os
from pathlib import Path
import sys
from typing import Any

import pytest

from waferqeq_compiler.device_ir import DEVICE_NONCLAIMS, NamedDigest
from waferqeq_compiler.device_lower import (
    STRUCTURAL_LOWERING_NONCLAIMS,
    lower_schedule_structure,
)
from waferqeq_compiler.device_verify import verify_device_schedule
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
)
from waferqeq_compiler.lexicographic_fixed_tree import (
    solve_fixed_tree_lexicographic_exhaustive,
)


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "rectilinear_strict_pair_family_contract_v1.py"
)
DEVICE_TEST_PATH = ROOT / "tests" / "test_device_lower.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


contract = _load(
    "experiment017_rectilinear_device_contract_v1",
    CONTRACT_PATH,
)
device_support = _load(
    "experiment017_rectilinear_device_test_support",
    DEVICE_TEST_PATH,
)

MEMBERS_BY_ID = {
    member["member_id"]: member for member in contract.REGISTRY["members"]
}
CORE_MEMBERS = tuple(
    MEMBERS_BY_ID[member_id]
    for member_id in contract.CONFIRMATORY_CORE_IDS
)
ALL_MEMBERS = tuple(contract.REGISTRY["members"])
SYNTHETIC_FALSE_CLAIMS = {
    "csl_source_generated": False,
    "compiler_origin_verified": False,
    "compiled_image_binding_verified": False,
    "runtime_execution_verified": False,
    "fabric_simulator_execution_verified": False,
    "fabric_simulator_cycle_count_claimed": False,
    "device_legality_claimed": False,
    "physical_wse3_execution_verified": False,
    "physical_wse3_performance_claimed": False,
    "evidence_eligible": False,
}


def _coordinate_to_pe(width: int, coordinate: list[int]) -> int:
    return coordinate[1] * width + coordinate[0]


def _state_trees(
    member: dict[str, Any],
    state: str,
) -> tuple[MulticastTree, ...]:
    assert state in {"II", "AA"}
    width = member["canonical_template_mesh"]["width"]
    consumer = _coordinate_to_pe(width, member["terminals"]["consumer"])
    trees = []
    for role in range(2):
        role_name = f"role{role}"
        root = _coordinate_to_pe(
            width,
            member["terminals"][f"{role_name}_source"],
        )
        path = member["paths"][role_name][state[role]]
        edges = tuple(
            sorted(
                (
                    _coordinate_to_pe(width, edge[0]),
                    _coordinate_to_pe(width, edge[1]),
                )
                for edge in path["directed_edges"]
            )
        )
        trees.append(
            MulticastTree(
                value_id=role,
                root_pe=root,
                terminal_pes=tuple(sorted((root, consumer))),
                edges=edges,
            )
        )
    return tuple(trees)


def _workload(
    member: dict[str, Any],
    payload_words: int,
) -> WorkloadIR:
    dimensions = member["canonical_template_mesh"]
    width = dimensions["width"]
    consumer = _coordinate_to_pe(width, member["terminals"]["consumer"])
    demands = []
    for role in range(2):
        root = _coordinate_to_pe(
            width,
            member["terminals"][f"role{role}_source"],
        )
        demands.append(
            ValueDemand(
                value_id=role,
                source_pe=root,
                terminal_pes=tuple(sorted((root, consumer))),
                payload_words=payload_words,
            )
        )
    parameters = member["parameters"]
    return WorkloadIR(
        mesh=MeshSpec(
            width=width,
            height=dimensions["height"],
        ),
        demands=tuple(demands),
        label=(
            "experiment017-rectilinear-device-lowering-"
            f"a{parameters['a']}-b{parameters['b']}-"
            f"c{parameters['c']}-p{payload_words}"
        ),
        provenance=(("scope", "synthetic-structural-test-only"),),
    )


def _abstract_profile(
    member: dict[str, Any],
    payload_words: int,
) -> AbstractProfile:
    parameters = member["parameters"]
    return AbstractProfile(
        profile_id=(
            "experiment017-rectilinear-device-lowering-"
            f"a{parameters['a']}-b{parameters['b']}-"
            f"c{parameters['c']}-p{payload_words}-capacity-2p"
        ),
        slots_per_epoch=1,
        max_batch_words=2 * payload_words,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=4 * payload_words,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )


def _lower_case(
    member: dict[str, Any],
    payload_words: int,
    state: str,
):
    workload = _workload(member, payload_words)
    abstract = _abstract_profile(member, payload_words)
    solved = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        _state_trees(member, state),
        abstract,
    )
    assert solved.status == "optimal"
    assert solved.schedule is not None
    assert solved.verification is not None
    logical = solved.schedule
    device_profile = device_support._device_profile(workload.mesh)
    image = device_support._synthetic_image(device_profile)
    case_digest = hashlib.sha256(
        (
            f"{member['member_id']}-p{payload_words}-"
            f"capacity-2p-{state}"
        ).encode("ascii")
    ).hexdigest()
    device = lower_schedule_structure(
        logical,
        abstract_profile=abstract,
        device_profile=device_profile,
        image_contract=image,
        plan=device_support._plan(device_profile),
        provenance_digests=(
            NamedDigest(
                "rectilinear-member",
                contract.sha256_hex(member),
            ),
            NamedDigest("synthetic-lowering-case", case_digest),
        ),
    )
    report = verify_device_schedule(
        device,
        logical_schedule=logical,
        abstract_profile=abstract,
        device_profile=device_profile,
        image_contract=image,
        allow_synthetic_test_fixture=True,
    )
    return device, logical, report


def _assert_lowering_case(
    member: dict[str, Any],
    payload_words: int,
    state: str,
) -> None:
    device, logical, report = _lower_case(
        member,
        payload_words,
        state,
    )
    a = member["parameters"]["a"]
    b = member["parameters"]["b"]
    c = member["parameters"]["c"]
    expected_operation_count = (
        a + b + 2 * c if state == "II" else a + b + c
    )
    expected_packed_count = a if state == "II" else a + c

    assert report.scope == (
        "wse-device-structure-v2-synthetic-test-fixture"
    )
    assert report.operation_count == expected_operation_count
    assert report.operation_count == len(logical.batches)
    assert report.maximum_payload_words == 2 * payload_words
    assert report.terminal_slot_count == 4
    assert report.compiler_receipt_verified is False
    assert report.image_binding_verified is False
    assert report.simulator_launch_eligible is False
    assert report.nonclaims == DEVICE_NONCLAIMS

    allocations = {
        allocation.storage_id: allocation
        for allocation in device.storage_allocations
    }
    packed = tuple(
        operation
        for operation in device.operations
        if len(operation.pack_lanes) == 2
    )
    assert len(packed) == expected_packed_count
    assert all(
        tuple(lane.value_id for lane in operation.pack_lanes) == (0, 1)
        for operation in packed
    )
    assert all(
        tuple(lane.word_count for lane in operation.pack_lanes)
        == (payload_words, payload_words)
        for operation in packed
    )
    assert all(
        tuple(lane.batch_word_offset for lane in operation.pack_lanes)
        == (0, payload_words)
        for operation in packed
    )
    assert all(
        operation.payload_words == 2 * payload_words
        for operation in packed
    )

    source_kind_distribution = Counter(
        tuple(
            allocations[lane.source_storage_id].kind
            for lane in operation.pack_lanes
        )
        for operation in packed
    )
    destination_kind_distribution = Counter(
        tuple(lane.destination_kind for lane in operation.pack_lanes)
        for operation in packed
    )
    direction_distribution = Counter(
        operation.direction for operation in packed
    )
    if state == "II":
        assert source_kind_distribution == {
            ("transit_slot", "transit_slot"): a,
        }
        assert direction_distribution == {"west": a}
    else:
        assert source_kind_distribution == {
            ("resident_value", "transit_slot"): 1,
            ("transit_slot", "transit_slot"): a + c - 1,
        }
        assert direction_distribution == {"north": c, "west": a}
        local_plus_transit = tuple(
            operation
            for operation in packed
            if tuple(
                allocations[lane.source_storage_id].kind
                for lane in operation.pack_lanes
            )
            == ("resident_value", "transit_slot")
        )
        assert len(local_plus_transit) == 1
        assert (
            local_plus_transit[0].sender_pe
            == logical.workload.demands[0].source_pe
        )
    assert destination_kind_distribution[("terminal", "terminal")] == 1
    assert (
        destination_kind_distribution[("transit", "transit")]
        == expected_packed_count - 1
    )
    assert sum(destination_kind_distribution.values()) == expected_packed_count


def test_rectilinear_device_gate_claim_boundary_is_explicit() -> None:
    assert SYNTHETIC_FALSE_CLAIMS == {
        "csl_source_generated": False,
        "compiler_origin_verified": False,
        "compiled_image_binding_verified": False,
        "runtime_execution_verified": False,
        "fabric_simulator_execution_verified": False,
        "fabric_simulator_cycle_count_claimed": False,
        "device_legality_claimed": False,
        "physical_wse3_execution_verified": False,
        "physical_wse3_performance_claimed": False,
        "evidence_eligible": False,
    }
    assert STRUCTURAL_LOWERING_NONCLAIMS == (
        "no CSL source or executable is generated",
        "no compiler-origin or compiled-image binding is established",
        "no Fabric Simulator execution or cycle count is represented",
        "no physical WSE-3 timing, power, or performance is established",
    )
    assert DEVICE_NONCLAIMS == (
        "no Fabric Simulator execution is represented",
        "no physical WSE-3 timing, power, or performance is established",
        "static verification alone is not a device-legality claim",
    )


def test_rectilinear_core_is_exactly_36_registered_parents() -> None:
    assert len(CORE_MEMBERS) == 36
    assert tuple(
        member["member_id"] for member in CORE_MEMBERS
    ) == contract.CONFIRMATORY_CORE_IDS
    assert all(
        member["confirmatory_core_member"] is True
        for member in CORE_MEMBERS
    )


@pytest.mark.parametrize("state", ("II", "AA"))
@pytest.mark.parametrize("payload_words", (1, 2))
@pytest.mark.parametrize(
    "member",
    CORE_MEMBERS,
    ids=lambda member: member["member_id"],
)
def test_all_rectilinear_core_merges_lower_and_verify(
    member: dict[str, Any],
    payload_words: int,
    state: str,
) -> None:
    _assert_lowering_case(member, payload_words, state)


@pytest.mark.skipif(
    os.environ.get("WAFERQEQ_RUN_RECTILINEAR_DEVICE_ALL112") != "1",
    reason=(
        "explicit manual all-112 gate; set "
        "WAFERQEQ_RUN_RECTILINEAR_DEVICE_ALL112=1"
    ),
)
def test_all_112_rectilinear_parents_manual_gate() -> None:
    for member in ALL_MEMBERS:
        for payload_words in (1, 2):
            for state in ("II", "AA"):
                try:
                    _assert_lowering_case(
                        member,
                        payload_words,
                        state,
                    )
                except Exception as error:
                    raise AssertionError(
                        f"{member['member_id']} p={payload_words} "
                        f"state={state} failed"
                    ) from error
