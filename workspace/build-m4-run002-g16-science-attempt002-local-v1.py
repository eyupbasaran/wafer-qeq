#!/usr/bin/env python3
"""Build, but never launch, the manually authorized dataset-complete attempt 002."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_TEMPLATE = ROOT / "m4-run002-g16-science-driver-v1.template.sh"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
DATASET = ROOT / "wafer-qeq-m4" / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
FAILURE_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
OUTPUT_TEMPLATE = ROOT / "m4-run002-g16-science-attempt002-driver-v5.template.sh"
OUTPUT_DRIVER = ROOT / "m4-run002-g16-science-attempt002-driver-v5.materialized.sh"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")

SOURCE_TEMPLATE_ID = (36_603, "d721fa44b45e8182e5b0ce9a5df784115b2c3ce5579cf05f43999fb64cd87c1c")
BUNDLE_ID = (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57")
FAILURE_CLOSURE_ID = (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284")
AUTHORIZATION_ID = (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41")
DATASET_IDS = {
    "arrays.npz": (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
    "manifest.json": (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
    "source-evidence.npz": (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
}
PAYLOAD_MARKERS = {
    "bundle": b"__RUN002_A2_BUNDLE_PAYLOAD__",
    "arrays.npz": b"__RUN002_ATTEMPT002_ARRAYS_NPZ_PAYLOAD__",
    "manifest.json": b"__RUN002_ATTEMPT002_MANIFEST_JSON_PAYLOAD__",
    "source-evidence.npz": b"__RUN002_ATTEMPT002_SOURCE_EVIDENCE_NPZ_PAYLOAD__",
    "failure-closure": b"__RUN002_ATTEMPT001_FAILURE_CLOSURE_PAYLOAD__",
    "authorization": b"__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_PAYLOAD__",
}


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT002_BUILDER_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path, expected: tuple[int, str] | None = None) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes(); after = path.lstat()
    a = (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
    b = (after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    if a != b:
        fail(f"input changed while read: {path}")
    if expected is not None and (len(payload), digest(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


def replace_once(payload: bytes, old: bytes, new: bytes, label: str) -> bytes:
    if payload.count(old) != 1:
        fail(f"replacement cardinality differs for {label}: {payload.count(old)}")
    return payload.replace(old, new, 1)


def shell_payload_block(path_expression: str, size: int, sha: str, marker: bytes, frame: str) -> bytes:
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
    try:
        record = json.loads(payload)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"manual authorization is invalid JSON: {exc}")
    if type(record) is not dict:
        fail("manual authorization is not an object")
    expected = {
        "schema": "waferqeq.m4-run002-manual-transport-retry-authorization.v1",
        "version": 1,
        "status": "owner-manual-retry-authorized",
        "attempt": 2,
        "authorized_utc": "2026-09-03T07:45:33Z",
        "source": {
            "kind": "explicit-repository-owner-instruction-after-attempt-001-review",
            "user_message": "I authorize one manual attempt-002 after the pre-claim dataset packaging failure.",
        },
        "authorized_scope": "one fresh dataset-complete transport attempt and one invocation of the unchanged G16 Run002 wrapper on the already authorized host",
        "prior_failure_closure": "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json",
        "prior_failure_closure_sha256": FAILURE_CLOSURE_ID[1],
        "reason": "attempt-001 omitted the frozen gitignored dataset and failed before claim, compile, materialization, simulator execution, or outcome access",
        "automatic_retry_authorized": False,
        "manual_retry_authorized": True,
        "scope_expansion_authorized": False,
        "physical_wse3_execution_authorized": False,
        "fresh_remote_namespace_required": True,
        "preserve_attempt001_unchanged": True,
        "wrapper_commit": "0cd4f62da6f207b18277af65913c65fb2d396487",
        "wrapper_sha256": "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283",
        "dataset_files_exactly": 3,
        "connection_attempts_exactly": 1,
        "automatic_cleanup_authorized": False,
    }
    if record != expected:
        fail("manual authorization object differs")
    if type(record["source"]) is not dict or set(record["source"]) != {"kind", "user_message"}:
        fail("manual authorization source shape differs")
    for key in ("version", "attempt", "dataset_files_exactly", "connection_attempts_exactly"):
        if type(record[key]) is not int:
            fail(f"manual authorization integer type differs: {key}")
    for key in (
        "automatic_retry_authorized", "manual_retry_authorized", "scope_expansion_authorized",
        "physical_wse3_execution_authorized", "fresh_remote_namespace_required",
        "preserve_attempt001_unchanged", "automatic_cleanup_authorized",
    ):
        if type(record[key]) is not bool:
            fail(f"manual authorization boolean type differs: {key}")


def main() -> None:
    source = stable_read(SOURCE_TEMPLATE, SOURCE_TEMPLATE_ID)
    bundle = stable_read(BUNDLE, BUNDLE_ID)
    closure = stable_read(FAILURE_CLOSURE, FAILURE_CLOSURE_ID)
    authorization = stable_read(AUTHORIZATION, AUTHORIZATION_ID)
    validate_authorization(authorization)
    dataset_payloads = {name: stable_read(DATASET / name, identity) for name, identity in DATASET_IDS.items()}
    if OUTPUT_TEMPLATE.exists() or OUTPUT_TEMPLATE.is_symlink() or OUTPUT_DRIVER.exists() or OUTPUT_DRIVER.is_symlink():
        fail("attempt-002 output already exists")

    transformed = replace_once(
        source,
        b"readonly TAG='run002-a2-0cd4f62da6f2-science-v1'",
        b"readonly TAG='run002-a2-0cd4f62da6f2-science-v2'",
        "fresh attempt tag",
    )
    constants_anchor = b"readonly CANONICAL_OLD_RESULTS='/home/ubuntu/wafer-qeq-m4/results/m4-v2-run-002'\n"
    constants = f'''readonly FAILED_TAG='run002-a2-0cd4f62da6f2-science-v1'
readonly FAILED_PACKAGE="/home/ubuntu/wafer-qeq-m4-${{FAILED_TAG}}-package"
readonly FAILED_BUNDLE="${{FAILED_PACKAGE}}/wafer-qeq-m4-a2-0cd4f62da6f2.bundle"
readonly FAILED_ROOT="/home/ubuntu/wafer-qeq-m4-${{FAILED_TAG}}"
readonly FAILED_SCRATCH="/home/ubuntu/wafer-qeq-m4-${{FAILED_TAG}}-scratch"
readonly FAILED_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${{FAILED_TAG}}-terminal-evidence.tar.gz"
readonly FAILED_FALLBACK_ARCHIVE="/home/ubuntu/wafer-qeq-m4-${{FAILED_TAG}}-terminal-evidence-fallback.tar.gz"
readonly FAILED_CAMPAIGN="${{FAILED_ROOT}}/results/m4-v2-run-002"
readonly FAILED_DATASET="${{FAILED_ROOT}}/data/generated/lammps-reaxff-cho105-exact-v1"
readonly FAILED_ARCHIVE_BYTES='4383'
readonly FAILED_ARCHIVE_SHA256='dd06bdf9061b3dd5c6dd543e7f8bca64cc315290e2c22ac80fed547b30b21005'
readonly DATASET_REL='data/generated/lammps-reaxff-cho105-exact-v1'
readonly FAILURE_CLOSURE_BYTES='{len(closure)}'
readonly FAILURE_CLOSURE_SHA256='{digest(closure)}'
readonly MANUAL_AUTHORIZATION_BYTES='{len(authorization)}'
readonly MANUAL_AUTHORIZATION_SHA256='{digest(authorization)}'
'''.encode()
    transformed = replace_once(transformed, constants_anchor, constants_anchor + constants, "attempt-002 constants")

    old_attempt_anchor = b'''for path in "${PACKAGE}" "${BUNDLE}" "${ROOT}" "${SCRATCH}" "${TERMINAL_ARCHIVE}" "${TERMINAL_ARCHIVE_FALLBACK}" "${CAMPAIGN}" "${CLAIM}" "${CANONICAL_OLD_RESULTS}"; do
'''
    old_attempt_checks = b'''[[ -d "${FAILED_PACKAGE}" && ! -L "${FAILED_PACKAGE}" ]] || die 'failed attempt-001 package is missing'
[[ "$(/usr/bin/stat -Lc '%a:%U:%G' -- "${FAILED_PACKAGE}")" == '700:ubuntu:ubuntu' ]] || die 'failed attempt-001 package metadata differs'
assert_file_identity "${FAILED_BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
[[ -d "${FAILED_ROOT}" && ! -L "${FAILED_ROOT}" ]] || die 'failed attempt-001 root is missing'
[[ "$(/usr/bin/git -C "${FAILED_ROOT}" rev-parse HEAD)" == "${ACTIVATION_COMMIT}" ]] || die 'failed attempt-001 HEAD differs'
[[ "$(/usr/bin/git -C "${FAILED_ROOT}" show -s --format=%T HEAD)" == "${ACTIVATION_TREE}" ]] || die 'failed attempt-001 tree differs'
[[ "$(/usr/bin/git -C "${FAILED_ROOT}" branch --show-current)" == "${BRANCH}" ]] || die 'failed attempt-001 branch differs'
/usr/bin/git -C "${FAILED_ROOT}" diff --quiet || die 'failed attempt-001 tracked worktree differs'
/usr/bin/git -C "${FAILED_ROOT}" diff --cached --quiet || die 'failed attempt-001 index differs'
[[ -z "$(/usr/bin/git -C "${FAILED_ROOT}" status --porcelain --untracked-files=all)" ]] || die 'failed attempt-001 checkout is dirty'
[[ -d "${FAILED_SCRATCH}" && ! -L "${FAILED_SCRATCH}" ]] || die 'failed attempt-001 scratch is missing'
assert_file_identity "${FAILED_ARCHIVE}" "${FAILED_ARCHIVE_BYTES}" "${FAILED_ARCHIVE_SHA256}"
assert_absent "${FAILED_FALLBACK_ARCHIVE}"
assert_absent "${FAILED_CAMPAIGN}"
assert_absent "${FAILED_DATASET}"
'''
    transformed = replace_once(transformed, old_attempt_anchor, old_attempt_checks + old_attempt_anchor, "failed-attempt preflight")

    state_args = b'"${ATTEMPT011_PACKAGE}" "${ATTEMPT012_PACKAGE}" "${ATTEMPT012_ROOT}" "${ATTEMPT012_SCRATCH}" "${ATTEMPT012_CONTROL}"'
    expanded_state_args = state_args + b' "${FAILED_PACKAGE}" "${FAILED_ROOT}" "${FAILED_SCRATCH}" "${FAILED_ARCHIVE}"'
    if transformed.count(state_args) != 3:
        fail(f"preserved-state call cardinality differs: {transformed.count(state_args)}")
    transformed = transformed.replace(state_args, expanded_state_args)

    scratch_anchor = b'/usr/bin/mkdir -m 700 -- "${SCRATCH}"\n'
    provenance_block = shell_payload_block(
        "${SCRATCH}/attempt001-failure-closure.json", len(closure), digest(closure),
        PAYLOAD_MARKERS["failure-closure"], "RUN002_ATTEMPT001_FAILURE_CLOSURE_BASE64",
    ) + shell_payload_block(
        "${SCRATCH}/manual-retry-authorization.json", len(authorization), digest(authorization),
        PAYLOAD_MARKERS["authorization"], "RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_BASE64",
    ) + b'''assert_file_identity "${SCRATCH}/attempt001-failure-closure.json" "${FAILURE_CLOSURE_BYTES}" "${FAILURE_CLOSURE_SHA256}"
assert_file_identity "${SCRATCH}/manual-retry-authorization.json" "${MANUAL_AUTHORIZATION_BYTES}" "${MANUAL_AUTHORIZATION_SHA256}"
'''
    transformed = replace_once(transformed, scratch_anchor, scratch_anchor + provenance_block, "manual-retry provenance install")

    dataset_anchor = b'''[[ -z "$(/usr/bin/git -C "${ROOT}" status --porcelain --untracked-files=all)" ]] || die 'fresh checkout is dirty'
'''
    dataset_block = b'''assert_absent "${ROOT}/data"
/usr/bin/mkdir -m 700 -- "${ROOT}/data"
/usr/bin/mkdir -m 700 -- "${ROOT}/data/generated"
/usr/bin/mkdir -m 700 -- "${ROOT}/${DATASET_REL}"
''' + shell_payload_block(
        "${ROOT}/${DATASET_REL}/arrays.npz", *DATASET_IDS["arrays.npz"],
        PAYLOAD_MARKERS["arrays.npz"], "RUN002_ATTEMPT002_ARRAYS_NPZ_BASE64",
    ) + shell_payload_block(
        "${ROOT}/${DATASET_REL}/manifest.json", *DATASET_IDS["manifest.json"],
        PAYLOAD_MARKERS["manifest.json"], "RUN002_ATTEMPT002_MANIFEST_JSON_BASE64",
    ) + shell_payload_block(
        "${ROOT}/${DATASET_REL}/source-evidence.npz", *DATASET_IDS["source-evidence.npz"],
        PAYLOAD_MARKERS["source-evidence.npz"], "RUN002_ATTEMPT002_SOURCE_EVIDENCE_NPZ_BASE64",
    ) + b'''[[ "$(/usr/bin/find "${ROOT}/${DATASET_REL}" -mindepth 1 -maxdepth 1 -type f -printf '%f\n' | /usr/bin/sort)" == $'arrays.npz\nmanifest.json\nsource-evidence.npz' ]] || die 'installed dataset inventory differs'
assert_file_identity "${ROOT}/${DATASET_REL}/arrays.npz" '1485578' '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'
assert_file_identity "${ROOT}/${DATASET_REL}/manifest.json" '7098' '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b'
assert_file_identity "${ROOT}/${DATASET_REL}/source-evidence.npz" '1746382' '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74'
for dataset_name in arrays.npz manifest.json source-evidence.npz; do
  /usr/bin/git -C "${ROOT}" check-ignore -q -- "${DATASET_REL}/${dataset_name}" || die 'dataset ignore custody differs'
done
[[ -z "$(/usr/bin/git -C "${ROOT}" status --porcelain --untracked-files=all)" ]] || die 'ignored dataset changed Git custody'
'''
    transformed = replace_once(transformed, dataset_anchor, dataset_anchor + dataset_block, "dataset install")
    transformed = replace_once(
        transformed,
        b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}"',
        b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null',
        "wrapper stdin isolation",
    )
    transformed = replace_once(
        transformed,
        b"RUN002_SCIENCE_PREFLIGHT_OK utc=%s old_state=%s home_free_kib=%s tmp_free_kib=%s\\n",
        b"RUN002_SCIENCE_ATTEMPT002_PREFLIGHT_OK utc=%s old_state=%s home_free_kib=%s tmp_free_kib=%s\\n",
        "attempt preflight marker",
    )
    transformed = replace_once(
        transformed, b"RUN002_SCIENCE_PRELAUNCH_OK root=%s head=%s\\n",
        b"RUN002_SCIENCE_ATTEMPT002_PRELAUNCH_OK root=%s head=%s\\n", "attempt prelaunch marker",
    )
    transformed = replace_once(
        transformed,
        b'"one_connection": True, "retry_performed": False,',
        b'"one_connection": True, "connections_this_attempt": 1, "transport_attempt": 2, "prior_attempt_wrapper_exit_status": 2, "prior_attempt_preclaim": True, "automatic_retry_performed": False, "retry_performed": False,',
        "primary evidence attempt semantics",
    )
    transformed = replace_once(
        transformed,
        b'"one_connection":True,"retry_performed":False,',
        b'"one_connection":True,"connections_this_attempt":1,"transport_attempt":2,"prior_attempt_wrapper_exit_status":2,"prior_attempt_preclaim":True,"automatic_retry_performed":False,"retry_performed":False,',
        "fallback evidence attempt semantics",
    )

    payloads = {
        PAYLOAD_MARKERS["bundle"]: bundle,
        PAYLOAD_MARKERS["arrays.npz"]: dataset_payloads["arrays.npz"],
        PAYLOAD_MARKERS["manifest.json"]: dataset_payloads["manifest.json"],
        PAYLOAD_MARKERS["source-evidence.npz"]: dataset_payloads["source-evidence.npz"],
        PAYLOAD_MARKERS["failure-closure"]: closure,
        PAYLOAD_MARKERS["authorization"]: authorization,
    }
    for marker in payloads:
        if transformed.count(marker) != 1:
            fail(f"template marker cardinality differs: {marker!r}")
    materialized = transformed
    wrapped_payloads = {}
    for marker, raw in payloads.items():
        encoded = base64.b64encode(raw)
        wrapped = b"\n".join(encoded[i:i+76] for i in range(0, len(encoded), 76))
        wrapped_payloads[marker] = wrapped
        materialized = materialized.replace(marker, wrapped, 1)
    if any(marker in materialized for marker in payloads):
        fail("a payload marker survived materialization")
    reversed_payload = materialized
    for marker, wrapped in reversed(list(wrapped_payloads.items())):
        reversed_payload = reversed_payload.replace(wrapped, marker, 1)
    if reversed_payload != transformed:
        fail("reverse materialization does not recover attempt-002 template")
    for path, payload in ((OUTPUT_TEMPLATE, transformed), (OUTPUT_DRIVER, materialized)):
        with path.open("xb") as output:
            if output.write(payload) != len(payload): fail(f"short output write: {path}")
            output.flush(); os.fsync(output.fileno())
        completed = subprocess.run(
            [str(GIT_BASH), "-n", path.as_posix()], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if completed.returncode != 0 or completed.stdout or completed.stderr:
            fail(f"quiet bash -n failed: {path}")
    print(
        "RUN002_ATTEMPT002_BUILD_PASS "
        f"authorization={len(authorization)}:{digest(authorization)} "
        f"template={len(transformed)}:{digest(transformed)} "
        f"driver={len(materialized)}:{digest(materialized)} "
        "bundle_exact=true dataset_exact=true closure_exact=true reverse_exact=true network_used=false"
    )


if __name__ == "__main__":
    main()
