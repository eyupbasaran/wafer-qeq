#!/usr/bin/env python3
"""OBSOLETE DRAFT: pinned to the superseded attempt-004 v1 authorization receipt."""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import json
import os
import stat
import sys
import types
from pathlib import Path


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
SOURCE_LAUNCHER = ROOT / "m4-run002-g16-science-attempt003-launch-once-v1.py"
TRANSPORT_BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-local-v1.py"
TRANSPORT_HARNESS = ROOT / "m4-run002-g16-science-attempt004-transport-v1.local-harness.py"
OUTPUT_LAUNCHER = ROOT / "m4-run002-g16-science-attempt004-launch-once-v1.py"

SOURCE_LAUNCHER_ID = (38_130, "740e7070dc638a4316c8ee40d96f953f11f3bdfe11add5d2f1788079b5f9450a")
TRANSPORT_BUILDER_ID = (38_008, "4b9f1e0e880071991ef881ac7d978397b7919b1482bc6bca24c22773e5f71f30")
TRANSPORT_HARNESS_ID = (16_517, "46f50498ae8db89f3b0ae4d6d26cd40e7dbbc6c0a14bc43904256aad07e6112c")
TRANSPORT_TEMPLATE_ID = (70_739, "e13040437a365bce26afd09ea0ed9c5eaf8c7f797332fac9366f656f86005982")
TRANSPORT_DRIVER_ID = (50_151_020, "fcecd56925974a715a9f68ca04a996dddb963aa331c167e21037543a4264303d")
OBSOLETE_REASON = "superseded A4 v1 receipt inserted a word absent from the owner's exact authorization"


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT004_LAUNCHER_BUILDER_ERROR: {message}")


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


def replace_once(payload: bytes, old: bytes, new: bytes, label: str) -> bytes:
    if payload.count(old) != 1:
        fail(f"replacement cardinality differs for {label}: {payload.count(old)}")
    return payload.replace(old, new, 1)


def replace_span(payload: bytes, start: bytes, end: bytes, replacement: bytes, label: str) -> bytes:
    if payload.count(start) != 1 or payload.count(end) != 1:
        fail(f"span anchor cardinality differs for {label}")
    first = payload.index(start)
    last = payload.index(end, first)
    if last <= first:
        fail(f"span ordering differs for {label}")
    return payload[:first] + replacement + payload[last:]


def load_transport_builder(payload: bytes):
    compile(payload, str(TRANSPORT_BUILDER), "exec")
    module = types.ModuleType("_attempt004_transport_builder")
    module.__file__ = str(TRANSPORT_BUILDER)
    module.__package__ = None
    exec(compile(payload, str(TRANSPORT_BUILDER), "exec"), module.__dict__)
    return module


def derive_transport(builder_payload: bytes) -> tuple[bytes, bytes]:
    module = load_transport_builder(builder_payload)
    payloads = {path: module.stable_read(path, identity) for path, identity in module.IDS.items()}
    module.validate_authorization(payloads[module.ATTEMPT004_AUTHORIZATION])
    template = module.build_template(payloads[module.SOURCE_TEMPLATE], payloads)
    driver = module.materialize(template, payloads)
    if (len(template), digest(template)) != TRANSPORT_TEMPLATE_ID:
        fail("derived transport template identity differs")
    if (len(driver), digest(driver)) != TRANSPORT_DRIVER_ID:
        fail("derived transport driver identity differs")
    return template, driver


CONSTANTS = r'''ROOT = Path(__file__).resolve().parent
DRIVER = ROOT / "m4-run002-g16-science-attempt004-driver-v1.materialized.sh"
TEMPLATE = ROOT / "m4-run002-g16-science-attempt004-driver-v1.template.sh"
GENERATOR = ROOT / "build-m4-run002-g16-science-attempt004-local-v1.py"
TRANSPORT_HARNESS = ROOT / "m4-run002-g16-science-attempt004-transport-v1.local-harness.py"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
ATTEMPT001_CLOSURE = ROOT / "m4_run002_g16_science_attempt001_missing_dataset_failure_closure_v1.json"
ATTEMPT002_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt002_manual_retry_authorization_v1.json"
ATTEMPT002_CLOSURE = ROOT / "m4_run002_g16_science_attempt002_missing_gate_e_archive_failure_closure_v1.json"
ATTEMPT003_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt003_manual_retry_authorization_v1.json"
ATTEMPT003_STDOUT = ROOT / "m4-run002-g16-science-attempt003-stdout-v1.bin"
ATTEMPT003_STDERR = ROOT / "m4-run002-g16-science-attempt003-stderr-v1.bin"
ATTEMPT003_CAPTURE = ROOT / "m4-run002-g16-science-attempt003-launch-capture-v1.json"
ATTEMPT003_CLOSURE = ROOT / "m4_run002_g16_science_attempt003_gate_e_inventory_order_failure_closure_v1.json"
ATTEMPT003_VERIFIER = ROOT / "verify_m4_run002_g16_science_attempt003_failure_closure_v1.py"
ATTEMPT003_LAUNCHER = ROOT / "m4-run002-g16-science-attempt003-launch-once-v1.py"
ATTEMPT004_AUTHORIZATION = ROOT / "m4_run002_g16_science_attempt004_manual_retry_authorization_v1.json"
PEM = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
REPO = ROOT / "wafer-qeq-m4"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
GATE_E = REPO / "evidence" / "gate-e" / "campaign-v4" / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
Q7 = REPO / "provenance" / "qualifications" / "m4_sparse_multicast_run002_preactivation_v7.json"
RECEIPT = REPO / "provenance" / "protocol_freezes" / "m4_sparse_multicast_run002_activation_repair_v1.json"
WRAPPER = REPO / "experiments" / "006_cho105_sparse_wse" / "commands_m4_sparse_multicast_run002.sh"
GATE = REPO / "experiments" / "006_cho105_sparse_wse" / "m4_run002_activation_gate.py"
SSH = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")

RAW_STDOUT = ROOT / "m4-run002-g16-science-attempt004-stdout-v1.bin"
RAW_STDERR = ROOT / "m4-run002-g16-science-attempt004-stderr-v1.bin"
CAPTURE = ROOT / "m4-run002-g16-science-attempt004-launch-capture-v1.json"
EVIDENCE = ROOT / "m4-run002-g16-science-attempt004-evidence-v1.tar.gz"

INPUTS = {
    DRIVER: (50_151_020, "fcecd56925974a715a9f68ca04a996dddb963aa331c167e21037543a4264303d", True),
    TEMPLATE: (70_739, "e13040437a365bce26afd09ea0ed9c5eaf8c7f797332fac9366f656f86005982", True),
    GENERATOR: (38_008, "4b9f1e0e880071991ef881ac7d978397b7919b1482bc6bca24c22773e5f71f30", True),
    TRANSPORT_HARNESS: (16_517, "46f50498ae8db89f3b0ae4d6d26cd40e7dbbc6c0a14bc43904256aad07e6112c", True),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57", True),
    KNOWN_HOSTS: (94, "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2", True),
    ATTEMPT001_CLOSURE: (4_128, "ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284", True),
    ATTEMPT002_AUTHORIZATION: (1_418, "c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41", True),
    ATTEMPT002_CLOSURE: (5_287, "eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32", True),
    ATTEMPT003_AUTHORIZATION: (4_965, "b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804", True),
    ATTEMPT003_STDOUT: (182, "df0451430b81a5294819bdff4349b83c8244750c9bd343c99bb0efabff0b3082", True),
    ATTEMPT003_STDERR: (64, "ac2ac3c7986bc93b40af419b774be6602e826f804b7c1546341cb878069fa912", True),
    ATTEMPT003_CAPTURE: (8_581, "98fd8f6ee1875319922c1260ac75f2da9b9d101fe15874cde2ef0e8e17fbac30", True),
    ATTEMPT003_CLOSURE: (10_929, "d16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54", True),
    ATTEMPT003_VERIFIER: (37_951, "be640e7ea8a69735af5f4cbbe6644d514ef1d1c027c289b0922810845adcc47a", True),
    ATTEMPT003_LAUNCHER: (38_130, "740e7070dc638a4316c8ee40d96f953f11f3bdfe11add5d2f1788079b5f9450a", True),
    ATTEMPT004_AUTHORIZATION: (9_008, "5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc", True),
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
EVIDENCE_BEGIN = b"RUN002_EVIDENCE_BEGIN\n"
EVIDENCE_END = b"RUN002_EVIDENCE_END\n"
EXPECTED_CAMPAIGN = "/home/ubuntu/wafer-qeq-m4-run002-a2-0cd4f62da6f2-science-v4/results/m4-v2-run-002"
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
A3_STDOUT_ID = INPUTS[ATTEMPT003_STDOUT][:2]
A3_STDERR_ID = INPUTS[ATTEMPT003_STDERR][:2]
A3_CAPTURE_ID = INPUTS[ATTEMPT003_CAPTURE][:2]
A3_CLOSURE_ID = INPUTS[ATTEMPT003_CLOSURE][:2]
A3_VERIFIER_ID = INPUTS[ATTEMPT003_VERIFIER][:2]
A4_AUTHORIZATION_ID = INPUTS[ATTEMPT004_AUTHORIZATION][:2]
AUTHORIZATION_SEMANTIC_SHA256 = "46bef255751494f2943fd3a4a372e737479f6987827c3b1412272c255c1149b4"
OWNER_MESSAGE = (
    "I acknowledge that attempt-003 consumed its sole transport authorization but failed before the wrapper at the Gate-E installed-inventory check. "
    "I authorize exactly one manual attempt-004, using one SSH connection and no automatic or within-attempt retry, to read-only verify and preserve attempts 001–003, "
    "package the same exact frozen dataset and Gate-E archive into a fresh attempt-004 remote namespace using an offline-validated transport-driver correction limited to that inventory check, "
    "and invoke the unchanged G16 Run002 wrapper at most once, only if all prelaunch checks pass, on the already authorized host. "
    "This authorizes no cleanup, scope expansion, additional science campaign, or physical WSE-3 execution."
)
PRIMARY_STATUS_KEYS = {
    "schema", "version", "wrapper_exit_status", "transport_postvalidation_status",
    "preflight_utc", "wrapper_started_utc", "wrapper_ended_utc", "endpoint",
    "repository", "bundle", "preserved_qualification_state", "one_connection",
    "connections_this_attempt", "transport_attempt", "manual_retry_performed",
    "attempt004_transport_authority_consumed", "prior_attempt_number",
    "prior_attempt_driver_exit_status", "prior_attempt_wrapper_invocations",
    "prior_attempt_wrapper_exit_status", "prior_attempt_preclaim", "attempt001_preclaim",
    "attempt002_preclaim", "attempt003_preclaim_preparation_failure",
    "attempt003_transport_authority_consumed", "unused_attempt003_wrapper_allowance_reusable",
    "automatic_retry_performed", "retry_performed_within_attempt", "retry_performed",
    "campaign_namespace_preserved_remote", "full_campaign_preserved_remote",
    "campaign_path", "selection_policy",
}
FALLBACK_STATUS_KEYS = PRIMARY_STATUS_KEYS | {"primary_archive_builder_exit_status"}

'''.encode("utf-8")


AUTHORIZATION_FUNCTIONS = r'''def semantic_digest(record: object) -> str:
    encoded = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return sha256(encoded)


def validate_authorization(payload: bytes) -> None:
    record = strict_json(payload, "attempt-004 authorization")
    if semantic_digest(record) != AUTHORIZATION_SEMANTIC_SHA256:
        fail("attempt-004 authorization semantic digest differs")
    if record.get("schema") != "waferqeq.m4-run002-manual-transport-retry-authorization.v1" or record.get("version") != 1 or type(record.get("version")) is not int:
        fail("attempt-004 authorization schema differs")
    if record.get("status") != "owner-manual-retry-authorized" or record.get("attempt") != 4 or type(record.get("attempt")) is not int:
        fail("attempt-004 authorization attempt/status differs")
    if record.get("source") != {"kind": "explicit-repository-owner-instruction-after-attempt-003-review", "user_message": OWNER_MESSAGE}:
        fail("attempt-004 authorization quote differs")
    quote = OWNER_MESSAGE.encode("utf-8")
    if (len(quote), sha256(quote)) != (722, "345a0003152514f53879c38b11e48dc044de6a890ed6aaeb938bd54be94631af"):
        fail("attempt-004 authorization quote identity differs")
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
            fail(f"attempt-004 authorization field differs: {key}")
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
        fail("attempt-004 authorization chain differs")
    expected_dataset = [
        {"path": f"data/generated/lammps-reaxff-cho105-exact-v1/{name}", "bytes": INPUTS[DATASET / name][0], "sha256": INPUTS[DATASET / name][1]}
        for name in ("arrays.npz", "manifest.json", "source-evidence.npz")
    ]
    if record.get("transport_payloads") != {
        "dataset_files": expected_dataset,
        "gate_e_archive": {"path": "evidence/gate-e/campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz", "bytes": INPUTS[GATE_E][0], "sha256": INPUTS[GATE_E][1]},
        "checkout_external_files_exactly": 4, "identical_to_attempt003_frozen_payloads": True,
    }:
        fail("attempt-004 transport payload custody differs")
    if record.get("endpoint") != {**EXPECTED_ENDPOINT, "machine_id_bytes": 33, "machine_id_sha256": "b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968"}:
        fail("attempt-004 endpoint custody differs")


def validate_prior_chain(payloads: dict[Path, bytes]) -> None:
    stdout_exact = b"RUN002_SCIENCE_ATTEMPT003_PREFLIGHT_OK utc=2026-09-03T08:58:08Z old_state=e0d9842bda860292d5e023cfbafa0f74e4a435bd9ddf03a2e6b4e7d8f3764867 home_free_kib=9749764 tmp_free_kib=9749764\n"
    stderr_exact = b"RUN002_SCIENCE_DRIVER_ERROR: installed Gate-E inventory differs\n"
    if payloads[ATTEMPT003_STDOUT] != stdout_exact or payloads[ATTEMPT003_STDERR] != stderr_exact:
        fail("attempt-003 raw terminal observations differ")
    capture = strict_json(payloads[ATTEMPT003_CAPTURE], "attempt-003 capture")
    if capture.get("transport_attempt") != 3 or type(capture.get("transport_attempt")) is not int:
        fail("attempt-003 capture attempt differs")
    exact_capture = {
        "status": "ssh-process-completed", "manual_retry_performed": True,
        "automatic_retry_performed": False, "retry_performed_within_attempt": False,
        "retry_performed": False, "connection_processes_started": 1,
        "attempt003_transport_authority_consumed": True, "exit_code": 1,
        "launcher_exception": None, "process_still_running_after_exception_wait": False,
    }
    for key, expected in exact_capture.items():
        if capture.get(key) != expected or type(capture.get(key)) is not type(expected):
            fail(f"attempt-003 capture field differs: {key}")
    if capture.get("stdin", {}).get("remote_full_consumption_proven") is not False:
        fail("attempt-003 capture remote-consumption boundary differs")
    if capture.get("stdout", {}).get("sha256") != A3_STDOUT_ID[1] or capture.get("stderr", {}).get("sha256") != A3_STDERR_ID[1]:
        fail("attempt-003 capture stream custody differs")
    closure = strict_json(payloads[ATTEMPT003_CLOSURE], "attempt-003 closure")
    if closure.get("attempt", {}).get("number") != 3 or closure.get("attempt", {}).get("wrapper_invocations") != 0 or closure.get("attempt", {}).get("wrapper_exit_code") is not None:
        fail("attempt-003 closure wrapper boundary differs")
    if closure.get("failure", {}).get("class") != "transport-driver-gate-e-installed-inventory-sort-order-assertion-defect":
        fail("attempt-003 closure failure differs")
    authority = closure.get("authority")
    if not isinstance(authority, dict) or authority.get("transport_attempt003_authority_consumed") is not True or authority.get("unused_attempt003_wrapper_allowance_reusable") is not False or authority.get("one_shot_science_campaign_consumed_by_attempt003") is not False:
        fail("attempt-003 closure authority differs")
    a3_auth = strict_json(payloads[ATTEMPT003_AUTHORIZATION], "attempt-003 authorization")
    if a3_auth.get("attempt") != 3 or a3_auth.get("automatic_retry_authorized") is not False:
        fail("attempt-003 authorization differs")


'''.encode("utf-8")


AUDIT_FUNCTION = r'''def audit() -> tuple[bytes, dict[str, dict[str, object]], list[str]]:
    now = dt.datetime.now(dt.timezone.utc)
    if not (dt.datetime(2026, 9, 2, tzinfo=dt.timezone.utc) <= now < dt.datetime(2026, 9, 5, tzinfo=dt.timezone.utc)):
        fail("local UTC is outside the authorized September 2-4 window")
    identities: dict[str, dict[str, object]] = {}
    payloads: dict[Path, bytes] = {}
    for path in INPUTS:
        payload, identity = authenticate(path)
        identities[path.name] = identity
        payloads[path] = payload
    validate_authorization(payloads[ATTEMPT004_AUTHORIZATION])
    validate_prior_chain(payloads)
    if payloads[KNOWN_HOSTS] != KNOWN_HOSTS_LINE:
        fail("known-hosts content differs")
    ssh_meta = SSH.lstat()
    ssh_payload = stable_read(SSH)
    if not stat.S_ISREG(ssh_meta.st_mode) or (len(ssh_payload), sha256(ssh_payload)) != SSH_IDENTITY:
        fail("ssh.exe identity differs")
    driver = payloads[DRIVER]
    if b"\r" in driver or not driver.endswith(b"\n"):
        fail("driver newline contract differs")
    if re.search(rb"__RUN002_[A-Z0-9_]+_PAYLOAD__", driver):
        fail("driver still contains an embedded-payload marker")
    if driver.count(b"readonly TAG='run002-a2-0cd4f62da6f2-science-v4'") != 1:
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


'''.encode("ascii")


EXTRACT_FUNCTION = r'''def extract_evidence(stdout: bytes) -> tuple[bytes, int, int]:
    if stdout.count(EVIDENCE_BEGIN) != 1 or stdout.count(EVIDENCE_END) != 1:
        fail("terminal evidence delimiter count differs")
    begin = stdout.index(EVIDENCE_BEGIN)
    end = stdout.index(EVIDENCE_END, begin + len(EVIDENCE_BEGIN))
    body = stdout[begin + len(EVIDENCE_BEGIN):end]
    match = re.fullmatch(
        rb"EVIDENCE_BYTES=([1-9][0-9]*)\n"
        rb"EVIDENCE_SHA256=([0-9a-f]{64})\n"
        rb"EVIDENCE_BASE64=([A-Za-z0-9+/]+={0,2})\n",
        body,
    )
    if match is None:
        fail("terminal evidence metadata/body differs")
    prefix = stdout[:begin]
    header = re.search(
        rb"RUN002_WRAPPER_EXIT_STATUS=([0-9]+)\n"
        rb"RUN002_TRANSPORT_POSTVALIDATION_STATUS=([0-9]+)\n\Z",
        prefix,
    )
    if header is None:
        fail("terminal evidence status header is absent or non-adjacent")
    for token in (b"RUN002_WRAPPER_EXIT_STATUS=", b"RUN002_TRANSPORT_POSTVALIDATION_STATUS="):
        if stdout.count(token) != 1:
            fail("terminal evidence status token count differs")
    trailer = stdout[end + len(EVIDENCE_END):]
    if trailer and not TERMINAL_MARKER.startswith(trailer):
        fail("unexpected bytes follow terminal evidence frame")
    expected_bytes_raw, expected_sha_raw, encoded = match.groups()
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as exc:
        fail(f"terminal evidence base64 is invalid: {exc}")
    expected_bytes = int(expected_bytes_raw)
    if len(payload) != expected_bytes or sha256(payload) != expected_sha_raw.decode("ascii"):
        fail("terminal evidence identity differs")
    wrapper_status = int(header.group(1))
    transport_status = int(header.group(2))
    if wrapper_status > 255 or transport_status > 255:
        fail("terminal evidence status is outside the shell-exit domain")
    return payload, wrapper_status, transport_status


'''.encode("ascii")


AUTHORITY_FUNCTION = r'''def validate_embedded_authority(members: dict[str, bytes]) -> None:
    expected = {
        "transport/attempt001-failure-closure.json": A1_CLOSURE_ID,
        "transport/attempt002-manual-retry-authorization.json": A2_AUTHORIZATION_ID,
        "transport/attempt002-failure-closure.json": A2_CLOSURE_ID,
        "transport/attempt003-manual-retry-authorization.json": A3_AUTHORIZATION_ID,
        "transport/attempt003-failure-closure.json": A3_CLOSURE_ID,
        "transport/manual-retry-authorization.json": A4_AUTHORIZATION_ID,
    }
    authority_names = {
        name for name in members
        if name.startswith("transport/") and name.endswith(".json")
        and ("authorization" in PurePosixPath(name).name or "closure" in PurePosixPath(name).name)
    }
    if authority_names != set(expected):
        fail("embedded authority member set differs")
    for name, identity in expected.items():
        if name not in members or (len(members[name]), sha256(members[name])) != identity:
            fail(f"embedded authority identity differs: {name}")
    a1 = parse_json_member(members, "transport/attempt001-failure-closure.json")
    a2_auth = parse_json_member(members, "transport/attempt002-manual-retry-authorization.json")
    a2 = parse_json_member(members, "transport/attempt002-failure-closure.json")
    a3_auth = parse_json_member(members, "transport/attempt003-manual-retry-authorization.json")
    a3 = parse_json_member(members, "transport/attempt003-failure-closure.json")
    if a1.get("attempt", {}).get("number") != 1 or a1.get("status") != "closed-preclaim-packaging-failure-no-scientific-result":
        fail("embedded attempt-001 closure differs")
    if a2_auth.get("attempt") != 2 or a2_auth.get("automatic_retry_authorized") is not False:
        fail("embedded attempt-002 authorization differs")
    if a2.get("attempt", {}).get("number") != 2 or a2.get("failure", {}).get("class") != "transport-package-omitted-gitignored-gate-e-governance-archive":
        fail("embedded attempt-002 closure differs")
    if a3_auth.get("attempt") != 3 or a3_auth.get("automatic_retry_authorized") is not False:
        fail("embedded attempt-003 authorization differs")
    if a3.get("attempt", {}).get("number") != 3 or a3.get("attempt", {}).get("wrapper_invocations") != 0 or a3.get("attempt", {}).get("wrapper_exit_code") is not None:
        fail("embedded attempt-003 closure wrapper boundary differs")
    validate_authorization(members["transport/manual-retry-authorization.json"])


'''.encode("ascii")


INVENTORY_FUNCTION = r'''def parse_inventory(payload: bytes) -> dict[str, dict[str, object]]:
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
        if not name or name.startswith("/") or ".." in path.parts or name in records or (previous and name <= previous):
            fail(f"campaign inventory path is unsafe, duplicate, or unsorted: {name}")
        kind = item.get("type")
        expected_keys = {"path", "mode", "nlink", "size_bytes", "type", "sha256"} if kind == "file" else {"path", "mode", "nlink", "size_bytes", "type"}
        if kind not in {"file", "directory"} or set(item) != expected_keys:
            fail(f"campaign inventory topology/type differs: {name}")
        if not isinstance(item.get("mode"), str) or re.fullmatch(r"0o[0-7]+", item["mode"]) is None:
            fail(f"campaign inventory mode differs: {name}")
        for key in ("nlink", "size_bytes"):
            if type(item.get(key)) is not int or item[key] < 0:
                fail(f"campaign inventory numeric field differs: {name}:{key}")
        if kind == "file" and (not isinstance(item.get("sha256"), str) or re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is None):
            fail(f"campaign inventory digest differs: {name}")
        records[name] = item
        previous = name
    return records


'''.encode("ascii")


VALIDATE_EVIDENCE_FUNCTION = r'''def parse_kv_lines(payload: bytes, label: str) -> dict[str, str]:
    result: dict[str, str] = {}
    try:
        lines = payload.decode("utf-8").splitlines()
    except UnicodeDecodeError as exc:
        fail(f"{label} is not UTF-8: {exc}")
    for line in lines:
        if "=" not in line:
            fail(f"{label} line differs")
        key, value = line.split("=", 1)
        if not key or key in result:
            fail(f"{label} key differs: {key}")
        result[key] = value
    return result


def validate_evidence(payload: bytes, wrapper_status: int, transport_status: int) -> dict[str, object]:
    if type(wrapper_status) is not int or type(transport_status) is not int:
        fail("outer terminal statuses are not exact integers")
    try:
        tar_bytes = gzip.decompress(payload)
    except (OSError, EOFError) as exc:
        fail(f"evidence gzip is invalid: {exc}")
    members: dict[str, bytes] = {}
    member_modes: dict[str, int] = {}
    try:
        with tarfile.open(fileobj=io.BytesIO(tar_bytes), mode="r:") as archive:
            for member in archive.getmembers():
                path = PurePosixPath(member.name)
                if not member.name or member.name.startswith("/") or ".." in path.parts or not member.isfile() or member.name in members:
                    fail(f"unsafe/duplicate evidence member: {member.name}")
                stream = archive.extractfile(member)
                if stream is None:
                    fail(f"unreadable evidence member: {member.name}")
                data = stream.read()
                if len(data) != member.size:
                    fail(f"short evidence member: {member.name}")
                members[member.name] = data
                member_modes[member.name] = member.mode
    except (tarfile.TarError, OSError) as exc:
        fail(f"evidence tar is invalid: {exc}")
    required = {
        "transport/status.json", "transport/evidence-members.json", "transport/campaign-inventory.jsonl",
        "transport/wrapper-combined.log", "transport/wrapper-status.txt", "transport/gate-e-tar-audit.txt",
        "transport/transport-preflight.txt", "transport/prelaunch-process-census.txt", "transport/bundle-verify.log",
        "transport/attempt001-failure-closure.json", "transport/attempt002-manual-retry-authorization.json",
        "transport/attempt002-failure-closure.json", "transport/attempt003-manual-retry-authorization.json",
        "transport/attempt003-failure-closure.json", "transport/manual-retry-authorization.json",
    }
    missing = sorted(required.difference(members))
    if missing:
        fail(f"required terminal evidence member missing: {missing}")
    status = parse_json_member(members, "transport/status.json")
    manifest = parse_json_member(members, "transport/evidence-members.json")
    expected_status_keys = FALLBACK_STATUS_KEYS if transport_status == 99 else PRIMARY_STATUS_KEYS
    if set(status) != expected_status_keys:
        fail("terminal evidence status topology differs")
    if status.get("schema") != "waferqeq.m4-run002-g16-terminal-evidence.v1" or status.get("version") != 1 or type(status.get("version")) is not int:
        fail("terminal evidence status schema differs")
    if type(status.get("wrapper_exit_status")) is not int or type(status.get("transport_postvalidation_status")) is not int:
        fail("terminal evidence statuses are not exact integers")
    if status["wrapper_exit_status"] != wrapper_status or status["transport_postvalidation_status"] != transport_status:
        fail("terminal status disagrees with outer frame")
    exact_status = {
        "campaign_path": EXPECTED_CAMPAIGN, "one_connection": True,
        "connections_this_attempt": 1, "transport_attempt": 4,
        "manual_retry_performed": True, "attempt004_transport_authority_consumed": True,
        "prior_attempt_number": 3, "prior_attempt_driver_exit_status": 1,
        "prior_attempt_wrapper_invocations": 0, "prior_attempt_wrapper_exit_status": None,
        "prior_attempt_preclaim": True, "attempt001_preclaim": True,
        "attempt002_preclaim": True, "attempt003_preclaim_preparation_failure": True,
        "attempt003_transport_authority_consumed": True,
        "unused_attempt003_wrapper_allowance_reusable": False,
        "automatic_retry_performed": False, "retry_performed_within_attempt": False,
        "retry_performed": False,
    }
    for key, expected in exact_status.items():
        if status.get(key) != expected or type(status.get(key)) is not type(expected):
            fail(f"terminal status custody field differs: {key}")
    if status.get("endpoint") != EXPECTED_ENDPOINT or status.get("repository") != EXPECTED_REPOSITORY or status.get("bundle") != EXPECTED_BUNDLE:
        fail("terminal status endpoint/repository/bundle differs")
    for key in ("preflight_utc", "wrapper_started_utc", "wrapper_ended_utc"):
        value = status.get(key)
        if not isinstance(value, str) or re.fullmatch(r"2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z", value) is None:
            fail(f"terminal status timestamp differs: {key}")
    preserved = status.get("preserved_qualification_state")
    if not isinstance(preserved, dict) or set(preserved) != {"before_sha256", "after_sha256", "unchanged"} or preserved.get("unchanged") is not True:
        fail("preserved prior state is not marked unchanged")
    before = preserved.get("before_sha256")
    after = preserved.get("after_sha256")
    if not isinstance(before, str) or re.fullmatch(r"[0-9a-f]{64}", before) is None or before != after:
        fail("preserved prior-state digest differs")
    if type(status.get("campaign_namespace_preserved_remote")) is not bool or type(status.get("full_campaign_preserved_remote")) is not bool:
        fail("campaign preservation field type differs")
    if transport_status == 99:
        if status.get("selection_policy") != "minimal fallback after primary archive builder failure" or type(status.get("primary_archive_builder_exit_status")) is not int or status["primary_archive_builder_exit_status"] == 0:
            fail("fallback evidence status differs")
        if status.get("full_campaign_preserved_remote") is not False:
            fail("fallback evidence cannot claim full campaign preservation")
    elif status.get("selection_policy") != "curated observations and ledgers; full tree represented by inventory and preserved remotely":
        fail("primary evidence selection policy differs")
    validate_embedded_authority(members)
    if members["transport/gate-e-tar-audit.txt"] != b"gate_e_tar_audit=pass members=1676 files=1366 directories=310 artifacts=1365\n":
        fail("Gate-E remote tar audit differs")
    preflight = parse_kv_lines(members["transport/transport-preflight.txt"], "transport preflight")
    expected_preflight = {
        "old_state_before": before,
        "attempt002_failure_closure_sha256": A2_CLOSURE_ID[1],
        "attempt003_authorization_sha256": A3_AUTHORIZATION_ID[1],
        "attempt003_failure_closure_sha256": A3_CLOSURE_ID[1],
        "attempt004_authorization_sha256": A4_AUTHORIZATION_ID[1],
        "gate_e_bytes": str(INPUTS[GATE_E][0]), "gate_e_sha256": INPUTS[GATE_E][1],
        "bundle_bytes": str(INPUTS[BUNDLE][0]), "bundle_sha256": INPUTS[BUNDLE][1],
    }
    for key, expected in expected_preflight.items():
        if preflight.get(key) != expected:
            fail(f"transport preflight field differs: {key}")
    if manifest.get("schema") != "waferqeq.m4-run002-curated-evidence-members.v1" or set(manifest) != {"schema", "members"} or not isinstance(manifest.get("members"), list):
        fail("evidence member manifest shape differs")
    expected_manifest: dict[str, tuple[int, str, str]] = {}
    order: list[str] = []
    for item in manifest["members"]:
        if not isinstance(item, dict) or set(item) != {"path", "bytes", "sha256", "mode"}:
            fail("evidence member manifest item topology differs")
        name = item.get("path")
        if not isinstance(name, str) or name in expected_manifest:
            fail("evidence member manifest path differs")
        if type(item.get("bytes")) is not int or item["bytes"] < 0 or not isinstance(item.get("sha256"), str) or re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is None or not isinstance(item.get("mode"), str) or re.fullmatch(r"0o[0-7]+", item["mode"]) is None:
            fail(f"evidence member manifest identity differs: {name}")
        expected_manifest[name] = (item["bytes"], item["sha256"], item["mode"])
        order.append(name)
    if order != sorted(order) or set(expected_manifest) != set(members).difference({"transport/evidence-members.json"}):
        fail("evidence manifest order/member set differs")
    for name, identity in expected_manifest.items():
        if (len(members[name]), sha256(members[name]), oct(member_modes[name])) != identity:
            fail(f"evidence member manifest mismatch: {name}")
    inventory = parse_inventory(members["transport/campaign-inventory.jsonl"])
    if transport_status == 99 and inventory:
        fail("fallback campaign inventory is not empty")
    for name, data in members.items():
        if name.startswith("campaign/"):
            rel = name.removeprefix("campaign/")
            item = inventory.get(rel)
            if item is None or item.get("type") != "file" or item.get("size_bytes") != len(data) or item.get("sha256") != sha256(data):
                fail(f"curated campaign member disagrees with inventory: {rel}")
    wrapper_fields = parse_kv_lines(members["transport/wrapper-status.txt"], "wrapper status")
    for key, expected in (("wrapper_exit_status", wrapper_status), ("wrapper_invocations", 1)):
        raw = wrapper_fields.get(key)
        if raw is None or re.fullmatch(r"[0-9]+", raw) is None or int(raw) != expected:
            fail(f"transport wrapper status field differs: {key}")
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


'''.encode("ascii")


CAPTURE_FUNCTION = r'''def capture_payload(*, argv: list[str], identities: dict[str, dict[str, object]], driver: bytes, stdout: bytes, stderr: bytes, exit_code: int | None, started_utc: str, ended_utc: str, elapsed_seconds: float, connection_processes_started: int = 1, communicate_called: bool = True, launcher_exception: str | None = None, process_still_running: bool = False) -> bytes:
    record = {
        "schema": "waferqeq.m4-run002-g16-science-attempt004-launch-capture.v1", "version": 1,
        "status": "launcher-exception" if launcher_exception else "ssh-process-completed",
        "transport_attempt": 4, "manual_retry_performed": True,
        "automatic_retry_performed": False, "retry_performed_within_attempt": False,
        "prior_attempt": {
            "number": 3, "ssh_exit_status": 1, "driver_exit_status": 1,
            "wrapper_invocations": 0, "wrapper_exit_status": None, "preclaim": True,
            "failure_closure_sha256": A3_CLOSURE_ID[1],
        },
        "authorization_chain": {
            "attempt001_failure_closure_sha256": A1_CLOSURE_ID[1],
            "attempt002_authorization_sha256": A2_AUTHORIZATION_ID[1],
            "attempt002_failure_closure_sha256": A2_CLOSURE_ID[1],
            "attempt003_authorization_sha256": A3_AUTHORIZATION_ID[1],
            "attempt003_stdout_sha256": A3_STDOUT_ID[1],
            "attempt003_stderr_sha256": A3_STDERR_ID[1],
            "attempt003_capture_sha256": A3_CAPTURE_ID[1],
            "attempt003_failure_closure_sha256": A3_CLOSURE_ID[1],
            "attempt003_failure_closure_verifier_sha256": A3_VERIFIER_ID[1],
            "attempt004_authorization_sha256": A4_AUTHORIZATION_ID[1],
        },
        "connection_processes_started": connection_processes_started,
        "attempt004_transport_authority_consumed": connection_processes_started == 1,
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


'''.encode("ascii")


MAIN_FUNCTION = r'''def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Launch"), default="Audit")
    args = parser.parse_args()
    driver, identities, argv = audit()
    if args.mode == "Audit":
        print(
            "RUN002_SCIENCE_ATTEMPT004_LAUNCH_AUDIT_PASS "
            f"driver={len(driver)}:{sha256(driver)} inputs={len(identities)} "
            f"ssh={SSH_IDENTITY[0]}:{SSH_IDENTITY[1]} endpoint=13.60.31.131 "
            "transport_attempt=4 manual_retry=true automatic_retry=false within_attempt_retry=false "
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
        "RUN002_SCIENCE_ATTEMPT004_LAUNCH_FINISHED "
        f"ssh_exit={exit_code} wrapper_exit={wrapper_status} transport_status={transport_status} "
        f"elapsed_seconds={elapsed:.3f} stdout={len(stdout)}:{sha256(stdout)} "
        f"stderr={len(stderr)}:{sha256(stderr)} capture={len(capture)}:{sha256(capture)} "
        f"evidence={len(evidence)}:{sha256(evidence)} members={evidence_report['members']} "
        "transport_attempt=4 automatic_retry=false within_attempt_retry=false"
    )
    if not transport_completed(stdout):
        fail("remote completion marker is absent, duplicated, or non-terminal; valid evidence preserved")
    expected_exit = wrapper_status if wrapper_status != 0 else transport_status
    if exit_code != expected_exit:
        fail(f"sole SSH process exit {exit_code} disagrees with framed remote exit {expected_exit}; evidence preserved")
    if wrapper_status != 0:
        fail(f"science wrapper failed with exit code {wrapper_status}; evidence preserved")
    if transport_status != 0:
        fail(f"post-run transport validation failed with status {transport_status}; evidence preserved")
    print("RUN002_SCIENCE_ATTEMPT004_LAUNCH_SUCCESS")


'''.encode("ascii")


def build_launcher(source: bytes) -> bytes:
    transformed = replace_once(
        source,
        b'"""Audit or launch the explicitly authorized Run002 transport attempt 003 once."""',
        b'"""Audit or launch the explicitly authorized Run002 transport attempt 004 once."""',
        "module description",
    )
    transformed = replace_once(transformed, b"import base64\n", b"import base64\nimport binascii\n", "binascii import")
    transformed = replace_span(transformed, b"ROOT = Path(__file__).resolve().parent\n", b"def fail(message: str) -> None:\n", CONSTANTS, "constants")
    transformed = replace_once(
        transformed,
        b"RUN002_SCIENCE_ATTEMPT003_LAUNCHER_ERROR",
        b"RUN002_SCIENCE_ATTEMPT004_LAUNCHER_ERROR",
        "launcher error prefix",
    )
    transformed = replace_span(transformed, b"def validate_authorization(payload: bytes) -> None:\n", b"def audit() -> tuple[bytes, dict[str, dict[str, object]], list[str]]:\n", AUTHORIZATION_FUNCTIONS, "authorization and prior chain")
    transformed = replace_span(transformed, b"def audit() -> tuple[bytes, dict[str, dict[str, object]], list[str]]:\n", b"def publish(path: Path, payload: bytes, *, read_only: bool = True) -> None:\n", AUDIT_FUNCTION, "audit")
    transformed = replace_span(transformed, b"def unique_status(stdout: bytes, name: bytes) -> int:\n", b"def parse_json_member(members: dict[str, bytes], name: str) -> dict[str, object]:\n", EXTRACT_FUNCTION, "terminal extraction")
    transformed = replace_span(transformed, b"def validate_embedded_authority(members: dict[str, bytes]) -> None:\n", b"def parse_inventory(payload: bytes) -> dict[str, dict[str, object]]:\n", AUTHORITY_FUNCTION, "embedded authority")
    transformed = replace_span(transformed, b"def parse_inventory(payload: bytes) -> dict[str, dict[str, object]]:\n", b"def validate_evidence(payload: bytes, wrapper_status: int, transport_status: int) -> dict[str, object]:\n", INVENTORY_FUNCTION, "campaign inventory")
    transformed = replace_span(transformed, b"def validate_evidence(payload: bytes, wrapper_status: int, transport_status: int) -> dict[str, object]:\n", b"def capture_payload(*, argv: list[str], identities: dict[str, dict[str, object]], driver: bytes, stdout: bytes, stderr: bytes, exit_code: int | None, started_utc: str, ended_utc: str, elapsed_seconds: float, connection_processes_started: int = 1, communicate_called: bool = True, launcher_exception: str | None = None, process_still_running: bool = False) -> bytes:\n", VALIDATE_EVIDENCE_FUNCTION, "evidence validator")
    transformed = replace_span(transformed, b"def capture_payload(*, argv: list[str], identities: dict[str, dict[str, object]], driver: bytes, stdout: bytes, stderr: bytes, exit_code: int | None, started_utc: str, ended_utc: str, elapsed_seconds: float, connection_processes_started: int = 1, communicate_called: bool = True, launcher_exception: str | None = None, process_still_running: bool = False) -> bytes:\n", b"def main() -> None:\n", CAPTURE_FUNCTION, "capture")
    transformed = replace_span(transformed, b"def main() -> None:\n", b'if __name__ == "__main__":\n', MAIN_FUNCTION, "main")
    if b"ATTEMPT003_LAUNCHER_ERROR" in transformed or b"transport_attempt=3" in transformed:
        fail("attempt-003 current-launcher label survived")
    return transformed


def audit_candidate(payload: bytes) -> None:
    if b"\r" in payload or not payload.endswith(b"\n"):
        fail("launcher newline contract differs")
    tree = ast.parse(payload, filename=OUTPUT_LAUNCHER.name)
    popen = []
    communicate = []
    other_process = []
    forbidden = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "subprocess":
            if fn.attr == "Popen":
                popen.append(node)
            elif fn.attr in {"run", "call", "check_call", "check_output", "getoutput", "getstatusoutput"}:
                other_process.append(node)
        if isinstance(fn, ast.Attribute) and fn.attr == "communicate":
            communicate.append(node)
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id == "os" and fn.attr in {"system", "popen", "spawnl", "spawnv", "execv", "execve"}:
            forbidden.append(fn.attr)
    if len(popen) != 1 or len(communicate) != 1 or other_process or forbidden:
        fail("launcher process cardinality differs")
    text = payload.decode("utf-8")
    if text.count("subprocess.Popen(") != 1 or text.count("process.communicate(input=driver)") != 1:
        fail("launcher textual one-process contract differs")
    if "timeout=" in text or "for attempt in" in text.lower() or "while True" in text:
        fail("launcher contains timeout/retry behavior")
    compile(payload, OUTPUT_LAUNCHER.name, "exec")


def publish(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite output: {path}")
    with path.open("xb") as handle:
        if handle.write(payload) != len(payload):
            fail(f"short output write: {path}")
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(path, stat.S_IREAD)


def main() -> None:
    fail(f"obsolete draft; do not audit, build, or publish: {OBSOLETE_REASON}")
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Audit", "Build"), default="Audit")
    args = parser.parse_args()
    source = stable_read(SOURCE_LAUNCHER, SOURCE_LAUNCHER_ID)
    transport_builder = stable_read(TRANSPORT_BUILDER, TRANSPORT_BUILDER_ID)
    stable_read(TRANSPORT_HARNESS, TRANSPORT_HARNESS_ID)
    derive_transport(transport_builder)
    candidate = build_launcher(source)
    audit_candidate(candidate)
    print(
        "RUN002_ATTEMPT004_LAUNCHER_BUILD_AUDIT_PASS "
        f"source={len(source)}:{digest(source)} candidate={len(candidate)}:{digest(candidate)} "
        f"transport_template={TRANSPORT_TEMPLATE_ID[0]}:{TRANSPORT_TEMPLATE_ID[1]} "
        f"transport_driver={TRANSPORT_DRIVER_ID[0]}:{TRANSPORT_DRIVER_ID[1]} "
        "popen=1 communicate=1 network_used=false process_started=false"
    )
    if args.mode == "Build":
        publish(OUTPUT_LAUNCHER, candidate)
        print("RUN002_ATTEMPT004_LAUNCHER_BUILD_PUBLISHED outputs=1 read_only=true")


if __name__ == "__main__":
    main()
