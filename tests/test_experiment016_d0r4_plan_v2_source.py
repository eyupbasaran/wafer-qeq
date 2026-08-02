from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = ROOT / "tools/generate_exp016_d0r4_target_compile_plan_v2.py"
PLAN_PATH = ROOT / "provenance/d0r4/exp016-d0r4-target-compile-plan-v2.json"
DIAGNOSTIC_PATH = (
    ROOT / "provenance/d0r4/exp016-d0r4-v1-preclaim-diagnostic-v1.json"
)
RECONSTRUCTED_PATH = (
    ROOT
    / "provenance/d0r4/"
    "exp016-d0r4-v1-preclaim-runner-record-reconstructed-v1.json"
)
V1_RUNNER_PATH = ROOT / "tools/run_exp016_d0r4_target_compile.py"

SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r4_plan_v2_source",
    GENERATOR_PATH,
)
assert SPEC is not None and SPEC.loader is not None
PLAN_SOURCE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PLAN_SOURCE)

EXPECTED_PLAN_SHA256 = (
    "a8d264bb9022c5b87e1b2bd9617bcc74262fdef9a77635d11a449a410c7d6b1d"
)
EXPECTED_PLAN_SIZE_BYTES = 25_968
EXPECTED_TAG_FIELDS = (
    "target-source-commit",
    "target-source-tree",
    "parent-evidence-commit",
    "parent-evidence-tree",
    "d0r3-evidence-tag-object",
    "d0r3-closure-sha256",
    "d0r3-sealed-archive-sha256",
    "d0r3-source-bundle-sha256",
    "d0r4-v1-source-commit",
    "d0r4-v1-source-tree",
    "d0r4-v1-source-tag-object",
    "d0r4-v1-source-bundle-sha256",
    "d0r4-v1-plan-sha256",
    "d0r4-v1-preclaim-diagnostic-sha256",
    "d0r4-v1-reconstructed-runner-record-sha256",
    "plan-sha256",
    "package-freeze-sha256",
    "package-manifest-sha256",
    "package-tree-sha256",
    "layout-sha256",
    "pe-sha256",
    "runner-sha256",
    "verifier-sha256",
    "launcher-sha256",
    "readiness-sha256",
    "closure-builder-sha256",
    "closure-schema-sha256",
    "version-probe-sha256",
    "seal-manifest-schema-sha256",
)


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _load_module(name: str, path: Path) -> object:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def test_plan_v2_regenerates_as_exact_canonical_ascii_lf() -> None:
    first = PLAN_SOURCE.canonical_plan_bytes()
    second = PLAN_SOURCE.canonical_plan_bytes()
    retained = PLAN_PATH.read_bytes()

    assert first == second == retained
    assert len(first) == EXPECTED_PLAN_SIZE_BYTES
    assert _sha256(first) == EXPECTED_PLAN_SHA256
    assert PLAN_SOURCE.canonical_plan_sha256() == EXPECTED_PLAN_SHA256
    assert first.endswith(b"\n")
    assert first.count(b"\n") == 1
    assert b"\r" not in first
    first.decode("ascii")
    parsed = json.loads(first)
    assert first == _canonical(parsed) + b"\n"
    assert parsed == PLAN_SOURCE.build_plan_v2()


def test_v2_namespaces_schemas_and_repository_controls_are_closed() -> None:
    plan = PLAN_SOURCE.build_plan_v2()
    assert plan["schema"] == "waferqeq.exp016.d0r4-target-compile-plan.v2"
    assert plan["version"] == 2
    assert plan["campaign_root"] == (
        "/home/ubuntu/wafer-qeq-evidence/"
        "exp016-d0r4-target-compile-v2/run-001"
    )
    assert plan["claim_policy"]["attempt_claim_text"] == (
        "waferqeq-exp016-d0r4-target-compile-v2-attempt run-001\n"
    )
    assert plan["git_custody"]["sole_annotated_tag"] == (
        "private-d0r4-exp016-target-source-v2"
    )
    assert plan["git_custody"]["message_field_order"] == list(
        EXPECTED_TAG_FIELDS
    )
    assert tuple(PLAN_SOURCE.TAG_FIELD_ORDER) == EXPECTED_TAG_FIELDS
    assert PLAN_SOURCE.RECEIPT_SCHEMA.endswith("receipt.v2")
    assert PLAN_SOURCE.RECEIPT_VERSION == 2
    assert PLAN_SOURCE.VERIFICATION_SCHEMA.endswith("verification.v2")
    assert PLAN_SOURCE.VERIFICATION_VERSION == 2

    closure = plan["closure_policy"]
    assert closure["schema"].endswith("closure.v2")
    assert closure["version"] == 2
    assert closure["output_path"].endswith("compile-v2-run-001-record-v2.json")
    assert closure["schema_path"].endswith("compile-closure-schema-v2.json")
    assert closure["builder_path"].endswith("closure_record_v2.py")
    assert closure["core_seal"]["manifest_schema"].endswith("manifest.v2")
    assert closure["core_seal"]["manifest_version"] == 2
    assert "target-compile-v2-run-001-core-seal-v1" in (
        closure["core_seal"]["seal_root"]
    )

    controls = plan["repository_controls"]
    assert controls["runner"]["path"].endswith("target_compile_v2.py")
    assert controls["verifier"]["path"].endswith("receipt_v2.py")
    assert controls["launcher"]["path"].endswith("run001_v2.py")
    assert controls["closure_builder"]["path"].endswith(
        "closure_record_v2.py"
    )
    assert controls["closure_schema"]["path"].endswith("schema-v2.json")
    assert controls["seal_manifest_schema"]["path"].endswith(
        "manifest-schema-v2.json"
    )


def test_readiness_record_authority_is_explicit_and_separate() -> None:
    plan = PLAN_SOURCE.build_plan_v2()
    target = plan["authority"]
    readiness = plan["sdk_readiness"]["record_authority"]
    assert readiness == PLAN_SOURCE.READINESS_RECORD_AUTHORITY
    assert set(readiness.values()) == {False}
    assert target["compiler_observation"] is True
    assert readiness["compiler_observation"] is False
    assert {
        key for key in target if target[key] != readiness[key]
    } == {"compiler_observation"}
    assert plan["sdk_readiness"]["module_path"] == (
        "tools/exp016_d0r2_sdk_readiness.py"
    )
    assert plan["sdk_readiness"]["schema"].endswith("sdk-readiness.v1")


def test_v1_preclaim_lineage_is_exact_nonconsuming_and_non_authorizing() -> None:
    predecessor = PLAN_SOURCE.build_plan_v2()["d0r4_v1_predecessor"]
    assert predecessor == PLAN_SOURCE.D0R4_V1_PREDECESSOR
    assert predecessor["source_commit"] == (
        "97c23abc41634bedcbcaea1c17d8842ea04a4200"
    )
    assert predecessor["source_tree"] == (
        "00332b8312a7b14c11a0a2ebb30932a9c4585340"
    )
    assert predecessor["source_tag_object"] == (
        "9e074d378144848719869cbbb82e72cf2662c52e"
    )
    assert predecessor["source_bundle_sha256"] == (
        "d4525a4dbd3c9961236d884ef014cfb4f430b3308136e862ae51f31912b8dfe3"
    )
    assert predecessor["source_bundle_size_bytes"] == 2_948_429
    assert predecessor["plan_sha256"] == (
        "b1dd8e5e0164b6e4da240097227ad22e111f9a96923c795c8e419ad017eaa9ec"
    )
    assert predecessor["producer_consumer_mismatch"] == {
        "consumer_expected": True,
        "field": "compiler_observation",
        "producer_emitted": False,
    }
    assert predecessor["attempt_consumed"] is False
    assert predecessor["rerun_authorized"] is False
    assert predecessor["target_compile_established"] is False
    assert predecessor["campaign_parent_present_postflight"] is False
    assert predecessor["campaign_present_postflight"] is False
    assert predecessor["claim_present_postflight"] is False
    assert set(predecessor["launch_counts"].values()) == {0}
    assert predecessor["original_tmux_pane_stdout_retained"] is False
    assert predecessor["original_tmux_pane_stderr_retained"] is False


def test_reconstructed_preclaim_record_is_exactly_replayable() -> None:
    retained = RECONSTRUCTED_PATH.read_bytes()
    assert len(retained) == 2_726
    assert _sha256(retained) == (
        "21bf118dc2ab6be414eef178764515eb5854a25c0309bcfe79de2744f94c804e"
    )
    parsed = json.loads(retained)
    assert retained == _canonical(parsed) + b"\n"

    runner = _load_module("_waferqeq_d0r4_v1_reconstruction", V1_RUNNER_PATH)
    replay = runner._preclaim_failure_result(
        runner.ProbeError(
            "sdk-readiness-record-invalid",
            "readiness",
            "detail is intentionally bounded by the projection",
        ),
        run_name="run-001",
    )
    assert runner._canonical(replay.record) + b"\n" == retained
    assert replay.record_sha256 == _sha256(retained)
    assert parsed["attempt_consumed"] is False
    assert parsed["campaign_created"] is False
    assert set(parsed["launch_counts"].values()) == {0}


def test_diagnostic_is_canonical_transparent_and_binds_controls() -> None:
    payload = DIAGNOSTIC_PATH.read_bytes()
    assert len(payload) == 5_230
    assert _sha256(payload) == (
        "2e3ce40882058273732240977d84b93f34ff7cf7c4c3e10b14ec0bb97341f479"
    )
    record = json.loads(payload)
    assert payload == _canonical(record) + b"\n"
    assert record["diagnosis"]["producer"]["actual_value"] is False
    assert record["diagnosis"]["consumer"]["expected_value"] is True
    assert record["diagnosis"]["producer"]["record_sha256"] == (
        "a9f15c7c25ad72e285946d09e8b1c54796ebd73c923b4d519c1a89ce3e15a6b5"
    )
    assert record["transport_observation"]["accepted"] is True
    assert record["transport_observation"]["accepted_at_utc"] == (
        "2026-08-02T11:29:17.229424622Z"
    )
    socket = record["transport_observation"]["socket"]
    assert socket == {
        "ctime_utc": "2026-08-02T11:29:17.229424622Z",
        "device": 66305,
        "file_type": "socket",
        "gid": 1000,
        "inode": 271802,
        "mode_octal": "0600",
        "nlink": 1,
        "path": (
            "/home/ubuntu/wafer-qeq-evidence/"
            "d0r4-target-run001-v1.tmux.sock"
        ),
        "uid": 1000,
    }
    assert record["limitations"]["original_tmux_pane_stdout_retained"] is False
    assert record["limitations"]["original_tmux_pane_stderr_retained"] is False
    assert record["limitations"]["raw_pane_stream_digests_asserted"] is False
    assert record["reconstruction"]["raw_original_equivalence_claimed"] is False
    expected_controls = {
        "launcher": "36b76cf03509e9a6fc85e34d9a142ded4dea5b870ce8bac31de788080f421425",
        "plan": "b1dd8e5e0164b6e4da240097227ad22e111f9a96923c795c8e419ad017eaa9ec",
        "readiness": "06d62139832a72fdd0fcd83de27357052b6707f31d4cc07feda18d3ccfd8c46e",
        "runner": "16b8014f579538822ec24ca129cc7770fb516c92ed29e7cab11e6cfa07a8d88b",
        "verifier": "ca5b50592475498c163ad11b70caffdd9a3baf2bc80bdc16ca293ea7b23f8c1f",
    }
    assert {
        name: control["sha256"]
        for name, control in record["source_controls"].items()
    } == expected_controls


def test_v2_schemas_bind_v2_campaign_tag_and_interface_versions() -> None:
    closure_path = (
        ROOT / "provenance/d0r4/exp016-d0r4-target-compile-closure-schema-v2.json"
    )
    seal_path = (
        ROOT
        / "provenance/d0r4/"
        "exp016-d0r4-core-evidence-seal-manifest-schema-v2.json"
    )
    closure = json.loads(closure_path.read_bytes())
    seal = json.loads(seal_path.read_bytes())
    assert _sha256(closure_path.read_bytes()) == (
        "72188748fd8dd0b7f5c777f01131bc079f8a0ae295692502d74d00dde5f51293"
    )
    assert _sha256(seal_path.read_bytes()) == (
        "1a57c81e23c5ff197f3bd7575a0cef06397ee507ba41d28ee576f6db0f1e348b"
    )
    assert closure["properties"]["schema"]["const"].endswith("closure.v2")
    assert closure["properties"]["version"]["const"] == 2
    assert closure["$defs"]["sourceCustody"]["properties"]["tag"]["const"] == (
        "private-d0r4-exp016-target-source-v2"
    )
    assert seal["properties"]["schema"]["const"].endswith("manifest.v2")
    assert seal["properties"]["version"]["const"] == 2
    assert seal["properties"]["campaign_root"]["const"].endswith(
        "exp016-d0r4-target-compile-v2/run-001"
    )
    combined = closure_path.read_bytes() + seal_path.read_bytes()
    assert b"target-compile-v1" not in combined
    assert b"target-source-v1" not in combined


def test_recovery_protocol_discloses_defect_boundary_and_limitation() -> None:
    path = (
        ROOT
        / "experiments/016_generic_csl_backend/"
        "D0R4_V2_TARGET_COMPILE_RECOVERY_PROTOCOL_2026-08-02.md"
    )
    payload = path.read_bytes()
    assert len(payload) == 9_519
    assert _sha256(payload) == (
        "ff86a3242130351d210424ce80a0b74ab9eb494b8ba58dfabe65cbf50ddd7e69"
    )
    text = payload.decode("ascii")
    for token in (
        "producer `false` versus consumer `true`",
        "original tmux pane stdout and stderr were not retained",
        "pre-`create_attempt` failure boundary",
        "sdk_readiness.record_authority",
        "No CSL, target-package, compile-argv, descriptor, image, algorithm",
        "fresh explicit one-shot approval",
        "/usr/bin/env -i HOME=/home/ubuntu",
        "d0r4-target-run001-v2.tmux.sock -f /dev/null new-session",
        "All unchanged v1 closure and custody threat-model requirements",
    ):
        assert token in text
