from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"
SPEC = importlib.util.spec_from_file_location("m4_run002_activation_gate", MODULE_PATH)
assert SPEC is not None and SPEC.loader is not None
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)

AMENDMENT = (
    ROOT / "experiments/006_cho105_sparse_wse/"
    "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md"
)
AMENDMENT_2_RECEIPT = (
    ROOT / "provenance/protocol_freezes/m4_sparse_multicast_amendment_2_freeze_v1.json"
)
HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE = (
    ROOT / GATE.HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE
)
PRIOR_ACTIVE_AMENDMENT_3_RECEIPT = ROOT / GATE.AMENDMENT_3_RECEIPT_RELATIVE
CLOSURE = ROOT / "provenance/m4/m4_v2_run001_failure_closure_v1.json"
ARCHIVE_MANIFEST = (
    ROOT / "provenance/m4/run001-evidence/m4_v2_run001_failure_archive_manifest_v1.json"
)
RUN001_FAILURE_VERIFIER_V2 = ROOT / GATE.FAILURE_VERIFIER_V2_RELATIVE
PE = ROOT / "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl"
ADDENDUM = ROOT / GATE.CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE
Q3_ATTEMPT001_FAILURE_CLOSURE = ROOT / GATE.Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE
Q4_ATTEMPT002_FAILURE_CLOSURE = ROOT / GATE.Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE
Q4_ATTEMPT002_FAILURE_VERIFIER_V1 = (
    ROOT / GATE.Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE
)
Q4_ATTEMPT002_FAILURE_VERIFIER_V2 = (
    ROOT / GATE.Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE
)
Q4_ATTEMPT003_FAILURE_CLOSURE = ROOT / GATE.Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE
Q4_ATTEMPT003_FAILURE_VERIFIER = ROOT / GATE.Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE
Q4_ATTEMPT004_FAILURE_CLOSURE = ROOT / GATE.Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE
Q4_ATTEMPT004_FAILURE_VERIFIER = ROOT / GATE.Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE
Q4_ATTEMPT005_FAILURE_CLOSURE = ROOT / GATE.Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE
Q4_ATTEMPT005_FAILURE_VERIFIER = ROOT / GATE.Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE
Q4_ATTEMPT006_FAILURE_CLOSURE = ROOT / GATE.Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE
Q4_ATTEMPT006_FAILURE_VERIFIER = ROOT / GATE.Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE
MOUNT_DENIAL_SEMANTICS_ERRATUM = ROOT / GATE.MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE
PYTHON_ISOLATION_SEMANTICS_ERRATUM = (
    ROOT / GATE.PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE
)
HOME_CONTAINMENT_SEMANTICS_ERRATUM = (
    ROOT / GATE.HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE
)
RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM = (
    ROOT / GATE.RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE
)
CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM = (
    ROOT / GATE.CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE
)
ACTIVATION_RECEIPT_PROVENANCE_ERRATUM = (
    ROOT / GATE.ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE
)
Q7_QUALIFICATION_NAMESPACE_ERRATUM = (
    ROOT / GATE.Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE
)
ENDPOINT_AND_Q7_WINDOW_ERRATUM = ROOT / GATE.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _binding(path: Path, relative: str) -> dict[str, object]:
    return {
        "path": relative,
        "sha256": _sha256(path),
        "bytes": path.stat().st_size,
    }


def _write(path: Path, value: dict[str, object]) -> None:
    path.write_text(
        json.dumps(value, sort_keys=True, separators=(",", ":")),
        encoding="utf-8",
    )


def _record(path: Path) -> dict[str, object]:
    value = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(value, dict)
    return value


def _copy(source: Path, target: Path) -> None:
    target.write_bytes(source.read_bytes())


def _census_observation(timestamp: str) -> dict[str, object]:
    return {
        "observed_date_utc": timestamp,
        "observation_scope": GATE.POINT_IN_TIME_PROCESS_SCOPE,
        "command": "ps -ww -eo pid=,ppid=,args=",
        "relevant_process_count": 0,
        "relevant_processes": [],
    }


def _host_machine_identity_evidence(
    governance_commit: str = "1" * 40,
    attempt: int = 8,
) -> dict[str, object]:
    record = {
        "authority": copy.deepcopy(GATE.EXPECTED_PREACTIVATION_AUTHORITY),
        "claim_boundary": GATE.HOST_MACHINE_IDENTITY_EVIDENCE_CLAIM_BOUNDARY,
        "governance_commit": governance_commit,
        "host_machine_identity": copy.deepcopy(GATE.EXPECTED_HOST_MACHINE_IDENTITY),
        "observation_scope": GATE.POINT_IN_TIME_FILESYSTEM_SCOPE,
        "observed_date_utc": "2026-09-02T12:34:52Z",
        "schema": GATE.HOST_MACHINE_IDENTITY_EVIDENCE_SCHEMA,
        "status": GATE.HOST_MACHINE_IDENTITY_EVIDENCE_STATUS,
        "version": 1,
    }
    rendered = (
        json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode("ascii")
    return {
        "path": (
            "results/m4-run002-q7-preactivation-"
            f"{governance_commit[:12]}-attempt-{attempt:03d}/"
            "records/host-machine-identity.json"
        ),
        "bytes": len(rendered),
        "sha256": hashlib.sha256(rendered).hexdigest(),
        "host_rehashed": True,
        "record": record,
    }


def _home_control(
    governance_commit: str,
    attempt: int = 8,
) -> dict[str, object]:
    payload = f"waferqeq-q7-unbound-control-{governance_commit[:12]}\n".encode()
    snapshot = {
        "present": True,
        "symlink": False,
        "type": "regular",
        "mode": "0400",
        "bytes": 41,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "device_inode": "2049:7312",
    }
    return {
        "path": (
            "/home/ubuntu/waferqeq-q7-unbound-control-"
            f"{governance_commit[:12]}-attempt-{attempt:03d}.txt"
        ),
        "inside_visible": False,
        "before": copy.deepcopy(snapshot),
        "after": copy.deepcopy(snapshot),
        "host_unchanged_after_probe": True,
    }


def _container_bind_contract(
    junit_sha256: str,
    governance_commit: str = "1" * 40,
    attempt: int = 8,
) -> dict[str, object]:
    result = copy.deepcopy(GATE.EXPECTED_CONTAINER_BIND_LEDGER_FIXED)
    for role in GATE.READ_ONLY_CONTAINER_BIND_ROLES:
        result[role]["write_open_rejected"] = True
        result[role]["write_open_errno"] = {
            "name": "EACCES",
            "number": 13,
        }
    raw_line = (
        "124 113 0:98 / /home/ubuntu rw,nosuid,nodev - "
        "tmpfs tmpfs rw,size=65536k,mode=700,uid=1000,gid=1000"
    )
    result["contained_home_mount"] = {
        "classification": "containall-private-home",
        "path": "/home/ubuntu",
        "mountinfo_exact_target": True,
        "mountinfo": {
            "raw_line": raw_line,
            "raw_line_sha256": hashlib.sha256(raw_line.encode()).hexdigest(),
            "mount_id": 124,
            "parent_id": 113,
            "major_minor": "0:98",
            "root": "/",
            "mount_point": "/home/ubuntu",
            "mount_options": ["rw", "nosuid", "nodev"],
            "optional_fields": [],
            "filesystem_type": "tmpfs",
            "mount_source": "tmpfs",
            "super_options": [
                "rw",
                "size=65536k",
                "mode=700",
                "uid=1000",
                "gid=1000",
            ],
        },
        "host_home_control": _home_control(governance_commit, attempt),
    }
    result["repository_root_persistence"] = {
        "qualified_output": {
            "path_role": "qualified-output-probe",
            "inside_bytes": 17,
            "inside_sha256": "e" * 64,
            "host_bytes": 17,
            "host_sha256": "e" * 64,
            "persisted": True,
            "host_rehashed": True,
        },
        "focused_tests_junit": {
            "path_role": "focused-tests-junit",
            "inside_bytes": 23,
            "inside_sha256": junit_sha256,
            "host_bytes": 23,
            "host_sha256": junit_sha256,
            "persisted": True,
            "host_rehashed": True,
        },
        "both_persisted_and_host_rehashed": True,
    }
    return result


def _preactivation(
    amendment: Path,
    amendment_2: Path,
    closure: Path,
    archive_manifest: Path,
    run001_failure_verifier_v2: Path,
    repaired_pe: Path,
    addendum: Path,
    q3_attempt001_failure_closure: Path,
    q4_attempt002_failure_closure: Path,
    q4_attempt002_failure_verifier_v1: Path,
    q4_attempt002_failure_verifier_v2: Path,
    q4_attempt003_failure_closure: Path,
    q4_attempt003_failure_verifier: Path,
    q4_attempt004_failure_closure: Path,
    q4_attempt004_failure_verifier: Path,
    q4_attempt005_failure_closure: Path,
    q4_attempt005_failure_verifier: Path,
    q4_attempt006_failure_closure: Path,
    q4_attempt006_failure_verifier: Path,
    mount_denial_semantics_erratum: Path,
    python_isolation_semantics_erratum: Path,
    home_containment_semantics_erratum: Path,
    run001_replay_isolation_semantics_erratum: Path,
    container_machine_id_semantics_erratum: Path,
    prior_active_amendment_3_receipt: Path,
    activation_receipt_provenance_erratum: Path,
    q7_qualification_namespace_erratum: Path,
    endpoint_and_q7_window_erratum: Path,
) -> dict[str, object]:
    return {
        "schema": ("waferqeq.m4-sparse-multicast-run002-preactivation-qualification"),
        "version": 7,
        "recorded_date_utc": "2026-09-02T12:34:56Z",
        "status": "compiler-free-run002-preactivation-passed",
        "source": {
            "branch": "agent/m4-sparse-multicast-v2",
            "remote": "https://github.com/eyupbasaran/wafer-qeq.git",
            "private": True,
            "failure_closure_commit": GATE.FAILURE_CLOSURE_COMMIT,
            "source_repair_commit": GATE.SOURCE_REPAIR_COMMIT,
            "governance_commit": "1" * 40,
        },
        "execution_environment": copy.deepcopy(GATE.EXPECTED_PREACTIVATION_ENVIRONMENT),
        "inputs": {
            "amendment_3": _binding(amendment, GATE.AMENDMENT_3_RELATIVE),
            "historical_inactive_amendment3": copy.deepcopy(
                GATE.EXPECTED_HISTORICAL_INACTIVE_AMENDMENT3_PROVENANCE
            ),
            "inactive_activation_repair_receipt": copy.deepcopy(
                GATE.KNOWN_INACTIVE_REPAIR_RECEIPT_BINDING
            ),
            "prior_active_amendment_3_receipt": _binding(
                prior_active_amendment_3_receipt,
                GATE.AMENDMENT_3_RECEIPT_RELATIVE,
            ),
            "activation_receipt_provenance_erratum": _binding(
                activation_receipt_provenance_erratum,
                GATE.ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE,
            ),
            "q7_qualification_namespace_erratum": _binding(
                q7_qualification_namespace_erratum,
                GATE.Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,
            ),
            "endpoint_and_q7_window_erratum": _binding(
                endpoint_and_q7_window_erratum,
                GATE.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,
            ),
            "post_activation_test_fixture_erratum": _binding(
                GATE.POST_ACTIVATION_TEST_FIXTURE_ERRATUM_PATH,
                GATE.POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE,
            ),
            "historical_g13_inactive_activation_repair_fixture": _binding(
                GATE.HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_PATH,
                GATE.HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE,
            ),
            "amendment_2_receipt": _binding(
                amendment_2, GATE.AMENDMENT_2_RECEIPT_RELATIVE
            ),
            "run001_failure_closure": _binding(closure, GATE.FAILURE_CLOSURE_RELATIVE),
            "run001_archive_manifest": _binding(
                archive_manifest, GATE.ARCHIVE_MANIFEST_RELATIVE
            ),
            "external_run001_archive": copy.deepcopy(
                GATE.KNOWN_EXTERNAL_ARCHIVE_BINDING
            ),
            "gate_e_archive": copy.deepcopy(GATE.KNOWN_GATE_E_ARCHIVE_BINDING),
            "run001_failure_verifier_v1": _binding(
                GATE.FAILURE_VERIFIER_V1_PATH, GATE.FAILURE_VERIFIER_V1_RELATIVE
            ),
            "run001_failure_verifier_v2": _binding(
                run001_failure_verifier_v2, GATE.FAILURE_VERIFIER_V2_RELATIVE
            ),
            "governance_tests": [
                _binding(path, relative)
                for path, relative in zip(
                    GATE.GOVERNANCE_TEST_PATHS,
                    GATE.GOVERNANCE_TEST_RELATIVES,
                    strict=True,
                )
            ],
            "repaired_pe": copy.deepcopy(GATE.KNOWN_REPAIRED_PE_BINDING),
            "activation_gate": _binding(GATE.GATE_PATH, GATE.GATE_RELATIVE),
            "wrapper": _binding(GATE.WRAPPER_PATH, GATE.WRAPPER_RELATIVE),
            "container_bind_repair_addendum": _binding(
                addendum, GATE.CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE
            ),
            "q3_attempt001_failure_closure": _binding(
                q3_attempt001_failure_closure,
                GATE.Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE,
            ),
            "q4_attempt002_failure_closure": _binding(
                q4_attempt002_failure_closure,
                GATE.Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE,
            ),
            "q4_attempt002_failure_verifier_v1": _binding(
                q4_attempt002_failure_verifier_v1,
                GATE.Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE,
            ),
            "q4_attempt002_failure_verifier_v2": _binding(
                q4_attempt002_failure_verifier_v2,
                GATE.Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE,
            ),
            "q4_attempt003_failure_closure": _binding(
                q4_attempt003_failure_closure,
                GATE.Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE,
            ),
            "q4_attempt003_failure_verifier": _binding(
                q4_attempt003_failure_verifier,
                GATE.Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE,
            ),
            "q4_attempt004_failure_closure": _binding(
                q4_attempt004_failure_closure,
                GATE.Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE,
            ),
            "q4_attempt004_failure_verifier": _binding(
                q4_attempt004_failure_verifier,
                GATE.Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE,
            ),
            "q4_attempt005_failure_closure": _binding(
                q4_attempt005_failure_closure,
                GATE.Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE,
            ),
            "q4_attempt005_failure_verifier": _binding(
                q4_attempt005_failure_verifier,
                GATE.Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE,
            ),
            "q4_attempt006_failure_closure": _binding(
                q4_attempt006_failure_closure,
                GATE.Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE,
            ),
            "q4_attempt006_failure_verifier": _binding(
                q4_attempt006_failure_verifier,
                GATE.Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE,
            ),
            "mount_denial_semantics_erratum": _binding(
                mount_denial_semantics_erratum,
                GATE.MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE,
            ),
            "python_isolation_semantics_erratum": _binding(
                python_isolation_semantics_erratum,
                GATE.PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
            ),
            "home_containment_semantics_erratum": _binding(
                home_containment_semantics_erratum,
                GATE.HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE,
            ),
            "run001_replay_isolation_semantics_erratum": _binding(
                run001_replay_isolation_semantics_erratum,
                GATE.RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
            ),
            "container_machine_id_semantics_erratum": _binding(
                container_machine_id_semantics_erratum,
                GATE.CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE,
            ),
            "dataset": copy.deepcopy(GATE.EXPECTED_DATASET_INPUTS),
        },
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
            "source_bindings_verified": True,
            "git_custody_verified": True,
            "authorized_host_verified": True,
            "sdk_artifact_verified": True,
            "launcher_hashes_verified": True,
            "run001_failure_closure_replay": {
                "passed": True,
                "exit_status": 0,
                "stdout_bytes": 613,
                "stdout_sha256": GATE.EXPECTED_FAILURE_REPLAY_STDOUT_SHA256,
                "stderr_sha256": (
                    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
                ),
                "result": copy.deepcopy(GATE.EXPECTED_RUN001_FAILURE_REPLAY),
            },
            "q4_attempt002_failure_closure_replay": {
                "passed": True,
                "exit_status": 0,
                "stdout_bytes": 506,
                "stdout_sha256": (
                    GATE.EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY_STDOUT_SHA256
                ),
                "stderr_sha256": GATE.EXPECTED_EMPTY_SHA256,
                "result": copy.deepcopy(GATE.EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY),
            },
            "q4_attempt003_failure_closure_replay": {
                "passed": True,
                "exit_status": 0,
                "stdout_bytes": 586,
                "stdout_sha256": (
                    GATE.EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY_STDOUT_SHA256
                ),
                "stderr_sha256": GATE.EXPECTED_EMPTY_SHA256,
                "result": copy.deepcopy(GATE.EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY),
            },
            "q4_attempt004_failure_closure_replay": {
                "passed": True,
                "exit_status": 0,
                "stdout_bytes": (
                    GATE.EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_BYTES
                ),
                "stdout_sha256": (
                    GATE.EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_SHA256
                ),
                "stderr_sha256": GATE.EXPECTED_EMPTY_SHA256,
                "result": copy.deepcopy(GATE.EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY),
            },
            "q4_attempt005_failure_closure_replay": {
                "passed": True,
                "exit_status": 0,
                "stdout_bytes": (
                    GATE.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_BYTES
                ),
                "stdout_sha256": (
                    GATE.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_SHA256
                ),
                "stderr_sha256": GATE.EXPECTED_EMPTY_SHA256,
                "result": copy.deepcopy(GATE.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY),
            },
            "q4_attempt006_failure_closure_replay": {
                "passed": True,
                "exit_status": 0,
                "stdout_bytes": (
                    GATE.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_BYTES
                ),
                "stdout_sha256": (
                    GATE.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_SHA256
                ),
                "stderr_sha256": GATE.EXPECTED_EMPTY_SHA256,
                "result": copy.deepcopy(GATE.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY),
            },
            "external_run001_archive_verified": True,
            "gate_e_archive_verified": True,
            "repaired_pe_proof": copy.deepcopy(GATE.REPAIRED_PE_PROOF),
            "inactive_activation_gate": {
                "rejected": True,
                "exit_status": 1,
                "error_contains": ("ValueError: activation repair receipt is inactive"),
                "stdout_sha256": "b" * 64,
                "stderr_sha256": "c" * 64,
                "exit_status_sha256": "d" * 64,
            },
            "host_oracle": copy.deepcopy(GATE.EXPECTED_HOST_ORACLE),
            "host_only_sha256": GATE.EXPECTED_HOST_ONLY_SHA256,
            "qualification_namespace": {"series": "q7", "attempt": 8},
            "host_machine_identity_evidence": _host_machine_identity_evidence(),
            "one_shot_state": {
                "observed_date_utc": "2026-09-02T12:34:54Z",
                "observation_scope": GATE.POINT_IN_TIME_FILESYSTEM_SCOPE,
                "run001_claim": copy.deepcopy(GATE.EXPECTED_RUN001_CLAIM),
                "run002_claim": copy.deepcopy(GATE.EXPECTED_RUN002_CLAIM_ABSENCE),
                "run002_results_root": copy.deepcopy(
                    GATE.EXPECTED_RUN002_RESULTS_ABSENCE
                ),
            },
            "live_process_census": {
                "pattern_classes": copy.deepcopy(GATE.EXPECTED_PROCESS_PATTERN_CLASSES),
                "pre": _census_observation("2026-09-02T12:34:53Z"),
                "post": _census_observation("2026-09-02T12:34:55Z"),
                "both_zero_relevant_processes": True,
            },
            "container_bind_contract": _container_bind_contract("a" * 64),
        },
        "authority": copy.deepcopy(GATE.EXPECTED_PREACTIVATION_AUTHORITY),
        "pre_activation_observations": copy.deepcopy(
            GATE.EXPECTED_PRE_ACTIVATION_OBSERVATIONS
        ),
        "claim_boundary": GATE.PREACTIVATION_CLAIM_BOUNDARY,
    }


def _receipt(q3: Path | None, *, active: bool) -> dict[str, object]:
    receipt = copy.deepcopy(_record(HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE))
    if not active:
        return receipt
    assert q3 is not None
    receipt.update(
        {
            "status": GATE.ACTIVE_STATUS,
            "freeze_date_utc": "2026-09-02",
            "authority": copy.deepcopy(GATE.ACTIVE_AUTHORITY),
            "owner_approval": copy.deepcopy(GATE.EXPECTED_OWNER_APPROVAL),
            "execution_scope": copy.deepcopy(GATE.ACTIVE_EXECUTION_SCOPE),
            "claim_boundary": GATE.ACTIVE_REPAIR_CLAIM_BOUNDARY,
        }
    )
    bindings = receipt["bindings"]
    assert isinstance(bindings, dict)
    bindings.update(
        {
            "preactivation_qualification": _binding(q3, GATE.PREACTIVATION_RELATIVE),
            "governance_commit": "1" * 40,
            "qualification_custody_commit": "2" * 40,
            "activation_parent_commit": "2" * 40,
        }
    )
    return receipt


def _fixture(tmp_path: Path, *, active: bool = True) -> tuple[Path, ...]:
    amendment = tmp_path / "amendment-3.md"
    amendment_2 = tmp_path / "amendment-2-receipt.json"
    closure = tmp_path / "failure-closure.json"
    archive_manifest = tmp_path / "archive-manifest.json"
    run001_failure_verifier_v2 = tmp_path / "run001-failure-verifier-v2.py"
    q3 = tmp_path / "preactivation.json"
    repaired_pe = tmp_path / "pe.csl"
    addendum = tmp_path / "container-bind-repair-addendum.md"
    q3_attempt001_failure_closure = tmp_path / "q3-attempt001-closure.json"
    q4_attempt002_failure_closure = tmp_path / "q4-attempt002-closure.json"
    q4_attempt002_failure_verifier_v1 = tmp_path / "q4-attempt002-verifier-v1.py"
    q4_attempt002_failure_verifier_v2 = tmp_path / "q4-attempt002-verifier-v2.py"
    q4_attempt003_failure_closure = tmp_path / "q4-attempt003-closure.json"
    q4_attempt003_failure_verifier = tmp_path / "q4-attempt003-verifier.py"
    q4_attempt004_failure_closure = tmp_path / "q4-attempt004-closure.json"
    q4_attempt004_failure_verifier = tmp_path / "q4-attempt004-verifier.py"
    q4_attempt005_failure_closure = tmp_path / "q4-attempt005-closure.json"
    q4_attempt005_failure_verifier = tmp_path / "q4-attempt005-verifier.py"
    q4_attempt006_failure_closure = tmp_path / "q4-attempt006-closure.json"
    q4_attempt006_failure_verifier = tmp_path / "q4-attempt006-verifier.py"
    mount_denial_semantics_erratum = tmp_path / "mount-denial-erratum.md"
    python_isolation_semantics_erratum = tmp_path / "python-isolation-erratum.md"
    home_containment_semantics_erratum = tmp_path / "home-containment-erratum.md"
    run001_replay_isolation_semantics_erratum = (
        tmp_path / "run001-replay-isolation-erratum.md"
    )
    container_machine_id_semantics_erratum = (
        tmp_path / "container-machine-id-erratum.md"
    )
    prior_active_amendment_3_receipt = tmp_path / "prior-active-amendment3.json"
    activation_receipt_provenance_erratum = (
        tmp_path / "activation-receipt-provenance-erratum.md"
    )
    q7_qualification_namespace_erratum = (
        tmp_path / "q7-qualification-namespace-erratum.md"
    )
    endpoint_and_q7_window_erratum = tmp_path / "endpoint-and-q7-window-erratum.md"
    if active:
        for source, target in (
            (AMENDMENT, amendment),
            (AMENDMENT_2_RECEIPT, amendment_2),
            (CLOSURE, closure),
            (ARCHIVE_MANIFEST, archive_manifest),
            (RUN001_FAILURE_VERIFIER_V2, run001_failure_verifier_v2),
            (PE, repaired_pe),
            (ADDENDUM, addendum),
            (Q3_ATTEMPT001_FAILURE_CLOSURE, q3_attempt001_failure_closure),
            (Q4_ATTEMPT002_FAILURE_CLOSURE, q4_attempt002_failure_closure),
            (
                Q4_ATTEMPT002_FAILURE_VERIFIER_V1,
                q4_attempt002_failure_verifier_v1,
            ),
            (
                Q4_ATTEMPT002_FAILURE_VERIFIER_V2,
                q4_attempt002_failure_verifier_v2,
            ),
            (Q4_ATTEMPT003_FAILURE_CLOSURE, q4_attempt003_failure_closure),
            (Q4_ATTEMPT003_FAILURE_VERIFIER, q4_attempt003_failure_verifier),
            (Q4_ATTEMPT004_FAILURE_CLOSURE, q4_attempt004_failure_closure),
            (Q4_ATTEMPT004_FAILURE_VERIFIER, q4_attempt004_failure_verifier),
            (Q4_ATTEMPT005_FAILURE_CLOSURE, q4_attempt005_failure_closure),
            (Q4_ATTEMPT005_FAILURE_VERIFIER, q4_attempt005_failure_verifier),
            (Q4_ATTEMPT006_FAILURE_CLOSURE, q4_attempt006_failure_closure),
            (Q4_ATTEMPT006_FAILURE_VERIFIER, q4_attempt006_failure_verifier),
            (MOUNT_DENIAL_SEMANTICS_ERRATUM, mount_denial_semantics_erratum),
            (
                PYTHON_ISOLATION_SEMANTICS_ERRATUM,
                python_isolation_semantics_erratum,
            ),
            (
                HOME_CONTAINMENT_SEMANTICS_ERRATUM,
                home_containment_semantics_erratum,
            ),
            (
                RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM,
                run001_replay_isolation_semantics_erratum,
            ),
            (
                CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM,
                container_machine_id_semantics_erratum,
            ),
            (
                PRIOR_ACTIVE_AMENDMENT_3_RECEIPT,
                prior_active_amendment_3_receipt,
            ),
            (
                ACTIVATION_RECEIPT_PROVENANCE_ERRATUM,
                activation_receipt_provenance_erratum,
            ),
            (
                Q7_QUALIFICATION_NAMESPACE_ERRATUM,
                q7_qualification_namespace_erratum,
            ),
            (
                ENDPOINT_AND_Q7_WINDOW_ERRATUM,
                endpoint_and_q7_window_erratum,
            ),
        ):
            _copy(source, target)
        _write(
            q3,
            _preactivation(
                amendment,
                amendment_2,
                closure,
                archive_manifest,
                run001_failure_verifier_v2,
                repaired_pe,
                addendum,
                q3_attempt001_failure_closure,
                q4_attempt002_failure_closure,
                q4_attempt002_failure_verifier_v1,
                q4_attempt002_failure_verifier_v2,
                q4_attempt003_failure_closure,
                q4_attempt003_failure_verifier,
                q4_attempt004_failure_closure,
                q4_attempt004_failure_verifier,
                q4_attempt005_failure_closure,
                q4_attempt005_failure_verifier,
                q4_attempt006_failure_closure,
                q4_attempt006_failure_verifier,
                mount_denial_semantics_erratum,
                python_isolation_semantics_erratum,
                home_containment_semantics_erratum,
                run001_replay_isolation_semantics_erratum,
                container_machine_id_semantics_erratum,
                prior_active_amendment_3_receipt,
                activation_receipt_provenance_erratum,
                q7_qualification_namespace_erratum,
                endpoint_and_q7_window_erratum,
            ),
        )
    receipt = tmp_path / "receipt.json"
    _write(receipt, _receipt(q3 if active else None, active=active))
    return (
        receipt,
        amendment,
        amendment_2,
        closure,
        archive_manifest,
        run001_failure_verifier_v2,
        q3,
        repaired_pe,
        addendum,
        q3_attempt001_failure_closure,
        q4_attempt002_failure_closure,
        q4_attempt002_failure_verifier_v1,
        q4_attempt002_failure_verifier_v2,
        q4_attempt003_failure_closure,
        q4_attempt003_failure_verifier,
        q4_attempt004_failure_closure,
        q4_attempt004_failure_verifier,
        q4_attempt005_failure_closure,
        q4_attempt005_failure_verifier,
        q4_attempt006_failure_closure,
        q4_attempt006_failure_verifier,
        mount_denial_semantics_erratum,
        python_isolation_semantics_erratum,
        home_containment_semantics_erratum,
        run001_replay_isolation_semantics_erratum,
        container_machine_id_semantics_erratum,
        prior_active_amendment_3_receipt,
        activation_receipt_provenance_erratum,
        q7_qualification_namespace_erratum,
        endpoint_and_q7_window_erratum,
    )


def _validate(
    paths: tuple[Path, ...],
) -> dict[str, object]:
    return GATE.validate_activation(*paths)


def _rebind_q3(
    paths: tuple[Path, ...],
) -> None:
    receipt = _record(paths[0])
    receipt["bindings"]["preactivation_qualification"] = _binding(
        paths[6], GATE.PREACTIVATION_RELATIVE
    )
    _write(paths[0], receipt)


def _mutate_q3(
    paths: tuple[Path, ...],
    components: tuple[str, ...],
    value: object,
) -> None:
    record = _record(paths[6])
    target: object = record
    for component in components[:-1]:
        target = target[component]  # type: ignore[index]
    target[components[-1]] = value  # type: ignore[index]
    _write(paths[6], record)
    _rebind_q3(paths)


def _replace_home_mountinfo_raw(
    paths: tuple[Path, ...],
    raw_line: str,
    **updates: object,
) -> None:
    record = _record(paths[6])
    mountinfo = record["qualification"]["container_bind_contract"][
        "contained_home_mount"
    ]["mountinfo"]
    mountinfo["raw_line"] = raw_line
    mountinfo["raw_line_sha256"] = hashlib.sha256(raw_line.encode()).hexdigest()
    mountinfo.update(updates)
    _write(paths[6], record)
    _rebind_q3(paths)


def test_active_exact_run002_receipt_passes(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    result = _validate(paths)
    assert result["status"] == "activation-gate-passed"
    assert result["campaign_id"] == "m4-v2-run-002"
    assert result["custody"] == {
        "failure_closure_commit": GATE.FAILURE_CLOSURE_COMMIT,
        "source_repair_commit": GATE.SOURCE_REPAIR_COMMIT,
        "governance_commit": "1" * 40,
        "qualification_custody_commit": "2" * 40,
        "activation_parent_commit": "2" * 40,
    }
    assert result["authority"]["physical_wse3_execution_authorized"] is False
    assert result["q7_qualification_namespace_erratum_sha256"] == (
        GATE.Q7_QUALIFICATION_NAMESPACE_ERRATUM_SHA256
    )
    assert result["endpoint_and_q7_window_erratum_sha256"] == (
        GATE.ENDPOINT_AND_Q7_WINDOW_ERRATUM_SHA256
    )
    assert result["current_active_activation_receipt_sha256"] == result[
        "receipt_sha256"
    ]
    assert result["post_activation_test_fixture_erratum_sha256"] == (
        GATE.POST_ACTIVATION_TEST_FIXTURE_ERRATUM_SHA256
    )
    assert result["historical_g13_inactive_activation_repair_fixture_sha256"] == (
        GATE.HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_SHA256
    )
    assert result["execution_scope"]["authorized_host"]["ssh_target"] == (
        "ubuntu@13.60.31.131"
    )
    record = _record(paths[6])
    assert record["qualification"]["qualification_namespace"] == {
        "series": "q7",
        "attempt": 8,
    }
    assert record["qualification"]["host_machine_identity_evidence"]["path"] == (
        "results/m4-run002-q7-preactivation-111111111111-attempt-008/"
        "records/host-machine-identity.json"
    )
    host_control = record["qualification"]["container_bind_contract"][
        "contained_home_mount"
    ]["host_home_control"]
    assert host_control["path"] == (
        "/home/ubuntu/waferqeq-q7-unbound-control-111111111111-attempt-008.txt"
    )
    assert host_control["before"]["bytes"] == 41

    later = copy.deepcopy(record)
    later["qualification"]["qualification_namespace"] = {
        "series": "q7",
        "attempt": 9,
    }
    later["qualification"]["host_machine_identity_evidence"] = (
        _host_machine_identity_evidence(attempt=9)
    )
    later["qualification"]["container_bind_contract"]["contained_home_mount"][
        "host_home_control"
    ] = _home_control("1" * 40, attempt=9)
    _write(paths[6], later)
    _rebind_q3(paths)
    assert _validate(paths)["status"] == "activation-gate-passed"

    later["qualification"]["host_machine_identity_evidence"]["path"] = (
        "results/m4-run002-q7-preactivation-111111111111-attempt-008/"
        "records/host-machine-identity.json"
    )
    _write(paths[6], later)
    _rebind_q3(paths)
    with pytest.raises(
        ValueError, match="host machine-identity evidence custody differs"
    ):
        _validate(paths)

    later["qualification"]["host_machine_identity_evidence"] = (
        _host_machine_identity_evidence(attempt=9)
    )
    later["qualification"]["host_machine_identity_evidence"]["path"] = (
        "results/m4-run002-q7-preactivation-222222222222-attempt-009/"
        "records/host-machine-identity.json"
    )
    _write(paths[6], later)
    _rebind_q3(paths)
    with pytest.raises(
        ValueError, match="host machine-identity evidence custody differs"
    ):
        _validate(paths)

    later["qualification"]["host_machine_identity_evidence"] = (
        _host_machine_identity_evidence(attempt=9)
    )
    later["qualification"]["container_bind_contract"]["contained_home_mount"][
        "host_home_control"
    ]["path"] = "/home/ubuntu/waferqeq-q7-unbound-control-111111111111-attempt-008.txt"
    _write(paths[6], later)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="contained-home host control differs"):
        _validate(paths)

    later["qualification"]["container_bind_contract"]["contained_home_mount"][
        "host_home_control"
    ]["path"] = "/home/ubuntu/waferqeq-q7-unbound-control-222222222222-attempt-009.txt"
    _write(paths[6], later)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="contained-home host control differs"):
        _validate(paths)

    later["qualification"]["container_bind_contract"]["contained_home_mount"][
        "host_home_control"
    ]["path"] = "/home/ubuntu/waferqeq-q4-unbound-control-11111111-attempt-007.txt"
    _write(paths[6], later)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="contained-home host control differs"):
        _validate(paths)

    _write(paths[6], record)
    _rebind_q3(paths)
    paths[28].write_bytes(b"changed")
    with pytest.raises(
        ValueError,
        match="Q7 qualification-namespace erratum identity differs",
    ):
        _validate(paths)
    _copy(Q7_QUALIFICATION_NAMESPACE_ERRATUM, paths[28])
    paths[29].write_bytes(b"changed")
    with pytest.raises(
        ValueError,
        match="endpoint and Q7-window erratum identity differs",
    ):
        _validate(paths)


def test_inactive_receipt_fails_without_any_future_or_dependency_file(
    tmp_path: Path,
) -> None:
    paths = _fixture(tmp_path, active=False)
    with pytest.raises(ValueError, match="activation repair receipt is inactive"):
        _validate(paths)


def test_historical_g13_inactive_fixture_reaches_semantic_inactive_reason(
    tmp_path: Path,
) -> None:
    actual = _record(HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE)
    assert actual["bindings"]["preactivation_qualification"] == {
        "path": GATE.PREACTIVATION_RELATIVE,
        "sha256": None,
        "bytes": None,
    }
    assert actual["historical_inactive_amendment3"]["sha256"] == (
        GATE.HISTORICAL_INACTIVE_AMENDMENT_3_SHA256
    )
    assert GATE.PREACTIVATION_RELATIVE.endswith("preactivation_v7.json")
    with pytest.raises(ValueError, match="activation repair receipt is inactive"):
        GATE.validate_activation(
            HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE,
            tmp_path / "must-not-be-opened-amendment.md",
            tmp_path / "must-not-be-opened-amendment2.json",
            tmp_path / "must-not-be-opened-closure.json",
            tmp_path / "must-not-be-opened-manifest.json",
            tmp_path / "must-not-be-opened-run001-verifier-v2.py",
            tmp_path / "must-not-be-opened-q4.json",
            tmp_path / "must-not-be-opened-pe.csl",
            tmp_path / "must-not-be-opened-addendum.md",
            tmp_path / "must-not-be-opened-q3-closure.json",
            tmp_path / "must-not-be-opened-q4-closure.json",
            tmp_path / "must-not-be-opened-q4-verifier-v1.py",
            tmp_path / "must-not-be-opened-q4-verifier-v2.py",
            tmp_path / "must-not-be-opened-q4-attempt003-closure.json",
            tmp_path / "must-not-be-opened-q4-attempt003-verifier.py",
            tmp_path / "must-not-be-opened-q4-attempt004-closure.json",
            tmp_path / "must-not-be-opened-q4-attempt004-verifier.py",
            tmp_path / "must-not-be-opened-q4-attempt005-closure.json",
            tmp_path / "must-not-be-opened-q4-attempt005-verifier.py",
            tmp_path / "must-not-be-opened-q4-attempt006-closure.json",
            tmp_path / "must-not-be-opened-q4-attempt006-verifier.py",
            tmp_path / "must-not-be-opened-mount-erratum.md",
            tmp_path / "must-not-be-opened-python-isolation-erratum.md",
            tmp_path / "must-not-be-opened-home-containment-erratum.md",
            tmp_path / "must-not-be-opened-run001-replay-isolation-erratum.md",
            tmp_path / "must-not-be-opened-container-machine-id-erratum.md",
            tmp_path / "must-not-be-opened-prior-active-amendment3.json",
            tmp_path / "must-not-be-opened-activation-receipt-erratum.md",
            tmp_path / "must-not-be-opened-q7-namespace-erratum.md",
            tmp_path / "must-not-be-opened-endpoint-window-erratum.md",
        )


def test_inactive_receipt_still_requires_all_authority_false(
    tmp_path: Path,
) -> None:
    paths = _fixture(tmp_path, active=False)
    receipt = _record(paths[0])
    receipt["authority"]["compile_authorized"] = True
    _write(paths[0], receipt)
    with pytest.raises(
        ValueError, match="inactive activation-repair authority differs"
    ):
        _validate(paths)


def test_active_gate_snapshots_every_input_exactly_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _fixture(tmp_path)
    actual_open = GATE.os.open
    counts: dict[Path, int] = {}

    def counted_open(path: os.PathLike[str] | str, flags: int, *args: int) -> int:
        absolute = Path(path).absolute()
        counts[absolute] = counts.get(absolute, 0) + 1
        return actual_open(path, flags, *args)

    monkeypatch.setattr(GATE.os, "open", counted_open)
    _validate(paths)
    assert len(counts) == 53
    assert set(counts.values()) == {1}


def test_gate_imports_only_standard_library_modules() -> None:
    tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
    imported = {
        node.names[0].name.split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
    } | {
        (node.module or "").split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
    }
    assert imported <= {
        "__future__",
        "argparse",
        "hashlib",
        "json",
        "os",
        "pathlib",
        "re",
        "stat",
        "typing",
    }


def test_missing_active_q3_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    paths[6].unlink()
    with pytest.raises(ValueError, match="cannot open governance file"):
        _validate(paths)


def test_receipt_duplicate_key_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    text = paths[0].read_text(encoding="utf-8")
    needle = '"status":"active-owner-authorized"'
    paths[0].write_text(text.replace(needle, f"{needle},{needle}", 1), encoding="utf-8")
    with pytest.raises(ValueError, match="not strict UTF-8 JSON"):
        _validate(paths)


def test_receipt_nonfinite_number_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    text = paths[0].read_text(encoding="utf-8")
    paths[0].write_text(
        text.replace('"campaigns_maximum":1', '"campaigns_maximum":NaN', 1),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="not strict UTF-8 JSON"):
        _validate(paths)


def test_numeric_boolean_authority_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["authority"]["compile_authorized"] = 1
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="activation-repair authority differs"):
        _validate(paths)


def test_physical_wse_authority_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["authority"]["physical_wse3_execution_authorized"] = True
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="activation-repair authority differs"):
        _validate(paths)


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("compile", "cslc_invocations_exactly", 2),
        ("compile", "automatic_retry_authorized", True),
        ("qualification", "arm_order", ["S", "P"]),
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


def test_unknown_receipt_claim_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["extra_authority"] = True
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="top-level keys differ"):
        _validate(paths)


def test_qualification_commit_must_be_child_of_governance(
    tmp_path: Path,
) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["bindings"]["qualification_custody_commit"] = "1" * 40
    receipt["bindings"]["activation_parent_commit"] = "1" * 40
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="child of governance"):
        _validate(paths)


def test_activation_parent_must_equal_q3_commit(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    receipt = _record(paths[0])
    receipt["bindings"]["activation_parent_commit"] = "3" * 40
    _write(paths[0], receipt)
    with pytest.raises(ValueError, match="activation parent"):
        _validate(paths)


def test_amendment_tamper_fails_exact_identity(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    paths[1].write_bytes(b"changed")
    with pytest.raises(ValueError, match="Amendment 3 identity differs"):
        _validate(paths)


def test_failure_closure_tamper_fails_exact_identity(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    paths[3].write_bytes(b"{}")
    with pytest.raises(ValueError, match="run-001 closure identity differs"):
        _validate(paths)


def test_repaired_pe_tamper_fails_exact_identity(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    payload = bytearray(paths[7].read_bytes())
    payload[-1] ^= 1
    paths[7].write_bytes(payload)
    with pytest.raises(ValueError, match="repaired PE identity differs"):
        _validate(paths)


@pytest.mark.parametrize(
    ("index", "message"),
    [
        (5, "run-001 failure verifier v2 identity differs"),
        (10, "Q4 attempt-002 failure closure identity differs"),
        (11, "Q4 attempt-002 failure verifier v1 identity differs"),
        (12, "Q4 attempt-002 failure verifier v2 identity differs"),
        (13, "Q4 attempt-003 failure closure identity differs"),
        (14, "Q4 attempt-003 failure verifier identity differs"),
        (15, "Q4 attempt-004 failure closure identity differs"),
        (16, "Q4 attempt-004 failure verifier identity differs"),
        (17, "Q4 attempt-005 failure closure identity differs"),
        (18, "Q4 attempt-005 failure verifier identity differs"),
        (19, "Q4 attempt-006 failure closure identity differs"),
        (20, "Q4 attempt-006 failure verifier identity differs"),
        (21, "mount-denial semantics erratum identity differs"),
        (22, "Python-isolation semantics erratum identity differs"),
        (23, "home-containment semantics erratum identity differs"),
        (24, "run-001 replay isolation semantics erratum identity differs"),
        (25, "container machine-ID semantics erratum identity differs"),
    ],
)
def test_g8_custody_input_tamper_fails_exact_identity(
    tmp_path: Path, index: int, message: str
) -> None:
    paths = _fixture(tmp_path)
    paths[index].write_bytes(b"changed")
    with pytest.raises(ValueError, match=message):
        _validate(paths)


def test_q3_duplicate_key_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    text = paths[6].read_text(encoding="utf-8")
    needle = '"status":"compiler-free-run002-preactivation-passed"'
    paths[6].write_text(text.replace(needle, f"{needle},{needle}", 1), encoding="utf-8")
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="not strict UTF-8 JSON"):
        _validate(paths)


def test_q3_nonfinite_number_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    text = paths[6].read_text(encoding="utf-8")
    paths[6].write_text(
        text.replace(
            f'"count":{GATE.EXPECTED_FOCUSED_TEST_COUNT}',
            '"count":NaN',
            1,
        ),
        encoding="utf-8",
    )
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="not strict UTF-8 JSON"):
        _validate(paths)


def test_q3_compiler_observation_fails_closed(tmp_path: Path) -> None:
    mutations = (
        ("compiler_invoked", True),
        ("python_optimize_unset", False),
        ("pytest_addopts_unset", False),
        ("pytest_plugins_unset", False),
        ("pytest_plugin_autoload_disabled", False),
    )
    for index, (key, value) in enumerate(mutations):
        fixture_root = tmp_path / str(index)
        fixture_root.mkdir()
        paths = _fixture(fixture_root)
        _mutate_q3(paths, ("execution_environment", key), value)
        with pytest.raises(ValueError, match="execution environment differs"):
            _validate(paths)


def test_q4_execution_environment_uses_explicit_host_identity_semantics() -> None:
    environment = GATE.EXPECTED_PREACTIVATION_ENVIRONMENT
    assert environment["host"] == "ubuntu@13.60.31.131"
    assert GATE.ACTIVE_EXECUTION_SCOPE["authorized_host"]["ssh_target"] == (
        "ubuntu@13.60.31.131"
    )
    assert GATE.PRIOR_ACTIVE_EXECUTION_SCOPE["authorized_host"]["ssh_target"] == (
        "ubuntu@16.171.34.189"
    )
    assert GATE.INACTIVE_EXECUTION_SCOPE["authorized_host"]["ssh_target"] == (
        "ubuntu@16.171.34.189"
    )
    assert "machine_id_sha256" not in environment
    assert environment["host_machine_identity"] == {
        "bytes": 33,
        "path": "/etc/machine-id",
        "regular_non_symlink": True,
        "sha256": ("b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"),
        "symlink": False,
        "container_path_equivalence_assumed": False,
    }


@pytest.mark.parametrize(
    ("key", "value", "message"),
    [
        (
            "path",
            (
                "results/m4-run002-q4-preactivation-"
                "11111111-attempt-007/records/host-machine-identity.json"
            ),
            "custody differs",
        ),
        ("host_rehashed", False, "custody differs"),
        ("bytes", 1, "identity differs"),
        ("sha256", "0" * 64, "identity differs"),
    ],
)
def test_q4_host_machine_identity_outer_custody_fails_closed(
    tmp_path: Path,
    key: str,
    value: object,
    message: str,
) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("qualification", "host_machine_identity_evidence", key),
        value,
    )
    with pytest.raises(ValueError, match=message):
        _validate(paths)


@pytest.mark.parametrize(
    ("components", "value"),
    [
        (("host_machine_identity", "container_path_equivalence_assumed"), True),
        (("host_machine_identity", "bytes"), 0),
        (("host_machine_identity", "regular_non_symlink"), False),
        (("host_machine_identity", "symlink"), True),
        (("host_machine_identity", "sha256"), "0" * 64),
        (("authority", "compile_authorized"), True),
        (("governance_commit",), "2" * 40),
        (("status",), "host-machine-identity-unverified"),
    ],
)
def test_q4_host_machine_identity_semantics_fail_closed(
    tmp_path: Path,
    components: tuple[str, ...],
    value: object,
) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("qualification", "host_machine_identity_evidence", "record", *components),
        value,
    )
    with pytest.raises(ValueError, match="evidence semantics differ"):
        _validate(paths)


def test_q7_namespace_and_host_machine_identity_evidence_are_required(
    tmp_path: Path,
) -> None:
    paths = _fixture(tmp_path)
    baseline = _record(paths[6])
    record = copy.deepcopy(baseline)
    del record["qualification"]["host_machine_identity_evidence"]
    _write(paths[6], record)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="qualification ledger differs"):
        _validate(paths)

    record = copy.deepcopy(baseline)
    del record["qualification"]["qualification_namespace"]
    _write(paths[6], record)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="qualification ledger differs"):
        _validate(paths)

    invalid_namespaces: tuple[object, ...] = (
        {"attempt": 8},
        {"series": "q7"},
        {"attempt": 8, "series": "q7", "extra": False},
        {"attempt": 8, "series": "q4"},
        {"attempt": True, "series": "q7"},
        {"attempt": "8", "series": "q7"},
        {"attempt": 7, "series": "q7"},
        {"attempt": 1000, "series": "q7"},
    )
    for namespace in invalid_namespaces:
        record = copy.deepcopy(baseline)
        record["qualification"]["qualification_namespace"] = namespace
        _write(paths[6], record)
        _rebind_q3(paths)
        with pytest.raises(
            ValueError,
            match="preactivation qualification namespace differs",
        ):
            _validate(paths)


def test_q3_physical_wse_authority_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("authority", "physical_wse3_execution_authorized"),
        True,
    )
    with pytest.raises(ValueError, match="preactivation authority differs"):
        _validate(paths)


def test_q3_source_repair_commit_must_be_exact(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(paths, ("source", "source_repair_commit"), "3" * 40)
    with pytest.raises(ValueError, match="source-repair commit differs"):
        _validate(paths)


def test_q3_governance_commit_must_match_receipt(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    record = _record(paths[6])
    record["source"]["governance_commit"] = "3" * 40
    contract = record["qualification"]["container_bind_contract"]
    contract["contained_home_mount"]["host_home_control"] = _home_control("3" * 40)
    record["qualification"]["host_machine_identity_evidence"] = (
        _host_machine_identity_evidence("3" * 40)
    )
    _write(paths[6], record)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="governance commit binding differs"):
        _validate(paths)


def test_q3_gate_e_archive_binding_is_exact(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(paths, ("inputs", "gate_e_archive", "bytes"), 1)
    with pytest.raises(ValueError, match="preactivation input bindings differ"):
        _validate(paths)


def test_q7_historical_inactive_receipt_provenance_is_exact(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("inputs", "historical_inactive_amendment3", "sha256"),
        "0" * 64,
    )
    with pytest.raises(ValueError, match="preactivation input bindings differ"):
        _validate(paths)


@pytest.mark.parametrize(
    "binding", ["run001_failure_verifier_v1", "run001_failure_verifier_v2"]
)
def test_q3_failure_verifier_bindings_are_exact(tmp_path: Path, binding: str) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("inputs", binding, "sha256"),
        "0" * 64,
    )
    with pytest.raises(ValueError, match="preactivation input bindings differ"):
        _validate(paths)


def test_q3_requires_zero_skips_without_type_confusion(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(paths, ("qualification", "tests", "skipped"), True)
    with pytest.raises(ValueError, match="preactivation test gate differs"):
        _validate(paths)


def test_q3_failure_replay_output_is_exact(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        (
            "qualification",
            "run001_failure_closure_replay",
            "stdout_sha256",
        ),
        "0" * 64,
    )
    with pytest.raises(ValueError, match="failure-closure replay differs"):
        _validate(paths)


@pytest.mark.parametrize(
    ("ledger", "message"),
    [
        (
            "q4_attempt002_failure_closure_replay",
            "Q4 attempt-002 failure-closure replay differs",
        ),
        (
            "q4_attempt003_failure_closure_replay",
            "Q4 attempt-003 failure-closure replay differs",
        ),
        (
            "q4_attempt004_failure_closure_replay",
            "Q4 attempt-004 failure-closure replay differs",
        ),
        (
            "q4_attempt005_failure_closure_replay",
            "Q4 attempt-005 failure-closure replay differs",
        ),
        (
            "q4_attempt006_failure_closure_replay",
            "Q4 attempt-006 failure-closure replay differs",
        ),
    ],
)
def test_q4_consumed_failure_replay_outputs_are_exact(
    tmp_path: Path,
    ledger: str,
    message: str,
) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("qualification", ledger, "stdout_sha256"),
        "0" * 64,
    )
    with pytest.raises(ValueError, match=message):
        _validate(paths)


@pytest.mark.parametrize(
    "ledger",
    [
        "q4_attempt002_failure_closure_replay",
        "q4_attempt003_failure_closure_replay",
        "q4_attempt004_failure_closure_replay",
        "q4_attempt005_failure_closure_replay",
        "q4_attempt006_failure_closure_replay",
    ],
)
def test_q4_consumed_failure_replay_ledgers_are_required(
    tmp_path: Path,
    ledger: str,
) -> None:
    paths = _fixture(tmp_path)
    record = _record(paths[6])
    del record["qualification"][ledger]
    _write(paths[6], record)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="qualification ledger differs"):
        _validate(paths)


def test_q3_inactive_rejection_reason_is_semantic(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("qualification", "inactive_activation_gate", "error_contains"),
        "FileNotFoundError",
    )
    with pytest.raises(ValueError, match="reason differs"):
        _validate(paths)


def test_q3_prior_claim_must_be_exact_and_present(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("qualification", "one_shot_state", "run001_claim", "mode"),
        "0700",
    )
    with pytest.raises(ValueError, match="run-001 machine-global claim"):
        _validate(paths)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        (
            "run002_claim",
            {
                "path": "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
                "exists": True,
                "symlink": False,
            },
            "claim",
        ),
        (
            "run002_results_root",
            {
                "path": "results/m4-v2-run-002",
                "exists": True,
                "symlink": False,
            },
            "result root",
        ),
    ],
)
def test_q3_fresh_run002_namespaces_are_required(
    tmp_path: Path, field: str, value: object, message: str
) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(paths, ("qualification", "one_shot_state", field), value)
    with pytest.raises(ValueError, match=message):
        _validate(paths)


@pytest.mark.parametrize("phase", ["pre", "post"])
def test_q3_process_census_must_be_zero(tmp_path: Path, phase: str) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        (
            "qualification",
            "live_process_census",
            phase,
            "relevant_process_count",
        ),
        1,
    )
    with pytest.raises(ValueError, match="process census is nonzero"):
        _validate(paths)


def test_q3_census_uses_exact_wide_process_command(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("qualification", "live_process_census", "pre", "command"),
        "ps -eo pid=,ppid=,args=",
    )
    with pytest.raises(ValueError, match="census pre command differs"):
        _validate(paths)


def test_q3_timestamp_rejects_hour_29(tmp_path: Path) -> None:
    assert GATE._qualification_timestamp("2026-09-02T00:00:00Z")
    assert GATE._qualification_timestamp("2026-09-04T23:59:59Z")
    assert not GATE._qualification_timestamp("2026-09-01T23:59:59Z")
    assert not GATE._qualification_timestamp("2026-09-05T00:00:00Z")
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("qualification", "live_process_census", "post", "observed_date_utc"),
        "2026-09-02T29:00:00Z",
    )
    with pytest.raises(ValueError, match="census post timestamp differs"):
        _validate(paths)


@pytest.mark.parametrize(
    ("components", "value", "message"),
    [
        (
            ("host_home_exposed",),
            True,
            "container-bind qualification field differs",
        ),
        (
            ("unbound_home_control_visible",),
            True,
            "container-bind qualification field differs",
        ),
        (
            ("explicit_apptainer_bindpath", "host_home_root_entry_present"),
            True,
            "container-bind qualification field differs",
        ),
        (
            ("explicit_apptainer_bindpath", "sha256"),
            "0" * 64,
            "container-bind qualification field differs",
        ),
        (
            ("contained_home_mount", "classification"),
            "host-home-bind",
            "contained-home mount classification differs",
        ),
        (
            ("contained_home_mount", "mountinfo_exact_target"),
            False,
            "contained-home mount classification differs",
        ),
        (
            ("contained_home_mount", "mountinfo", "raw_line_sha256"),
            "0" * 64,
            "contained-home raw mountinfo identity differs",
        ),
        (
            ("contained_home_mount", "mountinfo", "mount_point"),
            "/home/not-ubuntu",
            "contained-home decoded mountinfo fields differ",
        ),
        (
            ("contained_home_mount", "mountinfo", "filesystem_type"),
            "proc",
            "contained-home decoded mountinfo fields differ",
        ),
        (
            ("contained_home_mount", "mountinfo", "mount_source"),
            "host-home",
            "contained-home decoded mountinfo fields differ",
        ),
        (
            ("contained_home_mount", "mountinfo", "mount_options"),
            ["ro", "nosuid", "nodev"],
            "contained-home mountinfo mount options differ",
        ),
        (
            ("contained_home_mount", "mountinfo", "super_options"),
            ["rw", "mode=700", "size=65536k", "uid=1000", "gid=1000"],
            "contained-home mountinfo super options differ",
        ),
        (
            ("contained_home_mount", "host_home_control", "inside_visible"),
            True,
            "contained-home host control differs",
        ),
        (
            ("contained_home_mount", "host_home_control", "before", "bytes"),
            True,
            "contained-home host control snapshot differs",
        ),
        (
            ("contained_home_mount", "host_home_control", "after", "sha256"),
            "0" * 64,
            "contained-home host control snapshot differs",
        ),
        (
            (
                "contained_home_mount",
                "host_home_control",
                "after",
                "device_inode",
            ),
            "2049:7313",
            "contained-home host control changed after probe",
        ),
        (
            (
                "contained_home_mount",
                "host_home_control",
                "host_unchanged_after_probe",
            ),
            False,
            "contained-home host control differs",
        ),
        (
            ("external_run001_archive", "inside_sha256"),
            "0" * 64,
            "container-bind qualification field differs",
        ),
        (
            ("run001_claim", "write_open_rejected"),
            False,
            "container write-open denial differs",
        ),
        (
            ("external_run001_archive", "mountinfo_exact_target"),
            False,
            "container-bind qualification field differs",
        ),
        (
            ("sdk_directory", "mountinfo_options"),
            {"ro": False, "rw": True},
            "container-bind qualification field differs",
        ),
        (
            ("sdk_directory", "mode"),
            "rw",
            "container-bind qualification field differs",
        ),
        (
            (
                "repository_root_persistence",
                "qualified_output",
                "host_sha256",
            ),
            "0" * 64,
            "repository-root artifact evidence differs",
        ),
        (
            (
                "repository_root_persistence",
                "focused_tests_junit",
                "host_sha256",
            ),
            "0" * 64,
            "repository-root artifact evidence differs",
        ),
        (
            (
                "repository_root_persistence",
                "focused_tests_junit",
                "inside_sha256",
            ),
            "f" * 64,
            "repository-root artifact evidence differs",
        ),
    ],
)
def test_q4_container_mount_or_persistence_mutation_fails_closed(
    tmp_path: Path,
    components: tuple[str, ...],
    value: object,
    message: str,
) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        ("qualification", "container_bind_contract", *components),
        value,
    )
    with pytest.raises(ValueError, match=message):
        _validate(paths)


def test_q4_container_mount_ledger_is_required(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    record = _record(paths[6])
    del record["qualification"]["container_bind_contract"]
    _write(paths[6], record)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="qualification ledger differs"):
        _validate(paths)


def test_q4_legacy_broad_home_presence_key_is_rejected(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    record = _record(paths[6])
    contract = record["qualification"]["container_bind_contract"]
    contract["broad_home_bind_present"] = False
    _write(paths[6], record)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="container-bind qualification ledger differs"):
        _validate(paths)


def test_q4_mountinfo_source_dash_is_not_mistaken_for_separator(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    raw_line = (
        "124 113 0:98 / /home/ubuntu rw,nosuid,nodev - "
        "tmpfs - rw,size=65536k,mode=700,uid=1000,gid=1000"
    )
    _replace_home_mountinfo_raw(paths, raw_line, mount_source="-")
    assert _validate(paths)["status"] == "activation-gate-passed"


def test_q4_mountinfo_decodes_kernel_path_escapes(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    raw_line = (
        r"124 113 0:98 /private\040root /home/ubuntu rw,nosuid,nodev - "
        "tmpfs tmpfs rw,size=65536k,mode=700,uid=1000,gid=1000"
    )
    _replace_home_mountinfo_raw(paths, raw_line, root="/private root")
    assert _validate(paths)["status"] == "activation-gate-passed"


@pytest.mark.parametrize(
    "raw_line",
    [
        (
            "124 113 0:98 / /home/ubuntu rw,nosuid,nodev "
            "tmpfs tmpfs rw,size=65536k,mode=700,uid=1000,gid=1000"
        ),
        (
            "124  113 0:98 / /home/ubuntu rw,nosuid,nodev - "
            "tmpfs tmpfs rw,size=65536k,mode=700,uid=1000,gid=1000"
        ),
    ],
)
def test_q4_malformed_raw_mountinfo_structure_fails_closed(
    tmp_path: Path,
    raw_line: str,
) -> None:
    paths = _fixture(tmp_path)
    _replace_home_mountinfo_raw(paths, raw_line)
    with pytest.raises(ValueError, match="raw mountinfo structure differs"):
        _validate(paths)


def test_q4_unknown_mountinfo_escape_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    raw_line = (
        r"124 113 0:98 /private\777root /home/ubuntu rw,nosuid,nodev - "
        "tmpfs tmpfs rw,size=65536k,mode=700,uid=1000,gid=1000"
    )
    _replace_home_mountinfo_raw(paths, raw_line, root="/private\\777root")
    with pytest.raises(ValueError, match="mountinfo escape differs"):
        _validate(paths)


def test_q4_mountinfo_cannot_report_both_ro_and_rw(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    raw_line = (
        "124 113 0:98 / /home/ubuntu ro,rw,nosuid,nodev - "
        "tmpfs tmpfs rw,size=65536k,mode=700,uid=1000,gid=1000"
    )
    _replace_home_mountinfo_raw(
        paths,
        raw_line,
        mount_options=["ro", "rw", "nosuid", "nodev"],
    )
    with pytest.raises(ValueError, match="ro/rw classification differs"):
        _validate(paths)


@pytest.mark.parametrize(
    ("name", "number"),
    [
        ("EACCES", 13),
        ("EROFS", 30),
    ],
)
def test_q4_write_open_errno_allowed_pairs_pass(
    tmp_path: Path, name: str, number: int
) -> None:
    paths = _fixture(tmp_path)
    record = _record(paths[6])
    contract = record["qualification"]["container_bind_contract"]
    for role in GATE.READ_ONLY_CONTAINER_BIND_ROLES:
        contract[role]["write_open_errno"] = {
            "name": name,
            "number": number,
        }
    _write(paths[6], record)
    _rebind_q3(paths)
    assert _validate(paths)["status"] == "activation-gate-passed"


@pytest.mark.parametrize(
    "observed_errno",
    [
        {"name": "EACCES", "number": 30},
        {"name": "EROFS", "number": 13},
        {"name": "EPERM", "number": 1},
        {"name": "EACCES", "number": True},
        {"name": "EACCES", "number": 13, "unexpected": False},
    ],
)
def test_q4_write_open_errno_mismatch_other_bool_or_unknown_fails_closed(
    tmp_path: Path, observed_errno: dict[str, object]
) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        (
            "qualification",
            "container_bind_contract",
            "external_run001_archive",
            "write_open_errno",
        ),
        observed_errno,
    )
    with pytest.raises(ValueError, match="container write-open errno differs"):
        _validate(paths)


def test_q4_numeric_write_open_rejected_fails_closed(tmp_path: Path) -> None:
    paths = _fixture(tmp_path)
    _mutate_q3(
        paths,
        (
            "qualification",
            "container_bind_contract",
            "external_run001_archive",
            "write_open_rejected",
        ),
        1,
    )
    with pytest.raises(ValueError, match="container write-open denial differs"):
        _validate(paths)


@pytest.mark.parametrize(
    "location",
    [
        "external_run001_archive",
        "container_bind_contract",
    ],
)
def test_q4_unknown_mount_ledger_key_fails_closed(
    tmp_path: Path, location: str
) -> None:
    paths = _fixture(tmp_path)
    record = _record(paths[6])
    contract = record["qualification"]["container_bind_contract"]
    target = contract if location == "container_bind_contract" else contract[location]
    target["unexpected"] = False
    _write(paths[6], record)
    _rebind_q3(paths)
    with pytest.raises(ValueError, match="container-bind qualification"):
        _validate(paths)
