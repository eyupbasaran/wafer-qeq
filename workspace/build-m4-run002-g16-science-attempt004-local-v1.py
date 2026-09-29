#!/usr/bin/env python3
"""Audit or build, but never launch, manual Run002 transport attempt 004."""

from __future__ import annotations

import argparse
import base64
import gzip
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import tarfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
SOURCE_TEMPLATE = ROOT / "m4-run002-g16-science-attempt003-driver-v2.template.sh"
OUTPUT_TEMPLATE = ROOT / "m4-run002-g16-science-attempt004-driver-v1.template.sh"
OUTPUT_DRIVER = ROOT / "m4-run002-g16-science-attempt004-driver-v1.materialized.sh"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
REPO = ROOT / "wafer-qeq-m4"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
GATE_E = REPO / "evidence" / "gate-e" / "campaign-v4" / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
ATTEMPT001_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
ATTEMPT002_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
ATTEMPT002_CLOSURE = ROOT / "m4_run002_g16_science_attempt002_missing_gate_e_archive_failure_closure_v1.json"
ATTEMPT003_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt003_manual_retry_authorization_v1.json"
ATTEMPT003_CLOSURE = ROOT / "m4_run002_g16_science_attempt003_gate_e_inventory_order_failure_closure_v1.json"
ATTEMPT004_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v1.json"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")

IDS = {
    SOURCE_TEMPLATE: (56_058, "904178ceb08a36a7bc76b2349d9c0b5c734d86142debdb28382877431c64da9c"),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"),
    ATTEMPT001_CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284"),
    ATTEMPT002_AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41"),
    ATTEMPT002_CLOSURE: (5_287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32"),
    ATTEMPT003_AUTHORIZATION: (4_965, "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804"),
    ATTEMPT003_CLOSURE: (10_929, "d16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54"),
    ATTEMPT004_AUTHORIZATION: (9_008, "5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc"),
    DATASET / "arrays.npz": (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
    DATASET / "manifest.json": (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
    DATASET / "source-evidence.npz": (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
    GATE_E: (30_082_067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"),
}
AUTHORIZATION_SEMANTIC_SHA256 = "46bef255751494f2943fd3a4a372e737479f6987827c3b1412272c255c1149b4"
OWNER_MESSAGE = (
    "I acknowledge that attempt-003 consumed its sole transport authorization but failed before the wrapper at the Gate-E installed-inventory check. "
    "I authorize exactly one manual attempt-004, using one SSH connection and no automatic or within-attempt retry, to read-only verify and preserve attempts 001–003, "
    "package the same exact frozen dataset and Gate-E archive into a fresh attempt-004 remote namespace using an offline-validated transport-driver correction limited to that inventory check, "
    "and invoke the unchanged G16 Run002 wrapper at most once, only if all prelaunch checks pass, on the already authorized host. "
    "This authorizes no cleanup, scope expansion, additional science campaign, or physical WSE-3 execution."
)
PAYLOAD_MARKERS = {
    BUNDLE: b"__RUN002_A2_BUNDLE_PAYLOAD__",
    DATASET / "arrays.npz": b"__RUN002_ATTEMPT004_ARRAYS_NPZ_PAYLOAD__",
    DATASET / "manifest.json": b"__RUN002_ATTEMPT004_MANIFEST_JSON_PAYLOAD__",
    DATASET / "source-evidence.npz": b"__RUN002_ATTEMPT004_SOURCE_EVIDENCE_NPZ_PAYLOAD__",
    GATE_E: b"__RUN002_ATTEMPT004_GATE_E_ARCHIVE_PAYLOAD__",
    ATTEMPT001_CLOSURE: b"__RUN002_ATTEMPT001_FAILURE_CLOSURE_PAYLOAD__",
    ATTEMPT002_AUTHORIZATION: b"__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_PAYLOAD__",
    ATTEMPT002_CLOSURE: b"__RUN002_ATTEMPT002_FAILURE_CLOSURE_PAYLOAD__",
    ATTEMPT003_AUTHORIZATION: b"__RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_PAYLOAD__",
    ATTEMPT003_CLOSURE: b"__RUN002_ATTEMPT003_FAILURE_CLOSURE_PAYLOAD__",
    ATTEMPT004_AUTHORIZATION: b"__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_PAYLOAD__",
}


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT004_BUILDER_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    first = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    second = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if first != second:
        fail(f"input changed while read: {path}")
    if (len(payload), digest(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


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


def semantic_digest(record: object) -> str:
    payload = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return digest(payload)


def replace_once(payload: bytes, old: bytes, new: bytes, label: str) -> bytes:
    if payload.count(old) != 1:
        fail(f"replacement cardinality differs for {label}: {payload.count(old)}")
    return payload.replace(old, new, 1)


def replace_count(payload: bytes, old: bytes, new: bytes, count: int, label: str) -> bytes:
    if payload.count(old) != count:
        fail(f"replacement cardinality differs for {label}: {payload.count(old)} != {count}")
    return payload.replace(old, new)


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
    record = strict_json(payload, "attempt-004 authorization")
    if semantic_digest(record) != AUTHORIZATION_SEMANTIC_SHA256:
        fail("attempt-004 authorization semantic digest differs")
    if record.get("source") != {
        "kind": "explicit-repository-owner-instruction-after-attempt-003-review",
        "user_message": OWNER_MESSAGE,
    }:
        fail("attempt-004 authorization quote differs")
    quote = OWNER_MESSAGE.encode("utf-8")
    if (len(quote), digest(quote)) != (722, "345a0003152514f53879c38b11e48dc044de6a890ed6aaeb938bd54be94631af"):
        fail("attempt-004 authorization quote identity differs")
    required = {
        "attempt": 4,
        "authorized_remote_namespace_tag": "run002-a2-0cd4f62da6f2-science-v4",
        "connection_attempts_exactly": 1,
        "wrapper_invocations_maximum": 1,
        "invoke_once_if_all_remote_prelaunch_checks_pass": True,
        "preserve_attempt001_unchanged": True,
        "preserve_attempt002_unchanged": True,
        "preserve_attempt003_unchanged": True,
        "preserve_partial_attempt003_namespace": True,
        "gate_e_inventory_check_correction_only": True,
        "automatic_retry_authorized": False,
        "retry_within_attempt_authorized": False,
        "subsequent_manual_retry_authorized": False,
        "manual_retry_authorized": True,
        "scope_expansion_authorized": False,
        "physical_wse3_execution_authorized": False,
        "fresh_remote_namespace_required": True,
        "unused_attempt003_wrapper_allowance_reusable": False,
        "attempt004_transport_authority_newly_authorized": True,
        "attempt004_wrapper_allowance_is_fresh_not_reused": True,
        "science_campaign_current_remote_state_must_be_verified_preflight": True,
        "science_campaigns_maximum": 1,
        "newly_authorized_science_campaigns": 0,
        "automatic_cleanup_authorized": False,
        "new_owner_instruction_required_after_any_failure": True,
    }
    for key, expected in required.items():
        if record.get(key) != expected or type(record.get(key)) is not type(expected):
            fail(f"attempt-004 authorization field differs: {key}")


def validate_gate_e(payload: bytes) -> None:
    try:
        raw_tar = gzip.decompress(payload)
    except (OSError, EOFError) as exc:
        fail(f"Gate-E gzip differs: {exc}")
    names: set[str] = set()
    files: dict[str, bytes] = {}
    directories = 0
    try:
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:") as archive:
            for member in archive.getmembers():
                name = member.name
                parts = PurePosixPath(name).parts
                if name.startswith("/") or ".." in parts or not parts or parts[0] != "m3-geometry-batching-campaign-v4" or name in names:
                    fail(f"unsafe or duplicate Gate-E member: {name}")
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
        fail(f"Gate-E tar differs: {exc}")
    if (len(names), len(files), directories) != (1_676, 1_366, 310):
        fail("Gate-E member counts differ")
    manifest_name = "m3-geometry-batching-campaign-v4/ARTIFACTS.sha256"
    try:
        manifest = files[manifest_name].decode("utf-8")
    except (KeyError, UnicodeDecodeError) as exc:
        fail(f"Gate-E ARTIFACTS differs: {exc}")
    expected: dict[str, str] = {}
    for line in manifest.splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  \./(.+)", line)
        if match is None:
            fail("Gate-E ARTIFACTS line differs")
        sha, relative = match.groups()
        full = f"m3-geometry-batching-campaign-v4/{relative}"
        if full in expected or full == manifest_name:
            fail("Gate-E ARTIFACTS path differs")
        expected[full] = sha
    if set(expected) != set(files) - {manifest_name}:
        fail("Gate-E ARTIFACTS/file set differs")
    for name, sha in expected.items():
        if digest(files[name]) != sha:
            fail(f"Gate-E ARTIFACTS digest differs: {name}")


def build_template(source: bytes, payloads: dict[Path, bytes]) -> bytes:
    transformed = replace_count(source, b"ATTEMPT003", b"ATTEMPT004", 22, "current attempt uppercase labels")
    transformed = replace_count(transformed, b"attempt003", b"attempt004", 1, "current attempt lowercase custody label")
    transformed = replace_once(
        transformed,
        b"readonly TAG='run002-a2-0cd4f62da6f2-science-v3'",
        b"readonly TAG='run002-a2-0cd4f62da6f2-science-v4'",
        "fresh v4 tag",
    )
    transformed = replace_once(
        transformed,
        b"readonly LC_ALL='C'\nreadonly LANG='C'\nexport PATH LC_ALL LANG",
        b"readonly LC_ALL='C'\nreadonly LANG='C'\nreadonly GIT_OPTIONAL_LOCKS='0'\nexport PATH LC_ALL LANG GIT_OPTIONAL_LOCKS",
        "read-only Git environment",
    )
    transformed = replace_once(
        transformed,
        b"readonly ATTEMPT004_AUTHORIZATION_BYTES='4965'\nreadonly ATTEMPT004_AUTHORIZATION_SHA256='b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804'",
        f"readonly ATTEMPT004_AUTHORIZATION_BYTES='{IDS[ATTEMPT004_AUTHORIZATION][0]}'\nreadonly ATTEMPT004_AUTHORIZATION_SHA256='{IDS[ATTEMPT004_AUTHORIZATION][1]}'".encode(),
        "current authorization identity",
    )
    transformed = replace_once(
        transformed,
        b'''"${SCRATCH}/manual-retry-authorization.json" '4965' 'b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804'\n__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_PAYLOAD__''',
        f'''"${{SCRATCH}}/manual-retry-authorization.json" '{IDS[ATTEMPT004_AUTHORIZATION][0]}' '{IDS[ATTEMPT004_AUTHORIZATION][1]}'
__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_PAYLOAD__'''.encode(),
        "current authorization writer identity",
    )
    constants_anchor = f"readonly GATE_E_SHA256='{IDS[GATE_E][1]}'\n".encode()
    extra_constants = f'''readonly ATTEMPT003_TAG='run002-a2-0cd4f62da6f2-science-v3'
readonly ATTEMPT003_PACKAGE="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT003_TAG}}-package"
readonly ATTEMPT003_BUNDLE="${{ATTEMPT003_PACKAGE}}/wafer-qeq-m4-a2-0cd4f62da6f2.bundle"
readonly ATTEMPT003_ROOT="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT003_TAG}}"
readonly ATTEMPT003_SCRATCH="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT003_TAG}}-scratch"
readonly ATTEMPT003_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT003_TAG}}-terminal-evidence.tar.gz"
readonly ATTEMPT003_FALLBACK_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${{ATTEMPT003_TAG}}-terminal-evidence-fallback.tar.gz"
readonly ATTEMPT003_CAMPAIGN="${{ATTEMPT003_ROOT}}/results/m4-v2-run-002"
readonly ATTEMPT003_DATASET="${{ATTEMPT003_ROOT}}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly ATTEMPT003_GATE_E="${{ATTEMPT003_ROOT}}/${{GATE_E_REL}}"
readonly ATTEMPT003_AUTHORIZATION_BYTES='{IDS[ATTEMPT003_AUTHORIZATION][0]}'
readonly ATTEMPT003_AUTHORIZATION_SHA256='{IDS[ATTEMPT003_AUTHORIZATION][1]}'
readonly ATTEMPT003_CLOSURE_BYTES='{IDS[ATTEMPT003_CLOSURE][0]}'
readonly ATTEMPT003_CLOSURE_SHA256='{IDS[ATTEMPT003_CLOSURE][1]}'
readonly LEGACY_STATE_EXPECTED='e0d9842bda860292d5e023cfbafa0f74e4a435bd9ddf03a2e6b4e7d8f3764867'
'''.encode()
    transformed = replace_once(transformed, constants_anchor, constants_anchor + extra_constants, "attempt003 preservation constants")

    legacy_args = b'"${ATTEMPT011_PACKAGE}" "${ATTEMPT012_PACKAGE}" "${ATTEMPT012_ROOT}" "${ATTEMPT012_SCRATCH}" "${ATTEMPT012_CONTROL}" "${FAILED_PACKAGE}" "${FAILED_ROOT}" "${FAILED_SCRATCH}" "${FAILED_ARCHIVE}" "${ATTEMPT002_PACKAGE}" "${ATTEMPT002_ROOT}" "${ATTEMPT002_SCRATCH}" "${ATTEMPT002_ARCHIVE}"'
    prior_args = legacy_args + b' "${ATTEMPT003_PACKAGE}" "${ATTEMPT003_ROOT}" "${ATTEMPT003_SCRATCH}"'
    original_before = b'''OLD_STATE_BEFORE="$(state_digest ''' + legacy_args + b''')" \\
  || die 'could not fingerprint preserved qualification state'
readonly OLD_STATE_BEFORE
[[ "${OLD_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'preserved-state digest is malformed'
'''
    replacement_before = b'''OLD_STATE_BEFORE="$(state_digest ''' + prior_args + b''')" \\
  || die 'could not fingerprint preserved qualification and attempt003 state'
readonly OLD_STATE_BEFORE
[[ "${OLD_STATE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'preserved-state digest is malformed'
[[ "${OLD_STATE_BEFORE}" == "${PRIOR_STATE_ENTRY}" ]] || die 'read-only preflight checks changed preserved state'
'''
    transformed = replace_once(transformed, original_before, replacement_before, "extended before-state fingerprint")
    prelaunch_state = b'[[ "$(state_digest ' + legacy_args + b')" == "${OLD_STATE_BEFORE}" ]]'
    prelaunch_state_extended = b'[[ "$(state_digest ' + prior_args + b')" == "${OLD_STATE_BEFORE}" ]]'
    transformed = replace_once(transformed, prelaunch_state, prelaunch_state_extended, "extended prelaunch state fingerprint")
    post_state = b'OLD_STATE_AFTER="$(state_digest ' + legacy_args + b')"'
    post_state_extended = b'OLD_STATE_AFTER="$(state_digest ' + prior_args + b')"'
    transformed = replace_once(transformed, post_state, post_state_extended, "extended postwrapper state fingerprint")
    postwrapper_anchor = b'''elif [[ "${OLD_STATE_AFTER}" != "${OLD_STATE_BEFORE}" ]]; then
  TRANSPORT_STATUS='97'
fi
set +e
POST_CENSUS="$(process_census)"
'''
    postwrapper_block = b'''elif [[ "${OLD_STATE_AFTER}" != "${OLD_STATE_BEFORE}" ]]; then
  TRANSPORT_STATUS='97'
fi
if [[ -e "${ATTEMPT003_ARCHIVE}" || -L "${ATTEMPT003_ARCHIVE}" || -e "${ATTEMPT003_FALLBACK_ARCHIVE}" || -L "${ATTEMPT003_FALLBACK_ARCHIVE}" ]]; then
  TRANSPORT_STATUS='97'
fi
set +e
POST_CENSUS="$(process_census)"
'''
    transformed = replace_once(transformed, postwrapper_anchor, postwrapper_block, "attempt003 postwrapper archive preservation")

    entry_anchor = b'''readonly HOST_PYTHON_IDENTITY HOST_PYTHON_SHA256

assert_old_package_shape "${ATTEMPT011_PACKAGE}" \\
'''
    entry_block = b'''readonly HOST_PYTHON_IDENTITY HOST_PYTHON_SHA256

LEGACY_STATE_ENTRY="$(state_digest ''' + legacy_args + b''')" || die 'could not fingerprint legacy state at entry'
readonly LEGACY_STATE_ENTRY
[[ "${LEGACY_STATE_ENTRY}" == "${LEGACY_STATE_EXPECTED}" ]] || die 'legacy state differs from attempt003 preflight observation'
PRIOR_STATE_ENTRY="$(state_digest ''' + prior_args + b''')" || die 'could not fingerprint full prior state at entry'
readonly PRIOR_STATE_ENTRY
[[ "${PRIOR_STATE_ENTRY}" =~ ^[0-9a-f]{64}$ ]] || die 'full prior-state entry digest is malformed'

assert_old_package_shape "${ATTEMPT011_PACKAGE}" \\
'''
    transformed = replace_once(transformed, entry_anchor, entry_block, "entry fingerprints before prior Git checks")

    preflight_anchor = b'''assert_absent "${ATTEMPT002_GATE_E}"
for path in "${PACKAGE}" "${BUNDLE}" "${ROOT}" "${SCRATCH}" "${TERMINAL_ARCHIVE}" "${TERMINAL_ARCHIVE_FALLBACK}" "${CAMPAIGN}" "${CLAIM}" "${CANONICAL_OLD_RESULTS}"; do
'''
    preflight_block = b'''assert_absent "${ATTEMPT002_GATE_E}"
[[ -d "${ATTEMPT003_PACKAGE}" && ! -L "${ATTEMPT003_PACKAGE}" ]] || die 'attempt003 package is missing or unsafe'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_PACKAGE}")" == '700:ubuntu:ubuntu' ]] || die 'attempt003 package metadata differs'
[[ "$(/usr/bin/find "${ATTEMPT003_PACKAGE}" -mindepth 1 -maxdepth 1 -printf '%f:%y\n' | /usr/bin/sort)" == 'wafer-qeq-m4-a2-0cd4f62da6f2.bundle:f' ]] || die 'attempt003 package inventory differs'
assert_file_identity "${ATTEMPT003_BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
[[ "$(/usr/bin/stat -Lc '%a:%U:%G:%h' -- "${ATTEMPT003_BUNDLE}")" == '400:ubuntu:ubuntu:1' ]] || die 'attempt003 bundle metadata differs'
[[ -d "${ATTEMPT003_ROOT}" && ! -L "${ATTEMPT003_ROOT}" ]] || die 'attempt003 root is missing or unsafe'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_ROOT}")" == '700:ubuntu:ubuntu' ]] || die 'attempt003 root metadata differs'
[[ "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" rev-parse HEAD)" == "${ACTIVATION_COMMIT}" ]] || die 'attempt003 HEAD differs'
[[ "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" show -s --format=%T HEAD)" == "${ACTIVATION_TREE}" ]] || die 'attempt003 tree differs'
[[ "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" branch --show-current)" == "${BRANCH}" ]] || die 'attempt003 branch differs'
/usr/bin/git -C "${ATTEMPT003_ROOT}" diff --quiet || die 'attempt003 tracked worktree differs'
/usr/bin/git -C "${ATTEMPT003_ROOT}" diff --cached --quiet || die 'attempt003 index differs'
[[ -z "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" status --porcelain --untracked-files=all)" ]] || die 'attempt003 checkout is dirty'
[[ "$(/usr/bin/git -C "${ATTEMPT003_ROOT}" ls-files --others --ignored --exclude-standard)" == $'data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz\ndata/generated/lammps-reaxff-cho105-exact-v1/manifest.json\ndata/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz\nevidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz' ]] || die 'attempt003 ignored external-file inventory differs'
[[ -d "${ATTEMPT003_DATASET}" && ! -L "${ATTEMPT003_DATASET}" ]] || die 'attempt003 dataset is missing or unsafe'
for prior_dir in "${ATTEMPT003_ROOT}/data" "${ATTEMPT003_ROOT}/data/generated" "${ATTEMPT003_DATASET}" "${ATTEMPT003_ROOT}/evidence/gate-e" "${ATTEMPT003_ROOT}/evidence/gate-e/campaign-v4"; do
  [[ -d "${prior_dir}" && ! -L "${prior_dir}" ]] || die 'attempt003 installed-payload directory is missing or unsafe'
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${prior_dir}")" == '700:ubuntu:ubuntu' ]] || die 'attempt003 installed-payload directory metadata differs'
done
[[ "$(/usr/bin/find "${ATTEMPT003_DATASET}" -mindepth 1 -maxdepth 1 -printf '%f:%y\n' | /usr/bin/sort)" == $'arrays.npz:f\nmanifest.json:f\nsource-evidence.npz:f' ]] || die 'attempt003 dataset inventory differs'
assert_file_identity "${ATTEMPT003_DATASET}/arrays.npz" '1485578' '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
assert_file_identity "${ATTEMPT003_DATASET}/manifest.json" '7098' '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
assert_file_identity "${ATTEMPT003_DATASET}/source-evidence.npz" '1746382' '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
for dataset_name in arrays.npz manifest.json source-evidence.npz; do
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_DATASET}/${dataset_name}")" == '400:ubuntu:ubuntu' ]] || die 'attempt003 dataset metadata differs'
done
[[ "$(/usr/bin/find "${ATTEMPT003_ROOT}/evidence/gate-e" -mindepth 1 -printf '%P:%y\n' | /usr/bin/sort)" == $'campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f\ncampaign-v4:d' ]] || die 'attempt003 Gate-E inventory differs'
assert_file_identity "${ATTEMPT003_GATE_E}" "${GATE_E_BYTES}" "${GATE_E_SHA256}"
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_GATE_E}")" == '400:ubuntu:ubuntu' ]] || die 'attempt003 Gate-E metadata differs'
ATTEMPT003_GATE_E_AUDIT="$("${HOST_PYTHON}" -I -B - "${ATTEMPT003_GATE_E}" <<'__RUN002_ATTEMPT003_GATE_E_READONLY_AUDIT_PY__'
import hashlib,pathlib,re,stat,sys,tarfile
p=pathlib.Path(sys.argv[1]); before=p.lstat()
if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode) or before.st_nlink != 1: raise SystemExit('unsafe Gate-E archive')
names=set(); files={}; directories=0
with tarfile.open(p,'r:gz') as archive:
    for member in archive.getmembers():
        name=member.name; parts=pathlib.PurePosixPath(name).parts
        if name.startswith('/') or '..' in parts or name in names or not parts or parts[0]!='m3-geometry-batching-campaign-v4': raise SystemExit('unsafe Gate-E member')
        names.add(name)
        if member.isdir(): directories+=1
        elif member.isfile():
            stream=archive.extractfile(member)
            if stream is None: raise SystemExit('unreadable Gate-E member')
            data=stream.read()
            if len(data)!=member.size: raise SystemExit('short Gate-E member')
            files[name]=data
        else: raise SystemExit('Gate-E link or exotic member')
if (len(names),len(files),directories)!=(1676,1366,310): raise SystemExit('Gate-E member counts differ')
manifest_name='m3-geometry-batching-campaign-v4/ARTIFACTS.sha256'; manifest=files[manifest_name].decode('utf-8'); expected={}
for line in manifest.splitlines():
    match=re.fullmatch(r'([0-9a-f]{64})  \./(.+)',line)
    if match is None: raise SystemExit('Gate-E ARTIFACTS line differs')
    sha,rel=match.groups(); full='m3-geometry-batching-campaign-v4/'+rel
    if full in expected or full==manifest_name: raise SystemExit('Gate-E ARTIFACTS path differs')
    expected[full]=sha
if set(expected)!=set(files)-{manifest_name}: raise SystemExit('Gate-E ARTIFACTS/file set differs')
for name,sha in expected.items():
    if hashlib.sha256(files[name]).hexdigest()!=sha: raise SystemExit('Gate-E ARTIFACTS digest differs')
after=p.lstat()
if (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)!=(after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns): raise SystemExit('Gate-E archive changed while audited')
print('gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365')
__RUN002_ATTEMPT003_GATE_E_READONLY_AUDIT_PY__
)" || die 'attempt003 Gate-E read-only tar audit failed'
readonly ATTEMPT003_GATE_E_AUDIT
[[ "${ATTEMPT003_GATE_E_AUDIT}" == 'gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365' ]] || die 'attempt003 Gate-E audit output differs'
[[ -d "${ATTEMPT003_SCRATCH}" && ! -L "${ATTEMPT003_SCRATCH}" ]] || die 'attempt003 scratch is missing or unsafe'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_SCRATCH}")" == '700:ubuntu:ubuntu' ]] || die 'attempt003 scratch metadata differs'
[[ "$(/usr/bin/find "${ATTEMPT003_SCRATCH}" -mindepth 1 -maxdepth 1 -printf '%f:%y\n' | /usr/bin/sort)" == $'attempt001-failure-closure.json:f\nattempt002-failure-closure.json:f\nattempt002-manual-retry-authorization.json:f\nclone.log:f\nmanual-retry-authorization.json:f\npreflight-process-census.txt:f\ntransport-preflight.txt:f' ]] || die 'attempt003 scratch inventory differs'
assert_file_identity "${ATTEMPT003_SCRATCH}/attempt001-failure-closure.json" "${FAILURE_CLOSURE_BYTES}" "${FAILURE_CLOSURE_SHA256}"
assert_file_identity "${ATTEMPT003_SCRATCH}/attempt002-manual-retry-authorization.json" "${MANUAL_AUTHORIZATION_BYTES}" "${MANUAL_AUTHORIZATION_SHA256}"
assert_file_identity "${ATTEMPT003_SCRATCH}/attempt002-failure-closure.json" "${ATTEMPT002_CLOSURE_BYTES}" "${ATTEMPT002_CLOSURE_SHA256}"
assert_file_identity "${ATTEMPT003_SCRATCH}/manual-retry-authorization.json" "${ATTEMPT003_AUTHORIZATION_BYTES}" "${ATTEMPT003_AUTHORIZATION_SHA256}"
for name in attempt001-failure-closure.json attempt002-manual-retry-authorization.json attempt002-failure-closure.json manual-retry-authorization.json; do
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${ATTEMPT003_SCRATCH}/${name}")" == '400:ubuntu:ubuntu' ]] || die 'attempt003 authority-file metadata differs'
done
for name in clone.log preflight-process-census.txt transport-preflight.txt; do
  [[ -f "${ATTEMPT003_SCRATCH}/${name}" && ! -L "${ATTEMPT003_SCRATCH}/${name}" ]] || die 'attempt003 dynamic scratch file is unsafe'
  [[ "$(/usr/bin/stat -Lc '%a:%U:%G:%h' -- "${ATTEMPT003_SCRATCH}/${name}")" == '600:ubuntu:ubuntu:1' ]] || die 'attempt003 dynamic scratch metadata differs'
done
assert_absent "${ATTEMPT003_CAMPAIGN}"
assert_absent "${ATTEMPT003_ARCHIVE}"
assert_absent "${ATTEMPT003_FALLBACK_ARCHIVE}"
for path in "${PACKAGE}" "${BUNDLE}" "${ROOT}" "${SCRATCH}" "${TERMINAL_ARCHIVE}" "${TERMINAL_ARCHIVE_FALLBACK}" "${CAMPAIGN}" "${CLAIM}" "${CANONICAL_OLD_RESULTS}"; do
'''
    transformed = replace_once(transformed, preflight_anchor, preflight_block, "attempt003 read-only preservation preflight")

    current_auth_opener = b"/usr/bin/base64 --decode <<'__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_BASE64__'"
    prior_provenance = shell_payload_block(
        "${SCRATCH}/attempt003-manual-retry-authorization.json",
        IDS[ATTEMPT003_AUTHORIZATION],
        PAYLOAD_MARKERS[ATTEMPT003_AUTHORIZATION],
        "RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_BASE64",
    ) + shell_payload_block(
        "${SCRATCH}/attempt003-failure-closure.json",
        IDS[ATTEMPT003_CLOSURE],
        PAYLOAD_MARKERS[ATTEMPT003_CLOSURE],
        "RUN002_ATTEMPT003_FAILURE_CLOSURE_BASE64",
    )
    transformed = replace_once(transformed, current_auth_opener, prior_provenance + current_auth_opener, "attempt003 provenance embedding")
    current_auth_assert = b'''assert_file_identity "${SCRATCH}/manual-retry-authorization.json" "${ATTEMPT004_AUTHORIZATION_BYTES}" "${ATTEMPT004_AUTHORIZATION_SHA256}"
'''
    prior_asserts = b'''assert_file_identity "${SCRATCH}/attempt003-manual-retry-authorization.json" "${ATTEMPT003_AUTHORIZATION_BYTES}" "${ATTEMPT003_AUTHORIZATION_SHA256}"
assert_file_identity "${SCRATCH}/attempt003-failure-closure.json" "${ATTEMPT003_CLOSURE_BYTES}" "${ATTEMPT003_CLOSURE_SHA256}"
''' + current_auth_assert
    transformed = replace_once(transformed, current_auth_assert, prior_asserts, "attempt003 provenance identity checks")

    transformed = replace_once(
        transformed,
        b'''  "attempt002_failure_closure_sha256=${ATTEMPT002_CLOSURE_SHA256}" \\
  "attempt004_authorization_sha256=${ATTEMPT004_AUTHORIZATION_SHA256}" \\
''',
        b'''  "attempt002_failure_closure_sha256=${ATTEMPT002_CLOSURE_SHA256}" \\
  "attempt003_authorization_sha256=${ATTEMPT003_AUTHORIZATION_SHA256}" \\
  "attempt003_failure_closure_sha256=${ATTEMPT003_CLOSURE_SHA256}" \\
  "attempt004_authorization_sha256=${ATTEMPT004_AUTHORIZATION_SHA256}" \\
''',
        "transport preflight authorization chain",
    )

    old_guard = b"$'campaign-v4:d\ncampaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f'"
    new_guard = b"$'campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f\ncampaign-v4:d'"
    transformed = replace_once(transformed, old_guard, new_guard, "sole Gate-E inventory correction")
    ignored_anchor = b'''/usr/bin/git -C "${ROOT}" check-ignore -q -- "${GATE_E_REL}" || die 'Gate-E ignore custody differs'
"${HOST_PYTHON}" -I -B - "${ROOT}/${GATE_E_REL}" > "${SCRATCH}/gate-e-tar-audit.txt"'''
    ignored_block = b'''/usr/bin/git -C "${ROOT}" check-ignore -q -- "${GATE_E_REL}" || die 'Gate-E ignore custody differs'
[[ "$(/usr/bin/git -C "${ROOT}" ls-files --others --ignored --exclude-standard)" == $'data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz\ndata/generated/lammps-reaxff-cho105-exact-v1/manifest.json\ndata/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz\nevidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz' ]] || die 'fresh ignored external-file inventory differs'
"${HOST_PYTHON}" -I -B - "${ROOT}/${GATE_E_REL}" > "${SCRATCH}/gate-e-tar-audit.txt"'''
    transformed = replace_once(transformed, ignored_anchor, ignored_block, "fresh ignored external-file inventory")

    prelaunch_anchor = b'''assert_absent "${CLAIM}"
assert_absent "${CAMPAIGN}"
assert_absent "${ATTEMPT012_RESULTS}"
'''
    prelaunch_block = b'''assert_absent "${CLAIM}"
assert_absent "${CAMPAIGN}"
assert_absent "${ATTEMPT003_CAMPAIGN}"
assert_absent "${ATTEMPT003_ARCHIVE}"
assert_absent "${ATTEMPT003_FALLBACK_ARCHIVE}"
assert_absent "${ATTEMPT012_RESULTS}"
'''
    transformed = replace_once(transformed, prelaunch_anchor, prelaunch_block, "attempt003 prelaunch absence preservation")

    pretty_old = b'"one_connection": True, "connections_this_attempt": 1, "transport_attempt": 3, "manual_retry_performed": True, "prior_attempt_number": 2, "prior_attempt_wrapper_exit_status": 2, "prior_attempt_preclaim": True, "attempt001_preclaim": True, "attempt002_preclaim": True, "automatic_retry_performed": False, "retry_performed_within_attempt": False, "retry_performed": False,'
    pretty_new = b'"one_connection": True, "connections_this_attempt": 1, "transport_attempt": 4, "manual_retry_performed": True, "attempt004_transport_authority_consumed": True, "prior_attempt_number": 3, "prior_attempt_driver_exit_status": 1, "prior_attempt_wrapper_invocations": 0, "prior_attempt_wrapper_exit_status": None, "prior_attempt_preclaim": True, "attempt001_preclaim": True, "attempt002_preclaim": True, "attempt003_preclaim_preparation_failure": True, "attempt003_transport_authority_consumed": True, "unused_attempt003_wrapper_allowance_reusable": False, "automatic_retry_performed": False, "retry_performed_within_attempt": False, "retry_performed": False,'
    compact_old = b'"one_connection":True,"connections_this_attempt":1,"transport_attempt":3,"manual_retry_performed":True,"prior_attempt_number":2,"prior_attempt_wrapper_exit_status":2,"prior_attempt_preclaim":True,"attempt001_preclaim":True,"attempt002_preclaim":True,"automatic_retry_performed":False,"retry_performed_within_attempt":False,"retry_performed":False,'
    compact_new = b'"one_connection":True,"connections_this_attempt":1,"transport_attempt":4,"manual_retry_performed":True,"attempt004_transport_authority_consumed":True,"prior_attempt_number":3,"prior_attempt_driver_exit_status":1,"prior_attempt_wrapper_invocations":0,"prior_attempt_wrapper_exit_status":None,"prior_attempt_preclaim":True,"attempt001_preclaim":True,"attempt002_preclaim":True,"attempt003_preclaim_preparation_failure":True,"attempt003_transport_authority_consumed":True,"unused_attempt003_wrapper_allowance_reusable":False,"automatic_retry_performed":False,"retry_performed_within_attempt":False,"retry_performed":False,'
    transformed = replace_once(transformed, pretty_old, pretty_new, "primary terminal attempt ledger")
    transformed = replace_once(transformed, compact_old, compact_new, "fallback terminal attempt ledger")

    if transformed.count(b"RUN002_SCIENCE_ATTEMPT004_PREFLIGHT_OK") != 1 or transformed.count(b"RUN002_SCIENCE_ATTEMPT004_PRELAUNCH_OK") != 1:
        fail("attempt004 marker cardinality differs")
    if transformed.count(new_guard) != 2 or transformed.count(old_guard) != 0:
        fail("corrected Gate-E inventory literal cardinality differs")
    if transformed.count(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null') != 1:
        fail("wrapper invocation cardinality differs")
    if transformed.count(b"WRAPPER_INVOCATIONS='1'") != 1:
        fail("wrapper counter cardinality differs")
    return transformed


def materialize(template: bytes, payloads: dict[Path, bytes]) -> bytes:
    for path, marker in PAYLOAD_MARKERS.items():
        if template.count(marker) != 1:
            fail(f"template payload marker cardinality differs: {path.name}: {template.count(marker)}")
    result = template
    wrapped: list[tuple[bytes, bytes]] = []
    for path, marker in PAYLOAD_MARKERS.items():
        encoded = base64.b64encode(payloads[path])
        body = b"\n".join(encoded[offset:offset + 76] for offset in range(0, len(encoded), 76))
        wrapped.append((marker, body))
        result = result.replace(marker, body, 1)
    if any(marker in result for marker in PAYLOAD_MARKERS.values()):
        fail("payload marker survived materialization")
    reversed_payload = result
    for marker, body in reversed(wrapped):
        if reversed_payload.count(body) != 1:
            fail(f"reverse materialization body cardinality differs: {marker!r}")
        reversed_payload = reversed_payload.replace(body, marker, 1)
    if reversed_payload != template:
        fail("reverse materialization does not recover attempt004 template")
    return result


def bash_syntax(payload: bytes, label: str) -> None:
    completed = subprocess.run(
        [str(GIT_BASH), "--noprofile", "--norc", "-n", "-s"],
        input=payload, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode != 0 or completed.stdout or completed.stderr:
        fail(f"quiet bash syntax check failed ({label}): rc={completed.returncode} stderr={completed.stderr!r}")


def publish(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite output: {path}")
    with path.open("xb") as output:
        if output.write(payload) != len(payload):
            fail(f"short output write: {path}")
        output.flush()
        os.fsync(output.fileno())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Build"), default="Audit")
    args = parser.parse_args()
    payloads = {path: stable_read(path, identity) for path, identity in IDS.items()}
    validate_authorization(payloads[ATTEMPT004_AUTHORIZATION])
    validate_gate_e(payloads[GATE_E])
    template = build_template(payloads[SOURCE_TEMPLATE], payloads)
    driver = materialize(template, payloads)
    if b"\r" in template or b"\r" in driver or not template.endswith(b"\n") or not driver.endswith(b"\n"):
        fail("output newline contract differs")
    bash_syntax(template, "template")
    bash_syntax(driver, "materialized driver")
    print(
        "RUN002_ATTEMPT004_BUILD_AUDIT_PASS "
        f"authorization={len(payloads[ATTEMPT004_AUTHORIZATION])}:{digest(payloads[ATTEMPT004_AUTHORIZATION])} "
        f"template={len(template)}:{digest(template)} driver={len(driver)}:{digest(driver)} "
        "payloads=11 reverse_exact=true bash_syntax=true network_used=false"
    )
    if args.mode == "Build":
        for output_path in (OUTPUT_TEMPLATE, OUTPUT_DRIVER):
            if output_path.exists() or output_path.is_symlink():
                fail(f"refusing to begin a partial publication: {output_path}")
        publish(OUTPUT_TEMPLATE, template)
        publish(OUTPUT_DRIVER, driver)
        print("RUN002_ATTEMPT004_BUILD_PUBLISHED outputs=2")


if __name__ == "__main__":
    main()
