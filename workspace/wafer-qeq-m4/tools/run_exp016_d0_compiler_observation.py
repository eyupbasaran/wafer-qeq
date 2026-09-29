"""Prospective one-shot Experiment016 D0 compiler-observation collector.

Only the already-reviewed development compiler wrapper may invoke ``cslc``.
After an exact worker success, the collector invokes the read-only v2
observation importer exactly once.  An exact retained compile failure is
bounded and receipted without invoking that success-only importer.  D0 never
constructs an SDK runtime or launches a simulator/WSE, and its receipt grants
only the authority to retain a compiler observation.

``attempt.claim`` is an irreversible tombstone.  Once it is created with
``O_EXCL``, that run name can never be reused, including after interruption.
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
    # ``python -I`` omits the script directory; admit only this sealed checkout.
    sys.path.insert(0, str(REPOSITORY_ROOT))
DEFAULT_EVIDENCE_ROOT: Final = Path("/home/ubuntu/wafer-qeq-evidence/exp016-d0")
SHARED_LOCK_PATH: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/compiler-simulator.lock"
)
EXPECTED_RUN_NAME: Final = "run-001"
EXPECTED_SOURCE_TAG: Final = "private-d0-exp016-source-v3"
EXPECTED_QUALIFICATION_TAG: Final = "private-d0-exp016-qualified-v3"
EXPECTED_HEAD_TAGS: Final = [EXPECTED_QUALIFICATION_TAG, EXPECTED_SOURCE_TAG]
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
PARENT_V4_TAG: Final = "private-g1-exp016-source-v4"
PARENT_V4_TAG_OBJECT: Final = "1954d4da2979b12153c5404548ad7753a5a7e402"
PARENT_V4_COMMIT: Final = "6690c1571445c067ae705d8c18ea8cb67495e21b"
PARENT_V4_TREE: Final = "3fabe660644a0c54d6e4ff2752fbf107105d2e6d"

FROZEN_CONTRACT_PATH: Final = (
    REPOSITORY_ROOT / "provenance/d0/exp016-d0-compiler-observation-contract-v3.json"
)
PROTOCOL_PATH: Final = (
    REPOSITORY_ROOT / "experiments/016_generic_csl_backend/"
    "D0_COMPILER_OBSERVATION_PROTOCOL_2026-07-29.md"
)
TAGGED_WORKFLOW_PATH: Final = (
    REPOSITORY_ROOT / ".github/workflows/exp016-d0-source-v3.yml"
)
PRETAG_WORKFLOW_PATH: Final = (
    REPOSITORY_ROOT / ".github/workflows/exp016-d0-source-v3-pretag.yml"
)
SOURCE_QUALIFICATION_CONTROL_PATHS: Final = {
    "contract": FROZEN_CONTRACT_PATH,
    "pretag_workflow": PRETAG_WORKFLOW_PATH,
    "protocol": PROTOCOL_PATH,
    "source_manifest": (
        REPOSITORY_ROOT / "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
    ),
    "workflow": TAGGED_WORKFLOW_PATH,
}
DEFAULT_D0_MANIFEST_PATH: Final = "provenance/d0/exp016-d0-source-manifest-v3.jsonl"
FIXED_CSLC_PATH: Final = Path("/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc")
FIXED_SIF_PATH: Final = Path(
    "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
    "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
)
FIXED_APPTAINER_PATH: Final = Path("/usr/bin/apptainer")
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

G1_SOURCE_MANIFEST_PATH: Final = "provenance/g1/exp016-g1-source-manifest-v4.jsonl"
G1_SOURCE_MANIFEST_SHA256: Final = (
    "d0c00d3e360b136e5264a93e111b6e1f744a90307807cd574e082447f1df86d9"
)
G1_SOURCE_MANIFEST_RECORDS_SHA256: Final = (
    "d34ecb0f5fdd47f44696544a0531a2fc5f539c93a045da6c63f74843e3aa04ca"
)
G1_SOURCE_MANIFEST_SIZE_BYTES: Final = 39_039
G1_SOURCE_MANIFEST_ENTRY_COUNT: Final = 219
G1_PRETAG_RECEIPT_SHA256: Final = (
    "61fdb817e14f67db893fd770fed746d5b4acfad599efebc8fac2e132bc34ca95"
)
G1_PRETAG_OUTER_SHA256: Final = (
    "6bcaeb1a8038b2a095bfdfc6e22f16cbb581de4762033be9af7bc71757e01cd3"
)
G1_TAGGED_RUN_ID: Final = 30_456_969_885
G1_TAGGED_RUN_ATTEMPT: Final = 1
G1_TAGGED_JOB_ID: Final = 90_592_929_906
G1_TAGGED_ARTIFACT_ID: Final = 8_725_953_882
G1_TAGGED_ARTIFACT_NAME: Final = (
    "exp016-g1-source-v4-6690c1571445c067ae705d8c18ea8cb67495e21b-30456969885-1"
)
G1_TAGGED_ARTIFACT_DIGEST: Final = (
    "sha256:75b8ac663c29c796586cd22a2c22114f1dd2686163faf8a6089ff1bfe37a63e7"
)
G1_TAGGED_ARTIFACT_SIZE_BYTES: Final = 113_666
G1_TAGGED_RECEIPT_SHA256: Final = (
    "af2263b963cca20e61b94a1ce9abbc5254c40fd9aaf18476c9e379797b0de60f"
)
G1_TAGGED_JUNIT_SHA256: Final = (
    "c4979758c3e6ca86413ab719779d6ec9fbab84ebf3f88ba4cdd9490c24ee3d40"
)
G1_TAGGED_STDOUT_SHA256: Final = (
    "458c39b80a601ea99145510530e1e081c4f491328ab815cfc60a642a9912e91b"
)
G1_TAGGED_STDERR_SHA256: Final = (
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
)
G1_TAGGED_OUTER_SHA256: Final = (
    "55f1eccf92ae2c557153ba2dfef250813804afa242c716bfb19d99e43361e54b"
)

WORKER_WORKSPACE_NAME: Final = "worker"
WORKER_RUN_NAME: Final = "compile"
OBSERVATION_NAME: Final = "exp016-d0-compiler-observation.json"
RAW_WORKER_RECEIPT_NAME: Final = "development-compile-receipt.json"
RECEIPT_NAME: Final = "exp016-d0-receipt.json"
SIDECAR_NAME: Final = "exp016-d0-receipt.sha256"
CLAIM_NAME: Final = "attempt.claim"
WORKER_TIMEOUT_SECONDS: Final = 60
WORKER_MAX_STREAM_BYTES: Final = 4 * 1024 * 1024
WORKER_MAX_TREE_ENTRIES: Final = 100_000
WORKER_MAX_TREE_BYTES: Final = 2 * 1024 * 1024 * 1024
OBSERVER_MAX_FACT_FILE_BYTES: Final = 128 * 1024 * 1024
WORKER_MAX_RECEIPT_BYTES: Final = 16 * 1024 * 1024
MAX_JSON_EVIDENCE_BYTES: Final = 64 * 1024 * 1024
MAX_CONTRACT_BYTES: Final = 4 * 1024 * 1024
GIT_TIMEOUT_SECONDS: Final = 30
MAX_GIT_OUTPUT_BYTES: Final = 4 * 1024 * 1024
RUN_NAME_PATTERN: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
TAG_FIELD_LINE: Final = re.compile(r"([a-z0-9][a-z0-9-]*): ([^\r\n]+)")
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
ENDPOINT_KEYS: Final = ("CMADDR", "CS_IP_ADDR")
ENDPOINT_ALIAS_PREFIXES: Final = ("APPTAINERENV_", "SINGULARITYENV_")
PASS_STATUS: Final = "compiler-observation-recorded"
FAIL_STATUS: Final = "compiler-observation-failed"
NEXT_GATE: Final = "F0 compiler-fact/output-schema freeze"
RECEIPT_SCHEMA: Final = "waferqeq.experiment016.d0-compiler-observation-receipt.v1"
WORKER_RECEIPT_SCHEMA: Final = "waferqeq.experiment016.development-compile-receipt"
WORKER_RECEIPT_VERSION: Final = 3
WORKER_SUCCESS_OUTCOME: Final = "compile-succeeded-development-only"
WORKER_FAILURE_OUTCOME: Final = "compile-failed"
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
WORKER_VERSION_PROBE_ARGV: Final = ["cslc-version-probe", "--version"]
EXPECTED_VERSION_PROBE_STDOUT: Final = b"CSL version 2.10 (Cerebras SDK)\n"
CSLC_DRIVER_INTERNAL_PATH: Final = (
    "/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc-driver"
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

CONTRACT_SCHEMA: Final = "waferqeq.exp016.d0-compiler-observation-contract.v1"
CONTRACT_VERSION: Final = 1
CONTRACT_STATE: Final = "prospectively-frozen-before-first-d0-compiler-observation"
CONTRACT_OWNER: Final = {
    "email": "ebasaran21@ku.edu.tr",
    "github": "eyupbasaran",
    "name": "Eyüp Başaran",
}
CONTRACT_TOP_LEVEL_KEYS: Final = {
    "authority",
    "compiler_observation_plan",
    "environment_policy",
    "external_tcb",
    "host_controls",
    "owner",
    "platform",
    "predecessor_evidence",
    "receipt_policy",
    "repository",
    "schema",
    "state",
    "version",
}
CONTRACT_REPOSITORY_KEYS: Final = {
    "control_bindings",
    "origin",
    "parent_g1s_commit",
    "parent_g1s_tag",
    "parent_g1s_tag_object",
    "parent_g1s_tree",
    "parent_v4_diff_allowlist",
    "qualification_tag",
    "source_manifest_entry_count",
    "source_manifest_path",
    "source_manifest_records_sha256",
    "source_manifest_sha256",
    "source_manifest_size_bytes",
    "source_tag",
    "visibility",
}


class D0CollectorError(RuntimeError):
    """A fail-closed error with a stable code and collection step."""

    def __init__(self, code: str, step: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.step = step
        self.message = message


class _CollectorSignal(KeyboardInterrupt):
    def __init__(self, signum: int) -> None:
        super().__init__(f"collector received signal {signum}")
        self.signum = signum


@dataclass(frozen=True, slots=True)
class D0Result:
    run_root: Path
    receipt_path: Path
    receipt_sha256: str
    status: str
    exit_status: int


@dataclass(frozen=True, slots=True)
class _WorkerCapture:
    raw: bytes
    raw_identity: dict[str, object]
    receipt: dict[str, object]
    processes: dict[str, object]


@dataclass(slots=True)
class _HeldLock:
    descriptor: int
    record: dict[str, object]
    release: Callable[[], None]


@dataclass(slots=True)
class _Hooks:
    create_attempt: Callable[[Path, str], tuple[Path, dict[str, object]]]
    platform_ok: Callable[[], bool]
    load_contract: Callable[[], tuple[dict[str, object], dict[str, object], dict]]
    acquire_lock: Callable[[Path], _HeldLock]
    census: Callable[[], list[dict[str, object]]]
    unexpected: Callable[[list[dict[str, object]]], list[dict[str, object]]]
    descendants: Callable[[list[dict[str, object]]], set[int]]
    monitor_factory: Callable[[], object]
    forbidden_environment: Callable[[], tuple[list[str], list[str]]]
    network_state: Callable[[], dict[str, object]]
    source: Callable[[str, dict[str, object]], dict[str, object]]
    g1l: Callable[[], tuple[dict[str, object], str]]
    host: Callable[[], dict[str, object]]
    external_tcb: Callable[[], list[dict[str, object]]]
    controls_post: Callable[[dict[str, object]], dict[str, object]]
    validate_receipt: Callable[[dict[str, object]], None]
    worker: Callable[..., object]
    inventory_worker_tree: Callable[..., dict[str, object]]
    observer: Callable[..., tuple[str, dict[str, object]]]


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _canonical(value: object) -> bytes:
    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise D0CollectorError(
                "duplicate-json-field", "evidence", f"duplicate field {key!r}"
            )
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise D0CollectorError(
        "nonfinite-json-value", "evidence", f"non-finite value {value!r}"
    )


def _strict_json(payload: bytes, context: str) -> dict[str, object]:
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise D0CollectorError(
            "invalid-json", "evidence", f"{context} is not strict ASCII JSON"
        ) from error
    if not isinstance(value, dict):
        raise D0CollectorError(
            "invalid-json-root", "evidence", f"{context} is not an object"
        )
    if _canonical(value) + b"\n" != payload:
        raise D0CollectorError(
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


def _read_file(
    path: Path,
    *,
    maximum: int,
    expected_sha256: str | None = None,
    expected_mode: str | None = None,
) -> tuple[bytes, dict[str, object]]:
    try:
        before = path.lstat()
    except OSError as error:
        raise D0CollectorError(
            "file-unavailable", "file", f"required file unavailable: {path}"
        ) from error
    if (
        stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or before.st_size > maximum
    ):
        raise D0CollectorError(
            "file-unsafe", "file", f"required file unsafe or too large: {path}"
        )
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    payload = bytearray()
    try:
        opened = os.fstat(descriptor)
        if _stat_fingerprint(opened) != _stat_fingerprint(before):
            raise D0CollectorError(
                "file-raced", "file", f"file changed before read: {path}"
            )
        while len(payload) < before.st_size:
            chunk = os.read(descriptor, min(1 << 20, before.st_size - len(payload)))
            if not chunk:
                raise D0CollectorError(
                    "file-raced", "file", f"file ended early: {path}"
                )
            payload.extend(chunk)
        if os.read(descriptor, 1):
            raise D0CollectorError(
                "file-raced", "file", f"file grew during read: {path}"
            )
        after_open = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_path = path.lstat()
    if _stat_fingerprint(after_open) != _stat_fingerprint(before) or _stat_fingerprint(
        after_path
    ) != _stat_fingerprint(before):
        raise D0CollectorError(
            "file-raced", "file", f"file changed during read: {path}"
        )
    raw = bytes(payload)
    digest = _sha(raw)
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if expected_sha256 is not None and digest != expected_sha256:
        raise D0CollectorError(
            "file-hash-mismatch", "file", f"file hash differs: {path}"
        )
    if os.name == "posix" and expected_mode is not None and mode != expected_mode:
        raise D0CollectorError(
            "file-mode-mismatch", "file", f"file mode differs: {path}"
        )
    if os.name == "posix" and stat.S_IMODE(before.st_mode) & 0o022:
        raise D0CollectorError(
            "file-writable-by-others",
            "file",
            f"file is group/other writable: {path}",
        )
    return raw, {
        "mode_octal": mode,
        "path": str(path),
        "resolved_path": str(path.resolve(strict=True)),
        "sha256": digest,
        "size_bytes": len(raw),
    }


def _write_exclusive(path: Path, payload: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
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
    finally:
        os.close(descriptor)


def _safe_directory(path: Path, *, create: bool = False) -> Path:
    if create:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.chmod(path, 0o700)
    info = path.lstat()
    if (
        stat.S_ISLNK(info.st_mode)
        or not stat.S_ISDIR(info.st_mode)
        or stat.S_IMODE(info.st_mode) != 0o700
    ):
        raise D0CollectorError(
            "directory-unsafe", "attempt", f"directory is not exact 0700: {path}"
        )
    if hasattr(os, "getuid") and info.st_uid != os.getuid():
        raise D0CollectorError(
            "directory-owner", "attempt", f"directory owner differs: {path}"
        )
    return path.resolve(strict=True)


def _create_attempt(
    evidence_root: Path, run_name: str
) -> tuple[Path, dict[str, object]]:
    if (
        not evidence_root.is_absolute()
        or RUN_NAME_PATTERN.fullmatch(run_name) is None
        or run_name != EXPECTED_RUN_NAME
    ):
        raise D0CollectorError(
            "attempt-arguments-invalid",
            "attempt",
            "D0 requires its fixed absolute root and exact run-001",
        )
    root = _safe_directory(evidence_root, create=True)
    run_root = root / run_name
    try:
        run_root.mkdir(mode=0o700)
    except FileExistsError as error:
        raise D0CollectorError(
            "attempt-not-fresh", "attempt", "the sole D0 attempt already exists"
        ) from error
    os.chmod(run_root, 0o700)
    run_root = _safe_directory(run_root)
    if run_root.parent != root:
        raise D0CollectorError(
            "attempt-path-escape", "attempt", "attempt escaped evidence root"
        )
    claim_path = run_root / CLAIM_NAME
    claim_raw = f"waferqeq-exp016-d0-attempt-v1 {run_name}\n".encode("ascii")
    _write_exclusive(claim_path, claim_raw)
    claim = {
        "mode_octal": "0600",
        "path": str(claim_path),
        "sha256": _sha(claim_raw),
        "size_bytes": len(claim_raw),
    }
    return run_root, claim


def _git_text(*arguments: str) -> str:
    try:
        completed = subprocess.run(  # noqa: UP022
            ("git", *arguments),
            cwd=REPOSITORY_ROOT,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise D0CollectorError(
            "git-observation-failed", "source", "bounded Git call failed"
        ) from error
    if (
        completed.returncode != 0
        or completed.stderr
        or len(completed.stdout) > MAX_GIT_OUTPUT_BYTES
    ):
        raise D0CollectorError(
            "git-observation-failed",
            "source",
            f"Git observation rejected: {' '.join(arguments)}",
        )
    return completed.stdout.decode("utf-8", errors="strict")


def _git_is_ancestor(ancestor: str, descendant: str) -> bool:
    completed = subprocess.run(
        ("git", "merge-base", "--is-ancestor", ancestor, descendant),
        cwd=REPOSITORY_ROOT,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        shell=False,
        check=False,
        timeout=GIT_TIMEOUT_SECONDS,
        env={"LANG": "C", "LC_ALL": "C", "PATH": "/usr/bin:/bin", "TZ": "UTC"},
    )
    return completed.returncode == 0


def _safe_relative(value: object) -> str:
    if not isinstance(value, str):
        raise D0CollectorError(
            "contract-invalid", "contract", "contract path is not text"
        )
    parsed = PurePosixPath(value)
    if (
        not value
        or "\\" in value
        or parsed.is_absolute()
        or "." in parsed.parts
        or ".." in parsed.parts
        or parsed.as_posix() != value
    ):
        raise D0CollectorError(
            "contract-invalid", "contract", f"unsafe contract path: {value!r}"
        )
    return value


def _contract_repository(value: dict[str, object]) -> dict[str, object]:
    repository = value.get("repository")
    if not isinstance(repository, dict):
        raise D0CollectorError(
            "contract-invalid", "contract", "repository policy is absent"
        )
    return repository


def _validate_contract_repository(
    value: dict[str, object],
) -> dict[str, object]:
    repository = _contract_repository(value)
    if set(repository) != CONTRACT_REPOSITORY_KEYS:
        raise D0CollectorError(
            "contract-invalid", "contract", "repository policy fields differ"
        )
    fixed = {
        "origin": EXPECTED_ORIGIN,
        "parent_g1s_commit": PARENT_V4_COMMIT,
        "parent_g1s_tag": PARENT_V4_TAG,
        "parent_g1s_tag_object": PARENT_V4_TAG_OBJECT,
        "parent_g1s_tree": PARENT_V4_TREE,
        "qualification_tag": EXPECTED_QUALIFICATION_TAG,
        "source_manifest_path": DEFAULT_D0_MANIFEST_PATH,
        "source_tag": EXPECTED_SOURCE_TAG,
        "visibility": "private",
    }
    if any(repository[name] != expected for name, expected in fixed.items()):
        raise D0CollectorError(
            "contract-invalid", "contract", "repository identity differs"
        )
    for name in (
        "source_manifest_sha256",
        "source_manifest_records_sha256",
    ):
        digest = repository[name]
        if not isinstance(digest, str) or HEX64.fullmatch(digest) is None:
            raise D0CollectorError(
                "contract-invalid",
                "contract",
                f"repository {name} is malformed",
            )
    for name in ("source_manifest_size_bytes", "source_manifest_entry_count"):
        if type(repository[name]) is not int or repository[name] <= 0:
            raise D0CollectorError(
                "contract-invalid",
                "contract",
                f"repository {name} is malformed",
            )
    return repository


def _contract_manifest_path(value: dict[str, object]) -> str:
    repository = _contract_repository(value)
    return _safe_relative(repository["source_manifest_path"])


def _contract_allowlist(value: dict[str, object]) -> list[str]:
    repository = _contract_repository(value)
    raw = repository["parent_v4_diff_allowlist"]
    if (
        not isinstance(raw, list)
        or not raw
        or any(not isinstance(item, str) for item in raw)
    ):
        raise D0CollectorError(
            "contract-invalid", "contract", "source diff allowlist is absent"
        )
    result = [_safe_relative(item) for item in raw]
    if result != sorted(set(result)):
        raise D0CollectorError(
            "contract-invalid",
            "contract",
            "source diff allowlist is not unique and sorted",
        )
    return result


def _control_bindings(
    value: dict[str, object],
) -> tuple[dict[str, object], dict[str, dict[str, object]]]:
    repository = _contract_repository(value)
    raw = repository["control_bindings"]
    if not isinstance(raw, dict) or not raw:
        raise D0CollectorError(
            "contract-invalid", "contract", "control bindings are absent"
        )
    expected = _contract_module().CONTROL_BINDINGS
    expected_embedded = set(expected) - {"contract"}
    if set(raw) != expected_embedded or "contract" in raw:
        raise D0CollectorError(
            "contract-invalid",
            "contract",
            "embedded control roles differ or contain a self-hash cycle",
        )
    records: dict[str, dict[str, object]] = {}
    identities: dict[str, dict[str, object]] = {}
    for role, item in sorted(raw.items()):
        if not isinstance(role, str) or not isinstance(item, dict):
            raise D0CollectorError(
                "contract-invalid", "contract", "control binding is malformed"
            )
        if set(item) != {"mode_octal", "path", "sha256", "size_bytes"}:
            raise D0CollectorError(
                "contract-invalid",
                "contract",
                "control binding fields differ",
            )
        relative = _safe_relative(item.get("path"))
        digest = item.get("sha256")
        size = item.get("size_bytes")
        mode = item.get("mode_octal")
        expected_item = expected[role]
        if (
            item.get("path") != expected_item["path"]
            or mode != expected_item["mode_octal"]
        ):
            raise D0CollectorError(
                "contract-invalid", "contract", "control path or mode differs"
            )
        if (
            not isinstance(digest, str)
            or HEX64.fullmatch(digest) is None
            or type(size) is not int
            or size < 0
            or mode not in {"0644", "0755"}
        ):
            raise D0CollectorError(
                "contract-invalid", "contract", "control identity is malformed"
            )
        _, identity = _read_file(
            REPOSITORY_ROOT / relative,
            maximum=MAX_CONTRACT_BYTES,
            expected_sha256=digest,
            expected_mode=mode,
        )
        records[role] = {
            "mode_octal": identity["mode_octal"],
            "path": relative,
            "sha256": identity["sha256"],
            "size_bytes": identity["size_bytes"],
        }
        identities[role] = identity
    contract_relative = FROZEN_CONTRACT_PATH.relative_to(REPOSITORY_ROOT).as_posix()
    _, contract_identity = _read_file(
        FROZEN_CONTRACT_PATH,
        maximum=MAX_CONTRACT_BYTES,
        expected_mode="0644",
    )
    records["contract"] = {
        "mode_octal": contract_identity["mode_octal"],
        "path": contract_relative,
        "sha256": contract_identity["sha256"],
        "size_bytes": contract_identity["size_bytes"],
    }
    identities["contract"] = contract_identity
    return dict(sorted(records.items())), dict(sorted(identities.items()))


def _load_frozen_contract() -> tuple[dict[str, object], dict[str, object], dict]:
    raw, identity = _read_file(
        FROZEN_CONTRACT_PATH,
        maximum=MAX_CONTRACT_BYTES,
        expected_mode="0644",
    )
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise D0CollectorError(
            "contract-invalid", "contract", "frozen contract is invalid JSON"
        ) from error
    if (
        not isinstance(value, dict)
        or set(value) != CONTRACT_TOP_LEVEL_KEYS
        or value["schema"] != CONTRACT_SCHEMA
        or type(value["version"]) is not int
        or value["version"] != CONTRACT_VERSION
        or value["state"] != CONTRACT_STATE
        or value["owner"] != CONTRACT_OWNER
        or value["authority"] != AUTHORITY
    ):
        raise D0CollectorError(
            "contract-invalid", "contract", "frozen contract boundary differs"
        )
    if raw != _canonical(value) + b"\n":
        raise D0CollectorError(
            "contract-invalid",
            "contract",
            "frozen contract is not canonical ASCII JSON plus LF",
        )
    _validate_contract_repository(value)
    _contract_allowlist(value)
    _contract_manifest_path(value)
    controls, identities = _control_bindings(value)
    if (
        controls["contract"]["sha256"] != identity["sha256"]
        or controls["contract"]["size_bytes"] != identity["size_bytes"]
        or controls["contract"]["mode_octal"] != identity["mode_octal"]
    ):
        raise D0CollectorError(
            "contract-raced",
            "contract",
            "frozen contract changed while its control closure was loaded",
        )
    contract_record = {
        "mode_octal": identity["mode_octal"],
        "path": FROZEN_CONTRACT_PATH.relative_to(REPOSITORY_ROOT).as_posix(),
        "resolved_path": identity["resolved_path"],
        "sha256": identity["sha256"],
        "size_bytes": identity["size_bytes"],
    }
    return (
        value,
        contract_record,
        {
            "records": controls,
            "identities": identities,
        },
    )


def _annotated_tag_fields(
    *,
    tag_name: str,
    tag_object: str,
    target: str,
    required: tuple[str, ...],
) -> dict[str, str]:
    raw = _git_text("cat-file", "tag", tag_object)
    if "\r" in raw or "\x00" in raw:
        raise D0CollectorError(
            "source-tag-message-malformed",
            "source",
            f"{tag_name} tag object has forbidden bytes",
        )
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
        raise D0CollectorError(
            "source-tag-object-malformed",
            "source",
            f"{tag_name} annotated tag header differs",
        )
    fields: dict[str, str] = {}
    order: list[str] = []
    field_rows_started = False
    narrative_rows = 0
    for line in body.split("\n"):
        if not line:
            continue
        match = TAG_FIELD_LINE.fullmatch(line)
        if match is None:
            if field_rows_started or narrative_rows >= 1:
                raise D0CollectorError(
                    "source-tag-message-malformed",
                    "source",
                    f"{tag_name} tag body contains an unexpected row",
                )
            narrative_rows += 1
            continue
        field_rows_started = True
        key, value = match.groups()
        if key not in required:
            raise D0CollectorError(
                "source-tag-field-unknown",
                "source",
                f"{tag_name} tag body contains unknown field {key!r}",
            )
        if key in fields:
            raise D0CollectorError(
                "source-tag-field-duplicate",
                "source",
                f"{tag_name} tag body duplicates field {key!r}",
            )
        if value != value.strip():
            raise D0CollectorError(
                "source-tag-field-malformed",
                "source",
                f"{tag_name} tag field {key!r} is not canonical",
            )
        fields[key] = value
        order.append(key)
    missing = [key for key in required if key not in fields]
    if missing:
        raise D0CollectorError(
            "source-tag-field-missing",
            "source",
            f"{tag_name} tag body lacks {missing[0]!r}",
        )
    if order != list(required):
        raise D0CollectorError(
            "source-tag-field-order",
            "source",
            f"{tag_name} tag fields are reordered",
        )
    return fields


def _expect_tag_value(
    fields: dict[str, str], key: str, expected: str, *, tag_name: str
) -> None:
    if fields[key] != expected:
        raise D0CollectorError(
            "source-tag-field-mismatch",
            "source",
            f"{tag_name} tag field {key!r} differs",
        )


def _tag_sha256(fields: dict[str, str], key: str, *, tag_name: str) -> str:
    value = fields[key]
    if HEX64.fullmatch(value) is None:
        raise D0CollectorError(
            "source-tag-field-malformed",
            "source",
            f"{tag_name} tag field {key!r} is not a SHA-256",
        )
    return value


def _tag_digest(fields: dict[str, str], key: str, *, tag_name: str) -> str:
    value = fields[key]
    if not value.startswith("sha256:") or HEX64.fullmatch(value[7:]) is None:
        raise D0CollectorError(
            "source-tag-field-malformed",
            "source",
            f"{tag_name} tag field {key!r} is not an artifact digest",
        )
    return value


def _tag_positive_decimal(fields: dict[str, str], key: str, *, tag_name: str) -> int:
    value = fields[key]
    if re.fullmatch(r"[1-9][0-9]*", value) is None:
        raise D0CollectorError(
            "source-tag-field-malformed",
            "source",
            f"{tag_name} tag field {key!r} is not a positive canonical decimal",
        )
    return int(value)


def _source_control_identity(path: Path) -> dict[str, object]:
    _raw, identity = _read_file(
        path,
        maximum=MAX_CONTRACT_BYTES,
        expected_mode="0644",
    )
    return {
        "path": path.relative_to(REPOSITORY_ROOT).as_posix(),
        "sha256": identity["sha256"],
        "size_bytes": identity["size_bytes"],
    }


def _source_identity(source_tag: str, frozen: dict[str, object]) -> dict[str, object]:
    if source_tag != EXPECTED_SOURCE_TAG:
        raise D0CollectorError("source-tag-invalid", "source", "D0 source tag differs")
    head = _git_text("rev-parse", "--verify", "HEAD").strip()
    tree = _git_text("rev-parse", "HEAD^{tree}").strip()
    if HEX40.fullmatch(head) is None or HEX40.fullmatch(tree) is None:
        raise D0CollectorError(
            "source-head-invalid", "source", "HEAD identity is malformed"
        )
    if _git_text("rev-parse", "--abbrev-ref", "HEAD").strip() != "HEAD":
        raise D0CollectorError(
            "source-not-detached", "source", "D0 source HEAD is not detached"
        )
    status = _git_text("status", "--porcelain=v1", "--untracked-files=all")
    if status:
        raise D0CollectorError(
            "source-dirty", "source", "D0 source checkout is not clean"
        )
    exact_tags = sorted(
        line for line in _git_text("tag", "--points-at", "HEAD").splitlines() if line
    )
    if exact_tags != EXPECTED_HEAD_TAGS:
        raise D0CollectorError(
            "source-tag-set-mismatch", "source", "exact HEAD tag set differs"
        )
    tag_objects: dict[str, str] = {}
    for tag_name in EXPECTED_HEAD_TAGS:
        if _git_text("cat-file", "-t", f"refs/tags/{tag_name}").strip() != "tag":
            raise D0CollectorError(
                "source-tag-lightweight",
                "source",
                f"{tag_name} is not an annotated tag",
            )
        if _git_text("rev-parse", f"{tag_name}^{{commit}}").strip() != head:
            raise D0CollectorError(
                "source-tag-target",
                "source",
                f"{tag_name} does not point to HEAD",
            )
        tag_object = _git_text("rev-parse", f"refs/tags/{tag_name}").strip()
        if HEX40.fullmatch(tag_object) is None:
            raise D0CollectorError(
                "source-tag-object-malformed",
                "source",
                f"{tag_name} object identity is malformed",
            )
        tag_objects[tag_name] = tag_object
    source_tag_object = tag_objects[source_tag]
    qualification_tag_object = tag_objects[EXPECTED_QUALIFICATION_TAG]
    if (
        _git_text("cat-file", "-t", f"refs/tags/{PARENT_V4_TAG}").strip() != "tag"
        or _git_text("rev-parse", f"refs/tags/{PARENT_V4_TAG}").strip()
        != PARENT_V4_TAG_OBJECT
        or _git_text("rev-parse", f"{PARENT_V4_TAG}^{{commit}}").strip()
        != PARENT_V4_COMMIT
        or _git_text("rev-parse", f"{PARENT_V4_COMMIT}^{{tree}}").strip()
        != PARENT_V4_TREE
        or not _git_is_ancestor(PARENT_V4_COMMIT, head)
    ):
        raise D0CollectorError(
            "source-parent-v4-mismatch",
            "source",
            "qualified parent v4 custody or ancestry differs",
        )
    origin = _git_text("remote", "get-url", "origin").strip()
    if origin != EXPECTED_ORIGIN:
        raise D0CollectorError("source-origin-mismatch", "source", "origin URL differs")
    allowlist = _contract_allowlist(frozen)
    diff_rows = [
        line.split("\t", 1)
        for line in _git_text(
            "diff",
            "--name-status",
            "--no-renames",
            PARENT_V4_COMMIT,
            "HEAD",
        ).splitlines()
        if line
    ]
    if (
        any(len(row) != 2 or row[0] != "A" for row in diff_rows)
        or sorted(row[1] for row in diff_rows) != allowlist
    ):
        raise D0CollectorError(
            "source-diff-mismatch",
            "source",
            "parent-v4-to-D0 diff is not the frozen add-only allowlist",
        )
    manifest_name = _contract_manifest_path(frozen)
    manifest_path = REPOSITORY_ROOT / manifest_name
    manifest_raw, manifest_identity = _read_file(
        manifest_path, maximum=MAX_CONTRACT_BYTES, expected_mode="0644"
    )
    controls: dict[str, dict[str, object]] = {
        "source_manifest": {
            "path": manifest_name,
            "sha256": manifest_identity["sha256"],
            "size_bytes": manifest_identity["size_bytes"],
        }
    }
    for role, path in SOURCE_QUALIFICATION_CONTROL_PATHS.items():
        if role == "source_manifest":
            continue
        controls[role] = _source_control_identity(path)
    manifest_tool = importlib.import_module("tools.build_exp016_g1_source_manifest")
    try:
        verification = manifest_tool.verify_workspace(REPOSITORY_ROOT, manifest_raw)
    except Exception as error:
        raise D0CollectorError(
            "source-manifest-mismatch",
            "source",
            "D0 manifest does not exactly equal the workspace",
        ) from error
    repository_policy = _contract_repository(frozen)
    expected_manifest_sha = repository_policy.get("source_manifest_sha256")
    if (
        expected_manifest_sha is not None
        and verification["raw_sha256"] != expected_manifest_sha
    ):
        raise D0CollectorError(
            "source-manifest-hash", "source", "D0 manifest hash differs"
        )
    source_fields = _annotated_tag_fields(
        tag_name=source_tag,
        tag_object=source_tag_object,
        target=head,
        required=SOURCE_TAG_FIELDS,
    )
    qualification_fields = _annotated_tag_fields(
        tag_name=EXPECTED_QUALIFICATION_TAG,
        tag_object=qualification_tag_object,
        target=head,
        required=QUALIFICATION_TAG_FIELDS,
    )
    _expect_tag_value(
        source_fields, "d0-source-pretag-status", "qualified", tag_name=source_tag
    )
    _expect_tag_value(
        source_fields,
        "parent-g1s-v4-tag-object",
        PARENT_V4_TAG_OBJECT,
        tag_name=source_tag,
    )
    _expect_tag_value(
        source_fields,
        "parent-g1s-v4-commit",
        PARENT_V4_COMMIT,
        tag_name=source_tag,
    )
    _expect_tag_value(
        source_fields,
        "parent-g1s-v4-tree",
        PARENT_V4_TREE,
        tag_name=source_tag,
    )
    for field, role in (
        ("contract-sha256", "contract"),
        ("source-manifest-sha256", "source_manifest"),
        ("protocol-sha256", "protocol"),
        ("workflow-sha256", "workflow"),
        ("pretag-workflow-sha256", "pretag_workflow"),
    ):
        _expect_tag_value(
            source_fields, field, str(controls[role]["sha256"]), tag_name=source_tag
        )
    pretag_run_id = _tag_positive_decimal(
        source_fields, "pretag-run-id", tag_name=source_tag
    )
    _expect_tag_value(source_fields, "pretag-run-attempt", "1", tag_name=source_tag)
    pretag_artifacts: list[dict[str, object]] = []
    pretag_artifact_ids: set[int] = set()
    for replica in range(1, 4):
        prefix = f"pretag-artifact-replica-{replica}-"
        artifact_id = _tag_positive_decimal(
            source_fields, prefix + "id", tag_name=source_tag
        )
        if artifact_id in pretag_artifact_ids:
            raise D0CollectorError(
                "source-tag-field-mismatch",
                "source",
                "pretag artifact IDs are not pairwise distinct",
            )
        pretag_artifact_ids.add(artifact_id)
        expected_name = (
            f"exp016-d0-source-v3-pretag-replica-{replica}-{head}-{pretag_run_id}-1"
        )
        _expect_tag_value(
            source_fields, prefix + "name", expected_name, tag_name=source_tag
        )
        pretag_artifacts.append(
            {
                "digest": _tag_digest(
                    source_fields, prefix + "digest", tag_name=source_tag
                ),
                "id": artifact_id,
                "name": expected_name,
                "replica": replica,
                "size_bytes": _tag_positive_decimal(
                    source_fields, prefix + "size-bytes", tag_name=source_tag
                ),
            }
        )
    _expect_tag_value(
        qualification_fields,
        "d0-source-tagged-status",
        "qualified",
        tag_name=EXPECTED_QUALIFICATION_TAG,
    )
    for field, expected in (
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
    source_qualification = {
        "causal_chain_complete": True,
        "controls": dict(sorted(controls.items())),
        "pretag": {
            "artifacts": pretag_artifacts,
            "designated_replica": 1,
            "job_id": _tag_positive_decimal(
                source_fields, "pretag-job-id", tag_name=source_tag
            ),
            "outer_result_sha256": _tag_sha256(
                source_fields,
                "d0-source-pretag-outer-result-sha256",
                tag_name=source_tag,
            ),
            "receipt_sha256": _tag_sha256(
                source_fields,
                "d0-source-pretag-receipt-sha256",
                tag_name=source_tag,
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
    return {
        "clean": True,
        "contract_diff_allowlist": allowlist,
        "contract_diff_matches": True,
        "detached_head": True,
        "exact_tags": exact_tags,
        "head": head,
        "manifest_entry_count": verification["entry_count"],
        "manifest_path": manifest_name,
        "manifest_records_sha256": verification["records_sha256"],
        "manifest_sha256": manifest_identity["sha256"],
        "manifest_size_bytes": manifest_identity["size_bytes"],
        "manifest_workspace_equal": True,
        "origin": origin,
        "qualification_tag_object": qualification_tag_object,
        "parent_v4_commit": PARENT_V4_COMMIT,
        "parent_v4_is_ancestor": True,
        "parent_v4_tag": PARENT_V4_TAG,
        "parent_v4_tag_object": PARENT_V4_TAG_OBJECT,
        "parent_v4_tree": PARENT_V4_TREE,
        "repository_root": str(REPOSITORY_ROOT),
        "requested_source_tag": source_tag,
        "source_tag_object": source_tag_object,
        "source_tag_points_to_head": True,
        "source_qualification": source_qualification,
        "tree": tree,
    }


def _g1s_evidence() -> dict[str, object]:
    return {
        "qualified": True,
        "parent_source_qualification": {
            "commit": PARENT_V4_COMMIT,
            "source_gate_outer_result_sha256": G1_PRETAG_OUTER_SHA256,
            "source_gate_receipt_sha256": G1_PRETAG_RECEIPT_SHA256,
            "source_manifest": {
                "entry_count": G1_SOURCE_MANIFEST_ENTRY_COUNT,
                "path": G1_SOURCE_MANIFEST_PATH,
                "records_sha256": G1_SOURCE_MANIFEST_RECORDS_SHA256,
                "sha256": G1_SOURCE_MANIFEST_SHA256,
                "size_bytes": G1_SOURCE_MANIFEST_SIZE_BYTES,
            },
            "status": "qualified",
            "tag": PARENT_V4_TAG,
            "tag_object": PARENT_V4_TAG_OBJECT,
            "tree": PARENT_V4_TREE,
        },
        "final_tagged_replica": {
            "artifact_digest": G1_TAGGED_ARTIFACT_DIGEST,
            "artifact_id": G1_TAGGED_ARTIFACT_ID,
            "artifact_name": G1_TAGGED_ARTIFACT_NAME,
            "artifact_size_bytes": G1_TAGGED_ARTIFACT_SIZE_BYTES,
            "job_id": G1_TAGGED_JOB_ID,
            "junit_sha256": G1_TAGGED_JUNIT_SHA256,
            "outer_result_sha256": G1_TAGGED_OUTER_SHA256,
            "receipt_sha256": G1_TAGGED_RECEIPT_SHA256,
            "run_attempt": G1_TAGGED_RUN_ATTEMPT,
            "run_id": G1_TAGGED_RUN_ID,
            "status": "qualified",
            "stderr_sha256": G1_TAGGED_STDERR_SHA256,
            "stdout_sha256": G1_TAGGED_STDOUT_SHA256,
        },
    }


def _load_g1l_verifier() -> object:
    return importlib.import_module("tools.verify_exp016_g1l_host_qualification_receipt")


def _g1l_evidence() -> tuple[dict[str, object], str]:
    receipt_raw, _ = _read_file(
        G1L_RECEIPT_PATH,
        maximum=MAX_JSON_EVIDENCE_BYTES,
        expected_sha256=G1L_RECEIPT_SHA256,
        expected_mode="0600",
    )
    _, _ = _read_file(
        G1L_SIDECAR_PATH,
        maximum=4096,
        expected_sha256=G1L_SIDECAR_SHA256,
        expected_mode="0600",
    )
    _, _ = _read_file(
        G1L_CLAIM_PATH,
        maximum=4096,
        expected_sha256=G1L_CLAIM_SHA256,
        expected_mode="0600",
    )
    verifier = _load_g1l_verifier()
    result = verifier.verify_receipt_artifacts(
        G1L_RECEIPT_PATH, G1L_SIDECAR_PATH, same_host=True
    )
    result_hash = _sha(verifier.canonical_json_bytes(result) + b"\n")
    if (
        result_hash != G1L_LIVE_VERIFICATION_SHA256
        or result.get("advances_to_d0") is not True
        or result.get("g1l_qualified") is not True
    ):
        raise D0CollectorError(
            "g1l-live-verification-failed",
            "g1l",
            "live G1-L independent verification did not advance to D0",
        )
    receipt = _strict_json(receipt_raw, "G1-L receipt")
    external_digest = _sha(_canonical(receipt["external_tcb"]))
    return {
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
    }, external_digest


def _contract_module() -> object:
    return importlib.import_module("experiments.016_generic_csl_backend.d0_contract")


def _external_tcb(runtime: object) -> list[dict[str, object]]:
    expected = _contract_module().expected_external_tcb_records(str(REPOSITORY_ROOT))
    logical_roles = {"in_sif_cslc_driver", "in_sif_python"}
    for record in expected:
        if record["role"] in logical_roles:
            continue
        path = Path(record["path"])
        identity = runtime._hash_file_identity(
            path,
            expected_size=record["size_bytes"],
            expected_sha256=record["sha256"],
            expected_mode_octal=record["mode_octal"],
            maximum=max(int(record["size_bytes"]), 1),
        )
        if identity["resolved_path"] != record["resolved_path"]:
            raise D0CollectorError(
                "external-tcb-resolution",
                "external-tcb",
                f"external TCB resolution differs: {record['role']}",
            )
    return expected


def _host(runtime: object) -> dict[str, object]:
    return runtime._host_identity()


def _literal_environment(run_root: Path) -> dict[str, str]:
    home = run_root / "home"
    cache = run_root / "apptainer-cache"
    temporary = run_root / "apptainer-tmp"
    for path in (home, cache, temporary):
        path.mkdir(mode=0o700)
        os.chmod(path, 0o700)
    return _contract_module().expected_environment(
        campaign_root=str(run_root),
        repository_root=str(REPOSITORY_ROOT),
    )


@contextmanager
def _temporary_environment(environment: dict[str, str]) -> Iterator[None]:
    original = dict(os.environ)
    os.environ.clear()
    os.environ.update(environment)
    try:
        yield
    finally:
        os.environ.clear()
        os.environ.update(original)


def _acquire_lock(path: Path) -> _HeldLock:
    try:
        import fcntl
    except ImportError as error:
        raise D0CollectorError(
            "flock-unavailable", "exclusivity", "POSIX flock is unavailable"
        ) from error
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
    os.fchmod(descriptor, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as error:
        os.close(descriptor)
        raise D0CollectorError(
            "exclusive-lock-busy",
            "exclusivity",
            "shared compiler/simulator lock is held",
        ) from error
    opened = os.fstat(descriptor)
    named = path.lstat()
    if (
        not stat.S_ISREG(opened.st_mode)
        or opened.st_nlink != 1
        or stat.S_IMODE(opened.st_mode) != 0o600
        or (opened.st_dev, opened.st_ino) != (named.st_dev, named.st_ino)
        or (hasattr(os, "getuid") and opened.st_uid != os.getuid())
    ):
        fcntl.flock(descriptor, fcntl.LOCK_UN)
        os.close(descriptor)
        raise D0CollectorError(
            "exclusive-lock-unsafe", "exclusivity", "shared lock is unsafe"
        )

    def release() -> None:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)

    return _HeldLock(
        descriptor=descriptor,
        record={
            "acquired": True,
            "mode_octal": "0600",
            "path": str(path),
            "shared_across_campaigns": True,
        },
        release=release,
    )


def _load_worker() -> Callable[..., object]:
    return importlib.import_module(
        "experiments.016_generic_csl_backend.compile_development"
    ).run_development_compile


def _load_observer() -> Callable[..., tuple[str, dict[str, object]]]:
    return importlib.import_module(
        "experiments.016_generic_csl_backend.observe_compile_v2"
    ).write_observation


def _load_worker_tree_inventory() -> Callable[..., dict[str, object]]:
    observer = importlib.import_module(
        "experiments.016_generic_csl_backend.observe_compile_v2"
    )

    def inventory(
        run_root: Path,
        *,
        max_tree_entries: int,
        max_tree_bytes: int,
    ) -> dict[str, object]:
        try:
            resolved = observer._safe_directory(run_root)
            tree = observer._inventory_tree(
                run_root,
                max_entries=max_tree_entries,
                max_total_bytes=max_tree_bytes,
            )
            top_files = {
                str(item["path"])
                for item in tree["files"]
                if "/" not in str(item["path"])
            }
            top_directories = {
                str(item["path"])
                for item in tree["directories"]
                if "/" not in str(item["path"])
            }
            if top_files != {RAW_WORKER_RECEIPT_NAME} or top_directories != {
                "source-package"
            }:
                raise D0CollectorError(
                    "worker-tree-schema",
                    "worker",
                    "development worker top-level inventory differs",
                )
            if run_root.resolve(strict=True) != resolved:
                raise D0CollectorError(
                    "worker-tree-raced", "worker", "development worker root changed"
                )
            return tree
        except D0CollectorError:
            raise
        except Exception as error:
            raise D0CollectorError(
                "worker-tree-invalid",
                "worker",
                f"bounded worker inventory failed: {type(error).__name__}",
            ) from error

    return inventory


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
        source=_source_identity,
        g1l=_g1l_evidence,
        host=lambda: _host(runtime),
        external_tcb=lambda: _external_tcb(runtime),
        controls_post=lambda value: _control_bindings(value)[0],
        validate_receipt=contract.validate_receipt,
        worker=_load_worker(),
        inventory_worker_tree=_load_worker_tree_inventory(),
        observer=_load_observer(),
    )


def _worker_stream_bytes(value: object, *, context: str) -> bytes:
    if not isinstance(value, dict) or set(value) != {
        "captured_base64",
        "captured_bytes",
        "sha256",
        "total_bytes",
        "truncated",
    }:
        raise D0CollectorError(
            "worker-stream-schema", "worker", f"{context} stream schema differs"
        )
    encoded = value["captured_base64"]
    if not isinstance(encoded, str) or not encoded.isascii():
        raise D0CollectorError(
            "worker-stream-schema", "worker", f"{context} stream is not ASCII"
        )
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as error:
        raise D0CollectorError(
            "worker-stream-schema", "worker", f"{context} stream base64 is invalid"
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
        raise D0CollectorError(
            "worker-stream-invalid",
            "worker",
            f"{context} stream is incomplete, oversized, or inconsistent",
        )
    return payload


def _worker_identity(value: object, *, context: str) -> dict[str, object]:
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
        raise D0CollectorError(
            "worker-identity-schema", "worker", f"{context} identity schema differs"
        )
    if value["available"] is not True or value["error"] is not None:
        raise D0CollectorError(
            "worker-identity-invalid", "worker", f"{context} identity is unavailable"
        )
    for name in ("device", "inode", "mtime_ns", "size_bytes"):
        if type(value[name]) is not int or value[name] < 0:
            raise D0CollectorError(
                "worker-identity-invalid",
                "worker",
                f"{context}.{name} is invalid",
            )
    digest = value["sha256"]
    if not isinstance(digest, str) or HEX64.fullmatch(digest) is None:
        raise D0CollectorError(
            "worker-identity-invalid", "worker", f"{context} digest is invalid"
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
        raise D0CollectorError(
            "worker-process-schema", "worker", "worker process schema differs"
        )
    for name in (
        "capture_complete",
        "group_termination_attempted",
        "output_limit_exceeded",
        "timed_out",
    ):
        if type(raw[name]) is not bool:
            raise D0CollectorError(
                "worker-process-schema",
                "worker",
                f"worker process {name} is not boolean",
            )
    if (
        type(raw["duration_ns"]) is not int
        or raw["duration_ns"] < 0
        or not isinstance(raw["started_utc"], str)
        or not raw["started_utc"]
        or not isinstance(raw["ended_utc"], str)
        or not raw["ended_utc"]
        or not isinstance(raw["group_termination_result"], str)
        or not raw["group_termination_result"]
    ):
        raise D0CollectorError(
            "worker-process-schema", "worker", "worker process metadata differs"
        )
    _worker_stream_bytes(raw["stdout"], context="stdout")
    _worker_stream_bytes(raw["stderr"], context="stderr")
    clean = (
        raw["capture_complete"] is True
        and raw["group_termination_attempted"] is False
        and raw["group_termination_result"] == "not-needed"
        and raw["output_limit_exceeded"] is False
        and raw["timed_out"] is False
    )
    exit_status = raw["exit_status"]
    if (
        not clean
        or type(exit_status) is not int
        or (expected_outcome == WORKER_SUCCESS_OUTCOME and exit_status != 0)
        or (expected_outcome == WORKER_FAILURE_OUTCOME and exit_status <= 0)
        or expected_outcome not in {WORKER_SUCCESS_OUTCOME, WORKER_FAILURE_OUTCOME}
    ):
        raise D0CollectorError(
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
        "exit_status": raw["exit_status"],
        "group_termination_attempted": raw["group_termination_attempted"],
        "group_termination_result": raw["group_termination_result"],
        "interruption_signal": None,
        "output_limit_exceeded": raw["output_limit_exceeded"],
        "started_utc": raw["started_utc"],
        "stderr": raw["stderr"],
        "stdout": raw["stdout"],
        "timed_out": raw["timed_out"],
    }


def _worker_version_record(receipt: dict[str, object]) -> dict[str, object]:
    compiler = receipt.get("compiler")
    if not isinstance(compiler, dict) or set(compiler) != {
        "compile_launcher",
        "version_probe",
    }:
        raise D0CollectorError(
            "worker-receipt-schema", "worker", "worker compiler record differs"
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
        raise D0CollectorError(
            "worker-receipt-schema", "worker", "compile launcher record differs"
        )
    launcher_identities = [
        _worker_identity(launcher[name], context=f"compile launcher {name}")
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
        raise D0CollectorError(
            "worker-compiler-identity", "worker", "compile launcher identity differs"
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
        raise D0CollectorError(
            "worker-receipt-schema", "worker", "version probe record differs"
        )
    probe_identities = [
        _worker_identity(version[name], context=f"version probe {name}")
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
        != [CSLC_DRIVER_INTERNAL_PATH, *FIXED_VERSION_PROBE_ARGUMENTS]
        or probe_identities[0] != probe_identities[1]
        or probe_identities[0] != probe_identities[2]
        or probe_identities[0]["sha256"] != VERSION_PROBE_SHA256
        or probe_identities[0]["size_bytes"] != VERSION_PROBE_SIZE_BYTES
    ):
        raise D0CollectorError(
            "worker-version-identity", "worker", "version probe identity differs"
        )
    return version


def _worker_source_records(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list):
        raise D0CollectorError(
            "worker-source-schema", "worker", "source closure files are not a list"
        )
    records: list[dict[str, object]] = []
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, dict) or set(item) != {
            "path",
            "sha256",
            "size_bytes",
        }:
            raise D0CollectorError(
                "worker-source-schema", "worker", "source closure file differs"
            )
        try:
            path = _safe_relative(item["path"])
        except D0CollectorError as error:
            raise D0CollectorError(
                "worker-source-schema",
                "worker",
                "source closure file path is unsafe",
            ) from error
        digest = item["sha256"]
        size = item["size_bytes"]
        if (
            path in seen
            or not isinstance(digest, str)
            or HEX64.fullmatch(digest) is None
            or type(size) is not int
            or size < 0
        ):
            raise D0CollectorError(
                "worker-source-schema", "worker", "source closure file is invalid"
            )
        seen.add(path)
        records.append({"path": path, "sha256": digest, "size_bytes": size})
    if records != sorted(records, key=lambda item: str(item["path"])):
        raise D0CollectorError(
            "worker-source-schema",
            "worker",
            "source closure files are not path-sorted",
        )
    return records


def _validate_worker_source(source: dict[str, object]) -> None:
    records = _worker_source_records(source["files"])
    closure_sha = source["closure_sha256"]
    if (
        not isinstance(closure_sha, str)
        or HEX64.fullmatch(closure_sha) is None
        or closure_sha != _sha(_canonical(records))
    ):
        raise D0CollectorError(
            "worker-source-binding",
            "worker",
            "source closure digest contradicts its canonical file records",
        )


def _capture_worker_receipt(
    worker_result: object,
    worker_root: Path,
    environment_sha: str,
    worker_control: object,
) -> _WorkerCapture:
    raw_path = worker_root / RAW_WORKER_RECEIPT_NAME
    raw, raw_identity = _read_file(
        raw_path,
        maximum=WORKER_MAX_RECEIPT_BYTES,
        expected_mode="0600",
    )
    receipt = _strict_json(raw, "development compile receipt")
    if (
        set(receipt) != WORKER_RECEIPT_KEYS
        or receipt.get("receipt_schema") != WORKER_RECEIPT_SCHEMA
        or receipt.get("receipt_version") != WORKER_RECEIPT_VERSION
        or receipt.get("outcome")
        not in {WORKER_SUCCESS_OUTCOME, WORKER_FAILURE_OUTCOME}
        or receipt.get("trust") != WORKER_TRUST
    ):
        raise D0CollectorError(
            "worker-receipt-boundary",
            "worker",
            "worker receipt schema, outcome, or trust boundary differs",
        )
    expected_wrapper = None
    if isinstance(worker_control, dict):
        expected_wrapper = {
            name: worker_control.get(name) for name in ("path", "sha256", "size_bytes")
        }
    if receipt.get("wrapper") != expected_wrapper:
        raise D0CollectorError(
            "worker-wrapper-binding", "worker", "worker wrapper binding differs"
        )
    try:
        result_root = Path(worker_result.run_root)
        result_receipt = Path(worker_result.receipt_path)
    except (AttributeError, TypeError) as error:
        raise D0CollectorError(
            "worker-result-schema", "worker", "worker result schema differs"
        ) from error
    outcome = receipt["outcome"]
    expected_status = 0 if outcome == WORKER_SUCCESS_OUTCOME else 1
    if (
        result_root != worker_root
        or result_receipt != raw_path
        or getattr(worker_result, "receipt_sha256", None) != raw_identity["sha256"]
        or getattr(worker_result, "outcome", None) != outcome
        or getattr(worker_result, "wrapper_exit_status", None) != expected_status
    ):
        raise D0CollectorError(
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
        raise D0CollectorError(
            "worker-receipt-schema", "worker", "compile invocation schema differs"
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
        raise D0CollectorError(
            "worker-invocation-mismatch", "worker", "compile invocation differs"
        )
    version = _worker_version_record(receipt)
    package_root = worker_root / "source-package"
    compile_process = _process_record(
        invocation["process"],
        argv=WORKER_COMPILE_ARGV,
        cwd=package_root,
        executable=FIXED_CSLC_PATH,
        environment_sha256=environment_sha,
        expected_outcome=str(outcome),
    )
    version_process = _process_record(
        version["process"],
        argv=WORKER_VERSION_PROBE_ARGV,
        cwd=package_root,
        executable=FIXED_VERSION_PROBE_PATH,
        environment_sha256=environment_sha,
        expected_outcome=WORKER_SUCCESS_OUTCOME,
    )
    version_stdout = _worker_stream_bytes(
        version["process"]["stdout"], context="version stdout"
    )
    version_stderr = _worker_stream_bytes(
        version["process"]["stderr"], context="version stderr"
    )
    if (
        version_stdout != EXPECTED_VERSION_PROBE_STDOUT
        or version_stderr != b""
        or version_process["ended_utc"] > compile_process["started_utc"]
    ):
        raise D0CollectorError(
            "worker-process-order",
            "worker",
            "version probe bytes or process order differ",
        )
    integrity = receipt.get("integrity")
    source = receipt.get("source")
    if (
        not isinstance(integrity, dict)
        or set(integrity)
        != {
            "compiler_unchanged",
            "compiler_version_probe_unchanged",
            "package_integrity_error",
            "package_tree_sha256_after",
            "source_closure_sha256_after",
            "source_package_unchanged",
            "source_unchanged",
        }
        or not isinstance(source, dict)
        or set(source)
        != {
            "closure_sha256",
            "device_program_sha256",
            "files",
            "image_sha256",
            "package_bytes",
            "package_manifest_sha256",
            "package_tree_sha256",
        }
    ):
        raise D0CollectorError(
            "worker-integrity-schema", "worker", "worker integrity schema differs"
        )
    _validate_worker_source(source)
    if (
        integrity["compiler_unchanged"] is not True
        or integrity["compiler_version_probe_unchanged"] is not True
        or integrity["source_unchanged"] is not True
        or integrity["source_package_unchanged"] is not True
        or integrity["package_integrity_error"] is not None
        or integrity["source_closure_sha256_after"] != source["closure_sha256"]
        or integrity["package_tree_sha256_after"] != source["package_tree_sha256"]
    ):
        raise D0CollectorError(
            "worker-integrity-failed",
            "worker",
            "worker compiler/source/package integrity differs",
        )
    if not isinstance(receipt.get("host"), dict):
        raise D0CollectorError(
            "worker-receipt-schema", "worker", "worker host claim is not an object"
        )
    return _WorkerCapture(
        raw=raw,
        raw_identity=raw_identity,
        receipt=receipt,
        processes={
            "compile": compile_process,
            "version_probe": version_process,
        },
    )


def _bind_worker_tree(
    tree: object,
    raw_identity: dict[str, object],
) -> dict[str, object]:
    if not isinstance(tree, dict) or not isinstance(tree.get("files"), list):
        raise D0CollectorError(
            "worker-tree-schema", "worker", "bounded worker tree schema differs"
        )
    records = [
        item
        for item in tree["files"]
        if isinstance(item, dict) and item.get("path") == RAW_WORKER_RECEIPT_NAME
    ]
    if len(records) != 1:
        raise D0CollectorError(
            "worker-tree-binding", "worker", "worker tree omits its raw receipt"
        )
    record = records[0]
    if (
        record.get("mode_octal") != "0600"
        or record.get("sha256") != raw_identity["sha256"]
        or record.get("size_bytes") != raw_identity["size_bytes"]
    ):
        raise D0CollectorError(
            "worker-tree-binding", "worker", "worker tree/raw receipt binding differs"
        )
    return tree


def _validate_failed_source_package(
    capture: _WorkerCapture,
    tree: dict[str, object],
) -> None:
    static_records: list[dict[str, object]] = []
    seen: set[str] = set()
    prefix = "source-package/"
    output_prefix = "source-package/out/"
    for item in tree["files"]:
        if not isinstance(item, dict) or set(item) != {
            "mode_octal",
            "path",
            "sha256",
            "size_bytes",
        }:
            raise D0CollectorError(
                "worker-tree-schema", "worker", "worker tree file record differs"
            )
        full_path = item["path"]
        if not isinstance(full_path, str):
            raise D0CollectorError(
                "worker-tree-schema", "worker", "worker tree file path is not text"
            )
        if not full_path.startswith(prefix) or full_path.startswith(output_prefix):
            continue
        try:
            path = _safe_relative(full_path[len(prefix) :])
        except D0CollectorError as error:
            raise D0CollectorError(
                "worker-package-binding",
                "worker",
                "static source-package path is unsafe",
            ) from error
        digest = item["sha256"]
        size = item["size_bytes"]
        if (
            path in seen
            or not isinstance(digest, str)
            or HEX64.fullmatch(digest) is None
            or type(size) is not int
            or size < 0
        ):
            raise D0CollectorError(
                "worker-package-binding",
                "worker",
                "static source-package record is invalid",
            )
        seen.add(path)
        static_records.append({"path": path, "sha256": digest, "size_bytes": size})
    if static_records != sorted(static_records, key=lambda item: str(item["path"])):
        raise D0CollectorError(
            "worker-package-binding",
            "worker",
            "static source-package records are not path-sorted",
        )
    source = capture.receipt["source"]
    assert isinstance(source, dict)
    package_tree_sha = source["package_tree_sha256"]
    package_manifest_sha = source["package_manifest_sha256"]
    package_bytes = source["package_bytes"]
    manifests = [item for item in static_records if item["path"] == "manifest.json"]
    if (
        not isinstance(package_tree_sha, str)
        or HEX64.fullmatch(package_tree_sha) is None
        or package_tree_sha != _sha(_canonical(static_records))
        or type(package_bytes) is not int
        or package_bytes < 0
        or package_bytes != sum(int(item["size_bytes"]) for item in static_records)
        or not isinstance(package_manifest_sha, str)
        or HEX64.fullmatch(package_manifest_sha) is None
        or len(manifests) != 1
        or manifests[0]["sha256"] != package_manifest_sha
    ):
        raise D0CollectorError(
            "worker-package-binding",
            "worker",
            "source-package claims contradict the bounded worker tree",
        )


def _worker_output_records(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list):
        raise D0CollectorError(
            "worker-output-schema", "worker", "compiled output files are not a list"
        )
    result: list[dict[str, object]] = []
    seen: set[str] = set()
    for item in value:
        if not isinstance(item, dict) or set(item) != {
            "path",
            "sha256",
            "size_bytes",
        }:
            raise D0CollectorError(
                "worker-output-schema", "worker", "compiled output file differs"
            )
        path = _safe_relative(item["path"])
        digest = item["sha256"]
        size = item["size_bytes"]
        if (
            path in seen
            or not isinstance(digest, str)
            or HEX64.fullmatch(digest) is None
            or type(size) is not int
            or size < 0
        ):
            raise D0CollectorError(
                "worker-output-schema", "worker", "compiled output file is invalid"
            )
        seen.add(path)
        result.append({"path": path, "sha256": digest, "size_bytes": size})
    if result != sorted(result, key=lambda item: str(item["path"])):
        raise D0CollectorError(
            "worker-output-schema", "worker", "compiled output files are not sorted"
        )
    return result


def _validate_failed_output(
    capture: _WorkerCapture,
    tree: dict[str, object],
) -> None:
    output = capture.receipt.get("compiled_output")
    if not isinstance(output, dict) or set(output) != {
        "exists",
        "files",
        "integrity_error",
        "relative_root",
        "total_bytes",
        "tree_sha256",
        "valid",
    }:
        raise D0CollectorError(
            "worker-output-schema", "worker", "compiled output schema differs"
        )
    if (
        output["exists"] is not True
        or output["valid"] is not True
        or output["integrity_error"] is not None
        or output["relative_root"] != "source-package/out"
    ):
        raise D0CollectorError(
            "worker-output-invalid", "worker", "compiled output status differs"
        )
    claims = _worker_output_records(output["files"])
    observed: list[dict[str, object]] = []
    prefix = "source-package/out/"
    for item in tree["files"]:
        if not isinstance(item, dict):
            raise D0CollectorError(
                "worker-tree-schema", "worker", "worker tree file record differs"
            )
        path = item.get("path")
        if isinstance(path, str) and path.startswith(prefix):
            observed.append(
                {
                    "path": path[len(prefix) :],
                    "sha256": item.get("sha256"),
                    "size_bytes": item.get("size_bytes"),
                }
            )
    total = sum(int(item["size_bytes"]) for item in observed)
    if (
        observed != claims
        or output["total_bytes"] != total
        or output["tree_sha256"] != _sha(_canonical(claims))
    ):
        raise D0CollectorError(
            "worker-output-binding",
            "worker",
            "compiled output claims and bounded worker tree differ",
        )


def _failed_worker_closure(
    capture: _WorkerCapture,
    worker_root: Path,
    inventory: Callable[..., dict[str, object]],
) -> tuple[dict[str, object], dict[str, object]]:
    before = inventory(
        worker_root,
        max_tree_entries=WORKER_MAX_TREE_ENTRIES,
        max_tree_bytes=WORKER_MAX_TREE_BYTES,
    )
    repeated_raw, repeated_identity = _read_file(
        worker_root / RAW_WORKER_RECEIPT_NAME,
        maximum=WORKER_MAX_RECEIPT_BYTES,
        expected_sha256=str(capture.raw_identity["sha256"]),
        expected_mode="0600",
    )
    after = inventory(
        worker_root,
        max_tree_entries=WORKER_MAX_TREE_ENTRIES,
        max_tree_bytes=WORKER_MAX_TREE_BYTES,
    )
    if (
        repeated_raw != capture.raw
        or repeated_identity != capture.raw_identity
        or before != after
    ):
        raise D0CollectorError(
            "worker-tree-raced", "worker", "worker tree changed during capture"
        )
    tree = _bind_worker_tree(before, capture.raw_identity)
    _validate_failed_source_package(capture, tree)
    _validate_failed_output(capture, tree)
    return (
        {
            "importer": None,
            "raw_receipt": {
                "bytes_base64": base64.b64encode(capture.raw).decode("ascii"),
                "path": str(worker_root / RAW_WORKER_RECEIPT_NAME),
                "sha256": capture.raw_identity["sha256"],
                "size_bytes": capture.raw_identity["size_bytes"],
            },
            "tree": tree,
        },
        capture.processes,
    )


def _successful_worker_closure(
    capture: _WorkerCapture,
    worker_root: Path,
    observation_path: Path,
    observation_sha: str,
    observation_record: dict[str, object],
) -> tuple[dict[str, object], dict[str, object]]:
    raw_path = worker_root / RAW_WORKER_RECEIPT_NAME
    observation_raw, observation_identity = _read_file(
        observation_path,
        maximum=MAX_JSON_EVIDENCE_BYTES,
        expected_sha256=observation_sha,
        expected_mode="0600",
    )
    if _canonical(observation_record) + b"\n" != observation_raw or any(
        value is True for value in observation_record["authority"].values()
    ):
        raise D0CollectorError(
            "observation-authority-invalid",
            "observer",
            "importer output is noncanonical or authorizing",
        )
    evidence = {
        "importer": {
            "bytes_base64": base64.b64encode(observation_raw).decode("ascii"),
            "path": str(observation_path),
            "sha256": observation_identity["sha256"],
            "size_bytes": observation_identity["size_bytes"],
        },
        "raw_receipt": {
            "bytes_base64": base64.b64encode(capture.raw).decode("ascii"),
            "path": str(raw_path),
            "sha256": capture.raw_identity["sha256"],
            "size_bytes": capture.raw_identity["size_bytes"],
        },
        "tree": observation_record["input_tree"],
    }
    _bind_worker_tree(evidence["tree"], capture.raw_identity)
    return evidence, capture.processes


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


def _monitor_ok(record: dict[str, object]) -> bool:
    return (
        record.get("complete") is True
        and type(record.get("sample_count")) is int
        and record["sample_count"] > 0
        and record.get("anomalies") == []
        and record.get("interval_milliseconds") == 50
    )


def _error_from_exception(error: BaseException) -> D0CollectorError:
    if isinstance(error, D0CollectorError):
        return error
    if isinstance(error, _CollectorSignal):
        return D0CollectorError(
            "collector-interrupted",
            "collector",
            f"collector received signal {error.signum}",
        )
    if isinstance(error, KeyboardInterrupt):
        return D0CollectorError(
            "collector-interrupted", "collector", "collector was interrupted"
        )
    return D0CollectorError(
        "unexpected-collector-error",
        "collector",
        f"{type(error).__name__}: {' '.join(str(error).split())[:384]}",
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


def _receipt_sections(facts: dict[str, object], *, passed: bool) -> dict[str, object]:
    if passed:
        return {name: facts.get(name) for name in _FAILURE_PREFIX}
    result: dict[str, object] = {}
    gap = False
    for name in _FAILURE_PREFIX:
        value = facts.get(name)
        if gap or value is None:
            gap = True
            result[name] = None
        else:
            result[name] = value
    return result


def _terminal_receipt(
    *,
    run_name: str,
    run_root: Path,
    claim: dict[str, object],
    started_utc: str,
    facts: dict[str, object],
    error: D0CollectorError | None,
) -> dict[str, object]:
    passed = error is None
    retained = _receipt_sections(facts, passed=passed)
    return {
        "attempt": {
            "campaign_root": str(run_root),
            "campaign_root_mode_octal": "0700",
            "ended_utc": _utc_now(),
            "freshly_created": True,
            "observation_class": "nonpromotable-compiler-observation",
            "one_shot_claim": claim,
            "rerun_permitted": False,
            "run_name": run_name,
            "started_utc": started_utc,
        },
        "authority": dict(AUTHORITY),
        "contract": retained["contract"],
        "controls": retained["controls"],
        "environment": retained["environment"],
        "errors": (
            []
            if passed
            else [
                {
                    "code": error.code,
                    "message": error.message,
                    "step": error.step,
                }
            ]
        ),
        "exclusivity": retained["exclusivity"],
        "external_tcb": retained["external_tcb"],
        "g1l_evidence": retained["g1l_evidence"],
        "g1s_evidence": retained["g1s_evidence"],
        "host": retained["host"],
        "network": retained["network"],
        "outcome": {
            "compiler_observation_recorded": passed,
            "next_gate": NEXT_GATE,
            "reason_codes": [] if passed else [error.code],
            "status": PASS_STATUS if passed else FAIL_STATUS,
        },
        "processes": retained["processes"],
        "schema": RECEIPT_SCHEMA,
        "source": retained["source"],
        "verification": {
            "attempt_claim_retained": True,
            "independent_verification_performed_in_receipt": False,
            "independent_verification_required": True,
            "receipt_path": str(run_root / RECEIPT_NAME),
            "receipt_sidecar_path": str(run_root / SIDECAR_NAME),
            "rerun_forbidden": True,
            "terminal_receipt_retained": True,
        },
        "version": 1,
        "worker_evidence": retained["worker_evidence"],
    }


def _persist_receipt(run_root: Path, receipt: dict[str, object]) -> D0Result:
    receipt_path = run_root / RECEIPT_NAME
    sidecar_path = run_root / SIDECAR_NAME
    payload = _canonical(receipt) + b"\n"
    digest = _sha(payload)
    _write_exclusive(receipt_path, payload)
    _write_exclusive(sidecar_path, f"{digest}  {RECEIPT_NAME}\n".encode("ascii"))
    passed = receipt["outcome"]["compiler_observation_recorded"] is True
    return D0Result(
        run_root=run_root,
        receipt_path=receipt_path,
        receipt_sha256=digest,
        status=receipt["outcome"]["status"],
        exit_status=0 if passed else 1,
    )


def _signal_handler(signum: int, _frame: object) -> None:
    raise _CollectorSignal(signum)


def run_d0_compiler_observation(
    *,
    run_name: str,
    source_tag: str,
    _evidence_root: Path = DEFAULT_EVIDENCE_ROOT,
    _hooks: _Hooks | None = None,
) -> D0Result:
    """Execute the fixed one-shot D0 sequence and retain a terminal receipt."""

    if _hooks is None:
        if os.name != "posix" or not sys.platform.startswith("linux"):
            raise D0CollectorError(
                "host-platform-mismatch", "preflight", "D0 is Linux-only"
            )
        hooks = _default_hooks()
    else:
        hooks = _hooks
    if not hooks.platform_ok():
        raise D0CollectorError(
            "host-platform-mismatch", "preflight", "D0 is Linux-only"
        )
    started_utc = _utc_now()
    run_root, claim = hooks.create_attempt(_evidence_root, run_name)
    facts: dict[str, object] = {}
    terminal_error: D0CollectorError | None = None
    held_lock: _HeldLock | None = None
    monitor: object | None = None
    frozen: dict[str, object] | None = None
    controls_state: dict | None = None
    external_pre: list[dict[str, object]] | None = None
    g1l_external_digest: str | None = None
    previous_handlers: dict[int, object] = {}
    if (
        __import__("threading").current_thread()
        is __import__("threading").main_thread()
    ):
        for signum in (int(signal.SIGINT), int(signal.SIGTERM)):
            previous_handlers[signum] = signal.getsignal(signum)
            signal.signal(signum, _signal_handler)
    try:
        frozen, contract_record, controls_state = hooks.load_contract()
        facts["contract"] = contract_record
        facts["controls"] = controls_state["records"]
        held_lock = hooks.acquire_lock(SHARED_LOCK_PATH)
        pre_census = hooks.census()
        unexpected_pre = hooks.unexpected(pre_census)
        facts["exclusivity"] = {
            "cleanup_verified": False,
            "lock": held_lock.record,
            "monitor": None,
            "post_census": [],
            "pre_census": pre_census,
            "unexpected_post": [],
            "unexpected_pre": unexpected_pre,
        }
        if unexpected_pre:
            raise D0CollectorError(
                "concurrent-process-detected",
                "exclusivity",
                "unexpected same-UID process exists before D0",
            )
        monitor = hooks.monitor_factory()
        monitor.start()
        endpoint_keys, endpoint_aliases = hooks.forbidden_environment()
        facts["network"] = {
            "endpoint_aliases_present": endpoint_aliases,
            "endpoint_keys_present": endpoint_keys,
            "post": None,
            "pre": hooks.network_state(),
        }
        if endpoint_keys or endpoint_aliases:
            raise D0CollectorError(
                "endpoint-environment-present",
                "environment",
                "endpoint or container alias environment is present",
            )
        facts["source"] = hooks.source(source_tag, frozen)
        facts["contract"] = contract_record
        facts["controls"] = controls_state["records"]
        environment = _literal_environment(run_root)
        environment_sha = _sha(_canonical(environment))
        facts["environment"] = {
            "literal": environment,
            "sha256": environment_sha,
        }
        facts["g1s_evidence"] = _g1s_evidence()
        facts["g1l_evidence"], g1l_external_digest = hooks.g1l()
        facts["host"] = hooks.host()
        external_pre = hooks.external_tcb()
        worker_workspace = run_root / WORKER_WORKSPACE_NAME
        worker_workspace.mkdir(mode=0o700)
        os.chmod(worker_workspace, 0o700)
        expected_worker_root = worker_workspace / WORKER_RUN_NAME
        observation_path = run_root / OBSERVATION_NAME
        with _temporary_environment(environment):
            try:
                worker_result = hooks.worker(
                    workspace=worker_workspace,
                    run_name=WORKER_RUN_NAME,
                    cslc_path=FIXED_CSLC_PATH,
                    cslc_version_probe_path=FIXED_VERSION_PROBE_PATH,
                    cslc_version_probe_arguments=FIXED_VERSION_PROBE_ARGUMENTS,
                    timeout_seconds=WORKER_TIMEOUT_SECONDS,
                    max_stream_bytes=WORKER_MAX_STREAM_BYTES,
                    max_tree_entries=WORKER_MAX_TREE_ENTRIES,
                    max_tree_bytes=WORKER_MAX_TREE_BYTES,
                )
            except BaseException as error:
                raise _error_from_exception(error) from error
            capture = _capture_worker_receipt(
                worker_result,
                expected_worker_root,
                environment_sha,
                controls_state["records"].get("worker"),
            )
            if capture.receipt["outcome"] == WORKER_FAILURE_OUTCOME:
                facts["worker_evidence"], facts["processes"] = _failed_worker_closure(
                    capture,
                    expected_worker_root,
                    hooks.inventory_worker_tree,
                )
                raise D0CollectorError(
                    "compiler-observation-failed",
                    "worker",
                    "development compiler returned a retained compile failure",
                )
            try:
                observer_result = hooks.observer(
                    expected_worker_root,
                    observation_path,
                    max_stream_bytes=WORKER_MAX_STREAM_BYTES,
                    max_fact_file_bytes=OBSERVER_MAX_FACT_FILE_BYTES,
                    max_tree_entries=WORKER_MAX_TREE_ENTRIES,
                    max_tree_bytes=WORKER_MAX_TREE_BYTES,
                )
            except BaseException as error:
                raise _error_from_exception(error) from error
        facts["worker_evidence"], facts["processes"] = _successful_worker_closure(
            capture,
            expected_worker_root,
            observation_path,
            observer_result[0],
            observer_result[1],
        )
    except BaseException as error:  # noqa: BLE001
        terminal_error = _error_from_exception(error)

    try:
        if external_pre is not None:
            try:
                external_post = hooks.external_tcb()
                unchanged = external_post == external_pre
                facts["external_tcb"] = {
                    "g1l_external_tcb_sha256": g1l_external_digest,
                    "post": external_post,
                    "post_sha256": _sha(_canonical(external_post)),
                    "pre": external_pre,
                    "pre_sha256": _sha(_canonical(external_pre)),
                    "unchanged": unchanged,
                }
                if not unchanged and terminal_error is None:
                    terminal_error = D0CollectorError(
                        "external-tcb-changed",
                        "postflight",
                        "external TCB changed during D0",
                    )
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _error_from_exception(error)
        if frozen is not None and controls_state is not None:
            try:
                controls_post = hooks.controls_post(frozen)
                if (
                    controls_post != controls_state["records"]
                    and terminal_error is None
                ):
                    facts["controls"] = None
                    terminal_error = D0CollectorError(
                        "control-tcb-changed",
                        "postflight",
                        "source controls changed during D0",
                    )
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _error_from_exception(error)
        if facts.get("network") is not None:
            try:
                facts["network"]["post"] = hooks.network_state()
            except BaseException as error:  # noqa: BLE001
                facts["network"] = None
                if terminal_error is None:
                    terminal_error = _error_from_exception(error)
        if held_lock is not None and facts.get("exclusivity") is not None:
            try:
                post_census = hooks.census()
                unexpected_post = hooks.unexpected(post_census)
                descendants = hooks.descendants(post_census) - {os.getpid()}
                by_pid = {int(row["pid"]): row for row in post_census}
                residue = {
                    (int(row["pid"]), int(row["start_ticks"])): row
                    for row in unexpected_post
                }
                for pid in descendants:
                    row = by_pid.get(pid)
                    if row is not None:
                        residue[(pid, int(row["start_ticks"]))] = row
                unexpected_post = sorted(
                    residue.values(),
                    key=lambda row: (int(row["pid"]), int(row["start_ticks"])),
                )
                facts["exclusivity"]["post_census"] = post_census
                facts["exclusivity"]["unexpected_post"] = unexpected_post
                if unexpected_post and terminal_error is None:
                    terminal_error = D0CollectorError(
                        "cleanup-process-residue",
                        "cleanup",
                        "unexpected same-UID process remains after D0",
                    )
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _error_from_exception(error)
        if monitor is not None and facts.get("exclusivity") is not None:
            try:
                monitor_record = _normalize_monitor(monitor.stop())
                facts["exclusivity"]["monitor"] = monitor_record
                if not _monitor_ok(monitor_record) and terminal_error is None:
                    terminal_error = D0CollectorError(
                        "continuous-exclusivity-failed",
                        "exclusivity",
                        "50 ms same-UID monitor did not remain clean",
                    )
            except BaseException as error:  # noqa: BLE001
                if terminal_error is None:
                    terminal_error = _error_from_exception(error)
        if facts.get("exclusivity") is not None:
            facts["exclusivity"]["cleanup_verified"] = (
                facts["exclusivity"]["unexpected_pre"] == []
                and facts["exclusivity"]["unexpected_post"] == []
                and _monitor_ok(facts["exclusivity"]["monitor"])
            )
            if facts["exclusivity"]["cleanup_verified"] is not True:
                facts["exclusivity"] = None
        if (
            facts.get("external_tcb") is not None
            and facts["external_tcb"]["unchanged"] is not True
        ):
            facts["external_tcb"] = None
        receipt = _terminal_receipt(
            run_name=run_name,
            run_root=run_root,
            claim=claim,
            started_utc=started_utc,
            facts=facts,
            error=terminal_error,
        )
        try:
            hooks.validate_receipt(receipt)
        except Exception as error:  # noqa: BLE001
            terminal_error = D0CollectorError(
                "receipt-self-validation-failed",
                "receipt",
                f"receipt contract rejected: {type(error).__name__}",
            )
            receipt = _terminal_receipt(
                run_name=run_name,
                run_root=run_root,
                claim=claim,
                started_utc=started_utc,
                facts={},
                error=terminal_error,
            )
            hooks.validate_receipt(receipt)
        return _persist_receipt(run_root, receipt)
    finally:
        if held_lock is not None:
            held_lock.release()
        for signum, previous in previous_handlers.items():
            signal.signal(signum, previous)


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the fixed one-shot Experiment016 D0 observation."
    )
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--source-tag", required=True)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments = _parse_args(argv)
    try:
        result = run_d0_compiler_observation(
            run_name=arguments.run_name,
            source_tag=arguments.source_tag,
        )
    except D0CollectorError as error:
        print(
            f"D0 preflight rejected: {error.code}: {error.message}",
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
