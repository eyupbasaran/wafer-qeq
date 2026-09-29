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


def _canonical_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")


def _walk(
    source: tuple[int, int],
    step_word: str,
) -> tuple[tuple[tuple[int, int], ...], frozenset[tuple[tuple[int, int], ...]]]:
    vertices = [source]
    x_coord, y_coord = source
    for step in step_word:
        delta_x, delta_y = STEP_DELTAS[step]
        x_coord += delta_x
        y_coord += delta_y
        vertices.append((x_coord, y_coord))
    edges = frozenset(zip(vertices[:-1], vertices[1:], strict=True))
    return tuple(vertices), edges


def _monotone_words(west_count: int, north_count: int) -> Iterator[str]:
    length = west_count + north_count
    for west_positions in itertools.combinations(range(length), west_count):
        steps = ["N"] * length
        for position in west_positions:
            steps[position] = "W"
        yield "".join(steps)


def _independent_solution_data(
    a_value: int,
    b_value: int,
    c_value: int,
) -> tuple[int, int, int]:
    _, incumbent0_edges = _walk(
        (a_value, c_value),
        "N" * c_value + "W" * a_value,
    )
    _, incumbent1_edges = _walk(
        (a_value + b_value, c_value),
        "N" * c_value + "W" * (a_value + b_value),
    )
    role0_candidates = [
        edges
        for word in _monotone_words(a_value, c_value)
        for _, edges in [_walk((a_value, c_value), word)]
        if edges.isdisjoint(incumbent1_edges)
    ]
    role1_candidates = [
        edges
        for word in _monotone_words(a_value + b_value, c_value)
        for _, edges in [_walk((a_value + b_value, c_value), word)]
        if edges.isdisjoint(incumbent0_edges)
    ]
    solution_count = sum(
        len(role0_edges & role1_edges) == a_value
        for role0_edges in role0_candidates
        for role1_edges in role1_candidates
    )
    return len(role0_candidates), len(role1_candidates), solution_count


@pytest.fixture(scope="module")
def geometry_envelope(
    tmp_path_factory: pytest.TempPathFactory,
) -> dict[str, object]:
    output_dir = tmp_path_factory.mktemp("rectilinear-sham")
    outputs = [output_dir / "first.json", output_dir / "second.json"]
    for output in outputs:
        subprocess.run(
            [
                sys.executable,
                str(TOOL),
                "--output",
                str(output),
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
    first_bytes = outputs[0].read_bytes()
    assert first_bytes == outputs[1].read_bytes()
    envelope = json.loads(first_bytes)
    assert CHECKED_RECEIPT.is_file()
    assert json.loads(CHECKED_RECEIPT.read_text(encoding="utf-8")) == envelope
    return envelope


def test_receipt_is_deterministic_honest_and_hash_bound(
    geometry_envelope: dict[str, object],
) -> None:
    assert set(geometry_envelope) == {
        "receipt",
        "receipt_sha256",
        "receipt_sha256_scope",
    }
    receipt = geometry_envelope["receipt"]
    assert isinstance(receipt, dict)
    assert geometry_envelope["receipt_sha256"] == hashlib.sha256(
        _canonical_bytes(receipt)
    ).hexdigest()

    claims = receipt["claim_boundary"]
    assert claims == {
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


def test_summary_is_exactly_reconciled_to_member_records(
    geometry_envelope: dict[str, object],
) -> None:
    receipt = geometry_envelope["receipt"]
    assert isinstance(receipt, dict)
    records = receipt["member_records"]
    summary = receipt["summary"]
    assert isinstance(records, list)
    assert len(records) == 112

    feasible = [
        record
        for record in records
        if record["fixed_endpoint_status"] == "feasible"
    ]
    infeasible = [
        record
        for record in records
        if record["fixed_endpoint_status"] == "infeasible"
    ]
    core = [record for record in records if record["confirmatory_core_member"]]
    core_feasible = [
        record for record in core if record["fixed_endpoint_status"] == "feasible"
    ]
    core_infeasible = [
        record
        for record in core
        if record["fixed_endpoint_status"] == "infeasible"
    ]

    assert summary["fixed_endpoint_theorem"] == (
        "target signature is feasible if and only if c>=2"
    )
    assert summary["all_112"] == {
        "feasible_count": 70,
        "infeasible_count": 42,
        "infeasible_member_ids": [
            record["member_id"] for record in infeasible
        ],
        "parent_count": 112,
    }
    assert summary["core_36"] == {
        "feasible_count": 24,
        "infeasible_count": 12,
        "infeasible_member_ids": [
            record["member_id"] for record in core_infeasible
        ],
        "parent_count": 36,
    }
    assert len(feasible) == 70
    assert len(infeasible) == 42
    assert len(core) == 36
    assert len(core_feasible) == 24
    assert len(core_infeasible) == 12

    expected_by_c = {
        1: (42, 0, 42),
        2: (30, 30, 0),
        3: (20, 20, 0),
        4: (12, 12, 0),
        5: (6, 6, 0),
        6: (2, 2, 0),
    }
    for c_value, (
        parent_count,
        feasible_count,
        infeasible_count,
    ) in expected_by_c.items():
        derived = [
            record
            for record in records
            if record["parameters"]["c"] == c_value
        ]
        row = summary["by_c"][str(c_value)]
        assert row == {
            "feasible_count": feasible_count,
            "infeasible_count": infeasible_count,
            "parent_count": parent_count,
        }
        assert len(derived) == parent_count
        assert sum(
            record["fixed_endpoint_status"] == "feasible"
            for record in derived
        ) == feasible_count


def test_all_member_paths_and_solution_counts_are_independently_recomputed(
    geometry_envelope: dict[str, object],
) -> None:
    receipt = geometry_envelope["receipt"]
    assert isinstance(receipt, dict)
    records = receipt["member_records"]

    for record in records:
        a_value = record["parameters"]["a"]
        b_value = record["parameters"]["b"]
        c_value = record["parameters"]["c"]
        role0_count, role1_count, solution_count = _independent_solution_data(
            a_value,
            b_value,
            c_value,
        )
        assert record["mixed_zero_role0_path_count"] == role0_count
        assert record["mixed_zero_role1_path_count"] == role1_count
        assert record["fixed_endpoint_solution_count"] == solution_count
        assert (solution_count > 0) is (c_value >= 2)

        if solution_count == 0:
            continue

        r_value = (
            0
            if a_value == 1
            else max(1, a_value - c_value + 1)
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
        expected_sources = {
            "I0": (a_value, c_value),
            "A0": (a_value, c_value),
            "I1": (a_value + b_value, c_value),
            "A1": (a_value + b_value, c_value),
        }
        edge_sets: dict[
            str,
            frozenset[tuple[tuple[int, int], ...]],
        ] = {}
        for path_name, expected_word in expected_words.items():
            path = record["paths"][path_name]
            assert path["step_word"] == expected_word
            vertices, edges = _walk(
                expected_sources[path_name],
                expected_word,
            )
            assert vertices[-1] == (0, 0)
            assert path["vertices"] == [list(vertex) for vertex in vertices]
            assert path["hop_count"] == len(expected_word)
            assert path["turn_count"] == sum(
                left != right
                for left, right in zip(
                    expected_word,
                    expected_word[1:],
                    strict=True,
                )
            )
            stored_edges = {
                (tuple(start), tuple(end))
                for start, end in path["directed_edges"]
            }
            assert stored_edges == edges
            edge_sets[path_name] = edges

        independently_derived_signature = [
            len(edge_sets["I0"] & edge_sets["I1"]),
            len(edge_sets["A0"] & edge_sets["I1"]),
            len(edge_sets["I0"] & edge_sets["A1"]),
            len(edge_sets["A0"] & edge_sets["A1"]),
        ]
        assert independently_derived_signature == [
            a_value,
            0,
            0,
            a_value,
        ]
        assert (
            record["directed_overlap_signature"]
            == independently_derived_signature
        )
        assert record["selection"]["closed_form"]["r"] == r_value
        assert record["selection"]["closed_form"]["k"] == k_value
        assert (
            record["selection"]["initial_shared_west_edges"] == r_value
        )
        assert (
            record["selection"]["final_shared_vertical_edges"] == k_value
        )
        assert record["selection"]["selection_uses_optimizer_outcomes"] is False


def test_nuisance_ledger_and_semantic_annotations_match_the_construction(
    geometry_envelope: dict[str, object],
) -> None:
    receipt = geometry_envelope["receipt"]
    assert isinstance(receipt, dict)
    records = [
        record
        for record in receipt["member_records"]
        if record["fixed_endpoint_status"] == "feasible"
    ]

    preserved_source_edge_count = 0
    forced_source_edge_mismatch_count = 0
    current_shape_pair_count = 0
    current_shape_pair_core_count = 0

    for record in records:
        a_value = record["parameters"]["a"]
        b_value = record["parameters"]["b"]
        c_value = record["parameters"]["c"]
        ledger = record["nuisance_ledger"]
        preserved = ledger["preserved"]
        for comparison in preserved.values():
            assert comparison["equal"] is True
            assert comparison["main"] == comparison["sham"]

        d_value = 2 * a_value + b_value + 2 * c_value
        assert preserved["D_total_role_edge_incidences"]["main"] == d_value
        assert preserved["R_longest_route_epochs"]["main"] == (
            a_value + b_value + c_value
        )
        assert preserved["H_payload_word_hop_coefficient"]["main"] == d_value
        assert (
            preserved["T_transit_resident_word_coefficient"]["main"]
            == d_value - 2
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
        assert residual["directed_overlap_signature"]["sham"] == [
            a_value,
            0,
            0,
            a_value,
        ]
        assert residual["state_union_edge_counts"]["sham"]["AA"] == (
            residual["state_union_edge_counts"]["main"]["AA"] + c_value
        )

        source_edge = residual[
            "source_local_plus_transit_shared_edge_by_state"
        ]
        assert source_edge["equal"] is (a_value >= 2)
        assert source_edge["a_equals_1_forces_mismatch"] is (a_value == 1)
        if source_edge["equal"]:
            preserved_source_edge_count += 1
        else:
            forced_source_edge_mismatch_count += 1

        annotations = record["semantic_shape_annotations"]
        assert annotations["annotation_did_not_affect_selection"] is True
        assert annotations["production_candidate_presence_verified_here"] is False
        assert annotations["role1_A_is_pruned_xy"] is True
        assert (
            annotations[
                "role0_A_matches_current_static_priced_shape_if_a_equals_2"
            ]
            is (a_value == 2)
        )
        if a_value == 2:
            current_shape_pair_count += 1
            current_shape_pair_core_count += int(
                record["confirmatory_core_member"]
            )

    nuisance_summary = receipt["summary"]["canonical_nuisance_selection"]
    assert nuisance_summary == {
        "closed_form_both_current_family_shape_core_count": 8,
        "closed_form_both_current_family_shape_count": 20,
        "forced_mismatch_condition": "a=1",
        "production_presence_requires_separate_source_probe": True,
        "role1_A_pruned_xy_shape_count": 70,
        "source_local_plus_transit_edge_forced_mismatch_count": 30,
        "source_local_plus_transit_edge_preserved_count": 40,
        "terminal_as_transit_preserved_count": 70,
    }
    assert preserved_source_edge_count == 40
    assert forced_source_edge_mismatch_count == 30
    assert current_shape_pair_count == 20
    assert current_shape_pair_core_count == 8


def test_c1_proof_and_relocated_sensitivity_are_not_promoted_to_primary(
    geometry_envelope: dict[str, object],
) -> None:
    receipt = geometry_envelope["receipt"]
    assert isinstance(receipt, dict)
    records = [
        record
        for record in receipt["member_records"]
        if record["parameters"]["c"] == 1
    ]
    assert len(records) == 42

    irreducible_count = 0
    direction_mismatched_count = 0
    for record in records:
        a_value = record["parameters"]["a"]
        b_value = record["parameters"]["b"]
        impossibility = record["impossibility"]
        assert record["fixed_endpoint_solution_count"] == 0
        assert impossibility["condition"] == "c=1"
        assert impossibility["forced_AA_overlap"] == a_value + 1
        assert impossibility["target_AA_overlap"] == a_value
        assert (
            impossibility["forced_role0_alternative_step_word"]
            == "W" * a_value + "N"
        )
        assert (
            impossibility["forced_role1_alternative_step_word"]
            == "W" * (a_value + b_value) + "N"
        )

        sensitivity = record["same_mesh_relocated_endpoint_sensitivity"]
        assert sensitivity["selected_as_genuine_matched_sham"] is False
        assert sensitivity["role1_direction_counts_match_main"] is False
        assert sensitivity["canonical_mesh_dimensions"] == [
            a_value + b_value + 1,
            3,
        ]
        assert sensitivity["consumer"] == [0, 0]
        assert sensitivity["role0_source"] == [a_value, 1]
        assert sensitivity["relocated_role1_source"] == [
            a_value + b_value - 1,
            2,
        ]
        assert (
            sensitivity["source_source_manhattan_distance"] == b_value
        )
        if sensitivity["status"] == (
            "infeasible-even-with-any-same-mesh-shortest-endpoints"
        ):
            irreducible_count += 1
            assert (a_value, b_value) == (1, 1)
        else:
            direction_mismatched_count += 1
            assert "direction-mismatched" in sensitivity["status"]

    sensitivity_summary = receipt["summary"][
        "same_mesh_relocated_c1_sensitivity_not_selected"
    ]
    assert sensitivity_summary == {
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
    assert irreducible_count == 1
    assert direction_mismatched_count == 41

