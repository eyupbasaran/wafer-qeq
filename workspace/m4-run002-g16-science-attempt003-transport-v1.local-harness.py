#!/usr/bin/env python3
"""Offline exact-payload and control-flow audit for Run002 transport attempt 003."""

from __future__ import annotations

import ast
import base64
import hashlib
import json
import re
import stat
import subprocess
import tarfile
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "m4-run002-g16-science-attempt003-driver-v2.template.sh"
DRIVER = ROOT / "m4-run002-g16-science-attempt003-driver-v2.materialized.sh"
BUILDER = ROOT / "build-m4-run002-g16-science-attempt003-local-v1.py"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
REPO = ROOT / "wafer-qeq-m4"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
GATE_E = REPO / "evidence" / "gate-e" / "campaign-v4" / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
ATTEMPT001_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
ATTEMPT002_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
ATTEMPT002_CLOSURE = ROOT / "m4_run002_g16_science_attempt002_missing_gate_e_archive_failure_closure_v1.json"
ATTEMPT003_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt003_manual_retry_authorization_v1.json"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")

INPUTS = {
    TEMPLATE: (56_058, "904178ceb08a36a7bc76b2349d9c0b5c734d86142debdb28382877431c64da9c"),
    DRIVER: (50_109_501, "6dd0e050e99f96b3687a9083b69c1cd186ae35b1c6945fbdc9421ca016046ad9"),
    BUILDER: (29_916, "6d7a9852e0db50b3d9f7aad7545982ae47948bf70c297c2448b80461c3415bae"),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"),
    DATASET / "arrays.npz": (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
    DATASET / "manifest.json": (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
    DATASET / "source-evidence.npz": (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
    GATE_E: (30_082_067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"),
    ATTEMPT001_CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284"),
    ATTEMPT002_AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41"),
    ATTEMPT002_CLOSURE: (5_287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32"),
    ATTEMPT003_AUTHORIZATION: (4_965, "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804"),
}
PAYLOADS = {
    b"__RUN002_A2_BUNDLE_PAYLOAD__": BUNDLE,
    b"__RUN002_ATTEMPT003_ARRAYS_NPZ_PAYLOAD__": DATASET / "arrays.npz",
    b"__RUN002_ATTEMPT003_MANIFEST_JSON_PAYLOAD__": DATASET / "manifest.json",
    b"__RUN002_ATTEMPT003_SOURCE_EVIDENCE_NPZ_PAYLOAD__": DATASET / "source-evidence.npz",
    b"__RUN002_ATTEMPT003_GATE_E_ARCHIVE_PAYLOAD__": GATE_E,
    b"__RUN002_ATTEMPT001_FAILURE_CLOSURE_PAYLOAD__": ATTEMPT001_CLOSURE,
    b"__RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_PAYLOAD__": ATTEMPT002_AUTHORIZATION,
    b"__RUN002_ATTEMPT002_FAILURE_CLOSURE_PAYLOAD__": ATTEMPT002_CLOSURE,
    b"__RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_PAYLOAD__": ATTEMPT003_AUTHORIZATION,
}


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT003_TRANSPORT_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    a = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    b = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if a != b or (len(payload), digest(payload)) != INPUTS[path]:
        fail(f"input identity/stability differs: {path}")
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
        fail(f"{label} strict JSON failure: {exc}")
    if type(value) is not dict:
        fail(f"{label} is not an object")
    return value


def audit_gate_e(path: Path) -> None:
    names: set[str] = set()
    files: dict[str, bytes] = {}
    directories = 0
    with tarfile.open(path, "r:gz") as archive:
        for member in archive.getmembers():
            name = member.name
            parts = PurePosixPath(name).parts
            if name.startswith("/") or ".." in parts or name in names or not parts or parts[0] != "m3-geometry-batching-campaign-v4":
                fail(f"unsafe/duplicate Gate-E member: {name}")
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
                fail(f"Gate-E link/exotic member: {name}")
    if (len(names), len(files), directories) != (1_676, 1_366, 310):
        fail("Gate-E member counts differ")
    manifest_name = "m3-geometry-batching-campaign-v4/ARTIFACTS.sha256"
    expected: dict[str, str] = {}
    for line in files[manifest_name].decode("utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  \./(.+)", line)
        if match is None:
            fail("Gate-E ARTIFACTS line differs")
        sha, rel = match.groups()
        full = f"m3-geometry-batching-campaign-v4/{rel}"
        if full in expected or full == manifest_name:
            fail("Gate-E ARTIFACTS path differs")
        expected[full] = sha
    if set(expected) != set(files).difference({manifest_name}):
        fail("Gate-E ARTIFACTS/file set differs")
    for name, sha in expected.items():
        if digest(files[name]) != sha:
            fail(f"Gate-E internal digest differs: {name}")


def extract_python(template: bytes, label: bytes) -> bytes:
    match = re.search(rb"<<'__" + label + rb"__'\n(.*?)\n__" + label + rb"__\n", template, re.DOTALL)
    if match is None:
        fail(f"embedded Python block absent: {label!r}")
    return match.group(1)


def main() -> None:
    payloads = {path: stable_read(path) for path in INPUTS}
    template = payloads[TEMPLATE]
    driver = payloads[DRIVER]
    if b"\r" in template or b"\r" in driver or not template.endswith(b"\n") or not driver.endswith(b"\n"):
        fail("LF/final-newline contract differs")
    expected = template
    for marker, path in PAYLOADS.items():
        if expected.count(marker) != 1:
            fail(f"template marker cardinality differs: {marker!r} -> {expected.count(marker)}")
        raw = payloads[path]
        encoded = base64.b64encode(raw)
        wrapped = b"\n".join(encoded[i:i + 76] for i in range(0, len(encoded), 76))
        expected = expected.replace(marker, wrapped, 1)
    if expected != driver:
        fail("materialized driver is not the exact nine-payload expansion of the template")
    if any(marker in driver for marker in PAYLOADS) or re.search(rb"__RUN002_[A-Z0-9_]+_PAYLOAD__", driver):
        fail("a payload marker survived materialization")

    for script in (TEMPLATE, DRIVER):
        completed = subprocess.run(
            [str(GIT_BASH), "-n", script.as_posix()], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if completed.returncode != 0 or completed.stdout or completed.stderr:
            fail(f"quiet bash -n failed: {script.name}")
    for label in (b"RUN002_STATE_DIGEST_PY", b"RUN002_GATE_E_TAR_AUDIT_PY", b"RUN002_EVIDENCE_PY", b"RUN002_FALLBACK_EVIDENCE_PY"):
        compile(extract_python(template, label), label.decode(), "exec")
    builder_ast = ast.parse(payloads[BUILDER], filename=BUILDER.name)
    if any(isinstance(node, (ast.ImportFrom, ast.Import)) and any(alias.name in {"socket", "urllib", "requests", "http", "ftplib"} for alias in node.names) for node in ast.walk(builder_ast)):
        fail("builder imports a network module")

    a1 = strict_json(payloads[ATTEMPT001_CLOSURE], "attempt-001 closure")
    a2_auth = strict_json(payloads[ATTEMPT002_AUTHORIZATION], "attempt-002 authorization")
    a2 = strict_json(payloads[ATTEMPT002_CLOSURE], "attempt-002 closure")
    a3_auth = strict_json(payloads[ATTEMPT003_AUTHORIZATION], "attempt-003 authorization")
    if a1.get("status") != "closed-preclaim-packaging-failure-no-scientific-result" or a1.get("attempt", {}).get("number") != 1:
        fail("attempt-001 closure semantics differ")
    if a2_auth.get("attempt") != 2 or a2_auth.get("automatic_retry_authorized") is not False:
        fail("attempt-002 authorization semantics differ")
    if a2.get("status") != "closed-preclaim-packaging-failure-no-scientific-result" or a2.get("attempt", {}).get("number") != 2:
        fail("attempt-002 closure semantics differ")
    failure = a2.get("failure")
    authority = a2.get("authority")
    if not isinstance(failure, dict) or failure.get("class") != "transport-package-omitted-gitignored-gate-e-governance-archive":
        fail("attempt-002 failure class differs")
    for key in ("machine_global_run002_claim_observed", "compiler_executed", "fabric_simulator_executed", "performance_outcome_observed", "chemistry_outcome_observed"):
        if failure.get(key) is not False:
            fail(f"attempt-002 preclaim fact differs: {key}")
    if not isinstance(authority, dict) or authority.get("transport_attempt002_authority_consumed") is not True or authority.get("one_shot_science_campaign_consumed") is not False:
        fail("attempt-002 authority boundary differs")
    exact_message = "I authorize exactly one manual attempt-003, with one SSH connection and no automatic or within-attempt retry, to package the exact frozen dataset and exact frozen Gate-E archive into a fresh remote namespace and invoke the unchanged G16 Run002 wrapper once on the already authorized host, after reviewing attempt-002’s pre-claim packaging failure."
    if a3_auth.get("attempt") != 3 or a3_auth.get("source", {}).get("user_message") != exact_message:
        fail("attempt-003 authorization quote/attempt differs")
    required_authority = {
        "connection_attempts_exactly": 1,
        "wrapper_invocations_maximum": 1,
        "invoke_once_if_remote_prelaunch_checks_pass": True,
        "automatic_retry_authorized": False,
        "retry_within_attempt_authorized": False,
        "subsequent_manual_retry_authorized": False,
        "scope_expansion_authorized": False,
        "physical_wse3_execution_authorized": False,
        "fresh_remote_namespace_required": True,
        "preserve_attempt001_unchanged": True,
        "preserve_attempt002_unchanged": True,
        "one_shot_science_campaign_unconsumed_before_attempt": True,
        "automatic_cleanup_authorized": False,
    }
    for key, value in required_authority.items():
        if a3_auth.get(key) != value or type(a3_auth.get(key)) is not type(value):
            fail(f"attempt-003 authority field differs: {key}")
    chain = a3_auth.get("authorization_chain")
    if not isinstance(chain, dict) or chain.get("attempt002_failure_closure", {}).get("sha256") != INPUTS[ATTEMPT002_CLOSURE][1]:
        fail("attempt-003 immediate closure binding differs")

    audit_gate_e(GATE_E)

    required_counts = {
        b"readonly TAG='run002-a2-0cd4f62da6f2-science-v3'": 1,
        b"readonly FAILED_TAG='run002-a2-0cd4f62da6f2-science-v1'": 1,
        b"readonly ATTEMPT002_TAG='run002-a2-0cd4f62da6f2-science-v2'": 1,
        b"failed attempt-001 package is missing": 1,
        b"failed attempt-002 package is missing": 1,
        b"assert_absent \"${ATTEMPT002_CAMPAIGN}\"": 1,
        b"assert_absent \"${ATTEMPT002_GATE_E}\"": 1,
        b"assert_absent \"${CLAIM}\"": 1,
        b"WRAPPER_INVOCATIONS='1'": 1,
        b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null': 1,
        b'"transport_attempt": 3': 1,
        b'"transport_attempt":3': 1,
        b'"manual_retry_performed": True': 1,
        b'"manual_retry_performed":True': 1,
        b'"connections_this_attempt": 1': 1,
        b'"connections_this_attempt":1': 1,
        b'"retry_performed_within_attempt": False': 1,
        b'"retry_performed_within_attempt":False': 1,
        b'"automatic_retry_performed": False': 1,
        b'"automatic_retry_performed":False': 1,
        b"RUN002_TRANSPORT_COMPLETE": 1,
        b"RUN002_EVIDENCE_BEGIN": 1,
        b"RUN002_EVIDENCE_END": 1,
        b'assert_absent "${ROOT}/data"': 1,
        b'assert_absent "${ROOT}/evidence/gate-e"': 1,
        b'/usr/bin/mkdir -m 700 -- "${ROOT}/evidence/gate-e"': 1,
        b'/usr/bin/mkdir -m 700 -- "${ROOT}/evidence/gate-e/campaign-v4"': 1,
        b'check-ignore -q -- "${GATE_E_REL}"': 1,
        b"for dataset_name in arrays.npz manifest.json source-evidence.npz; do": 1,
        b'check-ignore -q -- "${DATASET_REL}/${dataset_name}"': 1,
        b'"${ATTEMPT002_PACKAGE}" "${ATTEMPT002_ROOT}" "${ATTEMPT002_SCRATCH}" "${ATTEMPT002_ARCHIVE}"': 3,
    }
    for token, count in required_counts.items():
        observed = template.count(token)
        if observed != count:
            fail(f"token count differs for {token!r}: expected={count} observed={observed}")

    attempt1_check = template.index(b"failed attempt-001 package is missing")
    attempt2_check = template.index(b"failed attempt-002 package is missing")
    current_absence = template.index(b'for path in "${PACKAGE}" "${BUNDLE}" "${ROOT}"')
    preflight = template.index(b"RUN002_SCIENCE_ATTEMPT003_PREFLIGHT_OK")
    first_write = template.index(b'/usr/bin/mkdir -m 700 -- "${PACKAGE}"')
    a1_write = template.index(b"RUN002_ATTEMPT001_FAILURE_CLOSURE_BASE64")
    a2_auth_write = template.index(b"RUN002_ATTEMPT002_MANUAL_AUTHORIZATION_BASE64")
    a2_closure_write = template.index(b"RUN002_ATTEMPT002_FAILURE_CLOSURE_BASE64")
    a3_auth_write = template.index(b"RUN002_ATTEMPT003_MANUAL_AUTHORIZATION_BASE64")
    clone = template.index(b"/usr/bin/git clone --no-checkout --no-local")
    dataset_write = template.index(b"RUN002_ATTEMPT003_ARRAYS_NPZ_BASE64")
    dataset_ignore = template.index(b'check-ignore -q -- "${DATASET_REL}/${dataset_name}"')
    gate_absent = template.index(b'assert_absent "${ROOT}/evidence/gate-e"')
    gate_write = template.index(b"RUN002_ATTEMPT003_GATE_E_ARCHIVE_BASE64")
    gate_audit = template.index(b"RUN002_GATE_E_TAR_AUDIT_PY")
    prelaunch = template.index(b"RUN002_SCIENCE_ATTEMPT003_PRELAUNCH_OK")
    wrapper = template.index(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null')
    archive = template.index(b"# Build a curated, failure-safe terminal evidence archive")
    chronology = (
        attempt1_check < attempt2_check < current_absence < preflight < first_write < a1_write < a2_auth_write
        < a2_closure_write < a3_auth_write < clone < dataset_write < dataset_ignore < gate_absent < gate_write
        < gate_audit < prelaunch < wrapper < archive
    )
    if not chronology:
        fail("attempt-003 state-transition chronology differs")

    text = template.decode("ascii")
    if re.search(r"(?mi)^[ \t]*(?:ssh|scp|sftp|rsync|curl|wget|nc|ncat)(?:[ \t]|$)", text):
        fail("nested transport command is present")
    if re.search(r"(?mi)^[ \t]*(?:rm|rmdir|shred)(?:[ \t]|$)", text):
        fail("cleanup command is present")
    if re.search(r"(?mi)^[ \t]*while[ \t]+true[ \t]*;?[ \t]*do", text) or "for attempt in" in text.lower():
        fail("retry loop is present")
    if b'check-ignore -q -- "${DATASET_REL}/arrays.npz" "${DATASET_REL}/manifest.json"' in template:
        fail("invalid multi-path quiet check-ignore survived")
    print(
        "RUN002_ATTEMPT003_TRANSPORT_HARNESS_PASS "
        f"template={len(template)}:{digest(template)} driver={len(driver)}:{digest(driver)} "
        f"builder={len(payloads[BUILDER])}:{digest(payloads[BUILDER])} "
        "nine_payloads_exact=true authority_chain_exact=true dataset_exact=true gate_e_exact=true "
        "gate_e_artifacts_exact=true bash_n=true embedded_python=true one_wrapper=true "
        "retry_loop=false cleanup=false network_used=false"
    )


if __name__ == "__main__":
    main()
