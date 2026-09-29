#!/usr/bin/env python3
"""Audit or launch activated Run002 through exactly one pinned SSH process."""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
import time
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
DRIVER = ROOT / "m4-run002-g16-science-driver-v2.materialized.sh"
TEMPLATE = ROOT / "m4-run002-g16-science-driver-v1.template.sh"
GENERATOR = ROOT / "build-m4-run002-g16-science-transport-local-v1.py"
TRANSPORT_HARNESS = ROOT / "m4-run002-g16-science-transport-v1.local-harness.py"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
PEM = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
REPO = ROOT / "wafer-qeq-m4"
Q7 = REPO / "provenance" / "qualifications" / "m4_sparse_multicast_run002_preactivation_v7.json"
RECEIPT = REPO / "provenance" / "protocol_freezes" / "m4_sparse_multicast_run002_activation_repair_v1.json"
SSH = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")

RAW_STDOUT = ROOT / "m4-run002-g16-science-stdout-v1.bin"
RAW_STDERR = ROOT / "m4-run002-g16-science-stderr-v1.bin"
CAPTURE = ROOT / "m4-run002-g16-science-launch-capture-v1.json"
EVIDENCE = ROOT / "m4-run002-g16-science-evidence-v1.tar.gz"

INPUTS = {
    DRIVER: (5_056_318, "43d99d2013a5232072d49031f11fe6b58ebbf1aef787b9e678b0445babba83e2", True),
    TEMPLATE: (36_603, "d721fa44b45e8182e5b0ce9a5df784115b2c3ce5579cf05f43999fb64cd87c1c", True),
    GENERATOR: (3_681, "1832e4dfcd40aea40bf889312d314abeed082db177d99a8d584c3d95f110bcc5", True),
    TRANSPORT_HARNESS: (9_764, "6c949cecd25143cdc4dc5a41ea35535c60d8efde98ed77bddcba722e27b4147a", True),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57", True),
    KNOWN_HOSTS: (94, "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2", True),
    PEM: (1_674, "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3", False),
    Q7: (31_640, "ded182fff426f03cbd32cb2a0dffcb0b4c75c452f8955450be062e3834dd124c", False),
    RECEIPT: (10_035, "1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106", False),
}
SSH_IDENTITY = (1_255_424, "6250fd52163fe99a0dc49403ed1b4bbef9b764bdb7bada017a93d057d9376a42")
KNOWN_HOSTS_LINE = (
    b"13.60.31.131 ssh-ed25519 "
    b"AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5\n"
)
REMOTE_COMMAND = (
    "/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu "
    "PATH=/usr/bin:/bin /usr/bin/bash --noprofile --norc -s"
)
TERMINAL_MARKER = b"RUN002_TRANSPORT_COMPLETE\n"
EXPECTED_CAMPAIGN = "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v1/results/m4-v2-run-002"


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_LAUNCHER_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def is_read_only(metadata: os.stat_result) -> bool:
    return bool(getattr(metadata, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_READONLY)


def stable_read(path: Path) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail(f"not a regular non-symlink: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    a = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    b = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if a != b:
        fail(f"file changed while read: {path}")
    return payload


def authenticate(path: Path) -> tuple[bytes, dict[str, object]]:
    expected_bytes, expected_sha, require_read_only = INPUTS[path]
    metadata = path.lstat()
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        fail(f"input is not a regular non-symlink: {path}")
    if metadata.st_nlink != 1:
        fail(f"input link count differs from one: {path}")
    if require_read_only and not is_read_only(metadata):
        fail(f"input is not read-only: {path}")
    payload = stable_read(path)
    observed = (len(payload), sha256(payload))
    if observed != (expected_bytes, expected_sha):
        fail(f"input identity differs: {path}")
    return payload, {
        "path": str(path), "bytes": observed[0], "sha256": observed[1],
        "read_only": is_read_only(path.lstat()), "nlink": path.lstat().st_nlink,
    }


def ssh_argv() -> list[str]:
    known_hosts = str(KNOWN_HOSTS).replace("\\", "/")
    return [
        str(SSH), "-F", "NUL", "-T", "-i", str(PEM),
        "-o", "IdentitiesOnly=yes", "-o", "IdentityAgent=none",
        "-o", "BatchMode=yes", "-o", "PasswordAuthentication=no",
        "-o", "KbdInteractiveAuthentication=no", "-o", "PreferredAuthentications=publickey",
        "-o", "NumberOfPasswordPrompts=0", "-o", "ConnectionAttempts=1",
        "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=6", "-o", "TCPKeepAlive=yes",
        "-o", f'UserKnownHostsFile="{known_hosts}"', "-o", "GlobalKnownHostsFile=NUL",
        "-o", "StrictHostKeyChecking=yes", "-o", "HostKeyAlgorithms=ssh-ed25519",
        "-o", "HostKeyAlias=13.60.31.131", "-o", "CheckHostIP=yes",
        "-o", "CanonicalizeHostname=no", "-o", "UpdateHostKeys=no",
        "-o", "VerifyHostKeyDNS=no", "-o", "ProxyCommand=none", "-o", "ProxyJump=none",
        "-o", "ProxyUseFdpass=no", "-o", "ControlMaster=no", "-o", "ControlPath=none",
        "-o", "ControlPersist=no", "-o", "ClearAllForwardings=yes",
        "-o", "ExitOnForwardFailure=yes", "-o", "GatewayPorts=no",
        "-o", "ForwardAgent=no", "-o", "ForwardX11=no", "-o", "ForwardX11Trusted=no",
        "-o", "Tunnel=no", "-o", "PermitLocalCommand=no", "-o", "KnownHostsCommand=none",
        "-o", "EscapeChar=none", "-o", "RequestTTY=no", "-o", "Compression=no",
        "-o", "LogLevel=ERROR", "ubuntu@13.60.31.131", REMOTE_COMMAND,
    ]


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def outputs_absent() -> None:
    for path in (RAW_STDOUT, RAW_STDERR, CAPTURE, EVIDENCE):
        if path.exists() or path.is_symlink():
            fail(f"output already exists: {path}")


def audit() -> tuple[bytes, dict[str, dict[str, object]], list[str]]:
    now = dt.datetime.now(dt.timezone.utc)
    if not (dt.datetime(2026, 9, 2, tzinfo=dt.timezone.utc) <= now < dt.datetime(2026, 9, 5, tzinfo=dt.timezone.utc)):
        fail("local UTC is outside the authorized September 2-4 window")
    identities: dict[str, dict[str, object]] = {}
    driver = b""
    for path in INPUTS:
        payload, identity = authenticate(path)
        identities[path.name] = identity
        if path == DRIVER:
            driver = payload
    if KNOWN_HOSTS.read_bytes() != KNOWN_HOSTS_LINE:
        fail("known-hosts content differs")
    ssh_meta = SSH.lstat(); ssh_payload = stable_read(SSH)
    if not stat.S_ISREG(ssh_meta.st_mode) or (len(ssh_payload), sha256(ssh_payload)) != SSH_IDENTITY:
        fail("ssh.exe identity differs")
    if b"\r" in driver or not driver.endswith(b"\n"):
        fail("driver newline contract differs")
    if driver.count(b"__RUN002_A2_BUNDLE_PAYLOAD__") != 0:
        fail("driver still contains the payload marker")
    outputs_absent()
    argv = ssh_argv()
    if argv.count("ubuntu@13.60.31.131") != 1 or argv[-1] != REMOTE_COMMAND:
        fail("SSH endpoint or remote command differs")
    if argv.count("ConnectionAttempts=1") != 1:
        fail("SSH one-attempt contract differs")
    return driver, identities, argv


def publish(path: Path, payload: bytes, *, read_only: bool = True) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite: {path}")
    with path.open("xb") as output:
        if output.write(payload) != len(payload):
            fail(f"short write: {path}")
        output.flush(); os.fsync(output.fileno())
    if read_only:
        os.chmod(path, stat.S_IREAD)


def transport_completed(stdout: bytes) -> bool:
    return stdout.count(TERMINAL_MARKER) == 1 and stdout.endswith(TERMINAL_MARKER)


def unique_status(stdout: bytes, name: bytes) -> int:
    matches = re.findall(rb"(?m)^" + re.escape(name) + rb"=([0-9]+)$", stdout)
    if len(matches) != 1:
        fail(f"{name.decode()} frame count differs: {len(matches)}")
    return int(matches[0])


def extract_evidence(stdout: bytes) -> tuple[bytes, int, int]:
    pattern = re.compile(
        rb"(?m)^RUN002_EVIDENCE_BEGIN\n"
        rb"EVIDENCE_BYTES=([1-9][0-9]*)\n"
        rb"EVIDENCE_SHA256=([0-9a-f]{64})\n"
        rb"EVIDENCE_BASE64=([A-Za-z0-9+/]+={0,2})\n"
        rb"RUN002_EVIDENCE_END$"
    )
    matches = pattern.findall(stdout)
    if len(matches) != 1:
        fail(f"terminal evidence frame count differs: {len(matches)}")
    expected_bytes_raw, expected_sha_raw, encoded = matches[0]
    try:
        payload = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        fail(f"terminal evidence base64 is invalid: {exc}")
    if len(payload) != int(expected_bytes_raw) or sha256(payload) != expected_sha_raw.decode("ascii"):
        fail("terminal evidence identity differs")
    return payload, unique_status(stdout, b"RUN002_WRAPPER_EXIT_STATUS"), unique_status(stdout, b"RUN002_TRANSPORT_POSTVALIDATION_STATUS")


def validate_evidence(payload: bytes, wrapper_status: int, transport_status: int) -> dict[str, object]:
    try:
        tar_bytes = gzip.decompress(payload)
    except (OSError, EOFError) as exc:
        fail(f"evidence gzip is invalid: {exc}")
    members: dict[str, bytes] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as archive:
            for member in archive.getmembers():
                path = PurePosixPath(member.name)
                if member.name.startswith("/") or ".." in path.parts or not member.isfile():
                    fail(f"unsafe evidence member: {member.name}")
                if member.name in members:
                    fail(f"duplicate evidence member: {member.name}")
                stream = archive.extractfile(member)
                if stream is None:
                    fail(f"unreadable evidence member: {member.name}")
                data = stream.read()
                if len(data) != member.size:
                    fail(f"short evidence member: {member.name}")
                members[member.name] = data
    except (tarfile.TarError, OSError) as exc:
        fail(f"evidence tar is invalid: {exc}")
    for required in ("transport/status.json", "transport/evidence-members.json", "transport/campaign-inventory.jsonl", "transport/wrapper-combined.log", "transport/wrapper-status.txt"):
        if required not in members:
            fail(f"required terminal evidence member missing: {required}")
    try:
        status = json.loads(members["transport/status.json"])
        manifest = json.loads(members["transport/evidence-members.json"])
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"terminal evidence JSON is invalid: {exc}")
    if status.get("schema") != "waferqeq.m4-run002-g16-terminal-evidence.v1":
        fail("terminal evidence status schema differs")
    if status.get("wrapper_exit_status") != wrapper_status or status.get("transport_postvalidation_status") != transport_status:
        fail("terminal status disagrees with outer frame")
    if status.get("campaign_path") != EXPECTED_CAMPAIGN or status.get("retry_performed") is not False or status.get("one_connection") is not True:
        fail("terminal status custody fields differ")
    if manifest.get("schema") != "waferqeq.m4-run002-curated-evidence-members.v1":
        fail("evidence member manifest schema differs")
    manifest_items = manifest.get("members")
    if not isinstance(manifest_items, list):
        fail("evidence member manifest list differs")
    expected_manifest = {}
    for item in manifest_items:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            fail("evidence member manifest shape differs")
        if item["path"] in expected_manifest:
            fail(f"duplicate evidence manifest path: {item['path']}")
        expected_manifest[item["path"]] = (item.get("bytes"), item.get("sha256"))
    if set(expected_manifest) != set(members).difference({"transport/evidence-members.json"}):
        fail("evidence manifest/archive member set differs")
    for name, expected in expected_manifest.items():
        if name not in members or (len(members[name]), sha256(members[name])) != expected:
            fail(f"evidence member manifest mismatch: {name}")
    if wrapper_status == 0 and transport_status == 0:
        required_success = {
            "campaign/ARTIFACTS.sha256", "campaign/result.json", "campaign/verification.json",
            "campaign/qualification/result.json", "campaign/qualification/verification.json",
            "campaign/qualification/packed-exact/capture.npz", "campaign/qualification/packed-sparse/capture.npz",
            "campaign/retained/pair-a-packed-exact/capture.npz", "campaign/retained/pair-a-packed-sparse/capture.npz",
            "campaign/retained/pair-b-packed-sparse/capture.npz", "campaign/retained/pair-b-packed-exact/capture.npz",
            "campaign/records/m4-compiled-v2-audit.json", "campaign/records/host-record.json",
        }
        missing = sorted(required_success.difference(members))
        if missing:
            fail(f"successful evidence is incomplete: {missing}")
        terminal_line = (sha256(members["campaign/ARTIFACTS.sha256"]) + "  " + EXPECTED_CAMPAIGN + "/ARTIFACTS.sha256\n").encode()
        if not members["transport/wrapper-combined.log"].endswith(terminal_line):
            fail("successful wrapper log terminal anchor differs")
    return {"members": len(members), "status": status, "member_names": sorted(members)}


def capture_payload(*, argv: list[str], identities: dict[str, dict[str, object]], driver: bytes, stdout: bytes, stderr: bytes, exit_code: int | None, started_utc: str, ended_utc: str, elapsed_seconds: float, connection_processes_started: int = 1, communicate_called: bool = True, launcher_exception: str | None = None, process_still_running: bool = False) -> bytes:
    record = {
        "schema": "waferqeq.m4-run002-g16-science-launch-capture.v1", "version": 1,
        "status": "launcher-exception" if launcher_exception else "ssh-process-completed",
        "connection_processes_started": connection_processes_started,
        "retry_performed": False, "argv": argv, "started_utc": started_utc,
        "ended_utc": ended_utc, "elapsed_seconds": elapsed_seconds,
        "stdin": {"bytes": len(driver), "sha256": sha256(driver), "submitted_via_communicate": communicate_called, "remote_full_consumption_proven": transport_completed(stdout)},
        "stdout": {"path": str(RAW_STDOUT), "exists": RAW_STDOUT.exists(), "bytes": len(stdout), "sha256": sha256(stdout)},
        "stderr": {"path": str(RAW_STDERR), "exists": RAW_STDERR.exists(), "bytes": len(stderr), "sha256": sha256(stderr)},
        "exit_code": exit_code, "launcher_exception": launcher_exception,
        "process_still_running_after_exception_wait": process_still_running,
        "input_identities": identities,
    }
    return (json.dumps(record, sort_keys=True, separators=(",", ":")) + "\n").encode()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Launch"), default="Audit")
    args = parser.parse_args()
    driver, identities, argv = audit()
    if args.mode == "Audit":
        print(
            "RUN002_SCIENCE_LAUNCH_AUDIT_PASS "
            f"driver={len(driver)}:{sha256(driver)} inputs={len(identities)} "
            f"ssh={SSH_IDENTITY[0]}:{SSH_IDENTITY[1]} endpoint=13.60.31.131 "
            "network_used=false process_started=false outputs_created=false"
        )
        return

    started_utc = utc_now(); started = time.monotonic()
    stdout_handle = None; stderr_handle = None; process = None
    connection_processes_started = 0; communicate_called = False; launcher_exception = None
    try:
        stdout_handle = RAW_STDOUT.open("xb"); stderr_handle = RAW_STDERR.open("xb")
        process = subprocess.Popen(
            argv, stdin=subprocess.PIPE, stdout=stdout_handle, stderr=stderr_handle,
            shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        connection_processes_started = 1
        communicate_called = True
        process.communicate(input=driver)
    except BaseException as exc:
        launcher_exception = f"{type(exc).__name__}: {exc}"
        if process is not None and process.poll() is None:
            if process.stdin is not None:
                try:
                    process.stdin.close()
                except (BrokenPipeError, OSError, ValueError):
                    pass
            try:
                process.wait()
            except BaseException as wait_exc:
                launcher_exception += f"; wait={type(wait_exc).__name__}: {wait_exc}"
    finally:
        for handle in (stdout_handle, stderr_handle):
            if handle is not None:
                try:
                    handle.flush(); os.fsync(handle.fileno())
                except (OSError, ValueError) as flush_exc:
                    if launcher_exception is None:
                        launcher_exception = f"{type(flush_exc).__name__}: {flush_exc}"
                finally:
                    handle.close()
    elapsed = time.monotonic() - started; ended_utc = utc_now()
    for path in (RAW_STDOUT, RAW_STDERR):
        if path.exists() and not path.is_symlink():
            os.chmod(path, stat.S_IREAD)
    stdout = stable_read(RAW_STDOUT) if RAW_STDOUT.exists() else b""
    stderr = stable_read(RAW_STDERR) if RAW_STDERR.exists() else b""
    exit_code = process.returncode if process is not None else None
    process_still_running = process is not None and process.poll() is None
    capture = capture_payload(
        argv=argv, identities=identities, driver=driver, stdout=stdout, stderr=stderr,
        exit_code=exit_code, started_utc=started_utc, ended_utc=ended_utc,
        elapsed_seconds=elapsed, connection_processes_started=connection_processes_started,
        communicate_called=communicate_called, launcher_exception=launcher_exception,
        process_still_running=process_still_running,
    )
    publish(CAPTURE, capture)
    if launcher_exception is not None:
        fail(f"launcher exception after {connection_processes_started} SSH process(es); capture preserved: {launcher_exception}")
    evidence, wrapper_status, transport_status = extract_evidence(stdout)
    publish(EVIDENCE, evidence)
    evidence_report = validate_evidence(evidence, wrapper_status, transport_status)
    print(
        "RUN002_SCIENCE_LAUNCH_FINISHED "
        f"ssh_exit={exit_code} wrapper_exit={wrapper_status} transport_status={transport_status} "
        f"elapsed_seconds={elapsed:.3f} stdout={len(stdout)}:{sha256(stdout)} "
        f"stderr={len(stderr)}:{sha256(stderr)} capture={len(capture)}:{sha256(capture)} "
        f"evidence={len(evidence)}:{sha256(evidence)} members={evidence_report['members']} retry=false"
    )
    if not transport_completed(stdout):
        fail("remote completion marker is absent, duplicated, or non-terminal; framed evidence preserved")
    if exit_code != 0:
        fail(f"sole SSH process completed with exit code {exit_code}; evidence preserved")
    if wrapper_status != 0:
        fail(f"science wrapper failed with exit code {wrapper_status}; evidence preserved")
    if transport_status != 0:
        fail(f"post-run transport validation failed with status {transport_status}; evidence preserved")
    print("RUN002_SCIENCE_LAUNCH_SUCCESS")


if __name__ == "__main__":
    main()
