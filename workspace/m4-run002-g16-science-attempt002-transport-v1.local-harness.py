#!/usr/bin/env python3
"""Offline exact-payload and control-flow audit for Run002 transport attempt 002."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import stat
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "m4-run002-g16-science-attempt002-driver-v5.template.sh"
DRIVER = ROOT / "m4-run002-g16-science-attempt002-driver-v5.materialized.sh"
BUILDER = ROOT / "build-m4-run002-g16-science-attempt002-local-v1.py"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
DATASET = ROOT / "wafer-qeq-m4" / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")

INPUTS = {
    TEMPLATE: (45_427, "34d18c4783473ea4198511161e6d300871ce901afc8c4a7b89a35fac63864a9b"),
    DRIVER: (9_447_979, "85e162b7c4516e8a3692e8b327f56481a65291b98d5da84137f8dfb647586b4f"),
    BUILDER: (17_871, "3276aee1624e6210bf7cca81f5befb4d0503fc1f07ccc057400a53c8d17e2fed"),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"),
    DATASET / "arrays.npz": (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
    DATASET / "manifest.json": (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
    DATASET / "source-evidence.npz": (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
    CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284"),
    AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41"),
}
PAYLOADS = {
    b"__RUN002_A2_BUNDLE_PAYLOAD__": BUNDLE,
    b"__RUN002_ATTEMPT002_ARRAYS_NPZ_PAYLOAD__": DATASET / "arrays.npz",
    b"__RUN002_ATTEMPT002_MANIFEST_JSON_PAYLOAD__": DATASET / "manifest.json",
    b"__RUN002_ATTEMPT002_SOURCE_EVIDENCE_NPZ_PAYLOAD__": DATASET / "source-evidence.npz",
    b"__RUN002_ATTEMPT001_FAILURE_CLOSURE_PAYLOAD__": CLOSURE,
    b"__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_PAYLOAD__": AUTHORIZATION,
}


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT002_TRANSPORT_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes(); after = path.lstat()
    a = (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
    b = (after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    if a != b or (len(payload), digest(payload)) != INPUTS[path]:
        fail(f"input identity/stability differs: {path}")
    return payload


def main() -> None:
    payloads = {path: stable_read(path) for path in INPUTS}
    template = payloads[TEMPLATE]; driver = payloads[DRIVER]
    expected = template
    for marker, path in PAYLOADS.items():
        if expected.count(marker) != 1:
            fail(f"template marker cardinality differs: {marker!r}")
        raw = payloads[path]; encoded = base64.b64encode(raw)
        wrapped = b"\n".join(encoded[i:i+76] for i in range(0, len(encoded), 76))
        expected = expected.replace(marker, wrapped, 1)
    if expected != driver:
        fail("materialized driver is not the exact six-payload expansion of the template")
    if any(marker in driver for marker in PAYLOADS):
        fail("a payload marker survived materialization")

    for script in (TEMPLATE, DRIVER):
        completed = subprocess.run(
            [str(GIT_BASH), "-n", script.as_posix()], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if completed.returncode != 0 or completed.stdout or completed.stderr:
            fail(f"quiet bash -n failed: {script.name}")
    for label in (b"RUN002_EVIDENCE_PY", b"RUN002_FALLBACK_EVIDENCE_PY"):
        match = re.search(rb"<<'__" + label + rb"__'\n(.*?)\n__" + label + rb"__\n", template, re.DOTALL)
        if match is None:
            fail(f"embedded Python block absent: {label!r}")
        compile(match.group(1), label.decode(), "exec")

    authorization = json.loads(payloads[AUTHORIZATION])
    if authorization.get("status") != "owner-manual-retry-authorized" or authorization.get("attempt") != 2:
        fail("manual authorization semantics differ")
    if authorization.get("manual_retry_authorized") is not True or authorization.get("automatic_retry_authorized") is not False:
        fail("manual/automatic retry authority differs")
    if authorization.get("prior_failure_closure_sha256") != INPUTS[CLOSURE][1]:
        fail("manual authorization does not bind the closure")
    closure = json.loads(payloads[CLOSURE])
    if closure.get("status") != "closed-preclaim-packaging-failure-no-scientific-result":
        fail("attempt-001 closure status differs")

    required_counts = {
        b"readonly TAG='run002-a2-0cd4f62da6f2-science-v2'": 1,
        b"readonly FAILED_TAG='run002-a2-0cd4f62da6f2-science-v1'": 1,
        b"assert_absent \"${FAILED_CAMPAIGN}\"": 1,
        b"assert_absent \"${FAILED_DATASET}\"": 1,
        b"assert_absent \"${CLAIM}\"": 1,
        b"WRAPPER_INVOCATIONS='1'": 1,
        b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null': 1,
        b"transport_attempt\": 2": 1,
        b"transport_attempt\":2": 1,
        b"connections_this_attempt\": 1": 1,
        b"connections_this_attempt\":1": 1,
        b"automatic_retry_performed\": False": 1,
        b"automatic_retry_performed\":False": 1,
        b"RUN002_TRANSPORT_COMPLETE": 1,
        b"RUN002_EVIDENCE_BEGIN": 1,
        b"RUN002_EVIDENCE_END": 1,
        b'assert_absent "${ROOT}/data"': 1,
        b'/usr/bin/mkdir -m 700 -- "${ROOT}/data"': 1,
        b'/usr/bin/mkdir -m 700 -- "${ROOT}/data/generated"': 1,
        b"for dataset_name in arrays.npz manifest.json source-evidence.npz; do": 1,
        b'check-ignore -q -- "${DATASET_REL}/${dataset_name}"': 1,
    }
    for token, count in required_counts.items():
        observed = template.count(token)
        if observed != count:
            fail(f"token count differs for {token!r}: expected={count} observed={observed}")
    old_check = template.index(b"failed attempt-001 package is missing")
    first_write = template.index(b'/usr/bin/mkdir -m 700 -- "${PACKAGE}"')
    closure_write = template.index(b"RUN002_ATTEMPT001_FAILURE_CLOSURE_BASE64")
    clone = template.index(b"/usr/bin/git clone --no-checkout --no-local")
    data_parent = template.index(b'/usr/bin/mkdir -m 700 -- "${ROOT}/data"')
    data_generated = template.index(b'/usr/bin/mkdir -m 700 -- "${ROOT}/data/generated"')
    dataset_write = template.index(b"RUN002_ATTEMPT002_ARRAYS_NPZ_BASE64")
    ignore_check = template.index(b'check-ignore -q -- "${DATASET_REL}/${dataset_name}"')
    prelaunch = template.index(b"RUN002_SCIENCE_ATTEMPT002_PRELAUNCH_OK")
    wrapper = template.index(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null')
    archive = template.index(b"# Build a curated, failure-safe terminal evidence archive")
    if not (old_check < first_write < closure_write < clone < data_parent < data_generated < dataset_write < ignore_check < prelaunch < wrapper < archive):
        fail("attempt-002 state-transition chronology differs")
    if b'check-ignore -q -- "${DATASET_REL}/arrays.npz" "${DATASET_REL}/manifest.json"' in template:
        fail("invalid multi-path quiet check-ignore survived")
    text = template.decode("ascii")
    if re.search(r"(?mi)^[ \t]*(?:ssh|scp|curl|wget)(?:[ \t]|$)", text):
        fail("nested transport command is present")
    if re.search(r"(?mi)^[ \t]*while[ \t]+true[ \t]*;?[ \t]*do", text) or "for attempt in" in text.lower():
        fail("retry loop is present")
    print(
        "RUN002_ATTEMPT002_TRANSPORT_HARNESS_PASS "
        f"template={len(template)}:{digest(template)} driver={len(driver)}:{digest(driver)} "
        f"builder={len(payloads[BUILDER])}:{digest(payloads[BUILDER])} "
        "six_payloads_exact=true dataset_exact=true authorization_bound=true closure_bound=true "
        "bash_n=true embedded_python=true one_wrapper=true retry_loop=false network_used=false"
    )


if __name__ == "__main__":
    main()
