from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from waferqeq_compiler.codec import (
    decode_abstract_profile_bytes,
    encode_abstract_profile_bytes,
)
from waferqeq_compiler.ir import abstract_profile_record


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "construction_contract_v1.py"
)
SPEC = importlib.util.spec_from_file_location(
    "experiment017_construction_scalars_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
contract = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = contract
SPEC.loader.exec_module(contract)


def test_pressure_profiles_are_exact_nested_and_payload_safe() -> None:
    tight = contract.pressure_profile_record_v1(
        payload_words=4,
        tier="tight",
    )
    knee = contract.pressure_profile_record_v1(
        payload_words=4,
        tier="knee",
    )
    loose = contract.pressure_profile_record_v1(
        payload_words=4,
        tier="loose",
    )
    assert [
        (
            profile["slots_per_epoch"],
            profile["max_batch_words"],
            profile["max_outgoing_batches_per_pe_slot"],
            profile["max_incoming_batches_per_pe_slot"],
            profile["max_resident_words_per_pe"],
        )
        for profile in (tight, knee, loose)
    ] == [
        (1, 4, 1, 1, 4),
        (2, 8, 1, 1, 8),
        (4, 16, 2, 2, 16),
    ]
    assert all(profile["max_batch_words"] >= 4 for profile in (tight, knee, loose))
    assert tight["resource_capacities"] == {
        "receiver:recv0": 1,
        "sender:send0": 1,
    }
    assert loose["resource_capacities"] == {
        "receiver:recv0": 1,
        "receiver:recv1": 1,
        "sender:send0": 1,
        "sender:send1": 1,
    }
    for profile_record in (tight, knee, loose):
        payload = json.dumps(
            profile_record,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
        profile = decode_abstract_profile_bytes(payload)
        assert abstract_profile_record(profile) == profile_record
        assert encode_abstract_profile_bytes(profile) == payload


@pytest.mark.parametrize(
    ("width", "height", "expected"),
    (
        (2, 3, (3, 1, 2)),
        (3, 3, (4, 1, 3)),
        (4, 3, (5, 1, 4)),
        (8, 8, (14, 4, 10)),
    ),
)
def test_span_thresholds_are_exact(
    width: int,
    height: int,
    expected: tuple[int, int, int],
) -> None:
    record = contract.span_threshold_record_v1(width=width, height=height)
    assert (
        record["manhattan_diameter"],
        record["local_maximum"],
        record["global_minimum"],
    ) == expected


def test_span_predicates_have_exact_boundaries_and_mixed_r1_support() -> None:
    assert contract.span_predicate_v1(
        width=2,
        height=3,
        tier="local",
        remote_terminals_per_value=1,
        focal_distances=((1,), (1,)),
    )
    assert not contract.span_predicate_v1(
        width=2,
        height=3,
        tier="local",
        remote_terminals_per_value=1,
        focal_distances=((1,), (2,)),
    )
    assert contract.span_predicate_v1(
        width=2,
        height=3,
        tier="global",
        remote_terminals_per_value=1,
        focal_distances=((2,), (3,)),
    )
    assert contract.span_predicate_v1(
        width=2,
        height=3,
        tier="mixed",
        remote_terminals_per_value=1,
        focal_distances=((1,), (2,)),
    )
    assert not contract.span_predicate_v1(
        width=2,
        height=3,
        tier="mixed",
        remote_terminals_per_value=1,
        focal_distances=((2,), (3,)),
    )


@pytest.mark.parametrize(
    ("value_count", "expected"),
    (
        (4, (0, 1, 2)),
        (8, (0, 2, 4)),
        (16, (0, 5, 10)),
    ),
)
def test_background_counts_are_exact(
    value_count: int,
    expected: tuple[int, int, int],
) -> None:
    assert (
        tuple(
            contract.background_value_count_v1(
                value_count=value_count,
                tier=tier,
            )
            for tier in contract.BACKGROUND_TIERS
        )
        == expected
    )


def test_value_count_two_rejects_collapsed_nonzero_background_levels() -> None:
    assert contract.background_value_count_v1(
        value_count=2,
        tier="zero",
    ) == 0
    for tier in ("one-third", "two-thirds"):
        with pytest.raises(
            contract.ConstructionContractV1Error,
            match="requires at least one nonfocal value",
        ):
            contract.background_value_count_v1(
                value_count=2,
                tier=tier,
            )


def test_background_partition_is_complete_disjoint_and_deterministic() -> None:
    digest = "12" * 32
    first = contract.background_role_partition_v1(
        cluster_seed_sha256=digest,
        value_count=16,
        tier="two-thirds",
    )
    second = contract.background_role_partition_v1(
        cluster_seed_sha256=digest,
        value_count=16,
        tier="two-thirds",
    )
    assert first == second
    active = set(first["active_background_role_ordinals"])
    passive = set(first["passive_nonfocal_role_ordinals"])
    assert not active & passive
    assert active | passive == set(range(2, 16))
    assert len(active) == 10
    assert first["focal_role_ordinals"] == [0, 1]


def test_background_partition_is_cluster_stable_across_parent_and_child() -> None:
    cluster_seed = "56" * 32
    parent = contract.construction_scalar_record_v1(
        case_plan_sha256="11" * 32,
        cluster_seed_sha256=cluster_seed,
        width=4,
        height=3,
        value_count=8,
        remote_terminals_per_value=2,
        payload_words=1,
        resource_pressure="tight",
        source_terminal_span="mixed",
        background_load="one-third",
    )
    child = contract.construction_scalar_record_v1(
        case_plan_sha256="22" * 32,
        cluster_seed_sha256=cluster_seed,
        width=3,
        height=4,
        value_count=8,
        remote_terminals_per_value=2,
        payload_words=1,
        resource_pressure="tight",
        source_terminal_span="mixed",
        background_load="one-third",
    )
    assert parent["case_plan_sha256"] != child["case_plan_sha256"]
    assert parent["background"] == child["background"]


def test_background_partition_is_pythonhashseed_independent() -> None:
    script = (
        "import importlib.util,json,pathlib,sys;"
        f"p=pathlib.Path({str(MODULE_PATH)!r});"
        "s=importlib.util.spec_from_file_location('c',p);"
        "m=importlib.util.module_from_spec(s);sys.modules[s.name]=m;"
        "s.loader.exec_module(m);"
        "print(json.dumps(m.background_role_partition_v1("
        "cluster_seed_sha256='34'*32,value_count=128,tier='one-third'),"
        "sort_keys=True,separators=(',',':')))"
    )
    outputs = []
    for seed in ("0", "1", "999"):
        environment = {"PYTHONHASHSEED": seed, "PYTHONDONTWRITEBYTECODE": "1"}
        completed = subprocess.run(
            [sys.executable, "-c", script],
            cwd=ROOT,
            env=environment,
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        outputs.append(completed.stdout)
    assert len(set(outputs)) == 1
    assert json.loads(outputs[0])["active_background_count"] == 42


@pytest.mark.parametrize(
    ("value_count", "remote", "minimum", "passed"),
    (
        (2, 1, 2, True),
        (4, 3, 12, True),
        (8, 2, 16, True),
        (8, 3, 24, False),
    ),
)
def test_exact_oracle_event_lower_bound_is_exact(
    value_count: int,
    remote: int,
    minimum: int,
    passed: bool,
) -> None:
    record = contract.exact_oracle_event_cap_record_v1(
        value_count=value_count,
        remote_terminals_per_value=remote,
    )
    assert record["minimum_tree_event_count"] == minimum
    assert record["necessary_bound_passed"] is passed
    assert record["sufficient_feasibility_claimed"] is False


def test_scalar_record_is_outcome_free_and_failure_order_is_exact() -> None:
    record = contract.construction_scalar_record_v1(
        case_plan_sha256="ab" * 32,
        cluster_seed_sha256="cd" * 32,
        width=4,
        height=3,
        value_count=8,
        remote_terminals_per_value=2,
        payload_words=4,
        resource_pressure="knee",
        source_terminal_span="mixed",
        background_load="one-third",
    )
    assert record["failure_precedence"] == list(contract.FAILURE_PRECEDENCE)
    minimum_index = contract.FAILURE_PRECEDENCE.index(
        "oracle-minimum-event-bound-exceeded"
    )
    presence_index = contract.FAILURE_PRECEDENCE.index(
        "candidate-family-presence-failed"
    )
    final_cap_index = contract.FAILURE_PRECEDENCE.index(
        "oracle-candidate-state-event-cap-exceeded"
    )
    equivariance_index = contract.FAILURE_PRECEDENCE.index(
        "candidate-equivariance-failed"
    )
    assert (minimum_index, presence_index, final_cap_index, equivariance_index) == (
        minimum_index,
        minimum_index + 1,
        minimum_index + 2,
        minimum_index + 3,
    )
    assert record["exact_oracle_event_bound"]["necessary_bound_passed"] is True
    assert record["span"]["predicate_requires_bound_source_terminal_groups"] is True
    encoded = json.dumps(record, sort_keys=True)
    assert not any(
        token in encoded
        for token in (
            '"cycles"',
            '"objective"',
            '"oracle_label"',
            '"schedule"',
            '"wall_time"',
        )
    )
    assert all(
        record[field] is False
        for field in (
            "placement_constructed",
            "tree_constructed",
            "schedule_constructed",
            "optimizer_executed",
            "simulator_or_device_used",
            "evidence_eligible",
        )
    )



def test_scalar_record_binds_background_treatment_and_remote_cardinality() -> None:
    arguments = {
        "case_plan_sha256": "ab" * 32,
        "cluster_seed_sha256": "cd" * 32,
        "width": 4,
        "height": 3,
        "value_count": 8,
        "remote_terminals_per_value": 2,
        "payload_words": 4,
        "resource_pressure": "knee",
        "source_terminal_span": "mixed",
        "background_load": "one-third",
    }
    record = contract.construction_scalar_record_v1(**arguments)
    assert record["background"]["tier"] == "one-third"
    assert record["background"]["formula_id"] == (
        "a2-cp-v3-background-count-ceil-v1"
    )
    assert record["background"]["partition"] == contract.background_role_partition_v1(
        cluster_seed_sha256="cd" * 32,
        value_count=8,
        tier="one-third",
    )

    impossible = dict(arguments)
    impossible["remote_terminals_per_value"] = 12
    with pytest.raises(contract.ConstructionContractV1Error):
        contract.construction_scalar_record_v1(**impossible)
@pytest.mark.parametrize(
    ("function_name", "arguments"),
    (
        ("pressure_profile_record_v1", {"payload_words": 0, "tier": "tight"}),
        ("pressure_profile_record_v1", {"payload_words": 1, "tier": "unknown"}),
        ("span_threshold_record_v1", {"width": 2, "height": 1}),
        (
            "span_predicate_v1",
            {
                "width": 2,
                "height": 3,
                "tier": "mixed",
                "remote_terminals_per_value": 2,
                "focal_distances": ((1,), (1, 2)),
            },
        ),
        ("background_value_count_v1", {"value_count": 1, "tier": "zero"}),
        (
            "background_role_partition_v1",
            {
                "cluster_seed_sha256": "AB" * 32,
                "value_count": 4,
                "tier": "zero",
            },
        ),
        (
            "construction_scalar_record_v1",
            {
                "case_plan_sha256": "ab" * 32,
                "cluster_seed_sha256": "cd" * 32,
                "width": 4,
                "height": 3,
                "value_count": 4,
                "remote_terminals_per_value": 1,
                "payload_words": 1,
                "resource_pressure": "tight",
                "source_terminal_span": "unknown",
                "background_load": "zero",
            },
        ),
    ),
)
def test_scalar_contract_rejects_invalid_domains(
    function_name: str,
    arguments: dict[str, object],
) -> None:
    with pytest.raises(contract.ConstructionContractV1Error):
        getattr(contract, function_name)(**arguments)
