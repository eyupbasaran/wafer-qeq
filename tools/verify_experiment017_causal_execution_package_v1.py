#!/usr/bin/env python3
"""Mint or verify the outcome-free Experiment 017 causal execution package.

The retained receipt is intentionally *not* a member of its own source
binding.  It binds the frozen causal protocol and receipts, the causal
runner's canonical dry plan and 65-file execution closure, the deterministic
runtime environment, and fourteen explicit phase-3 campaign, aggregate,
replay, shard, optimality-certifier, external-anchor, and package-verifier files.

``--emit-candidate`` is the only minting path.  It refuses an existing
receipt and any causal outcome shard in its bounded repository scan.  Normal
``--receipt`` verification authenticates that retained mint-time census and
requires the separately retained external GitHub anchor, but does not require
the live repository to remain outcome-free.  The same seal can therefore gate
append-only resume and audit after execution begins.

This module never imports the causal runner, an optimizer, a solver, or an
outcome module.  Its bounded child-process helper is used only for the runner's
exact ``plan`` command and the fixed external-anchor verifier.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
from typing import Any, Final
from urllib.parse import urlsplit


ROOT: Final = Path(__file__).resolve().parents[1]
VERSION: Final = 1
MAX_JSON_BYTES: Final = 64 * 1024 * 1024
MAX_EXTERNAL_VERIFICATION_BYTES: Final = 1024 * 1024
MAX_SUBPROCESS_STDERR_BYTES: Final = 64 * 1024
PLAN_TIMEOUT_SECONDS: Final = 600
EXTERNAL_ANCHOR_TIMEOUT_SECONDS: Final = 600

RECEIPT_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-seal"
)
VERIFICATION_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-verification"
)
SOURCE_BINDING_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-source-binding"
)
MINT_CENSUS_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-mint-outcome-census"
)
RECORD_SHA256_SCOPE: Final = "sha256-of-canonical-ascii-json-of-record-field-v1"
EXTERNAL_ANCHOR_VERIFICATION_SCHEMA: Final = (
    "waferqeq.experiment017-causal-external-github-anchor-verification"
)
EXTERNAL_ANCHOR_RELATIVE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_external_anchor_v1.json"
)
EXTERNAL_ANCHOR_TAG_PREFIX: Final = (
    "refs/tags/waferqeq-experiment017-causal-package-v1-"
)
EXTERNAL_ANCHOR_VERIFICATION_CHECKS: Final = {
    "anchor_and_package_end_reread_match": True,
    "canonical_anchor_authenticated": True,
    "github_ref_resolved_twice": True,
    "head_and_tracked_worktree_match": True,
    "package_blob_matches_live_receipt": True,
    "package_receipt_hashes_match": True,
}
PROTOCOL_SCHEMA: Final = "waferqeq.experiment017-primary-sham-causal-followup-protocol"
PROTOCOL_RECEIPT_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-followup-verification"
)
MASKED_PREFLIGHT_SCHEMA: Final = (
    "waferqeq.experiment017-masked-execution-outcome-blind-preflight"
)
CAUSAL_SHARD_SCHEMA: Final = (
    "waferqeq.experiment017-primary-sham-causal-followup-outcome-shard"
)

PROTOCOL_FILE_SHA256: Final = (
    "709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203"
)
PROTOCOL_SHA256: Final = (
    "53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e"
)
PROTOCOL_RECEIPT_FILE_SHA256: Final = (
    "f511cedccd7fd45a62c2b6f76d65dc8f52e66d4304b2199e1bd428508d883d9b"
)
PROTOCOL_RECEIPT_RECORD_SHA256: Final = (
    "d09f21966ec96d1f37514bd465ccf6aec960b3a3931f7b76762870173b3647da"
)
MASKED_PREFLIGHT_FILE_SHA256: Final = (
    "b39552474c1b0e72776b3f8265addb37522235a8e305d71b2e56a165f860b211"
)
MASKED_PREFLIGHT_RECORD_SHA256: Final = (
    "ce56f4659e47a11eb82e363d2687f58ed1956e656dffced5aa227c8bcad77e11"
)
RUNNER_DRY_PLAN_SHA256: Final = (
    "c273ea5a71263b8fb6469dfa2588ee6491356751c625b0f325936eaf6be88182"
)
RUNNER_EXECUTION_SOURCE_CLOSURE_SHA256: Final = (
    "77565c58f541f9c3d0b21bc84bbaaee4aabd1736bad536d674fb70dd7d108496"
)
RUNNER_EXECUTION_SOURCE_FILE_COUNT: Final = 65

REQUIRED_PROCESS_ENVIRONMENT: Final = {
    "BLIS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "PYTHONHASHSEED": "0",
    "VECLIB_MAXIMUM_THREADS": "1",
}
DETERMINISTIC_SOLVER_OPTIONS: Final = {
    "parallel": "off",
    "random_seed": 0,
    "threads": 1,
}

DESIGN_S: Final = "S-restricted-fixed-state-mechanism"
DESIGN_M: Final = "M-masked-main-vs-sham-production-causality"
DESIGN_L: Final = "L-legacy-only-candidate-augmentation-control"
DESIGN_L_NEW_SHAM: Final = "L-matched-new-sham-enabled-counterpart"
EXPECTED_DESIGNS: Final = (
    {
        "cell_count": 1120,
        "design_id": DESIGN_S,
        "execution_status": "implemented",
        "plan_sha256": (
            "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
        ),
        "protocol_design_key": "restricted_four_state_sham",
        "verified_plan_cell_count": 1120,
    },
    {
        "cell_count": 1120,
        "design_id": DESIGN_M,
        "execution_status": (
            "implemented-source-bound-outcome-blind-preflight-required"
        ),
        "plan_sha256": (
            "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
        ),
        "protocol_design_key": "masked_main_vs_sham_optimizer_intervention",
        "verified_plan_cell_count": 1120,
    },
    {
        "cell_count": 560,
        "design_id": DESIGN_L,
        "execution_status": "implemented",
        "plan_sha256": (
            "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"
        ),
        "protocol_design_key": "legacy_main_optimizer_comparator",
        "verified_plan_cell_count": 560,
    },
    {
        "cell_count": 560,
        "design_id": DESIGN_L_NEW_SHAM,
        "execution_status": "implemented-new-execution-only",
        "plan_sha256": (
            "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
        ),
        "protocol_design_key": "legacy_main_optimizer_comparator",
        "verified_plan_cell_count": 560,
    },
)

PHASE3_COMPONENTS: Final = (
    (
        "campaign-driver",
        "tools/run_experiment017_primary_sham_causal_campaign.py",
    ),
    (
        "campaign-driver-tests",
        "tests/test_experiment017_primary_sham_causal_campaign.py",
    ),
    (
        "aggregate-tool",
        "tools/aggregate_experiment017_primary_sham_causal_followups.py",
    ),
    (
        "aggregate-tool-tests",
        "tests/test_experiment017_primary_sham_causal_aggregate.py",
    ),
    (
        "replay-verifier",
        "tools/verify_experiment017_primary_sham_causal_replays.py",
    ),
    (
        "replay-verifier-tests",
        "tests/test_experiment017_primary_sham_causal_replay.py",
    ),
    (
        "causal-shard-verifier",
        "tools/verify_experiment017_primary_sham_causal_shards_v1.py",
    ),
    (
        "causal-shard-verifier-tests",
        "tests/test_experiment017_primary_sham_causal_shards_v1.py",
    ),
    (
        "restricted-fixed-state-optimality-certifier",
        "tools/certify_experiment017_restricted_fixed_state_optimality_v1.py",
    ),
    (
        "restricted-fixed-state-optimality-certifier-tests",
        "tests/test_experiment017_restricted_fixed_state_optimality_v1.py",
    ),
    (
        "external-anchor-verifier",
        "tools/verify_experiment017_causal_external_anchor_v1.py",
    ),
    (
        "external-anchor-verifier-tests",
        "tests/test_experiment017_causal_external_anchor_v1.py",
    ),
    (
        "execution-package-verifier",
        "tools/verify_experiment017_causal_execution_package_v1.py",
    ),
    (
        "execution-package-verifier-tests",
        "tests/test_experiment017_causal_execution_package_v1.py",
    ),
)

CAUSAL_OUTCOME_BASENAME_PATTERN: Final = re.compile(
    r"(?:s-restricted-fixed-state|m-masked-main-vs-sham|"
    r"l-legacy-only|l-matched-new-sham)-outcome-[0-9]+\.json"
)
CAUSAL_SHARD_SCHEMA_MARKER: Final = f'"schema":"{CAUSAL_SHARD_SCHEMA}"'.encode("ascii")


class CausalExecutionPackageError(ValueError):
    """Raised when the package cannot be sealed or verified exactly."""


@dataclass(frozen=True, slots=True)
class ExecutionPackageLayout:
    """All explicit paths and pinned identities used by one package."""

    root: Path
    receipt_relative_path: str
    protocol_relative_path: str
    protocol_file_sha256: str
    protocol_sha256: str
    protocol_receipt_relative_path: str
    protocol_receipt_file_sha256: str
    protocol_receipt_record_sha256: str
    masked_preflight_relative_path: str
    masked_preflight_file_sha256: str
    masked_preflight_record_sha256: str
    runner_relative_path: str
    runner_dry_plan_sha256: str
    runner_execution_source_closure_sha256: str
    runner_execution_source_file_count: int
    phase3_components: tuple[tuple[str, str], ...]

    @property
    def receipt_path(self) -> Path:
        return self.root / Path(self.receipt_relative_path)

    @property
    def runner_path(self) -> Path:
        return self.root / Path(self.runner_relative_path)


def production_layout() -> ExecutionPackageLayout:
    return ExecutionPackageLayout(
        root=ROOT,
        receipt_relative_path=(
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_execution_package_v1.json"
        ),
        protocol_relative_path=(
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_followup_protocol_v1.json"
        ),
        protocol_file_sha256=PROTOCOL_FILE_SHA256,
        protocol_sha256=PROTOCOL_SHA256,
        protocol_receipt_relative_path=(
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_followup_protocol_verification_v1.json"
        ),
        protocol_receipt_file_sha256=PROTOCOL_RECEIPT_FILE_SHA256,
        protocol_receipt_record_sha256=PROTOCOL_RECEIPT_RECORD_SHA256,
        masked_preflight_relative_path=(
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_masked_execution_preflight_v1.json"
        ),
        masked_preflight_file_sha256=MASKED_PREFLIGHT_FILE_SHA256,
        masked_preflight_record_sha256=MASKED_PREFLIGHT_RECORD_SHA256,
        runner_relative_path=(
            "tools/run_experiment017_primary_sham_causal_followups.py"
        ),
        runner_dry_plan_sha256=RUNNER_DRY_PLAN_SHA256,
        runner_execution_source_closure_sha256=(RUNNER_EXECUTION_SOURCE_CLOSURE_SHA256),
        runner_execution_source_file_count=RUNNER_EXECUTION_SOURCE_FILE_COUNT,
        phase3_components=PHASE3_COMPONENTS,
    )


def _uses_production_root(layout: ExecutionPackageLayout) -> bool:
    return layout.root.resolve(strict=True) == ROOT.resolve(strict=True)


def canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as error:
        raise CausalExecutionPackageError(
            "record is not canonical ASCII JSON encodable"
        ) from error


def sha256_bytes(data: bytes) -> str:
    if type(data) is not bytes:
        raise TypeError("data must be exactly bytes")
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _reject_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise CausalExecutionPackageError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _parse_canonical_bytes(
    raw: bytes,
    *,
    trailing_lf: bool,
    context: str,
) -> dict[str, Any]:
    if type(raw) is not bytes or not raw:
        raise CausalExecutionPackageError(f"{context} is empty or not bytes")
    body = raw[:-1] if trailing_lf and raw.endswith(b"\n") else raw
    if trailing_lf and (not raw.endswith(b"\n") or body.endswith(b"\r")):
        raise CausalExecutionPackageError(f"{context} must end in exactly one LF")
    if not trailing_lf and raw.endswith((b"\n", b"\r")):
        raise CausalExecutionPackageError(f"{context} has a trailing newline")
    try:
        decoded = json.loads(
            body.decode("ascii"),
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=lambda value: (_ for _ in ()).throw(
                CausalExecutionPackageError(
                    f"{context} contains nonfinite JSON token {value}"
                )
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CausalExecutionPackageError(
            f"{context} is not strict ASCII JSON"
        ) from error
    if type(decoded) is not dict:
        raise CausalExecutionPackageError(f"{context} must be a JSON object")
    if canonical_json_bytes(decoded) != body:
        raise CausalExecutionPackageError(
            f"{context} is not exact canonical ASCII JSON"
        )
    return decoded


def _safe_relative(relative: str, *, context: str) -> PurePosixPath:
    if type(relative) is not str:
        raise TypeError(f"{context} path must be exactly str")
    parsed = PurePosixPath(relative)
    if (
        parsed.is_absolute()
        or not parsed.parts
        or any(part in {"", ".", ".."} for part in parsed.parts)
        or "\\" in relative
        or parsed.as_posix() != relative
    ):
        raise CausalExecutionPackageError(
            f"{context} path is not a canonical contained POSIX path"
        )
    return parsed


def _contained_path(
    root: Path,
    relative: str,
    *,
    context: str,
    must_exist: bool = True,
) -> Path:
    parsed = _safe_relative(relative, context=context)
    root_resolved = root.resolve(strict=True)
    candidate = root_resolved.joinpath(*parsed.parts)
    if must_exist:
        if candidate.is_symlink() or not candidate.is_file():
            raise CausalExecutionPackageError(
                f"{context} is missing, nonregular, or a symlink: {relative}"
            )
        resolved = candidate.resolve(strict=True)
    else:
        resolved = candidate.resolve(strict=False)
    try:
        resolved.relative_to(root_resolved)
    except ValueError as error:
        raise CausalExecutionPackageError(
            f"{context} escapes the package root: {relative}"
        ) from error
    return resolved


def _read_relative(
    layout: ExecutionPackageLayout,
    relative: str,
    *,
    context: str,
) -> bytes:
    path = _contained_path(layout.root, relative, context=context)
    before = path.stat()
    if before.st_size <= 0 or before.st_size > MAX_JSON_BYTES:
        raise CausalExecutionPackageError(
            f"{context} byte size is outside the bounded range"
        )
    raw = path.read_bytes()
    after = path.stat()
    if (
        len(raw) != before.st_size
        or before.st_size != after.st_size
        or before.st_mtime_ns != after.st_mtime_ns
    ):
        raise CausalExecutionPackageError(f"{context} changed during read")
    return raw


def _require_exact_keys(
    value: object,
    expected: set[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict or set(value) != expected:
        raise CausalExecutionPackageError(f"{context} does not have the exact key set")
    return value


def _require_sha256(value: object, *, context: str) -> str:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise CausalExecutionPackageError(
            f"{context} must be a lowercase SHA-256 digest"
        )
    return value


def _require_sha1(value: object, *, context: str) -> str:
    if (
        type(value) is not str
        or len(value) != 40
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise CausalExecutionPackageError(
            f"{context} must be a lowercase 40-hex SHA-1 object id"
        )
    return value


def _canonical_github_repository_url(value: object) -> str:
    if type(value) is not str:
        raise CausalExecutionPackageError("GitHub repository URL must be exactly str")
    try:
        parsed = urlsplit(value)
        parsed_port = parsed.port
    except ValueError as error:
        raise CausalExecutionPackageError(
            "GitHub repository URL is malformed"
        ) from error
    parts = parsed.path.split("/")
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.netloc != "github.com"
        or parsed.username is not None
        or parsed.password is not None
        or parsed_port is not None
        or parsed.query
        or parsed.fragment
        or len(parts) != 3
        or parts[0] != ""
        or not parts[1]
        or not parts[2].endswith(".git")
    ):
        raise CausalExecutionPackageError(
            "external anchor did not report canonical credential-free GitHub HTTPS URL"
        )
    owner = parts[1]
    repository = parts[2][:-4]
    component_pattern = re.compile(r"[A-Za-z0-9_.-]+")
    if (
        component_pattern.fullmatch(owner) is None
        or component_pattern.fullmatch(repository) is None
        or owner in {".", ".."}
        or repository in {".", ".."}
        or value != f"https://github.com/{owner}/{repository}.git"
    ):
        raise CausalExecutionPackageError(
            "external anchor GitHub repository URL is not exact canonical form"
        )
    return value


def _receipt_binding(
    layout: ExecutionPackageLayout,
    *,
    relative_path: str,
    expected_file_sha256: str,
    expected_record_sha256: str,
    expected_schema: str,
    expected_status: str,
    context: str,
) -> tuple[dict[str, object], dict[str, Any]]:
    raw = _read_relative(layout, relative_path, context=context)
    envelope = _parse_canonical_bytes(
        raw,
        trailing_lf=True,
        context=context,
    )
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context=f"{context} envelope",
    )
    record = envelope["record"]
    if type(record) is not dict:
        raise CausalExecutionPackageError(f"{context} record is not an object")
    if (
        sha256_bytes(raw) != expected_file_sha256
        or envelope["record_sha256"] != expected_record_sha256
        or envelope["record_sha256"] != sha256_record(record)
        or envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record.get("schema") != expected_schema
        or record.get("version") != VERSION
        or record.get("status") != expected_status
    ):
        raise CausalExecutionPackageError(
            f"{context} identity or canonical record hash changed"
        )
    return (
        {
            "file_byte_count": len(raw),
            "file_sha256": expected_file_sha256,
            "path": relative_path,
            "record_sha256": expected_record_sha256,
            "schema": expected_schema,
            "status": expected_status,
            "version": VERSION,
        },
        record,
    )


def _protocol_binding(layout: ExecutionPackageLayout) -> dict[str, object]:
    raw = _read_relative(
        layout,
        layout.protocol_relative_path,
        context="causal protocol",
    )
    envelope = _parse_canonical_bytes(
        raw,
        trailing_lf=True,
        context="causal protocol",
    )
    _require_exact_keys(
        envelope,
        {"protocol", "protocol_sha256", "protocol_sha256_scope"},
        context="causal protocol envelope",
    )
    protocol = envelope["protocol"]
    if type(protocol) is not dict:
        raise CausalExecutionPackageError("causal protocol body is not an object")
    if (
        sha256_bytes(raw) != layout.protocol_file_sha256
        or envelope["protocol_sha256"] != layout.protocol_sha256
        or envelope["protocol_sha256"] != sha256_record(protocol)
        or envelope["protocol_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-protocol-field-v1"
        or protocol.get("schema") != PROTOCOL_SCHEMA
        or protocol.get("version") != VERSION
    ):
        raise CausalExecutionPackageError(
            "frozen causal protocol identity or hash changed"
        )
    return {
        "file_byte_count": len(raw),
        "file_sha256": layout.protocol_file_sha256,
        "path": layout.protocol_relative_path,
        "protocol_sha256": layout.protocol_sha256,
        "schema": protocol["schema"],
        "status": protocol.get("status"),
        "version": VERSION,
    }


def _validate_masked_preflight_record(record: Mapping[str, Any]) -> dict[str, object]:
    census = record.get("execution_census")
    source_binding = record.get("source_binding")
    if (
        type(census) is not dict
        or not census
        or set(census.values()) != {0}
        or type(source_binding) is not dict
        or source_binding.get("file_count") != 64
        or type(source_binding.get("source_binding_sha256")) is not str
        or record.get("masked_plan_sha256") != EXPECTED_DESIGNS[1]["plan_sha256"]
    ):
        raise CausalExecutionPackageError(
            "Protocol-M receipt lost its zero-execution or source binding"
        )
    return {
        "execution_census": dict(census),
        "source_binding_file_count": source_binding["file_count"],
        "source_binding_sha256": _require_sha256(
            source_binding["source_binding_sha256"],
            context="Protocol-M source binding SHA-256",
        ),
    }


def _require_process_environment() -> None:
    observed = {name: os.environ.get(name) for name in REQUIRED_PROCESS_ENVIRONMENT}
    if observed != REQUIRED_PROCESS_ENVIRONMENT:
        mismatches = [
            name
            for name, expected in REQUIRED_PROCESS_ENVIRONMENT.items()
            if observed[name] != expected
        ]
        raise CausalExecutionPackageError(
            "deterministic process environment is not pinned: " + ", ".join(mismatches)
        )


def _run_bounded_subprocess(
    command: tuple[str, ...],
    *,
    cwd: Path,
    environment: Mapping[str, str],
    timeout_seconds: int,
    stdout_limit: int,
    context: str,
) -> bytes:
    if (
        type(command) is not tuple
        or not command
        or not all(type(item) is str and item for item in command)
        or type(timeout_seconds) is not int
        or timeout_seconds <= 0
        or type(stdout_limit) is not int
        or stdout_limit <= 0
    ):
        raise TypeError("bounded subprocess arguments are invalid")
    with (
        tempfile.TemporaryFile() as stdout_file,
        tempfile.TemporaryFile() as stderr_file,
    ):
        completed = subprocess.run(
            command,
            cwd=cwd,
            env=dict(environment),
            check=False,
            stdout=stdout_file,
            stderr=stderr_file,
            timeout=timeout_seconds,
        )
        stdout_size = os.fstat(stdout_file.fileno()).st_size
        stderr_size = os.fstat(stderr_file.fileno()).st_size
        if (
            stdout_size <= 0
            or stdout_size > stdout_limit
            or stderr_size > MAX_SUBPROCESS_STDERR_BYTES
        ):
            raise CausalExecutionPackageError(
                f"{context} output is empty or exceeds custody caps"
            )
        stdout_file.seek(0)
        stderr_file.seek(0)
        stdout = stdout_file.read(stdout_limit + 1)
        stderr = stderr_file.read(MAX_SUBPROCESS_STDERR_BYTES + 1)
    if completed.returncode != 0 or stderr:
        detail = stderr.decode("utf-8", errors="replace").strip()
        raise CausalExecutionPackageError(f"{context} failed or wrote stderr: {detail}")
    return stdout


def _phase3_component_relative(
    layout: ExecutionPackageLayout,
    *,
    role: str,
) -> str:
    matches = [
        path
        for retained_role, path in layout.phase3_components
        if retained_role == role
    ]
    if len(matches) != 1:
        raise CausalExecutionPackageError(
            f"phase-3 source role must occur exactly once: {role}"
        )
    return matches[0]


def _run_dry_plan_once(layout: ExecutionPackageLayout) -> bytes:
    _require_process_environment()
    runner = _contained_path(
        layout.root,
        layout.runner_relative_path,
        context="causal runner",
    )
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    return _run_bounded_subprocess(
        (sys.executable, "-I", str(runner), "plan"),
        cwd=layout.root,
        environment=environment,
        timeout_seconds=PLAN_TIMEOUT_SECONDS,
        stdout_limit=MAX_JSON_BYTES,
        context="outcome-free causal runner plan",
    )


def _run_external_anchor_once(layout: ExecutionPackageLayout) -> dict[str, Any]:
    verifier_relative = _phase3_component_relative(
        layout,
        role="external-anchor-verifier",
    )
    verifier = _contained_path(
        layout.root,
        verifier_relative,
        context="external anchor verifier",
    )
    anchor = _contained_path(
        layout.root,
        EXTERNAL_ANCHOR_RELATIVE_PATH,
        context="external anchor receipt",
    )
    environment = os.environ.copy()
    environment["PYTHONDONTWRITEBYTECODE"] = "1"
    raw = _run_bounded_subprocess(
        (sys.executable, "-I", str(verifier), "--anchor", str(anchor)),
        cwd=layout.root,
        environment=environment,
        timeout_seconds=EXTERNAL_ANCHOR_TIMEOUT_SECONDS,
        stdout_limit=MAX_EXTERNAL_VERIFICATION_BYTES,
        context="external GitHub anchor verifier",
    )
    return _parse_canonical_bytes(
        raw,
        trailing_lf=True,
        context="external GitHub anchor verification",
    )


def _validate_runtime_environment(value: object) -> dict[str, Any]:
    environment = _require_exact_keys(
        value,
        {
            "deterministic_process_environment",
            "deterministic_solver_options",
            "environment_sha256",
            "highs_version",
            "numpy_version",
            "platform_architecture",
            "platform_machine",
            "platform_release",
            "platform_system",
            "python_byteorder",
            "python_cache_tag",
            "python_compiler",
            "python_implementation",
            "python_version",
            "schema",
            "scipy_solver_api",
            "scipy_version",
            "version",
        },
        context="deterministic runtime environment",
    )
    body = dict(environment)
    retained_digest = body.pop("environment_sha256")
    if (
        environment["schema"] != "waferqeq.deterministic-runtime-environment"
        or environment["version"] != 2
        or environment["deterministic_process_environment"]
        != REQUIRED_PROCESS_ENVIRONMENT
        or environment["deterministic_solver_options"] != DETERMINISTIC_SOLVER_OPTIONS
        or retained_digest != sha256_record(body)
    ):
        raise CausalExecutionPackageError(
            "deterministic runtime environment identity changed"
        )
    return environment


def _validate_runner_closure(
    layout: ExecutionPackageLayout,
    value: object,
) -> dict[str, Any]:
    closure = _require_exact_keys(
        value,
        {
            "closure_sha256",
            "closure_sha256_scope",
            "file_count",
            "files",
            "runtime_environment",
        },
        context="runner execution source closure",
    )
    files = closure["files"]
    if (
        type(files) is not list
        or closure["file_count"] != len(files)
        or closure["file_count"] != layout.runner_execution_source_file_count
    ):
        raise CausalExecutionPackageError(
            "runner execution source closure denominator changed"
        )
    retained_paths: list[str] = []
    for index, item in enumerate(files):
        source = _require_exact_keys(
            item,
            {"byte_count", "path", "sha256"},
            context=f"runner execution source {index}",
        )
        relative = source["path"]
        _safe_relative(relative, context=f"runner execution source {index}")
        raw = _read_relative(
            layout,
            relative,
            context=f"runner execution source {index}",
        )
        if (
            type(source["byte_count"]) is not int
            or source["byte_count"] != len(raw)
            or source["sha256"] != sha256_bytes(raw)
        ):
            raise CausalExecutionPackageError(
                f"runner execution source drifted: {relative}"
            )
        retained_paths.append(relative)
    if retained_paths != sorted(retained_paths) or len(set(retained_paths)) != len(
        retained_paths
    ):
        raise CausalExecutionPackageError(
            "runner execution source paths are not sorted and unique"
        )
    environment = _validate_runtime_environment(closure["runtime_environment"])
    if (
        closure["closure_sha256"] != layout.runner_execution_source_closure_sha256
        or closure["closure_sha256"]
        != sha256_record(
            {
                "files": files,
                "runtime_environment": environment,
            }
        )
        or closure["closure_sha256_scope"]
        != (
            "sha256-of-canonical-causal-execution-source-files-and-"
            "runtime-environment-v1"
        )
    ):
        raise CausalExecutionPackageError(
            "runner execution source closure digest changed"
        )
    return closure


def _dry_plan_binding(
    layout: ExecutionPackageLayout,
    plan_provider: Callable[[], bytes],
) -> tuple[dict[str, object], dict[str, Any]]:
    first = plan_provider()
    second = plan_provider()
    if type(first) is not bytes or type(second) is not bytes or first != second:
        raise CausalExecutionPackageError(
            "causal runner dry-plan stdout is not byte-stable across two calls"
        )
    plan = _parse_canonical_bytes(
        first,
        trailing_lf=False,
        context="causal runner dry plan",
    )
    _require_exact_keys(
        plan,
        {
            "claim_boundary",
            "execution_modes",
            "execution_source_closure",
            "masked_execution_readiness",
            "pair_custody",
            "protocol_file_sha256",
            "protocol_sha256",
            "status",
        },
        context="causal runner dry plan",
    )
    modes = plan["execution_modes"]
    if type(modes) is not list or modes != list(EXPECTED_DESIGNS):
        raise CausalExecutionPackageError(
            "causal runner design identifiers, order, counts, or plans changed"
        )
    closure = _validate_runner_closure(
        layout,
        plan["execution_source_closure"],
    )
    readiness = _require_exact_keys(
        plan["masked_execution_readiness"],
        {
            "execution_census",
            "gate_identity_sha256",
            "outcomes_observed",
            "receipt_file_sha256",
            "record_sha256",
            "source_binding_sha256",
            "status",
            "validated_spec_template_count",
        },
        context="runner Protocol-M readiness",
    )
    if (
        sha256_bytes(first) != layout.runner_dry_plan_sha256
        or plan["status"] != "causal-followup-dry-plan-verified"
        or plan["protocol_file_sha256"] != layout.protocol_file_sha256
        or plan["protocol_sha256"] != layout.protocol_sha256
        or readiness["receipt_file_sha256"] != layout.masked_preflight_file_sha256
        or readiness["record_sha256"] != layout.masked_preflight_record_sha256
        or readiness["outcomes_observed"] is not False
        or type(readiness["execution_census"]) is not dict
        or not readiness["execution_census"]
        or set(readiness["execution_census"].values()) != {0}
        or readiness["validated_spec_template_count"] != 1120
    ):
        raise CausalExecutionPackageError(
            "causal dry plan lost a frozen identity or outcome-free boundary"
        )
    return (
        {
            "byte_count": len(first),
            "byte_stable_replay_count": 2,
            "designs": list(EXPECTED_DESIGNS),
            "dry_plan_sha256": layout.runner_dry_plan_sha256,
            "execution_source_closure_file_count": closure["file_count"],
            "execution_source_closure_sha256": closure["closure_sha256"],
            "path": layout.runner_relative_path,
            "status": plan["status"],
        },
        plan,
    )


def _phase3_source_binding(layout: ExecutionPackageLayout) -> dict[str, object]:
    if (
        type(layout.phase3_components) is not tuple
        or len(layout.phase3_components) != 14
        or len({role for role, _path in layout.phase3_components}) != 14
        or len({path for _role, path in layout.phase3_components}) != 14
    ):
        raise CausalExecutionPackageError(
            "phase-3 source role/path denominator must be exactly fourteen"
        )
    files = []
    for role, relative in layout.phase3_components:
        if type(role) is not str or not role:
            raise CausalExecutionPackageError("phase-3 source role is invalid")
        raw = _read_relative(
            layout,
            relative,
            context=f"phase-3 source {role}",
        )
        files.append(
            {
                "byte_count": len(raw),
                "path": relative,
                "role": role,
                "sha256": sha256_bytes(raw),
            }
        )
    body = {
        "file_count": len(files),
        "files": files,
        "receipt_path_excluded": layout.receipt_relative_path,
        "runner_execution_source_closure_file_count": (
            layout.runner_execution_source_file_count
        ),
        "runner_execution_source_closure_sha256": (
            layout.runner_execution_source_closure_sha256
        ),
        "schema": SOURCE_BINDING_SCHEMA,
        "version": VERSION,
    }
    return {
        **body,
        "source_binding_sha256": sha256_record(body),
        "source_binding_sha256_scope": (
            "sha256-of-canonical-phase3-files-plus-runner-closure-v1"
        ),
    }


def _mint_time_census(layout: ExecutionPackageLayout) -> dict[str, object]:
    receipt = _contained_path(
        layout.root,
        layout.receipt_relative_path,
        context="execution package receipt",
        must_exist=False,
    )
    if receipt.exists() or receipt.is_symlink():
        raise CausalExecutionPackageError(
            "candidate mint refuses an existing execution package receipt"
        )
    root = layout.root.resolve(strict=True)
    matching_filename_paths: list[str] = []
    matching_schema_paths: list[str] = []
    scanned = 0
    for path in sorted(root.rglob("*.json")):
        relative_path = path.relative_to(root)
        if ".git" in relative_path.parts:
            continue
        relative = relative_path.as_posix()
        if relative == layout.receipt_relative_path:
            continue
        if path.is_symlink() or not path.is_file():
            raise CausalExecutionPackageError(
                f"mint census JSON is nonregular or a symlink: {relative}"
            )
        before = path.stat()
        if before.st_size > MAX_JSON_BYTES:
            raise CausalExecutionPackageError(
                f"mint census JSON exceeds byte cap: {relative}"
            )
        raw = path.read_bytes()
        after = path.stat()
        if (
            len(raw) != before.st_size
            or before.st_size != after.st_size
            or before.st_mtime_ns != after.st_mtime_ns
        ):
            raise CausalExecutionPackageError(
                f"mint census JSON changed during read: {relative}"
            )
        scanned += 1
        if CAUSAL_OUTCOME_BASENAME_PATTERN.fullmatch(path.name):
            matching_filename_paths.append(relative)
        if CAUSAL_SHARD_SCHEMA_MARKER in raw:
            matching_schema_paths.append(relative)
    if matching_filename_paths or matching_schema_paths:
        raise CausalExecutionPackageError(
            "causal outcome/shard material already exists in the mint scan scope"
        )
    body = {
        "causal_outcome_basename_pattern": (CAUSAL_OUTCOME_BASENAME_PATTERN.pattern),
        "causal_shard_schema": CAUSAL_SHARD_SCHEMA,
        "external_receipt_hash_anchor_required_before_first_outcome": True,
        "json_file_count_scanned": scanned,
        "matching_filename_count": 0,
        "matching_filename_paths": [],
        "matching_schema_count": 0,
        "matching_schema_paths": [],
        "outside_repository_scope_zero_outcomes_claimed": False,
        "receipt_path_excluded": layout.receipt_relative_path,
        "scan_excluded_directory_names": [".git"],
        "scan_root": ".",
        "schema": MINT_CENSUS_SCHEMA,
        "status": "zero-causal-outcome-shards-at-mint-time",
        "version": VERSION,
    }
    return {
        **body,
        "census_sha256": sha256_record(body),
        "census_sha256_scope": (
            "sha256-of-canonical-bounded-mint-census-without-digest-fields-v1"
        ),
    }


def _validate_retained_mint_census(
    layout: ExecutionPackageLayout,
    value: object,
) -> dict[str, Any]:
    census = _require_exact_keys(
        value,
        {
            "causal_outcome_basename_pattern",
            "causal_shard_schema",
            "census_sha256",
            "census_sha256_scope",
            "external_receipt_hash_anchor_required_before_first_outcome",
            "json_file_count_scanned",
            "matching_filename_count",
            "matching_filename_paths",
            "matching_schema_count",
            "matching_schema_paths",
            "outside_repository_scope_zero_outcomes_claimed",
            "receipt_path_excluded",
            "scan_excluded_directory_names",
            "scan_root",
            "schema",
            "status",
            "version",
        },
        context="retained mint-time census",
    )
    body = dict(census)
    digest = body.pop("census_sha256")
    scope = body.pop("census_sha256_scope")
    if (
        census["schema"] != MINT_CENSUS_SCHEMA
        or census["version"] != VERSION
        or census["status"] != "zero-causal-outcome-shards-at-mint-time"
        or census["scan_root"] != "."
        or census["scan_excluded_directory_names"] != [".git"]
        or census["receipt_path_excluded"] != layout.receipt_relative_path
        or census["causal_outcome_basename_pattern"]
        != CAUSAL_OUTCOME_BASENAME_PATTERN.pattern
        or census["causal_shard_schema"] != CAUSAL_SHARD_SCHEMA
        or census["matching_filename_count"] != 0
        or census["matching_filename_paths"] != []
        or census["matching_schema_count"] != 0
        or census["matching_schema_paths"] != []
        or census["external_receipt_hash_anchor_required_before_first_outcome"]
        is not True
        or census["outside_repository_scope_zero_outcomes_claimed"] is not False
        or type(census["json_file_count_scanned"]) is not int
        or census["json_file_count_scanned"] < 0
        or scope != "sha256-of-canonical-bounded-mint-census-without-digest-fields-v1"
        or digest != sha256_record(body)
    ):
        raise CausalExecutionPackageError(
            "retained mint-time zero-outcome census is inconsistent"
        )
    return census


def _build_record(
    layout: ExecutionPackageLayout,
    *,
    plan_provider: Callable[[], bytes],
    mint_census: Mapping[str, Any],
) -> dict[str, object]:
    protocol = _protocol_binding(layout)
    protocol_receipt, _protocol_record = _receipt_binding(
        layout,
        relative_path=layout.protocol_receipt_relative_path,
        expected_file_sha256=layout.protocol_receipt_file_sha256,
        expected_record_sha256=layout.protocol_receipt_record_sha256,
        expected_schema=PROTOCOL_RECEIPT_SCHEMA,
        expected_status="independently-verified-outcome-free-three-part-protocol",
        context="causal protocol verification receipt",
    )
    masked_receipt, masked_record = _receipt_binding(
        layout,
        relative_path=layout.masked_preflight_relative_path,
        expected_file_sha256=layout.masked_preflight_file_sha256,
        expected_record_sha256=layout.masked_preflight_record_sha256,
        expected_schema=MASKED_PREFLIGHT_SCHEMA,
        expected_status="outcome-blind-masked-execution-preflight-verified",
        context="Protocol-M preflight receipt",
    )
    masked_receipt.update(_validate_masked_preflight_record(masked_record))
    runner, plan = _dry_plan_binding(layout, plan_provider)
    environment = plan["execution_source_closure"]["runtime_environment"]
    phase3 = _phase3_source_binding(layout)
    census = _validate_retained_mint_census(layout, dict(mint_census))
    checks = {
        "all_four_designs_bound_in_exact_order": True,
        "causal_runner_plan_replayed_twice_without_outcomes": True,
        "deterministic_environment_bound": True,
        "mint_time_zero_causal_outcome_census_bound": True,
        "phase3_campaign_aggregate_replay_sources_and_tests_bound": True,
        "protocol_and_independent_receipts_bound": True,
        "protocol_m_preflight_receipt_bound": True,
        "receipt_excluded_from_its_own_source_binding": True,
        "runner_65_file_execution_source_closure_bound": True,
    }
    return {
        "checks": checks,
        "claim_boundary": {
            "authenticity_established_by_self_hash": False,
            "causal_outcomes_observed_by_package_verifier": False,
            "compiler_or_fabric_execution_verified": False,
            "evidence_eligible": False,
            "external_hash_anchor_required_before_first_outcome": True,
            "physical_wse3_execution_verified": False,
            "scientific_result_established": False,
        },
        "designs": list(EXPECTED_DESIGNS),
        "deterministic_runtime_environment": environment,
        "execution_census": {
            "causal_outcome_shard_count_at_mint": 0,
            "causal_runner_plan_command_count": 2,
            "causal_runner_run_command_count": 0,
            "optimizer_invocation_count": 0,
            "solver_invocation_count": 0,
        },
        "mint_time_causal_outcome_census": census,
        "package_source_binding": phase3,
        "protocol": protocol,
        "protocol_m_preflight_receipt": masked_receipt,
        "protocol_verification_receipt": protocol_receipt,
        "runner": runner,
        "schema": RECEIPT_SCHEMA,
        "self_hash_security_scope": "integrity-not-authenticity-v1",
        "status": "outcome-free-causal-execution-package-sealed",
        "version": VERSION,
    }


def build_candidate_envelope(
    *,
    layout: ExecutionPackageLayout | None = None,
    plan_provider: Callable[[], bytes] | None = None,
) -> dict[str, object]:
    """Build, but do not write, the canonical pre-outcome receipt envelope."""

    selected = production_layout() if layout is None else layout
    if type(selected) is not ExecutionPackageLayout:
        raise TypeError("layout must be exactly ExecutionPackageLayout")
    if _uses_production_root(selected) and selected != production_layout():
        raise CausalExecutionPackageError(
            "production repository requires the exact canonical package layout"
        )
    if _uses_production_root(selected) and plan_provider is not None:
        raise CausalExecutionPackageError(
            "plan-provider injection is forbidden for the production repository"
        )
    provider = (
        (lambda: _run_dry_plan_once(selected))
        if plan_provider is None
        else plan_provider
    )
    census = _mint_time_census(selected)
    record = _build_record(
        selected,
        plan_provider=provider,
        mint_census=census,
    )
    if (
        _mint_time_census(selected) != census
        or _phase3_source_binding(selected) != record["package_source_binding"]
    ):
        raise CausalExecutionPackageError(
            "mint census or phase-3 source bytes changed during candidate build"
        )
    return {
        "record": record,
        "record_sha256": sha256_record(record),
        "record_sha256_scope": RECORD_SHA256_SCOPE,
    }


def candidate_receipt_bytes(
    *,
    layout: ExecutionPackageLayout | None = None,
    plan_provider: Callable[[], bytes] | None = None,
) -> bytes:
    return (
        canonical_json_bytes(
            build_candidate_envelope(
                layout=layout,
                plan_provider=plan_provider,
            )
        )
        + b"\n"
    )


def _validate_external_anchor_verification(
    value: object,
    *,
    receipt_raw: bytes,
    package_record_sha256: str,
    layout: ExecutionPackageLayout,
) -> dict[str, Any]:
    summary = _require_exact_keys(
        value,
        {
            "anchor_file_sha256",
            "anchor_record_sha256",
            "checks",
            "external_verifier_source_sha256",
            "github_repository_url",
            "github_tag_ref",
            "package_receipt_file_sha256",
            "package_receipt_record_sha256",
            "schema",
            "source_commit_sha1",
            "status",
            "version",
        },
        context="external GitHub anchor verification",
    )
    checks = _require_exact_keys(
        summary["checks"],
        set(EXTERNAL_ANCHOR_VERIFICATION_CHECKS),
        context="external GitHub anchor verification checks",
    )
    if any(value is not True for value in checks.values()):
        raise CausalExecutionPackageError(
            "external GitHub anchor verification checks are not exact true booleans"
        )
    anchor_file_sha256 = _require_sha256(
        summary["anchor_file_sha256"],
        context="external anchor file SHA-256",
    )
    anchor_record_sha256 = _require_sha256(
        summary["anchor_record_sha256"],
        context="external anchor record SHA-256",
    )
    external_verifier_sha256 = _require_sha256(
        summary["external_verifier_source_sha256"],
        context="external anchor verifier source SHA-256",
    )
    package_file_sha256 = _require_sha256(
        summary["package_receipt_file_sha256"],
        context="externally anchored package file SHA-256",
    )
    anchored_record_sha256 = _require_sha256(
        summary["package_receipt_record_sha256"],
        context="externally anchored package record SHA-256",
    )
    source_commit_sha1 = _require_sha1(
        summary["source_commit_sha1"],
        context="external source commit",
    )
    repository_url = _canonical_github_repository_url(summary["github_repository_url"])
    tag_ref = summary["github_tag_ref"]
    verifier_relative = _phase3_component_relative(
        layout,
        role="external-anchor-verifier",
    )
    verifier_raw = _read_relative(
        layout,
        verifier_relative,
        context="external anchor verifier source",
    )
    expected_package_file_sha256 = sha256_bytes(receipt_raw)
    if (
        summary["schema"] != EXTERNAL_ANCHOR_VERIFICATION_SCHEMA
        or type(summary["version"]) is not int
        or summary["version"] != VERSION
        or summary["status"] != "verified-external-github-package-anchor"
        or checks != EXTERNAL_ANCHOR_VERIFICATION_CHECKS
        or package_file_sha256 != expected_package_file_sha256
        or anchored_record_sha256 != package_record_sha256
        or external_verifier_sha256 != sha256_bytes(verifier_raw)
        or type(tag_ref) is not str
        or tag_ref != EXTERNAL_ANCHOR_TAG_PREFIX + expected_package_file_sha256
    ):
        raise CausalExecutionPackageError(
            "external GitHub anchor verification is not cross-bound to this package"
        )
    return {
        "anchor_file_sha256": anchor_file_sha256,
        "anchor_record_sha256": anchor_record_sha256,
        "checks": dict(checks),
        "external_verifier_source_sha256": external_verifier_sha256,
        "github_repository_url": repository_url,
        "github_tag_ref": tag_ref,
        "package_receipt_file_sha256": package_file_sha256,
        "package_receipt_record_sha256": anchored_record_sha256,
        "schema": summary["schema"],
        "source_commit_sha1": source_commit_sha1,
        "status": summary["status"],
        "version": summary["version"],
    }


def _verification_record(
    *,
    receipt_raw: bytes,
    record: Mapping[str, Any],
    record_sha256: str,
    external_anchor: Mapping[str, Any],
    layout: ExecutionPackageLayout,
) -> dict[str, object]:
    source_binding = record["package_source_binding"]
    runner = record["runner"]
    environment = record["deterministic_runtime_environment"]
    census = record["mint_time_causal_outcome_census"]
    verifier_relative = _phase3_component_relative(
        layout,
        role="execution-package-verifier",
    )
    verifier_raw = _read_relative(
        layout,
        verifier_relative,
        context="execution package verifier source",
    )
    return {
        "checks": {
            "canonical_receipt_authenticated": True,
            "deterministic_environment_bound": True,
            "external_github_anchor_verified": True,
            "mint_time_zero_outcome_census_authenticated": True,
            "phase3_sources_match": True,
            "protocol_and_protocol_m_receipts_match": True,
            "receipt_self_hash_cycle_absent": True,
            "runner_dry_plan_byte_stable": True,
            "runner_execution_source_closure_match": True,
        },
        "environment_sha256": environment["environment_sha256"],
        "external_anchor_file_sha256": external_anchor["anchor_file_sha256"],
        "external_anchor_record_sha256": external_anchor["anchor_record_sha256"],
        "external_anchor_verifier_source_sha256": external_anchor[
            "external_verifier_source_sha256"
        ],
        "external_github_repository_url": external_anchor["github_repository_url"],
        "external_github_tag_ref": external_anchor["github_tag_ref"],
        "external_source_commit_sha1": external_anchor["source_commit_sha1"],
        "mint_census_sha256": census["census_sha256"],
        "phase3_source_binding_sha256": source_binding["source_binding_sha256"],
        "receipt_file_sha256": sha256_bytes(receipt_raw),
        "record_sha256": record_sha256,
        "runner_dry_plan_sha256": runner["dry_plan_sha256"],
        "runner_execution_source_closure_file_count": runner[
            "execution_source_closure_file_count"
        ],
        "runner_execution_source_closure_sha256": runner[
            "execution_source_closure_sha256"
        ],
        "schema": VERIFICATION_SCHEMA,
        "status": "verified-causal-execution-package-source-closure",
        "verifier_source_sha256": sha256_bytes(verifier_raw),
        "version": VERSION,
    }


def verify_receipt(
    receipt_path: Path,
    *,
    layout: ExecutionPackageLayout | None = None,
    plan_provider: Callable[[], bytes] | None = None,
    anchor_provider: Callable[[], Mapping[str, Any]] | None = None,
) -> dict[str, object]:
    """Authenticate a retained receipt and current source closure read-only."""

    selected = production_layout() if layout is None else layout
    if type(selected) is not ExecutionPackageLayout:
        raise TypeError("layout must be exactly ExecutionPackageLayout")
    if _uses_production_root(selected) and selected != production_layout():
        raise CausalExecutionPackageError(
            "production repository requires the exact canonical package layout"
        )
    if _uses_production_root(selected) and (
        plan_provider is not None or anchor_provider is not None
    ):
        raise CausalExecutionPackageError(
            "provider injection is forbidden for the production repository"
        )
    expected_receipt = selected.receipt_path.resolve(strict=False)
    if receipt_path.is_symlink() or not receipt_path.is_file():
        raise CausalExecutionPackageError(
            "receipt is missing, nonregular, or a symlink"
        )
    supplied_receipt = receipt_path.resolve(strict=True)
    if supplied_receipt != expected_receipt:
        raise CausalExecutionPackageError(
            "receipt path differs from the fixed package layout"
        )
    raw = _read_relative(
        selected,
        selected.receipt_relative_path,
        context="causal execution package receipt",
    )
    envelope = _parse_canonical_bytes(
        raw,
        trailing_lf=True,
        context="causal execution package receipt",
    )
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="causal execution package receipt envelope",
    )
    record = _require_exact_keys(
        envelope["record"],
        {
            "checks",
            "claim_boundary",
            "designs",
            "deterministic_runtime_environment",
            "execution_census",
            "mint_time_causal_outcome_census",
            "package_source_binding",
            "protocol",
            "protocol_m_preflight_receipt",
            "protocol_verification_receipt",
            "runner",
            "schema",
            "self_hash_security_scope",
            "status",
            "version",
        },
        context="causal execution package receipt record",
    )
    retained_record_sha256 = _require_sha256(
        envelope["record_sha256"],
        context="package receipt record SHA-256",
    )
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or retained_record_sha256 != sha256_record(record)
        or record["schema"] != RECEIPT_SCHEMA
        or record["self_hash_security_scope"] != "integrity-not-authenticity-v1"
        or record["version"] != VERSION
        or record["status"] != "outcome-free-causal-execution-package-sealed"
    ):
        raise CausalExecutionPackageError(
            "causal execution package receipt identity or hash changed"
        )
    census = _validate_retained_mint_census(
        selected,
        record["mint_time_causal_outcome_census"],
    )
    provider = (
        (lambda: _run_dry_plan_once(selected))
        if plan_provider is None
        else plan_provider
    )
    expected_record = _build_record(
        selected,
        plan_provider=provider,
        mint_census=census,
    )
    if record != expected_record:
        raise CausalExecutionPackageError(
            "retained package differs from current exact source closure"
        )
    if _phase3_source_binding(selected) != expected_record["package_source_binding"]:
        raise CausalExecutionPackageError(
            "phase-3 source bytes changed during package verification"
        )
    external_provider = (
        (lambda: _run_external_anchor_once(selected))
        if anchor_provider is None
        else anchor_provider
    )
    try:
        external_value = external_provider()
    except CausalExecutionPackageError:
        raise
    except Exception as error:
        raise CausalExecutionPackageError(
            "external GitHub anchor provider failed closed"
        ) from error
    external_anchor = _validate_external_anchor_verification(
        external_value,
        receipt_raw=raw,
        package_record_sha256=retained_record_sha256,
        layout=selected,
    )
    final_raw = _read_relative(
        selected,
        selected.receipt_relative_path,
        context="causal execution package receipt end reread",
    )
    final_binding = _phase3_source_binding(selected)
    if final_raw != raw or final_binding != expected_record["package_source_binding"]:
        raise CausalExecutionPackageError(
            "package receipt or phase-3 sources changed during external anchoring"
        )
    return _verification_record(
        receipt_raw=raw,
        record=record,
        record_sha256=retained_record_sha256,
        external_anchor=external_anchor,
        layout=selected,
    )


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Emit or verify the outcome-free Experiment 017 causal execution "
            "package seal without executing a solver or outcome cell."
        )
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--emit-candidate",
        action="store_true",
        help="print a candidate receipt; refuse an existing receipt or shard",
    )
    mode.add_argument(
        "--receipt",
        type=Path,
        help="verify this fixed retained receipt and current source closure",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        if arguments.emit_candidate:
            output = candidate_receipt_bytes()
        else:
            output = canonical_json_bytes(verify_receipt(arguments.receipt)) + b"\n"
        sys.stdout.buffer.write(output)
        return 0
    except (
        CausalExecutionPackageError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        sys.stderr.write(f"causal execution package verification failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "CausalExecutionPackageError",
    "ExecutionPackageLayout",
    "build_candidate_envelope",
    "candidate_receipt_bytes",
    "canonical_json_bytes",
    "production_layout",
    "sha256_bytes",
    "sha256_record",
    "verify_receipt",
]
