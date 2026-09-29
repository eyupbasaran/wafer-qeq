#!/usr/bin/env python3
"""Rebase the sealed attempt-004 transport onto the verbatim-corrected receipt."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import stat
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_TEMPLATE = ROOT / "m4-run002-g16-science-attempt004-driver-v1.template.sh"
SOURCE_DRIVER = ROOT / "m4-run002-g16-science-attempt004-driver-v1.materialized.sh"
OUTPUT_TEMPLATE = ROOT / "m4-run002-g16-science-attempt004-driver-v2.template.sh"
OUTPUT_DRIVER = ROOT / "m4-run002-g16-science-attempt004-driver-v2.materialized.sh"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
REPO = ROOT / "wafer-qeq-m4"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
GATE_E = REPO / "evidence" / "gate-e" / "campaign-v4" / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
ATTEMPT001_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
ATTEMPT002_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
ATTEMPT002_CLOSURE = ROOT / "m4_run002_g16_science_attempt002_missing_gate_e_archive_failure_closure_v1.json"
ATTEMPT003_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt003_manual_retry_authorization_v1.json"
ATTEMPT003_CLOSURE = ROOT / "m4_run002_g16_science_attempt003_gate_e_inventory_order_failure_closure_v1.json"
ATTEMPT004_AUTHORIZATION_V1 = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v1.json"
ATTEMPT004_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v2.json"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")

IDS = {
    SOURCE_TEMPLATE: (70_739, "e13040437a365bce26afd09ea0ed9c5eaf8c7f797332fac9366f656f86005982"),
    SOURCE_DRIVER: (50_151_020, "fcecd56925974a715a9f68ca04a996dddb963aa331c167e21037543a4264303d"),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"),
    ATTEMPT001_CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284"),
    ATTEMPT002_AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41"),
    ATTEMPT002_CLOSURE: (5_287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32"),
    ATTEMPT003_AUTHORIZATION: (4_965, "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804"),
    ATTEMPT003_CLOSURE: (10_929, "d16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54"),
    ATTEMPT004_AUTHORIZATION_V1: (9_008, "5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc"),
    ATTEMPT004_AUTHORIZATION: (10_554, "cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db"),
    DATASET / "arrays.npz": (1_485_578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
    DATASET / "manifest.json": (7_098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
    DATASET / "source-evidence.npz": (1_746_382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
    GATE_E: (30_082_067, "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"),
}
OUTPUT_TEMPLATE_ID = (70_741, "668196c9da0ed29e41c3e650cb62fb275f558e7ea2cfa8f6ce784bd6fa9f3bef")
OUTPUT_DRIVER_ID = (50_153_109, "6b8d74d977329fb4b0282f2f9b63823ce806f2cc87afb454a2487cdfa71e7a28")
AUTHORIZATION_SEMANTIC_SHA256 = "98d73fb590a5f8ad51ff7ecbd46fe7d86e416ebabcd46b5c9ad61490940bfdc1"
OWNER_MESSAGE = (
    "I acknowledge that attempt-003 consumed its sole transport authorization but failed before the wrapper at the Gate-E installed-inventory check. "
    "I authorize exactly one manual attempt-004, using one SSH connection and no automatic or within-attempt retry, to read-only verify and preserve attempts 001–003, "
    "package the same exact frozen dataset and Gate-E archive into a fresh attempt-004 remote namespace using an offline-validated correction limited to that inventory check, "
    "and invoke the unchanged G16 Run002 wrapper at most once, only if all prelaunch checks pass, on the already authorized host. "
    "This authorizes no cleanup, scope expansion, additional science campaign, or physical WSE-3 execution.  "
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
OLD_CONSTANTS = b"readonly ATTEMPT004_AUTHORIZATION_BYTES='9008'\nreadonly ATTEMPT004_AUTHORIZATION_SHA256='5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc'"
NEW_CONSTANTS = b"readonly ATTEMPT004_AUTHORIZATION_BYTES='10554'\nreadonly ATTEMPT004_AUTHORIZATION_SHA256='cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db'"
OLD_WRITER = b'''finally: os.close(fd)' "${SCRATCH}/manual-retry-authorization.json" '9008' '5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc'
__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_PAYLOAD__'''
NEW_WRITER = b'''finally: os.close(fd)' "${SCRATCH}/manual-retry-authorization.json" '10554' 'cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db'
__RUN002_ATTEMPT004_MANUAL_AUTHORIZATION_PAYLOAD__'''


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT004_TRANSPORT_V2_BUILDER_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def semantic_digest(record: object) -> str:
    return digest(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8"))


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


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    left = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    right = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if left != right or (len(payload), digest(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


def replace_once(payload: bytes, old: bytes, new: bytes, label: str) -> bytes:
    if payload.count(old) != 1:
        fail(f"replacement cardinality differs for {label}: {payload.count(old)}")
    return payload.replace(old, new, 1)


def validate_authorization(current_payload: bytes, old_payload: bytes) -> None:
    current = strict_json(current_payload, "corrected attempt-004 authorization")
    old = strict_json(old_payload, "superseded attempt-004 authorization")
    if semantic_digest(current) != AUTHORIZATION_SEMANTIC_SHA256:
        fail("corrected authorization semantic identity differs")
    encoded_message = OWNER_MESSAGE.encode("utf-8")
    if (len(OWNER_MESSAGE), len(encoded_message), digest(encoded_message)) != (705, 707, "0703a9b36e383c093e3de9738e6a3d8b8001463856f937494a343e2bc1095f36"):
        fail("corrected owner-message constant differs")
    if current.get("source") != {
        "kind": "explicit-repository-owner-instruction-after-attempt-003-review",
        "user_message": OWNER_MESSAGE,
        "user_message_unicode_characters": 705,
        "user_message_utf8_bytes": 707,
        "user_message_sha256": "0703a9b36e383c093e3de9738e6a3d8b8001463856f937494a343e2bc1095f36",
        "user_message_terminal_newline": False,
        "user_message_trailing_ascii_spaces": 2,
        "capture_normalization": "none; preserves the two trailing ASCII spaces in the raw owner message",
    }:
        fail("corrected authorization source differs")
    if current.get("supersedes") != {
        "path": ATTEMPT004_AUTHORIZATION_V1.name,
        "bytes": IDS[ATTEMPT004_AUTHORIZATION_V1][0],
        "sha256": IDS[ATTEMPT004_AUTHORIZATION_V1][1],
        "semantic_sha256": "46bef255751494f2943fd3a4a372e737479f6987827c3b1412272c255c1149b4",
        "launchable": False,
    }:
        fail("corrected authorization supersession differs")
    correction = current.get("correction")
    if not isinstance(correction, dict) or correction.get("kind") != "verbatim-owner-message-transcription-correction-only":
        fail("corrected authorization correction record differs")
    for key, expected in {
        "authorized_scope_changed": False,
        "authorization_grant_changed": False,
        "new_transport_authority_granted": False,
        "new_wrapper_allowance_granted": False,
        "remote_action_performed_under_superseded_receipt": False,
        "removed_inserted_text": "transport-driver ",
        "restored_raw_trailing_ascii_spaces": 2,
        "corrected_user_message_unicode_characters": 705,
        "corrected_user_message_utf8_bytes": 707,
        "corrected_user_message_sha256": "0703a9b36e383c093e3de9738e6a3d8b8001463856f937494a343e2bc1095f36",
    }.items():
        if correction.get(key) != expected or type(correction.get(key)) is not type(expected):
            fail(f"corrected authorization field differs: {key}")
    old_core = dict(old)
    current_core = dict(current)
    old_core.pop("source")
    current_core.pop("source")
    current_core.pop("supersedes")
    current_core.pop("correction")
    if current_core != old_core:
        fail("non-provenance authorization scope changed")
    for key, expected in {
        "attempt": 4, "connection_attempts_exactly": 1, "wrapper_invocations_maximum": 1,
        "invoke_once_if_all_remote_prelaunch_checks_pass": True,
        "automatic_retry_authorized": False, "retry_within_attempt_authorized": False,
        "subsequent_manual_retry_authorized": False, "scope_expansion_authorized": False,
        "physical_wse3_execution_authorized": False, "automatic_cleanup_authorized": False,
        "preserve_attempt001_unchanged": True, "preserve_attempt002_unchanged": True,
        "preserve_attempt003_unchanged": True, "preserve_partial_attempt003_namespace": True,
        "gate_e_inventory_check_correction_only": True,
        "attempt003_transport_authority_consumed_before_attempt": True,
        "unused_attempt003_wrapper_allowance_reusable": False,
        "attempt004_transport_authority_newly_authorized": True,
        "attempt004_wrapper_allowance_is_fresh_not_reused": True,
        "newly_authorized_science_campaigns": 0,
        "new_owner_instruction_required_after_any_failure": True,
    }.items():
        if current.get(key) != expected or type(current.get(key)) is not type(expected):
            fail(f"authorization boundary differs: {key}")


def wrapped(payload: bytes) -> bytes:
    encoded = base64.b64encode(payload)
    return b"\n".join(encoded[offset:offset + 76] for offset in range(0, len(encoded), 76))


def build_template(source: bytes) -> bytes:
    candidate = replace_once(source, OLD_CONSTANTS, NEW_CONSTANTS, "corrected authorization constants")
    candidate = replace_once(candidate, OLD_WRITER, NEW_WRITER, "corrected authorization writer")
    recovered = replace_once(candidate, NEW_WRITER, OLD_WRITER, "reverse writer")
    recovered = replace_once(recovered, NEW_CONSTANTS, OLD_CONSTANTS, "reverse constants")
    if recovered != source:
        fail("template delta is not exactly reversible")
    if (len(candidate), digest(candidate)) != OUTPUT_TEMPLATE_ID:
        fail("predicted v2 template identity differs")
    return candidate


def materialize(template: bytes, payloads: dict[Path, bytes]) -> bytes:
    result = template
    replacements: list[tuple[bytes, bytes]] = []
    for path, marker in PAYLOAD_MARKERS.items():
        if result.count(marker) != 1:
            fail(f"payload marker cardinality differs: {path.name}")
        body = wrapped(payloads[path])
        replacements.append((marker, body))
        result = result.replace(marker, body, 1)
    if any(marker in result for marker in PAYLOAD_MARKERS.values()):
        fail("payload marker survived materialization")
    recovered = result
    for marker, body in reversed(replacements):
        if recovered.count(body) != 1:
            fail(f"payload body cardinality differs: {marker!r}")
        recovered = recovered.replace(body, marker, 1)
    if recovered != template:
        fail("reverse materialization differs")
    if (len(result), digest(result)) != OUTPUT_DRIVER_ID:
        fail("predicted v2 driver identity differs")
    return result


def validate_driver_delta(driver: bytes, source_driver: bytes, current_auth: bytes, old_auth: bytes) -> None:
    recovered = replace_once(driver, wrapped(current_auth), wrapped(old_auth), "reverse receipt payload")
    recovered = replace_once(recovered, NEW_WRITER.split(b"\n", 1)[0], OLD_WRITER.split(b"\n", 1)[0], "reverse materialized writer")
    recovered = replace_once(recovered, NEW_CONSTANTS, OLD_CONSTANTS, "reverse materialized constants")
    if recovered != source_driver:
        fail("materialized driver delta is not exactly reversible")
    if driver.count(IDS[ATTEMPT004_AUTHORIZATION][1].encode()) != 2:
        fail("corrected authorization binding count differs")
    if driver.count(IDS[ATTEMPT004_AUTHORIZATION_V1][1].encode()) != 0:
        fail("superseded authorization binding survived outside encoded provenance")


def bash_syntax(payload: bytes, label: str) -> None:
    completed = subprocess.run(
        [str(GIT_BASH), "--noprofile", "--norc", "-n", "-s"],
        input=payload, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode != 0 or completed.stdout or completed.stderr:
        fail(f"quiet Bash syntax check failed ({label}): rc={completed.returncode} stderr={completed.stderr!r}")


def validate_scope(template: bytes, source: bytes) -> None:
    wrapper_start = b'''WRAPPER_STARTED_UTC="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"'''
    wrapper_end = b'''PIPE_STATUSES=("${PIPESTATUS[@]}")'''
    left = source[source.index(wrapper_start):source.index(wrapper_end) + len(wrapper_end)]
    right = template[template.index(wrapper_start):template.index(wrapper_end) + len(wrapper_end)]
    if left != right:
        fail("wrapper invocation block changed")
    if template.count(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null') != 1:
        fail("wrapper invocation cardinality differs")
    if template.count(b"$'campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f\ncampaign-v4:d'") != 2:
        fail("corrected Gate-E inventory cardinality differs")
    for forbidden in (b"/usr/bin/rm", b"/bin/rm", b"/usr/bin/mv", b"/bin/mv", b"trap ", b"/usr/bin/ssh", b"/usr/bin/scp", b"/usr/bin/rsync", b"/usr/bin/curl", b"/usr/bin/wget"):
        if forbidden in template:
            fail(f"forbidden cleanup/network surface exists: {forbidden!r}")


def publish(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite output: {path}")
    with path.open("xb") as output:
        if output.write(payload) != len(payload):
            fail(f"short output write: {path}")
        output.flush()
        os.fsync(output.fileno())
    os.chmod(path, stat.S_IREAD)
    if not bool(getattr(path.lstat(), "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_READONLY):
        fail(f"published output is not read-only: {path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Build"), default="Audit")
    args = parser.parse_args()
    inputs = {path: stable_read(path, identity) for path, identity in IDS.items()}
    validate_authorization(inputs[ATTEMPT004_AUTHORIZATION], inputs[ATTEMPT004_AUTHORIZATION_V1])
    template = build_template(inputs[SOURCE_TEMPLATE])
    payloads = {path: inputs[path] for path in PAYLOAD_MARKERS}
    driver = materialize(template, payloads)
    validate_driver_delta(driver, inputs[SOURCE_DRIVER], inputs[ATTEMPT004_AUTHORIZATION], inputs[ATTEMPT004_AUTHORIZATION_V1])
    validate_scope(template, inputs[SOURCE_TEMPLATE])
    if b"\r" in template or b"\r" in driver or not template.endswith(b"\n") or not driver.endswith(b"\n"):
        fail("output newline contract differs")
    bash_syntax(template, "template")
    bash_syntax(driver, "materialized driver")
    print(
        "RUN002_ATTEMPT004_TRANSPORT_V2_BUILD_AUDIT_PASS "
        f"authorization={len(inputs[ATTEMPT004_AUTHORIZATION])}:{digest(inputs[ATTEMPT004_AUTHORIZATION])} "
        f"template={len(template)}:{digest(template)} driver={len(driver)}:{digest(driver)} "
        "payloads=11 delta_exact=true reverse_exact=true wrapper_unchanged=true bash_syntax=true network_used=false"
    )
    if args.mode == "Build":
        for output_path in (OUTPUT_TEMPLATE, OUTPUT_DRIVER):
            if output_path.exists() or output_path.is_symlink():
                fail(f"refusing to begin partial publication: {output_path}")
        publish(OUTPUT_TEMPLATE, template)
        publish(OUTPUT_DRIVER, driver)
        print("RUN002_ATTEMPT004_TRANSPORT_V2_BUILD_PUBLISHED outputs=2 read_only=true")


if __name__ == "__main__":
    main()
