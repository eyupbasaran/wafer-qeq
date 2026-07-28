#!/usr/bin/env python3
"""Append-only privacy-safe v2 lifecycle driver for Experiment 017 campaigns.

Each campaign root is bound to exactly one explicit causal design.  Before any
campaign mutation, initialization verifies the common outcome-free execution
package-v2 and the causal runner-v2 source-bound dry plan.  Later range launches
repeat those verifications and require byte-identical context.

Only inclusive contiguous ranges of one through sixteen ordinals are exposed.
There is deliberately no sentinel, outcome-selected, unbounded, or full-plan
execution path.  One immutable start receipt precedes every runner launch.
Completion, abort, and poison receipts are canonical, self-hashed, and
published without clobbering.  A complete audit is available only after the
exact registered denominator is present under lifecycle custody.

This module never imports a causal optimizer or runner module.  It also never
reads private Campaign-A diagnostics, receipts, shards, or the superseded v1
protocol.  Initialization and tests execute no causal outcome.  Receipt
self-hashes establish integrity, not authenticity, and no timing value is
recorded or made evidence eligible.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
from types import ModuleType
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DRIVER_PATH = Path(__file__).resolve()
RUNNER_PATH = ROOT / "tools" / "run_experiment017_primary_sham_causal_followups_v2.py"
PACKAGE_VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_causal_execution_package_v2.py"
)
SHARD_VALIDATOR_PATH = (
    ROOT / "tools" / "verify_experiment017_primary_sham_causal_shards_v2.py"
)
PACKAGE_RECEIPT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "primary_sham_causal_execution_package_v2.json"
)

PROTOCOL_FILE_SHA256 = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
PROTOCOL_SHA256 = "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
PROTOCOL_RECEIPT_FILE_SHA256 = (
    "ab95aca4cd211906a3afae074596fd69c83cb2ad15247b7a3b0a28a74d9dd656"
)
MASKED_GATE_IDENTITY_SHA256 = (
    "4633429a7cc95250c46ddbd94eaa7b90895253b748027a6d152a869e5fcc8b5c"
)
MASKED_PREFLIGHT_SCHEMA = (
    "waferqeq.experiment017-masked-execution-outcome-blind-preflight"
)
MASKED_PREFLIGHT_STATUS = (
    "privacy-safe-outcome-blind-masked-execution-preflight-v2-verified"
)
MASKED_READINESS_STATUS = "masked-execution-preflight-v2-ready-outcomes-unobserved"
MASKED_PREFLIGHT_RELATIVE_PATH = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_masked_execution_preflight_v2.json"
)
MASKED_EXECUTION_ZERO_CENSUS = {
    "certifier_invocation_count": 0,
    "frozen_masked_outcome_count": 0,
    "gate_evaluation_count": 0,
    "gate_instantiation_count": 0,
    "masked_producer_invocation_count": 0,
    "solver_invocation_count": 0,
}

DESIGN_S = "S-restricted-fixed-state-mechanism"
DESIGN_M = "M-masked-main-vs-sham-production-causality"
DESIGN_L = "L-legacy-only-candidate-augmentation-control"
DESIGN_L_NEW_SHAM = "L-matched-new-sham-enabled-counterpart"
DESIGN_ORDER = (
    DESIGN_S,
    DESIGN_M,
    DESIGN_L,
    DESIGN_L_NEW_SHAM,
)
DESIGN_FILE_PREFIX = {
    DESIGN_S: "s-restricted-fixed-state",
    DESIGN_M: "m-masked-main-vs-sham",
    DESIGN_L: "l-legacy-only",
    DESIGN_L_NEW_SHAM: "l-matched-new-sham",
}
PROTOCOL_DESIGN_KEY = {
    DESIGN_S: "restricted_four_state_sham",
    DESIGN_M: "masked_main_vs_sham_optimizer_intervention",
    DESIGN_L: "legacy_main_optimizer_comparator",
    DESIGN_L_NEW_SHAM: "legacy_main_optimizer_comparator",
}
EXECUTION_STATUS = {
    DESIGN_S: "implemented",
    DESIGN_M: "implemented-source-bound-outcome-blind-preflight-required",
    DESIGN_L: "implemented",
    DESIGN_L_NEW_SHAM: "implemented-new-execution-only",
}
CELL_COUNTS = {
    DESIGN_S: 1120,
    DESIGN_M: 1120,
    DESIGN_L: 560,
    DESIGN_L_NEW_SHAM: 560,
}
PLAN_SHA256 = {
    DESIGN_S: ("7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"),
    DESIGN_M: ("fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"),
    DESIGN_L: ("1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"),
    DESIGN_L_NEW_SHAM: (
        "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
    ),
}

REQUIRED_PROCESS_ENVIRONMENT = {
    "BLIS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "PYTHONHASHSEED": "0",
    "VECLIB_MAXIMUM_THREADS": "1",
}
DETERMINISTIC_SOLVER_OPTIONS = {
    "parallel": "off",
    "random_seed": 0,
    "threads": 1,
}
CLAIM_BOUNDARY = {
    "chemistry_relevance_verified": False,
    "compiler_execution_verified": False,
    "csl_generated_or_compiled": False,
    "device_ir_lowering_is_synthetic_structural_only": True,
    "device_legality_verified": False,
    "evidence_eligible": False,
    "fabric_simulator_execution_verified": False,
    "local_synthetic_development_only": True,
    "physical_wse3_execution_verified": False,
    "runtime_execution_verified": False,
    "self_hash_establishes_cryptographic_authenticity": False,
    "scientific_wall_time_or_throughput_eligible": False,
    "wse3_behavior_or_performance_claimed": False,
}
PAIR_CUSTODY = {
    "known_prior_campaign_a_sentinel_ordinals": [
        0,
        1,
        78,
        79,
        146,
        147,
        204,
        205,
    ],
    "matched_counterpart_must_be_newly_executed_under_this_exact_closure": True,
    "prior_campaign_a_shards_eligible_as_future_same_source_pairs": False,
    "prior_campaign_a_shards_read_or_reused_by_this_runner": False,
    "prior_campaign_a_wall_time_eligible": False,
}
RUNNER_MODES = [
    {
        "cell_count": CELL_COUNTS[design_id],
        "design_id": design_id,
        "execution_status": EXECUTION_STATUS[design_id],
        "plan_sha256": PLAN_SHA256[design_id],
        "protocol_design_key": PROTOCOL_DESIGN_KEY[design_id],
        "verified_plan_cell_count": CELL_COUNTS[design_id],
    }
    for design_id in DESIGN_ORDER
]

PACKAGE_RECEIPT_SCHEMA = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-seal"
)
PACKAGE_VERIFICATION_SCHEMA = (
    "waferqeq.experiment017-primary-sham-causal-execution-package-verification"
)
PACKAGE_VERIFICATION_CHECKS = {
    "canonical_receipt_authenticated": True,
    "deterministic_environment_bound": True,
    "external_github_anchor_verified": True,
    "mint_time_zero_outcome_census_authenticated": True,
    "phase3_sources_match": True,
    "protocol_and_protocol_m_receipts_match": True,
    "receipt_self_hash_cycle_absent": True,
    "runner_dry_plan_byte_stable": True,
    "runner_execution_source_closure_match": True,
    "complete_c0_source_custody_verified": True,
    "receipt_only_c1_transition_verified": True,
}

RUNNER_SHARD_SCHEMA = (
    "waferqeq.experiment017-primary-sham-causal-followup-outcome-shard"
)
PREFLIGHT_SCHEMA = "waferqeq.experiment017-primary-sham-causal-campaign-preflight"
START_SCHEMA = "waferqeq.experiment017-primary-sham-causal-campaign-start"
COMPLETION_SCHEMA = "waferqeq.experiment017-primary-sham-causal-campaign-completion"
ABORT_SCHEMA = "waferqeq.experiment017-primary-sham-causal-campaign-abort"
POISON_SCHEMA = "waferqeq.experiment017-primary-sham-causal-campaign-poison"
VERSION = 2
ENVELOPE_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"
SELF_HASH_SCOPE = "integrity-not-authenticity-v1"
SOURCE_CLOSURE_SCOPE = (
    "sha256-of-canonical-causal-execution-source-files-and-runtime-environment-v2"
)
DISCLOSURE_RELATIVE_PATH = (
    "experiments/017_a2_critical_pair_development/"
    "campaign_a_administrative_custody_disclosure_v1.json"
)
DISCLOSURE_FILE_SHA256 = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
PRIVATE_SOURCE_SUFFIXES = (
    "primary_sham_causal_followup_protocol_" + "v1.json",
    "primary_sham_causal_followup_protocol_verification_" + "v1.json",
)
KNOWN_PRIVATE_SOURCE_PATHS = frozenset(
    {
        ("docs/hardware/" + "EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md"),
        (
            "docs/paper/"
            + "EXPERIMENT017_PRIMARY_SHAM_CAUSAL_FOLLOWUP_ROADMAP_V1_"
            + "2026-07-27.md"
        ),
        (
            "experiments/009_exact_schedule_oracle/evidence/"
            + "m4-fixed-tree-19/controller.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            + "hardware_contract_closure_plan_"
            + "v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            + "primary_sham_causal_followup_protocol_"
            + "v1.json"
        ),
        "tools/build_experiment017_primary_sham_causal_followup_protocol_" + "v1.py",
        "tools/verify_experiment017_primary_sham_causal_followup_protocol_" + "v1.py",
    }
)
MAX_RANGE_CELLS = 16
MAX_RECEIPT_BYTES = 8 * 1024 * 1024
MAX_RUNNER_STDOUT_BYTES = 16 * 1024 * 1024
MAX_RUNNER_STDERR_BYTES = 8 * 1024 * 1024
MAX_SHARD_BYTES = 64 * 1024 * 1024
VERIFICATION_TIMEOUT_SECONDS = 15 * 60
RUNNER_RANGE_TIMEOUT_SECONDS = 72 * 60 * 60
MAX_JSON_DEPTH = 128
MAX_JSON_NODES = 3_000_000
MAX_INTEGER_DIGITS = 32
STAGE_STATUS_VALUES = {"passed", "failed", "not-attempted"}
OUTCOME_STATUS_VALUES = {"censored", "completed", "failed", "inconclusive"}

NONCLAIMS = {
    "campaign_receipt_self_hash_establishes_authenticity": False,
    "campaign_receipts_make_outputs_evidence_eligible": False,
    "complete_denominator_implies_all_stages_passed": False,
    "initialization_executes_causal_outcomes": False,
    "prior_campaign_a_timing_or_shards_reused": False,
    "scientific_wall_time_or_throughput_eligible": False,
    "sentinel_or_outcome_based_selection_allowed": False,
    "wse3_or_fabric_behavior_verified": False,
}
ALLOWED_EXECUTION = {
    "commands": ["range"],
    "explicit_design_id_required": True,
    "full_or_unbounded_command_available": False,
    "inclusive_contiguous_range_only": True,
    "inclusive_range_maximum_cell_count": MAX_RANGE_CELLS,
    "sentinel_or_outcome_based_selection_available": False,
}
APPEND_ONLY_POLICY = {
    "abort_permanently_poisons_campaign": True,
    "committed_receipt_or_shard_may_be_deleted_or_replaced": False,
    "context_drift_permanently_poisons_campaign": True,
    "context_reverification_failure_permanently_poisons_campaign": True,
    "foreign_file_or_symlink_fails_closed": True,
    "unmatched_start_permanently_poisons_campaign": True,
}

_RECEIPT_NAME = re.compile(
    r"invocation-(?P<sequence>[0-9]{6})-"
    r"(?P<kind>start|completion|abort)\.json"
)
_HEX_SHA256 = re.compile(r"[0-9a-f]{64}")
_HEX_SHA1 = re.compile(r"[0-9a-f]{40}")
_GITHUB_REPOSITORY_URL = re.compile(
    r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.git"
)
_SHARD_VALIDATOR_CACHE: tuple[str, ModuleType, object] | None = None


class CampaignError(ValueError):
    """Raised when a causal campaign cannot safely initialize or continue."""


@dataclass(frozen=True)
class ProcessResult:
    """Bounded byte result from one isolated subprocess."""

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


def _is_sha256(value: object) -> bool:
    return type(value) is str and _HEX_SHA256.fullmatch(value) is not None


def _is_git_oid(value: object, object_format: object) -> bool:
    if type(value) is not str:
        return False
    if object_format == "sha1":
        return _HEX_SHA1.fullmatch(value) is not None
    if object_format == "sha256":
        return _HEX_SHA256.fullmatch(value) is not None
    return False


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise CampaignError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _bounded_integer(text: str) -> int:
    if len(text.lstrip("-")) > MAX_INTEGER_DIGITS:
        raise CampaignError("JSON integer exceeds the digit limit")
    return int(text)


def _reject_float(_text: str) -> float:
    raise CampaignError("JSON floating-point values are forbidden")


def _reject_constant(_text: str) -> object:
    raise CampaignError("non-finite JSON values are forbidden")


def _node_count_and_depth(
    value: object,
    depth: int = 1,
) -> tuple[int, int]:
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
        raise CampaignError(
            "subprocess stdout must be canonical JSON without whitespace"
        )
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


def _read_regular(path: Path, *, byte_limit: int) -> bytes:
    try:
        initial = path.lstat()
    except OSError as error:
        raise CampaignError(f"required file is unavailable: {path}") from error
    if stat.S_ISLNK(initial.st_mode) or not stat.S_ISREG(initial.st_mode):
        raise CampaignError(f"required path is not a regular file: {path}")
    if initial.st_size < 1 or initial.st_size > byte_limit:
        raise CampaignError(f"required file violates byte limits: {path}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = -1
    try:
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        identity = (opened.st_dev, opened.st_ino)
        if (
            not stat.S_ISREG(opened.st_mode)
            or (initial.st_dev, initial.st_ino) != identity
            or opened.st_size < 1
            or opened.st_size > byte_limit
        ):
            raise CampaignError(f"required file changed while opening: {path}")
        with os.fdopen(descriptor, "rb", closefd=True) as stream:
            descriptor = -1
            raw = stream.read(byte_limit + 1)
            after = os.fstat(stream.fileno())
    except OSError as error:
        raise CampaignError(f"required file could not be read: {path}") from error
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    try:
        final = path.lstat()
    except OSError as error:
        raise CampaignError(
            f"required file changed while being read: {path}"
        ) from error
    if (
        len(raw) > byte_limit
        or stat.S_ISLNK(final.st_mode)
        or (final.st_dev, final.st_ino) != identity
        or after.st_size != opened.st_size
        or after.st_mtime_ns != opened.st_mtime_ns
        or final.st_size != opened.st_size
        or final.st_mtime_ns != opened.st_mtime_ns
        or len(raw) != after.st_size
    ):
        raise CampaignError(f"required file changed while being read: {path}")
    return raw


def _sha256_regular(
    path: Path,
    *,
    byte_limit: int = MAX_SHARD_BYTES,
) -> str:
    return sha256_bytes(_read_regular(path, byte_limit=byte_limit))


def _load_shard_validator(
    expected_source_sha256: str,
) -> tuple[ModuleType, object]:
    """Load exactly the package-bound independent validator and frozen catalog."""

    global _SHARD_VALIDATOR_CACHE
    if not _is_sha256(expected_source_sha256):
        raise CampaignError("invalid independent shard-validator source binding")
    source = _read_regular(
        SHARD_VALIDATOR_PATH,
        byte_limit=MAX_RECEIPT_BYTES,
    )
    if sha256_bytes(source) != expected_source_sha256:
        raise CampaignError("independent shard-validator source changed")
    cached = _SHARD_VALIDATOR_CACHE
    if cached is not None and cached[0] == expected_source_sha256:
        return cached[1], cached[2]

    module_name = (
        "_waferqeq_experiment017_causal_shards_v2_" + expected_source_sha256[:16]
    )
    module = ModuleType(module_name)
    module.__file__ = str(SHARD_VALIDATOR_PATH)
    module.__package__ = ""
    previous = sys.modules.get(module_name)
    sys.modules[module_name] = module
    try:
        code = compile(
            source,
            str(SHARD_VALIDATOR_PATH),
            "exec",
            dont_inherit=True,
            optimize=0,
        )
        exec(code, module.__dict__)
        required = (
            "CausalShardValidationError",
            "FrozenCellCatalog",
            "load_frozen_cell_catalog",
            "validate_shard_bytes",
        )
        if any(not hasattr(module, name) for name in required):
            raise CampaignError("independent shard-validator API is incomplete")
        error_type = module.CausalShardValidationError
        if not isinstance(error_type, type) or not issubclass(error_type, Exception):
            raise CampaignError("independent shard-validator error API changed")
        if tuple(module.DESIGN_ORDER) != DESIGN_ORDER:
            raise CampaignError("independent shard-validator design order changed")
        catalog = module.load_frozen_cell_catalog()
        if not isinstance(catalog, module.FrozenCellCatalog):
            raise CampaignError("independent shard-validator catalog type changed")
        if (
            _read_regular(
                SHARD_VALIDATOR_PATH,
                byte_limit=MAX_RECEIPT_BYTES,
            )
            != source
        ):
            raise CampaignError(
                "independent shard-validator source changed while loading"
            )
    except CampaignError:
        if previous is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous
        raise
    except Exception as error:
        if previous is None:
            sys.modules.pop(module_name, None)
        else:
            sys.modules[module_name] = previous
        raise CampaignError(
            "independent shard-validator could not load its frozen catalog"
        ) from error
    _SHARD_VALIDATOR_CACHE = (expected_source_sha256, module, catalog)
    return module, catalog


def _validate_shard_bytes_independently(
    raw: bytes,
    *,
    design_id: str,
    ordinal: int,
    execution_source_closure: Mapping[str, Any],
    validator_source_sha256: str,
) -> dict[str, Any]:
    module, catalog = _load_shard_validator(validator_source_sha256)
    try:
        value = module.validate_shard_bytes(
            raw,
            design_id=design_id,
            ordinal=ordinal,
            expected_execution_source_closure=execution_source_closure,
            catalog=catalog,
        )
    except module.CausalShardValidationError as error:
        raise CampaignError(
            f"independent causal shard validation failed: {error}"
        ) from error
    except Exception as error:
        raise CampaignError(
            "independent causal shard validator failed closed"
        ) from error
    if type(value) is not dict:
        raise CampaignError("independent causal shard validator returned invalid data")
    return value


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
        raise CampaignError(
            f"no-clobber receipt publication failed: {error}"
        ) from error
    finally:
        if stage is not None:
            try:
                stage.unlink()
            except FileNotFoundError:
                pass


def _required_environment() -> dict[str, str | None]:
    return {key: os.environ.get(key) for key in sorted(REQUIRED_PROCESS_ENVIRONMENT)}


def _runtime_identity() -> dict[str, str]:
    return {
        "python_executable": os.path.normcase(os.path.abspath(sys.executable)),
        "python_implementation": sys.implementation.name,
        "python_version": (
            f"{sys.version_info.major}.{sys.version_info.minor}."
            f"{sys.version_info.micro}"
        ),
    }


def _execute_process(arguments: Sequence[str]) -> ProcessResult:
    """Execute one isolated subprocess with bounded disk-backed output."""

    command = tuple(arguments)
    if not command or not all(type(item) is str and item for item in command):
        raise CampaignError("subprocess command is invalid")
    timeout_seconds = (
        RUNNER_RANGE_TIMEOUT_SECONDS
        if "run" in command
        else VERIFICATION_TIMEOUT_SECONDS
    )
    try:
        with (
            tempfile.TemporaryFile() as stdout_file,
            tempfile.TemporaryFile() as stderr_file,
        ):
            completed = subprocess.run(
                command,
                cwd=ROOT,
                env=os.environ.copy(),
                stdin=subprocess.DEVNULL,
                stdout=stdout_file,
                stderr=stderr_file,
                check=False,
                timeout=timeout_seconds,
            )
            stdout_size = os.fstat(stdout_file.fileno()).st_size
            stderr_size = os.fstat(stderr_file.fileno()).st_size
            if (
                stdout_size > MAX_RUNNER_STDOUT_BYTES
                or stderr_size > MAX_RUNNER_STDERR_BYTES
            ):
                raise CampaignError("subprocess output exceeds custody limits")
            stdout_file.seek(0)
            stderr_file.seek(0)
            stdout = stdout_file.read(MAX_RUNNER_STDOUT_BYTES + 1)
            stderr = stderr_file.read(MAX_RUNNER_STDERR_BYTES + 1)
    except subprocess.TimeoutExpired as error:
        raise CampaignError(
            f"verification or runner subprocess exceeded {timeout_seconds} seconds"
        ) from error
    except OSError as error:
        raise CampaignError(
            f"verification or runner subprocess could not launch: {error}"
        ) from error
    if (
        len(stdout) != stdout_size
        or len(stderr) != stderr_size
        or len(stdout) > MAX_RUNNER_STDOUT_BYTES
        or len(stderr) > MAX_RUNNER_STDERR_BYTES
    ):
        raise CampaignError("subprocess output changed or exceeds custody limits")
    return ProcessResult(
        returncode=completed.returncode,
        stdout=stdout,
        stderr=stderr,
    )


def _runner_base_command() -> list[str]:
    return [sys.executable, "-I", str(RUNNER_PATH)]


def _package_verifier_command() -> list[str]:
    return [
        sys.executable,
        "-I",
        str(PACKAGE_VERIFIER_PATH),
        "--receipt",
        str(PACKAGE_RECEIPT_PATH),
    ]


def _validate_runtime_environment(value: object) -> dict[str, Any]:
    expected_keys = {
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
    }
    if type(value) is not dict or set(value) != expected_keys:
        raise CampaignError("runner runtime-environment fields changed")
    environment = dict(value)
    body = dict(environment)
    observed_sha256 = body.pop("environment_sha256")
    scalar_keys = expected_keys - {
        "deterministic_process_environment",
        "deterministic_solver_options",
        "environment_sha256",
        "version",
    }
    if (
        environment["deterministic_process_environment"] != REQUIRED_PROCESS_ENVIRONMENT
        or environment["deterministic_solver_options"] != DETERMINISTIC_SOLVER_OPTIONS
        or environment["schema"] != "waferqeq.deterministic-runtime-environment"
        or environment["version"] != 2
        or environment["scipy_solver_api"] != "scipy.optimize.milp"
        or any(
            type(environment[key]) is not str or not environment[key]
            for key in scalar_keys
        )
        or observed_sha256 != sha256_record(body)
    ):
        raise CampaignError("runner deterministic runtime binding changed")
    return environment


def _validate_execution_source_closure(
    value: object,
    *,
    runner_source_sha256: str,
) -> dict[str, Any]:
    expected_keys = {
        "closure_sha256",
        "closure_sha256_scope",
        "file_count",
        "files",
        "runtime_environment",
    }
    if type(value) is not dict or set(value) != expected_keys:
        raise CampaignError("runner execution-source closure fields changed")
    closure = dict(value)
    files = closure["files"]
    if type(files) is not list or not files or closure["file_count"] != len(files):
        raise CampaignError("runner source-closure denominator changed")
    paths: list[str] = []
    runner_bindings = []
    for source in files:
        if (
            type(source) is not dict
            or set(source) != {"byte_count", "path", "sha256"}
            or type(source["byte_count"]) is not int
            or source["byte_count"] < 1
            or type(source["path"]) is not str
            or not source["path"]
            or not _is_sha256(source["sha256"])
        ):
            raise CampaignError("runner source-closure file binding changed")
        pure = PurePosixPath(source["path"])
        if (
            pure.is_absolute()
            or source["path"] != pure.as_posix()
            or "\\" in source["path"]
            or ":" in pure.parts[0]
            or any(part in {"", ".", ".."} for part in pure.parts)
        ):
            raise CampaignError("runner source-closure path is unsafe")
        paths.append(source["path"])
        if (
            source["path"]
            == "tools/run_experiment017_primary_sham_causal_followups_v2.py"
        ):
            runner_bindings.append(source)
    if paths.count(DISCLOSURE_RELATIVE_PATH) != 1:
        raise CampaignError(
            "runner source closure lacks the unique sanitized disclosure"
        )
    disclosure = files[paths.index(DISCLOSURE_RELATIVE_PATH)]
    if disclosure["sha256"] != DISCLOSURE_FILE_SHA256:
        raise CampaignError("runner sanitized disclosure binding changed")
    if any(
        path.startswith("diagnostics/")
        or path in KNOWN_PRIVATE_SOURCE_PATHS
        or any(path.endswith(suffix) for suffix in PRIVATE_SOURCE_SUFFIXES)
        for path in paths
    ):
        raise CampaignError("runner source closure contains a private path")
    runtime_environment = _validate_runtime_environment(closure["runtime_environment"])
    payload = {
        "files": files,
        "runtime_environment": runtime_environment,
    }
    if (
        paths != sorted(paths)
        or len(paths) != len(set(paths))
        or len(runner_bindings) != 1
        or runner_bindings[0]["sha256"] != runner_source_sha256
        or closure["closure_sha256_scope"] != SOURCE_CLOSURE_SCOPE
        or closure["closure_sha256"] != sha256_record(payload)
    ):
        raise CampaignError("runner source-closure identity changed")
    return closure


def _validate_masked_readiness(value: object) -> dict[str, Any]:
    expected_keys = {
        "execution_census",
        "gate_identity_sha256",
        "outcomes_observed",
        "receipt_file_sha256",
        "record_sha256",
        "source_binding_sha256",
        "status",
        "validated_spec_template_count",
    }
    if (
        type(value) is not dict
        or set(value) != expected_keys
        or value.get("execution_census") != MASKED_EXECUTION_ZERO_CENSUS
        or value.get("gate_identity_sha256") != MASKED_GATE_IDENTITY_SHA256
        or value.get("outcomes_observed") is not False
        or not _is_sha256(value.get("receipt_file_sha256"))
        or not _is_sha256(value.get("record_sha256"))
        or not _is_sha256(value.get("source_binding_sha256"))
        or value.get("status") != MASKED_READINESS_STATUS
        or value.get("validated_spec_template_count") != CELL_COUNTS[DESIGN_M]
    ):
        raise CampaignError("runner masked-execution readiness contract changed")
    return dict(value)


def _package_masked_readiness(receipt: Mapping[str, Any]) -> dict[str, Any]:
    record = receipt.get("record")
    summary = (
        record.get("protocol_m_preflight_receipt") if type(record) is dict else None
    )
    expected_keys = {
        "execution_census",
        "file_byte_count",
        "file_sha256",
        "gate_identity_sha256",
        "masked_plan_sha256",
        "path",
        "record_sha256",
        "schema",
        "source_binding_file_count",
        "source_binding_sha256",
        "status",
        "validated_spec_template_count",
        "version",
    }
    if (
        type(summary) is not dict
        or set(summary) != expected_keys
        or type(summary.get("file_byte_count")) is not int
        or summary["file_byte_count"] < 1
        or not _is_sha256(summary.get("file_sha256"))
        or not _is_sha256(summary.get("record_sha256"))
        or summary.get("path") != MASKED_PREFLIGHT_RELATIVE_PATH
        or summary.get("schema") != MASKED_PREFLIGHT_SCHEMA
        or summary.get("status") != MASKED_PREFLIGHT_STATUS
        or summary.get("version") != VERSION
        or summary.get("execution_census") != MASKED_EXECUTION_ZERO_CENSUS
        or type(summary.get("source_binding_file_count")) is not int
        or summary["source_binding_file_count"] < 1
        or not _is_sha256(summary.get("source_binding_sha256"))
        or summary.get("gate_identity_sha256") != MASKED_GATE_IDENTITY_SHA256
        or summary.get("validated_spec_template_count") != CELL_COUNTS[DESIGN_M]
        or summary.get("masked_plan_sha256") != PLAN_SHA256[DESIGN_M]
    ):
        raise CampaignError("package Protocol-M preflight receipt projection changed")
    return _validate_masked_readiness(
        {
            "execution_census": dict(summary["execution_census"]),
            "gate_identity_sha256": summary["gate_identity_sha256"],
            "outcomes_observed": False,
            "receipt_file_sha256": summary["file_sha256"],
            "record_sha256": summary["record_sha256"],
            "source_binding_sha256": summary["source_binding_sha256"],
            "status": MASKED_READINESS_STATUS,
            "validated_spec_template_count": summary["validated_spec_template_count"],
        }
    )


def _validate_dry_plan(
    result: ProcessResult,
    *,
    runner_source_sha256: str,
    expected_masked_readiness: Mapping[str, Any],
) -> dict[str, Any]:
    if result.returncode != 0 or result.stderr != b"":
        raise CampaignError("runner dry plan did not exit cleanly")
    value = _parse_canonical(
        result.stdout,
        trailing_lf=False,
        byte_limit=MAX_RUNNER_STDOUT_BYTES,
    )
    expected_keys = {
        "claim_boundary",
        "execution_modes",
        "execution_source_closure",
        "masked_execution_readiness",
        "pair_custody",
        "protocol_file_sha256",
        "protocol_sha256",
        "status",
    }
    if type(value) is not dict or set(value) != expected_keys:
        raise CampaignError("runner causal dry-plan fields changed")
    readiness = _validate_masked_readiness(value["masked_execution_readiness"])
    expected_readiness = _validate_masked_readiness(dict(expected_masked_readiness))
    if (
        value.get("status") != "causal-followup-dry-plan-verified"
        or value.get("protocol_file_sha256") != PROTOCOL_FILE_SHA256
        or value.get("protocol_sha256") != PROTOCOL_SHA256
        or value.get("execution_modes") != RUNNER_MODES
        or readiness != expected_readiness
        or value.get("claim_boundary") != CLAIM_BOUNDARY
        or value.get("pair_custody") != PAIR_CUSTODY
    ):
        raise CampaignError("runner causal dry-plan contract changed")
    value["execution_source_closure"] = _validate_execution_source_closure(
        value["execution_source_closure"],
        runner_source_sha256=runner_source_sha256,
    )
    return value


def _validate_design_id(design_id: object) -> str:
    if type(design_id) is not str or design_id not in DESIGN_ORDER:
        raise CampaignError("an exact registered causal design_id is required")
    return design_id


def _campaign_root(path: Path) -> Path:
    # Keep the user-supplied path lexical so a terminal campaign-root symlink
    # remains observable to _validate_campaign_layout(). Path.resolve() would
    # erase that custody boundary before the symlink check.
    return Path(os.path.abspath(path.expanduser()))


def _validate_package_receipt(raw: bytes) -> dict[str, Any]:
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
        or value["record"].get("schema") != PACKAGE_RECEIPT_SCHEMA
        or value["record"].get("version") != VERSION
        or value["record"].get("self_hash_security_scope") != SELF_HASH_SCOPE
        or not _is_sha256(value.get("record_sha256"))
        or value["record_sha256"] != sha256_record(value["record"])
    ):
        raise CampaignError("common causal package receipt is invalid")
    return value


def _validate_package_verification(
    result: ProcessResult,
    *,
    receipt_raw: bytes,
    receipt: Mapping[str, Any],
    verifier_source_sha256: str,
) -> dict[str, Any]:
    if result.returncode != 0 or result.stderr != b"":
        raise CampaignError("common causal package verification failed")
    value = _parse_canonical(
        result.stdout,
        trailing_lf=True,
        byte_limit=MAX_RUNNER_STDOUT_BYTES,
    )
    expected_keys = {
        "checks",
        "environment_sha256",
        "external_anchor_file_sha256",
        "external_anchor_record_sha256",
        "external_anchor_verifier_source_sha256",
        "external_github_repository_url",
        "external_github_tag_ref",
        "c0_source_commit_oid",
        "c1_receipt_commit_oid",
        "git_object_format",
        "mint_census_sha256",
        "phase3_source_binding_sha256",
        "receipt_file_sha256",
        "record_sha256",
        "runner_dry_plan_sha256",
        "runner_execution_source_closure_file_count",
        "runner_execution_source_closure_sha256",
        "schema",
        "status",
        "verifier_source_sha256",
        "version",
    }
    sha_keys = {
        "environment_sha256",
        "external_anchor_file_sha256",
        "external_anchor_record_sha256",
        "external_anchor_verifier_source_sha256",
        "mint_census_sha256",
        "phase3_source_binding_sha256",
        "receipt_file_sha256",
        "record_sha256",
        "runner_dry_plan_sha256",
        "runner_execution_source_closure_sha256",
        "verifier_source_sha256",
    }
    if (
        type(value) is not dict
        or set(value) != expected_keys
        or value.get("schema") != PACKAGE_VERIFICATION_SCHEMA
        or value.get("version") != VERSION
        or value.get("status") != "verified-causal-execution-package-source-closure"
        or value.get("checks") != PACKAGE_VERIFICATION_CHECKS
        or any(not _is_sha256(value.get(key)) for key in sha_keys)
        or value.get("git_object_format") not in {"sha1", "sha256"}
        or not _is_git_oid(
            value.get("c0_source_commit_oid"), value.get("git_object_format")
        )
        or not _is_git_oid(
            value.get("c1_receipt_commit_oid"), value.get("git_object_format")
        )
        or value.get("c0_source_commit_oid") == value.get("c1_receipt_commit_oid")
        or type(value.get("external_github_repository_url")) is not str
        or _GITHUB_REPOSITORY_URL.fullmatch(value["external_github_repository_url"])
        is None
        or value.get("external_github_tag_ref")
        != (
            "refs/tags/waferqeq-experiment017-causal-package-v2-"
            + sha256_bytes(receipt_raw)
        )
        or type(value.get("runner_execution_source_closure_file_count")) is not int
        or value["runner_execution_source_closure_file_count"] < 1
        or value.get("receipt_file_sha256") != sha256_bytes(receipt_raw)
        or value.get("record_sha256") != receipt["record_sha256"]
        or value.get("verifier_source_sha256") != verifier_source_sha256
    ):
        raise CampaignError("common causal package verification contract changed")
    return value


def _capture_context() -> dict[str, Any]:
    """Verify the common seal and runner plan, then return exact bindings."""

    driver_source_sha256 = _sha256_regular(
        DRIVER_PATH,
        byte_limit=MAX_RECEIPT_BYTES,
    )
    runner_source_sha256 = _sha256_regular(
        RUNNER_PATH,
        byte_limit=MAX_RECEIPT_BYTES,
    )
    verifier_source_sha256 = _sha256_regular(
        PACKAGE_VERIFIER_PATH,
        byte_limit=MAX_RECEIPT_BYTES,
    )
    shard_validator_source_sha256 = _sha256_regular(
        SHARD_VALIDATOR_PATH,
        byte_limit=MAX_RECEIPT_BYTES,
    )
    receipt_raw = _read_regular(
        PACKAGE_RECEIPT_PATH,
        byte_limit=MAX_RECEIPT_BYTES,
    )
    receipt = _validate_package_receipt(receipt_raw)
    expected_masked_readiness = _package_masked_readiness(receipt)
    package_result = _execute_process(_package_verifier_command())
    package_verification = _validate_package_verification(
        package_result,
        receipt_raw=receipt_raw,
        receipt=receipt,
        verifier_source_sha256=verifier_source_sha256,
    )
    _load_shard_validator(shard_validator_source_sha256)
    if (
        _read_regular(PACKAGE_RECEIPT_PATH, byte_limit=MAX_RECEIPT_BYTES) != receipt_raw
        or _sha256_regular(DRIVER_PATH, byte_limit=MAX_RECEIPT_BYTES)
        != driver_source_sha256
        or _sha256_regular(RUNNER_PATH, byte_limit=MAX_RECEIPT_BYTES)
        != runner_source_sha256
        or _sha256_regular(PACKAGE_VERIFIER_PATH, byte_limit=MAX_RECEIPT_BYTES)
        != verifier_source_sha256
        or _sha256_regular(SHARD_VALIDATOR_PATH, byte_limit=MAX_RECEIPT_BYTES)
        != shard_validator_source_sha256
    ):
        raise CampaignError("common package inputs changed during verification")
    plan_result = _execute_process([*_runner_base_command(), "plan"])
    dry_plan = _validate_dry_plan(
        plan_result,
        runner_source_sha256=runner_source_sha256,
        expected_masked_readiness=expected_masked_readiness,
    )
    closure = dry_plan["execution_source_closure"]
    runtime_environment = closure["runtime_environment"]
    if (
        package_verification["runner_dry_plan_sha256"]
        != sha256_bytes(plan_result.stdout)
        or package_verification["runner_execution_source_closure_sha256"]
        != closure["closure_sha256"]
        or package_verification["runner_execution_source_closure_file_count"]
        != closure["file_count"]
        or package_verification["environment_sha256"]
        != runtime_environment["environment_sha256"]
    ):
        raise CampaignError("package seal and independent runner plan differ")
    return {
        "driver_source_sha256": driver_source_sha256,
        "dry_plan": dry_plan,
        "dry_plan_stdout_sha256": sha256_bytes(plan_result.stdout),
        "package_receipt_file_sha256": sha256_bytes(receipt_raw),
        "package_receipt_record_sha256": receipt["record_sha256"],
        "package_verification": package_verification,
        "package_verification_stdout_sha256": sha256_bytes(package_result.stdout),
        "package_verifier_source_sha256": verifier_source_sha256,
        "required_process_environment": _required_environment(),
        "runner_source_sha256": runner_source_sha256,
        "runtime_identity": _runtime_identity(),
        "shard_validator_source_sha256": shard_validator_source_sha256,
    }


def _validate_initial_context(context: Mapping[str, Any]) -> None:
    if context.get("required_process_environment") != {
        key: value for key, value in sorted(REQUIRED_PROCESS_ENVIRONMENT.items())
    }:
        raise CampaignError("required deterministic process environment is not exact")
    dry_plan = context.get("dry_plan")
    package = context.get("package_verification")
    if type(dry_plan) is not dict or type(package) is not dict:
        raise CampaignError("initial package or dry-plan context is not exact")
    _validate_masked_readiness(dry_plan.get("masked_execution_readiness"))
    if (
        dry_plan.get("execution_modes") != RUNNER_MODES
        or package.get("runner_dry_plan_sha256")
        != context.get("dry_plan_stdout_sha256")
        or package.get("receipt_file_sha256")
        != context.get("package_receipt_file_sha256")
        or package.get("record_sha256") != context.get("package_receipt_record_sha256")
    ):
        raise CampaignError("initial package or dry-plan context is not exact")
    for key in (
        "driver_source_sha256",
        "dry_plan_stdout_sha256",
        "package_receipt_file_sha256",
        "package_receipt_record_sha256",
        "package_verification_stdout_sha256",
        "package_verifier_source_sha256",
        "runner_source_sha256",
        "shard_validator_source_sha256",
    ):
        if not _is_sha256(context.get(key)):
            raise CampaignError(f"invalid source or package binding: {key}")


def _preflight_record(
    root: Path,
    design_id: str,
    context: Mapping[str, Any],
) -> dict[str, Any]:
    dry_plan = context["dry_plan"]
    closure = dry_plan["execution_source_closure"]
    readiness = dry_plan["masked_execution_readiness"]
    package = context["package_verification"]
    return {
        "allowed_execution": ALLOWED_EXECUTION,
        "append_only_policy": APPEND_ONLY_POLICY,
        "bindings": {
            "driver_source_sha256": context["driver_source_sha256"],
            "dry_plan_stdout_sha256": context["dry_plan_stdout_sha256"],
            "execution_source_closure_sha256": closure["closure_sha256"],
            "external_anchor_file_sha256": package["external_anchor_file_sha256"],
            "external_anchor_record_sha256": package["external_anchor_record_sha256"],
            "external_anchor_verifier_source_sha256": package[
                "external_anchor_verifier_source_sha256"
            ],
            "masked_readiness_receipt_file_sha256": readiness["receipt_file_sha256"],
            "masked_readiness_record_sha256": readiness["record_sha256"],
            "masked_readiness_source_binding_sha256": readiness[
                "source_binding_sha256"
            ],
            "package_phase3_source_binding_sha256": package[
                "phase3_source_binding_sha256"
            ],
            "package_receipt_file_sha256": context["package_receipt_file_sha256"],
            "package_receipt_record_sha256": context["package_receipt_record_sha256"],
            "package_verification_stdout_sha256": context[
                "package_verification_stdout_sha256"
            ],
            "package_verifier_source_sha256": context["package_verifier_source_sha256"],
            "protocol_file_sha256": PROTOCOL_FILE_SHA256,
            "protocol_sha256": PROTOCOL_SHA256,
            "protocol_verification_file_sha256": (PROTOCOL_RECEIPT_FILE_SHA256),
            "runner_source_sha256": context["runner_source_sha256"],
            "shard_validator_source_sha256": context["shard_validator_source_sha256"],
        },
        "campaign_root": str(root),
        "design_id": design_id,
        "execution_plan_sha256": PLAN_SHA256[design_id],
        "execution_source_closure": closure,
        "layout": {
            "lifecycle_directory": "lifecycle",
            "shard_directory": "shards",
        },
        "masked_execution_readiness": readiness,
        "nonclaims": NONCLAIMS,
        "package_verification": package,
        "protocol_design_key": PROTOCOL_DESIGN_KEY[design_id],
        "registered_denominator": CELL_COUNTS[design_id],
        "required_process_environment": context["required_process_environment"],
        "runner_claim_boundary": CLAIM_BOUNDARY,
        "runner_dry_plan": dry_plan,
        "runtime_identity": context["runtime_identity"],
        "schema": PREFLIGHT_SCHEMA,
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "shard_file_prefix": DESIGN_FILE_PREFIX[design_id],
        "status": "initialized-before-any-causal-outcome-runner-launch",
        "version": VERSION,
    }


def initialize_campaign(path: Path, design_id: str) -> dict[str, Any]:
    """Create one design-specific root after package and plan verification."""

    selected_design = _validate_design_id(design_id)
    root = _campaign_root(path)
    if os.path.lexists(root):
        raise CampaignError("campaign root must not already exist")
    if not root.parent.is_dir() or root.parent.is_symlink():
        raise CampaignError("campaign parent must be an existing regular directory")
    context = _capture_context()
    _validate_initial_context(context)
    # No campaign path is created before both read-only verifications pass.
    try:
        root.mkdir()
        (root / "shards").mkdir()
        (root / "lifecycle").mkdir()
    except OSError as error:
        raise CampaignError(
            "fresh campaign layout could not be created; use a new root"
        ) from error
    preflight = _envelope(_preflight_record(root, selected_design, context))
    _publish_no_clobber(root / "lifecycle" / "preflight.json", preflight)
    return {
        "campaign_root": str(root),
        "design_id": selected_design,
        "preflight_record_sha256": preflight["record_sha256"],
        "registered_denominator": CELL_COUNTS[selected_design],
        "status": "causal-campaign-initialized",
    }


def _validate_campaign_layout(root: Path) -> None:
    if not root.is_dir() or root.is_symlink():
        raise CampaignError("campaign root is not a regular directory")
    try:
        entries = {path.name: path for path in root.iterdir()}
    except OSError as error:
        raise CampaignError("campaign root inventory could not be read") from error
    expected = {"shards", "lifecycle"}
    if set(entries) != expected:
        raise CampaignError("foreign file or symlink in campaign root")
    for name in sorted(expected):
        path = entries[name]
        if not path.is_dir() or path.is_symlink():
            raise CampaignError(f"campaign {name} path is not a regular directory")


def _load_preflight(root: Path, design_id: str) -> dict[str, Any]:
    selected_design = _validate_design_id(design_id)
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
        "design_id",
        "execution_plan_sha256",
        "execution_source_closure",
        "layout",
        "masked_execution_readiness",
        "nonclaims",
        "package_verification",
        "protocol_design_key",
        "registered_denominator",
        "required_process_environment",
        "runner_claim_boundary",
        "runner_dry_plan",
        "runtime_identity",
        "schema",
        "self_hash_security_scope",
        "shard_file_prefix",
        "status",
        "version",
    }
    bindings = record.get("bindings")
    package = record.get("package_verification")
    closure = record.get("execution_source_closure")
    expected_binding_keys = {
        "driver_source_sha256",
        "dry_plan_stdout_sha256",
        "execution_source_closure_sha256",
        "external_anchor_file_sha256",
        "external_anchor_record_sha256",
        "external_anchor_verifier_source_sha256",
        "masked_readiness_receipt_file_sha256",
        "masked_readiness_record_sha256",
        "masked_readiness_source_binding_sha256",
        "package_phase3_source_binding_sha256",
        "package_receipt_file_sha256",
        "package_receipt_record_sha256",
        "package_verification_stdout_sha256",
        "package_verifier_source_sha256",
        "protocol_file_sha256",
        "protocol_sha256",
        "protocol_verification_file_sha256",
        "runner_source_sha256",
        "shard_validator_source_sha256",
    }
    expected_package_keys = {
        "checks",
        "environment_sha256",
        "external_anchor_file_sha256",
        "external_anchor_record_sha256",
        "external_anchor_verifier_source_sha256",
        "external_github_repository_url",
        "external_github_tag_ref",
        "c0_source_commit_oid",
        "c1_receipt_commit_oid",
        "git_object_format",
        "mint_census_sha256",
        "phase3_source_binding_sha256",
        "receipt_file_sha256",
        "record_sha256",
        "runner_dry_plan_sha256",
        "runner_execution_source_closure_file_count",
        "runner_execution_source_closure_sha256",
        "schema",
        "status",
        "verifier_source_sha256",
        "version",
    }
    if (
        set(record) != expected_keys
        or record.get("allowed_execution") != ALLOWED_EXECUTION
        or record.get("append_only_policy") != APPEND_ONLY_POLICY
        or record.get("status") != "initialized-before-any-causal-outcome-runner-launch"
        or record.get("campaign_root") != str(root)
        or record.get("design_id") != selected_design
        or record.get("execution_plan_sha256") != PLAN_SHA256[selected_design]
        or record.get("registered_denominator") != CELL_COUNTS[selected_design]
        or record.get("protocol_design_key") != PROTOCOL_DESIGN_KEY[selected_design]
        or record.get("shard_file_prefix") != DESIGN_FILE_PREFIX[selected_design]
        or record.get("layout")
        != {
            "lifecycle_directory": "lifecycle",
            "shard_directory": "shards",
        }
        or record.get("nonclaims") != NONCLAIMS
        or record.get("runner_claim_boundary") != CLAIM_BOUNDARY
        or record.get("required_process_environment") != REQUIRED_PROCESS_ENVIRONMENT
        or _validate_masked_readiness(record.get("masked_execution_readiness"))
        != record.get("masked_execution_readiness")
        or type(bindings) is not dict
        or set(bindings) != expected_binding_keys
        or any(not _is_sha256(value) for value in bindings.values())
        or type(package) is not dict
        or set(package) != expected_package_keys
        or package.get("schema") != PACKAGE_VERIFICATION_SCHEMA
        or package.get("version") != VERSION
        or package.get("status") != "verified-causal-execution-package-source-closure"
        or package.get("checks") != PACKAGE_VERIFICATION_CHECKS
        or type(closure) is not dict
        or record.get("runner_dry_plan", {}).get("execution_source_closure") != closure
        or bindings.get("execution_source_closure_sha256")
        != closure.get("closure_sha256")
        or bindings.get("protocol_file_sha256") != PROTOCOL_FILE_SHA256
        or bindings.get("protocol_sha256") != PROTOCOL_SHA256
        or bindings.get("protocol_verification_file_sha256")
        != PROTOCOL_RECEIPT_FILE_SHA256
        or bindings.get("masked_readiness_receipt_file_sha256")
        != record["masked_execution_readiness"]["receipt_file_sha256"]
        or bindings.get("masked_readiness_record_sha256")
        != record["masked_execution_readiness"]["record_sha256"]
        or bindings.get("masked_readiness_source_binding_sha256")
        != record["masked_execution_readiness"]["source_binding_sha256"]
        or package.get("receipt_file_sha256")
        != bindings.get("package_receipt_file_sha256")
        or package.get("record_sha256") != bindings.get("package_receipt_record_sha256")
        or package.get("verifier_source_sha256")
        != bindings.get("package_verifier_source_sha256")
        or package.get("phase3_source_binding_sha256")
        != bindings.get("package_phase3_source_binding_sha256")
        or package.get("external_anchor_file_sha256")
        != bindings.get("external_anchor_file_sha256")
        or package.get("external_anchor_record_sha256")
        != bindings.get("external_anchor_record_sha256")
        or package.get("external_anchor_verifier_source_sha256")
        != bindings.get("external_anchor_verifier_source_sha256")
        or package.get("runner_dry_plan_sha256")
        != bindings.get("dry_plan_stdout_sha256")
        or package.get("runner_execution_source_closure_sha256")
        != closure.get("closure_sha256")
        or package.get("runner_execution_source_closure_file_count")
        != closure.get("file_count")
        or package.get("environment_sha256")
        != closure.get("runtime_environment", {}).get("environment_sha256")
    ):
        raise CampaignError("causal campaign preflight contract changed")
    _validate_execution_source_closure(
        closure,
        runner_source_sha256=bindings["runner_source_sha256"],
    )
    stored_plan = _validate_dry_plan(
        ProcessResult(
            returncode=0,
            stdout=canonical_json_bytes(record["runner_dry_plan"]),
            stderr=b"",
        ),
        runner_source_sha256=bindings["runner_source_sha256"],
        expected_masked_readiness=record["masked_execution_readiness"],
    )
    if (
        stored_plan != record["runner_dry_plan"]
        or sha256_bytes(canonical_json_bytes(stored_plan))
        != bindings["dry_plan_stdout_sha256"]
    ):
        raise CampaignError("stored causal dry plan changed")
    return envelope


def _validate_selection(
    design_id: str,
    ordinals: Sequence[int],
) -> tuple[int, ...]:
    selected_design = _validate_design_id(design_id)
    selected = tuple(ordinals)
    if (
        not selected
        or len(selected) > MAX_RANGE_CELLS
        or any(type(item) is not int for item in selected)
        or selected != tuple(range(selected[0], selected[-1] + 1))
        or selected[0] < 0
        or selected[-1] >= CELL_COUNTS[selected_design]
    ):
        raise CampaignError(
            "selection must be one inclusive contiguous registered range of "
            "at most sixteen ordinals"
        )
    return selected


def _runner_command(
    design_id: str,
    ordinals: Sequence[int],
    shard_directory: Path,
) -> list[str]:
    selected = _validate_selection(design_id, ordinals)
    return [
        *_runner_base_command(),
        "run",
        "--design-id",
        design_id,
        "--output-dir",
        str(shard_directory),
        "--start-ordinal",
        str(selected[0]),
        "--end-ordinal",
        str(selected[-1]),
    ]


def _shard_name(design_id: str, ordinal: int) -> str:
    return f"{DESIGN_FILE_PREFIX[design_id]}-outcome-{ordinal:04d}.json"


def _validate_shard(
    path: Path,
    *,
    ordinal: int,
    preflight: Mapping[str, Any],
) -> dict[str, Any]:
    raw = _read_regular(path, byte_limit=MAX_SHARD_BYTES)
    preflight_record = preflight["record"]
    design_id = preflight_record["design_id"]
    value = _validate_shard_bytes_independently(
        raw,
        design_id=design_id,
        ordinal=ordinal,
        execution_source_closure=preflight_record["execution_source_closure"],
        validator_source_sha256=preflight_record["bindings"][
            "shard_validator_source_sha256"
        ],
    )
    record = value["record"]
    return {
        "file_sha256": sha256_bytes(raw),
        "outcome_status": record["outcome"]["status"],
        "record_sha256": value["record_sha256"],
    }


def _existing_selected_shards(
    shard_directory: Path,
    ordinals: Sequence[int],
    *,
    preflight: Mapping[str, Any],
) -> list[dict[str, Any]]:
    design_id = preflight["record"]["design_id"]
    result = []
    for ordinal in ordinals:
        path = shard_directory / _shard_name(design_id, ordinal)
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
            preflight=preflight,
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
    ordinals: Sequence[int],
    command: Sequence[str],
    preflight: Mapping[str, Any],
    preexisting_shards: Sequence[Mapping[str, Any]],
    previous_terminal_record_sha256: str | None,
) -> dict[str, Any]:
    record = preflight["record"]
    return {
        "context_bindings": dict(record["bindings"]),
        "design_id": record["design_id"],
        "driver_source_sha256": record["bindings"]["driver_source_sha256"],
        "execution_plan_sha256": record["execution_plan_sha256"],
        "preexisting_selected_shards": [dict(item) for item in preexisting_shards],
        "preflight_record_sha256": preflight["record_sha256"],
        "previous_terminal_record_sha256": previous_terminal_record_sha256,
        "registered_denominator": record["registered_denominator"],
        "runner_command": list(command),
        "schema": START_SCHEMA,
        "selected_ordinals": list(ordinals),
        "selection_mode": "inclusive-contiguous-range",
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "sequence": sequence,
        "status": "causal-runner-launch-authorized",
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
        "design_id": record["design_id"],
        "driver_source_sha256": record["driver_source_sha256"],
        "execution_plan_sha256": record["execution_plan_sha256"],
        "reason": reason,
        "runner_exit_code": None if result is None else result.returncode,
        "runner_stderr_sha256": sha256_bytes(b"" if result is None else result.stderr),
        "runner_stdout_sha256": sha256_bytes(b"" if result is None else result.stdout),
        "schema": ABORT_SCHEMA,
        "selected_ordinals": record["selected_ordinals"],
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "sequence": sequence,
        "start_record_sha256": start["record_sha256"],
        "status": "causal-campaign-permanently-aborted",
        "version": VERSION,
    }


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
        "design_id": start_record["design_id"],
        "driver_source_sha256": start_record["driver_source_sha256"],
        "execution_plan_sha256": start_record["execution_plan_sha256"],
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
        "status": "bounded-causal-run-completed-and-validated",
        "version": VERSION,
    }


def _validate_runner_success(
    result: ProcessResult,
    *,
    ordinals: Sequence[int],
    shard_directory: Path,
    start_record: Mapping[str, Any],
    preflight: Mapping[str, Any],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if result.returncode != 0:
        raise CampaignError("causal runner returned a nonzero status")
    if result.stderr != b"":
        raise CampaignError("causal runner wrote stderr on exit zero")
    value = _parse_canonical(
        result.stdout,
        trailing_lf=False,
        byte_limit=MAX_RUNNER_STDOUT_BYTES,
    )
    expected_keys = {
        "administrative_timing_omitted_and_scientifically_ineligible",
        "claim_boundary",
        "design_id",
        "shards",
        "status",
    }
    design_id = preflight["record"]["design_id"]
    if (
        type(value) is not dict
        or set(value) != expected_keys
        or value.get("status") != "completed-bounded-causal-run"
        or value.get("design_id") != design_id
        or value.get("claim_boundary") != CLAIM_BOUNDARY
        or value.get("administrative_timing_omitted_and_scientifically_ineligible")
        is not True
        or type(value.get("shards")) is not list
        or len(value["shards"]) != len(ordinals)
    ):
        raise CampaignError("causal runner success stdout contract changed")
    preexisting = {
        item["ordinal"]: item for item in start_record["preexisting_selected_shards"]
    }
    bindings = []
    observed_ordinals = []
    for expected_ordinal, summary in zip(
        ordinals,
        value["shards"],
        strict=True,
    ):
        if (
            type(summary) is not dict
            or set(summary)
            != {
                "design_id",
                "ordinal",
                "outcome_status",
                "path",
                "publication",
                "record_sha256",
            }
            or summary.get("design_id") != design_id
            or summary.get("ordinal") != expected_ordinal
            or summary.get("publication") not in {"written", "resumed"}
            or not _is_sha256(summary.get("record_sha256"))
            or summary.get("outcome_status") not in OUTCOME_STATUS_VALUES
        ):
            raise CampaignError("causal runner returned wrong shard fields")
        path = shard_directory / _shard_name(design_id, expected_ordinal)
        if summary.get("path") != str(path):
            raise CampaignError("causal runner returned a non-campaign path")
        shard = _validate_shard(
            path,
            ordinal=expected_ordinal,
            preflight=preflight,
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
        raise CampaignError("causal runner stdout ordinal order changed")
    return value, bindings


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


def _validate_shard_inventory(
    root: Path,
    preflight: Mapping[str, Any],
    allowed_ordinals: set[int],
) -> None:
    record = preflight["record"]
    pattern = re.compile(
        re.escape(record["shard_file_prefix"]) + r"-outcome-(?P<ordinal>[0-9]{4})\.json"
    )
    observed: set[int] = set()
    for path in (root / "shards").iterdir():
        try:
            info = path.lstat()
        except OSError as error:
            raise CampaignError("shard inventory could not be inspected") from error
        match = pattern.fullmatch(path.name)
        if (
            match is None
            or stat.S_ISLNK(info.st_mode)
            or not stat.S_ISREG(info.st_mode)
        ):
            raise CampaignError("foreign file or symlink in shard directory")
        ordinal = int(match.group("ordinal"))
        if (
            ordinal in observed
            or ordinal not in allowed_ordinals
            or ordinal >= record["registered_denominator"]
        ):
            raise CampaignError("causal shard is outside lifecycle custody")
        _validate_shard(path, ordinal=ordinal, preflight=preflight)
        observed.add(ordinal)
    if observed != allowed_ordinals:
        raise CampaignError("lifecycle custody references a missing shard")


def _audit_receipts(
    root: Path,
    preflight: Mapping[str, Any],
) -> tuple[int, set[int], str | None]:
    lifecycle = root / "lifecycle"
    entries: dict[int, dict[str, Path]] = {}
    for path in lifecycle.iterdir():
        if path.name == "preflight.json":
            continue
        if path.name == "poison.json":
            _validate_envelope(
                _read_regular(path, byte_limit=MAX_RECEIPT_BYTES),
                expected_schema=POISON_SCHEMA,
            )
            raise CampaignError("campaign is permanently poisoned")
        try:
            info = path.lstat()
        except OSError as error:
            raise CampaignError("lifecycle entry could not be inspected") from error
        match = _RECEIPT_NAME.fullmatch(path.name)
        if (
            match is None
            or stat.S_ISLNK(info.st_mode)
            or not stat.S_ISREG(info.st_mode)
        ):
            raise CampaignError("foreign file or symlink in lifecycle directory")
        sequence = int(match.group("sequence"))
        kind = match.group("kind")
        group = entries.setdefault(sequence, {})
        if kind in group:
            raise CampaignError("duplicate lifecycle receipt kind")
        group[kind] = path
    if sorted(entries) != list(range(len(entries))):
        raise CampaignError("campaign receipt sequence is not contiguous")
    referenced_ordinals: set[int] = set()
    previous_terminal: str | None = None
    preflight_record = preflight["record"]
    expected_abort_keys = {
        "design_id",
        "driver_source_sha256",
        "execution_plan_sha256",
        "reason",
        "runner_exit_code",
        "runner_stderr_sha256",
        "runner_stdout_sha256",
        "schema",
        "selected_ordinals",
        "self_hash_security_scope",
        "sequence",
        "start_record_sha256",
        "status",
        "version",
    }
    expected_completion_keys = {
        "design_id",
        "driver_source_sha256",
        "execution_plan_sha256",
        "runner_exit_code",
        "runner_stderr_sha256",
        "runner_stdout",
        "runner_stdout_sha256",
        "schema",
        "selected_ordinals",
        "self_hash_security_scope",
        "sequence",
        "shard_records",
        "start_record_sha256",
        "status",
        "version",
    }
    expected_start_keys = {
        "context_bindings",
        "design_id",
        "driver_source_sha256",
        "execution_plan_sha256",
        "preexisting_selected_shards",
        "preflight_record_sha256",
        "previous_terminal_record_sha256",
        "registered_denominator",
        "runner_command",
        "schema",
        "selected_ordinals",
        "selection_mode",
        "self_hash_security_scope",
        "sequence",
        "status",
        "version",
    }
    for sequence in sorted(entries):
        group = entries[sequence]
        if "start" not in group:
            raise CampaignError("campaign has a terminal receipt without a start")
        start = _load_receipt(group["start"], "start")
        start_record = start["record"]
        selected = _validate_selection(
            preflight_record["design_id"],
            start_record.get("selected_ordinals", []),
        )
        expected_command = _runner_command(
            preflight_record["design_id"],
            selected,
            root / "shards",
        )
        preexisting = start_record.get("preexisting_selected_shards")
        if (
            set(start_record) != expected_start_keys
            or start_record.get("sequence") != sequence
            or start_record.get("design_id") != preflight_record["design_id"]
            or start_record.get("execution_plan_sha256")
            != preflight_record["execution_plan_sha256"]
            or start_record.get("registered_denominator")
            != preflight_record["registered_denominator"]
            or start_record.get("preflight_record_sha256") != preflight["record_sha256"]
            or start_record.get("driver_source_sha256")
            != preflight_record["bindings"]["driver_source_sha256"]
            or start_record.get("context_bindings") != preflight_record["bindings"]
            or start_record.get("previous_terminal_record_sha256") != previous_terminal
            or start_record.get("runner_command") != expected_command
            or start_record.get("selection_mode") != "inclusive-contiguous-range"
            or start_record.get("status") != "causal-runner-launch-authorized"
            or type(preexisting) is not list
            or len(preexisting) != len(selected)
        ):
            raise CampaignError("start receipt binding changed")
        for ordinal, binding in zip(selected, preexisting, strict=True):
            if (
                type(binding) is not dict
                or set(binding) != {"file_sha256", "ordinal", "record_sha256"}
                or binding.get("ordinal") != ordinal
                or (
                    binding.get("file_sha256") is not None
                    and not _is_sha256(binding.get("file_sha256"))
                )
                or (
                    binding.get("record_sha256") is not None
                    and not _is_sha256(binding.get("record_sha256"))
                )
                or (binding.get("file_sha256") is None)
                != (binding.get("record_sha256") is None)
            ):
                raise CampaignError("start preexisting-shard custody changed")
        terminal = {"completion", "abort"}.intersection(group)
        if not terminal:
            raise CampaignError("campaign has an unmatched start")
        if len(terminal) != 1:
            raise CampaignError("campaign start has multiple terminal receipts")
        if "abort" in terminal:
            abort = _load_receipt(group["abort"], "abort")
            abort_record = abort["record"]
            if (
                set(abort_record) != expected_abort_keys
                or abort_record.get("sequence") != sequence
                or abort_record.get("start_record_sha256") != start["record_sha256"]
                or abort_record.get("design_id") != preflight_record["design_id"]
                or abort_record.get("driver_source_sha256")
                != preflight_record["bindings"]["driver_source_sha256"]
                or abort_record.get("execution_plan_sha256")
                != preflight_record["execution_plan_sha256"]
                or abort_record.get("selected_ordinals") != list(selected)
                or abort_record.get("status") != "causal-campaign-permanently-aborted"
                or type(abort_record.get("reason")) is not str
                or not abort_record["reason"]
                or (
                    abort_record.get("runner_exit_code") is not None
                    and type(abort_record.get("runner_exit_code")) is not int
                )
                or not _is_sha256(abort_record.get("runner_stderr_sha256"))
                or not _is_sha256(abort_record.get("runner_stdout_sha256"))
            ):
                raise CampaignError("abort receipt binding changed")
            raise CampaignError("campaign has a permanent abort")
        completion = _load_receipt(group["completion"], "completion")
        completion_record = completion["record"]
        stdout = completion_record.get("runner_stdout")
        shard_records = completion_record.get("shard_records")
        if (
            set(completion_record) != expected_completion_keys
            or completion_record.get("sequence") != sequence
            or completion_record.get("start_record_sha256") != start["record_sha256"]
            or completion_record.get("design_id") != preflight_record["design_id"]
            or completion_record.get("driver_source_sha256")
            != preflight_record["bindings"]["driver_source_sha256"]
            or completion_record.get("execution_plan_sha256")
            != preflight_record["execution_plan_sha256"]
            or completion_record.get("selected_ordinals") != list(selected)
            or completion_record.get("runner_exit_code") != 0
            or completion_record.get("runner_stderr_sha256") != sha256_bytes(b"")
            or completion_record.get("status")
            != "bounded-causal-run-completed-and-validated"
            or type(stdout) is not dict
            or completion_record.get("runner_stdout_sha256")
            != sha256_bytes(canonical_json_bytes(stdout))
            or type(shard_records) is not list
            or len(shard_records) != len(selected)
        ):
            raise CampaignError("completion receipt binding changed")
        _stdout, observed_bindings = _validate_runner_success(
            ProcessResult(
                returncode=0,
                stdout=canonical_json_bytes(stdout),
                stderr=b"",
            ),
            ordinals=selected,
            shard_directory=root / "shards",
            start_record=start_record,
            preflight=preflight,
        )
        if observed_bindings != shard_records:
            raise CampaignError("completion no longer binds its exact shards")
        referenced_ordinals.update(selected)
        previous_terminal = completion["record_sha256"]
    _validate_shard_inventory(root, preflight, referenced_ordinals)
    return len(entries), referenced_ordinals, previous_terminal


def _context_differences(
    preflight: Mapping[str, Any],
    observed: Mapping[str, Any],
) -> list[str]:
    record = preflight["record"]
    bindings = record["bindings"]
    comparisons = {
        "driver_source_sha256": bindings["driver_source_sha256"],
        "dry_plan": record["runner_dry_plan"],
        "dry_plan_stdout_sha256": bindings["dry_plan_stdout_sha256"],
        "package_receipt_file_sha256": bindings["package_receipt_file_sha256"],
        "package_receipt_record_sha256": bindings["package_receipt_record_sha256"],
        "package_verification": record["package_verification"],
        "package_verification_stdout_sha256": bindings[
            "package_verification_stdout_sha256"
        ],
        "package_verifier_source_sha256": bindings["package_verifier_source_sha256"],
        "required_process_environment": record["required_process_environment"],
        "runner_source_sha256": bindings["runner_source_sha256"],
        "runtime_identity": record["runtime_identity"],
        "shard_validator_source_sha256": bindings["shard_validator_source_sha256"],
    }
    return [
        key for key, expected in comparisons.items() if observed.get(key) != expected
    ]


def _poison_record(
    *,
    preflight: Mapping[str, Any],
    reason: str,
    differences: Sequence[str],
    observed: Mapping[str, Any],
) -> dict[str, Any]:
    record = preflight["record"]
    observed_summary = {
        key: observed.get(key)
        for key in (
            "driver_source_sha256",
            "dry_plan_stdout_sha256",
            "package_receipt_file_sha256",
            "package_receipt_record_sha256",
            "package_verification_stdout_sha256",
            "package_verifier_source_sha256",
            "required_process_environment",
            "runner_source_sha256",
            "runtime_identity",
            "shard_validator_source_sha256",
        )
        if key in observed
    }
    if type(observed.get("dry_plan")) is dict:
        observed_summary["execution_source_closure_sha256"] = (
            observed["dry_plan"]
            .get("execution_source_closure", {})
            .get("closure_sha256")
        )
    return {
        "design_id": record["design_id"],
        "differences": list(differences),
        "observed_context": observed_summary,
        "preflight_record_sha256": preflight["record_sha256"],
        "reason": reason,
        "schema": POISON_SCHEMA,
        "self_hash_security_scope": SELF_HASH_SCOPE,
        "status": "causal-campaign-permanently-poisoned",
        "version": VERSION,
    }


def _record_poison(
    root: Path,
    *,
    preflight: Mapping[str, Any],
    reason: str,
    differences: Sequence[str],
    observed: Mapping[str, Any],
) -> None:
    path = root / "lifecycle" / "poison.json"
    if os.path.lexists(path):
        _validate_envelope(
            _read_regular(path, byte_limit=MAX_RECEIPT_BYTES),
            expected_schema=POISON_SCHEMA,
        )
        return
    _publish_no_clobber(
        path,
        _envelope(
            _poison_record(
                preflight=preflight,
                reason=reason,
                differences=differences,
                observed=observed,
            )
        ),
    )


def _verify_current_context(
    root: Path,
    preflight: Mapping[str, Any],
) -> dict[str, Any]:
    try:
        observed = _capture_context()
    except CampaignError as error:
        # Initialization remains mutation-free on verification failure. Once
        # a campaign has a committed preflight, however, an inability to
        # reverify its sealed context is itself a permanent custody failure:
        # the same failure path is used for real source/environment drift.
        partial_observed: dict[str, Any] = {
            "required_process_environment": _required_environment(),
            "runtime_identity": _runtime_identity(),
        }
        for key, path in (
            ("driver_source_sha256", DRIVER_PATH),
            ("package_verifier_source_sha256", PACKAGE_VERIFIER_PATH),
            ("runner_source_sha256", RUNNER_PATH),
            ("shard_validator_source_sha256", SHARD_VALIDATOR_PATH),
        ):
            try:
                partial_observed[key] = _sha256_regular(
                    path,
                    byte_limit=MAX_RECEIPT_BYTES,
                )
            except CampaignError:
                partial_observed[key] = None
        try:
            receipt_raw = _read_regular(
                PACKAGE_RECEIPT_PATH,
                byte_limit=MAX_RECEIPT_BYTES,
            )
            partial_observed["package_receipt_file_sha256"] = sha256_bytes(receipt_raw)
            partial_observed["package_receipt_record_sha256"] = (
                _validate_package_receipt(receipt_raw)["record_sha256"]
            )
        except CampaignError:
            partial_observed["package_receipt_file_sha256"] = None
            partial_observed["package_receipt_record_sha256"] = None
        differences = _context_differences(preflight, partial_observed)
        if "context_reverification" not in differences:
            differences.append("context_reverification")
        _record_poison(
            root,
            preflight=preflight,
            reason="context-reverification-failure",
            differences=differences,
            observed=partial_observed,
        )
        raise CampaignError(
            "campaign context reverification failed and is permanently poisoned"
        ) from error
    differences = _context_differences(preflight, observed)
    if differences:
        _record_poison(
            root,
            preflight=preflight,
            reason="verified-context-drift",
            differences=differences,
            observed=observed,
        )
        raise CampaignError(
            "campaign context drifted and is permanently poisoned: "
            + ",".join(differences)
        )
    return observed


def execute_range(
    path: Path,
    design_id: str,
    start: int,
    end: int,
) -> dict[str, Any]:
    """Launch one explicit inclusive 1-16-cell causal range."""

    selected_design = _validate_design_id(design_id)
    if type(start) is not int or type(end) is not int or end < start:
        raise CampaignError("range endpoints must be increasing integers")
    if end - start + 1 > MAX_RANGE_CELLS:
        raise CampaignError("range may contain at most sixteen ordinals")
    selected = _validate_selection(
        selected_design,
        tuple(range(start, end + 1)),
    )
    root = _campaign_root(path)
    _validate_campaign_layout(root)
    preflight = _load_preflight(root, selected_design)
    observed = _verify_current_context(root, preflight)
    try:
        sequence, referenced, previous_terminal = _audit_receipts(
            root,
            preflight,
        )
    except CampaignError as error:
        _record_poison(
            root,
            preflight=preflight,
            reason="lifecycle-audit-failure",
            differences=[str(error)],
            observed=observed,
        )
        raise
    shard_directory = root / "shards"
    command = _runner_command(selected_design, selected, shard_directory)
    preexisting = _existing_selected_shards(
        shard_directory,
        selected,
        preflight=preflight,
    )
    start_envelope = _envelope(
        _start_record(
            sequence=sequence,
            ordinals=selected,
            command=command,
            preflight=preflight,
            preexisting_shards=preexisting,
            previous_terminal_record_sha256=previous_terminal,
        )
    )
    _publish_no_clobber(
        root / "lifecycle" / f"invocation-{sequence:06d}-start.json",
        start_envelope,
    )
    result: ProcessResult | None = None
    try:
        result = _execute_process(command)
        if result.returncode != 0:
            _publish_no_clobber(
                root / "lifecycle" / f"invocation-{sequence:06d}-abort.json",
                _envelope(
                    _abort_record(
                        sequence=sequence,
                        start=start_envelope,
                        reason="runner-nonzero-exit",
                        result=result,
                    )
                ),
            )
            raise CampaignError(
                "causal runner failed; abort receipt permanently poisoned campaign"
            )
        try:
            stdout, shard_bindings = _validate_runner_success(
                result,
                ordinals=selected,
                shard_directory=shard_directory,
                start_record=start_envelope["record"],
                preflight=preflight,
            )
            _validate_shard_inventory(
                root,
                preflight,
                referenced.union(selected),
            )
        except CampaignError:
            _publish_no_clobber(
                root / "lifecycle" / f"invocation-{sequence:06d}-abort.json",
                _envelope(
                    _abort_record(
                        sequence=sequence,
                        start=start_envelope,
                        reason="invalid-exit-zero-runner-output-or-shards",
                        result=result,
                    )
                ),
            )
            raise
        completion = _envelope(
            _completion_record(
                sequence=sequence,
                start=start_envelope,
                result=result,
                stdout=stdout,
                shards=shard_bindings,
            )
        )
        _publish_no_clobber(
            root / "lifecycle" / f"invocation-{sequence:06d}-completion.json",
            completion,
        )
        return {
            "campaign_root": str(root),
            "completion_record_sha256": completion["record_sha256"],
            "design_id": selected_design,
            "selected_ordinals": list(selected),
            "sequence": sequence,
            "status": "bounded-causal-campaign-invocation-completed",
        }
    except (KeyboardInterrupt, SystemExit):
        # The durable unmatched start makes all later use fail closed.
        raise
    except CampaignError:
        raise
    except Exception as error:
        _publish_no_clobber(
            root / "lifecycle" / f"invocation-{sequence:06d}-abort.json",
            _envelope(
                _abort_record(
                    sequence=sequence,
                    start=start_envelope,
                    reason=(
                        "driver-exception:"
                        f"{type(error).__module__}.{type(error).__name__}"
                    ),
                    result=result,
                )
            ),
        )
        raise CampaignError(
            "driver failure produced a permanent abort receipt"
        ) from error


def audit_campaign(path: Path, design_id: str) -> dict[str, Any]:
    """Return a complete audit only for the exact registered denominator."""

    selected_design = _validate_design_id(design_id)
    root = _campaign_root(path)
    _validate_campaign_layout(root)
    preflight = _load_preflight(root, selected_design)
    observed = _verify_current_context(root, preflight)
    try:
        invocation_count, referenced, _terminal = _audit_receipts(
            root,
            preflight,
        )
    except CampaignError as error:
        _record_poison(
            root,
            preflight=preflight,
            reason="lifecycle-audit-failure",
            differences=[str(error)],
            observed=observed,
        )
        raise
    expected = set(range(CELL_COUNTS[selected_design]))
    if referenced != expected:
        raise CampaignError("complete audit requires the exact registered denominator")
    return {
        "administrative_timing_omitted_and_scientifically_ineligible": True,
        "all_stages_passed_not_implied": True,
        "campaign_root": str(root),
        "design_id": selected_design,
        "execution_plan_sha256": PLAN_SHA256[selected_design],
        "execution_source_closure_sha256": preflight["record"][
            "execution_source_closure"
        ]["closure_sha256"],
        "invocation_count": invocation_count,
        "matrix_complete": True,
        "ordinal_sequence_sha256": sha256_record(
            list(range(CELL_COUNTS[selected_design]))
        ),
        "preflight_record_sha256": preflight["record_sha256"],
        "registered_denominator": CELL_COUNTS[selected_design],
        "shard_count": len(referenced),
        "status": "exact-denominator-causal-campaign-audit-complete",
    }


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Initialize, run, or audit one explicit Experiment017 causal "
            "design campaign. No sentinel or full-plan command exists."
        )
    )
    commands = parser.add_subparsers(dest="command", required=True)
    initialize = commands.add_parser(
        "initialize",
        help="create a fresh design-specific root after sealed dry preflight",
    )
    initialize.add_argument("--campaign-root", required=True, type=Path)
    initialize.add_argument("--design-id", choices=DESIGN_ORDER, required=True)
    bounded_range = commands.add_parser(
        "range",
        help="run one inclusive contiguous range of at most sixteen ordinals",
    )
    bounded_range.add_argument("--campaign-root", required=True, type=Path)
    bounded_range.add_argument("--design-id", choices=DESIGN_ORDER, required=True)
    bounded_range.add_argument("--start-ordinal", required=True, type=int)
    bounded_range.add_argument("--end-ordinal", required=True, type=int)
    audit = commands.add_parser(
        "audit",
        help="succeed only when the exact registered denominator is complete",
    )
    audit.add_argument("--campaign-root", required=True, type=Path)
    audit.add_argument("--design-id", choices=DESIGN_ORDER, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        if arguments.command == "initialize":
            result = initialize_campaign(
                arguments.campaign_root,
                arguments.design_id,
            )
        elif arguments.command == "range":
            result = execute_range(
                arguments.campaign_root,
                arguments.design_id,
                arguments.start_ordinal,
                arguments.end_ordinal,
            )
        else:
            result = audit_campaign(
                arguments.campaign_root,
                arguments.design_id,
            )
        sys.stdout.write(canonical_json_bytes(result).decode("ascii"))
        return 0
    except (CampaignError, OSError, subprocess.SubprocessError) as error:
        sys.stderr.write(f"primary-sham causal campaign driver failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
