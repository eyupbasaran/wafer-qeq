#!/usr/bin/env python3
"""Audit or launch the manually authorized Run002 transport attempt 002 once."""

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
import tarfile
import time
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
DRIVER = ROOT / "m4-run002-g16-science-attempt002-driver-v5.materialized.sh"
TEMPLATE = ROOT / "m4-run002-g16-science-attempt002-driver-v5.template.sh"
GENERATOR = ROOT / "build-m4-run002-g16-science-attempt002-local-v1.py"
TRANSPORT_HARNESS = ROOT / "m4-run002-g16-science-attempt002-transport-v1.local-harness.py"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
FAILURE_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
PEM = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
REPO = ROOT / "wafer-qeq-m4"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
Q7 = REPO / "provenance" / "qualifications" / "m4_sparse_multicast_run002_preactivation_v7.json"
RECEIPT = REPO / "provenance" / "protocol_freezes" / "m4_sparse_multicast_run002_activation_repair_v1.json"
SSH = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")

RAW_STDOUT = ROOT / "m4-run002-g16-science-attempt002-stdout-v1.bin"
RAW_STDERR = ROOT / "m4-run002-g16-science-attempt002-stderr-v1.bin"
CAPTURE = ROOT / "m4-run002-g16-science-attempt002-launch-capture-v1.json"
EVIDENCE = ROOT / "m4-run002-g16-science-attempt002-evidence-v1.tar.gz"

INPUTS = {
    DRIVER: (9_447_979, "85e162b7c4516e8a3692e8b327f56481a65291b98d5da84137f8dfb647586b4f", True),
    TEMPLATE: (45_427, "34d18c4783473ea4198511161e6d300871ce901afc8c4a7b89a35fac63864a9b", True),
    GENERATOR: (17_871, "3276aee1624e6210bf7cca81f5befb4d0503fc1f07ccc057400a53c8d17e2fed", True),
    TRANSPORT_HARNESS: (8_659, "e086eb0341a36e6f21361bae3461daca540f98202d9bee0804ff9e3b971bfc52", True),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57", True),
    KNOWN_HOSTS: (94, "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2", True),
    FAILURE_CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284", True),
    AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41", True),
    DATASET / "arrays.npz": (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83", False),
    DATASET / "manifest.json": (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b", False),
    DATASET / "source-evidence.npz": (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74", False),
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
EXPECTED_CAMPAIGN = "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v2/results/m4-v2-run-002"
EXPECTED_ENDPOINT = {
    "user": "ubuntu", "public_ipv4": "13.60.31.131",
    "private_ipv4": "172.31.47.234", "hostname": "ip-172-31-47-234",
}
EXPECTED_REPOSITORY = {
    "activation_commit": "0cd4f62da6f207b18277af65913c65fb2d396487",
    "tree": "ecd2e9deba04e11ef018538f6400523c2d374c5a",
    "qualification_commit": "a18a3485c14223382222d5ec99113ce6c3ba4ae4",
    "governance_commit": "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f",
}
EXPECTED_BUNDLE = {"bytes": 3_715_914, "sha256": "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"}
CLOSURE_ID = INPUTS[FAILURE_CLOSURE][:2]
AUTHORIZATION_ID = INPUTS[AUTHORIZATION][:2]


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_ATTEMPT002_LAUNCHER_ERROR: {message}")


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


def validate_authorization(payload: bytes) -> None:
    try:
        record = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"manual authorization JSON is invalid: {exc}")
    required = {
        "schema": "waferqeq.m4-run002-manual-transport-retry-authorization.v1",
        "version": 1, "status": "owner-manual-retry-authorized", "attempt": 2,
        "automatic_retry_authorized": False, "manual_retry_authorized": True,
        "scope_expansion_authorized": False, "physical_wse3_execution_authorized": False,
        "fresh_remote_namespace_required": True, "preserve_attempt001_unchanged": True,
        "prior_failure_closure_sha256": CLOSURE_ID[1], "connection_attempts_exactly": 1,
        "automatic_cleanup_authorized": False,
        "wrapper_commit": EXPECTED_REPOSITORY["activation_commit"],
        "wrapper_sha256": "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283",
        "dataset_files_exactly": 3,
        "authorized_scope": "one fresh dataset-complete transport attempt and one invocation of the unchanged G16 Run002 wrapper on the already authorized host",
        "prior_failure_closure": "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json",
        "reason": "attempt-001 omitted the frozen gitignored dataset and failed before claim, compile, materialization, simulator execution, or outcome access",
    }
    for key, value in required.items():
        if not isinstance(record, dict) or record.get(key) != value:
            fail(f"manual authorization field differs: {key}")
    source = record.get("source")
    if source != {
        "kind": "explicit-repository-owner-instruction-after-attempt-001-review",
        "user_message": "I authorize one manual attempt-002 after the pre-claim dataset packaging failure.",
    }:
        fail("manual authorization source differs")


def audit() -> tuple[bytes, dict[str, dict[str, object]], list[str]]:
    now = dt.datetime.now(dt.timezone.utc)
    if not (dt.datetime(2026, 9, 2, tzinfo=dt.timezone.utc) <= now < dt.datetime(2026, 9, 5, tzinfo=dt.timezone.utc)):
        fail("local UTC is outside the authorized September 2-4 window")
    identities: dict[str, dict[str, object]] = {}
    driver = b""
    authorization = b""
    for path in INPUTS:
        payload, identity = authenticate(path)
        identities[path.name] = identity
        if path == DRIVER:
            driver = payload
        elif path == AUTHORIZATION:
            authorization = payload
    validate_authorization(authorization)
    if stable_read(KNOWN_HOSTS) != KNOWN_HOSTS_LINE:
        fail("known-hosts content differs")
    ssh_meta = SSH.lstat()
    ssh_payload = stable_read(SSH)
    if not stat.S_ISREG(ssh_meta.st_mode) or (len(ssh_payload), sha256(ssh_payload)) != SSH_IDENTITY:
        fail("ssh.exe identity differs")
    if b"\r" in driver or not driver.endswith(b"\n"):
        fail("driver newline contract differs")
    if re.search(rb"__RUN002_[A-Z0-9_]+_PAYLOAD__", driver):
        fail("driver still contains an embedded-payload marker")
    if driver.count(b"readonly TAG='run002-a2-0cd4f62da6f2-science-v2'") != 1:
        fail("driver attempt namespace differs")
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
        output.flush()
        os.fsync(output.fileno())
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
    if stdout.count(b"RUN002_EVIDENCE_BEGIN\n") != 1 or stdout.count(b"RUN002_EVIDENCE_END\n") != 1:
        fail("terminal evidence delimiters are duplicated or malformed")
    expected_bytes_raw, expected_sha_raw, encoded = matches[0]
    try:
        payload = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        fail(f"terminal evidence base64 is invalid: {exc}")
    if len(payload) != int(expected_bytes_raw) or sha256(payload) != expected_sha_raw.decode("ascii"):
        fail("terminal evidence identity differs")
    return payload, unique_status(stdout, b"RUN002_WRAPPER_EXIT_STATUS"), unique_status(stdout, b"RUN002_TRANSPORT_POSTVALIDATION_STATUS")


def parse_json_member(members: dict[str, bytes], name: str) -> object:
    try:
        return json.loads(members[name])
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"evidence JSON is invalid ({name}): {exc}")


def validate_embedded_authority(members: dict[str, bytes]) -> None:
    names = {
        "transport/attempt001-failure-closure.json": CLOSURE_ID,
        "transport/manual-retry-authorization.json": AUTHORIZATION_ID,
    }
    for name, expected in names.items():
        if name not in members or (len(members[name]), sha256(members[name])) != expected:
            fail(f"embedded authority identity differs: {name}")
    closure = parse_json_member(members, "transport/attempt001-failure-closure.json")
    authorization = parse_json_member(members, "transport/manual-retry-authorization.json")
    if not isinstance(closure, dict) or closure.get("status") != "closed-preclaim-packaging-failure-no-scientific-result":
        fail("embedded failure closure status differs")
    attempt = closure.get("attempt")
    failure = closure.get("failure")
    if not isinstance(attempt, dict) or attempt.get("number") != 1 or attempt.get("wrapper_exit_code") != 2:
        fail("embedded failure closure attempt differs")
    if not isinstance(failure, dict) or failure.get("machine_global_run002_claim_observed") is not False or failure.get("compiler_executed") is not False or failure.get("fabric_simulator_executed") is not False:
        fail("embedded failure closure preclaim facts differ")
    validate_authorization(json.dumps(authorization, separators=(",", ":")).encode())


def parse_inventory(payload: bytes) -> dict[str, dict[str, object]]:
    records: dict[str, dict[str, object]] = {}
    previous = ""
    for number, line in enumerate(payload.splitlines(), 1):
        if not line:
            fail(f"blank campaign inventory line: {number}")
        try:
            item = json.loads(line)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            fail(f"campaign inventory line {number} is invalid: {exc}")
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            fail(f"campaign inventory line {number} shape differs")
        name = item["path"]
        path = PurePosixPath(name)
        if name.startswith("/") or ".." in path.parts or name in records or (previous and name <= previous):
            fail(f"campaign inventory path is unsafe, duplicate, or unsorted: {name}")
        if item.get("type") not in {"file", "directory"}:
            fail(f"campaign inventory type differs: {name}")
        records[name] = item
        previous = name
    return records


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
    required_base = {
        "transport/status.json", "transport/evidence-members.json",
        "transport/campaign-inventory.jsonl", "transport/wrapper-combined.log",
        "transport/wrapper-status.txt", "transport/attempt001-failure-closure.json",
        "transport/manual-retry-authorization.json",
    }
    missing_base = sorted(required_base.difference(members))
    if missing_base:
        fail(f"required terminal evidence member missing: {missing_base}")
    status = parse_json_member(members, "transport/status.json")
    manifest = parse_json_member(members, "transport/evidence-members.json")
    if not isinstance(status, dict) or status.get("schema") != "waferqeq.m4-run002-g16-terminal-evidence.v1" or status.get("version") != 1:
        fail("terminal evidence status schema differs")
    if status.get("wrapper_exit_status") != wrapper_status or status.get("transport_postvalidation_status") != transport_status:
        fail("terminal status disagrees with outer frame")
    exact_status = {
        "campaign_path": EXPECTED_CAMPAIGN, "retry_performed": False,
        "automatic_retry_performed": False, "one_connection": True,
        "connections_this_attempt": 1, "transport_attempt": 2,
        "prior_attempt_wrapper_exit_status": 2, "prior_attempt_preclaim": True,
    }
    for key, value in exact_status.items():
        if status.get(key) != value:
            fail(f"terminal status custody field differs: {key}")
    if status.get("endpoint") != EXPECTED_ENDPOINT or status.get("repository") != EXPECTED_REPOSITORY or status.get("bundle") != EXPECTED_BUNDLE:
        fail("terminal status endpoint/repository/bundle differs")
    preserved = status.get("preserved_qualification_state")
    if not isinstance(preserved, dict) or preserved.get("unchanged") is not True:
        fail("preserved qualification state is not marked unchanged")
    before = preserved.get("before_sha256")
    after = preserved.get("after_sha256")
    if not isinstance(before, str) or not re.fullmatch(r"[0-9a-f]{64}", before) or before != after:
        fail("preserved qualification state digest differs")
    validate_embedded_authority(members)
    if not isinstance(manifest, dict) or manifest.get("schema") != "waferqeq.m4-run002-curated-evidence-members.v1":
        fail("evidence member manifest schema differs")
    manifest_items = manifest.get("members")
    if not isinstance(manifest_items, list):
        fail("evidence member manifest list differs")
    expected_manifest: dict[str, tuple[object, object]] = {}
    manifest_order: list[str] = []
    for item in manifest_items:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            fail("evidence member manifest shape differs")
        name = item["path"]
        if name in expected_manifest:
            fail(f"duplicate evidence manifest path: {name}")
        expected_manifest[name] = (item.get("bytes"), item.get("sha256"))
        manifest_order.append(name)
    if manifest_order != sorted(manifest_order):
        fail("evidence member manifest is not sorted")
    if set(expected_manifest) != set(members).difference({"transport/evidence-members.json"}):
        fail("evidence manifest/archive member set differs")
    for name, expected in expected_manifest.items():
        if (len(members[name]), sha256(members[name])) != expected:
            fail(f"evidence member manifest mismatch: {name}")
    inventory = parse_inventory(members["transport/campaign-inventory.jsonl"])
    for name, data in members.items():
        if not name.startswith("campaign/"):
            continue
        rel = name.removeprefix("campaign/")
        item = inventory.get(rel)
        if item is None or item.get("type") != "file" or item.get("size_bytes") != len(data) or item.get("sha256") != sha256(data):
            fail(f"curated campaign member disagrees with inventory: {rel}")
    wrapper_status_text = members["transport/wrapper-status.txt"]
    for key, expected in ((b"wrapper_exit_status", wrapper_status), (b"wrapper_invocations", 1)):
        matches = re.findall(rb"(?m)^" + key + rb"=([0-9]+)$", wrapper_status_text)
        if len(matches) != 1 or int(matches[0]) != expected:
            fail(f"transport wrapper status field differs: {key.decode()}")
    success = wrapper_status == 0 and transport_status == 0
    if success:
        if status.get("campaign_namespace_preserved_remote") is not True or status.get("full_campaign_preserved_remote") is not True:
            fail("successful campaign preservation fields differ")
        tee_matches = re.findall(rb"(?m)^tee_exit_status=([0-9]+)$", wrapper_status_text)
        if len(tee_matches) != 1 or int(tee_matches[0]) != 0:
            fail("successful tee status differs")
        arm_roots = (
            "qualification/packed-exact", "qualification/packed-sparse",
            "retained/pair-a-packed-exact", "retained/pair-a-packed-sparse",
            "retained/pair-b-packed-sparse", "retained/pair-b-packed-exact",
        )
        required_success = {
            "campaign/ARTIFACTS.sha256", "campaign/result.json", "campaign/verification.json",
            "campaign/qualification/result.json", "campaign/qualification/verification.json",
            "campaign/records/m4-compiled-v2-audit.json", "campaign/records/host-record.json",
            "claim/activation-gate-initial.json", "claim/claim.txt", "claim/live-process-census.txt",
        }
        for arm in arm_roots:
            required_success.add(f"campaign/{arm}/capture.npz")
            required_success.add(f"campaign/{arm}/child.json")
        missing = sorted(required_success.difference(members))
        if missing:
            fail(f"successful evidence is incomplete: {missing}")
        try:
            artifacts_text = members["campaign/ARTIFACTS.sha256"].decode("utf-8")
        except UnicodeDecodeError as exc:
            fail(f"ARTIFACTS manifest is not UTF-8: {exc}")
        artifacts: dict[str, str] = {}
        for line in artifacts_text.splitlines():
            match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
            if match is None:
                fail("ARTIFACTS manifest line differs")
            digest, emitted_name = match.groups()
            if not emitted_name.startswith("./"):
                fail(f"ARTIFACTS path lacks the exact ./ prefix: {emitted_name}")
            name = emitted_name[2:]
            path = PurePosixPath(name)
            if not name or name.startswith("/") or ".." in path.parts or name in artifacts:
                fail(f"ARTIFACTS path is unsafe or duplicate: {emitted_name}")
            artifacts[name] = digest
        inventory_files = {name: item for name, item in inventory.items() if item.get("type") == "file" and name != "ARTIFACTS.sha256"}
        if set(artifacts) != set(inventory_files):
            fail("ARTIFACTS and campaign inventory file sets differ")
        for name, digest in artifacts.items():
            if inventory_files[name].get("sha256") != digest:
                fail(f"ARTIFACTS digest disagrees with inventory: {name}")
        terminal_line = (sha256(members["campaign/ARTIFACTS.sha256"]) + "  " + EXPECTED_CAMPAIGN + "/ARTIFACTS.sha256\n").encode()
        if not members["transport/wrapper-combined.log"].endswith(terminal_line):
            fail("successful wrapper log terminal anchor differs")
    return {"members": len(members), "status": status, "member_names": sorted(members), "inventory_entries": len(inventory)}


def capture_payload(*, argv: list[str], identities: dict[str, dict[str, object]], driver: bytes, stdout: bytes, stderr: bytes, exit_code: int | None, started_utc: str, ended_utc: str, elapsed_seconds: float, connection_processes_started: int = 1, communicate_called: bool = True, launcher_exception: str | None = None, process_still_running: bool = False) -> bytes:
    record = {
        "schema": "waferqeq.m4-run002-g16-science-attempt002-launch-capture.v1", "version": 1,
        "status": "launcher-exception" if launcher_exception else "ssh-process-completed",
        "transport_attempt": 2, "manual_retry_performed": True,
        "automatic_retry_performed": False, "retry_performed_within_attempt": False,
        "prior_attempt": {"number": 1, "wrapper_exit_status": 2, "preclaim": True, "failure_closure_sha256": CLOSURE_ID[1]},
        "manual_retry_authorization_sha256": AUTHORIZATION_ID[1],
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
            "RUN002_SCIENCE_ATTEMPT002_LAUNCH_AUDIT_PASS "
            f"driver={len(driver)}:{sha256(driver)} inputs={len(identities)} "
            f"ssh={SSH_IDENTITY[0]}:{SSH_IDENTITY[1]} endpoint=13.60.31.131 "
            "transport_attempt=2 manual_retry=true automatic_retry=false "
            "network_used=false process_started=false outputs_created=false"
        )
        return

    started_utc = utc_now()
    started = time.monotonic()
    stdout_handle = None
    stderr_handle = None
    process = None
    connection_processes_started = 0
    communicate_called = False
    launcher_exception = None
    try:
        stdout_handle = RAW_STDOUT.open("xb")
        stderr_handle = RAW_STDERR.open("xb")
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
                    handle.flush()
                    os.fsync(handle.fileno())
                except (OSError, ValueError) as flush_exc:
                    if launcher_exception is None:
                        launcher_exception = f"{type(flush_exc).__name__}: {flush_exc}"
                finally:
                    handle.close()
    elapsed = time.monotonic() - started
    ended_utc = utc_now()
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
        "RUN002_SCIENCE_ATTEMPT002_LAUNCH_FINISHED "
        f"ssh_exit={exit_code} wrapper_exit={wrapper_status} transport_status={transport_status} "
        f"elapsed_seconds={elapsed:.3f} stdout={len(stdout)}:{sha256(stdout)} "
        f"stderr={len(stderr)}:{sha256(stderr)} capture={len(capture)}:{sha256(capture)} "
        f"evidence={len(evidence)}:{sha256(evidence)} members={evidence_report['members']} "
        "transport_attempt=2 automatic_retry=false"
    )
    if not transport_completed(stdout):
        fail("remote completion marker is absent, duplicated, or non-terminal; framed evidence preserved")
    if exit_code != 0:
        fail(f"sole SSH process completed with exit code {exit_code}; evidence preserved")
    if wrapper_status != 0:
        fail(f"science wrapper failed with exit code {wrapper_status}; evidence preserved")
    if transport_status != 0:
        fail(f"post-run transport validation failed with status {transport_status}; evidence preserved")
    print("RUN002_SCIENCE_ATTEMPT002_LAUNCH_SUCCESS")


if __name__ == "__main__":
    main()
