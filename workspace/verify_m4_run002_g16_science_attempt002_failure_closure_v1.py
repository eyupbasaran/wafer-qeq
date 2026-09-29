#!/usr/bin/env python3
"""Offline verifier for the activated Run002 attempt-002 preclaim failure."""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import os
import re
import stat
import tarfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
REPO = ROOT / "wafer-qeq-m4"
CLOSURE = ROOT / "m4_run002_g16_science_attempt002_missing_gate_e_archive_failure_closure_v1.json"
STDOUT = ROOT / "m4-run002-g16-science-attempt002-stdout-v1.bin"
STDERR = ROOT / "m4-run002-g16-science-attempt002-stderr-v1.bin"
CAPTURE = ROOT / "m4-run002-g16-science-attempt002-launch-capture-v1.json"
EVIDENCE = ROOT / "m4-run002-g16-science-attempt002-evidence-v1.tar.gz"
AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
PRIOR_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
WRAPPER = REPO / "experiments" / "006_cho105_sparse_wse" / "commands_m4_sparse_multicast_run002.sh"
GATE = REPO / "experiments" / "006_cho105_sparse_wse" / "m4_run002_activation_gate.py"
GATE_E = REPO / "evidence" / "gate-e" / "campaign-v4" / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
DRIVER = ROOT / "m4-run002-g16-science-attempt002-driver-v5.materialized.sh"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"

IDS = {
    CLOSURE: (5_287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32"),
    STDOUT: (12_133, "4fe469abe5dd7e01ca3506490e759ac8a5da64c5c97dfa46e85fa857d14efd60"),
    STDERR: (0, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
    CAPTURE: (6_647, "7babab906821343acef377df9903d057be5bfa39ef01a5e2c08b5c337207d3b1"),
    EVIDENCE: (7_089, "9f7f862270ca71759faba7b4ce9084d9929cc2c31ea0e91700cd59324d1e0a16"),
    AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41"),
    PRIOR_CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284"),
    GATE_E: (30_082_067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"),
    WRAPPER: (121_648, "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283"),
    GATE: (128_557, "553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8"),
    DRIVER: (9_447_979, "85e162b7c4516e8a3692e8b327f56481a65291b98d5da84137f8dfb647586b4f"),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"),
}
MISSING_REMOTE = "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v2/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
UNDERLYING = f"ValueError: cannot open governance file: {MISSING_REMOTE}"
GENERIC = "ERROR: M4 activation repair receipt is not owner-authorized for run-002."
EMPTY_SHA = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT002_FAILURE_CLOSURE_VERIFY_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path, expected: tuple[int, str] | None = None) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    left = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    right = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if left != right:
        fail(f"input changed while read: {path}")
    if expected is not None and (len(payload), digest(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


def object_at(record: object, *keys: str) -> object:
    value = record
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            fail(f"missing object field: {'.'.join(keys)}")
        value = value[key]
    return value


def require(record: object, expected: object, *keys: str) -> None:
    observed = object_at(record, *keys)
    if type(observed) is not type(expected) or observed != expected:
        fail(f"field differs: {'.'.join(keys)}")


def strict_json(payload: bytes, label: str) -> object:
    def reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                fail(f"duplicate JSON key in {label}: {key}")
            result[key] = value
        return result

    try:
        return json.loads(payload, object_pairs_hook=reject_duplicates)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"invalid JSON ({label}): {exc}")


def archive_members(payload: bytes) -> dict[str, bytes]:
    try:
        tar_bytes = gzip.decompress(payload)
    except (OSError, EOFError) as exc:
        fail(f"invalid evidence gzip: {exc}")
    members: dict[str, bytes] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as archive:
            infos = archive.getmembers()
            if [info.name for info in infos] != sorted(info.name for info in infos):
                fail("evidence archive members are not sorted")
            for info in infos:
                path = PurePosixPath(info.name)
                if info.name.startswith("/") or ".." in path.parts or not info.isfile() or info.name in members:
                    fail(f"unsafe, duplicate, or non-file archive member: {info.name}")
                stream = archive.extractfile(info)
                if stream is None:
                    fail(f"unreadable archive member: {info.name}")
                data = stream.read()
                if len(data) != info.size:
                    fail(f"short archive member: {info.name}")
                members[info.name] = data
    except (tarfile.TarError, OSError) as exc:
        fail(f"invalid evidence tar: {exc}")
    return members


def main() -> None:
    payloads = {path: stable_read(path, identity) for path, identity in IDS.items()}
    closure_payload = payloads[CLOSURE]
    closure = strict_json(closure_payload, "closure")
    capture = strict_json(payloads[CAPTURE], "capture")
    authorization = strict_json(payloads[AUTHORIZATION], "authorization")
    if not isinstance(closure, dict) or set(closure) != {
        "schema", "version", "recorded_utc", "status", "attempt", "source",
        "failure", "missing_input_available_locally", "preservation", "local_evidence", "authority",
    }:
        fail("closure top-level topology differs")

    for keys, expected in (
        (("schema",), "waferqeq.m4-run002-g16-science-transport-failure-closure.v1"),
        (("version",), 1),
        (("recorded_utc",), "2026-09-03T08:12:59Z"),
        (("status",), "closed-preclaim-packaging-failure-no-scientific-result"),
        (("attempt", "series"), "activated-run002-science-transport"),
        (("attempt", "number"), 2),
        (("attempt", "endpoint"), "ubuntu@13.60.31.131"),
        (("attempt", "connection_processes_started"), 1),
        (("attempt", "manual_retry_performed"), True),
        (("attempt", "automatic_retry_performed"), False),
        (("attempt", "retry_performed_within_attempt"), False),
        (("attempt", "remote_full_consumption_proven"), True),
        (("attempt", "ssh_exit_code"), 2),
        (("attempt", "wrapper_exit_code"), 2),
        (("attempt", "transport_postvalidation_status"), 0),
        (("attempt", "started_utc"), "2026-09-03T08:08:53Z"),
        (("attempt", "ended_utc"), "2026-09-03T08:09:03Z"),
        (("source", "activation_commit"), "0cd4f62da6f207b18277af65913c65fb2d396487"),
        (("source", "activation_tree"), "ecd2e9deba04e11ef018538f6400523c2d374c5a"),
        (("source", "qualification_commit"), "a18a3485c14223382222d5ec99113ce6c3ba4ae4"),
        (("source", "governance_commit"), "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"),
        (("source", "bundle", "bytes"), IDS[BUNDLE][0]),
        (("source", "bundle", "sha256"), IDS[BUNDLE][1]),
        (("source", "driver", "path"), DRIVER.name),
        (("source", "driver", "bytes"), IDS[DRIVER][0]),
        (("source", "driver", "sha256"), IDS[DRIVER][1]),
        (("source", "manual_retry_authorization", "path"), AUTHORIZATION.name),
        (("source", "manual_retry_authorization", "bytes"), IDS[AUTHORIZATION][0]),
        (("source", "manual_retry_authorization", "sha256"), IDS[AUTHORIZATION][1]),
        (("failure", "class"), "transport-package-omitted-gitignored-gate-e-governance-archive"),
        (("failure", "underlying_exception"), UNDERLYING),
        (("failure", "wrapper_terminal_error"), GENERIC),
        (("failure", "wrapper_terminal_error_is_generic"), True),
        (("failure", "missing_remote_path"), MISSING_REMOTE),
        (("failure", "cause"), "The complete Git bundle excluded the frozen Gate-E archive because /evidence/gate-e/campaign-v4/*.tar.gz is ignored by Git; attempt-002 separately materialized the three frozen dataset files but did not separately materialize this second ignored governance dependency."),
        (("failure", "wrapper_stage"), "initial-activation-gate-before-preclaim-focused-suite"),
        (("failure", "dataset_packaging_succeeded"), True),
        (("failure", "initial_activation_gate_started"), True),
        (("failure", "initial_activation_gate_completed"), False),
        (("failure", "preclaim_focused_suite_executed"), False),
        (("failure", "campaign_namespace_created"), False),
        (("failure", "machine_global_run002_claim_observed"), False),
        (("failure", "compiler_executed"), False),
        (("failure", "materialization_executed"), False),
        (("failure", "fabric_simulator_executed"), False),
        (("failure", "qualification_executed"), False),
        (("failure", "retained_timing_executed"), False),
        (("failure", "performance_outcome_observed"), False),
        (("failure", "chemistry_outcome_observed"), False),
        (("failure", "negative_scientific_outcome"), False),
        (("missing_input_available_locally", "bytes"), IDS[GATE_E][0]),
        (("missing_input_available_locally", "sha256"), IDS[GATE_E][1]),
        (("missing_input_available_locally", "path"), "wafer-qeq-m4/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"),
        (("missing_input_available_locally", "matches_activation_gate_frozen_identity"), True),
        (("missing_input_available_locally", "git_ignored_by"), ".gitignore:81:/evidence/gate-e/campaign-v4/*.tar.gz"),
        (("preservation", "prior_attempts_and_q7_state_unchanged"), True),
        (("preservation", "attempt002_remote_namespace_preserved"), True),
        (("preservation", "campaign_namespace_preserved_remote"), False),
        (("preservation", "full_campaign_preserved_remote"), False),
        (("preservation", "automatic_cleanup_performed"), False),
        (("preservation", "automatic_retry_performed"), False),
        (("authority", "transport_attempt002_authority_consumed"), True),
        (("authority", "one_shot_science_campaign_consumed"), False),
        (("authority", "automatic_retry_authorized"), False),
        (("authority", "manual_retry_authorized"), False),
        (("authority", "next_network_action_requires_explicit_owner_instruction_after_review_of_this_failure"), True),
    ):
        require(closure, expected, *keys)

    if not isinstance(authorization, dict):
        fail("authorization is not an object")
    for key, expected in {
        "schema": "waferqeq.m4-run002-manual-transport-retry-authorization.v1",
        "version": 1,
        "status": "owner-manual-retry-authorized",
        "attempt": 2,
        "manual_retry_authorized": True,
        "automatic_retry_authorized": False,
        "scope_expansion_authorized": False,
        "physical_wse3_execution_authorized": False,
        "fresh_remote_namespace_required": True,
        "preserve_attempt001_unchanged": True,
        "wrapper_commit": "0cd4f62da6f207b18277af65913c65fb2d396487",
        "wrapper_sha256": IDS[WRAPPER][1],
        "dataset_files_exactly": 3,
        "connection_attempts_exactly": 1,
        "automatic_cleanup_authorized": False,
    }.items():
        if type(authorization.get(key)) is not type(expected) or authorization.get(key) != expected:
            fail(f"authorization field differs: {key}")
    if authorization.get("source") != {
        "kind": "explicit-repository-owner-instruction-after-attempt-001-review",
        "user_message": "I authorize one manual attempt-002 after the pre-claim dataset packaging failure.",
    }:
        fail("authorization source differs")

    local_evidence = object_at(closure, "local_evidence")
    for name, path in (("stdout", STDOUT), ("stderr", STDERR), ("capture", CAPTURE)):
        require(local_evidence, path.name, name, "path")
        require(local_evidence, IDS[path][0], name, "bytes")
        require(local_evidence, IDS[path][1], name, "sha256")
    require(local_evidence, EVIDENCE.name, "curated_terminal_evidence", "path")
    require(local_evidence, IDS[EVIDENCE][0], "curated_terminal_evidence", "bytes")
    require(local_evidence, IDS[EVIDENCE][1], "curated_terminal_evidence", "sha256")
    require(local_evidence, 13, "curated_terminal_evidence", "member_count")
    require(local_evidence, 0, "curated_terminal_evidence", "campaign_inventory_bytes")

    stdout = payloads[STDOUT]
    if b"RUN002_SCIENCE_ATTEMPT002_PREFLIGHT_OK" not in stdout or b"RUN002_SCIENCE_ATTEMPT002_PRELAUNCH_OK" not in stdout:
        fail("dataset-complete preflight markers are absent")
    if UNDERLYING.encode() not in stdout or GENERIC.encode() not in stdout:
        fail("exact gate failure diagnostics are absent")
    if stdout.count(b"RUN002_TRANSPORT_COMPLETE\n") != 1 or not stdout.endswith(b"RUN002_TRANSPORT_COMPLETE\n"):
        fail("transport completion marker differs")
    frame = re.findall(
        rb"(?m)^RUN002_EVIDENCE_BEGIN\nEVIDENCE_BYTES=([1-9][0-9]*)\nEVIDENCE_SHA256=([0-9a-f]{64})\nEVIDENCE_BASE64=([A-Za-z0-9+/]+={0,2})\nRUN002_EVIDENCE_END$",
        stdout,
    )
    if len(frame) != 1:
        fail("evidence frame cardinality differs")
    framed = base64.b64decode(frame[0][2], validate=True)
    if (len(framed), digest(framed)) != (int(frame[0][0]), frame[0][1].decode()) or framed != payloads[EVIDENCE]:
        fail("framed evidence differs from saved evidence")

    members = archive_members(framed)
    if len(members) != 13 or any(name.startswith("claim/") or name.startswith("campaign/") for name in members):
        fail("failure archive member boundary differs")
    required_members = {
        "transport/attempt001-failure-closure.json", "transport/bundle-verify.log",
        "transport/campaign-inventory.jsonl", "transport/clone.log",
        "transport/evidence-members.json", "transport/manual-retry-authorization.json",
        "transport/post-wrapper-process-census.txt", "transport/preflight-process-census.txt",
        "transport/prelaunch-process-census.txt", "transport/status.json",
        "transport/transport-preflight.txt", "transport/wrapper-combined.log",
        "transport/wrapper-status.txt",
    }
    if set(members) != required_members:
        fail("failure archive member set differs")
    if members["transport/campaign-inventory.jsonl"] != b"":
        fail("campaign inventory is not empty")
    if members["transport/attempt001-failure-closure.json"] != payloads[PRIOR_CLOSURE] or members["transport/manual-retry-authorization.json"] != payloads[AUTHORIZATION]:
        fail("embedded authority bytes differ")
    manifest = strict_json(members["transport/evidence-members.json"], "evidence manifest")
    listed = manifest.get("members") if isinstance(manifest, dict) else None
    if not isinstance(listed, list):
        fail("evidence manifest shape differs")
    expected_manifest = {item.get("path"): (item.get("bytes"), item.get("sha256")) for item in listed if isinstance(item, dict)}
    if len(expected_manifest) != len(listed) or set(expected_manifest) != set(members) - {"transport/evidence-members.json"}:
        fail("evidence manifest member set differs")
    for name, identity in expected_manifest.items():
        if (len(members[name]), digest(members[name])) != identity:
            fail(f"evidence manifest identity differs: {name}")

    status = strict_json(members["transport/status.json"], "terminal status")
    for key, expected in {
        "wrapper_exit_status": 2, "transport_postvalidation_status": 0,
        "one_connection": True, "connections_this_attempt": 1, "transport_attempt": 2,
        "prior_attempt_wrapper_exit_status": 2, "prior_attempt_preclaim": True,
        "automatic_retry_performed": False, "retry_performed": False,
        "campaign_namespace_preserved_remote": False, "full_campaign_preserved_remote": False,
    }.items():
        if type(status.get(key)) is not type(expected) or status.get(key) != expected:
            fail(f"terminal status field differs: {key}")
    preserved = status.get("preserved_qualification_state")
    if not isinstance(preserved, dict) or preserved.get("unchanged") is not True or preserved.get("before_sha256") != preserved.get("after_sha256"):
        fail("preserved prior-state digest differs")
    require(closure, preserved["before_sha256"], "preservation", "prior_attempts_and_q7_state_sha256_before")
    require(closure, preserved["after_sha256"], "preservation", "prior_attempts_and_q7_state_sha256_after")

    if capture.get("schema") != "waferqeq.m4-run002-g16-science-attempt002-launch-capture.v1" or capture.get("status") != "ssh-process-completed":
        fail("launch capture schema/status differs")
    for key, expected in {
        "transport_attempt": 2, "manual_retry_performed": True,
        "automatic_retry_performed": False, "retry_performed_within_attempt": False,
        "connection_processes_started": 1, "exit_code": 2,
        "launcher_exception": None, "process_still_running_after_exception_wait": False,
    }.items():
        if capture.get(key) != expected:
            fail(f"launch capture field differs: {key}")
    if capture.get("stdin", {}).get("remote_full_consumption_proven") is not True:
        fail("remote driver consumption is not proven")

    wrapper = payloads[WRAPPER]
    initial_gate = wrapper.index(b'INITIAL_ACTIVATION_GATE_RESULT="$(')
    claim = wrapper.index(b'mkdir -- "${ONE_SHOT_CLAIM_PATH}"')
    campaign = wrapper.index(b'mkdir -- "${campaign_root}"')
    compile_step = wrapper.index(b'compile_argv=(', campaign)
    if not initial_gate < claim < campaign < compile_step:
        fail("wrapper claim/campaign/compile ordering differs")
    gate = payloads[GATE]
    external_snapshot = gate.index(b"external_archive_snapshot = _snapshot(EXTERNAL_ARCHIVE_PATH)")
    gate_e_snapshot = gate.index(b"gate_e_archive_snapshot = _snapshot(GATE_E_ARCHIVE_PATH)")
    if external_snapshot >= gate_e_snapshot:
        fail("activation-gate external snapshot ordering differs")
    for token in (
        b'"evidence/gate-e/campaign-v4/"',
        b'"m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"',
        b"GATE_E_ARCHIVE_BYTES = 30082067",
        b'"d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"',
        b"GATE_E_ARCHIVE_PATH = REPOSITORY_ROOT / GATE_E_ARCHIVE_RELATIVE",
    ):
        if gate.count(token) != 1:
            fail(f"activation-gate Gate-E binding differs: {token!r}")
    gitignore = stable_read(REPO / ".gitignore")
    ignore_lines = gitignore.splitlines()
    if ignore_lines.count(b"/evidence/gate-e/campaign-v4/*.tar.gz") != 1 or ignore_lines.index(b"/evidence/gate-e/campaign-v4/*.tar.gz") != 80:
        fail("Gate-E ignore rule differs")

    closure_id = (len(closure_payload), digest(closure_payload))
    print(
        "RUN002_ATTEMPT002_FAILURE_CLOSURE_VERIFY_PASS "
        f"closure={closure_id[0]}:{closure_id[1]} evidence={IDS[EVIDENCE][0]}:{IDS[EVIDENCE][1]} "
        "members=13 campaign_inventory_bytes=0 preclaim=true science_result=false "
        "network_used=false process_started=false"
    )


if __name__ == "__main__":
    main()
