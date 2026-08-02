"""Run the prospective one-shot Experiment016 D0R1 compiler observation.

D0R1 invokes the frozen development compiler wrapper at most once.  Before
that call it authenticates the realized source commit, both annotated source
tags, the tagged source-gate receipt and live outer result, the four-file
generic compatibility closure, the qualified G1-L record, the fixed host and
toolchain, and a shared compiler/simulator exclusion lock.

Only the closed worker outcomes ``compile-succeeded-development-only`` and
``compile-failed`` with a positive compiler exit may reach the outcome-aware
v3 importer.  The importer is called exactly once for either canonical
outcome.  A successful compile alone may advance to F0; a compiler rejection
is retained but never advances.  This runner has no runtime, simulator,
network, or WSE launch path.

``attempt.claim`` is an irreversible O_EXCL tombstone.  Every safely
representable terminal path writes a canonical, exclusive receipt and
sidecar.  No terminal outcome permits a rerun or outcome selection.
"""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import importlib
import json
import os
import re
import signal
import stat
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Final

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

EXPECTED_REPOSITORY_ROOT: Final = Path("/home/ubuntu/wafer-qeq-d0r1-source-v1")
DEFAULT_EVIDENCE_ROOT: Final = Path("/home/ubuntu/wafer-qeq-evidence/exp016-d0r1")
SHARED_LOCK_PATH: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
)
EXPECTED_RUN_NAME: Final = "run-001"
EXPECTED_BRANCH: Final = "agent/private-d0r1-exp016-source-v1"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
EXPECTED_COMPATIBILITY_TAG: Final = "private-d0r1-exp016-compat-source-v1"
EXPECTED_SOURCE_TAG: Final = "private-d0r1-exp016-source-v1"
EXPECTED_QUALIFICATION_TAG: Final = "private-d0r1-exp016-qualified-v1"
EXPECTED_HEAD_TAGS: Final = [
    EXPECTED_QUALIFICATION_TAG,
    EXPECTED_SOURCE_TAG,
]

FROZEN_CONTRACT_RELATIVE: Final = (
    "provenance/d0r1/exp016-d0r1-compiler-observation-contract-v1.json"
)
SOURCE_MANIFEST_RELATIVE: Final = "provenance/d0r1/exp016-d0r1-source-manifest-v1.jsonl"
PROTOCOL_RELATIVE: Final = (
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
            FROZEN_CONTRACT_RELATIVE,
            SOURCE_MANIFEST_RELATIVE,
            *GENERIC_EVIDENCE_PATHS.values(),
        }
    )
)

SOURCE_GATE_RECEIPT_BASENAME: Final = "exp016-d0r1-source-v1.receipt.json"
SOURCE_GATE_OUTER_BASENAME: Final = "exp016-d0r1-source-v1.outer-result.json"
SOURCE_GATE_SIBLING_BASENAMES: Final = {
    "junit": "exp016-d0r1-source-v1.junit.xml",
    "stderr": "exp016-d0r1-source-v1.stderr.txt",
    "stdout": "exp016-d0r1-source-v1.stdout.txt",
}

TAGGER_IDENTITY: Final = "Ey\u00fcp Ba\u015faran <ebasaran21@ku.edu.tr>"
SOURCE_TAG_NARRATIVE: Final = "WaferQEq Experiment016 D0R1 source v1."
QUALIFICATION_TAG_NARRATIVE: Final = (
    "WaferQEq Experiment016 D0R1 source v1 tagged qualification."
)
SOURCE_TAG_FIELDS: Final = (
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
) + tuple(
    f"pretag-artifact-replica-{replica}-{field}"
    for replica in range(1, 4)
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

FIXED_CSLC_PATH: Final = Path("/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc")
FIXED_SIF_PATH: Final = Path(
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
FIXED_APPTAINER_PATH: Final = Path("/usr/bin/apptainer")
FIXED_HOST_ENV_PATH: Final = Path("/usr/bin/env")
FIXED_HOST_BASH_PATH: Final = Path("/usr/bin/bash")
FIXED_HOST_DIRNAME_PATH: Final = Path("/usr/bin/dirname")
FIXED_HOST_REALPATH_PATH: Final = Path("/usr/bin/realpath")
FIXED_HOST_TR_PATH: Final = Path("/usr/bin/tr")
FIXED_VERSION_PROBE_PATH: Final = REPOSITORY_ROOT / "tools/exp016_cslc_version_probe_v1"
FIXED_VERSION_PROBE_ARGUMENTS: Final = ("--version",)
CSLC_SHA256: Final = "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
CSLC_SIZE_BYTES: Final = 413
SIF_SHA256: Final = "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
SIF_SIZE_BYTES: Final = 3_456_897_024
APPTAINER_SHA256: Final = (
    "7f9fa6634edee89b860747c2344589769bf5412ccb7f6df578fadd10a8dab583"
)
APPTAINER_SIZE_BYTES: Final = 47_876_784
HOST_ENV_SHA256: Final = (
    "0aefff8f912fb75716c5d4de3b6acde93edbe8fa280fc8ee895c1226d3e373ef"
)
HOST_ENV_SIZE_BYTES: Final = 48_072
HOST_BASH_SHA256: Final = (
    "bc5945feb8bd26203ebfafea5ce1878bb2e32cb8fb50ab7ae395cfb1e1aaaef1"
)
HOST_BASH_SIZE_BYTES: Final = 1_446_024
HOST_DIRNAME_SHA256: Final = (
    "5ed2ac7b191a3457d47a1c718397b819b04754174176c7cdd3c92faadab08055"
)
HOST_DIRNAME_SIZE_BYTES: Final = 35_208
HOST_REALPATH_SHA256: Final = (
    "8f0b843ce0f8ce437dfe78672ffd064cb238551b2ebbf5b8559a7adaaf0e3ef0"
)
HOST_REALPATH_SIZE_BYTES: Final = 43_432
HOST_TR_SHA256: Final = (
    "ce32eb4705821ce89dbf770d1287959f58c452142350862637f09a8aed473213"
)
HOST_TR_SIZE_BYTES: Final = 47_624
VERSION_PROBE_SHA256: Final = (
    "2068a42b0e15c1365925d93360646aa55d192db9e24af437105c4c6bd0d99cdd"
)
VERSION_PROBE_SIZE_BYTES: Final = 456

G1L_RECEIPT_PATH: Final = Path(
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
WORKER_WORKSPACE_NAME: Final = "worker"
WORKER_RUN_NAME: Final = "compile"
RAW_WORKER_RECEIPT_NAME: Final = "development-compile-receipt.json"
OBSERVATION_NAME: Final = "exp016-d0r1-compiler-observation.json"
RECEIPT_NAME: Final = "exp016-d0r1-receipt.json"
SIDECAR_NAME: Final = "exp016-d0r1-receipt.sha256"
CLAIM_NAME: Final = "attempt.claim"
CLAIM_PAYLOAD: Final = b"waferqeq-exp016-d0r1-attempt-v1 run-001\n"

WORKER_TIMEOUT_SECONDS: Final = 60
WORKER_MAX_STREAM_BYTES: Final = 4 * 1024 * 1024
WORKER_MAX_TREE_ENTRIES: Final = 100_000
WORKER_MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
OBSERVER_MAX_FACT_FILE_BYTES: Final = 128 * 1024 * 1024
WORKER_MAX_RECEIPT_BYTES: Final = 16 * 1024 * 1024
MAX_JSON_EVIDENCE_BYTES: Final = 64 * 1024 * 1024
MAX_CONTRACT_BYTES: Final = 4 * 1024 * 1024
MAX_MANIFEST_BYTES: Final = 4 * 1024 * 1024
MAX_CONTROL_BYTES: Final = 128 * 1024 * 1024
MAX_SOURCE_GATE_EVIDENCE_BYTES: Final = 64 * 1024 * 1024
GIT_TIMEOUT_SECONDS: Final = 30
MAX_GIT_OUTPUT_BYTES: Final = 4 * 1024 * 1024
MAX_TAG_BYTES: Final = 32 * 1024

RUN_NAME_PATTERN: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
POSITIVE_DECIMAL: Final = re.compile(r"[1-9][0-9]*")
TAG_FIELD_LINE: Final = re.compile(r"([a-z0-9][a-z0-9-]*): ([^\r\n]+)")
TAGGER_LINE: Final = re.compile(
    r"tagger (.+ <[^<>\r\n]+>) ([1-9][0-9]*) ([+-][0-9]{4})"
)
ENDPOINT_KEYS: Final = ("CMADDR", "CS_IP_ADDR")
ENDPOINT_ALIAS_PREFIXES: Final = (
    "APPTAINERENV_",
    "SINGULARITYENV_",
)

RECEIPT_SCHEMA: Final = "waferqeq.experiment016.d0r1-compiler-observation-receipt.v1"
RECEIPT_VERSION: Final = 1
PASS_STATUS: Final = "compiler-observation-recorded"
RETAINED_FAILURE_STATUS: Final = "compiler-observation-retained-failure"
COLLECTION_FAILURE_STATUS: Final = "compiler-observation-collection-failed"
NEXT_GATE: Final = "F0 compiler-fact/output-schema freeze"
OBSERVATION_CLASS: Final = "prospective-target-compiler-observation"

WORKER_RECEIPT_SCHEMA: Final = "waferqeq.experiment016.development-compile-receipt"
WORKER_RECEIPT_VERSION: Final = 3
WORKER_SUCCESS_OUTCOME: Final = "compile-succeeded-development-only"
WORKER_FAILURE_OUTCOME: Final = "compile-failed"
WORKER_OUTCOMES: Final = (
    WORKER_SUCCESS_OUTCOME,
    WORKER_FAILURE_OUTCOME,
)
WORKER_TRUST: Final = {
    "classification": "development-only-compiler-untrusted",
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "simulator_launch_authorized": False,
    "wse_launch_authorized": False,
}
WORKER_RECEIPT_KEYS: Final = {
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
}
WORKER_COMPILE_ARGV: Final = [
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
WORKER_VERSION_PROBE_ARGV: Final = [
    "cslc-version-probe",
    "--version",
]
EXPECTED_VERSION_PROBE_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"
CSLC_DRIVER_INTERNAL_PATH: Final = (
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver"
)

OBSERVER_SCHEMA: Final = "waferqeq.experiment016.compile-observation.v3"
OBSERVER_VERSION: Final = 3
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


class D0R1CollectorError(RuntimeError):
    """A fail-closed D0R1 error with stable code and stage."""

    def __init__(self, code: str, stage: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.stage = stage
        self.message = message


class _CollectorSignal(KeyboardInterrupt):
    def __init__(self, signum: int) -> None:
        super().__init__(f"collector received signal {signum}")
        self.signum = signum


@dataclass(frozen=True, slots=True)
class D0R1Result:
    run_root: Path
    receipt_path: Path
    receipt_sha256: str
    status: str
    exit_status: int


@dataclass(frozen=True, slots=True)
class _WorkerCapture:
    raw: bytes
    raw_evidence: dict[str, object]
    receipt: dict[str, object]
    processes: dict[str, object]
    outcome: str


@dataclass(slots=True)
class _HeldLock:
    descriptor: int
    record: dict[str, object]
    release: Callable[[], None]


@dataclass(slots=True)
class _Hooks:
    create_attempt: Callable[[Path, str], tuple[Path, dict[str, object]]]
    platform_ok: Callable[[], bool]
    load_contract: Callable[
        [], tuple[dict[str, object], dict[str, object], dict[str, object]]
    ]
    acquire_lock: Callable[[Path], _HeldLock]
    census: Callable[[], list[dict[str, object]]]
    unexpected: Callable[[list[dict[str, object]]], list[dict[str, object]]]
    descendants: Callable[[list[dict[str, object]]], set[int]]
    monitor_factory: Callable[[], object]
    forbidden_environment: Callable[[], tuple[list[str], list[str]]]
    network_state: Callable[[], dict[str, object]]
    source_and_gates: Callable[
        [
            str,
            str,
            Path,
            Path,
            dict[str, object],
        ],
        tuple[dict[str, object], dict[str, object]],
    ]
    g1l: Callable[[], tuple[dict[str, object], str]]
    host: Callable[[], dict[str, object]]
    external_tcb: Callable[[], list[dict[str, object]]]
    launcher_state: Callable[[Path, dict[str, str], str], dict[str, object]]
    controls_post: Callable[[dict[str, object]], dict[str, object]]
    validate_receipt: Callable[[dict[str, object]], None]
    worker: Callable[..., object]
    inventory_worker_tree: Callable[..., dict[str, object]]
    importer: Callable[..., dict[str, object]]


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _canonical(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError) as error:
        raise D0R1CollectorError(
            "noncanonical-value",
            "evidence",
            "value is outside canonical JSON",
        ) from error


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise D0R1CollectorError(
                "duplicate-json-field",
                "evidence",
                f"duplicate field {key!r}",
            )
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise D0R1CollectorError(
        "nonfinite-json-value",
        "evidence",
        f"non-finite value {value!r}",
    )


def _reject_float(value: str) -> None:
    raise D0R1CollectorError(
        "floating-json-value",
        "evidence",
        f"floating-point value {value!r} is forbidden",
    )


def _strict_json(
    payload: bytes,
    context: str,
) -> dict[str, object]:
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        RecursionError,
    ) as error:
        raise D0R1CollectorError(
            "invalid-json",
            "evidence",
            f"{context} is not strict ASCII JSON",
        ) from error
    if not isinstance(value, dict):
        raise D0R1CollectorError(
            "invalid-json-root",
            "evidence",
            f"{context} is not an object",
        )
    if _canonical(value) + b"\n" != payload:
        raise D0R1CollectorError(
            "noncanonical-json",
            "evidence",
            f"{context} is not canonical JSON plus LF",
        )
    return value


def _stat_fingerprint(info: os.stat_result) -> tuple[int, ...]:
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


def _is_reparse(path: Path) -> bool:
    return bool(
        getattr(path.lstat(), "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def _read_file(
    path: Path,
    *,
    maximum: int,
    expected_sha256: str | None = None,
    expected_modes: frozenset[str] | None = None,
) -> tuple[bytes, dict[str, object]]:
    try:
        before = path.lstat()
    except OSError as error:
        raise D0R1CollectorError(
            "file-unavailable",
            "file",
            f"required file unavailable: {path}",
        ) from error
    if (
        stat.S_ISLNK(before.st_mode)
        or _is_reparse(path)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or before.st_size < 0
        or before.st_size > maximum
    ):
        raise D0R1CollectorError(
            "file-unsafe",
            "file",
            f"required file unsafe or too large: {path}",
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as error:
        raise D0R1CollectorError(
            "file-open-failed",
            "file",
            f"required file cannot be opened: {path}",
        ) from error
    chunks: list[bytes] = []
    total = 0
    try:
        opened = os.fstat(descriptor)
        if _stat_fingerprint(opened) != _stat_fingerprint(before):
            raise D0R1CollectorError(
                "file-raced",
                "file",
                f"file changed before read: {path}",
            )
        while True:
            chunk = os.read(
                descriptor,
                min(1 << 20, maximum + 1 - total),
            )
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > maximum:
                raise D0R1CollectorError(
                    "file-too-large",
                    "file",
                    f"required file exceeds bound: {path}",
                )
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise D0R1CollectorError(
            "file-raced",
            "file",
            f"file disappeared during read: {path}",
        ) from error
    if (
        _stat_fingerprint(after_open) != _stat_fingerprint(before)
        or _stat_fingerprint(after_path) != _stat_fingerprint(before)
        or total != before.st_size
    ):
        raise D0R1CollectorError(
            "file-raced",
            "file",
            f"file changed during read: {path}",
        )
    raw = b"".join(chunks)
    digest = _sha(raw)
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if expected_sha256 is not None and digest != expected_sha256:
        raise D0R1CollectorError(
            "file-hash-mismatch",
            "file",
            f"file hash differs: {path}",
        )
    if os.name == "posix" and expected_modes is not None and mode not in expected_modes:
        raise D0R1CollectorError(
            "file-mode-mismatch",
            "file",
            f"file mode differs: {path}",
        )
    if os.name == "posix" and stat.S_IMODE(before.st_mode) & 0o022:
        raise D0R1CollectorError(
            "file-writable-by-others",
            "file",
            f"file is group/other writable: {path}",
        )
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise D0R1CollectorError(
            "file-resolution-failed",
            "file",
            f"file cannot be resolved: {path}",
        ) from error
    return raw, {
        "mode_octal": mode,
        "path": str(path),
        "resolved_path": str(resolved),
        "sha256": digest,
        "size_bytes": len(raw),
    }


def _write_exclusive(path: Path, payload: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags, 0o600)
    except OSError as error:
        raise D0R1CollectorError(
            "exclusive-write-failed",
            "receipt",
            f"exclusive output cannot be created: {path}",
        ) from error
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, 0o600)
        view = memoryview(payload)
        while view:
            count = os.write(descriptor, view)
            if count <= 0:
                raise OSError("short write")
            view = view[count:]
        os.fsync(descriptor)
    except OSError as error:
        raise D0R1CollectorError(
            "exclusive-write-incomplete",
            "receipt",
            f"exclusive output write failed: {path}",
        ) from error
    finally:
        os.close(descriptor)


def _file_binding(
    identity: dict[str, object],
    *,
    path: str | None = None,
) -> dict[str, object]:
    return {
        "mode_octal": identity["mode_octal"],
        "path": str(identity["path"] if path is None else path),
        "sha256": identity["sha256"],
        "size_bytes": identity["size_bytes"],
    }


def _bytes_evidence(
    path: Path,
    *,
    maximum: int,
    expected_basename: str | None = None,
    outside_repository: bool = False,
    relative_path: str | None = None,
) -> tuple[dict[str, object], bytes]:
    if expected_basename is not None and path.name != expected_basename:
        raise D0R1CollectorError(
            "evidence-basename-mismatch",
            "gate",
            f"evidence basename differs: {path}",
        )
    raw, identity = _read_file(
        path,
        maximum=maximum,
        expected_modes=frozenset({"0600", "0644"}),
    )
    resolved = Path(str(identity["resolved_path"]))
    if outside_repository:
        try:
            resolved.relative_to(REPOSITORY_ROOT.resolve(strict=True))
        except ValueError:
            pass
        else:
            raise D0R1CollectorError(
                "external-evidence-inside-checkout",
                "gate",
                f"operator evidence must be outside Git checkout: {path}",
            )
    record = {
        "mode_octal": identity["mode_octal"],
        "path": (str(path) if relative_path is None else relative_path),
        "payload_b64": base64.b64encode(raw).decode("ascii"),
        "sha256": identity["sha256"],
        "size_bytes": identity["size_bytes"],
    }
    return record, raw


def _json_evidence(
    path: Path,
    *,
    maximum: int,
    expected_basename: str | None = None,
    outside_repository: bool = False,
    relative_path: str | None = None,
) -> tuple[dict[str, object], dict[str, object], bytes]:
    evidence, raw = _bytes_evidence(
        path,
        maximum=maximum,
        expected_basename=expected_basename,
        outside_repository=outside_repository,
        relative_path=relative_path,
    )
    record = _strict_json(raw, str(path))
    return {**evidence, "record": record}, record, raw


def _directory_chain(path: Path) -> list[Path]:
    if not path.is_absolute():
        raise D0R1CollectorError(
            "directory-path-relative",
            "attempt",
            f"directory path is not absolute: {path}",
        )
    anchor = Path(path.anchor)
    current = anchor
    result = [anchor]
    for part in path.parts[1:]:
        if part in {"", ".", ".."}:
            raise D0R1CollectorError(
                "directory-path-noncanonical",
                "attempt",
                f"directory path is not canonical: {path}",
            )
        current /= part
        result.append(current)
    return result


def _portable_safe_directory(path: Path, *, create: bool) -> Path:
    chain = _directory_chain(path)
    for index, current in enumerate(chain):
        try:
            info = current.lstat()
        except FileNotFoundError:
            if not create or index == 0:
                raise D0R1CollectorError(
                    "directory-unavailable",
                    "attempt",
                    f"directory unavailable: {current}",
                ) from None
            try:
                current.mkdir(mode=0o700)
            except FileExistsError:
                pass
            except OSError as error:
                raise D0R1CollectorError(
                    "directory-create-failed",
                    "attempt",
                    f"directory cannot be created: {current}",
                ) from error
            info = current.lstat()
        except OSError as error:
            raise D0R1CollectorError(
                "directory-unavailable",
                "attempt",
                f"directory unavailable: {current}",
            ) from error
        if (
            stat.S_ISLNK(info.st_mode)
            or _is_reparse(current)
            or not stat.S_ISDIR(info.st_mode)
        ):
            raise D0R1CollectorError(
                "directory-chain-unsafe",
                "attempt",
                f"directory chain contains a non-real directory: {current}",
            )
    final = chain[-1]
    final_info = final.lstat()
    if os.name == "posix":
        if not hasattr(os, "getuid") or final_info.st_uid != os.getuid():
            raise D0R1CollectorError(
                "directory-owner-mismatch",
                "attempt",
                f"directory owner differs: {final}",
            )
        if create:
            descriptor = os.open(
                final,
                os.O_RDONLY
                | getattr(os, "O_DIRECTORY", 0)
                | getattr(os, "O_CLOEXEC", 0)
                | getattr(os, "O_NOFOLLOW", 0),
            )
            try:
                os.fchmod(descriptor, 0o700)
            finally:
                os.close(descriptor)
            final_info = final.lstat()
        if stat.S_IMODE(final_info.st_mode) != 0o700:
            raise D0R1CollectorError(
                "directory-mode-mismatch",
                "attempt",
                f"directory is not mode 0700: {final}",
            )
    try:
        resolved = final.resolve(strict=True)
    except OSError as error:
        raise D0R1CollectorError(
            "directory-resolution-failed",
            "attempt",
            f"directory cannot be resolved: {final}",
        ) from error
    if resolved != final:
        raise D0R1CollectorError(
            "directory-path-noncanonical",
            "attempt",
            f"directory path does not equal its canonical path: {final}",
        )
    return resolved


def _safe_directory(path: Path, *, create: bool = False) -> Path:
    if os.name != "posix":
        return _portable_safe_directory(path, create=create)
    chain = _directory_chain(path)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        descriptor = os.open(chain[0], flags)
    except OSError as error:
        raise D0R1CollectorError(
            "directory-unavailable",
            "attempt",
            f"directory unavailable: {chain[0]}",
        ) from error
    observed: list[tuple[Path, tuple[int, int]]] = []
    try:
        root_info = os.fstat(descriptor)
        if not stat.S_ISDIR(root_info.st_mode):
            raise D0R1CollectorError(
                "directory-chain-unsafe",
                "attempt",
                f"directory chain anchor is unsafe: {chain[0]}",
            )
        observed.append((chain[0], (int(root_info.st_dev), int(root_info.st_ino))))
        for current in chain[1:]:
            name = current.name
            created = False
            try:
                child = os.open(name, flags, dir_fd=descriptor)
            except FileNotFoundError:
                if not create:
                    raise D0R1CollectorError(
                        "directory-unavailable",
                        "attempt",
                        f"directory unavailable: {current}",
                    ) from None
                try:
                    os.mkdir(name, mode=0o700, dir_fd=descriptor)
                    created = True
                except FileExistsError:
                    pass
                except OSError as error:
                    raise D0R1CollectorError(
                        "directory-create-failed",
                        "attempt",
                        f"directory cannot be created: {current}",
                    ) from error
                try:
                    child = os.open(name, flags, dir_fd=descriptor)
                except OSError as error:
                    raise D0R1CollectorError(
                        "directory-chain-unsafe",
                        "attempt",
                        f"created directory cannot be opened safely: {current}",
                    ) from error
            except OSError as error:
                raise D0R1CollectorError(
                    "directory-chain-unsafe",
                    "attempt",
                    f"directory chain cannot be opened safely: {current}",
                ) from error
            try:
                opened = os.fstat(child)
                named = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
                if (
                    not stat.S_ISDIR(opened.st_mode)
                    or not stat.S_ISDIR(named.st_mode)
                    or (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
                ):
                    raise D0R1CollectorError(
                        "directory-chain-unsafe",
                        "attempt",
                        f"directory chain identity differs: {current}",
                    )
                if created:
                    os.fchmod(child, 0o700)
                    opened = os.fstat(child)
            except BaseException:
                os.close(child)
                raise
            os.close(descriptor)
            descriptor = child
            observed.append((current, (int(opened.st_dev), int(opened.st_ino))))
        final_info = os.fstat(descriptor)
        if not hasattr(os, "getuid") or final_info.st_uid != os.getuid():
            raise D0R1CollectorError(
                "directory-owner-mismatch",
                "attempt",
                f"directory owner differs: {path}",
            )
        if stat.S_IMODE(final_info.st_mode) != 0o700:
            raise D0R1CollectorError(
                "directory-mode-mismatch",
                "attempt",
                f"directory is not mode 0700: {path}",
            )
        for current, identity in observed:
            current_info = current.lstat()
            if (
                stat.S_ISLNK(current_info.st_mode)
                or _is_reparse(current)
                or not stat.S_ISDIR(current_info.st_mode)
                or (current_info.st_dev, current_info.st_ino) != identity
            ):
                raise D0R1CollectorError(
                    "directory-chain-raced",
                    "attempt",
                    f"directory chain changed during validation: {current}",
                )
        resolved = path.resolve(strict=True)
    except D0R1CollectorError:
        raise
    except OSError as error:
        raise D0R1CollectorError(
            "directory-validation-failed",
            "attempt",
            f"directory validation failed: {path}",
        ) from error
    finally:
        os.close(descriptor)
    if resolved != path:
        raise D0R1CollectorError(
            "directory-path-noncanonical",
            "attempt",
            f"directory path does not equal its canonical path: {path}",
        )
    return resolved


def _create_private_child(parent: Path, name: str) -> Path:
    parent = _safe_directory(parent)
    if "/" in name or "\\" in name or name in {"", ".", ".."}:
        raise D0R1CollectorError(
            "private-child-name-invalid",
            "attempt",
            "private child name is invalid",
        )
    path = parent / name
    if os.name != "posix":
        try:
            path.mkdir(mode=0o700)
        except FileExistsError:
            raise
        except OSError as error:
            raise D0R1CollectorError(
                "private-child-create-failed",
                "attempt",
                f"private child cannot be created: {path}",
            ) from error
        return _safe_directory(path, create=True)
    flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        parent_descriptor = os.open(parent, flags)
    except OSError as error:
        raise D0R1CollectorError(
            "private-child-parent-open-failed",
            "attempt",
            f"private child parent cannot be opened: {parent}",
        ) from error
    child_descriptor: int | None = None
    try:
        parent_opened = os.fstat(parent_descriptor)
        parent_named = parent.lstat()
        if (
            not stat.S_ISDIR(parent_opened.st_mode)
            or (parent_opened.st_dev, parent_opened.st_ino)
            != (parent_named.st_dev, parent_named.st_ino)
            or parent.resolve(strict=True) != parent
        ):
            raise D0R1CollectorError(
                "private-child-parent-raced",
                "attempt",
                f"private child parent changed: {parent}",
            )
        os.mkdir(name, mode=0o700, dir_fd=parent_descriptor)
        child_descriptor = os.open(name, flags, dir_fd=parent_descriptor)
        opened = os.fstat(child_descriptor)
        named = os.stat(
            name,
            dir_fd=parent_descriptor,
            follow_symlinks=False,
        )
        if (
            not stat.S_ISDIR(opened.st_mode)
            or not stat.S_ISDIR(named.st_mode)
            or (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
            or not hasattr(os, "getuid")
            or opened.st_uid != os.getuid()
        ):
            raise D0R1CollectorError(
                "private-child-unsafe",
                "attempt",
                f"private child identity differs: {path}",
            )
        os.fchmod(child_descriptor, 0o700)
        opened = os.fstat(child_descriptor)
        lexical = path.lstat()
        if (
            stat.S_IMODE(opened.st_mode) != 0o700
            or _stat_fingerprint(lexical) != _stat_fingerprint(opened)
            or path.resolve(strict=True) != path
        ):
            raise D0R1CollectorError(
                "private-child-raced",
                "attempt",
                f"private child changed during creation: {path}",
            )
        parent_after = parent.lstat()
        if (
            parent_after.st_dev,
            parent_after.st_ino,
        ) != (
            parent_opened.st_dev,
            parent_opened.st_ino,
        ):
            raise D0R1CollectorError(
                "private-child-parent-raced",
                "attempt",
                f"private child parent changed during creation: {parent}",
            )
    except FileExistsError:
        raise
    except D0R1CollectorError:
        raise
    except OSError as error:
        raise D0R1CollectorError(
            "private-child-create-failed",
            "attempt",
            f"private child cannot be created safely: {path}",
        ) from error
    finally:
        if child_descriptor is not None:
            os.close(child_descriptor)
        os.close(parent_descriptor)
    return path


def _create_attempt(
    evidence_root: Path,
    run_name: str,
) -> tuple[Path, dict[str, object]]:
    if (
        not evidence_root.is_absolute()
        or RUN_NAME_PATTERN.fullmatch(run_name) is None
        or run_name != EXPECTED_RUN_NAME
        or evidence_root != DEFAULT_EVIDENCE_ROOT
    ):
        raise D0R1CollectorError(
            "attempt-arguments-invalid",
            "attempt",
            "D0R1 requires its fixed evidence root and run-001",
        )
    canonical_evidence_root = _safe_directory(evidence_root, create=True)
    if canonical_evidence_root != DEFAULT_EVIDENCE_ROOT:
        raise D0R1CollectorError(
            "evidence-root-noncanonical",
            "attempt",
            "D0R1 evidence root differs from its fixed canonical path",
        )
    try:
        resolved = _create_private_child(canonical_evidence_root, run_name)
    except FileExistsError as error:
        raise D0R1CollectorError(
            "attempt-not-fresh",
            "attempt",
            "D0R1 run-001 already exists and can never be reused",
        ) from error
    claim_path = resolved / CLAIM_NAME
    _write_exclusive(claim_path, CLAIM_PAYLOAD)
    raw, identity = _read_file(
        claim_path,
        maximum=len(CLAIM_PAYLOAD),
        expected_sha256=_sha(CLAIM_PAYLOAD),
        expected_modes=frozenset({"0600"}),
    )
    if raw != CLAIM_PAYLOAD:
        raise D0R1CollectorError(
            "attempt-claim-mismatch",
            "attempt",
            "one-shot claim bytes differ",
        )
    return resolved, _file_binding(identity)


def _safe_relative(value: object, *, context: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value or "\x00" in value:
        raise D0R1CollectorError(
            "relative-path-invalid",
            "source",
            f"{context} is not a safe relative path",
        )
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or path.as_posix() != value
        or any(part in {"", ".", ".."} for part in path.parts)
    ):
        raise D0R1CollectorError(
            "relative-path-invalid",
            "source",
            f"{context} is not a safe relative path",
        )
    return value


def _repository_file(
    relative: str,
    *,
    maximum: int,
    expected: dict[str, object] | None = None,
) -> tuple[bytes, dict[str, object]]:
    safe = _safe_relative(relative, context="repository file")
    path = REPOSITORY_ROOT / Path(*PurePosixPath(safe).parts)
    try:
        resolved_root = REPOSITORY_ROOT.resolve(strict=True)
        resolved = path.resolve(strict=True)
        resolved.relative_to(resolved_root)
    except (OSError, ValueError) as error:
        raise D0R1CollectorError(
            "repository-file-escape",
            "controls",
            f"repository file escapes checkout: {relative}",
        ) from error
    if resolved != path:
        raise D0R1CollectorError(
            "repository-file-link",
            "controls",
            f"repository file traverses a link: {relative}",
        )
    raw, identity = _read_file(path, maximum=maximum)
    live = _file_binding(identity, path=relative)
    if expected is not None and live != expected:
        raise D0R1CollectorError(
            "repository-file-binding",
            "controls",
            f"repository file differs from contract: {relative}",
        )
    return raw, live


def _contract_builder() -> object:
    return importlib.import_module("tools.build_exp016_d0r1_contract")


def _contract_module() -> object:
    return importlib.import_module("experiments.016_generic_csl_backend.d0r1_contract")


def _contract_controls(
    frozen: dict[str, object],
) -> dict[str, object]:
    qualification = frozen.get("source_qualification")
    if not isinstance(qualification, dict):
        raise D0R1CollectorError(
            "contract-source-qualification",
            "contract",
            "contract source qualification is absent",
        )
    controls = qualification.get("control_bindings")
    if not isinstance(controls, dict) or not controls:
        raise D0R1CollectorError(
            "contract-controls-invalid",
            "contract",
            "contract control bindings are absent",
        )
    return controls


def _verify_control_bindings(
    frozen: dict[str, object],
) -> dict[str, object]:
    controls = _contract_controls(frozen)
    records: dict[str, object] = {}
    for role in sorted(controls):
        claim = controls[role]
        if (
            not isinstance(role, str)
            or not isinstance(claim, dict)
            or set(claim) != {"mode_octal", "path", "sha256", "size_bytes"}
        ):
            raise D0R1CollectorError(
                "contract-control-schema",
                "controls",
                f"control binding differs: {role!r}",
            )
        relative = _safe_relative(
            claim["path"],
            context=f"control {role}",
        )
        _raw, live = _repository_file(
            relative,
            maximum=MAX_CONTROL_BYTES,
            expected=claim,
        )
        records[role] = live
    target = records.get("target_runner")
    if (
        not isinstance(target, dict)
        or target.get("path") != "tools/run_exp016_d0r1_compiler_observation.py"
        or Path(__file__).resolve(strict=True)
        != (REPOSITORY_ROOT / "tools/run_exp016_d0r1_compiler_observation.py").resolve(
            strict=True
        )
    ):
        raise D0R1CollectorError(
            "executing-runner-unbound",
            "controls",
            "executing D0R1 runner is not the frozen target runner",
        )
    return records


def _load_frozen_contract() -> tuple[
    dict[str, object],
    dict[str, object],
    dict[str, object],
]:
    if REPOSITORY_ROOT != EXPECTED_REPOSITORY_ROOT:
        raise D0R1CollectorError(
            "repository-root-mismatch",
            "contract",
            "D0R1 checkout is not at its fixed remote root",
        )
    raw, identity = _read_file(
        REPOSITORY_ROOT / FROZEN_CONTRACT_RELATIVE,
        maximum=MAX_CONTRACT_BYTES,
        expected_modes=frozenset({"0644"}),
    )
    try:
        frozen = _contract_builder().parse_contract_bytes(raw)
    except Exception as error:
        raise D0R1CollectorError(
            "contract-invalid",
            "contract",
            f"frozen D0R1 contract rejected: {_bounded_exception_type(error)}",
        ) from error
    custody = frozen["custody"]
    qualification = frozen["source_qualification"]
    assert isinstance(custody, dict)
    assert isinstance(qualification, dict)
    if (
        frozen.get("schema") != "waferqeq.exp016.d0r1-compiler-observation-contract.v1"
        or frozen.get("version") != 1
        or frozen.get("authority") != AUTHORITY
        or custody.get("repository_root") != str(EXPECTED_REPOSITORY_ROOT)
    ):
        raise D0R1CollectorError(
            "contract-boundary-mismatch",
            "contract",
            "contract root identity or authority differs",
        )
    controls = _verify_control_bindings(frozen)
    record = {
        "commit_a": custody["commit_a"],
        "compatibility_tag_object": custody["compatibility_tag_object"],
        "mode_octal": identity["mode_octal"],
        "path": FROZEN_CONTRACT_RELATIVE,
        "resolved_path": identity["resolved_path"],
        "schema": frozen["schema"],
        "sha256": identity["sha256"],
        "size_bytes": identity["size_bytes"],
        "tree_a": custody["tree_a"],
        "version": frozen["version"],
    }
    return frozen, record, {"records": controls}


def _git_arguments_allowed(arguments: tuple[str, ...]) -> bool:
    fixed = {
        ("rev-parse", "--verify", "HEAD"),
        ("rev-parse", "--abbrev-ref", "HEAD"),
        ("rev-parse", "HEAD^{tree}"),
        ("rev-parse", "HEAD^"),
        ("status", "--porcelain=v1", "--untracked-files=all"),
        ("remote", "get-url", "origin"),
        ("tag", "--points-at", "HEAD"),
    }
    if arguments in fixed:
        return True
    if len(arguments) == 2 and arguments[0] in {"cat-file", "rev-parse"}:
        value = arguments[1]
        if arguments[0] == "cat-file":
            return (
                value
                in {
                    "refs/tags/" + EXPECTED_COMPATIBILITY_TAG,
                    "refs/tags/" + EXPECTED_SOURCE_TAG,
                    "refs/tags/" + EXPECTED_QUALIFICATION_TAG,
                }
                or HEX40.fullmatch(value) is not None
            )
        if value.startswith("refs/tags/"):
            return value.removeprefix("refs/tags/") in {
                EXPECTED_COMPATIBILITY_TAG,
                EXPECTED_SOURCE_TAG,
                EXPECTED_QUALIFICATION_TAG,
            }
        tag_suffixes = ("^{commit}", "^{tree}")
        if value.endswith(tag_suffixes):
            prefix = value.rsplit("^{", 1)[0]
            return (
                prefix
                in {
                    EXPECTED_COMPATIBILITY_TAG,
                    EXPECTED_SOURCE_TAG,
                    EXPECTED_QUALIFICATION_TAG,
                }
                or HEX40.fullmatch(prefix) is not None
            )
        return HEX40.fullmatch(value) is not None
    if (
        len(arguments) == 3
        and arguments[:2] == ("cat-file", "tag")
        and HEX40.fullmatch(arguments[2]) is not None
    ):
        return True
    if len(arguments) == 3 and arguments[:2] == ("cat-file", "-t"):
        return arguments[2].removeprefix("refs/tags/") in {
            EXPECTED_COMPATIBILITY_TAG,
            EXPECTED_SOURCE_TAG,
            EXPECTED_QUALIFICATION_TAG,
        }
    return (
        len(arguments) == 5
        and arguments[:3] == ("diff", "--name-status", "--no-renames")
        and HEX40.fullmatch(arguments[3]) is not None
        and arguments[4] == "HEAD"
    )


def _git_query(
    *arguments: str,
    binary: bool = False,
) -> bytes | str:
    args = tuple(arguments)
    if not _git_arguments_allowed(args):
        raise D0R1CollectorError(
            "git-query-outside-allowlist",
            "source",
            "read-only Git query is outside the fixed allowlist",
        )
    try:
        completed = subprocess.run(  # noqa: UP022
            ("/usr/bin/git", *args),
            cwd=REPOSITORY_ROOT,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise D0R1CollectorError(
            "git-query-failed",
            "source",
            "bounded read-only Git query failed",
        ) from error
    if (
        completed.returncode != 0
        or completed.stderr
        or len(completed.stdout) > MAX_GIT_OUTPUT_BYTES
    ):
        raise D0R1CollectorError(
            "git-query-rejected",
            "source",
            f"read-only Git query rejected: {' '.join(args)}",
        )
    if binary:
        return completed.stdout
    try:
        return completed.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise D0R1CollectorError(
            "git-output-encoding",
            "source",
            "Git output is not strict UTF-8",
        ) from error


def _git_text(*arguments: str) -> str:
    result = _git_query(*arguments)
    assert isinstance(result, str)
    return result


def _tag_positive(
    fields: dict[str, str],
    key: str,
    *,
    tag: str,
) -> int:
    value = fields[key]
    if POSITIVE_DECIMAL.fullmatch(value) is None:
        raise D0R1CollectorError(
            "tag-field-invalid",
            "source",
            f"{tag} field {key!r} is not a positive decimal",
        )
    return int(value)


def _tag_sha(
    fields: dict[str, str],
    key: str,
    *,
    tag: str,
) -> str:
    value = fields[key]
    if HEX64.fullmatch(value) is None:
        raise D0R1CollectorError(
            "tag-field-invalid",
            "source",
            f"{tag} field {key!r} is not SHA-256",
        )
    return value


def _tag_artifact_digest(
    fields: dict[str, str],
    key: str,
    *,
    tag: str,
) -> str:
    value = fields[key]
    if not value.startswith("sha256:") or HEX64.fullmatch(value[7:]) is None:
        raise D0R1CollectorError(
            "tag-field-invalid",
            "source",
            f"{tag} field {key!r} is not an artifact digest",
        )
    return value


def _expect_tag_field(
    fields: dict[str, str],
    key: str,
    expected: str,
    *,
    tag: str,
) -> None:
    if fields[key] != expected:
        raise D0R1CollectorError(
            "tag-field-mismatch",
            "source",
            f"{tag} field {key!r} differs",
        )


def _annotated_tag_custody(
    *,
    tag: str,
    tag_object: str,
    commit: str,
    tree: str,
    narrative: str,
    required_fields: tuple[str, ...],
) -> tuple[dict[str, object], dict[str, str]]:
    raw_result = _git_query(
        "cat-file",
        "tag",
        tag_object,
        binary=True,
    )
    assert isinstance(raw_result, bytes)
    raw = raw_result
    if not raw or len(raw) > MAX_TAG_BYTES or b"\r" in raw or b"\x00" in raw:
        raise D0R1CollectorError(
            "tag-object-malformed",
            "source",
            f"{tag} annotated object bytes differ",
        )
    header, separator, body = raw.partition(b"\n\n")
    headers = header.split(b"\n")
    if (
        separator != b"\n\n"
        or len(headers) != 4
        or headers[0] != f"object {commit}".encode("ascii")
        or headers[1] != b"type commit"
        or headers[2] != f"tag {tag}".encode("ascii")
    ):
        raise D0R1CollectorError(
            "tag-header-mismatch",
            "source",
            f"{tag} annotated header differs",
        )
    try:
        tagger = headers[3].decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise D0R1CollectorError(
            "tag-tagger-encoding",
            "source",
            f"{tag} tagger is not strict UTF-8",
        ) from error
    match = TAGGER_LINE.fullmatch(tagger)
    if match is None or match.group(1) != TAGGER_IDENTITY:
        raise D0R1CollectorError(
            "tag-tagger-mismatch",
            "source",
            f"{tag} tagger identity differs",
        )
    try:
        body_text = body.decode("ascii", errors="strict")
    except UnicodeDecodeError as error:
        raise D0R1CollectorError(
            "tag-body-encoding",
            "source",
            f"{tag} body is not strict ASCII",
        ) from error
    prefix = narrative + "\n\n"
    if not body_text.startswith(prefix) or not body_text.endswith("\n"):
        raise D0R1CollectorError(
            "tag-narrative-mismatch",
            "source",
            f"{tag} narrative or final LF differs",
        )
    rows = body_text[len(prefix) : -1].split("\n")
    if len(rows) != len(required_fields) or any(not row for row in rows):
        raise D0R1CollectorError(
            "tag-field-count",
            "source",
            f"{tag} field count differs",
        )
    fields: dict[str, str] = {}
    ordered: list[dict[str, str]] = []
    for index, row in enumerate(rows):
        field_match = TAG_FIELD_LINE.fullmatch(row)
        if field_match is None:
            raise D0R1CollectorError(
                "tag-field-malformed",
                "source",
                f"{tag} field row {index} is malformed",
            )
        name, value = field_match.groups()
        if name != required_fields[index] or name in fields or value != value.strip():
            raise D0R1CollectorError(
                "tag-field-order",
                "source",
                f"{tag} field row {index} differs",
            )
        fields[name] = value
        ordered.append({"name": name, "value": value})
    return (
        {
            "commit": commit,
            "fields": ordered,
            "narrative": narrative,
            "tag": tag,
            "tag_object": tag_object,
            "tagger_identity": TAGGER_IDENTITY,
            "tree": tree,
        },
        fields,
    )


def _manifest_module() -> object:
    return importlib.import_module("tools.build_exp016_g1_source_manifest")


def _verify_source_manifest(
    frozen: dict[str, object],
) -> dict[str, object]:
    qualification = frozen["source_qualification"]
    assert isinstance(qualification, dict)
    claim = qualification["source_manifest"]
    if not isinstance(claim, dict):
        raise D0R1CollectorError(
            "manifest-contract-schema",
            "source",
            "source manifest contract binding is absent",
        )
    raw, live = _repository_file(
        SOURCE_MANIFEST_RELATIVE,
        maximum=MAX_MANIFEST_BYTES,
    )
    try:
        header, records = _manifest_module().parse_manifest_bytes(raw)
        verification = _manifest_module().verify_workspace(
            REPOSITORY_ROOT,
            raw,
        )
    except Exception as error:
        raise D0R1CollectorError(
            "manifest-workspace-mismatch",
            "source",
            "source manifest does not exactly equal the workspace",
        ) from error
    expected = {
        "entry_count": claim["entry_count"],
        "raw_sha256": claim["sha256"],
        "records_sha256": claim["records_sha256"],
        "size_bytes": claim["size_bytes"],
    }
    if (
        verification != expected
        or header.get("control_paths_excluded_from_records")
        != [FROZEN_CONTRACT_RELATIVE, SOURCE_MANIFEST_RELATIVE]
        or len(records) != claim["entry_count"]
        or live
        != {
            "mode_octal": "0644",
            "path": SOURCE_MANIFEST_RELATIVE,
            "sha256": claim["sha256"],
            "size_bytes": claim["size_bytes"],
        }
    ):
        raise D0R1CollectorError(
            "manifest-binding-mismatch",
            "source",
            "source manifest identity or exclusion policy differs",
        )
    return {
        "entry_count": claim["entry_count"],
        "path": SOURCE_MANIFEST_RELATIVE,
        "records_sha256": claim["records_sha256"],
        "sha256": claim["sha256"],
        "size_bytes": claim["size_bytes"],
    }


def _tag_object_identity(
    *,
    tag: str,
    expected_commit: str,
    expected_tree: str,
    expected_object: str | None = None,
) -> str:
    tag_ref = f"refs/tags/{tag}"
    if _git_text("cat-file", "-t", tag_ref).strip() != "tag":
        raise D0R1CollectorError(
            "tag-not-annotated",
            "source",
            f"{tag} is not an annotated tag",
        )
    tag_object = _git_text("rev-parse", tag_ref).strip()
    commit = _git_text("rev-parse", f"{tag}^{{commit}}").strip()
    tree = _git_text("rev-parse", f"{tag}^{{tree}}").strip()
    if (
        HEX40.fullmatch(tag_object) is None
        or commit != expected_commit
        or tree != expected_tree
        or (expected_object is not None and tag_object != expected_object)
    ):
        raise D0R1CollectorError(
            "tag-identity-mismatch",
            "source",
            f"{tag} object, commit, or tree differs",
        )
    return tag_object


def _validate_source_tag_fields(
    fields: dict[str, str],
    *,
    commit_a: str,
    tree_a: str,
    commit_b: str,
    tree_b: str,
    compatibility_tag_object: str,
    contract_sha256: str,
    manifest: dict[str, object],
    frozen: dict[str, object],
) -> None:
    tag = EXPECTED_SOURCE_TAG
    _expect_tag_field(
        fields,
        "d0r1-source-pretag-status",
        "qualified",
        tag=tag,
    )
    for name, expected in (
        ("source-tag-commit", commit_b),
        ("source-tag-tree", tree_b),
        ("compatibility-tag-object", compatibility_tag_object),
        ("compatibility-tag-commit", commit_a),
        ("compatibility-tag-tree", tree_a),
        ("contract-sha256", contract_sha256),
        ("source-manifest-sha256", str(manifest["sha256"])),
        ("pretag-run-attempt", "1"),
        ("designated-replica", "1"),
    ):
        _expect_tag_field(fields, name, expected, tag=tag)
    qualification = frozen["source_qualification"]
    assert isinstance(qualification, dict)
    protocol = qualification["protocol"]
    generic = qualification["generic_compatibility_evidence"]
    assert isinstance(protocol, dict)
    assert isinstance(generic, dict)
    for name, expected in (
        ("protocol-sha256", protocol["sha256"]),
        (
            "generic-compat-receipt-sha256",
            generic["receipt"]["sha256"],
        ),
        (
            "generic-compat-sidecar-sha256",
            generic["receipt_sidecar"]["sha256"],
        ),
        (
            "generic-compat-live-verification-sha256",
            generic["same_host_verification"]["sha256"],
        ),
        (
            "generic-compat-closure-record-sha256",
            generic["closure_record"]["sha256"],
        ),
    ):
        _expect_tag_field(
            fields,
            name,
            str(expected),
            tag=tag,
        )
    _tag_sha(
        fields,
        "pretag-designated-receipt-sha256",
        tag=tag,
    )
    _tag_sha(
        fields,
        "pretag-designated-outer-result-sha256",
        tag=tag,
    )
    run_id = _tag_positive(fields, "pretag-run-id", tag=tag)
    artifact_ids: set[int] = set()
    for replica in range(1, 4):
        prefix = f"pretag-artifact-replica-{replica}-"
        artifact_id = _tag_positive(fields, prefix + "id", tag=tag)
        if artifact_id in artifact_ids:
            raise D0R1CollectorError(
                "tag-artifact-id-duplicate",
                "source",
                "pretag artifact IDs are not pairwise distinct",
            )
        artifact_ids.add(artifact_id)
        _expect_tag_field(
            fields,
            prefix + "name",
            (f"exp016-d0r1-source-v1-pretag-replica-{replica}-{commit_b}-{run_id}-1"),
            tag=tag,
        )
        _tag_artifact_digest(fields, prefix + "digest", tag=tag)
        _tag_positive(fields, prefix + "size-bytes", tag=tag)


def _validate_qualification_tag_fields(
    fields: dict[str, str],
    *,
    source_tag_object: str,
    commit_b: str,
    tree_b: str,
    receipt_sha256: str,
    outer_sha256: str,
) -> None:
    tag = EXPECTED_QUALIFICATION_TAG
    for name, expected in (
        ("d0r1-source-tagged-status", "qualified"),
        ("source-tag-object", source_tag_object),
        ("source-tag-commit", commit_b),
        ("source-tag-tree", tree_b),
        ("tagged-source-receipt-sha256", receipt_sha256),
        ("tagged-source-outer-result-sha256", outer_sha256),
        ("tagged-run-attempt", "1"),
    ):
        _expect_tag_field(fields, name, expected, tag=tag)
    run_id = _tag_positive(fields, "tagged-run-id", tag=tag)
    _tag_positive(fields, "tagged-job-id", tag=tag)
    _tag_positive(fields, "tagged-artifact-id", tag=tag)
    _expect_tag_field(
        fields,
        "tagged-artifact-name",
        f"exp016-d0r1-source-v1-{commit_b}-{run_id}-1",
        tag=tag,
    )
    _tag_artifact_digest(fields, "tagged-artifact-digest", tag=tag)
    _tag_positive(fields, "tagged-artifact-size-bytes", tag=tag)


def _verify_source_gate_artifacts(
    receipt_path: Path,
    outer_path: Path,
) -> tuple[
    dict[str, object],
    dict[str, object],
    dict[str, object],
    dict[str, object],
]:
    receipt_path = receipt_path.resolve(strict=False)
    outer_path = outer_path.resolve(strict=False)
    receipt_evidence, receipt, receipt_raw = _json_evidence(
        receipt_path,
        maximum=MAX_SOURCE_GATE_EVIDENCE_BYTES,
        expected_basename=SOURCE_GATE_RECEIPT_BASENAME,
        outside_repository=True,
    )
    outer_evidence, outer, outer_raw = _json_evidence(
        outer_path,
        maximum=MAX_SOURCE_GATE_EVIDENCE_BYTES,
        expected_basename=SOURCE_GATE_OUTER_BASENAME,
        outside_repository=True,
    )
    receipt_stat = receipt_path.lstat()
    outer_stat = outer_path.lstat()
    if receipt_path.parent != outer_path.parent or (
        receipt_stat.st_dev,
        receipt_stat.st_ino,
    ) == (outer_stat.st_dev, outer_stat.st_ino):
        raise D0R1CollectorError(
            "source-gate-artifact-custody",
            "gate-source",
            "source receipt and outer result are not distinct siblings",
        )
    for basename in SOURCE_GATE_SIBLING_BASENAMES.values():
        _payload, _identity = _read_file(
            receipt_path.with_name(basename),
            maximum=MAX_SOURCE_GATE_EVIDENCE_BYTES,
            expected_modes=frozenset({"0600", "0644"}),
        )
    try:
        offline = importlib.import_module(
            "tools.verify_exp016_d0r1_source_receipt"
        ).verify_source_receipt(receipt=receipt_path)
    except Exception as error:
        raise D0R1CollectorError(
            "source-gate-offline-verification",
            "gate-source",
            (
                "source receipt verifier rejected evidence: "
                f"{_bounded_exception_type(error)}"
            ),
        ) from error
    expected_outer = dict(offline)
    expected_outer.update(
        {
            "live_workspace_verified": True,
            "source_qualified": True,
            "status": "qualified",
            "verification_mode": "live-workspace",
        }
    )
    if (
        outer != expected_outer
        or receipt.get("schema") != "waferqeq.experiment016.d0r1-source-gate-receipt.v1"
        or receipt.get("version") != 1
        or receipt.get("mode") != "tag"
        or receipt.get("status") != "pass"
        or receipt.get("outcome") != "d0r1-source-qualified"
        or receipt.get("authority") != NONAUTHORITY
        or outer.get("authority") != NONAUTHORITY
        or outer.get("receipt_sha256") != _sha(receipt_raw)
        or _sha(outer_raw) != outer_evidence["sha256"]
    ):
        raise D0R1CollectorError(
            "source-gate-artifact-invalid",
            "gate-source",
            "tagged source receipt or live outer result differs",
        )
    return receipt_evidence, receipt, outer_evidence, outer


def _validate_generic_gate(
    *,
    frozen: dict[str, object],
    source: dict[str, object],
) -> dict[str, object]:
    qualification = frozen["source_qualification"]
    assert isinstance(qualification, dict)
    bindings = qualification["generic_compatibility_evidence"]
    assert isinstance(bindings, dict)
    gate: dict[str, object] = {}
    parsed: dict[str, object] = {}
    raw_by_role: dict[str, bytes] = {}
    for role in sorted(GENERIC_EVIDENCE_PATHS):
        relative = GENERIC_EVIDENCE_PATHS[role]
        path = REPOSITORY_ROOT / Path(*PurePosixPath(relative).parts)
        claim = bindings.get(role)
        if not isinstance(claim, dict):
            raise D0R1CollectorError(
                "generic-binding-absent",
                "gate-generic",
                f"generic evidence binding is absent: {role}",
            )
        if role == "receipt_sidecar":
            evidence, raw = _bytes_evidence(
                path,
                maximum=MAX_JSON_EVIDENCE_BYTES,
                relative_path=relative,
            )
            gate[role] = evidence
        else:
            evidence, record, raw = _json_evidence(
                path,
                maximum=MAX_JSON_EVIDENCE_BYTES,
                relative_path=relative,
            )
            gate[role] = evidence
            parsed[role] = record
        raw_by_role[role] = raw
        live = {
            name: gate[role][name]
            for name in ("mode_octal", "path", "sha256", "size_bytes")
        }
        if live != claim:
            raise D0R1CollectorError(
                "generic-binding-mismatch",
                "gate-generic",
                f"generic evidence differs from contract: {role}",
            )
    receipt = parsed["receipt"]
    verification = parsed["same_host_verification"]
    closure = parsed["closure_record"]
    assert isinstance(receipt, dict)
    assert isinstance(verification, dict)
    assert isinstance(closure, dict)
    outcome = receipt.get("outcome")
    if (
        receipt.get("schema") != "waferqeq.exp016.d0r1-generic-compatibility-receipt.v1"
        or receipt.get("version") != 1
        or receipt.get("authority") != NONAUTHORITY
        or not isinstance(outcome, dict)
        or outcome.get("status") != "generic-toolchain-syntax-compatible"
        or outcome.get("compatibility_established") is not True
        or outcome.get("advances_to_d0r1_target_compile") is not False
        or outcome.get("reason_codes") != []
        or receipt.get("errors") != []
    ):
        raise D0R1CollectorError(
            "generic-receipt-nonqualifying",
            "gate-generic",
            "generic compatibility receipt did not qualify",
        )
    expected_sidecar = (
        f"{gate['receipt']['sha256']}  exp016-d0r1-generic-compat-receipt.json\n"
    ).encode("ascii")
    if raw_by_role["receipt_sidecar"] != expected_sidecar:
        raise D0R1CollectorError(
            "generic-sidecar-mismatch",
            "gate-generic",
            "generic receipt sidecar differs",
        )
    if (
        verification.get("schema")
        != ("waferqeq.exp016.d0r1-generic-compatibility-verification.v1")
        or verification.get("version") != 1
        or verification.get("authority") != NONAUTHORITY
        or verification.get("status") != "verified-generic-toolchain-syntax-compatible"
        or verification.get("compatibility_established") is not True
        or verification.get("same_host_checks_performed") is not True
        or verification.get("offline_nonadvancing") is not False
        or verification.get("advances_to_d0r1_target_compile") is not False
        or verification.get("same_host_relevant_processes") != []
        or verification.get("receipt_sha256") != gate["receipt"]["sha256"]
        or verification.get("sidecar_sha256") != gate["receipt_sidecar"]["sha256"]
    ):
        raise D0R1CollectorError(
            "generic-live-verification-invalid",
            "gate-generic",
            "generic same-host verification differs",
        )
    if (
        closure.get("schema")
        != ("waferqeq.experiment016.d0r1-generic-compatibility-closure.v1")
        or closure.get("version") != 1
        or closure.get("authority") != NONAUTHORITY
        or closure.get("compatibility_established") is not True
        or closure.get("same_host_checks_performed") is not True
        or closure.get("compatibility_tag") != EXPECTED_COMPATIBILITY_TAG
        or closure.get("compatibility_tag_object") != source["compatibility_tag_object"]
        or closure.get("commit_a") != source["commit_a"]
        or closure.get("tree_a") != source["tree_a"]
        or closure.get("receipt_sha256") != gate["receipt"]["sha256"]
        or closure.get("receipt_sidecar_sha256") != gate["receipt_sidecar"]["sha256"]
        or closure.get("same_host_verification_sha256")
        != gate["same_host_verification"]["sha256"]
    ):
        raise D0R1CollectorError(
            "generic-closure-invalid",
            "gate-generic",
            "generic compatibility closure differs",
        )
    return gate


def _source_and_gates(
    source_tag: str,
    qualification_tag: str,
    source_gate_receipt: Path,
    source_gate_outer: Path,
    frozen: dict[str, object],
) -> tuple[dict[str, object], dict[str, object]]:
    if (
        source_tag != EXPECTED_SOURCE_TAG
        or qualification_tag != EXPECTED_QUALIFICATION_TAG
    ):
        raise D0R1CollectorError(
            "source-tag-argument-mismatch",
            "source",
            "D0R1 source or qualification tag argument differs",
        )
    custody = frozen["custody"]
    qualification = frozen["source_qualification"]
    assert isinstance(custody, dict)
    assert isinstance(qualification, dict)
    commit_a = str(custody["commit_a"])
    tree_a = str(custody["tree_a"])
    compatibility_tag_object = str(custody["compatibility_tag_object"])
    head = _git_text("rev-parse", "--verify", "HEAD").strip()
    tree_b = _git_text("rev-parse", "HEAD^{tree}").strip()
    parent = _git_text("rev-parse", "HEAD^").strip()
    if (
        HEX40.fullmatch(head) is None
        or HEX40.fullmatch(tree_b) is None
        or parent != commit_a
        or _git_text("rev-parse", f"{commit_a}^{{tree}}").strip() != tree_a
        or _git_text("rev-parse", "--abbrev-ref", "HEAD").strip() != "HEAD"
        or _git_text(
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
        )
        or _git_text("remote", "get-url", "origin").strip() != EXPECTED_ORIGIN
    ):
        raise D0R1CollectorError(
            "source-checkout-custody",
            "source",
            "realized B checkout identity differs",
        )
    tags = sorted(
        line for line in _git_text("tag", "--points-at", "HEAD").splitlines() if line
    )
    if tags != EXPECTED_HEAD_TAGS:
        raise D0R1CollectorError(
            "source-head-tag-set",
            "source",
            "exact tags at realized B differ",
        )
    compatibility_object = _tag_object_identity(
        tag=EXPECTED_COMPATIBILITY_TAG,
        expected_commit=commit_a,
        expected_tree=tree_a,
        expected_object=compatibility_tag_object,
    )
    source_object = _tag_object_identity(
        tag=EXPECTED_SOURCE_TAG,
        expected_commit=head,
        expected_tree=tree_b,
    )
    qualification_object = _tag_object_identity(
        tag=EXPECTED_QUALIFICATION_TAG,
        expected_commit=head,
        expected_tree=tree_b,
    )
    diff_rows = [
        row.split("\t", 1)
        for row in _git_text(
            "diff",
            "--name-status",
            "--no-renames",
            commit_a,
            "HEAD",
        ).splitlines()
        if row
    ]
    if any(len(row) != 2 or row[0] != "A" for row in diff_rows) or sorted(
        row[1] for row in diff_rows
    ) != list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST):
        raise D0R1CollectorError(
            "source-a-to-b-diff",
            "source",
            "A to B diff is not the exact six-file add-only closure",
        )
    manifest = _verify_source_manifest(frozen)
    receipt_evidence, _receipt, outer_evidence, outer = _verify_source_gate_artifacts(
        source_gate_receipt,
        source_gate_outer,
    )
    source_custody, source_fields = _annotated_tag_custody(
        tag=EXPECTED_SOURCE_TAG,
        tag_object=source_object,
        commit=head,
        tree=tree_b,
        narrative=SOURCE_TAG_NARRATIVE,
        required_fields=SOURCE_TAG_FIELDS,
    )
    qualification_custody, qualification_fields = _annotated_tag_custody(
        tag=EXPECTED_QUALIFICATION_TAG,
        tag_object=qualification_object,
        commit=head,
        tree=tree_b,
        narrative=QUALIFICATION_TAG_NARRATIVE,
        required_fields=QUALIFICATION_TAG_FIELDS,
    )
    contract_raw, contract_identity = _repository_file(
        FROZEN_CONTRACT_RELATIVE,
        maximum=MAX_CONTRACT_BYTES,
    )
    _validate_source_tag_fields(
        source_fields,
        commit_a=commit_a,
        tree_a=tree_a,
        commit_b=head,
        tree_b=tree_b,
        compatibility_tag_object=compatibility_object,
        contract_sha256=_sha(contract_raw),
        manifest=manifest,
        frozen=frozen,
    )
    _validate_qualification_tag_fields(
        qualification_fields,
        source_tag_object=source_object,
        commit_b=head,
        tree_b=tree_b,
        receipt_sha256=str(receipt_evidence["sha256"]),
        outer_sha256=str(outer_evidence["sha256"]),
    )
    if (
        outer.get("commit_a") != commit_a
        or outer.get("tree_a") != tree_a
        or outer.get("commit_b") != head
        or outer.get("tree_b") != tree_b
        or outer.get("contract_sha256") != contract_identity["sha256"]
        or outer.get("manifest_sha256") != manifest["sha256"]
    ):
        raise D0R1CollectorError(
            "source-gate-cross-binding",
            "gate-source",
            "source gate result and realized A/B identity differ",
        )
    source = {
        "a_to_b_add_only_allowlist": list(EXACT_A_TO_B_ADD_ONLY_ALLOWLIST),
        "branch": EXPECTED_BRANCH,
        "clean": True,
        "commit_a": commit_a,
        "commit_b": head,
        "compatibility_tag": EXPECTED_COMPATIBILITY_TAG,
        "compatibility_tag_object": compatibility_object,
        "detached_head": True,
        "exact_tags_at_b": tags,
        "manifest": manifest,
        "origin": EXPECTED_ORIGIN,
        "qualification_tag": EXPECTED_QUALIFICATION_TAG,
        "qualification_tag_custody": qualification_custody,
        "qualification_tag_object": qualification_object,
        "source_tag": EXPECTED_SOURCE_TAG,
        "source_tag_custody": source_custody,
        "source_tag_object": source_object,
        "tree_a": tree_a,
        "tree_b": tree_b,
    }
    gates = {
        "generic_compatibility": _validate_generic_gate(
            frozen=frozen,
            source=source,
        ),
        "source": {
            "outer_result": outer_evidence,
            "receipt": receipt_evidence,
        },
    }
    return source, gates


def _literal_environment(run_root: Path) -> dict[str, str]:
    home = run_root / "home"
    cache = run_root / "apptainer-cache"
    temporary = run_root / "apptainer-tmp"
    compiler_tmp = run_root / "tmp"
    for path in (home, cache, temporary, compiler_tmp):
        _create_private_child(run_root, path.name)
    return {
        "APPTAINER_CACHEDIR": str(cache),
        "APPTAINER_TMPDIR": str(temporary),
        "CEREBRAS_INSTALL_PATH": str(FIXED_CSLC_PATH.parent),
        "HOME": str(home),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": f"{FIXED_CSLC_PATH.parent}:/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": str(EXPECTED_REPOSITORY_ROOT),
        "PYTHONUTF8": "1",
        "TMPDIR": str(compiler_tmp),
        "TZ": "UTC",
    }


def _directory_identity_record(
    path: Path,
    resolved: Path,
    info: os.stat_result,
) -> dict[str, object]:
    return {
        "ctime_ns": int(getattr(info, "st_ctime_ns", 0)),
        "device": int(info.st_dev),
        "gid": int(getattr(info, "st_gid", 0)),
        "inode": int(info.st_ino),
        "mode_octal": f"{stat.S_IMODE(info.st_mode):04o}",
        "mtime_ns": int(getattr(info, "st_mtime_ns", 0)),
        "nlink": int(info.st_nlink),
        "path": str(path),
        "resolved_path": str(resolved),
        "size_bytes": int(info.st_size),
        "uid": int(getattr(info, "st_uid", 0)),
    }


def _bounded_tmpdir_state(
    path: Path,
    *,
    run_root: Path,
    require_empty: bool,
) -> dict[str, object]:
    expected = run_root / "tmp"
    if (
        not str(path)
        or path != expected
        or not path.is_absolute()
        or path.parent != run_root
    ):
        raise D0R1CollectorError(
            "launcher-tmpdir-path-mismatch",
            "launcher-custody",
            "TMPDIR is not the fixed direct campaign child",
        )
    resolved_root = _safe_directory(run_root)
    resolved = _safe_directory(path)
    if resolved_root != run_root or resolved != expected:
        raise D0R1CollectorError(
            "launcher-tmpdir-path-mismatch",
            "launcher-custody",
            "TMPDIR canonical custody differs",
        )
    before = path.lstat()
    try:
        observer = importlib.import_module(
            "experiments.016_generic_csl_backend.observe_compile_v3"
        )
        inventory = observer.snapshot_tree(
            path,
            max_tree_entries=WORKER_MAX_TREE_ENTRIES,
            max_tree_bytes=WORKER_MAX_TREE_BYTES,
        )
    except BaseException as error:
        raise D0R1CollectorError(
            "launcher-tmpdir-inventory-failed",
            "launcher-custody",
            "bounded symlink-safe TMPDIR inventory failed",
        ) from error
    after = path.lstat()
    if _stat_fingerprint(after) != _stat_fingerprint(before):
        raise D0R1CollectorError(
            "launcher-tmpdir-raced",
            "launcher-custody",
            "TMPDIR changed during bounded inventory",
        )
    inventory_keys = {
        "complete_tree_sha256",
        "directories",
        "entry_count",
        "file_tree_sha256",
        "files",
        "root_mode_octal",
        "total_bytes",
    }
    if (
        not isinstance(inventory, dict)
        or set(inventory) != inventory_keys
        or inventory.get("root_mode_octal") != "0700"
        or type(inventory.get("entry_count")) is not int
        or inventory["entry_count"] < 0
        or type(inventory.get("total_bytes")) is not int
        or inventory["total_bytes"] < 0
    ):
        raise D0R1CollectorError(
            "launcher-tmpdir-inventory-schema",
            "launcher-custody",
            "bounded TMPDIR inventory schema differs",
        )
    empty = inventory["entry_count"] == 0
    if require_empty and not empty:
        raise D0R1CollectorError(
            "launcher-tmpdir-not-empty",
            "launcher-custody",
            "TMPDIR is not empty before the sole compiler attempt",
        )
    return {
        **_directory_identity_record(path, resolved, before),
        "empty": empty,
        "inventory": inventory,
    }


def _sdk_sif_selection_state() -> dict[str, object]:
    sdk = FIXED_CSLC_PATH.parent
    chain = _directory_chain(sdk)
    observed: list[tuple[Path, tuple[int, int]]] = []
    try:
        for current in chain:
            info = current.lstat()
            if (
                stat.S_ISLNK(info.st_mode)
                or _is_reparse(current)
                or not stat.S_ISDIR(info.st_mode)
            ):
                raise D0R1CollectorError(
                    "sdk-sif-directory-unsafe",
                    "launcher-custody",
                    f"SDK directory chain is unsafe: {current}",
                )
            observed.append((current, (int(info.st_dev), int(info.st_ino))))
        before = sdk.lstat()
        if (
            f"{stat.S_IMODE(before.st_mode):04o}" != "0755"
            or int(getattr(before, "st_uid", -1)) != EXPECTED_HOST["uid"]
        ):
            raise D0R1CollectorError(
                "sdk-sif-directory-identity-mismatch",
                "launcher-custody",
                "SDK directory mode or owner differs",
            )
        if stat.S_IMODE(before.st_mode) & 0o022:
            raise D0R1CollectorError(
                "sdk-sif-directory-writable-by-others",
                "launcher-custody",
                "SDK directory is group/other writable",
            )
        flags = (
            os.O_RDONLY
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
        )
        descriptor = os.open(sdk, flags)
        try:
            opened = os.fstat(descriptor)
            if _stat_fingerprint(opened) != _stat_fingerprint(before):
                raise D0R1CollectorError(
                    "sdk-sif-directory-raced",
                    "launcher-custody",
                    "SDK directory changed before SIF enumeration",
                )
            names = os.listdir(descriptor)
            after_open = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        after = sdk.lstat()
        if _stat_fingerprint(after_open) != _stat_fingerprint(
            before
        ) or _stat_fingerprint(after) != _stat_fingerprint(before):
            raise D0R1CollectorError(
                "sdk-sif-directory-raced",
                "launcher-custody",
                "SDK directory changed during SIF enumeration",
            )
        for current, identity in observed:
            current_info = current.lstat()
            if (
                stat.S_ISLNK(current_info.st_mode)
                or _is_reparse(current)
                or not stat.S_ISDIR(current_info.st_mode)
                or (current_info.st_dev, current_info.st_ino) != identity
            ):
                raise D0R1CollectorError(
                    "sdk-sif-directory-raced",
                    "launcher-custody",
                    "SDK directory chain changed during SIF enumeration",
                )
        resolved = sdk.resolve(strict=True)
    except D0R1CollectorError:
        raise
    except OSError as error:
        raise D0R1CollectorError(
            "sdk-sif-selection-unavailable",
            "launcher-custody",
            "SDK SIF selection cannot be inspected",
        ) from error
    if resolved != sdk:
        raise D0R1CollectorError(
            "sdk-sif-directory-noncanonical",
            "launcher-custody",
            "SDK directory differs from its canonical path",
        )
    matches = [
        str(sdk / name)
        for name in sorted(names)
        if not name.startswith(".") and name.endswith(".sif")
    ]
    expected_matches = [str(FIXED_SIF_PATH)]
    if matches != expected_matches:
        raise D0R1CollectorError(
            "sdk-sif-selection-mismatch",
            "launcher-custody",
            "sdk_debug_shell does not have exactly the frozen sole SIF candidate",
        )
    return {
        "directory": _directory_identity_record(sdk, resolved, before),
        "glob_pattern": str(sdk / "*.sif"),
        "matches": matches,
        "selected_path": str(FIXED_SIF_PATH),
    }


def _launcher_state(
    run_root: Path,
    environment: dict[str, str],
    phase: str,
) -> dict[str, object]:
    if phase not in {"pre", "post"}:
        raise D0R1CollectorError(
            "launcher-custody-phase-invalid",
            "launcher-custody",
            "launcher custody phase differs",
        )
    expected = _expected_literal_environment(run_root)
    if environment != expected:
        raise D0R1CollectorError(
            "literal-environment-mismatch",
            "environment",
            "launcher custody received a nonliteral environment",
        )
    return {
        "sdk_sif_selection": _sdk_sif_selection_state(),
        "tmpdir": _bounded_tmpdir_state(
            Path(environment["TMPDIR"]),
            run_root=run_root,
            require_empty=phase == "pre",
        ),
    }


def _launcher_custody_requirements_satisfied(
    pre: object,
    post: object,
) -> bool:
    if not isinstance(pre, dict) or not isinstance(post, dict):
        return False
    if set(pre) != {"sdk_sif_selection", "tmpdir"} or set(post) != set(pre):
        return False
    pre_tmp = pre.get("tmpdir")
    post_tmp = post.get("tmpdir")
    if not isinstance(pre_tmp, dict) or not isinstance(post_tmp, dict):
        return False
    stable_tmp_keys = {
        "device",
        "inode",
        "mode_octal",
        "path",
        "resolved_path",
        "uid",
    }
    return (
        pre.get("sdk_sif_selection") == post.get("sdk_sif_selection")
        and pre_tmp.get("empty") is True
        and pre_tmp.get("mode_octal") == "0700"
        and post_tmp.get("mode_octal") == "0700"
        and all(pre_tmp.get(key) == post_tmp.get(key) for key in stable_tmp_keys)
    )


@contextmanager
def _temporary_environment(
    environment: dict[str, str],
) -> Iterator[None]:
    original = dict(os.environ)
    os.environ.clear()
    os.environ.update(environment)
    if dict(os.environ) != environment:
        os.environ.clear()
        os.environ.update(original)
        raise D0R1CollectorError(
            "literal-environment-install-failed",
            "environment",
            "exact worker environment could not be installed",
        )
    try:
        yield
    finally:
        changed = dict(os.environ) != environment
        os.environ.clear()
        os.environ.update(original)
        if changed:
            raise D0R1CollectorError(
                "literal-environment-mutated",
                "environment",
                "worker mutated the exact child environment",
            )


def _acquire_lock(path: Path) -> _HeldLock:
    if path != SHARED_LOCK_PATH:
        raise D0R1CollectorError(
            "lock-path-mismatch",
            "exclusivity",
            "shared lock path differs",
        )
    try:
        import fcntl
    except ImportError as error:
        raise D0R1CollectorError(
            "flock-unavailable",
            "exclusivity",
            "POSIX flock is unavailable",
        ) from error
    canonical_parent = _safe_directory(path.parent, create=True)
    if canonical_parent != SHARED_LOCK_PATH.parent:
        raise D0R1CollectorError(
            "lock-parent-noncanonical",
            "exclusivity",
            "shared lock parent differs from its fixed canonical path",
        )
    directory_flags = (
        os.O_RDONLY
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    try:
        parent_descriptor = os.open(canonical_parent, directory_flags)
    except OSError as error:
        raise D0R1CollectorError(
            "lock-parent-open-failed",
            "exclusivity",
            "shared lock parent cannot be opened safely",
        ) from error
    descriptor: int | None = None
    locked = False

    def discard() -> None:
        nonlocal descriptor, locked
        if descriptor is None:
            return
        if locked:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
            except BaseException:  # noqa: BLE001, S110
                pass
            locked = False
        try:
            os.close(descriptor)
        except BaseException:  # noqa: BLE001, S110
            pass
        descriptor = None

    try:
        parent_opened = os.fstat(parent_descriptor)
        parent_named = canonical_parent.lstat()
        if (
            not stat.S_ISDIR(parent_opened.st_mode)
            or (parent_opened.st_dev, parent_opened.st_ino)
            != (parent_named.st_dev, parent_named.st_ino)
            or canonical_parent.resolve(strict=True) != canonical_parent
        ):
            raise D0R1CollectorError(
                "lock-parent-raced",
                "exclusivity",
                "shared lock parent identity differs",
            )
        base_flags = (
            os.O_RDWR | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
        )
        created = False
        before: os.stat_result | None = None
        try:
            descriptor = os.open(
                path.name,
                base_flags | os.O_CREAT | os.O_EXCL,
                0o600,
                dir_fd=parent_descriptor,
            )
            created = True
        except FileExistsError:
            before = os.stat(
                path.name,
                dir_fd=parent_descriptor,
                follow_symlinks=False,
            )
            if (
                not stat.S_ISREG(before.st_mode)
                or before.st_nlink != 1
                or stat.S_IMODE(before.st_mode) != 0o600
                or not hasattr(os, "getuid")
                or before.st_uid != os.getuid()
            ):
                raise D0R1CollectorError(
                    "exclusive-lock-unsafe",
                    "exclusivity",
                    "existing shared compiler/simulator lock is unsafe",
                )
            descriptor = os.open(
                path.name,
                base_flags,
                dir_fd=parent_descriptor,
            )
        assert descriptor is not None
        opened = os.fstat(descriptor)
        if before is not None and _stat_fingerprint(opened) != _stat_fingerprint(
            before
        ):
            raise D0R1CollectorError(
                "exclusive-lock-raced",
                "exclusivity",
                "existing shared lock changed before open",
            )
        if created:
            if (
                not stat.S_ISREG(opened.st_mode)
                or opened.st_nlink != 1
                or not hasattr(os, "getuid")
                or opened.st_uid != os.getuid()
            ):
                raise D0R1CollectorError(
                    "exclusive-lock-unsafe",
                    "exclusivity",
                    "new shared compiler/simulator lock is unsafe",
                )
            os.fchmod(descriptor, 0o600)
            opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
            or stat.S_IMODE(opened.st_mode) != 0o600
            or not hasattr(os, "getuid")
            or opened.st_uid != os.getuid()
        ):
            raise D0R1CollectorError(
                "exclusive-lock-unsafe",
                "exclusivity",
                "shared compiler/simulator lock is unsafe",
            )
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        locked = True
        opened = os.fstat(descriptor)
        named = os.stat(
            path.name,
            dir_fd=parent_descriptor,
            follow_symlinks=False,
        )
        lexical_named = path.lstat()
        if (
            _stat_fingerprint(named) != _stat_fingerprint(opened)
            or _stat_fingerprint(lexical_named) != _stat_fingerprint(opened)
            or path.resolve(strict=True) != path
        ):
            raise D0R1CollectorError(
                "exclusive-lock-raced",
                "exclusivity",
                "shared compiler/simulator lock identity changed",
            )
    except BlockingIOError as error:
        discard()
        raise D0R1CollectorError(
            "exclusive-lock-busy",
            "exclusivity",
            "shared compiler/simulator lock is held",
        ) from error
    except D0R1CollectorError:
        discard()
        raise
    except OSError as error:
        discard()
        raise D0R1CollectorError(
            "exclusive-lock-failed",
            "exclusivity",
            "shared compiler/simulator lock cannot be acquired",
        ) from error
    except BaseException:
        discard()
        raise
    finally:
        try:
            os.close(parent_descriptor)
        except BaseException as error:
            discard()
            raise D0R1CollectorError(
                "lock-parent-close-failed",
                "exclusivity",
                "shared lock parent descriptor could not be closed",
            ) from error
    assert descriptor is not None
    acquired_identity = _stat_fingerprint(opened)
    released = False

    def release() -> None:
        nonlocal released
        if released:
            return
        released = True
        first_error: BaseException | None = None
        try:
            current = path.lstat()
            if (
                _stat_fingerprint(current) != acquired_identity
                or path.resolve(strict=True) != path
            ):
                first_error = OSError("lock identity changed before release")
        except BaseException as error:  # noqa: BLE001
            first_error = error
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        except BaseException as error:  # noqa: BLE001
            if first_error is None:
                first_error = error
        try:
            os.close(descriptor)
        except BaseException as error:  # noqa: BLE001
            if first_error is None:
                first_error = error
        if first_error is not None:
            raise first_error

    return _HeldLock(
        descriptor=descriptor,
        record={
            "acquired": True,
            "mode_octal": "0600",
            "observation_window": (
                "acquired-before-pre-census-released-after-post-census-"
                "and-monitor-stop-before-receipt"
            ),
            "path": str(path),
            "release_attempted": False,
            "release_completed": False,
            "release_error_type": None,
            "release_result": "pending",
            "shared_across_campaigns": True,
        },
        release=release,
    )


def _load_g1l_verifier() -> object:
    return importlib.import_module("tools.verify_exp016_g1l_host_qualification_receipt")


def _g1l_evidence() -> tuple[dict[str, object], str]:
    receipt_raw, _receipt_identity = _read_file(
        G1L_RECEIPT_PATH,
        maximum=MAX_JSON_EVIDENCE_BYTES,
        expected_sha256=G1L_RECEIPT_SHA256,
        expected_modes=frozenset({"0600"}),
    )
    sidecar_raw, _sidecar_identity = _read_file(
        G1L_SIDECAR_PATH,
        maximum=4096,
        expected_sha256=G1L_SIDECAR_SHA256,
        expected_modes=frozenset({"0600"}),
    )
    claim_raw, _claim_identity = _read_file(
        G1L_CLAIM_PATH,
        maximum=4096,
        expected_sha256=G1L_CLAIM_SHA256,
        expected_modes=frozenset({"0600"}),
    )
    if sidecar_raw != (f"{G1L_RECEIPT_SHA256}  exp016-g1l-receipt.json\n").encode(
        "ascii"
    ):
        raise D0R1CollectorError(
            "g1l-sidecar-mismatch",
            "g1l",
            "qualified G1-L sidecar differs",
        )
    if claim_raw != b"waferqeq-exp016-g1l-attempt-v1 run-001\n":
        raise D0R1CollectorError(
            "g1l-claim-mismatch",
            "g1l",
            "qualified G1-L attempt claim differs",
        )
    try:
        result = _load_g1l_verifier().verify_receipt_artifacts(
            G1L_RECEIPT_PATH,
            G1L_SIDECAR_PATH,
            same_host=True,
        )
    except Exception as error:
        raise D0R1CollectorError(
            "g1l-live-verification-failed",
            "g1l",
            f"qualified G1-L verifier failed: {_bounded_exception_type(error)}",
        ) from error
    result_hash = _sha(_canonical(result) + b"\n")
    if (
        result_hash != G1L_LIVE_VERIFICATION_SHA256
        or result.get("advances_to_d0") is not True
        or result.get("g1l_qualified") is not True
        or result.get("status") != "verified-qualified"
    ):
        raise D0R1CollectorError(
            "g1l-live-verification-mismatch",
            "g1l",
            "qualified G1-L live result differs",
        )
    receipt = _strict_json(receipt_raw, "qualified G1-L receipt")
    external = receipt.get("external_tcb")
    if not isinstance(external, dict):
        raise D0R1CollectorError(
            "g1l-external-tcb-absent",
            "g1l",
            "qualified G1-L external TCB is absent",
        )
    external_digest = _sha(_canonical(external))
    if external_digest != G1L_EXTERNAL_TCB_SHA256:
        raise D0R1CollectorError(
            "g1l-external-tcb-mismatch",
            "g1l",
            "qualified G1-L external TCB object hash differs",
        )
    return (
        {
            "claim_path": str(G1L_CLAIM_PATH),
            "claim_sha256": G1L_CLAIM_SHA256,
            "live_verification_result": result,
            "live_verification_sha256": result_hash,
            "qualified": True,
            "receipt_path": str(G1L_RECEIPT_PATH),
            "receipt_sha256": G1L_RECEIPT_SHA256,
            "run_name": "run-001",
            "sidecar_path": str(G1L_SIDECAR_PATH),
            "sidecar_sha256": G1L_SIDECAR_SHA256,
            "status": "verified-qualified",
        },
        external_digest,
    )


def _expected_external_tcb() -> list[dict[str, object]]:
    sdk = FIXED_CSLC_PATH.parent
    records = [
        {
            "mode_octal": "0755",
            "path": str(FIXED_APPTAINER_PATH),
            "resolved_path": str(FIXED_APPTAINER_PATH),
            "role": "apptainer",
            "sha256": APPTAINER_SHA256,
            "size_bytes": APPTAINER_SIZE_BYTES,
        },
        {
            "mode_octal": "0755",
            "path": str(FIXED_CSLC_PATH),
            "resolved_path": str(FIXED_CSLC_PATH),
            "role": "cslc",
            "sha256": CSLC_SHA256,
            "size_bytes": CSLC_SIZE_BYTES,
        },
        {
            "mode_octal": "0755",
            "path": str(FIXED_HOST_BASH_PATH),
            "resolved_path": str(FIXED_HOST_BASH_PATH),
            "role": "host_bash",
            "sha256": HOST_BASH_SHA256,
            "size_bytes": HOST_BASH_SIZE_BYTES,
        },
        {
            "mode_octal": "0755",
            "path": str(FIXED_HOST_DIRNAME_PATH),
            "resolved_path": str(FIXED_HOST_DIRNAME_PATH),
            "role": "host_dirname",
            "sha256": HOST_DIRNAME_SHA256,
            "size_bytes": HOST_DIRNAME_SIZE_BYTES,
        },
        {
            "mode_octal": "0755",
            "path": str(FIXED_HOST_ENV_PATH),
            "resolved_path": str(FIXED_HOST_ENV_PATH),
            "role": "host_env",
            "sha256": HOST_ENV_SHA256,
            "size_bytes": HOST_ENV_SIZE_BYTES,
        },
        {
            "mode_octal": "0755",
            "path": str(FIXED_HOST_REALPATH_PATH),
            "resolved_path": str(FIXED_HOST_REALPATH_PATH),
            "role": "host_realpath",
            "sha256": HOST_REALPATH_SHA256,
            "size_bytes": HOST_REALPATH_SIZE_BYTES,
        },
        {
            "mode_octal": "0755",
            "path": str(FIXED_HOST_TR_PATH),
            "resolved_path": str(FIXED_HOST_TR_PATH),
            "role": "host_tr",
            "sha256": HOST_TR_SHA256,
            "size_bytes": HOST_TR_SIZE_BYTES,
        },
        {
            "mode_octal": "0755",
            "path": str(sdk / "cs_python"),
            "resolved_path": str(sdk / "cs_python"),
            "role": "cs_python",
            "sha256": (
                "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
            ),
            "size_bytes": 881,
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
            "path": str(sdk / "sdk_debug_shell"),
            "resolved_path": str(sdk / "sdk_debug_shell"),
            "role": "sdk_debug_shell",
            "sha256": (
                "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
            ),
            "size_bytes": 2_054,
        },
        {
            "mode_octal": "0755",
            "path": str(FIXED_SIF_PATH),
            "resolved_path": str(FIXED_SIF_PATH),
            "role": "sdk_sif",
            "sha256": SIF_SHA256,
            "size_bytes": SIF_SIZE_BYTES,
        },
        {
            "link_text": "apptainer",
            "mode_octal": "0755",
            "path": "/usr/bin/singularity",
            "resolved_path": "/usr/bin/apptainer",
            "role": "singularity_alias",
            "sha256": APPTAINER_SHA256,
            "size_bytes": APPTAINER_SIZE_BYTES,
        },
        {
            "mode_octal": "0755",
            "path": str(FIXED_VERSION_PROBE_PATH),
            "resolved_path": str(FIXED_VERSION_PROBE_PATH),
            "role": "version_probe",
            "sha256": VERSION_PROBE_SHA256,
            "size_bytes": VERSION_PROBE_SIZE_BYTES,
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
    return sorted(records, key=lambda item: str(item["role"]))


def _external_tcb(runtime: object) -> list[dict[str, object]]:
    for name in ("bash", "dirname", "realpath", "singularity", "tr"):
        predecessor = FIXED_CSLC_PATH.parent / name
        try:
            predecessor.lstat()
        except FileNotFoundError:
            continue
        except OSError as error:
            raise D0R1CollectorError(
                "launcher-path-predecessor-unreadable",
                "external-tcb",
                f"earlier SDK {name} path cannot be inspected",
            ) from error
        raise D0R1CollectorError(
            "launcher-path-shadowed",
            "external-tcb",
            f"SDK directory shadows the qualified {name} executable",
        )
    expected = _expected_external_tcb()
    logical_roles = {"in_sif_cslc_driver", "in_sif_python"}
    for record in expected:
        role = str(record["role"])
        if role in logical_roles:
            continue
        path = Path(str(record["path"]))
        alias_before: os.stat_result | None = None
        if role == "singularity_alias":
            try:
                alias_before = path.lstat()
                link_text = os.readlink(path)
                resolved_alias = path.resolve(strict=True)
            except OSError as error:
                raise D0R1CollectorError(
                    "singularity-alias-unavailable",
                    "external-tcb",
                    "singularity alias cannot be inspected",
                ) from error
            if (
                not stat.S_ISLNK(alias_before.st_mode)
                or alias_before.st_nlink != 1
                or link_text != record["link_text"]
                or str(resolved_alias) != record["resolved_path"]
            ):
                raise D0R1CollectorError(
                    "singularity-alias-mismatch",
                    "external-tcb",
                    "singularity alias custody differs",
                )
        try:
            identity = runtime._hash_file_identity(
                path,
                expected_size=record["size_bytes"],
                expected_sha256=record["sha256"],
                expected_mode_octal=record["mode_octal"],
                follow_final_symlink=(role == "singularity_alias"),
                maximum=max(int(record["size_bytes"]), 1),
            )
        except Exception as error:
            raise D0R1CollectorError(
                "external-tcb-mismatch",
                "external-tcb",
                f"external TCB differs: {role}",
            ) from error
        if identity.get("resolved_path") != record["resolved_path"]:
            raise D0R1CollectorError(
                "external-tcb-resolution",
                "external-tcb",
                f"external TCB resolution differs: {role}",
            )
        if alias_before is not None:
            try:
                alias_after = path.lstat()
                link_text_after = os.readlink(path)
            except OSError as error:
                raise D0R1CollectorError(
                    "singularity-alias-raced",
                    "external-tcb",
                    "singularity alias disappeared during capture",
                ) from error
            if (
                _stat_fingerprint(alias_after) != _stat_fingerprint(alias_before)
                or link_text_after != record["link_text"]
                or str(path.resolve(strict=True)) != record["resolved_path"]
            ):
                raise D0R1CollectorError(
                    "singularity-alias-raced",
                    "external-tcb",
                    "singularity alias changed during capture",
                )
    return expected


def _load_worker() -> Callable[..., object]:
    return importlib.import_module(
        "experiments.016_generic_csl_backend.compile_development"
    ).run_development_compile


def _load_inventory() -> Callable[..., dict[str, object]]:
    observer = importlib.import_module(
        "experiments.016_generic_csl_backend.observe_compile_v3"
    )

    def inventory(
        run_root: Path,
        *,
        max_tree_entries: int,
        max_tree_bytes: int,
    ) -> dict[str, object]:
        try:
            tree = observer.snapshot_tree(
                run_root,
                max_tree_entries=max_tree_entries,
                max_tree_bytes=max_tree_bytes,
            )
        except Exception as error:
            raise D0R1CollectorError(
                "worker-tree-invalid",
                "worker-tree",
                (f"bounded worker inventory failed: {_bounded_exception_type(error)}"),
            ) from error
        files = tree.get("files")
        directories = tree.get("directories")
        if not isinstance(files, list) or not isinstance(directories, list):
            raise D0R1CollectorError(
                "worker-tree-schema",
                "worker-tree",
                "bounded worker inventory schema differs",
            )
        top_files = {
            str(item.get("path"))
            for item in files
            if isinstance(item, dict) and "/" not in str(item.get("path"))
        }
        top_directories = {
            str(item.get("path"))
            for item in directories
            if isinstance(item, dict) and "/" not in str(item.get("path"))
        }
        if top_files != {RAW_WORKER_RECEIPT_NAME} or top_directories != {
            "source-package"
        }:
            raise D0R1CollectorError(
                "worker-tree-top-level",
                "worker-tree",
                "development worker top-level inventory differs",
            )
        return tree

    return inventory


def _load_importer() -> Callable[..., dict[str, object]]:
    return importlib.import_module(
        "experiments.016_generic_csl_backend.observe_compile_v3"
    ).build_observation


def _normalize_monitor(record: dict[str, object]) -> dict[str, object]:
    anomalies: list[object] = list(record.get("read_errors", []))
    anomalies.extend(record.get("unexpected", []))
    if record.get("unexpected_overflow") is True:
        anomalies.append("unexpected-overflow")
    complete = (
        record.get("thread_terminated") is True
        and record.get("interval_milliseconds") == 50
        and type(record.get("sample_count")) is int
        and record["sample_count"] > 0
        and anomalies == []
    )
    return {
        "anomalies": anomalies,
        "complete": complete,
        "interval_milliseconds": 50,
        "sample_count": record.get("sample_count", 0),
        "started_before_processes": True,
        "stopped_after_processes": True,
    }


def _monitor_ok(record: object) -> bool:
    return (
        isinstance(record, dict)
        and record.get("complete") is True
        and type(record.get("sample_count")) is int
        and record["sample_count"] > 0
        and record.get("anomalies") == []
        and record.get("interval_milliseconds") == 50
    )


def _default_hooks() -> _Hooks:
    runtime = importlib.import_module("tools.run_exp016_g1l_host_qualification")
    contract = _contract_module()
    return _Hooks(
        create_attempt=_create_attempt,
        platform_ok=lambda: os.name == "posix" and sys.platform.startswith("linux"),
        load_contract=_load_frozen_contract,
        acquire_lock=_acquire_lock,
        census=runtime._process_census,
        unexpected=runtime._unexpected_same_uid,
        descendants=runtime._descendant_pids,
        monitor_factory=runtime._ProcessExclusivityMonitor,
        forbidden_environment=runtime._forbidden_environment,
        network_state=runtime._network_state,
        source_and_gates=_source_and_gates,
        g1l=_g1l_evidence,
        host=runtime._host_identity,
        external_tcb=lambda: _external_tcb(runtime),
        launcher_state=_launcher_state,
        controls_post=_verify_control_bindings,
        validate_receipt=contract.validate_receipt,
        worker=_load_worker(),
        inventory_worker_tree=_load_inventory(),
        importer=_load_importer(),
    )


def _raw_worker_receipt(
    worker_root: Path,
) -> dict[str, object] | None:
    path = worker_root / RAW_WORKER_RECEIPT_NAME
    try:
        raw, identity = _read_file(
            path,
            maximum=WORKER_MAX_RECEIPT_BYTES,
            expected_modes=frozenset({"0600"}),
        )
    except D0R1CollectorError:
        return None
    record: dict[str, object] | None = None
    canonical = False
    try:
        record = _strict_json(raw, "development compile receipt")
        canonical = True
    except D0R1CollectorError:
        pass
    return {
        "canonical": canonical,
        "mode_octal": identity["mode_octal"],
        "path": RAW_WORKER_RECEIPT_NAME,
        "payload_b64": base64.b64encode(raw).decode("ascii"),
        "record": record,
        "sha256": identity["sha256"],
        "size_bytes": identity["size_bytes"],
    }


def _worker_stream_bytes(
    value: object,
    *,
    context: str,
) -> bytes:
    if not isinstance(value, dict) or set(value) != {
        "captured_base64",
        "captured_bytes",
        "sha256",
        "total_bytes",
        "truncated",
    }:
        raise D0R1CollectorError(
            "worker-stream-schema",
            "worker",
            f"{context} stream schema differs",
        )
    encoded = value["captured_base64"]
    if not isinstance(encoded, str) or not encoded.isascii():
        raise D0R1CollectorError(
            "worker-stream-schema",
            "worker",
            f"{context} stream is not ASCII",
        )
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise D0R1CollectorError(
            "worker-stream-schema",
            "worker",
            f"{context} stream base64 is invalid",
        ) from error
    captured = value["captured_bytes"]
    total = value["total_bytes"]
    digest = value["sha256"]
    if (
        type(captured) is not int
        or type(total) is not int
        or captured < 0
        or total < 0
        or captured > WORKER_MAX_STREAM_BYTES
        or total > WORKER_MAX_STREAM_BYTES
        or value["truncated"] is not False
        or len(payload) != captured
        or captured != total
        or base64.b64encode(payload).decode("ascii") != encoded
        or not isinstance(digest, str)
        or HEX64.fullmatch(digest) is None
        or _sha(payload) != digest
    ):
        raise D0R1CollectorError(
            "worker-stream-invalid",
            "worker",
            f"{context} stream is incomplete or inconsistent",
        )
    return payload


def _worker_identity(
    value: object,
    *,
    context: str,
) -> dict[str, object]:
    required = {
        "available",
        "device",
        "error",
        "inode",
        "mtime_ns",
        "sha256",
        "size_bytes",
    }
    if not isinstance(value, dict) or set(value) != required:
        raise D0R1CollectorError(
            "worker-identity-schema",
            "worker",
            f"{context} identity schema differs",
        )
    if value["available"] is not True or value["error"] is not None:
        raise D0R1CollectorError(
            "worker-identity-invalid",
            "worker",
            f"{context} identity is unavailable",
        )
    for name in ("device", "inode", "mtime_ns", "size_bytes"):
        if type(value[name]) is not int or value[name] < 0:
            raise D0R1CollectorError(
                "worker-identity-invalid",
                "worker",
                f"{context}.{name} is invalid",
            )
    digest = value["sha256"]
    if not isinstance(digest, str) or HEX64.fullmatch(digest) is None:
        raise D0R1CollectorError(
            "worker-identity-invalid",
            "worker",
            f"{context} digest is invalid",
        )
    return value


def _process_record(
    raw: object,
    *,
    argv: list[str],
    cwd: Path,
    executable: Path,
    environment_sha256: str,
    expected_outcome: str,
) -> dict[str, object]:
    required = {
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
    }
    if not isinstance(raw, dict) or set(raw) != required:
        raise D0R1CollectorError(
            "worker-process-schema",
            "worker",
            "worker process schema differs",
        )
    for name in (
        "capture_complete",
        "group_termination_attempted",
        "output_limit_exceeded",
        "timed_out",
    ):
        if type(raw[name]) is not bool:
            raise D0R1CollectorError(
                "worker-process-schema",
                "worker",
                f"worker process {name} is not boolean",
            )
    if (
        type(raw["duration_ns"]) is not int
        or raw["duration_ns"] < 0
        or not isinstance(raw["started_utc"], str)
        or not raw["started_utc"].endswith("Z")
        or not isinstance(raw["ended_utc"], str)
        or not raw["ended_utc"].endswith("Z")
        or not isinstance(raw["group_termination_result"], str)
        or not raw["group_termination_result"]
    ):
        raise D0R1CollectorError(
            "worker-process-schema",
            "worker",
            "worker process metadata differs",
        )
    _worker_stream_bytes(raw["stdout"], context="stdout")
    _worker_stream_bytes(raw["stderr"], context="stderr")
    exit_status = raw["exit_status"]
    clean = (
        raw["capture_complete"] is True
        and raw["group_termination_attempted"] is False
        and raw["group_termination_result"] == "not-needed"
        and raw["output_limit_exceeded"] is False
        and raw["timed_out"] is False
    )
    if (
        not clean
        or type(exit_status) is not int
        or (expected_outcome == WORKER_SUCCESS_OUTCOME and exit_status != 0)
        or (expected_outcome == WORKER_FAILURE_OUTCOME and exit_status <= 0)
        or expected_outcome not in WORKER_OUTCOMES
    ):
        raise D0R1CollectorError(
            "worker-process-outcome",
            "worker",
            "worker process does not match its declared outcome",
        )
    return {
        "argv": argv,
        "capture_complete": raw["capture_complete"],
        "cwd": str(cwd),
        "duration_ns": raw["duration_ns"],
        "ended_utc": raw["ended_utc"],
        "environment_sha256": environment_sha256,
        "executable": str(executable),
        "exit_status": exit_status,
        "group_termination_attempted": raw["group_termination_attempted"],
        "group_termination_result": raw["group_termination_result"],
        "interruption_signal": None,
        "output_limit_exceeded": raw["output_limit_exceeded"],
        "started_utc": raw["started_utc"],
        "stderr": raw["stderr"],
        "stdout": raw["stdout"],
        "timed_out": raw["timed_out"],
    }


def _worker_version_record(
    receipt: dict[str, object],
) -> dict[str, object]:
    compiler = receipt.get("compiler")
    if not isinstance(compiler, dict) or set(compiler) != {
        "compile_launcher",
        "version_probe",
    }:
        raise D0R1CollectorError(
            "worker-receipt-schema",
            "worker",
            "worker compiler record differs",
        )
    launcher = compiler["compile_launcher"]
    launcher_keys = {
        "identity_after_compile",
        "identity_after_probe",
        "identity_before",
        "requested_path",
        "resolved_path",
    }
    if not isinstance(launcher, dict) or set(launcher) != launcher_keys:
        raise D0R1CollectorError(
            "worker-receipt-schema",
            "worker",
            "compile launcher record differs",
        )
    launcher_identities = [
        _worker_identity(
            launcher[name],
            context=f"compile launcher {name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    ]
    if (
        launcher["requested_path"] != str(FIXED_CSLC_PATH)
        or launcher["resolved_path"] != str(FIXED_CSLC_PATH)
        or launcher_identities[0] != launcher_identities[1]
        or launcher_identities[0] != launcher_identities[2]
        or launcher_identities[0]["sha256"] != CSLC_SHA256
        or launcher_identities[0]["size_bytes"] != CSLC_SIZE_BYTES
    ):
        raise D0R1CollectorError(
            "worker-compiler-identity",
            "worker",
            "compile launcher identity differs",
        )
    version = compiler["version_probe"]
    version_keys = {
        "host_launcher_argv",
        "identity_after_compile",
        "identity_after_probe",
        "identity_before",
        "internal_target_path",
        "process",
        "requested_path",
        "resolved_path",
        "target_argv",
    }
    if not isinstance(version, dict) or set(version) != version_keys:
        raise D0R1CollectorError(
            "worker-receipt-schema",
            "worker",
            "version probe record differs",
        )
    probe_identities = [
        _worker_identity(
            version[name],
            context=f"version probe {name}",
        )
        for name in (
            "identity_before",
            "identity_after_probe",
            "identity_after_compile",
        )
    ]
    if (
        version["host_launcher_argv"] != WORKER_VERSION_PROBE_ARGV
        or version["requested_path"] != str(FIXED_VERSION_PROBE_PATH)
        or version["resolved_path"] != str(FIXED_VERSION_PROBE_PATH)
        or version["internal_target_path"] != CSLC_DRIVER_INTERNAL_PATH
        or version["target_argv"]
        != [
            CSLC_DRIVER_INTERNAL_PATH,
            *FIXED_VERSION_PROBE_ARGUMENTS,
        ]
        or probe_identities[0] != probe_identities[1]
        or probe_identities[0] != probe_identities[2]
        or probe_identities[0]["sha256"] != VERSION_PROBE_SHA256
        or probe_identities[0]["size_bytes"] != VERSION_PROBE_SIZE_BYTES
    ):
        raise D0R1CollectorError(
            "worker-version-identity",
            "worker",
            "version probe identity differs",
        )
    return version


def _worker_source_records(
    value: object,
) -> list[dict[str, object]]:
    if not isinstance(value, list):
        raise D0R1CollectorError(
            "worker-source-schema",
            "worker",
            "source closure files are not a list",
        )
    records: list[dict[str, object]] = []
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, dict) or set(item) != {
            "path",
            "sha256",
            "size_bytes",
        }:
            raise D0R1CollectorError(
                "worker-source-schema",
                "worker",
                "source closure file differs",
            )
        path = _safe_relative(
            item["path"],
            context="source closure file",
        )
        digest = item["sha256"]
        size = item["size_bytes"]
        if (
            path in seen
            or not isinstance(digest, str)
            or HEX64.fullmatch(digest) is None
            or type(size) is not int
            or size < 0
        ):
            raise D0R1CollectorError(
                "worker-source-schema",
                "worker",
                "source closure file is invalid",
            )
        seen.add(path)
        records.append(
            {
                "path": path,
                "sha256": digest,
                "size_bytes": size,
            }
        )
    if records != sorted(
        records,
        key=lambda item: str(item["path"]),
    ):
        raise D0R1CollectorError(
            "worker-source-schema",
            "worker",
            "source closure files are not path-sorted",
        )
    return records


def _validate_worker_source(source: object) -> dict[str, object]:
    required = {
        "closure_sha256",
        "device_program_sha256",
        "files",
        "image_sha256",
        "package_bytes",
        "package_manifest_sha256",
        "package_tree_sha256",
    }
    if not isinstance(source, dict) or set(source) != required:
        raise D0R1CollectorError(
            "worker-source-schema",
            "worker",
            "worker source record differs",
        )
    records = _worker_source_records(source["files"])
    for name in (
        "closure_sha256",
        "device_program_sha256",
        "image_sha256",
        "package_manifest_sha256",
        "package_tree_sha256",
    ):
        if not isinstance(source[name], str) or HEX64.fullmatch(source[name]) is None:
            raise D0R1CollectorError(
                "worker-source-schema",
                "worker",
                f"worker source {name} is invalid",
            )
    if (
        source["closure_sha256"] != _sha(_canonical(records))
        or type(source["package_bytes"]) is not int
        or source["package_bytes"] < 0
    ):
        raise D0R1CollectorError(
            "worker-source-binding",
            "worker",
            "source closure digest or byte count differs",
        )
    return source


def _capture_worker_receipt(
    worker_result: object,
    worker_root: Path,
    environment_sha256: str,
    worker_control: object,
) -> _WorkerCapture:
    evidence = _raw_worker_receipt(worker_root)
    if (
        evidence is None
        or evidence["canonical"] is not True
        or not isinstance(evidence["record"], dict)
    ):
        raise D0R1CollectorError(
            "worker-receipt-noncanonical",
            "worker",
            "worker did not retain a canonical safe receipt",
        )
    receipt = evidence["record"]
    assert isinstance(receipt, dict)
    if (
        set(receipt) != WORKER_RECEIPT_KEYS
        or receipt.get("receipt_schema") != WORKER_RECEIPT_SCHEMA
        or receipt.get("receipt_version") != WORKER_RECEIPT_VERSION
        or receipt.get("outcome") not in WORKER_OUTCOMES
        or receipt.get("trust") != WORKER_TRUST
    ):
        raise D0R1CollectorError(
            "worker-receipt-boundary",
            "worker",
            "worker receipt schema, outcome, or trust differs",
        )
    expected_wrapper = None
    if isinstance(worker_control, dict):
        expected_wrapper = {
            name: worker_control.get(name) for name in ("path", "sha256", "size_bytes")
        }
    if receipt.get("wrapper") != expected_wrapper:
        raise D0R1CollectorError(
            "worker-wrapper-binding",
            "worker",
            "worker wrapper binding differs",
        )
    raw_path = worker_root / RAW_WORKER_RECEIPT_NAME
    try:
        result_root = Path(worker_result.run_root)
        result_receipt = Path(worker_result.receipt_path)
    except (AttributeError, TypeError) as error:
        raise D0R1CollectorError(
            "worker-result-schema",
            "worker",
            "worker result schema differs",
        ) from error
    outcome = str(receipt["outcome"])
    expected_status = 0 if outcome == WORKER_SUCCESS_OUTCOME else 1
    if (
        result_root != worker_root
        or result_receipt != raw_path
        or getattr(worker_result, "receipt_sha256", None) != evidence["sha256"]
        or getattr(worker_result, "outcome", None) != outcome
        or getattr(worker_result, "wrapper_exit_status", None) != expected_status
    ):
        raise D0R1CollectorError(
            "worker-result-mismatch",
            "worker",
            "worker result and canonical receipt differ",
        )
    invocation = receipt.get("invocation")
    if not isinstance(invocation, dict) or set(invocation) != {
        "argv",
        "limits",
        "process",
        "shell",
        "working_directory",
    }:
        raise D0R1CollectorError(
            "worker-receipt-schema",
            "worker",
            "compile invocation schema differs",
        )
    if (
        invocation["argv"] != WORKER_COMPILE_ARGV
        or invocation["shell"] is not False
        or invocation["working_directory"] != "source-package"
        or invocation["limits"]
        != {
            "max_stream_bytes_per_stream": WORKER_MAX_STREAM_BYTES,
            "max_tree_bytes": WORKER_MAX_TREE_BYTES,
            "max_tree_entries": WORKER_MAX_TREE_ENTRIES,
            "timeout_seconds": WORKER_TIMEOUT_SECONDS,
        }
    ):
        raise D0R1CollectorError(
            "worker-invocation-mismatch",
            "worker",
            "compile invocation differs",
        )
    version = _worker_version_record(receipt)
    package_root = worker_root / "source-package"
    compile_process = _process_record(
        invocation["process"],
        argv=WORKER_COMPILE_ARGV,
        cwd=package_root,
        executable=FIXED_CSLC_PATH,
        environment_sha256=environment_sha256,
        expected_outcome=outcome,
    )
    version_process = _process_record(
        version["process"],
        argv=WORKER_VERSION_PROBE_ARGV,
        cwd=package_root,
        executable=FIXED_VERSION_PROBE_PATH,
        environment_sha256=environment_sha256,
        expected_outcome=WORKER_SUCCESS_OUTCOME,
    )
    version_stdout = _worker_stream_bytes(
        version["process"]["stdout"],
        context="version stdout",
    )
    version_stderr = _worker_stream_bytes(
        version["process"]["stderr"],
        context="version stderr",
    )
    if (
        version_stdout != EXPECTED_VERSION_PROBE_STDOUT
        or version_stderr != b""
        or version_process["ended_utc"] > compile_process["started_utc"]
    ):
        raise D0R1CollectorError(
            "worker-process-order",
            "worker",
            "version probe bytes or process order differ",
        )
    source = _validate_worker_source(receipt.get("source"))
    integrity = receipt.get("integrity")
    if not isinstance(integrity, dict) or set(integrity) != {
        "compiler_unchanged",
        "compiler_version_probe_unchanged",
        "package_integrity_error",
        "package_tree_sha256_after",
        "source_closure_sha256_after",
        "source_package_unchanged",
        "source_unchanged",
    }:
        raise D0R1CollectorError(
            "worker-integrity-schema",
            "worker",
            "worker integrity schema differs",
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
        raise D0R1CollectorError(
            "worker-integrity-failed",
            "worker",
            "worker compiler/source/package integrity differs",
        )
    if not isinstance(receipt.get("host"), dict):
        raise D0R1CollectorError(
            "worker-receipt-schema",
            "worker",
            "worker host claim is not an object",
        )
    output = receipt.get("compiled_output")
    if not isinstance(output, dict) or set(output) != {
        "exists",
        "files",
        "integrity_error",
        "relative_root",
        "total_bytes",
        "tree_sha256",
        "valid",
    }:
        raise D0R1CollectorError(
            "worker-output-schema",
            "worker",
            "compiled output schema differs",
        )
    return _WorkerCapture(
        raw=base64.b64decode(
            str(evidence["payload_b64"]),
            validate=True,
        ),
        raw_evidence=evidence,
        receipt=receipt,
        processes={
            "compile": compile_process,
            "version_probe": version_process,
        },
        outcome=outcome,
    )


OBSERVER_INVOCATION_PROFILE: Final = {
    "interpreter_identity_authenticated": False,
    "mode": "library-call",
    "network_used": False,
    "package_init_executed": False,
    "read_only": True,
    "subprocess_used": False,
}


def _tree_file_records(
    value: object,
) -> list[dict[str, object]]:
    if not isinstance(value, list):
        raise D0R1CollectorError(
            "worker-tree-schema",
            "worker-tree",
            "worker tree files are not an array",
        )
    records: list[dict[str, object]] = []
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, dict) or set(item) != {
            "mode_octal",
            "path",
            "sha256",
            "size_bytes",
        }:
            raise D0R1CollectorError(
                "worker-tree-schema",
                "worker-tree",
                "worker tree file record differs",
            )
        path = _safe_relative(
            item["path"],
            context="worker tree file",
        )
        mode = item["mode_octal"]
        digest = item["sha256"]
        size = item["size_bytes"]
        if (
            path in seen
            or not isinstance(mode, str)
            or re.fullmatch(r"0[0-7]{3}", mode) is None
            or not isinstance(digest, str)
            or HEX64.fullmatch(digest) is None
            or type(size) is not int
            or size < 0
        ):
            raise D0R1CollectorError(
                "worker-tree-schema",
                "worker-tree",
                "worker tree file record is invalid",
            )
        seen.add(path)
        records.append(dict(item))
    if records != sorted(
        records,
        key=lambda item: str(item["path"]),
    ):
        raise D0R1CollectorError(
            "worker-tree-order",
            "worker-tree",
            "worker tree files are not path-sorted",
        )
    return records


def _tree_directory_records(
    value: object,
) -> list[dict[str, object]]:
    if not isinstance(value, list):
        raise D0R1CollectorError(
            "worker-tree-schema",
            "worker-tree",
            "worker tree directories are not an array",
        )
    records: list[dict[str, object]] = []
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, dict) or set(item) != {
            "mode_octal",
            "path",
        }:
            raise D0R1CollectorError(
                "worker-tree-schema",
                "worker-tree",
                "worker tree directory record differs",
            )
        path = _safe_relative(
            item["path"],
            context="worker tree directory",
        )
        mode = item["mode_octal"]
        if (
            path in seen
            or not isinstance(mode, str)
            or re.fullmatch(r"0[0-7]{3}", mode) is None
        ):
            raise D0R1CollectorError(
                "worker-tree-schema",
                "worker-tree",
                "worker tree directory record is invalid",
            )
        seen.add(path)
        records.append(dict(item))
    if records != sorted(
        records,
        key=lambda item: str(item["path"]),
    ):
        raise D0R1CollectorError(
            "worker-tree-order",
            "worker-tree",
            "worker tree directories are not path-sorted",
        )
    return records


def _validate_worker_tree(
    value: object,
) -> dict[str, object]:
    required = {
        "complete_tree_sha256",
        "directories",
        "entry_count",
        "file_tree_sha256",
        "files",
        "root_mode_octal",
        "total_bytes",
    }
    if not isinstance(value, dict) or set(value) != required:
        raise D0R1CollectorError(
            "worker-tree-schema",
            "worker-tree",
            "bounded worker tree schema differs",
        )
    directories = _tree_directory_records(value["directories"])
    files = _tree_file_records(value["files"])
    root_mode = value["root_mode_octal"]
    if (
        not isinstance(root_mode, str)
        or re.fullmatch(r"0[0-7]{3}", root_mode) is None
        or type(value["entry_count"]) is not int
        or value["entry_count"] != len(directories) + len(files)
        or value["entry_count"] > WORKER_MAX_TREE_ENTRIES
        or type(value["total_bytes"]) is not int
        or value["total_bytes"] != sum(int(item["size_bytes"]) for item in files)
        or value["total_bytes"] > WORKER_MAX_TREE_BYTES
    ):
        raise D0R1CollectorError(
            "worker-tree-counts",
            "worker-tree",
            "bounded worker tree count or mode differs",
        )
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
    if value["file_tree_sha256"] != _sha(_canonical(file_identity)) or value[
        "complete_tree_sha256"
    ] != _sha(_canonical(complete_identity)):
        raise D0R1CollectorError(
            "worker-tree-hash",
            "worker-tree",
            "bounded worker tree hash differs",
        )
    return value


def _worker_output_records(
    value: object,
) -> list[dict[str, object]]:
    return _worker_source_records(value)


def _bind_worker_tree(
    capture: _WorkerCapture,
    tree: object,
) -> dict[str, object]:
    validated = _validate_worker_tree(tree)
    files = validated["files"]
    directories = validated["directories"]
    assert isinstance(files, list)
    assert isinstance(directories, list)
    raw_records = [item for item in files if item["path"] == RAW_WORKER_RECEIPT_NAME]
    if (
        len(raw_records) != 1
        or raw_records[0]["mode_octal"] != "0600"
        or raw_records[0]["sha256"] != capture.raw_evidence["sha256"]
        or raw_records[0]["size_bytes"] != capture.raw_evidence["size_bytes"]
    ):
        raise D0R1CollectorError(
            "worker-tree-raw-binding",
            "worker-tree",
            "worker tree and raw receipt differ",
        )
    source = capture.receipt["source"]
    assert isinstance(source, dict)
    package_records = [
        {
            "path": str(item["path"])[len("source-package/") :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in files
        if str(item["path"]).startswith("source-package/")
        and not str(item["path"]).startswith("source-package/out/")
    ]
    manifests = [item for item in package_records if item["path"] == "manifest.json"]
    if (
        source["package_tree_sha256"] != _sha(_canonical(package_records))
        or source["package_bytes"]
        != sum(int(item["size_bytes"]) for item in package_records)
        or len(manifests) != 1
        or source["package_manifest_sha256"] != manifests[0]["sha256"]
    ):
        raise D0R1CollectorError(
            "worker-package-binding",
            "worker-tree",
            "source-package claims contradict the worker tree",
        )
    output = capture.receipt["compiled_output"]
    assert isinstance(output, dict)
    claims = _worker_output_records(output["files"])
    prefix = "source-package/out/"
    observed = [
        {
            "path": str(item["path"])[len(prefix) :],
            "sha256": item["sha256"],
            "size_bytes": item["size_bytes"],
        }
        for item in files
        if str(item["path"]).startswith(prefix)
    ]
    output_exists = any(item["path"] == "source-package/out" for item in directories)
    if output_exists:
        output_valid = (
            output["exists"] is True
            and output["valid"] is True
            and output["integrity_error"] is None
            and claims == observed
            and output["total_bytes"]
            == sum(int(item["size_bytes"]) for item in observed)
            and output["tree_sha256"] == _sha(_canonical(claims))
        )
    else:
        output_valid = (
            output["exists"] is False
            and output["valid"] is False
            and output["integrity_error"] == "compiled output directory is absent"
            and claims == []
            and observed == []
            and output["total_bytes"] == 0
            and output["tree_sha256"] is None
        )
    if (
        output["relative_root"] != "source-package/out"
        or not output_valid
        or (
            capture.outcome == WORKER_SUCCESS_OUTCOME
            and (not output_exists or not observed)
        )
    ):
        raise D0R1CollectorError(
            "worker-output-binding",
            "worker-tree",
            "compiled output claims contradict the worker tree",
        )
    return validated


def _validate_importer_record(
    value: object,
    *,
    capture: _WorkerCapture,
    tree: dict[str, object],
) -> dict[str, object]:
    if not isinstance(value, dict):
        raise D0R1CollectorError(
            "importer-schema",
            "importer",
            "v3 importer did not return an object",
        )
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
    if capture.outcome == WORKER_SUCCESS_OUTCOME:
        required = common | {"checker_tcb", "compiler_fact_import"}
        status = "accepted-compiler-success-development-observation"
    else:
        required = common | {"compile_failure"}
        status = "retained-compiler-failure-observation"
    if set(value) != required:
        raise D0R1CollectorError(
            "importer-schema",
            "importer",
            "v3 importer record fields differ",
        )
    if (
        value["observation_schema"] != OBSERVER_SCHEMA
        or value["observation_version"] != OBSERVER_VERSION
        or value["observation_status"] != status
        or value["authority"] != OBSERVER_AUTHORITY
        or value["invocation_profile"] != OBSERVER_INVOCATION_PROFILE
        or value["input_tree"] != tree
    ):
        raise D0R1CollectorError(
            "importer-binding",
            "importer",
            "v3 importer identity or input tree differs",
        )
    accepted = capture.outcome == WORKER_SUCCESS_OUTCOME
    expected_compiler_outcome = {
        "accepted_outcome": (capture.outcome if accepted else None),
        "closed_union": list(WORKER_OUTCOMES),
        "compiler_accepted": accepted,
        "rejected_outcome": (None if accepted else capture.outcome),
        "worker_outcome": capture.outcome,
    }
    if value["compiler_outcome"] != expected_compiler_outcome:
        raise D0R1CollectorError(
            "importer-outcome-binding",
            "importer",
            "v3 importer compiler outcome differs",
        )
    receipt = value["receipt"]
    if not isinstance(receipt, dict):
        raise D0R1CollectorError(
            "importer-receipt-binding",
            "importer",
            "v3 importer raw receipt identity is absent",
        )
    identity = receipt.get("receipt_identity")
    if (
        not isinstance(identity, dict)
        or identity.get("sha256") != capture.raw_evidence["sha256"]
        or identity.get("size_bytes") != capture.raw_evidence["size_bytes"]
    ):
        raise D0R1CollectorError(
            "importer-receipt-binding",
            "importer",
            "v3 importer raw receipt identity differs",
        )
    if not accepted:
        failure = value["compile_failure"]
        if (
            not isinstance(failure, dict)
            or failure.get("compiler_fact_import_emitted") is not False
            or failure.get("compiler_output_eligible") is not False
            or failure.get("reason_interpreted") is not False
            or failure.get("stderr_interpreted") is not False
            or "compiler_fact_import" in value
        ):
            raise D0R1CollectorError(
                "importer-failure-authority",
                "importer",
                "compiler failure importer granted forbidden authority",
            )
    return value


def _importer_evidence(
    record: dict[str, object],
    *,
    capture: _WorkerCapture,
    tree: dict[str, object],
    run_root: Path,
) -> dict[str, object]:
    validated = _validate_importer_record(
        record,
        capture=capture,
        tree=tree,
    )
    path = run_root / OBSERVATION_NAME
    payload = _canonical(validated) + b"\n"
    _write_exclusive(path, payload)
    raw, identity = _read_file(
        path,
        maximum=MAX_JSON_EVIDENCE_BYTES,
        expected_sha256=_sha(payload),
        expected_modes=frozenset({"0600"}),
    )
    if raw != payload:
        raise D0R1CollectorError(
            "importer-record-raced",
            "importer",
            "retained v3 importer record differs after write",
        )
    return {
        "mode_octal": identity["mode_octal"],
        "path": OBSERVATION_NAME,
        "payload_b64": base64.b64encode(raw).decode("ascii"),
        "record": validated,
        "sha256": identity["sha256"],
        "size_bytes": identity["size_bytes"],
    }


def _expected_literal_environment(
    run_root: Path,
) -> dict[str, str]:
    return {
        "APPTAINER_CACHEDIR": str(run_root / "apptainer-cache"),
        "APPTAINER_TMPDIR": str(run_root / "apptainer-tmp"),
        "CEREBRAS_INSTALL_PATH": str(FIXED_CSLC_PATH.parent),
        "HOME": str(run_root / "home"),
        "LANG": "C",
        "LC_ALL": "C",
        "PATH": f"{FIXED_CSLC_PATH.parent}:/usr/bin:/bin",
        "PYTHONHASHSEED": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONNOUSERSITE": "1",
        "PYTHONPATH": str(EXPECTED_REPOSITORY_ROOT),
        "PYTHONUTF8": "1",
        "TMPDIR": str(run_root / "tmp"),
        "TZ": "UTC",
    }


def _validate_literal_environment(
    environment: object,
    *,
    run_root: Path,
) -> dict[str, str]:
    expected = _expected_literal_environment(run_root)
    if (
        environment != expected
        or len(expected) != 15
        or any(key in expected for key in ENDPOINT_KEYS)
        or any(key.startswith(ENDPOINT_ALIAS_PREFIXES) for key in expected)
    ):
        raise D0R1CollectorError(
            "literal-environment-mismatch",
            "environment",
            "worker environment differs from the exact 15-key map",
        )
    return expected


def _blank_worker_evidence() -> dict[str, object]:
    return {
        "importer": None,
        "raw_receipt": None,
        "stage": "not-started",
        "tree": None,
        "tree_observations": [],
    }


def _pending_exclusivity(lock_record: dict[str, object]) -> dict[str, object]:
    return {
        "cleanup_verified": False,
        "lock": lock_record,
        "monitor": None,
        "post_census": [],
        "pre_census": [],
        "unexpected_post": [],
        "unexpected_pre": [],
    }


def _bounded_exception_type(error: BaseException) -> str:
    error_type = type(error).__name__
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", error_type) is None:
        return "Exception"
    return error_type


def _error_from_exception(
    error: BaseException,
) -> D0R1CollectorError:
    if isinstance(error, D0R1CollectorError):
        return error
    if isinstance(error, _CollectorSignal):
        return D0R1CollectorError(
            "collector-interrupted",
            "collector",
            "collector was interrupted",
        )
    if isinstance(error, KeyboardInterrupt):
        return D0R1CollectorError(
            "collector-interrupted",
            "collector",
            "collector was interrupted",
        )
    error_type = _bounded_exception_type(error)
    return D0R1CollectorError(
        "unexpected-collector-error",
        "collector",
        f"unexpected collector exception type: {error_type}",
    )


def _collection_error(
    code: str,
    stage: str,
    message: str,
    error: BaseException | None = None,
) -> D0R1CollectorError:
    suffix = "" if error is None else f": {_bounded_exception_type(error)}"
    return D0R1CollectorError(
        code,
        stage,
        message + suffix,
    )


def _worker_outcome_metadata(
    stage: str,
) -> tuple[int, bool]:
    if stage in {
        "importer-failed",
        "importer-record-write-failed",
        "post-import-tree-observation-failed",
        "post-import-tree-race",
        "complete-success",
        "complete-compiler-failure",
    }:
        return (
            1,
            stage
            in {
                "post-import-tree-observation-failed",
                "post-import-tree-race",
                "complete-success",
                "complete-compiler-failure",
            },
        )
    return 0, False


def _terminal_outcome(
    worker_evidence: dict[str, object],
    terminal_error: D0R1CollectorError | None,
) -> dict[str, object]:
    stage = str(worker_evidence["stage"])
    raw = worker_evidence["raw_receipt"]
    worker_outcome = None
    if (
        stage
        not in {
            "not-started",
            "worker-exception",
            "worker-receipt-invalid",
        }
        and isinstance(raw, dict)
        and isinstance(raw.get("record"), dict)
    ):
        worker_outcome = raw["record"].get("outcome")
    importer_invocations, importer_retained = _worker_outcome_metadata(stage)
    if stage == "complete-success" and terminal_error is None:
        status = PASS_STATUS
        reasons: list[str] = []
        advances = True
        facts_imported = True
        recorded = True
        output_eligible = True
    elif stage == "complete-compiler-failure" and terminal_error is None:
        status = RETAINED_FAILURE_STATUS
        reasons = ["compiler-returned-positive-exit"]
        advances = False
        facts_imported = False
        recorded = False
        output_eligible = False
    else:
        status = COLLECTION_FAILURE_STATUS
        reasons = [
            (
                terminal_error.code
                if terminal_error is not None
                else "incomplete-collection"
            )
        ]
        advances = False
        facts_imported = False
        recorded = False
        output_eligible = False
    return {
        "advances_to_f0": advances,
        "compiler_facts_imported": facts_imported,
        "compiler_observation_recorded": recorded,
        "importer_invocations": importer_invocations,
        "importer_record_retained": importer_retained,
        "next_gate": NEXT_GATE,
        "output_eligible_for_f0": output_eligible,
        "reason_codes": reasons,
        "status": status,
        "worker_outcome": worker_outcome,
    }


def _terminal_receipt(
    *,
    run_name: str,
    run_root: Path,
    claim: dict[str, object],
    started_utc: str,
    facts: dict[str, object],
    terminal_error: D0R1CollectorError | None,
) -> dict[str, object]:
    worker_evidence = facts["worker_evidence"]
    assert isinstance(worker_evidence, dict)
    outcome = _terminal_outcome(
        worker_evidence,
        terminal_error,
    )
    if outcome["status"] == RETAINED_FAILURE_STATUS and terminal_error is None:
        errors = [
            {
                "code": "compiler-returned-positive-exit",
                "message": ("target compiler returned a retained positive exit"),
                "stage": "complete-compiler-failure",
            }
        ]
    elif terminal_error is None:
        errors = []
    else:
        errors = [
            {
                "code": terminal_error.code,
                "message": terminal_error.message,
                "stage": terminal_error.stage,
            }
        ]
    return {
        "attempt": {
            "campaign_root": str(run_root),
            "campaign_root_mode_octal": "0700",
            "ended_utc": _utc_now(),
            "freshly_created": True,
            "observation_class": OBSERVATION_CLASS,
            "one_shot_claim": claim,
            "rerun_permitted": False,
            "run_name": run_name,
            "started_utc": started_utc,
        },
        "authority": dict(AUTHORITY),
        "contract": facts.get("contract"),
        "controls": facts.get("controls"),
        "environment": facts.get("environment"),
        "errors": errors,
        "exclusivity": facts.get("exclusivity"),
        "external_tcb": facts.get("external_tcb"),
        "g1l_evidence": facts.get("g1l_evidence"),
        "gates": facts.get("gates"),
        "host": facts.get("host"),
        "launcher_custody": facts.get("launcher_custody"),
        "network": facts.get("network"),
        "outcome": outcome,
        "processes": facts.get("processes"),
        "schema": RECEIPT_SCHEMA,
        "source": facts.get("source"),
        "verification": {
            "attempt_claim_retained": True,
            "independent_verification_performed_in_receipt": False,
            "independent_verification_required": True,
            "receipt_path": str(run_root / RECEIPT_NAME),
            "receipt_sidecar_path": str(run_root / SIDECAR_NAME),
            "rerun_forbidden": True,
            "terminal_receipt_retained": True,
        },
        "version": RECEIPT_VERSION,
        "worker_evidence": worker_evidence,
    }


def _persist_receipt(
    run_root: Path,
    receipt: dict[str, object],
) -> D0R1Result:
    receipt_path = run_root / RECEIPT_NAME
    sidecar_path = run_root / SIDECAR_NAME
    payload = _canonical(receipt) + b"\n"
    digest = _sha(payload)
    _write_exclusive(receipt_path, payload)
    _write_exclusive(
        sidecar_path,
        f"{digest}  {RECEIPT_NAME}\n".encode("ascii"),
    )
    status = str(receipt["outcome"]["status"])
    return D0R1Result(
        run_root=run_root,
        receipt_path=receipt_path,
        receipt_sha256=digest,
        status=status,
        exit_status=(
            0
            if status == PASS_STATUS
            else 1
            if status == RETAINED_FAILURE_STATUS
            else 2
        ),
    )


def _signal_handler(signum: int, _frame: object) -> None:
    raise _CollectorSignal(signum)


def run_d0r1_compiler_observation(
    *,
    run_name: str,
    source_tag: str,
    qualification_tag: str,
    source_gate_receipt: Path,
    source_gate_outer_result: Path,
    _evidence_root: Path = DEFAULT_EVIDENCE_ROOT,
    _hooks: _Hooks | None = None,
) -> D0R1Result:
    """Execute one fixed D0R1 target compile and retain its terminal state."""

    if _hooks is None:
        if os.name != "posix" or not sys.platform.startswith("linux"):
            raise D0R1CollectorError(
                "host-platform-mismatch",
                "preflight",
                "D0R1 is Linux-only",
            )
        hooks = _default_hooks()
    else:
        hooks = _hooks
    if not hooks.platform_ok():
        raise D0R1CollectorError(
            "host-platform-mismatch",
            "preflight",
            "D0R1 is Linux-only",
        )
    started_utc = _utc_now()
    run_root, claim = hooks.create_attempt(
        _evidence_root,
        run_name,
    )
    facts: dict[str, object] = {
        "worker_evidence": _blank_worker_evidence(),
    }
    terminal_error: D0R1CollectorError | None = None
    held_lock: _HeldLock | None = None
    monitor: object | None = None
    frozen: dict[str, object] | None = None
    controls_pre: dict[str, object] | None = None
    external_pre: list[dict[str, object]] | None = None
    environment: dict[str, str] | None = None
    launcher_pre: dict[str, object] | None = None
    g1l_external_digest: str | None = None
    worker_invocations = 0
    previous_handlers: dict[int, object] = {}
    threading = __import__("threading")
    if threading.current_thread() is threading.main_thread():
        for signum in (int(signal.SIGINT), int(signal.SIGTERM)):
            previous_handlers[signum] = signal.getsignal(signum)
            signal.signal(signum, _signal_handler)
    try:
        try:
            frozen, contract_record, controls_state = hooks.load_contract()
            records = controls_state.get("records")
            if not isinstance(records, dict):
                raise D0R1CollectorError(
                    "control-state-invalid",
                    "controls",
                    "preflight control state is absent",
                )
            controls_pre = records
            facts["contract"] = contract_record
            facts["controls"] = {
                "post": None,
                "pre": controls_pre,
                "unchanged": False,
            }
            held_lock = hooks.acquire_lock(SHARED_LOCK_PATH)
            exclusivity = _pending_exclusivity(held_lock.record)
            facts["exclusivity"] = exclusivity
            try:
                pre_census = hooks.census()
            except Exception as error:
                raise _collection_error(
                    "pre-census-failed",
                    "exclusivity",
                    "preflight process census failed",
                    error,
                ) from error
            exclusivity["pre_census"] = pre_census
            unexpected_pre = hooks.unexpected(pre_census)
            exclusivity["unexpected_pre"] = unexpected_pre
            if unexpected_pre:
                raise D0R1CollectorError(
                    "concurrent-process-detected",
                    "exclusivity",
                    "unexpected same-UID process exists before D0R1",
                )
            monitor = hooks.monitor_factory()
            monitor.start()
            endpoint_keys, endpoint_aliases = hooks.forbidden_environment()
            facts["network"] = {
                "endpoint_environment_aliases": endpoint_aliases,
                "endpoint_environment_variables": endpoint_keys,
                "network_activity_attribution": "not-established",
                "network_isolation_enforced": False,
                "network_nonuse_claim": False,
                "post": None,
                "pre": hooks.network_state(),
            }
            if endpoint_keys or endpoint_aliases:
                raise D0R1CollectorError(
                    "endpoint-environment-present",
                    "environment",
                    "endpoint or container alias environment is present",
                )
            source, gates = hooks.source_and_gates(
                source_tag,
                qualification_tag,
                source_gate_receipt,
                source_gate_outer_result,
                frozen,
            )
            facts["source"] = source
            facts["gates"] = gates
            host = hooks.host()
            if host != EXPECTED_HOST:
                raise D0R1CollectorError(
                    "host-identity-mismatch",
                    "host",
                    "live host differs from the frozen D0R1 host",
                )
            facts["host"] = host
            environment = _literal_environment(run_root)
            environment = _validate_literal_environment(
                environment,
                run_root=run_root,
            )
            environment_sha256 = _sha(_canonical(environment))
            facts["environment"] = {
                "literal": environment,
                "sha256": environment_sha256,
            }
            launcher_pre = hooks.launcher_state(run_root, environment, "pre")
            facts["launcher_custody"] = {
                "custody_requirements_satisfied": False,
                "post": None,
                "pre": launcher_pre,
            }
            (
                facts["g1l_evidence"],
                g1l_external_digest,
            ) = hooks.g1l()
            external_pre = hooks.external_tcb()
            worker_workspace = _create_private_child(run_root, WORKER_WORKSPACE_NAME)
            expected_worker_root = worker_workspace / WORKER_RUN_NAME
            worker_result: object | None = None
            try:
                with _temporary_environment(environment):
                    if dict(os.environ) != environment:
                        raise D0R1CollectorError(
                            "literal-environment-mismatch",
                            "environment",
                            "worker did not receive the exact environment",
                        )
                    worker_invocations += 1
                    worker_result = hooks.worker(
                        workspace=worker_workspace,
                        run_name=WORKER_RUN_NAME,
                        cslc_path=FIXED_CSLC_PATH,
                        cslc_version_probe_path=(FIXED_VERSION_PROBE_PATH),
                        cslc_version_probe_arguments=(FIXED_VERSION_PROBE_ARGUMENTS),
                        timeout_seconds=WORKER_TIMEOUT_SECONDS,
                        max_stream_bytes=WORKER_MAX_STREAM_BYTES,
                        max_tree_entries=WORKER_MAX_TREE_ENTRIES,
                        max_tree_bytes=WORKER_MAX_TREE_BYTES,
                    )
            except BaseException as error:
                raw = _raw_worker_receipt(expected_worker_root)
                worker_evidence = facts["worker_evidence"]
                assert isinstance(worker_evidence, dict)
                worker_evidence["raw_receipt"] = raw
                worker_evidence["stage"] = (
                    "worker-exception" if worker_invocations == 1 else "not-started"
                )
                raise _collection_error(
                    "worker-exception",
                    "worker-exception",
                    "sole worker call did not return canonically",
                    error,
                ) from error
            if worker_invocations != 1 or worker_result is None:
                raise D0R1CollectorError(
                    "worker-invocation-count",
                    "worker",
                    "worker invocation count differs from one",
                )
            try:
                capture = _capture_worker_receipt(
                    worker_result,
                    expected_worker_root,
                    environment_sha256,
                    controls_pre.get("worker"),
                )
            except BaseException as error:
                raw = _raw_worker_receipt(expected_worker_root)
                worker_evidence = facts["worker_evidence"]
                assert isinstance(worker_evidence, dict)
                worker_evidence["raw_receipt"] = raw
                worker_evidence["stage"] = (
                    "worker-receipt-invalid" if raw is not None else "worker-exception"
                )
                raise _collection_error(
                    "worker-receipt-invalid",
                    "worker-receipt-invalid",
                    "sole worker receipt failed its closed schema",
                    error,
                ) from error
            worker_evidence = facts["worker_evidence"]
            assert isinstance(worker_evidence, dict)
            worker_evidence["raw_receipt"] = capture.raw_evidence
            facts["processes"] = capture.processes
            tree_errors: list[BaseException] = []
            for phase in ("pre-import-1", "pre-import-2"):
                observed_tree: dict[str, object] | None = None
                try:
                    candidate = hooks.inventory_worker_tree(
                        expected_worker_root,
                        max_tree_entries=WORKER_MAX_TREE_ENTRIES,
                        max_tree_bytes=WORKER_MAX_TREE_BYTES,
                    )
                    observed_tree = _bind_worker_tree(
                        capture,
                        candidate,
                    )
                except BaseException as error:  # noqa: BLE001
                    tree_errors.append(error)
                worker_evidence["tree_observations"].append(
                    {
                        "phase": phase,
                        "tree": observed_tree,
                    }
                )
            observations = worker_evidence["tree_observations"]
            assert isinstance(observations, list)
            first_tree = observations[0]["tree"]
            second_tree = observations[1]["tree"]
            if first_tree is None or second_tree is None:
                worker_evidence["stage"] = "pre-import-tree-observation-failed"
                detail = tree_errors[0] if tree_errors else None
                raise _collection_error(
                    "pre-import-tree-observation-failed",
                    "pre-import-tree-observation-failed",
                    "one or more pre-import worker inventories failed",
                    detail,
                )
            if first_tree != second_tree:
                worker_evidence["stage"] = "pre-import-tree-race"
                raise _collection_error(
                    "pre-import-tree-race",
                    "pre-import-tree-race",
                    "two pre-import worker inventories differ",
                )
            assert isinstance(first_tree, dict)
            worker_evidence["tree"] = first_tree
            try:
                importer_record = hooks.importer(
                    expected_worker_root,
                    max_stream_bytes=WORKER_MAX_STREAM_BYTES,
                    max_fact_file_bytes=(OBSERVER_MAX_FACT_FILE_BYTES),
                    max_tree_entries=WORKER_MAX_TREE_ENTRIES,
                    max_tree_bytes=WORKER_MAX_TREE_BYTES,
                )
                importer_record = _validate_importer_record(
                    importer_record,
                    capture=capture,
                    tree=first_tree,
                )
            except BaseException as error:
                worker_evidence["stage"] = "importer-failed"
                raise _collection_error(
                    "importer-failed",
                    "importer-failed",
                    "sole v3 importer call failed",
                    error,
                ) from error
            try:
                worker_evidence["importer"] = _importer_evidence(
                    importer_record,
                    capture=capture,
                    tree=first_tree,
                    run_root=run_root,
                )
            except BaseException as error:
                worker_evidence["stage"] = "importer-record-write-failed"
                raise _collection_error(
                    "importer-record-write-failed",
                    "importer-record-write-failed",
                    "v3 importer record could not be retained",
                    error,
                ) from error
            post_tree: dict[str, object] | None = None
            post_error: BaseException | None = None
            try:
                candidate = hooks.inventory_worker_tree(
                    expected_worker_root,
                    max_tree_entries=WORKER_MAX_TREE_ENTRIES,
                    max_tree_bytes=WORKER_MAX_TREE_BYTES,
                )
                post_tree = _bind_worker_tree(
                    capture,
                    candidate,
                )
            except BaseException as error:  # noqa: BLE001
                post_error = error
            observations.append(
                {
                    "phase": "post-import",
                    "tree": post_tree,
                }
            )
            if post_tree is None:
                worker_evidence["stage"] = "post-import-tree-observation-failed"
                raise _collection_error(
                    "post-import-tree-observation-failed",
                    "post-import-tree-observation-failed",
                    "post-import worker inventory failed",
                    post_error,
                )
            if post_tree != first_tree:
                worker_evidence["stage"] = "post-import-tree-race"
                raise _collection_error(
                    "post-import-tree-race",
                    "post-import-tree-race",
                    "post-import worker inventory differs",
                )
            worker_evidence["stage"] = (
                "complete-success"
                if capture.outcome == WORKER_SUCCESS_OUTCOME
                else "complete-compiler-failure"
            )
        except BaseException as error:  # noqa: BLE001
            terminal_error = _error_from_exception(error)

        if external_pre is not None:
            external_post: list[dict[str, object]] | None = None
            try:
                external_post = hooks.external_tcb()
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _collection_error(
                        "external-tcb-post-read-failed",
                        "postflight",
                        "external TCB post-read failed",
                        error,
                    )
            unchanged = external_post is not None and external_post == external_pre
            facts["external_tcb"] = {
                "g1l_external_tcb_sha256": (g1l_external_digest),
                "post": external_post,
                "post_sha256": (
                    None if external_post is None else _sha(_canonical(external_post))
                ),
                "pre": external_pre,
                "pre_sha256": _sha(_canonical(external_pre)),
                "unchanged": unchanged,
            }
            if not unchanged and terminal_error is None:
                terminal_error = _collection_error(
                    "external-tcb-changed",
                    "postflight",
                    "external TCB changed during D0R1",
                )
        if launcher_pre is not None and environment is not None:
            launcher_post: dict[str, object] | None = None
            try:
                launcher_post = hooks.launcher_state(
                    run_root,
                    environment,
                    "post",
                )
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _collection_error(
                        "launcher-custody-post-read-failed",
                        "postflight",
                        "launcher custody post-read failed",
                        error,
                    )
            custody_satisfied = _launcher_custody_requirements_satisfied(
                launcher_pre,
                launcher_post,
            )
            facts["launcher_custody"] = {
                "custody_requirements_satisfied": custody_satisfied,
                "post": launcher_post,
                "pre": launcher_pre,
            }
            if not custody_satisfied and terminal_error is None:
                terminal_error = _collection_error(
                    "launcher-custody-changed",
                    "postflight",
                    "launcher custody requirements were not preserved",
                )
        if frozen is not None and controls_pre is not None:
            controls_post: dict[str, object] | None = None
            try:
                controls_post = hooks.controls_post(frozen)
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _collection_error(
                        "control-tcb-post-read-failed",
                        "postflight",
                        "control TCB post-read failed",
                        error,
                    )
            controls_unchanged = (
                controls_post is not None and controls_post == controls_pre
            )
            facts["controls"] = {
                "post": controls_post,
                "pre": controls_pre,
                "unchanged": controls_unchanged,
            }
            if not controls_unchanged and terminal_error is None:
                terminal_error = _collection_error(
                    "control-tcb-changed",
                    "postflight",
                    "source controls changed during D0R1",
                )
        network = facts.get("network")
        if isinstance(network, dict):
            try:
                network["post"] = hooks.network_state()
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _collection_error(
                        "network-post-read-failed",
                        "postflight",
                        "network identity post-read failed",
                        error,
                    )
        exclusivity = facts.get("exclusivity")
        if held_lock is not None and not isinstance(exclusivity, dict):
            exclusivity = _pending_exclusivity(held_lock.record)
            facts["exclusivity"] = exclusivity
            terminal_error = _collection_error(
                "exclusive-lock-record-invalid",
                "lock-release",
                "shared observation-window lock record differs",
            )
        if held_lock is not None and isinstance(exclusivity, dict):
            try:
                post_census = hooks.census()
                unexpected_post = hooks.unexpected(post_census)
                descendants = hooks.descendants(post_census) - {os.getpid()}
                by_pid = {int(row["pid"]): row for row in post_census}
                residue = {
                    (
                        int(row["pid"]),
                        int(row["start_ticks"]),
                    ): row
                    for row in unexpected_post
                }
                for pid in descendants:
                    row = by_pid.get(pid)
                    if row is not None:
                        residue[
                            (
                                pid,
                                int(row["start_ticks"]),
                            )
                        ] = row
                unexpected_post = sorted(
                    residue.values(),
                    key=lambda row: (
                        int(row["pid"]),
                        int(row["start_ticks"]),
                    ),
                )
                exclusivity["post_census"] = post_census
                exclusivity["unexpected_post"] = unexpected_post
                if unexpected_post and terminal_error is None:
                    terminal_error = _collection_error(
                        "cleanup-process-residue",
                        "cleanup",
                        "same-UID process residue remains",
                    )
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _collection_error(
                        "post-census-failed",
                        "cleanup",
                        "postflight process census failed",
                        error,
                    )
        if monitor is not None and isinstance(exclusivity, dict):
            try:
                monitor_record = _normalize_monitor(monitor.stop())
            except BaseException as error:  # noqa: BLE001
                monitor_record = {
                    "anomalies": [f"monitor-stop:{_bounded_exception_type(error)}"],
                    "complete": False,
                    "interval_milliseconds": 50,
                    "sample_count": 0,
                    "started_before_processes": True,
                    "stopped_after_processes": True,
                }
                if terminal_error is None:
                    terminal_error = _collection_error(
                        "continuous-exclusivity-failed",
                        "exclusivity",
                        "50 ms monitor stop failed",
                        error,
                    )
            exclusivity["monitor"] = monitor_record
            if not _monitor_ok(monitor_record) and terminal_error is None:
                terminal_error = _collection_error(
                    "continuous-exclusivity-failed",
                    "exclusivity",
                    "50 ms same-UID monitor was not clean",
                )
        if isinstance(exclusivity, dict):
            exclusivity["cleanup_verified"] = (
                exclusivity["unexpected_pre"] == []
                and exclusivity["unexpected_post"] == []
                and _monitor_ok(exclusivity.get("monitor"))
            )
            if exclusivity["cleanup_verified"] is not True and terminal_error is None:
                terminal_error = _collection_error(
                    "exclusivity-cleanup-incomplete",
                    "exclusivity",
                    "exclusive cleanup evidence is incomplete",
                )
        if held_lock is not None:
            if not isinstance(exclusivity, dict):
                exclusivity = _pending_exclusivity(held_lock.record)
                facts["exclusivity"] = exclusivity
            lock_record = exclusivity.get("lock")
            if not isinstance(lock_record, dict) or lock_record is not held_lock.record:
                terminal_error = _collection_error(
                    "exclusive-lock-record-invalid",
                    "lock-release",
                    "shared observation-window lock record differs",
                )
                exclusivity["lock"] = held_lock.record
                lock_record = held_lock.record
            lock_record["release_attempted"] = True
            try:
                held_lock.release()
            except BaseException as error:  # noqa: BLE001
                lock_record["release_completed"] = False
                lock_record["release_error_type"] = _bounded_exception_type(error)
                lock_record["release_result"] = "failed"
                terminal_error = _collection_error(
                    "exclusive-lock-release-failed",
                    "lock-release",
                    "shared observation-window lock release failed",
                )
            else:
                lock_record["release_completed"] = True
                lock_record["release_error_type"] = None
                lock_record["release_result"] = "released"
            finally:
                held_lock = None
        worker_evidence = facts["worker_evidence"]
        assert isinstance(worker_evidence, dict)
        if (
            terminal_error is None
            and worker_evidence["stage"] == "complete-compiler-failure"
        ):
            pass
        receipt = _terminal_receipt(
            run_name=run_name,
            run_root=run_root,
            claim=claim,
            started_utc=started_utc,
            facts=facts,
            terminal_error=terminal_error,
        )
        try:
            hooks.validate_receipt(receipt)
        except Exception as error:  # noqa: BLE001
            validation_error = _collection_error(
                "receipt-self-validation-failed",
                "receipt",
                "D0R1 receipt contract rejected terminal state",
                error,
            )
            receipt = _terminal_receipt(
                run_name=run_name,
                run_root=run_root,
                claim=claim,
                started_utc=started_utc,
                facts=facts,
                terminal_error=validation_error,
            )
            hooks.validate_receipt(receipt)
        return _persist_receipt(run_root, receipt)
    finally:
        if held_lock is not None:
            try:
                held_lock.release()
            except BaseException:  # noqa: BLE001, S110
                pass
        for signum, previous in previous_handlers.items():
            signal.signal(signum, previous)


def _parse_args(
    argv: list[str] | None,
) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Run the fixed one-shot Experiment016 D0R1 target compiler observation."
        )
    )
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--source-tag", required=True)
    parser.add_argument("--qualification-tag", required=True)
    parser.add_argument(
        "--source-gate-receipt",
        required=True,
        type=Path,
    )
    parser.add_argument(
        "--source-gate-outer-result",
        required=True,
        type=Path,
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments = _parse_args(argv)
    try:
        result = run_d0r1_compiler_observation(
            run_name=arguments.run_name,
            source_tag=arguments.source_tag,
            qualification_tag=arguments.qualification_tag,
            source_gate_receipt=arguments.source_gate_receipt,
            source_gate_outer_result=(arguments.source_gate_outer_result),
        )
    except D0R1CollectorError as error:
        print(
            (f"D0R1 preflight rejected: {error.code}: {error.message}"),
            file=sys.stderr,
        )
        return 2
    print(
        json.dumps(
            {
                "receipt_path": str(result.receipt_path),
                "receipt_sha256": result.receipt_sha256,
                "status": result.status,
            },
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        )
    )
    return result.exit_status


if __name__ == "__main__":
    raise SystemExit(main())
