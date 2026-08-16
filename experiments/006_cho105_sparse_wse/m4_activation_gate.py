"""Fail-closed activation gate for the M4 compile-and-run wrapper.

The gate snapshots and validates governance bytes only. It never imports the
SDK, compiles CSL, constructs a runtime, reads timing, or opens result data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import Any

SCHEMA = "waferqeq.m4-sparse-multicast-amendment-2-freeze"
ACTIVE_STATUS = "active-owner-authorized"
QUALIFIED_SOURCE_COMMIT = "edf1b4a21982f5297d543ef503b955961afc45c3"
QUALIFICATION_CUSTODY_COMMIT = "cb9e095478c3a28d90a6463b66e75bc9e53393af"
AMENDMENT_2_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_2.md"
)
AMENDMENT_1_FREEZE_RELATIVE = (
    "provenance/protocol_freezes/"
    "m4_sparse_multicast_amendment_1_freeze_v1.json"
)
PREACTIVATION_RELATIVE = (
    "provenance/qualifications/"
    "m4_sparse_multicast_one_shot_repair_v1.json"
)
RECEIPT_RELATIVE = (
    "provenance/protocol_freezes/"
    "m4_sparse_multicast_amendment_2_freeze_v1.json"
)
EXPECTED_WRAPPER_SHA256 = (
    "cbb4ea1ff148faa4c6733253137fb3655d89db325b0ecfb8e81a8dccaa4f15e5"
)
EXPECTED_FOCUSED_TEST_COUNT = 171
EXPECTED_FOCUSED_MODULES = [
    "tests/test_experiment016_compiler_facts_v2.py",
    "tests/test_experiment006_m4_sparse_multicast.py",
    "tests/test_experiment006_m4_device_contract.py",
    "tests/test_experiment006_m4_csl_source.py",
    "tests/test_experiment006_m4_runner.py",
    "tests/test_experiment006_m4_wrapper.py",
    "tests/test_experiment006_m4_compile_audit.py",
    "tests/test_experiment006_m4_preregistration_amendment_1.py",
    "tests/test_experiment006_m4_preregistration_amendment_2.py",
    "tests/test_experiment006_m4_activation_gate.py",
]
REQUIRED_AUTHORITY = (
    "owner_review_completed",
    "procedural_repair_bytes_frozen",
    "compile_authorized",
    "materialization_authorized",
    "fabric_simulator_execution_authorized",
    "retained_timing_authorized",
    "outcome_access_authorized",
)
EXPECTED_AUTHORITY = {
    **{key: True for key in REQUIRED_AUTHORITY},
    "physical_wse3_execution_authorized": False,
}
EXPECTED_OWNER_APPROVAL = {
    "source": "explicit repository-owner instruction in the active Codex task",
    "approved_scope": (
        "one fresh V2 compile and independent audit; timer-free P,S; "
        "conditional retained P,S,S,P; no physical WSE-3"
    ),
    "automatic_retry_authorized": False,
    "scope_expansion_authorized": False,
    "physical_wse3_execution_authorized": False,
}
EXPECTED_PRE_ACTIVATION_OBSERVATIONS = {
    "compiler_executed": False,
    "simulator_executed": False,
    "runtime_materialized": False,
    "timing_observed": False,
    "scientific_outcome_observed": False,
    "physical_wse3_executed": False,
}
EXPECTED_EXECUTION_SCOPE = {
    "campaigns_maximum": 1,
    "campaign_id": "m4-v2-run-001",
    "fresh_campaign_root_required": True,
    "machine_global_claim_required": True,
    "overwrite_allowed": False,
    "authorized_host": {
        "ssh_target": "ubuntu@16.171.34.189",
        "hostname": "ip-172-31-47-234",
        "machine_id_sha256": (
            "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
        ),
    },
    "compile": {
        "cslc_invocations_exactly": 1,
        "compiled_tree_audit_invocations_exactly": 1,
        "layout": (
            "experiments/006_cho105_sparse_wse/"
            "layout_m4_sparse_multicast_v2.csl"
        ),
        "arch": "wse3",
        "calibration_compile_authorized": False,
        "automatic_retry_authorized": False,
    },
    "materialization": {
        "fresh_support_lifecycles_exactly": 2,
        "scientific_entrypoint_launches": 0,
        "timing_access": False,
    },
    "qualification": {
        "fresh_arm_processes_exactly": 2,
        "aggregate_processes_exactly": 1,
        "verification_processes_exactly": 1,
        "total_processes_exactly": 4,
        "arm_order": ["P", "S"],
        "timing_enabled": False,
        "timer_entrypoints_allowed": False,
        "must_pass_before_retained": True,
    },
    "retained": {
        "conditionally_authorized": True,
        "fresh_arm_processes_exactly": 4,
        "aggregate_processes_exactly": 1,
        "verification_processes_exactly": 1,
        "total_processes_exactly": 6,
        "arm_order": ["P", "S", "S", "P"],
        "timed_arm_launches_per_process": 1,
        "automatic_retry_authorized": False,
        "requires": [
            "compiled-tree-audit-passed",
            "timer-free-P-passed",
            "timer-free-S-passed",
            "qualification-aggregate-verified",
            "pre-run-manifest-frozen-and-verified",
        ],
    },
}
EXPECTED_PREACTIVATION_ENVIRONMENT = {
    "host": "ubuntu@16.171.34.189",
    "hostname": "ip-172-31-47-234",
    "machine_id_sha256": (
        "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"
    ),
    "sdk_artifact_path": (
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
        "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
    ),
    "sdk_artifact_sha256": (
        "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
    ),
    "launcher_sha256": {
        "cs_python": (
            "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
        ),
        "cslc": (
            "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
        ),
        "sdk_debug_shell": (
            "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
        ),
    },
    "python_launcher": "cs_python -I -B",
    "compiler_invoked": False,
    "simulator_invoked": False,
    "runtime_materialized": False,
    "timing_observed": False,
    "physical_wse3_executed": False,
}
EXPECTED_PREACTIVATION_INPUTS = {
    "dataset": {
        "manifest_sha256": (
            "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"
        ),
        "arrays_sha256": (
            "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
        ),
        "source_evidence_sha256": (
            "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
        ),
    },
    "gate_e_archive_sha256": (
        "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"
    ),
}
EXPECTED_PREACTIVATION_AUTHORITY = {
    "compile_authorized": False,
    "materialization_authorized": False,
    "fabric_simulator_execution_authorized": False,
    "retained_timing_authorized": False,
    "outcome_access_authorized": False,
    "physical_wse3_execution_authorized": False,
}
EXPECTED_HOST_ORACLE = {
    "status": "oracle-ready",
    "schedule_fingerprint_sha256": (
        "8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3"
    ),
    "expected_ap_sha256": (
        "f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35"
    ),
    "payload_word_hops": {"P": 21840, "S": 12576},
    "physical_send_operations": {"P": 2100, "S": 2017},
}
PREACTIVATION_CLAIM_BOUNDARY = (
    "Compiler-free qualification of the one-shot governance repair only; no "
    "CSL compile, simulator/runtime execution, timing, chemistry outcome, "
    "performance result, or physical WSE-3 observation."
)
ACTIVE_CLAIM_BOUNDARY = (
    "Authorizes only the exact one-shot Fabric Simulator sequence; physical "
    "WSE-3 execution remains unauthorized."
)


class _Snapshot:
    __slots__ = ("path", "data", "sha256", "size")

    def __init__(self, *, path: Path, data: bytes, sha256: str, size: int) -> None:
        self.path = path
        self.data = data
        self.sha256 = sha256
        self.size = size


class _StrictJsonError(ValueError):
    pass


def _snapshot(path: Path) -> _Snapshot:
    if path.is_symlink():
        raise ValueError(f"not a regular non-symlink file: {path}")
    flags = os.O_RDONLY
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ValueError(f"cannot open governance file: {path}") from exc
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise ValueError(f"not a regular non-symlink file: {path}")
        chunks: list[bytes] = []
        while True:
            block = os.read(descriptor, 1024 * 1024)
            if not block:
                break
            chunks.append(block)
        data = b"".join(chunks)
        if len(data) != metadata.st_size:
            raise ValueError(f"governance file changed while read: {path}")
    finally:
        os.close(descriptor)
    return _Snapshot(
        path=path.absolute(),
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
    )


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _StrictJsonError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise _StrictJsonError(f"non-finite JSON constant: {value}")


def _strict_json(snapshot: _Snapshot, label: str) -> dict[str, Any]:
    try:
        text = snapshot.data.decode("utf-8", errors="strict")
        record = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, _StrictJsonError) as exc:
        raise ValueError(f"{label} is not strict UTF-8 JSON") from exc
    if type(record) is not dict:
        raise ValueError(f"{label} root must be an object")
    return record


def _typed_equal(actual: object, expected: object) -> bool:
    if type(actual) is not type(expected):
        return False
    if type(expected) is dict:
        actual_dict = actual
        expected_dict = expected
        return actual_dict.keys() == expected_dict.keys() and all(
            _typed_equal(actual_dict[key], expected_dict[key])
            for key in expected_dict
        )
    if type(expected) is list:
        actual_list = actual
        expected_list = expected
        return len(actual_list) == len(expected_list) and all(
            _typed_equal(left, right)
            for left, right in zip(actual_list, expected_list, strict=True)
        )
    return actual == expected


def _digest(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _commit(value: object) -> bool:
    return type(value) is str and re.fullmatch(r"[0-9a-f]{40}", value) is not None


def _binding(
    record: dict[str, Any],
    key: str,
    snapshot: _Snapshot,
    expected_relative: str,
) -> None:
    bindings = record.get("bindings")
    binding = bindings.get(key) if type(bindings) is dict else None
    if type(binding) is not dict:
        raise ValueError(f"missing binding: {key}")
    expected = {
        "path": expected_relative,
        "sha256": snapshot.sha256,
        "bytes": snapshot.size,
    }
    if not _typed_equal(binding, expected):
        raise ValueError(f"binding differs: {key}")


def _validate_preactivation(record: dict[str, Any]) -> str:
    expected_keys = {
        "schema",
        "version",
        "recorded_date_utc",
        "status",
        "source",
        "execution_environment",
        "inputs",
        "qualification",
        "authority",
        "claim_boundary",
    }
    if set(record) != expected_keys:
        raise ValueError("preactivation qualification top-level keys differ")
    if record.get("schema") != (
        "waferqeq.m4-sparse-multicast-one-shot-preactivation-qualification"
    ) or type(record.get("version")) is not int or record["version"] != 1:
        raise ValueError("preactivation qualification schema/version differs")
    if record.get("status") != "compiler-free-one-shot-repair-passed":
        raise ValueError("preactivation qualification did not pass")
    recorded = record.get("recorded_date_utc")
    if type(recorded) is not str or re.fullmatch(
        r"2026-08-1[67]T[0-2][0-9]:[0-5][0-9]:[0-5][0-9]Z", recorded
    ) is None:
        raise ValueError("preactivation qualification timestamp differs")
    source = record.get("source")
    if type(source) is not dict or set(source) != {
        "branch",
        "governance_repair_commit",
        "qualified_scientific_source_commit",
        "prior_qualification_custody_commit",
        "remote",
        "private",
    }:
        raise ValueError("preactivation qualification source differs")
    if source.get("branch") != "agent/m4-sparse-multicast-v2":
        raise ValueError("preactivation branch differs")
    governance_commit = source.get("governance_repair_commit")
    if not _commit(governance_commit):
        raise ValueError("governance repair commit is invalid")
    if source.get("qualified_scientific_source_commit") != QUALIFIED_SOURCE_COMMIT:
        raise ValueError("qualified scientific source commit differs")
    if source.get("prior_qualification_custody_commit") != QUALIFICATION_CUSTODY_COMMIT:
        raise ValueError("prior qualification custody commit differs")
    if source.get("remote") != "https://github.com/eyupbasaran/wafer-qeq.git":
        raise ValueError("preactivation remote differs")
    if type(source.get("private")) is not bool or source["private"] is not True:
        raise ValueError("preactivation visibility differs")
    if not _typed_equal(
        record.get("execution_environment"), EXPECTED_PREACTIVATION_ENVIRONMENT
    ):
        raise ValueError("preactivation execution environment differs")
    if not _typed_equal(record.get("inputs"), EXPECTED_PREACTIVATION_INPUTS):
        raise ValueError("preactivation inputs differ")
    if not _typed_equal(record.get("authority"), EXPECTED_PREACTIVATION_AUTHORITY):
        raise ValueError("preactivation authority differs")
    if record.get("claim_boundary") != PREACTIVATION_CLAIM_BOUNDARY:
        raise ValueError("preactivation claim boundary differs")
    qualification = record.get("qualification")
    expected_qualification_keys = {
        "bash_syntax_passed",
        "focused_test_modules",
        "tests",
        "junit_sha256",
        "wrapper_sha256",
        "source_bindings_verified",
        "launcher_hashes_verified",
        "host_oracle",
        "host_only_sha256",
        "inactive_activation_gate",
    }
    if type(qualification) is not dict or set(qualification) != expected_qualification_keys:
        raise ValueError("preactivation qualification ledger differs")
    if type(qualification.get("bash_syntax_passed")) is not bool or not qualification[
        "bash_syntax_passed"
    ]:
        raise ValueError("preactivation Bash syntax gate did not pass")
    if not _typed_equal(
        qualification.get("focused_test_modules"), EXPECTED_FOCUSED_MODULES
    ):
        raise ValueError("preactivation focused module ledger differs")
    expected_tests = {
        "count": EXPECTED_FOCUSED_TEST_COUNT,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
    }
    if not _typed_equal(qualification.get("tests"), expected_tests):
        raise ValueError("preactivation test gate differs")
    if not _digest(qualification.get("junit_sha256")):
        raise ValueError("preactivation JUnit digest is invalid")
    if qualification.get("wrapper_sha256") != EXPECTED_WRAPPER_SHA256:
        raise ValueError("qualified wrapper digest differs")
    for flag in ("source_bindings_verified", "launcher_hashes_verified"):
        if type(qualification.get(flag)) is not bool or not qualification[flag]:
            raise ValueError(f"preactivation qualification flag differs: {flag}")
    if not _typed_equal(qualification.get("host_oracle"), EXPECTED_HOST_ORACLE):
        raise ValueError("preactivation host oracle differs")
    if not _digest(qualification.get("host_only_sha256")):
        raise ValueError("preactivation host-only digest is invalid")
    inactive = qualification.get("inactive_activation_gate")
    if type(inactive) is not dict or set(inactive) != {
        "rejected",
        "exit_status",
        "stdout_sha256",
        "stderr_sha256",
        "exit_status_sha256",
    }:
        raise ValueError("inactive-gate replay ledger differs")
    if type(inactive.get("rejected")) is not bool or not inactive["rejected"]:
        raise ValueError("inactive activation gate was not demonstrated")
    if type(inactive.get("exit_status")) is not int or inactive["exit_status"] != 1:
        raise ValueError("inactive activation-gate status differs")
    for key in ("stdout_sha256", "stderr_sha256", "exit_status_sha256"):
        if not _digest(inactive.get(key)):
            raise ValueError(f"inactive activation-gate digest is invalid: {key}")
    return governance_commit


def validate_activation(
    receipt_path: Path,
    amendment_path: Path,
    amendment_1_freeze_path: Path,
    preactivation_qualification_path: Path,
) -> dict[str, Any]:
    receipt_snapshot = _snapshot(receipt_path)
    amendment_snapshot = _snapshot(amendment_path)
    amendment_1_snapshot = _snapshot(amendment_1_freeze_path)
    record = _strict_json(receipt_snapshot, "activation receipt")
    if record.get("schema") != SCHEMA or type(record.get("version")) is not int:
        raise ValueError("activation receipt schema/version differs")
    if record["version"] != 1:
        raise ValueError("activation receipt schema/version differs")
    if record.get("status") != ACTIVE_STATUS:
        raise ValueError("activation receipt is inactive")
    expected_top_level = {
        "schema",
        "version",
        "status",
        "freeze_date_utc",
        "authority",
        "owner_approval",
        "execution_scope",
        "bindings",
        "pre_activation_observations",
        "claim_boundary",
    }
    if set(record) != expected_top_level:
        raise ValueError("activation receipt top-level keys differ")
    if record.get("freeze_date_utc") != "2026-08-16":
        raise ValueError("activation freeze date differs")
    if not _typed_equal(record.get("authority"), EXPECTED_AUTHORITY):
        raise ValueError("activation authority differs from the exact approved scope")
    if not _typed_equal(record.get("owner_approval"), EXPECTED_OWNER_APPROVAL):
        raise ValueError("owner approval differs from the exact approved scope")
    if not _typed_equal(record.get("execution_scope"), EXPECTED_EXECUTION_SCOPE):
        raise ValueError("execution scope differs from the exact one-shot protocol")
    if not _typed_equal(
        record.get("pre_activation_observations"),
        EXPECTED_PRE_ACTIVATION_OBSERVATIONS,
    ):
        raise ValueError("pre-activation observations differ")
    if record.get("claim_boundary") != ACTIVE_CLAIM_BOUNDARY:
        raise ValueError("activation claim boundary differs")
    bindings = record.get("bindings")
    expected_binding_keys = {
        "amendment_2",
        "amendment_1_freeze",
        "preactivation_qualification",
        "qualified_source_commit",
        "qualification_custody_commit",
        "governance_repair_commit",
        "activation_parent_commit",
    }
    if type(bindings) is not dict or set(bindings) != expected_binding_keys:
        raise ValueError("activation bindings differ")
    if bindings.get("qualified_source_commit") != QUALIFIED_SOURCE_COMMIT:
        raise ValueError("qualified source commit binding differs")
    if bindings.get("qualification_custody_commit") != QUALIFICATION_CUSTODY_COMMIT:
        raise ValueError("qualification custody commit binding differs")
    if not _commit(bindings.get("governance_repair_commit")):
        raise ValueError("governance repair commit binding is invalid")
    if not _commit(bindings.get("activation_parent_commit")):
        raise ValueError("activation parent commit binding is invalid")
    _binding(record, "amendment_2", amendment_snapshot, AMENDMENT_2_RELATIVE)
    _binding(
        record,
        "amendment_1_freeze",
        amendment_1_snapshot,
        AMENDMENT_1_FREEZE_RELATIVE,
    )
    preactivation_snapshot = _snapshot(preactivation_qualification_path)
    _binding(
        record,
        "preactivation_qualification",
        preactivation_snapshot,
        PREACTIVATION_RELATIVE,
    )
    preactivation = _strict_json(
        preactivation_snapshot, "preactivation qualification"
    )
    governance_commit = _validate_preactivation(preactivation)
    if bindings["governance_repair_commit"] != governance_commit:
        raise ValueError("governance repair commit binding differs")
    if bindings["activation_parent_commit"] == governance_commit:
        raise ValueError("activation parent must include the qualification receipt")
    return {
        "schema": "waferqeq.m4-sparse-multicast-activation-gate-result",
        "version": 1,
        "status": "activation-gate-passed",
        "campaign_id": EXPECTED_EXECUTION_SCOPE["campaign_id"],
        "receipt_sha256": receipt_snapshot.sha256,
        "amendment_2_sha256": amendment_snapshot.sha256,
        "amendment_1_freeze_sha256": amendment_1_snapshot.sha256,
        "preactivation_qualification_sha256": preactivation_snapshot.sha256,
        "authority": record["authority"],
        "execution_scope": record["execution_scope"],
        "custody": {
            "governance_repair_commit": governance_commit,
            "activation_parent_commit": bindings["activation_parent_commit"],
            "qualified_source_commit": QUALIFIED_SOURCE_COMMIT,
            "qualification_custody_commit": QUALIFICATION_CUSTODY_COMMIT,
        },
        "claim_boundary": (
            "Governance activation snapshot only; no compiler, simulator, "
            "runtime, timing, chemistry, performance, or physical-WSE observation."
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--amendment", type=Path, required=True)
    parser.add_argument("--amendment-1-freeze", type=Path, required=True)
    parser.add_argument("--preactivation-qualification", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = validate_activation(
        args.receipt,
        args.amendment,
        args.amendment_1_freeze,
        args.preactivation_qualification,
    )
    rendered = json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n"
    if args.output is not None:
        if args.output.exists() or args.output.is_symlink():
            raise FileExistsError(args.output)
        args.output.write_text(rendered, encoding="utf-8", newline="\n")
    print(f"RESULT_JSON={rendered}", end="")


if __name__ == "__main__":
    main()
