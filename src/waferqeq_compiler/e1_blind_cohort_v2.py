"""Prospective E1 v2 split amendment and operational freeze gate.

This module does not fetch a beacon, derive a beacon root, generate cases,
run a solver, or expose an authoritative cohort builder.  It only:

* validates the prospective v2 amendment;
* computes a deterministic *synthetic/test* stratified group split from an
  already supplied 256-bit root; and
* fails closed unless the separately frozen operational prerequisites for a
  future authoritative invocation are all present and content-addressed.

The v1 generator remains the source of the 24 group definitions and case
construction.  The amendment changes only how those groups are split and how
the exact-reference denominator is gated.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
from typing import Any

from .e1_blind_cohort import (
    HashRng,
    RNG_DOMAIN,
    FreezeMismatch,
    file_sha256,
    validate_freeze_spec,
)


AMENDMENT_SCHEMA = "waferqeq.e1-blind-cohort-amendment"
AMENDMENT_VERSION = 2
AMENDMENT_STATUS = "freeze-candidate-uncommitted-and-not-externally-timestamped"
OPERATIONAL_INDEX_SCHEMA = "waferqeq.e1-operational-freeze-index"
OPERATIONAL_INDEX_VERSION = 1
EXACT_LIMITS_SCHEMA = "waferqeq.e1-exact-execution-limits"
VERIFIER_CLOSURE_SCHEMA = "waferqeq.nist-beacon-verifier-source-closure"
EVIDENCE_CONTRACT_SCHEMA = "waferqeq.nist-beacon-dual-verifier-evidence-contract"
TARGET_PULSE_TIME = "2026-08-10T00:00:00Z"
FREEZE_DEADLINE = "2026-08-09T23:59:59Z"
SOURCE_RELATIVE_PATH = "src/waferqeq_compiler/e1_blind_cohort_v2.py"
REPO_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_OPERATIONAL_INDEX_PATH = "docs/paper/e1-operational-freeze-index-v1.json"
EXPECTED_AMENDMENT_PATH = "docs/paper/e1-blind-cohort-amendment-v2.json"

_PROTECTED_PREREGISTRATION = {
    "path": "docs/paper/a12-e1-preregistration-v1.json",
    "sha256": "67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf",
}
_PROTECTED_V1_SPEC = {
    "path": "docs/paper/e1-blind-cohort-freeze-candidate-v1.json",
    "sha256": "e9d49d80b310c563f5d695b509ab175ee31a54b5b2476e62e96315e512dff0b3",
}
_EXPECTED_SPLIT = {
    "algorithm": (
        "independent Fisher-Yates permutations of lexicographically sorted "
        "intended-feasible and intended-infeasible v1 group IDs"
    ),
    "blind_feasible_group_count": 8,
    "blind_infeasible_group_count": 8,
    "feasible_permutation_domain": "split-feasible-v2",
    "group_integrity": "whole-generator-group",
    "infeasible_permutation_domain": "split-infeasible-v2",
    "validation_assignment": ("first four groups of each stratum permutation"),
    "validation_feasible_group_count": 4,
    "validation_infeasible_group_count": 4,
}
_EXPECTED_DENOMINATOR = {
    "blind_intended_feasible_case_count": 80,
    "confirmatory_quality_gate": (
        "all 80 intended-feasible blind cases are exact-complete"
    ),
    "exact_complete_definition": (
        "E-star, B-star, and canonicalization complete with zero numerical "
        "gap, exact integer-row replay, and independent schedule verification"
    ),
    "failure_policy": (
        "fail-confirmatory-quality-gate-with-no-imputation-replacement-"
        "resampling-cohort-transfer-seed-change-or-denominator-relaxation"
    ),
    "primary_sampling_unit": "generator-group",
    "required_blind_exact_complete_case_count": 80,
}
_REQUIRED_LIMIT_FIELDS = (
    "calibration_data_policy",
    "calibration_evidence",
    "canonicalization_feasibility_query_limit",
    "case_order",
    "documented_infrastructure_failure_policy",
    "exact_complete_statuses",
    "hard_memory_limit_bytes",
    "horizon_policy",
    "incumbent_policy",
    "integrality_tolerance",
    "machine_class",
    "max_parallel_cases",
    "no_adaptive_retry",
    "no_cap_change_after_outcome",
    "no_denominator_relaxation",
    "per_milp_query_node_limit",
    "per_milp_query_time_limit_seconds",
    "presolve",
    "process_crash_policy",
    "solver_determinism_settings",
    "solver_random_seed",
    "thread_count",
    "tool_versions",
    "total_case_wall_limit_seconds",
)
_REQUIRED_EVIDENCE_ARTIFACTS = (
    "anchor_pulse_bytes",
    "candidate_pulse_bytes",
    "candidate_predecessor_bytes",
    "candidate_successor_bytes",
    "certificate_bytes",
    "http_metadata",
    "intervening_pulse_bytes",
    "next_response_bytes",
    "previous_response_bytes",
    "target_response_bytes",
)
_REQUIRED_AGREEMENT_FIELDS = (
    "candidate_uri",
    "chain_valid",
    "firstness",
    "output_value",
    "signature_valid",
    "timestamp",
)
_REQUIRED_EVIDENCE_CONTRACT_FIELDS = (
    "accepted_status_code_mask",
    "agreement_fields",
    "api_schema_version",
    "certificate_policy",
    "chain_validity_definition",
    "failure_policy",
    "firstness_definition",
    "official_https_endpoints",
    "output_value_normalization",
    "polling_outage_retry_policy",
    "required_raw_artifacts",
    "schema",
    "selection_target_utc",
    "timestamp_field_and_millisecond_conversion",
    "unavailable_after_seconds",
    "version",
    "status",
)
_CHAIN_VALIDITY_DEFINITION = (
    "recompute outputValue; verify the certificate-bound signature; validate "
    "certificate identity and validity, URI-chain-pulse-time relations, "
    "predecessor linkage, and the frozen accepted status-code mask"
)
_FIRSTNESS_DEFINITION = (
    "the candidate is the first chain-valid pulse with timestamp at or after "
    "the target, established from archived target, next, and previous "
    "responses plus every intervening pulse"
)


@dataclass(frozen=True, slots=True)
class SyntheticStratifiedGroupSplit:
    """Non-authoritative test split with two independent permutations."""

    authority: str
    feasible_permutation: tuple[str, ...]
    infeasible_permutation: tuple[str, ...]
    validation_groups: tuple[str, ...]
    blind_groups: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.authority != "synthetic-test-vector-only-not-cohort-evidence":
            raise FreezeMismatch("v2 test split cannot carry authority")
        if len(self.feasible_permutation) != 12:
            raise FreezeMismatch("v2 feasible permutation must contain 12 groups")
        if len(self.infeasible_permutation) != 12:
            raise FreezeMismatch("v2 infeasible permutation must contain 12 groups")
        if len(self.validation_groups) != 8 or len(self.blind_groups) != 16:
            raise FreezeMismatch(
                "v2 split must contain 8 validation and 16 blind groups"
            )
        all_groups = self.validation_groups + self.blind_groups
        if len(set(all_groups)) != 24:
            raise FreezeMismatch("v2 split does not partition 24 unique groups")


@dataclass(frozen=True, slots=True)
class OperationalFreezeBinding:
    """Content addresses required by a future authoritative wrapper."""

    amendment_spec_sha256: str
    exact_execution_limits_manifest_sha256: str
    beacon_evidence_contract_sha256: str
    verifier_source_closure_sha256: tuple[str, str]
    operational_freeze_commit_sha: str
    operational_timestamp_receipt_sha256: str


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _require_sha256(name: str, value: object) -> str:
    if not _is_sha256(value):
        raise FreezeMismatch(f"{name} must be a lowercase SHA-256 digest")
    assert isinstance(value, str)
    return value


def _parse_utc(value: object, name: str) -> datetime:
    if not isinstance(value, str) or not value.endswith("Z"):
        raise FreezeMismatch(f"{name} must be a canonical UTC timestamp")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as error:
        raise FreezeMismatch(f"{name} is not a valid timestamp") from error
    if parsed.tzinfo != timezone.utc:
        raise FreezeMismatch(f"{name} must use UTC")
    return parsed


class _DuplicateJsonKey(ValueError):
    """Internal signal for duplicate keys at any JSON object depth."""


def _unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    record: dict[str, Any] = {}
    for key, value in pairs:
        if key in record:
            raise _DuplicateJsonKey(key)
        record[key] = value
    return record


def _safe_relative_path(value: object, name: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise FreezeMismatch(f"{name} must be a nonempty POSIX relative path")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or not path.parts
        or any(part in {".", ".."} for part in path.parts)
        or path.as_posix() != value
    ):
        raise FreezeMismatch(
            f"{name} must be canonical and remain inside the repository"
        )
    return value


def _load_ascii_json(path: Path, name: str) -> tuple[dict[str, Any], str]:
    try:
        payload = path.read_bytes()
    except OSError as error:
        raise FreezeMismatch(f"{name} is unavailable") from error
    try:
        decoded = payload.decode("ascii")
        record = json.loads(
            decoded,
            object_pairs_hook=_unique_json_object,
            parse_constant=lambda value: (_ for _ in ()).throw(
                ValueError(f"non-finite JSON value {value}")
            ),
        )
    except _DuplicateJsonKey as error:
        raise FreezeMismatch(
            f"{name} contains duplicate JSON key {error.args[0]!r}"
        ) from error
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
        raise FreezeMismatch(f"{name} must be valid ASCII JSON") from error
    if not isinstance(record, dict):
        raise FreezeMismatch(f"{name} must contain a JSON object")
    return record, hashlib.sha256(payload).hexdigest()


def _validate_content_address(
    repository_root: Path,
    binding: object,
    name: str,
) -> Path:
    if not isinstance(binding, dict) or set(binding) != {"path", "sha256"}:
        raise FreezeMismatch(f"{name} binding is malformed")
    relative = _safe_relative_path(binding["path"], f"{name} path")
    expected = _require_sha256(f"{name} digest", binding["sha256"])
    try:
        root = repository_root.resolve(strict=True)
    except OSError as error:
        raise FreezeMismatch("repository root is unavailable") from error
    if not root.is_dir():
        raise FreezeMismatch("repository root must be a directory")

    relative_path = PurePosixPath(relative)
    path = repository_root.joinpath(*relative_path.parts)
    cursor = repository_root
    for part in relative_path.parts:
        cursor = cursor / part
        try:
            if cursor.is_symlink():
                raise FreezeMismatch(f"{name} path must not traverse a symlink")
        except OSError as error:
            raise FreezeMismatch(f"{name} path cannot be inspected safely") from error
    try:
        resolved = path.resolve(strict=True)
    except OSError as error:
        raise FreezeMismatch(f"{name} content address does not match") from error
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise FreezeMismatch(f"{name} path escapes the repository") from error
    if not resolved.is_file() or file_sha256(resolved) != expected:
        raise FreezeMismatch(f"{name} content address does not match")
    return path


def _source_closure_matches(spec: dict[str, Any]) -> None:
    closure = spec.get("source_closure")
    if not isinstance(closure, list) or len(closure) != 2:
        raise FreezeMismatch("v2 source closure must contain exactly two files")
    paths: list[str] = []
    for entry in closure:
        path = _validate_content_address(REPO_ROOT, entry, "v2 source closure")
        paths.append(path.relative_to(REPO_ROOT).as_posix())
    expected_paths = [
        "src/waferqeq_compiler/e1_blind_cohort.py",
        SOURCE_RELATIVE_PATH,
    ]
    if paths != expected_paths:
        raise FreezeMismatch("v2 source closure paths differ from the freeze")


def validate_amendment_spec(
    spec: object,
    *,
    check_protected_files: bool = True,
    check_source_closure: bool = True,
) -> dict[str, Any]:
    """Validate the non-shrinkable v2 prospective amendment."""

    if not isinstance(spec, dict):
        raise FreezeMismatch("v2 amendment must be an object")
    expected_top_level = {
        "amended_split",
        "analysis_denominator_policy",
        "operational_freeze_gate",
        "protected_preregistration",
        "protected_v1_freeze_candidate",
        "retained_v1_contracts",
        "schema",
        "source_closure",
        "status",
        "supersession",
        "version",
    }
    if set(spec) != expected_top_level:
        raise FreezeMismatch("v2 amendment fields differ")
    if (
        spec.get("schema") != AMENDMENT_SCHEMA
        or spec.get("version") != AMENDMENT_VERSION
        or spec.get("status") != AMENDMENT_STATUS
    ):
        raise FreezeMismatch("v2 amendment identity or status differs")
    if spec.get("protected_preregistration") != _PROTECTED_PREREGISTRATION:
        raise FreezeMismatch("v2 protected preregistration binding differs")
    if spec.get("protected_v1_freeze_candidate") != _PROTECTED_V1_SPEC:
        raise FreezeMismatch("v2 protected v1 binding differs")
    if spec.get("amended_split") != _EXPECTED_SPLIT:
        raise FreezeMismatch("v2 stratified split contract differs")
    if spec.get("analysis_denominator_policy") != _EXPECTED_DENOMINATOR:
        raise FreezeMismatch("v2 denominator or failure policy differs")

    retained = spec.get("retained_v1_contracts")
    expected_retained = [
        "24 fixed generator groups and every group definition",
        "10 case variants per group and 240 total cases",
        "12 intended-feasible and 12 intended-infeasible groups",
        "beacon target, output normalization, and root-seed formula",
        "case generator, topology cap, output encoding, and source closure",
        "whole-group integrity and no replacement or resampling",
    ]
    if retained != expected_retained:
        raise FreezeMismatch("v2 retained-parent contract list differs")

    gate = spec.get("operational_freeze_gate")
    if not isinstance(gate, dict):
        raise FreezeMismatch("v2 operational freeze gate is absent")
    expected_gate = {
        "authoritative_api_state": (
            "blocked-until-separate-operational-freeze-validates"
        ),
        "authoritative_split_api": (
            "not-exposed-until-a-dual-verifier-evidence-wrapper-is-source-closed"
        ),
        "beacon_evidence_contract_schema": EVIDENCE_CONTRACT_SCHEMA,
        "exact_execution_limits_schema": EXACT_LIMITS_SCHEMA,
        "operational_index_path": EXPECTED_OPERATIONAL_INDEX_PATH,
        "operational_index_schema": OPERATIONAL_INDEX_SCHEMA,
        "required_operational_index_bindings": [
            "amendment_spec",
            "exact_execution_limits_manifest",
            "beacon_evidence_contract",
            "two_beacon_verifier_source_closure_manifests",
            "external_timestamp_receipt",
        ],
        "required_beacon_verifier_count": 2,
        "required_beacon_verifier_source_closure_schema": (VERIFIER_CLOSURE_SCHEMA),
        "required_exact_execution_limit_fields": list(_REQUIRED_LIMIT_FIELDS),
        "required_evidence_contract_fields": list(_REQUIRED_EVIDENCE_CONTRACT_FIELDS),
        "required_verifier_agreement_fields": list(_REQUIRED_AGREEMENT_FIELDS),
        "required_verifier_evidence_artifacts": list(_REQUIRED_EVIDENCE_ARTIFACTS),
    }
    if gate != expected_gate:
        raise FreezeMismatch("v2 operational freeze gate differs")

    supersession = spec.get("supersession")
    expected_supersession = {
        "effective_scope": (
            "future E1 split and confirmatory exact-completion gate only"
        ),
        "history_policy": ("retain v1 and parent bytes; never rewrite or delete them"),
        "kind": "prospective-numbered-amendment-before-beacon-or-outcome",
        "parent_conflict_disclosure": (
            "replaces the parent single-permutation 8/16 split rule"
        ),
    }
    if supersession != expected_supersession:
        raise FreezeMismatch("v2 supersession disclosure differs")

    if check_protected_files:
        for binding_name, binding in (
            ("protected preregistration", _PROTECTED_PREREGISTRATION),
            ("protected v1 freeze candidate", _PROTECTED_V1_SPEC),
        ):
            _validate_content_address(REPO_ROOT, binding, binding_name)
    if check_source_closure:
        _source_closure_matches(spec)
    return spec


def load_amendment_spec(path: Path) -> tuple[dict[str, Any], str]:
    """Load and validate the exact ASCII v2 amendment bytes."""

    if not isinstance(path, Path):
        raise FreezeMismatch("v2 amendment path must be a Path")
    spec, digest = _load_ascii_json(path, "v2 amendment")
    validate_amendment_spec(spec)
    return spec, digest


def _root_seed_bytes(root_seed_sha256: object) -> bytes:
    return bytes.fromhex(_require_sha256("supplied root seed", root_seed_sha256))


def _split_seed(root_seed: bytes, domain: str) -> bytes:
    return hashlib.sha256(
        RNG_DOMAIN
        + root_seed.hex().encode("ascii")
        + b"|derive|"
        + domain.encode("ascii")
    ).digest()


def _permutation(
    root_seed: bytes,
    group_ids: list[str],
    domain: str,
) -> tuple[str, ...]:
    values = sorted(group_ids)
    HashRng(_split_seed(root_seed, domain), "fisher-yates").shuffle(values)
    return tuple(values)


def build_synthetic_test_split(
    root_seed_sha256: object,
    amendment_spec: object,
    protected_v1_spec: object,
) -> SyntheticStratifiedGroupSplit:
    """Compute a visibly non-authoritative split from a supplied test digest.

    This function cannot derive a beacon root or generate a case.  A future
    authoritative wrapper must first call
    :func:`assert_operational_freezes_ready` and separately verify
    dual-verifier pulse evidence under the frozen evidence contract.
    """

    validate_amendment_spec(
        amendment_spec,
        check_protected_files=False,
        check_source_closure=False,
    )
    parent = validate_freeze_spec(
        protected_v1_spec,
        check_source_closure=False,
    )
    parent_path = REPO_ROOT / PurePosixPath(_PROTECTED_V1_SPEC["path"])
    protected_parent, protected_parent_digest = _load_ascii_json(
        parent_path,
        "protected v1 freeze candidate",
    )
    if (
        protected_parent_digest != _PROTECTED_V1_SPEC["sha256"]
        or parent != protected_parent
    ):
        raise FreezeMismatch("supplied v1 object does not equal the protected bytes")
    root = _root_seed_bytes(root_seed_sha256)
    feasible = sorted(
        group["group_id"]
        for group in parent["groups"]
        if group["intended_feasibility"] == "feasible"
    )
    infeasible = sorted(
        group["group_id"]
        for group in parent["groups"]
        if group["intended_feasibility"] == "infeasible"
    )
    if len(feasible) != 12 or len(infeasible) != 12:
        raise FreezeMismatch("protected v1 feasibility strata differ")

    feasible_permutation = _permutation(
        root,
        feasible,
        _EXPECTED_SPLIT["feasible_permutation_domain"],
    )
    infeasible_permutation = _permutation(
        root,
        infeasible,
        _EXPECTED_SPLIT["infeasible_permutation_domain"],
    )
    validation_groups = feasible_permutation[:4] + infeasible_permutation[:4]
    blind_groups = feasible_permutation[4:] + infeasible_permutation[4:]
    return SyntheticStratifiedGroupSplit(
        authority="synthetic-test-vector-only-not-cohort-evidence",
        feasible_permutation=feasible_permutation,
        infeasible_permutation=infeasible_permutation,
        validation_groups=validation_groups,
        blind_groups=blind_groups,
    )


def _validate_exact_limits(record: object, repository_root: Path) -> None:
    if not isinstance(record, dict):
        raise FreezeMismatch("exact-execution limits manifest must be an object")
    required = {
        "schema",
        "version",
        "status",
        *_REQUIRED_LIMIT_FIELDS,
    }
    if set(record) != required:
        raise FreezeMismatch("exact-execution limits fields differ from v2")
    if (
        record["schema"] != EXACT_LIMITS_SCHEMA
        or record["version"] != 1
        or record["status"] != "frozen-before-beacon-and-outcome"
    ):
        raise FreezeMismatch("exact-execution limits identity differs")
    positive_ints = (
        "canonicalization_feasibility_query_limit",
        "hard_memory_limit_bytes",
        "max_parallel_cases",
        "per_milp_query_node_limit",
        "thread_count",
    )
    for name in positive_ints:
        value = record[name]
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise FreezeMismatch(f"exact-execution {name} must be positive")
    positive_numbers = (
        "integrality_tolerance",
        "per_milp_query_time_limit_seconds",
        "total_case_wall_limit_seconds",
    )
    for name in positive_numbers:
        value = record[name]
        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
            or value <= 0
        ):
            raise FreezeMismatch(f"exact-execution {name} must be positive")
    if record["case_order"] != "lexicographic-case-id":
        raise FreezeMismatch("exact-execution case order must be lexicographic")
    if record["calibration_data_policy"] != (
        "development-and-synthetic-fixtures-only-no-validation-or-blind-cases"
    ):
        raise FreezeMismatch("exact-execution calibration policy differs")
    _validate_content_address(
        repository_root,
        record["calibration_evidence"],
        "exact-execution calibration evidence",
    )
    for name in (
        "no_adaptive_retry",
        "no_cap_change_after_outcome",
        "no_denominator_relaxation",
    ):
        if record[name] is not True:
            raise FreezeMismatch(f"exact-execution {name} must be true")
    if not isinstance(record["solver_random_seed"], int) or isinstance(
        record["solver_random_seed"], bool
    ):
        raise FreezeMismatch("solver random seed must be an integer")
    if not isinstance(record["presolve"], bool):
        raise FreezeMismatch("presolve must be an explicit Boolean")
    for name in (
        "machine_class",
        "horizon_policy",
        "incumbent_policy",
        "process_crash_policy",
        "documented_infrastructure_failure_policy",
    ):
        if not isinstance(record[name], str) or not record[name]:
            raise FreezeMismatch(f"exact-execution {name} must be nonempty")
    for name in (
        "exact_complete_statuses",
        "solver_determinism_settings",
        "tool_versions",
    ):
        if not isinstance(record[name], dict) or not record[name]:
            raise FreezeMismatch(f"exact-execution {name} must be a nonempty object")
    if not all(
        isinstance(value, str) and value for value in record["tool_versions"].values()
    ):
        raise FreezeMismatch("tool versions must be exact nonempty strings")


def _validate_evidence_contract(record: object) -> None:
    if not isinstance(record, dict) or set(record) != set(
        _REQUIRED_EVIDENCE_CONTRACT_FIELDS
    ):
        raise FreezeMismatch("beacon evidence contract fields differ from v2")
    if (
        record["schema"] != EVIDENCE_CONTRACT_SCHEMA
        or record["version"] != 1
        or record["status"] != "frozen-before-beacon"
    ):
        raise FreezeMismatch("beacon evidence contract identity differs")
    if record["required_raw_artifacts"] != list(_REQUIRED_EVIDENCE_ARTIFACTS):
        raise FreezeMismatch("beacon evidence artifacts differ from v2")
    if record["agreement_fields"] != list(_REQUIRED_AGREEMENT_FIELDS):
        raise FreezeMismatch("beacon verifier agreement fields differ from v2")
    endpoints = record["official_https_endpoints"]
    if (
        not isinstance(endpoints, dict)
        or not endpoints
        or not all(
            isinstance(name, str)
            and name
            and isinstance(url, str)
            and url.startswith("https://")
            for name, url in endpoints.items()
        )
    ):
        raise FreezeMismatch("official beacon endpoints must be explicit HTTPS URLs")
    if (
        not isinstance(record["api_schema_version"], str)
        or not record["api_schema_version"]
    ):
        raise FreezeMismatch("beacon API schema version must be explicit")
    if record["timestamp_field_and_millisecond_conversion"] != (
        "freeze the exact NIST timestamp field; parse integer milliseconds since "
        "the Unix epoch; compare canonical UTC instants"
    ):
        raise FreezeMismatch("beacon timestamp conversion differs from v2")
    if record["output_value_normalization"] != "128-lowercase-hex-digits":
        raise FreezeMismatch("beacon output normalization differs from v2")
    if (
        not isinstance(record["certificate_policy"], str)
        or not record["certificate_policy"]
        or not isinstance(record["polling_outage_retry_policy"], str)
        or not record["polling_outage_retry_policy"]
    ):
        raise FreezeMismatch("certificate and outage policies must be explicit")
    mask = record["accepted_status_code_mask"]
    if (
        not isinstance(mask, list)
        or not mask
        or any(
            not isinstance(value, int) or isinstance(value, bool) or value < 0
            for value in mask
        )
        or mask != sorted(set(mask))
    ):
        raise FreezeMismatch("accepted status-code mask must be sorted and explicit")
    if (
        record["selection_target_utc"] != TARGET_PULSE_TIME
        or record["unavailable_after_seconds"] != 86_400
    ):
        raise FreezeMismatch("beacon target or unavailable boundary differs from v2")
    if (
        record["chain_validity_definition"] != _CHAIN_VALIDITY_DEFINITION
        or record["firstness_definition"] != _FIRSTNESS_DEFINITION
        or record["failure_policy"]
        != "fail-closed-on-missing-evidence-schema-drift-or-verifier-disagreement"
    ):
        raise FreezeMismatch("beacon evidence semantics differ from v2")


def _validate_verifier_closure(
    record: object,
    repository_root: Path,
) -> tuple[str, str, frozenset[str], frozenset[str]]:
    required = {
        "schema",
        "version",
        "status",
        "verifier_id",
        "implementation_owner",
        "independence_declaration",
        "source_files",
        "historical_differential_test_report",
    }
    if not isinstance(record, dict) or set(record) != required:
        raise FreezeMismatch("beacon verifier closure fields differ from v2")
    if (
        record["schema"] != VERIFIER_CLOSURE_SCHEMA
        or record["version"] != 1
        or record["status"] != "frozen-before-beacon"
    ):
        raise FreezeMismatch("beacon verifier closure identity differs")
    verifier_id = record["verifier_id"]
    owner = record["implementation_owner"]
    if not isinstance(verifier_id, str) or not verifier_id:
        raise FreezeMismatch("beacon verifier ID must be nonempty")
    if not isinstance(owner, str) or not owner:
        raise FreezeMismatch("beacon verifier owner must be nonempty")
    if record["independence_declaration"] != (
        "no shared validation core with the other frozen verifier"
    ):
        raise FreezeMismatch("beacon verifier independence declaration differs")
    source_files = record["source_files"]
    if not isinstance(source_files, list) or not source_files:
        raise FreezeMismatch("beacon verifier source closure must be nonempty")
    observed: list[tuple[str, str]] = []
    for entry in source_files:
        path = _validate_content_address(
            repository_root,
            entry,
            f"beacon verifier {verifier_id} source",
        )
        observed.append(
            (
                path.relative_to(repository_root).as_posix(),
                entry["sha256"],
            )
        )
    if observed != sorted(set(observed)):
        raise FreezeMismatch("beacon verifier source closure must be sorted and unique")
    _validate_content_address(
        repository_root,
        record["historical_differential_test_report"],
        f"beacon verifier {verifier_id} historical report",
    )
    return (
        verifier_id,
        owner,
        frozenset(path for path, _ in observed),
        frozenset(digest for _, digest in observed),
    )


def validate_operational_freeze_index(
    index: object,
    *,
    repository_root: Path,
) -> OperationalFreezeBinding:
    """Validate every separately content-addressed prerequisite.

    The timestamp receipt's authenticity still requires an external release
    audit; this function binds its bytes and enforces the declared pre-target
    time but cannot independently authenticate a timestamping authority.
    """

    required = {
        "schema",
        "version",
        "status",
        "freeze_completed_utc",
        "commit_sha",
        "amendment_spec",
        "external_timestamp_receipt",
        "exact_execution_limits_manifest",
        "beacon_evidence_contract",
        "beacon_verifier_source_closures",
    }
    if not isinstance(index, dict) or set(index) != required:
        raise FreezeMismatch("operational freeze index fields differ from v2")
    if (
        index["schema"] != OPERATIONAL_INDEX_SCHEMA
        or index["version"] != OPERATIONAL_INDEX_VERSION
        or index["status"] != "frozen-committed-and-externally-timestamped"
    ):
        raise FreezeMismatch("operational freeze index identity differs")
    completed = _parse_utc(index["freeze_completed_utc"], "operational freeze time")
    deadline = _parse_utc(FREEZE_DEADLINE, "freeze deadline")
    if completed > deadline:
        raise FreezeMismatch("operational freeze was not declared before the beacon")
    commit = index["commit_sha"]
    if (
        not isinstance(commit, str)
        or len(commit) not in {40, 64}
        or any(character not in "0123456789abcdef" for character in commit)
    ):
        raise FreezeMismatch("operational freeze commit must be 40/64 lowercase hex")

    amendment_path = _validate_content_address(
        repository_root,
        index["amendment_spec"],
        "v2 amendment spec",
    )
    if (
        amendment_path.relative_to(repository_root).as_posix()
        != EXPECTED_AMENDMENT_PATH
    ):
        raise FreezeMismatch("operational index binds the wrong amendment path")
    receipt_path = _validate_content_address(
        repository_root,
        index["external_timestamp_receipt"],
        "operational timestamp receipt",
    )
    limits_path = _validate_content_address(
        repository_root,
        index["exact_execution_limits_manifest"],
        "exact-execution limits manifest",
    )
    limits, _ = _load_ascii_json(limits_path, "exact-execution limits manifest")
    _validate_exact_limits(limits, repository_root)

    contract_path = _validate_content_address(
        repository_root,
        index["beacon_evidence_contract"],
        "beacon evidence contract",
    )
    contract, _ = _load_ascii_json(contract_path, "beacon evidence contract")
    _validate_evidence_contract(contract)

    closures = index["beacon_verifier_source_closures"]
    if not isinstance(closures, list) or len(closures) != 2:
        raise FreezeMismatch("exactly two beacon verifier closures are required")
    closure_digests: list[str] = []
    verifier_records: list[tuple[str, str, frozenset[str], frozenset[str]]] = []
    for binding in closures:
        path = _validate_content_address(
            repository_root,
            binding,
            "beacon verifier source-closure manifest",
        )
        closure, digest = _load_ascii_json(
            path,
            "beacon verifier source-closure manifest",
        )
        verifier_records.append(_validate_verifier_closure(closure, repository_root))
        closure_digests.append(digest)
    ids = [record[0] for record in verifier_records]
    owners = [record[1] for record in verifier_records]
    if len(set(ids)) != 2 or len(set(owners)) != 2:
        raise FreezeMismatch("beacon verifiers must have distinct IDs and owners")
    if (
        verifier_records[0][2] & verifier_records[1][2]
        or verifier_records[0][3] & verifier_records[1][3]
    ):
        raise FreezeMismatch("beacon verifier source closures must not overlap")
    if closure_digests != sorted(closure_digests):
        raise FreezeMismatch("verifier closure bindings must be digest-sorted")

    return OperationalFreezeBinding(
        amendment_spec_sha256=index["amendment_spec"]["sha256"],
        exact_execution_limits_manifest_sha256=(
            index["exact_execution_limits_manifest"]["sha256"]
        ),
        beacon_evidence_contract_sha256=(index["beacon_evidence_contract"]["sha256"]),
        verifier_source_closure_sha256=tuple(closure_digests),
        operational_freeze_commit_sha=commit,
        operational_timestamp_receipt_sha256=file_sha256(receipt_path),
    )


def assert_operational_freezes_ready(
    *,
    amendment_spec_path: Path,
    protected_v1_spec_path: Path,
    operational_index_path: Path,
    operational_index_sha256: object,
) -> OperationalFreezeBinding:
    """Fail closed until every pre-beacon operational prerequisite is frozen.

    This function cannot split groups or generate cases.  Passing this gate is
    necessary, not sufficient, for a future authoritative invocation.  A
    later source-closed wrapper must execute both frozen verifiers and validate
    their content-addressed evidence under the frozen contract.
    """

    amendment, amendment_digest = load_amendment_spec(amendment_spec_path)
    parent, parent_digest = _load_ascii_json(
        protected_v1_spec_path,
        "protected v1 freeze candidate",
    )
    if parent_digest != amendment["protected_v1_freeze_candidate"]["sha256"]:
        raise FreezeMismatch("protected v1 bytes do not match the amendment")
    validate_freeze_spec(parent)
    expected_index = REPO_ROOT / PurePosixPath(EXPECTED_OPERATIONAL_INDEX_PATH)
    if operational_index_path.resolve() != expected_index.resolve():
        raise FreezeMismatch("operational index path differs from the amendment")
    expected_digest = _require_sha256(
        "operational index caller digest",
        operational_index_sha256,
    )
    index, observed_digest = _load_ascii_json(
        operational_index_path,
        "operational freeze index",
    )
    if observed_digest != expected_digest:
        raise FreezeMismatch("operational freeze index caller digest differs")
    binding = validate_operational_freeze_index(
        index,
        repository_root=REPO_ROOT,
    )
    if binding.amendment_spec_sha256 != amendment_digest:
        raise FreezeMismatch("operational freeze does not bind this amendment")
    return OperationalFreezeBinding(
        amendment_spec_sha256=binding.amendment_spec_sha256,
        exact_execution_limits_manifest_sha256=(
            binding.exact_execution_limits_manifest_sha256
        ),
        beacon_evidence_contract_sha256=binding.beacon_evidence_contract_sha256,
        verifier_source_closure_sha256=binding.verifier_source_closure_sha256,
        operational_freeze_commit_sha=binding.operational_freeze_commit_sha,
        operational_timestamp_receipt_sha256=(
            binding.operational_timestamp_receipt_sha256
        ),
    )
