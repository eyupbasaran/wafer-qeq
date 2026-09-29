from __future__ import annotations

from collections.abc import Mapping
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = ROOT / "tools" / "probe_experiment017_mirrored_sham.py"
SPEC = importlib.util.spec_from_file_location(
    "experiment017_mirrored_sham_probe_v1",
    TOOL_PATH,
)
assert SPEC is not None and SPEC.loader is not None
probe = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = probe
SPEC.loader.exec_module(probe)

MANUAL_ALL112_ENV = "WAFERQEQ_RUN_MIRRORED_SHAM_ALL112"


def _main_member(a: int, b: int, c: int) -> Mapping[str, Any]:
    members, _ = probe.BASE._registry_members()
    matches = [
        member
        for member in members
        if probe.BASE._member_parameters(member) == (a, b, c)
    ]
    assert len(matches) == 1
    return matches[0]


def _edge_set(
    path: Mapping[str, Any],
) -> set[tuple[tuple[int, int], tuple[int, int]]]:
    return {
        (
            (edge[0][0], edge[0][1]),
            (edge[1][0], edge[1][1]),
        )
        for edge in path["directed_edges"]
    }


def test_all_112_unmatched_controls_construct_structurally() -> None:
    mains, _ = probe.BASE._registry_members()
    assert len(mains) == 112

    controls = [
        probe.build_mirrored_sham_member(main) for main in mains
    ]
    assert len({control["member_id"] for control in controls}) == 112

    for main, control in zip(mains, controls, strict=True):
        a, b, c = probe.BASE._member_parameters(main)
        width = control["canonical_template_mesh"]["width"]
        height = control["canonical_template_mesh"]["height"]
        terminal = (0, c)
        sources = ((a, 2 * c), (a + b, 0))
        expected_hops = (a + c, a + b + c)

        assert probe.BASE._member_parameters(control) == (a, b, c)
        assert (
            control["canonical_template_mesh"]
            == main["canonical_template_mesh"]
        )
        assert control["control_id"] == (
            "mirrored-source-overlap-broken-sham-v1"
        )
        assert tuple(control["terminals"]["consumer"]) == terminal
        assert tuple(control["terminals"]["role0_source"]) == sources[0]
        assert tuple(control["terminals"]["role1_source"]) == sources[1]

        for role, (source, hop_count) in enumerate(
            zip(sources, expected_hops, strict=True)
        ):
            for symbol in ("I", "A"):
                path = control["paths"][f"role{role}"][symbol]
                vertices = [
                    (vertex[0], vertex[1])
                    for vertex in path["vertices"]
                ]
                expected_edges = list(zip(vertices, vertices[1:]))
                assert vertices[0] == source
                assert vertices[-1] == terminal
                assert path["hop_count"] == hop_count
                assert len(expected_edges) == hop_count
                assert len(set(vertices)) == len(vertices)
                assert all(
                    0 <= x < width and 0 <= y < height
                    for x, y in vertices
                )
                assert all(
                    abs(first[0] - second[0])
                    + abs(first[1] - second[1])
                    == 1
                    for first, second in expected_edges
                )
                assert _edge_set(path) == set(expected_edges)

        paths = control["paths"]
        observed_overlaps = []
        for state in probe.STATE_ORDER:
            role0_edges = _edge_set(paths["role0"][state[0]])
            role1_edges = _edge_set(paths["role1"][state[1]])
            observed_overlaps.append(
                len(role0_edges.intersection(role1_edges))
            )
        assert observed_overlaps == [a, 0, 0, 0]
        assert control["directed_cross_role_overlap"] == {
            "state_order": ["II", "AI", "IA", "AA"],
            "counts": [a, 0, 0, 0],
            "formula": ["a", "0", "0", "0"],
        }
        assert main["directed_cross_role_overlap"]["counts"] == [
            a,
            0,
            0,
            a + c,
        ]
        assert control["derived"]["main_minus_sham_aa_overlap"] == a + c

        total_edges = 2 * a + b + 2 * c
        epochs = a + b + c
        cells = control["expected_abstract_cells"]
        assert control["expected_abstract_cell_count"] == 16
        assert len(cells) == 16
        assert len({cell["cell_id"] for cell in cells}) == 16
        for cell in cells:
            payload_words = cell["payload_words"]
            state = cell["state"]
            capacity_id = cell["capacity_id"]
            if capacity_id == "2p":
                launched_batches = (
                    a + b + 2 * c if state == "II" else total_edges
                )
                maximum_link_batches = 1
            else:
                assert capacity_id == "p"
                launched_batches = total_edges
                maximum_link_batches = 2 if state == "II" else 1
            assert cell["objective"] == [
                epochs,
                launched_batches,
                maximum_link_batches,
                payload_words * total_edges,
                payload_words * (total_edges - 2),
            ]


def test_representative_production_candidate_and_optimizer_cells() -> None:
    control = probe.build_mirrored_sham_member(_main_member(1, 1, 1))
    runner = probe.BASE.ProbeRunner(certify=False)

    candidate = runner.candidate_record(control)
    assert candidate["candidate_generation_succeeded"] is True
    assert candidate["candidate_families_by_role"] == [
        ["pruned-xy"],
        ["pruned-xy"],
    ]
    assert candidate[
        "pruned_xy_matches_registered_alternative_by_role"
    ] == [True, True]

    capacity_2p = runner.optimizer_cell(
        control,
        payload_words=1,
        capacity_factor=2,
    )
    assert capacity_2p["registered_scientific_tuples"] == {
        "II": [3, 4, 1, 5, 3],
        "AA": [3, 5, 1, 5, 3],
    }
    assert capacity_2p["a1"]["endpoint_id"] == "II"
    assert capacity_2p["a2"]["endpoint_id"] == "II"
    assert capacity_2p["a1"]["scientific_tuple"] == [3, 4, 1, 5, 3]
    assert capacity_2p["a2"]["scientific_tuple"] == [3, 4, 1, 5, 3]

    capacity_p = runner.optimizer_cell(
        control,
        payload_words=1,
        capacity_factor=1,
    )
    assert capacity_p["registered_scientific_tuples"] == {
        "II": [3, 5, 2, 5, 3],
        "AA": [3, 5, 1, 5, 3],
    }
    assert capacity_p["a1"]["endpoint_id"] == "IA"
    assert capacity_p["a2"]["endpoint_id"] == "IA"
    assert capacity_p["a1"]["scientific_tuple"] == [3, 5, 1, 5, 3]
    assert capacity_p["a2"]["scientific_tuple"] == [3, 5, 1, 5, 3]
    assert capacity_p["representation_invariant_checks"][
        "a1_a2_scientific_equal"
    ] is True


def test_summary_is_json_safe_and_has_an_explicit_false_boundary() -> None:
    summary = probe.run_probe(triples=((1, 1, 1),))

    assert summary["status"] == "development-only-unfrozen"
    assert summary["control_design"] == {
        "role": "secondary-unmatched-structural-overlap-annihilation",
        "eligible_as_primary_matched_sham": False,
        "overlap_signature": ["a", 0, 0, 0],
    }
    assert summary["parent_count"] == 1
    assert summary["optimizer_cell_count"] == 4
    assert summary["candidate_pruned_xy_exact_count"] == 1
    assert summary[
        "capacity_2p_a1_a2_both_equal_registered_ii"
    ] == {
        "observation_count": 2,
        "failures": [],
        "passed": True,
    }
    assert summary["capacity_p_a1_a2_scientific_equal"] == {
        "observation_count": 2,
        "failures": [],
        "passed": True,
    }
    assert summary["claim_boundary"] == {
        "matched_control_frozen": False,
        "evidence_eligible": False,
        "runtime_equivalence_verified": False,
        "device_ir_lowering_verified": False,
        "fabric_simulator_used": False,
        "chemistry_input_used": False,
        "physical_wse3_used": False,
    }
    assert all(
        value is False for value in summary["claim_boundary"].values()
    )

    encoded = probe.canonical_json_bytes(summary)
    assert encoded.isascii()
    assert b"\n" not in encoded
    assert json.loads(encoded.decode("ascii")) == summary
    assert encoded == json.dumps(
        summary,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


@pytest.mark.skipif(
    os.environ.get(MANUAL_ALL112_ENV) != "1",
    reason=(
        "explicit slow/manual all-112 production gate; set "
        f"{MANUAL_ALL112_ENV}=1"
    ),
)
def test_all_112_unmatched_controls_production_manual_gate() -> None:
    summary = probe.run_probe(all_registered=True)

    assert summary["parent_count"] == 112
    assert summary["optimizer_cell_count"] == 448
    assert summary["candidate_pruned_xy_exact_count"] == 112
    assert summary[
        "capacity_2p_a1_a2_both_equal_registered_ii"
    ] == {
        "observation_count": 224,
        "failures": [],
        "passed": True,
    }
    assert summary["capacity_p_a1_a2_scientific_equal"] == {
        "observation_count": 224,
        "failures": [],
        "passed": True,
    }
    for payload_words in probe.PAYLOAD_WORDS:
        for arm in ("a1", "a2"):
            assert summary["endpoint_distributions"][
                f"p{payload_words}-2p-{arm}"
            ] == {"II": 112}
    assert summary["control_design"]["role"] == (
        "secondary-unmatched-structural-overlap-annihilation"
    )
    assert summary["control_design"][
        "eligible_as_primary_matched_sham"
    ] is False
    assert all(
        value is False for value in summary["claim_boundary"].values()
    )
