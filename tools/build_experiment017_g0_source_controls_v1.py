#!/usr/bin/env python3
"""Build the prospective Experiment 017 G0 source-control packet.

The builder is deliberately outcome-free.  It consumes:

* an explicit, canonical inventory of every intended C0 source path; and
* one canonical output of the v2 causal runner's ``plan`` command.

It never discovers candidates by recursively walking the repository, stages
nothing, creates no Git object, and never invents an owner identity or release
decision.  The default packet remains ``owner-review-pending``.  A production
approval is possible only with the deliberate ``--approve`` CLI switch and
all owner-supplied review fields.

The three generated controls are cycle-free: the closure manifest binds the
85 functional files and the complete disjoint nonfunctional C0 support closure,
the allowlist names the complete intended C0 tree (including the three controls),
and the policy binds the exact allowlist and manifest bytes.  The policy does
not self-hash.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import datetime as dt
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import tempfile
import unicodedata
from typing import Any, Final


ROOT: Final = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import audit_git_staging_allowlist_v1 as staging_auditor  # noqa: E402


SCHEMA_VERSION: Final = 1
INVENTORY_SCHEMA: Final = "waferqeq.experiment017-g0-source-inventory"
BUILD_SCHEMA: Final = "waferqeq.experiment017-g0-source-controls-build"

ALLOWLIST_PATH: Final = staging_auditor.ALLOWLIST_PATH
POLICY_PATH: Final = staging_auditor.POLICY_PATH
CLOSURE_MANIFEST_PATH: Final = staging_auditor.CLOSURE_MANIFEST_PATH
CONTROL_PATHS: Final = frozenset({ALLOWLIST_PATH, POLICY_PATH, CLOSURE_MANIFEST_PATH})

RUNNER_CLOSURE_ID: Final = "causal-runner-v2"
PHASE3_CLOSURE_ID: Final = "phase3-v2"
PORTFOLIO_CLOSURE_ID: Final = "sealed-portfolio-v1"
CLOSURE_IDS: Final = (
    RUNNER_CLOSURE_ID,
    PHASE3_CLOSURE_ID,
    PORTFOLIO_CLOSURE_ID,
)
SUPPORT_CLOSURE_ID: Final = "complete-c0-nonfunctional-support-v1"
MANIFEST_CLOSURE_IDS: Final = tuple(sorted((*CLOSURE_IDS, SUPPORT_CLOSURE_ID)))
CLOSURE_COUNTS: Final = {
    RUNNER_CLOSURE_ID: 66,
    PHASE3_CLOSURE_ID: 14,
    PORTFOLIO_CLOSURE_ID: 5,
}
FUNCTIONAL_UNION_COUNT: Final = 85

RUNNER_PLAN_STATUS: Final = "causal-followup-dry-plan-verified"
RUNNER_CLOSURE_SCOPE: Final = (
    "sha256-of-canonical-causal-execution-source-files-and-runtime-environment-v2"
)
MASKED_READINESS_STATUS: Final = (
    "masked-execution-preflight-v2-ready-outcomes-unobserved"
)
MASKED_GATE_IDENTITY_SHA256: Final = (
    "4633429a7cc95250c46ddbd94eaa7b90895253b748027a6d152a869e5fcc8b5c"
)
PROTOCOL_FILE_SHA256: Final = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
PROTOCOL_RECORD_SHA256: Final = (
    "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
)
PROTOCOL_RECEIPT_FILE_SHA256: Final = (
    "ab95aca4cd211906a3afae074596fd69c83cb2ad15247b7a3b0a28a74d9dd656"
)
PROTOCOL_VERIFIER_SOURCE_SHA256: Final = (
    "d44ddbe97d7e0ed95432040ef62b0292d9c2769817643604d5714a2884b4768c"
)
DISCLOSURE_RECORD_SHA256: Final = (
    "a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86"
)

DISCLOSURE_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "campaign_a_administrative_custody_disclosure_v1.json"
)
DISCLOSURE_BYTE_COUNT: Final = 6_012
DISCLOSURE_FILE_SHA256: Final = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
PREFLIGHT_RECEIPT_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_masked_execution_preflight_v2.json"
)
PREFLIGHT_SCHEMA: Final = (
    "waferqeq.experiment017-masked-execution-outcome-blind-preflight"
)
PREFLIGHT_STATUS: Final = (
    "privacy-safe-outcome-blind-masked-execution-preflight-v2-verified"
)
PREFLIGHT_PRIMARY_EXECUTION_SOURCE_FILE_COUNT: Final = 50
PREFLIGHT_PRIMARY_EXECUTION_SOURCE_PATH_SET_SHA256: Final = (
    "4f1e3b42617f5d8f70f74fca47973366ba694b73e83c2c8a6c92cece34e7dbda"
)
RECORD_SHA256_SCOPE: Final = "sha256-of-canonical-ascii-json-of-record-field-v1"
MASKED_PLAN_SHA256: Final = (
    "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
)

EXACT_CLAIM_BOUNDARY: Final = {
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
    "scientific_wall_time_or_throughput_eligible": False,
    "self_hash_establishes_cryptographic_authenticity": False,
    "wse3_behavior_or_performance_claimed": False,
}
EXACT_PAIR_CUSTODY: Final = {
    "known_prior_campaign_a_sentinel_ordinals": [0, 1, 78, 79, 146, 147, 204, 205],
    "matched_counterpart_must_be_newly_executed_under_this_exact_closure": True,
    "prior_campaign_a_shards_eligible_as_future_same_source_pairs": False,
    "prior_campaign_a_shards_read_or_reused_by_this_runner": False,
    "prior_campaign_a_wall_time_eligible": False,
}
ZERO_EXECUTION_CENSUS: Final = {
    "certifier_invocation_count": 0,
    "frozen_masked_outcome_count": 0,
    "gate_evaluation_count": 0,
    "gate_instantiation_count": 0,
    "masked_producer_invocation_count": 0,
    "solver_invocation_count": 0,
}
EXACT_PREFLIGHT_CHECKS: Final = {
    "all_1120_frozen_cells_adapted": True,
    "campaign_a_sanitized_disclosure_pinned": True,
    "causal_protocol_and_receipt_pinned": True,
    "exact_gate_identity_bound_without_gate_execution": True,
    "no_causal_runner_or_protocol_builder_imported": True,
    "no_gate_instantiated_or_evaluated": True,
    "no_masked_producer_or_certifier_imported_or_called": True,
    "no_raw_campaign_a_receipt_or_shard_read": True,
    "no_solver_directly_imported_or_called": True,
    "only_runtime_execution_source_closure_field_removed": True,
    "ordered_normalized_spec_templates_hashed": True,
    "source_membership_and_bytes_bound": True,
}
EXACT_PREFLIGHT_NONCLAIMS: Final = {
    "authenticity_established_by_self_hash": False,
    "fabric_or_wse3_execution_verified": False,
    "frozen_masked_outcomes_observed": False,
    "runtime_execution_source_closure_frozen": False,
    "scientific_result_established": False,
}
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
RUNTIME_ENVIRONMENT_KEYS: Final = frozenset(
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
    }
)
EXPECTED_DESIGNS: Final = (
    {
        "cell_count": 1120,
        "design_id": "S-restricted-fixed-state-mechanism",
        "execution_status": "implemented",
        "plan_sha256": (
            "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
        ),
        "protocol_design_key": "restricted_four_state_sham",
        "verified_plan_cell_count": 1120,
    },
    {
        "cell_count": 1120,
        "design_id": "M-masked-main-vs-sham-production-causality",
        "execution_status": (
            "implemented-source-bound-outcome-blind-preflight-required"
        ),
        "plan_sha256": MASKED_PLAN_SHA256,
        "protocol_design_key": "masked_main_vs_sham_optimizer_intervention",
        "verified_plan_cell_count": 1120,
    },
    {
        "cell_count": 560,
        "design_id": "L-legacy-only-candidate-augmentation-control",
        "execution_status": "implemented",
        "plan_sha256": (
            "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"
        ),
        "protocol_design_key": "legacy_main_optimizer_comparator",
        "verified_plan_cell_count": 560,
    },
    {
        "cell_count": 560,
        "design_id": "L-matched-new-sham-enabled-counterpart",
        "execution_status": "implemented-new-execution-only",
        "plan_sha256": (
            "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
        ),
        "protocol_design_key": "legacy_main_optimizer_comparator",
        "verified_plan_cell_count": 560,
    },
)
DESIGN_AUTHORITIES: Final = {
    item["design_id"]: (item["cell_count"], item["plan_sha256"])
    for item in EXPECTED_DESIGNS
}
# These are role identities, not a directory glob.  Any renamed or additional
# Phase-3 dependency must be reviewed explicitly and changes the frozen gate.
PHASE3_ROLE_PATHS: Final = {
    "causal-aggregate-test-v2": (
        "tests/test_experiment017_primary_sham_causal_aggregate_v2.py"
    ),
    "causal-aggregate-v2": (
        "tools/aggregate_experiment017_primary_sham_causal_followups_v2.py"
    ),
    "causal-campaign-driver-test-v2": (
        "tests/test_experiment017_primary_sham_causal_campaign_v2.py"
    ),
    "causal-campaign-driver-v2": (
        "tools/run_experiment017_primary_sham_causal_campaign_v2.py"
    ),
    "causal-external-anchor-test-v2": (
        "tests/test_experiment017_causal_external_anchor_v2.py"
    ),
    "causal-external-anchor-verifier-v2": (
        "tools/verify_experiment017_causal_external_anchor_v2.py"
    ),
    "causal-package-test-v2": (
        "tests/test_experiment017_causal_execution_package_v2.py"
    ),
    "causal-package-verifier-v2": (
        "tools/verify_experiment017_causal_execution_package_v2.py"
    ),
    "causal-replay-test-v2": (
        "tests/test_experiment017_primary_sham_causal_replay_v2.py"
    ),
    "causal-replay-verifier-v2": (
        "tools/verify_experiment017_primary_sham_causal_replays_v2.py"
    ),
    "causal-shard-test-v2": (
        "tests/test_experiment017_primary_sham_causal_shards_v2.py"
    ),
    "causal-shard-verifier-v2": (
        "tools/verify_experiment017_primary_sham_causal_shards_v2.py"
    ),
    "restricted-optimality-certifier-test-v2": (
        "tests/test_experiment017_restricted_fixed_state_optimality_v2.py"
    ),
    "restricted-optimality-certifier-v2": (
        "tools/certify_experiment017_restricted_fixed_state_optimality_v2.py"
    ),
}

PORTFOLIO_ROOT: Final = "evidence/experiment017-primary-sham-portfolio-20260727"
PORTFOLIO_ROLE_PATHS: Final = {
    "portfolio-checksum-index": f"{PORTFOLIO_ROOT}/ARTIFACTS.sha256",
    "portfolio-independent-verification": (
        f"{PORTFOLIO_ROOT}/independent-verification.json"
    ),
    "portfolio-manifest": (f"{PORTFOLIO_ROOT}/primary-sham-portfolio-manifest.json"),
    "portfolio-readme": f"{PORTFOLIO_ROOT}/README.md",
    "portfolio-source-commit-record": f"{PORTFOLIO_ROOT}/COMMIT.json",
}

PACKAGE_RECEIPT_PATH: Final = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_v2.json"
)
ANCHOR_PATHS: Final = frozenset(
    {
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_execution_package_external_anchor_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_execution_package_external_anchor_v2.json"
        ),
    }
)

FORBIDDEN_ARTIFACT_SCHEMAS: Final = frozenset(
    {
        "waferqeq.experiment017-causal-external-github-anchor",
        "waferqeq.experiment017-causal-external-github-anchor-verification",
        "waferqeq.experiment017-exact-masked-certified-sequence",
        "waferqeq.experiment017-exact-masked-gate-audit",
        "waferqeq.experiment017-exact-masked-gate-event",
        "waferqeq.experiment017-exact-masked-gate-outcome",
        "waferqeq.experiment017-exact-masked-gate-receipt",
        "waferqeq.experiment017-exact-masked-independent-certificate",
        "waferqeq.experiment017-exact-masked-result",
        "waferqeq.experiment017-primary-sham-causal-campaign-abort",
        "waferqeq.experiment017-primary-sham-causal-campaign-completion",
        "waferqeq.experiment017-primary-sham-causal-campaign-poison",
        "waferqeq.experiment017-primary-sham-causal-campaign-preflight",
        "waferqeq.experiment017-primary-sham-causal-campaign-start",
        "waferqeq.experiment017-primary-sham-causal-execution-package-seal",
        "waferqeq.experiment017-primary-sham-causal-execution-package-verification",
        "waferqeq.experiment017-primary-sham-causal-followup-aggregate",
        "waferqeq.experiment017-primary-sham-causal-followup-aggregate-bundle",
        "waferqeq.experiment017-primary-sham-causal-followup-outcome-shard",
        "waferqeq.experiment017-primary-sham-causal-mint-outcome-census",
        "waferqeq.experiment017-primary-sham-causal-replay-selection",
        "waferqeq.experiment017-primary-sham-causal-replay-verification",
        "waferqeq.experiment017-primary-sham-outcome-aggregate",
        "waferqeq.experiment017-primary-sham-outcome-shard",
        "waferqeq.experiment017-primary-sham-replay-comparison",
        "waferqeq.experiment017-restricted-fixed-state-analytical-optimality-proof",
    }
)
FORBIDDEN_ARTIFACT_CLASSIFICATIONS: Final = frozenset(
    {
        "causal-outcome-artifact",
        "gate-audit-artifact",
        "gate-receipt-artifact",
        "outcome-artifact",
        "production-outcome-artifact",
        "result-artifact",
    }
)
_INVENTORY_KEYS: Final = frozenset({"entries", "schema", "version"})
_INVENTORY_ENTRY_KEYS: Final = frozenset(
    {
        "byte_count",
        "classification",
        "functional_closure",
        "git_mode",
        "path",
        "role",
        "sha256",
    }
)
_PLAN_KEYS: Final = frozenset(
    {
        "claim_boundary",
        "execution_modes",
        "execution_source_closure",
        "masked_execution_readiness",
        "pair_custody",
        "protocol_file_sha256",
        "protocol_sha256",
        "status",
    }
)
_PLAN_CLOSURE_KEYS: Final = frozenset(
    {
        "closure_sha256",
        "closure_sha256_scope",
        "file_count",
        "files",
        "runtime_environment",
    }
)
_PLAN_FILE_KEYS: Final = frozenset({"byte_count", "path", "sha256"})
_PLAN_MODE_KEYS: Final = frozenset(
    {
        "cell_count",
        "design_id",
        "execution_status",
        "plan_sha256",
        "protocol_design_key",
        "verified_plan_cell_count",
    }
)
_PLAN_READINESS_KEYS: Final = frozenset(
    {
        "execution_census",
        "gate_identity_sha256",
        "outcomes_observed",
        "receipt_file_sha256",
        "record_sha256",
        "source_binding_sha256",
        "status",
        "validated_spec_template_count",
    }
)

_SHA256_RE: Final = re.compile(r"[0-9a-f]{64}\Z")
_SLUG_RE: Final = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
_SHARD_BASENAME_RE: Final = re.compile(
    r"(?:s-restricted-fixed-state|m-masked-main-vs-sham|"
    r"l-legacy-only|l-matched-new-sham)-outcome-[0-9]{4}\.json\Z"
)
_CONTROL_REVIEW_CLASSIFICATION: Final = "source-custody-controls"
_PENDING_TARGET: Final = "experiment017-c0-source-custody-owner-review-pending"
_GIT_MODES: Final = frozenset({"100644", "100755"})
_VISIBILITIES: Final = frozenset({"internal", "private", "public"})
_MAX_INPUT_BYTES: Final = 512 * 1024 * 1024
_MAX_JSON_BYTES: Final = 64 * 1024 * 1024
_MAX_PLAIN_LENGTH: Final = 512
_PLACEHOLDER_TOKENS: Final = frozenset(
    {
        "anonymous",
        "none",
        "null",
        "pending",
        "placeholder",
        "replace",
        "tbd",
        "todo",
        "unknown",
        "unset",
    }
)
_REPOSITORY_TARGET_RE: Final = re.compile(
    r"(?:https://github\.com/)?"
    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/"
    r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}(?:\.git)?\Z"
)


class G0BuildError(ValueError):
    """Raised when a prospective G0 packet cannot be built safely."""


@dataclass(frozen=True)
class FileSnapshot:
    """One stable, regular, repository-contained source snapshot."""

    absolute_path: Path
    byte_count: int
    git_mode: str
    path: str
    raw: bytes
    sha256: str
    stat_signature: tuple[int, int, int, int, int, int]


@dataclass(frozen=True)
class InventoryEntry:
    """Canonical source-inventory entry."""

    byte_count: int
    classification: str
    functional_closure: str | None
    git_mode: str
    path: str
    role: str
    sha256: str


@dataclass(frozen=True)
class Approval:
    """Explicit owner-supplied production review."""

    release_scope: str
    repository: str
    reviewed_at_utc: str
    reviewer_identity: str
    visibility: str


@dataclass(frozen=True)
class RunnerPlanBinding:
    """Validated plan closure plus its retained-preflight projection."""

    files: tuple[Mapping[str, Any], ...]
    readiness: Mapping[str, Any]


@dataclass(frozen=True)
class CreatedDirectoryIdentity:
    """One builder-created directory safe for conditional rollback."""

    stat_signature: tuple[int, int, int, int, int, int]
    target: Path


@dataclass(frozen=True)
class InstalledIdentity:
    """One hard-linked publication identity safe for conditional rollback."""

    raw: bytes
    stat_signature: tuple[int, int, int, int, int, int]
    target: Path


@dataclass(frozen=True)
class ControlPacket:
    """Canonical controls plus exact non-retained source-boundary evidence."""

    files: Mapping[str, bytes]
    functional_union_count: int
    policy_status: str
    repository_mutation_authorized: bool
    runner_plan_raw: bytes
    source_entry_count: int
    source_inventory_raw: bytes
    source_repository: Path
    support_source_count: int


def canonical_json_bytes(value: object, *, trailing_lf: bool = False) -> bytes:
    """Return canonical ASCII JSON, optionally terminated by exactly one LF."""

    try:
        raw = json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise G0BuildError("value is not canonical ASCII JSON compatible") from error
    return raw + (b"\n" if trailing_lf else b"")


def sha256_bytes(raw: bytes) -> str:
    """Return a lowercase SHA-256 digest."""

    if type(raw) is not bytes:
        raise TypeError("raw must be exactly bytes")
    return hashlib.sha256(raw).hexdigest()


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise G0BuildError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_float(token: str) -> None:
    raise G0BuildError(f"floating-point JSON is forbidden: {token}")


def _reject_constant(token: str) -> None:
    raise G0BuildError(f"non-finite JSON is forbidden: {token}")


def _parse_canonical_json(raw: bytes, *, context: str) -> dict[str, Any]:
    if not raw or len(raw) > _MAX_JSON_BYTES:
        raise G0BuildError(f"{context} is empty or exceeds its byte limit")
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n") or b"\r" in raw:
        raise G0BuildError(f"{context} must end in exactly one LF and contain no CR")
    try:
        value = json.loads(
            raw[:-1].decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except G0BuildError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise G0BuildError(f"{context} is not canonical ASCII JSON") from error
    if type(value) is not dict:
        raise G0BuildError(f"{context} must contain exactly one object")
    if canonical_json_bytes(value, trailing_lf=True) != raw:
        raise G0BuildError(f"{context} is not exact canonical ASCII JSON plus LF")
    return value


def _exact_keys(
    value: object,
    expected: frozenset[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict or frozenset(value) != expected:
        observed = frozenset(value) if type(value) is dict else frozenset()
        raise G0BuildError(
            f"{context} key set changed; "
            f"missing={sorted(expected - observed)!r}, "
            f"unexpected={sorted(observed - expected)!r}"
        )
    return value


def _canonical_path(value: object, *, context: str) -> str:
    try:
        return staging_auditor._canonical_relative_path(value, context=context)
    except staging_auditor.AuditError as error:
        raise G0BuildError(str(error)) from error


def _is_placeholder(value: str) -> bool:
    normalized = value.strip().casefold()
    tokens = re.findall(r"[a-z0-9]+", normalized)
    compact = "".join(tokens)
    return (
        not tokens
        or any(token in _PLACEHOLDER_TOKENS for token in tokens)
        or "replaceme" in compact
        or "ownerreviewpending" in compact
        or compact.startswith(("tbd", "todo"))
    )


def _plain_string(
    value: object,
    *,
    context: str,
    maximum_length: int = _MAX_PLAIN_LENGTH,
    reject_placeholder: bool = False,
) -> str:
    if (
        type(value) is not str
        or not value
        or value != value.strip()
        or len(value) > maximum_length
        or unicodedata.normalize("NFC", value) != value
        or any(ord(character) < 32 or ord(character) == 127 for character in value)
    ):
        raise G0BuildError(f"{context} must be a nonempty canonical plain string")
    if reject_placeholder and _is_placeholder(value):
        raise G0BuildError(f"{context} must not contain placeholder language")
    return value


def _slug(value: object, *, context: str) -> str:
    if type(value) is not str or _SLUG_RE.fullmatch(value) is None:
        raise G0BuildError(f"{context} must be a lowercase hyphenated identifier")
    return value


def _sha256(value: object, *, context: str) -> str:
    if type(value) is not str or _SHA256_RE.fullmatch(value) is None:
        raise G0BuildError(f"{context} must be a lowercase SHA-256 digest")
    return value


def _nonnegative_integer(value: object, *, context: str) -> int:
    if type(value) is not int or value < 0:
        raise G0BuildError(f"{context} must be a nonnegative integer")
    return value


def _stat_signature(metadata: os.stat_result) -> tuple[int, int, int, int, int, int]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_size,
        metadata.st_mtime_ns,
        getattr(metadata, "st_ctime_ns", 0),
    )


def _is_reparse_point(metadata: os.stat_result) -> bool:
    flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    return bool(getattr(metadata, "st_file_attributes", 0) & flag)


def _read_regular_bytes(path: Path) -> bytes:
    """Read a file through the narrow patchable race-test boundary."""

    return path.read_bytes()


def _require_unlinked_components(root: Path, candidate: Path) -> None:
    try:
        relative = candidate.relative_to(root)
    except ValueError as error:
        raise G0BuildError("source path escapes the repository") from error
    current = root
    for component in relative.parts:
        current /= component
        try:
            metadata = os.lstat(current)
        except OSError as error:
            raise G0BuildError(f"source path is inaccessible: {candidate}") from error
        if stat.S_ISLNK(metadata.st_mode) or _is_reparse_point(metadata):
            raise G0BuildError(
                f"source path traverses a symlink or reparse point: {candidate}"
            )


def _snapshot_repository_file(
    repository: Path,
    path: str,
    *,
    git_mode: str,
) -> FileSnapshot:
    relative = _canonical_path(path, context="source inventory path")
    candidate = repository.joinpath(*PurePosixPath(relative).parts)
    _require_unlinked_components(repository, candidate)
    try:
        staging_auditor._require_exact_disk_spelling(repository, relative)
    except staging_auditor.AuditError as error:
        raise G0BuildError(str(error)) from error
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(repository)
        before = os.lstat(candidate)
    except (OSError, ValueError) as error:
        raise G0BuildError(
            f"source is absent or escapes the repository: {relative!r}"
        ) from error
    if (
        not stat.S_ISREG(before.st_mode)
        or stat.S_ISLNK(before.st_mode)
        or _is_reparse_point(before)
        or before.st_size > _MAX_INPUT_BYTES
    ):
        raise G0BuildError(
            f"source is not a bounded regular nonsymlink file: {relative!r}"
        )
    try:
        raw = _read_regular_bytes(candidate)
        after = os.lstat(candidate)
    except OSError as error:
        raise G0BuildError(f"source cannot be read: {relative!r}") from error
    if len(raw) != before.st_size or _stat_signature(before) != _stat_signature(after):
        raise G0BuildError(f"source changed while being read: {relative!r}")
    return FileSnapshot(
        absolute_path=candidate,
        byte_count=len(raw),
        git_mode=git_mode,
        path=relative,
        raw=raw,
        sha256=sha256_bytes(raw),
        stat_signature=_stat_signature(before),
    )


def _snapshot_external_file(
    path: Path, *, context: str
) -> tuple[bytes, tuple[int, ...]]:
    try:
        candidate = path.resolve(strict=True)
        before = os.lstat(path)
    except OSError as error:
        raise G0BuildError(f"{context} is absent or inaccessible") from error
    if (
        not stat.S_ISREG(before.st_mode)
        or stat.S_ISLNK(before.st_mode)
        or _is_reparse_point(before)
        or before.st_size > _MAX_JSON_BYTES
    ):
        raise G0BuildError(f"{context} must be a bounded regular nonsymlink file")
    try:
        raw = _read_regular_bytes(candidate)
        after = os.lstat(path)
    except OSError as error:
        raise G0BuildError(f"{context} cannot be read") from error
    signature = _stat_signature(before)
    if len(raw) != before.st_size or signature != _stat_signature(after):
        raise G0BuildError(f"{context} changed while being read")
    return raw, (*signature, len(raw), int(sha256_bytes(raw), 16))


def _assert_external_unchanged(
    path: Path,
    expected: tuple[int, ...],
    *,
    context: str,
) -> None:
    try:
        raw = _read_regular_bytes(path.resolve(strict=True))
        metadata = os.lstat(path)
    except OSError as error:
        raise G0BuildError(f"{context} vanished during the build") from error
    observed = (
        *_stat_signature(metadata),
        len(raw),
        int(sha256_bytes(raw), 16),
    )
    if observed != expected:
        raise G0BuildError(f"{context} changed during the build")


def _assert_sources_unchanged(snapshots: Mapping[str, FileSnapshot]) -> None:
    for path, snapshot in snapshots.items():
        try:
            metadata = os.lstat(snapshot.absolute_path)
            raw = _read_regular_bytes(snapshot.absolute_path)
        except OSError as error:
            raise G0BuildError(f"source vanished during build: {path!r}") from error
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or _is_reparse_point(metadata)
            or _stat_signature(metadata) != snapshot.stat_signature
            or raw != snapshot.raw
        ):
            raise G0BuildError(f"source changed during build: {path!r}")


def _parse_inventory(raw: bytes) -> list[InventoryEntry]:
    record = _exact_keys(
        _parse_canonical_json(raw, context="source inventory"),
        _INVENTORY_KEYS,
        context="source inventory",
    )
    if record["schema"] != INVENTORY_SCHEMA or record["version"] != SCHEMA_VERSION:
        raise G0BuildError("source inventory schema or version changed")
    values = record["entries"]
    if type(values) is not list or not values:
        raise G0BuildError("source inventory entries must be a nonempty array")
    entries: list[InventoryEntry] = []
    for index, value in enumerate(values):
        item = _exact_keys(
            value,
            _INVENTORY_ENTRY_KEYS,
            context=f"source inventory entries[{index}]",
        )
        closure = item["functional_closure"]
        if closure is not None and closure not in CLOSURE_IDS:
            raise G0BuildError(
                f"source inventory entries[{index}].functional_closure is unknown"
            )
        mode = item["git_mode"]
        if type(mode) is not str or mode not in _GIT_MODES:
            raise G0BuildError(
                f"source inventory entries[{index}].git_mode is unsupported"
            )
        entries.append(
            InventoryEntry(
                byte_count=_nonnegative_integer(
                    item["byte_count"],
                    context=f"source inventory entries[{index}].byte_count",
                ),
                classification=_slug(
                    item["classification"],
                    context=f"source inventory entries[{index}].classification",
                ),
                functional_closure=closure,
                git_mode=mode,
                path=_canonical_path(
                    item["path"],
                    context=f"source inventory entries[{index}].path",
                ),
                role=_plain_string(
                    item["role"],
                    context=f"source inventory entries[{index}].role",
                    reject_placeholder=True,
                ),
                sha256=_sha256(
                    item["sha256"],
                    context=f"source inventory entries[{index}].sha256",
                ),
            )
        )
    paths = [entry.path for entry in entries]
    if paths != sorted(paths, key=lambda item: item.encode("utf-8")):
        raise G0BuildError("source inventory paths are not in canonical byte order")
    if len(paths) != len(set(paths)):
        raise G0BuildError("source inventory contains a duplicate path")
    if any(path in CONTROL_PATHS for path in paths):
        raise G0BuildError("source inventory must not contain generated control paths")
    if ".gitattributes" not in paths:
        raise G0BuildError("source inventory must include .gitattributes")
    return entries


def _validate_execution_modes(value: object) -> None:
    if type(value) is not list or len(value) != len(EXPECTED_DESIGNS):
        raise G0BuildError("runner plan execution-mode denominator changed")
    for index, mode_value in enumerate(value):
        mode = _exact_keys(
            mode_value,
            _PLAN_MODE_KEYS,
            context=f"runner plan execution_modes[{index}]",
        )
        _sha256(
            mode["plan_sha256"],
            context=f"runner plan execution_modes[{index}].plan_sha256",
        )
    if value != list(EXPECTED_DESIGNS):
        raise G0BuildError(
            "runner plan ordered design, status, key, count, or authority changed"
        )


def _validate_runtime_environment(value: object) -> dict[str, Any]:
    environment = _exact_keys(
        value,
        RUNTIME_ENVIRONMENT_KEYS,
        context="runner deterministic runtime environment",
    )
    body = dict(environment)
    digest = _sha256(
        body.pop("environment_sha256"),
        context="runner deterministic runtime environment SHA-256",
    )
    scalar_keys = set(body) - {
        "deterministic_process_environment",
        "deterministic_solver_options",
        "version",
    }
    if (
        environment["schema"] != "waferqeq.deterministic-runtime-environment"
        or type(environment["version"]) is not int
        or environment["version"] != 2
        or environment["deterministic_process_environment"]
        != REQUIRED_PROCESS_ENVIRONMENT
        or environment["deterministic_solver_options"] != DETERMINISTIC_SOLVER_OPTIONS
        or environment["highs_version"] != "1.12.0"
        or environment["platform_system"] != "Linux"
        or environment["platform_architecture"] != "64bit"
        or environment["python_byteorder"] != "little"
        or environment["python_implementation"] != "CPython"
        or environment["scipy_solver_api"] != "scipy.optimize.milp"
        or any(
            type(environment[key]) is not str or not environment[key]
            for key in scalar_keys
        )
        or digest != sha256_bytes(canonical_json_bytes(body))
    ):
        raise G0BuildError(
            "runner deterministic Linux runtime environment authority changed"
        )
    return environment


def _parse_runner_plan(raw: bytes) -> RunnerPlanBinding:
    record = _exact_keys(
        _parse_canonical_json(raw, context="runner plan"),
        _PLAN_KEYS,
        context="runner plan",
    )
    if (
        record["status"] != RUNNER_PLAN_STATUS
        or record["protocol_file_sha256"] != PROTOCOL_FILE_SHA256
        or record["protocol_sha256"] != PROTOCOL_RECORD_SHA256
        or record["claim_boundary"] != EXACT_CLAIM_BOUNDARY
        or record["pair_custody"] != EXACT_PAIR_CUSTODY
    ):
        raise G0BuildError(
            "runner plan protocol, claim boundary, or no-prior-shard custody changed"
        )
    _validate_execution_modes(record["execution_modes"])
    readiness = _exact_keys(
        record["masked_execution_readiness"],
        _PLAN_READINESS_KEYS,
        context="runner plan masked_execution_readiness",
    )
    if (
        readiness["execution_census"] != ZERO_EXECUTION_CENSUS
        or readiness["outcomes_observed"] is not False
        or readiness["status"] != MASKED_READINESS_STATUS
        or readiness["gate_identity_sha256"] != MASKED_GATE_IDENTITY_SHA256
        or type(readiness["validated_spec_template_count"]) is not int
        or readiness["validated_spec_template_count"] != 1120
    ):
        raise G0BuildError(
            "runner plan zero-outcome masked readiness authority changed"
        )
    for field in (
        "receipt_file_sha256",
        "record_sha256",
        "source_binding_sha256",
    ):
        _sha256(readiness[field], context=f"runner plan readiness.{field}")

    closure = _exact_keys(
        record["execution_source_closure"],
        _PLAN_CLOSURE_KEYS,
        context="runner plan execution_source_closure",
    )
    if (
        closure["closure_sha256_scope"] != RUNNER_CLOSURE_SCOPE
        or type(closure["file_count"]) is not int
        or closure["file_count"] != CLOSURE_COUNTS[RUNNER_CLOSURE_ID]
    ):
        raise G0BuildError("runner plan source-closure scope or denominator changed")
    files_value = closure["files"]
    if type(files_value) is not list or len(files_value) != closure["file_count"]:
        raise G0BuildError("runner plan source-closure file denominator changed")
    files: list[dict[str, Any]] = []
    for index, file_value in enumerate(files_value):
        item = _exact_keys(
            file_value,
            _PLAN_FILE_KEYS,
            context=f"runner plan source files[{index}]",
        )
        files.append(
            {
                "byte_count": _nonnegative_integer(
                    item["byte_count"],
                    context=f"runner plan source files[{index}].byte_count",
                ),
                "path": _canonical_path(
                    item["path"],
                    context=f"runner plan source files[{index}].path",
                ),
                "sha256": _sha256(
                    item["sha256"],
                    context=f"runner plan source files[{index}].sha256",
                ),
            }
        )
    paths = [item["path"] for item in files]
    if paths != sorted(paths, key=lambda item: item.encode("utf-8")) or len(
        paths
    ) != len(set(paths)):
        raise G0BuildError("runner plan source paths are not sorted and unique")
    disclosure_records = [item for item in files if item["path"] == DISCLOSURE_PATH]
    if disclosure_records != [
        {
            "byte_count": DISCLOSURE_BYTE_COUNT,
            "path": DISCLOSURE_PATH,
            "sha256": DISCLOSURE_FILE_SHA256,
        }
    ]:
        raise G0BuildError(
            "runner plan must contain exactly one pinned sanitized disclosure"
        )
    if paths.count(PREFLIGHT_RECEIPT_PATH) != 1:
        raise G0BuildError(
            "runner plan must contain exactly one retained Protocol-M preflight"
        )
    environment = _validate_runtime_environment(closure["runtime_environment"])
    closure_payload = {"files": files, "runtime_environment": environment}
    retained = _sha256(
        closure["closure_sha256"],
        context="runner plan execution_source_closure.closure_sha256",
    )
    if retained != sha256_bytes(canonical_json_bytes(closure_payload)):
        raise G0BuildError("runner plan source-closure authority is not recomputable")
    return RunnerPlanBinding(files=tuple(files), readiness=dict(readiness))


def _schema_values(value: object) -> set[str]:
    schemas: set[str] = set()
    pending = [value]
    while pending:
        current = pending.pop()
        if type(current) is dict:
            schema = current.get("schema")
            if type(schema) is str:
                schemas.add(schema)
            pending.extend(current.values())
        elif type(current) is list:
            pending.extend(current)
    return schemas


def _reject_prohibited_source(path: str, raw: bytes) -> None:
    folded = path.casefold()
    basename = PurePosixPath(folded).name
    if (
        folded == PACKAGE_RECEIPT_PATH
        or folded in ANCHOR_PATHS
        or folded in staging_auditor.BUILT_IN_PROHIBITED_EXACT_PATHS
        or any(
            folded.startswith(prefix)
            for prefix in staging_auditor.BUILT_IN_PROHIBITED_PREFIXES
        )
        or _SHARD_BASENAME_RE.fullmatch(basename) is not None
    ):
        raise G0BuildError(f"prohibited private or production artifact: {path!r}")
    if not folded.endswith(".json") or len(raw) > _MAX_JSON_BYTES:
        return
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return
    prohibited = sorted(_schema_values(value).intersection(FORBIDDEN_ARTIFACT_SCHEMAS))
    if prohibited:
        raise G0BuildError(
            f"production outcome/custody schema appears in C0 source {path!r}: "
            f"{prohibited!r}"
        )


def _validate_phase3_and_portfolio(entries: Sequence[InventoryEntry]) -> None:
    by_closure: dict[str, list[InventoryEntry]] = defaultdict(list)
    for entry in entries:
        if entry.functional_closure is not None:
            by_closure[entry.functional_closure].append(entry)
    observed_phase3 = {
        entry.role: entry.path for entry in by_closure[PHASE3_CLOSURE_ID]
    }
    if (
        len(observed_phase3) != CLOSURE_COUNTS[PHASE3_CLOSURE_ID]
        or observed_phase3 != PHASE3_ROLE_PATHS
    ):
        raise G0BuildError("Phase-3 closure is not the exact 14 reviewed role paths")
    observed_portfolio = {
        entry.role: entry.path for entry in by_closure[PORTFOLIO_CLOSURE_ID]
    }
    if (
        len(observed_portfolio) != CLOSURE_COUNTS[PORTFOLIO_CLOSURE_ID]
        or observed_portfolio != PORTFOLIO_ROLE_PATHS
    ):
        raise G0BuildError(
            "portfolio closure is not the exact five reviewed role paths"
        )
    counts = {identifier: len(by_closure[identifier]) for identifier in CLOSURE_IDS}
    if counts != CLOSURE_COUNTS:
        raise G0BuildError(f"functional closure denominators changed: {counts!r}")
    union = {
        entry.path for identifier in CLOSURE_IDS for entry in by_closure[identifier]
    }
    denominator = sum(counts.values())
    if len(union) != FUNCTIONAL_UNION_COUNT or denominator != FUNCTIONAL_UNION_COUNT:
        raise G0BuildError(
            "functional closures intersect or union denominator is not 85"
        )


def _validate_inventory_against_plan(
    entries: Sequence[InventoryEntry],
    runner_files: Sequence[Mapping[str, Any]],
) -> None:
    inventory_runner = {
        entry.path: (entry.byte_count, entry.sha256)
        for entry in entries
        if entry.functional_closure == RUNNER_CLOSURE_ID
    }
    plan_runner = {
        str(item["path"]): (int(item["byte_count"]), str(item["sha256"]))
        for item in runner_files
    }
    if inventory_runner != plan_runner:
        raise G0BuildError(
            "source inventory runner closure differs from the supplied final plan"
        )


def _validate_preflight_readiness(
    binding: RunnerPlanBinding,
    snapshots: Mapping[str, FileSnapshot],
) -> None:
    snapshot = snapshots.get(PREFLIGHT_RECEIPT_PATH)
    if snapshot is None:
        raise G0BuildError("retained Protocol-M preflight is absent from C0 sources")
    envelope = _exact_keys(
        _parse_canonical_json(snapshot.raw, context="retained Protocol-M preflight"),
        frozenset({"record", "record_sha256", "record_sha256_scope"}),
        context="retained Protocol-M preflight envelope",
    )
    record = _exact_keys(
        envelope["record"],
        frozenset(
            {
                "adapter",
                "campaign_a_custody",
                "checks",
                "execution_census",
                "gate_identity",
                "masked_plan_sha256",
                "nonclaims",
                "protocol",
                "schema",
                "source_binding",
                "status",
                "version",
            }
        ),
        context="retained Protocol-M preflight record",
    )
    record_sha256 = _sha256(
        envelope["record_sha256"],
        context="retained Protocol-M preflight record SHA-256",
    )
    adapter = record["adapter"]
    gate = _exact_keys(
        record["gate_identity"],
        frozenset({"record", "sha256", "sha256_scope"}),
        context="retained Protocol-M gate identity",
    )
    source = _exact_keys(
        record["source_binding"],
        frozenset(
            {
                "file_count",
                "files",
                "primary_execution_source_file_count",
                "primary_execution_source_path_set_sha256",
                "schema",
                "source_binding_sha256",
                "source_binding_sha256_scope",
                "version",
            }
        ),
        context="retained Protocol-M source binding",
    )
    source_files = source["files"]
    expected_source_files = [
        dict(item) for item in binding.files if item["path"] != PREFLIGHT_RECEIPT_PATH
    ]
    source_sha256 = _sha256(
        source["source_binding_sha256"],
        context="retained Protocol-M source binding SHA-256",
    )
    primary_path_set_sha256 = _sha256(
        source["primary_execution_source_path_set_sha256"],
        context="retained Protocol-M primary execution path-set SHA-256",
    )
    if (
        envelope["record_sha256_scope"] != RECORD_SHA256_SCOPE
        or record_sha256 != sha256_bytes(canonical_json_bytes(record))
        or record["schema"] != PREFLIGHT_SCHEMA
        or type(record["version"]) is not int
        or record["version"] != 2
        or record["status"] != PREFLIGHT_STATUS
        or record["execution_census"] != ZERO_EXECUTION_CENSUS
        or record["masked_plan_sha256"] != MASKED_PLAN_SHA256
        or type(adapter) is not dict
        or adapter.get("cell_count") != 1120
        or gate["sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-gate-identity-record-v1"
        or gate["sha256"] != MASKED_GATE_IDENTITY_SHA256
        or gate["sha256"] != sha256_bytes(canonical_json_bytes(gate["record"]))
        or type(source_files) is not list
        or source["file_count"] != len(source_files)
        or source["file_count"] != 65
        or source_files != expected_source_files
        or source["primary_execution_source_file_count"]
        != PREFLIGHT_PRIMARY_EXECUTION_SOURCE_FILE_COUNT
        or primary_path_set_sha256 != PREFLIGHT_PRIMARY_EXECUTION_SOURCE_PATH_SET_SHA256
        or source["schema"]
        != "waferqeq.experiment017-masked-execution-preflight-source-binding"
        or source["version"] != 2
        or source["source_binding_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-files-schema-and-version-v2"
        or source_sha256
        != sha256_bytes(
            canonical_json_bytes(
                {
                    "files": source_files,
                    "schema": source["schema"],
                    "version": source["version"],
                }
            )
        )
        or record["protocol"]
        != {
            "file_sha256": PROTOCOL_FILE_SHA256,
            "receipt_file_sha256": PROTOCOL_RECEIPT_FILE_SHA256,
            "sha256": PROTOCOL_RECORD_SHA256,
            "verifier_source_sha256": PROTOCOL_VERIFIER_SOURCE_SHA256,
        }
        or record["campaign_a_custody"]
        != {
            "disclosure_file_sha256": DISCLOSURE_FILE_SHA256,
            "disclosure_record_sha256": DISCLOSURE_RECORD_SHA256,
            "raw_lifecycle_receipt_read_count": 0,
            "raw_outcome_shard_read_count": 0,
            "redaction_pointer_count": 13,
            "sanitized_disclosure_verified": True,
            "scientific_outcome_inspection_declaration_evidence_class": (
                "inherited-operator-declaration-from-v1-protocol-not-proven-by-"
                "disclosure-or-lifecycle-receipts"
            ),
        }
        or type(record["checks"]) is not dict
        or set(record["checks"]) != set(EXACT_PREFLIGHT_CHECKS)
        or any(
            record["checks"][key] is not expected
            for key, expected in EXACT_PREFLIGHT_CHECKS.items()
        )
        or type(record["nonclaims"]) is not dict
        or set(record["nonclaims"]) != set(EXACT_PREFLIGHT_NONCLAIMS)
        or any(
            record["nonclaims"][key] is not expected
            for key, expected in EXACT_PREFLIGHT_NONCLAIMS.items()
        )
    ):
        raise G0BuildError(
            "retained Protocol-M preflight or zero-outcome source binding changed"
        )
    expected_readiness = {
        "execution_census": ZERO_EXECUTION_CENSUS,
        "gate_identity_sha256": MASKED_GATE_IDENTITY_SHA256,
        "outcomes_observed": False,
        "receipt_file_sha256": snapshot.sha256,
        "record_sha256": record_sha256,
        "source_binding_sha256": source_sha256,
        "status": MASKED_READINESS_STATUS,
        "validated_spec_template_count": 1120,
    }
    if dict(binding.readiness) != expected_readiness:
        raise G0BuildError(
            "runner plan readiness differs from the retained Protocol-M preflight"
        )


def _review_record(approval: Approval | None) -> tuple[str, dict[str, Any]]:
    if approval is None:
        return (
            "owner-review-pending",
            {
                "decision": "owner-review-pending",
                "reviewed_at_utc": None,
                "reviewer_identity": None,
                "target": _PENDING_TARGET,
            },
        )
    reviewer = _plain_string(
        approval.reviewer_identity,
        context="reviewer identity",
        maximum_length=256,
        reject_placeholder=True,
    )
    repository = _plain_string(
        approval.repository,
        context="target repository",
        maximum_length=256,
        reject_placeholder=True,
    )
    if (
        _REPOSITORY_TARGET_RE.fullmatch(repository) is None
        or "example.invalid" in repository.casefold()
    ):
        raise G0BuildError(
            "target repository must be a nonreserved owner/repository or "
            "canonical GitHub HTTPS target"
        )
    scope = _plain_string(
        approval.release_scope,
        context="release scope",
        maximum_length=128,
        reject_placeholder=True,
    )
    if approval.visibility not in _VISIBILITIES:
        raise G0BuildError("target visibility must be public, private, or internal")
    try:
        parsed = dt.datetime.strptime(
            approval.reviewed_at_utc,
            "%Y-%m-%dT%H:%M:%SZ",
        )
    except (TypeError, ValueError) as error:
        raise G0BuildError(
            "review timestamp must be canonical RFC3339 UTC seconds"
        ) from error
    if parsed.strftime("%Y-%m-%dT%H:%M:%SZ") != approval.reviewed_at_utc:
        raise G0BuildError("review timestamp is not canonical RFC3339 UTC seconds")
    target = canonical_json_bytes(
        {
            "release_scope": scope,
            "repository": repository,
            "visibility": approval.visibility,
        }
    ).decode("ascii")
    return (
        "approved",
        {
            "decision": "approved",
            "reviewed_at_utc": approval.reviewed_at_utc,
            "reviewer_identity": reviewer,
            "target": target,
        },
    )


def _prohibited_policy() -> dict[str, Any]:
    rules: list[tuple[str, str, str]] = []
    for value in sorted(staging_auditor.BUILT_IN_PROHIBITED_BASENAMES):
        rules.append(("credential-material", "basename", value))
    for value in sorted(staging_auditor.BUILT_IN_PROHIBITED_COMPONENTS):
        rules.append(("credential-material", "component", value))
    for value in staging_auditor.BUILT_IN_PROHIBITED_SUFFIXES:
        rules.append(("credential-material", "suffix", value))
    for value in sorted(staging_auditor.BUILT_IN_PROHIBITED_EXACT_PATHS):
        category = (
            "production-custody-artifact"
            if value in ANCHOR_PATHS
            else "private-excluded-history"
        )
        rules.append((category, "exact", value))
    for value in staging_auditor.BUILT_IN_PROHIBITED_PREFIXES:
        rules.append(("private-excluded-history", "prefix", value.rstrip("/")))
    rules.append(("production-custody-artifact", "exact", PACKAGE_RECEIPT_PATH))
    unique = sorted(set(rules))
    return {
        "category_ids": sorted(
            {item[0] for item in unique} | set(FORBIDDEN_ARTIFACT_CLASSIFICATIONS)
        ),
        "path_rules": [
            {"id": identifier, "kind": kind, "value": value}
            for identifier, kind, value in unique
        ],
    }


def _closure_record(
    identifier: str,
    entries: Sequence[InventoryEntry],
    snapshots: Mapping[str, FileSnapshot],
) -> dict[str, Any]:
    selected = sorted(
        (
            entry
            for entry in entries
            if (
                entry.functional_closure is None
                if identifier == SUPPORT_CLOSURE_ID
                else entry.functional_closure == identifier
            )
        ),
        key=lambda entry: entry.path.encode("utf-8"),
    )
    if not selected:
        raise G0BuildError(f"required closure {identifier!r} is empty")
    members = [
        {
            "byte_count": snapshots[entry.path].byte_count,
            "git_mode": entry.git_mode,
            "ordinal": ordinal,
            "path": entry.path,
            "role": entry.role,
            "sha256": snapshots[entry.path].sha256,
        }
        for ordinal, entry in enumerate(selected, start=1)
    ]
    inventory_sha256 = sha256_bytes(canonical_json_bytes(members))
    body = {
        "authority_sha256_scope": (staging_auditor.CLOSURE_AUTHORITY_SHA256_SCOPE),
        "file_count": len(members),
        "id": identifier,
        "member_inventory_sha256": inventory_sha256,
        "members": members,
    }
    return {
        "authority_sha256": sha256_bytes(canonical_json_bytes(body)),
        **body,
    }


def _source_release_boundary_record(
    repository: Path,
    inventory_raw: bytes,
    plan_raw: bytes,
    entries: Sequence[InventoryEntry],
    runner_binding: RunnerPlanBinding,
    snapshots: Mapping[str, FileSnapshot],
    *,
    visibility: str,
    release_scope: str,
) -> dict[str, Any]:
    """Lazily invoke the read-only boundary API after this module is loaded."""

    from tools import (  # noqa: PLC0415
        verify_experiment017_source_release_boundary_v1 as boundary,
    )

    if release_scope != boundary.RELEASE_SCOPE:
        raise G0BuildError(
            "source release scope must be exactly whole-repository-source-only"
        )
    try:
        result = boundary.verify_boundary_evidence(
            repository,
            inventory_raw,
            plan_raw,
            entries,
            runner_binding,
            snapshots,
            visibility=visibility,
        )
    except boundary.BoundaryError as error:
        raise G0BuildError(f"source release boundary rejected: {error}") from error
    record = result.record()
    if (
        record.get("release_scope") != release_scope
        or record.get("visibility") != visibility
        or record.get("legal_clearance_claimed") is not False
    ):
        raise G0BuildError("source release boundary projection is inconsistent")
    return record


def build_control_packet(
    repository: Path,
    source_inventory_path: Path,
    runner_plan_path: Path,
    *,
    approval: Approval | None = None,
    authorize_repository_mutation: bool = False,
) -> ControlPacket:
    """Build but do not retain one complete canonical G0 control packet."""

    if type(authorize_repository_mutation) is not bool:
        raise G0BuildError("repository mutation authorization must be exactly bool")
    if approval is not None and not authorize_repository_mutation:
        raise G0BuildError(
            "approved packet generation requires explicit repository-mutation "
            "authorization"
        )
    try:
        root, _object_format = staging_auditor._repository_root(repository)
    except staging_auditor.AuditError as error:
        raise G0BuildError(str(error)) from error
    inventory_raw, inventory_signature = _snapshot_external_file(
        source_inventory_path,
        context="source inventory",
    )
    plan_raw, plan_signature = _snapshot_external_file(
        runner_plan_path,
        context="runner plan",
    )
    entries = _parse_inventory(inventory_raw)
    prohibited_classifications = sorted(
        {entry.classification for entry in entries}.intersection(
            {
                *_prohibited_policy()["category_ids"],
                *FORBIDDEN_ARTIFACT_CLASSIFICATIONS,
            }
        )
    )
    if prohibited_classifications:
        raise G0BuildError(
            "source inventory classifications collide with prohibited categories: "
            f"{prohibited_classifications!r}"
        )
    runner_binding = _parse_runner_plan(plan_raw)
    _validate_phase3_and_portfolio(entries)
    _validate_inventory_against_plan(entries, runner_binding.files)

    snapshots: dict[str, FileSnapshot] = {}
    for entry in entries:
        snapshot = _snapshot_repository_file(
            root,
            entry.path,
            git_mode=entry.git_mode,
        )
        if snapshot.byte_count != entry.byte_count or snapshot.sha256 != entry.sha256:
            raise G0BuildError(
                f"source bytes differ from explicit inventory: {entry.path!r}"
            )
        _reject_prohibited_source(entry.path, snapshot.raw)
        snapshots[entry.path] = snapshot

    _validate_preflight_readiness(runner_binding, snapshots)
    functional_paths = {
        entry.path for entry in entries if entry.functional_closure is not None
    }
    support_paths = {
        entry.path for entry in entries if entry.functional_closure is None
    }
    if (
        functional_paths & support_paths
        or len(functional_paths) != FUNCTIONAL_UNION_COUNT
        or functional_paths | support_paths != set(snapshots)
        or support_paths & CONTROL_PATHS
        or ".gitattributes" not in support_paths
    ):
        raise G0BuildError(
            "support closure is not the exact disjoint nonfunctional C0 partition"
        )

    gitattributes = snapshots[".gitattributes"].raw
    if b"\r" in gitattributes or b"* -text" not in gitattributes.splitlines():
        raise G0BuildError(".gitattributes must contain exact LF rule '* -text'")
    try:
        staging_auditor._validate_not_ignored(
            root,
            [entry.path for entry in entries],
        )
        staging_auditor._validate_attributes(
            root,
            [entry.path for entry in entries],
        )
    except staging_auditor.AuditError as error:
        raise G0BuildError(str(error)) from error

    status, review = _review_record(approval)
    boundary_visibility = approval.visibility if approval is not None else "internal"
    boundary_scope = (
        approval.release_scope
        if approval is not None
        else "whole-repository-source-only"
    )
    source_release_boundary = _source_release_boundary_record(
        root,
        inventory_raw,
        plan_raw,
        entries,
        runner_binding,
        snapshots,
        visibility=boundary_visibility,
        release_scope=boundary_scope,
    )

    closure_records = [
        _closure_record(identifier, entries, snapshots)
        for identifier in MANIFEST_CLOSURE_IDS
    ]
    closure_manifest = {
        "closures": closure_records,
        "schema": staging_auditor.CLOSURE_SCHEMA,
        "version": SCHEMA_VERSION,
    }
    closure_raw = canonical_json_bytes(closure_manifest, trailing_lf=True)

    allowlisted_paths = sorted(
        {*(entry.path for entry in entries), *CONTROL_PATHS},
        key=lambda item: item.encode("utf-8"),
    )
    allowlist_raw = ("\n".join(allowlisted_paths) + "\n").encode("utf-8")
    try:
        staging_auditor._parse_allowlist(allowlist_raw)
    except staging_auditor.AuditError as error:
        raise G0BuildError(str(error)) from error

    classifications: dict[str, list[dict[str, str]]] = defaultdict(list)
    for entry in entries:
        classifications[entry.classification].append(
            {"git_mode": entry.git_mode, "path": entry.path}
        )
    for path in CONTROL_PATHS:
        classifications[_CONTROL_REVIEW_CLASSIFICATION].append(
            {"git_mode": "100644", "path": path}
        )
    classification_records = [
        {
            "id": identifier,
            "members": sorted(
                members,
                key=lambda item: item["path"].encode("utf-8"),
            ),
        }
        for identifier, members in sorted(classifications.items())
    ]

    policy = {
        "allowlist": {
            "entry_count": len(allowlisted_paths),
            "path": ALLOWLIST_PATH,
            "sha256": sha256_bytes(allowlist_raw),
        },
        "classifications": classification_records,
        "prohibited": _prohibited_policy(),
        "required_closure_manifests": [
            {
                "path": CLOSURE_MANIFEST_PATH,
                "sha256": sha256_bytes(closure_raw),
            }
        ],
        "required_closures": [
            {
                "authority_sha256": closure["authority_sha256"],
                "file_count": closure["file_count"],
                "id": closure["id"],
            }
            for closure in closure_records
        ],
        "review": review,
        "schema": staging_auditor.POLICY_SCHEMA,
        "source_release_boundary": source_release_boundary,
        "status": status,
        "version": SCHEMA_VERSION,
    }
    policy_raw = canonical_json_bytes(policy, trailing_lf=True)
    for context, raw in (
        ("required-closure manifest", closure_raw),
        ("staging policy", policy_raw),
    ):
        try:
            staging_auditor._parse_canonical_json(raw, context=context)
        except staging_auditor.AuditError as error:
            raise G0BuildError(str(error)) from error

    _assert_sources_unchanged(snapshots)
    _assert_external_unchanged(
        source_inventory_path,
        inventory_signature,
        context="source inventory",
    )
    _assert_external_unchanged(
        runner_plan_path,
        plan_signature,
        context="runner plan",
    )
    return ControlPacket(
        files={
            ALLOWLIST_PATH: allowlist_raw,
            CLOSURE_MANIFEST_PATH: closure_raw,
            POLICY_PATH: policy_raw,
        },
        functional_union_count=FUNCTIONAL_UNION_COUNT,
        policy_status=status,
        repository_mutation_authorized=authorize_repository_mutation,
        runner_plan_raw=plan_raw,
        source_entry_count=len(entries),
        source_inventory_raw=inventory_raw,
        source_repository=root,
        support_source_count=len(support_paths),
    )


def _safe_output_root(root: Path) -> Path:
    if not isinstance(root, Path):
        raise G0BuildError("output root must be a pathlib.Path")
    absolute = Path(os.path.abspath(root))
    current = Path(absolute.anchor)
    try:
        components = absolute.parts[1:]
        for component in components:
            current /= component
            metadata = os.lstat(current)
            if stat.S_ISLNK(metadata.st_mode) or _is_reparse_point(metadata):
                raise G0BuildError(
                    f"output root traverses a symlink or reparse point: {current}"
                )
        metadata = os.lstat(absolute)
        resolved = absolute.resolve(strict=True)
    except G0BuildError:
        raise
    except OSError as error:
        raise G0BuildError(
            "output root must already exist and be accessible"
        ) from error
    if not stat.S_ISDIR(metadata.st_mode):
        raise G0BuildError("output root must be a nonsymlink directory")
    return resolved


def _paths_overlap(left: Path, right: Path) -> bool:
    return left == right or left in right.parents or right in left.parents


def _validate_output_parent(root: Path, parent: Path) -> None:
    try:
        parent.relative_to(root)
    except ValueError as error:
        raise G0BuildError("control target parent escapes output root") from error
    current = root
    for component in parent.relative_to(root).parts:
        current /= component
        try:
            metadata = os.lstat(current)
            resolved = current.resolve(strict=True)
            resolved.relative_to(root)
        except (OSError, ValueError) as error:
            raise G0BuildError(
                f"control target parent is inaccessible or escapes: {current}"
            ) from error
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or _is_reparse_point(metadata)
        ):
            raise G0BuildError(
                f"control target parent is not an unlinked directory: {current}"
            )


def _ensure_output_parent(
    root: Path,
    parent: Path,
    created: dict[Path, CreatedDirectoryIdentity],
) -> None:
    try:
        relative = parent.relative_to(root)
    except ValueError as error:
        raise G0BuildError("control target parent escapes output root") from error
    current = root
    for component in relative.parts:
        current /= component
        try:
            current.mkdir()
        except FileExistsError:
            pass
        except OSError as error:
            raise G0BuildError(f"cannot create control parent: {current}") from error
        else:
            metadata = os.lstat(current)
            created[current] = CreatedDirectoryIdentity(
                stat_signature=_stat_signature(metadata),
                target=current,
            )
        try:
            metadata = os.lstat(current)
        except OSError as error:
            raise G0BuildError(f"control parent vanished: {current}") from error
        if (
            not stat.S_ISDIR(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or _is_reparse_point(metadata)
        ):
            raise G0BuildError(
                f"control parent is not an unlinked directory: {current}"
            )
    _validate_output_parent(root, parent)


def _conditional_unlink_installed(identity: InstalledIdentity) -> bool:
    try:
        metadata = os.lstat(identity.target)
        if (
            stat.S_ISREG(metadata.st_mode)
            and not stat.S_ISLNK(metadata.st_mode)
            and not _is_reparse_point(metadata)
            and _stat_signature(metadata) == identity.stat_signature
            and _read_regular_bytes(identity.target) == identity.raw
        ):
            identity.target.unlink()
            return True
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return False


def _atomic_install_no_replace(raw: bytes, target: Path) -> InstalledIdentity:
    """Install one regular file with an atomic fail-if-target-exists link."""

    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.name}.g0-",
        dir=target.parent,
    )
    temporary = Path(temporary_name)
    linked = False
    try:
        with os.fdopen(file_descriptor, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_metadata = os.lstat(temporary)
        if (
            not stat.S_ISREG(temporary_metadata.st_mode)
            or stat.S_ISLNK(temporary_metadata.st_mode)
            or _is_reparse_point(temporary_metadata)
        ):
            raise G0BuildError("publication temporary is not a regular file")
        try:
            os.link(temporary, target)
        except FileExistsError as error:
            raise G0BuildError(
                f"control publication refuses existing target: {target}"
            ) from error
        linked = True
        try:
            if not os.path.samefile(temporary, target):
                raise G0BuildError("atomic publication link identity changed")
        except OSError as error:
            raise G0BuildError("cannot compare publication link identity") from error
        temporary.unlink()
        linked = False
        metadata = os.lstat(target)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or stat.S_ISLNK(metadata.st_mode)
            or _is_reparse_point(metadata)
            or _read_regular_bytes(target) != raw
        ):
            raise G0BuildError("atomic publication target identity changed")
        return InstalledIdentity(
            raw=raw,
            stat_signature=_stat_signature(metadata),
            target=target,
        )
    except BaseException:
        if linked:
            try:
                if os.path.samefile(temporary, target):
                    target.unlink()
            except OSError:
                pass
        raise
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def _after_atomic_install(_identity: InstalledIdentity, _ordinal: int) -> None:
    """Deterministic no-op fault-injection seam for publication tests."""


def _rollback_publication(
    installed: Sequence[InstalledIdentity],
    created_directories: Mapping[Path, CreatedDirectoryIdentity],
) -> list[str]:
    failures: list[str] = []
    for identity in reversed(installed):
        try:
            metadata = os.lstat(identity.target)
        except FileNotFoundError:
            continue
        except OSError as error:
            failures.append(f"cannot inspect {identity.target}: {error}")
            continue
        if (
            stat.S_ISREG(metadata.st_mode)
            and not stat.S_ISLNK(metadata.st_mode)
            and not _is_reparse_point(metadata)
            and _stat_signature(metadata) == identity.stat_signature
            and _read_regular_bytes(identity.target) == identity.raw
        ):
            try:
                identity.target.unlink()
            except OSError as error:
                failures.append(f"cannot remove {identity.target}: {error}")
    for identity in sorted(
        created_directories.values(),
        key=lambda item: len(item.target.parts),
        reverse=True,
    ):
        try:
            metadata = os.lstat(identity.target)
        except FileNotFoundError:
            continue
        except OSError as error:
            failures.append(f"cannot inspect {identity.target}: {error}")
            continue
        if _stat_signature(metadata) == identity.stat_signature:
            try:
                identity.target.rmdir()
            except OSError:
                pass
    return failures


def _policy_boundary_target(policy: Mapping[str, Any]) -> tuple[str, str]:
    status = policy.get("status")
    review = policy.get("review")
    if type(review) is not dict:
        raise G0BuildError("staging policy review is malformed")
    if status == "owner-review-pending":
        return "internal", "whole-repository-source-only"
    if status != "approved":
        raise G0BuildError("staging policy status is unsupported")
    target_raw = review.get("target")
    if type(target_raw) is not str:
        raise G0BuildError("approved staging target is malformed")
    try:
        target = json.loads(
            target_raw,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except (G0BuildError, json.JSONDecodeError) as error:
        raise G0BuildError("approved staging target is not canonical JSON") from error
    if (
        type(target) is not dict
        or set(target) != {"release_scope", "repository", "visibility"}
        or canonical_json_bytes(target).decode("ascii") != target_raw
        or target["visibility"] not in _VISIBILITIES
        or target["release_scope"] != "whole-repository-source-only"
    ):
        raise G0BuildError("approved staging boundary target changed")
    return target["visibility"], target["release_scope"]


def _reverify_control_packet_boundary(
    packet: ControlPacket,
    source_root: Path,
) -> None:
    if (
        set(packet.files) != CONTROL_PATHS
        or any(type(raw) is not bytes for raw in packet.files.values())
        or type(packet.source_inventory_raw) is not bytes
        or type(packet.runner_plan_raw) is not bytes
    ):
        raise G0BuildError("control packet evidence or control path set is malformed")
    try:
        policy = staging_auditor._parse_canonical_json(
            packet.files[POLICY_PATH],
            context="staging policy",
        )
    except staging_auditor.AuditError as error:
        raise G0BuildError(str(error)) from error
    if policy.get("status") != packet.policy_status:
        raise G0BuildError("packet policy status differs from retained policy")
    visibility, release_scope = _policy_boundary_target(policy)

    entries = _parse_inventory(packet.source_inventory_raw)
    runner_binding = _parse_runner_plan(packet.runner_plan_raw)
    _validate_phase3_and_portfolio(entries)
    _validate_inventory_against_plan(entries, runner_binding.files)
    snapshots: dict[str, FileSnapshot] = {}
    for entry in entries:
        snapshot = _snapshot_repository_file(
            source_root,
            entry.path,
            git_mode=entry.git_mode,
        )
        if snapshot.byte_count != entry.byte_count or snapshot.sha256 != entry.sha256:
            raise G0BuildError(
                f"source bytes differ from packet inventory: {entry.path!r}"
            )
        _reject_prohibited_source(entry.path, snapshot.raw)
        snapshots[entry.path] = snapshot
    _validate_preflight_readiness(runner_binding, snapshots)
    expected = _source_release_boundary_record(
        source_root,
        packet.source_inventory_raw,
        packet.runner_plan_raw,
        entries,
        runner_binding,
        snapshots,
        visibility=visibility,
        release_scope=release_scope,
    )
    expected_allowlisted_paths = sorted(
        {*(entry.path for entry in entries), *CONTROL_PATHS},
        key=lambda item: item.encode("utf-8"),
    )
    try:
        retained_allowlisted_paths = staging_auditor._parse_allowlist(
            packet.files[ALLOWLIST_PATH]
        )
        if retained_allowlisted_paths != expected_allowlisted_paths:
            raise G0BuildError(
                "retained allowlist differs from exact source inventory plus controls"
            )
        manifest = staging_auditor._parse_canonical_json(
            packet.files[CLOSURE_MANIFEST_PATH],
            context="required-closure manifest",
        )
        (
            expected_modes,
            _classification_summary,
            required_by_policy,
            _review,
            _prohibited_categories,
            retained_boundary,
        ) = staging_auditor._validate_policy(
            policy,
            policy_raw=packet.files[POLICY_PATH],
            allowlist_raw=packet.files[ALLOWLIST_PATH],
            closure_raw=packet.files[CLOSURE_MANIFEST_PATH],
            allowlisted_paths=retained_allowlisted_paths,
            require_approved=(packet.policy_status == "approved"),
        )
        staging_auditor._validate_closure_manifest(
            manifest,
            required_by_policy=required_by_policy,
            allowlisted_paths=retained_allowlisted_paths,
            expected_modes=expected_modes,
            snapshots=snapshots,
        )
        reconstructed_inventory_raw = (
            staging_auditor._reconstructed_source_inventory_raw(policy, manifest)
        )
    except staging_auditor.AuditError as error:
        raise G0BuildError(f"retained control packet is invalid: {error}") from error
    if sha256_bytes(reconstructed_inventory_raw) != expected["inventory_sha256"]:
        raise G0BuildError(
            "retained controls do not reconstruct the exact source inventory"
        )
    if canonical_json_bytes(retained_boundary) != canonical_json_bytes(expected):
        raise G0BuildError(
            "retained source_release_boundary differs byte-for-byte from revalidation"
        )
    functional_count = sum(entry.functional_closure is not None for entry in entries)
    support_count = len(entries) - functional_count
    if (
        packet.functional_union_count != functional_count
        or functional_count != FUNCTIONAL_UNION_COUNT
        or packet.source_entry_count != len(entries)
        or packet.support_source_count != support_count
    ):
        raise G0BuildError("ControlPacket source denominators are inconsistent")
    _assert_sources_unchanged(snapshots)


def write_control_packet(
    packet: ControlPacket,
    output_root: Path,
    *,
    repository_audit: bool = False,
) -> dict[str, Any] | None:
    """Publish controls without overwrite, overlap, or detached approval."""

    if type(packet) is not ControlPacket:
        raise G0BuildError("packet must be exactly ControlPacket")
    if type(packet.repository_mutation_authorized) is not bool:
        raise G0BuildError("packet repository_mutation_authorized must be exactly bool")
    if type(repository_audit) is not bool:
        raise G0BuildError("repository_audit must be exactly bool")
    root = _safe_output_root(output_root)
    source_root = _safe_output_root(packet.source_repository)
    same_repository = os.path.samefile(root, source_root)
    if same_repository:
        if not packet.repository_mutation_authorized or not repository_audit:
            raise G0BuildError(
                "repository publication requires explicit mutation authorization "
                "and prestage audit"
            )
    else:
        if _paths_overlap(root, source_root):
            raise G0BuildError(
                "detached output root must not equal, contain, or be contained by "
                "the source repository"
            )
        if repository_audit:
            raise G0BuildError("repository audit is valid only at the source root")
        if packet.policy_status != "owner-review-pending":
            raise G0BuildError("approved packets cannot be published detached")
    if packet.policy_status == "approved" and (
        not same_repository
        or not packet.repository_mutation_authorized
        or not repository_audit
    ):
        raise G0BuildError(
            "approved publication requires the authorized exact source repository"
        )

    # This is the final read-only gate. It runs after destination identity and
    # authorization checks and before parent creation or temporary-file output.
    _reverify_control_packet_boundary(packet, source_root)

    targets = {
        relative: root.joinpath(*PurePosixPath(relative).parts)
        for relative in packet.files
    }
    installed: list[InstalledIdentity] = []
    created_directories: dict[Path, CreatedDirectoryIdentity] = {}
    try:
        for ordinal, relative in enumerate(
            sorted(packet.files, key=lambda item: item.encode("utf-8")),
            start=1,
        ):
            target = targets[relative]
            _ensure_output_parent(root, target.parent, created_directories)
            _validate_output_parent(root, target.parent)
            identity = _atomic_install_no_replace(packet.files[relative], target)
            installed.append(identity)
            _after_atomic_install(identity, ordinal)
        for identity in installed:
            metadata = os.lstat(identity.target)
            if (
                _stat_signature(metadata) != identity.stat_signature
                or _read_regular_bytes(identity.target) != identity.raw
            ):
                raise G0BuildError(
                    f"published control changed before audit: {identity.target}"
                )
        audit_result: dict[str, Any] | None = None
        if repository_audit:
            try:
                audit_result = staging_auditor.audit(
                    root,
                    mode="prestage",
                    require_approved=(packet.policy_status == "approved"),
                )
            except staging_auditor.AuditError as error:
                raise G0BuildError(
                    f"generated packet failed auditor prestage: {error}"
                ) from error
        return audit_result
    except BaseException as error:
        rollback_failures = _rollback_publication(installed, created_directories)
        if rollback_failures:
            raise G0BuildError(
                f"{error}; rollback could not remove builder identities: "
                + "; ".join(rollback_failures)
            ) from error
        raise


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Build deterministic, privacy-safe Experiment 017 G0 source controls "
            "without staging, committing, or running outcomes."
        )
    )
    parser.add_argument("--repository", type=Path, default=Path.cwd())
    parser.add_argument("--source-inventory", type=Path, required=True)
    parser.add_argument("--runner-plan", type=Path, required=True)
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument(
        "--output-root",
        type=Path,
        help="write a pending candidate below an existing detached output root",
    )
    destination.add_argument(
        "--write-repository-controls",
        action="store_true",
        help=(
            "atomically write absent controls into the repository and run "
            "the read-only prestage auditor"
        ),
    )
    parser.add_argument(
        "--approve",
        action="store_true",
        help="deliberately build an owner-approved repository packet",
    )
    parser.add_argument("--reviewer-identity")
    parser.add_argument("--target-repository")
    parser.add_argument(
        "--target-visibility",
        choices=tuple(sorted(_VISIBILITIES)),
    )
    parser.add_argument("--release-scope")
    parser.add_argument("--reviewed-at-utc")
    return parser


def _approval_from_arguments(arguments: argparse.Namespace) -> Approval | None:
    values = (
        arguments.reviewer_identity,
        arguments.target_repository,
        arguments.target_visibility,
        arguments.release_scope,
        arguments.reviewed_at_utc,
    )
    if not arguments.approve:
        if any(value is not None for value in values):
            raise G0BuildError("approval fields require the deliberate --approve flag")
        return None
    if not arguments.write_repository_controls:
        raise G0BuildError(
            "--approve requires --write-repository-controls and prestage audit"
        )
    if any(value is None for value in values):
        raise G0BuildError(
            "--approve requires reviewer, repository, visibility, release scope, "
            "and reviewed-at UTC"
        )
    return Approval(
        release_scope=arguments.release_scope,
        repository=arguments.target_repository,
        reviewed_at_utc=arguments.reviewed_at_utc,
        reviewer_identity=arguments.reviewer_identity,
        visibility=arguments.target_visibility,
    )


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        approval = _approval_from_arguments(arguments)
        packet = build_control_packet(
            arguments.repository,
            arguments.source_inventory,
            arguments.runner_plan,
            approval=approval,
            authorize_repository_mutation=(arguments.write_repository_controls),
        )
        output_root = (
            arguments.repository
            if arguments.write_repository_controls
            else arguments.output_root
        )
        audit_result = write_control_packet(
            packet,
            output_root,
            repository_audit=arguments.write_repository_controls,
        )
        result = {
            "controls": [
                {
                    "byte_count": len(packet.files[path]),
                    "path": path,
                    "sha256": sha256_bytes(packet.files[path]),
                }
                for path in sorted(packet.files)
            ],
            "functional_union_count": packet.functional_union_count,
            "policy_status": packet.policy_status,
            "prestage_audit_status": (
                audit_result["status"] if audit_result is not None else None
            ),
            "schema": BUILD_SCHEMA,
            "source_entry_count": packet.source_entry_count,
            "support_source_count": packet.support_source_count,
            "status": "g0-source-controls-built",
            "version": SCHEMA_VERSION,
        }
        sys.stdout.buffer.write(canonical_json_bytes(result, trailing_lf=True))
        return 0
    except (G0BuildError, OSError) as error:
        failure = {
            "error": str(error),
            "schema": BUILD_SCHEMA,
            "status": "failed",
            "version": SCHEMA_VERSION,
        }
        sys.stdout.buffer.write(canonical_json_bytes(failure, trailing_lf=True))
        return 1


if __name__ == "__main__":
    from tools import build_experiment017_g0_source_controls_v1 as canonical_builder

    raise SystemExit(canonical_builder.main())
