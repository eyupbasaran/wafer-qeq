from __future__ import annotations

import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "packing_matched_control_contract_v1.py"
)
SPEC = importlib.util.spec_from_file_location(
    "experiment017_packing_matched_control_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
contract = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = contract
SPEC.loader.exec_module(contract)


def _record() -> dict[str, object]:
    return contract.packing_matched_control_record_v1()


def _portfolio(
    record: dict[str, object],
    role_ordinal: int,
) -> list[dict[str, object]]:
    registry = record["candidate_registry"]
    assert isinstance(registry, dict)
    portfolios = registry["portfolios"]
    assert isinstance(portfolios, list)
    portfolio = portfolios[role_ordinal]
    assert isinstance(portfolio, dict)
    candidates = portfolio["candidates"]
    assert isinstance(candidates, list)
    return candidates


def test_exact_4x5_workload_has_distinct_sources_and_common_remote() -> None:
    record = _record()

    assert record["mesh"] == {
        "coordinate_system": "semantic-x-y-v1",
        "height": 5,
        "width": 4,
    }
    workload = record["workload"]
    assert isinstance(workload, dict)
    assert workload["payload_words"] == 1
    assert workload["roles"] == [
        {"remote": [3, 2], "role_ordinal": 0, "source": [1, 0]},
        {"remote": [3, 2], "role_ordinal": 1, "source": [1, 4]},
    ]


def test_one_common_outcome_free_portfolio_contains_i_main_and_sham() -> None:
    record = _record()
    registry = record["candidate_registry"]
    assert isinstance(registry, dict)

    assert registry["family_order"] == [
        "frame-pruned-xy-v1",
        "frame-pruned-yx-v1",
        "frame-shortest-path-union-v1",
    ]
    assert registry["incumbent_family_id"] == "frame-pruned-xy-v1"
    assert registry["main_alternative_family_id"] == "frame-pruned-yx-v1"
    assert (
        registry["sham_alternative_family_id"]
        == "frame-shortest-path-union-v1"
    )
    assert registry["current_production_generator_presence_claimed"] is False
    for role_ordinal in range(2):
        candidates = _portfolio(record, role_ordinal)
        assert [candidate["candidate_ordinal"] for candidate in candidates] == [
            0,
            1,
            2,
        ]
        assert [candidate["family_ordinal"] for candidate in candidates] == [
            0,
            1,
            2,
        ]
        assert [candidate["family_id"] for candidate in candidates] == (
            registry["family_order"]
        )
        assert len(
            {
                json.dumps(candidate["path"], separators=(",", ":"))
                for candidate in candidates
            }
        ) == 3


def test_balanced_family_is_the_exact_symmetric_zigzag_sham() -> None:
    record = _record()

    assert _portfolio(record, 0)[2]["path"] == [
        [1, 0],
        [2, 0],
        [2, 1],
        [3, 1],
        [3, 2],
    ]
    assert _portfolio(record, 1)[2]["path"] == [
        [1, 4],
        [2, 4],
        [2, 3],
        [3, 3],
        [3, 2],
    ]
    semantics = record["candidate_registry"]["family_semantics"]
    assert semantics[2]["rule_id"] == (
        "normalized-progress-balanced-semantic-x-first-shortest-path-v1"
    )
    assert all(
        semantic["optimizer_inputs_used"] is False
        and semantic["outcome_inputs_used"] is False
        and semantic["schedule_inputs_used"] is False
        for semantic in semantics
    )


def test_main_and_sham_differ_in_cross_role_overlap_only_at_aa() -> None:
    record = _record()
    assays = record["assays"]
    assert [assay["assay_id"] for assay in assays] == [
        "shared-detour-main",
        "overlap-broken-sham",
    ]
    assert assays[0]["expected_cross_role_directed_overlap_by_state"] == [
        0,
        0,
        0,
        2,
    ]
    assert assays[1]["expected_cross_role_directed_overlap_by_state"] == [
        0,
        0,
        0,
        0,
    ]
    assert assays[0]["expected_aa_shared_directed_edges"] == [
        [[1, 2], [2, 2]],
        [[2, 2], [3, 2]],
    ]
    assert assays[1]["expected_aa_shared_directed_edges"] == []
    assert record["matched_invariants"][
        "main_sham_overlap_difference_state_ordinals"
    ] == [3]


def test_all_states_match_events_hops_transit_and_per_role_depths() -> None:
    record = _record()

    for assay in record["assays"]:
        assert assay["expected_total_transfer_events_by_state"] == [8] * 4
        assert assay["expected_payload_word_hops_by_state"] == [8] * 4
        assert (
            assay["expected_transit_structural_proxy_words_by_state"]
            == [6] * 4
        )
    invariants = record["matched_invariants"]
    assert invariants["candidate_count_by_role"] == [3, 3]
    assert invariants["per_role_incumbent_edge_counts"] == [4, 4]
    assert invariants["per_role_alternative_edge_counts"] == [4, 4]
    assert invariants["per_role_incumbent_terminal_depths"] == [4, 4]
    assert invariants["per_role_alternative_terminal_depths"] == [4, 4]
    assert invariants["single_workload_record_is_shared"] is True
    assert invariants["incumbent_paths_are_shared"] is True
    assert invariants["candidate_family_ids_and_order_are_shared"] is True


def test_all_execution_scope_and_evidence_flags_are_false() -> None:
    record = _record()

    assert record["activated"] is False
    assert record["a2_over_a1_advantage_claimed"] is False
    assert record["essential_pair_claimed"] is False
    assert record["evidence_eligible"] is False
    assert record["optimizer_critical_pair_status"] == "unresolved"
    assert record["status"] == "source-only-prefreeze-candidate"
    assert record["execution_status"] == "planned-unexecuted"
    assert all(flag is False for flag in record["scope_flags"].values())


def test_source_contract_imports_only_stdlib_modules() -> None:
    tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
    imported = {
        alias.name.split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported.update(
        node.module.split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module is not None
    )
    assert imported <= {"__future__", "hashlib", "json"}


def test_canonical_bytes_round_trip_and_sha_are_stable() -> None:
    record = _record()
    encoded = contract.packing_matched_control_bytes_v1(record)

    assert encoded.endswith(b"\n")
    assert json.loads(encoded) == record
    assert contract.packing_matched_control_sha256_v1(record) == (
        "adada9f2894ffa1261ab719a5f4152706b8bd051eb72cd1d5215d85ad099c1d9"
    )
    assert encoded == contract.packing_matched_control_bytes_v1()


@pytest.mark.parametrize("seed", ("0", "1", "17", "random"))
def test_hash_is_independent_of_python_hash_seed(seed: str) -> None:
    code = (
        "import importlib.util,sys;"
        f"p={str(MODULE_PATH)!r};"
        "s=importlib.util.spec_from_file_location('packing_contract',p);"
        "m=importlib.util.module_from_spec(s);"
        "sys.modules[s.name]=m;"
        "s.loader.exec_module(m);"
        "print(m.packing_matched_control_sha256_v1())"
    )
    completed = subprocess.run(
        [sys.executable, "-c", code],
        check=True,
        capture_output=True,
        text=True,
        env={"PYTHONHASHSEED": seed},
    )
    assert completed.stdout.strip() == contract.packing_matched_control_sha256_v1()


def _mutate_extra_key(record: dict[str, object]) -> None:
    record["unexpected"] = False


def _mutate_bool_version(record: dict[str, object]) -> None:
    record["version"] = True


def _mutate_mesh_width_type(record: dict[str, object]) -> None:
    record["mesh"]["width"] = 4.0


def _mutate_collocate_sources(record: dict[str, object]) -> None:
    record["workload"]["roles"][1]["source"] = [1, 0]


def _mutate_family_order(record: dict[str, object]) -> None:
    record["candidate_registry"]["family_order"].reverse()


def _mutate_candidate_order(record: dict[str, object]) -> None:
    record["candidate_registry"]["portfolios"][0]["candidates"].reverse()


def _mutate_candidate_path(record: dict[str, object]) -> None:
    record["candidate_registry"]["portfolios"][0]["candidates"][2]["path"][1] = [
        1,
        1,
    ]


def _mutate_candidate_ordinal_type(record: dict[str, object]) -> None:
    record["candidate_registry"]["portfolios"][0]["candidates"][0][
        "candidate_ordinal"
    ] = False


def _mutate_outcome_input_flag(record: dict[str, object]) -> None:
    record["candidate_registry"]["family_semantics"][2][
        "outcome_inputs_used"
    ] = True


def _mutate_production_presence_claim(record: dict[str, object]) -> None:
    record["candidate_registry"][
        "current_production_generator_presence_claimed"
    ] = True


def _mutate_main_overlap(record: dict[str, object]) -> None:
    record["assays"][0]["expected_cross_role_directed_overlap_by_state"][3] = 1


def _mutate_state_order(record: dict[str, object]) -> None:
    record["assays"][0]["state_order"].reverse()


def _mutate_event_proxy(record: dict[str, object]) -> None:
    record["assays"][1]["expected_total_transfer_events_by_state"][0] = 7


def _mutate_scope_flag(record: dict[str, object]) -> None:
    record["scope_flags"]["schedule_constructed"] = True


def _mutate_evidence_flag(record: dict[str, object]) -> None:
    record["evidence_eligible"] = True

def _mutate_essential_pair_claim(record: dict[str, object]) -> None:
    record["essential_pair_claimed"] = True


def _mutate_a2_over_a1_claim(record: dict[str, object]) -> None:
    record["a2_over_a1_advantage_claimed"] = True


def _mutate_optimizer_pair_status(record: dict[str, object]) -> None:
    record["optimizer_critical_pair_status"] = "proved"


@pytest.mark.parametrize(
    "mutator",
    (
        _mutate_extra_key,
        _mutate_bool_version,
        _mutate_mesh_width_type,
        _mutate_collocate_sources,
        _mutate_family_order,
        _mutate_candidate_order,
        _mutate_candidate_path,
        _mutate_candidate_ordinal_type,
        _mutate_outcome_input_flag,
        _mutate_production_presence_claim,
        _mutate_main_overlap,
        _mutate_state_order,
        _mutate_event_proxy,
        _mutate_scope_flag,
        _mutate_evidence_flag,
        _mutate_essential_pair_claim,
        _mutate_a2_over_a1_claim,
        _mutate_optimizer_pair_status,
    ),
)
def test_registered_mutations_fail_closed(mutator) -> None:
    record = deepcopy(_record())
    mutator(record)

    with pytest.raises(contract.PackingMatchedControlV1Error):
        contract.validate_packing_matched_control_record_v1(record)
