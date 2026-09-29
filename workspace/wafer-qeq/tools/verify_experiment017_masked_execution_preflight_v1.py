#!/usr/bin/env python3
"""Verify outcome-blind readiness for Experiment 017 Protocol M.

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
from collections.abc import Mapping, Sequence
import hashlib
import json
from pathlib import Path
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


EXPERIMENT: Final = ROOT / "experiments" / "017_a2_critical_pair_development"
PROTOCOL_PATH: Final = EXPERIMENT / "primary_sham_causal_followup_protocol_v1.json"
PROTOCOL_VERIFIER_PATH: Final = (
    ROOT / "tools" / "verify_experiment017_primary_sham_causal_followup_protocol_v1.py"
)
PROTOCOL_RECEIPT_PATH: Final = (
    EXPERIMENT / "primary_sham_causal_followup_protocol_verification_v1.json"
)
CAUSAL_RUNNER_PATH: Final = (
    ROOT / "tools" / "run_experiment017_primary_sham_causal_followups.py"
)
PREFLIGHT_VERIFIER_PATH: Final = Path(__file__).resolve()
DEFAULT_RECEIPT_PATH: Final = (
    EXPERIMENT / "primary_sham_masked_execution_preflight_v1.json"
)

MASKED_CONTRACT_PATH: Final = ROOT / "tools" / "experiment017_masked_contract_v1.py"
MASKED_ADAPTER_PATH: Final = ROOT / "tools" / "experiment017_masked_plan_adapter_v1.py"
MASKED_PRODUCER_PATH: Final = ROOT / "tools" / "experiment017_masked_optimizer_v1.py"
MASKED_GATE_PATH: Final = ROOT / "tools" / "experiment017_masked_exact_gate_v1.py"
MASKED_CERTIFIER_PATH: Final = (
    ROOT / "tools" / "certify_experiment017_masked_neighborhood_v1.py"
)
MASKED_FOCUSED_TEST_PATHS: Final = (
    ROOT / "tests" / "test_experiment017_masked_plan_adapter_v1.py",
    ROOT / "tests" / "test_experiment017_masked_optimizer_v1.py",
    ROOT / "tests" / "test_experiment017_masked_certifier_v1.py",
)
CAUSAL_RUNNER_TEST_PATH: Final = (
    ROOT / "tests" / "test_experiment017_primary_sham_causal_followup_runner.py"
)

PROTOCOL_FILE_SHA256: Final = (
    "709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203"
)
PROTOCOL_SHA256: Final = (
    "53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e"
)
MASKED_PLAN_SHA256: Final = (
    "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
)
PROTOCOL_VERIFIER_SOURCE_SHA256: Final = (
    "25ad8486ed5fae4b61c33b848c2b5df4066975952baf1e1f0197f9feeca0bad7"
)
PROTOCOL_RECEIPT_FILE_SHA256: Final = (
    "f511cedccd7fd45a62c2b6f76d65dc8f52e66d4304b2199e1bd428508d883d9b"
)

SCHEMA_VERSION: Final = 1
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
    "all-zero-outcome-blind-execution-source-closure-placeholder-v1"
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


def _verify_frozen_protocol_inputs() -> tuple[dict[str, Any], dict[str, Any]]:
    protocol_raw, envelope = _parse_canonical_json_file(
        PROTOCOL_PATH,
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
        or protocol.get("version") != SCHEMA_VERSION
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
        or masked_plan["version"] != SCHEMA_VERSION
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

    verifier_raw = _read_regular(PROTOCOL_VERIFIER_PATH)
    if sha256_bytes(verifier_raw) != PROTOCOL_VERIFIER_SOURCE_SHA256:
        raise MaskedExecutionPreflightError(
            "frozen causal protocol verifier source changed"
        )
    _receipt_raw, receipt = _parse_canonical_json_file(
        PROTOCOL_RECEIPT_PATH,
        expected_file_sha256=PROTOCOL_RECEIPT_FILE_SHA256,
    )
    _require_exact_keys(
        receipt,
        _ENVELOPE_KEYS,
        context="causal protocol verification receipt",
    )
    receipt_record = receipt["record"]
    if (
        type(receipt_record) is not dict
        or receipt["record_sha256"] != sha256_record(receipt_record)
        or receipt["record_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-record-field-v1"
        or receipt_record.get("schema")
        != "waferqeq.experiment017-primary-sham-causal-followup-verification"
        or receipt_record.get("version") != SCHEMA_VERSION
        or receipt_record.get("protocol_file_sha256") != PROTOCOL_FILE_SHA256
        or receipt_record.get("protocol_sha256") != PROTOCOL_SHA256
        or receipt_record.get("masked_plan_sha256") != MASKED_PLAN_SHA256
        or receipt_record.get("checks", {}).get("no_optimizer_or_solver_executed")
        is not True
    ):
        raise MaskedExecutionPreflightError(
            "frozen causal verification receipt binding changed"
        )
    if sha256_bytes(protocol_raw) != PROTOCOL_FILE_SHA256:
        raise AssertionError("protocol bytes changed after their pinned read")
    return protocol, masked_plan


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


def _relative_path(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError as error:
        raise MaskedExecutionPreflightError(
            f"preflight source is outside the repository: {path}"
        ) from error


def primary_execution_source_paths() -> tuple[Path, ...]:
    """Return the primary runner's exact current execution-source membership."""

    try:
        paths = primary._execution_source_paths()
    except (OSError, primary.PrimaryShamOutcomeError) as error:
        raise MaskedExecutionPreflightError(
            f"primary execution-source closure failed: {error}"
        ) from error
    return tuple(paths)


def preflight_source_paths() -> tuple[Path, ...]:
    """Return all source bytes bound by the outcome-blind readiness receipt."""

    primary_paths = set(primary_execution_source_paths())
    extras = {
        CAUSAL_RUNNER_PATH,
        PROTOCOL_PATH,
        PROTOCOL_VERIFIER_PATH,
        PROTOCOL_RECEIPT_PATH,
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
    receipt = DEFAULT_RECEIPT_PATH.absolute()
    if any(path.absolute() == receipt for path in unresolved):
        raise MaskedExecutionPreflightError(
            "the new receipt cannot be a member of its own source binding"
        )
    if any(path.is_symlink() or not path.is_file() for path in unresolved):
        raise MaskedExecutionPreflightError(
            "preflight source closure is incomplete or contains a symlink"
        )
    resolved = {path.resolve(strict=True) for path in unresolved}
    return tuple(sorted(resolved, key=_relative_path))


def snapshot_preflight_sources() -> tuple[
    tuple[dict[str, Any], ...],
    dict[Path, bytes],
]:
    """Snapshot exact source bytes and return canonical file records."""

    paths = preflight_source_paths()
    snapshot = {path: _read_regular(path) for path in paths}
    records = tuple(
        {
            "byte_count": len(snapshot[path]),
            "path": _relative_path(path),
            "sha256": sha256_bytes(snapshot[path]),
        }
        for path in paths
    )
    return records, snapshot


def assert_preflight_sources_unchanged(
    snapshot: Mapping[Path, bytes],
) -> None:
    """Fail if source membership or any byte changed after the snapshot."""

    if tuple(snapshot) != preflight_source_paths():
        raise MaskedExecutionPreflightError(
            "preflight source membership changed during verification"
        )
    changed = [
        _relative_path(path)
        for path, original in snapshot.items()
        if _read_regular(path) != original
    ]
    if changed:
        raise MaskedExecutionPreflightError(
            "preflight source bytes changed during verification: " + ", ".join(changed)
        )


def _source_binding_record(
    file_records: tuple[dict[str, Any], ...],
) -> dict[str, Any]:
    primary_paths = primary_execution_source_paths()
    primary_relative = [_relative_path(path) for path in primary_paths]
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
            "sha256-of-canonical-ascii-json-of-files-schema-and-version-v1"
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


def verify_masked_execution_preflight() -> dict[str, Any]:
    """Build the deterministic outcome-blind Protocol M receipt envelope."""

    _protocol, masked_plan = _verify_frozen_protocol_inputs()
    file_records, source_snapshot = snapshot_preflight_sources()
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

    source_binding = _source_binding_record(file_records)
    _require_exact_keys(
        source_binding,
        _SOURCE_BINDING_KEYS,
        context="source binding",
    )
    checks = {
        "all_1120_frozen_cells_adapted": True,
        "causal_protocol_and_receipt_pinned": True,
        "exact_gate_identity_bound_without_gate_execution": True,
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
                "spec-template-sequence-v1"
            ),
        },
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
        "status": "outcome-blind-masked-execution-preflight-verified",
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
    assert_preflight_sources_unchanged(source_snapshot)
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Verify exact outcome-blind readiness for Experiment 017 Protocol M"
        )
    )
    parser.parse_args(argv)
    try:
        receipt = verify_masked_execution_preflight()
    except (
        OSError,
        MaskedExecutionPreflightError,
        primary.PrimaryShamOutcomeError,
    ) as error:
        raise SystemExit(f"masked execution preflight failed: {error}") from error
    sys.stdout.write(canonical_json_bytes(receipt).decode("ascii"))
    return 0


__all__ = [
    "CAUSAL_RUNNER_PATH",
    "DEFAULT_RECEIPT_PATH",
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
    "RECEIPT_SCHEMA",
    "assert_preflight_sources_unchanged",
    "canonical_json_bytes",
    "preflight_source_paths",
    "primary_execution_source_paths",
    "sha256_bytes",
    "sha256_record",
    "snapshot_preflight_sources",
    "verify_masked_execution_preflight",
]


if __name__ == "__main__":
    raise SystemExit(main())
