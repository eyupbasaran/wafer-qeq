"""Closed receipt contract for the prospective Experiment016 D0R1 observation.

D0R1 is a one-shot compiler-observation gate.  It can authorize recording a
compiler observation and, only after a canonical successful worker/importer
pair, progression to F0.  It never authorizes runtime construction, simulator
or WSE launch, timing, production, or a scientific claim.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from datetime import datetime
from pathlib import PurePosixPath
from typing import Final

RECEIPT_SCHEMA: Final = "waferqeq.experiment016.d0r1-compiler-observation-receipt.v1"
RECEIPT_VERSION: Final = 1
VERIFICATION_SCHEMA: Final = (
    "waferqeq.experiment016.d0r1-independent-receipt-verification.v1"
)

PASS_STATUS: Final = "compiler-observation-recorded"
RETAINED_FAILURE_STATUS: Final = "compiler-observation-retained-failure"
COLLECTION_FAILURE_STATUS: Final = "compiler-observation-collection-failed"
OBSERVATION_CLASS: Final = "prospective-target-compiler-observation"
NEXT_GATE: Final = "F0 compiler-fact/output-schema freeze"

EVIDENCE_ROOT: Final = PurePosixPath("/home/ubuntu/wafer-qeq-evidence/exp016-d0r1")
RUN_NAME: Final = "run-001"
CAMPAIGN_ROOT: Final = EVIDENCE_ROOT / RUN_NAME
SHARED_LOCK_PATH: Final = PurePosixPath(
    "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
)
RECEIPT_NAME: Final = "exp016-d0r1-receipt.json"
RECEIPT_SIDECAR_NAME: Final = "exp016-d0r1-receipt.sha256"
ATTEMPT_CLAIM_NAME: Final = "attempt.claim"
ATTEMPT_CLAIM_PAYLOAD: Final = b"waferqeq-exp016-d0r1-attempt-v1 run-001\n"
RAW_RECEIPT_NAME: Final = "development-compile-receipt.json"
OBSERVATION_NAME: Final = "exp016-d0r1-compiler-observation.json"

EXPECTED_BRANCH: Final = "agent/private-d0r1-exp016-source-v1"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
EXPECTED_SOURCE_TAG: Final = "private-d0r1-exp016-source-v1"
EXPECTED_QUALIFICATION_TAG: Final = "private-d0r1-exp016-qualified-v1"
EXPECTED_COMPATIBILITY_TAG: Final = "private-d0r1-exp016-compat-source-v1"
EXPECTED_HEAD_TAGS: Final = [
    EXPECTED_QUALIFICATION_TAG,
    EXPECTED_SOURCE_TAG,
]
REPOSITORY_ROOT: Final = PurePosixPath("/home/ubuntu/wafer-qeq-d0r1-source-v1")
SOURCE_GATE_RECEIPT_BASENAME: Final = "exp016-d0r1-source-v1.receipt.json"
SOURCE_GATE_OUTER_BASENAME: Final = "exp016-d0r1-source-v1.outer-result.json"
TAGGER_IDENTITY: Final = "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>"
SOURCE_TAG_NARRATIVE: Final = "WaferQEq Experiment016 D0R1 source v1."
QUALIFICATION_TAG_NARRATIVE: Final = (
    "WaferQEq Experiment016 D0R1 source v1 tagged qualification."
)
_SOURCE_TAG_BASE_FIELDS: Final = (
    "d0r1-source-pretag-status",
    "source-tag-commit",
    "source-tag-tree",
    "compatibility-tag-object",
    "compatibility-tag-commit",
    "compatibility-tag-tree",
    "contract-sha256",
    "source-manifest-sha256",
    "protocol-sha256",
    "generic-compat-receipt-sha256",
    "generic-compat-sidecar-sha256",
    "generic-compat-live-verification-sha256",
    "generic-compat-closure-record-sha256",
    "pretag-run-id",
    "pretag-run-attempt",
    "designated-replica",
    "pretag-designated-receipt-sha256",
    "pretag-designated-outer-result-sha256",
)
SOURCE_TAG_FIELDS: Final = _SOURCE_TAG_BASE_FIELDS + tuple(
    f"pretag-artifact-replica-{replica}-{field}"
    for replica in (1, 2, 3)
    for field in ("id", "name", "digest", "size-bytes")
)
QUALIFICATION_TAG_FIELDS: Final = (
    "d0r1-source-tagged-status",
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


FROZEN_CONTRACT_PATH: Final = (
    "provenance/d0r1/exp016-d0r1-compiler-observation-contract-v1.json"
)
SOURCE_MANIFEST_PATH: Final = "provenance/d0r1/exp016-d0r1-source-manifest-v1.jsonl"
PROTOCOL_PATH: Final = (
    "experiments/016_generic_csl_backend/"
    "D0R1_COMPILER_OBSERVATION_PROTOCOL_2026-07-30.md"
)
GENERIC_EVIDENCE_PATHS: Final = {
    "closure_record": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-record-v1.json"),
    "receipt": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.json"),
    "receipt_sidecar": ("provenance/d0r1/exp016-d0r1-compat-v1-run-001-receipt.sha256"),
    "same_host_verification": (
        "provenance/d0r1/exp016-d0r1-compat-v1-run-001-live-verification.json"
    ),
}
EXACT_A_TO_B_ADD_ONLY_ALLOWLIST: Final = tuple(
    sorted(
        {
            FROZEN_CONTRACT_PATH,
            SOURCE_MANIFEST_PATH,
            *GENERIC_EVIDENCE_PATHS.values(),
        }
    )
)
COMMIT_B_POLICY: Final = {
    "clean_head": True,
    "direct_child_of_commit_a": True,
    "identity_source": ("realized-by-pretag-receipts-and-annotated-source-tag"),
    "literal_self_reference_forbidden": True,
}

GENERIC_RECEIPT_SCHEMA: Final = "waferqeq.exp016.d0r1-generic-compatibility-receipt.v1"
GENERIC_VERIFICATION_SCHEMA: Final = (
    "waferqeq.exp016.d0r1-generic-compatibility-verification.v1"
)
GENERIC_CLOSURE_SCHEMA: Final = (
    "waferqeq.experiment016.d0r1-generic-compatibility-closure.v1"
)
SOURCE_GATE_RECEIPT_SCHEMA: Final = "waferqeq.experiment016.d0r1-source-gate-receipt.v1"
SOURCE_GATE_VERIFICATION_SCHEMA: Final = (
    "waferqeq.experiment016.d0r1-source-gate-verification.v1"
)

WORKER_RECEIPT_SCHEMA: Final = "waferqeq.experiment016.development-compile-receipt"
WORKER_RECEIPT_VERSION: Final = 3
WORKER_SUCCESS_OUTCOME: Final = "compile-succeeded-development-only"
WORKER_FAILURE_OUTCOME: Final = "compile-failed"
WORKER_OUTCOMES: Final = (
    WORKER_SUCCESS_OUTCOME,
    WORKER_FAILURE_OUTCOME,
)
OBSERVER_SCHEMA: Final = "waferqeq.experiment016.compile-observation.v3"
OBSERVER_VERSION: Final = 3

SDK_DIRECTORY: Final = PurePosixPath("/home/ubuntu/software/cerebras/sdk/cs_sdk")
CSLC_PATH: Final = SDK_DIRECTORY / "cslc"
SDK_SIF_PATH: Final = SDK_DIRECTORY / (
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
APPTAINER_PATH: Final = PurePosixPath("/usr/bin/apptainer")
VERSION_PROBE_PATH: Final = "tools/exp016_cslc_version_probe_v1"
VERSION_PROBE_ARGV: Final = ["cslc-version-probe", "--version"]
EXPECTED_VERSION_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"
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
NONAUTHORITY: Final = {name: False for name in AUTHORITY}
OBSERVER_AUTHORITY: Final = {
    "compile_promotion_eligible": False,
    "compiler_facts_eligible": False,
    "compiler_output_eligible": False,
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "production_claim_eligible": False,
    "simulator_launch_authorized": False,
    "timing_eligible": False,
    "wse_launch_authorized": False,
}
OBSERVER_INVOCATION_PROFILE: Final = {
    "interpreter_identity_authenticated": False,
    "mode": "library-call",
    "network_used": False,
    "package_init_executed": False,
    "read_only": True,
    "subprocess_used": False,
}
WORKER_TRUST: Final = {
    "classification": "development-only-compiler-untrusted",
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "simulator_launch_authorized": False,
    "wse_launch_authorized": False,
}

MAX_RECEIPT_BYTES: Final = 64 * 1024 * 1024
MAX_EMBEDDED_BYTES: Final = 32 * 1024 * 1024
MAX_TREE_ENTRIES: Final = 100_000
MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
MAX_JSON_DEPTH: Final = 64
MAX_JSON_ITEMS: Final = 300_000

_HEX40 = re.compile(r"[0-9a-f]{40}")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_RUN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
_MODE = re.compile(r"0[0-7]{3}")


class D0R1ContractError(ValueError):
    """Receipt violates the prospective D0R1 contract."""


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def receipt_sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise D0R1ContractError("duplicate JSON object key")
        value[key] = item
    return value


def _reject_constant(_value: str) -> object:
    raise D0R1ContractError("non-finite JSON number")


def _structure(value: object, *, depth: int = 0) -> int:
    if depth > MAX_JSON_DEPTH:
        raise D0R1ContractError("JSON depth exceeds bound")
    if value is None or type(value) in {bool, int, str}:
        return 1
    if type(value) is list:
        return 1 + sum(_structure(item, depth=depth + 1) for item in value)
    if type(value) is dict:
        return 1 + sum(
            1 + _structure(item, depth=depth + 1)
            for key, item in value.items()
            if type(key) is str
        )
    raise D0R1ContractError("JSON type is outside the closed grammar")


def load_receipt_bytes(payload: bytes) -> dict[str, object]:
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_RECEIPT_BYTES:
        raise D0R1ContractError("receipt byte bound differs")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise D0R1ContractError("receipt is not ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_float=lambda _text: (_ for _ in ()).throw(
                D0R1ContractError("floating-point JSON is forbidden")
            ),
            parse_constant=_reject_constant,
        )
    except (json.JSONDecodeError, UnicodeError) as error:
        raise D0R1ContractError("receipt JSON is malformed") from error
    if type(value) is not dict or _structure(value) > MAX_JSON_ITEMS:
        raise D0R1ContractError("receipt root or item bound differs")
    if payload != canonical_json_bytes(value) + b"\n":
        raise D0R1ContractError("receipt encoding is not canonical")
    validate_receipt(value)
    return value


def _obj(value: object, context: str) -> dict[str, object]:
    if type(value) is not dict:
        raise D0R1ContractError(f"{context} must be an object")
    return value


def _arr(value: object, context: str) -> list[object]:
    if type(value) is not list:
        raise D0R1ContractError(f"{context} must be an array")
    return value


def _keys(
    value: dict[str, object],
    expected: set[str] | frozenset[str],
    context: str,
) -> None:
    if set(value) != set(expected):
        raise D0R1ContractError(f"{context} fields differ")


def _text(value: object, context: str, *, nonempty: bool = True) -> str:
    if type(value) is not str or "\x00" in value or (nonempty and not value):
        raise D0R1ContractError(f"{context} text differs")
    return value


def _integer(
    value: object,
    context: str,
    *,
    minimum: int = 0,
    maximum: int | None = None,
) -> int:
    if type(value) is not int or value < minimum:
        raise D0R1ContractError(f"{context} integer differs")
    if maximum is not None and value > maximum:
        raise D0R1ContractError(f"{context} exceeds bound")
    return value


def _sha(value: object, context: str) -> str:
    text = _text(value, context)
    if _HEX64.fullmatch(text) is None:
        raise D0R1ContractError(f"{context} is not lowercase SHA-256")
    return text


def _git_id(value: object, context: str) -> str:
    text = _text(value, context)
    if _HEX40.fullmatch(text) is None:
        raise D0R1ContractError(f"{context} is not a Git object ID")
    return text


def _timestamp(value: object, context: str) -> str:
    text = _text(value, context)
    if not text.endswith("Z"):
        raise D0R1ContractError(f"{context} timestamp differs")
    try:
        datetime.fromisoformat(text[:-1] + "+00:00")
    except ValueError as error:
        raise D0R1ContractError(f"{context} timestamp differs") from error
    return text


def _safe_relative(value: object, context: str) -> str:
    text = _text(value, context)
    path = PurePosixPath(text)
    if (
        path.is_absolute()
        or text != path.as_posix()
        or text in {".", ".."}
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise D0R1ContractError(f"{context} path is unsafe")
    return text


def _absolute(value: object, context: str) -> str:
    text = _text(value, context)
    path = PurePosixPath(text)
    if not path.is_absolute() or text != path.as_posix() or ".." in path.parts:
        raise D0R1ContractError(f"{context} path is not canonical absolute")
    return text


def _mode(value: object, context: str) -> str:
    text = _text(value, context)
    if _MODE.fullmatch(text) is None:
        raise D0R1ContractError(f"{context} mode differs")
    return text


def _file_binding(
    value: object,
    context: str,
    *,
    expected_path: str | None = None,
) -> dict[str, object]:
    record = _obj(value, context)
    _keys(record, {"mode_octal", "path", "sha256", "size_bytes"}, context)
    path = _text(record["path"], f"{context}.path")
    if expected_path is not None and path != expected_path:
        raise D0R1ContractError(f"{context} path differs")
    _mode(record["mode_octal"], f"{context}.mode_octal")
    _sha(record["sha256"], f"{context}.sha256")
    _integer(
        record["size_bytes"],
        f"{context}.size_bytes",
        maximum=MAX_EMBEDDED_BYTES,
    )
    return record


def _decode_bytes_evidence(
    value: object,
    context: str,
    *,
    expected_path: str | None = None,
) -> tuple[dict[str, object], bytes]:
    record = _obj(value, context)
    _keys(
        record,
        {"mode_octal", "path", "payload_b64", "sha256", "size_bytes"},
        context,
    )
    path = _text(record["path"], f"{context}.path")
    if expected_path is not None and not path.endswith(expected_path):
        raise D0R1ContractError(f"{context} path differs")
    _mode(record["mode_octal"], f"{context}.mode_octal")
    try:
        payload = base64.b64decode(
            _text(record["payload_b64"], f"{context}.payload_b64"),
            validate=True,
        )
    except (ValueError, TypeError) as error:
        raise D0R1ContractError(f"{context} payload differs") from error
    size = _integer(
        record["size_bytes"],
        f"{context}.size_bytes",
        maximum=MAX_EMBEDDED_BYTES,
    )
    if len(payload) != size or receipt_sha256(payload) != _sha(
        record["sha256"], f"{context}.sha256"
    ):
        raise D0R1ContractError(f"{context} identity differs")
    return record, payload


def _decode_json_evidence(
    value: object,
    context: str,
    *,
    expected_path: str | None = None,
) -> tuple[dict[str, object], dict[str, object]]:
    record = _obj(value, context)
    _keys(
        record,
        {
            "mode_octal",
            "path",
            "payload_b64",
            "record",
            "sha256",
            "size_bytes",
        },
        context,
    )
    bytes_record, payload = _decode_bytes_evidence(
        {
            key: record[key]
            for key in (
                "mode_octal",
                "path",
                "payload_b64",
                "sha256",
                "size_bytes",
            )
        },
        context,
        expected_path=expected_path,
    )
    parsed = _obj(record["record"], f"{context}.record")
    if payload != canonical_json_bytes(parsed) + b"\n":
        raise D0R1ContractError(f"{context} canonical JSON binding differs")
    return bytes_record, parsed


def _legacy_stream(value: object, context: str) -> tuple[dict[str, object], bytes]:
    record = _obj(value, context)
    _keys(
        record,
        {"data_b64", "sha256", "total_bytes", "truncated"},
        context,
    )
    try:
        payload = base64.b64decode(
            _text(record["data_b64"], f"{context}.data_b64"),
            validate=True,
        )
    except (ValueError, TypeError) as error:
        raise D0R1ContractError(f"{context} stream encoding differs") from error
    if len(payload) > MAX_EMBEDDED_BYTES:
        raise D0R1ContractError(f"{context} stream exceeds bound")
    total = _integer(record["total_bytes"], f"{context}.total_bytes")
    truncated = record["truncated"]
    if type(truncated) is not bool or total < len(payload):
        raise D0R1ContractError(f"{context} stream length differs")
    if not truncated and total != len(payload):
        raise D0R1ContractError(f"{context} complete stream length differs")
    if receipt_sha256(payload) != _sha(record["sha256"], f"{context}.sha256"):
        raise D0R1ContractError(f"{context} stream digest differs")
    return record, payload


def _legacy_process(value: object, context: str) -> dict[str, object]:
    record = _obj(value, context)
    _keys(
        record,
        {
            "argv",
            "capture_complete",
            "cwd",
            "duration_ns",
            "ended_utc",
            "environment_sha256",
            "executable",
            "exit_status",
            "output_limit_exceeded",
            "started_utc",
            "stderr",
            "stdout",
            "timed_out",
        },
        context,
    )
    argv = _arr(record["argv"], f"{context}.argv")
    if not argv or any(
        type(item) is not str or not item or "\x00" in item for item in argv
    ):
        raise D0R1ContractError(f"{context} argv differs")
    _absolute(record["cwd"], f"{context}.cwd")
    _absolute(record["executable"], f"{context}.executable")
    _integer(record["duration_ns"], f"{context}.duration_ns")
    _timestamp(record["started_utc"], f"{context}.started_utc")
    _timestamp(record["ended_utc"], f"{context}.ended_utc")
    _sha(record["environment_sha256"], f"{context}.environment_sha256")
    _integer(record["exit_status"], f"{context}.exit_status")
    for key in (
        "capture_complete",
        "output_limit_exceeded",
        "timed_out",
    ):
        if type(record[key]) is not bool:
            raise D0R1ContractError(f"{context}.{key} differs")
    if (
        record["capture_complete"] is not True
        or record["output_limit_exceeded"] is not False
        or record["timed_out"] is not False
    ):
        raise D0R1ContractError(f"{context} process was not bounded-complete")
    _stream(record["stdout"], f"{context}.stdout")
    _stream(record["stderr"], f"{context}.stderr")
    return record


def _legacy_process_projection(
    process: dict[str, object],
) -> dict[str, object]:
    return {
        "capture_complete": process["capture_complete"],
        "ended_utc": process["ended_utc"],
        "exit_status": process["exit_status"],
        "output_limit_exceeded": process["output_limit_exceeded"],
        "started_utc": process["started_utc"],
        "stderr_sha256": process["stderr"]["sha256"],
        "stderr_total_bytes": process["stderr"]["total_bytes"],
        "stderr_truncated": process["stderr"]["truncated"],
        "stdout_sha256": process["stdout"]["sha256"],
        "stdout_total_bytes": process["stdout"]["total_bytes"],
        "stdout_truncated": process["stdout"]["truncated"],
        "timed_out": process["timed_out"],
    }


def _identity_records(
    value: object,
    context: str,
    *,
    with_mode: bool,
) -> list[dict[str, object]]:
    rows = _arr(value, context)
    if len(rows) > MAX_TREE_ENTRIES:
        raise D0R1ContractError(f"{context} entry bound differs")
    expected = {"path", "sha256", "size_bytes"}
    if with_mode:
        expected.add("mode_octal")
    records: list[dict[str, object]] = []
    paths: list[str] = []
    total = 0
    for index, item in enumerate(rows):
        row = _obj(item, f"{context}[{index}]")
        _keys(row, expected, f"{context}[{index}]")
        path = _safe_relative(row["path"], f"{context}[{index}].path")
        _sha(row["sha256"], f"{context}[{index}].sha256")
        size = _integer(
            row["size_bytes"],
            f"{context}[{index}].size_bytes",
            maximum=MAX_TREE_BYTES,
        )
        if with_mode:
            _mode(row["mode_octal"], f"{context}[{index}].mode_octal")
        paths.append(path)
        total += size
        if total > MAX_TREE_BYTES:
            raise D0R1ContractError(f"{context} byte bound differs")
        records.append(row)
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        raise D0R1ContractError(f"{context} paths are not sorted and unique")
    return records


def _legacy_tree(value: object) -> dict[str, object]:
    record = _obj(value, "worker tree")
    _keys(
        record,
        {
            "directories",
            "file_tree_sha256",
            "files",
            "stable_before_after",
            "total_bytes",
        },
        "worker tree",
    )
    directories = _arr(record["directories"], "worker tree directories")
    directory_paths: list[str] = []
    for index, item in enumerate(directories):
        row = _obj(item, f"worker tree directories[{index}]")
        _keys(
            row,
            {"mode_octal", "path"},
            f"worker tree directories[{index}]",
        )
        directory_paths.append(
            _safe_relative(
                row["path"],
                f"worker tree directories[{index}].path",
            )
        )
        _mode(
            row["mode_octal"],
            f"worker tree directories[{index}].mode_octal",
        )
    if directory_paths != sorted(directory_paths) or len(directory_paths) != len(
        set(directory_paths)
    ):
        raise D0R1ContractError("worker tree directories are not sorted and unique")
    files = _identity_records(
        record["files"],
        "worker tree files",
        with_mode=True,
    )
    total = sum(int(item["size_bytes"]) for item in files)
    if record["total_bytes"] != total or total > MAX_TREE_BYTES:
        raise D0R1ContractError("worker tree byte total differs")
    if record["stable_before_after"] is not True:
        raise D0R1ContractError("worker tree is not stable")
    if record["file_tree_sha256"] != receipt_sha256(canonical_json_bytes(files)):
        raise D0R1ContractError("worker tree hash differs")
    return record


def _stream(value: object, context: str) -> tuple[dict[str, object], bytes]:
    record = _obj(value, context)
    _keys(
        record,
        {
            "captured_base64",
            "captured_bytes",
            "sha256",
            "total_bytes",
            "truncated",
        },
        context,
    )
    try:
        payload = base64.b64decode(
            _text(record["captured_base64"], f"{context}.captured_base64"),
            validate=True,
        )
    except (ValueError, TypeError) as error:
        raise D0R1ContractError(f"{context} stream encoding differs") from error
    captured = _integer(
        record["captured_bytes"],
        f"{context}.captured_bytes",
        maximum=MAX_EMBEDDED_BYTES,
    )
    total = _integer(
        record["total_bytes"],
        f"{context}.total_bytes",
        maximum=MAX_EMBEDDED_BYTES,
    )
    if (
        record["truncated"] is not False
        or captured != total
        or len(payload) != captured
        or base64.b64encode(payload).decode("ascii") != record["captured_base64"]
        or receipt_sha256(payload) != _sha(record["sha256"], f"{context}.sha256")
    ):
        raise D0R1ContractError(f"{context} stream identity differs")
    return record, payload


def _process(value: object, context: str) -> dict[str, object]:
    record = _obj(value, context)
    _keys(
        record,
        {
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
        },
        context,
    )
    argv = _arr(record["argv"], f"{context}.argv")
    if not argv or any(
        type(item) is not str or not item or "\x00" in item for item in argv
    ):
        raise D0R1ContractError(f"{context} argv differs")
    _absolute(record["cwd"], f"{context}.cwd")
    _absolute(record["executable"], f"{context}.executable")
    _integer(record["duration_ns"], f"{context}.duration_ns")
    _timestamp(record["started_utc"], f"{context}.started_utc")
    _timestamp(record["ended_utc"], f"{context}.ended_utc")
    _sha(record["environment_sha256"], f"{context}.environment_sha256")
    _integer(record["exit_status"], f"{context}.exit_status")
    if (
        record["capture_complete"] is not True
        or record["group_termination_attempted"] is not False
        or record["group_termination_result"] != "not-needed"
        or record["interruption_signal"] is not None
        or record["output_limit_exceeded"] is not False
        or record["timed_out"] is not False
    ):
        raise D0R1ContractError(f"{context} process was not bounded-complete")
    _stream(record["stdout"], f"{context}.stdout")
    _stream(record["stderr"], f"{context}.stderr")
    return record


def process_projection(process: dict[str, object]) -> dict[str, object]:
    return {
        "capture_complete": process["capture_complete"],
        "duration_ns": process["duration_ns"],
        "ended_utc": process["ended_utc"],
        "exit_status": process["exit_status"],
        "group_termination_attempted": process["group_termination_attempted"],
        "group_termination_result": process["group_termination_result"],
        "output_limit_exceeded": process["output_limit_exceeded"],
        "started_utc": process["started_utc"],
        "stderr": process["stderr"],
        "stdout": process["stdout"],
        "timed_out": process["timed_out"],
    }


def _tree(value: object) -> dict[str, object]:
    record = _obj(value, "worker tree")
    _keys(
        record,
        {
            "complete_tree_sha256",
            "directories",
            "entry_count",
            "file_tree_sha256",
            "files",
            "root_mode_octal",
            "total_bytes",
        },
        "worker tree",
    )
    directories = _arr(record["directories"], "worker tree directories")
    directory_paths: list[str] = []
    for index, item in enumerate(directories):
        row = _obj(item, f"worker tree directories[{index}]")
        _keys(
            row,
            {"mode_octal", "path"},
            f"worker tree directories[{index}]",
        )
        directory_paths.append(
            _safe_relative(
                row["path"],
                f"worker tree directories[{index}].path",
            )
        )
        _mode(
            row["mode_octal"],
            f"worker tree directories[{index}].mode_octal",
        )
    if directory_paths != sorted(directory_paths) or len(directory_paths) != len(
        set(directory_paths)
    ):
        raise D0R1ContractError("worker tree directories are not sorted and unique")
    files = _identity_records(
        record["files"],
        "worker tree files",
        with_mode=True,
    )
    total = sum(int(item["size_bytes"]) for item in files)
    root_mode = _mode(record["root_mode_octal"], "worker tree root mode")
    if (
        record["entry_count"] != len(directories) + len(files)
        or record["entry_count"] > MAX_TREE_ENTRIES
        or record["total_bytes"] != total
        or total > MAX_TREE_BYTES
    ):
        raise D0R1ContractError("worker tree counts differ")
    file_identity = [
        {
            "path": item["path"],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in files
    ]
    complete_identity = {
        "directories": directories,
        "files": files,
        "root_mode_octal": root_mode,
    }
    if record["file_tree_sha256"] != receipt_sha256(
        canonical_json_bytes(file_identity)
    ) or record["complete_tree_sha256"] != receipt_sha256(
        canonical_json_bytes(complete_identity)
    ):
        raise D0R1ContractError("worker tree hash differs")
    return record


def _validate_source_gate_draft(
    value: object,
    *,
    source: dict[str, object],
) -> None:
    gate = _obj(value, "source gate")
    _keys(gate, {"receipt", "verification"}, "source gate")
    _receipt_binding, receipt = _decode_json_evidence(
        gate["receipt"],
        "source gate receipt",
    )
    if (
        receipt.get("schema") != SOURCE_GATE_RECEIPT_SCHEMA
        or receipt.get("version") != 1
    ):
        raise D0R1ContractError("source gate receipt schema differs")
    verification = _obj(
        gate["verification"],
        "source gate verification",
    )
    required = {
        "authority",
        "commit_a",
        "commit_b",
        "contract_sha256",
        "junit_sha256",
        "live_workspace_verified",
        "manifest_sha256",
        "mode",
        "receipt_sha256",
        "schema",
        "source_qualified",
        "status",
        "stderr_sha256",
        "stdout_sha256",
        "tree_a",
        "tree_b",
        "verification_mode",
        "version",
    }
    _keys(verification, required, "source gate verification")
    if (
        verification["schema"] != SOURCE_GATE_VERIFICATION_SCHEMA
        or verification["version"] != 1
        or verification["authority"] != NONAUTHORITY
        or verification["status"] != "qualified"
        or verification["source_qualified"] is not True
        or verification["live_workspace_verified"] is not True
        or verification["verification_mode"] != "live-workspace"
        or verification["mode"] != "tag"
    ):
        raise D0R1ContractError("source gate did not qualify live tagged B")
    for key in (
        "contract_sha256",
        "junit_sha256",
        "manifest_sha256",
        "receipt_sha256",
        "stderr_sha256",
        "stdout_sha256",
    ):
        _sha(verification[key], f"source gate verification.{key}")
    for key in ("commit_a", "commit_b", "tree_a", "tree_b"):
        _git_id(verification[key], f"source gate verification.{key}")
    if (
        verification["commit_a"] != source["commit_a"]
        or verification["tree_a"] != source["tree_a"]
        or verification["commit_b"] != source["commit_b"]
        or verification["tree_b"] != source["tree_b"]
    ):
        raise D0R1ContractError("source gate and source identity differ")


def _validate_generic_gate_draft(
    value: object,
    *,
    source: dict[str, object],
) -> None:
    gate = _obj(value, "generic compatibility gate")
    _keys(
        gate,
        {
            "closure_record",
            "receipt",
            "receipt_sidecar",
            "same_host_verification",
        },
        "generic compatibility gate",
    )
    receipt_evidence, receipt = _decode_json_evidence(
        gate["receipt"],
        "generic compatibility receipt",
        expected_path=GENERIC_EVIDENCE_PATHS["receipt"],
    )
    sidecar_evidence, sidecar = _decode_bytes_evidence(
        gate["receipt_sidecar"],
        "generic compatibility sidecar",
        expected_path=GENERIC_EVIDENCE_PATHS["receipt_sidecar"],
    )
    verification_evidence, verification = _decode_json_evidence(
        gate["same_host_verification"],
        "generic compatibility live verification",
        expected_path=GENERIC_EVIDENCE_PATHS["same_host_verification"],
    )
    _closure_evidence, closure = _decode_json_evidence(
        gate["closure_record"],
        "generic compatibility closure",
        expected_path=GENERIC_EVIDENCE_PATHS["closure_record"],
    )
    if (
        receipt.get("schema") != GENERIC_RECEIPT_SCHEMA
        or receipt.get("version") != 1
        or receipt.get("authority") != NONAUTHORITY
    ):
        raise D0R1ContractError("generic compatibility receipt root differs")
    outcome = _obj(receipt.get("outcome"), "generic receipt outcome")
    if (
        outcome.get("status") != "generic-toolchain-syntax-compatible"
        or outcome.get("compatibility_established") is not True
        or outcome.get("advances_to_d0r1_target_compile") is not False
        or outcome.get("reason_codes") != []
        or receipt.get("errors") != []
    ):
        raise D0R1ContractError("generic compatibility was not established")
    expected_sidecar = (
        f"{receipt_evidence['sha256']}  exp016-d0r1-generic-compat-receipt.json\n"
    ).encode("ascii")
    if sidecar != expected_sidecar:
        raise D0R1ContractError("generic receipt sidecar differs")
    required_verification = {
        "advances_to_d0r1_target_compile",
        "authority",
        "compatibility_established",
        "offline_nonadvancing",
        "receipt_sha256",
        "same_host_checks_performed",
        "same_host_relevant_processes",
        "schema",
        "sidecar_sha256",
        "status",
        "version",
    }
    _keys(
        verification,
        required_verification,
        "generic compatibility live verification",
    )
    if (
        verification["schema"] != GENERIC_VERIFICATION_SCHEMA
        or verification["version"] != 1
        or verification["authority"] != NONAUTHORITY
        or verification["status"] != "verified-generic-toolchain-syntax-compatible"
        or verification["compatibility_established"] is not True
        or verification["same_host_checks_performed"] is not True
        or verification["offline_nonadvancing"] is not False
        or verification["advances_to_d0r1_target_compile"] is not False
        or verification["same_host_relevant_processes"] != []
        or verification["receipt_sha256"] != receipt_evidence["sha256"]
        or verification["sidecar_sha256"] != sidecar_evidence["sha256"]
    ):
        raise D0R1ContractError("generic same-host verification differs")
    _keys(
        closure,
        {
            "authority",
            "commit_a",
            "compatibility_established",
            "compatibility_tag",
            "compatibility_tag_object",
            "receipt_sha256",
            "receipt_sidecar_sha256",
            "same_host_checks_performed",
            "same_host_verification_sha256",
            "schema",
            "tree_a",
            "version",
        },
        "generic compatibility closure",
    )
    if (
        closure["schema"] != GENERIC_CLOSURE_SCHEMA
        or closure["version"] != 1
        or closure["authority"] != NONAUTHORITY
        or closure["compatibility_established"] is not True
        or closure["same_host_checks_performed"] is not True
        or closure["compatibility_tag"] != EXPECTED_COMPATIBILITY_TAG
        or closure["compatibility_tag_object"] != source["compatibility_tag_object"]
        or closure["commit_a"] != source["commit_a"]
        or closure["tree_a"] != source["tree_a"]
        or closure["receipt_sha256"] != receipt_evidence["sha256"]
        or closure["receipt_sidecar_sha256"] != sidecar_evidence["sha256"]
        or closure["same_host_verification_sha256"] != verification_evidence["sha256"]
    ):
        raise D0R1ContractError("generic closure cross-binding differs")


def _validate_source_draft(value: object) -> dict[str, object]:
    source = _obj(value, "source")
    _keys(
        source,
        {
            "a_to_b_add_only_allowlist",
            "branch",
            "clean",
            "commit_a",
            "commit_b",
            "compatibility_tag",
            "compatibility_tag_object",
            "detached_head",
            "exact_tags_at_b",
            "manifest",
            "origin",
            "qualification_tag",
            "qualification_tag_object",
            "source_tag",
            "source_tag_object",
            "tree_a",
            "tree_b",
        },
        "source",
    )
    if (
        source["a_to_b_add_only_allowlist"] != list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST)
        or source["branch"] != EXPECTED_BRANCH
        or source["origin"] != EXPECTED_ORIGIN
        or source["source_tag"] != EXPECTED_SOURCE_TAG
        or source["qualification_tag"] != EXPECTED_QUALIFICATION_TAG
        or source["compatibility_tag"] != EXPECTED_COMPATIBILITY_TAG
        or source["exact_tags_at_b"] != EXPECTED_HEAD_TAGS
        or source["clean"] is not True
        or source["detached_head"] is not True
    ):
        raise D0R1ContractError("source policy differs")
    for key in (
        "commit_a",
        "commit_b",
        "compatibility_tag_object",
        "qualification_tag_object",
        "source_tag_object",
        "tree_a",
        "tree_b",
    ):
        _git_id(source[key], f"source.{key}")
    if source["commit_a"] == source["commit_b"]:
        raise D0R1ContractError("realized B is not distinct from A")
    manifest = _obj(source["manifest"], "source manifest")
    _keys(
        manifest,
        {
            "entry_count",
            "path",
            "records_sha256",
            "sha256",
            "size_bytes",
        },
        "source manifest",
    )
    if manifest["path"] != SOURCE_MANIFEST_PATH:
        raise D0R1ContractError("source manifest path differs")
    _integer(manifest["entry_count"], "source manifest entry_count", minimum=1)
    _integer(manifest["size_bytes"], "source manifest size_bytes", minimum=1)
    _sha(manifest["records_sha256"], "source manifest records_sha256")
    _sha(manifest["sha256"], "source manifest sha256")
    return source


def _validate_contract_draft(value: object, *, source: dict[str, object]) -> None:
    record = _obj(value, "contract")
    _keys(
        record,
        {
            "commit_a",
            "compatibility_tag_object",
            "mode_octal",
            "path",
            "resolved_path",
            "schema",
            "sha256",
            "size_bytes",
            "tree_a",
            "version",
        },
        "contract",
    )
    if (
        record["path"] != FROZEN_CONTRACT_PATH
        or not str(record["resolved_path"]).endswith(FROZEN_CONTRACT_PATH)
        or record["schema"] != "waferqeq.exp016.d0r1-compiler-observation-contract.v1"
        or record["version"] != 1
        or record["commit_a"] != source["commit_a"]
        or record["tree_a"] != source["tree_a"]
        or record["compatibility_tag_object"] != source["compatibility_tag_object"]
    ):
        raise D0R1ContractError("contract binding differs")
    _mode(record["mode_octal"], "contract mode")
    _sha(record["sha256"], "contract sha256")
    _integer(record["size_bytes"], "contract size_bytes", minimum=1)
    _absolute(record["resolved_path"], "contract resolved_path")


def _validate_attempt(value: object) -> None:
    attempt = _obj(value, "attempt")
    _keys(
        attempt,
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
        attempt["campaign_root"] != str(CAMPAIGN_ROOT)
        or attempt["campaign_root_mode_octal"] != "0700"
        or attempt["freshly_created"] is not True
        or attempt["observation_class"] != OBSERVATION_CLASS
        or attempt["rerun_permitted"] is not False
        or attempt["run_name"] != RUN_NAME
    ):
        raise D0R1ContractError("attempt binding differs")
    _timestamp(attempt["started_utc"], "attempt started")
    _timestamp(attempt["ended_utc"], "attempt ended")
    claim = _file_binding(
        attempt["one_shot_claim"],
        "attempt claim",
        expected_path=str(CAMPAIGN_ROOT / ATTEMPT_CLAIM_NAME),
    )
    if (
        claim["mode_octal"] != "0600"
        or claim["sha256"] != receipt_sha256(ATTEMPT_CLAIM_PAYLOAD)
        or claim["size_bytes"] != len(ATTEMPT_CLAIM_PAYLOAD)
    ):
        raise D0R1ContractError("attempt claim differs")


def _validate_environment_draft(value: object) -> None:
    record = _obj(value, "environment")
    _keys(record, {"literal", "sha256"}, "environment")
    literal = _obj(record["literal"], "environment literal")
    if any(
        key in literal
        or f"APPTAINERENV_{key}" in literal
        or f"SINGULARITYENV_{key}" in literal
        for key in ("CMADDR", "CS_IP_ADDR")
    ):
        raise D0R1ContractError("endpoint environment appeared")
    if record["sha256"] != receipt_sha256(canonical_json_bytes(literal)):
        raise D0R1ContractError("environment hash differs")
    for key, item in literal.items():
        _text(key, "environment key")
        _text(item, f"environment {key}", nonempty=False)


def _validate_external_tcb_draft(value: object) -> None:
    record = _obj(value, "external TCB")
    _keys(
        record,
        {"post", "post_sha256", "pre", "pre_sha256", "unchanged"},
        "external TCB",
    )
    pre = _arr(record["pre"], "external TCB pre")
    post = _arr(record["post"], "external TCB post")
    if (
        pre != post
        or record["unchanged"] is not True
        or record["pre_sha256"] != receipt_sha256(canonical_json_bytes(pre))
        or record["post_sha256"] != receipt_sha256(canonical_json_bytes(post))
    ):
        raise D0R1ContractError("external TCB changed")
    for index, item in enumerate(pre):
        _file_binding(item, f"external TCB[{index}]")


def _validate_exclusivity(value: object) -> bool:
    record = _obj(value, "exclusivity")
    _keys(
        record,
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
    lock = _obj(record["lock"], "exclusivity lock")
    _keys(
        lock,
        {
            "acquired",
            "mode_octal",
            "observation_window",
            "path",
            "release_attempted",
            "release_completed",
            "release_error_type",
            "release_result",
            "shared_across_campaigns",
        },
        "exclusivity lock",
    )
    if (
        lock["acquired"] is not True
        or lock["mode_octal"] != "0600"
        or lock["observation_window"]
        != (
            "acquired-before-pre-census-released-after-post-census-"
            "and-monitor-stop-before-receipt"
        )
        or lock["path"] != str(SHARED_LOCK_PATH)
        or lock["release_attempted"] is not True
        or type(lock["release_completed"]) is not bool
        or lock["shared_across_campaigns"] is not True
    ):
        raise D0R1ContractError("exclusivity lock evidence differs")
    lock_released = lock["release_completed"] is True
    if lock_released:
        if (
            lock["release_error_type"] is not None
            or lock["release_result"] != "released"
        ):
            raise D0R1ContractError("successful lock release differs")
    else:
        error_type = _text(
            lock["release_error_type"],
            "exclusivity lock release error type",
        )
        if (
            re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", error_type) is None
            or lock["release_result"] != "failed"
        ):
            raise D0R1ContractError("failed lock release differs")
    if type(record["cleanup_verified"]) is not bool:
        raise D0R1ContractError("exclusivity cleanup flag differs")
    _arr(record["pre_census"], "pre census")
    _arr(record["post_census"], "post census")
    _arr(record["unexpected_pre"], "unexpected pre")
    _arr(record["unexpected_post"], "unexpected post")
    if record["monitor"] is None:
        return False

    monitor = _obj(record["monitor"], "exclusivity monitor")
    _keys(
        monitor,
        {
            "anomalies",
            "complete",
            "interval_milliseconds",
            "sample_count",
            "started_before_processes",
            "stopped_after_processes",
        },
        "exclusivity monitor",
    )
    if (
        type(record["cleanup_verified"]) is not bool
        or type(monitor["complete"]) is not bool
        or monitor["interval_milliseconds"] != 50
        or type(monitor["sample_count"]) is not int
        or monitor["sample_count"] < 0
        or type(monitor["started_before_processes"]) is not bool
        or type(monitor["stopped_after_processes"]) is not bool
    ):
        raise D0R1ContractError("exclusivity monitor schema differs")
    anomalies = _arr(monitor["anomalies"], "exclusivity anomalies")
    _arr(record["pre_census"], "pre census")
    _arr(record["post_census"], "post census")
    unexpected_pre = _arr(record["unexpected_pre"], "unexpected pre")
    unexpected_post = _arr(record["unexpected_post"], "unexpected post")
    return (
        lock_released
        and record["cleanup_verified"] is True
        and monitor["complete"] is True
        and monitor["sample_count"] >= 1
        and monitor["started_before_processes"] is True
        and monitor["stopped_after_processes"] is True
        and not anomalies
        and not unexpected_pre
        and not unexpected_post
    )


def _validate_processes(
    value: object,
    *,
    worker_outcome: str,
    environment_sha256: str,
) -> tuple[dict[str, object], dict[str, object]]:
    processes = _obj(value, "processes")
    _keys(processes, {"compile", "version_probe"}, "processes")
    probe = _process(processes["version_probe"], "version probe")
    compile_process = _process(processes["compile"], "compile process")
    _probe_stream, probe_stdout = _stream(
        probe["stdout"],
        "version probe stdout",
    )
    _probe_error, probe_stderr = _stream(
        probe["stderr"],
        "version probe stderr",
    )
    if (
        probe["argv"] != VERSION_PROBE_ARGV
        or probe["exit_status"] != 0
        or probe_stdout != EXPECTED_VERSION_STDOUT
        or probe_stderr != b""
        or probe["environment_sha256"] != environment_sha256
        or compile_process["argv"] != COMPILE_ARGV
        or compile_process["environment_sha256"] != environment_sha256
    ):
        raise D0R1ContractError("fixed process binding differs")
    compile_exit = int(compile_process["exit_status"])
    if (worker_outcome == WORKER_SUCCESS_OUTCOME and compile_exit != 0) or (
        worker_outcome == WORKER_FAILURE_OUTCOME and compile_exit <= 0
    ):
        raise D0R1ContractError("worker outcome and compiler exit differ")
    return probe, compile_process


def _validate_raw_worker_draft(
    raw: dict[str, object],
    *,
    tree: dict[str, object],
    probe: dict[str, object],
    compile_process: dict[str, object],
) -> str:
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
        "worker receipt",
    )
    outcome = _text(raw["outcome"], "worker outcome")
    if (
        outcome not in WORKER_OUTCOMES
        or raw["receipt_schema"] != WORKER_RECEIPT_SCHEMA
        or raw["receipt_version"] != WORKER_RECEIPT_VERSION
        or raw["trust"] != WORKER_TRUST
    ):
        raise D0R1ContractError("worker root binding differs")
    source = _obj(raw["source"], "worker source")
    _keys(
        source,
        {
            "closure_sha256",
            "files",
            "package_bytes",
            "package_manifest_sha256",
            "package_tree_sha256",
        },
        "worker source",
    )
    source_files = _identity_records(
        source["files"],
        "worker source files",
        with_mode=False,
    )
    if source["closure_sha256"] != receipt_sha256(canonical_json_bytes(source_files)):
        raise D0R1ContractError("worker source closure differs")
    tree_files = tree["files"]
    package_records = [
        {
            "path": str(item["path"])[len("source-package/") :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in tree_files
        if str(item["path"]).startswith("source-package/")
        and not str(item["path"]).startswith("source-package/out/")
    ]
    if source["package_tree_sha256"] != receipt_sha256(
        canonical_json_bytes(package_records)
    ) or source["package_bytes"] != sum(
        int(item["size_bytes"]) for item in package_records
    ):
        raise D0R1ContractError("worker package tree binding differs")
    manifests = [item for item in package_records if item["path"] == "manifest.json"]
    if (
        len(manifests) != 1
        or source["package_manifest_sha256"] != manifests[0]["sha256"]
    ):
        raise D0R1ContractError("worker package manifest binding differs")
    integrity = _obj(raw["integrity"], "worker integrity")
    _keys(
        integrity,
        {
            "frozen_source_unchanged",
            "package_integrity_error",
            "package_tree_sha256_after",
            "source_closure_sha256_after",
            "source_package_unchanged",
        },
        "worker integrity",
    )
    if (
        integrity["frozen_source_unchanged"] is not True
        or integrity["source_package_unchanged"] is not True
        or integrity["package_integrity_error"] is not None
        or integrity["source_closure_sha256_after"] != source["closure_sha256"]
        or integrity["package_tree_sha256_after"] != source["package_tree_sha256"]
    ):
        raise D0R1ContractError("worker integrity differs")
    compiler = _obj(raw["compiler"], "worker compiler")
    _keys(
        compiler,
        {"compile_launcher", "version_probe"},
        "worker compiler",
    )
    version = _obj(compiler["version_probe"], "worker version probe")
    _keys(
        version,
        {"host_launcher_argv", "process", "resolved_path"},
        "worker version probe",
    )
    if version["host_launcher_argv"] != VERSION_PROBE_ARGV or version[
        "process"
    ] != process_projection(probe):
        raise D0R1ContractError("worker version process differs")
    _absolute(version["resolved_path"], "worker version probe path")
    invocation = _obj(raw["invocation"], "worker invocation")
    _keys(
        invocation,
        {"argv", "limits", "process", "shell", "working_directory"},
        "worker invocation",
    )
    if (
        invocation["argv"] != COMPILE_ARGV
        or invocation["process"] != process_projection(compile_process)
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
        or type(invocation["limits"]) is not dict
    ):
        raise D0R1ContractError("worker invocation differs")
    _obj(raw["host"], "worker host")
    wrapper = _obj(raw["wrapper"], "worker wrapper")
    _keys(wrapper, {"path", "sha256", "size_bytes"}, "worker wrapper")
    _safe_relative(wrapper["path"], "worker wrapper path")
    _sha(wrapper["sha256"], "worker wrapper sha256")
    _integer(wrapper["size_bytes"], "worker wrapper size", minimum=1)
    output = _obj(raw["compiled_output"], "worker output")
    _keys(
        output,
        {
            "exists",
            "files",
            "integrity_error",
            "relative_root",
            "total_bytes",
            "tree_sha256",
            "valid",
        },
        "worker output",
    )
    output_files = _identity_records(
        output["files"],
        "worker output files",
        with_mode=False,
    )
    observed_output = [
        {
            "path": str(item["path"])[len("source-package/out/") :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in tree_files
        if str(item["path"]).startswith("source-package/out/")
    ]
    if (
        output["relative_root"] != "source-package/out"
        or output["files"] != observed_output
        or output["total_bytes"]
        != sum(int(item["size_bytes"]) for item in output_files)
        or output["tree_sha256"] != receipt_sha256(canonical_json_bytes(output_files))
    ):
        raise D0R1ContractError("worker output tree binding differs")
    if outcome == WORKER_SUCCESS_OUTCOME:
        if (
            output["exists"] is not True
            or output["valid"] is not True
            or output["integrity_error"] is not None
            or not output_files
        ):
            raise D0R1ContractError("successful worker output differs")
    elif output["valid"] is not False or output["integrity_error"] is not None:
        raise D0R1ContractError("failed worker output eligibility differs")
    return outcome


def _validate_observation(
    observation: dict[str, object],
    *,
    outcome: str,
    tree: dict[str, object],
    raw_identity: dict[str, object],
) -> None:
    common = {
        "authority",
        "compiler_outcome",
        "importer",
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
    }
    if outcome == WORKER_SUCCESS_OUTCOME:
        expected = common | {"checker_tcb", "compiler_fact_import"}
        status = "accepted-compiler-success-development-observation"
    else:
        expected = common | {"compile_failure"}
        status = "retained-compiler-failure-observation"
    _keys(observation, expected, "observer record")
    if (
        observation["observation_schema"] != OBSERVER_SCHEMA
        or observation["observation_version"] != OBSERVER_VERSION
        or observation["observation_status"] != status
        or observation["authority"] != OBSERVER_AUTHORITY
        or observation["invocation_profile"] != OBSERVER_INVOCATION_PROFILE
        or observation["input_tree"] != tree
    ):
        raise D0R1ContractError("observer record binding differs")
    compiler_outcome = _obj(
        observation["compiler_outcome"],
        "observer compiler outcome",
    )
    _keys(
        compiler_outcome,
        {
            "accepted_outcome",
            "closed_union",
            "compiler_accepted",
            "rejected_outcome",
            "worker_outcome",
        },
        "observer compiler outcome",
    )
    accepted = outcome == WORKER_SUCCESS_OUTCOME
    expected_outcome = {
        "accepted_outcome": outcome if accepted else None,
        "closed_union": list(WORKER_OUTCOMES),
        "compiler_accepted": accepted,
        "rejected_outcome": None if accepted else outcome,
        "worker_outcome": outcome,
    }
    if compiler_outcome != expected_outcome:
        raise D0R1ContractError("observer outcome cross-binding differs")
    receipt_record = _obj(observation["receipt"], "observer receipt")
    identity = _obj(
        receipt_record.get("receipt_identity"),
        "observer receipt identity",
    )
    if (
        identity.get("sha256") != raw_identity["sha256"]
        or identity.get("size_bytes") != raw_identity["size_bytes"]
    ):
        raise D0R1ContractError("observer raw receipt identity differs")
    if outcome == WORKER_FAILURE_OUTCOME:
        failure = _obj(
            observation["compile_failure"],
            "observer failure",
        )
        if (
            failure.get("compiler_fact_import_emitted") is not False
            or failure.get("compiler_output_eligible") is not False
            or failure.get("reason_interpreted") is not False
            or failure.get("stderr_interpreted") is not False
            or "compiler_fact_import" in observation
        ):
            raise D0R1ContractError(
                "retained failure imported facts or output eligibility"
            )


def _validate_worker_draft(
    value: object,
    *,
    processes: object,
    environment_sha256: str,
) -> str:
    worker = _obj(value, "worker evidence")
    _keys(
        worker,
        {"importer", "raw_receipt", "tree"},
        "worker evidence",
    )
    tree = _tree(worker["tree"])
    raw_identity, raw = _decode_json_evidence(
        worker["raw_receipt"],
        "worker raw receipt",
        expected_path=RAW_RECEIPT_NAME,
    )
    tree_raw = [item for item in tree["files"] if item["path"] == RAW_RECEIPT_NAME]
    if (
        len(tree_raw) != 1
        or tree_raw[0]["sha256"] != raw_identity["sha256"]
        or tree_raw[0]["size_bytes"] != raw_identity["size_bytes"]
    ):
        raise D0R1ContractError("worker tree/raw receipt binding differs")
    raw_outcome = _text(raw.get("outcome"), "worker outcome")
    probe, compile_process = _validate_processes(
        processes,
        worker_outcome=raw_outcome,
        environment_sha256=environment_sha256,
    )
    outcome = _validate_raw_worker(
        raw,
        tree=tree,
        probe=probe,
        compile_process=compile_process,
    )
    _importer_identity, importer = _decode_json_evidence(
        worker["importer"],
        "worker importer",
        expected_path=OBSERVATION_NAME,
    )
    _validate_observation(
        importer,
        outcome=outcome,
        tree=tree,
        raw_identity=raw_identity,
    )
    return outcome


def _validate_outcome_draft(
    value: object,
    *,
    worker_outcome: str | None,
) -> str:
    outcome = _obj(value, "outcome")
    _keys(
        outcome,
        {
            "advances_to_f0",
            "compiler_facts_imported",
            "compiler_observation_recorded",
            "importer_invocations",
            "importer_record_retained",
            "next_gate",
            "output_eligible_for_f0",
            "reason_codes",
            "status",
            "worker_outcome",
        },
        "outcome",
    )
    status = _text(outcome["status"], "outcome status")
    reasons = _arr(outcome["reason_codes"], "outcome reason codes")
    if any(type(item) is not str or not item for item in reasons):
        raise D0R1ContractError("outcome reason code differs")
    if outcome["next_gate"] != NEXT_GATE:
        raise D0R1ContractError("outcome next gate differs")
    if outcome["worker_outcome"] != worker_outcome:
        raise D0R1ContractError("outcome worker cross-binding differs")
    if worker_outcome == WORKER_SUCCESS_OUTCOME:
        expected = {
            "advances_to_f0": True,
            "compiler_facts_imported": True,
            "compiler_observation_recorded": True,
            "importer_invocations": 1,
            "importer_record_retained": True,
            "output_eligible_for_f0": True,
            "reason_codes": [],
            "status": PASS_STATUS,
        }
    elif worker_outcome == WORKER_FAILURE_OUTCOME:
        expected = {
            "advances_to_f0": False,
            "compiler_facts_imported": False,
            "compiler_observation_recorded": False,
            "importer_invocations": 1,
            "importer_record_retained": True,
            "output_eligible_for_f0": False,
            "reason_codes": ["compiler-returned-positive-exit"],
            "status": RETAINED_FAILURE_STATUS,
        }
    else:
        expected = {
            "advances_to_f0": False,
            "compiler_facts_imported": False,
            "compiler_observation_recorded": False,
            "importer_record_retained": False,
            "output_eligible_for_f0": False,
            "status": COLLECTION_FAILURE_STATUS,
        }
        if (
            type(outcome["importer_invocations"]) is not int
            or outcome["importer_invocations"] not in {0, 1}
            or not reasons
        ):
            raise D0R1ContractError("collection failure outcome differs")
    for key, expected_value in expected.items():
        if outcome[key] != expected_value:
            raise D0R1ContractError(f"outcome {key} differs")
    return status


def validate_receipt_draft(value: dict[str, object]) -> None:
    """Validate one complete canonical D0R1 terminal receipt."""

    receipt = _obj(value, "receipt")
    _keys(
        receipt,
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
            "gates",
            "host",
            "network",
            "outcome",
            "processes",
            "schema",
            "source",
            "verification",
            "version",
            "worker_evidence",
        },
        "receipt",
    )
    if (
        receipt["schema"] != RECEIPT_SCHEMA
        or receipt["version"] != RECEIPT_VERSION
        or receipt["authority"] != AUTHORITY
    ):
        raise D0R1ContractError("receipt root identity differs")
    _validate_attempt(receipt["attempt"])
    errors = _arr(receipt["errors"], "errors")
    for index, item in enumerate(errors):
        error = _obj(item, f"errors[{index}]")
        _keys(error, {"code", "message", "stage"}, f"errors[{index}]")
        _text(error["code"], f"errors[{index}].code")
        _text(error["message"], f"errors[{index}].message")
        _text(error["stage"], f"errors[{index}].stage")

    worker_outcome: str | None = None
    complete = all(
        receipt[key] is not None
        for key in (
            "contract",
            "controls",
            "environment",
            "exclusivity",
            "external_tcb",
            "g1l_evidence",
            "gates",
            "host",
            "network",
            "processes",
            "source",
            "worker_evidence",
        )
    )
    if complete:
        source = _validate_source(receipt["source"])
        _validate_contract(receipt["contract"], source=source)
        gates = _obj(receipt["gates"], "gates")
        _keys(
            gates,
            {"generic_compatibility", "source"},
            "gates",
        )
        _validate_source_gate(gates["source"], source=source)
        _validate_generic_gate(
            gates["generic_compatibility"],
            source=source,
        )
        controls = _obj(receipt["controls"], "controls")
        if not controls:
            raise D0R1ContractError("control bindings are empty")
        for role in sorted(controls):
            _file_binding(controls[role], f"controls.{role}")
        if list(controls) != sorted(controls):
            raise D0R1ContractError("control roles are not sorted")
        _validate_environment(receipt["environment"])
        _validate_exclusivity(receipt["exclusivity"])
        _validate_external_tcb(receipt["external_tcb"])
        g1l = _obj(receipt["g1l_evidence"], "G1-L evidence")
        if (
            g1l.get("status") != "verified-qualified"
            or g1l.get("qualified") is not True
            or g1l.get("authority") != NONAUTHORITY
        ):
            raise D0R1ContractError("G1-L qualification differs")
        _obj(receipt["host"], "host")
        network = _obj(receipt["network"], "network")
        if (
            network.get("endpoint_aliases_present") != []
            or network.get("endpoint_keys_present") != []
            or network.get("pre") != network.get("post")
        ):
            raise D0R1ContractError("network identity differs")
        environment = _obj(receipt["environment"], "environment")
        worker_outcome = _validate_worker(
            receipt["worker_evidence"],
            processes=receipt["processes"],
            environment_sha256=_sha(
                environment["sha256"],
                "environment sha256",
            ),
        )
    else:
        if any(receipt[key] is not None for key in ("processes", "worker_evidence")):
            raise D0R1ContractError(
                "incomplete collection retained partial worker authority"
            )

    status = _validate_outcome(
        receipt["outcome"],
        worker_outcome=worker_outcome,
    )
    verification = _obj(receipt["verification"], "verification")
    _keys(
        verification,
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
    if verification != {
        "attempt_claim_retained": True,
        "independent_verification_performed_in_receipt": False,
        "independent_verification_required": True,
        "receipt_path": str(CAMPAIGN_ROOT / RECEIPT_NAME),
        "receipt_sidecar_path": str(CAMPAIGN_ROOT / RECEIPT_SIDECAR_NAME),
        "rerun_forbidden": True,
        "terminal_receipt_retained": True,
    }:
        raise D0R1ContractError("verification boundary differs")
    if status == PASS_STATUS:
        if errors:
            raise D0R1ContractError("passing receipt retained errors")
    elif not errors:
        raise D0R1ContractError("failure receipt lacks a terminal error")


# Strict v1 gate, custody, environment, and inherited-TCB closure.  These
# definitions intentionally replace the early draft validators above.
G1L_RECEIPT_PATH: Final = PurePosixPath(
    "/home/ubuntu/wafer-qeq-evidence/exp016-g1l/run-001/exp016-g1l-receipt.json"
)
G1L_SIDECAR_PATH: Final = G1L_RECEIPT_PATH.with_name("exp016-g1l-receipt.sha256")
G1L_CLAIM_PATH: Final = G1L_RECEIPT_PATH.with_name("attempt.claim")
G1L_RECEIPT_SHA256: Final = (
    "1afd36e4d288c6c00aaf655ee317ba7961f31cedd4418544f899e273855dfdc9"
)
G1L_SIDECAR_SHA256: Final = (
    "1da73635d8f10e07abcca6725f5d7f755c2a01cb29a09033ada68db8b207aba8"
)
G1L_CLAIM_SHA256: Final = (
    "3758259dfe2c8204d151ba2bb69b594131e753266c6f79a5caca3e0e31a22da6"
)
G1L_LIVE_VERIFICATION_SHA256: Final = (
    "e54f632b5573a64247c8fdba9bb691ba7f6a1d902142a1eddd10ff39b2cd09ae"
)
G1L_EXTERNAL_TCB_SHA256: Final = (
    "512fcae9e125e39713d09d633477b26a6cc539f04cdeda90c9dd1efb7bf58f2b"
)
G1L_AUTHORITY_FALSE: Final = {
    "compile_promotion": False,
    "compiler_observation": False,
    "performance_claim": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "wse_launch": False,
}
G1L_LIVE_VERIFICATION_RESULT: Final = {
    "advances_to_d0": True,
    "authorization": G1L_AUTHORITY_FALSE,
    "g1l_qualified": True,
    "receipt_sha256": G1L_RECEIPT_SHA256,
    "receipt_status": "qualified-candidate",
    "schema": ("waferqeq.experiment016.g1l-independent-receipt-verification.v1"),
    "status": "verified-qualified",
    "version": 1,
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
CSLC_DRIVER_INTERNAL_PATH: Final = (
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver"
)
EXTERNAL_TCB_ROLES: Final = (
    "apptainer",
    "cs_python",
    "cslc",
    "host_bash",
    "host_dirname",
    "host_env",
    "host_realpath",
    "host_tr",
    "in_sif_cslc_driver",
    "in_sif_python",
    "sdk_debug_shell",
    "sdk_sif",
    "singularity_alias",
    "version_probe",
    "version_probe_interpreter",
)
WORKER_STAGES: Final = (
    "not-started",
    "worker-exception",
    "worker-receipt-invalid",
    "pre-import-tree-observation-failed",
    "pre-import-tree-race",
    "importer-failed",
    "importer-record-write-failed",
    "post-import-tree-observation-failed",
    "post-import-tree-race",
    "complete-success",
    "complete-compiler-failure",
)
BOUNDED_FAILURE_ERROR_POLICIES: Final = {
    "post-import-tree-observation-failed": (
        "post-import-tree-observation-failed",
        "post-import worker inventory failed: ",
    ),
    "pre-census-failed": ("exclusivity", "preflight process census failed: "),
    "pre-import-tree-observation-failed": (
        "pre-import-tree-observation-failed",
        "one or more pre-import worker inventories failed: ",
    ),
}

CONTROL_PATHS: Final = {
    "compat_closure_record_builder": (
        "tools/build_exp016_d0r1_compat_closure_record.py"
    ),
    "compat_closure_record_builder_test": (
        "tests/test_experiment016_d0r1_compat_closure_record_builder.py"
    ),
    "compiler_fact_parser": (
        "experiments/016_generic_csl_backend/compiler_facts_v2.py"
    ),
    "compiler_fact_parser_test": ("tests/test_experiment016_compiler_facts_v2.py"),
    "contract_builder": "tools/build_exp016_d0r1_contract.py",
    "contract_builder_test": ("tests/test_experiment016_d0r1_contract_builder.py"),
    "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
    "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
    "g1l_contract_test": "tests/test_experiment016_g1l_contract.py",
    "g1l_frozen_contract": ("provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"),
    "g1l_receipt_verifier_test": ("tests/test_experiment016_g1l_receipt_verifier.py"),
    "g1l_verifier": ("tools/verify_exp016_g1l_host_qualification_receipt.py"),
    "g1l_version_probe_test": ("tests/test_experiment016_g1l_version_probe.py"),
    "generic_compatibility_layout": (
        "experiments/016_generic_csl_backend/d0r1_compat_v1/layout.csl"
    ),
    "generic_compatibility_pe_program": (
        "experiments/016_generic_csl_backend/d0r1_compat_v1/pe_program.csl"
    ),
    "generic_compatibility_plan": (
        "provenance/d0r1/exp016-d0r1-generic-compat-probe-plan-v1.json"
    ),
    "generic_compatibility_readme": (
        "experiments/016_generic_csl_backend/d0r1_compat_v1/README.md"
    ),
    "generic_compatibility_runner": ("tools/run_exp016_d0r1_generic_compat_probe.py"),
    "generic_compatibility_runner_test": (
        "tests/test_experiment016_d0r1_generic_compat_probe.py"
    ),
    "generic_compatibility_verifier": (
        "tools/verify_exp016_d0r1_generic_compat_receipt.py"
    ),
    "generic_compatibility_verifier_test": (
        "tests/test_experiment016_d0r1_generic_compat_verifier.py"
    ),
    "outcome_aware_importer": (
        "experiments/016_generic_csl_backend/observe_compile_v3.py"
    ),
    "outcome_aware_importer_test": ("tests/test_experiment016_observe_compile_v3.py"),
    "pretag_workflow": ".github/workflows/exp016-d0r1-source-v1-pretag.yml",
    "source_controls_test": ("tests/test_experiment016_d0r1_source_controls.py"),
    "source_gate": "tools/run_exp016_d0r1_source_gate.py",
    "source_gate_test": "tests/test_experiment016_d0r1_source_gate.py",
    "source_manifest_builder": "tools/build_exp016_g1_source_manifest.py",
    "source_receipt_verifier": ("tools/verify_exp016_d0r1_source_receipt.py"),
    "tagged_workflow": ".github/workflows/exp016-d0r1-source-v1.yml",
    "target_contract_module": ("experiments/016_generic_csl_backend/d0r1_contract.py"),
    "target_contract_test": "tests/test_experiment016_d0r1_contract.py",
    "target_runner": "tools/run_exp016_d0r1_compiler_observation.py",
    "target_runner_test": "tests/test_experiment016_d0r1_runner.py",
    "target_verifier": ("tools/verify_exp016_d0r1_compiler_observation_receipt.py"),
    "target_verifier_test": ("tests/test_experiment016_d0r1_receipt_verifier.py"),
    "version_probe": VERSION_PROBE_PATH,
    "worker": ("experiments/016_generic_csl_backend/compile_development.py"),
    "worker_test": "tests/test_experiment016_compile_development.py",
}
QUALIFIED_G1L_CONTROL_IDENTITIES: Final = {
    "g1l_collector": {
        "mode_octal": "0644",
        "path": CONTROL_PATHS["g1l_collector"],
        "sha256": ("b60974a28e00df84b4a9a8089067a26055e7f04010ee6a71aba861fc7a531d22"),
        "size_bytes": 102_635,
    },
    "g1l_contract": {
        "mode_octal": "0644",
        "path": CONTROL_PATHS["g1l_contract"],
        "sha256": ("77d83ad74778b3628c103fe8f2a370ff28033cc53950ee209cc1bb5d26bcb9b8"),
        "size_bytes": 54_647,
    },
    "g1l_frozen_contract": {
        "mode_octal": "0644",
        "path": CONTROL_PATHS["g1l_frozen_contract"],
        "sha256": ("ec8d56f9ac989e5267ce7a3032edd127b4276517f367a36bd4ccfbac476ca5ea"),
        "size_bytes": 19_185,
    },
    "g1l_verifier": {
        "mode_octal": "0644",
        "path": CONTROL_PATHS["g1l_verifier"],
        "sha256": ("83c277dd628a3547b0eb0e2bafd833fece9b9f043f4a30af77725966807b9121"),
        "size_bytes": 93_813,
    },
}


def expected_environment() -> dict[str, str]:
    """Return the sole fifteen-key D0R1 child environment."""

    return {
        "APPTAINER_CACHEDIR": str(CAMPAIGN_ROOT / "apptainer-cache"),
        "APPTAINER_TMPDIR": str(CAMPAIGN_ROOT / "apptainer-tmp"),
        "CEREBRAS_INSTALL_PATH": str(SDK_DIRECTORY),
        "HOME": str(CAMPAIGN_ROOT / "home"),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": f"{SDK_DIRECTORY}:/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": str(REPOSITORY_ROOT),
        "PYTHONUTF8": "1",
        "TMPDIR": str(CAMPAIGN_ROOT / "tmp"),
        "TZ": "UTC",
    }


def _positive_decimal(value: object, context: str) -> str:
    text = _text(value, context)
    if re.fullmatch(r"[1-9][0-9]*", text) is None:
        raise D0R1ContractError(f"{context} is not a positive decimal")
    return text


def _tag_custody(
    value: object,
    *,
    context: str,
    expected_tag: str,
    expected_fields: tuple[str, ...],
    expected_narrative: str,
    expected_object: object,
    expected_commit: object,
    expected_tree: object,
) -> dict[str, str]:
    record = _obj(value, context)
    _keys(
        record,
        {
            "commit",
            "fields",
            "narrative",
            "tag",
            "tag_object",
            "tagger_identity",
            "tree",
        },
        context,
    )
    if (
        record["tag"] != expected_tag
        or record["tag_object"] != expected_object
        or record["commit"] != expected_commit
        or record["tree"] != expected_tree
        or record["narrative"] != expected_narrative
        or record["tagger_identity"] != TAGGER_IDENTITY
    ):
        raise D0R1ContractError(f"{context} annotated-tag identity differs")
    _git_id(record["tag_object"], f"{context}.tag_object")
    _git_id(record["commit"], f"{context}.commit")
    _git_id(record["tree"], f"{context}.tree")
    rows = _arr(record["fields"], f"{context}.fields")
    if len(rows) != len(expected_fields):
        raise D0R1ContractError(f"{context} field count differs")
    names: list[str] = []
    fields: dict[str, str] = {}
    for index, item in enumerate(rows):
        row = _obj(item, f"{context}.fields[{index}]")
        _keys(row, {"name", "value"}, f"{context}.fields[{index}]")
        name = _text(row["name"], f"{context}.fields[{index}].name")
        field_value = _text(
            row["value"],
            f"{context}.fields[{index}].value",
        )
        names.append(name)
        fields[name] = field_value
    if tuple(names) != expected_fields or len(fields) != len(rows):
        raise D0R1ContractError(f"{context} field order differs")
    return fields


def _validate_source(value: object) -> dict[str, object]:
    source = _obj(value, "source")
    _keys(
        source,
        {
            "a_to_b_add_only_allowlist",
            "branch",
            "clean",
            "commit_a",
            "commit_b",
            "compatibility_tag",
            "compatibility_tag_object",
            "detached_head",
            "exact_tags_at_b",
            "manifest",
            "origin",
            "qualification_tag",
            "qualification_tag_custody",
            "qualification_tag_object",
            "source_tag",
            "source_tag_custody",
            "source_tag_object",
            "tree_a",
            "tree_b",
        },
        "source",
    )
    if (
        source["a_to_b_add_only_allowlist"] != list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST)
        or source["branch"] != EXPECTED_BRANCH
        or source["origin"] != EXPECTED_ORIGIN
        or source["source_tag"] != EXPECTED_SOURCE_TAG
        or source["qualification_tag"] != EXPECTED_QUALIFICATION_TAG
        or source["compatibility_tag"] != EXPECTED_COMPATIBILITY_TAG
        or source["exact_tags_at_b"] != EXPECTED_HEAD_TAGS
        or source["clean"] is not True
        or source["detached_head"] is not True
    ):
        raise D0R1ContractError("source policy differs")
    for key in (
        "commit_a",
        "commit_b",
        "compatibility_tag_object",
        "qualification_tag_object",
        "source_tag_object",
        "tree_a",
        "tree_b",
    ):
        _git_id(source[key], f"source.{key}")
    if source["commit_a"] == source["commit_b"]:
        raise D0R1ContractError("realized B is not distinct from A")
    manifest = _obj(source["manifest"], "source manifest")
    _keys(
        manifest,
        {
            "entry_count",
            "path",
            "records_sha256",
            "sha256",
            "size_bytes",
        },
        "source manifest",
    )
    if manifest["path"] != SOURCE_MANIFEST_PATH:
        raise D0R1ContractError("source manifest path differs")
    _integer(manifest["entry_count"], "source manifest entry_count", minimum=1)
    _integer(manifest["size_bytes"], "source manifest size_bytes", minimum=1)
    _sha(manifest["records_sha256"], "source manifest records_sha256")
    _sha(manifest["sha256"], "source manifest sha256")

    source_fields = _tag_custody(
        source["source_tag_custody"],
        context="source source-tag custody",
        expected_tag=EXPECTED_SOURCE_TAG,
        expected_fields=SOURCE_TAG_FIELDS,
        expected_narrative=SOURCE_TAG_NARRATIVE,
        expected_object=source["source_tag_object"],
        expected_commit=source["commit_b"],
        expected_tree=source["tree_b"],
    )
    if (
        source_fields["d0r1-source-pretag-status"] != "qualified"
        or source_fields["source-tag-commit"] != source["commit_b"]
        or source_fields["source-tag-tree"] != source["tree_b"]
        or source_fields["compatibility-tag-object"]
        != source["compatibility_tag_object"]
        or source_fields["compatibility-tag-commit"] != source["commit_a"]
        or source_fields["compatibility-tag-tree"] != source["tree_a"]
        or source_fields["pretag-run-attempt"] != "1"
        or source_fields["designated-replica"] != "1"
    ):
        raise D0R1ContractError("source-tag semantic fields differ")
    for name in (
        "contract-sha256",
        "source-manifest-sha256",
        "protocol-sha256",
        "generic-compat-receipt-sha256",
        "generic-compat-sidecar-sha256",
        "generic-compat-live-verification-sha256",
        "generic-compat-closure-record-sha256",
        "pretag-designated-receipt-sha256",
        "pretag-designated-outer-result-sha256",
    ):
        _sha(source_fields[name], f"source tag {name}")
    pretag_run = _positive_decimal(
        source_fields["pretag-run-id"],
        "source tag pretag-run-id",
    )
    artifact_ids: list[str] = []
    for replica in (1, 2, 3):
        prefix = f"pretag-artifact-replica-{replica}-"
        artifact_ids.append(
            _positive_decimal(
                source_fields[prefix + "id"],
                f"source tag replica {replica} id",
            )
        )
        if source_fields[prefix + "name"] != (
            f"exp016-d0r1-source-v1-pretag-replica-{replica}-"
            f"{source['commit_b']}-{pretag_run}-1"
        ):
            raise D0R1ContractError(f"source tag replica {replica} name differs")
        if (
            re.fullmatch(
                r"sha256:[0-9a-f]{64}",
                source_fields[prefix + "digest"],
            )
            is None
        ):
            raise D0R1ContractError(f"source tag replica {replica} digest differs")
        _positive_decimal(
            source_fields[prefix + "size-bytes"],
            f"source tag replica {replica} size",
        )
    if len(set(artifact_ids)) != 3:
        raise D0R1ContractError("source tag artifact IDs are not distinct")

    qualification_fields = _tag_custody(
        source["qualification_tag_custody"],
        context="source qualification-tag custody",
        expected_tag=EXPECTED_QUALIFICATION_TAG,
        expected_fields=QUALIFICATION_TAG_FIELDS,
        expected_narrative=QUALIFICATION_TAG_NARRATIVE,
        expected_object=source["qualification_tag_object"],
        expected_commit=source["commit_b"],
        expected_tree=source["tree_b"],
    )
    tagged_run = _positive_decimal(
        qualification_fields["tagged-run-id"],
        "qualification tag run id",
    )
    if (
        qualification_fields["d0r1-source-tagged-status"] != "qualified"
        or qualification_fields["source-tag-object"] != source["source_tag_object"]
        or qualification_fields["source-tag-commit"] != source["commit_b"]
        or qualification_fields["source-tag-tree"] != source["tree_b"]
        or qualification_fields["tagged-run-attempt"] != "1"
        or qualification_fields["tagged-artifact-name"]
        != (f"exp016-d0r1-source-v1-{source['commit_b']}-{tagged_run}-1")
    ):
        raise D0R1ContractError("qualification-tag semantic fields differ")
    for name in (
        "tagged-source-receipt-sha256",
        "tagged-source-outer-result-sha256",
    ):
        _sha(qualification_fields[name], f"qualification tag {name}")
    for name in ("tagged-job-id", "tagged-artifact-id", "tagged-artifact-size-bytes"):
        _positive_decimal(
            qualification_fields[name],
            f"qualification tag {name}",
        )
    if (
        re.fullmatch(
            r"sha256:[0-9a-f]{64}",
            qualification_fields["tagged-artifact-digest"],
        )
        is None
    ):
        raise D0R1ContractError("qualification tag artifact digest differs")
    return {
        **source,
        "_qualification_tag_fields": qualification_fields,
        "_source_tag_fields": source_fields,
    }


def _source_gate_git(
    value: object,
    *,
    source: dict[str, object],
) -> None:
    record = _obj(value, "source gate Git record")
    required = {
        "a_to_b_add_only_allowlist",
        "branch",
        "clean",
        "commit_a",
        "commit_b",
        "compatibility_tag",
        "diff_matches",
        "exact_tags_at_b",
        "historical_tags",
        "mode",
        "origin",
        "qualification_tag",
        "qualification_tag_absent",
        "source_tag",
        "source_tag_object",
        "tree_a",
        "tree_b",
    }
    _keys(record, required, "source gate Git record")
    if (
        record["a_to_b_add_only_allowlist"] != list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST)
        or record["branch"] != EXPECTED_BRANCH
        or record["clean"] is not True
        or record["diff_matches"] is not True
        or record["mode"] != "tag"
        or record["origin"] != EXPECTED_ORIGIN
        or record["qualification_tag"] != EXPECTED_QUALIFICATION_TAG
        or record["qualification_tag_absent"] is not True
        or record["source_tag"] != EXPECTED_SOURCE_TAG
        or record["source_tag_object"] != source["source_tag_object"]
        or record["exact_tags_at_b"] != [EXPECTED_SOURCE_TAG]
    ):
        raise D0R1ContractError("source gate Git policy differs")
    for name in ("commit_a", "commit_b", "tree_a", "tree_b"):
        if record[name] != source[name]:
            raise D0R1ContractError("source gate Git identity differs")
    compatibility = _obj(
        record["compatibility_tag"],
        "source gate compatibility tag",
    )
    _keys(
        compatibility,
        {"commit", "tag", "tag_object", "tree"},
        "source gate compatibility tag",
    )
    if compatibility != {
        "commit": source["commit_a"],
        "tag": EXPECTED_COMPATIBILITY_TAG,
        "tag_object": source["compatibility_tag_object"],
        "tree": source["tree_a"],
    }:
        raise D0R1ContractError("source gate compatibility tag differs")
    historical = _arr(record["historical_tags"], "source gate historical tags")
    names = [
        _text(
            _obj(item, "source gate historical tag").get("tag"),
            "source gate historical tag name",
        )
        for item in historical
    ]
    if names != sorted(set(names)) or not {
        "private-d0-exp016-qualified-v3",
        "private-d0-exp016-source-v3",
    }.issubset(names):
        raise D0R1ContractError("source gate historical tags differ")


def _validate_source_gate(
    value: object,
    *,
    source: dict[str, object],
) -> dict[str, object]:
    gate = _obj(value, "source gate")
    _keys(gate, {"outer_result", "receipt"}, "source gate")
    receipt_binding, receipt = _decode_json_evidence(
        gate["receipt"],
        "source gate receipt",
    )
    outer_binding, outer = _decode_json_evidence(
        gate["outer_result"],
        "source gate outer result",
    )
    for binding, basename, context in (
        (
            receipt_binding,
            SOURCE_GATE_RECEIPT_BASENAME,
            "source gate receipt",
        ),
        (
            outer_binding,
            SOURCE_GATE_OUTER_BASENAME,
            "source gate outer result",
        ),
    ):
        path = PurePosixPath(_absolute(binding["path"], f"{context}.path"))
        if (
            path.name != basename
            or path == REPOSITORY_ROOT
            or REPOSITORY_ROOT in path.parents
            or binding["mode_octal"] not in {"0600", "0644"}
        ):
            raise D0R1ContractError(f"{context} external residency differs")
    if receipt_binding["path"] == outer_binding["path"]:
        raise D0R1ContractError("source gate evidence paths are not distinct")
    source_receipt_keys = {
        "authority",
        "bound_files",
        "commands",
        "contract",
        "errors",
        "finished_utc",
        "junit",
        "mode",
        "outcome",
        "receipt_path",
        "repository",
        "schema",
        "source_inventory",
        "source_only",
        "started_utc",
        "status",
        "stderr",
        "stdout",
        "version",
        "workspace",
    }
    _keys(receipt, source_receipt_keys, "source gate receipt record")
    if (
        receipt["schema"] != SOURCE_GATE_RECEIPT_SCHEMA
        or receipt["version"] != 1
        or receipt["authority"] != NONAUTHORITY
        or receipt["source_only"] is not True
        or receipt["status"] != "pass"
        or receipt["outcome"] != "d0r1-source-qualified"
        or receipt["mode"] != "tag"
        or receipt["errors"] != []
    ):
        raise D0R1ContractError("source gate receipt did not qualify tagged B")
    repository = _obj(receipt["repository"], "source gate repository")
    _keys(repository, {"git_post", "git_pre"}, "source gate repository")
    if repository["git_pre"] != repository["git_post"]:
        raise D0R1ContractError("source gate Git changed")
    _source_gate_git(repository["git_pre"], source=source)
    contract = _obj(receipt["contract"], "source gate contract")
    _keys(
        contract,
        {"identity", "path", "schema", "version"},
        "source gate contract",
    )
    identity = _file_binding(
        contract["identity"],
        "source gate contract identity",
    )
    if (
        contract["schema"] != "waferqeq.exp016.d0r1-compiler-observation-contract.v1"
        or contract["version"] != 1
        or identity["path"] != contract["path"]
    ):
        raise D0R1ContractError("source gate contract binding differs")
    inventory = _obj(receipt["source_inventory"], "source gate inventory")
    _keys(
        inventory,
        {"post", "pre", "pre_post_equal"},
        "source gate inventory",
    )
    if inventory["pre_post_equal"] is not True or inventory["pre"] != inventory["post"]:
        raise D0R1ContractError("source gate inventory changed")
    inventory_pre = _obj(inventory["pre"], "source gate inventory pre")
    _keys(
        inventory_pre,
        {
            "entry_count",
            "path",
            "records_sha256",
            "sha256",
            "size_bytes",
            "workspace_inventory_equal",
        },
        "source gate inventory pre",
    )
    if (
        inventory_pre["workspace_inventory_equal"] is not True
        or inventory_pre["path"] != SOURCE_MANIFEST_PATH
        or inventory_pre["sha256"] != source["manifest"]["sha256"]
        or inventory_pre["records_sha256"] != source["manifest"]["records_sha256"]
        or inventory_pre["entry_count"] != source["manifest"]["entry_count"]
        or inventory_pre["size_bytes"] != source["manifest"]["size_bytes"]
    ):
        raise D0R1ContractError("source gate source manifest differs")

    required_outer = {
        "authority",
        "commit_a",
        "commit_b",
        "contract_sha256",
        "junit_sha256",
        "live_workspace_verified",
        "manifest_sha256",
        "mode",
        "receipt_sha256",
        "schema",
        "source_qualified",
        "status",
        "stderr_sha256",
        "stdout_sha256",
        "tree_a",
        "tree_b",
        "verification_mode",
        "version",
    }
    _keys(outer, required_outer, "source gate outer result")
    if (
        outer["schema"] != SOURCE_GATE_VERIFICATION_SCHEMA
        or outer["version"] != 1
        or outer["authority"] != NONAUTHORITY
        or outer["status"] != "qualified"
        or outer["source_qualified"] is not True
        or outer["live_workspace_verified"] is not True
        or outer["verification_mode"] != "live-workspace"
        or outer["mode"] != "tag"
        or outer["receipt_sha256"] != receipt_binding["sha256"]
        or outer["contract_sha256"] != identity["sha256"]
        or outer["manifest_sha256"] != source["manifest"]["sha256"]
    ):
        raise D0R1ContractError("source gate outer qualification differs")
    for name in ("commit_a", "commit_b", "tree_a", "tree_b"):
        if outer[name] != source[name]:
            raise D0R1ContractError("source gate outer source identity differs")
    for name in (
        "contract_sha256",
        "junit_sha256",
        "manifest_sha256",
        "receipt_sha256",
        "stderr_sha256",
        "stdout_sha256",
    ):
        _sha(outer[name], f"source gate outer {name}")
    qualification_fields = source["_qualification_tag_fields"]
    assert isinstance(qualification_fields, dict)
    if (
        qualification_fields["tagged-source-receipt-sha256"]
        != receipt_binding["sha256"]
        or qualification_fields["tagged-source-outer-result-sha256"]
        != outer_binding["sha256"]
    ):
        raise D0R1ContractError("qualification tag and explicit source evidence differ")
    return {
        "contract_sha256": identity["sha256"],
        "manifest_sha256": inventory_pre["sha256"],
        "outer_result": outer_binding,
        "receipt": receipt_binding,
    }


_validate_generic_gate_v0 = _validate_generic_gate_draft


def _validate_generic_gate(
    value: object,
    *,
    source: dict[str, object],
) -> dict[str, dict[str, object]]:
    _validate_generic_gate_v0(value, source=source)
    gate = _obj(value, "generic compatibility gate")
    bindings: dict[str, dict[str, object]] = {}
    for role in sorted(GENERIC_EVIDENCE_PATHS):
        if role == "receipt_sidecar":
            identity, _payload = _decode_bytes_evidence(
                gate[role],
                f"generic gate {role}",
                expected_path=GENERIC_EVIDENCE_PATHS[role],
            )
        else:
            identity, _record = _decode_json_evidence(
                gate[role],
                f"generic gate {role}",
                expected_path=GENERIC_EVIDENCE_PATHS[role],
            )
        bindings[role] = identity
    fields = source["_source_tag_fields"]
    assert isinstance(fields, dict)
    expected = {
        "generic-compat-closure-record-sha256": "closure_record",
        "generic-compat-live-verification-sha256": ("same_host_verification"),
        "generic-compat-receipt-sha256": "receipt",
        "generic-compat-sidecar-sha256": "receipt_sidecar",
    }
    for field, role in expected.items():
        if fields[field] != bindings[role]["sha256"]:
            raise D0R1ContractError(f"source tag and generic gate differ for {role}")
    return bindings


_validate_contract_v0 = _validate_contract_draft


def _validate_contract(
    value: object,
    *,
    source: dict[str, object] | None,
) -> dict[str, object]:
    record = _obj(value, "contract")
    if source is None:
        placeholder = {
            "commit_a": record.get("commit_a"),
            "compatibility_tag_object": record.get("compatibility_tag_object"),
            "tree_a": record.get("tree_a"),
        }
        _validate_contract_v0(record, source=placeholder)
    else:
        _validate_contract_v0(record, source=source)
        fields = source["_source_tag_fields"]
        assert isinstance(fields, dict)
        if fields["contract-sha256"] != record["sha256"]:
            raise D0R1ContractError("source tag and contract hash differ")
    if record["mode_octal"] != "0644" or record["resolved_path"] != str(
        REPOSITORY_ROOT / FROZEN_CONTRACT_PATH
    ):
        raise D0R1ContractError("frozen contract residency differs")
    return record


def _validate_control_map(
    value: object,
    *,
    context: str,
    qualified_pre: bool,
) -> dict[str, dict[str, object]]:
    controls = _obj(value, context)
    if set(controls) != set(CONTROL_PATHS) or list(controls) != sorted(controls):
        raise D0R1ContractError("control role closure differs")
    validated: dict[str, dict[str, object]] = {}
    for role, path in sorted(CONTROL_PATHS.items()):
        binding = _file_binding(
            controls[role],
            f"{context}.{role}",
            expected_path=path,
        )
        if (
            qualified_pre
            and role == "version_probe"
            and binding["mode_octal"] != "0755"
        ):
            raise D0R1ContractError("version probe mode is not 0755")
        expected = QUALIFIED_G1L_CONTROL_IDENTITIES.get(role)
        if qualified_pre and expected is not None and binding != expected:
            raise D0R1ContractError(
                f"historical qualified G1-L control differs: {role}"
            )
        validated[role] = binding
    return validated


def _validate_controls(
    value: object,
) -> tuple[dict[str, dict[str, object]], bool]:
    record = _obj(value, "controls")
    _keys(record, {"post", "pre", "unchanged"}, "controls")
    pre = _validate_control_map(
        record["pre"],
        context="controls.pre",
        qualified_pre=True,
    )
    post = (
        None
        if record["post"] is None
        else _validate_control_map(
            record["post"],
            context="controls.post",
            qualified_pre=False,
        )
    )
    unchanged = post is not None and pre == post
    if type(record["unchanged"]) is not bool or record["unchanged"] is not unchanged:
        raise D0R1ContractError("control pre/post binding differs")
    return pre, unchanged


def _validate_environment(value: object) -> str:
    record = _obj(value, "environment")
    _keys(record, {"literal", "sha256"}, "environment")
    literal = _obj(record["literal"], "environment literal")
    expected = expected_environment()
    if literal != expected:
        raise D0R1ContractError("literal fifteen-key environment differs")
    digest = receipt_sha256(canonical_json_bytes(expected))
    if record["sha256"] != digest:
        raise D0R1ContractError("environment hash differs")
    return digest


def _validate_g1l(value: object) -> None:
    record = _obj(value, "G1-L evidence")
    _keys(
        record,
        {
            "claim_path",
            "claim_sha256",
            "live_verification_result",
            "live_verification_sha256",
            "qualified",
            "receipt_path",
            "receipt_sha256",
            "run_name",
            "sidecar_path",
            "sidecar_sha256",
            "status",
        },
        "G1-L evidence",
    )
    expected = {
        "claim_path": str(G1L_CLAIM_PATH),
        "claim_sha256": G1L_CLAIM_SHA256,
        "live_verification_sha256": G1L_LIVE_VERIFICATION_SHA256,
        "qualified": True,
        "receipt_path": str(G1L_RECEIPT_PATH),
        "receipt_sha256": G1L_RECEIPT_SHA256,
        "run_name": "run-001",
        "sidecar_path": str(G1L_SIDECAR_PATH),
        "sidecar_sha256": G1L_SIDECAR_SHA256,
        "status": "verified-qualified",
    }
    for name, expected_value in expected.items():
        if record[name] != expected_value:
            raise D0R1ContractError(f"G1-L evidence {name} differs")
    if record["live_verification_result"] != G1L_LIVE_VERIFICATION_RESULT:
        raise D0R1ContractError("G1-L live verification result differs")
    if (
        receipt_sha256(canonical_json_bytes(record["live_verification_result"]) + b"\n")
        != G1L_LIVE_VERIFICATION_SHA256
    ):
        raise D0R1ContractError("G1-L live verification hash differs")


def _external_tcb_entry(value: object, context: str) -> dict[str, object]:
    row = _obj(value, context)
    role = _text(row.get("role"), f"{context}.role")
    fields = {
        "mode_octal",
        "path",
        "resolved_path",
        "role",
        "sha256",
        "size_bytes",
    }
    if role == "singularity_alias":
        fields.add("link_text")
    _keys(
        row,
        fields,
        context,
    )
    _mode(row["mode_octal"], f"{context}.mode_octal")
    _absolute(row["path"], f"{context}.path")
    _absolute(row["resolved_path"], f"{context}.resolved_path")
    _sha(row["sha256"], f"{context}.sha256")
    _integer(row["size_bytes"], f"{context}.size_bytes", minimum=1)
    if role == "singularity_alias" and row["link_text"] != "apptainer":
        raise D0R1ContractError("singularity alias link text differs")
    return row


def expected_external_tcb() -> list[dict[str, object]]:
    """Return the exact qualified fifteen-row D0R1 external-TCB projection."""

    rows: list[dict[str, object]] = [
        {
            "mode_octal": "0755",
            "path": str(APPTAINER_PATH),
            "resolved_path": str(APPTAINER_PATH),
            "role": "apptainer",
            "sha256": (
                "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
            ),
            "size_bytes": 47_876_784,
        },
        {
            "mode_octal": "0755",
            "path": str(CSLC_PATH),
            "resolved_path": str(CSLC_PATH),
            "role": "cslc",
            "sha256": (
                "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
            ),
            "size_bytes": 413,
        },
        {
            "mode_octal": "0755",
            "path": str(SDK_DIRECTORY / "cs_python"),
            "resolved_path": str(SDK_DIRECTORY / "cs_python"),
            "role": "cs_python",
            "sha256": (
                "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
            ),
            "size_bytes": 881,
        },
        {
            "mode_octal": "0755",
            "path": "/usr/bin/env",
            "resolved_path": "/usr/bin/env",
            "role": "host_env",
            "sha256": (
                "0aefff8f912fb75716c5d4de3b6acde93edbe8fa280fc8ee895c1226d3e373ef"
            ),
            "size_bytes": 48_072,
        },
        {
            "mode_octal": "0755",
            "path": "/usr/bin/bash",
            "resolved_path": "/usr/bin/bash",
            "role": "host_bash",
            "sha256": (
                "bc5945feb8bd26203ebfafea5ce1878bb2e32cb8fb50ab7ae395cfb1e1aaaef1"
            ),
            "size_bytes": 1_446_024,
        },
        {
            "mode_octal": "0755",
            "path": "/usr/bin/dirname",
            "resolved_path": "/usr/bin/dirname",
            "role": "host_dirname",
            "sha256": (
                "5ed2ac7b191a3457d47a1c718397b819b04754174176c7cdd3c92faadab08055"
            ),
            "size_bytes": 35_208,
        },
        {
            "mode_octal": "0755",
            "path": "/usr/bin/realpath",
            "resolved_path": "/usr/bin/realpath",
            "role": "host_realpath",
            "sha256": (
                "8f0b843ce0f8ce437dfe78672ffd064cb238551b2ebbf5b8559a7adaaf0e3ef0"
            ),
            "size_bytes": 43_432,
        },
        {
            "mode_octal": "0755",
            "path": "/usr/bin/tr",
            "resolved_path": "/usr/bin/tr",
            "role": "host_tr",
            "sha256": (
                "ce32eb4705821ce89dbf770d1287959f58c452142350862637f09a8aed473213"
            ),
            "size_bytes": 47_624,
        },
        {
            "mode_octal": "0755",
            "path": CSLC_DRIVER_INTERNAL_PATH,
            "resolved_path": CSLC_DRIVER_INTERNAL_PATH,
            "role": "in_sif_cslc_driver",
            "sha256": (
                "2e9df78a57195087745d02dd4df6ca8880976fa4634ed23ad358544643312e35"
            ),
            "size_bytes": 117_616,
        },
        {
            "mode_octal": "0755",
            "path": "/python/python-x86_64/bin/python",
            "resolved_path": (
                "/cb/toolchains/buildroot/buildroot-all/main/"
                "202601080020-115-9c2a6e07/monolith/"
                "rootfs-x86_64/usr/bin/python3.11"
            ),
            "role": "in_sif_python",
            "sha256": (
                "39803b35bcbcc580b50c12f32341a4fd61f0c389fa071f00a04c53d4f68773f7"
            ),
            "size_bytes": 28_448,
        },
        {
            "mode_octal": "0755",
            "path": str(SDK_DIRECTORY / "sdk_debug_shell"),
            "resolved_path": str(SDK_DIRECTORY / "sdk_debug_shell"),
            "role": "sdk_debug_shell",
            "sha256": (
                "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
            ),
            "size_bytes": 2_054,
        },
        {
            "mode_octal": "0755",
            "path": str(SDK_SIF_PATH),
            "resolved_path": str(SDK_SIF_PATH),
            "role": "sdk_sif",
            "sha256": (
                "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
            ),
            "size_bytes": 3_456_897_024,
        },
        {
            "link_text": "apptainer",
            "mode_octal": "0755",
            "path": "/usr/bin/singularity",
            "resolved_path": str(APPTAINER_PATH),
            "role": "singularity_alias",
            "sha256": (
                "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
            ),
            "size_bytes": 47_876_784,
        },
        {
            "mode_octal": "0755",
            "path": str(REPOSITORY_ROOT / VERSION_PROBE_PATH),
            "resolved_path": str(REPOSITORY_ROOT / VERSION_PROBE_PATH),
            "role": "version_probe",
            "sha256": (
                "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"
            ),
            "size_bytes": 456,
        },
        {
            "mode_octal": "0755",
            "path": "/usr/bin/dash",
            "resolved_path": "/usr/bin/dash",
            "role": "version_probe_interpreter",
            "sha256": (
                "86d31f6fb799e91fa21bad341484564510ca287703a16e9e46c53338776f4f42"
            ),
            "size_bytes": 129_784,
        },
    ]
    return sorted(rows, key=lambda item: str(item["role"]))


def _validate_external_tcb(
    value: object,
    *,
    controls: dict[str, dict[str, object]] | None = None,
) -> bool:
    record = _obj(value, "external TCB")
    _keys(
        record,
        {
            "g1l_external_tcb_sha256",
            "post",
            "post_sha256",
            "pre",
            "pre_sha256",
            "unchanged",
        },
        "external TCB",
    )
    pre_raw = _arr(record["pre"], "external TCB pre")
    pre = [
        _external_tcb_entry(item, f"external TCB pre[{index}]")
        for index, item in enumerate(pre_raw)
    ]
    expected = expected_external_tcb()
    if pre != expected:
        raise D0R1ContractError("external TCB preflight projection differs")
    pre_digest = receipt_sha256(canonical_json_bytes(pre))
    if record["pre_sha256"] != pre_digest:
        raise D0R1ContractError("external TCB preflight digest differs")
    post: list[dict[str, object]] | None
    if record["post"] is None:
        post = None
        if record["post_sha256"] is not None:
            raise D0R1ContractError("absent external TCB post has digest")
    else:
        post_raw = _arr(record["post"], "external TCB post")
        post = [
            _external_tcb_entry(item, f"external TCB post[{index}]")
            for index, item in enumerate(post_raw)
        ]
        if [str(item["role"]) for item in post] != list(EXTERNAL_TCB_ROLES):
            raise D0R1ContractError("external TCB post role closure differs")
        post_digest = receipt_sha256(canonical_json_bytes(post))
        if record["post_sha256"] != post_digest:
            raise D0R1ContractError("external TCB post digest differs")
    unchanged = post is not None and pre == post
    if type(record["unchanged"]) is not bool or record["unchanged"] is not unchanged:
        raise D0R1ContractError("external TCB continuity flag differs")
    if record["g1l_external_tcb_sha256"] != G1L_EXTERNAL_TCB_SHA256:
        raise D0R1ContractError("qualified G1-L external TCB hash differs")
    version = pre[list(EXTERNAL_TCB_ROLES).index("version_probe")]
    if controls is not None and (
        version["mode_octal"] != controls["version_probe"]["mode_octal"]
        or version["sha256"] != controls["version_probe"]["sha256"]
        or version["size_bytes"] != controls["version_probe"]["size_bytes"]
    ):
        raise D0R1ContractError("external TCB/control version probe differs")
    return unchanged


# Strict v1 worker, partial-evidence, and terminal-outcome closure.
WORKER_RECORDED_ENVIRONMENT: Final = {
    "CEREBRAS_INSTALL_PATH": str(SDK_DIRECTORY),
    "CPATH": None,
    "CSL_SDK_PATH": None,
    "LD_LIBRARY_PATH": None,
    "LIBRARY_PATH": None,
    "PATH": f"{SDK_DIRECTORY}:/usr/bin:/bin",
    "PYTHONPATH": str(REPOSITORY_ROOT),
    "VIRTUAL_ENV": None,
}


def _compiler_identity(value: object, context: str) -> dict[str, object]:
    record = _obj(value, context)
    _keys(
        record,
        {
            "available",
            "device",
            "error",
            "inode",
            "mtime_ns",
            "sha256",
            "size_bytes",
        },
        context,
    )
    if record["available"] is not True or record["error"] is not None:
        raise D0R1ContractError(f"{context} is unavailable")
    for name in ("device", "inode", "mtime_ns"):
        _integer(record[name], f"{context}.{name}", minimum=0)
    _sha(record["sha256"], f"{context}.sha256")
    _integer(record["size_bytes"], f"{context}.size_bytes", minimum=1)
    return record


def _validate_worker_host(value: object) -> None:
    host = _obj(value, "worker host")
    _keys(
        host,
        {
            "compiler_child_environment",
            "endpoint_environment",
            "environment",
            "hostname",
            "platform",
            "python",
            "python_import_path",
        },
        "worker host",
    )
    child = _obj(
        host["compiler_child_environment"],
        "worker compiler child environment",
    )
    _keys(
        child,
        {"removed_endpoint_keys"},
        "worker compiler child environment",
    )
    if child["removed_endpoint_keys"] != ["CMADDR", "CS_IP_ADDR"]:
        raise D0R1ContractError("worker endpoint-removal ledger differs")
    endpoint = _obj(host["endpoint_environment"], "worker endpoints")
    _keys(endpoint, {"CMADDR", "CS_IP_ADDR"}, "worker endpoints")
    for name in ("CMADDR", "CS_IP_ADDR"):
        item = _obj(endpoint[name], f"worker endpoint {name}")
        _keys(item, {"present", "value_sha256"}, f"worker endpoint {name}")
        if item != {"present": False, "value_sha256": None}:
            raise D0R1ContractError(f"worker endpoint {name} was present")
    if host["environment"] != WORKER_RECORDED_ENVIRONMENT:
        raise D0R1ContractError("worker selected environment differs")
    for name in ("hostname", "platform", "python"):
        _text(host[name], f"worker host {name}")
    paths = _arr(host["python_import_path"], "worker Python import path")
    if any(type(item) is not str for item in paths):
        raise D0R1ContractError("worker Python import path differs")


def _raw_receipt_evidence(
    value: object,
) -> tuple[dict[str, object], dict[str, object] | None]:
    evidence = _obj(value, "worker raw receipt evidence")
    _keys(
        evidence,
        {
            "canonical",
            "mode_octal",
            "path",
            "payload_b64",
            "record",
            "sha256",
            "size_bytes",
        },
        "worker raw receipt evidence",
    )
    if type(evidence["canonical"]) is not bool:
        raise D0R1ContractError("worker raw canonical flag differs")
    byte_identity, payload = _decode_bytes_evidence(
        {
            name: evidence[name]
            for name in (
                "mode_octal",
                "path",
                "payload_b64",
                "sha256",
                "size_bytes",
            )
        },
        "worker raw receipt evidence",
        expected_path=RAW_RECEIPT_NAME,
    )
    if evidence["mode_octal"] != "0600":
        raise D0R1ContractError("worker raw receipt mode differs")
    if evidence["canonical"] is True:
        parsed = _obj(evidence["record"], "worker raw receipt record")
        if payload != canonical_json_bytes(parsed) + b"\n":
            raise D0R1ContractError("worker raw receipt canonical binding differs")
        return {**byte_identity, "canonical": True}, parsed
    if evidence["record"] is not None:
        raise D0R1ContractError("noncanonical worker receipt retained a parsed record")
    try:
        parsed_value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        D0R1ContractError,
        RecursionError,
        ValueError,
    ):
        parsed_value = None
    if (
        type(parsed_value) is dict
        and payload == canonical_json_bytes(parsed_value) + b"\n"
    ):
        raise D0R1ContractError("canonical worker receipt was marked noncanonical")
    return {**byte_identity, "canonical": False}, None


def _output_snapshot(
    output: dict[str, object],
    *,
    tree: dict[str, object],
    outcome: str,
) -> None:
    tree_files = tree["files"]
    tree_directories = tree["directories"]
    assert isinstance(tree_files, list)
    assert isinstance(tree_directories, list)
    output_root = [
        item for item in tree_directories if item["path"] == "source-package/out"
    ]
    output_descendants = [
        item
        for item in tree_directories
        if str(item["path"]).startswith("source-package/out/")
    ]
    output_tree_files = [
        item
        for item in tree_files
        if str(item["path"]).startswith("source-package/out/")
    ]
    if len(output_root) > 1 or (
        not output_root and (output_descendants or output_tree_files)
    ):
        raise D0R1ContractError("worker output directory shape differs")
    observed = [
        {
            "path": str(item["path"])[len("source-package/out/") :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in output_tree_files
    ]
    if output["files"] != observed:
        raise D0R1ContractError("worker output file projection differs")
    if not output_root:
        if output != {
            "exists": False,
            "files": [],
            "integrity_error": "compiled output directory is absent",
            "relative_root": "source-package/out",
            "total_bytes": 0,
            "tree_sha256": None,
            "valid": False,
        }:
            raise D0R1ContractError("absent worker output claim differs")
        return
    output_files = _identity_records(
        output["files"],
        "worker output files",
        with_mode=False,
    )
    if (
        output["exists"] is not True
        or output["valid"] is not True
        or output["integrity_error"] is not None
        or output["relative_root"] != "source-package/out"
        or output["total_bytes"]
        != sum(int(item["size_bytes"]) for item in output_files)
        or output["tree_sha256"] != receipt_sha256(canonical_json_bytes(output_files))
    ):
        raise D0R1ContractError("worker output snapshot differs")
    if outcome == WORKER_SUCCESS_OUTCOME and not output_files:
        raise D0R1ContractError("successful worker output is empty")


def _validate_raw_worker(
    raw: dict[str, object],
    *,
    tree: dict[str, object] | None,
    probe: dict[str, object],
    compile_process: dict[str, object],
    controls: dict[str, dict[str, object]] | None = None,
) -> str:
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
        "worker receipt",
    )
    outcome = _text(raw["outcome"], "worker outcome")
    if (
        outcome not in WORKER_OUTCOMES
        or raw["receipt_schema"] != WORKER_RECEIPT_SCHEMA
        or raw["receipt_version"] != WORKER_RECEIPT_VERSION
        or raw["trust"] != WORKER_TRUST
    ):
        raise D0R1ContractError("worker root binding differs")
    source = _obj(raw["source"], "worker source")
    _keys(
        source,
        {
            "closure_sha256",
            "device_program_sha256",
            "files",
            "image_sha256",
            "package_bytes",
            "package_manifest_sha256",
            "package_tree_sha256",
        },
        "worker source",
    )
    source_files = _identity_records(
        source["files"],
        "worker source files",
        with_mode=False,
    )
    if source["closure_sha256"] != receipt_sha256(canonical_json_bytes(source_files)):
        raise D0R1ContractError("worker source closure differs")
    for name in (
        "device_program_sha256",
        "image_sha256",
        "package_manifest_sha256",
        "package_tree_sha256",
    ):
        _sha(source[name], f"worker source {name}")
    _integer(source["package_bytes"], "worker package bytes", minimum=1)

    integrity = _obj(raw["integrity"], "worker integrity")
    _keys(
        integrity,
        {
            "compiler_unchanged",
            "compiler_version_probe_unchanged",
            "package_integrity_error",
            "package_tree_sha256_after",
            "source_closure_sha256_after",
            "source_package_unchanged",
            "source_unchanged",
        },
        "worker integrity",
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
        raise D0R1ContractError("worker integrity differs")

    compiler = _obj(raw["compiler"], "worker compiler")
    _keys(
        compiler,
        {"compile_launcher", "version_probe"},
        "worker compiler",
    )
    launcher = _obj(
        compiler["compile_launcher"],
        "worker compile launcher",
    )
    _keys(
        launcher,
        {
            "identity_after_compile",
            "identity_after_probe",
            "identity_before",
            "requested_path",
            "resolved_path",
        },
        "worker compile launcher",
    )
    launcher_ids = [
        _compiler_identity(
            launcher[name],
            f"worker compile launcher {name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    ]
    if (
        launcher_ids[0] != launcher_ids[1]
        or launcher_ids[0] != launcher_ids[2]
        or launcher["requested_path"] != str(CSLC_PATH)
        or launcher["resolved_path"] != str(CSLC_PATH)
    ):
        raise D0R1ContractError("worker compile launcher identity differs")
    version = _obj(compiler["version_probe"], "worker version probe")
    _keys(
        version,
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
        "worker version probe",
    )
    version_ids = [
        _compiler_identity(version[name], f"worker version probe {name}")
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    ]
    expected_probe = str(REPOSITORY_ROOT / VERSION_PROBE_PATH)
    if (
        version_ids[0] != version_ids[1]
        or version_ids[0] != version_ids[2]
        or version["host_launcher_argv"] != VERSION_PROBE_ARGV
        or version["internal_target_path"] != CSLC_DRIVER_INTERNAL_PATH
        or version["target_argv"] != [CSLC_DRIVER_INTERNAL_PATH, "--version"]
        or version["requested_path"] != expected_probe
        or version["resolved_path"] != expected_probe
        or version["process"] != process_projection(probe)
        or (
            launcher_ids[0]["device"],
            launcher_ids[0]["inode"],
        )
        == (
            version_ids[0]["device"],
            version_ids[0]["inode"],
        )
    ):
        raise D0R1ContractError("worker version-probe identity differs")

    invocation = _obj(raw["invocation"], "worker invocation")
    _keys(
        invocation,
        {"argv", "limits", "process", "shell", "working_directory"},
        "worker invocation",
    )
    if (
        invocation["argv"] != COMPILE_ARGV
        or invocation["process"] != process_projection(compile_process)
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
        or invocation["limits"]
        != {
            "max_stream_bytes_per_stream": 4 * 1024 * 1024,
            "max_tree_bytes": MAX_TREE_BYTES,
            "max_tree_entries": MAX_TREE_ENTRIES,
            "timeout_seconds": 60,
        }
    ):
        raise D0R1ContractError("worker invocation differs")
    _validate_worker_host(raw["host"])
    wrapper = _obj(raw["wrapper"], "worker wrapper")
    _keys(wrapper, {"path", "sha256", "size_bytes"}, "worker wrapper")
    if wrapper["path"] != CONTROL_PATHS["worker"]:
        raise D0R1ContractError("worker wrapper path differs")
    _sha(wrapper["sha256"], "worker wrapper sha256")
    _integer(wrapper["size_bytes"], "worker wrapper size", minimum=1)
    if controls is not None and wrapper != {
        "path": controls["worker"]["path"],
        "sha256": controls["worker"]["sha256"],
        "size_bytes": controls["worker"]["size_bytes"],
    }:
        raise D0R1ContractError("worker wrapper/control binding differs")

    output = _obj(raw["compiled_output"], "worker output")
    _keys(
        output,
        {
            "exists",
            "files",
            "integrity_error",
            "relative_root",
            "total_bytes",
            "tree_sha256",
            "valid",
        },
        "worker output",
    )
    if tree is not None:
        tree_files = tree["files"]
        assert isinstance(tree_files, list)
        package_records = [
            {
                "path": str(item["path"])[len("source-package/") :],
                "sha256": item["sha256"],
                "size_bytes": item["size_bytes"],
            }
            for item in tree_files
            if str(item["path"]).startswith("source-package/")
            and not str(item["path"]).startswith("source-package/out/")
        ]
        if source["package_tree_sha256"] != receipt_sha256(
            canonical_json_bytes(package_records)
        ) or source["package_bytes"] != sum(
            int(item["size_bytes"]) for item in package_records
        ):
            raise D0R1ContractError("worker package tree binding differs")
        manifests = [
            item for item in package_records if item["path"] == "manifest.json"
        ]
        if (
            len(manifests) != 1
            or source["package_manifest_sha256"] != manifests[0]["sha256"]
        ):
            raise D0R1ContractError("worker package manifest differs")
        _output_snapshot(output, tree=tree, outcome=outcome)
    else:
        if (
            type(output["exists"]) is not bool
            or type(output["valid"]) is not bool
            or output["relative_root"] != "source-package/out"
            or type(output["files"]) is not list
            or type(output["total_bytes"]) is not int
            or output["total_bytes"] < 0
        ):
            raise D0R1ContractError("worker output schema differs")
        if output["tree_sha256"] is not None:
            _sha(output["tree_sha256"], "worker output tree hash")
        if output["integrity_error"] is not None:
            _text(output["integrity_error"], "worker output integrity error")
    return outcome


def _tree_observations(
    value: object,
) -> list[dict[str, object]]:
    rows = _arr(value, "worker tree observations")
    observed: list[dict[str, object]] = []
    for index, item in enumerate(rows):
        row = _obj(item, f"worker tree observations[{index}]")
        _keys(
            row,
            {"phase", "tree"},
            f"worker tree observations[{index}]",
        )
        phase = _text(
            row["phase"],
            f"worker tree observations[{index}].phase",
        )
        if phase not in {"pre-import-1", "pre-import-2", "post-import"}:
            raise D0R1ContractError("worker tree phase differs")
        observed.append(
            {
                "phase": phase,
                "tree": None if row["tree"] is None else _tree(row["tree"]),
            }
        )
    return observed


def _validate_worker(
    value: object,
    *,
    processes: object,
    environment_sha256: str | None,
    controls: dict[str, dict[str, object]] | None,
) -> dict[str, object]:
    worker = _obj(value, "worker evidence")
    _keys(
        worker,
        {
            "importer",
            "raw_receipt",
            "stage",
            "tree",
            "tree_observations",
        },
        "worker evidence",
    )
    stage = _text(worker["stage"], "worker evidence stage")
    if stage not in WORKER_STAGES:
        raise D0R1ContractError("worker evidence stage differs")
    observations = _tree_observations(worker["tree_observations"])
    accepted_tree = None if worker["tree"] is None else _tree(worker["tree"])
    raw_identity: dict[str, object] | None = None
    raw: dict[str, object] | None = None
    if worker["raw_receipt"] is not None:
        raw_identity, raw = _raw_receipt_evidence(worker["raw_receipt"])
    importer_identity: dict[str, object] | None = None
    importer: dict[str, object] | None = None
    if worker["importer"] is not None:
        importer_identity, importer = _decode_json_evidence(
            worker["importer"],
            "worker importer",
            expected_path=OBSERVATION_NAME,
        )

    if stage == "not-started":
        if (
            raw_identity is not None
            or accepted_tree is not None
            or observations
            or importer is not None
            or processes is not None
        ):
            raise D0R1ContractError("not-started worker evidence differs")
        return {
            "importer_invocations": 0,
            "importer_record_retained": False,
            "stage": stage,
            "worker_outcome": None,
        }
    if stage == "worker-exception":
        if (
            accepted_tree is not None
            or observations
            or importer is not None
            or processes is not None
        ):
            raise D0R1ContractError("worker-exception evidence differs")
        return {
            "importer_invocations": 0,
            "importer_record_retained": False,
            "stage": stage,
            "worker_outcome": None,
        }
    if stage == "worker-receipt-invalid":
        if (
            raw_identity is None
            or accepted_tree is not None
            or observations
            or importer is not None
            or processes is not None
        ):
            raise D0R1ContractError("worker-receipt-invalid evidence differs")
        return {
            "importer_invocations": 0,
            "importer_record_retained": False,
            "stage": stage,
            "worker_outcome": None,
        }
    if (
        raw_identity is None
        or raw is None
        or raw_identity["canonical"] is not True
        or processes is None
        or environment_sha256 is None
    ):
        raise D0R1ContractError(
            "post-schema worker evidence lacks canonical prerequisites"
        )
    raw_outcome = _text(raw.get("outcome"), "worker outcome")
    probe, compile_process = _validate_processes(
        processes,
        worker_outcome=raw_outcome,
        environment_sha256=environment_sha256,
    )
    phases = [str(item["phase"]) for item in observations]
    if stage in {
        "pre-import-tree-observation-failed",
        "pre-import-tree-race",
    }:
        if phases != ["pre-import-1", "pre-import-2"]:
            raise D0R1ContractError("pre-import terminal phase union differs")
        first = observations[0]["tree"]
        second = observations[1]["tree"]
        if accepted_tree is not None or importer is not None:
            raise D0R1ContractError("pre-import terminal retained evidence differs")
        if stage == "pre-import-tree-observation-failed":
            if first is not None and second is not None:
                raise D0R1ContractError("pre-import observation failure has two trees")
        elif first is None or second is None or first == second:
            raise D0R1ContractError("pre-import tree race evidence differs")
        _validate_raw_worker(
            raw,
            tree=None,
            probe=probe,
            compile_process=compile_process,
            controls=controls,
        )
        return {
            "importer_invocations": 0,
            "importer_record_retained": False,
            "stage": stage,
            "worker_outcome": raw_outcome,
        }
    if phases[:2] != ["pre-import-1", "pre-import-2"]:
        raise D0R1ContractError("accepted pre-import phase union differs")
    if (
        len(observations) < 2
        or observations[0]["tree"] is None
        or observations[0]["tree"] != observations[1]["tree"]
        or accepted_tree != observations[0]["tree"]
    ):
        raise D0R1ContractError("accepted pre-import tree differs")
    validated_outcome = _validate_raw_worker(
        raw,
        tree=accepted_tree,
        probe=probe,
        compile_process=compile_process,
        controls=controls,
    )
    if validated_outcome != raw_outcome:
        raise D0R1ContractError("worker outcome validation differs")
    if stage in {"importer-failed", "importer-record-write-failed"}:
        if len(observations) != 2 or importer is not None:
            raise D0R1ContractError("importer failure evidence differs")
        return {
            "importer_invocations": 1,
            "importer_record_retained": False,
            "stage": stage,
            "worker_outcome": raw_outcome,
        }
    if importer is None or importer_identity is None:
        raise D0R1ContractError("post-import evidence lacks importer")
    _validate_observation(
        importer,
        outcome=raw_outcome,
        tree=accepted_tree,
        raw_identity=raw_identity,
    )
    if phases != ["pre-import-1", "pre-import-2", "post-import"]:
        raise D0R1ContractError("post-import phase union differs")
    post_tree = observations[2]["tree"]
    if stage == "post-import-tree-observation-failed":
        if post_tree is not None:
            raise D0R1ContractError("post-import observation failure retained a tree")
    elif stage == "post-import-tree-race":
        if post_tree is None or post_tree == accepted_tree:
            raise D0R1ContractError("post-import tree race did not race")
    elif stage in {"complete-success", "complete-compiler-failure"}:
        if post_tree != accepted_tree:
            raise D0R1ContractError("complete worker tree is unstable")
        expected_outcome = (
            WORKER_SUCCESS_OUTCOME
            if stage == "complete-success"
            else WORKER_FAILURE_OUTCOME
        )
        if raw_outcome != expected_outcome:
            raise D0R1ContractError("complete worker stage/outcome binding differs")
    else:
        raise D0R1ContractError("worker stage fell outside closed union")
    return {
        "importer_invocations": 1,
        "importer_record_retained": True,
        "stage": stage,
        "worker_outcome": raw_outcome,
    }


def _validate_outcome(
    value: object,
    *,
    errors: list[dict[str, str]],
    worker: dict[str, object],
) -> str:
    outcome = _obj(value, "outcome")
    _keys(
        outcome,
        {
            "advances_to_f0",
            "compiler_facts_imported",
            "compiler_observation_recorded",
            "importer_invocations",
            "importer_record_retained",
            "next_gate",
            "output_eligible_for_f0",
            "reason_codes",
            "status",
            "worker_outcome",
        },
        "outcome",
    )
    status = _text(outcome["status"], "outcome status")
    reasons_raw = _arr(outcome["reason_codes"], "outcome reason codes")
    reasons: list[str] = []
    for index, item in enumerate(reasons_raw):
        reason = _text(item, f"outcome reason_codes[{index}]")
        if len(reason) > 128 or re.fullmatch(r"[a-z0-9][a-z0-9-]*", reason) is None:
            raise D0R1ContractError("outcome reason code differs")
        reasons.append(reason)
    if len(reasons) != len(set(reasons)):
        raise D0R1ContractError("outcome reason codes are duplicated")
    if reasons != [item["code"] for item in errors]:
        raise D0R1ContractError("outcome reasons do not bind errors")
    if (
        outcome["next_gate"] != NEXT_GATE
        or outcome["worker_outcome"] != worker["worker_outcome"]
        or outcome["importer_invocations"] != worker["importer_invocations"]
        or outcome["importer_record_retained"] != worker["importer_record_retained"]
    ):
        raise D0R1ContractError("outcome worker cross-binding differs")
    if status == PASS_STATUS:
        expected = {
            "advances_to_f0": True,
            "compiler_facts_imported": True,
            "compiler_observation_recorded": True,
            "output_eligible_for_f0": True,
            "reason_codes": [],
        }
        if (
            errors
            or worker["stage"] != "complete-success"
            or worker["worker_outcome"] != WORKER_SUCCESS_OUTCOME
        ):
            raise D0R1ContractError("passing outcome stage differs")
    elif status == RETAINED_FAILURE_STATUS:
        expected = {
            "advances_to_f0": False,
            "compiler_facts_imported": False,
            "compiler_observation_recorded": False,
            "output_eligible_for_f0": False,
            "reason_codes": ["compiler-returned-positive-exit"],
        }
        if (
            worker["stage"] != "complete-compiler-failure"
            or worker["worker_outcome"] != WORKER_FAILURE_OUTCOME
            or errors
            != [
                {
                    "code": "compiler-returned-positive-exit",
                    "message": ("target compiler returned a retained positive exit"),
                    "stage": "complete-compiler-failure",
                }
            ]
        ):
            raise D0R1ContractError("retained compiler failure stage differs")
    elif status == COLLECTION_FAILURE_STATUS:
        expected = {
            "advances_to_f0": False,
            "compiler_facts_imported": False,
            "compiler_observation_recorded": False,
            "output_eligible_for_f0": False,
        }
        if len(errors) != 1:
            raise D0R1ContractError("collection failure error differs")
        stage = str(worker["stage"])
        stage_bound = {
            "worker-exception",
            "worker-receipt-invalid",
            "pre-import-tree-observation-failed",
            "pre-import-tree-race",
            "importer-failed",
            "importer-record-write-failed",
            "post-import-tree-observation-failed",
            "post-import-tree-race",
        }
        if stage in stage_bound and (
            errors[0]["code"] != stage or errors[0]["stage"] != stage
        ):
            raise D0R1ContractError("worker failure stage/error differs")
    else:
        raise D0R1ContractError("outcome status differs")
    for name, expected_value in expected.items():
        if outcome[name] != expected_value:
            raise D0R1ContractError(f"outcome {name} differs")
    return status


def _launcher_directory_identity(
    value: object,
    *,
    context: str,
    expected_path: PurePosixPath,
    with_inventory: bool,
    qualified_pre: bool,
) -> dict[str, object]:
    row = _obj(value, context)
    fields = {
        "ctime_ns",
        "device",
        "gid",
        "inode",
        "mode_octal",
        "mtime_ns",
        "nlink",
        "path",
        "resolved_path",
        "size_bytes",
        "uid",
    }
    if with_inventory:
        fields.update({"empty", "inventory"})
    _keys(row, fields, context)
    for name in (
        "ctime_ns",
        "device",
        "gid",
        "inode",
        "mtime_ns",
        "nlink",
        "size_bytes",
        "uid",
    ):
        minimum = 1 if name in {"device", "inode", "nlink"} else 0
        _integer(row[name], f"{context}.{name}", minimum=minimum)
    mode = _mode(row["mode_octal"], f"{context}.mode_octal")
    expected = str(expected_path)
    if row["path"] != expected or row["resolved_path"] != expected:
        raise D0R1ContractError(f"{context} residency differs")
    if qualified_pre and (
        mode not in {"0700", "0755"} or row["uid"] != EXPECTED_HOST["uid"]
    ):
        raise D0R1ContractError(f"{context} preflight identity differs")
    if with_inventory:
        inventory = _tree(row["inventory"])
        if type(row["empty"]) is not bool or row["empty"] is not (
            inventory["entry_count"] == 0
        ):
            raise D0R1ContractError(f"{context} emptiness differs")
        if inventory["root_mode_octal"] != mode:
            raise D0R1ContractError(f"{context} inventory mode differs")
    return row


def _launcher_sif_selection(
    value: object,
    *,
    context: str,
    qualified_pre: bool,
) -> dict[str, object]:
    record = _obj(value, context)
    _keys(
        record,
        {"directory", "glob_pattern", "matches", "selected_path"},
        context,
    )
    directory = _launcher_directory_identity(
        record["directory"],
        context=f"{context}.directory",
        expected_path=SDK_DIRECTORY,
        with_inventory=False,
        qualified_pre=qualified_pre,
    )
    glob_pattern = _text(record["glob_pattern"], f"{context}.glob_pattern")
    if glob_pattern != str(SDK_DIRECTORY / "*.sif"):
        raise D0R1ContractError("SDK SIF glob pattern differs")
    if qualified_pre and directory["mode_octal"] != "0755":
        raise D0R1ContractError("SDK directory preflight mode differs")
    matches_raw = _arr(record["matches"], f"{context}.matches")
    matches = [
        _absolute(item, f"{context}.matches[{index}]")
        for index, item in enumerate(matches_raw)
    ]
    if matches != sorted(set(matches)) or len(matches) > 32:
        raise D0R1ContractError(f"{context} match closure differs")
    selected = (
        None
        if record["selected_path"] is None
        else _absolute(record["selected_path"], f"{context}.selected_path")
    )
    if selected is not None and selected not in matches:
        raise D0R1ContractError(f"{context} selected path differs")
    if qualified_pre and (
        matches != [str(SDK_SIF_PATH)] or selected != str(SDK_SIF_PATH)
    ):
        raise D0R1ContractError("SDK SIF preflight selection differs")
    return record


def _launcher_snapshot(
    value: object,
    *,
    context: str,
    qualified_pre: bool,
) -> dict[str, object]:
    snapshot = _obj(value, context)
    _keys(snapshot, {"sdk_sif_selection", "tmpdir"}, context)
    tmpdir = _launcher_directory_identity(
        snapshot["tmpdir"],
        context=f"{context}.tmpdir",
        expected_path=CAMPAIGN_ROOT / "tmp",
        with_inventory=True,
        qualified_pre=qualified_pre,
    )
    if qualified_pre and (
        tmpdir["mode_octal"] != "0700" or tmpdir["empty"] is not True
    ):
        raise D0R1ContractError("TMPDIR preflight custody differs")
    _launcher_sif_selection(
        snapshot["sdk_sif_selection"],
        context=f"{context}.sdk_sif_selection",
        qualified_pre=qualified_pre,
    )
    return snapshot


def _validate_launcher_custody(value: object) -> bool:
    record = _obj(value, "launcher custody")
    _keys(
        record,
        {"custody_requirements_satisfied", "post", "pre"},
        "launcher custody",
    )
    pre = _launcher_snapshot(
        record["pre"],
        context="launcher custody.pre",
        qualified_pre=True,
    )
    post = (
        None
        if record["post"] is None
        else _launcher_snapshot(
            record["post"],
            context="launcher custody.post",
            qualified_pre=False,
        )
    )
    requirements = False
    if post is not None:
        stable_tmpdir_fields = {
            "device",
            "inode",
            "mode_octal",
            "path",
            "resolved_path",
            "uid",
        }
        pre_tmpdir = _obj(pre["tmpdir"], "launcher custody.pre.tmpdir")
        post_tmpdir = _obj(post["tmpdir"], "launcher custody.post.tmpdir")
        requirements = {name: pre_tmpdir[name] for name in stable_tmpdir_fields} == {
            name: post_tmpdir[name] for name in stable_tmpdir_fields
        } and pre["sdk_sif_selection"] == post["sdk_sif_selection"]
    if (
        type(record["custody_requirements_satisfied"]) is not bool
        or record["custody_requirements_satisfied"] is not requirements
    ):
        raise D0R1ContractError("launcher custody result differs")
    return requirements


def _validate_network_snapshot(value: object, context: str) -> None:
    paths = {
        "ipv4_route": "/proc/net/route",
        "ipv6_route": "/proc/net/ipv6_route",
        "net_dev": "/proc/net/dev",
        "resolv_conf": "/etc/resolv.conf",
    }
    snapshot = _obj(value, context)
    _keys(snapshot, set(paths), context)
    for name, path in paths.items():
        identity = _obj(snapshot[name], f"{context}.{name}")
        _keys(
            identity,
            {"path", "resolved_path", "sha256", "size_bytes"},
            f"{context}.{name}",
        )
        if identity["path"] != path:
            raise D0R1ContractError(f"network {name} path differs")
        _absolute(identity["resolved_path"], f"{context}.{name}.resolved")
        _sha(identity["sha256"], f"{context}.{name}.sha256")
        _integer(
            identity["size_bytes"],
            f"{context}.{name}.size",
            maximum=1_048_576,
        )


def _validate_network(value: object) -> bool:
    network = _obj(value, "network")
    _keys(
        network,
        {
            "endpoint_environment_aliases",
            "endpoint_environment_variables",
            "network_activity_attribution",
            "network_isolation_enforced",
            "network_nonuse_claim",
            "post",
            "pre",
        },
        "network",
    )
    if (
        network["endpoint_environment_aliases"] != []
        or network["endpoint_environment_variables"] != []
        or network["network_activity_attribution"] != "not-established"
        or network["network_isolation_enforced"] is not False
        or network["network_nonuse_claim"] is not False
    ):
        raise D0R1ContractError("network observation boundary differs")
    _validate_network_snapshot(network["pre"], "network.pre")
    if network["post"] is not None:
        _validate_network_snapshot(network["post"], "network.post")
    return network["post"] is not None


def validate_receipt(value: dict[str, object]) -> None:
    """Validate the exact pass/failure and partial-evidence D0R1 closure."""

    receipt = _obj(value, "receipt")
    _keys(
        receipt,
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
            "gates",
            "host",
            "launcher_custody",
            "network",
            "outcome",
            "processes",
            "schema",
            "source",
            "verification",
            "version",
            "worker_evidence",
        },
        "receipt",
    )
    if (
        receipt["schema"] != RECEIPT_SCHEMA
        or receipt["version"] != RECEIPT_VERSION
        or receipt["authority"] != AUTHORITY
    ):
        raise D0R1ContractError("receipt root identity differs")
    _validate_attempt(receipt["attempt"])
    errors_raw = _arr(receipt["errors"], "errors")
    if len(errors_raw) > 1:
        raise D0R1ContractError("receipt retained multiple terminal errors")
    errors: list[dict[str, str]] = []
    for index, item in enumerate(errors_raw):
        error = _obj(item, f"errors[{index}]")
        _keys(error, {"code", "message", "stage"}, f"errors[{index}]")
        code = _text(error["code"], f"errors[{index}].code")
        message = _text(error["message"], f"errors[{index}].message")
        stage = _text(error["stage"], f"errors[{index}].stage")
        if code == "unexpected-collector-error" and (
            stage != "collector"
            or re.fullmatch(
                r"unexpected collector exception type: "
                r"[A-Za-z_][A-Za-z0-9_]{0,127}",
                message,
            )
            is None
        ):
            raise D0R1ContractError("unexpected collector error leaked text")
        if code == "collector-interrupted" and (
            stage != "collector" or message != "collector was interrupted"
        ):
            raise D0R1ContractError("collector interruption error differs")
        if code == "exclusive-lock-release-failed" and (
            stage != "lock-release"
            or message != "shared observation-window lock release failed"
        ):
            raise D0R1ContractError("lock release terminal error differs")
        if code in BOUNDED_FAILURE_ERROR_POLICIES:
            expected_stage, prefix = BOUNDED_FAILURE_ERROR_POLICIES[code]
            if (
                stage != expected_stage
                or re.fullmatch(
                    re.escape(prefix) + r"[A-Za-z_][A-Za-z0-9_]{0,127}",
                    message,
                )
                is None
            ):
                raise D0R1ContractError("bounded failure error evidence differs")
        if (
            len(code) > 128
            or len(stage) > 128
            or re.fullmatch(r"[a-z0-9][a-z0-9-]*", code) is None
            or re.fullmatch(r"[a-z0-9][a-z0-9-]*", stage) is None
            or len(message) > 512
            or any(ord(character) < 32 or ord(character) > 126 for character in message)
        ):
            raise D0R1ContractError("terminal error text differs")
        errors.append({"code": code, "message": message, "stage": stage})

    source: dict[str, object] | None = None
    if receipt["source"] is not None:
        source = _validate_source(receipt["source"])
        fields = source["_source_tag_fields"]
        assert isinstance(fields, dict)
        if fields["source-manifest-sha256"] != source["manifest"]["sha256"]:
            raise D0R1ContractError("source tag and manifest hash differ")
    contract_record: dict[str, object] | None = None
    if receipt["contract"] is not None:
        contract_record = _validate_contract(
            receipt["contract"],
            source=source,
        )
    controls: dict[str, dict[str, object]] | None = None
    controls_unchanged = False
    if receipt["controls"] is not None:
        controls, controls_unchanged = _validate_controls(receipt["controls"])
    environment_sha256: str | None = None
    if receipt["environment"] is not None:
        environment_sha256 = _validate_environment(receipt["environment"])
    if receipt["gates"] is not None:
        if source is None:
            raise D0R1ContractError("gates lack source custody")
        gates = _obj(receipt["gates"], "gates")
        _keys(
            gates,
            {"generic_compatibility", "source"},
            "gates",
        )
        source_gate = _validate_source_gate(gates["source"], source=source)
        _validate_generic_gate(
            gates["generic_compatibility"],
            source=source,
        )
        if (
            contract_record is not None
            and source_gate["contract_sha256"] != contract_record["sha256"]
        ):
            raise D0R1ContractError("source gate and contract hash differ")
    exclusivity_qualified = False
    if receipt["exclusivity"] is not None:
        exclusivity_qualified = _validate_exclusivity(receipt["exclusivity"])
    if receipt["g1l_evidence"] is not None:
        _validate_g1l(receipt["g1l_evidence"])
    if receipt["host"] is not None and receipt["host"] != EXPECTED_HOST:
        raise D0R1ContractError("same-host G1-L continuity differs")
    launcher_custody_qualified = False
    if receipt["launcher_custody"] is not None:
        launcher_custody_qualified = _validate_launcher_custody(
            receipt["launcher_custody"]
        )
    network_complete = False
    if receipt["network"] is not None:
        network_complete = _validate_network(receipt["network"])
    external_tcb_unchanged = False
    if receipt["external_tcb"] is not None:
        external_tcb_unchanged = _validate_external_tcb(
            receipt["external_tcb"],
            controls=controls,
        )

    worker = _validate_worker(
        receipt["worker_evidence"],
        processes=receipt["processes"],
        environment_sha256=environment_sha256,
        controls=controls,
    )
    preflight = (
        "contract",
        "controls",
        "environment",
        "exclusivity",
        "external_tcb",
        "g1l_evidence",
        "gates",
        "host",
        "launcher_custody",
        "network",
        "source",
    )
    if worker["stage"] != "not-started" and any(
        receipt[name] is None for name in preflight
    ):
        raise D0R1ContractError(
            "worker was reached without complete prerequisite evidence"
        )
    status = _validate_outcome(
        receipt["outcome"],
        errors=errors,
        worker=worker,
    )
    if status in {PASS_STATUS, RETAINED_FAILURE_STATUS} and not (
        controls_unchanged
        and exclusivity_qualified
        and external_tcb_unchanged
        and launcher_custody_qualified
        and network_complete
    ):
        raise D0R1ContractError(
            "normal terminal outcome lacks qualified postflight evidence"
        )

    verification = _obj(receipt["verification"], "verification")
    _keys(
        verification,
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
    if verification != {
        "attempt_claim_retained": True,
        "independent_verification_performed_in_receipt": False,
        "independent_verification_required": True,
        "receipt_path": str(CAMPAIGN_ROOT / RECEIPT_NAME),
        "receipt_sidecar_path": str(CAMPAIGN_ROOT / RECEIPT_SIDECAR_NAME),
        "rerun_forbidden": True,
        "terminal_receipt_retained": True,
    }:
        raise D0R1ContractError("verification boundary differs")


__all__ = [
    "APPTAINER_PATH",
    "ATTEMPT_CLAIM_NAME",
    "ATTEMPT_CLAIM_PAYLOAD",
    "AUTHORITY",
    "CAMPAIGN_ROOT",
    "COLLECTION_FAILURE_STATUS",
    "COMMIT_B_POLICY",
    "COMPILE_ARGV",
    "CSLC_PATH",
    "EVIDENCE_ROOT",
    "EXACT_A_TO_B_ADD_ONLY_ALLOWLIST",
    "EXPECTED_BRANCH",
    "EXPECTED_COMPATIBILITY_TAG",
    "EXPECTED_HEAD_TAGS",
    "EXPECTED_ORIGIN",
    "EXPECTED_QUALIFICATION_TAG",
    "EXPECTED_SOURCE_TAG",
    "EXPECTED_VERSION_STDOUT",
    "FROZEN_CONTRACT_PATH",
    "GENERIC_CLOSURE_SCHEMA",
    "GENERIC_EVIDENCE_PATHS",
    "GENERIC_RECEIPT_SCHEMA",
    "GENERIC_VERIFICATION_SCHEMA",
    "MAX_EMBEDDED_BYTES",
    "MAX_RECEIPT_BYTES",
    "MAX_TREE_BYTES",
    "MAX_TREE_ENTRIES",
    "NEXT_GATE",
    "NONAUTHORITY",
    "OBSERVATION_CLASS",
    "OBSERVATION_NAME",
    "OBSERVER_AUTHORITY",
    "OBSERVER_INVOCATION_PROFILE",
    "OBSERVER_SCHEMA",
    "OBSERVER_VERSION",
    "PASS_STATUS",
    "PROTOCOL_PATH",
    "RAW_RECEIPT_NAME",
    "RECEIPT_NAME",
    "RECEIPT_SCHEMA",
    "RECEIPT_SIDECAR_NAME",
    "RECEIPT_VERSION",
    "RETAINED_FAILURE_STATUS",
    "RUN_NAME",
    "SDK_DIRECTORY",
    "SDK_SIF_PATH",
    "SHARED_LOCK_PATH",
    "SOURCE_GATE_RECEIPT_SCHEMA",
    "SOURCE_GATE_VERIFICATION_SCHEMA",
    "SOURCE_MANIFEST_PATH",
    "VERIFICATION_SCHEMA",
    "VERSION_PROBE_ARGV",
    "VERSION_PROBE_PATH",
    "WORKER_FAILURE_OUTCOME",
    "WORKER_OUTCOMES",
    "WORKER_RECEIPT_SCHEMA",
    "WORKER_RECEIPT_VERSION",
    "WORKER_SUCCESS_OUTCOME",
    "WORKER_TRUST",
    "D0R1ContractError",
    "canonical_json_bytes",
    "load_receipt_bytes",
    "process_projection",
    "receipt_sha256",
    "validate_receipt",
]
