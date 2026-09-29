#!/usr/bin/env python3
"""Audit or perform exactly one M4 Run003 Q SSH transport operation."""

from __future__ import annotations

import argparse
import base64
import binascii
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tarfile
from typing import Any


HERE = Path(__file__).resolve().parent
DRIVER = HERE / "run003_q_one_connection_driver_v2r2.materialized.sh"
PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"
KNOWN_HOSTS = HERE / "run003_q_known_hosts_v2r2"
PRIOR_CAPTURE = HERE / "run003_q_launch_capture_attempt-v1.preserved-v2r2.json"
PRIOR_V2_CAPTURE = HERE / "run003_q_launch_capture_attempt-v2r1.preserved-v2r2.json"
PRIOR_V2_INTENT = HERE / "run003_q_launch_intent_attempt-v2r1.preserved-v2r2.json"
PRIOR_V2_DIAGNOSTIC = HERE / "run003_q_v2r1_failure_diagnostic_capture_v1.preserved-v2r2.json"
PEM = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
SSH = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")
INTENT = HERE / "run003_q_launch_intent_v2r2.json"
CAPTURE = HERE / "run003_q_launch_capture_v2r2.json"
RETRIEVED_Q = HERE / "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2r2.json"
RETRIEVED_RAW = HERE / "m4-run003-preactivation-raw-evidence-v1.retrieved-v2r2.tar.gz"
GOVERNANCE_COMMIT = "ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2"
DRIVER_BYTES = 50514630
DRIVER_SHA256 = "da9dd05d49a5270ccd490c1f7bac83d7e21a3e0373d61bf27b795b016ed8cb7e"
PACKAGE_BYTES = 37386240
PACKAGE_SHA256 = "1a067b0a43baf9b0cf77ab3704f387786101fc94632d75d87df91b075329beaf"
KNOWN_HOSTS_BYTES = 94
KNOWN_HOSTS_SHA256 = "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2"
PRIOR_CAPTURE_BYTES = 4_852
PRIOR_CAPTURE_SHA256 = "d18db293e1ac11f4eca78a1086950f73fa567665af3e21de0d1e749df18da56f"
PRIOR_V2_CAPTURE_BYTES = 3_932
PRIOR_V2_CAPTURE_SHA256 = "26d3fec4dc3ef9a2776de4a1146c8e2c0969bc2d18ff9aae8d24984043c5f0f8"
PRIOR_V2_INTENT_BYTES = 1_790
PRIOR_V2_INTENT_SHA256 = "d837cbdc1e2aa64901bcdaee8b06ab533a6263462450c5b277886923372faf56"
PRIOR_V2_DIAGNOSTIC_BYTES = 3_072
PRIOR_V2_DIAGNOSTIC_SHA256 = "7b0ee1954537ea6901ba73b51e190e9aea959442336526065c2ceb7288909136"
PEM_BYTES = 1674
PEM_SHA256 = "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3"
SSH_BYTES = 1_255_424
SSH_SHA256 = "6250fd52163fe99a0dc49403ed1b4bbef9b764bdb7bada017a93d057d9376a42"
REMOTE_TIMEOUT_SECONDS = 3600
LOCAL_TIMEOUT_SECONDS = 3660
TERMINAL_MARKER = b"RUN003_Q_QUALIFICATION_COMPLETE\n"
KNOWN_HOSTS_LINE = (
    b"13.60.31.131 ssh-ed25519 "
    b"AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5\n"
)
REMOTE_COMMAND = (
    "/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu "
    "PATH=/usr/bin:/bin /usr/bin/timeout --signal=TERM --kill-after=15s 3600s "
    "/usr/bin/bash --noprofile --norc -s"
)
Q_SCHEMA = "waferqeq.m4-sparse-multicast-run003-preactivation"
Q_STATUS = "compiler-free-run003-preactivation-passed"
RAW_SCHEMA = "waferqeq.m4-run003-q-raw-evidence-manifest.v1"
RAW_PREFIX = "run003-q-raw-evidence-v1"
Q_OBSERVATION_KEYS = frozenset(
    {
        "chemistry_outcome_observed",
        "compiled_tree_audit_executed",
        "compiler_executed",
        "fabric_simulator_executed",
        "materialization_executed",
        "performance_outcome_observed",
        "physical_wse3_executed",
        "retained_timing_executed",
        "timer_free_qualification_executed",
    }
)
Q_AUTHORITY_KEYS = frozenset(
    {
        "cleanup_authorized",
        "compile_authorized",
        "execution_authorized",
        "fabric_simulator_execution_authorized",
        "materialization_authorized",
        "network_authorized",
        "outcome_access_authorized",
        "overwrite_authorized",
        "owner_review_completed",
        "physical_wse3_execution_authorized",
        "procedural_repair_bytes_frozen",
        "production_readiness_claimed",
        "retained_timing_authorized",
        "retry_authorized",
        "scientific_evidence_claimed",
        "scope_expansion_authorized",
    }
)
RAW_REQUIRED_RELATIVES = frozenset(
    {
        "records/absence.json",
        "records/container-mount.json",
        "records/control-after.json",
        "records/control-before.json",
        "records/explicit-apptainer-bindpath.json",
        "records/focused-tests.junit.xml",
        "records/host-identity.json",
        "records/host-oracle.json",
        "records/package-manifest.json",
        "records/persistence-inside.json",
        "records/process-census-post.json",
        "records/process-census-pre.json",
        "records/qualified-output-probe.json",
        "records/run003-preactivation-q.json",
        "records/sdk-directory.actual.inventory",
        "records/sdk-directory.gate-e.inventory",
        "records/sdk-inventory-comparison.json",
        "records/source-verification.json",
        "records/wrapper-bash-syntax.json",
    }
)


class LaunchError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise LaunchError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def stable(
    path: Path, *, label: str, expected_bytes: int, expected_sha256: str,
    expected_nlink: int = 1,
) -> tuple[bytes, dict[str, object]]:
    before = path.lstat()
    if (
        path.is_symlink()
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != expected_nlink
    ):
        fail(f"{label} regular-file/link identity differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ) or len(payload) != before.st_size:
        fail(f"{label} changed while read: {path}")
    digest = sha256(payload)
    if len(payload) != expected_bytes or digest != expected_sha256:
        fail(f"{label} identity differs: {path}")
    return payload, {
        "bytes": len(payload),
        "nlink": after.st_nlink,
        "path": str(path),
        "sha256": digest,
    }


def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    fail(f"non-finite JSON constant: {value}")


def strict_json(payload: bytes, *, label: str) -> dict[str, Any]:
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=reject_duplicates,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LaunchError(f"{label} is not strict ASCII JSON") from exc
    if type(value) is not dict or canonical(value) != payload:
        fail(f"{label} is not a canonical JSON object")
    return value


def strict_pinned_json_document(payload: bytes, *, label: str) -> dict[str, Any]:
    """Parse a byte-pinned preserved document without inventing canonical order."""
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=reject_duplicates,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LaunchError(f"{label} is not strict ASCII JSON") from exc
    if type(value) is not dict:
        fail(f"{label} object topology differs")
    return value


def validate_launch_intent(
    payload: bytes,
    *,
    identities: dict[str, dict[str, object]],
    created_utc: str,
) -> dict[str, Any]:
    value = strict_json(payload, label="Run003 Q launch intent")
    if (
        set(value)
        != {
            "connection_process_budget",
            "connection_processes_started_at_claim",
            "created_utc",
            "endpoint",
            "frozen_input_identities",
            "remote_command",
            "retry_authorized",
            "schema",
            "status",
            "version",
        }
        or value.get("schema") != "waferqeq.m4-run003-q-launch-intent.v2"
        or type(value.get("version")) is not int
        or value.get("version") != 2
        or value.get("status") != "one-connection-launch-intent-claimed"
        or type(value.get("connection_process_budget")) is not int
        or value.get("connection_process_budget") != 1
        or type(value.get("connection_processes_started_at_claim")) is not int
        or value.get("connection_processes_started_at_claim") != 0
        or value.get("retry_authorized") is not False
        or value.get("endpoint") != "ubuntu@13.60.31.131"
        or value.get("remote_command") != REMOTE_COMMAND
        or value.get("created_utc") != created_utc
        or value.get("frozen_input_identities") != identities
    ):
        fail("Run003 Q launch-intent topology or frozen values differ")
    return value


def verify_driver_embedding(driver: bytes, package: bytes) -> None:
    begin = b"base64 -d >\"${PACKAGE}\" <<'RUN003_Q_PACKAGE_BASE64'\n"
    end = b"\nRUN003_Q_PACKAGE_BASE64\n"
    if driver.count(begin) != 1 or driver.count(end) != 1:
        fail("driver package-frame cardinality differs")
    encoded = driver.split(begin, 1)[1].split(end, 1)[0]
    if any(character in encoded for character in (b"\r", b" ", b"\t")):
        fail("driver package base64 contains forbidden whitespace")
    lines = encoded.split(b"\n")
    if not lines or any(len(line) != 76 for line in lines[:-1]) or not (1 <= len(lines[-1]) <= 76):
        fail("driver package base64 wrapping differs")
    try:
        recovered = base64.b64decode(b"".join(lines), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise LaunchError("driver package base64 is invalid") from exc
    if recovered != package:
        fail("driver does not contain the exact sealed package")
    required_counts = {
        b"[[ ! -e \"${RUN003_CLAIM}\" && ! -L \"${RUN003_CLAIM}\" ]]": 2,
        b"[[ ! -e \"${CONTROL}\" && ! -L \"${CONTROL}\" ]]": 1,
        b"[[ ! -e \"${NAMESPACE}\" && ! -L \"${NAMESPACE}\" ]]": 1,
        b"# This mkdir is deliberately the first remote filesystem write.": 1,
        b"export TMPDIR=\"${NAMESPACE}\"": 1,
        b"PATH=/usr/bin:/bin TMPDIR=\"${NAMESPACE}\"": 1,
        b"exec /usr/bin/env -i HOME=/home/ubuntu": 1,
    }
    if any(driver.count(fragment) != count for fragment, count in required_counts.items()):
        fail("driver fixed pre-write or terminal-exec contract differs")


def ssh_argv() -> list[str]:
    known_hosts_ssh = str(KNOWN_HOSTS).replace("\\", "/")
    return [
        str(SSH),
        "-F", "NUL", "-4", "-T", "-i", str(PEM),
        "-o", "IdentitiesOnly=yes",
        "-o", "IdentityAgent=none",
        "-o", "BatchMode=yes",
        "-o", "PasswordAuthentication=no",
        "-o", "KbdInteractiveAuthentication=no",
        "-o", "PreferredAuthentications=publickey",
        "-o", "NumberOfPasswordPrompts=0",
        "-o", "ConnectionAttempts=1",
        "-o", "ConnectTimeout=15",
        "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=6",
        "-o", "TCPKeepAlive=yes",
        "-o", f'UserKnownHostsFile="{known_hosts_ssh}"',
        "-o", "GlobalKnownHostsFile=NUL",
        "-o", "StrictHostKeyChecking=yes",
        "-o", "HostKeyAlgorithms=ssh-ed25519",
        "-o", "HostKeyAlias=13.60.31.131",
        "-o", "CheckHostIP=yes",
        "-o", "CanonicalizeHostname=no",
        "-o", "UpdateHostKeys=no",
        "-o", "VerifyHostKeyDNS=no",
        "-o", "ProxyCommand=none",
        "-o", "ProxyJump=none",
        "-o", "ProxyUseFdpass=no",
        "-o", "ControlMaster=no",
        "-o", "ControlPath=none",
        "-o", "ControlPersist=no",
        "-o", "Compression=no",
        "-o", "ClearAllForwardings=yes",
        "-o", "ExitOnForwardFailure=yes",
        "-o", "GatewayPorts=no",
        "-o", "ForwardAgent=no",
        "-o", "ForwardX11=no",
        "-o", "ForwardX11Trusted=no",
        "-o", "Tunnel=no",
        "-o", "PermitLocalCommand=no",
        "-o", "KnownHostsCommand=none",
        "-o", "EscapeChar=none",
        "-o", "RequestTTY=no",
        "-o", "LogLevel=ERROR",
        "ubuntu@13.60.31.131",
        REMOTE_COMMAND,
    ]


def audit() -> tuple[bytes, dict[str, dict[str, object]], list[str]]:
    now = dt.datetime.now(dt.timezone.utc)
    if now.date().isoformat() != "2026-09-03":
        fail("local UTC is outside the frozen qualification date")
    driver, driver_identity = stable(
        DRIVER, label="materialized driver", expected_bytes=DRIVER_BYTES, expected_sha256=DRIVER_SHA256
    )
    package, package_identity = stable(
        PACKAGE, label="sealed qualification package", expected_bytes=PACKAGE_BYTES, expected_sha256=PACKAGE_SHA256
    )
    known_hosts, known_hosts_identity = stable(
        KNOWN_HOSTS, label="known-hosts", expected_bytes=KNOWN_HOSTS_BYTES, expected_sha256=KNOWN_HOSTS_SHA256
    )
    prior_capture, prior_capture_identity = stable(
        PRIOR_CAPTURE, label="preserved attempt-v1 launch capture",
        expected_bytes=PRIOR_CAPTURE_BYTES, expected_sha256=PRIOR_CAPTURE_SHA256,
    )
    prior_v2_capture, prior_v2_capture_identity = stable(
        PRIOR_V2_CAPTURE, label="preserved attempt-v2r1 launch capture",
        expected_bytes=PRIOR_V2_CAPTURE_BYTES, expected_sha256=PRIOR_V2_CAPTURE_SHA256,
    )
    prior_v2_intent, prior_v2_intent_identity = stable(
        PRIOR_V2_INTENT, label="preserved attempt-v2r1 launch intent",
        expected_bytes=PRIOR_V2_INTENT_BYTES, expected_sha256=PRIOR_V2_INTENT_SHA256,
    )
    prior_v2_diagnostic, prior_v2_diagnostic_identity = stable(
        PRIOR_V2_DIAGNOSTIC, label="preserved attempt-v2r1 diagnostic capture",
        expected_bytes=PRIOR_V2_DIAGNOSTIC_BYTES,
        expected_sha256=PRIOR_V2_DIAGNOSTIC_SHA256,
    )
    _pem, pem_identity = stable(
        PEM, label="SSH private key", expected_bytes=PEM_BYTES, expected_sha256=PEM_SHA256
    )
    _ssh, ssh_identity = stable(
        SSH, label="OpenSSH executable", expected_bytes=SSH_BYTES,
        expected_sha256=SSH_SHA256, expected_nlink=2,
    )
    if known_hosts != KNOWN_HOSTS_LINE:
        fail("known-hosts content differs")
    prior = strict_json(prior_capture, label="preserved attempt-v1 launch capture")
    if (
        prior.get("connection_processes_started") != 1
        or prior.get("retry_performed") is not False
        or prior.get("exit_code") != 2
        or prior.get("status") != "ssh-completed-failure"
        or prior.get("timed_out") is not False
    ):
        fail("preserved attempt-v1 captured transport facts differ")
    prior_v2 = strict_json(prior_v2_capture, label="preserved attempt-v2r1 launch capture")
    if (
        prior_v2.get("connection_processes_started") != 1
        or prior_v2.get("retry_performed") is not False
        or prior_v2.get("exit_code") != 2
        or prior_v2.get("status") != "ssh-completed-failure"
        or prior_v2.get("timed_out") is not False
        or prior_v2.get("stdout", {}).get("bytes") != 0
        or prior_v2.get("stderr", {}).get("sha256")
        != "77c09f421cdf5ab1963fe9cc108f91f41082361b4ebc4d7c59eb2b087beb34c1"
    ):
        fail("preserved attempt-v2r1 captured transport facts differ")
    prior_v2_intent_value = strict_json(
        prior_v2_intent, label="preserved attempt-v2r1 launch intent"
    )
    if (
        prior_v2_intent_value.get("connection_process_budget") != 1
        or prior_v2_intent_value.get("connection_processes_started_at_claim") != 0
        or prior_v2_intent_value.get("retry_authorized") is not False
        or prior_v2_intent_value.get("status") != "one-connection-launch-intent-claimed"
    ):
        fail("preserved attempt-v2r1 launch-intent facts differ")
    diagnostic = strict_pinned_json_document(
        prior_v2_diagnostic, label="preserved attempt-v2r1 diagnostic capture"
    )
    diagnostic_stdout = diagnostic.get("stdout")
    diagnostic_stderr = diagnostic.get("stderr")
    diagnostic_scope = diagnostic.get("remote_scope")
    if (
        type(diagnostic.get("version")) is not int
        or diagnostic.get("version") != 1
        or type(diagnostic.get("connection_processes_started")) is not int
        or diagnostic.get("connection_processes_started") != 1
        or type(diagnostic.get("connection_attempts")) is not int
        or diagnostic.get("connection_attempts") != 1
        or diagnostic.get("retry_performed") is not False
        or diagnostic.get("timed_out") is not False
        or type(diagnostic.get("exit_code")) is not int
        or diagnostic.get("exit_code") != 0
        or diagnostic.get("status") != "read-only-diagnostic-retrieval-failed"
        or type(diagnostic_stdout) is not dict
        or set(diagnostic_stdout) != {"base64", "bytes", "framing_valid", "sha256"}
        or diagnostic_stdout.get("framing_valid") is not False
        or type(diagnostic_stdout.get("bytes")) is not int
        or diagnostic_stdout.get("bytes") != 1_722
        or diagnostic_stdout.get("sha256")
        != "00672e4554db2e302e1bb43e78f38f887f625714c5230fac020239c437d67d2e"
        or type(diagnostic_stderr) is not dict
        or set(diagnostic_stderr) != {"base64", "bytes", "sha256"}
        or type(diagnostic_stderr.get("bytes")) is not int
        or diagnostic_stderr.get("bytes") != 0
        or diagnostic_stderr.get("sha256") != sha256(b"")
        or type(diagnostic_scope) is not dict
        or set(diagnostic_scope)
        != {
            "namespace",
            "wrapper_compiler_tests_simulator_runtime_science_authorized",
            "writes_authorized",
        }
        or diagnostic_scope.get("namespace")
        != "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2"
        or diagnostic_scope.get("writes_authorized") is not False
        or diagnostic_scope.get("wrapper_compiler_tests_simulator_runtime_science_authorized")
        is not False
    ):
        fail("preserved attempt-v2r1 diagnostic facts or framing-label defect differ")
    try:
        diagnostic_stdout_payload = base64.b64decode(
            diagnostic_stdout["base64"], validate=True
        )
        diagnostic_stderr_payload = base64.b64decode(
            diagnostic_stderr["base64"], validate=True
        )
    except (ValueError, binascii.Error) as exc:
        raise LaunchError("preserved diagnostic base64 is invalid") from exc
    if (
        len(diagnostic_stdout_payload) != diagnostic_stdout["bytes"]
        or sha256(diagnostic_stdout_payload) != diagnostic_stdout["sha256"]
        or b"\r" in diagnostic_stdout_payload
        or not diagnostic_stdout_payload.startswith(b"RUN003_V2R1_DIAG_BEGIN\n")
        or not diagnostic_stdout_payload.endswith(b"RUN003_V2R1_DIAG_END\n")
        or diagnostic_stdout_payload.count(b"RUN003_V2R1_DIAG_BEGIN\n") != 1
        or diagnostic_stdout_payload.count(b"RUN003_V2R1_DIAG_END\n") != 1
        or diagnostic_stderr_payload != b""
    ):
        fail("preserved diagnostic LF payload or embedded identity differs")
    if b"\r" in driver or not driver.endswith(b"\n"):
        fail("driver newline contract differs")
    verify_driver_embedding(driver, package)
    for output in (INTENT, CAPTURE, RETRIEVED_Q, RETRIEVED_RAW):
        if output.exists() or output.is_symlink():
            fail(f"refusing to overwrite output: {output}")
    argv = ssh_argv()
    if argv.count("ubuntu@13.60.31.131") != 1 or argv[-1] != REMOTE_COMMAND:
        fail("SSH endpoint or remote command differs")
    if argv.count("ConnectionAttempts=1") != 1:
        fail("SSH connection-attempt contract differs")
    for exact_option in (
        "-4", "ServerAliveInterval=30", "ServerAliveCountMax=6", "TCPKeepAlive=yes"
    ):
        if argv.count(exact_option) != 1:
            fail(f"SSH liveness/IPv4 option differs: {exact_option}")
    identities = {
        "driver": driver_identity,
        "known_hosts": known_hosts_identity,
        "package": package_identity,
        "pem": pem_identity,
        "prior_attempt_capture": prior_capture_identity,
        "prior_attempt_v2r1_capture": prior_v2_capture_identity,
        "prior_attempt_v2r1_diagnostic": prior_v2_diagnostic_identity,
        "prior_attempt_v2r1_intent": prior_v2_intent_identity,
        "ssh_executable": ssh_identity,
    }
    return driver, identities, argv


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def publish(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite: {path}")
    with path.open("xb") as output:
        view = memoryview(payload)
        while view:
            written = output.write(view)
            if written is None or written <= 0:
                fail(f"short write: {path}")
            view = view[written:]
        output.flush()
        os.fsync(output.fileno())


def transport_completed(stdout: bytes, exit_code: int, timed_out: bool) -> bool:
    return (
        not timed_out
        and exit_code == 0
        and stdout.count(TERMINAL_MARKER) == 1
        and stdout.endswith(TERMINAL_MARKER)
    )


def extract_frame(stdout: bytes, *, kind: str) -> bytes:
    if kind == "q":
        pattern = re.compile(
            rb"(?m)^RUN003_Q_PAYLOAD_BEGIN\nQ_BYTES=([1-9][0-9]*)\n"
            rb"Q_SHA256=([0-9a-f]{64})\nQ_BASE64=([A-Za-z0-9+/]+={0,2})\n"
            rb"RUN003_Q_PAYLOAD_END$"
        )
    else:
        pattern = re.compile(
            rb"(?m)^RUN003_Q_RAW_EVIDENCE_BEGIN\nRAW_BYTES=([1-9][0-9]*)\n"
            rb"RAW_SHA256=([0-9a-f]{64})\nRAW_BASE64=([A-Za-z0-9+/]+={0,2})\n"
            rb"RUN003_Q_RAW_EVIDENCE_END$"
        )
    matches = pattern.findall(stdout)
    if len(matches) != 1:
        fail(f"{kind} frame count differs: {len(matches)}")
    expected_bytes_raw, expected_sha_raw, encoded = matches[0]
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise LaunchError(f"{kind} frame base64 is invalid") from exc
    if len(payload) != int(expected_bytes_raw) or sha256(payload).encode("ascii") != expected_sha_raw:
        fail(f"{kind} frame identity differs")
    return payload


def validate_q(payload: bytes) -> dict[str, Any]:
    value = strict_json(payload, label="Run003 Q")
    source = value.get("source")
    expected_topology = {
        "authority", "claim_boundary", "host", "inputs", "observations",
        "qualification", "recorded_utc", "schema", "source", "status", "version",
    }
    if (
        set(value) != expected_topology
        or value.get("schema") != Q_SCHEMA
        or type(value.get("version")) is not int
        or value.get("version") != 1
        or value.get("status") != Q_STATUS
        or type(source) is not dict
        or source.get("governance_commit") != GOVERNANCE_COMMIT
    ):
        fail("Run003 Q header or custody differs")
    recorded = value.get("recorded_utc")
    if type(recorded) is not str or re.fullmatch(
        r"2026-09-03T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z", recorded
    ) is None:
        fail("Run003 Q UTC date differs")
    observations = value.get("observations")
    if (
        type(observations) is not dict
        or len(observations) != 9
        or set(observations) != Q_OBSERVATION_KEYS
        or any(item is not False for item in observations.values())
    ):
        fail("Run003 Q prohibited-execution observations differ")
    authority = value.get("authority")
    if (
        type(authority) is not dict
        or len(authority) != 16
        or set(authority) != Q_AUTHORITY_KEYS
        or any(item is not False for item in authority.values())
    ):
        fail("Run003 Q authority differs")
    return value


def validate_raw(payload: bytes, q_payload: bytes) -> dict[str, object]:
    try:
        archive = tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz")
    except (tarfile.TarError, OSError) as exc:
        raise LaunchError("raw evidence is not a readable gzip tar archive") from exc
    data: dict[str, bytes] = {}
    modes: dict[str, int] = {}
    with archive:
        members = archive.getmembers()
        member_names = [member.name for member in members]
        for member in members:
            path = PurePosixPath(member.name)
            if (
                not member.isreg()
                or path.is_absolute()
                or ".." in path.parts
                or path.as_posix() != member.name
                or member.name in data
                or member.uid != 0
                or member.gid != 0
                or member.mtime != 0
                or member.uname not in ("", None)
                or member.gname not in ("", None)
                or member.linkname != ""
                or bool(member.pax_headers)
                or member.devmajor != 0
                or member.devminor != 0
            ):
                fail(f"raw evidence tar member metadata differs: {member.name}")
            stream = archive.extractfile(member)
            if stream is None:
                fail(f"cannot read raw evidence member: {member.name}")
            content = stream.read()
            if len(content) != member.size:
                fail(f"raw evidence member size differs: {member.name}")
            data[member.name] = content
            modes[member.name] = member.mode
    manifest_name = f"{RAW_PREFIX}/evidence-manifest.json"
    if manifest_name not in data or modes.get(manifest_name) != 0o400:
        fail("raw evidence manifest is absent or has wrong mode")
    if member_names != [manifest_name, *sorted(name for name in member_names if name != manifest_name)]:
        fail("raw evidence tar member ordering differs")
    manifest_payload = data.pop(manifest_name)
    modes.pop(manifest_name)
    manifest = strict_json(manifest_payload, label="raw evidence manifest")
    if (
        set(manifest)
        != {"governance_commit", "members", "observations", "schema", "status", "version"}
        or manifest.get("schema") != RAW_SCHEMA
        or type(manifest.get("version")) is not int
        or manifest.get("version") != 1
        or manifest.get("status") != "complete-compiler-free-qualification-evidence"
        or manifest.get("governance_commit") != GOVERNANCE_COMMIT
    ):
        fail("raw evidence manifest header differs")
    raw_observations = manifest.get("observations")
    if (
        type(raw_observations) is not dict
        or len(raw_observations) != 9
        or set(raw_observations) != Q_OBSERVATION_KEYS
        or any(item is not False for item in raw_observations.values())
    ):
        fail("raw evidence prohibited-execution observations differ")
    records = manifest.get("members")
    if type(records) is not list:
        fail("raw evidence member ledger differs")
    paths: list[str] = []
    for record in records:
        if type(record) is not dict or set(record) != {"bytes", "mode", "path", "sha256"}:
            fail("raw evidence member record differs")
        path = record["path"]
        if (
            type(path) is not str
            or not path.startswith(f"{RAW_PREFIX}/")
            or type(record["bytes"]) is not int
            or record["bytes"] < 0
            or type(record["mode"]) is not str
            or re.fullmatch(r"0[0-7]{3}", record["mode"]) is None
            or type(record["sha256"]) is not str
            or re.fullmatch(r"[0-9a-f]{64}", record["sha256"]) is None
        ):
            fail("raw evidence member path differs")
        paths.append(path)
        content = data.get(path)
        if content is None or (
            record["bytes"] != len(content)
            or record["sha256"] != sha256(content)
            or record["mode"] != f"{modes[path]:04o}"
        ):
            fail(f"raw evidence member identity differs: {path}")
    if paths != sorted(paths) or len(paths) != len(set(paths)) or set(paths) != set(data):
        fail("raw evidence member inventory differs")
    relatives = {path.removeprefix(f"{RAW_PREFIX}/") for path in paths}
    if not RAW_REQUIRED_RELATIVES <= relatives:
        fail(
            "raw evidence required records are absent: "
            f"{sorted(RAW_REQUIRED_RELATIVES - relatives)}"
        )
    q_name = f"{RAW_PREFIX}/records/run003-preactivation-q.json"
    if data.get(q_name) != q_payload:
        fail("raw evidence does not bind the exact retrieved Q")
    return {
        "manifest_bytes": len(manifest_payload),
        "manifest_sha256": sha256(manifest_payload),
        "members": len(records) + 1,
    }


def inspect_terminal(stdout: bytes) -> tuple[bytes | None, bytes | None, dict[str, object]]:
    q_payload: bytes | None = None
    raw_payload: bytes | None = None
    errors: list[str] = []
    raw_summary: dict[str, object] | None = None
    try:
        q_payload = extract_frame(stdout, kind="q")
        validate_q(q_payload)
    except LaunchError as exc:
        errors.append(str(exc))
    try:
        raw_payload = extract_frame(stdout, kind="raw")
        if q_payload is None:
            errors.append("raw evidence cannot be cross-validated without valid Q")
        else:
            raw_summary = validate_raw(raw_payload, q_payload)
    except LaunchError as exc:
        errors.append(str(exc))
    result: dict[str, object] = {
        "errors": errors,
        "q": None if q_payload is None else {"bytes": len(q_payload), "sha256": sha256(q_payload)},
        "raw": None if raw_payload is None else {"bytes": len(raw_payload), "sha256": sha256(raw_payload)},
        "raw_manifest": raw_summary,
    }
    return q_payload, raw_payload, result


def validate_stdout_grammar(stdout: bytes, q_payload: bytes, raw_payload: bytes) -> None:
    q_sha = sha256(q_payload)
    raw_sha = sha256(raw_payload)
    expected = (
        b"RUN003_Q_PAYLOAD_BEGIN\n"
        + f"Q_BYTES={len(q_payload)}\nQ_SHA256={q_sha}\nQ_BASE64=".encode("ascii")
        + base64.b64encode(q_payload)
        + b"\nRUN003_Q_PAYLOAD_END\n"
        + b"RUN003_Q_RAW_EVIDENCE_BEGIN\n"
        + f"RAW_BYTES={len(raw_payload)}\nRAW_SHA256={raw_sha}\nRAW_BASE64=".encode("ascii")
        + base64.b64encode(raw_payload)
        + b"\nRUN003_Q_RAW_EVIDENCE_END\n"
        + (
            "RUN003_Q_QUALIFICATION_PASS "
            f"governance={GOVERNANCE_COMMIT} q={len(q_payload)}:{q_sha} "
            f"raw={len(raw_payload)}:{raw_sha} retry=false compiler=false simulator=false\n"
        ).encode("ascii")
        + TERMINAL_MARKER
    )
    if stdout != expected:
        fail("remote stdout differs from the exact qualification grammar")


def capture_payload(
    *, argv: list[str], identities: dict[str, dict[str, object]], driver: bytes,
    stdout: bytes, stderr: bytes, exit_code: int, started_utc: str, ended_utc: str,
    timed_out: bool, terminal: dict[str, object]
) -> bytes:
    complete = transport_completed(stdout, exit_code, timed_out)
    evidence_valid = complete and not terminal.get("errors") and stderr == b""
    return canonical(
        {
            "argv": argv,
            "connection_processes_started": 1,
            "ended_utc": ended_utc,
            "exit_code": exit_code,
            "input_identities": identities,
            "local_timeout_seconds": LOCAL_TIMEOUT_SECONDS,
            "remote_timeout_seconds": REMOTE_TIMEOUT_SECONDS,
            "retry_performed": False,
            "schema": "waferqeq.m4-run003-q-launch-capture.v1",
            "started_utc": started_utc,
            "status": "ssh-completed-success" if evidence_valid else ("local-timeout" if timed_out else "ssh-completed-failure"),
            "stderr": {"base64": base64.b64encode(stderr).decode("ascii"), "bytes": len(stderr), "sha256": sha256(stderr)},
            "stdin": {
                "bytes": len(driver),
                "remote_full_consumption_proven": complete,
                "sha256": sha256(driver),
                "submitted_via_single_communicate": True,
            },
            "stdout": {"base64": base64.b64encode(stdout).decode("ascii"), "bytes": len(stdout), "sha256": sha256(stdout)},
            "terminal_evidence": terminal,
            "timed_out": timed_out,
            "transport_scope": {
                "compiler_authorized": False,
                "physical_wse3_authorized": False,
                "run003_claim_authorized": False,
                "run003_results_root_authorized": False,
            },
            "version": 1,
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Launch"), default="Audit")
    args = parser.parse_args()
    driver, identities, argv = audit()
    if args.mode == "Audit":
        print(
            "RUN003_Q_LAUNCH_AUDIT_PASS "
            f"driver={len(driver)}:{sha256(driver)} package={PACKAGE_BYTES}:{PACKAGE_SHA256} "
            "endpoint=13.60.31.131 connection_processes=0 network_used=false retry=false"
        )
        return

    started_utc = utc_now()
    timed_out = False
    intent = canonical(
        {
            "connection_process_budget": 1,
            "connection_processes_started_at_claim": 0,
            "created_utc": started_utc,
            "endpoint": "ubuntu@13.60.31.131",
            "frozen_input_identities": identities,
            "remote_command": REMOTE_COMMAND,
            "retry_authorized": False,
            "schema": "waferqeq.m4-run003-q-launch-intent.v2",
            "status": "one-connection-launch-intent-claimed",
            "version": 2,
        }
    )
    validate_launch_intent(intent, identities=identities, created_utc=started_utc)
    publish(INTENT, intent)
    os.chmod(INTENT, stat.S_IREAD)
    process = subprocess.Popen(
        argv,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        stdout, stderr = process.communicate(input=driver, timeout=LOCAL_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        timed_out = True
        process.kill()
        stdout, stderr = process.communicate()
    ended_utc = utc_now()
    exit_code = process.returncode if process.returncode is not None else -999
    q_payload, raw_payload, terminal = inspect_terminal(stdout)
    if stderr:
        terminal["errors"].append("remote stderr is nonempty")
    if q_payload is not None and raw_payload is not None:
        try:
            validate_stdout_grammar(stdout, q_payload, raw_payload)
        except LaunchError as exc:
            terminal["errors"].append(str(exc))
    capture = capture_payload(
        argv=argv, identities=identities, driver=driver, stdout=stdout, stderr=stderr,
        exit_code=exit_code, started_utc=started_utc, ended_utc=ended_utc,
        timed_out=timed_out, terminal=terminal,
    )
    publish(CAPTURE, capture)
    if not transport_completed(stdout, exit_code, timed_out):
        fail("sole SSH operation did not reach the unique terminal EOF marker")
    if terminal["errors"]:
        fail(f"terminal qualification evidence validation failed: {terminal['errors']}")
    if q_payload is None or raw_payload is None:
        fail("terminal qualification evidence is absent")
    publish(RETRIEVED_Q, q_payload)
    publish(RETRIEVED_RAW, raw_payload)
    print(
        "RUN003_Q_LAUNCH_SUCCESS "
        f"capture={len(capture)}:{sha256(capture)} "
        f"q={len(q_payload)}:{sha256(q_payload)} raw={len(raw_payload)}:{sha256(raw_payload)} "
        "connection_processes=1 retry=false"
    )


if __name__ == "__main__":
    try:
        main()
    except LaunchError as exc:
        raise SystemExit(f"RUN003_Q_LAUNCHER_ERROR: {exc}") from exc
