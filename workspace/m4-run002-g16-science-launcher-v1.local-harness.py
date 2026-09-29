#!/usr/bin/env python3
"""Offline control-flow, SSH, and evidence-frame tests for the Run002 launcher."""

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
LAUNCHER = ROOT / "m4-run002-g16-science-launch-once-v1.py"
EXPECTED = (20_077, "3e2eb4e629c06b9a6c63bbfe53e8269976a41f566f2a727a49dbb383da19d104")


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_LAUNCHER_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def expect_failure(function, *args) -> None:
    try:
        function(*args)
    except SystemExit:
        return
    fail("adversarial mutation was accepted")


def tar_gz(members: dict[str, bytes]) -> bytes:
    raw = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as archive:
            for name, data in sorted(members.items()):
                info = tarfile.TarInfo(name); info.size = len(data); info.mode = 0o400; info.mtime = 0
                archive.addfile(info, io.BytesIO(data))
    return raw.getvalue()


def main() -> None:
    before = LAUNCHER.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail("launcher is not a single-link regular file")
    payload = LAUNCHER.read_bytes(); after = LAUNCHER.lstat()
    a = (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
    b = (after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    if a != b or (len(payload), digest(payload)) != EXPECTED:
        fail("launcher identity/stability differs")
    tree = ast.parse(payload, filename=str(LAUNCHER))
    popen_calls = []; communicate_calls = []; other_process_calls = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call): continue
        fn = node.func
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "subprocess":
            if fn.attr == "Popen": popen_calls.append(node)
            elif fn.attr in {"run","call","check_call","check_output","getoutput","getstatusoutput"}: other_process_calls.append(node)
        if isinstance(fn, ast.Attribute) and fn.attr == "communicate": communicate_calls.append(node)
    if len(popen_calls) != 1 or len(communicate_calls) != 1 or other_process_calls:
        fail("launcher process cardinality differs")
    text = payload.decode("utf-8")
    required_order = (
        'if args.mode == "Audit":', "process = subprocess.Popen(",
        "process.communicate(input=driver)", "publish(CAPTURE, capture)",
        "evidence, wrapper_status, transport_status = extract_evidence(stdout)",
        "publish(EVIDENCE, evidence)", "if not transport_completed(stdout):",
        "if exit_code != 0:",
    )
    positions = [text.index(token) for token in required_order]
    if positions != sorted(positions):
        fail("launcher capture/parse/decision chronology differs")
    if text.count("subprocess.Popen(") != 1 or text.count("process.communicate(input=driver)") != 1:
        fail("launcher textual one-process contract differs")
    if '"connection_processes_started": connection_processes_started' not in text or '"retry_performed": False' not in text:
        fail("launcher capture one-connection fields differ")
    if "timeout=" in text or "for attempt in" in text.lower():
        fail("launcher contains timeout/retry behavior")

    spec = importlib.util.spec_from_file_location("_run002_launcher", LAUNCHER)
    if spec is None or spec.loader is None: fail("could not import launcher")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    argv = module.ssh_argv()
    if argv[0] != r"C:\Windows\System32\OpenSSH\ssh.exe" or argv.count("ubuntu@13.60.31.131") != 1 or argv[-1] != module.REMOTE_COMMAND:
        fail("launcher SSH executable/endpoint/remote command differs")
    for token in (
        "ConnectionAttempts=1", "ServerAliveInterval=30", "ServerAliveCountMax=6",
        "StrictHostKeyChecking=yes", "HostKeyAlgorithms=ssh-ed25519",
        "HostKeyAlias=13.60.31.131", "CheckHostIP=yes", "BatchMode=yes",
        "IdentityAgent=none", "PasswordAuthentication=no", "ProxyCommand=none",
        "ProxyJump=none", "ControlMaster=no", "ClearAllForwardings=yes",
        "ForwardAgent=no", "RequestTTY=no",
    ):
        if token not in argv: fail(f"required SSH argument absent: {token}")

    status = {
        "schema": "waferqeq.m4-run002-g16-terminal-evidence.v1", "version": 1,
        "wrapper_exit_status": 2, "transport_postvalidation_status": 0,
        "campaign_path": module.EXPECTED_CAMPAIGN, "retry_performed": False,
        "one_connection": True,
    }
    base_members = {
        "transport/status.json": (json.dumps(status, sort_keys=True, separators=(",", ":")) + "\n").encode(),
        "transport/campaign-inventory.jsonl": b"",
        "transport/wrapper-combined.log": b"synthetic failure\n",
        "transport/wrapper-status.txt": b"wrapper_exit_status=2\n",
    }
    manifest = {"schema": "waferqeq.m4-run002-curated-evidence-members.v1", "members": [
        {"path": name, "bytes": len(data), "sha256": digest(data), "mode": "0o400"}
        for name, data in sorted(base_members.items())
    ]}
    members = dict(base_members)
    members["transport/evidence-members.json"] = (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode()
    evidence = tar_gz(members)
    frame = (
        b"prefix\nRUN002_WRAPPER_EXIT_STATUS=2\nRUN002_TRANSPORT_POSTVALIDATION_STATUS=0\n"
        b"RUN002_EVIDENCE_BEGIN\n" + f"EVIDENCE_BYTES={len(evidence)}\nEVIDENCE_SHA256={digest(evidence)}\nEVIDENCE_BASE64=".encode()
        + base64.b64encode(evidence) + b"\nRUN002_EVIDENCE_END\nRUN002_TRANSPORT_COMPLETE\n"
    )
    extracted, wrapper_status, transport_status = module.extract_evidence(frame)
    if extracted != evidence or (wrapper_status, transport_status) != (2, 0):
        fail("synthetic evidence frame did not round-trip")
    report = module.validate_evidence(extracted, wrapper_status, transport_status)
    if report.get("members") != len(members): fail("synthetic archive report differs")
    if not module.transport_completed(frame): fail("valid terminal marker rejected")
    expect_failure(module.extract_evidence, frame.replace(digest(evidence).encode(), b"0" * 64, 1))
    if module.transport_completed(frame + b"trailing") or module.transport_completed(frame + module.TERMINAL_MARKER):
        fail("invalid terminal-marker placement accepted")

    capture = json.loads(module.capture_payload(
        argv=["ssh"], identities={}, driver=b"driver", stdout=frame, stderr=b"",
        exit_code=2, started_utc="2026-09-03T00:00:00Z",
        ended_utc="2026-09-03T00:00:01Z", elapsed_seconds=1.0,
    ))
    if capture["stdin"]["remote_full_consumption_proven"] is not True or capture["retry_performed"] is not False:
        fail("capture consumption/no-retry fields differ")

    completed = subprocess.run(
        [sys.executable, str(LAUNCHER), "--mode", "Audit"], stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode != 0 or completed.stderr or not completed.stdout.startswith(b"RUN002_SCIENCE_LAUNCH_AUDIT_PASS "):
        fail(f"launcher Audit mode failed: rc={completed.returncode} stderr={completed.stderr!r}")
    if b"network_used=false process_started=false outputs_created=false" not in completed.stdout:
        fail("launcher Audit action declaration differs")
    print(
        "RUN002_SCIENCE_LAUNCHER_HARNESS_PASS "
        f"launcher={len(payload)}:{digest(payload)} popen=1 communicate=1 retry=false "
        "ssh_pinned=true evidence_mutations_rejected=true audit_network=false"
    )


if __name__ == "__main__":
    main()
