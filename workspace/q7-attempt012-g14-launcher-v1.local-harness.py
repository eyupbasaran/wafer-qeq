#!/usr/bin/env python3
"""Offline control-flow and framing tests for the Attempt012 launcher."""

from __future__ import annotations

import ast
import base64
import hashlib
import importlib.util
import json
import stat
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LAUNCHER = ROOT / "q7-attempt012-g14-launch-once-v1.py"
EXPECTED_BYTES = 15_091
EXPECTED_SHA256 = "7bf2ec163d740972b2b846d8ce99966c6250eb917ef5293ef46fe95128fdc97a"


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT012_LAUNCHER_HARNESS_ERROR: {message}")


def expect_failure(function, *args) -> None:
    try:
        function(*args)
    except SystemExit:
        return
    fail("adversarial framing mutation was accepted")


def main() -> None:
    before = LAUNCHER.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail("launcher is not a single-link regular non-symlink")
    payload = LAUNCHER.read_bytes()
    after = LAUNCHER.lstat()
    if (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    ) != (
        after.st_dev,
        after.st_ino,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    ):
        fail("launcher changed while read")
    if len(payload) != EXPECTED_BYTES or hashlib.sha256(payload).hexdigest() != EXPECTED_SHA256:
        fail("launcher identity differs")

    tree = ast.parse(payload, filename=str(LAUNCHER))
    popen_calls = []
    other_process_calls = []
    communicate_calls = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        if isinstance(function, ast.Attribute) and isinstance(function.value, ast.Name):
            if function.value.id == "subprocess":
                if function.attr == "Popen":
                    popen_calls.append(node)
                elif function.attr in {
                    "run",
                    "call",
                    "check_call",
                    "check_output",
                    "getoutput",
                    "getstatusoutput",
                }:
                    other_process_calls.append(node)
        if isinstance(function, ast.Attribute) and function.attr == "communicate":
            communicate_calls.append(node)
    if len(popen_calls) != 1 or other_process_calls or len(communicate_calls) != 1:
        fail("process-call cardinality differs")
    popen = popen_calls[0]
    if popen.lineno != 441 or communicate_calls[0].lineno != 449:
        fail("launch process source location differs")

    text = payload.decode("utf-8")
    required_order = (
        'if args.mode == "Audit":',
        "process = subprocess.Popen(",
        "stdout, stderr = process.communicate(input=driver)",
        "capture = capture_payload(",
        "publish(CAPTURE, capture)",
        "if process.returncode != 0:",
        "if not transport_completed(stdout, process.returncode):",
        "q7 = extract_q7(stdout)",
        "publish(RETRIEVED, q7)",
    )
    positions = [text.index(token) for token in required_order]
    if positions != sorted(positions):
        fail("audit/launch/capture/parse chronology differs")
    if text.count("subprocess.Popen(") != 1 or text.count("process.communicate(input=driver)") != 1:
        fail("launch/communicate textual cardinality differs")
    if '"retry_performed": False' not in text or '"connection_processes_started": 1' not in text:
        fail("capture one-connection/no-retry contract differs")
    if (
        '"submitted_via_communicate": True' not in text
        or 'TERMINAL_MARKER = b"ATTEMPT012_QUALIFICATION_COMPLETE\\n"' not in text
        or "stdout.count(TERMINAL_MARKER) == 1" not in text
        or "stdout.endswith(TERMINAL_MARKER)" not in text
        or "if not transport_completed(stdout, process.returncode):" not in text
        or "fully_submitted" in text
    ):
        fail("capture submission/remote-consumption semantics differ")
    if "shell=False" not in text or "stdin=subprocess.PIPE" not in text:
        fail("Popen shell/stdin contract differs")

    completed = subprocess.run(
        [sys.executable, str(LAUNCHER), "--mode", "Audit"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if completed.returncode != 0 or completed.stderr:
        fail("launcher Audit mode failed or wrote stderr")
    if not completed.stdout.startswith(b"ATTEMPT012_LAUNCH_AUDIT_PASS "):
        fail("launcher Audit mode success frame differs")
    if b"network_used=false process_started=false" not in completed.stdout:
        fail("launcher Audit mode action declaration differs")

    spec = importlib.util.spec_from_file_location("_attempt012_launcher", LAUNCHER)
    if spec is None or spec.loader is None:
        fail("could not load launcher module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    terminal_marker = b"ATTEMPT012_QUALIFICATION_COMPLETE\n"
    capture_args = {
        "argv": ["ssh"],
        "identities": {},
        "driver": b"driver",
        "stderr": b"",
        "started_utc": "2026-09-03T01:02:03Z",
        "ended_utc": "2026-09-03T01:02:04Z",
        "elapsed_seconds": 1.0,
    }
    proven = json.loads(
        module.capture_payload(stdout=b"prefix\n" + terminal_marker, exit_code=0, **capture_args)
    )
    marker_not_terminal = json.loads(
        module.capture_payload(stdout=terminal_marker + b"trailing", exit_code=0, **capture_args)
    )
    nonzero_exit = json.loads(
        module.capture_payload(stdout=terminal_marker, exit_code=1, **capture_args)
    )
    duplicate_marker = json.loads(
        module.capture_payload(
            stdout=terminal_marker + terminal_marker, exit_code=0, **capture_args
        )
    )
    if not proven["stdin"]["submitted_via_communicate"]:
        fail("capture does not record communicate submission")
    if not proven["stdin"]["remote_full_consumption_proven"]:
        fail("terminal success marker was not accepted as consumption proof")
    if marker_not_terminal["stdin"]["remote_full_consumption_proven"]:
        fail("non-terminal success marker was accepted as consumption proof")
    if nonzero_exit["stdin"]["remote_full_consumption_proven"]:
        fail("nonzero exit was accepted as consumption proof")
    if duplicate_marker["stdin"]["remote_full_consumption_proven"]:
        fail("duplicate terminal marker was accepted as consumption proof")
    if not module.transport_completed(b"prefix\n" + terminal_marker, 0):
        fail("launcher completion gate rejects valid terminal success marker")
    if module.transport_completed(terminal_marker + b"trailing", 0):
        fail("launcher completion gate accepts a non-terminal marker")
    if module.transport_completed(terminal_marker + terminal_marker, 0):
        fail("launcher completion gate accepts duplicate markers")
    if module.transport_completed(terminal_marker, 1):
        fail("launcher completion gate accepts a nonzero exit")

    argv = module.ssh_argv()
    if argv[0] != r"C:\Windows\System32\OpenSSH\ssh.exe":
        fail("ssh executable differs")
    if argv.count("ubuntu@13.60.31.131") != 1:
        fail("public endpoint cardinality differs")
    if argv[-1] != module.REMOTE_COMMAND:
        fail("remote command position differs")
    required_argv = (
        "-F",
        "NUL",
        "-T",
        "IdentitiesOnly=yes",
        "IdentityAgent=none",
        "BatchMode=yes",
        "PasswordAuthentication=no",
        "KbdInteractiveAuthentication=no",
        "PreferredAuthentications=publickey",
        "NumberOfPasswordPrompts=0",
        "ConnectionAttempts=1",
        "ConnectTimeout=15",
        "GlobalKnownHostsFile=NUL",
        "StrictHostKeyChecking=yes",
        "HostKeyAlgorithms=ssh-ed25519",
        "HostKeyAlias=13.60.31.131",
        "CheckHostIP=yes",
        "CanonicalizeHostname=no",
        "UpdateHostKeys=no",
        "VerifyHostKeyDNS=no",
        "ProxyCommand=none",
        "ProxyJump=none",
        "ControlMaster=no",
        "ControlPath=none",
        "ControlPersist=no",
        "ClearAllForwardings=yes",
        "ForwardAgent=no",
        "ForwardX11=no",
        "Tunnel=no",
        "PermitLocalCommand=no",
        "KnownHostsCommand=none",
        "RequestTTY=no",
        "LogLevel=ERROR",
    )
    for token in required_argv:
        if token not in argv:
            fail(f"required SSH argument is absent: {token}")
    user_known = [item for item in argv if item.startswith("UserKnownHostsFile=")]
    if len(user_known) != 1 or "q7-attempt011-known-hosts-v1" not in user_known[0]:
        fail("user known-hosts argument differs")

    record = {
        "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
        "version": 7,
        "recorded_date_utc": "2026-09-03T01:02:03Z",
        "status": "compiler-free-run002-preactivation-passed",
        "source": {
            "governance_commit": "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"
        },
        "qualification": {"qualification_namespace": {"attempt": 12, "series": "q7"}},
    }
    q7 = (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode()
    q7_sha = hashlib.sha256(q7).hexdigest()
    frame = (
        b"ATTEMPT012_Q7_PAYLOAD_BEGIN\n"
        + f"Q7_BYTES={len(q7)}\nQ7_SHA256={q7_sha}\nQ7_BASE64=".encode()
        + base64.b64encode(q7)
        + b"\nATTEMPT012_Q7_PAYLOAD_END\n"
    )
    if module.extract_q7(frame) != q7:
        fail("valid synthetic Q7 frame did not round-trip")
    expect_failure(module.extract_q7, frame.replace(q7_sha.encode(), b"0" * 64, 1))
    mutated = json.loads(q7)
    mutated["qualification"]["qualification_namespace"]["attempt"] = 11
    mutated_payload = (json.dumps(mutated, sort_keys=True, separators=(",", ":")) + "\n").encode()
    mutated_frame = (
        b"ATTEMPT012_Q7_PAYLOAD_BEGIN\n"
        + f"Q7_BYTES={len(mutated_payload)}\nQ7_SHA256={hashlib.sha256(mutated_payload).hexdigest()}\nQ7_BASE64=".encode()
        + base64.b64encode(mutated_payload)
        + b"\nATTEMPT012_Q7_PAYLOAD_END\n"
    )
    expect_failure(module.extract_q7, mutated_frame)

    print(
        "ATTEMPT012_LAUNCHER_HARNESS_PASS "
        f"launcher={len(payload)}:{hashlib.sha256(payload).hexdigest()} "
        "popen=1 communicate=1 audit_network=false consumption_gate=true "
        "q7_mutations_rejected=true"
    )


if __name__ == "__main__":
    main()
