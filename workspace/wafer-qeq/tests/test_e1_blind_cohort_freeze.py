from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import itertools
import os
from pathlib import Path
import subprocess
import sys

import pytest

from waferqeq_compiler.e1_blind_cohort import (
    FreezeMismatch,
    build_authoritative_cohort_bundle,
    build_test_vector_bundle,
    derive_root_seed,
    fisher_yates_group_ids,
    load_freeze_spec,
    normalize_beacon_output,
    record_sha256,
    validate_beacon_evidence,
    validate_freeze_spec,
)


REPO = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO / "docs/paper/e1-blind-cohort-freeze-candidate-v1.json"
SPEC_DOC_PATH = REPO / "docs/paper/E1_BLIND_COHORT_FREEZE_CANDIDATE_2026-07-26.md"
PROTOCOL_PATH = REPO / "docs/paper/a12-e1-preregistration-v1.json"
SPEC_SHA256 = "e9d49d80b310c563f5d695b509ab175ee31a54b5b2476e62e96315e512dff0b3"
PROTOCOL_SHA256 = "67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf"
ZERO_BEACON_OUTPUT = "0" * 128
ZERO_BEACON_ROOT = "cbdc3023b0172fcd9c4c49e012a623d0a25c7d02d53f0424865c8b91ecfed8c4"
ZERO_BEACON_PERMUTATION = (
    "g10",
    "g09",
    "g21",
    "g18",
    "g05",
    "g16",
    "g13",
    "g08",
    "g06",
    "g23",
    "g03",
    "g01",
    "g04",
    "g11",
    "g15",
    "g19",
    "g14",
    "g00",
    "g20",
    "g22",
    "g17",
    "g12",
    "g02",
    "g07",
)
ZERO_BEACON_CONTENT_SHA256 = (
    "e71b0ffa2c87d8b828ae6215ee19b9a71c4a113f0c4b1a82001841a59aaa5e8b"
)


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _spec() -> tuple[dict[str, object], str]:
    return load_freeze_spec(SPEC_PATH)


def test_freeze_candidate_binds_protocol_and_source_closure() -> None:
    spec, digest = _spec()
    assert digest == SPEC_SHA256
    assert _file_sha256(SPEC_PATH) == SPEC_SHA256
    assert SPEC_SHA256 in SPEC_DOC_PATH.read_text(encoding="utf-8")
    assert _file_sha256(PROTOCOL_PATH) == PROTOCOL_SHA256
    assert spec["status"] == (
        "freeze-candidate-uncommitted-and-not-externally-timestamped"
    )
    assert spec["protected_preregistration"] == {
        "path": "docs/paper/a12-e1-preregistration-v1.json",
        "sha256": PROTOCOL_SHA256,
    }

    closure = spec["source_closure"]
    assert isinstance(closure, list)
    for entry in closure:
        assert _file_sha256(REPO / entry["path"]) == entry["sha256"]


def test_group_design_is_balanced_and_nonshrinkable() -> None:
    spec, _ = _spec()
    groups = spec["groups"]
    assert isinstance(groups, list)
    assert len(groups) == 24
    assert [group["group_id"] for group in groups] == [
        f"g{index:02d}" for index in range(24)
    ]
    assert spec["cohort"] == {
        "blind_group_count": 16,
        "case_count": 240,
        "cases_per_group": 10,
        "chemistry_derived_group_count": 0,
        "group_count": 24,
        "intended_feasible_group_count": 12,
        "intended_infeasible_group_count": 12,
        "minimum_blind_exact_complete_case_count": 40,
        "minimum_blind_intended_feasible_case_count": 40,
        "replacement_or_resampling_allowed": False,
        "split_unit": "whole-generator-group",
        "validation_group_count": 8,
    }

    quotas = spec["global_group_quotas"]
    for field, expected in quotas.items():
        assert Counter(group[field] for group in groups) == expected

    infeasible = [
        group for group in groups if group["intended_feasibility"] == "infeasible"
    ]
    for field in ("mesh", "fanout", "congestion", "payload", "resource_capacity"):
        expected_half = {level: count // 2 for level, count in quotas[field].items()}
        assert Counter(group[field] for group in infeasible) == expected_half

    feasible_ids = {
        group["group_id"]
        for group in groups
        if group["intended_feasibility"] == "feasible"
    }
    # The preregistered first-eight/remaining-sixteen split has this exact
    # combinatorial floor under every possible group permutation.
    minimum_blind_feasible_groups = min(
        len(feasible_ids - set(validation))
        for validation in itertools.combinations(
            (group["group_id"] for group in groups), 8
        )
    )
    assert minimum_blind_feasible_groups == 4
    assert minimum_blind_feasible_groups * 10 == 40

    shrunk = deepcopy(spec)
    shrunk["cohort"]["case_count"] = 239
    with pytest.raises(FreezeMismatch, match="case_count"):
        validate_freeze_spec(shrunk, check_source_closure=False)


def test_beacon_derivation_and_split_have_fixed_portable_vector() -> None:
    assert normalize_beacon_output(ZERO_BEACON_OUTPUT) == ZERO_BEACON_OUTPUT
    assert derive_root_seed(ZERO_BEACON_OUTPUT) == ZERO_BEACON_ROOT
    assert fisher_yates_group_ids(ZERO_BEACON_ROOT) == ZERO_BEACON_PERMUTATION
    with pytest.raises(FreezeMismatch):
        normalize_beacon_output("A" * 128)
    with pytest.raises(FreezeMismatch):
        normalize_beacon_output("0" * 127)


def test_future_beacon_evidence_fails_closed_without_generation() -> None:
    valid = {
        "schema": "waferqeq.nist-beacon-selection-evidence",
        "version": 1,
        "source": "nist-randomness-beacon-2.0",
        "selection_target_utc": "2026-08-10T00:00:00Z",
        "pulse_timestamp_utc": "2026-08-10T00:01:00Z",
        "output_value": ZERO_BEACON_OUTPUT,
        "chain_valid": True,
        "first_chain_valid_at_or_after_target": True,
        "raw_pulse_sha256": "1" * 64,
        "chain_validation_report_sha256": "2" * 64,
    }
    assert validate_beacon_evidence(valid) == valid
    for field, replacement in (
        ("chain_valid", False),
        ("first_chain_valid_at_or_after_target", False),
        ("pulse_timestamp_utc", "2026-08-09T23:59:59Z"),
        ("pulse_timestamp_utc", "2026-08-11T00:00:01Z"),
    ):
        invalid = dict(valid)
        invalid[field] = replacement
        with pytest.raises(FreezeMismatch):
            validate_beacon_evidence(invalid)

    with pytest.raises(FreezeMismatch, match="attestation"):
        build_authoritative_cohort_bundle(
            valid,
            None,  # type: ignore[arg-type]
            SPEC_PATH,
        )


def test_synthetic_vector_generates_24_by_10_input_cases_only() -> None:
    spec, spec_digest = _spec()
    bundle = build_test_vector_bundle(ZERO_BEACON_ROOT, spec, spec_digest)
    assert bundle.manifest["status"] == (
        "synthetic-test-vector-only-not-cohort-evidence"
    )
    assert bundle.manifest["beacon_evidence"] is None
    assert bundle.manifest["freeze_attestation"] is None
    assert bundle.manifest["case_count"] == 240
    assert bundle.manifest["cohort_content_sha256"] == (ZERO_BEACON_CONTENT_SHA256)
    assert len(bundle.cases) == 240
    assert len({case["case_id"] for case in bundle.cases}) == 240
    assert all(case["kind"] == "input-only-fixed-tree-case" for case in bundle.cases)
    assert not any(
        forbidden in case
        for case in bundle.cases
        for forbidden in ("solver_result", "scheduler_result", "elapsed_seconds")
    )

    split = set(bundle.manifest["validation_groups"])
    blind = set(bundle.manifest["blind_groups"])
    assert len(split) == 8
    assert len(blind) == 16
    assert split.isdisjoint(blind)
    assert split | blind == {f"g{index:02d}" for index in range(24)}
    assert bundle.manifest["blind_intended_feasible_case_count"] == 70

    for case in bundle.cases:
        strata = case["strata"]
        peak = case["generation_diagnostics"]["directed_tree_edge_peak_load"]
        if strata["congestion"] == "low":
            assert peak <= 2
        elif strata["congestion"] == "medium":
            assert 3 <= peak <= 4
        else:
            assert peak == 5
        check = case["construction_check"]
        if strata["intended_feasibility"] == "feasible":
            assert check == {
                "kind": "constructive-serial-feasibility-v1",
                "all_payloads_fit_one_batch": True,
                "resident_capacity_covers_all_values": True,
                "every_tree_edge_is_mesh_adjacent": True,
                "positive_sender_and_receiver_capacity": True,
            }
        else:
            assert check["kind"] == "direct-infeasibility-witness-v1"
            assert check["strict_violation"] is True

    outputs = bundle.output_bytes()
    assert len(outputs) == 241
    assert all(not Path(name).is_absolute() for name in outputs)
    for name, payload in outputs.items():
        assert payload.endswith(b"\n")
        embedded = name.rsplit(".", 2)[-2]
        assert hashlib.sha256(payload[:-1]).hexdigest() == embedded
    assert record_sha256(bundle.cases[0]) in next(iter(outputs))


def test_synthetic_bundle_is_hash_seed_stable() -> None:
    script = """
from pathlib import Path
from waferqeq_compiler.e1_blind_cohort import (
    build_test_vector_bundle, derive_root_seed, load_freeze_spec, record_sha256,
)
spec, digest = load_freeze_spec(
    Path('docs/paper/e1-blind-cohort-freeze-candidate-v1.json')
)
root = derive_root_seed('0' * 128)
bundle = build_test_vector_bundle(root, spec, digest)
print(record_sha256(bundle.manifest))
"""
    outputs: list[str] = []
    for seed in ("0", "1", "777"):
        environment = os.environ.copy()
        environment["PYTHONHASHSEED"] = seed
        environment["PYTHONPATH"] = str(REPO / "src")
        completed = subprocess.run(
            [sys.executable, "-c", script],
            cwd=REPO,
            env=environment,
            check=True,
            capture_output=True,
            text=True,
        )
        outputs.append(completed.stdout.strip())
    assert len(set(outputs)) == 1
    assert outputs[0] == (
        "7fc92e9e060e67577fa25aa35f99fddab0c0452697ee36f389040fc2623138ca"
    )
