#!/usr/bin/env python3
"""Append-only lifecycle driver for Experiment 017 outcome campaigns.

This wrapper is deliberately narrower than the bounded outcome runner.  It
creates a fresh campaign root, binds the exact execution context in an
immutable preflight record, and permits only the frozen eight-cell sentinel
or an inclusive range of at most sixteen cells.  Every launch is preceded by
an immutable start receipt.  A nonzero exit or invalid success response
creates an immutable abort receipt; an unmatched start (for example after an
external kill), an abort, or recorded context drift permanently prevents
further execution in that campaign directory.

Initialization executes only the outcome runner's dry ``plan`` command.  This
file neither imports nor calls an optimizer entry point directly.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DRIVER_PATH = Path(__file__).resolve()
RUNNER_PATH = ROOT / "tools" / "run_experiment017_primary_sham_outcomes.py"
ANALYSIS_PLAN_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "primary_sham_outcome_analysis_v1.json"
)
ANALYSIS_CUSTODY_PATH = ANALYSIS_PLAN_PATH.with_name(
    "primary_sham_outcome_analysis_custody_v1.json"
)
EXECUTION_POLICY_PATH = ANALYSIS_PLAN_PATH.with_name(
    "primary_sham_outcome_execution_policy_v1.json"
)

EXPECTED_PLAN_SHA256 = (
    "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
)
EXPECTED_ANALYSIS_PLAN_SHA256 = (
    "2ceff15691bc87220c3ad36b27add15706f2da8db8426ec21fc1d632730ef52b"
)
EXPECTED_ANALYSIS_CUSTODY_SHA256 = (
    "056775d176d84c6f6dc12cb12a54add1c284ac38b33eb58a63abfa63ca221fb2"
)
EXPECTED_EXECUTION_POLICY_SHA256 = (
    "2b07a8dbb92dcb6a1ccd0e488a006dd16ac1866986bf4610daa1b4f822ddaba3"
)
EXPECTED_SENTINEL_ORDINALS = (0, 1, 78, 79, 146, 147, 204, 205)
MAX_RANGE_CELLS = 16
PLAN_CELL_COUNT = 560
MAX_RECEIPT_BYTES = 4 * 1024 * 1024
MAX_RUNNER_STDOUT_BYTES = 8 * 1024 * 1024
MAX_RUNNER_STDERR_BYTES = 8 * 1024 * 1024
MAX_SHARD_BYTES = 64 * 1024 * 1024
MAX_JSON_DEPTH = 96
MAX_JSON_NODES = 2_000_000
MAX_INTEGER_DIGITS = 32
REQUIRED_PROCESS_ENVIRONMENT = {
    "BLIS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "PYTHONHASHSEED": "0",
    "VECLIB_MAXIMUM_THREADS": "1",
}
RUNNER_CLAIM_BOUNDARY = {
    "chemistry_relevance_verified": False,
    "compiler_execution_verified": False,
    "csl_generated_or_compiled": False,
    "device_ir_lowering_is_synthetic_structural_only": True,
    "device_legality_verified": False,
    "evidence_eligible": False,
    "fabric_simulator_execution_verified": False,
    "physical_wse3_execution_verified": False,
    "runtime_execution_verified": False,
    "self_hash_establishes_cryptographic_authenticity": False,
    "wse3_behavior_or_performance_claimed": False,
}
RUNNER_MANIFEST_SHA256 = (
    "eab5c6a223ea0009a20137c4bbb2c88a8c129ed2d0181d84994b6cbffb460693"
)
RUNNER_SENTINEL_PLAN_SHA256 = (
    "c8aaa400322e85efa12d465ad6898c3489954b01fe011395973685f3d5389bcc"
)
RUNNER_SHARD_SCHEMA = "waferqeq.experiment017-primary-sham-outcome-shard"
RUNNER_RECORD_VERSION = 1

PREFLIGHT_SCHEMA = "waferqeq.experiment017-primary-sham-campaign-preflight"
START_SCHEMA = "waferqeq.experiment017-primary-sham-campaign-start"
COMPLETION_SCHEMA = "waferqeq.experiment017-primary-sham-campaign-completion"
ABORT_SCHEMA = "waferqeq.experiment017-primary-sham-campaign-abort"
POISON_SCHEMA = "waferqeq.experiment017-primary-sham-campaign-poison"
VERSION = 1
ENVELOPE_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"
SELF_HASH_SCOPE = "integrity-not-authenticity-v1"

NONCLAIMS = {
    "campaign_receipt_self_hash_establishes_authenticity": False,
    "campaign_receipts_make_outputs_evidence_eligible": False,
    "chemistry_relevance_verified": False,
    "compiler_or_csl_execution_verified": False,
    "fabric_simulator_execution_verified": False,
    "initialization_executes_optimizer_cells": False,
    "physical_wse3_execution_verified": False,
    "runtime_or_device_legality_verified": False,
    "synthetic_structural_lowering_establishes_wse3_behavior": False,
}

_RECEIPT_NAME = re.compile(
    r"invocation-(?P<sequence>[0-9]{6})-"
    r"(?P<kind>start|completion|abort)\.json"
)
_SHARD_NAME = re.compile(r"outcome-(?P<ordinal>[0-9]{4})\.json")
_ELAPSED = re.compile(r"(?:0|[1-9][0-9]*)\.[0-9]{6}")
_HEX_SHA256 = re.compile(r"[0-9a-f]{64}")


class CampaignError(ValueError):
    """Raised when a campaign cannot safely initialize or continue."""


@dataclass(frozen=True)
class ProcessResult:
    """Bounded byte result from one isolated runner subprocess."""

    returncode: int
    stdout: bytes
    stderr: bytes


def canonical_json_bytes(value: object) -> bytes:
    """Return deterministic ASCII JSON, rejecting non-finite values."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise CampaignError("record is not canonical ASCII JSON compatible") from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(record: object) -> str:
    return sha256_bytes(canonical_json_bytes(record))


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise CampaignError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _bounded_integer(text: str) -> int:
    digits = text.lstrip("-")
    if len(digits) > MAX_INTEGER_DIGITS:
        raise CampaignError("JSON integer exceeds the digit limit")
    return int(text)


def _reject_float(_text: str) -> float:
    raise CampaignError("JSON floating-point values are forbidden")


def _reject_constant(_text: str) -> object:
    raise CampaignError("non-finite JSON values are forbidden")


def _node_count_and_depth(value: object, depth: int = 1) -> tuple[int, int]:
    if type(value) is dict:
        count = 1
        deepest = depth
        for key, item in value.items():
            child_count, child_depth = _node_count_and_depth(item, depth + 1)
            count += 1 + child_count
            deepest = max(deepest, child_depth)
        return count, deepest
    if type(value) is list:
        count = 1
        deepest = depth
        for item in value:
            child_count, child_depth = _node_count_and_depth(item, depth + 1)
            count += child_count
            deepest = max(deepest, child_depth)
        return count, deepest
    return 1, depth


def _parse_canonical(
    raw: bytes,
    *,
    trailing_lf: bool,
    byte_limit: int,
) -> Any:
    if not raw or len(raw) > byte_limit:
        raise CampaignError("canonical JSON byte limit or emptiness check failed")
    payload = raw
    if trailing_lf:
        if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
            raise CampaignError("canonical record must have one trailing LF")
        payload = raw[:-1]
    elif raw.endswith(b"\n") or raw[:1].isspace() or raw[-1:].isspace():
        raise CampaignError("runner stdout must be canonical JSON without whitespace")
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CampaignError("invalid canonical ASCII JSON") from error
    node_count, depth = _node_count_and_depth(value)
    if node_count > MAX_JSON_NODES or depth > MAX_JSON_DEPTH:
        raise CampaignError("JSON structure exceeds campaign limits")
    if canonical_json_bytes(value) != payload:
        raise CampaignError("JSON bytes are not in canonical form")
    return value


def _envelope(record: Mapping[str, Any]) -> dict[str, Any]:
    body = dict(record)
    return {
        "record": body,
        "record_sha256": sha256_record(body),
        "record_sha256_scope": ENVELOPE_SCOPE,
    }


def _validate_envelope(
    raw: bytes,
    *,
    expected_schema: str,
) -> dict[str, Any]:
    value = _parse_canonical(
        raw,
        trailing_lf=True,
        byte_limit=MAX_RECEIPT_BYTES,
    )
    if (
        type(value) is not dict
        or set(value) != {"record", "record_sha256", "record_sha256_scope"}
        or value.get("record_sha256_scope") != ENVELOPE_SCOPE
        or type(value.get("record")) is not dict
        or value["record"].get("schema") != expected_schema
        or value["record"].get("version") != VERSION
        or value["record"].get("self_hash_security_scope") != SELF_HASH_SCOPE
        or not _is_sha256(value.get("record_sha256"))
        or value["record_sha256"] != sha256_record(value["record"])
    ):
        raise CampaignError("campaign receipt envelope or self-hash is invalid")
    return value


def _is_sha256(value: object) -> bool:
    return type(value) is str and _HEX_SHA256.fullmatch(value) is not None


def _read_regular(path: Path, *, byte_limit: int) -> bytes:
    try:
        info = path.lstat()
    except OSError as error:
        raise CampaignError(f"required file is unavailable: {path}") from error
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode):
        raise CampaignError(f"required path is not a regular file: {path}")
    if info.st_size < 1 or info.st_size > byte_limit:
        raise CampaignError(f"required file violates byte limits: {path}")
    try:
        raw = path.read_bytes()
    except OSError as error:
        raise CampaignError(f"required file could not be read: {path}") from error
    if len(raw) != info.st_size:
        raise CampaignError(f"required file changed while being read: {path}")
    return raw


def _sha256_regular(path: Path, *, byte_limit: int = MAX_SHARD_BYTES) -> str:
    return sha256_bytes(_read_regular(path, byte_limit=byte_limit))


def _fsync_directory(path: Path) -> None:
    if os.name == "nt":
        return
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _publish_no_clobber(path: Path, envelope: Mapping[str, Any]) -> None:
    """Atomically hard-link canonical bytes into a previously absent path."""

    data = canonical_json_bytes(dict(envelope)) + b"\n"
    if len(data) > MAX_RECEIPT_BYTES:
        raise CampaignError("campaign receipt exceeds the byte limit")
    stage: Path | None = None
    try:
        descriptor, name = tempfile.mkstemp(
            prefix=f".{path.name}.",
            suffix=".tmp",
            dir=path.parent,
        )
        stage = Path(name)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(stage, path)
        _fsync_directory(path.parent)
    except FileExistsError as error:
        raise CampaignError(f"immutable receipt already exists: {path.name}") from error
    except OSError as error:
        raise CampaignError(f"no-clobber receipt publication failed: {error}") from error
    finally:
        if stage is not None:
            try:
                stage.unlink()
            except FileNotFoundError:
                pass


def _required_environment() -> dict[str, str | None]:
    return {
        key: os.environ.get(key)
        for key in sorted(REQUIRED_PROCESS_ENVIRONMENT)
    }


def _runtime_identity() -> dict[str, str]:
    return {
        "python_executable": os.path.normcase(
            os.path.abspath(sys.executable)
        ),
        "python_implementation": sys.implementation.name,
        "python_version": (
            f"{sys.version_info.major}.{sys.version_info.minor}."
            f"{sys.version_info.micro}"
        ),
    }


def _execute_process(arguments: Sequence[str]) -> ProcessResult:
    """Execute one runner subprocess with bounded captured output."""

    try:
        completed = subprocess.run(
            list(arguments),
            cwd=ROOT,
            env=os.environ.copy(),
            capture_output=True,
            check=False,
            timeout=None,
        )
    except OSError as error:
        raise CampaignError(f"runner subprocess could not be launched: {error}") from error
    stdout = bytes(completed.stdout)
    stderr = bytes(completed.stderr)
    if (
        len(stdout) > MAX_RUNNER_STDOUT_BYTES
        or len(stderr) > MAX_RUNNER_STDERR_BYTES
    ):
        raise CampaignError("runner subprocess output exceeds custody limits")
    return ProcessResult(
        returncode=completed.returncode,
        stdout=stdout,
        stderr=stderr,
    )


def _runner_base_command() -> list[str]:
    return [sys.executable, "-I", str(RUNNER_PATH)]


def _validate_dry_plan(result: ProcessResult) -> dict[str, Any]:
    if result.returncode != 0 or result.stderr != b"":
        raise CampaignError("runner dry plan did not exit cleanly")
    value = _parse_canonical(
        result.stdout,
        trailing_lf=False,
        byte_limit=MAX_RUNNER_STDOUT_BYTES,
    )
    expected_keys = {
        "analysis_custody_file_sha256",
        "analysis_plan_file_sha256",
        "cell_count",
        "claim_boundary",
        "execution_policy_file_sha256",
        "formal_cost_ceiling",
        "manifest_sha256",
        "ordering",
        "plan_sha256",
        "sentinel_ordinals",
        "sentinel_plan_file_sha256",
        "status",
    }
    if (
        type(value) is not dict
        or set(value) != expected_keys
        or value.get("status") != "dry-plan-verified"
        or value.get("plan_sha256") != EXPECTED_PLAN_SHA256
        or value.get("cell_count") != PLAN_CELL_COUNT
        or value.get("sentinel_ordinals") != list(EXPECTED_SENTINEL_ORDINALS)
        or value.get("analysis_plan_file_sha256")
        != EXPECTED_ANALYSIS_PLAN_SHA256
        or value.get("analysis_custody_file_sha256")
        != EXPECTED_ANALYSIS_CUSTODY_SHA256
        or value.get("execution_policy_file_sha256")
        != EXPECTED_EXECUTION_POLICY_SHA256
        or value.get("claim_boundary") != RUNNER_CLAIM_BOUNDARY
        or value.get("manifest_sha256") != RUNNER_MANIFEST_SHA256
        or value.get("sentinel_plan_file_sha256")
        != RUNNER_SENTINEL_PLAN_SHA256
        or type(value.get("formal_cost_ceiling")) is not dict
        or type(value.get("ordering")) is not str
    ):
        raise CampaignError("runner dry-plan contract or pinned digest changed")
    return value


def _capture_context(*, execute_dry_plan: bool) -> dict[str, Any]:
    context = {
        "analysis_custody_file_sha256": _sha256_regular(
            ANALYSIS_CUSTODY_PATH,
            byte_limit=MAX_RECEIPT_BYTES,
        ),
        "analysis_plan_file_sha256": _sha256_regular(
            ANALYSIS_PLAN_PATH,
            byte_limit=MAX_RECEIPT_BYTES,
        ),
        "driver_source_sha256": _sha256_regular(
            DRIVER_PATH,
            byte_limit=MAX_RECEIPT_BYTES,
        ),
        "execution_policy_file_sha256": _sha256_regular(
            EXECUTION_POLICY_PATH,
            byte_limit=MAX_RECEIPT_BYTES,
        ),
        "required_process_environment": _required_environment(),
        "runner_source_sha256": _sha256_regular(
            RUNNER_PATH,
            byte_limit=MAX_RECEIPT_BYTES,
        ),
        "runtime_identity": _runtime_identity(),
    }
    if execute_dry_plan:
        result = _execute_process([*_runner_base_command(), "plan"])
        plan = _validate_dry_plan(result)
        context["dry_plan"] = plan
        context["dry_plan_stdout_sha256"] = sha256_bytes(result.stdout)
    return context


def _validate_initial_context(context: Mapping[str, Any]) -> None:
    expected_environment = {
        key: value for key, value in sorted(REQUIRED_PROCESS_ENVIRONMENT.items())
    }
    if context.get("required_process_environment") != expected_environment:
        raise CampaignError(
            "required deterministic process environment is not exact"
        )
    expected_files = {
        "analysis_plan_file_sha256": EXPECTED_ANALYSIS_PLAN_SHA256,
        "analysis_custody_file_sha256": EXPECTED_ANALYSIS_CUSTODY_SHA256,
        "execution_policy_file_sha256": EXPECTED_EXECUTION_POLICY_SHA256,
    }
    for key, expected in expected_files.items():
        if context.get(key) != expected:
            raise CampaignError(f"pinned campaign input changed: {key}")
    dry_plan = context.get("dry_plan")
    if (
        type(dry_plan) is not dict
        or dry_plan.get("plan_sha256") != EXPECTED_PLAN_SHA256
        or not _is_sha256(context.get("dry_plan_stdout_sha256"))
    ):
        raise CampaignError("dry plan was not captured exactly")
    for key in ("driver_source_sha256", "runner_source_sha256"):
        if not _is_sha256(context.get(key)):
            raise CampaignError(f"invalid source binding: {key}")


def _campaign_root(path: Path) -> Path:
    return path.expanduser().resolve(strict=False)


def _preflight_record(root: Path, context: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "allowed_execution": {
            "commands": ["sentinel", "range"],
            "full_or_unbounded_command_available": False,
            "inclusive_range_maximum_cell_count": MAX_RANGE_CELLS,
            "sentinel_ordinals": list(EXPECTED_SENTINEL_ORDINALS),
        },
        "append_only_policy": {
            "abort_permanently_poisons_campaign": True,
            "committed_receipt_or_shard_may_be_deleted_or_replaced": False,
            "context_drift_permanently_poisons_campaign": True,
            "unmatched_start_permanently_poisons_campaign": True,
        },
        "bindings": {
            "analysis_custody_file_sha256": context[
                "analysis_custody_file_sha256"
            ],
            "analysis_plan_file_sha256": context[
                "analysis_plan_file_sha256"
            ],
            "driver_source_sha256": context["driver_source_sha256"],
            "dry_plan_sha256": context["dry_plan"]["plan_sha256"],
            "dry_plan_stdout_sha256": context["dry_plan_stdout_sha256"],
            "execution_policy_file_sha256": context[
                "execution_policy_file_sha256"
            ],
            "runner_source_sha256": context["runner_source_sha256"],
        },
        "campaign_root": str(root),
        "layout": {
            "lifecycle_directory": "lifecycle",
            "shard_directory": "shards",
        },
        "nonclaims": NONCLAIMS,
        "required_process_environment": context[
            "required_process_environment"
        ],
        "runner_claim_boundary": RUNNER_CLAIM_BOUNDARY,
        "runner_dry_plan": context["dry_plan"],
        "runtime_identity": context["runtime_identity"],
        "schema": PREFLIGHT_SCHEMA,
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "status": "initialized-before-any-campaign-runner-launch",
        "version": VERSION,
    }


def initialize_campaign(path: Path) -> dict[str, Any]:
    """Create one fresh immutable campaign root after a strict dry preflight."""

    root = _campaign_root(path)
    if os.path.lexists(root):
        raise CampaignError("campaign root must not already exist")
    if not root.parent.is_dir() or root.parent.is_symlink():
        raise CampaignError("campaign parent must be an existing regular directory")
    context = _capture_context(execute_dry_plan=True)
    _validate_initial_context(context)
    try:
        root.mkdir()
        (root / "shards").mkdir()
        (root / "lifecycle").mkdir()
    except OSError as error:
        raise CampaignError(
            "fresh campaign layout could not be created; use a new root"
        ) from error
    preflight = _envelope(_preflight_record(root, context))
    _publish_no_clobber(root / "lifecycle" / "preflight.json", preflight)
    return {
        "campaign_root": str(root),
        "preflight_record_sha256": preflight["record_sha256"],
        "status": "campaign-initialized",
    }


def _load_preflight(root: Path) -> dict[str, Any]:
    envelope = _validate_envelope(
        _read_regular(
            root / "lifecycle" / "preflight.json",
            byte_limit=MAX_RECEIPT_BYTES,
        ),
        expected_schema=PREFLIGHT_SCHEMA,
    )
    record = envelope["record"]
    expected_keys = {
        "allowed_execution",
        "append_only_policy",
        "bindings",
        "campaign_root",
        "layout",
        "nonclaims",
        "required_process_environment",
        "runner_claim_boundary",
        "runner_dry_plan",
        "runtime_identity",
        "schema",
        "self_hash_security_scope",
        "status",
        "version",
    }
    bindings = record.get("bindings")
    if (
        set(record) != expected_keys
        or record.get("status")
        != "initialized-before-any-campaign-runner-launch"
        or record.get("campaign_root") != str(root)
        or record.get("layout")
        != {
            "lifecycle_directory": "lifecycle",
            "shard_directory": "shards",
        }
        or record.get("nonclaims") != NONCLAIMS
        or record.get("runner_claim_boundary") != RUNNER_CLAIM_BOUNDARY
        or record.get("required_process_environment")
        != {
            key: value
            for key, value in sorted(REQUIRED_PROCESS_ENVIRONMENT.items())
        }
        or type(bindings) is not dict
        or bindings.get("dry_plan_sha256") != EXPECTED_PLAN_SHA256
        or bindings.get("analysis_plan_file_sha256")
        != EXPECTED_ANALYSIS_PLAN_SHA256
        or bindings.get("analysis_custody_file_sha256")
        != EXPECTED_ANALYSIS_CUSTODY_SHA256
        or bindings.get("execution_policy_file_sha256")
        != EXPECTED_EXECUTION_POLICY_SHA256
        or record.get("runner_dry_plan", {}).get("plan_sha256")
        != EXPECTED_PLAN_SHA256
    ):
        raise CampaignError("campaign preflight contract changed")
    return envelope


def _validate_campaign_layout(root: Path) -> None:
    if not root.is_dir() or root.is_symlink():
        raise CampaignError("campaign root is not a regular directory")
    for name in ("shards", "lifecycle"):
        path = root / name
        if not path.is_dir() or path.is_symlink():
            raise CampaignError(f"campaign {name} path is not a regular directory")


def _validate_selection(mode: str, ordinals: Sequence[int]) -> tuple[int, ...]:
    selected = tuple(ordinals)
    if (
        type(mode) is not str
        or mode not in {"sentinel", "range"}
        or not selected
        or len(selected) > MAX_RANGE_CELLS
        or any(type(item) is not int for item in selected)
        or selected != tuple(sorted(set(selected)))
        or selected[0] < 0
        or selected[-1] >= PLAN_CELL_COUNT
    ):
        raise CampaignError("campaign selection is not a bounded exact range")
    if mode == "sentinel":
        if selected != EXPECTED_SENTINEL_ORDINALS:
            raise CampaignError("sentinel selection changed")
    elif selected != tuple(range(selected[0], selected[-1] + 1)):
        raise CampaignError("range selection must be contiguous and inclusive")
    return selected


def _runner_command(
    mode: str,
    ordinals: Sequence[int],
    shard_directory: Path,
) -> list[str]:
    selected = _validate_selection(mode, ordinals)
    command = [
        *_runner_base_command(),
        "run",
        "--output-dir",
        str(shard_directory),
    ]
    if mode == "sentinel":
        command.append("--benchmark")
    else:
        command.extend(
            [
                "--start-ordinal",
                str(selected[0]),
                "--end-ordinal",
                str(selected[-1]),
            ]
        )
    return command


def _validate_shard(
    path: Path,
    *,
    ordinal: int,
    runner_source_sha256: str,
) -> dict[str, Any]:
    raw = _read_regular(path, byte_limit=MAX_SHARD_BYTES)
    value = _parse_canonical(
        raw,
        trailing_lf=True,
        byte_limit=MAX_SHARD_BYTES,
    )
    if (
        type(value) is not dict
        or set(value) != {"record", "record_sha256", "record_sha256_scope"}
        or value.get("record_sha256_scope") != ENVELOPE_SCOPE
        or type(value.get("record")) is not dict
        or value.get("record_sha256") != sha256_record(value["record"])
        or not _is_sha256(value.get("record_sha256"))
    ):
        raise CampaignError(f"outcome shard envelope is invalid: {path.name}")
    record = value["record"]
    plan_cell = record.get("plan_cell")
    execution_closure = record.get("execution_source_closure")
    source_files = (
        execution_closure.get("files")
        if type(execution_closure) is dict
        else None
    )
    runtime_environment = (
        execution_closure.get("runtime_environment")
        if type(execution_closure) is dict
        else None
    )
    runner_sources = (
        [
            item
            for item in source_files
            if type(item) is dict
            and item.get("path")
            == "tools/run_experiment017_primary_sham_outcomes.py"
        ]
        if type(source_files) is list
        else []
    )
    if (
        record.get("schema") != RUNNER_SHARD_SCHEMA
        or record.get("version") != RUNNER_RECORD_VERSION
        or record.get("self_hash_security_scope") != SELF_HASH_SCOPE
        or record.get("execution_plan_sha256") != EXPECTED_PLAN_SHA256
        or record.get("analysis_plan_file_sha256")
        != EXPECTED_ANALYSIS_PLAN_SHA256
        or record.get("analysis_custody_file_sha256")
        != EXPECTED_ANALYSIS_CUSTODY_SHA256
        or record.get("execution_policy_file_sha256")
        != EXPECTED_EXECUTION_POLICY_SHA256
        or record.get("claim_boundary") != RUNNER_CLAIM_BOUNDARY
        or record.get("matrix_complete") is not False
        or type(plan_cell) is not dict
        or plan_cell.get("ordinal") != ordinal
        or type(record.get("outcome")) is not dict
        or type(record["outcome"].get("status")) is not str
        or len(runner_sources) != 1
        or runner_sources[0].get("sha256") != runner_source_sha256
        or type(runtime_environment) is not dict
        or runtime_environment.get("deterministic_process_environment")
        != REQUIRED_PROCESS_ENVIRONMENT
    ):
        raise CampaignError(f"outcome shard binding changed: {path.name}")
    return {
        "file_sha256": sha256_bytes(raw),
        "outcome_status": record["outcome"]["status"],
        "record_sha256": value["record_sha256"],
    }


def _existing_selected_shards(
    shard_directory: Path,
    ordinals: Sequence[int],
    *,
    runner_source_sha256: str,
) -> list[dict[str, Any]]:
    result = []
    for ordinal in ordinals:
        path = shard_directory / f"outcome-{ordinal:04d}.json"
        if not os.path.lexists(path):
            result.append(
                {
                    "file_sha256": None,
                    "ordinal": ordinal,
                    "record_sha256": None,
                }
            )
            continue
        binding = _validate_shard(
            path,
            ordinal=ordinal,
            runner_source_sha256=runner_source_sha256,
        )
        result.append(
            {
                "file_sha256": binding["file_sha256"],
                "ordinal": ordinal,
                "record_sha256": binding["record_sha256"],
            }
        )
    return result


def _start_record(
    *,
    sequence: int,
    mode: str,
    ordinals: Sequence[int],
    command: Sequence[str],
    preflight: Mapping[str, Any],
    preexisting_shards: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    bindings = preflight["record"]["bindings"]
    return {
        "context_bindings": dict(bindings),
        "driver_source_sha256": bindings["driver_source_sha256"],
        "preexisting_selected_shards": [
            dict(item) for item in preexisting_shards
        ],
        "preflight_record_sha256": preflight["record_sha256"],
        "runner_command": list(command),
        "schema": START_SCHEMA,
        "selected_ordinals": list(ordinals),
        "selection_mode": mode,
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "sequence": sequence,
        "status": "runner-launch-authorized",
        "version": VERSION,
    }


def _abort_record(
    *,
    sequence: int,
    start: Mapping[str, Any],
    reason: str,
    result: ProcessResult | None,
) -> dict[str, Any]:
    record = start["record"]
    return {
        "driver_source_sha256": record["driver_source_sha256"],
        "reason": reason,
        "runner_exit_code": None if result is None else result.returncode,
        "runner_stderr_sha256": sha256_bytes(
            b"" if result is None else result.stderr
        ),
        "runner_stdout_sha256": sha256_bytes(
            b"" if result is None else result.stdout
        ),
        "schema": ABORT_SCHEMA,
        "selected_ordinals": record["selected_ordinals"],
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "sequence": sequence,
        "start_record_sha256": start["record_sha256"],
        "status": "campaign-permanently-aborted",
        "version": VERSION,
    }


def _validate_runner_success(
    result: ProcessResult,
    *,
    ordinals: Sequence[int],
    shard_directory: Path,
    start_record: Mapping[str, Any],
    runner_source_sha256: str,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if result.returncode != 0:
        raise CampaignError("runner returned a nonzero status")
    if result.stderr != b"":
        raise CampaignError("runner wrote stderr on an exit-zero invocation")
    value = _parse_canonical(
        result.stdout,
        trailing_lf=False,
        byte_limit=MAX_RUNNER_STDOUT_BYTES,
    )
    if (
        type(value) is not dict
        or set(value)
        != {
            "administrative_host_elapsed_seconds",
            "administrative_timing_is_not_scientific_performance",
            "claim_boundary",
            "shards",
            "status",
        }
        or value.get("status") != "completed-bounded-run"
        or value.get("administrative_timing_is_not_scientific_performance")
        is not True
        or type(value.get("administrative_host_elapsed_seconds")) is not str
        or _ELAPSED.fullmatch(
            value["administrative_host_elapsed_seconds"]
        )
        is None
        or value.get("claim_boundary") != RUNNER_CLAIM_BOUNDARY
        or type(value.get("shards")) is not list
        or len(value["shards"]) != len(ordinals)
    ):
        raise CampaignError("runner success stdout contract changed")
    preexisting = {
        item["ordinal"]: item
        for item in start_record["preexisting_selected_shards"]
    }
    bindings: list[dict[str, Any]] = []
    observed_ordinals = []
    for expected_ordinal, summary in zip(ordinals, value["shards"], strict=True):
        if (
            type(summary) is not dict
            or set(summary)
            != {
                "ordinal",
                "outcome_status",
                "path",
                "publication",
                "record_sha256",
            }
            or summary.get("ordinal") != expected_ordinal
            or summary.get("publication") not in {"written", "resumed"}
            or not _is_sha256(summary.get("record_sha256"))
            or type(summary.get("outcome_status")) is not str
        ):
            raise CampaignError("runner returned wrong shard ordinals or fields")
        path = shard_directory / f"outcome-{expected_ordinal:04d}.json"
        if summary.get("path") != str(path):
            raise CampaignError("runner returned a non-campaign shard path")
        shard = _validate_shard(
            path,
            ordinal=expected_ordinal,
            runner_source_sha256=runner_source_sha256,
        )
        if (
            shard["record_sha256"] != summary["record_sha256"]
            or shard["outcome_status"] != summary["outcome_status"]
        ):
            raise CampaignError("runner stdout does not bind the exact shard")
        old = preexisting[expected_ordinal]
        if summary["publication"] == "written":
            if old["record_sha256"] is not None or old["file_sha256"] is not None:
                raise CampaignError("runner called a preexisting shard newly written")
        elif (
            old["record_sha256"] != shard["record_sha256"]
            or old["file_sha256"] != shard["file_sha256"]
        ):
            raise CampaignError("runner resumed a shard absent at start")
        bindings.append(
            {
                "file_sha256": shard["file_sha256"],
                "ordinal": expected_ordinal,
                "outcome_status": shard["outcome_status"],
                "publication": summary["publication"],
                "record_sha256": shard["record_sha256"],
            }
        )
        observed_ordinals.append(summary["ordinal"])
    if observed_ordinals != list(ordinals):
        raise CampaignError("runner stdout ordinal ordering changed")
    return value, bindings


def _completion_record(
    *,
    sequence: int,
    start: Mapping[str, Any],
    result: ProcessResult,
    stdout: Mapping[str, Any],
    shards: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    start_record = start["record"]
    return {
        "driver_source_sha256": start_record["driver_source_sha256"],
        "runner_exit_code": 0,
        "runner_stderr_sha256": sha256_bytes(result.stderr),
        "runner_stdout": dict(stdout),
        "runner_stdout_sha256": sha256_bytes(result.stdout),
        "schema": COMPLETION_SCHEMA,
        "selected_ordinals": start_record["selected_ordinals"],
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "sequence": sequence,
        "shard_records": [dict(item) for item in shards],
        "start_record_sha256": start["record_sha256"],
        "status": "bounded-run-completed-and-validated",
        "version": VERSION,
    }


def _load_receipt(path: Path, kind: str) -> dict[str, Any]:
    schemas = {
        "start": START_SCHEMA,
        "completion": COMPLETION_SCHEMA,
        "abort": ABORT_SCHEMA,
    }
    return _validate_envelope(
        _read_regular(path, byte_limit=MAX_RECEIPT_BYTES),
        expected_schema=schemas[kind],
    )


def _audit_receipts(
    root: Path,
    preflight: Mapping[str, Any],
) -> tuple[int, set[int]]:
    lifecycle = root / "lifecycle"
    entries: dict[int, dict[str, Path]] = {}
    poison_path = lifecycle / "poison.json"
    for path in lifecycle.iterdir():
        if path.name == "preflight.json":
            continue
        if path.name == "poison.json":
            _validate_envelope(
                _read_regular(path, byte_limit=MAX_RECEIPT_BYTES),
                expected_schema=POISON_SCHEMA,
            )
            raise CampaignError("campaign is permanently poisoned")
        match = _RECEIPT_NAME.fullmatch(path.name)
        if match is None or path.is_symlink() or not path.is_file():
            raise CampaignError("unexpected or non-regular lifecycle entry")
        sequence = int(match.group("sequence"))
        kind = match.group("kind")
        entries.setdefault(sequence, {})[kind] = path
    if poison_path.exists():
        raise CampaignError("campaign is permanently poisoned")
    if sorted(entries) != list(range(len(entries))):
        raise CampaignError("campaign receipt sequence is not contiguous")
    referenced_ordinals: set[int] = set()
    for sequence in sorted(entries):
        group = entries[sequence]
        if "start" not in group:
            raise CampaignError("campaign has a terminal receipt without a start")
        start = _load_receipt(group["start"], "start")
        start_record = start["record"]
        if (
            start_record.get("sequence") != sequence
            or start_record.get("preflight_record_sha256")
            != preflight["record_sha256"]
            or start_record.get("driver_source_sha256")
            != preflight["record"]["bindings"]["driver_source_sha256"]
            or start_record.get("status") != "runner-launch-authorized"
        ):
            raise CampaignError("start receipt binding changed")
        selected = _validate_selection(
            start_record.get("selection_mode"),
            start_record.get("selected_ordinals", []),
        )
        expected_command = _runner_command(
            start_record["selection_mode"],
            selected,
            root / "shards",
        )
        if start_record.get("runner_command") != expected_command:
            raise CampaignError("start receipt runner command changed")
        terminal = {"completion", "abort"}.intersection(group)
        if not terminal:
            raise CampaignError(
                "campaign has an unmatched start and is permanently poisoned"
            )
        if len(terminal) != 1:
            raise CampaignError("campaign start has multiple terminal receipts")
        if "abort" in terminal:
            abort = _load_receipt(group["abort"], "abort")
            if (
                abort["record"].get("sequence") != sequence
                or abort["record"].get("start_record_sha256")
                != start["record_sha256"]
            ):
                raise CampaignError("abort receipt binding changed")
            raise CampaignError("campaign has an abort and is permanently poisoned")
        completion = _load_receipt(group["completion"], "completion")
        completion_record = completion["record"]
        if (
            completion_record.get("sequence") != sequence
            or completion_record.get("start_record_sha256")
            != start["record_sha256"]
            or completion_record.get("selected_ordinals") != list(selected)
            or completion_record.get("runner_exit_code") != 0
            or completion_record.get("runner_stderr_sha256")
            != sha256_bytes(b"")
            or completion_record.get("status")
            != "bounded-run-completed-and-validated"
            or type(completion_record.get("runner_stdout")) is not dict
            or completion_record.get("runner_stdout_sha256")
            != sha256_bytes(
                canonical_json_bytes(completion_record["runner_stdout"])
            )
            or type(completion_record.get("shard_records")) is not list
            or len(completion_record["shard_records"]) != len(selected)
        ):
            raise CampaignError("completion receipt binding changed")
        for ordinal, binding in zip(
            selected,
            completion_record["shard_records"],
            strict=True,
        ):
            shard = _validate_shard(
                root / "shards" / f"outcome-{ordinal:04d}.json",
                ordinal=ordinal,
                runner_source_sha256=preflight["record"]["bindings"][
                    "runner_source_sha256"
                ],
            )
            if (
                type(binding) is not dict
                or binding.get("ordinal") != ordinal
                or binding.get("file_sha256") != shard["file_sha256"]
                or binding.get("record_sha256") != shard["record_sha256"]
                or binding.get("outcome_status") != shard["outcome_status"]
                or binding.get("publication") not in {"written", "resumed"}
            ):
                raise CampaignError("completion no longer binds its shard")
            referenced_ordinals.add(ordinal)
    for path in (root / "shards").iterdir():
        match = _SHARD_NAME.fullmatch(path.name)
        if match is None or path.is_symlink() or not path.is_file():
            raise CampaignError("unexpected or non-regular shard entry")
        if int(match.group("ordinal")) not in referenced_ordinals:
            raise CampaignError("campaign contains a shard without completion custody")
    return len(entries), referenced_ordinals


def _context_differences(
    preflight: Mapping[str, Any],
) -> tuple[list[str], dict[str, Any]]:
    try:
        observed = _capture_context(execute_dry_plan=False)
    except CampaignError as error:
        try:
            driver_sha256 = _sha256_regular(
                DRIVER_PATH,
                byte_limit=MAX_RECEIPT_BYTES,
            )
        except CampaignError:
            driver_sha256 = preflight["record"]["bindings"][
                "driver_source_sha256"
            ]
        return (
            ["context_capture"],
            {
                "context_capture_error": str(error),
                "driver_source_sha256": driver_sha256,
            },
        )
    expected_record = preflight["record"]
    expected_bindings = expected_record["bindings"]
    differences = []
    comparisons = {
        "analysis_custody_file_sha256": expected_bindings[
            "analysis_custody_file_sha256"
        ],
        "analysis_plan_file_sha256": expected_bindings[
            "analysis_plan_file_sha256"
        ],
        "driver_source_sha256": expected_bindings["driver_source_sha256"],
        "execution_policy_file_sha256": expected_bindings[
            "execution_policy_file_sha256"
        ],
        "runner_source_sha256": expected_bindings["runner_source_sha256"],
        "required_process_environment": expected_record[
            "required_process_environment"
        ],
        "runtime_identity": expected_record["runtime_identity"],
    }
    for key, expected in comparisons.items():
        if observed.get(key) != expected:
            differences.append(key)
    if differences:
        return differences, observed
    try:
        result = _execute_process([*_runner_base_command(), "plan"])
        plan = _validate_dry_plan(result)
        observed["dry_plan"] = plan
        observed["dry_plan_stdout_sha256"] = sha256_bytes(result.stdout)
    except CampaignError as error:
        observed["dry_plan_error"] = str(error)
        differences.append("dry_plan_execution")
        return differences, observed
    if (
        observed["dry_plan_stdout_sha256"]
        != expected_bindings["dry_plan_stdout_sha256"]
        or observed["dry_plan"]["plan_sha256"]
        != expected_bindings["dry_plan_sha256"]
    ):
        differences.append("dry_plan")
    return differences, observed


def _poison_record(
    *,
    preflight: Mapping[str, Any],
    differences: Sequence[str],
    observed: Mapping[str, Any],
) -> dict[str, Any]:
    driver_sha = observed.get(
        "driver_source_sha256",
        preflight["record"]["bindings"]["driver_source_sha256"],
    )
    return {
        "differences": list(differences),
        "driver_source_sha256": driver_sha,
        "observed_context": dict(observed),
        "preflight_record_sha256": preflight["record_sha256"],
        "schema": POISON_SCHEMA,
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "status": "campaign-permanently-poisoned-by-context-drift",
        "version": VERSION,
    }


def _record_context_poison(
    root: Path,
    *,
    preflight: Mapping[str, Any],
    differences: Sequence[str],
    observed: Mapping[str, Any],
) -> None:
    try:
        _publish_no_clobber(
            root / "lifecycle" / "poison.json",
            _envelope(
                _poison_record(
                    preflight=preflight,
                    differences=differences,
                    observed=observed,
                )
            ),
        )
    except CampaignError:
        if not (root / "lifecycle" / "poison.json").exists():
            raise


def execute_bounded(
    path: Path,
    *,
    mode: str,
    ordinals: Sequence[int],
) -> dict[str, Any]:
    """Launch one sentinel or <=16-cell range under append-only custody."""

    root = _campaign_root(path)
    _validate_campaign_layout(root)
    preflight = _load_preflight(root)
    sequence, _referenced = _audit_receipts(root, preflight)
    differences, observed = _context_differences(preflight)
    if differences:
        _record_context_poison(
            root,
            preflight=preflight,
            differences=differences,
            observed=observed,
        )
        raise CampaignError(
            "campaign context drifted and is permanently poisoned: "
            + ",".join(differences)
        )
    selected = _validate_selection(mode, ordinals)
    shard_directory = root / "shards"
    command = _runner_command(mode, selected, shard_directory)
    preexisting = _existing_selected_shards(
        shard_directory,
        selected,
        runner_source_sha256=preflight["record"]["bindings"][
            "runner_source_sha256"
        ],
    )
    start = _envelope(
        _start_record(
            sequence=sequence,
            mode=mode,
            ordinals=selected,
            command=command,
            preflight=preflight,
            preexisting_shards=preexisting,
        )
    )
    start_path = (
        root / "lifecycle" / f"invocation-{sequence:06d}-start.json"
    )
    _publish_no_clobber(start_path, start)
    result: ProcessResult | None = None
    try:
        result = _execute_process(command)
        if result.returncode != 0:
            abort = _envelope(
                _abort_record(
                    sequence=sequence,
                    start=start,
                    reason="runner-nonzero-exit",
                    result=result,
                )
            )
            _publish_no_clobber(
                root
                / "lifecycle"
                / f"invocation-{sequence:06d}-abort.json",
                abort,
            )
            raise CampaignError(
                "runner failed; abort receipt permanently poisoned campaign"
            )
        try:
            stdout, shard_bindings = _validate_runner_success(
                result,
                ordinals=selected,
                shard_directory=shard_directory,
                start_record=start["record"],
                runner_source_sha256=preflight["record"]["bindings"][
                    "runner_source_sha256"
                ],
            )
        except CampaignError:
            abort = _envelope(
                _abort_record(
                    sequence=sequence,
                    start=start,
                    reason="invalid-exit-zero-runner-output-or-shards",
                    result=result,
                )
            )
            _publish_no_clobber(
                root
                / "lifecycle"
                / f"invocation-{sequence:06d}-abort.json",
                abort,
            )
            raise
        completion = _envelope(
            _completion_record(
                sequence=sequence,
                start=start,
                result=result,
                stdout=stdout,
                shards=shard_bindings,
            )
        )
        completion_path = (
            root
            / "lifecycle"
            / f"invocation-{sequence:06d}-completion.json"
        )
        _publish_no_clobber(completion_path, completion)
        return {
            "campaign_root": str(root),
            "completion_record_sha256": completion["record_sha256"],
            "selected_ordinals": list(selected),
            "sequence": sequence,
            "status": "bounded-campaign-invocation-completed",
        }
    except (KeyboardInterrupt, SystemExit):
        # Deliberately leave the already-durable unmatched start.  A later
        # invocation will refuse this campaign permanently.
        raise
    except CampaignError:
        raise
    except Exception as error:
        abort = _envelope(
            _abort_record(
                sequence=sequence,
                start=start,
                reason=f"driver-exception:{type(error).__module__}.{type(error).__name__}",
                result=result,
            )
        )
        _publish_no_clobber(
            root / "lifecycle" / f"invocation-{sequence:06d}-abort.json",
            abort,
        )
        raise CampaignError(
            "driver failure produced a permanent abort receipt"
        ) from error


def execute_sentinel(path: Path) -> dict[str, Any]:
    return execute_bounded(
        path,
        mode="sentinel",
        ordinals=EXPECTED_SENTINEL_ORDINALS,
    )


def execute_range(path: Path, start: int, end: int) -> dict[str, Any]:
    if type(start) is not int or type(end) is not int or end < start:
        raise CampaignError("range endpoints must be increasing integers")
    return execute_bounded(
        path,
        mode="range",
        ordinals=tuple(range(start, end + 1)),
    )


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Initialize or execute an append-only Experiment017 campaign. "
            "No unbounded/full execution command exists."
        )
    )
    commands = parser.add_subparsers(dest="command", required=True)
    initialize = commands.add_parser(
        "initialize",
        help="create one new campaign root after a dry preflight",
    )
    initialize.add_argument("--campaign-root", required=True, type=Path)
    sentinel = commands.add_parser(
        "sentinel",
        help="run exactly the eight frozen sentinel ordinals",
    )
    sentinel.add_argument("--campaign-root", required=True, type=Path)
    bounded_range = commands.add_parser(
        "range",
        help="run one inclusive contiguous range of at most sixteen ordinals",
    )
    bounded_range.add_argument("--campaign-root", required=True, type=Path)
    bounded_range.add_argument("--start-ordinal", required=True, type=int)
    bounded_range.add_argument("--end-ordinal", required=True, type=int)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        if arguments.command == "initialize":
            result = initialize_campaign(arguments.campaign_root)
        elif arguments.command == "sentinel":
            result = execute_sentinel(arguments.campaign_root)
        else:
            result = execute_range(
                arguments.campaign_root,
                arguments.start_ordinal,
                arguments.end_ordinal,
            )
        sys.stdout.write(canonical_json_bytes(result).decode("ascii"))
        return 0
    except (CampaignError, OSError, subprocess.SubprocessError) as error:
        sys.stderr.write(f"primary-sham campaign driver failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
