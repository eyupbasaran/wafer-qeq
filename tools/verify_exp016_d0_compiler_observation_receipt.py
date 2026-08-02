"""Independently verify an Experiment016 D0 compiler-observation receipt.

D0 retains exactly one compiler process and one preceding version probe.  It
does not promote the resulting compiler facts and grants no materialization,
runtime, simulator, timing, chemistry, performance, production, or WSE
authority.  Compiler-produced content is checked only as hostile retained
bytes plus identities; it is never interpreted here as scientific truth.

This module intentionally imports none of the D0 collector, D0 contract,
development compiler worker, observation importer, or compiler-fact parser.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Final

RECEIPT_SCHEMA: Final = "waferqeq.experiment016.d0-compiler-observation-receipt.v1"
RECEIPT_VERSION: Final = 1
RESULT_SCHEMA: Final = "waferqeq.experiment016.d0-independent-receipt-verification.v1"
OBSERVATION_CLASS: Final = "nonpromotable-compiler-observation"
PASS_STATUS: Final = "compiler-observation-recorded"
FAIL_STATUS: Final = "compiler-observation-failed"
VERIFIED_PASS_STATUS: Final = "verified-observation-candidate"
VERIFIED_STRUCTURAL_PASS_STATUS: Final = "verified-structural-observation-nonadvancing"
VERIFIED_FAILURE_STATUS: Final = "verified-retained-failure"
NEXT_GATE: Final = "F0 compiler-fact/output-schema freeze"
RECEIPT_BYTES_MODE: Final = "receipt-bytes-only"
OFFLINE_ARTIFACTS_MODE: Final = "offline-artifact-pair"
SAME_HOST_LIVE_MODE: Final = "same-host-live"

RUN_NAME: Final = "run-001"
CAMPAIGN_ROOT: Final = "/home/ubuntu/wafer-qeq-evidence/exp016-d0/run-001"
SHARED_LOCK_PATH: Final = "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
RECEIPT_NAME: Final = "exp016-d0-receipt.json"
SIDECAR_NAME: Final = "exp016-d0-receipt.sha256"
CLAIM_NAME: Final = "attempt.claim"
RAW_RECEIPT_NAME: Final = "development-compile-receipt.json"
OBSERVATION_NAME: Final = "exp016-d0-compiler-observation.json"

EXPECTED_SOURCE_TAG: Final = "private-d0-exp016-source-v3"
EXPECTED_QUALIFICATION_TAG: Final = "private-d0-exp016-qualified-v3"
EXPECTED_HEAD_TAGS: Final = [EXPECTED_QUALIFICATION_TAG, EXPECTED_SOURCE_TAG]
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
D0_MANIFEST_PATH: Final = "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
D0_CONTRACT_PATH: Final = (
    "provenance/d0/exp016-d0-compiler-observation-contract-v3.json"
)
SOURCE_QUALIFICATION_CONTROL_PATHS: Final = {
    "contract": D0_CONTRACT_PATH,
    "pretag_workflow": ".github/workflows/exp016-d0-source-v3-pretag.yml",
    "protocol": (
        "experiments/016_generic_csl_backend/"
        "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
    ),
    "source_manifest": D0_MANIFEST_PATH,
    "workflow": ".github/workflows/exp016-d0-source-v3.yml",
}
PARENT_TAG: Final = "private-g1-exp016-source-v4"
PARENT_TAG_OBJECT: Final = "1954d4da2979b12153c5404548ad7753a5a7e402"
PARENT_COMMIT: Final = "6690c1571445c067ae705d8c18ea8cb67495e21b"
PARENT_TREE: Final = "3fabe660644a0c54d6e4ff2752fbf107105d2e6d"
PARENT_RECEIPT_SHA256: Final = (
    "61fdb817e14f67db893fd770fed746d5b4acfad599efebc8fac2e132bc34ca95"
)
PARENT_OUTER_SHA256: Final = (
    "6bcaeb1a8038b2a095bfdfc6e22f16cbb581de4762033be9af7bc71757e01cd3"
)
PARENT_MANIFEST_PATH: Final = "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
PARENT_MANIFEST_SHA256: Final = (
    "d0c00d3e360b136e5264a93e111b6e1f744a90307807cd574e082447f1df86d9"
)
PARENT_MANIFEST_RECORDS_SHA256: Final = (
    "d34ecb0f5fdd47f44696544a0531a2fc5f539c93a045da6c63f74843e3aa04ca"
)
PARENT_MANIFEST_SIZE_BYTES: Final = 39_039
PARENT_MANIFEST_ENTRY_COUNT: Final = 219

FINAL_G1S_RUN_ID: Final = 30_456_969_885
FINAL_G1S_RUN_ATTEMPT: Final = 1
FINAL_G1S_JOB_ID: Final = 90_592_929_906
FINAL_G1S_ARTIFACT_ID: Final = 8_725_953_882
FINAL_G1S_ARTIFACT_NAME: Final = (
    "exp016-g1-source-v4-6690c1571445c067ae705d8c18ea8cb67495e21b-30456969885-1"
)
FINAL_G1S_ARTIFACT_DIGEST: Final = (
    "sha256:75b8ac663c29c796586cd22a2c22114f1dd2686163faf8a6089ff1bfe37a63e7"
)
FINAL_G1S_ARTIFACT_SIZE: Final = 113_666
FINAL_G1S_RECEIPT_SHA256: Final = (
    "af2263b963cca20e61b94a1ce9abbc5254c40fd9aaf18476c9e379797b0de60f"
)
FINAL_G1S_JUNIT_SHA256: Final = (
    "c4979758c3e6ca86413ab719779d6ec9fbab84ebf3f88ba4cdd9490c24ee3d40"
)
FINAL_G1S_STDOUT_SHA256: Final = (
    "458c39b80a601ea99145510530e1e081c4f491328ab815cfc60a642a9912e91b"
)
EMPTY_SHA256: Final = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
FINAL_G1S_OUTER_SHA256: Final = (
    "55f1eccf92ae2c557153ba2dfef250813804afa242c716bfb19d99e43361e54b"
)

G1L_RECEIPT_PATH: Final = (
    "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/exp016-g1l-receipt.json"
)
G1L_SIDECAR_PATH: Final = (
    "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/exp016-g1l-receipt.sha256"
)
G1L_CLAIM_PATH: Final = (
    "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/attempt.claim"
)
G1L_RECEIPT_SHA256: Final = (
    "1afd36e4d288c6c00aaf655ee317ba7961f31cedd4418544f899e273855dfdc9"
)
G1L_SIDECAR_SHA256: Final = (
    "1da73635d8f10e07abcca6725f5d7f755c2a01cb29a09033ada68db8b207aba8"
)
G1L_CLAIM_SHA256: Final = (
    "3758259dfe2c8204d151ba2bb69b594131e753266c6f79a5caca3e0e31a22da6"
)
G1L_LIVE_SHA256: Final = (
    "e54f632b5573a64247c8fdba9bb691ba7f6a1d902142a1eddd10ff39b2cd09ae"
)
G1L_LIVE_RESULT: Final = {
    "advances_to_d0": True,
    "authorization": {
        "compile_promotion": False,
        "compiler_observation": False,
        "performance_claim": False,
        "simulator_launch": False,
        "timing_analysis": False,
        "wse_launch": False,
    },
    "g1l_qualified": True,
    "receipt_sha256": G1L_RECEIPT_SHA256,
    "receipt_status": "qualified-candidate",
    "schema": "waferqeq.experiment016.g1l-independent-receipt-verification.v1",
    "status": "verified-qualified",
    "version": 1,
}

SDK_DIRECTORY: Final = "/home/ubuntu/software/cerebras/sdk/cs_sdk"
SDK_SIF_PATH: Final = (
    f"{SDK_DIRECTORY}/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
CSLC_PATH: Final = f"{SDK_DIRECTORY}/cslc"
CS_PYTHON_PATH: Final = f"{SDK_DIRECTORY}/cs_python"
SDK_DEBUG_SHELL_PATH: Final = f"{SDK_DIRECTORY}/sdk_debug_shell"
APPTAINER_PATH: Final = "/usr/bin/apptainer"
PROBE_INTERPRETER_PATH: Final = "/usr/bin/dash"
IN_SIF_DRIVER_PATH: Final = (
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver"
)
IN_SIF_PYTHON_PATH: Final = "/python/python-x86_64/bin/python"
IN_SIF_PYTHON_RESOLVED_PATH: Final = (
    "/cb/toolchains/buildroot/buildroot-all/main/202601080020-115-9c2a6e07/"
    "monolith/rootfs-x86_64/usr/bin/python3.11"
)

AUTHORITY: Final = {
    "chemistry_claim": False,
    "compile_promotion": False,
    "compiler_observation": True,
    "cycle_claim": False,
    "execution": False,
    "independent_scientific_result": False,
    "materialization": False,
    "performance_claim": False,
    "production_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "trusted_compile": False,
    "wse_launch": False,
}

CONTROL_BINDINGS: Final = {
    "contract": (D0_CONTRACT_PATH, "0644", None, None),
    "receipt_contract_module": (
        "experiments/016_generic_csl_backend/d0_contract.py",
        "0644",
        None,
        None,
    ),
    "runner": ("tools/run_exp016_d0_compiler_observation.py", "0644", None, None),
    "verifier": (
        "tools/verify_exp016_d0_compiler_observation_receipt.py",
        "0644",
        None,
        None,
    ),
    "source_manifest_builder": (
        "tools/build_exp016_g1_source_manifest.py",
        "0644",
        "95f6351f34ee305d29d733a9dc1277d89191dd561bbf7f62ccc55acbd6a6f67c",
        14_914,
    ),
    "worker": (
        "experiments/016_generic_csl_backend/compile_development.py",
        "0644",
        "b7361ed23662aefc8e7937decb84a6fc5ddad4d8439b00dae4665fc27d3b280b",
        57_520,
    ),
    "importer": (
        "experiments/016_generic_csl_backend/observe_compile_v2.py",
        "0644",
        "67d18ad608fe508292bf29ed1ebfd069edba101fe3b8ec5b8d84d6c5169caed1",
        73_034,
    ),
    "parser": (
        "experiments/016_generic_csl_backend/compiler_facts_v2.py",
        "0644",
        "c8af884a1f98ea6948228a7b137f789ae8a1e14eb33e253400f9a5967c1fade0",
        70_113,
    ),
    "version_probe": (
        "tools/exp016_cslc_version_probe_v1",
        "0755",
        "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd",
        456,
    ),
    "g1l_contract": (
        "experiments/016_generic_csl_backend/g1l_contract.py",
        "0644",
        "77d83ad74778b3628c103fe8f2a370ff28033cc53950ee209cc1bb5d26bcb9b8",
        54_647,
    ),
    "g1l_collector": (
        "tools/run_exp016_g1l_host_qualification.py",
        "0644",
        "b60974a28e00df84b4a9a8089067a26055e7f04010ee6a71aba861fc7a531d22",
        102_635,
    ),
    "g1l_verifier": (
        "tools/verify_exp016_g1l_host_qualification_receipt.py",
        "0644",
        "83c277dd628a3547b0eb0e2bafd833fece9b9f043f4a30af77725966807b9121",
        93_813,
    ),
    "g1l_frozen_contract": (
        "provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json",
        "0644",
        "ec8d56f9ac989e5267ce7a3032edd127b4276517f367a36bd4ccfbac476ca5ea",
        19_185,
    ),
}

EXPECTED_HOST: Final = {
    "architecture": "x86_64",
    "hostname": "ip-172-31-47-234",
    "os_id": "ubuntu",
    "os_release_sha256": (
        "01af466feb100306498c86aa6bad1815e33036019aa34d4362c20f374ea5c829"
    ),
    "os_version_id": "24.04",
    "python": "CPython 3.12.3",
    "python_executable": "/usr/bin/python3.12",
    "uid": 1000,
}

RAW_RECEIPT_SCHEMA: Final = "waferqeq.experiment016.development-compile-receipt"
RAW_RECEIPT_VERSION: Final = 3
IMPORTER_SCHEMA: Final = "waferqeq.experiment016.compile-observation.v2"
IMPORTER_VERSION: Final = 2
RAW_TRUST: Final = {
    "classification": "development-only-compiler-untrusted",
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "simulator_launch_authorized": False,
    "wse_launch_authorized": False,
}
IMPORTER_AUTHORITY: Final = {
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "production_claim_eligible": False,
    "simulator_launch_authorized": False,
    "timing_eligible": False,
    "wse_launch_authorized": False,
}
COMPILE_ARGV: Final = [
    "cslc",
    "./layout.csl",
    "--arch=wse3",
    "--fabric-dims=10,3",
    "--fabric-offsets=4,1",
    "--params=width:3,height:1,REDUCE_COLOR_ID:8",
    "--memcpy",
    "--channels=1",
    "--width-west-buf=0",
    "--width-east-buf=0",
    "-o",
    "out",
    "--out-routes",
]
VERSION_PROBE_ARGV: Final = ["cslc-version-probe", "--version"]
EXPECTED_VERSION_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"
CSLC_SHA256: Final = "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
CSLC_SIZE_BYTES: Final = 413
VERSION_PROBE_SHA256: Final = CONTROL_BINDINGS["version_probe"][2]
VERSION_PROBE_SIZE_BYTES: Final = CONTROL_BINDINGS["version_probe"][3]
WORKER_TIMEOUT_SECONDS: Final = 60
WORKER_MAX_STREAM_BYTES: Final = 4 * 1024 * 1024
WORKER_MAX_TREE_ENTRIES: Final = 100_000
WORKER_MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
WORKER_INVOCATION_LIMITS: Final = {
    "max_stream_bytes_per_stream": WORKER_MAX_STREAM_BYTES,
    "max_tree_bytes": WORKER_MAX_TREE_BYTES,
    "max_tree_entries": WORKER_MAX_TREE_ENTRIES,
    "timeout_seconds": WORKER_TIMEOUT_SECONDS,
}

MAX_RECEIPT_BYTES: Final = 64 * 1024 * 1024
MAX_EMBEDDED_JSON_BYTES: Final = 32 * 1024 * 1024
MAX_STREAM_CAPTURE_BYTES: Final = 16 * 1024 * 1024
MAX_STREAM_TOTAL_BYTES: Final = 64 * 1024 * 1024
MAX_TREE_ENTRIES: Final = 100_000
MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
MAX_CENSUS_ROWS: Final = 4096
MAX_JSON_DEPTH: Final = 64
MAX_JSON_ITEMS: Final = 300_000
MONITOR_INTERVAL_MILLISECONDS: Final = 50

_HEX40 = re.compile(r"[0-9a-f]{40}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{6}Z")
_MODE = re.compile(r"0[0-7]{3}")
_TAG_FIELD_LINE = re.compile(r"([a-z0-9][a-z0-9-]*): ([^\r\n]+)")
SOURCE_TAG_FIELDS: Final = (
    "d0-source-pretag-status",
    "d0-source-pretag-receipt-sha256",
    "d0-source-pretag-outer-result-sha256",
    "contract-sha256",
    "source-manifest-sha256",
    "protocol-sha256",
    "workflow-sha256",
    "pretag-workflow-sha256",
    "parent-g1s-v4-tag-object",
    "parent-g1s-v4-commit",
    "parent-g1s-v4-tree",
    "pretag-run-id",
    "pretag-run-attempt",
    "pretag-job-id",
) + tuple(
    f"pretag-artifact-replica-{replica}-{field}"
    for replica in range(1, 4)
    for field in ("id", "name", "digest", "size-bytes")
)
QUALIFICATION_TAG_FIELDS: Final = (
    "d0-source-tagged-status",
    "source-tag-object",
    "source-tag-commit",
    "source-tag-tree",
    "tagged-source-receipt-sha256",
    "tagged-source-outer-result-sha256",
    "tagged-run-id",
    "tagged-run-attempt",
    "tagged-job-id",
    "tagged-artifact-id",
    "tagged-artifact-name",
    "tagged-artifact-digest",
    "tagged-artifact-size-bytes",
)
_TOP_KEYS = frozenset(
    {
        "attempt",
        "authority",
        "contract",
        "controls",
        "environment",
        "errors",
        "exclusivity",
        "external_tcb",
        "g1l_evidence",
        "g1s_evidence",
        "host",
        "network",
        "outcome",
        "processes",
        "schema",
        "source",
        "verification",
        "version",
        "worker_evidence",
    }
)
_FAILURE_PREFIX = (
    "source",
    "contract",
    "controls",
    "environment",
    "g1s_evidence",
    "g1l_evidence",
    "host",
    "network",
    "external_tcb",
    "exclusivity",
    "processes",
    "worker_evidence",
)


class D0ReceiptVerificationError(RuntimeError):
    """One retained D0 receipt or its evidence closure is invalid."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _reject(code: str, message: str) -> None:
    raise D0ReceiptVerificationError(code, message)


def canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise D0ReceiptVerificationError(
            "E106", "value cannot be canonically encoded"
        ) from error


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            _reject("E103", f"duplicate JSON field {key!r}")
        value[key] = item
    return value


def _bounded_int(text: str) -> int:
    if len(text.lstrip("-")) > 19:
        _reject("E104", "JSON integer exceeds its lexical bound")
    value = int(text)
    if value < -(2**63) or value > 2**63 - 1:
        _reject("E104", "JSON integer exceeds signed 64-bit range")
    return value


def _reject_float(_text: str) -> float:
    _reject("E104", "JSON floating-point values are forbidden")


def _reject_constant(_text: str) -> object:
    _reject("E104", "non-finite JSON values are forbidden")


def _check_budget(value: object) -> None:
    pending: list[tuple[object, int]] = [(value, 1)]
    count = 0
    while pending:
        current, depth = pending.pop()
        if depth > MAX_JSON_DEPTH:
            _reject("E105", "JSON nesting exceeds its bound")
        if type(current) is dict:
            count += len(current)
            pending.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            count += len(current)
            pending.extend((item, depth + 1) for item in current)
        elif current is not None and type(current) not in {str, int, bool}:
            _reject("E105", "JSON scalar type is forbidden")
        if count > MAX_JSON_ITEMS:
            _reject("E105", "JSON item count exceeds its bound")


def _parse(payload: bytes, context: str, maximum: int) -> dict[str, object]:
    if type(payload) is not bytes or not payload or len(payload) > maximum:
        _reject("E100", f"{context} violates its byte bound")
    if not payload.endswith(b"\n") or payload.endswith(b"\n\n"):
        _reject("E101", f"{context} must end in exactly one LF")
    try:
        value = json.loads(
            payload[:-1].decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_int,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except D0ReceiptVerificationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise D0ReceiptVerificationError(
            "E102", f"{context} is not strict ASCII JSON"
        ) from error
    if type(value) is not dict:
        _reject("E102", f"{context} root is not an object")
    _check_budget(value)
    if canonical_json_bytes(value) + b"\n" != payload:
        _reject("E107", f"{context} is not canonical JSON plus LF")
    return value


def _obj(value: object, context: str) -> dict[str, object]:
    if type(value) is not dict:
        _reject("E200", f"{context} is not an object")
    return value


def _arr(value: object, context: str) -> list[object]:
    if type(value) is not list:
        _reject("E200", f"{context} is not an array")
    return value


def _keys(
    value: object,
    expected: set[str] | frozenset[str],
    context: str,
) -> dict[str, object]:
    record = _obj(value, context)
    if frozenset(record) != frozenset(expected):
        _reject("E201", f"{context} fields differ")
    return record


def _text(
    value: object,
    context: str,
    *,
    empty: bool = False,
    maximum: int = 4096,
) -> str:
    if (
        type(value) is not str
        or len(value) > maximum
        or "\x00" in value
        or (not empty and not value)
    ):
        _reject("E202", f"{context} is not bounded NUL-free text")
    return value


def _integer(
    value: object,
    context: str,
    *,
    minimum: int = 0,
    maximum: int = 2**63 - 1,
) -> int:
    if type(value) is not int or value < minimum or value > maximum:
        _reject("E203", f"{context} is not a bounded exact integer")
    return value


def _hex(value: object, context: str, length: int = 64) -> str:
    text = _text(value, context, maximum=length)
    if (_HEX64 if length == 64 else _HEX40).fullmatch(text) is None:
        _reject("E204", f"{context} is not lowercase hexadecimal")
    return text


def _timestamp(value: object, context: str) -> str:
    text = _text(value, context, maximum=27)
    if _UTC.fullmatch(text) is None:
        _reject("E205", f"{context} is not canonical UTC")
    try:
        datetime.strptime(text, "%Y-%m-%dT%H:%M:%S.%f%z")
    except ValueError as error:
        raise D0ReceiptVerificationError(
            "E205", f"{context} is not a real UTC timestamp"
        ) from error
    return text


def _absolute(value: object, context: str) -> str:
    text = _text(value, context)
    path = PurePosixPath(text)
    if not path.is_absolute() or "." in path.parts or ".." in path.parts:
        _reject("E206", f"{context} is not a normalized absolute path")
    return text


def _relative(value: object, context: str) -> str:
    text = _text(value, context)
    path = PurePosixPath(text)
    if (
        "\\" in text
        or path.is_absolute()
        or "." in path.parts
        or ".." in path.parts
        or str(path) != text
    ):
        _reject("E206", f"{context} is not a safe relative path")
    return text


def _mode(value: object, context: str, expected: str | None = None) -> str:
    text = _text(value, context, maximum=4)
    if _MODE.fullmatch(text) is None or int(text, 8) & 0o022:
        _reject("E207", f"{context} is invalid or group/other writable")
    if expected is not None and text != expected:
        _reject("E207", f"{context} differs")
    return text


def _decode_stream(
    value: object,
    context: str,
    *,
    complete: bool,
) -> bytes:
    record = _keys(
        value,
        {
            "captured_base64",
            "captured_bytes",
            "sha256",
            "total_bytes",
            "truncated",
        },
        context,
    )
    encoded = _text(
        record["captured_base64"],
        f"{context}.captured_base64",
        empty=True,
        maximum=((MAX_STREAM_CAPTURE_BYTES + 2) // 3) * 4,
    )
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as error:
        raise D0ReceiptVerificationError(
            "E220", f"{context} base64 is invalid"
        ) from error
    if base64.b64encode(payload).decode("ascii") != encoded:
        _reject("E220", f"{context} base64 is noncanonical")
    captured = _integer(
        record["captured_bytes"],
        f"{context}.captured_bytes",
        maximum=MAX_STREAM_CAPTURE_BYTES,
    )
    total = _integer(
        record["total_bytes"],
        f"{context}.total_bytes",
        maximum=MAX_STREAM_TOTAL_BYTES,
    )
    if type(record["truncated"]) is not bool:
        _reject("E220", f"{context}.truncated is not Boolean")
    truncated = record["truncated"]
    if (
        captured != len(payload)
        or total < captured
        or truncated is not (total > captured)
        or (complete and truncated)
    ):
        _reject("E220", f"{context} capture accounting differs")
    digest = _hex(record["sha256"], f"{context}.sha256")
    if not truncated and digest != hashlib.sha256(payload).hexdigest():
        _reject("E220", f"{context}.sha256 differs")
    return payload


def expected_environment(repository_root: str) -> dict[str, str]:
    return {
        "APPTAINER_CACHEDIR": f"{CAMPAIGN_ROOT}/apptainer-cache",
        "APPTAINER_TMPDIR": f"{CAMPAIGN_ROOT}/apptainer-tmp",
        "CEREBRAS_INSTALL_PATH": SDK_DIRECTORY,
        "HOME": f"{CAMPAIGN_ROOT}/home",
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": f"{SDK_DIRECTORY}:/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": repository_root,
        "TZ": "UTC",
    }


def expected_g1s() -> dict[str, object]:
    return {
        "final_tagged_replica": {
            "artifact_digest": FINAL_G1S_ARTIFACT_DIGEST,
            "artifact_id": FINAL_G1S_ARTIFACT_ID,
            "artifact_name": FINAL_G1S_ARTIFACT_NAME,
            "artifact_size_bytes": FINAL_G1S_ARTIFACT_SIZE,
            "job_id": FINAL_G1S_JOB_ID,
            "junit_sha256": FINAL_G1S_JUNIT_SHA256,
            "outer_result_sha256": FINAL_G1S_OUTER_SHA256,
            "receipt_sha256": FINAL_G1S_RECEIPT_SHA256,
            "run_attempt": FINAL_G1S_RUN_ATTEMPT,
            "run_id": FINAL_G1S_RUN_ID,
            "status": "qualified",
            "stderr_sha256": EMPTY_SHA256,
            "stdout_sha256": FINAL_G1S_STDOUT_SHA256,
        },
        "parent_source_qualification": {
            "commit": PARENT_COMMIT,
            "source_gate_outer_result_sha256": PARENT_OUTER_SHA256,
            "source_gate_receipt_sha256": PARENT_RECEIPT_SHA256,
            "source_manifest": {
                "entry_count": PARENT_MANIFEST_ENTRY_COUNT,
                "path": PARENT_MANIFEST_PATH,
                "records_sha256": PARENT_MANIFEST_RECORDS_SHA256,
                "sha256": PARENT_MANIFEST_SHA256,
                "size_bytes": PARENT_MANIFEST_SIZE_BYTES,
            },
            "status": "qualified",
            "tag": PARENT_TAG,
            "tag_object": PARENT_TAG_OBJECT,
            "tree": PARENT_TREE,
        },
        "qualified": True,
    }


def expected_g1l() -> dict[str, object]:
    return {
        "claim_path": G1L_CLAIM_PATH,
        "claim_sha256": G1L_CLAIM_SHA256,
        "live_verification_result": G1L_LIVE_RESULT,
        "live_verification_sha256": G1L_LIVE_SHA256,
        "qualified": True,
        "receipt_path": G1L_RECEIPT_PATH,
        "receipt_sha256": G1L_RECEIPT_SHA256,
        "run_name": RUN_NAME,
        "sidecar_path": G1L_SIDECAR_PATH,
        "sidecar_sha256": G1L_SIDECAR_SHA256,
        "status": "verified-qualified",
    }


def expected_tcb(repository_root: str) -> list[dict[str, object]]:
    probe = f"{repository_root}/{CONTROL_BINDINGS['version_probe'][0]}"
    records = [
        {
            "mode_octal": "0755",
            "path": APPTAINER_PATH,
            "resolved_path": APPTAINER_PATH,
            "role": "apptainer",
            "sha256": "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583",
            "size_bytes": 47_876_784,
        },
        {
            "mode_octal": "0755",
            "path": CSLC_PATH,
            "resolved_path": CSLC_PATH,
            "role": "cslc",
            "sha256": "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3",
            "size_bytes": 413,
        },
        {
            "mode_octal": "0755",
            "path": CS_PYTHON_PATH,
            "resolved_path": CS_PYTHON_PATH,
            "role": "cs_python",
            "sha256": "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6",
            "size_bytes": 881,
        },
        {
            "mode_octal": "0755",
            "path": IN_SIF_DRIVER_PATH,
            "resolved_path": IN_SIF_DRIVER_PATH,
            "role": "in_sif_cslc_driver",
            "sha256": "2e9df78a57195087745d02dd4df6ca8880976fa4634ed23ad358544643312e35",
            "size_bytes": 117_616,
        },
        {
            "mode_octal": "0755",
            "path": IN_SIF_PYTHON_PATH,
            "resolved_path": IN_SIF_PYTHON_RESOLVED_PATH,
            "role": "in_sif_python",
            "sha256": "39803b35bcbcc580b50c12f32341a4fd61f0c389fa071f00a04c53d4f68773f7",
            "size_bytes": 28_448,
        },
        {
            "mode_octal": "0755",
            "path": SDK_DEBUG_SHELL_PATH,
            "resolved_path": SDK_DEBUG_SHELL_PATH,
            "role": "sdk_debug_shell",
            "sha256": "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9",
            "size_bytes": 2_054,
        },
        {
            "mode_octal": "0755",
            "path": SDK_SIF_PATH,
            "resolved_path": SDK_SIF_PATH,
            "role": "sdk_sif",
            "sha256": "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a",
            "size_bytes": 3_456_897_024,
        },
        {
            "mode_octal": "0755",
            "path": probe,
            "resolved_path": probe,
            "role": "version_probe",
            "sha256": CONTROL_BINDINGS["version_probe"][2],
            "size_bytes": CONTROL_BINDINGS["version_probe"][3],
        },
        {
            "mode_octal": "0755",
            "path": PROBE_INTERPRETER_PATH,
            "resolved_path": PROBE_INTERPRETER_PATH,
            "role": "version_probe_interpreter",
            "sha256": "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42",
            "size_bytes": 129_784,
        },
    ]
    return sorted(records, key=lambda item: str(item["role"]))


def _validate_attempt(value: object) -> tuple[str, str]:
    record = _keys(
        value,
        {
            "campaign_root",
            "campaign_root_mode_octal",
            "ended_utc",
            "freshly_created",
            "observation_class",
            "one_shot_claim",
            "rerun_permitted",
            "run_name",
            "started_utc",
        },
        "attempt",
    )
    if (
        record["campaign_root"] != CAMPAIGN_ROOT
        or record["campaign_root_mode_octal"] != "0700"
        or record["freshly_created"] is not True
        or record["observation_class"] != OBSERVATION_CLASS
        or record["rerun_permitted"] is not False
        or record["run_name"] != RUN_NAME
    ):
        _reject("E300", "attempt one-shot boundary differs")
    started = _timestamp(record["started_utc"], "attempt.started_utc")
    ended = _timestamp(record["ended_utc"], "attempt.ended_utc")
    if started > ended:
        _reject("E300", "attempt timestamps are reversed")
    claim = _keys(
        record["one_shot_claim"],
        {"mode_octal", "path", "sha256", "size_bytes"},
        "attempt.one_shot_claim",
    )
    payload = f"waferqeq-exp016-d0-attempt-v1 {RUN_NAME}\n".encode("ascii")
    if claim != {
        "mode_octal": "0600",
        "path": f"{CAMPAIGN_ROOT}/{CLAIM_NAME}",
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }:
        _reject("E300", "attempt claim differs")
    return started, ended


def _source_artifact_digest(value: object, context: str) -> str:
    text = _text(value, context, maximum=71)
    if not text.startswith("sha256:") or _HEX64.fullmatch(text[7:]) is None:
        _reject("E310", f"{context} is not a sha256 artifact digest")
    return text


def _validate_source_qualification(
    value: object,
    *,
    head: str,
    source_tag_object: str,
    tree: str,
    manifest_path: str,
    manifest_sha256: str,
    manifest_size_bytes: int,
) -> dict[str, object]:
    record = _keys(
        value,
        {"causal_chain_complete", "controls", "pretag", "tagged"},
        "source.source_qualification",
    )
    if record["causal_chain_complete"] is not True:
        _reject("E310", "source qualification causal chain is incomplete")
    controls = _keys(
        record["controls"],
        set(SOURCE_QUALIFICATION_CONTROL_PATHS),
        "source.source_qualification.controls",
    )
    for role, expected_path in SOURCE_QUALIFICATION_CONTROL_PATHS.items():
        control = _keys(
            controls[role],
            {"path", "sha256", "size_bytes"},
            f"source.source_qualification.controls.{role}",
        )
        if (
            _relative(
                control["path"],
                f"source.source_qualification.controls.{role}.path",
            )
            != expected_path
        ):
            _reject("E310", f"source qualification control {role} path differs")
        _hex(
            control["sha256"],
            f"source.source_qualification.controls.{role}.sha256",
        )
        _integer(
            control["size_bytes"],
            f"source.source_qualification.controls.{role}.size_bytes",
            minimum=1,
            maximum=MAX_EMBEDDED_JSON_BYTES,
        )
    if controls["source_manifest"] != {
        "path": manifest_path,
        "sha256": manifest_sha256,
        "size_bytes": manifest_size_bytes,
    }:
        _reject("E310", "source manifest identity differs within source")

    pretag = _keys(
        record["pretag"],
        {
            "artifacts",
            "designated_replica",
            "job_id",
            "outer_result_sha256",
            "receipt_sha256",
            "run_attempt",
            "run_id",
            "status",
        },
        "source.source_qualification.pretag",
    )
    run_id = _integer(
        pretag["run_id"],
        "source.source_qualification.pretag.run_id",
        minimum=1,
    )
    if (
        pretag["status"] != "qualified"
        or pretag["designated_replica"] != 1
        or pretag["run_attempt"] != 1
    ):
        _reject("E310", "source pretag qualification policy differs")
    _integer(
        pretag["job_id"],
        "source.source_qualification.pretag.job_id",
        minimum=1,
    )
    _hex(
        pretag["outer_result_sha256"],
        "source.source_qualification.pretag.outer_result_sha256",
    )
    _hex(
        pretag["receipt_sha256"],
        "source.source_qualification.pretag.receipt_sha256",
    )
    artifacts = _arr(
        pretag["artifacts"],
        "source.source_qualification.pretag.artifacts",
    )
    if len(artifacts) != 3:
        _reject("E310", "source pretag must retain exactly three replicas")
    artifact_ids: set[int] = set()
    for index, value_artifact in enumerate(artifacts, start=1):
        context = f"source.source_qualification.pretag.artifacts[{index - 1}]"
        artifact = _keys(
            value_artifact,
            {"digest", "id", "name", "replica", "size_bytes"},
            context,
        )
        artifact_id = _integer(artifact["id"], f"{context}.id", minimum=1)
        if artifact_id in artifact_ids:
            _reject("E310", "source pretag artifact IDs are not distinct")
        artifact_ids.add(artifact_id)
        if artifact["replica"] != index:
            _reject("E310", "source pretag artifacts are not ordered 1..3")
        if artifact["name"] != (
            f"exp016-d0-source-v3-pretag-replica-{index}-{head}-{run_id}-1"
        ):
            _reject("E310", "source pretag artifact name differs")
        _source_artifact_digest(artifact["digest"], f"{context}.digest")
        _integer(
            artifact["size_bytes"],
            f"{context}.size_bytes",
            minimum=1,
            maximum=MAX_TREE_BYTES,
        )

    tagged = _keys(
        record["tagged"],
        {
            "artifact",
            "job_id",
            "outer_result_sha256",
            "receipt_sha256",
            "run_attempt",
            "run_id",
            "source_tag_commit",
            "source_tag_object",
            "source_tag_tree",
            "status",
        },
        "source.source_qualification.tagged",
    )
    tagged_run_id = _integer(
        tagged["run_id"],
        "source.source_qualification.tagged.run_id",
        minimum=1,
    )
    if (
        tagged["status"] != "qualified"
        or tagged["run_attempt"] != 1
        or tagged["source_tag_commit"] != head
        or tagged["source_tag_object"] != source_tag_object
        or tagged["source_tag_tree"] != tree
    ):
        _reject("E310", "source tagged qualification binding differs")
    _integer(
        tagged["job_id"],
        "source.source_qualification.tagged.job_id",
        minimum=1,
    )
    _hex(
        tagged["outer_result_sha256"],
        "source.source_qualification.tagged.outer_result_sha256",
    )
    _hex(
        tagged["receipt_sha256"],
        "source.source_qualification.tagged.receipt_sha256",
    )
    artifact = _keys(
        tagged["artifact"],
        {"digest", "id", "name", "size_bytes"},
        "source.source_qualification.tagged.artifact",
    )
    _integer(
        artifact["id"],
        "source.source_qualification.tagged.artifact.id",
        minimum=1,
    )
    if artifact["name"] != f"exp016-d0-source-v3-{head}-{tagged_run_id}-1":
        _reject("E310", "source tagged artifact name differs")
    _source_artifact_digest(
        artifact["digest"],
        "source.source_qualification.tagged.artifact.digest",
    )
    _integer(
        artifact["size_bytes"],
        "source.source_qualification.tagged.artifact.size_bytes",
        minimum=1,
        maximum=MAX_TREE_BYTES,
    )
    return record


def _validate_source(value: object) -> tuple[dict[str, object], str]:
    record = _keys(
        value,
        {
            "clean",
            "contract_diff_allowlist",
            "contract_diff_matches",
            "detached_head",
            "exact_tags",
            "head",
            "manifest_entry_count",
            "manifest_path",
            "manifest_records_sha256",
            "manifest_sha256",
            "manifest_size_bytes",
            "manifest_workspace_equal",
            "origin",
            "parent_v4_commit",
            "qualification_tag_object",
            "parent_v4_is_ancestor",
            "parent_v4_tag",
            "parent_v4_tag_object",
            "parent_v4_tree",
            "repository_root",
            "requested_source_tag",
            "source_tag_object",
            "source_tag_points_to_head",
            "source_qualification",
            "tree",
        },
        "source",
    )
    for name in (
        "clean",
        "contract_diff_matches",
        "detached_head",
        "manifest_workspace_equal",
        "parent_v4_is_ancestor",
        "source_tag_points_to_head",
    ):
        if record[name] is not True:
            _reject("E310", f"source.{name} is not true")
    repository_root = _absolute(record["repository_root"], "source.repository_root")
    if (
        record["origin"] != EXPECTED_ORIGIN
        or record["requested_source_tag"] != EXPECTED_SOURCE_TAG
        or record["exact_tags"] != EXPECTED_HEAD_TAGS
        or record["parent_v4_tag"] != PARENT_TAG
        or record["parent_v4_tag_object"] != PARENT_TAG_OBJECT
        or record["parent_v4_commit"] != PARENT_COMMIT
        or record["parent_v4_tree"] != PARENT_TREE
        or record["manifest_path"] != D0_MANIFEST_PATH
    ):
        _reject("E310", "source custody binding differs")
    head = _hex(record["head"], "source.head", 40)
    tree = _hex(record["tree"], "source.tree", 40)
    source_tag_object = _hex(
        record["source_tag_object"], "source.source_tag_object", 40
    )
    _hex(
        record["qualification_tag_object"],
        "source.qualification_tag_object",
        40,
    )
    _hex(record["manifest_sha256"], "source.manifest_sha256")
    _hex(record["manifest_records_sha256"], "source.manifest_records_sha256")
    _integer(record["manifest_entry_count"], "source.manifest_entry_count", minimum=1)
    _integer(
        record["manifest_size_bytes"],
        "source.manifest_size_bytes",
        minimum=1,
        maximum=MAX_EMBEDDED_JSON_BYTES,
    )
    allowlist = [
        _relative(item, f"source.contract_diff_allowlist[{index}]")
        for index, item in enumerate(
            _arr(record["contract_diff_allowlist"], "source.contract_diff_allowlist")
        )
    ]
    if not allowlist or allowlist != sorted(set(allowlist)):
        _reject("E310", "source diff allowlist is not unique and sorted")
    for required in (
        D0_CONTRACT_PATH,
        CONTROL_BINDINGS["runner"][0],
        CONTROL_BINDINGS["verifier"][0],
    ):
        if required not in allowlist:
            _reject("E310", "source diff allowlist omits a D0 control")
    _validate_source_qualification(
        record["source_qualification"],
        head=head,
        source_tag_object=source_tag_object,
        tree=tree,
        manifest_path=str(record["manifest_path"]),
        manifest_sha256=str(record["manifest_sha256"]),
        manifest_size_bytes=int(record["manifest_size_bytes"]),
    )
    return record, repository_root


def _validate_source_contract_binding(
    source: dict[str, object],
    contract: dict[str, object],
) -> None:
    qualification = _obj(
        source["source_qualification"],
        "source.source_qualification",
    )
    controls = _obj(
        qualification["controls"],
        "source.source_qualification.controls",
    )
    if controls["contract"] != {
        "path": contract["path"],
        "sha256": contract["sha256"],
        "size_bytes": contract["size_bytes"],
    }:
        _reject("E310", "source qualification/top contract identity differs")


def _validate_contract(
    value: object,
    repository_root: str,
) -> dict[str, object]:
    record = _keys(
        value,
        {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"},
        "contract",
    )
    if (
        record["path"] != D0_CONTRACT_PATH
        or record["resolved_path"] != f"{repository_root}/{D0_CONTRACT_PATH}"
    ):
        _reject("E320", "contract path binding differs")
    _mode(record["mode_octal"], "contract.mode_octal", "0644")
    _hex(record["sha256"], "contract.sha256")
    _integer(record["size_bytes"], "contract.size_bytes", minimum=1)
    return record


def _validate_controls(
    value: object,
    contract: dict[str, object],
) -> None:
    controls = _keys(value, set(CONTROL_BINDINGS), "controls")
    for role, (path, mode, digest, size) in CONTROL_BINDINGS.items():
        record = _keys(
            controls[role],
            {"mode_octal", "path", "sha256", "size_bytes"},
            f"controls.{role}",
        )
        if record["path"] != path:
            _reject("E330", f"controls.{role}.path differs")
        _mode(record["mode_octal"], f"controls.{role}.mode_octal", mode)
        observed_digest = _hex(record["sha256"], f"controls.{role}.sha256")
        observed_size = _integer(
            record["size_bytes"], f"controls.{role}.size_bytes", minimum=1
        )
        if digest is not None and observed_digest != digest:
            _reject("E330", f"controls.{role}.sha256 differs")
        if size is not None and observed_size != size:
            _reject("E330", f"controls.{role}.size_bytes differs")
    frozen = controls["contract"]
    if any(
        frozen[name] != contract[name]
        for name in ("mode_octal", "path", "sha256", "size_bytes")
    ):
        _reject("E330", "contract identity differs between sections")


def _validate_environment(value: object, repository_root: str) -> str:
    record = _keys(value, {"literal", "sha256"}, "environment")
    expected = expected_environment(repository_root)
    if record["literal"] != expected:
        _reject("E340", "literal environment differs")
    digest = hashlib.sha256(canonical_json_bytes(expected)).hexdigest()
    if record["sha256"] != digest:
        _reject("E340", "literal environment digest differs")
    if any(
        key in {"CMADDR", "CS_IP_ADDR"}
        or key.startswith(("APPTAINERENV_", "SINGULARITYENV_"))
        for key in expected
    ):
        _reject("E340", "literal environment contains an endpoint key")
    return digest


def _validate_gates(receipt: dict[str, object]) -> None:
    if receipt["g1s_evidence"] != expected_g1s():
        _reject("E350", "G1-S parent/final evidence differs")
    if receipt["g1l_evidence"] != expected_g1l():
        _reject("E350", "G1-L evidence differs")
    live = canonical_json_bytes(G1L_LIVE_RESULT) + b"\n"
    if hashlib.sha256(live).hexdigest() != G1L_LIVE_SHA256:
        _reject("E350", "frozen G1-L live-result binding is inconsistent")
    if receipt["host"] != EXPECTED_HOST:
        _reject("E350", "same-host identity differs")


def _validate_network(value: object) -> None:
    record = _keys(
        value,
        {"endpoint_aliases_present", "endpoint_keys_present", "post", "pre"},
        "network",
    )
    if (
        record["endpoint_aliases_present"] != []
        or record["endpoint_keys_present"] != []
    ):
        _reject("E360", "endpoint environment is present")
    paths = {
        "ipv4_route": "/proc/net/route",
        "ipv6_route": "/proc/net/ipv6_route",
        "net_dev": "/proc/net/dev",
        "resolv_conf": "/etc/resolv.conf",
    }
    for phase in ("pre", "post"):
        snapshot = _keys(record[phase], set(paths), f"network.{phase}")
        for name, path in paths.items():
            identity = _keys(
                snapshot[name],
                {"path", "resolved_path", "sha256", "size_bytes"},
                f"network.{phase}.{name}",
            )
            if identity["path"] != path:
                _reject("E360", f"network.{phase}.{name}.path differs")
            _absolute(
                identity["resolved_path"], f"network.{phase}.{name}.resolved_path"
            )
            _hex(identity["sha256"], f"network.{phase}.{name}.sha256")
            _integer(
                identity["size_bytes"],
                f"network.{phase}.{name}.size_bytes",
                maximum=1_048_576,
            )


def _validate_tcb(value: object, repository_root: str) -> None:
    record = _keys(
        value,
        {
            "g1l_external_tcb_sha256",
            "post",
            "post_sha256",
            "pre",
            "pre_sha256",
            "unchanged",
        },
        "external_tcb",
    )
    expected = expected_tcb(repository_root)
    if record["pre"] != expected or record["post"] != expected:
        _reject("E370", "external TCB projection differs")
    digest = hashlib.sha256(canonical_json_bytes(expected)).hexdigest()
    if (
        record["pre_sha256"] != digest
        or record["post_sha256"] != digest
        or record["unchanged"] is not True
    ):
        _reject("E370", "external TCB pre/post binding differs")
    _hex(record["g1l_external_tcb_sha256"], "external_tcb.g1l_external_tcb_sha256")


def _validate_census(value: object, context: str) -> None:
    rows = _arr(value, context)
    if len(rows) > MAX_CENSUS_ROWS:
        _reject("E380", f"{context} exceeds its bound")
    order: list[tuple[int, int]] = []
    for index, row_value in enumerate(rows):
        row = _keys(
            row_value,
            {"cgroup", "comm", "gid", "pid", "ppid", "start_ticks", "uid"},
            f"{context}[{index}]",
        )
        _text(row["cgroup"], f"{context}[{index}].cgroup")
        _text(row["comm"], f"{context}[{index}].comm")
        for name in ("gid", "pid", "ppid", "start_ticks", "uid"):
            _integer(row[name], f"{context}[{index}].{name}")
        order.append((row["pid"], row["start_ticks"]))
    if order != sorted(set(order)):
        _reject("E380", f"{context} is not unique and sorted")


def _validate_exclusivity(value: object) -> None:
    record = _keys(
        value,
        {
            "cleanup_verified",
            "lock",
            "monitor",
            "post_census",
            "pre_census",
            "unexpected_post",
            "unexpected_pre",
        },
        "exclusivity",
    )
    lock = _keys(
        record["lock"],
        {"acquired", "mode_octal", "path", "shared_across_campaigns"},
        "exclusivity.lock",
    )
    if lock != {
        "acquired": True,
        "mode_octal": "0600",
        "path": SHARED_LOCK_PATH,
        "shared_across_campaigns": True,
    }:
        _reject("E380", "shared compiler/simulator lock differs")
    monitor = _keys(
        record["monitor"],
        {
            "anomalies",
            "complete",
            "interval_milliseconds",
            "sample_count",
            "started_before_processes",
            "stopped_after_processes",
        },
        "exclusivity.monitor",
    )
    if (
        monitor["anomalies"] != []
        or monitor["complete"] is not True
        or monitor["interval_milliseconds"] != MONITOR_INTERVAL_MILLISECONDS
        or monitor["started_before_processes"] is not True
        or monitor["stopped_after_processes"] is not True
        or record["cleanup_verified"] is not True
        or record["unexpected_pre"] != []
        or record["unexpected_post"] != []
    ):
        _reject("E380", "continuous exclusivity/cleanup differs")
    _integer(monitor["sample_count"], "exclusivity.monitor.sample_count", minimum=1)
    _validate_census(record["pre_census"], "exclusivity.pre_census")
    _validate_census(record["post_census"], "exclusivity.post_census")


_PROCESS_KEYS = {
    "argv",
    "capture_complete",
    "cwd",
    "duration_ns",
    "ended_utc",
    "environment_sha256",
    "executable",
    "exit_status",
    "group_termination_attempted",
    "group_termination_result",
    "interruption_signal",
    "output_limit_exceeded",
    "started_utc",
    "stderr",
    "stdout",
    "timed_out",
}


def _validate_process(
    value: object,
    context: str,
    *,
    expected_argv: list[str],
    expected_executable: str,
    environment_sha256: str,
    attempt_started: str,
    attempt_ended: str,
    success: bool,
) -> tuple[dict[str, object], bytes, bytes]:
    record = _keys(value, _PROCESS_KEYS, context)
    if record["argv"] != expected_argv or record["executable"] != expected_executable:
        _reject("E390", f"{context} executable/argv differs")
    cwd = _absolute(record["cwd"], f"{context}.cwd")
    try:
        PurePosixPath(cwd).relative_to(PurePosixPath(CAMPAIGN_ROOT))
    except ValueError:
        _reject("E390", f"{context}.cwd escapes the campaign")
    if PurePosixPath(cwd).name != "source-package":
        _reject("E390", f"{context}.cwd is not the emitted package")
    if record["environment_sha256"] != environment_sha256:
        _reject("E390", f"{context}.environment_sha256 differs")
    started = _timestamp(record["started_utc"], f"{context}.started_utc")
    ended = _timestamp(record["ended_utc"], f"{context}.ended_utc")
    if started > ended or started < attempt_started or ended > attempt_ended:
        _reject("E390", f"{context} timestamps escape the attempt")
    _integer(record["duration_ns"], f"{context}.duration_ns")
    stdout = _decode_stream(record["stdout"], f"{context}.stdout", complete=success)
    stderr = _decode_stream(record["stderr"], f"{context}.stderr", complete=success)
    for name in (
        "capture_complete",
        "group_termination_attempted",
        "output_limit_exceeded",
        "timed_out",
    ):
        if type(record[name]) is not bool:
            _reject("E390", f"{context}.{name} is not Boolean")
    if record["exit_status"] is not None:
        _integer(record["exit_status"], f"{context}.exit_status")
    if record["interruption_signal"] is not None:
        _integer(
            record["interruption_signal"], f"{context}.interruption_signal", minimum=1
        )
    _text(record["group_termination_result"], f"{context}.group_termination_result")
    if success and (
        record["exit_status"] != 0
        or record["capture_complete"] is not True
        or record["group_termination_attempted"] is not False
        or record["group_termination_result"] != "not-needed"
        or record["interruption_signal"] is not None
        or record["output_limit_exceeded"] is not False
        or record["timed_out"] is not False
    ):
        _reject("E390", f"{context} is not a clean successful process")
    return record, stdout, stderr


def _validate_processes(
    value: object,
    *,
    repository_root: str,
    environment_sha256: str,
    started: str,
    ended: str,
    success: bool,
) -> dict[str, object]:
    processes = _obj(value, "processes")
    if set(processes) not in (
        set(),
        {"version_probe"},
        {"version_probe", "compile"},
    ):
        _reject("E390", "process journal is not an execution prefix")
    if success and set(processes) != {"version_probe", "compile"}:
        _reject("E390", "passing process journal is incomplete")
    if "version_probe" in processes:
        _probe, stdout, stderr = _validate_process(
            processes["version_probe"],
            "processes.version_probe",
            expected_argv=VERSION_PROBE_ARGV,
            expected_executable=f"{repository_root}/{CONTROL_BINDINGS['version_probe'][0]}",
            environment_sha256=environment_sha256,
            attempt_started=started,
            attempt_ended=ended,
            success=success or "compile" in processes,
        )
        if (success or "compile" in processes) and (
            stdout != EXPECTED_VERSION_STDOUT or stderr != b""
        ):
            _reject("E390", "version probe bytes differ")
    if "compile" in processes:
        compile_record, _stdout, _stderr = _validate_process(
            processes["compile"],
            "processes.compile",
            expected_argv=COMPILE_ARGV,
            expected_executable=CSLC_PATH,
            environment_sha256=environment_sha256,
            attempt_started=started,
            attempt_ended=ended,
            success=success,
        )
        if processes["version_probe"]["ended_utc"] > compile_record["started_utc"]:
            _reject("E390", "compiler overlaps or precedes the version probe")
    return processes


def _validate_tree(value: object) -> dict[str, object]:
    tree = _keys(
        value,
        {
            "complete_tree_sha256",
            "directories",
            "entry_count",
            "file_tree_sha256",
            "files",
            "root_mode_octal",
            "total_bytes",
        },
        "worker_evidence.tree",
    )
    _mode(tree["root_mode_octal"], "worker_evidence.tree.root_mode_octal")
    directories = _arr(tree["directories"], "worker_evidence.tree.directories")
    files = _arr(tree["files"], "worker_evidence.tree.files")
    directory_paths: list[str] = []
    for index, value_item in enumerate(directories):
        item = _keys(
            value_item,
            {"mode_octal", "path"},
            f"worker_evidence.tree.directories[{index}]",
        )
        _mode(
            item["mode_octal"], f"worker_evidence.tree.directories[{index}].mode_octal"
        )
        directory_paths.append(
            _relative(item["path"], f"worker_evidence.tree.directories[{index}].path")
        )
    file_paths: list[str] = []
    total = 0
    file_identity: list[dict[str, object]] = []
    for index, value_item in enumerate(files):
        item = _keys(
            value_item,
            {"mode_octal", "path", "sha256", "size_bytes"},
            f"worker_evidence.tree.files[{index}]",
        )
        _mode(item["mode_octal"], f"worker_evidence.tree.files[{index}].mode_octal")
        path = _relative(item["path"], f"worker_evidence.tree.files[{index}].path")
        digest = _hex(item["sha256"], f"worker_evidence.tree.files[{index}].sha256")
        size = _integer(
            item["size_bytes"],
            f"worker_evidence.tree.files[{index}].size_bytes",
            maximum=MAX_TREE_BYTES,
        )
        total += size
        file_paths.append(path)
        file_identity.append({"path": path, "sha256": digest, "size_bytes": size})
    if (
        not file_paths
        or directory_paths != sorted(set(directory_paths))
        or file_paths != sorted(set(file_paths))
        or total != tree["total_bytes"]
    ):
        _reject("E400", "worker tree closure/order/bytes differ")
    _integer(
        tree["entry_count"],
        "worker_evidence.tree.entry_count",
        minimum=len(files) + len(directories),
        maximum=MAX_TREE_ENTRIES,
    )
    _integer(
        tree["total_bytes"], "worker_evidence.tree.total_bytes", maximum=MAX_TREE_BYTES
    )
    complete = {
        "directories": directories,
        "files": files,
        "root_mode_octal": tree["root_mode_octal"],
    }
    if (
        tree["file_tree_sha256"]
        != hashlib.sha256(canonical_json_bytes(file_identity)).hexdigest()
        or tree["complete_tree_sha256"]
        != hashlib.sha256(canonical_json_bytes(complete)).hexdigest()
    ):
        _reject("E400", "worker tree digest differs")
    return tree


def _json_evidence(
    value: object,
    context: str,
) -> tuple[dict[str, object], bytes, dict[str, object]]:
    record = _keys(value, {"bytes_base64", "path", "sha256", "size_bytes"}, context)
    path = _absolute(record["path"], f"{context}.path")
    try:
        PurePosixPath(path).relative_to(PurePosixPath(CAMPAIGN_ROOT))
    except ValueError:
        _reject("E410", f"{context}.path escapes the campaign")
    encoded = _text(
        record["bytes_base64"],
        f"{context}.bytes_base64",
        maximum=((MAX_EMBEDDED_JSON_BYTES + 2) // 3) * 4,
    )
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error) as error:
        raise D0ReceiptVerificationError(
            "E410", f"{context} base64 is invalid"
        ) from error
    if (
        base64.b64encode(payload).decode("ascii") != encoded
        or record["size_bytes"] != len(payload)
        or record["sha256"] != hashlib.sha256(payload).hexdigest()
        or len(payload) > MAX_EMBEDDED_JSON_BYTES
    ):
        _reject("E410", f"{context} byte identity differs")
    return record, payload, _parse(payload, context, MAX_EMBEDDED_JSON_BYTES)


def _projection(process: dict[str, object]) -> dict[str, object]:
    return {
        name: process[name]
        for name in (
            "capture_complete",
            "duration_ns",
            "ended_utc",
            "exit_status",
            "group_termination_attempted",
            "group_termination_result",
            "output_limit_exceeded",
            "started_utc",
            "stderr",
            "stdout",
            "timed_out",
        )
    }


_WORKER_IDENTITY_KEYS = {
    "available",
    "device",
    "error",
    "inode",
    "mtime_ns",
    "sha256",
    "size_bytes",
}


def _failed_worker_identity(
    value: object,
    context: str,
    *,
    expected_sha256: str,
    expected_size_bytes: int,
) -> dict[str, object]:
    identity = _keys(value, _WORKER_IDENTITY_KEYS, context)
    if identity["available"] is not True or identity["error"] is not None:
        _reject("E421", f"{context} is unavailable")
    for name in ("device", "inode", "mtime_ns", "size_bytes"):
        _integer(identity[name], f"{context}.{name}")
    _hex(identity["sha256"], f"{context}.sha256")
    if (
        identity["sha256"] != expected_sha256
        or identity["size_bytes"] != expected_size_bytes
    ):
        _reject("E421", f"{context} identity differs")
    return identity


def _failed_source_records(value: object) -> list[dict[str, object]]:
    values = _arr(value, "embedded worker receipt.source.files")
    records: list[dict[str, object]] = []
    paths: list[str] = []
    for index, raw_record in enumerate(values):
        context = f"embedded worker receipt.source.files[{index}]"
        record = _keys(raw_record, {"path", "sha256", "size_bytes"}, context)
        path = _relative(record["path"], f"{context}.path")
        digest = _hex(record["sha256"], f"{context}.sha256")
        size = _integer(record["size_bytes"], f"{context}.size_bytes")
        paths.append(path)
        records.append({"path": path, "sha256": digest, "size_bytes": size})
    if paths != sorted(set(paths)):
        _reject(
            "E421",
            "embedded worker source files are not safe, unique, and path-sorted",
        )
    return records


def _failed_worker_source(value: object) -> dict[str, object]:
    source = _keys(
        value,
        {
            "closure_sha256",
            "device_program_sha256",
            "files",
            "image_sha256",
            "package_bytes",
            "package_manifest_sha256",
            "package_tree_sha256",
        },
        "embedded worker receipt.source",
    )
    for name in (
        "closure_sha256",
        "device_program_sha256",
        "image_sha256",
        "package_manifest_sha256",
        "package_tree_sha256",
    ):
        _hex(source[name], f"embedded worker receipt.source.{name}")
    records = _failed_source_records(source["files"])
    expected_closure = hashlib.sha256(canonical_json_bytes(records)).hexdigest()
    if source["closure_sha256"] != expected_closure:
        _reject("E421", "embedded worker source closure binding differs")
    _integer(
        source["package_bytes"],
        "embedded worker receipt.source.package_bytes",
        maximum=WORKER_MAX_TREE_BYTES,
    )
    return source


def _validate_failed_worker_package(
    source: dict[str, object],
    *,
    tree: dict[str, object],
) -> None:
    prefix = "source-package/"
    output_prefix = "source-package/out/"
    records: list[dict[str, object]] = []
    paths: list[str] = []
    for item in tree["files"]:
        full_path = str(item["path"])
        if not full_path.startswith(prefix) or full_path.startswith(output_prefix):
            continue
        path = _relative(
            full_path[len(prefix) :],
            "worker_evidence.tree static source-package path",
        )
        paths.append(path)
        records.append(
            {
                "path": path,
                "sha256": item["sha256"],
                "size_bytes": item["size_bytes"],
            }
        )
    if paths != sorted(set(paths)):
        _reject(
            "E423",
            "retained static source-package files are not unique/path-sorted",
        )
    manifests = [item for item in records if item["path"] == "manifest.json"]
    expected_tree = hashlib.sha256(canonical_json_bytes(records)).hexdigest()
    expected_bytes = sum(int(item["size_bytes"]) for item in records)
    if (
        source["package_tree_sha256"] != expected_tree
        or source["package_bytes"] != expected_bytes
        or len(manifests) != 1
        or source["package_manifest_sha256"] != manifests[0]["sha256"]
    ):
        _reject(
            "E423",
            "embedded worker source-package claims/tree binding differs",
        )


def _validate_failed_worker_compiler(
    value: object,
    *,
    processes: dict[str, object],
    repository_root: str,
) -> None:
    compiler = _keys(
        value,
        {"compile_launcher", "version_probe"},
        "embedded worker receipt.compiler",
    )
    launcher = _keys(
        compiler["compile_launcher"],
        {
            "identity_after_compile",
            "identity_after_probe",
            "identity_before",
            "requested_path",
            "resolved_path",
        },
        "embedded worker receipt.compiler.compile_launcher",
    )
    launcher_identities = [
        _failed_worker_identity(
            launcher[name],
            f"embedded worker receipt.compiler.compile_launcher.{name}",
            expected_sha256=CSLC_SHA256,
            expected_size_bytes=CSLC_SIZE_BYTES,
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    ]
    if (
        launcher["requested_path"] != CSLC_PATH
        or launcher["resolved_path"] != CSLC_PATH
        or launcher_identities[0] != launcher_identities[1]
        or launcher_identities[0] != launcher_identities[2]
    ):
        _reject("E421", "embedded compile-launcher identity differs")

    probe = _keys(
        compiler["version_probe"],
        {
            "host_launcher_argv",
            "identity_after_compile",
            "identity_after_probe",
            "identity_before",
            "internal_target_path",
            "process",
            "requested_path",
            "resolved_path",
            "target_argv",
        },
        "embedded worker receipt.compiler.version_probe",
    )
    probe_identities = [
        _failed_worker_identity(
            probe[name],
            f"embedded worker receipt.compiler.version_probe.{name}",
            expected_sha256=str(VERSION_PROBE_SHA256),
            expected_size_bytes=int(VERSION_PROBE_SIZE_BYTES),
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    ]
    expected_probe_path = f"{repository_root}/{CONTROL_BINDINGS['version_probe'][0]}"
    if (
        probe["host_launcher_argv"] != VERSION_PROBE_ARGV
        or probe["requested_path"] != expected_probe_path
        or probe["resolved_path"] != expected_probe_path
        or probe["internal_target_path"] != IN_SIF_DRIVER_PATH
        or probe["target_argv"] != [IN_SIF_DRIVER_PATH, "--version"]
        or probe_identities[0] != probe_identities[1]
        or probe_identities[0] != probe_identities[2]
        or probe["process"] != _projection(processes["version_probe"])
    ):
        _reject("E421", "embedded version-probe identity differs")


def _failed_output_records(value: object) -> list[dict[str, object]]:
    values = _arr(value, "embedded worker receipt.compiled_output.files")
    records: list[dict[str, object]] = []
    paths: list[str] = []
    for index, raw_record in enumerate(values):
        context = f"embedded worker receipt.compiled_output.files[{index}]"
        record = _keys(raw_record, {"path", "sha256", "size_bytes"}, context)
        path = _relative(record["path"], f"{context}.path")
        digest = _hex(record["sha256"], f"{context}.sha256")
        size = _integer(
            record["size_bytes"],
            f"{context}.size_bytes",
            maximum=WORKER_MAX_TREE_BYTES,
        )
        paths.append(path)
        records.append({"path": path, "sha256": digest, "size_bytes": size})
    if paths != sorted(set(paths)):
        _reject("E422", "embedded worker output files are not unique/sorted")
    return records


def _validate_failed_worker_output(
    value: object,
    *,
    tree: dict[str, object],
) -> None:
    output = _keys(
        value,
        {
            "exists",
            "files",
            "integrity_error",
            "relative_root",
            "total_bytes",
            "tree_sha256",
            "valid",
        },
        "embedded worker receipt.compiled_output",
    )
    if (
        output["exists"] is not True
        or output["valid"] is not True
        or output["integrity_error"] is not None
        or output["relative_root"] != "source-package/out"
        or "source-package/out"
        not in {str(item["path"]) for item in tree["directories"]}
    ):
        _reject("E422", "embedded failed-compile output status differs")
    claims = _failed_output_records(output["files"])
    _integer(
        output["total_bytes"],
        "embedded worker receipt.compiled_output.total_bytes",
        maximum=WORKER_MAX_TREE_BYTES,
    )
    _hex(output["tree_sha256"], "embedded worker receipt.compiled_output.tree_sha256")
    prefix = "source-package/out/"
    observed = [
        {
            "path": str(item["path"])[len(prefix) :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in tree["files"]
        if str(item["path"]).startswith(prefix)
    ]
    total_bytes = sum(int(item["size_bytes"]) for item in observed)
    if (
        claims != observed
        or output["total_bytes"] != total_bytes
        or output["tree_sha256"]
        != hashlib.sha256(canonical_json_bytes(claims)).hexdigest()
    ):
        _reject("E422", "failed-compile output/tree binding differs")


def _validate_retained_compile_failure(
    value: object,
    processes: dict[str, object],
    repository_root: str,
) -> None:
    if set(processes) != {"compile", "version_probe"}:
        _reject("E420", "retained compile failure process journal is incomplete")
    expected_worker_root = f"{CAMPAIGN_ROOT}/worker/compile"
    expected_cwd = f"{expected_worker_root}/source-package"
    if any(
        processes[name]["cwd"] != expected_cwd for name in ("version_probe", "compile")
    ):
        _reject("E420", "retained compile failure process cwd differs")
    compile_process = processes["compile"]
    if (
        type(compile_process["exit_status"]) is not int
        or compile_process["exit_status"] <= 0
        or compile_process["capture_complete"] is not True
        or compile_process["group_termination_attempted"] is not False
        or compile_process["group_termination_result"] != "not-needed"
        or compile_process["interruption_signal"] is not None
        or compile_process["output_limit_exceeded"] is not False
        or compile_process["timed_out"] is not False
    ):
        _reject("E420", "compiler is not a clean retained failure")
    _decode_stream(compile_process["stdout"], "processes.compile.stdout", complete=True)
    _decode_stream(compile_process["stderr"], "processes.compile.stderr", complete=True)

    evidence = _keys(value, {"importer", "raw_receipt", "tree"}, "worker_evidence")
    if evidence["importer"] is not None:
        _reject("E420", "retained compile failure importer is not null")
    raw_identity, _raw_payload, raw = _json_evidence(
        evidence["raw_receipt"], "worker_evidence.raw_receipt"
    )
    if raw_identity["path"] != f"{expected_worker_root}/{RAW_RECEIPT_NAME}":
        _reject("E420", "retained compile failure raw-receipt path differs")
    tree = _validate_tree(evidence["tree"])
    top_files = {
        str(item["path"]) for item in tree["files"] if "/" not in str(item["path"])
    }
    top_directories = {
        str(item["path"])
        for item in tree["directories"]
        if "/" not in str(item["path"])
    }
    if top_files != {RAW_RECEIPT_NAME} or top_directories != {"source-package"}:
        _reject("E420", "retained compile failure tree boundary differs")
    matching = [item for item in tree["files"] if item["path"] == RAW_RECEIPT_NAME]
    if (
        len(matching) != 1
        or matching[0]["mode_octal"] != "0600"
        or matching[0]["sha256"] != raw_identity["sha256"]
        or matching[0]["size_bytes"] != raw_identity["size_bytes"]
    ):
        _reject("E420", "retained failure tree/raw receipt binding differs")
    _keys(
        raw,
        {
            "compiled_output",
            "compiler",
            "host",
            "integrity",
            "invocation",
            "outcome",
            "receipt_schema",
            "receipt_version",
            "source",
            "trust",
            "wrapper",
        },
        "embedded worker receipt",
    )
    if (
        raw["receipt_schema"] != RAW_RECEIPT_SCHEMA
        or raw["receipt_version"] != RAW_RECEIPT_VERSION
        or raw["outcome"] != "compile-failed"
        or raw["trust"] != RAW_TRUST
    ):
        _reject("E420", "embedded failed worker receipt boundary differs")
    worker_binding = CONTROL_BINDINGS["worker"]
    if raw["wrapper"] != {
        "path": worker_binding[0],
        "sha256": worker_binding[2],
        "size_bytes": worker_binding[3],
    }:
        _reject("E420", "embedded failed worker wrapper identity differs")
    invocation = _keys(
        raw["invocation"],
        {"argv", "limits", "process", "shell", "working_directory"},
        "embedded worker receipt.invocation",
    )
    if (
        invocation["argv"] != COMPILE_ARGV
        or invocation["limits"] != WORKER_INVOCATION_LIMITS
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
        or invocation["process"] != _projection(compile_process)
    ):
        _reject("E420", "embedded failed worker invocation differs")
    _validate_failed_worker_compiler(
        raw["compiler"],
        processes=processes,
        repository_root=repository_root,
    )
    _obj(raw["host"], "embedded worker receipt.host")
    source = _failed_worker_source(raw["source"])
    integrity = _keys(
        raw["integrity"],
        {
            "compiler_unchanged",
            "compiler_version_probe_unchanged",
            "package_integrity_error",
            "package_tree_sha256_after",
            "source_closure_sha256_after",
            "source_package_unchanged",
            "source_unchanged",
        },
        "embedded worker receipt.integrity",
    )
    if (
        integrity["compiler_unchanged"] is not True
        or integrity["compiler_version_probe_unchanged"] is not True
        or integrity["source_unchanged"] is not True
        or integrity["source_package_unchanged"] is not True
        or integrity["package_integrity_error"] is not None
        or integrity["source_closure_sha256_after"] != source["closure_sha256"]
        or integrity["package_tree_sha256_after"] != source["package_tree_sha256"]
    ):
        _reject("E421", "embedded worker compiler/source/package integrity differs")
    _validate_failed_worker_package(source, tree=tree)
    _validate_failed_worker_output(raw["compiled_output"], tree=tree)


def _validate_worker(
    value: object,
    processes: dict[str, object],
    repository_root: str,
) -> None:
    evidence = _keys(value, {"importer", "raw_receipt", "tree"}, "worker_evidence")
    raw_identity, raw_payload, raw = _json_evidence(
        evidence["raw_receipt"], "worker_evidence.raw_receipt"
    )
    tree = _validate_tree(evidence["tree"])
    matching = [item for item in tree["files"] if item["path"] == RAW_RECEIPT_NAME]
    if len(matching) != 1 or any(
        matching[0][name] != raw_identity[name] for name in ("sha256", "size_bytes")
    ):
        _reject("E420", "worker tree/raw receipt binding differs")
    _keys(
        raw,
        {
            "compiled_output",
            "compiler",
            "host",
            "integrity",
            "invocation",
            "outcome",
            "receipt_schema",
            "receipt_version",
            "source",
            "trust",
            "wrapper",
        },
        "embedded worker receipt",
    )
    if (
        raw["receipt_schema"] != RAW_RECEIPT_SCHEMA
        or raw["receipt_version"] != RAW_RECEIPT_VERSION
        or raw["outcome"] != "compile-succeeded-development-only"
        or raw["trust"] != RAW_TRUST
    ):
        _reject("E420", "embedded worker schema/trust differs")
    wrapper = _keys(
        raw["wrapper"],
        {"path", "sha256", "size_bytes"},
        "embedded worker receipt.wrapper",
    )
    worker_binding = CONTROL_BINDINGS["worker"]
    if wrapper != {
        "path": worker_binding[0],
        "sha256": worker_binding[2],
        "size_bytes": worker_binding[3],
    }:
        _reject("E420", "embedded worker wrapper identity differs")
    invocation = _keys(
        raw["invocation"],
        {"argv", "limits", "process", "shell", "working_directory"},
        "embedded worker receipt.invocation",
    )
    if (
        invocation["argv"] != COMPILE_ARGV
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
        or invocation["process"] != _projection(processes["compile"])
    ):
        _reject("E420", "embedded compile process projection differs")
    compiler = _keys(
        raw["compiler"],
        {"compile_launcher", "version_probe"},
        "embedded worker receipt.compiler",
    )
    probe = _obj(
        compiler["version_probe"], "embedded worker receipt.compiler.version_probe"
    )
    if (
        probe.get("host_launcher_argv") != VERSION_PROBE_ARGV
        or probe.get("resolved_path")
        != f"{repository_root}/{CONTROL_BINDINGS['version_probe'][0]}"
        or probe.get("process") != _projection(processes["version_probe"])
    ):
        _reject("E420", "embedded version-probe projection differs")
    output = _obj(raw["compiled_output"], "embedded worker receipt.compiled_output")
    if (
        output.get("exists") is not True
        or output.get("valid") is not True
        or output.get("integrity_error") is not None
        or type(output.get("files")) is not list
        or not output["files"]
    ):
        _reject("E420", "embedded compiler output is not retained success")
    importer_identity, _importer_payload, importer = _json_evidence(
        evidence["importer"], "worker_evidence.importer"
    )
    if importer_identity["path"] == raw_identity["path"]:
        _reject("E420", "importer aliases the raw receipt")
    _keys(
        importer,
        {
            "authority",
            "checker_tcb",
            "compiler_fact_import",
            "input_tree",
            "invocation_profile",
            "namespace_custody",
            "observation_bounds",
            "observation_schema",
            "observation_status",
            "observation_version",
            "receipt",
            "source_package",
            "unknown_or_unverified",
        },
        "embedded importer observation",
    )
    if (
        importer["observation_schema"] != IMPORTER_SCHEMA
        or importer["observation_version"] != IMPORTER_VERSION
        or importer["observation_status"] != "partial-development-observation"
        or importer["authority"] != IMPORTER_AUTHORITY
        or importer["input_tree"] != tree
    ):
        _reject("E420", "embedded importer boundary/tree differs")
    namespace = _obj(
        importer["namespace_custody"], "embedded importer.namespace_custody"
    )
    if (
        namespace.get("content_treated_as_hostile") is not True
        or namespace.get("tree_identity_authoritative") is not False
        or namespace.get("path_race_closed_by_importer") is not False
    ):
        _reject("E420", "embedded importer hostile boundary differs")
    importer_receipt = _obj(importer["receipt"], "embedded importer.receipt")
    if importer_receipt.get("receipt_identity") != {
        "sha256": hashlib.sha256(raw_payload).hexdigest(),
        "size_bytes": len(raw_payload),
    }:
        _reject("E420", "importer/raw receipt identity differs")
    if not importer.get("unknown_or_unverified"):
        _reject("E420", "importer does not retain its unknowns")
    facts = canonical_json_bytes(importer["compiler_fact_import"])
    for forged in (
        b'"execution_eligible":true',
        b'"performance_eligible":true',
        b'"timing_eligible":true',
        b'"wse_launch_authorized":true',
    ):
        if forged in facts:
            _reject("E420", "hostile compiler facts forge eligibility")


def _validate_verification(value: object) -> None:
    record = _keys(
        value,
        {
            "attempt_claim_retained",
            "independent_verification_performed_in_receipt",
            "independent_verification_required",
            "receipt_path",
            "receipt_sidecar_path",
            "rerun_forbidden",
            "terminal_receipt_retained",
        },
        "verification",
    )
    if record != {
        "attempt_claim_retained": True,
        "independent_verification_performed_in_receipt": False,
        "independent_verification_required": True,
        "receipt_path": f"{CAMPAIGN_ROOT}/{RECEIPT_NAME}",
        "receipt_sidecar_path": f"{CAMPAIGN_ROOT}/{SIDECAR_NAME}",
        "rerun_forbidden": True,
        "terminal_receipt_retained": True,
    }:
        _reject("E430", "verification/retention boundary differs")


def _outcome(receipt: dict[str, object]) -> bool:
    errors = _arr(receipt["errors"], "errors")
    for index, value in enumerate(errors):
        error = _keys(value, {"code", "message", "step"}, f"errors[{index}]")
        for name in ("code", "message", "step"):
            _text(error[name], f"errors[{index}].{name}", maximum=1024)
    outcome = _keys(
        receipt["outcome"],
        {"compiler_observation_recorded", "next_gate", "reason_codes", "status"},
        "outcome",
    )
    reasons = _arr(outcome["reason_codes"], "outcome.reason_codes")
    if outcome["next_gate"] != NEXT_GATE or not all(
        type(item) is str and item for item in reasons
    ):
        _reject("E440", "outcome next gate/reasons differ")
    if outcome["status"] == PASS_STATUS:
        if outcome["compiler_observation_recorded"] is not True or reasons or errors:
            _reject("E440", "passing outcome flags differ")
        return True
    if outcome["status"] == FAIL_STATUS:
        if (
            outcome["compiler_observation_recorded"] is not False
            or not reasons
            or not errors
        ):
            _reject("E440", "failure outcome flags differ")
        return False
    _reject("E440", "outcome status differs")


def _validate_complete(
    receipt: dict[str, object],
    *,
    passing: bool,
    started: str,
    ended: str,
) -> None:
    source, repository_root = _validate_source(receipt["source"])
    contract = _validate_contract(receipt["contract"], repository_root)
    _validate_source_contract_binding(source, contract)
    _validate_controls(receipt["controls"], contract)
    environment_sha256 = _validate_environment(receipt["environment"], repository_root)
    _validate_gates(receipt)
    _validate_network(receipt["network"])
    _validate_tcb(receipt["external_tcb"], repository_root)
    _validate_exclusivity(receipt["exclusivity"])
    processes = _validate_processes(
        receipt["processes"],
        repository_root=repository_root,
        environment_sha256=environment_sha256,
        started=started,
        ended=ended,
        success=passing,
    )
    if passing:
        _validate_worker(receipt["worker_evidence"], processes, repository_root)
    elif receipt["worker_evidence"] is not None:
        _validate_retained_compile_failure(
            receipt["worker_evidence"],
            processes,
            repository_root,
        )
    del source


def validate_receipt(value: dict[str, object]) -> bool:
    """Purely validate a receipt and return whether it advances to F0."""

    receipt = _keys(value, _TOP_KEYS, "receipt")
    if receipt["schema"] != RECEIPT_SCHEMA or receipt["version"] != RECEIPT_VERSION:
        _reject("E300", "receipt schema/version differs")
    if receipt["authority"] != AUTHORITY:
        _reject("E300", "D0 authority closure differs")
    started, ended = _validate_attempt(receipt["attempt"])
    _validate_verification(receipt["verification"])
    passing = _outcome(receipt)
    if passing:
        if any(receipt[name] is None for name in _FAILURE_PREFIX):
            _reject("E450", "passing receipt omits required evidence")
        _validate_complete(receipt, passing=True, started=started, ended=ended)
        return True
    nonnull = {name for name in _FAILURE_PREFIX if receipt[name] is not None}
    expected = set(_FAILURE_PREFIX[: len(nonnull)])
    if nonnull != expected:
        _reject("E450", "failure evidence is not an acquisition prefix")
    if nonnull:
        prefix_receipt = dict(receipt)
        if "source" not in nonnull:
            _reject("E450", "failure prefix does not start with source")
        source, repository_root = _validate_source(receipt["source"])
        contract: dict[str, object] | None = None
        environment_sha256: str | None = None
        processes: dict[str, object] | None = None
        if "contract" in nonnull:
            contract = _validate_contract(receipt["contract"], repository_root)
            _validate_source_contract_binding(source, contract)
        if "controls" in nonnull:
            assert contract is not None
            _validate_controls(receipt["controls"], contract)
        if "environment" in nonnull:
            environment_sha256 = _validate_environment(
                receipt["environment"], repository_root
            )
        if "g1s_evidence" in nonnull and receipt["g1s_evidence"] != expected_g1s():
            _reject("E450", "failure G1-S evidence differs")
        if "g1l_evidence" in nonnull and receipt["g1l_evidence"] != expected_g1l():
            _reject("E450", "failure G1-L evidence differs")
        if "host" in nonnull and receipt["host"] != EXPECTED_HOST:
            _reject("E450", "failure host differs")
        if "network" in nonnull:
            _validate_network(receipt["network"])
        if "external_tcb" in nonnull:
            _validate_tcb(receipt["external_tcb"], repository_root)
        if "exclusivity" in nonnull:
            _validate_exclusivity(receipt["exclusivity"])
        if "processes" in nonnull:
            assert environment_sha256 is not None
            processes = _validate_processes(
                receipt["processes"],
                repository_root=repository_root,
                environment_sha256=environment_sha256,
                started=started,
                ended=ended,
                success=False,
            )
        if "worker_evidence" in nonnull:
            assert processes is not None
            _validate_retained_compile_failure(
                receipt["worker_evidence"],
                processes,
                repository_root,
            )
            if receipt["outcome"]["reason_codes"] != [
                "compiler-observation-failed"
            ] or receipt["errors"] != [
                {
                    "code": "compiler-observation-failed",
                    "message": (
                        "development compiler returned a retained compile failure"
                    ),
                    "step": "worker",
                }
            ]:
                _reject("E440", "retained compile failure terminal reason differs")
        del prefix_receipt, source
    return False


def load_receipt_bytes(payload: bytes) -> tuple[dict[str, object], bool]:
    value = _parse(payload, "D0 receipt", MAX_RECEIPT_BYTES)
    return value, validate_receipt(value)


def receipt_sha256(payload: bytes) -> str:
    load_receipt_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


def _result(
    receipt: dict[str, object],
    structurally_passing: bool,
    payload: bytes,
    *,
    verification_mode: str,
    same_host_live_checks_performed: bool,
) -> dict[str, object]:
    if verification_mode not in {
        RECEIPT_BYTES_MODE,
        OFFLINE_ARTIFACTS_MODE,
        SAME_HOST_LIVE_MODE,
    }:
        _reject("E590", "internal verification mode differs")
    if same_host_live_checks_performed and verification_mode != SAME_HOST_LIVE_MODE:
        _reject("E590", "live checks are inconsistent with verification mode")
    advancing = structurally_passing and same_host_live_checks_performed
    if advancing:
        status = VERIFIED_PASS_STATUS
    elif structurally_passing:
        status = VERIFIED_STRUCTURAL_PASS_STATUS
    else:
        status = VERIFIED_FAILURE_STATUS
    return {
        "advances_to_f0": advancing,
        "authority": dict(AUTHORITY),
        "compiler_observation_recorded": advancing,
        "receipt_sha256": hashlib.sha256(payload).hexdigest(),
        "receipt_status": receipt["outcome"]["status"],
        "schema": RESULT_SCHEMA,
        "same_host_live_checks_performed": same_host_live_checks_performed,
        "status": status,
        "verification_mode": verification_mode,
        "version": 1,
    }


def verify_receipt_bytes(payload: bytes) -> dict[str, object]:
    receipt, structurally_passing = load_receipt_bytes(payload)
    return _result(
        receipt,
        structurally_passing,
        payload,
        verification_mode=RECEIPT_BYTES_MODE,
        same_host_live_checks_performed=False,
    )


def _fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_mode),
        int(info.st_nlink),
        int(getattr(info, "st_uid", 0)),
        int(getattr(info, "st_gid", 0)),
        int(info.st_size),
        int(getattr(info, "st_mtime_ns", 0)),
        int(getattr(info, "st_ctime_ns", 0)),
    )


def _read_regular(path: Path, maximum: int) -> tuple[bytes, str]:
    try:
        before = path.lstat()
        if (
            stat.S_ISLNK(before.st_mode)
            or not stat.S_ISREG(before.st_mode)
            or int(before.st_nlink) != 1
            or int(before.st_size) <= 0
            or int(before.st_size) > maximum
        ):
            _reject("E500", f"unsafe/unbounded file: {path}")
        descriptor = os.open(
            path,
            os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0),
        )
    except D0ReceiptVerificationError:
        raise
    except OSError as error:
        raise D0ReceiptVerificationError(
            "E500", f"file cannot be opened: {path}"
        ) from error
    chunks: list[bytes] = []
    try:
        opened = os.fstat(descriptor)
        if _fingerprint(opened) != _fingerprint(before):
            _reject("E500", f"file raced before read: {path}")
        while True:
            chunk = os.read(descriptor, 1 << 20)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    payload = b"".join(chunks)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise D0ReceiptVerificationError("E500", f"file disappeared: {path}") from error
    if (
        _fingerprint(before) != _fingerprint(after)
        or _fingerprint(before) != _fingerprint(after_path)
        or len(payload) != before.st_size
    ):
        _reject("E500", f"file changed while read: {path}")
    return payload, f"{stat.S_IMODE(before.st_mode):04o}"


def verify_receipt_path(path: str | Path) -> dict[str, object]:
    payload, _mode_value = _read_regular(Path(path), MAX_RECEIPT_BYTES)
    return verify_receipt_bytes(payload)


def _live_identity(path: Path, maximum: int) -> dict[str, object]:
    payload, mode = _read_regular(path, maximum)
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise D0ReceiptVerificationError("E510", "live path cannot resolve") from error
    if resolved != path:
        _reject("E510", f"live path resolves through an alias: {path}")
    return {
        "mode_octal": mode,
        "path": str(path),
        "resolved_path": str(resolved),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _inventory_tree(root: Path) -> dict[str, object]:
    info = root.lstat()
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        _reject("E520", "worker root is unsafe")
    directories: list[dict[str, object]] = []
    files: list[dict[str, object]] = []
    entry_count = 0
    total = 0
    for directory, names, filenames in os.walk(root, followlinks=False):
        names.sort()
        filenames.sort()
        base = Path(directory)
        entry_count += len(names) + len(filenames)
        if entry_count > MAX_TREE_ENTRIES:
            _reject("E520", "live worker tree exceeds entry bound")
        for name in names:
            path = base / name
            child = path.lstat()
            if stat.S_ISLNK(child.st_mode) or not stat.S_ISDIR(child.st_mode):
                _reject("E520", "live worker tree has unsafe directory")
            directories.append(
                {
                    "mode_octal": f"{stat.S_IMODE(child.st_mode):04o}",
                    "path": path.relative_to(root).as_posix(),
                }
            )
        for name in filenames:
            path = base / name
            payload, mode = _read_regular(path, MAX_TREE_BYTES - total)
            total += len(payload)
            files.append(
                {
                    "mode_octal": mode,
                    "path": path.relative_to(root).as_posix(),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "size_bytes": len(payload),
                }
            )
    directories.sort(key=lambda item: str(item["path"]))
    files.sort(key=lambda item: str(item["path"]))
    file_identity = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in files
    ]
    complete = {
        "directories": directories,
        "files": files,
        "root_mode_octal": f"{stat.S_IMODE(info.st_mode):04o}",
    }
    return {
        "complete_tree_sha256": hashlib.sha256(
            canonical_json_bytes(complete)
        ).hexdigest(),
        "directories": directories,
        "entry_count": entry_count,
        "file_tree_sha256": hashlib.sha256(
            canonical_json_bytes(file_identity)
        ).hexdigest(),
        "files": files,
        "root_mode_octal": complete["root_mode_octal"],
        "total_bytes": total,
    }


def _git(
    repository: Path, *arguments: str, allowed: tuple[int, ...] = (0,)
) -> tuple[int, str]:
    try:
        completed = subprocess.run(  # noqa: UP022
            ["git", "-C", str(repository), *arguments],
            check=False,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
            env={
                "HOME": "/nonexistent",
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise D0ReceiptVerificationError("E530", "live git query failed") from error
    if completed.returncode not in allowed or len(completed.stdout) > 4 * 1024 * 1024:
        _reject("E530", "live git query result differs")
    try:
        return completed.returncode, completed.stdout.decode("utf-8")
    except UnicodeDecodeError as error:
        raise D0ReceiptVerificationError(
            "E530", "live git output is not UTF-8"
        ) from error


def _annotated_tag_fields(
    root: Path,
    *,
    tag_name: str,
    tag_object: str,
    target: str,
    required: tuple[str, ...],
) -> dict[str, str]:
    raw = _git(root, "cat-file", "tag", tag_object)[1]
    if "\r" in raw or "\x00" in raw:
        _reject("E530", f"{tag_name} tag object has forbidden bytes")
    header, separator, body = raw.partition("\n\n")
    headers = header.split("\n")
    if (
        not separator
        or len(headers) != 4
        or headers[0] != f"object {target}"
        or headers[1] != "type commit"
        or headers[2] != f"tag {tag_name}"
        or not headers[3].startswith("tagger ")
        or headers[3] == "tagger "
    ):
        _reject("E530", f"{tag_name} annotated tag header differs")
    fields: dict[str, str] = {}
    order: list[str] = []
    field_rows_started = False
    narrative_rows = 0
    for line in body.split("\n"):
        if not line:
            continue
        match = _TAG_FIELD_LINE.fullmatch(line)
        if match is None:
            if field_rows_started or narrative_rows >= 1:
                _reject("E530", f"{tag_name} tag body contains an unexpected row")
            narrative_rows += 1
            continue
        field_rows_started = True
        key, value = match.groups()
        if key not in required:
            _reject("E530", f"{tag_name} tag body contains an unknown field")
        if key in fields:
            _reject("E530", f"{tag_name} tag body duplicates a field")
        if value != value.strip():
            _reject("E530", f"{tag_name} tag field is not canonical")
        fields[key] = value
        order.append(key)
    if order != list(required) or set(fields) != set(required):
        _reject("E530", f"{tag_name} tag field order/closure differs")
    return fields


def _tag_sha256(fields: dict[str, str], key: str, *, tag_name: str) -> str:
    value = fields[key]
    if _HEX64.fullmatch(value) is None:
        _reject("E530", f"{tag_name} tag field {key} is not a SHA-256")
    return value


def _tag_digest(fields: dict[str, str], key: str, *, tag_name: str) -> str:
    value = fields[key]
    if not value.startswith("sha256:") or _HEX64.fullmatch(value[7:]) is None:
        _reject("E530", f"{tag_name} tag field {key} is not an artifact digest")
    return value


def _tag_positive_decimal(
    fields: dict[str, str],
    key: str,
    *,
    tag_name: str,
) -> int:
    value = fields[key]
    if re.fullmatch(r"[1-9][0-9]*", value) is None:
        _reject("E530", f"{tag_name} tag field {key} is not a positive decimal")
    try:
        parsed = int(value)
    except ValueError as error:
        raise D0ReceiptVerificationError(
            "E530",
            f"{tag_name} tag field {key} exceeds the integer parser bound",
        ) from error
    return _integer(parsed, f"{tag_name}.{key}", minimum=1)


def _expect_tag_value(
    fields: dict[str, str],
    key: str,
    expected: str,
    *,
    tag_name: str,
) -> None:
    if fields[key] != expected:
        _reject("E530", f"{tag_name} tag field {key} differs")


def _live_source_controls(root: Path) -> dict[str, dict[str, object]]:
    controls: dict[str, dict[str, object]] = {}
    for role, relative in SOURCE_QUALIFICATION_CONTROL_PATHS.items():
        payload, mode = _read_regular(root / relative, MAX_EMBEDDED_JSON_BYTES)
        if mode != "0644":
            _reject("E530", f"live source qualification control {role} mode differs")
        controls[role] = {
            "path": relative,
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
        }
    return dict(sorted(controls.items()))


def _reconstruct_source_qualification(
    root: Path,
    *,
    head: str,
    tree: str,
    source_tag_object: str,
    qualification_tag_object: str,
) -> dict[str, object]:
    controls = _live_source_controls(root)
    source_fields = _annotated_tag_fields(
        root,
        tag_name=EXPECTED_SOURCE_TAG,
        tag_object=source_tag_object,
        target=head,
        required=SOURCE_TAG_FIELDS,
    )
    qualification_fields = _annotated_tag_fields(
        root,
        tag_name=EXPECTED_QUALIFICATION_TAG,
        tag_object=qualification_tag_object,
        target=head,
        required=QUALIFICATION_TAG_FIELDS,
    )
    for field, expected in (
        ("d0-source-pretag-status", "qualified"),
        ("parent-g1s-v4-tag-object", PARENT_TAG_OBJECT),
        ("parent-g1s-v4-commit", PARENT_COMMIT),
        ("parent-g1s-v4-tree", PARENT_TREE),
    ):
        _expect_tag_value(
            source_fields,
            field,
            expected,
            tag_name=EXPECTED_SOURCE_TAG,
        )
    for field, role in (
        ("contract-sha256", "contract"),
        ("source-manifest-sha256", "source_manifest"),
        ("protocol-sha256", "protocol"),
        ("workflow-sha256", "workflow"),
        ("pretag-workflow-sha256", "pretag_workflow"),
    ):
        _expect_tag_value(
            source_fields,
            field,
            str(controls[role]["sha256"]),
            tag_name=EXPECTED_SOURCE_TAG,
        )
    pretag_run_id = _tag_positive_decimal(
        source_fields,
        "pretag-run-id",
        tag_name=EXPECTED_SOURCE_TAG,
    )
    _expect_tag_value(
        source_fields,
        "pretag-run-attempt",
        "1",
        tag_name=EXPECTED_SOURCE_TAG,
    )
    artifacts: list[dict[str, object]] = []
    artifact_ids: set[int] = set()
    for replica in range(1, 4):
        prefix = f"pretag-artifact-replica-{replica}-"
        artifact_id = _tag_positive_decimal(
            source_fields,
            prefix + "id",
            tag_name=EXPECTED_SOURCE_TAG,
        )
        if artifact_id in artifact_ids:
            _reject("E530", "pretag artifact IDs are not pairwise distinct")
        artifact_ids.add(artifact_id)
        artifact_name = (
            f"exp016-d0-source-v3-pretag-replica-{replica}-{head}-{pretag_run_id}-1"
        )
        _expect_tag_value(
            source_fields,
            prefix + "name",
            artifact_name,
            tag_name=EXPECTED_SOURCE_TAG,
        )
        artifacts.append(
            {
                "digest": _tag_digest(
                    source_fields,
                    prefix + "digest",
                    tag_name=EXPECTED_SOURCE_TAG,
                ),
                "id": artifact_id,
                "name": artifact_name,
                "replica": replica,
                "size_bytes": _tag_positive_decimal(
                    source_fields,
                    prefix + "size-bytes",
                    tag_name=EXPECTED_SOURCE_TAG,
                ),
            }
        )
    for field, expected in (
        ("d0-source-tagged-status", "qualified"),
        ("source-tag-object", source_tag_object),
        ("source-tag-commit", head),
        ("source-tag-tree", tree),
        ("tagged-run-attempt", "1"),
    ):
        _expect_tag_value(
            qualification_fields,
            field,
            expected,
            tag_name=EXPECTED_QUALIFICATION_TAG,
        )
    tagged_run_id = _tag_positive_decimal(
        qualification_fields,
        "tagged-run-id",
        tag_name=EXPECTED_QUALIFICATION_TAG,
    )
    tagged_artifact_name = f"exp016-d0-source-v3-{head}-{tagged_run_id}-1"
    _expect_tag_value(
        qualification_fields,
        "tagged-artifact-name",
        tagged_artifact_name,
        tag_name=EXPECTED_QUALIFICATION_TAG,
    )
    return {
        "causal_chain_complete": True,
        "controls": controls,
        "pretag": {
            "artifacts": artifacts,
            "designated_replica": 1,
            "job_id": _tag_positive_decimal(
                source_fields,
                "pretag-job-id",
                tag_name=EXPECTED_SOURCE_TAG,
            ),
            "outer_result_sha256": _tag_sha256(
                source_fields,
                "d0-source-pretag-outer-result-sha256",
                tag_name=EXPECTED_SOURCE_TAG,
            ),
            "receipt_sha256": _tag_sha256(
                source_fields,
                "d0-source-pretag-receipt-sha256",
                tag_name=EXPECTED_SOURCE_TAG,
            ),
            "run_attempt": 1,
            "run_id": pretag_run_id,
            "status": "qualified",
        },
        "tagged": {
            "artifact": {
                "digest": _tag_digest(
                    qualification_fields,
                    "tagged-artifact-digest",
                    tag_name=EXPECTED_QUALIFICATION_TAG,
                ),
                "id": _tag_positive_decimal(
                    qualification_fields,
                    "tagged-artifact-id",
                    tag_name=EXPECTED_QUALIFICATION_TAG,
                ),
                "name": tagged_artifact_name,
                "size_bytes": _tag_positive_decimal(
                    qualification_fields,
                    "tagged-artifact-size-bytes",
                    tag_name=EXPECTED_QUALIFICATION_TAG,
                ),
            },
            "job_id": _tag_positive_decimal(
                qualification_fields,
                "tagged-job-id",
                tag_name=EXPECTED_QUALIFICATION_TAG,
            ),
            "outer_result_sha256": _tag_sha256(
                qualification_fields,
                "tagged-source-outer-result-sha256",
                tag_name=EXPECTED_QUALIFICATION_TAG,
            ),
            "receipt_sha256": _tag_sha256(
                qualification_fields,
                "tagged-source-receipt-sha256",
                tag_name=EXPECTED_QUALIFICATION_TAG,
            ),
            "run_attempt": 1,
            "run_id": tagged_run_id,
            "source_tag_commit": head,
            "source_tag_object": source_tag_object,
            "source_tag_tree": tree,
            "status": "qualified",
        },
    }


def _manifest_record(path: Path, root: Path) -> dict[str, object]:
    payload, mode = _read_regular(path, MAX_TREE_BYTES)
    return {
        "mode": "100755" if int(mode, 8) & 0o111 else "100644",
        "path": path.relative_to(root).as_posix(),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


def _verify_manifest(source: dict[str, object], root: Path) -> None:
    path = root / str(source["manifest_path"])
    payload, _mode_value = _read_regular(path, MAX_EMBEDDED_JSON_BYTES)
    if (
        hashlib.sha256(payload).hexdigest() != source["manifest_sha256"]
        or len(payload) != source["manifest_size_bytes"]
    ):
        _reject("E540", "live D0 manifest identity differs")
    lines = payload.splitlines()
    if len(lines) < 2 or payload != b"\n".join(lines) + b"\n":
        _reject("E540", "D0 manifest line framing differs")
    parsed: list[dict[str, object]] = []
    for index, line in enumerate(lines):
        try:
            item = json.loads(
                line.decode("ascii"),
                object_pairs_hook=_strict_object,
                parse_int=_bounded_int,
                parse_float=_reject_float,
                parse_constant=_reject_constant,
            )
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise D0ReceiptVerificationError(
                "E540", "manifest JSON is invalid"
            ) from error
        if type(item) is not dict or canonical_json_bytes(item) != line:
            _reject("E540", f"manifest line {index} is noncanonical")
        parsed.append(item)
    header, records = parsed[0], parsed[1:]
    if (
        header.get("entry_count") != len(records)
        or len(records) != source["manifest_entry_count"]
        or header.get("records_sha256") != source["manifest_records_sha256"]
    ):
        _reject("E540", "manifest header/count binding differs")
    record_rows = b"".join(canonical_json_bytes(item) + b"\n" for item in records)
    if hashlib.sha256(record_rows).hexdigest() != source["manifest_records_sha256"]:
        _reject("E540", "manifest records digest differs")
    paths = [item.get("path") for item in records]
    if paths != sorted(set(paths)):
        _reject("E540", "manifest records are not unique and sorted")
    exclusions = header.get("control_paths_excluded_from_records")
    if type(exclusions) is not list or str(source["manifest_path"]) not in exclusions:
        _reject("E540", "manifest exclusion scope differs")
    observed: list[dict[str, object]] = []
    excluded = set(exclusions)
    for directory, names, filenames in os.walk(root, followlinks=False):
        base = Path(directory)
        names[:] = sorted(
            name for name in names if not (base == root and name == ".git")
        )
        for name in sorted(filenames):
            candidate = base / name
            relative = candidate.relative_to(root).as_posix()
            if relative in excluded:
                continue
            observed.append(_manifest_record(candidate, root))
    observed.sort(key=lambda item: str(item["path"]))
    if observed != records:
        _reject("E540", "live workspace differs from the D0 manifest")


def _verify_source(receipt: dict[str, object]) -> None:
    source = _obj(receipt["source"], "source")
    root = Path(str(source["repository_root"]))
    if root.resolve(strict=True) != root:
        _reject("E530", "repository root resolves through an alias")
    if _git(root, "rev-parse", "HEAD")[1].strip() != source["head"]:
        _reject("E530", "live HEAD differs")
    if _git(root, "rev-parse", "HEAD^{tree}")[1].strip() != source["tree"]:
        _reject("E530", "live tree differs")
    if _git(root, "status", "--porcelain=v1", "--untracked-files=all")[1]:
        _reject("E530", "live worktree is dirty")
    if _git(root, "symbolic-ref", "-q", "HEAD", allowed=(0, 1))[0] != 1:
        _reject("E530", "live checkout is not detached")
    if _git(root, "remote", "get-url", "origin")[1].strip() != EXPECTED_ORIGIN:
        _reject("E530", "live origin differs")
    tag_objects: dict[str, str] = {}
    for tag_name, receipt_field in (
        (EXPECTED_QUALIFICATION_TAG, "qualification_tag_object"),
        (EXPECTED_SOURCE_TAG, "source_tag_object"),
    ):
        tag_object = _git(root, "rev-parse", f"refs/tags/{tag_name}")[1].strip()
        if tag_object != source[receipt_field]:
            _reject("E530", f"live {tag_name} object differs")
        if _git(root, "cat-file", "-t", tag_object)[1].strip() != "tag":
            _reject("E530", f"{tag_name} is not an annotated tag")
        if (
            _git(root, "rev-parse", f"{tag_name}^{{commit}}")[1].strip()
            != source["head"]
        ):
            _reject("E530", f"{tag_name} target differs")
        tag_objects[tag_name] = tag_object
    tags = sorted(_git(root, "tag", "--points-at", str(source["head"]))[1].splitlines())
    if tags != EXPECTED_HEAD_TAGS:
        _reject("E530", "live exact-tag set differs")
    if (
        _git(
            root,
            "merge-base",
            "--is-ancestor",
            PARENT_COMMIT,
            str(source["head"]),
            allowed=(0, 1),
        )[0]
        != 0
    ):
        _reject("E530", "parent v4 is not a live ancestor")
    diff = sorted(
        item
        for item in _git(
            root, "diff", "--name-only", f"{PARENT_COMMIT}..{source['head']}"
        )[1].splitlines()
        if item
    )
    if diff != source["contract_diff_allowlist"]:
        _reject("E530", "live D0 diff differs from allowlist")
    reconstructed = _reconstruct_source_qualification(
        root,
        head=str(source["head"]),
        tree=str(source["tree"]),
        source_tag_object=tag_objects[EXPECTED_SOURCE_TAG],
        qualification_tag_object=tag_objects[EXPECTED_QUALIFICATION_TAG],
    )
    if reconstructed != source["source_qualification"]:
        _reject(
            "E530",
            "live two-tag source qualification differs from the receipt",
        )
    _verify_manifest(source, root)


def _verify_tcb(receipt: dict[str, object]) -> None:
    root = Path(str(receipt["source"]["repository_root"]))
    controls = _obj(receipt["controls"], "controls")
    for role, value in controls.items():
        record = _obj(value, f"controls.{role}")
        observed = _live_identity(root / str(record["path"]), MAX_EMBEDDED_JSON_BYTES)
        for name in ("mode_octal", "sha256", "size_bytes"):
            if observed[name] != record[name]:
                _reject("E550", f"live control {role} differs")
    logical = {"in_sif_cslc_driver", "in_sif_python"}
    for value in receipt["external_tcb"]["post"]:
        role = str(value["role"])
        if role in logical:
            continue
        observed = _live_identity(Path(str(value["path"])), 4 * 1024**3)
        for name in ("mode_octal", "path", "resolved_path", "sha256", "size_bytes"):
            if observed[name] != value[name]:
                _reject("E550", f"live external TCB {role} differs")


def _verify_no_residue() -> None:
    if os.name != "posix":
        _reject("E560", "same-host verification is POSIX-only")
    markers = (b"cslc", b"cs_python", b"fabric_sim", b"cs_sim", b"appliance")
    own_pid = os.getpid()
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit() or int(entry.name) == own_pid:
            continue
        try:
            cmdline = (entry / "cmdline").read_bytes()
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
        lowered = cmdline.lower()
        if any(marker in lowered for marker in markers):
            _reject("E560", "live compiler/simulator process residue exists")


def _verify_same_host(receipt: dict[str, object], receipt_path: Path) -> None:
    campaign = Path(CAMPAIGN_ROOT)
    if receipt_path.resolve(strict=True) != campaign / RECEIPT_NAME:
        _reject("E570", "receipt is not at its claimed path")
    claim_payload, claim_mode = _read_regular(campaign / CLAIM_NAME, 1024)
    claim = receipt["attempt"]["one_shot_claim"]
    if (
        claim_mode != claim["mode_octal"]
        or hashlib.sha256(claim_payload).hexdigest() != claim["sha256"]
        or len(claim_payload) != claim["size_bytes"]
    ):
        _reject("E570", "live attempt claim differs")
    worker = receipt["worker_evidence"]
    for name in ("raw_receipt", "importer"):
        identity = worker[name]
        payload, _mode_value = _read_regular(
            Path(str(identity["path"])), MAX_EMBEDDED_JSON_BYTES
        )
        if payload != base64.b64decode(str(identity["bytes_base64"]), validate=True):
            _reject("E570", f"live {name} bytes differ")
    if _inventory_tree(campaign / "worker" / "compile") != worker["tree"]:
        _reject("E570", "live worker tree differs or contains extras")
    allowed_top = {
        CLAIM_NAME,
        OBSERVATION_NAME,
        RECEIPT_NAME,
        SIDECAR_NAME,
        "apptainer-cache",
        "apptainer-tmp",
        "home",
        "worker",
    }
    if {item.name for item in campaign.iterdir()} - allowed_top:
        _reject("E570", "campaign root contains an extra entry")
    _verify_source(receipt)
    _verify_tcb(receipt)
    for path_name, digest_name, maximum in (
        ("receipt_path", "receipt_sha256", 64 * 1024 * 1024),
        ("sidecar_path", "sidecar_sha256", 1024),
        ("claim_path", "claim_sha256", 1024),
    ):
        payload, _mode_value = _read_regular(
            Path(str(receipt["g1l_evidence"][path_name])), maximum
        )
        if hashlib.sha256(payload).hexdigest() != receipt["g1l_evidence"][digest_name]:
            _reject("E570", f"live G1-L {path_name} differs")
    g1l_payload, _mode_value = _read_regular(Path(G1L_RECEIPT_PATH), 64 * 1024 * 1024)
    g1l = _parse(g1l_payload, "live G1-L receipt", 64 * 1024 * 1024)
    external_digest = hashlib.sha256(
        canonical_json_bytes(g1l["external_tcb"])
    ).hexdigest()
    if external_digest != receipt["external_tcb"]["g1l_external_tcb_sha256"]:
        _reject("E570", "live G1-L external-TCB digest differs")
    if any(key in os.environ for key in ("CMADDR", "CS_IP_ADDR")):
        _reject("E570", "endpoint environment appeared during verification")
    if any(key.startswith(("APPTAINERENV_", "SINGULARITYENV_")) for key in os.environ):
        _reject("E570", "endpoint alias environment appeared during verification")
    _verify_no_residue()


def verify_receipt_artifacts(
    receipt_path: str | Path,
    digest_path: str | Path,
    *,
    same_host: bool = True,
) -> dict[str, object]:
    receipt_file = Path(receipt_path)
    sidecar_file = Path(digest_path)
    if receipt_file.name != RECEIPT_NAME or sidecar_file.name != SIDECAR_NAME:
        _reject("E580", "receipt/sidecar filename differs")
    try:
        if receipt_file.parent.resolve(strict=True) != sidecar_file.parent.resolve(
            strict=True
        ):
            _reject("E580", "sidecar is not an exact sibling")
    except OSError as error:
        raise D0ReceiptVerificationError(
            "E580", "artifact directory cannot resolve"
        ) from error
    payload, _receipt_mode = _read_regular(receipt_file, MAX_RECEIPT_BYTES)
    sidecar, _sidecar_mode = _read_regular(sidecar_file, 1024)
    expected = f"{hashlib.sha256(payload).hexdigest()}  {RECEIPT_NAME}\n".encode(
        "ascii"
    )
    if sidecar != expected:
        _reject("E580", "receipt sidecar bytes differ")
    receipt, structurally_passing = load_receipt_bytes(payload)
    verification_mode = SAME_HOST_LIVE_MODE if same_host else OFFLINE_ARTIFACTS_MODE
    live_checks_performed = False
    if structurally_passing and same_host:
        _verify_same_host(receipt, receipt_file)
        live_checks_performed = True
    return _result(
        receipt,
        structurally_passing,
        payload,
        verification_mode=verification_mode,
        same_host_live_checks_performed=live_checks_performed,
    )


verify_receipt_file = verify_receipt_path


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, _message: str) -> None:
        raise D0ReceiptVerificationError("E001", "invalid command-line arguments")


def main(argv: list[str] | None = None) -> int:
    parser = _ArgumentParser()
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--receipt-sha256", required=True, type=Path)
    parser.add_argument("--offline", action="store_true")
    try:
        arguments = parser.parse_args(argv)
        result = verify_receipt_artifacts(
            arguments.receipt,
            arguments.receipt_sha256,
            same_host=not arguments.offline,
        )
    except D0ReceiptVerificationError as error:
        message = " ".join(str(error).split())[:192]
        print(f"D0 receipt rejected [{error.code}]: {message}", file=sys.stderr)
        return 2
    except (OSError, TypeError, ValueError):
        print(
            "D0 receipt rejected [E999]: internal verification failure", file=sys.stderr
        )
        return 2
    print(canonical_json_bytes(result).decode("ascii"))
    return 0 if result["advances_to_f0"] is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
