"""Prospective source checks for the D0R5 v1 umask repair plan."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = ROOT / "tools/generate_exp016_d0r5_target_compile_plan_v1.py"
PLAN_PATH = ROOT / "provenance/d0r5/exp016-d0r5-target-compile-plan-v1.json"
PROTOCOL_PATH = (
    ROOT
    / "experiments/016_generic_csl_backend/"
    "D0R5_TARGET_COMPILE_RECOVERY_PROTOCOL_2026-08-02.md"
)
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r5_plan_v1_source",
    GENERATOR_PATH,
)
assert SPEC is not None and SPEC.loader is not None
PLAN_SOURCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PLAN_SOURCE)

# Updated intentionally whenever the canonical D0R5 plan changes.
EXPECTED_PLAN_SHA256 = (
    "c0cfe676dc8d89110fc5b9d9a27b44c5624f53a206ebc0ea00bb29401bc7889f"
)
EXPECTED_UMASK_POLICY = {
    "child_process_umask_octal": "0077",
    "group_other_write_masked": True,
    "launcher_sets_before_chdir_and_execve": True,
    "post_compile_permission_normalization": False,
    "required_octal": "0077",
    "runner_validates_before_lock_readiness_and_claim": True,
    "umask_not_environment_encoded": True,
}


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def test_plan_v1_regenerates_as_exact_canonical_ascii_lf() -> None:
    expected = PLAN_SOURCE.canonical_plan_bytes()
    retained = PLAN_PATH.read_bytes()
    assert retained == expected
    assert retained.endswith(b"\n")
    assert b"\r" not in retained
    assert not retained.startswith(b"\xef\xbb\xbf")
    assert retained.decode("ascii")
    assert _sha256(retained) == PLAN_SOURCE.canonical_plan_sha256()
    assert _sha256(retained) == EXPECTED_PLAN_SHA256
    assert json.dumps(
        json.loads(retained),
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii") + b"\n" == retained


def test_d0r5_namespaces_and_interfaces_are_fresh() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    assert plan["schema"] == "waferqeq.exp016.d0r5-target-compile-plan.v1"
    assert plan["version"] == 1
    assert plan["campaign_root"] == (
        "/home/ubuntu/wafer-qeq-evidence/"
        "exp016-d0r5-target-compile-v1/run-001"
    )
    assert plan["claim_policy"]["attempt_claim_text"] == (
        "waferqeq-exp016-d0r5-target-compile-v1-attempt run-001\n"
    )
    assert plan["git_custody"]["sole_annotated_tag"] == (
        "private-d0r5-exp016-target-source-v1"
    )
    controls = plan["repository_controls"]
    assert controls["runner"]["path"].endswith("_d0r5_target_compile_v1.py")
    assert controls["verifier"]["path"].endswith(
        "_d0r5_target_compile_receipt_v1.py"
    )
    assert controls["launcher"]["path"].endswith("_d0r5_target_run001_v1.py")
    assert controls["closure_builder"]["path"].endswith(
        "_d0r5_target_compile_closure_record_v1.py"
    )
    transport = plan["launcher_custody"]["transport"]
    assert transport["retry_permitted"] is False
    assert transport["server_socket_path"].endswith(
        "d0r5-target-run001-v1.tmux.sock"
    )
    assert transport["session_name"] == "waferqeq-d0r5-target-run001-v1"


def test_umask_policy_is_explicit_and_preclaim_failure_is_specific() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    assert PLAN_SOURCE.UMASK_POLICY == EXPECTED_UMASK_POLICY
    assert plan["environment"]["umask"] == EXPECTED_UMASK_POLICY
    failures = plan["preclaim_failure_policy"]["allowed_failures"]
    assert {
        "code": "runner-umask-mismatch",
        "message": "runner effective umask differs",
        "status": "preclaim-environment-rejected",
        "step": "environment",
    } in failures


def test_d0r4_v2_consumed_failure_is_bound_and_nonadvancing() -> None:
    predecessor = PLAN_SOURCE.build_plan_v1()["d0r4_v2_predecessor"]
    assert predecessor["attempt_consumed"] is True
    assert predecessor["rerun_authorized"] is False
    assert predecessor["fresh_d0r5_approval_required"] is True
    assert predecessor["compile_exit_status"] == 0
    assert predecessor["compiler_invocations"] == 1
    assert predecessor["version_probe_invocations"] == 1
    assert predecessor["compiler_observation_recorded"] is False
    assert predecessor["output_custody_recorded"] is False
    assert predecessor["target_compile_established"] is False
    assert predecessor["advances_to_f0"] is False
    assert predecessor["original_target_compile_closure_available"] is False
    assert predecessor["failure_repair_closure_available"] is True
    assert predecessor["failure_repair_closure_nonadvancing"] is True
    assert predecessor["failure_recovery_evidence_available"] is True
    assert predecessor["failure_recovery_evidence_nonadvancing"] is True
    assert predecessor["error_code"] == "file-writable-by-others"
    assert predecessor["error_step"] == "identity"
    assert predecessor["receipt_sha256"] == (
        "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3"
    )
    assert predecessor["quarantine_tar_sha256"] == (
        "f8a11b521addee2fb423b15a4e98de803bf14cb4515e51c243034d4269599350"
    )
    assert predecessor["frozen_verifier_sha256"] == (
        "34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924"
    )
    assert predecessor["failure_repair_source_commit"] == (
        "3fe3cf7385a0a6e066465144ebb939e0a34ac5a9"
    )
    assert predecessor["failure_repair_source_tree"] == (
        "b7ed301c2d99127d7480c813cdeaf50697cd86ce"
    )
    assert predecessor["failure_repair_source_tag_object"] == (
        "3bd76a989b427cbab166c8e1f2ba3d714c3f5945"
    )
    assert predecessor["failure_repair_offline_verification_sha256"] == (
        "43f803fe3d67ff4cef68be84b105ba1309335dedf8134f292592e3c8deebfcab"
    )
    assert predecessor["failure_repair_same_host_verification_sha256"] == (
        "ce5a315af03f40c0f142824528e3f033ed606596051e6c51cb99d5f8bc06e983"
    )
    assert predecessor["failure_recovery_seal_archive_sha256"] == (
        "0d8f0e5ccef902dc69bd75dd4f8e89b846960169a78fef27bc71adc33fa10138"
    )
    assert predecessor["failure_recovery_seal_manifest_sha256"] == (
        "5dacf68a0907293c82feb495be3c77453d72352cef0f7b158616d949ba9bd99e"
    )
    assert predecessor["failure_repair_closure_sha256"] == (
        "52921363dac44cfe23e64aed67d8307139549d8b904b904de766ce6c9bae8b9c"
    )
    assert predecessor["failure_repair_closure_sidecar_sha256"] == (
        "6578416cafe94eaebe97d49a8694027a115a5fedec3a91e4251714bdaf164e07"
    )
    assert predecessor["failure_recovery_evidence_commit"] == (
        "5225f6a0ca9e97c62104cd17799a370d97510987"
    )
    assert predecessor["failure_recovery_evidence_tree"] == (
        "5cc17a0d313efc7ab1f2a9d85475f6a62b79b1ff"
    )
    assert predecessor["failure_recovery_evidence_tag_object"] == (
        "b8fff54bf3d3eb2c294027e18cca8d48aaebb322"
    )
    assert predecessor["failure_recovery_evidence_bundle_sha256"] == (
        "20e00e592a3cead7502aefbaea324bc9fa03ba77a13a6a33e426e5d5cef0b52f"
    )
    assert predecessor["failure_recovery_evidence_custody_sha256"] == (
        "050e9820d065b2295152c146d32fe4d7ddfa659f16f38349e1c727a38ff6dda3"
    )
    assert predecessor["failure_recovery_evidence_verifier_sha256"] == (
        "dc0a09b081c8598044f8a1a2b57da7a32daa1aaf0191cc040952c0824283aa95"
    )
    assert predecessor["failure_repair_offline_verification_size_bytes"] == 2_799
    assert predecessor["failure_repair_same_host_verification_size_bytes"] == 3_158
    assert predecessor["failure_recovery_seal_archive_size_bytes"] == 1_853_440
    assert predecessor["failure_recovery_seal_manifest_size_bytes"] == 46_523
    assert predecessor["failure_repair_closure_size_bytes"] == 4_689
    assert predecessor["failure_repair_closure_sidecar_size_bytes"] == 135
    assert predecessor["failure_recovery_evidence_bundle_size_bytes"] == 3_255_031
    fields = PLAN_SOURCE.build_plan_v1()["git_custody"]["message_field_order"]
    assert fields.index("d0r4-v2-failure-repair-source-commit") < fields.index(
        "d0r4-v2-failure-recovery-evidence-commit"
    )
    assert fields.index("d0r4-v2-failure-recovery-evidence-tag-object") < (
        fields.index("plan-sha256")
    )


def test_target_package_is_reused_byte_for_byte_under_its_frozen_d0r4_path() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    package = plan["target_package"]
    assert package["package_root"] == (
        "experiments/016_generic_csl_backend/d0r4_target_v2/package"
    )
    assert package["canonical_tree_sha256"] == (
        "f758f8d86a15773488773787b7a47c84b69940f80b77970559a1b5fd1dfe569d"
    )
    expected = {
        "layout.csl": "09f64e3ea7b49199e23286f3c20d3fe59afdaa590430441850bf421108cebc32",
        "pe.csl": "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662",
    }
    package_root = ROOT / package["package_root"]
    for name, digest in expected.items():
        assert _sha256((package_root / name).read_bytes()) == digest
        assert plan["source_files"][name]["sha256"] == digest


def test_schema_versions_and_source_tag_are_d0r5_v1() -> None:
    closure_path = (
        ROOT / "provenance/d0r5/exp016-d0r5-target-compile-closure-schema-v1.json"
    )
    seal_path = (
        ROOT
        / "provenance/d0r5/"
        "exp016-d0r5-core-evidence-seal-manifest-schema-v1.json"
    )
    closure = json.loads(closure_path.read_bytes())
    seal = json.loads(seal_path.read_bytes())
    assert closure["properties"]["schema"]["const"].endswith(
        "d0r5-target-compile-closure.v1"
    )
    assert closure["properties"]["version"]["const"] == 1
    assert closure["$defs"]["sourceCustody"]["properties"]["tag"]["const"] == (
        "private-d0r5-exp016-target-source-v1"
    )
    assert seal["properties"]["schema"]["const"].endswith(
        "d0r5-core-evidence-seal-manifest.v1"
    )
    assert seal["properties"]["version"]["const"] == 1


def test_protocol_is_prospective_compiler_free_and_requires_new_approval() -> None:
    text = PROTOCOL_PATH.read_text(encoding="ascii")
    for token in (
        "D0R5 v1",
        "0077",
        "file-writable-by-others",
        "D0R4 v2 is consumed",
        "no retry",
        "failure-repair closure",
        "5225f6a0ca9e97c62104cd17799a370d97510987",
        "compiler-free qualification",
        "fresh explicit one-shot",
    ):
        assert token in text
