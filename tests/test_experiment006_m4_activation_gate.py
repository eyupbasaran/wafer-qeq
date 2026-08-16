from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "experiments/006_cho105_sparse_wse/m4_activation_gate.py"
SPEC = importlib.util.spec_from_file_location("m4_activation_gate", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _binding(path: Path, relative: str) -> dict[str, object]:
    return {
        "path": relative,
        "sha256": _sha256(path),
        "bytes": path.stat().st_size,
    }


def _preactivation_record() -> dict[str, object]:
    return {
        "schema": (
            "waferqeq.m4-sparse-multicast-one-shot-"
            "preactivation-qualification"
        ),
        "version": 1,
        "recorded_date_utc": "2026-08-16T12:34:56Z",
        "status": "compiler-free-one-shot-repair-passed",
        "source": {
            "branch": "agent/m4-sparse-multicast-v2",
            "governance_repair_commit": "1" * 40,
            "qualified_scientific_source_commit": GATE.QUALIFIED_SOURCE_COMMIT,
            "prior_qualification_custody_commit": (
                GATE.QUALIFICATION_CUSTODY_COMMIT
            ),
            "remote": "https://github.com/eyupbasaran/wafer-qeq.git",
            "private": True,
        },
        "execution_environment": copy.deepcopy(
            GATE.EXPECTED_PREACTIVATION_ENVIRONMENT
        ),
        "inputs": copy.deepcopy(GATE.EXPECTED_PREACTIVATION_INPUTS),
        "qualification": {
            "bash_syntax_passed": True,
            "focused_test_modules": copy.deepcopy(GATE.EXPECTED_FOCUSED_MODULES),
            "tests": {
                "count": GATE.EXPECTED_FOCUSED_TEST_COUNT,
                "failures": 0,
                "errors": 0,
                "skipped": 0,
            },
            "junit_sha256": "a" * 64,
            "wrapper_sha256": GATE.EXPECTED_WRAPPER_SHA256,
            "source_bindings_verified": True,
            "launcher_hashes_verified": True,
            "host_oracle": copy.deepcopy(GATE.EXPECTED_HOST_ORACLE),
            "host_only_sha256": "b" * 64,
            "inactive_activation_gate": {
                "rejected": True,
                "exit_status": 1,
                "stdout_sha256": "c" * 64,
                "stderr_sha256": "d" * 64,
                "exit_status_sha256": "e" * 64,
            },
        },
        "authority": copy.deepcopy(GATE.EXPECTED_PREACTIVATION_AUTHORITY),
        "claim_boundary": GATE.PREACTIVATION_CLAIM_BOUNDARY,
    }


def _fixture(
    tmp_path: Path, *, active: bool = True
) -> tuple[Path, Path, Path, Path]:
    amendment = tmp_path / "amendment.md"
    amendment.write_text("prospective amendment\n", encoding="utf-8")
    freeze_1 = tmp_path / "freeze-1.json"
    freeze_1.write_text("{}\n", encoding="utf-8")
    preactivation = tmp_path / "preactivation.json"
    preactivation.write_text(
        json.dumps(_preactivation_record()), encoding="utf-8"
    )
    authority = (
        copy.deepcopy(GATE.EXPECTED_AUTHORITY)
        if active
        else {key: False for key in GATE.EXPECTED_AUTHORITY}
    )
    receipt = {
        "schema": GATE.SCHEMA,
        "version": 1,
        "status": GATE.ACTIVE_STATUS if active else "owner-review-pending-inactive",
        "freeze_date_utc": "2026-08-16",
        "authority": authority,
        "owner_approval": copy.deepcopy(GATE.EXPECTED_OWNER_APPROVAL),
        "execution_scope": copy.deepcopy(GATE.EXPECTED_EXECUTION_SCOPE),
        "bindings": {
            "amendment_2": _binding(amendment, GATE.AMENDMENT_2_RELATIVE),
            "amendment_1_freeze": _binding(
                freeze_1, GATE.AMENDMENT_1_FREEZE_RELATIVE
            ),
            "preactivation_qualification": _binding(
                preactivation, GATE.PREACTIVATION_RELATIVE
            ),
            "qualified_source_commit": GATE.QUALIFIED_SOURCE_COMMIT,
            "qualification_custody_commit": GATE.QUALIFICATION_CUSTODY_COMMIT,
            "governance_repair_commit": "1" * 40,
            "activation_parent_commit": "2" * 40,
        },
        "pre_activation_observations": copy.deepcopy(
            GATE.EXPECTED_PRE_ACTIVATION_OBSERVATIONS
        ),
        "claim_boundary": GATE.ACTIVE_CLAIM_BOUNDARY,
    }
    receipt_path = tmp_path / "receipt.json"
    receipt_path.write_text(json.dumps(receipt), encoding="utf-8")
    return receipt_path, amendment, freeze_1, preactivation


def _validate(paths: tuple[Path, Path, Path, Path]) -> dict[str, object]:
    return GATE.validate_activation(*paths)


def _record(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, record: dict[str, object]) -> None:
    path.write_text(json.dumps(record), encoding="utf-8")


def _rebind_preactivation(paths: tuple[Path, Path, Path, Path]) -> None:
    receipt = _record(paths[0])
    receipt["bindings"]["preactivation_qualification"] = _binding(
        paths[3], GATE.PREACTIVATION_RELATIVE
    )
    _write(paths[0], receipt)


def test_active_bound_one_shot_receipt_passes(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    result = _validate(paths)
    assert result["status"] == "activation-gate-passed"
    assert result["campaign_id"] == "m4-v2-run-001"
    assert result["custody"]["governance_repair_commit"] == "1" * 40
    assert "no compiler" in result["claim_boundary"]


def test_inactive_receipt_fails_before_future_qualification_lookup(
    tmp_path: Path,
) -> None:
    paths = _fixture(tmp_path, active=False)
    paths[3].unlink()
    with pytest.raises(ValueError, match="inactive"):
        _validate(paths)


def test_missing_authority_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["authority"]["retained_timing_authorized"] = False
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="authority differs"):
        _validate(paths)


def test_numeric_boolean_authority_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["authority"]["compile_authorized"] = 1
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="authority differs"):
        _validate(paths)


def test_physical_wse_authority_is_rejected(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["authority"]["physical_wse3_execution_authorized"] = True
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="authority differs"):
        _validate(paths)


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("compile", "cslc_invocations_exactly", 2),
        ("compile", "automatic_retry_authorized", True),
        ("qualification", "arm_order", ["S", "P"]),
        ("qualification", "timing_enabled", True),
        ("retained", "conditionally_authorized", False),
        ("retained", "arm_order", ["P", "S", "P", "S"]),
    ],
)
def test_execution_scope_mutations_fail_closed(
    tmp_path: Path, section: str, key: str, value: object
) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["execution_scope"][section][key] = value
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="execution scope differs"):
        _validate(paths)


def test_owner_approval_mutation_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["owner_approval"]["automatic_retry_authorized"] = True
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="owner approval differs"):
        _validate(paths)


def test_unknown_top_level_claim_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["contradictory_extra_authority"] = True
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="top-level keys differ"):
        _validate(paths)


def test_missing_pre_activation_observation_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    del receipt["pre_activation_observations"]["physical_wse3_executed"]
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="observations differ"):
        _validate(paths)


def test_duplicate_json_key_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    text = paths[0].read_text(encoding="utf-8")
    needle = '"status": "active-owner-authorized"'
    paths[0].write_text(
        text.replace(needle, f"{needle}, {needle}", 1), encoding="utf-8"
    )
    with pytest.raises(ValueError, match="not strict UTF-8 JSON"):
        _validate(paths)


def test_nonfinite_json_number_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    text = paths[0].read_text(encoding="utf-8")
    paths[0].write_text(
        text.replace('"campaigns_maximum": 1', '"campaigns_maximum": NaN', 1),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="not strict UTF-8 JSON"):
        _validate(paths)


def test_amendment_tamper_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    paths[1].write_text("changed\n", encoding="utf-8")
    with pytest.raises(ValueError, match="binding differs"):
        _validate(paths)


def test_preactivation_tamper_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    paths[3].write_text("{}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="binding differs"):
        _validate(paths)


def test_preactivation_execution_claim_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    preactivation = _record(paths[3])
    preactivation["execution_environment"]["compiler_invoked"] = True
    _write(paths[3], preactivation)
    _rebind_preactivation(paths)
    with pytest.raises(ValueError, match="execution environment differs"):
        _validate(paths)


def test_trivial_preactivation_test_count_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    preactivation = _record(paths[3])
    preactivation["qualification"]["tests"]["count"] = 1
    _write(paths[3], preactivation)
    _rebind_preactivation(paths)
    with pytest.raises(ValueError, match="test gate differs"):
        _validate(paths)


def test_governance_commit_must_match_qualification(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["bindings"]["governance_repair_commit"] = "3" * 40
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="governance repair commit binding differs"):
        _validate(paths)


def test_activation_parent_must_include_qualification_record(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["bindings"]["activation_parent_commit"] = "1" * 40
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="must include the qualification receipt"):
        _validate(paths)
