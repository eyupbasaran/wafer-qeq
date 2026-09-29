#!/usr/bin/env python3
"""Offline control-flow and evidence-validation audit for attempt-003 launcher."""

from __future__ import annotations

import ast
import base64
import gzip
import hashlib
import importlib.util
import io
import json
import stat
import subprocess
import sys
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LAUNCHER = ROOT / "m4-run002-g16-science-attempt003-launch-once-v1.py"
EXPECTED_LAUNCHER = (38_130, "740e7070dc638a4316c8ee40d96f953f11f3bdfe11add5d2f1788079b5f9450a")


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_ATTEMPT003_LAUNCHER_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def expect_failure(function, *args) -> None:
    try:
        function(*args)
    except SystemExit:
        return
    fail("adversarial mutation was accepted")


def tar_gz(member_items: list[tuple[str, bytes]]) -> bytes:
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as archive:
            for name, data in member_items:
                info = tarfile.TarInfo(name)
                info.size = len(data)
                info.mode = 0o400
                info.mtime = 0
                archive.addfile(info, io.BytesIO(data))
    return raw.getvalue()


def status_record(module, wrapper_status: int, transport_status: int) -> dict[str, object]:
    success = wrapper_status == 0 and transport_status == 0
    return {
        "schema": "waferqeq.m4-run002-g16-terminal-evidence.v1", "version": 1,
        "wrapper_exit_status": wrapper_status,
        "transport_postvalidation_status": transport_status,
        "preflight_utc": "2026-09-03T00:00:00Z",
        "wrapper_started_utc": "2026-09-03T00:00:01Z",
        "wrapper_ended_utc": "2026-09-03T00:00:02Z",
        "endpoint": module.EXPECTED_ENDPOINT,
        "repository": module.EXPECTED_REPOSITORY,
        "bundle": module.EXPECTED_BUNDLE,
        "preserved_qualification_state": {
            "before_sha256": "a" * 64, "after_sha256": "a" * 64, "unchanged": True,
        },
        "one_connection": True, "connections_this_attempt": 1,
        "transport_attempt": 3, "manual_retry_performed": True,
        "prior_attempt_number": 2, "prior_attempt_wrapper_exit_status": 2,
        "prior_attempt_preclaim": True, "attempt001_preclaim": True,
        "attempt002_preclaim": True, "automatic_retry_performed": False,
        "retry_performed_within_attempt": False, "retry_performed": False,
        "campaign_namespace_preserved_remote": success,
        "full_campaign_preserved_remote": success,
        "campaign_path": module.EXPECTED_CAMPAIGN,
        "selection_policy": "synthetic harness evidence",
    }


def authority_members(module) -> dict[str, bytes]:
    return {
        "transport/attempt001-failure-closure.json": module.ATTEMPT001_CLOSURE.read_bytes(),
        "transport/attempt002-manual-retry-authorization.json": module.ATTEMPT002_AUTHORIZATION.read_bytes(),
        "transport/attempt002-failure-closure.json": module.ATTEMPT002_CLOSURE.read_bytes(),
        "transport/manual-retry-authorization.json": module.ATTEMPT003_AUTHORIZATION.read_bytes(),
    }


def finalize_archive(members: dict[str, bytes]) -> bytes:
    without_manifest = sorted(members.items())
    manifest = {
        "schema": "waferqeq.m4-run002-curated-evidence-members.v1",
        "members": [
            {"path": name, "bytes": len(data), "sha256": digest(data), "mode": "0o400"}
            for name, data in without_manifest
        ],
    }
    members = dict(members)
    members["transport/evidence-members.json"] = (
        json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n"
    ).encode()
    return tar_gz(sorted(members.items()))


def failure_archive(module, *, mutate_status=None, mutate_authority: str | None = None, mutate_gate_audit: bool = False) -> bytes:
    status = status_record(module, 2, 0)
    if mutate_status is not None:
        mutate_status(status)
    members = {
        "transport/status.json": (json.dumps(status, sort_keys=True, separators=(",", ":")) + "\n").encode(),
        "transport/campaign-inventory.jsonl": b"",
        "transport/wrapper-combined.log": b"synthetic compiler failure\n",
        "transport/wrapper-status.txt": (
            b"wrapper_started_utc=2026-09-03T00:00:01Z\n"
            b"wrapper_ended_utc=2026-09-03T00:00:02Z\n"
            b"wrapper_exit_status=2\ntee_exit_status=0\nwrapper_invocations=1\n"
        ),
        "transport/gate-e-tar-audit.txt": b"gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365\n",
        **authority_members(module),
    }
    if mutate_authority is not None:
        members[mutate_authority] += b" "
    if mutate_gate_audit:
        members["transport/gate-e-tar-audit.txt"] = b"gate_e_tar_audit=fail\n"
    return finalize_archive(members)


def success_archive(module, *, omit: str | None = None) -> bytes:
    status = status_record(module, 0, 0)
    arm_roots = (
        "qualification/packed-exact", "qualification/packed-sparse",
        "retained/pair-a-packed-exact", "retained/pair-a-packed-sparse",
        "retained/pair-b-packed-sparse", "retained/pair-b-packed-exact",
    )
    campaign: dict[str, bytes] = {
        "result.json": b'{"result":"synthetic"}\n',
        "verification.json": b'{"verification":"synthetic"}\n',
        "qualification/result.json": b'{"qualification":"synthetic"}\n',
        "qualification/verification.json": b'{"verification":"synthetic"}\n',
        "records/m4-compiled-v2-audit.json": b'{"compile":"synthetic"}\n',
        "records/host-record.json": b'{"host":"synthetic"}\n',
    }
    for arm in arm_roots:
        campaign[f"{arm}/capture.npz"] = (arm + ":capture").encode()
        campaign[f"{arm}/child.json"] = (json.dumps({"arm": arm}, separators=(",", ":")) + "\n").encode()
    artifacts = b"".join(f"{digest(data)}  ./{name}\n".encode() for name, data in sorted(campaign.items()))
    campaign["ARTIFACTS.sha256"] = artifacts
    if omit is not None:
        campaign.pop(omit)
    inventory = b"".join(
        (
            json.dumps(
                {"path": name, "type": "file", "mode": "0o400", "nlink": 1,
                 "size_bytes": len(data), "sha256": digest(data)},
                sort_keys=True, separators=(",", ":"),
            ) + "\n"
        ).encode()
        for name, data in sorted(campaign.items())
    )
    members = {
        "transport/status.json": (json.dumps(status, sort_keys=True, separators=(",", ":")) + "\n").encode(),
        "transport/campaign-inventory.jsonl": inventory,
        "transport/wrapper-combined.log": (
            b"synthetic success\n" +
            f"{digest(artifacts)}  {module.EXPECTED_CAMPAIGN}/ARTIFACTS.sha256\n".encode()
        ),
        "transport/wrapper-status.txt": (
            b"wrapper_started_utc=2026-09-03T00:00:01Z\n"
            b"wrapper_ended_utc=2026-09-03T00:00:02Z\n"
            b"wrapper_exit_status=0\ntee_exit_status=0\nwrapper_invocations=1\n"
        ),
        "transport/gate-e-tar-audit.txt": b"gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365\n",
        "claim/activation-gate-initial.json": b"{}\n",
        "claim/claim.txt": b"synthetic claim\n",
        "claim/live-process-census.txt": b"synthetic census\n",
        **authority_members(module),
    }
    members.update({f"campaign/{name}": data for name, data in campaign.items()})
    return finalize_archive(members)


def frame(payload: bytes, wrapper_status: int, transport_status: int) -> bytes:
    return (
        f"prefix\nRUN002_WRAPPER_EXIT_STATUS={wrapper_status}\n"
        f"RUN002_TRANSPORT_POSTVALIDATION_STATUS={transport_status}\n"
        "RUN002_EVIDENCE_BEGIN\n"
        f"EVIDENCE_BYTES={len(payload)}\nEVIDENCE_SHA256={digest(payload)}\n"
        "EVIDENCE_BASE64="
    ).encode() + base64.b64encode(payload) + b"\nRUN002_EVIDENCE_END\nRUN002_TRANSPORT_COMPLETE\n"


def main() -> None:
    before = LAUNCHER.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail("launcher is not a single-link regular file")
    payload = LAUNCHER.read_bytes()
    after = LAUNCHER.lstat()
    a = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    b = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if a != b or (len(payload), digest(payload)) != EXPECTED_LAUNCHER:
        fail("launcher identity/stability differs")
    tree = ast.parse(payload, filename=str(LAUNCHER))
    popen_calls: list[ast.Call] = []
    communicate_calls: list[ast.Call] = []
    other_process_calls: list[ast.Call] = []
    forbidden_calls: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "subprocess":
            if fn.attr == "Popen":
                popen_calls.append(node)
            elif fn.attr in {"run", "call", "check_call", "check_output", "getoutput", "getstatusoutput"}:
                other_process_calls.append(node)
        if isinstance(fn, ast.Attribute) and fn.attr == "communicate":
            communicate_calls.append(node)
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "os" and fn.attr in {"system", "popen", "spawnl", "spawnv", "execv", "execve"}:
            forbidden_calls.append(fn.attr)
    if len(popen_calls) != 1 or len(communicate_calls) != 1 or other_process_calls or forbidden_calls:
        fail("launcher process cardinality differs")
    text = payload.decode("utf-8")
    required_order = (
        'if args.mode == "Audit":', 'stdout_handle = RAW_STDOUT.open("xb")',
        "process = subprocess.Popen(", "process.communicate(input=driver)",
        "publish(CAPTURE, capture)",
        "evidence, wrapper_status, transport_status = extract_evidence(stdout)",
        "publish(EVIDENCE, evidence)",
        "evidence_report = validate_evidence(evidence, wrapper_status, transport_status)",
        "if not transport_completed(stdout):", "if exit_code != 0:",
    )
    positions = [text.index(token) for token in required_order]
    if positions != sorted(positions):
        fail("launcher capture/parse/publish/decision chronology differs")
    if text.count("subprocess.Popen(") != 1 or text.count("process.communicate(input=driver)") != 1:
        fail("launcher textual one-process contract differs")
    if "timeout=" in text or "for attempt in" in text.lower() or "while True" in text:
        fail("launcher contains timeout/retry behavior")
    for token in ("socket", "requests", "urllib", "paramiko", "fabric", "scp", "rsync"):
        if re_search_import(text, token):
            fail(f"launcher imports alternate transport module: {token}")

    spec = importlib.util.spec_from_file_location("_run002_attempt003_launcher", LAUNCHER)
    if spec is None or spec.loader is None:
        fail("could not import launcher")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if module.EXPECTED_CAMPAIGN != "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v3/results/m4-v2-run-002":
        fail("launcher campaign namespace differs")
    argv = module.ssh_argv()
    if argv[0] != r"C:\Windows\System32\OpenSSH\ssh.exe" or argv.count("ubuntu@13.60.31.131") != 1 or argv[-1] != module.REMOTE_COMMAND:
        fail("launcher SSH executable/endpoint/remote command differs")
    for token in (
        "ConnectionAttempts=1", "ServerAliveInterval=30", "ServerAliveCountMax=6",
        "StrictHostKeyChecking=yes", "HostKeyAlgorithms=ssh-ed25519",
        "HostKeyAlias=13.60.31.131", "CheckHostIP=yes", "BatchMode=yes",
        "IdentityAgent=none", "PasswordAuthentication=no", "ProxyCommand=none",
        "ProxyJump=none", "ControlMaster=no", "ControlPath=none", "ControlPersist=no",
        "ClearAllForwardings=yes", "ForwardAgent=no", "RequestTTY=no", "EscapeChar=none",
    ):
        if token not in argv:
            fail(f"required SSH argument absent: {token}")

    authorization = json.loads(module.ATTEMPT003_AUTHORIZATION.read_bytes())
    for key, bad_value in (
        ("version", 2),
        ("version", True),
        ("status", "owner-manual-retry-denied"),
        ("attempt003_transport_authority_newly_authorized", False),
    ):
        mutated = dict(authorization)
        mutated[key] = bad_value
        expect_failure(
            module.validate_authorization,
            (json.dumps(mutated, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"),
        )
    mutated = dict(authorization)
    mutated["unexpected"] = True
    expect_failure(
        module.validate_authorization,
        (json.dumps(mutated, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8"),
    )
    expect_failure(
        module.validate_authorization,
        b'{"schema":"waferqeq.m4-run002-manual-transport-retry-authorization.v1","schema":"duplicate"}',
    )

    failed = failure_archive(module)
    failed_frame = frame(failed, 2, 0)
    extracted, wrapper_status, transport_status = module.extract_evidence(failed_frame)
    if extracted != failed or (wrapper_status, transport_status) != (2, 0):
        fail("failure evidence frame did not round-trip")
    failure_report = module.validate_evidence(extracted, wrapper_status, transport_status)
    if failure_report.get("members", 0) < 10:
        fail("failure archive report differs")
    if not module.transport_completed(failed_frame):
        fail("valid terminal marker rejected")

    succeeded = success_archive(module)
    success_report = module.validate_evidence(succeeded, 0, 0)
    if success_report.get("inventory_entries", 0) < 19:
        fail("success inventory report differs")
    expect_failure(
        module.validate_evidence,
        failure_archive(module, mutate_status=lambda value: value.__setitem__("campaign_path", value["campaign_path"].replace("science-v3", "science-v2"))), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, mutate_status=lambda value: value.pop("transport_attempt")), 2, 0,
    )
    expect_failure(
        module.validate_evidence,
        failure_archive(module, mutate_status=lambda value: value.__setitem__("retry_performed_within_attempt", True)), 2, 0,
    )
    for authority_name in authority_members(module):
        expect_failure(module.validate_evidence, failure_archive(module, mutate_authority=authority_name), 2, 0)
    expect_failure(module.validate_evidence, failure_archive(module, mutate_gate_audit=True), 2, 0)
    expect_failure(module.validate_evidence, success_archive(module, omit="retained/pair-b-packed-exact/child.json"), 0, 0)
    unsafe = tar_gz([("../escape", b"unsafe")])
    expect_failure(module.validate_evidence, unsafe, 2, 0)
    expect_failure(module.extract_evidence, failed_frame.replace(digest(failed).encode(), b"0" * 64, 1))
    if module.transport_completed(failed_frame + b"trailing") or module.transport_completed(failed_frame + module.TERMINAL_MARKER):
        fail("invalid terminal-marker placement accepted")

    capture = json.loads(module.capture_payload(
        argv=["ssh"], identities={}, driver=b"driver", stdout=failed_frame, stderr=b"",
        exit_code=2, started_utc="2026-09-03T00:00:00Z",
        ended_utc="2026-09-03T00:00:01Z", elapsed_seconds=1.0,
    ))
    if (
        capture.get("transport_attempt") != 3
        or capture.get("manual_retry_performed") is not True
        or capture.get("automatic_retry_performed") is not False
        or capture.get("retry_performed_within_attempt") is not False
        or capture.get("attempt003_transport_authority_consumed") is not True
        or capture["prior_attempt"].get("number") != 2
        or capture["stdin"].get("remote_full_consumption_proven") is not True
        or capture.get("retry_performed") is not False
    ):
        fail("capture attempt/consumption/no-retry fields differ")

    completed = subprocess.run(
        [sys.executable, "-I", "-B", str(LAUNCHER), "--mode", "Audit"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode != 0 or completed.stderr or not completed.stdout.startswith(b"RUN002_SCIENCE_ATTEMPT003_LAUNCH_AUDIT_PASS "):
        fail(f"launcher Audit mode failed: rc={completed.returncode} stderr={completed.stderr!r} stdout={completed.stdout!r}")
    if b"network_used=false process_started=false outputs_created=false" not in completed.stdout:
        fail("launcher Audit action declaration differs")
    print(
        "RUN002_SCIENCE_ATTEMPT003_LAUNCHER_HARNESS_PASS "
        f"launcher={len(payload)}:{digest(payload)} popen=1 communicate=1 "
        "transport_attempt=3 automatic_retry=false within_attempt_retry=false ssh_pinned=true "
        "success_and_failure_evidence=true all_authority_mutations_rejected=true "
        "gate_e_mutation_rejected=true child_omission_rejected=true audit_network=false"
    )


def re_search_import(text: str, name: str) -> bool:
    return bool(__import__("re").search(rf"(?m)^\s*(?:from\s+{name}\b|import\s+{name}\b)", text))


if __name__ == "__main__":
    main()
