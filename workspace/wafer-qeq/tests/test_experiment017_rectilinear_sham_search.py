from __future__ import annotations

import hashlib
import itertools
import json
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "search_experiment017_rectilinear_sham.py"
CHECKED_RECEIPT = (
    ROOT
    / "evidence"
    / "experiment017-rectilinear-development-20260727"
    / "rectilinear-primary-sham-geometry-search-receipt.json"
)
STEP_DELTAS = {"N": (0, -1), "W": (-1, 0)}
Edge = tuple[tuple[int, int], tuple[int, int]]


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(
        value, ensure_ascii=True, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")


def _walk(
    source: tuple[int, int], step_word: str
) -> tuple[tuple[tuple[int, int], ...], frozenset[Edge]]:
    vertices = [source]
    x_coord, y_coord = source
    for step in step_word:
        delta_x, delta_y = STEP_DELTAS[step]
        x_coord += delta_x
        y_coord += delta_y
        vertices.append((x_coord, y_coord))
    return (
        tuple(vertices),
        frozenset(zip(vertices[:-1], vertices[1:], strict=True)),
    )


def _words(west_count: int, north_count: int) -> Iterator[str]:
    length = west_count + north_count
    for west_positions in itertools.combinations(range(length), west_count):
        steps = ["N"] * length
        for position in west_positions:
            steps[position] = "W"
        yield "".join(steps)


def _candidates(
    source: tuple[int, int],
    west_count: int,
    north_count: int,
    forbidden: frozenset[Edge],
) -> list[frozenset[Edge]]:
    result = []
    for word in _words(west_count, north_count):
        _, edges = _walk(source, word)
        if edges.isdisjoint(forbidden):
            result.append(edges)
    return result


def _independent_solution_data(
    a_value: int, b_value: int, c_value: int
) -> tuple[int, int, int]:
    _, incumbent0 = _walk(
        (a_value, c_value), "N" * c_value + "W" * a_value
    )
    _, incumbent1 = _walk(
        (a_value + b_value, c_value),
        "N" * c_value + "W" * (a_value + b_value),
    )
    role0 = _candidates(
        (a_value, c_value), a_value, c_value, incumbent1
    )
    role1 = _candidates(
        (a_value + b_value, c_value),
        a_value + b_value,
        c_value,
        incumbent0,
    )
    solution_count = sum(
        len(edges0 & edges1) == a_value
        for edges0 in role0
        for edges1 in role1
    )
    return len(role0), len(role1), solution_count


@pytest.fixture(scope="module")
def envelope(tmp_path_factory: pytest.TempPathFactory) -> dict[str, object]:
    output_dir = tmp_path_factory.mktemp("rectilinear-sham")
    outputs = [output_dir / "first.json", output_dir / "second.json"]
    for output in outputs:
        subprocess.run(
            [sys.executable, str(TOOL), "--output", str(output)],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
    assert outputs[0].read_bytes() == outputs[1].read_bytes()
    value = json.loads(outputs[0].read_bytes())
    assert CHECKED_RECEIPT.is_file()
    checked = json.loads(CHECKED_RECEIPT.read_text(encoding="utf-8"))
    assert checked == value
    return value


def test_receipt_summary_claims_and_hash(envelope: dict[str, object]) -> None:
    assert set(envelope) == {
        "receipt",
        "receipt_sha256",
        "receipt_sha256_scope",
    }
    receipt = envelope["receipt"]
    assert isinstance(receipt, dict)
    assert envelope["receipt_sha256"] == hashlib.sha256(
        _canonical_bytes(receipt)
    ).hexdigest()
    assert receipt["claim_boundary"] == {
        "chemistry_relevance_verified": False,
        "csl_generated_or_compiled": False,
        "development_only": True,
        "device_ir_lowering_verified": False,
        "evidence_eligible": False,
        "executable_matched_control_established": False,
        "fabric_simulator_execution_verified": False,
        "optimizer_imported": False,
        "optimizer_outcomes_used_for_selection": False,
        "outcome_free_geometry_selection": True,
        "physical_wse3_execution_verified": False,
        "production_candidate_generation_verified": False,
        "runtime_execution_verified": False,
    }
    records = receipt["member_records"]
    summary = receipt["summary"]
    assert len(records) == 112
    feasible = [
        row for row in records if row["fixed_endpoint_status"] == "feasible"
    ]
    infeasible = [
        row for row in records if row["fixed_endpoint_status"] == "infeasible"
    ]
    core = [row for row in records if row["confirmatory_core_member"]]
    core_infeasible = [
        row for row in core if row["fixed_endpoint_status"] == "infeasible"
    ]
    assert (len(feasible), len(infeasible), len(core)) == (70, 42, 36)
    assert summary["fixed_endpoint_theorem"] == (
        "target signature is feasible if and only if c>=2"
    )
    assert summary["all_112"] == {
        "feasible_count": 70,
        "infeasible_count": 42,
        "infeasible_member_ids": [row["member_id"] for row in infeasible],
        "parent_count": 112,
    }
    assert summary["core_36"] == {
        "feasible_count": 24,
        "infeasible_count": 12,
        "infeasible_member_ids": [
            row["member_id"] for row in core_infeasible
        ],
        "parent_count": 36,
    }
    expected_by_c = {
        1: (42, 0, 42),
        2: (30, 30, 0),
        3: (20, 20, 0),
        4: (12, 12, 0),
        5: (6, 6, 0),
        6: (2, 2, 0),
    }
    for c_value, counts in expected_by_c.items():
        parent_count, feasible_count, infeasible_count = counts
        assert summary["by_c"][str(c_value)] == {
            "feasible_count": feasible_count,
            "infeasible_count": infeasible_count,
            "parent_count": parent_count,
        }


def test_every_member_is_independently_enumerated_and_validated(
    envelope: dict[str, object],
) -> None:
    receipt = envelope["receipt"]
    assert isinstance(receipt, dict)
    preserved_source_edge = 0
    forced_source_mismatch = 0
    current_shape_pairs = 0
    current_shape_core_pairs = 0
    irreducible_c1 = 0
    relocated_direction_mismatch = 0

    for row in receipt["member_records"]:
        a_value = row["parameters"]["a"]
        b_value = row["parameters"]["b"]
        c_value = row["parameters"]["c"]
        count0, count1, solution_count = _independent_solution_data(
            a_value, b_value, c_value
        )
        assert row["mixed_zero_role0_path_count"] == count0
        assert row["mixed_zero_role1_path_count"] == count1
        assert row["fixed_endpoint_solution_count"] == solution_count
        assert (solution_count > 0) is (c_value >= 2)

        if c_value == 1:
            impossibility = row["impossibility"]
            assert impossibility["condition"] == "c=1"
            assert impossibility["forced_AA_overlap"] == a_value + 1
            assert impossibility["target_AA_overlap"] == a_value
            assert impossibility["forced_role0_alternative_step_word"] == (
                "W" * a_value + "N"
            )
            assert impossibility["forced_role1_alternative_step_word"] == (
                "W" * (a_value + b_value) + "N"
            )
            sensitivity = row["same_mesh_relocated_endpoint_sensitivity"]
            assert sensitivity["selected_as_genuine_matched_sham"] is False
            assert sensitivity["role1_direction_counts_match_main"] is False
            assert sensitivity["canonical_mesh_dimensions"] == [
                a_value + b_value + 1,
                3,
            ]
            assert sensitivity["role0_source"] == [a_value, 1]
            assert sensitivity["relocated_role1_source"] == [
                a_value + b_value - 1,
                2,
            ]
            assert sensitivity["source_source_manhattan_distance"] == b_value
            if sensitivity["status"] == (
                "infeasible-even-with-any-same-mesh-shortest-endpoints"
            ):
                irreducible_c1 += 1
                assert (a_value, b_value) == (1, 1)
            else:
                relocated_direction_mismatch += 1
                assert "direction-mismatched" in sensitivity["status"]
            continue

        r_value = (
            0 if a_value == 1 else max(1, a_value - c_value + 1)
        )
        k_value = a_value - r_value
        expected_words = {
            "I0": "N" * c_value + "W" * a_value,
            "I1": "N" * c_value + "W" * (a_value + b_value),
            "A0": (
                "W" * r_value
                + "N" * (c_value - k_value)
                + "W" * k_value
                + "N" * k_value
            ),
            "A1": "W" * (a_value + b_value) + "N" * c_value,
        }
        sources = {
            "I0": (a_value, c_value),
            "A0": (a_value, c_value),
            "I1": (a_value + b_value, c_value),
            "A1": (a_value + b_value, c_value),
        }
        edge_sets: dict[str, frozenset[Edge]] = {}
        for path_name, word in expected_words.items():
            path = row["paths"][path_name]
            assert path["step_word"] == word
            vertices, edges = _walk(sources[path_name], word)
            assert vertices[-1] == (0, 0)
            assert path["vertices"] == [list(vertex) for vertex in vertices]
            assert path["hop_count"] == len(word)
            assert path["turn_count"] == sum(
                left != right
                for left, right in zip(
                    word[:-1],
                    word[1:],
                    strict=True,
                )
            )
            stored_edges = {
                (tuple(start), tuple(end))
                for start, end in path["directed_edges"]
            }
            assert stored_edges == edges
            edge_sets[path_name] = edges
        signature = [
            len(edge_sets["I0"] & edge_sets["I1"]),
            len(edge_sets["A0"] & edge_sets["I1"]),
            len(edge_sets["I0"] & edge_sets["A1"]),
            len(edge_sets["A0"] & edge_sets["A1"]),
        ]
        assert signature == [a_value, 0, 0, a_value]
        assert row["directed_overlap_signature"] == signature
        selection = row["selection"]
        assert selection["closed_form"]["r"] == r_value
        assert selection["closed_form"]["k"] == k_value
        assert selection["initial_shared_west_edges"] == r_value
        assert selection["final_shared_vertical_edges"] == k_value
        assert selection["selection_uses_optimizer_outcomes"] is False

        ledger = row["nuisance_ledger"]
        for comparison in ledger["preserved"].values():
            assert comparison["equal"] is True
            assert comparison["main"] == comparison["sham"]
        d_value = 2 * a_value + b_value + 2 * c_value
        preserved = ledger["preserved"]
        assert preserved["D_total_role_edge_incidences"]["main"] == d_value
        assert preserved["R_longest_route_epochs"]["main"] == (
            a_value + b_value + c_value
        )
        assert preserved["H_payload_word_hop_coefficient"]["main"] == d_value
        assert preserved["T_transit_resident_word_coefficient"]["main"] == (
            d_value - 2
        )
        assert preserved["canonical_mesh_dimensions"]["main"] == [
            a_value + b_value + 1,
            2 * c_value + 1,
        ]
        residual = ledger["mechanism_and_residual_differences"]
        for comparison in residual.values():
            assert comparison["equal"] is (
                comparison["main"] == comparison["sham"]
            )
        assert residual["directed_overlap_signature"]["main"] == [
            a_value,
            0,
            0,
            a_value + c_value,
        ]
        assert residual["directed_overlap_signature"]["sham"] == signature
        assert residual["state_union_edge_counts"]["sham"]["AA"] == (
            residual["state_union_edge_counts"]["main"]["AA"] + c_value
        )
        source_edge = residual[
            "source_local_plus_transit_shared_edge_by_state"
        ]
        assert source_edge["equal"] is (a_value >= 2)
        assert source_edge["a_equals_1_forces_mismatch"] is (a_value == 1)
        preserved_source_edge += int(source_edge["equal"])
        forced_source_mismatch += int(not source_edge["equal"])

        annotations = row["semantic_shape_annotations"]
        assert annotations["annotation_did_not_affect_selection"] is True
        assert annotations["production_candidate_presence_verified_here"] is False
        assert annotations["role1_A_is_pruned_xy"] is True
        role0_current = annotations[
            "role0_A_matches_current_static_priced_shape_if_a_equals_2"
        ]
        assert role0_current is (a_value == 2)
        current_shape_pairs += int(role0_current)
        current_shape_core_pairs += int(
            role0_current and row["confirmatory_core_member"]
        )

    assert (preserved_source_edge, forced_source_mismatch) == (40, 30)
    assert (current_shape_pairs, current_shape_core_pairs) == (20, 8)
    assert (relocated_direction_mismatch, irreducible_c1) == (41, 1)

    summary = receipt["summary"]
    assert summary["canonical_nuisance_selection"] == {
        "closed_form_both_current_family_shape_core_count": 8,
        "closed_form_both_current_family_shape_count": 20,
        "forced_mismatch_condition": "a=1",
        "production_presence_requires_separate_source_probe": True,
        "role1_A_pruned_xy_shape_count": 70,
        "source_local_plus_transit_edge_forced_mismatch_count": 30,
        "source_local_plus_transit_edge_preserved_count": 40,
        "terminal_as_transit_preserved_count": 70,
    }
    assert summary[
        "same_mesh_relocated_c1_sensitivity_not_selected"
    ] == {
        "c1_parent_count": 42,
        "irreducible_smallest_count": 1,
        "reason": (
            "relocation changes role1 from (a+b)W+1N "
            "to (a+b-1)W+2N"
        ),
        "selected_as_genuine_matched_sham": False,
        "smallest_3x3_distance_eligible_endpoint_triple_count": 32,
        "smallest_3x3_exact_signature_solution_count": 0,
        "structurally_feasible_but_direction_mismatched_count": 41,
    }
