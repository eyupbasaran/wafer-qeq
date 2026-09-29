#!/usr/bin/env python3
"""Audit or launch the sealed Attempt012 driver through exactly one SSH process."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DRIVER = ROOT / "q7-attempt012-g14-one-connection-driver-v1.materialized-v2.sh"
TEMPLATE = ROOT / "q7-attempt012-g14-one-connection-driver-v1.template.sh"
TRANSPORT_GENERATOR = ROOT / "build-q7-attempt012-g14-concise-transport-local-v1.py"
TRANSPORT_HARNESS = ROOT / "q7-attempt012-g14-transport-v1.local-harness.py"
TAR = ROOT / "wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-012-v2.tar"
QUALIFIER = ROOT / "m4-run002-q7-qualify-dcddfd803a2a-attempt-012-v2.sh"
BUILDER = ROOT / "m4-run002-q7-build-dcddfd803a2a-v8.py"
PACKAGE_BUILDER = ROOT / "q7-attempt012-build-package-v2.py"
CORE_GENERATOR = ROOT / "build-q7-attempt012-g14-core-local-v1.py"
VALIDATOR = ROOT / "attempt012-independent-package-validator-v1.py"
BUNDLE = ROOT / "wafer-qeq-m4-g14-dcddfd803a2a.bundle"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
FAILURE_CAPTURE = ROOT / "q7-attempt011-g14-launch-failure-capture-v1.json"
PEM = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
SSH = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")
CAPTURE = ROOT / "q7-attempt012-g14-launch-capture-v1.json"
RETRIEVED = ROOT / (
    "m4_sparse_multicast_run002_preactivation_v7."
    "attempt-012.g14-retrieved-v1.json"
)

INPUTS = {
    DRIVER: (
        5_869_842,
        "9e9762be76e6db6b27faed272f930e279ae3967665454d197c4c7975d0df0f98",
        True,
    ),
    TEMPLATE: (
        18_524,
        "a3d33b1d2d381c876fae69371748fe1ee16c825ab1671a2c0b60dcdd2bce26e5",
        True,
    ),
    TRANSPORT_GENERATOR: (
        6_339,
        "537c7446eceaf7b45afb57d93b2bbf41733587dbc396924481b6df094ee73e8d",
        True,
    ),
    TRANSPORT_HARNESS: (
        9_288,
        "8873586a2a9649e30eaaa511038a158b89b4ca6ed57ed0da2af38c9c201fd892",
        True,
    ),
    TAR: (
        4_331_520,
        "ccbb556eaa9b3ec4ab42057fd76aa4a05356d7285d9638202ac39f9596b0e6ad",
        True,
    ),
    QUALIFIER: (
        205_826,
        "9754720086e8ddd0ee203b325d9c5073585a18c94e045ced5c3ff6cc0b980246",
        True,
    ),
    BUILDER: (
        117_525,
        "5868c21f3372512cd8704e1df3e6809dc24b18ae5e31ead120b83d7b5f1e6c3d",
        True,
    ),
    PACKAGE_BUILDER: (
        19_611,
        "6976f3f5a9f6e9feee11d6bcb0ad126b516862c2b6ef0b68a88cc9994436a2d7",
        True,
    ),
    CORE_GENERATOR: (
        10_930,
        "ad07565652b2c9810344edf2f121c1c730f884ac3c65ff304a21a59c918776f8",
        True,
    ),
    VALIDATOR: (
        30_010,
        "8af9e7fa788353bddf4abaf9f1c252ec2503a1fc19da2fb8cf2ce146fd8977a1",
        True,
    ),
    BUNDLE: (
        3_698_059,
        "8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3",
        True,
    ),
    KNOWN_HOSTS: (
        94,
        "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2",
        True,
    ),
    FAILURE_CAPTURE: (
        34_557,
        "a42cea20e4580de17e88528f29ecb7b06c574807e212935a917e34705a8b1a75",
        True,
    ),
    PEM: (
        1_674,
        "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3",
        False,
    ),
}
SSH_IDENTITY = (
    1_255_424,
    "6250fd52163fe99a0dc49403ed1b4bbef9b764bdb7bada017a93d057d9376a42",
)
KNOWN_HOSTS_LINE = (
    b"13.60.31.131 ssh-ed25519 "
    b"AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5\n"
)
REMOTE_COMMAND = (
    "/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu "
    "PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s"
)
TERMINAL_MARKER = b"ATTEMPT012_QUALIFICATION_COMPLETE\n"


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT012_LAUNCHER_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def transport_completed(stdout: bytes, exit_code: int) -> bool:
    return (
        exit_code == 0
        and stdout.count(TERMINAL_MARKER) == 1
        and stdout.endswith(TERMINAL_MARKER)
    )


def is_read_only(metadata: os.stat_result) -> bool:
    attributes = getattr(metadata, "st_file_attributes", 0)
    return bool(attributes & stat.FILE_ATTRIBUTE_READONLY)


def authenticate(path: Path) -> tuple[bytes, dict[str, object]]:
    expected_bytes, expected_sha, require_read_only = INPUTS[path]
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail(f"input is not a regular non-symlink: {path}")
    if before.st_nlink != 1:
        fail(f"input link count differs from one: {path}")
    if require_read_only and not is_read_only(before):
        fail(f"input is not read-only: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    before_snapshot = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    )
    after_snapshot = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    )
    if before_snapshot != after_snapshot:
        fail(f"input changed while read: {path}")
    observed_sha = sha256(payload)
    if len(payload) != expected_bytes or observed_sha != expected_sha:
        fail(f"input identity differs: {path}")
    return payload, {
        "path": str(path),
        "bytes": len(payload),
        "sha256": observed_sha,
        "read_only": is_read_only(after),
        "nlink": after.st_nlink,
    }


def ssh_argv() -> list[str]:
    known_hosts_ssh = str(KNOWN_HOSTS).replace("\\", "/")
    return [
        str(SSH),
        "-F",
        "NUL",
        "-T",
        "-i",
        str(PEM),
        "-o",
        "IdentitiesOnly=yes",
        "-o",
        "IdentityAgent=none",
        "-o",
        "BatchMode=yes",
        "-o",
        "PasswordAuthentication=no",
        "-o",
        "KbdInteractiveAuthentication=no",
        "-o",
        "PreferredAuthentications=publickey",
        "-o",
        "NumberOfPasswordPrompts=0",
        "-o",
        "ConnectionAttempts=1",
        "-o",
        "ConnectTimeout=15",
        "-o",
        f'UserKnownHostsFile="{known_hosts_ssh}"',
        "-o",
        "GlobalKnownHostsFile=NUL",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "HostKeyAlgorithms=ssh-ed25519",
        "-o",
        "HostKeyAlias=13.60.31.131",
        "-o",
        "CheckHostIP=yes",
        "-o",
        "CanonicalizeHostname=no",
        "-o",
        "UpdateHostKeys=no",
        "-o",
        "VerifyHostKeyDNS=no",
        "-o",
        "ProxyCommand=none",
        "-o",
        "ProxyJump=none",
        "-o",
        "ProxyUseFdpass=no",
        "-o",
        "ControlMaster=no",
        "-o",
        "ControlPath=none",
        "-o",
        "ControlPersist=no",
        "-o",
        "ClearAllForwardings=yes",
        "-o",
        "ExitOnForwardFailure=yes",
        "-o",
        "GatewayPorts=no",
        "-o",
        "ForwardAgent=no",
        "-o",
        "ForwardX11=no",
        "-o",
        "ForwardX11Trusted=no",
        "-o",
        "Tunnel=no",
        "-o",
        "PermitLocalCommand=no",
        "-o",
        "KnownHostsCommand=none",
        "-o",
        "EscapeChar=none",
        "-o",
        "RequestTTY=no",
        "-o",
        "LogLevel=ERROR",
        "ubuntu@13.60.31.131",
        REMOTE_COMMAND,
    ]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


def audit() -> tuple[bytes, dict[str, dict[str, object]], list[str]]:
    now = dt.datetime.now(dt.timezone.utc)
    if not (dt.datetime(2026, 9, 2, tzinfo=dt.timezone.utc) <= now < dt.datetime(2026, 9, 5, tzinfo=dt.timezone.utc)):
        fail("local UTC is outside the frozen September 2-4 window")
    identities: dict[str, dict[str, object]] = {}
    driver = b""
    for path in INPUTS:
        payload, identity = authenticate(path)
        identities[path.name] = identity
        if path == DRIVER:
            driver = payload
    if INPUTS[KNOWN_HOSTS][0] != len(KNOWN_HOSTS_LINE) or KNOWN_HOSTS.read_bytes() != KNOWN_HOSTS_LINE:
        fail("known-hosts line differs")
    ssh_metadata = SSH.lstat()
    ssh_payload = SSH.read_bytes()
    if (
        not stat.S_ISREG(ssh_metadata.st_mode)
        or len(ssh_payload) != SSH_IDENTITY[0]
        or sha256(ssh_payload) != SSH_IDENTITY[1]
    ):
        fail("ssh.exe identity differs")
    if b"\r" in driver or not driver.endswith(b"\n"):
        fail("driver newline contract differs")
    if CAPTURE.exists() or CAPTURE.is_symlink():
        fail(f"capture output already exists: {CAPTURE.name}")
    if RETRIEVED.exists() or RETRIEVED.is_symlink():
        fail(f"retrieved output already exists: {RETRIEVED.name}")
    argv = ssh_argv()
    if argv.count("ubuntu@13.60.31.131") != 1 or argv[-1] != REMOTE_COMMAND:
        fail("SSH endpoint or remote command differs")
    if argv.count("ConnectionAttempts=1") != 1:
        fail("SSH connection-attempt contract differs")
    return driver, identities, argv


def publish(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite: {path.name}")
    with path.open("xb") as output:
        if output.write(payload) != len(payload):
            fail(f"short write: {path.name}")
        output.flush()
        os.fsync(output.fileno())


def capture_payload(
    *,
    argv: list[str],
    identities: dict[str, dict[str, object]],
    driver: bytes,
    stdout: bytes,
    stderr: bytes,
    exit_code: int,
    started_utc: str,
    ended_utc: str,
    elapsed_seconds: float,
) -> bytes:
    record = {
        "schema": "waferqeq.q7-attempt012-g14-launch-capture.v1",
        "version": 1,
        "status": "ssh-completed-success" if exit_code == 0 else "ssh-completed-failure",
        "attempt": 12,
        "retry_performed": False,
        "connection_processes_started": 1,
        "argv": argv,
        "started_utc": started_utc,
        "ended_utc": ended_utc,
        "elapsed_seconds": elapsed_seconds,
        "stdin": {
            "bytes": len(driver),
            "sha256": sha256(driver),
            "submitted_via_communicate": True,
            "remote_full_consumption_proven": transport_completed(stdout, exit_code),
        },
        "stdout": {
            "bytes": len(stdout),
            "sha256": sha256(stdout),
            "base64": base64.b64encode(stdout).decode("ascii"),
        },
        "stderr": {
            "bytes": len(stderr),
            "sha256": sha256(stderr),
            "base64": base64.b64encode(stderr).decode("ascii"),
        },
        "exit_code": exit_code,
        "input_identities": identities,
    }
    return (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode(
        "utf-8"
    )


def extract_q7(stdout: bytes) -> bytes:
    pattern = re.compile(
        rb"(?m)^ATTEMPT012_Q7_PAYLOAD_BEGIN\n"
        rb"Q7_BYTES=([1-9][0-9]*)\n"
        rb"Q7_SHA256=([0-9a-f]{64})\n"
        rb"Q7_BASE64=([A-Za-z0-9+/]+={0,2})\n"
        rb"ATTEMPT012_Q7_PAYLOAD_END$"
    )
    matches = pattern.findall(stdout)
    if len(matches) != 1:
        fail(f"Q7 frame count differs: {len(matches)}")
    expected_bytes_raw, expected_sha_raw, encoded = matches[0]
    try:
        payload = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        fail(f"Q7 base64 is invalid: {exc}")
    expected_bytes = int(expected_bytes_raw)
    expected_sha = expected_sha_raw.decode("ascii")
    if len(payload) != expected_bytes or sha256(payload) != expected_sha:
        fail("Q7 frame identity differs")
    try:
        parsed = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"Q7 payload is not valid UTF-8 JSON: {exc}")
    if not isinstance(parsed, dict):
        fail("Q7 payload is not an object")
    if parsed.get("schema") != "waferqeq.m4-sparse-multicast-run002-preactivation-qualification":
        fail("Q7 schema differs")
    if parsed.get("version") != 7:
        fail("Q7 version differs")
    if parsed.get("status") != "compiler-free-run002-preactivation-passed":
        fail("Q7 status differs")
    if parsed.get("source", {}).get("governance_commit") != "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f":
        fail("Q7 governance commit differs")
    if parsed.get("qualification", {}).get("qualification_namespace") != {
        "attempt": 12,
        "series": "q7",
    }:
        fail("Q7 qualification namespace differs")
    recorded = parsed.get("recorded_date_utc")
    if not isinstance(recorded, str) or re.fullmatch(
        r"2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z",
        recorded,
    ) is None:
        fail("Q7 recorded UTC differs")
    return payload


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Launch"), default="Audit")
    args = parser.parse_args()
    driver, identities, argv = audit()
    if args.mode == "Audit":
        print(
            "ATTEMPT012_LAUNCH_AUDIT_PASS "
            f"driver={len(driver)}:{sha256(driver)} inputs={len(identities)} "
            f"ssh={SSH_IDENTITY[0]}:{SSH_IDENTITY[1]} endpoint=13.60.31.131 "
            "network_used=false process_started=false"
        )
        return

    started_utc = utc_now()
    started = time.monotonic()
    process = subprocess.Popen(
        argv,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    stdout, stderr = process.communicate(input=driver)
    elapsed = time.monotonic() - started
    ended_utc = utc_now()
    capture = capture_payload(
        argv=argv,
        identities=identities,
        driver=driver,
        stdout=stdout,
        stderr=stderr,
        exit_code=process.returncode,
        started_utc=started_utc,
        ended_utc=ended_utc,
        elapsed_seconds=elapsed,
    )
    publish(CAPTURE, capture)
    sys.stdout.buffer.write(stdout)
    sys.stdout.buffer.flush()
    sys.stderr.buffer.write(stderr)
    sys.stderr.buffer.flush()
    if process.returncode != 0:
        fail(f"sole SSH process failed with exit code {process.returncode}")
    if not transport_completed(stdout, process.returncode):
        fail("remote driver completion marker is absent, duplicated, or non-terminal")
    q7 = extract_q7(stdout)
    publish(RETRIEVED, q7)
    print(
        "ATTEMPT012_LAUNCH_SUCCESS "
        f"capture={CAPTURE.name}:{len(capture)}:{sha256(capture)} "
        f"q7={RETRIEVED.name}:{len(q7)}:{sha256(q7)} retry=false"
    )


if __name__ == "__main__":
    main()
