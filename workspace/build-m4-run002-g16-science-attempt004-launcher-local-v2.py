#!/usr/bin/env python3
"""Construct and audit, but never execute, the corrected-receipt attempt-004 launcher."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import stat
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LEGACY_DRAFT_BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-launcher-local-v1.py"
SOURCE_LAUNCHER = ROOT / "m4-run002-g16-science-attempt003-launch-once-v1.py"
TRANSPORT_BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-local-v2.py"
TRANSPORT_HARNESS = ROOT / "m4-run002-g16-science-attempt004-transport-v2.local-harness.py"
TRANSPORT_TEMPLATE = ROOT / "m4-run002-g16-science-attempt004-driver-v2.template.sh"
TRANSPORT_DRIVER = ROOT / "m4-run002-g16-science-attempt004-driver-v2.materialized.sh"
AUTHORIZATION_BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-authorization-v2.py"
FLAWED_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v1.json"
AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v2.json"
OUTPUT_LAUNCHER = ROOT / "m4-run002-g16-science-attempt004-launch-once-v2.py"

LEGACY_DRAFT_BUILDER_ID = (56_578, "ca2a74c916803474cdd18a725a967f300a9e2dfc2f3400efc16d91eeb2ddc572")
SOURCE_LAUNCHER_ID = (38_130, "740e7070dc638a4316c8ee40d96f953f11f3bdfe11add5d2f1788079b5f9450a")
TRANSPORT_BUILDER_ID = (18_458, "7daf17c8e005c9e6503ad700956c5e6e713768ed384943152aca762c5af5d576")
TRANSPORT_HARNESS_ID = (17_411, "96c3b315d4cc53aa33bd3144d170b2985464c1760d95e19d806e749bac112cdc")
TRANSPORT_TEMPLATE_ID = (70_741, "668196c9da0ed29e41c3e650cb62fb275f558e7ea2cfa8f6ce784bd6fa9f3bef")
TRANSPORT_DRIVER_ID = (50_153_109, "6b8d74d977329fb4b0282f2f9b63823ce806f2cc87afb454a2487cdfa71e7a28")
AUTHORIZATION_BUILDER_ID = (10_555, "e230c775ba433287cfdbd2f47ca63d3732c9fb27c7c7f7e314d45164cf47aaac")
FLAWED_AUTHORIZATION_ID = (9_008, "5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc")
AUTHORIZATION_ID = (10_554, "cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db")
EXPECTED_LAUNCHER_ID = (53_919, "60a5cbc184d80ae4da0da00066fd5f19c1588a7eb3dc8e21a606ed267edfcf11")


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT004_LAUNCHER_V2_BUILDER_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    left = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    right = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if left != right or (len(payload), digest(payload)) != expected:
        fail(f"input identity/stability differs: {path}")
    return payload


def load_module(name: str, path: Path, payload: bytes):
    compile(payload, str(path), "exec")
    module = types.ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = None
    exec(compile(payload, str(path), "exec"), module.__dict__)
    return module


def replace_once(payload: bytes, old: bytes, new: bytes, label: str) -> bytes:
    count = payload.count(old)
    if count != 1:
        fail(f"replacement cardinality differs for {label}: {count}")
    return payload.replace(old, new, 1)


def replace_span(payload: bytes, start: bytes, end: bytes, replacement: bytes, label: str) -> bytes:
    if payload.count(start) != 1 or payload.count(end) != 1:
        fail(f"span anchor cardinality differs for {label}")
    first = payload.index(start)
    last = payload.index(end, first)
    if last <= first:
        fail(f"span ordering differs for {label}")
    return payload[:first] + replacement + payload[last:]


def derive_transport(builder_payload: bytes) -> tuple[bytes, bytes]:
    module = load_module("_attempt004_transport_v2_builder", TRANSPORT_BUILDER, builder_payload)
    inputs = {path: module.stable_read(path, identity) for path, identity in module.IDS.items()}
    module.validate_authorization(inputs[module.ATTEMPT004_AUTHORIZATION], inputs[module.ATTEMPT004_AUTHORIZATION_V1])
    template = module.build_template(inputs[module.SOURCE_TEMPLATE])
    payloads = {path: inputs[path] for path in module.PAYLOAD_MARKERS}
    driver = module.materialize(template, payloads)
    module.validate_driver_delta(driver, inputs[module.SOURCE_DRIVER], inputs[module.ATTEMPT004_AUTHORIZATION], inputs[module.ATTEMPT004_AUTHORIZATION_V1])
    module.validate_scope(template, inputs[module.SOURCE_TEMPLATE])
    if (len(template), digest(template)) != TRANSPORT_TEMPLATE_ID:
        fail("derived transport template identity differs")
    if (len(driver), digest(driver)) != TRANSPORT_DRIVER_ID:
        fail("derived transport driver identity differs")
    if stable_read(TRANSPORT_TEMPLATE, TRANSPORT_TEMPLATE_ID) != template:
        fail("published transport template differs from derivation")
    if stable_read(TRANSPORT_DRIVER, TRANSPORT_DRIVER_ID) != driver:
        fail("published transport driver differs from derivation")
    return template, driver


OWNER_BLOCK = '''OWNER_MESSAGE = (
    "I acknowledge that attempt-003 consumed its sole transport authorization but failed before the wrapper at the Gate-E installed-inventory check. "
    "I authorize exactly one manual attempt-004, using one SSH connection and no automatic or within-attempt retry, to read-only verify and preserve attempts 001–003, "
    "package the same exact frozen dataset and Gate-E archive into a fresh attempt-004 remote namespace using an offline-validated correction limited to that inventory check, "
    "and invoke the unchanged G16 Run002 wrapper at most once, only if all prelaunch checks pass, on the already authorized host. "
    "This authorizes no cleanup, scope expansion, additional science campaign, or physical WSE-3 execution." + "  "
)
'''.encode("utf-8")


AUTHORIZATION_FUNCTION = r'''def validate_authorization(payload: bytes, superseded_payload: bytes | None = None) -> None:
    record = strict_json(payload, "corrected attempt-004 authorization")
    if semantic_digest(record) != AUTHORIZATION_SEMANTIC_SHA256:
        fail("corrected attempt-004 authorization semantic digest differs")
    if record.get("schema") != "waferqeq.m4-run002-manual-transport-retry-authorization.v1" or record.get("version") != 1 or type(record.get("version")) is not int:
        fail("corrected attempt-004 authorization schema differs")
    if record.get("status") != "owner-manual-retry-authorized" or record.get("attempt") != 4 or type(record.get("attempt")) is not int:
        fail("corrected attempt-004 authorization attempt/status differs")
    quote = OWNER_MESSAGE.encode("utf-8")
    if (len(OWNER_MESSAGE), len(quote), sha256(quote)) != (705, 707, "0703a9b36e383c093e3de9738e6a3d8b8001463856f937494a343e2bc1095f36"):
        fail("corrected attempt-004 authorization quote identity differs")
    expected_source = {
        "kind": "explicit-repository-owner-instruction-after-attempt-003-review",
        "user_message": OWNER_MESSAGE,
        "user_message_unicode_characters": 705,
        "user_message_utf8_bytes": 707,
        "user_message_sha256": "0703a9b36e383c093e3de9738e6a3d8b8001463856f937494a343e2bc1095f36",
        "user_message_terminal_newline": False,
        "user_message_trailing_ascii_spaces": 2,
        "capture_normalization": "none; preserves the two trailing ASCII spaces in the raw owner message",
    }
    if record.get("source") != expected_source:
        fail("corrected attempt-004 authorization source differs")
    if record.get("supersedes") != {
        "path": ATTEMPT004_FLAWED_AUTHORIZATION.name,
        "bytes": A4_FLAWED_AUTHORIZATION_ID[0],
        "sha256": A4_FLAWED_AUTHORIZATION_ID[1],
        "semantic_sha256": "46bef255751494f2943fd3a4a372e737479f6987827c3b1412272c255c1149b4",
        "launchable": False,
    }:
        fail("corrected attempt-004 authorization supersession differs")
    correction = record.get("correction")
    if not isinstance(correction, dict) or correction.get("kind") != "verbatim-owner-message-transcription-correction-only":
        fail("corrected attempt-004 authorization correction record differs")
    correction_required = {
        "authorized_scope_changed": False, "authorization_grant_changed": False,
        "new_transport_authority_granted": False, "new_wrapper_allowance_granted": False,
        "remote_action_performed_under_superseded_receipt": False,
        "removed_inserted_text": "transport-driver ", "restored_raw_trailing_ascii_spaces": 2,
        "corrected_user_message_unicode_characters": 705,
        "corrected_user_message_utf8_bytes": 707,
        "corrected_user_message_sha256": "0703a9b36e383c093e3de9738e6a3d8b8001463856f937494a343e2bc1095f36",
    }
    for key, expected in correction_required.items():
        if correction.get(key) != expected or type(correction.get(key)) is not type(expected):
            fail(f"corrected attempt-004 authorization correction field differs: {key}")
    required = {
        "authorized_remote_namespace_tag": "run002-a2-0cd4f62da6f2-science-v4",
        "connection_attempts_exactly": 1, "wrapper_invocations_maximum": 1,
        "invoke_once_if_all_remote_prelaunch_checks_pass": True,
        "read_only_verify_attempts": [1, 2, 3],
        "preserve_attempt001_unchanged": True, "preserve_attempt002_unchanged": True,
        "preserve_attempt003_unchanged": True, "preserve_partial_attempt003_namespace": True,
        "gate_e_inventory_check_correction_only": True,
        "automatic_retry_authorized": False, "retry_within_attempt_authorized": False,
        "subsequent_manual_retry_authorized": False, "manual_retry_authorized": True,
        "scope_expansion_authorized": False, "physical_wse3_execution_authorized": False,
        "fresh_remote_namespace_required": True,
        "attempt003_transport_authority_consumed_before_attempt": True,
        "unused_attempt003_wrapper_allowance_reusable": False,
        "attempt004_transport_authority_newly_authorized": True,
        "attempt004_wrapper_allowance_is_fresh_not_reused": True,
        "science_campaign_consumed_by_attempt003": False,
        "current_remote_campaign_state_pre_attempt004": "unobserved",
        "science_campaign_current_remote_state_must_be_verified_preflight": True,
        "existing_one_shot_science_campaign_may_be_used_if_preflight_reestablishes_absence": True,
        "science_campaigns_maximum": 1, "newly_authorized_science_campaigns": 0,
        "automatic_cleanup_authorized": False,
        "new_owner_instruction_required_after_any_failure": True,
    }
    for key, expected in required.items():
        if record.get(key) != expected or type(record.get(key)) is not type(expected):
            fail(f"corrected attempt-004 authorization field differs: {key}")
    expected_chain = {
        "attempt001_failure_closure": {"path": ATTEMPT001_CLOSURE.name, "bytes": A1_CLOSURE_ID[0], "sha256": A1_CLOSURE_ID[1]},
        "attempt002_authorization": {"path": ATTEMPT002_AUTHORIZATION.name, "bytes": A2_AUTHORIZATION_ID[0], "sha256": A2_AUTHORIZATION_ID[1]},
        "attempt002_failure_closure": {"path": ATTEMPT002_CLOSURE.name, "bytes": A2_CLOSURE_ID[0], "sha256": A2_CLOSURE_ID[1]},
        "attempt003_authorization": {"path": ATTEMPT003_AUTHORIZATION.name, "bytes": A3_AUTHORIZATION_ID[0], "sha256": A3_AUTHORIZATION_ID[1]},
        "attempt003_launch_capture": {"path": ATTEMPT003_CAPTURE.name, "bytes": A3_CAPTURE_ID[0], "sha256": A3_CAPTURE_ID[1]},
        "attempt003_stdout": {"path": ATTEMPT003_STDOUT.name, "bytes": A3_STDOUT_ID[0], "sha256": A3_STDOUT_ID[1]},
        "attempt003_stderr": {"path": ATTEMPT003_STDERR.name, "bytes": A3_STDERR_ID[0], "sha256": A3_STDERR_ID[1]},
        "attempt003_failure_closure": {"path": ATTEMPT003_CLOSURE.name, "bytes": A3_CLOSURE_ID[0], "sha256": A3_CLOSURE_ID[1]},
        "attempt003_failure_closure_verifier": {"path": ATTEMPT003_VERIFIER.name, "bytes": A3_VERIFIER_ID[0], "sha256": A3_VERIFIER_ID[1]},
    }
    if record.get("authorization_chain") != expected_chain:
        fail("corrected attempt-004 authorization chain differs")
    expected_dataset = [
        {"path": f"data/generated/lammps-reaxff-cho105-exact-v1/{name}", "bytes": INPUTS[DATASET / name][0], "sha256": INPUTS[DATASET / name][1]}
        for name in ("arrays.npz", "manifest.json", "source-evidence.npz")
    ]
    if record.get("transport_payloads") != {
        "dataset_files": expected_dataset,
        "gate_e_archive": {"path": "evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz", "bytes": INPUTS[GATE_E][0], "sha256": INPUTS[GATE_E][1]},
        "checkout_external_files_exactly": 4, "identical_to_attempt003_frozen_payloads": True,
    }:
        fail("corrected attempt-004 transport payload custody differs")
    if record.get("endpoint") != {**EXPECTED_ENDPOINT, "machine_id_bytes": 33, "machine_id_sha256": "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"}:
        fail("corrected attempt-004 endpoint custody differs")
    if superseded_payload is not None:
        superseded = strict_json(superseded_payload, "superseded attempt-004 authorization")
        old_core = dict(superseded)
        current_core = dict(record)
        old_core.pop("source")
        current_core.pop("source")
        current_core.pop("supersedes")
        current_core.pop("correction")
        if current_core != old_core:
            fail("corrected receipt changed non-provenance authorization scope")


'''.encode("ascii")


def corrected_launcher(legacy, source: bytes) -> bytes:
    candidate = legacy.build_launcher(source)
    replacements = (
        (b'm4-run002-g16-science-attempt004-driver-v1.materialized.sh', b'm4-run002-g16-science-attempt004-driver-v2.materialized.sh', "driver path"),
        (b'm4-run002-g16-science-attempt004-driver-v1.template.sh', b'm4-run002-g16-science-attempt004-driver-v2.template.sh', "template path"),
        (b'build-m4-run002-g16-science-attempt004-local-v1.py', b'build-m4-run002-g16-science-attempt004-local-v2.py', "transport builder path"),
        (b'm4-run002-g16-science-attempt004-transport-v1.local-harness.py', b'm4-run002-g16-science-attempt004-transport-v2.local-harness.py', "transport harness path"),
        (b'm4-run002-g16-science-attempt004-stdout-v1.bin', b'm4-run002-g16-science-attempt004-stdout-v2.bin', "stdout path"),
        (b'm4-run002-g16-science-attempt004-stderr-v1.bin', b'm4-run002-g16-science-attempt004-stderr-v2.bin', "stderr path"),
        (b'm4-run002-g16-science-attempt004-launch-capture-v1.json', b'm4-run002-g16-science-attempt004-launch-capture-v2.json', "capture path"),
        (b'm4-run002-g16-science-attempt004-evidence-v1.tar.gz', b'm4-run002-g16-science-attempt004-evidence-v2.tar.gz', "evidence path"),
        (b'(50_151_020, "fcecd56925974a715a9f68ca04a996dddb963aa331c167e21037543a4264303d", True)', b'(50_153_109, "6b8d74d977329fb4b0282f2f9b63823ce806f2cc87afb454a2487cdfa71e7a28", True)', "driver identity"),
        (b'(70_739, "e13040437a365bce26afd09ea0ed9c5eaf8c7f797332fac9366f656f86005982", True)', b'(70_741, "668196c9da0ed29e41c3e650cb62fb275f558e7ea2cfa8f6ce784bd6fa9f3bef", True)', "template identity"),
        (b'(38_008, "4b9f1e0e880071991ef881ac7d978397b7919b1482bc6bca24c22773e5f71f30", True)', b'(18_458, "7daf17c8e005c9e6503ad700956c5e6e713768ed384943152aca762c5af5d576", True)', "transport builder identity"),
        (b'(16_517, "46f50498ae8db89f3b0ae4d6d26cd40e7dbbc6c0a14bc43904256aad07e6112c", True)', b'(17_411, "96c3b315d4cc53aa33bd3144d170b2985464c1760d95e19d806e749bac112cdc", True)', "transport harness identity"),
        (b'AUTHORIZATION_SEMANTIC_SHA256 = "46bef255751494f2943fd3a4a372e737479f6987827c3b1412272c255c1149b4"', b'AUTHORIZATION_SEMANTIC_SHA256 = "98d73fb590a5f8ad51ff7ecbd46fe7d86e416ebabcd46b5c9ad61490940bfdc1"', "authorization semantic identity"),
        (b'validate_authorization(payloads[ATTEMPT004_AUTHORIZATION])', b'validate_authorization(payloads[ATTEMPT004_AUTHORIZATION], payloads[ATTEMPT004_FLAWED_AUTHORIZATION])', "local authorization validation"),
        (b'            "attempt004_authorization_sha256": A4_AUTHORIZATION_ID[1],', b'            "attempt004_superseded_authorization_sha256": A4_FLAWED_AUTHORIZATION_ID[1],\n            "attempt004_authorization_builder_sha256": A4_AUTHORIZATION_BUILDER_ID[1],\n            "attempt004_authorization_sha256": A4_AUTHORIZATION_ID[1],', "capture corrected authority chain"),
    )
    for old, new, label in replacements:
        candidate = replace_once(candidate, old, new, label)
    candidate = replace_once(
        candidate,
        b'ATTEMPT004_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v1.json"',
        b'ATTEMPT004_FLAWED_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v1.json"\nATTEMPT004_AUTHORIZATION_BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-authorization-v2.py"\nATTEMPT004_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v2.json"',
        "corrected authorization paths",
    )
    candidate = replace_once(
        candidate,
        b'    ATTEMPT004_AUTHORIZATION: (9_008, "5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc", True),',
        b'    ATTEMPT004_FLAWED_AUTHORIZATION: (9_008, "5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc", True),\n    ATTEMPT004_AUTHORIZATION_BUILDER: (10_555, "e230c775ba433287cfdbd2f47ca63d3732c9fb27c7c7f7e314d45164cf47aaac", True),\n    ATTEMPT004_AUTHORIZATION: (10_554, "cc9f5b0c178097f4f62d84ee169b2f7d80c5dd966bd9f9e9ddedc6a708c105db", True),',
        "corrected authorization input identities",
    )
    candidate = replace_once(
        candidate,
        b'A4_AUTHORIZATION_ID = INPUTS[ATTEMPT004_AUTHORIZATION][:2]',
        b'A4_FLAWED_AUTHORIZATION_ID = INPUTS[ATTEMPT004_FLAWED_AUTHORIZATION][:2]\nA4_AUTHORIZATION_BUILDER_ID = INPUTS[ATTEMPT004_AUTHORIZATION_BUILDER][:2]\nA4_AUTHORIZATION_ID = INPUTS[ATTEMPT004_AUTHORIZATION][:2]',
        "corrected authorization derived identities",
    )
    candidate = replace_span(
        candidate, b"OWNER_MESSAGE = (\n", b"PRIMARY_STATUS_KEYS = {\n", OWNER_BLOCK, "owner message",
    )
    candidate = replace_span(
        candidate,
        b"def validate_authorization(payload: bytes) -> None:\n",
        b"def validate_prior_chain(payloads: dict[Path, bytes]) -> None:\n",
        AUTHORIZATION_FUNCTION,
        "corrected authorization validator",
    )
    if candidate.count(AUTHORIZATION_ID[1].encode()) != 1 or FLAWED_AUTHORIZATION_ID[1].encode() not in candidate:
        fail("corrected/superseded authorization custody did not survive")
    if b"transport-driver correction limited" in candidate:
        fail("superseded owner-message insertion survived")
    return candidate


def audit_candidate(legacy, payload: bytes) -> None:
    legacy.audit_candidate(payload)
    tree = ast.parse(payload, filename=OUTPUT_LAUNCHER.name)
    text = payload.decode("utf-8")
    if text.count("subprocess.Popen(") != 1 or text.count("process.communicate(input=driver)") != 1:
        fail("one-process/one-communicate boundary differs")
    if "shell=False" not in text or text.count("ConnectionAttempts=1") != 2:
        fail("SSH single-attempt/shell boundary differs")
    if any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) and node.func.value.id == "subprocess" and node.func.attr != "Popen" for node in ast.walk(tree)):
        fail("alternate subprocess call present")
    if EXPECTED_LAUNCHER_ID is not None and (len(payload), digest(payload)) != EXPECTED_LAUNCHER_ID:
        fail("launcher identity differs from sealed expectation")


def publish(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite output: {path}")
    with path.open("xb") as output:
        if output.write(payload) != len(payload):
            fail(f"short output write: {path}")
        output.flush()
        os.fsync(output.fileno())
    os.chmod(path, stat.S_IREAD)
    metadata = path.lstat()
    if not bool(getattr(metadata, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_READONLY):
        fail(f"published launcher is not read-only: {path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Build"), default="Audit")
    args = parser.parse_args()
    legacy_payload = stable_read(LEGACY_DRAFT_BUILDER, LEGACY_DRAFT_BUILDER_ID)
    source = stable_read(SOURCE_LAUNCHER, SOURCE_LAUNCHER_ID)
    transport_builder_payload = stable_read(TRANSPORT_BUILDER, TRANSPORT_BUILDER_ID)
    stable_read(TRANSPORT_HARNESS, TRANSPORT_HARNESS_ID)
    stable_read(AUTHORIZATION_BUILDER, AUTHORIZATION_BUILDER_ID)
    stable_read(FLAWED_AUTHORIZATION, FLAWED_AUTHORIZATION_ID)
    stable_read(AUTHORIZATION, AUTHORIZATION_ID)
    template, driver = derive_transport(transport_builder_payload)
    legacy = load_module("_obsolete_attempt004_launcher_builder", LEGACY_DRAFT_BUILDER, legacy_payload)
    candidate = corrected_launcher(legacy, source)
    audit_candidate(legacy, candidate)
    print(
        "RUN002_ATTEMPT004_LAUNCHER_V2_BUILD_AUDIT_PASS "
        f"source={len(source)}:{digest(source)} candidate={len(candidate)}:{digest(candidate)} "
        f"authorization={AUTHORIZATION_ID[0]}:{AUTHORIZATION_ID[1]} "
        f"transport_template={len(template)}:{digest(template)} "
        f"transport_driver={len(driver)}:{digest(driver)} "
        "popen=1 communicate=1 network_used=false process_started=false outputs_created=false"
    )
    if args.mode == "Build":
        if EXPECTED_LAUNCHER_ID is None:
            fail("launcher identity has not been pinned after offline audit")
        publish(OUTPUT_LAUNCHER, candidate)
        print("RUN002_ATTEMPT004_LAUNCHER_V2_BUILD_PUBLISHED outputs=1 read_only=true")


if __name__ == "__main__":
    main()
