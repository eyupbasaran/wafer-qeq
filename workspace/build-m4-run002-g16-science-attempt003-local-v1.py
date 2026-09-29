#!/usr/bin/env python3
"""Build, but never launch, the fully packaged manual Run002 attempt 003."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import stat
import subprocess
import tarfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
SOURCE_TEMPLATE = ROOT / "m4-run002-g16-science-attempt002-driver-v5.template.sh"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
REPO = ROOT / "wafer-qeq-m4"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
GATE_E = REPO / "evidence" / "gate-e" / "campaign-v4" / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
ATTEMPT001_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
ATTEMPT002_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
ATTEMPT002_CLOSURE = ROOT / "m4_run002_g16_science_attempt002_missing_gate_e_archive_failure_closure_v1.json"
ATTEMPT003_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt003_manual_retry_authorization_v1.json"
OUTPUT_TEMPLATE = ROOT / "m4-run002-g16-science-attempt003-driver-v2.template.sh"
OUTPUT_DRIVER = ROOT / "m4-run002-g16-science-attempt003-driver-v2.materialized.sh"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")

SOURCE_TEMPLATE_ID = (45_427, "34d18c4783473ea4198511161e6d300871ce901afc8c4a7b89a35fac63864a9b")
BUNDLE_ID = (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57")
ATTEMPT001_CLOSURE_ID = (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284")
ATTEMPT002_AUTHORIZATION_ID = (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41")
ATTEMPT002_CLOSURE_ID = (5_287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32")
ATTEMPT003_AUTHORIZATION_ID = (4_965, "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804")
DATASET_IDS = {
    "arrays.npz": (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
    "manifest.json": (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
    "source-evidence.npz": (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
}
GATE_E_ID = (30_082_067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f")
PAYLOAD_MARKERS = {
    "bundle": b"__RUN002_A2_BUNDLE_PAYLOAD__",
    "arrays.npz": b"__RUN002_ATTEMPT003_ARRAYS_NPZ_PAYLOAD__",
    "manifest.json": b"__RUN002_ATTEMPT003_MANIFEST_JSON_PAYLOAD__",
    "source-evidence.npz": b"__RUN002_ATTEMPT003_SOURCE_EVIDENCE_NPZ_PAYLOAD__",
    "gate-e": b"__RUN002_ATTEMPT003_GATE_E_ARCHIVE_PAYLOAD__",
    "attempt001-closure": b"__RUN002_ATTEMPT001_FAILURE_CLOSURE_PAYLOAD__",
    "attempt002-authorization": b"__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_PAYLOAD__",
    "attempt002-closure": b"__RUN002_ATTEMPT002_FAILURE_CLOSURE_PAYLOAD__",
    "attempt003-authorization": b"__RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_PAYLOAD__",
}


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT003_BUILDER_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    a = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    b = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if a != b:
        fail(f"input changed while read: {path}")
    if (len(payload), digest(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


def strict_json(payload: bytes, label: str) -> dict[str, object]:
    def pairs_hook(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate key: {key}")
            result[key] = value
        return result
    try:
        value = json.loads(payload, object_pairs_hook=pairs_hook)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
        fail(f"{label} is not strict JSON: {exc}")
    if type(value) is not dict:
        fail(f"{label} is not an object")
    return value


def replace_once(payload: bytes, old: bytes, new: bytes, label: str) -> bytes:
    count = payload.count(old)
    if count != 1:
        fail(f"replacement cardinality differs for {label}: {count}")
    return payload.replace(old, new, 1)


def shell_payload_block(path_expression: str, identity: tuple[int, str], marker: bytes, frame: str) -> bytes:
    size, sha = identity
    return f'''/usr/bin/base64 --decode <<'__{frame}__' | \\
  "${{HOST_PYTHON}}" -I -B -c 'import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)' "{path_expression}" '{size}' '{sha}'
{marker.decode()}
__{frame}__
'''.encode()


def validate_authorization(payload: bytes) -> None:
    record = strict_json(payload, "attempt-003 authorization")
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
    exact = {
        "schema": "waferqeq.m4-run002-manual-transport-retry-authorization.v1",
        "version": 1,
        "status": "owner-manual-retry-authorized",
        "attempt": 3,
        "authorized_utc": "2026-09-03T08:31:59Z",
        "authorized_utc_semantics": "receipt-recorded immediately after the owner instruction; not an asserted signed message-send timestamp",
        "authorized_scope": "exactly one fresh dataset-and-gate-e-complete transport attempt using one SSH connection and exactly one invocation of the unchanged G16 Run002 wrapper on the already authorized host",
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
    for key, value in exact.items():
        if record.get(key) != value or type(record.get(key)) is not type(value):
            fail(f"attempt-003 authorization field differs: {key}")
    expected_message = "I authorize exactly one manual attempt-003, with one SSH connection and no automatic or within-attempt retry, to package the exact frozen dataset and exact frozen Gate-E archive into a fresh remote namespace and invoke the unchanged G16 Run002 wrapper once on the already authorized host, after reviewing attempt-002’s pre-claim packaging failure."
    if record.get("source") != {"kind": "explicit-repository-owner-instruction-after-attempt-002-review", "user_message": expected_message}:
        fail("attempt-003 authorization source differs")
    message_bytes = expected_message.encode("utf-8")
    if (len(message_bytes), digest(message_bytes)) != (349, "f4816aa6570d64191845e3cbd8959c8c529c9d9ce4b2711c5f41df54be510589"):
        fail("attempt-003 authorization quote identity differs")
    chain = record.get("authorization_chain")
    if chain != {
        "attempt001_failure_closure": {"path": ATTEMPT001_CLOSURE.name, "bytes": ATTEMPT001_CLOSURE_ID[0], "sha256": ATTEMPT001_CLOSURE_ID[1]},
        "attempt002_authorization": {"path": ATTEMPT002_AUTHORIZATION.name, "bytes": ATTEMPT002_AUTHORIZATION_ID[0], "sha256": ATTEMPT002_AUTHORIZATION_ID[1]},
        "attempt002_failure_closure": {"path": ATTEMPT002_CLOSURE.name, "bytes": ATTEMPT002_CLOSURE_ID[0], "sha256": ATTEMPT002_CLOSURE_ID[1]},
    }:
        fail("attempt-003 authorization chain differs")
    payloads = record.get("transport_payloads")
    if not isinstance(payloads, dict) or payloads.get("checkout_external_files_exactly") != 4:
        fail("attempt-003 transport payload count differs")
    expected_dataset = [
        {"path": f"data/generated/lammps-reaxff-cho105-exact-v1/{name}", "bytes": identity[0], "sha256": identity[1]}
        for name, identity in DATASET_IDS.items()
    ]
    if payloads.get("dataset_files") != expected_dataset or payloads.get("gate_e_archive") != {
        "path": "evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
        "bytes": GATE_E_ID[0], "sha256": GATE_E_ID[1],
    }:
        fail("attempt-003 transport payload identities differ")


def validate_gate_e_archive(path: Path) -> None:
    names: set[str] = set()
    files: dict[str, bytes] = {}
    directories = 0
    try:
        with tarfile.open(path, mode="r:gz") as archive:
            members = archive.getmembers()
            for member in members:
                name = member.name
                parts = PurePosixPath(name).parts
                if name.startswith("/") or ".." in parts or name in names:
                    fail(f"unsafe or duplicate Gate-E member: {name}")
                if not parts or parts[0] != "m3-geometry-batching-campaign-v4":
                    fail(f"Gate-E top-level path differs: {name}")
                names.add(name)
                if member.isdir():
                    directories += 1
                elif member.isfile():
                    stream = archive.extractfile(member)
                    if stream is None:
                        fail(f"unreadable Gate-E member: {name}")
                    data = stream.read()
                    if len(data) != member.size:
                        fail(f"short Gate-E member: {name}")
                    files[name] = data
                else:
                    fail(f"Gate-E link or exotic member: {name}")
    except (tarfile.TarError, OSError) as exc:
        fail(f"Gate-E archive is invalid: {exc}")
    if (len(names), len(files), directories) != (1_676, 1_366, 310):
        fail("Gate-E member counts differ")
    manifest_name = "m3-geometry-batching-campaign-v4/ARTIFACTS.sha256"
    try:
        manifest = files[manifest_name].decode("utf-8")
    except (KeyError, UnicodeDecodeError) as exc:
        fail(f"Gate-E ARTIFACTS manifest is missing or invalid: {exc}")
    expected: dict[str, str] = {}
    for line in manifest.splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  \./(.+)", line)
        if match is None:
            fail("Gate-E ARTIFACTS line differs")
        sha, rel = match.groups()
        full = f"m3-geometry-batching-campaign-v4/{rel}"
        if full in expected or full == manifest_name:
            fail("Gate-E ARTIFACTS path is duplicate or recursive")
        expected[full] = sha
    if set(expected) != set(files).difference({manifest_name}):
        fail("Gate-E ARTIFACTS/file set differs")
    for name, sha in expected.items():
        if digest(files[name]) != sha:
            fail(f"Gate-E ARTIFACTS digest mismatch: {name}")


def main() -> None:
    source = stable_read(SOURCE_TEMPLATE, SOURCE_TEMPLATE_ID)
    bundle = stable_read(BUNDLE, BUNDLE_ID)
    attempt001_closure = stable_read(ATTEMPT001_CLOSURE, ATTEMPT001_CLOSURE_ID)
    attempt002_authorization = stable_read(ATTEMPT002_AUTHORIZATION, ATTEMPT002_AUTHORIZATION_ID)
    attempt002_closure = stable_read(ATTEMPT002_CLOSURE, ATTEMPT002_CLOSURE_ID)
    attempt003_authorization = stable_read(ATTEMPT003_AUTHORIZATION, ATTEMPT003_AUTHORIZATION_ID)
    validate_authorization(attempt003_authorization)
    dataset_payloads = {name: stable_read(DATASET / name, identity) for name, identity in DATASET_IDS.items()}
    gate_e = stable_read(GATE_E, GATE_E_ID)
    validate_gate_e_archive(GATE_E)
    if OUTPUT_TEMPLATE.exists() or OUTPUT_TEMPLATE.is_symlink() or OUTPUT_DRIVER.exists() or OUTPUT_DRIVER.is_symlink():
        fail("attempt-003 output already exists")

    transformed = replace_once(
        source,
        b"readonly TAG='run002-a2-0cd4f62da6f2-science-v2'",
        b"readonly TAG='run002-a2-0cd4f62da6f2-science-v3'",
        "fresh attempt tag",
    )
    transformed = transformed.replace(b"RUN002_SCIENCE_ATTEMPT002_PREFLIGHT_OK", b"RUN002_SCIENCE_ATTEMPT003_PREFLIGHT_OK")
    transformed = transformed.replace(b"RUN002_SCIENCE_ATTEMPT002_PRELAUNCH_OK", b"RUN002_SCIENCE_ATTEMPT003_PRELAUNCH_OK")
    for name in (b"ARRAYS_NPZ", b"MANIFEST_JSON", b"SOURCE_EVIDENCE_NPZ"):
        transformed = transformed.replace(b"RUN002_ATTEMPT002_" + name + b"_PAYLOAD", b"RUN002_ATTEMPT003_" + name + b"_PAYLOAD")
        transformed = transformed.replace(b"RUN002_ATTEMPT002_" + name + b"_BASE64", b"RUN002_ATTEMPT003_" + name + b"_BASE64")

    constants_anchor = b"readonly MANUAL_AUTHORIZATION_SHA256='c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41'\n"
    extra_constants = f'''readonly ATTEMPT002_TAG='run002-a2-0cd4f62da6f2-science-v2'
readonly ATTEMPT002_PACKAGE="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT002_TAG}}-package"
readonly ATTEMPT002_BUNDLE="${{ATTEMPT002_PACKAGE}}/wafer-qeq-m4-a2-0cd4f62da6f2.bundle"
readonly ATTEMPT002_ROOT="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT002_TAG}}"
readonly ATTEMPT002_SCRATCH="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT002_TAG}}-scratch"
readonly ATTEMPT002_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT002_TAG}}-terminal-evidence.tar.gz"
readonly ATTEMPT002_FALLBACK_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT002_TAG}}-terminal-evidence-fallback.tar.gz"
readonly ATTEMPT002_CAMPAIGN="${{ATTEMPT002_ROOT}}/results/m4-v2-run-002"
readonly ATTEMPT002_DATASET="${{ATTEMPT002_ROOT}}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly ATTEMPT002_GATE_E="${{ATTEMPT002_ROOT}}/evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
readonly ATTEMPT002_ARCHIVE_BYTES='7089'
readonly ATTEMPT002_ARCHIVE_SHA256='9f7f862270ca71759faba7b4ce9084d9929cc2c31ea0e91700cd59324d1e0a16'
readonly ATTEMPT002_CLOSURE_BYTES='{len(attempt002_closure)}'
readonly ATTEMPT002_CLOSURE_SHA256='{digest(attempt002_closure)}'
readonly ATTEMPT003_AUTHORIZATION_BYTES='{len(attempt003_authorization)}'
readonly ATTEMPT003_AUTHORIZATION_SHA256='{digest(attempt003_authorization)}'
readonly GATE_E_REL='evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz'
readonly GATE_E_BYTES='{len(gate_e)}'
readonly GATE_E_SHA256='{digest(gate_e)}'
'''.encode()
    transformed = replace_once(transformed, constants_anchor, constants_anchor + extra_constants, "attempt-003 constants")

    preflight_anchor = b'''assert_absent "${FAILED_DATASET}"
for path in "${PACKAGE}" "${BUNDLE}" "${ROOT}" "${SCRATCH}" "${TERMINAL_ARCHIVE}" "${TERMINAL_ARCHIVE_FALLBACK}" "${CAMPAIGN}" "${CLAIM}" "${CANONICAL_OLD_RESULTS}"; do
'''
    attempt002_checks = b'''assert_absent "${FAILED_DATASET}"
[[ -d "${ATTEMPT002_PACKAGE}" && ! -L "${ATTEMPT002_PACKAGE}" ]] || die 'failed attempt-002 package is missing'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT002_PACKAGE}")" == '700:ubuntu:ubuntu' ]] || die 'failed attempt-002 package metadata differs'
assert_file_identity "${ATTEMPT002_BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
[[ -d "${ATTEMPT002_ROOT}" && ! -L "${ATTEMPT002_ROOT}" ]] || die 'failed attempt-002 root is missing'
[[ "$(/usr/bin/git -C "${ATTEMPT002_ROOT}" rev-parse HEAD)" == "${ACTIVATION_COMMIT}" ]] || die 'failed attempt-002 HEAD differs'
[[ "$(/usr/bin/git -C "${ATTEMPT002_ROOT}" show -s --format=%T HEAD)" == "${ACTIVATION_TREE}" ]] || die 'failed attempt-002 tree differs'
[[ "$(/usr/bin/git -C "${ATTEMPT002_ROOT}" branch --show-current)" == "${BRANCH}" ]] || die 'failed attempt-002 branch differs'
/usr/bin/git -C "${ATTEMPT002_ROOT}" diff --quiet || die 'failed attempt-002 tracked worktree differs'
/usr/bin/git -C "${ATTEMPT002_ROOT}" diff --cached --quiet || die 'failed attempt-002 index differs'
[[ -z "$(/usr/bin/git -C "${ATTEMPT002_ROOT}" status --porcelain --untracked-files=all)" ]] || die 'failed attempt-002 checkout is dirty'
[[ -d "${ATTEMPT002_SCRATCH}" && ! -L "${ATTEMPT002_SCRATCH}" ]] || die 'failed attempt-002 scratch is missing'
assert_file_identity "${ATTEMPT002_ARCHIVE}" "${ATTEMPT002_ARCHIVE_BYTES}" "${ATTEMPT002_ARCHIVE_SHA256}"
assert_absent "${ATTEMPT002_FALLBACK_ARCHIVE}"
assert_absent "${ATTEMPT002_CAMPAIGN}"
[[ -d "${ATTEMPT002_DATASET}" && ! -L "${ATTEMPT002_DATASET}" ]] || die 'failed attempt-002 dataset is missing'
assert_file_identity "${ATTEMPT002_DATASET}/arrays.npz" '1485578' '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
assert_file_identity "${ATTEMPT002_DATASET}/manifest.json" '7098' '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
assert_file_identity "${ATTEMPT002_DATASET}/source-evidence.npz" '1746382' '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
assert_absent "${ATTEMPT002_GATE_E}"
for path in "${PACKAGE}" "${BUNDLE}" "${ROOT}" "${SCRATCH}" "${TERMINAL_ARCHIVE}" "${TERMINAL_ARCHIVE_FALLBACK}" "${CAMPAIGN}" "${CLAIM}" "${CANONICAL_OLD_RESULTS}"; do
'''
    transformed = replace_once(transformed, preflight_anchor, attempt002_checks, "attempt-002 preservation preflight")

    state_args = b'"${ATTEMPT011_PACKAGE}" "${ATTEMPT012_PACKAGE}" "${ATTEMPT012_ROOT}" "${ATTEMPT012_SCRATCH}" "${ATTEMPT012_CONTROL}" "${FAILED_PACKAGE}" "${FAILED_ROOT}" "${FAILED_SCRATCH}" "${FAILED_ARCHIVE}"'
    expanded_state_args = state_args + b' "${ATTEMPT002_PACKAGE}" "${ATTEMPT002_ROOT}" "${ATTEMPT002_SCRATCH}" "${ATTEMPT002_ARCHIVE}"'
    if transformed.count(state_args) != 3:
        fail(f"preserved-state call cardinality differs: {transformed.count(state_args)}")
    transformed = transformed.replace(state_args, expanded_state_args)

    transformed = transformed.replace(b'"${SCRATCH}/manual-retry-authorization.json"', b'"${SCRATCH}/attempt002-manual-retry-authorization.json"')
    provenance_anchor = b'''assert_file_identity "${SCRATCH}/attempt001-failure-closure.json" "${FAILURE_CLOSURE_BYTES}" "${FAILURE_CLOSURE_SHA256}"
assert_file_identity "${SCRATCH}/attempt002-manual-retry-authorization.json" "${MANUAL_AUTHORIZATION_BYTES}" "${MANUAL_AUTHORIZATION_SHA256}"
'''
    provenance = provenance_anchor + shell_payload_block(
        "${SCRATCH}/attempt002-failure-closure.json", ATTEMPT002_CLOSURE_ID,
        PAYLOAD_MARKERS["attempt002-closure"], "RUN002_ATTEMPT002_FAILURE_CLOSURE_BASE64",
    ) + shell_payload_block(
        "${SCRATCH}/manual-retry-authorization.json", ATTEMPT003_AUTHORIZATION_ID,
        PAYLOAD_MARKERS["attempt003-authorization"], "RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_BASE64",
    ) + b'''assert_file_identity "${SCRATCH}/attempt002-failure-closure.json" "${ATTEMPT002_CLOSURE_BYTES}" "${ATTEMPT002_CLOSURE_SHA256}"
assert_file_identity "${SCRATCH}/manual-retry-authorization.json" "${ATTEMPT003_AUTHORIZATION_BYTES}" "${ATTEMPT003_AUTHORIZATION_SHA256}"
'''
    transformed = replace_once(transformed, provenance_anchor, provenance, "attempt-003 provenance install")

    gate_anchor = b'''[[ -z "$(/usr/bin/git -C "${ROOT}" status --porcelain --untracked-files=all)" ]] || die 'ignored dataset changed Git custody'
assert_file_identity "${ROOT}/${RECEIPT_REL}" "${RECEIPT_BYTES}" "${RECEIPT_SHA256}"
'''
    gate_block = b'''[[ -z "$(/usr/bin/git -C "${ROOT}" status --porcelain --untracked-files=all)" ]] || die 'ignored dataset changed Git custody'
assert_absent "${ROOT}/evidence/gate-e"
/usr/bin/mkdir -m 700 -- "${ROOT}/evidence/gate-e"
/usr/bin/mkdir -m 700 -- "${ROOT}/evidence/gate-e/campaign-v4"
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ROOT}/evidence/gate-e")" == '700:ubuntu:ubuntu' ]] || die 'Gate-E parent metadata differs'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ROOT}/evidence/gate-e/campaign-v4")" == '700:ubuntu:ubuntu' ]] || die 'Gate-E campaign parent metadata differs'
''' + shell_payload_block(
        "${ROOT}/${GATE_E_REL}", GATE_E_ID, PAYLOAD_MARKERS["gate-e"],
        "RUN002_ATTEMPT003_GATE_E_ARCHIVE_BASE64",
    ) + b'''[[ "$(/usr/bin/find "${ROOT}/evidence/gate-e" -mindepth 1 -printf '%P:%y\n' | /usr/bin/sort)" == $'campaign-v4:d\ncampaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f' ]] || die 'installed Gate-E inventory differs'
assert_file_identity "${ROOT}/${GATE_E_REL}" "${GATE_E_BYTES}" "${GATE_E_SHA256}"
/usr/bin/git -C "${ROOT}" check-ignore -q -- "${GATE_E_REL}" || die 'Gate-E ignore custody differs'
"${HOST_PYTHON}" -I -B - "${ROOT}/${GATE_E_REL}" > "${SCRATCH}/gate-e-tar-audit.txt" <<'__RUN002_GATE_E_TAR_AUDIT_PY__'
import hashlib, pathlib, re, stat, sys, tarfile
p=pathlib.Path(sys.argv[1]); before=p.lstat()
if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode) or before.st_nlink != 1: raise SystemExit("unsafe Gate-E archive")
names=set(); files={}; directories=0
with tarfile.open(p,"r:gz") as archive:
    members=archive.getmembers()
    for member in members:
        name=member.name; parts=pathlib.PurePosixPath(name).parts
        if name.startswith("/") or ".." in parts or name in names or not parts or parts[0] != "m3-geometry-batching-campaign-v4": raise SystemExit("unsafe Gate-E member")
        names.add(name)
        if member.isdir(): directories += 1
        elif member.isfile():
            stream=archive.extractfile(member)
            if stream is None: raise SystemExit("unreadable Gate-E member")
            data=stream.read()
            if len(data) != member.size: raise SystemExit("short Gate-E member")
            files[name]=data
        else: raise SystemExit("Gate-E link or exotic member")
if (len(names),len(files),directories)!=(1676,1366,310): raise SystemExit("Gate-E member counts differ")
manifest_name="m3-geometry-batching-campaign-v4/ARTIFACTS.sha256"
manifest=files[manifest_name].decode("utf-8"); expected={}
for line in manifest.splitlines():
    match=re.fullmatch(r"([0-9a-f]{64})  \./(.+)",line)
    if match is None: raise SystemExit("Gate-E ARTIFACTS line differs")
    sha,rel=match.groups(); full="m3-geometry-batching-campaign-v4/"+rel
    if full in expected or full==manifest_name: raise SystemExit("Gate-E ARTIFACTS path differs")
    expected[full]=sha
if set(expected)!=set(files)-{manifest_name}: raise SystemExit("Gate-E ARTIFACTS/file set differs")
for name,sha in expected.items():
    if hashlib.sha256(files[name]).hexdigest()!=sha: raise SystemExit("Gate-E ARTIFACTS digest differs")
after=p.lstat()
if (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns): raise SystemExit("Gate-E archive changed while audited")
print("gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365")
__RUN002_GATE_E_TAR_AUDIT_PY__
[[ -z "$(/usr/bin/git -C "${ROOT}" status --porcelain --untracked-files=all)" ]] || die 'ignored external payloads changed Git custody'
assert_file_identity "${ROOT}/${RECEIPT_REL}" "${RECEIPT_BYTES}" "${RECEIPT_SHA256}"
'''
    transformed = replace_once(transformed, gate_anchor, gate_block, "Gate-E install and audit")

    transformed = replace_once(
        transformed,
        b'''  "old_state_before=${OLD_STATE_BEFORE}" \\
  "bundle_bytes=${BUNDLE_BYTES}" \\
''',
        b'''  "old_state_before=${OLD_STATE_BEFORE}" \\
  "attempt002_failure_closure_sha256=${ATTEMPT002_CLOSURE_SHA256}" \\
  "attempt003_authorization_sha256=${ATTEMPT003_AUTHORIZATION_SHA256}" \\
  "gate_e_bytes=${GATE_E_BYTES}" \\
  "gate_e_sha256=${GATE_E_SHA256}" \\
  "bundle_bytes=${BUNDLE_BYTES}" \\
''',
        "transport preflight custody",
    )
    transformed = transformed.replace(
        b'"one_connection": True, "connections_this_attempt": 1, "transport_attempt": 2, "prior_attempt_wrapper_exit_status": 2, "prior_attempt_preclaim": True, "automatic_retry_performed": False, "retry_performed": False,',
        b'"one_connection": True, "connections_this_attempt": 1, "transport_attempt": 3, "manual_retry_performed": True, "prior_attempt_number": 2, "prior_attempt_wrapper_exit_status": 2, "prior_attempt_preclaim": True, "attempt001_preclaim": True, "attempt002_preclaim": True, "automatic_retry_performed": False, "retry_performed_within_attempt": False, "retry_performed": False,',
    )
    transformed = transformed.replace(
        b'"one_connection":True,"connections_this_attempt":1,"transport_attempt":2,"prior_attempt_wrapper_exit_status":2,"prior_attempt_preclaim":True,"automatic_retry_performed":False,"retry_performed":False,',
        b'"one_connection":True,"connections_this_attempt":1,"transport_attempt":3,"manual_retry_performed":True,"prior_attempt_number":2,"prior_attempt_wrapper_exit_status":2,"prior_attempt_preclaim":True,"attempt001_preclaim":True,"attempt002_preclaim":True,"automatic_retry_performed":False,"retry_performed_within_attempt":False,"retry_performed":False,',
    )

    payloads = {
        PAYLOAD_MARKERS["bundle"]: bundle,
        PAYLOAD_MARKERS["arrays.npz"]: dataset_payloads["arrays.npz"],
        PAYLOAD_MARKERS["manifest.json"]: dataset_payloads["manifest.json"],
        PAYLOAD_MARKERS["source-evidence.npz"]: dataset_payloads["source-evidence.npz"],
        PAYLOAD_MARKERS["gate-e"]: gate_e,
        PAYLOAD_MARKERS["attempt001-closure"]: attempt001_closure,
        PAYLOAD_MARKERS["attempt002-authorization"]: attempt002_authorization,
        PAYLOAD_MARKERS["attempt002-closure"]: attempt002_closure,
        PAYLOAD_MARKERS["attempt003-authorization"]: attempt003_authorization,
    }
    for marker in payloads:
        if transformed.count(marker) != 1:
            fail(f"template marker cardinality differs: {marker!r} -> {transformed.count(marker)}")
    materialized = transformed
    wrapped_payloads: dict[bytes, bytes] = {}
    for marker, raw in payloads.items():
        encoded = base64.b64encode(raw)
        wrapped = b"\n".join(encoded[i:i + 76] for i in range(0, len(encoded), 76))
        wrapped_payloads[marker] = wrapped
        materialized = materialized.replace(marker, wrapped, 1)
    if any(marker in materialized for marker in payloads):
        fail("a payload marker survived materialization")
    reversed_payload = materialized
    for marker, wrapped in reversed(list(wrapped_payloads.items())):
        reversed_payload = reversed_payload.replace(wrapped, marker, 1)
    if reversed_payload != transformed:
        fail("reverse materialization does not recover attempt-003 template")
    for path, payload in ((OUTPUT_TEMPLATE, transformed), (OUTPUT_DRIVER, materialized)):
        with path.open("xb") as output:
            if output.write(payload) != len(payload):
                fail(f"short output write: {path}")
            output.flush()
            os.fsync(output.fileno())
        completed = subprocess.run(
            [str(GIT_BASH), "-n", path.as_posix()], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if completed.returncode != 0 or completed.stdout or completed.stderr:
            fail(f"quiet bash -n failed: {path}: rc={completed.returncode} stderr={completed.stderr!r}")
    print(
        "RUN002_ATTEMPT003_BUILD_PASS "
        f"authorization={len(attempt003_authorization)}:{digest(attempt003_authorization)} "
        f"template={len(transformed)}:{digest(transformed)} "
        f"driver={len(materialized)}:{digest(materialized)} "
        "payloads=9 bundle_exact=true dataset_exact=true gate_e_exact=true "
        "authority_chain_exact=true reverse_exact=true network_used=false"
    )


if __name__ == "__main__":
    main()
