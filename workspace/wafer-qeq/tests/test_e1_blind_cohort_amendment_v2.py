from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

import pytest

import waferqeq_compiler.e1_blind_cohort_v2 as v2
from waferqeq_compiler.e1_blind_cohort import FreezeMismatch
from waferqeq_compiler.e1_blind_cohort_v2 import (
    assert_operational_freezes_ready,
    build_synthetic_test_split,
    load_amendment_spec,
    validate_amendment_spec,
    validate_operational_freeze_index,
)


REPO = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO / "docs/paper/e1-blind-cohort-amendment-v2.json"
DOC_PATH = REPO / "docs/paper/E1_BLIND_COHORT_AMENDMENT_V2_2026-07-26.md"
PARENT_SPEC_PATH = REPO / "docs/paper/e1-blind-cohort-freeze-candidate-v1.json"
PREREG_PATH = REPO / "docs/paper/a12-e1-preregistration-v1.json"
V1_MODULE_PATH = REPO / "src/waferqeq_compiler/e1_blind_cohort.py"
V1_TEST_PATH = REPO / "tests/test_e1_blind_cohort_freeze.py"
SPEC_SHA256 = "de7451690f7ff9aa136c5152a066ca895e59aa141e889b9b3496fd83365a2bfe"
PARENT_SPEC_SHA256 = "e9d49d80b310c563f5d695b509ab175ee31a54b5b2476e62e96315e512dff0b3"
PREREG_SHA256 = "67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf"
V1_MODULE_SHA256 = "fc274b4c31fb4444811e80b0d628a6ef8a885488fcfbf1c1686be0970f607fee"
V1_TEST_SHA256 = "3d2d941ec80fa511e3afcfa1f0a38430c6cd6897e58c3c0614a49062a53050a9"
TEST_DIGEST = "0" * 64
TEST_FEASIBLE_PERMUTATION = (
    "g05",
    "g08",
    "g00",
    "g20",
    "g10",
    "g15",
    "g22",
    "g17",
    "g18",
    "g13",
    "g07",
    "g03",
)
TEST_INFEASIBLE_PERMUTATION = (
    "g23",
    "g21",
    "g09",
    "g19",
    "g14",
    "g11",
    "g01",
    "g06",
    "g04",
    "g12",
    "g16",
    "g02",
)
CHAIN_DEFINITION = (
    "recompute outputValue; verify the certificate-bound signature; validate "
    "certificate identity and validity, URI-chain-pulse-time relations, "
    "predecessor linkage, and the frozen accepted status-code mask"
)
FIRSTNESS_DEFINITION = (
    "the candidate is the first chain-valid pulse with timestamp at or after "
    "the target, established from archived target, next, and previous "
    "responses plus every intervening pulse"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _parent() -> dict[str, Any]:
    return json.loads(PARENT_SPEC_PATH.read_text(encoding="ascii"))


def _write_json(path: Path, record: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n",
        encoding="ascii",
        newline="\n",
    )


def _write_text(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload, encoding="ascii", newline="\n")


def _binding(root: Path, path: Path) -> dict[str, str]:
    return {
        "path": path.relative_to(root).as_posix(),
        "sha256": _sha256(path),
    }


def _operational_fixture(root: Path) -> tuple[dict[str, Any], dict[str, Path]]:
    amendment_path = root / "docs/paper/e1-blind-cohort-amendment-v2.json"
    amendment_path.parent.mkdir(parents=True, exist_ok=True)
    amendment_path.write_bytes(SPEC_PATH.read_bytes())

    calibration_path = root / "evidence/e1/limits-calibration.txt"
    _write_text(calibration_path, "synthetic-and-development-only\n")
    limits_path = root / "docs/paper/e1-exact-execution-limits-v1.json"
    limits = {
        "schema": "waferqeq.e1-exact-execution-limits",
        "version": 1,
        "status": "frozen-before-beacon-and-outcome",
        "calibration_data_policy": (
            "development-and-synthetic-fixtures-only-no-validation-or-blind-cases"
        ),
        "calibration_evidence": _binding(root, calibration_path),
        "canonicalization_feasibility_query_limit": 4096,
        "case_order": "lexicographic-case-id",
        "documented_infrastructure_failure_policy": (
            "one documented rerun only under the identical frozen limits"
        ),
        "exact_complete_statuses": {
            "batch": "optimal-zero-gap",
            "canonicalization": "complete",
            "epoch": "optimal-zero-gap",
            "replay": "exact-and-independently-verified",
        },
        "hard_memory_limit_bytes": 8_589_934_592,
        "horizon_policy": "frozen-constructive-upper-bound-v1",
        "incumbent_policy": "frozen-incumbent-policy-v1",
        "integrality_tolerance": 1e-9,
        "machine_class": "frozen-test-machine-class",
        "max_parallel_cases": 1,
        "no_adaptive_retry": True,
        "no_cap_change_after_outcome": True,
        "no_denominator_relaxation": True,
        "per_milp_query_node_limit": 1_000_000,
        "per_milp_query_time_limit_seconds": 600,
        "presolve": True,
        "process_crash_policy": "retain-failure-no-restart",
        "solver_determinism_settings": {"parallel": "off"},
        "solver_random_seed": 0,
        "thread_count": 1,
        "tool_versions": {
            "highs": "test-1.0",
            "python": "test-3.11",
            "scipy": "test-1.13",
        },
        "total_case_wall_limit_seconds": 7200,
    }
    _write_json(limits_path, limits)

    contract_path = root / "docs/paper/e1-beacon-evidence-contract-v1.json"
    contract = {
        "schema": "waferqeq.nist-beacon-dual-verifier-evidence-contract",
        "version": 1,
        "status": "frozen-before-beacon",
        "accepted_status_code_mask": [0],
        "agreement_fields": [
            "candidate_uri",
            "chain_valid",
            "firstness",
            "output_value",
            "signature_valid",
            "timestamp",
        ],
        "api_schema_version": "frozen-test-schema-v1",
        "certificate_policy": "frozen-test-certificate-policy",
        "chain_validity_definition": CHAIN_DEFINITION,
        "failure_policy": (
            "fail-closed-on-missing-evidence-schema-drift-or-verifier-disagreement"
        ),
        "firstness_definition": FIRSTNESS_DEFINITION,
        "official_https_endpoints": {
            "chain": "https://example.invalid/beacon/chain/1",
            "time": "https://example.invalid/beacon/time/0",
        },
        "output_value_normalization": "128-lowercase-hex-digits",
        "polling_outage_retry_policy": "frozen-test-polling-policy",
        "required_raw_artifacts": [
            "anchor_pulse_bytes",
            "candidate_pulse_bytes",
            "candidate_predecessor_bytes",
            "candidate_successor_bytes",
            "certificate_bytes",
            "http_metadata",
            "intervening_pulse_bytes",
            "next_response_bytes",
            "previous_response_bytes",
            "target_response_bytes",
        ],
        "selection_target_utc": "2026-08-10T00:00:00Z",
        "timestamp_field_and_millisecond_conversion": (
            "freeze the exact NIST timestamp field; parse integer milliseconds "
            "since the Unix epoch; compare canonical UTC instants"
        ),
        "unavailable_after_seconds": 86_400,
    }
    _write_json(contract_path, contract)

    closure_paths: list[Path] = []
    source_paths: list[Path] = []
    for label, owner in (("alpha", "owner-alpha"), ("beta", "owner-beta")):
        source_path = root / f"tools/beacon_{label}.py"
        report_path = root / f"evidence/e1/beacon_{label}_historical.txt"
        closure_path = root / f"docs/paper/beacon-{label}-closure.json"
        _write_text(source_path, f"# independent {label} verifier\n")
        _write_text(report_path, f"historical differential tests: {label}\n")
        closure = {
            "schema": "waferqeq.nist-beacon-verifier-source-closure",
            "version": 1,
            "status": "frozen-before-beacon",
            "verifier_id": label,
            "implementation_owner": owner,
            "independence_declaration": (
                "no shared validation core with the other frozen verifier"
            ),
            "source_files": [_binding(root, source_path)],
            "historical_differential_test_report": _binding(root, report_path),
        }
        _write_json(closure_path, closure)
        closure_paths.append(closure_path)
        source_paths.append(source_path)

    receipt_path = root / "evidence/e1/operational-freeze-timestamp.tsr"
    _write_text(receipt_path, "external-test-timestamp-receipt\n")
    closure_bindings = sorted(
        (_binding(root, path) for path in closure_paths),
        key=lambda item: item["sha256"],
    )
    index = {
        "schema": "waferqeq.e1-operational-freeze-index",
        "version": 1,
        "status": "frozen-committed-and-externally-timestamped",
        "freeze_completed_utc": "2026-08-09T00:00:00Z",
        "commit_sha": "a" * 40,
        "amendment_spec": _binding(root, amendment_path),
        "external_timestamp_receipt": _binding(root, receipt_path),
        "exact_execution_limits_manifest": _binding(root, limits_path),
        "beacon_evidence_contract": _binding(root, contract_path),
        "beacon_verifier_source_closures": closure_bindings,
    }
    return index, {
        "limits": limits_path,
        "contract": contract_path,
        "closure_alpha": closure_paths[0],
        "closure_beta": closure_paths[1],
        "source_alpha": source_paths[0],
        "source_beta": source_paths[1],
    }


def test_v2_candidate_binds_unchanged_parent_bytes_and_source_closure() -> None:
    spec, digest = load_amendment_spec(SPEC_PATH)
    assert digest == SPEC_SHA256
    assert _sha256(SPEC_PATH) == SPEC_SHA256
    assert SPEC_SHA256 in DOC_PATH.read_text(encoding="utf-8")
    assert _sha256(PREREG_PATH) == PREREG_SHA256
    assert _sha256(PARENT_SPEC_PATH) == PARENT_SPEC_SHA256
    assert _sha256(V1_MODULE_PATH) == V1_MODULE_SHA256
    assert _sha256(V1_TEST_PATH) == V1_TEST_SHA256
    assert spec["protected_preregistration"]["sha256"] == PREREG_SHA256
    assert spec["protected_v1_freeze_candidate"]["sha256"] == PARENT_SPEC_SHA256
    for entry in spec["source_closure"]:
        assert _sha256(REPO / entry["path"]) == entry["sha256"]


def test_v2_amends_only_split_and_denominator_and_is_nonshrinkable() -> None:
    spec, _ = load_amendment_spec(SPEC_PATH)
    assert spec["amended_split"]["validation_feasible_group_count"] == 4
    assert spec["amended_split"]["validation_infeasible_group_count"] == 4
    assert spec["amended_split"]["blind_feasible_group_count"] == 8
    assert spec["amended_split"]["blind_infeasible_group_count"] == 8
    assert (
        spec["analysis_denominator_policy"]["required_blind_exact_complete_case_count"]
        == 80
    )
    assert spec["retained_v1_contracts"] == [
        "24 fixed generator groups and every group definition",
        "10 case variants per group and 240 total cases",
        "12 intended-feasible and 12 intended-infeasible groups",
        "beacon target, output normalization, and root-seed formula",
        "case generator, topology cap, output encoding, and source closure",
        "whole-group integrity and no replacement or resampling",
    ]

    weakened = deepcopy(spec)
    weakened["analysis_denominator_policy"][
        "required_blind_exact_complete_case_count"
    ] = 79
    with pytest.raises(FreezeMismatch, match="denominator"):
        validate_amendment_spec(
            weakened,
            check_protected_files=False,
            check_source_closure=False,
        )

    extra = deepcopy(spec)
    extra["post_outcome_override"] = True
    with pytest.raises(FreezeMismatch, match="fields"):
        validate_amendment_spec(
            extra,
            check_protected_files=False,
            check_source_closure=False,
        )


def test_synthetic_split_has_fixed_vector_and_exact_4_4_8_8_strata() -> None:
    spec, _ = load_amendment_spec(SPEC_PATH)
    parent = _parent()
    split = build_synthetic_test_split(TEST_DIGEST, spec, parent)
    assert split.authority == "synthetic-test-vector-only-not-cohort-evidence"
    assert split.feasible_permutation == TEST_FEASIBLE_PERMUTATION
    assert split.infeasible_permutation == TEST_INFEASIBLE_PERMUTATION

    feasibility = {
        group["group_id"]: group["intended_feasibility"] for group in parent["groups"]
    }
    assert Counter(feasibility[group] for group in split.validation_groups) == {
        "feasible": 4,
        "infeasible": 4,
    }
    assert Counter(feasibility[group] for group in split.blind_groups) == {
        "feasible": 8,
        "infeasible": 8,
    }
    assert set(split.validation_groups).isdisjoint(split.blind_groups)
    assert set(split.validation_groups + split.blind_groups) == set(feasibility)


def test_split_rejects_semantically_changed_parent_even_if_v1_validator_accepts() -> (
    None
):
    spec, _ = load_amendment_spec(SPEC_PATH)
    changed_parent = _parent()
    changed_parent["unbound_extra_field"] = "would-have-been-ignored-by-v1"
    with pytest.raises(FreezeMismatch, match="protected bytes"):
        build_synthetic_test_split(TEST_DIGEST, spec, changed_parent)


def test_synthetic_split_is_hash_seed_stable_without_case_generation() -> None:
    script = """
import json
from pathlib import Path
from waferqeq_compiler.e1_blind_cohort_v2 import (
    build_synthetic_test_split, load_amendment_spec,
)
spec, _ = load_amendment_spec(
    Path('docs/paper/e1-blind-cohort-amendment-v2.json')
)
parent = json.loads(
    Path('docs/paper/e1-blind-cohort-freeze-candidate-v1.json').read_text(
        encoding='ascii'
    )
)
split = build_synthetic_test_split('0' * 64, spec, parent)
print('|'.join(split.validation_groups))
print('|'.join(split.blind_groups))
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
        outputs.append(completed.stdout)
    assert len(set(outputs)) == 1


def test_no_authoritative_split_or_case_builder_is_exposed() -> None:
    assert not hasattr(v2, "build_authoritative_cohort_bundle")
    assert not hasattr(v2, "build_authoritative_split")
    assert not hasattr(v2, "derive_root_seed")
    assert not hasattr(v2, "generate_case_record")
    assert hasattr(v2, "assert_operational_freezes_ready")


def test_repository_authority_gate_is_currently_blocked() -> None:
    missing_index = REPO / "docs/paper/e1-operational-freeze-index-v1.json"
    assert not missing_index.exists()
    with pytest.raises(FreezeMismatch, match="operational freeze index is unavailable"):
        assert_operational_freezes_ready(
            amendment_spec_path=SPEC_PATH,
            protected_v1_spec_path=PARENT_SPEC_PATH,
            operational_index_path=missing_index,
            operational_index_sha256="0" * 64,
        )


def test_content_addressed_operational_contract_accepts_complete_test_fixture(
    tmp_path: Path,
) -> None:
    index, _ = _operational_fixture(tmp_path)
    binding = validate_operational_freeze_index(index, repository_root=tmp_path)
    assert binding.amendment_spec_sha256 == SPEC_SHA256
    assert binding.operational_freeze_commit_sha == "a" * 40
    assert len(binding.verifier_source_closure_sha256) == 2
    assert binding.verifier_source_closure_sha256 == tuple(
        sorted(binding.verifier_source_closure_sha256)
    )


def test_limits_cannot_be_calibrated_on_validation_or_blind_outcomes(
    tmp_path: Path,
) -> None:
    index, paths = _operational_fixture(tmp_path)
    limits = json.loads(paths["limits"].read_text(encoding="ascii"))
    limits["calibration_data_policy"] = "blind-case-pilot"
    _write_json(paths["limits"], limits)
    index["exact_execution_limits_manifest"] = _binding(tmp_path, paths["limits"])
    with pytest.raises(FreezeMismatch, match="calibration policy"):
        validate_operational_freeze_index(index, repository_root=tmp_path)


def test_caller_boolean_cannot_replace_dual_verifier_evidence_contract(
    tmp_path: Path,
) -> None:
    index, paths = _operational_fixture(tmp_path)
    contract = json.loads(paths["contract"].read_text(encoding="ascii"))
    contract["firstness_definition"] = "caller supplied true Boolean"
    _write_json(paths["contract"], contract)
    index["beacon_evidence_contract"] = _binding(tmp_path, paths["contract"])
    with pytest.raises(FreezeMismatch, match="evidence semantics"):
        validate_operational_freeze_index(index, repository_root=tmp_path)


def test_verifier_implementations_must_have_disjoint_source_content(
    tmp_path: Path,
) -> None:
    index, paths = _operational_fixture(tmp_path)
    paths["source_beta"].write_bytes(paths["source_alpha"].read_bytes())
    beta = json.loads(paths["closure_beta"].read_text(encoding="ascii"))
    beta["source_files"] = [_binding(tmp_path, paths["source_beta"])]
    _write_json(paths["closure_beta"], beta)
    index["beacon_verifier_source_closures"] = sorted(
        (
            _binding(tmp_path, paths["closure_alpha"]),
            _binding(tmp_path, paths["closure_beta"]),
        ),
        key=lambda item: item["sha256"],
    )
    with pytest.raises(FreezeMismatch, match="must not overlap"):
        validate_operational_freeze_index(index, repository_root=tmp_path)


def test_duplicate_json_keys_fail_at_any_object_depth(tmp_path: Path) -> None:
    duplicate = SPEC_PATH.read_text(encoding="ascii").replace(
        '    "blind_feasible_group_count": 8,',
        '    "blind_feasible_group_count": 7,\n    "blind_feasible_group_count": 8,',
        1,
    )
    path = tmp_path / "duplicate-amendment.json"
    path.write_text(duplicate, encoding="ascii", newline="\n")
    with pytest.raises(
        FreezeMismatch,
        match="duplicate JSON key 'blind_feasible_group_count'",
    ):
        load_amendment_spec(path)


@pytest.mark.parametrize(
    "path",
    (
        "../outside/file.json",
        "./nested/file.json",
        "nested//file.json",
        "nested/./file.json",
        "nested/file.json/",
        "/absolute/file.json",
        r"nested\file.json",
    ),
)
def test_content_address_paths_require_canonical_posix_spelling(path: str) -> None:
    with pytest.raises(FreezeMismatch, match="POSIX|canonical"):
        v2._safe_relative_path(path, "adversarial test path")
    assert (
        v2._safe_relative_path(
            "nested/file.json",
            "canonical test path",
        )
        == "nested/file.json"
    )


def test_content_address_rejects_symlink_parent_escape_where_supported(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "repository"
    outside = tmp_path / "outside"
    repository.mkdir()
    outside.mkdir()
    payload = outside / "payload.bin"
    payload.write_bytes(b"outside repository\n")
    link = repository / "linked"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except (NotImplementedError, OSError) as error:
        pytest.skip(f"filesystem symlinks are unavailable: {error}")

    binding = {
        "path": "linked/payload.bin",
        "sha256": _sha256(payload),
    }
    with pytest.raises(FreezeMismatch, match="symlink|escapes"):
        v2._validate_content_address(repository, binding, "adversarial artifact")


def test_content_address_rejects_portable_lexical_escape(tmp_path: Path) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    payload = tmp_path / "outside.bin"
    payload.write_bytes(b"outside repository\n")
    binding = {
        "path": "../outside.bin",
        "sha256": _sha256(payload),
    }
    with pytest.raises(FreezeMismatch, match="canonical|repository"):
        v2._validate_content_address(repository, binding, "adversarial artifact")


def test_content_address_portably_rejects_resolved_escape(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    bound = repository / "bound.bin"
    bound.write_bytes(b"bound bytes\n")
    outside = tmp_path / "outside.bin"
    outside.write_bytes(bound.read_bytes())
    binding = {
        "path": "bound.bin",
        "sha256": _sha256(bound),
    }

    path_type = type(bound)
    original_resolve = path_type.resolve

    def simulated_resolve(path: Path, *, strict: bool = False) -> Path:
        if path == bound:
            return outside.absolute()
        return original_resolve(path, strict=strict)

    monkeypatch.setattr(path_type, "resolve", simulated_resolve)
    with pytest.raises(FreezeMismatch, match="escapes the repository"):
        v2._validate_content_address(repository, binding, "adversarial artifact")
