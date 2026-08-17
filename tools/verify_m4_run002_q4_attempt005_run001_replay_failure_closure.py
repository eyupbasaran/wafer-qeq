#!/usr/bin/env python3
"""Offline verifier for the exact Q4 attempt-005 run-001 replay failure closure."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any, NoReturn

ROOT = Path(__file__).resolve().parents[1]
CLOSURE_RELATIVE = (
    "provenance/m4/m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
)
EXPECTED_NAME = "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
EXPECTED_BYTES = 29339
EXPECTED_SHA256 = "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a"
EXPECTED_G7 = "75a03b23d26fa5cbd401eac94be3d6c846bbe579"
EXPECTED_TREE = "5ff3496a7e2c150d4914a22637298b6978a96cb3"
EXPECTED_STAGE = "failure-replay"
EXPECTED_FAILURE_CLASS = "container-python-environment-custody-mismatch"
EXPECTED_STATUS = "consumed-terminal-compiler-free-run001-replay-isolation-failure"
EXPECTED_SCHEMA = "waferqeq.m4-run002-q4-attempt005-run001-replay-failure-closure.v1"
RESULT_SCHEMA = (
    "waferqeq.m4-run002-q4-attempt005-run001-replay-failure-closure-verification.v1"
)
RESULT_STATUS = (
    "verified-consumed-terminal-compiler-free-run001-replay-isolation-failure"
)
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ZERO_STATUS_SHA256 = "9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa"
ONE_STATUS_SHA256 = "4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865"

EXPECTED_BANNER = (
    "\x1b[34m[INFO]\x1b[0m === Calling container-hosted python ===\n"
    "\x1b[34m[INFO]\x1b[0m Using SIF: /home/ubuntu/software/cerebras/sdk/"
    "cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n"
)
EXPECTED_PROGRAM_STDERR = """Traceback (most recent call last):
  File "/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005/tools/verify_m4_v2_run001_failure_closure.py", line 1029, in <module>
    raise SystemExit(main())
                     ^^^^^^
  File "/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005/tools/verify_m4_v2_run001_failure_closure.py", line 1017, in main
    _require_isolated_cli()
  File "/home/ubuntu/wafer-qeq-m4-g7-75a03b23-q4-attempt-005/tools/verify_m4_v2_run001_failure_closure.py", line 1011, in _require_isolated_cli
    raise ClosureVerificationError(
ClosureVerificationError: Python injection environment variable is forbidden: PYTHONPATH
"""
EXPECTED_QUALIFIER_MESSAGE = "QUALIFICATION_ERROR: failure-replay exited 1; expected 0"

EXPECTED_TOP_LEVEL_KEYS = {
    "artifact_id",
    "attempt",
    "authority",
    "claim_boundary",
    "failure",
    "frozen_inputs",
    "invocation",
    "observation",
    "replays",
    "retained_state",
    "schema",
    "stage_accounting",
    "status",
    "successful_prefix",
    "version",
}
EXPECTED_AUTHORITY = {
    "compile_authorized": False,
    "fabric_simulator_execution_authorized": False,
    "materialization_authorized": False,
    "outcome_access_authorized": False,
    "physical_wse3_execution_authorized": False,
    "retained_timing_authorized": False,
    "run002_claim_creation_authorized": False,
    "run002_wrapper_execution_authorized": False,
}
EXPECTED_NOT_REACHED = [
    "run001-closure-load",
    "run001-manifest-load",
    "run001-archive-open",
    "run001-verification-api",
    "host-only-oracle",
    "inactive-activation-gate-check",
    "host-parity-record",
    "post-process-census-record",
    "host-one-shot-state-record",
    "Q4-record-builder",
]
EXPECTED_PROHIBITED = [
    "CSL-compilation",
    "Fabric-Simulator-or-Cerebras-runtime",
    "retained-timing",
    "physical-WSE-3",
    "run-002-wrapper",
    "run-002-claim-creation",
]


class ClosureVerificationError(ValueError):
    """Raised when the frozen closure differs from its exact contract."""


def _fail(message: str) -> NoReturn:
    raise ClosureVerificationError(message)


def _require_exact(actual: Any, expected: Any, label: str) -> None:
    if type(actual) is not type(expected) or actual != expected:
        _fail(f"{label} differs")


def _reject_constant(value: str) -> NoReturn:
    _fail(f"non-finite JSON number is forbidden: {value}")


def _reject_float(value: str) -> NoReturn:
    _fail(f"JSON floating-point number is forbidden: {value}")


def _object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _canonical_bytes(value: Any) -> bytes:
    try:
        return (
            json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
        ).encode("ascii")
    except (TypeError, UnicodeEncodeError, ValueError) as error:
        _fail(f"value is not canonical ASCII JSON: {error}")


def strict_json_bytes(raw: bytes, label: str) -> dict[str, Any]:
    try:
        text = raw.decode("ascii")
    except UnicodeDecodeError as error:
        _fail(f"{label} is not ASCII: {error}")
    try:
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicates,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except json.JSONDecodeError as error:
        _fail(f"{label} is not strict JSON: {error}")
    if type(value) is not dict:
        _fail(f"{label} top level is not an object")
    if _canonical_bytes(value) != raw:
        _fail(f"{label} bytes are not canonical")
    return value


def _stable_read(path: Path) -> bytes:
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        _fail("closure is not a regular file")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened = os.fstat(descriptor)
        if not stat.S_ISREG(opened.st_mode):
            _fail("opened closure is not a regular file")
        if (opened.st_dev, opened.st_ino) != (before.st_dev, before.st_ino):
            _fail("closure identity changed before read")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 65536)
            if not chunk:
                break
            chunks.append(chunk)
    finally:
        os.close(descriptor)
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns")
    if tuple(getattr(before, name) for name in fields) != tuple(
        getattr(after, name) for name in fields
    ):
        _fail("closure changed while being read")
    raw = b"".join(chunks)
    if len(raw) != opened.st_size:
        _fail("closure read length differs from opened size")
    return raw


def _identity(raw: bytes) -> tuple[int, str]:
    return len(raw), hashlib.sha256(raw).hexdigest()


def _verify_terminal_failure(record: dict[str, Any]) -> None:
    failure = record["failure"]
    _require_exact(failure["failure_class"], EXPECTED_FAILURE_CLASS, "failure class")
    _require_exact(failure["stage"], EXPECTED_STAGE, "failure stage")
    _require_exact(
        failure["control_flow"],
        {
            "archive_loaded": False,
            "argument_parser_reached": False,
            "environment_guard_reached": True,
            "manifest_loaded": False,
            "run001_closure_loaded": False,
            "verification_api_reached": False,
        },
        "failure control flow",
    )
    _require_exact(
        failure["exit_status"],
        {
            "outer_ssh_process_status": 1,
            "qualifier_expected_stage_value": 0,
            "retained_stage_file": "logs/failure-replay.exit-status",
            "retained_stage_value": 1,
        },
        "failure exit status",
    )
    interpretation = failure["interpretation_boundary"]
    _require_exact(
        interpretation["archive_identity_failure_established"],
        False,
        "archive-identity interpretation",
    )
    _require_exact(
        interpretation["focused_test_failure_established"],
        False,
        "focused-test interpretation",
    )
    _require_exact(
        interpretation["mount_or_home_containment_failure_established"],
        False,
        "mount/home interpretation",
    )
    _require_exact(
        interpretation["run001_evidence_invalidity_established"],
        False,
        "run-001 validity interpretation",
    )
    _require_exact(
        "before argparse" in interpretation["cause"], True, "pre-argparse cause"
    )

    logs = failure["terminal_logs"]
    banner = logs["launcher_banner"]["content_utf8"].encode("utf-8")
    stderr = logs["program_stderr"]["content_utf8"].encode("utf-8")
    stdout = logs["program_stdout"]["content_utf8"].encode("utf-8")
    status = logs["status"]["content_utf8"].encode("utf-8")
    _require_exact(banner, EXPECTED_BANNER.encode("utf-8"), "launcher banner text")
    _require_exact(stderr, EXPECTED_PROGRAM_STDERR.encode("utf-8"), "stderr text")
    expected_streams = (
        (
            banner,
            175,
            "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e",
            "launcher banner",
        ),
        (
            stderr,
            647,
            "71db43f649717f9ea9d4c08e7035d67bad7fc35aa1b6e827546a0974e456ebff",
            "program stderr",
        ),
        (stdout, 0, EMPTY_SHA256, "program stdout"),
        (status, 2, ONE_STATUS_SHA256, "status"),
        (
            banner + stderr,
            822,
            "66feedeeb0c07728073fa58a646a4da1c106105c5e8e61eea42691118e608ee6",
            "launcher stderr",
        ),
    )
    for raw, size, digest, label in expected_streams:
        _require_exact(_identity(raw), (size, digest), f"{label} identity")
    _require_exact(logs["status"]["value"], 1, "failure status value")
    _require_exact(
        logs["launcher_stderr"]["content_equals_launcher_banner_plus_program_stderr"],
        True,
        "launcher stderr construction",
    )
    _require_exact(
        logs["qualifier_terminal_message"],
        EXPECTED_QUALIFIER_MESSAGE,
        "qualifier terminal message",
    )
    for name, size, digest in (
        (
            "program_stderr",
            647,
            "71db43f649717f9ea9d4c08e7035d67bad7fc35aa1b6e827546a0974e456ebff",
        ),
        ("program_stdout", 0, EMPTY_SHA256),
        (
            "launcher_stderr",
            822,
            "66feedeeb0c07728073fa58a646a4da1c106105c5e8e61eea42691118e608ee6",
        ),
        ("status", 2, ONE_STATUS_SHA256),
    ):
        _require_exact(logs[name]["bytes"], size, f"{name} retained bytes")
        _require_exact(logs[name]["sha256"], digest, f"{name} retained SHA-256")


def _verify_replays(record: dict[str, Any]) -> None:
    replays = record["replays"]
    expected = {
        "attempt002": (
            26816,
            "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
            506,
            "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3",
            "verified-consumed-terminal-compiler-free-mount-probe-failure",
        ),
        "attempt003": (
            17802,
            "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
            586,
            "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1",
            "verified-consumed-terminal-compiler-free-attempt002-replay-isolation-failure",
        ),
        "attempt004": (
            18933,
            "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b",
            679,
            "5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966",
            "verified-consumed-terminal-compiler-free-contained-home-mount-semantics-failure",
        ),
    }
    for name, (
        closure_bytes,
        closure_sha,
        stdout_bytes,
        stdout_sha,
        status,
    ) in expected.items():
        replay = replays[name]
        _require_exact(replay["closure_bytes"], closure_bytes, f"{name} closure bytes")
        _require_exact(replay["closure_sha256"], closure_sha, f"{name} closure SHA-256")
        _require_exact(
            replay["program_stdout"],
            {"bytes": stdout_bytes, "sha256": stdout_sha},
            f"{name} stdout",
        )
        _require_exact(replay["verification_status"], status, f"{name} result")
    _require_exact(
        replays["shared_success_streams"],
        {
            "exit_status": {
                "bytes": 2,
                "content_utf8": "0\n",
                "sha256": ZERO_STATUS_SHA256,
            },
            "launcher_stderr": {
                "bytes": 175,
                "sha256": "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e",
            },
            "program_stderr": {"bytes": 0, "sha256": EMPTY_SHA256},
        },
        "shared replay success streams",
    )


def _verify_frozen_inputs(record: dict[str, Any]) -> None:
    inputs = record["frozen_inputs"]
    bundle = inputs["bundle"]
    _require_exact(
        (bundle["bytes"], bundle["sha256"], bundle["sole_ref_commit"]),
        (
            3576307,
            "9cc7acac242ca88320723f358bb039c1b183edd748a20782477d20b7cf3c7f84",
            EXPECTED_G7,
        ),
        "bundle identity",
    )
    replay_inputs = inputs["failure_replay_inputs"]
    expected_replay_inputs = {
        "archive": (
            133120,
            "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3",
        ),
        "closure": (
            11482,
            "881587d63b9992c04e4d7f8c51e12d78a595c1cb110cd56462556fc5eddc60c2",
        ),
        "manifest": (
            9179,
            "fc18d9ac472bd15c23d020f5780aa1e3c91e793dd912627dc93e56e511930c9f",
        ),
        "verifier": (
            37580,
            "974f9e6d096bf70f54ec023a1bc528d9bd27fbfaeb0fce788aad7c50f69976e2",
        ),
    }
    for name, expected in expected_replay_inputs.items():
        _require_exact(
            (replay_inputs[name]["bytes"], replay_inputs[name]["sha256"]),
            expected,
            f"run-001 {name} identity",
        )
    package = inputs["package"]
    _require_exact(package["member_count"], 8, "package member count")
    _require_exact(package["inventory_complete"], True, "package inventory scope")
    expected_package = [
        (
            "m4-run002-q4-build-75a03b23-v6.py",
            90827,
            "144783fa9ce4e5a3685c47aa8f707e247879667538bdcfdccd91d25cfd5add46",
        ),
        (
            "m4-run002-q4-qualify-75a03b23-attempt-005-v2.sh",
            90119,
            "b21b9026df54e9b093126246f5bd160d711d329c0a95b2aa735f3044dc97d1ad",
        ),
        (
            "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
            26816,
            "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
        ),
        (
            "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
            17802,
            "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
        ),
        (
            "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
            18933,
            "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b",
        ),
        (
            "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
            6400,
            "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e",
        ),
        (
            "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
            16408,
            "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0",
        ),
        (
            "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
            21189,
            "8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9",
        ),
    ]
    observed_package = [
        (item["name"], item["bytes"], item["sha256"]) for item in package["inventory"]
    ]
    _require_exact(observed_package, expected_package, "package identities")
    _require_exact(
        all(item["mode"] == "0400" for item in package["inventory"]),
        True,
        "package modes",
    )
    repository = inputs["repository"]
    _require_exact(repository["head"], EXPECTED_G7, "repository head")
    _require_exact(repository["tree"], EXPECTED_TREE, "repository tree")
    _require_exact(
        repository["post_failure_audit_clean_porcelain_v1"], True, "Git cleanliness"
    )
    _require_exact(
        repository["staged_builder_equal_to_package_copy"], True, "staged builder"
    )


def _verify_retained_state(record: dict[str, Any]) -> None:
    retained = record["retained_state"]
    evidence = retained["evidence"]
    _require_exact(evidence["inventory_complete"], True, "evidence inventory scope")
    _require_exact(evidence["entry_count_including_root"], 54, "evidence entry count")
    for name, expected in (
        ("launch_member_count", 1),
        ("log_member_count", 31),
        ("record_member_count", 5),
        ("temporary_member_count", 12),
    ):
        _require_exact(evidence[name], expected, name)
    identities = evidence["file_identities"]
    _require_exact(len(identities), 49, "evidence file identity count")
    _require_exact(
        sum(name.startswith("launch/") for name in identities),
        1,
        "launch identity count",
    )
    _require_exact(
        sum(name.startswith("logs/") for name in identities), 31, "log identity count"
    )
    _require_exact(
        sum(name.startswith("records/") for name in identities),
        5,
        "record identity count",
    )
    _require_exact(
        sum(name.startswith("tmp/") for name in identities),
        12,
        "temporary identity count",
    )
    for name, item in identities.items():
        _require_exact(
            set(item), {"bytes", "mode", "sha256"}, f"identity fields {name}"
        )
        _require_exact(type(item["bytes"]), int, f"identity byte type {name}")
        _require_exact(item["mode"] in {"0400", "0600"}, True, f"identity mode {name}")
        _require_exact(
            len(item["sha256"]) == 64
            and all(character in "0123456789abcdef" for character in item["sha256"]),
            True,
            f"identity digest {name}",
        )
    expected_records = {
        "records/focused-tests.junit.xml": (
            77702,
            "5b4e0d02b244e7614c8f765e33f9db95e840aad79dd23facee04333e8d11e53c",
        ),
        "records/home-containment-host.json": (
            2457,
            "3a0089b7e04a3c0d139d89fb207865d37af90c005f1d96c889bec5b39b728d99",
        ),
        "records/mount-probe.json": (
            4630,
            "30c9d4f1fd7f2af9577f131b59c2f78dc7be2f3d1fbca241c0bfef1726f15042",
        ),
        "records/process-census-pre.json": (
            267,
            "d9ea521fa2dbc460268023f7a8675587a997a15572894f59942d3f9b12f01c4e",
        ),
        "records/qualified-output-probe.json": (
            471,
            "c5023ed822466e1591a9bf2768cf9352451763b6db61d0e03d3f9d3a964b66f1",
        ),
    }
    for name, (size, digest) in expected_records.items():
        _require_exact(
            (identities[name]["bytes"], identities[name]["sha256"]),
            (size, digest),
            f"record identity {name}",
        )
    expected_stdout = {
        "logs/mount-probe.stdout": (
            345,
            "dffb38451876b94e52ad517cacbb48b7f92954dfd511c05310e83f77d43bc497",
        ),
        "logs/pytest.stdout": (
            746,
            "cbdf538aa27972ef19174cbc2a9816d4c7d2104aa337dbc0569fd114adddbedf",
        ),
        "logs/junit-verify.stdout": (
            62,
            "4bf8ba5dc89d763f6e6d08a46e2de0a6109c722c1e80e3cb02a5755843638c1e",
        ),
        "logs/q4-attempt002-failure-replay.stdout": (
            506,
            "567bda62874d488ec63e649bff3d1983788bd5dd3f2df04f020a8b4d750c8ad3",
        ),
        "logs/q4-attempt003-failure-replay.stdout": (
            586,
            "39499b22352d1ef77fd89d3e64f416cb1df830b729afdd02695368580c8aa0c1",
        ),
        "logs/q4-attempt004-failure-replay.stdout": (
            679,
            "5071761f0082dd23ffd1d9a6c0d015c3fda75934a8e4d8be31ff2f01f7a76966",
        ),
    }
    for name, expected in expected_stdout.items():
        _require_exact(
            (identities[name]["bytes"], identities[name]["sha256"]),
            expected,
            f"successful stdout identity {name}",
        )
    _require_exact(
        (
            identities["logs/failure-replay.stderr"]["bytes"],
            identities["logs/failure-replay.stderr"]["sha256"],
        ),
        (647, "71db43f649717f9ea9d4c08e7035d67bad7fc35aa1b6e827546a0974e456ebff"),
        "retained failure stderr",
    )
    _require_exact(
        (
            identities["logs/failure-replay.launcher-stderr"]["bytes"],
            identities["logs/failure-replay.launcher-stderr"]["sha256"],
        ),
        (822, "66feedeeb0c07728073fa58a646a4da1c106105c5e8e61eea42691118e608ee6"),
        "retained failure launcher stderr",
    )
    zero_status_names = [
        "logs/bash-syntax.exit-status",
        "logs/junit-verify.exit-status",
        "logs/mount-probe.exit-status",
        "logs/pytest.exit-status",
        "logs/q4-attempt002-failure-replay.exit-status",
        "logs/q4-attempt003-failure-replay.exit-status",
        "logs/q4-attempt004-failure-replay.exit-status",
    ]
    for name in zero_status_names:
        _require_exact(
            (identities[name]["bytes"], identities[name]["sha256"]),
            (2, ZERO_STATUS_SHA256),
            f"successful status identity {name}",
        )
    for stem, size, digest in (
        ("g4", 470, "dbfc5b1e96bb31597380b861208eb613c76c8b2d3bd596e6e7bfcaef27277294"),
        (
            "g4r",
            244,
            "4e89a27f6b316b1c269b4543ca47c770dc3e2fcccc9e42f825e2e5ec3956c1f1",
        ),
        ("g5", 622, "0ae78a92b048844df9d0066eed58b23703afb695f7290dc3ef19fe4bfd710edd"),
        ("g6", 785, "e2b1bb266097520070a515c3ccff4765a0a02dcaf44ad7918dd26cc470eec53f"),
        ("g7", 648, "4dfdc05a03e65b9dbabf615ee4a338d7c9c4f81045fe7a1bb0aa78253a1662cc"),
    ):
        expected_identity = {"bytes": size, "mode": "0600", "sha256": digest}
        _require_exact(
            identities[f"tmp/{stem}-changes.actual"],
            expected_identity,
            f"{stem} actual ledger",
        )
        _require_exact(
            identities[f"tmp/{stem}-changes.expected"],
            expected_identity,
            f"{stem} expected ledger",
        )
    _require_exact(
        identities["tmp/pe-before.csl"],
        identities["tmp/pe-reverse-normalized.csl"],
        "PE reverse identity",
    )
    _require_exact(
        (
            identities["tmp/pe-before.csl"]["bytes"],
            identities["tmp/pe-before.csl"]["sha256"],
        ),
        (30728, "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012"),
        "PE identity",
    )

    _require_exact(retained["root"]["git_clean"], True, "retained ROOT cleanliness")
    _require_exact(retained["root"]["head"], EXPECTED_G7, "retained ROOT head")
    _require_exact(retained["root"]["tree"], EXPECTED_TREE, "retained ROOT tree")
    _require_exact(
        retained["scratch"]["entry_count_including_root"], 8, "scratch count"
    )
    _require_exact(retained["scratch"]["log_member_count"], 6, "scratch log count")
    absence = retained["direct_absence_observations"]
    _require_exact(len(absence["roots"]), 6, "absence root count")
    _require_exact(absence["q4_v2_v3_v4_absent_root_count"], 6, "Q4 absence count")
    _require_exact(
        absence["run002_results_absent_root_count"], 6, "run-002 results absence count"
    )
    _require_exact(absence["run002_claim_absent"], True, "run-002 claim absence")
    _require_exact(
        absence["run002_claim_path"],
        "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
        "run-002 claim path",
    )
    _require_exact(
        retained["unbound_control"],
        {
            "bytes": 37,
            "host_file_mode": "0400",
            "host_file_sha256": "68694cee35defbc8dc8899e8af0128f9fb3f648cc005b23127313879fae6be06",
            "inside_visible": False,
            "path": "/home/ubuntu/waferqeq-q4-unbound-control-75a03b23-attempt-005.txt",
        },
        "unbound control",
    )


def _verify_success_and_scope(record: dict[str, Any]) -> None:
    prefix = record["successful_prefix"]
    _require_exact(prefix["focused_tests"]["tests"], 463, "focused test count")
    _require_exact(
        prefix["focused_tests"]["junit_record"],
        {
            "bytes": 77702,
            "sha256": "5b4e0d02b244e7614c8f765e33f9db95e840aad79dd23facee04333e8d11e53c",
        },
        "focused JUnit record",
    )
    _require_exact(
        prefix["junit_verification"]["result_utf8"],
        'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":463}\n',
        "JUnit result",
    )
    mount = prefix["mount_and_home_containment"]
    _require_exact(mount["mount_probe_record"]["version"], 3, "mount ledger version")
    _require_exact(
        mount["mount_probe_record"]["sha256"],
        "30c9d4f1fd7f2af9577f131b59c2f78dc7be2f3d1fbca241c0bfef1726f15042",
        "mount record SHA-256",
    )
    _require_exact(
        mount["home_containment_host_record"]["status"],
        "host-home-control-authenticated-after-container-probe",
        "home-containment status",
    )
    _require_exact(
        mount["unbound_host_control_inside_visible"], False, "unbound visibility"
    )
    _require_exact(
        prefix["pre_process_census"]["relevant_process_count"], 0, "pre-process count"
    )

    observation = record["observation"]
    _require_exact(
        observation["post_failure_process_census"]["relevant_process_count"],
        0,
        "post-failure process count",
    )
    _require_exact(
        observation["preserved_prior_attempts_authenticated"],
        ["attempt-001", "attempt-002", "attempt-003", "attempt-004"],
        "preserved attempts",
    )
    _require_exact(
        [
            (item["script_bytes"], item["script_sha256"])
            for item in observation["audits"]
        ],
        [
            (32037, "b84a085b6594e3decb765162daa6bb0e2019d4be9c0c2fa4709408690407302e"),
            (10076, "b636a1901119fbd85a8d351e065f54853ba1806a50f7b39816542dccfc5950c9"),
        ],
        "audit script identities",
    )
    _require_exact(
        observation["audits"][1]["remote_stdout_bytes"], 5813, "compact audit bytes"
    )
    _require_exact(
        observation["audits"][1]["remote_stdout_sha256"],
        "d57dc404c3858775f3f247a4550f8c4adc6795a702285131824e1e50365e10aa",
        "compact audit SHA-256",
    )

    stages = record["stage_accounting"]
    _require_exact(stages["failure_stage"], EXPECTED_STAGE, "stage failure")
    _require_exact(stages["qualification_stages_completed"], False, "Q4 completion")
    _require_exact(
        stages["not_reached_compiler_free_callsites"],
        EXPECTED_NOT_REACHED,
        "not-reached callsites",
    )
    _require_exact(
        stages["prohibited_execution_classes"],
        EXPECTED_PROHIBITED,
        "prohibited classes",
    )
    expected_execution = {
        "attempt002_failure_closure_replay": True,
        "attempt003_failure_closure_replay": True,
        "attempt004_failure_closure_replay": True,
        "bash_syntax_check": True,
        "cerebras_runtime": False,
        "compiler": False,
        "fabric_simulator": False,
        "focused_pytest": True,
        "home_containment_host_record": True,
        "host_only_oracle": False,
        "inactive_activation_gate": False,
        "junit_verification": True,
        "mount_probe_records_persisted": True,
        "mount_probe_started": True,
        "physical_wse3": False,
        "q4_record_builder": False,
        "retained_timing": False,
        "run001_failure_replay_started": True,
        "run001_verification_api_reached": False,
        "run002_claim_creation": False,
        "run002_wrapper": False,
        "sdk_container_hosted_python": True,
    }
    _require_exact(stages["execution_classes"], expected_execution, "execution classes")
    _require_exact(len(stages["completed_stages"]), 16, "completed stage count")

    invocation = record["invocation"]
    _require_exact(invocation["invocation_count"], 1, "invocation count")
    _require_exact(invocation["automatic_retry_performed"], False, "automatic retry")
    _require_exact(invocation["outer_ssh_process_status"], 1, "outer SSH status")
    _require_exact(
        invocation["failure_replay_argv"][:4],
        ["cs_python", "-I", "-B", "tools/verify_m4_v2_run001_failure_closure.py"],
        "failure replay isolation argv",
    )


def validate_closure_record(record: dict[str, Any]) -> None:
    try:
        _require_exact(set(record), EXPECTED_TOP_LEVEL_KEYS, "closure top-level keys")
        _require_exact(
            record["artifact_id"],
            "m4-run002-q4-attempt005-run001-replay-failure-closure-v1-75a03b23",
            "artifact id",
        )
        _require_exact(record["schema"], EXPECTED_SCHEMA, "schema")
        _require_exact(record["status"], EXPECTED_STATUS, "status")
        _require_exact(record["version"], 1, "version")
        _require_exact(record["authority"], EXPECTED_AUTHORITY, "authority")
        _require_exact(
            record["attempt"]["governance_commit"], EXPECTED_G7, "governance commit"
        )
        _require_exact(record["attempt"]["source_tree"], EXPECTED_TREE, "source tree")
        _require_exact(
            record["failure"]["control_flow"]["run001_closure_loaded"],
            False,
            "run-001 closure load",
        )
        _require_exact("not a Q4 pass" in record["claim_boundary"], True, "Q4 nonclaim")
        _verify_terminal_failure(record)
        _verify_replays(record)
        _verify_frozen_inputs(record)
        _verify_retained_state(record)
        _verify_success_and_scope(record)
    except (IndexError, KeyError, TypeError) as error:
        _fail(f"closure structure differs: {error}")
    canonical = _canonical_bytes(record)
    _require_exact(len(canonical), EXPECTED_BYTES, "canonical byte size")
    _require_exact(
        hashlib.sha256(canonical).hexdigest(), EXPECTED_SHA256, "canonical SHA-256"
    )


def load_closure(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    if path.name != EXPECTED_NAME:
        _fail("closure basename differs")
    raw = _stable_read(path)
    _require_exact(len(raw), EXPECTED_BYTES, "closure byte size")
    _require_exact(hashlib.sha256(raw).hexdigest(), EXPECTED_SHA256, "closure SHA-256")
    record = strict_json_bytes(raw, "closure")
    validate_closure_record(record)
    return record


def verify(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    record = load_closure(path)
    return {
        "bytes": EXPECTED_BYTES,
        "failure_class": record["failure"]["failure_class"],
        "failure_stage": record["failure"]["stage"],
        "governance_commit": record["attempt"]["governance_commit"],
        "physical_wse3_executed": False,
        "run001_closure_loaded": False,
        "run002_claim_created": False,
        "schema": RESULT_SCHEMA,
        "sha256": EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": RESULT_STATUS,
        "tests_completed": record["successful_prefix"]["focused_tests"]["tests"],
        "version": 1,
    }


def _require_isolated_cli() -> None:
    if (
        sys.flags.isolated != 1
        or sys.flags.ignore_environment != 1
        or sys.flags.no_user_site != 1
        or sys.flags.dont_write_bytecode != 1
    ):
        _fail(
            "CLI requires exact isolated no-bytecode flags: isolated=1, "
            "ignore_environment=1, no_user_site=1, dont_write_bytecode=1"
        )
    for name in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONINSPECT", "PYTHONUSERBASE"):
        if name in os.environ:
            _fail(f"Python injection environment variable is forbidden: {name}")


def main() -> int:
    try:
        _require_isolated_cli()
        parser = argparse.ArgumentParser(
            description="Verify the exact Q4 attempt-005 run-001 replay failure closure."
        )
        parser.add_argument("--closure", type=Path, default=ROOT / CLOSURE_RELATIVE)
        arguments = parser.parse_args()
        result = verify(arguments.closure)
    except (OSError, ClosureVerificationError) as error:
        print(f"VERIFICATION_ERROR: {error}", file=sys.stderr)
        return 1
    print("RESULT_JSON=" + json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
