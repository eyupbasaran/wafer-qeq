#!/usr/bin/env python3
"""Verify privacy-safe outcome-blind readiness for Experiment 017 Protocol M.

This verifier reads the frozen causal protocol and its independent receipt,
maps every frozen Protocol M cell through the narrow masked-plan adapter, and
binds the exact source bytes that a later causal execution must retain.  The
runtime execution-source closure is intentionally represented by one named
all-zero placeholder and is the only field removed from each normalized spec
template.

The verifier does not import the causal runner or protocol builder.  It never
instantiates or evaluates a gate and never invokes a masked producer, solver,
or certifier.  Importing the production gate identity helper is deliberately
limited to its pure identity record and digest.
"""

from __future__ import annotations

import argparse
import ast
from collections import Counter
from dataclasses import dataclass
from collections.abc import Mapping, Sequence
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
from typing import Any, Final


ROOT: Final = Path(__file__).resolve().parents[1]
SRC: Final = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tools import run_experiment017_primary_sham_outcomes as primary  # noqa: E402
from tools.experiment017_masked_contract_v1 import (  # noqa: E402
    masked_spec_record,
)
from tools.experiment017_masked_exact_gate_v1 import (  # noqa: E402
    exact_gate_identity_record,
    exact_gate_identity_sha256,
)
from tools.experiment017_masked_plan_adapter_v1 import (  # noqa: E402
    FROZEN_MASKED_CELL_COUNT,
    adapt_frozen_masked_cell,
)


EXPERIMENT_RELATIVE_PATH: Final = PurePosixPath(
    "experiments/017_a2_critical_pair_development"
)
PROTOCOL_RELATIVE_PATH: Final = EXPERIMENT_RELATIVE_PATH / (
    "primary_sham_causal_followup_protocol_v2.json"
)
PROTOCOL_RECEIPT_RELATIVE_PATH: Final = EXPERIMENT_RELATIVE_PATH / (
    "primary_sham_causal_followup_protocol_verification_v2.json"
)
DISCLOSURE_RELATIVE_PATH: Final = EXPERIMENT_RELATIVE_PATH / (
    "campaign_a_administrative_custody_disclosure_v1.json"
)
DEFAULT_RECEIPT_RELATIVE_PATH: Final = EXPERIMENT_RELATIVE_PATH / (
    "primary_sham_masked_execution_preflight_v2.json"
)

EXPERIMENT: Final = ROOT.joinpath(*EXPERIMENT_RELATIVE_PATH.parts)
PROTOCOL_PATH: Final = ROOT.joinpath(*PROTOCOL_RELATIVE_PATH.parts)
PROTOCOL_VERIFIER_PATH: Final = (
    ROOT / "tools" / "verify_experiment017_primary_sham_causal_followup_protocol_v2.py"
)
PROTOCOL_RECEIPT_PATH: Final = ROOT.joinpath(*PROTOCOL_RECEIPT_RELATIVE_PATH.parts)
DISCLOSURE_PATH: Final = ROOT.joinpath(*DISCLOSURE_RELATIVE_PATH.parts)
CAUSAL_RUNNER_PATH: Final = (
    ROOT / "tools" / "run_experiment017_primary_sham_causal_followups_v2.py"
)
PREFLIGHT_VERIFIER_PATH: Final = Path(__file__).resolve()
DEFAULT_RECEIPT_PATH: Final = ROOT.joinpath(*DEFAULT_RECEIPT_RELATIVE_PATH.parts)

MASKED_CONTRACT_PATH: Final = ROOT / "tools" / "experiment017_masked_contract_v1.py"
MASKED_ADAPTER_PATH: Final = ROOT / "tools" / "experiment017_masked_plan_adapter_v1.py"
MASKED_PRODUCER_PATH: Final = ROOT / "tools" / "experiment017_masked_optimizer_v1.py"
MASKED_GATE_PATH: Final = ROOT / "tools" / "experiment017_masked_exact_gate_v1.py"
MASKED_CERTIFIER_PATH: Final = (
    ROOT / "tools" / "certify_experiment017_masked_neighborhood_v1.py"
)
MASKED_FOCUSED_TEST_PATHS: Final = (
    ROOT / "tests" / "test_experiment017_masked_plan_adapter_v2.py",
    ROOT / "tests" / "test_experiment017_masked_optimizer_v1.py",
    ROOT / "tests" / "test_experiment017_masked_certifier_v1.py",
)
CAUSAL_RUNNER_TEST_PATH: Final = (
    ROOT / "tests" / "test_experiment017_primary_sham_causal_followup_runner_v2.py"
)

PROTOCOL_FILE_SHA256: Final = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
PROTOCOL_SHA256: Final = (
    "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
)
MASKED_PLAN_SHA256: Final = (
    "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
)
PROTOCOL_VERIFIER_SOURCE_SHA256: Final = (
    "d44ddbe97d7e0ed95432040ef62b0292d9c2769817643604d5714a2884b4768c"
)
PROTOCOL_RECEIPT_FILE_SHA256: Final = (
    "ab95aca4cd211906a3afae074596fd69c83cb2ad15247b7a3b0a28a74d9dd656"
)
DISCLOSURE_FILE_SHA256: Final = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
DISCLOSURE_RECORD_SHA256: Final = (
    "a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86"
)
DISCLOSURE_SCHEMA: Final = (
    "waferqeq.experiment017-campaign-a-administrative-custody-disclosure"
)
DISCLOSURE_STATUS: Final = (
    "sanitized-derived-disclosure-of-private-pre-freeze-administrative-history"
)

PROTOCOL_VERSION: Final = 2
PLAN_VERSION: Final = 1
SCHEMA_VERSION: Final = 2
RECEIPT_SCHEMA: Final = (
    "waferqeq.experiment017-masked-execution-outcome-blind-preflight"
)
SPEC_TEMPLATE_SEQUENCE_SCHEMA: Final = (
    "waferqeq.experiment017-masked-normalized-spec-template-sequence"
)
SOURCE_BINDING_SCHEMA: Final = (
    "waferqeq.experiment017-masked-execution-preflight-source-binding"
)
EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_NAME: Final = (
    "all-zero-outcome-blind-execution-source-closure-placeholder-v2"
)
EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_SHA256: Final = "0" * 64
REMOVED_SPEC_FIELD: Final = "execution_source_closure_sha256"

MAX_JSON_BYTES: Final = 32 * 1024 * 1024
MAX_JSON_DEPTH: Final = 96
MAX_JSON_NODES: Final = 4_000_000
MAX_INTEGER_DIGITS: Final = 32

_ENVELOPE_KEYS: Final = frozenset({"record", "record_sha256", "record_sha256_scope"})
_PROTOCOL_ENVELOPE_KEYS: Final = frozenset(
    {"protocol", "protocol_sha256", "protocol_sha256_scope"}
)
_MASKED_PLAN_KEYS: Final = frozenset(
    {
        "cell_count",
        "cells",
        "condition_order",
        "ordering",
        "plan_sha256",
        "schema",
        "version",
    }
)
_RECEIPT_RECORD_KEYS: Final = frozenset(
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
)
_ADAPTER_KEYS: Final = frozenset(
    {
        "cell_count",
        "condition_counts",
        "move_arm_counts",
        "normalization",
        "ordered_spec_template_hashes",
        "spec_template_sequence_sha256",
        "spec_template_sequence_sha256_scope",
    }
)
_SOURCE_BINDING_KEYS: Final = frozenset(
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
)

_FORBIDDEN_DIRECT_IMPORT_FRAGMENTS: Final = (
    "build_experiment017_primary_sham_causal_followup_protocol",
    "certify_experiment017_masked_neighborhood",
    "experiment017_masked_optimizer",
    "run_experiment017_primary_sham_causal_followups",
    "waferqeq_compiler.exact_fixed_tree",
    "waferqeq_compiler.lexicographic_fixed_tree",
)
_FORBIDDEN_CALL_NAMES: Final = frozenset(
    {
        "Experiment017ExactMaskedGate",
        "certify_experiment017_masked_result",
        "optimize_experiment017_masked",
        "solve_fixed_tree_lexicographic_exhaustive",
        "solve_fixed_tree_lexicographic_milp",
    }
)
_FORBIDDEN_CALL_ATTRIBUTES: Final = frozenset({"evaluate", "snapshot"})


@dataclass(frozen=True)
class PreflightLayout:
    """Separate immutable repository sources from relocatable artifacts."""

    repository_root: Path
    artifact_root: Path


def production_layout() -> PreflightLayout:
    """Return the fixed production layout without creating any artifact."""

    return PreflightLayout(repository_root=ROOT, artifact_root=ROOT)


def _normalized_layout(layout: PreflightLayout | None) -> PreflightLayout:
    selected = production_layout() if layout is None else layout
    if type(selected) is not PreflightLayout:
        raise MaskedExecutionPreflightError("preflight layout type changed")
    if selected.repository_root.is_symlink() or selected.artifact_root.is_symlink():
        raise MaskedExecutionPreflightError("preflight layout root is a symlink")
    try:
        repository_root = selected.repository_root.resolve(strict=True)
        artifact_root = selected.artifact_root.resolve(strict=True)
    except OSError as error:
        raise MaskedExecutionPreflightError(
            "preflight layout root is unavailable"
        ) from error
    if not repository_root.is_dir() or not artifact_root.is_dir():
        raise MaskedExecutionPreflightError("preflight layout root is not a directory")
    if repository_root != ROOT.resolve(strict=True):
        raise MaskedExecutionPreflightError(
            "preflight repository root differs from the imported source tree"
        )
    return PreflightLayout(
        repository_root=repository_root,
        artifact_root=artifact_root,
    )


def _fixed_artifact_path(root: Path, relative: PurePosixPath) -> Path:
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise MaskedExecutionPreflightError("artifact path is not fixed and relative")
    candidate = root.joinpath(*relative.parts)
    try:
        parent = candidate.parent.resolve(strict=True)
        parent.relative_to(root)
    except (OSError, ValueError) as error:
        raise MaskedExecutionPreflightError(
            f"artifact path escapes or traverses a symlink: {relative.as_posix()}"
        ) from error
    return parent / candidate.name


class MaskedExecutionPreflightError(ValueError):
    """Raised when outcome-blind Protocol M readiness fails closed."""


def canonical_json_bytes(value: object) -> bytes:
    """Encode the exact canonical ASCII JSON used by this verifier."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise MaskedExecutionPreflightError(
            "value is not canonical ASCII JSON compatible"
        ) from error


def sha256_bytes(data: bytes) -> str:
    if type(data) is not bytes:
        raise TypeError("data must be exactly bytes")
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise MaskedExecutionPreflightError(f"duplicate JSON object key: {key!r}")
        result[key] = value
    return result


def _bounded_integer(token: str) -> int:
    if len(token.lstrip("-")) > MAX_INTEGER_DIGITS:
        raise MaskedExecutionPreflightError("JSON integer exceeds digit limit")
    return int(token)


def _reject_float(token: str) -> None:
    raise MaskedExecutionPreflightError(f"floating-point JSON is forbidden: {token}")


def _reject_constant(token: str) -> None:
    raise MaskedExecutionPreflightError(
        f"non-finite JSON constant is forbidden: {token}"
    )


def _assert_json_budget(value: object) -> None:
    stack = [(value, 0)]
    visited = 0
    while stack:
        current, depth = stack.pop()
        visited += 1
        if visited > MAX_JSON_NODES:
            raise MaskedExecutionPreflightError("JSON exceeds node budget")
        if depth > MAX_JSON_DEPTH:
            raise MaskedExecutionPreflightError("JSON exceeds depth budget")
        if type(current) is dict:
            stack.extend((item, depth + 1) for item in current.values())
        elif type(current) is list:
            stack.extend((item, depth + 1) for item in current)


def _require_exact_keys(
    value: object,
    expected: frozenset[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict:
        raise MaskedExecutionPreflightError(f"{context} must be exactly an object")
    observed = frozenset(value)
    if observed != expected:
        raise MaskedExecutionPreflightError(
            f"{context} key set changed; "
            f"missing={sorted(expected - observed)!r}, "
            f"unexpected={sorted(observed - expected)!r}"
        )
    return value


def _read_regular(
    path: Path,
    *,
    byte_limit: int = MAX_JSON_BYTES,
) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise MaskedExecutionPreflightError(
            f"source is not a regular nonsymlink file: {path}"
        )
    raw = path.read_bytes()
    if not raw or len(raw) > byte_limit:
        raise MaskedExecutionPreflightError(f"source violates the byte limit: {path}")
    return raw


def _parse_canonical_json_file(
    path: Path,
    *,
    expected_file_sha256: str,
) -> tuple[bytes, dict[str, Any]]:
    raw = _read_regular(path)
    if sha256_bytes(raw) != expected_file_sha256:
        raise MaskedExecutionPreflightError(f"frozen file digest changed: {path}")
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n"):
        raise MaskedExecutionPreflightError(
            f"frozen JSON must end in exactly one LF: {path}"
        )
    body = raw[:-1]
    try:
        text = body.decode("ascii")
    except UnicodeDecodeError as error:
        raise MaskedExecutionPreflightError(
            f"frozen JSON is not ASCII: {path}"
        ) from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_int=_bounded_integer,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except MaskedExecutionPreflightError:
        raise
    except json.JSONDecodeError as error:
        raise MaskedExecutionPreflightError(
            f"frozen JSON is invalid: {path}: {error}"
        ) from error
    if type(value) is not dict:
        raise MaskedExecutionPreflightError(
            f"frozen JSON envelope is not an object: {path}"
        )
    _assert_json_budget(value)
    if canonical_json_bytes(value) + b"\n" != raw:
        raise MaskedExecutionPreflightError(
            f"frozen JSON is not exact canonical ASCII plus LF: {path}"
        )
    return raw, value


def _verify_sanitized_disclosure(
    layout: PreflightLayout,
) -> tuple[bytes, dict[str, Any]]:
    path = _fixed_artifact_path(layout.artifact_root, DISCLOSURE_RELATIVE_PATH)
    raw, envelope = _parse_canonical_json_file(
        path,
        expected_file_sha256=DISCLOSURE_FILE_SHA256,
    )
    _require_exact_keys(
        envelope,
        _ENVELOPE_KEYS,
        context="sanitized disclosure envelope",
    )
    record = envelope["record"]
    if (
        type(record) is not dict
        or frozenset(record)
        != frozenset(
            {
                "claim_boundary",
                "concurrency_and_timing",
                "historical_receipt_identities",
                "lifecycle_linkage",
                "prior_exposure",
                "redaction_manifest",
                "schema",
                "status",
                "version",
            }
        )
        or envelope["record_sha256"] != DISCLOSURE_RECORD_SHA256
        or sha256_record(record) != DISCLOSURE_RECORD_SHA256
        or envelope["record_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-record-field-v1"
        or record.get("schema") != DISCLOSURE_SCHEMA
        or record.get("status") != DISCLOSURE_STATUS
        or record.get("version") != 1
        or record.get("claim_boundary", {}).get(
            "raw_receipts_private_and_not_publicly_reverified"
        )
        is not True
        or record.get("prior_exposure", {}).get(
            "known_prior_sham_enabled_cell_execution_count"
        )
        != 9
        or record.get("prior_exposure", {}).get(
            "known_prior_sham_enabled_unique_ordinals"
        )
        != [0, 1, 78, 79, 146, 147, 204, 205]
        or len(record.get("redaction_manifest", {}).get("pointers", [])) != 13
        or record.get("redaction_manifest", {}).get("removed_value_hashes_retained")
        is not False
    ):
        raise MaskedExecutionPreflightError(
            "sanitized Campaign-A disclosure identity or boundary changed"
        )
    return raw, {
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


def _verify_frozen_protocol_inputs(
    layout: PreflightLayout,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    disclosure_raw, campaign_a_custody = _verify_sanitized_disclosure(layout)
    protocol_path = _fixed_artifact_path(
        layout.artifact_root,
        PROTOCOL_RELATIVE_PATH,
    )
    protocol_raw, envelope = _parse_canonical_json_file(
        protocol_path,
        expected_file_sha256=PROTOCOL_FILE_SHA256,
    )
    _require_exact_keys(
        envelope,
        _PROTOCOL_ENVELOPE_KEYS,
        context="causal protocol envelope",
    )
    protocol = envelope["protocol"]
    if (
        type(protocol) is not dict
        or protocol.get("schema")
        != "waferqeq.experiment017-primary-sham-causal-followup-protocol"
        or protocol.get("version") != PROTOCOL_VERSION
        or envelope["protocol_sha256"] != PROTOCOL_SHA256
        or sha256_record(protocol) != PROTOCOL_SHA256
        or envelope["protocol_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-protocol-field-v1"
    ):
        raise MaskedExecutionPreflightError(
            "frozen causal protocol identity or digest changed"
        )
    designs = protocol.get("designs")
    if type(designs) is not dict or frozenset(designs) != frozenset(
        {
            "legacy_main_optimizer_comparator",
            "masked_main_vs_sham_optimizer_intervention",
            "restricted_four_state_sham",
        }
    ):
        raise MaskedExecutionPreflightError("frozen causal protocol design set changed")
    masked_plan = _require_exact_keys(
        designs["masked_main_vs_sham_optimizer_intervention"],
        _MASKED_PLAN_KEYS,
        context="masked plan",
    )
    cells = masked_plan["cells"]
    plan_body = dict(masked_plan)
    plan_body.pop("plan_sha256")
    if (
        masked_plan["schema"]
        != "waferqeq.experiment017-primary-sham-masked-route-intervention-plan"
        or masked_plan["version"] != PLAN_VERSION
        or masked_plan["cell_count"] != FROZEN_MASKED_CELL_COUNT
        or masked_plan["plan_sha256"] != MASKED_PLAN_SHA256
        or sha256_record(plan_body) != MASKED_PLAN_SHA256
        or masked_plan["condition_order"] != ["main-A0", "sham-S0"]
        or type(cells) is not list
        or len(cells) != FROZEN_MASKED_CELL_COUNT
        or [cell.get("ordinal") for cell in cells]
        != list(range(FROZEN_MASKED_CELL_COUNT))
    ):
        raise MaskedExecutionPreflightError(
            "frozen masked plan identity, ordering, or digest changed"
        )

    custody = protocol.get("custody_disclosure", {})
    retained = custody.get("prior_retained_campaign_a", {})
    provenance = custody.get(
        "scientific_outcome_values_inspected_before_protocol_freeze_provenance",
        {},
    )
    if (
        retained.get("disclosure_file_sha256") != DISCLOSURE_FILE_SHA256
        or retained.get("disclosure_record_sha256") != DISCLOSURE_RECORD_SHA256
        or retained.get("raw_lifecycle_receipts_read_by_v2_builder") is not False
        or retained.get("raw_outcome_shards_read_by_v2_builder") is not False
        or retained.get("redaction_pointer_count") != 13
        or custody.get("scientific_outcome_values_inspected_before_protocol_freeze")
        is not False
        or provenance.get("evidence_class")
        != campaign_a_custody[
            "scientific_outcome_inspection_declaration_evidence_class"
        ]
        or custody.get("strict_external_preregistration_claim_allowed") is not False
    ):
        raise MaskedExecutionPreflightError(
            "privacy-refrozen protocol custody binding changed"
        )

    verifier_raw = _read_regular(PROTOCOL_VERIFIER_PATH)
    if sha256_bytes(verifier_raw) != PROTOCOL_VERIFIER_SOURCE_SHA256:
        raise MaskedExecutionPreflightError(
            "frozen causal protocol verifier source changed"
        )
    receipt_path = _fixed_artifact_path(
        layout.artifact_root,
        PROTOCOL_RECEIPT_RELATIVE_PATH,
    )
    _receipt_raw, receipt = _parse_canonical_json_file(
        receipt_path,
        expected_file_sha256=PROTOCOL_RECEIPT_FILE_SHA256,
    )
    _require_exact_keys(
        receipt,
        _ENVELOPE_KEYS,
        context="causal protocol verification receipt",
    )
    receipt_record = receipt["record"]
    receipt_checks = (
        receipt_record.get("checks", {}) if type(receipt_record) is dict else {}
    )
    receipt_custody = (
        receipt_record.get("campaign_a_custody", {})
        if type(receipt_record) is dict
        else {}
    )
    if (
        type(receipt_record) is not dict
        or receipt["record_sha256"] != sha256_record(receipt_record)
        or receipt["record_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-record-field-v1"
        or receipt_record.get("schema")
        != "waferqeq.experiment017-primary-sham-causal-followup-verification"
        or receipt_record.get("version") != PROTOCOL_VERSION
        or receipt_record.get("protocol_file_sha256") != PROTOCOL_FILE_SHA256
        or receipt_record.get("protocol_sha256") != PROTOCOL_SHA256
        or receipt_record.get("masked_plan_sha256") != MASKED_PLAN_SHA256
        or receipt_checks.get("no_optimizer_or_solver_executed") is not True
        or receipt_checks.get("campaign_a_sanitized_disclosure_independently_verified")
        is not True
        or receipt_checks.get("campaign_a_raw_lifecycle_receipts_read") is not False
        or receipt_checks.get("campaign_a_raw_outcome_shards_read") is not False
        or receipt_custody.get("disclosure_file_sha256") != DISCLOSURE_FILE_SHA256
        or receipt_custody.get("disclosure_record_sha256") != DISCLOSURE_RECORD_SHA256
        or receipt_custody.get("raw_lifecycle_receipt_read_count") != 0
        or receipt_custody.get("raw_outcome_shard_read_count") != 0
        or receipt_custody.get(
            "scientific_outcome_inspection_declaration_evidence_class"
        )
        != campaign_a_custody[
            "scientific_outcome_inspection_declaration_evidence_class"
        ]
    ):
        raise MaskedExecutionPreflightError(
            "frozen causal verification receipt binding changed"
        )
    disclosure_path = _fixed_artifact_path(
        layout.artifact_root,
        DISCLOSURE_RELATIVE_PATH,
    )
    if _read_regular(protocol_path) != protocol_raw:
        raise AssertionError("protocol bytes changed after their pinned read")
    if _read_regular(disclosure_path) != disclosure_raw:
        raise AssertionError("sanitized disclosure changed after its pinned read")
    return protocol, masked_plan, campaign_a_custody


def _normalized_spec_templates(
    masked_plan: Mapping[str, Any],
) -> tuple[dict[str, Any], ...]:
    cells = masked_plan["cells"]
    gate_identity_sha256 = exact_gate_identity_sha256()
    templates: list[dict[str, Any]] = []
    for ordinal, cell in enumerate(cells):
        try:
            spec = adapt_frozen_masked_cell(
                cell=cell,
                protocol_file_sha256=PROTOCOL_FILE_SHA256,
                protocol_sha256=PROTOCOL_SHA256,
                masked_plan_sha256=MASKED_PLAN_SHA256,
                execution_source_closure_sha256=(
                    EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_SHA256
                ),
                gate_identity_sha256=gate_identity_sha256,
            )
            spec_record = masked_spec_record(spec)
        except (TypeError, ValueError) as error:
            raise MaskedExecutionPreflightError(
                f"masked cell {ordinal} failed outcome-blind adaptation: {error}"
            ) from error
        if (
            spec_record.get(REMOVED_SPEC_FIELD)
            != EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_SHA256
        ):
            raise MaskedExecutionPreflightError(
                f"masked cell {ordinal} did not retain the named placeholder"
            )
        original_keys = frozenset(spec_record)
        normalized = dict(spec_record)
        removed = normalized.pop(REMOVED_SPEC_FIELD)
        if (
            removed != EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_SHA256
            or frozenset(normalized) != original_keys - {REMOVED_SPEC_FIELD}
            or len(normalized) != len(spec_record) - 1
        ):
            raise MaskedExecutionPreflightError(
                f"masked cell {ordinal} normalization changed another field"
            )
        templates.append(
            {
                "ordinal": ordinal,
                "plan_cell_sha256": cell["cell_sha256"],
                "spec_template": normalized,
                "spec_template_sha256": sha256_record(normalized),
            }
        )
    return tuple(templates)


def _relative_path(path: Path, layout: PreflightLayout) -> str:
    resolved = path.resolve(strict=True)
    roots = (
        (layout.artifact_root, layout.repository_root)
        if layout.artifact_root != layout.repository_root
        else (layout.repository_root,)
    )
    for root in roots:
        try:
            return resolved.relative_to(root).as_posix()
        except ValueError:
            continue
    raise MaskedExecutionPreflightError(
        f"preflight source is outside the fixed roots: {path}"
    )


def primary_execution_source_paths(
    layout: PreflightLayout | None = None,
) -> tuple[Path, ...]:
    """Return the primary runner's exact current execution-source membership."""

    selected = _normalized_layout(layout)
    try:
        paths = tuple(primary._execution_source_paths())
    except (OSError, primary.PrimaryShamOutcomeError) as error:
        raise MaskedExecutionPreflightError(
            f"primary execution-source closure failed: {error}"
        ) from error
    if any(
        path.resolve(strict=True).is_relative_to(selected.repository_root) is False
        for path in paths
    ):
        raise MaskedExecutionPreflightError(
            "primary execution-source closure escaped the repository"
        )
    return paths


def preflight_source_paths(
    layout: PreflightLayout | None = None,
) -> tuple[Path, ...]:
    """Return all safe source bytes bound by the outcome-blind receipt."""

    selected = _normalized_layout(layout)
    primary_paths = set(primary_execution_source_paths(selected))
    extras = {
        CAUSAL_RUNNER_PATH,
        _fixed_artifact_path(selected.artifact_root, PROTOCOL_RELATIVE_PATH),
        PROTOCOL_VERIFIER_PATH,
        _fixed_artifact_path(
            selected.artifact_root,
            PROTOCOL_RECEIPT_RELATIVE_PATH,
        ),
        _fixed_artifact_path(selected.artifact_root, DISCLOSURE_RELATIVE_PATH),
        MASKED_CONTRACT_PATH,
        MASKED_ADAPTER_PATH,
        MASKED_PRODUCER_PATH,
        MASKED_GATE_PATH,
        MASKED_CERTIFIER_PATH,
        *MASKED_FOCUSED_TEST_PATHS,
        CAUSAL_RUNNER_TEST_PATH,
        PREFLIGHT_VERIFIER_PATH,
    }
    unresolved = primary_paths | extras
    receipt = _fixed_artifact_path(
        selected.artifact_root,
        DEFAULT_RECEIPT_RELATIVE_PATH,
    ).absolute()
    if any(path.absolute() == receipt for path in unresolved):
        raise MaskedExecutionPreflightError(
            "the new receipt cannot be a member of its own source binding"
        )
    if any(path.is_symlink() or not path.is_file() for path in unresolved):
        raise MaskedExecutionPreflightError(
            "preflight source closure is incomplete or contains a symlink"
        )
    resolved = {path.resolve(strict=True) for path in unresolved}
    relative = [_relative_path(path, selected) for path in resolved]
    if len(relative) != len(set(relative)):
        raise MaskedExecutionPreflightError(
            "preflight source closure has duplicate relative paths"
        )
    return tuple(sorted(resolved, key=lambda path: _relative_path(path, selected)))


def snapshot_preflight_sources(
    layout: PreflightLayout | None = None,
) -> tuple[
    tuple[dict[str, Any], ...],
    dict[Path, bytes],
]:
    """Snapshot exact safe source bytes and return canonical file records."""

    selected = _normalized_layout(layout)
    paths = preflight_source_paths(selected)
    snapshot = {path: _read_regular(path) for path in paths}
    records = tuple(
        {
            "byte_count": len(snapshot[path]),
            "path": _relative_path(path, selected),
            "sha256": sha256_bytes(snapshot[path]),
        }
        for path in paths
    )
    return records, snapshot


def assert_preflight_sources_unchanged(
    snapshot: Mapping[Path, bytes],
    layout: PreflightLayout | None = None,
) -> None:
    """Fail if safe source membership or any byte changed after the snapshot."""

    selected = _normalized_layout(layout)
    if tuple(snapshot) != preflight_source_paths(selected):
        raise MaskedExecutionPreflightError(
            "preflight source membership changed during verification"
        )
    changed = [
        _relative_path(path, selected)
        for path, original in snapshot.items()
        if _read_regular(path) != original
    ]
    if changed:
        raise MaskedExecutionPreflightError(
            "preflight source bytes changed during verification: " + ", ".join(changed)
        )


def _source_binding_record(
    file_records: tuple[dict[str, Any], ...],
    layout: PreflightLayout,
) -> dict[str, Any]:
    primary_paths = primary_execution_source_paths(layout)
    primary_relative = [_relative_path(path, layout) for path in primary_paths]
    files = [dict(record) for record in file_records]
    digest_payload = {
        "files": files,
        "schema": SOURCE_BINDING_SCHEMA,
        "version": SCHEMA_VERSION,
    }
    return {
        "file_count": len(files),
        "files": files,
        "primary_execution_source_file_count": len(primary_paths),
        "primary_execution_source_path_set_sha256": sha256_record(primary_relative),
        "schema": SOURCE_BINDING_SCHEMA,
        "source_binding_sha256": sha256_record(digest_payload),
        "source_binding_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-files-schema-and-version-v2"
        ),
        "version": SCHEMA_VERSION,
    }


def _direct_source_boundary_checks(verifier_raw: bytes) -> dict[str, bool]:
    try:
        tree = ast.parse(
            verifier_raw.decode("utf-8"),
            filename=str(PREFLIGHT_VERIFIER_PATH),
        )
    except (UnicodeDecodeError, SyntaxError) as error:
        raise MaskedExecutionPreflightError(
            "preflight verifier source is not parseable UTF-8 Python"
        ) from error
    imports: set[str] = set()
    calls: list[ast.expr] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imports.add(module)
            imports.update(
                f"{module}.{alias.name}" if module else alias.name
                for alias in node.names
            )
        elif isinstance(node, ast.Call):
            calls.append(node.func)
    forbidden_imports = sorted(
        module
        for module in imports
        if any(fragment in module for fragment in _FORBIDDEN_DIRECT_IMPORT_FRAGMENTS)
    )
    forbidden_calls: list[str] = []
    for function in calls:
        if isinstance(function, ast.Name) and function.id in _FORBIDDEN_CALL_NAMES:
            forbidden_calls.append(function.id)
        elif (
            isinstance(function, ast.Attribute)
            and function.attr in _FORBIDDEN_CALL_ATTRIBUTES
        ):
            forbidden_calls.append(function.attr)
    if forbidden_imports or forbidden_calls:
        raise MaskedExecutionPreflightError(
            "preflight verifier crossed its direct source boundary; "
            f"imports={forbidden_imports!r}, calls={sorted(forbidden_calls)!r}"
        )
    return {
        "no_causal_runner_or_protocol_builder_imported": True,
        "no_gate_instantiated_or_evaluated": True,
        "no_masked_producer_or_certifier_imported_or_called": True,
        "no_solver_directly_imported_or_called": True,
    }


def verify_masked_execution_preflight(
    layout: PreflightLayout | None = None,
) -> dict[str, Any]:
    """Build the deterministic privacy-safe Protocol M receipt envelope."""

    selected = _normalized_layout(layout)
    _protocol, masked_plan, campaign_a_custody = _verify_frozen_protocol_inputs(
        selected
    )
    file_records, source_snapshot = snapshot_preflight_sources(selected)
    verifier_raw = source_snapshot[PREFLIGHT_VERIFIER_PATH]
    boundary_checks = _direct_source_boundary_checks(verifier_raw)

    templates = _normalized_spec_templates(masked_plan)
    if len(templates) != FROZEN_MASKED_CELL_COUNT:
        raise MaskedExecutionPreflightError(
            "normalized masked template denominator changed"
        )
    template_sequence = {
        "placeholder_name": EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_NAME,
        "placeholder_sha256": (EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_SHA256),
        "removed_field": REMOVED_SPEC_FIELD,
        "schema": SPEC_TEMPLATE_SEQUENCE_SCHEMA,
        "templates": [dict(template) for template in templates],
        "version": SCHEMA_VERSION,
    }
    ordered_hashes = [
        {
            "ordinal": template["ordinal"],
            "plan_cell_sha256": template["plan_cell_sha256"],
            "spec_template_sha256": template["spec_template_sha256"],
        }
        for template in templates
    ]
    cells = masked_plan["cells"]
    condition_counts = dict(
        sorted(Counter(cell["masked_condition"] for cell in cells).items())
    )
    move_arm_counts = dict(sorted(Counter(cell["arm_id"] for cell in cells).items()))
    if condition_counts != {"main-A0": 560, "sham-S0": 560}:
        raise MaskedExecutionPreflightError("masked condition denominator changed")
    if move_arm_counts != {"A1": 560, "A2": 560}:
        raise MaskedExecutionPreflightError("masked move-arm denominator changed")

    gate_identity = {
        "record": exact_gate_identity_record(),
        "sha256": exact_gate_identity_sha256(),
        "sha256_scope": ("sha256-of-canonical-ascii-json-of-gate-identity-record-v1"),
    }
    if gate_identity["sha256"] != sha256_record(gate_identity["record"]):
        raise MaskedExecutionPreflightError("exact gate identity digest changed")

    source_binding = _source_binding_record(file_records, selected)
    _require_exact_keys(
        source_binding,
        _SOURCE_BINDING_KEYS,
        context="source binding",
    )
    checks = {
        "all_1120_frozen_cells_adapted": True,
        "campaign_a_sanitized_disclosure_pinned": True,
        "causal_protocol_and_receipt_pinned": True,
        "exact_gate_identity_bound_without_gate_execution": True,
        "no_raw_campaign_a_receipt_or_shard_read": True,
        "only_runtime_execution_source_closure_field_removed": True,
        "ordered_normalized_spec_templates_hashed": True,
        "source_membership_and_bytes_bound": True,
        **boundary_checks,
    }
    record = {
        "adapter": {
            "cell_count": len(templates),
            "condition_counts": condition_counts,
            "move_arm_counts": move_arm_counts,
            "normalization": {
                "placeholder_name": (EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_NAME),
                "placeholder_sha256": (EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_SHA256),
                "removed_field": REMOVED_SPEC_FIELD,
                "removed_field_count_per_template": 1,
            },
            "ordered_spec_template_hashes": ordered_hashes,
            "spec_template_sequence_sha256": sha256_record(template_sequence),
            "spec_template_sequence_sha256_scope": (
                "sha256-of-canonical-ascii-json-of-full-ordered-normalized-"
                "spec-template-sequence-v2"
            ),
        },
        "campaign_a_custody": campaign_a_custody,
        "checks": checks,
        "execution_census": {
            "certifier_invocation_count": 0,
            "frozen_masked_outcome_count": 0,
            "gate_evaluation_count": 0,
            "gate_instantiation_count": 0,
            "masked_producer_invocation_count": 0,
            "solver_invocation_count": 0,
        },
        "gate_identity": gate_identity,
        "masked_plan_sha256": MASKED_PLAN_SHA256,
        "nonclaims": {
            "authenticity_established_by_self_hash": False,
            "fabric_or_wse3_execution_verified": False,
            "frozen_masked_outcomes_observed": False,
            "runtime_execution_source_closure_frozen": False,
            "scientific_result_established": False,
        },
        "protocol": {
            "file_sha256": PROTOCOL_FILE_SHA256,
            "receipt_file_sha256": PROTOCOL_RECEIPT_FILE_SHA256,
            "sha256": PROTOCOL_SHA256,
            "verifier_source_sha256": PROTOCOL_VERIFIER_SOURCE_SHA256,
        },
        "schema": RECEIPT_SCHEMA,
        "source_binding": source_binding,
        "status": ("privacy-safe-outcome-blind-masked-execution-preflight-v2-verified"),
        "version": SCHEMA_VERSION,
    }
    _require_exact_keys(
        record,
        _RECEIPT_RECORD_KEYS,
        context="preflight receipt record",
    )
    _require_exact_keys(
        record["adapter"],
        _ADAPTER_KEYS,
        context="preflight adapter record",
    )
    assert_preflight_sources_unchanged(source_snapshot, selected)
    envelope = {
        "record": record,
        "record_sha256": sha256_record(record),
        "record_sha256_scope": ("sha256-of-canonical-ascii-json-of-record-field-v1"),
    }
    _require_exact_keys(
        envelope,
        _ENVELOPE_KEYS,
        context="preflight receipt envelope",
    )
    return envelope


def build_preflight_candidate_bytes(
    layout: PreflightLayout | None = None,
) -> bytes:
    """Return canonical candidate bytes without retaining an artifact."""

    return canonical_json_bytes(verify_masked_execution_preflight(layout)) + b"\n"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Verify exact privacy-safe outcome-blind readiness for "
            "Experiment 017 Protocol M"
        )
    )
    parser.parse_args(argv)
    try:
        data = build_preflight_candidate_bytes()
    except (
        OSError,
        MaskedExecutionPreflightError,
        primary.PrimaryShamOutcomeError,
    ) as error:
        raise SystemExit(f"masked execution preflight failed: {error}") from error
    sys.stdout.buffer.write(data)
    return 0


__all__ = [
    "CAUSAL_RUNNER_PATH",
    "DEFAULT_RECEIPT_PATH",
    "DEFAULT_RECEIPT_RELATIVE_PATH",
    "DISCLOSURE_FILE_SHA256",
    "DISCLOSURE_PATH",
    "DISCLOSURE_RECORD_SHA256",
    "DISCLOSURE_RELATIVE_PATH",
    "EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_NAME",
    "EXECUTION_SOURCE_CLOSURE_PLACEHOLDER_SHA256",
    "MASKED_PLAN_SHA256",
    "MaskedExecutionPreflightError",
    "PREFLIGHT_VERIFIER_PATH",
    "PROTOCOL_FILE_SHA256",
    "PROTOCOL_PATH",
    "PROTOCOL_RECEIPT_FILE_SHA256",
    "PROTOCOL_RECEIPT_PATH",
    "PROTOCOL_SHA256",
    "PROTOCOL_VERIFIER_PATH",
    "PreflightLayout",
    "RECEIPT_SCHEMA",
    "assert_preflight_sources_unchanged",
    "build_preflight_candidate_bytes",
    "canonical_json_bytes",
    "preflight_source_paths",
    "primary_execution_source_paths",
    "production_layout",
    "sha256_bytes",
    "sha256_record",
    "snapshot_preflight_sources",
    "verify_masked_execution_preflight",
]

if __name__ == "__main__":
    raise SystemExit(main())
