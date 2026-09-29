#!/usr/bin/env python3
"""Audit or launch the explicitly authorized Run002 transport attempt 003 once."""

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
DRIVER = ROOT / "m4-run002-g16-science-attempt003-driver-v2.materialized.sh"
TEMPLATE = ROOT / "m4-run002-g16-science-attempt003-driver-v2.template.sh"
GENERATOR = ROOT / "build-m4-run002-g16-science-attempt003-local-v1.py"
TRANSPORT_HARNESS = ROOT / "m4-run002-g16-science-attempt003-transport-v1.local-harness.py"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
ATTEMPT001_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
ATTEMPT002_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
ATTEMPT002_CLOSURE = ROOT / "m4_run002_g16_science_attempt002_missing_gate_e_archive_failure_closure_v1.json"
ATTEMPT003_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt003_manual_retry_authorization_v1.json"
PEM = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
REPO = ROOT / "wafer-qeq-m4"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
GATE_E = REPO / "evidence" / "gate-e" / "campaign-v4" / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
Q7 = REPO / "provenance" / "qualifications" / "m4_sparse_multicast_run002_preactivation_v7.json"
RECEIPT = REPO / "provenance" / "protocol_freezes" / "m4_sparse_multicast_run002_activation_repair_v1.json"
WRAPPER = REPO / "experiments" / "006_cho105_sparse_wse" / "commands_m4_sparse_multicast_run002.sh"
GATE = REPO / "experiments" / "006_cho105_sparse_wse" / "m4_run002_activation_gate.py"
SSH = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")

RAW_STDOUT = ROOT / "m4-run002-g16-science-attempt003-stdout-v1.bin"
RAW_STDERR = ROOT / "m4-run002-g16-science-attempt003-stderr-v1.bin"
CAPTURE = ROOT / "m4-run002-g16-science-attempt003-launch-capture-v1.json"
EVIDENCE = ROOT / "m4-run002-g16-science-attempt003-evidence-v1.tar.gz"

INPUTS = {
    DRIVER: (50_109_501, "6dd0e050e99f96b3687a9083b69c1cd186ae35b1c6945fbdc9421ca016046ad9", True),
    TEMPLATE: (56_058, "904178ceb08a36a7bc76b2349d9c0b5c734d86142debdb28382877431c64da9c", True),
    GENERATOR: (29_916, "6d7a9852e0db50b3d9f7aad7545982ae47948bf70c297c2448b80461c3415bae", True),
    TRANSPORT_HARNESS: (16_994, "c918ad2ee5336af2c25e565b7f8949e1d2cd22bc556c4f63bddc5b2e630577c5", True),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57", True),
    KNOWN_HOSTS: (94, "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2", True),
    ATTEMPT001_CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284", True),
    ATTEMPT002_AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41", True),
    ATTEMPT002_CLOSURE: (5_287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32", True),
    ATTEMPT003_AUTHORIZATION: (4_965, "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804", True),
    DATASET / "arrays.npz": (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83", True),
    DATASET / "manifest.json": (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b", True),
    DATASET / "source-evidence.npz": (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74", True),
    GATE_E: (30_082_067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f", True),
    PEM: (1_674, "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3", False),
    Q7: (31_640, "ded182fff426f03cbd32cb2a0dffcb0b4c75c452f8955450be062e3834dd124c", False),
    RECEIPT: (10_035, "1b8add0aa570e02aa39a919b60687acc0d8eac86da700e83cc760ed3ffda3106", False),
    WRAPPER: (121_648, "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283", False),
    GATE: (128_557, "553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8", False),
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
EXPECTED_CAMPAIGN = "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v3/results/m4-v2-run-002"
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
A1_CLOSURE_ID = INPUTS[ATTEMPT001_CLOSURE][:2]
A2_AUTHORIZATION_ID = INPUTS[ATTEMPT002_AUTHORIZATION][:2]
A2_CLOSURE_ID = INPUTS[ATTEMPT002_CLOSURE][:2]
A3_AUTHORIZATION_ID = INPUTS[ATTEMPT003_AUTHORIZATION][:2]


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_ATTEMPT003_LAUNCHER_ERROR: {message}")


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
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        fail(f"input is not a single-link regular non-symlink: {path}")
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


def strict_json(payload: bytes, label: str) -> dict[str, object]:
    def hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate key: {key}")
            result[key] = value
        return result
    try:
        value = json.loads(payload, object_pairs_hook=hook)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        fail(f"{label} is not strict JSON: {exc}")
    if type(value) is not dict:
        fail(f"{label} is not an object")
    return value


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
    record = strict_json(payload, "attempt-003 authorization")
    exact_message = "I authorize exactly one manual attempt-003, with one SSH connection and no automatic or within-attempt retry, to package the exact frozen dataset and exact frozen Gate-E archive into a fresh remote namespace and invoke the unchanged G16 Run002 wrapper once on the already authorized host, after reviewing attempt-002’s pre-claim packaging failure."
    expected_keys = {
        "schema", "version", "status", "attempt", "authorized_utc", "authorized_utc_semantics",
        "source", "authorized_scope", "reason", "authorization_chain", "source_custody",
        "transport_payloads", "endpoint", "authorized_remote_namespace_tag", "connection_attempts_exactly",
        "wrapper_invocations_maximum", "invoke_once_if_remote_prelaunch_checks_pass",
        "automatic_retry_authorized", "retry_within_attempt_authorized", "subsequent_manual_retry_authorized",
        "manual_retry_authorized", "scope_expansion_authorized", "physical_wse3_execution_authorized",
        "fresh_remote_namespace_required", "preserve_attempt001_unchanged", "preserve_attempt002_unchanged",
        "attempt002_transport_authority_consumed_before_attempt", "attempt003_transport_authority_newly_authorized",
        "one_shot_science_campaign_unconsumed_before_attempt", "science_campaigns_maximum",
        "newly_authorized_science_campaigns", "automatic_cleanup_authorized",
        "new_owner_instruction_required_after_any_failure",
    }
    if set(record) != expected_keys:
        fail("attempt-003 authorization topology differs")
    if (
        record.get("schema") != "waferqeq.m4-run002-manual-transport-retry-authorization.v1"
        or record.get("version") != 1
        or type(record.get("version")) is not int
        or record.get("status") != "owner-manual-retry-authorized"
        or record.get("attempt") != 3
        or type(record.get("attempt")) is not int
    ):
        fail("attempt-003 authorization schema/attempt differs")
    if record.get("source") != {"kind": "explicit-repository-owner-instruction-after-attempt-002-review", "user_message": exact_message}:
        fail("attempt-003 authorization source differs")
    required = {
        "authorized_remote_namespace_tag": "run002-a2-0cd4f62da6f2-science-v3",
        "connection_attempts_exactly": 1,
        "wrapper_invocations_maximum": 1,
        "invoke_once_if_remote_prelaunch_checks_pass": True,
        "automatic_retry_authorized": False,
        "retry_within_attempt_authorized": False,
        "subsequent_manual_retry_authorized": False,
        "manual_retry_authorized": True,
        "scope_expansion_authorized": False,
        "physical_wse3_execution_authorized": False,
        "fresh_remote_namespace_required": True,
        "preserve_attempt001_unchanged": True,
        "preserve_attempt002_unchanged": True,
        "attempt002_transport_authority_consumed_before_attempt": True,
        "attempt003_transport_authority_newly_authorized": True,
        "one_shot_science_campaign_unconsumed_before_attempt": True,
        "science_campaigns_maximum": 1,
        "newly_authorized_science_campaigns": 0,
        "automatic_cleanup_authorized": False,
        "new_owner_instruction_required_after_any_failure": True,
    }
    for key, value in required.items():
        if record.get(key) != value or type(record.get(key)) is not type(value):
            fail(f"attempt-003 authorization field differs: {key}")
    if record.get("authorized_utc") != "2026-09-03T08:31:59Z" or record.get("authorized_utc_semantics") != "receipt-recorded immediately after the owner instruction; not an asserted signed message-send timestamp":
        fail("attempt-003 authorization timestamp differs")
    if record.get("authorized_scope") != "exactly one fresh dataset-and-gate-e-complete transport attempt using one SSH connection and exactly one invocation of the unchanged G16 Run002 wrapper on the already authorized host":
        fail("attempt-003 authorized scope differs")
    if record.get("reason") != "attempt-002 installed the frozen gitignored dataset successfully but omitted the frozen gitignored Gate-E governance archive and failed in the initial activation gate before claim, compile, materialization, simulator execution, or outcome access":
        fail("attempt-003 authorization reason differs")
    if record.get("source_custody") != {
        "activation_commit": EXPECTED_REPOSITORY["activation_commit"],
        "activation_tree": EXPECTED_REPOSITORY["tree"],
        "wrapper_bytes": INPUTS[WRAPPER][0], "wrapper_sha256": INPUTS[WRAPPER][1],
        "activation_gate_bytes": INPUTS[GATE][0], "activation_gate_sha256": INPUTS[GATE][1],
        "bundle_bytes": INPUTS[BUNDLE][0], "bundle_sha256": INPUTS[BUNDLE][1],
        "q7_bytes": INPUTS[Q7][0], "q7_sha256": INPUTS[Q7][1],
        "active_receipt_bytes": INPUTS[RECEIPT][0], "active_receipt_sha256": INPUTS[RECEIPT][1],
    }:
        fail("attempt-003 source custody differs")
    expected_dataset = [
        {"path": f"data/generated/lammps-reaxff-cho105-exact-v1/{name}", "bytes": INPUTS[DATASET / name][0], "sha256": INPUTS[DATASET / name][1]}
        for name in ("arrays.npz", "manifest.json", "source-evidence.npz")
    ]
    if record.get("transport_payloads") != {
        "dataset_files": expected_dataset,
        "gate_e_archive": {"path": "evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz", "bytes": INPUTS[GATE_E][0], "sha256": INPUTS[GATE_E][1]},
        "checkout_external_files_exactly": 4,
    }:
        fail("attempt-003 transport payload custody differs")
    if record.get("endpoint") != {
        **EXPECTED_ENDPOINT,
        "machine_id_bytes": 33,
        "machine_id_sha256": "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968",
    }:
        fail("attempt-003 endpoint custody differs")
    chain = record.get("authorization_chain")
    if chain != {
        "attempt001_failure_closure": {"path": ATTEMPT001_CLOSURE.name, "bytes": A1_CLOSURE_ID[0], "sha256": A1_CLOSURE_ID[1]},
        "attempt002_authorization": {"path": ATTEMPT002_AUTHORIZATION.name, "bytes": A2_AUTHORIZATION_ID[0], "sha256": A2_AUTHORIZATION_ID[1]},
        "attempt002_failure_closure": {"path": ATTEMPT002_CLOSURE.name, "bytes": A2_CLOSURE_ID[0], "sha256": A2_CLOSURE_ID[1]},
    }:
        fail("attempt-003 authorization chain differs")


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
        elif path == ATTEMPT003_AUTHORIZATION:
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
    if driver.count(b"readonly TAG='run002-a2-0cd4f62da6f2-science-v3'") != 1:
        fail("driver attempt namespace differs")
    if driver.count(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null') != 1:
        fail("driver wrapper invocation differs")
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


def parse_json_member(members: dict[str, bytes], name: str) -> dict[str, object]:
    if name not in members:
        fail(f"evidence member is missing: {name}")
    return strict_json(members[name], name)


def validate_embedded_authority(members: dict[str, bytes]) -> None:
    expected = {
        "transport/attempt001-failure-closure.json": A1_CLOSURE_ID,
        "transport/attempt002-manual-retry-authorization.json": A2_AUTHORIZATION_ID,
        "transport/attempt002-failure-closure.json": A2_CLOSURE_ID,
        "transport/manual-retry-authorization.json": A3_AUTHORIZATION_ID,
    }
    for name, identity in expected.items():
        if name not in members or (len(members[name]), sha256(members[name])) != identity:
            fail(f"embedded authority identity differs: {name}")
    a1 = parse_json_member(members, "transport/attempt001-failure-closure.json")
    a2_auth = parse_json_member(members, "transport/attempt002-manual-retry-authorization.json")
    a2 = parse_json_member(members, "transport/attempt002-failure-closure.json")
    a3_auth = parse_json_member(members, "transport/manual-retry-authorization.json")
    if a1.get("attempt", {}).get("number") != 1 or a1.get("status") != "closed-preclaim-packaging-failure-no-scientific-result":
        fail("embedded attempt-001 closure differs")
    if a2_auth.get("attempt") != 2 or a2_auth.get("automatic_retry_authorized") is not False:
        fail("embedded attempt-002 authorization differs")
    if a2.get("attempt", {}).get("number") != 2 or a2.get("failure", {}).get("class") != "transport-package-omitted-gitignored-gate-e-governance-archive":
        fail("embedded attempt-002 closure differs")
    validate_authorization(members["transport/manual-retry-authorization.json"])


def parse_inventory(payload: bytes) -> dict[str, dict[str, object]]:
    records: dict[str, dict[str, object]] = {}
    previous = ""
    for number, line in enumerate(payload.splitlines(), 1):
        if not line:
            fail(f"blank campaign inventory line: {number}")
        item = strict_json(line, f"campaign inventory line {number}")
        name = item.get("path")
        if not isinstance(name, str):
            fail(f"campaign inventory path differs: {number}")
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
                if member.name.startswith("/") or ".." in path.parts or not member.isfile() or member.name in members:
                    fail(f"unsafe/duplicate evidence member: {member.name}")
                stream = archive.extractfile(member)
                if stream is None:
                    fail(f"unreadable evidence member: {member.name}")
                data = stream.read()
                if len(data) != member.size:
                    fail(f"short evidence member: {member.name}")
                members[member.name] = data
    except (tarfile.TarError, OSError) as exc:
        fail(f"evidence tar is invalid: {exc}")
    required = {
        "transport/status.json", "transport/evidence-members.json", "transport/campaign-inventory.jsonl",
        "transport/wrapper-combined.log", "transport/wrapper-status.txt", "transport/gate-e-tar-audit.txt",
        "transport/attempt001-failure-closure.json", "transport/attempt002-manual-retry-authorization.json",
        "transport/attempt002-failure-closure.json", "transport/manual-retry-authorization.json",
    }
    missing = sorted(required.difference(members))
    if missing:
        fail(f"required terminal evidence member missing: {missing}")
    status = parse_json_member(members, "transport/status.json")
    manifest = parse_json_member(members, "transport/evidence-members.json")
    if status.get("schema") != "waferqeq.m4-run002-g16-terminal-evidence.v1" or status.get("version") != 1:
        fail("terminal evidence status schema differs")
    if status.get("wrapper_exit_status") != wrapper_status or status.get("transport_postvalidation_status") != transport_status:
        fail("terminal status disagrees with outer frame")
    exact_status = {
        "campaign_path": EXPECTED_CAMPAIGN,
        "one_connection": True,
        "connections_this_attempt": 1,
        "transport_attempt": 3,
        "manual_retry_performed": True,
        "prior_attempt_number": 2,
        "prior_attempt_wrapper_exit_status": 2,
        "prior_attempt_preclaim": True,
        "attempt001_preclaim": True,
        "attempt002_preclaim": True,
        "automatic_retry_performed": False,
        "retry_performed_within_attempt": False,
        "retry_performed": False,
    }
    for key, value in exact_status.items():
        if status.get(key) != value or type(status.get(key)) is not type(value):
            fail(f"terminal status custody field differs: {key}")
    if status.get("endpoint") != EXPECTED_ENDPOINT or status.get("repository") != EXPECTED_REPOSITORY or status.get("bundle") != EXPECTED_BUNDLE:
        fail("terminal status endpoint/repository/bundle differs")
    preserved = status.get("preserved_qualification_state")
    if not isinstance(preserved, dict) or preserved.get("unchanged") is not True:
        fail("preserved prior state is not marked unchanged")
    before = preserved.get("before_sha256")
    after = preserved.get("after_sha256")
    if not isinstance(before, str) or not re.fullmatch(r"[0-9a-f]{64}", before) or before != after:
        fail("preserved prior-state digest differs")
    validate_embedded_authority(members)
    if members["transport/gate-e-tar-audit.txt"] != b"gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365\n":
        fail("Gate-E remote tar audit differs")
    if manifest.get("schema") != "waferqeq.m4-run002-curated-evidence-members.v1" or not isinstance(manifest.get("members"), list):
        fail("evidence member manifest shape differs")
    manifest_items = manifest["members"]
    expected_manifest: dict[str, tuple[object, object]] = {}
    order: list[str] = []
    for item in manifest_items:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            fail("evidence member manifest item differs")
        name = item["path"]
        if name in expected_manifest:
            fail(f"duplicate evidence manifest path: {name}")
        expected_manifest[name] = (item.get("bytes"), item.get("sha256"))
        order.append(name)
    if order != sorted(order) or set(expected_manifest) != set(members).difference({"transport/evidence-members.json"}):
        fail("evidence manifest order/member set differs")
    for name, identity in expected_manifest.items():
        if (len(members[name]), sha256(members[name])) != identity:
            fail(f"evidence member manifest mismatch: {name}")
    inventory = parse_inventory(members["transport/campaign-inventory.jsonl"])
    for name, data in members.items():
        if name.startswith("campaign/"):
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
        required_success = {
            "campaign/ARTIFACTS.sha256", "campaign/result.json", "campaign/verification.json",
            "campaign/qualification/result.json", "campaign/qualification/verification.json",
            "campaign/records/m4-compiled-v2-audit.json", "campaign/records/host-record.json",
            "claim/activation-gate-initial.json", "claim/claim.txt", "claim/live-process-census.txt",
        }
        for arm in (
            "qualification/packed-exact", "qualification/packed-sparse",
            "retained/pair-a-packed-exact", "retained/pair-a-packed-sparse",
            "retained/pair-b-packed-sparse", "retained/pair-b-packed-exact",
        ):
            required_success.add(f"campaign/{arm}/capture.npz")
            required_success.add(f"campaign/{arm}/child.json")
        missing_success = sorted(required_success.difference(members))
        if missing_success:
            fail(f"successful evidence is incomplete: {missing_success}")
        artifacts_text = members["campaign/ARTIFACTS.sha256"].decode("utf-8")
        artifacts: dict[str, str] = {}
        for line in artifacts_text.splitlines():
            match = re.fullmatch(r"([0-9a-f]{64})  (.+)", line)
            if match is None:
                fail("ARTIFACTS manifest line differs")
            digest_text, emitted_name = match.groups()
            if not emitted_name.startswith("./"):
                fail("ARTIFACTS path lacks ./ prefix")
            name = emitted_name[2:]
            if not name or name.startswith("/") or ".." in PurePosixPath(name).parts or name in artifacts:
                fail(f"ARTIFACTS path is unsafe/duplicate: {name}")
            artifacts[name] = digest_text
        inventory_files = {name: item for name, item in inventory.items() if item.get("type") == "file" and name != "ARTIFACTS.sha256"}
        if set(artifacts) != set(inventory_files):
            fail("ARTIFACTS and campaign inventory file sets differ")
        for name, digest_text in artifacts.items():
            if inventory_files[name].get("sha256") != digest_text:
                fail(f"ARTIFACTS digest disagrees with inventory: {name}")
        terminal_line = (sha256(members["campaign/ARTIFACTS.sha256"]) + "  " + EXPECTED_CAMPAIGN + "/ARTIFACTS.sha256\n").encode()
        if not members["transport/wrapper-combined.log"].endswith(terminal_line):
            fail("successful wrapper log terminal anchor differs")
    return {"members": len(members), "status": status, "member_names": sorted(members), "inventory_entries": len(inventory)}


def capture_payload(*, argv: list[str], identities: dict[str, dict[str, object]], driver: bytes, stdout: bytes, stderr: bytes, exit_code: int | None, started_utc: str, ended_utc: str, elapsed_seconds: float, connection_processes_started: int = 1, communicate_called: bool = True, launcher_exception: str | None = None, process_still_running: bool = False) -> bytes:
    record = {
        "schema": "waferqeq.m4-run002-g16-science-attempt003-launch-capture.v1", "version": 1,
        "status": "launcher-exception" if launcher_exception else "ssh-process-completed",
        "transport_attempt": 3, "manual_retry_performed": True,
        "automatic_retry_performed": False, "retry_performed_within_attempt": False,
        "prior_attempt": {"number": 2, "wrapper_exit_status": 2, "preclaim": True, "failure_closure_sha256": A2_CLOSURE_ID[1]},
        "authorization_chain": {
            "attempt001_failure_closure_sha256": A1_CLOSURE_ID[1],
            "attempt002_authorization_sha256": A2_AUTHORIZATION_ID[1],
            "attempt002_failure_closure_sha256": A2_CLOSURE_ID[1],
            "attempt003_authorization_sha256": A3_AUTHORIZATION_ID[1],
        },
        "connection_processes_started": connection_processes_started,
        "attempt003_transport_authority_consumed": connection_processes_started == 1,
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
            "RUN002_SCIENCE_ATTEMPT003_LAUNCH_AUDIT_PASS "
            f"driver={len(driver)}:{sha256(driver)} inputs={len(identities)} "
            f"ssh={SSH_IDENTITY[0]}:{SSH_IDENTITY[1]} endpoint=13.60.31.131 "
            "transport_attempt=3 manual_retry=true automatic_retry=false within_attempt_retry=false "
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
        "RUN002_SCIENCE_ATTEMPT003_LAUNCH_FINISHED "
        f"ssh_exit={exit_code} wrapper_exit={wrapper_status} transport_status={transport_status} "
        f"elapsed_seconds={elapsed:.3f} stdout={len(stdout)}:{sha256(stdout)} "
        f"stderr={len(stderr)}:{sha256(stderr)} capture={len(capture)}:{sha256(capture)} "
        f"evidence={len(evidence)}:{sha256(evidence)} members={evidence_report['members']} "
        "transport_attempt=3 automatic_retry=false within_attempt_retry=false"
    )
    if not transport_completed(stdout):
        fail("remote completion marker is absent, duplicated, or non-terminal; captured output preserved")
    if exit_code != 0:
        fail(f"sole SSH process completed with exit code {exit_code}; evidence preserved")
    if wrapper_status != 0:
        fail(f"science wrapper failed with exit code {wrapper_status}; evidence preserved")
    if transport_status != 0:
        fail(f"post-run transport validation failed with status {transport_status}; evidence preserved")
    print("RUN002_SCIENCE_ATTEMPT003_LAUNCH_SUCCESS")


if __name__ == "__main__":
    main()
