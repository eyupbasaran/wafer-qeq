#!/usr/bin/env python3
"""Independently validate privacy-refrozen Experiment 017 v2 outcome shards.

This module is deliberately outcome-free and dependency-neutral.  It uses only
the Python standard library, does not import either runner, and never imports or
invokes a solver, optimizer, certifier, gate, or compiler implementation.

The frozen cell catalog is reconstructed from two pinned public-support artifacts:

* S, M, and L are read from the exact frozen causal protocol; and
* L-new-sham is independently rebuilt from the sealed manifest's nested order,
  then checked cell-for-cell against the L plan's frozen counterpart bindings.

The public byte API is the canonical parsing and validation security boundary.
Callers processing a campaign should load one immutable catalog and pass the
campaign's already-audited execution-source closure to every validation call.
Self-hashes establish local integrity, not authenticity. This v2 validator never reads the private predecessor protocol, raw lifecycle receipts, raw Campaign-A diagnostics, or prior outcome shards. Normalized masked-spec template identities are independently derived from frozen cells rather than trusted from a retained preflight receipt.

This validator recomputes retained schedule feasibility, abstract-resource use,
objectives, deterministic transcript policy, and record custody. It does not
claim to rerun a fixed-tree search. In particular, a legacy trial retains only
``solver_result_sha256`` plus summary fields, not the solver-result record, so
its first-query digest is opaque here. Likewise, reported dynamic-programming
status/counters do not by themselves establish enumeration completeness or
global fixed-tree optimality.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
from types import MappingProxyType
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
PROTOCOL_PATH = EXPERIMENT / "primary_sham_causal_followup_protocol_v2.json"

MANIFEST_PATH = (
    ROOT
    / "evidence"
    / "experiment017-primary-sham-portfolio-20260727"
    / "primary-sham-portfolio-manifest.json"
)

PROTOCOL_FILE_SHA256 = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
PROTOCOL_SHA256 = "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
PROTOCOL_RECEIPT_FILE_SHA256 = (
    "ab95aca4cd211906a3afae074596fd69c83cb2ad15247b7a3b0a28a74d9dd656"
)
MANIFEST_FILE_SHA256 = (
    "e8efd824c232265e7f8db78a16da07615e8c768dba99a2eeaf00d79d3f787d29"
)
MANIFEST_SHA256 = "eab5c6a223ea0009a20137c4bbb2c88a8c129ed2d0181d84994b6cbffb460693"

RESTRICTED_PLAN_SHA256 = (
    "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
)
MASKED_PLAN_SHA256 = "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
COMPARATOR_PLAN_SHA256 = (
    "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"
)
CURRENT_SHAM_ENABLED_PLAN_SHA256 = (
    "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
)

ANALYSIS_PLAN_FILE_SHA256 = (
    "2ceff15691bc87220c3ad36b27add15706f2da8db8426ec21fc1d632730ef52b"
)
ANALYSIS_CUSTODY_FILE_SHA256 = (
    "056775d176d84c6f6dc12cb12a54add1c284ac38b33eb58a63abfa63ca221fb2"
)
EXECUTION_POLICY_FILE_SHA256 = (
    "2b07a8dbb92dcb6a1ccd0e488a006dd16ac1866986bf4610daa1b4f822ddaba3"
)
SENTINEL_PLAN_FILE_SHA256 = (
    "c8aaa400322e85efa12d465ad6898c3489954b01fe011395973685f3d5389bcc"
)

SHARD_SCHEMA = "waferqeq.experiment017-primary-sham-causal-followup-outcome-shard"
PROTOCOL_SCHEMA = "waferqeq.experiment017-primary-sham-causal-followup-protocol"
VERSION = 2
PLAN_VERSION = 1
EXECUTION_SOURCE_CLOSURE_SHA256_SCOPE = (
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

DESIGN_S = "S-restricted-fixed-state-mechanism"
DESIGN_M = "M-masked-main-vs-sham-production-causality"
DESIGN_L = "L-legacy-only-candidate-augmentation-control"
DESIGN_L_NEW_SHAM = "L-matched-new-sham-enabled-counterpart"
DESIGN_ORDER = (DESIGN_S, DESIGN_M, DESIGN_L, DESIGN_L_NEW_SHAM)
CELL_COUNTS = {
    DESIGN_S: 1120,
    DESIGN_M: 1120,
    DESIGN_L: 560,
    DESIGN_L_NEW_SHAM: 560,
}
PLAN_SHA256 = {
    DESIGN_S: RESTRICTED_PLAN_SHA256,
    DESIGN_M: MASKED_PLAN_SHA256,
    DESIGN_L: COMPARATOR_PLAN_SHA256,
    DESIGN_L_NEW_SHAM: CURRENT_SHAM_ENABLED_PLAN_SHA256,
}
PROTOCOL_DESIGN_KEY = {
    DESIGN_S: "restricted_four_state_sham",
    DESIGN_M: "masked_main_vs_sham_optimizer_intervention",
    DESIGN_L: "legacy_main_optimizer_comparator",
    DESIGN_L_NEW_SHAM: "legacy_main_optimizer_comparator",
}

S_STAGE_ORDER = (
    "registered-input-reconstruction",
    "fixed-tree-context-reconstruction",
    "fixed-tree-exhaustive-solve",
    "fixed-tree-optimality-and-verification",
    "structural-prediction-check",
)
OPTIMIZER_STAGE_ORDER = (
    "registered-input-reconstruction",
    "initial-fixed-tree-reconstruction",
    "joint-optimizer",
    "independent-development-certifier",
    "synthetic-structural-device-lowering",
    "synthetic-structural-device-verification",
)
M_STAGE_ORDER = (
    "registered-input-reconstruction",
    "initial-fixed-tree-reconstruction",
    "exact-masked-optimizer",
    "independent-masked-neighborhood-certifier",
    "synthetic-structural-device-lowering",
    "synthetic-structural-device-verification",
)
STAGE_STATUS_VALUES = frozenset({"passed", "failed", "not-attempted"})
SCIENTIFIC_FIELDS = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
)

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

MAX_SHARD_BYTES = 64 * 1024 * 1024
MAX_FROZEN_ARTIFACT_BYTES = 8 * 1024 * 1024
MAX_JSON_DEPTH = 96
MAX_JSON_NODES = 2_000_000
MAX_INTEGER_DIGITS = 32

MASKED_SCHEMA_VERSION = 1
MASKED_SPEC_SCHEMA = "waferqeq.experiment017-exact-masked-spec"
MASKED_GATE_REQUEST_SCHEMA = "waferqeq.experiment017-exact-masked-gate-request"
MASKED_GATE_OUTCOME_SCHEMA = "waferqeq.experiment017-exact-masked-gate-outcome"
MASKED_GATE_RECEIPT_SCHEMA = "waferqeq.experiment017-exact-masked-gate-receipt"
MASKED_GATE_EVENT_SCHEMA = "waferqeq.experiment017-exact-masked-gate-event"
MASKED_RESULT_SCHEMA = "waferqeq.experiment017-exact-masked-result"
MASKED_CERTIFICATE_SCHEMA = (
    "waferqeq.experiment017-exact-masked-independent-certificate"
)
MASKED_SEQUENCE_SCHEMA = "waferqeq.experiment017-exact-masked-certified-sequence"
MASKED_STATE_ORDER = ("II", "X0I1", "I0A1", "X0A1")
MASKED_ROLE0_FAMILY_ID = "experiment017-masked-role0-intervention-v1"
MASKED_ROLE1_FAMILY_ID = "experiment017-masked-role1-common-a1-v1"
MASKED_CANDIDATE_POLICY = "exact-fixed-target-activation-no-legacy-no-reversion-v1"
MASKED_SELECTION_RULE = "complete-group-best-strict-a2-selection-tuple-v1"
MASKED_STOP_REASONS = (
    "candidate-solve-cap",
    "candidate-portfolio-local-optimum",
    "descent-step-cap",
    "fixed-tree-solver-cap",
)
MASKED_CENSOR_REASONS = frozenset(
    {"candidate-solve-cap", "descent-step-cap", "fixed-tree-solver-cap"}
)
MASKED_GATE_STATUSES = frozenset({"optimal", "capped", "infeasible"})
MASKED_OPTIMAL_DISPOSITIONS = frozenset(
    {
        "accepted",
        "cap-incomplete-group",
        "dominated",
        "duplicate-state",
        "fixed-tree-solver-cap-incomplete-group",
        "not-improving",
    }
)
MASKED_GATE_IDENTITY_SHA256 = (
    "4633429a7cc95250c46ddbd94eaa7b90895253b748027a6d152a869e5fcc8b5c"
)

A2_DEVELOPMENT_SCOPE = "a2-joint-tree-pack-epoch-development-synthetic-v2"
LEGACY_STOP_REASONS = frozenset(
    {
        "candidate-solve-cap",
        "candidate-portfolio-local-optimum",
        "descent-step-cap",
    }
)
LEGACY_TRIAL_DISPOSITIONS = frozenset(
    {
        "accepted",
        "dominated",
        "duplicate-state",
        "not-improving",
        "solver-capped",
        "solver-infeasible",
    }
)
TREE_CANDIDATE_FAMILIES = (
    "pruned-xy",
    "pruned-yx",
    "shortest-path-union",
    "congestion-priced-terminal-attachment",
)
CANDIDATE_NEIGHBORHOOD_SCHEMA = "waferqeq.a2-development-candidate-neighborhood"
CANDIDATE_NEIGHBORHOOD_ORDER = (
    "incumbent-then-one-value-by-value-family-then-two-value-by-"
    "increasing-value-pair-and-family-cartesian-product-v1"
)
CANDIDATE_SELECTION_RULE = (
    "best-strict-selection-tuple-across-complete-configured-neighborhood-v1"
)
FIXED_TREE_LIMITS = {
    "max_epoch_action_combinations": 2_000_000,
    "max_events": 16,
    "max_layer_states": 250_000,
    "max_slot_subsets_per_state": 1_000_000,
}

DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE = "wse-device-structure-v2-synthetic-test-fixture"
DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS = [
    "no CSL source or executable is generated",
    "no compiler-origin or compiled-image binding is established",
    "no runtime or Fabric Simulator execution is represented",
    "no device-legality claim is established",
    "no physical WSE-3 behavior or performance is established",
]
DEVICE_NONCLAIMS = [
    "no Fabric Simulator execution is represented",
    "no physical WSE-3 timing, power, or performance is established",
    "static verification alone is not a device-legality claim",
]


class CausalShardValidationError(ValueError):
    """Raised when a frozen cell or causal shard fails closed."""


def canonical_json_bytes(value: object) -> bytes:
    """Encode the repository's exact canonical ASCII JSON form."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise CausalShardValidationError(
            "value is not canonical ASCII JSON compatible"
        ) from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _fail(message: str) -> None:
    raise CausalShardValidationError(message)


def _parse_integer(token: str) -> int:
    digits = token[1:] if token.startswith("-") else token
    if not digits or len(digits) > MAX_INTEGER_DIGITS:
        _fail("JSON integer exceeds the independent validator bound")
    return int(token)


def _reject_noninteger(token: str) -> object:
    _fail(f"non-integer JSON number is forbidden: {token!r}")
    raise AssertionError("unreachable")


def _object_without_duplicates(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            _fail(f"duplicate JSON object key is forbidden: {key!r}")
        result[key] = value
    return result


def _validate_json_tree(value: object) -> None:
    nodes = 0
    stack: list[tuple[object, int]] = [(value, 1)]
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if nodes > MAX_JSON_NODES:
            _fail("JSON node count exceeds the independent validator bound")
        if depth > MAX_JSON_DEPTH:
            _fail("JSON depth exceeds the independent validator bound")
        if item is None or type(item) in {bool, int, str}:
            continue
        if type(item) is list:
            stack.extend((child, depth + 1) for child in item)
            continue
        if type(item) is dict:
            if not all(type(key) is str for key in item):
                _fail("JSON object keys must be exact strings")
            stack.extend((child, depth + 1) for child in item.values())
            continue
        _fail(f"forbidden JSON value type: {type(item).__name__}")


def _parse_canonical_json(
    raw: bytes,
    *,
    trailing_lf: bool,
    byte_limit: int,
    context: str,
) -> dict[str, Any]:
    if type(raw) is not bytes:
        raise TypeError(f"{context} raw input must be exactly bytes")
    if not raw or len(raw) > byte_limit:
        _fail(f"{context} byte length is outside the independent bound")
    payload = raw[:-1] if trailing_lf and raw.endswith(b"\n") else raw
    if trailing_lf and (not raw.endswith(b"\n") or payload.endswith(b"\r")):
        _fail(f"{context} must contain exactly one canonical LF terminator")
    if not trailing_lf and raw.endswith((b"\n", b"\r")):
        _fail(f"{context} must not contain a trailing line terminator")
    try:
        text = payload.decode("ascii")
        value = json.loads(
            text,
            object_pairs_hook=_object_without_duplicates,
            parse_int=_parse_integer,
            parse_float=_reject_noninteger,
            parse_constant=_reject_noninteger,
        )
    except CausalShardValidationError:
        raise
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise CausalShardValidationError(
            f"{context} is not bounded canonical ASCII JSON"
        ) from error
    _validate_json_tree(value)
    if type(value) is not dict:
        _fail(f"{context} top level must be an exact object")
    expected = canonical_json_bytes(value) + (b"\n" if trailing_lf else b"")
    if raw != expected:
        _fail(f"{context} bytes are not canonical")
    return value


def _read_pinned_json(
    path: Path,
    expected_sha256: str,
    *,
    context: str,
) -> tuple[bytes, dict[str, Any]]:
    try:
        initial = path.lstat()
    except OSError as error:
        raise CausalShardValidationError(f"{context} is unavailable") from error
    if stat.S_ISLNK(initial.st_mode) or not stat.S_ISREG(initial.st_mode):
        _fail(f"{context} must be a nonsymlink regular file")
    if not 0 < initial.st_size <= MAX_FROZEN_ARTIFACT_BYTES:
        _fail(f"{context} byte length is outside its frozen bound")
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
            or not 0 < opened.st_size <= MAX_FROZEN_ARTIFACT_BYTES
        ):
            _fail(f"{context} changed while opening")
        with os.fdopen(descriptor, "rb", closefd=True) as stream:
            descriptor = -1
            raw = stream.read(MAX_FROZEN_ARTIFACT_BYTES + 1)
            after = os.fstat(stream.fileno())
    except OSError as error:
        raise CausalShardValidationError(f"{context} could not be read") from error
    finally:
        if descriptor >= 0:
            os.close(descriptor)
    if (
        len(raw) > MAX_FROZEN_ARTIFACT_BYTES
        or after.st_size != opened.st_size
        or after.st_mtime_ns != opened.st_mtime_ns
        or len(raw) != after.st_size
    ):
        _fail(f"{context} changed while being read")
    if sha256_bytes(raw) != expected_sha256:
        _fail(f"{context} file SHA-256 differs from its pinned identity")
    value = _parse_canonical_json(
        raw,
        trailing_lf=True,
        byte_limit=MAX_FROZEN_ARTIFACT_BYTES,
        context=context,
    )
    try:
        final = path.lstat()
    except OSError as error:
        raise CausalShardValidationError(
            f"{context} changed during catalog construction"
        ) from error
    if (
        stat.S_ISLNK(final.st_mode)
        or not stat.S_ISREG(final.st_mode)
        or (final.st_dev, final.st_ino) != identity
        or final.st_size != opened.st_size
        or final.st_mtime_ns != opened.st_mtime_ns
    ):
        _fail(f"{context} changed during catalog construction")
    return raw, value


def _require_exact_dict(
    value: object,
    keys: set[str] | frozenset[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict:
        _fail(f"{context} must be an exact object")
    if set(value) != set(keys):
        missing = sorted(set(keys) - set(value))
        unexpected = sorted(set(value) - set(keys))
        _fail(
            f"{context} key set changed; missing={missing!r}, unexpected={unexpected!r}"
        )
    return value


def _require_sha256(value: object, *, context: str) -> str:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        _fail(f"{context} is not a lowercase SHA-256 digest")
    return value


def _require_nonnegative(value: object, *, context: str) -> int:
    if type(value) is not int or value < 0:
        _fail(f"{context} must be a nonnegative exact integer")
    return value


def _require_positive(value: object, *, context: str) -> int:
    if type(value) is not int or value <= 0:
        _fail(f"{context} must be a positive exact integer")
    return value


def _exact_typed_record(
    value: object,
    expected: Mapping[str, object],
) -> bool:
    return (
        type(value) is dict
        and set(value) == set(expected)
        and all(
            type(value[key]) is type(expected_value) and value[key] == expected_value
            for key, expected_value in expected.items()
        )
    )


@dataclass(frozen=True, slots=True)
class FrozenCellCatalog:
    """Immutable canonical cell bytes and plan bindings for all four designs."""

    _cell_bytes: Mapping[str, tuple[bytes, ...]]
    cell_sha256s: Mapping[str, tuple[str, ...]]
    plan_sha256s: Mapping[str, str]
    masked_spec_template_sha256s: tuple[str, ...]
    masked_gate_identity_sha256: str

    def expected_cell(self, design_id: str, ordinal: int) -> dict[str, Any]:
        if design_id not in DESIGN_ORDER:
            _fail("unknown causal design ID")
        if type(ordinal) is not int or not 0 <= ordinal < CELL_COUNTS[design_id]:
            _fail("causal ordinal is outside the frozen design denominator")
        raw = self._cell_bytes[design_id][ordinal]
        return _parse_canonical_json(
            raw,
            trailing_lf=False,
            byte_limit=MAX_FROZEN_ARTIFACT_BYTES,
            context="immutable frozen cell",
        )


def _verify_protocol_plan(
    plan: object,
    *,
    schema: str,
    count: int,
    plan_sha256: str,
) -> list[dict[str, Any]]:
    if type(plan) is not dict:
        _fail(f"{schema} plan is not an exact object")
    if (
        plan.get("schema") != schema
        or plan.get("version") != PLAN_VERSION
        or plan.get("cell_count") != count
        or plan.get("plan_sha256") != plan_sha256
    ):
        _fail(f"{schema} frozen plan identity changed")
    body = dict(plan)
    body.pop("plan_sha256", None)
    if sha256_record(body) != plan_sha256:
        _fail(f"{schema} frozen plan inner digest changed")
    cells = plan.get("cells")
    if (
        type(cells) is not list
        or len(cells) != count
        or [cell.get("ordinal") for cell in cells if type(cell) is dict]
        != list(range(count))
    ):
        _fail(f"{schema} frozen cell order changed")
    result: list[dict[str, Any]] = []
    for ordinal, cell in enumerate(cells):
        if type(cell) is not dict:
            _fail(f"{schema} cell {ordinal} is not an exact object")
        cell_body = dict(cell)
        observed = cell_body.pop("cell_sha256", None)
        if observed != sha256_record(cell_body) or cell.get("ordinal") != ordinal:
            _fail(f"{schema} cell {ordinal} digest or ordinal changed")
        result.append(cell)
    return result


def _rebuild_current_sham_cells(
    manifest_envelope: Mapping[str, Any],
) -> list[dict[str, Any]]:
    envelope = _require_exact_dict(
        manifest_envelope,
        {"manifest", "manifest_sha256", "manifest_sha256_scope"},
        context="sealed manifest envelope",
    )
    manifest = envelope["manifest"]
    if (
        type(manifest) is not dict
        or envelope["manifest_sha256"] != MANIFEST_SHA256
        or envelope["manifest_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-manifest-field-v1"
        or sha256_record(manifest) != MANIFEST_SHA256
    ):
        _fail("sealed manifest inner identity changed")
    members = manifest.get("member_records")
    if type(members) is not list or len(members) != 70:
        _fail("sealed manifest member denominator changed")

    cells: list[dict[str, Any]] = []
    ordinal = 0
    for member_index, member in enumerate(members):
        if type(member) is not dict:
            _fail("sealed manifest member is not an exact object")
        payloads = member.get("payload_records")
        if type(payloads) is not list:
            _fail("sealed manifest payload array changed type")
        for payload_index, payload in enumerate(payloads):
            if type(payload) is not dict:
                _fail("sealed manifest payload is not an exact object")
            resolutions = payload.get("initial_candidate_resolutions")
            arms = payload.get("optimizer_arms")
            if type(resolutions) is not list or type(arms) is not list:
                _fail("sealed manifest resolution or arm array changed type")
            for capacity_index, resolution in enumerate(resolutions):
                if type(resolution) is not dict:
                    _fail("sealed manifest resolution is not an exact object")
                initial = resolution.get("initial_fixed_ii")
                if type(initial) is not dict:
                    _fail("sealed manifest initial context changed type")
                for arm_index, arm in enumerate(arms):
                    if type(arm) is not dict or type(arm.get("options")) is not dict:
                        _fail("sealed manifest optimizer arm changed type")
                    cell = {
                        "arm_id": arm["arm_id"],
                        "arm_index": arm_index,
                        "candidate_neighborhood_sha256": arm[
                            "candidate_neighborhood_sha256"
                        ],
                        "capacity_factor": resolution["capacity_factor"],
                        "capacity_id": resolution["capacity_id"],
                        "capacity_index": capacity_index,
                        "confirmatory_core_member": member["confirmatory_core_member"],
                        "development_scope_sha256": initial["development_scope_sha256"],
                        "initial_abstract_profile_sha256": initial[
                            "abstract_profile_sha256"
                        ],
                        "initial_fixed_tree_sha256": initial["fixed_tree_sha256"],
                        "initial_schedule_sha256": initial["initial_schedule_sha256"],
                        "max_candidate_solves": arm["options"]["max_candidate_solves"],
                        "max_values_per_move": arm["options"]["max_values_per_move"],
                        "member_id": member["member_id"],
                        "member_index": member_index,
                        "ordinal": ordinal,
                        "parameters": dict(member["parameters"]),
                        "payload_index": payload_index,
                        "payload_words": payload["payload_words"],
                        "portfolio_sha256": payload["portfolio_sha256"],
                        "registry_ordinal": member["registry_ordinal"],
                        "resolution_sha256": resolution["resolution_sha256"],
                        "workload_sha256": payload["workload_sha256"],
                    }
                    cell["selected_context_sha256"] = sha256_record(
                        {
                            "arm": arm,
                            "member": member,
                            "payload": payload,
                            "resolution": resolution,
                        }
                    )
                    cell["plan_cell_sha256"] = sha256_record(cell)
                    cells.append(cell)
                    ordinal += 1

    if (
        len(cells) != 560
        or [cell["ordinal"] for cell in cells] != list(range(560))
        or Counter(cell["arm_id"] for cell in cells) != {"A1": 280, "A2": 280}
        or len(
            {
                (
                    cell["member_id"],
                    cell["payload_words"],
                    cell["capacity_factor"],
                )
                for cell in cells
            }
        )
        != 280
    ):
        _fail("independently rebuilt L-new-sham denominator or order changed")

    optimizer_ceiling = sum(cell["max_candidate_solves"] for cell in cells)
    if optimizer_ceiling != 179_200:
        _fail("independently rebuilt L-new-sham optimizer ceiling changed")
    plan_body = {
        "analysis_custody_file_sha256": ANALYSIS_CUSTODY_FILE_SHA256,
        "analysis_plan_file_sha256": ANALYSIS_PLAN_FILE_SHA256,
        "execution_policy_file_sha256": EXECUTION_POLICY_FILE_SHA256,
        "cell_count": 560,
        "cells": cells,
        "formal_cost_ceiling": {
            "certifier_fixed_tree_replay_ceiling": optimizer_ceiling,
            "combined_optimizer_and_certifier_ceiling": 2 * optimizer_ceiling,
            "initial_fixed_tree_reconstruction_unique_context_count": 280,
            "per_shard_initial_fixed_tree_reconstruction_ceiling": 560,
            "optimizer_fixed_tree_solve_ceiling": optimizer_ceiling,
            "total_per_shard_execution_ceiling": 2 * optimizer_ceiling + 560,
        },
        "manifest_file_sha256": MANIFEST_FILE_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "ordering": (
            "member_records-then-payload_records-then-"
            "initial_candidate_resolutions-then-optimizer_arms-v1"
        ),
        "schema": "waferqeq.experiment017-primary-sham-outcome-plan",
        "sentinel_ordinals": list(
            PAIR_CUSTODY["known_prior_campaign_a_sentinel_ordinals"]
        ),
        "sentinel_plan_file_sha256": SENTINEL_PLAN_FILE_SHA256,
        "version": PLAN_VERSION,
    }
    if sha256_record(plan_body) != CURRENT_SHAM_ENABLED_PLAN_SHA256:
        _fail("independently rebuilt L-new-sham full plan digest changed")
    return cells


def _masked_candidate_order(move_arm: str) -> list[str]:
    if move_arm == "A1":
        terminal = "joint-move-disabled"
    elif move_arm == "A2":
        terminal = f"{MASKED_ROLE0_FAMILY_ID}-plus-{MASKED_ROLE1_FAMILY_ID}"
    else:
        _fail("masked move arm must be exact A1 or A2")
    return [
        "incumbent-II-repack",
        MASKED_ROLE0_FAMILY_ID,
        MASKED_ROLE1_FAMILY_ID,
        terminal,
    ]


def _masked_spec_from_cell(
    cell: Mapping[str, Any],
    *,
    execution_source_closure_sha256: str,
    gate_identity_sha256: str,
) -> dict[str, Any]:
    context = cell.get("masked_context")
    if type(context) is not dict:
        _fail("frozen masked context changed type")
    condition = cell.get("masked_condition")
    move_arm = cell.get("arm_id")
    if condition not in {"main-A0", "sham-S0"} or move_arm not in {"A1", "A2"}:
        _fail("frozen masked condition or arm changed")
    role0_tree = context.get("role0_candidate_tree")
    role1_tree = context.get("role1_common_A1_tree")
    _validate_tree_record(role0_tree, context="masked role-0 target tree")
    _validate_tree_record(role1_tree, context="masked role-1 target tree")
    if sha256_record(role0_tree) != context.get(
        "role0_candidate_tree_sha256"
    ) or sha256_record(role1_tree) != context.get("role1_common_A1_tree_sha256"):
        _fail("frozen masked target-tree digest changed")
    return {
        "candidate_neighborhood": {
            "candidate_order": _masked_candidate_order(move_arm),
            "candidate_policy": MASKED_CANDIDATE_POLICY,
            "family_ids": {
                "role0": MASKED_ROLE0_FAMILY_ID,
                "role1": MASKED_ROLE1_FAMILY_ID,
            },
            "selection_rule": MASKED_SELECTION_RULE,
            "state_order": list(MASKED_STATE_ORDER),
        },
        "condition": condition,
        "development_scope_sha256": context["development_scope_sha256"],
        "execution_source_closure_sha256": execution_source_closure_sha256,
        "fixed_tree_gate_limits": dict(FIXED_TREE_LIMITS),
        "gate_identity_sha256": gate_identity_sha256,
        "initial_abstract_profile_sha256": context["initial_abstract_profile_sha256"],
        "initial_fixed_tree_sha256": context["initial_fixed_tree_sha256"],
        "initial_schedule_sha256": context["initial_schedule_sha256"],
        "masked_context_sha256": cell["masked_context_sha256"],
        "masked_plan_sha256": MASKED_PLAN_SHA256,
        "max_candidate_solves": 320,
        "max_descent_steps": 8,
        "move_arm": move_arm,
        "plan_cell_sha256": cell["cell_sha256"],
        "protocol_file_sha256": PROTOCOL_FILE_SHA256,
        "protocol_sha256": PROTOCOL_SHA256,
        "role0_target_tree": role0_tree,
        "role0_target_tree_sha256": context["role0_candidate_tree_sha256"],
        "role1_target_tree": role1_tree,
        "role1_target_tree_sha256": context["role1_common_A1_tree_sha256"],
        "schema": MASKED_SPEC_SCHEMA,
        "version": MASKED_SCHEMA_VERSION,
        "workload_sha256": context["workload_sha256"],
    }


def _load_masked_template_hashes(
    masked_cells: Sequence[Mapping[str, Any]],
) -> tuple[str, ...]:
    """Independently derive outcome-blind normalized M template identities."""

    hashes: list[str] = []
    for ordinal, cell in enumerate(masked_cells):
        expected_spec = _masked_spec_from_cell(
            cell,
            execution_source_closure_sha256="0" * 64,
            gate_identity_sha256=MASKED_GATE_IDENTITY_SHA256,
        )
        removed = expected_spec.pop("execution_source_closure_sha256", None)
        if removed != "0" * 64:
            _fail(f"masked spec-template normalization {ordinal} changed")
        hashes.append(sha256_record(expected_spec))
    return tuple(hashes)


def load_frozen_cell_catalog() -> FrozenCellCatalog:
    """Load and independently rederive the exact frozen four-design catalog."""

    _protocol_raw, protocol_envelope = _read_pinned_json(
        PROTOCOL_PATH,
        PROTOCOL_FILE_SHA256,
        context="frozen causal protocol",
    )
    envelope = _require_exact_dict(
        protocol_envelope,
        {"protocol", "protocol_sha256", "protocol_sha256_scope"},
        context="frozen causal protocol envelope",
    )
    protocol = envelope["protocol"]
    if (
        type(protocol) is not dict
        or protocol.get("schema") != PROTOCOL_SCHEMA
        or protocol.get("version") != VERSION
        or envelope["protocol_sha256"] != PROTOCOL_SHA256
        or sha256_record(protocol) != PROTOCOL_SHA256
        or envelope["protocol_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-protocol-field-v1"
    ):
        _fail("frozen causal protocol identity changed")
    designs = protocol.get("designs")
    if type(designs) is not dict or set(designs) != {
        "restricted_four_state_sham",
        "masked_main_vs_sham_optimizer_intervention",
        "legacy_main_optimizer_comparator",
    }:
        _fail("frozen causal protocol design set changed")

    restricted_cells = _verify_protocol_plan(
        designs["restricted_four_state_sham"],
        schema=("waferqeq.experiment017-primary-sham-restricted-four-state-plan"),
        count=1120,
        plan_sha256=RESTRICTED_PLAN_SHA256,
    )
    masked_cells = _verify_protocol_plan(
        designs["masked_main_vs_sham_optimizer_intervention"],
        schema=("waferqeq.experiment017-primary-sham-masked-route-intervention-plan"),
        count=1120,
        plan_sha256=MASKED_PLAN_SHA256,
    )
    comparator_cells = _verify_protocol_plan(
        designs["legacy_main_optimizer_comparator"],
        schema=("waferqeq.experiment017-primary-sham-legacy-main-comparator-plan"),
        count=560,
        plan_sha256=COMPARATOR_PLAN_SHA256,
    )

    _manifest_raw, manifest_envelope = _read_pinned_json(
        MANIFEST_PATH,
        MANIFEST_FILE_SHA256,
        context="sealed primary-sham manifest",
    )
    current_cells = _rebuild_current_sham_cells(manifest_envelope)
    manifest = manifest_envelope["manifest"]
    for design_id, frozen_cells in (
        (DESIGN_S, restricted_cells),
        (DESIGN_M, masked_cells),
        (DESIGN_L, comparator_cells),
        (DESIGN_L_NEW_SHAM, current_cells),
    ):
        for ordinal, cell in enumerate(frozen_cells):
            try:
                member = manifest["member_records"][cell["member_index"]]
                payload = member["payload_records"][cell["payload_index"]]
                resolution = payload["initial_candidate_resolutions"][
                    cell["capacity_index"]
                ]
                initial = resolution["initial_fixed_ii"]
            except (KeyError, IndexError, TypeError) as error:
                raise CausalShardValidationError(
                    f"frozen {design_id} cell {ordinal} manifest context is absent"
                ) from error
            derived_profile_sha256 = sha256_record(
                _abstract_profile_record_from_cell(cell)
            )
            if (
                member["member_id"] != cell["member_id"]
                or member["parameters"] != cell["parameters"]
                or payload["payload_words"] != cell["payload_words"]
                or resolution["capacity_factor"] != cell["capacity_factor"]
                or payload["workload_sha256"]
                != (
                    cell["workload_sha256"]
                    if design_id in {DESIGN_S, DESIGN_L_NEW_SHAM}
                    else cell[
                        "masked_context"
                        if design_id == DESIGN_M
                        else "legacy_main_context"
                    ]["workload_sha256"]
                )
                or initial["abstract_profile_sha256"] != derived_profile_sha256
            ):
                _fail(
                    f"frozen {design_id} cell {ordinal} differs from sealed "
                    "manifest workload/profile context"
                )
            if design_id != DESIGN_S:
                context = (
                    cell["masked_context"]
                    if design_id == DESIGN_M
                    else cell["legacy_main_context"]
                    if design_id == DESIGN_L
                    else cell
                )
                for source_name, context_name in (
                    ("abstract_profile_sha256", "initial_abstract_profile_sha256"),
                    ("development_scope_sha256", "development_scope_sha256"),
                    ("fixed_tree_sha256", "initial_fixed_tree_sha256"),
                    ("initial_schedule_sha256", "initial_schedule_sha256"),
                ):
                    if initial[source_name] != context[context_name]:
                        _fail(
                            f"frozen {design_id} cell {ordinal} initial "
                            f"{context_name} binding changed"
                        )
    matched_fields = (
        "arm_id",
        "arm_index",
        "capacity_factor",
        "capacity_id",
        "capacity_index",
        "confirmatory_core_member",
        "member_id",
        "member_index",
        "ordinal",
        "parameters",
        "payload_index",
        "payload_words",
        "registry_ordinal",
    )
    for ordinal, (legacy, current) in enumerate(
        zip(comparator_cells, current_cells, strict=True)
    ):
        if (
            legacy["matched_sham_enabled_ordinal"] != ordinal
            or legacy["matched_sham_enabled_plan_cell_sha256"]
            != current["plan_cell_sha256"]
            or legacy["matched_sham_enabled_selected_context_sha256"]
            != current["selected_context_sha256"]
            or legacy["matched_sham_enabled_candidate_neighborhood_sha256"]
            != current["candidate_neighborhood_sha256"]
            or any(legacy[name] != current[name] for name in matched_fields)
        ):
            _fail(f"L-new-sham counterpart binding {ordinal} changed")

    masked_templates = _load_masked_template_hashes(masked_cells)
    cells_by_design = {
        DESIGN_S: restricted_cells,
        DESIGN_M: masked_cells,
        DESIGN_L: comparator_cells,
        DESIGN_L_NEW_SHAM: current_cells,
    }
    bytes_by_design = MappingProxyType(
        {
            design_id: tuple(canonical_json_bytes(cell) for cell in cells)
            for design_id, cells in cells_by_design.items()
        }
    )
    digests_by_design = MappingProxyType(
        {
            DESIGN_S: tuple(cell["cell_sha256"] for cell in restricted_cells),
            DESIGN_M: tuple(cell["cell_sha256"] for cell in masked_cells),
            DESIGN_L: tuple(cell["cell_sha256"] for cell in comparator_cells),
            DESIGN_L_NEW_SHAM: tuple(
                cell["plan_cell_sha256"] for cell in current_cells
            ),
        }
    )
    return FrozenCellCatalog(
        _cell_bytes=bytes_by_design,
        cell_sha256s=digests_by_design,
        plan_sha256s=MappingProxyType(dict(PLAN_SHA256)),
        masked_spec_template_sha256s=masked_templates,
        masked_gate_identity_sha256=MASKED_GATE_IDENTITY_SHA256,
    )


def _require_list(value: object, *, context: str) -> list[Any]:
    if type(value) is not list:
        _fail(f"{context} must be an exact list")
    return value


def _require_string(value: object, *, context: str, nonempty: bool = True) -> str:
    if type(value) is not str or (nonempty and not value):
        _fail(f"{context} must be an exact nonempty string")
    return value


def _validate_execution_closure(value: object, *, context: str) -> dict[str, Any]:
    closure = _require_exact_dict(
        value,
        {
            "closure_sha256",
            "closure_sha256_scope",
            "file_count",
            "files",
            "runtime_environment",
        },
        context=context,
    )
    files = _require_list(closure["files"], context=f"{context}.files")
    _require_nonnegative(closure["file_count"], context=f"{context}.file_count")
    if closure["file_count"] != len(files) or not files:
        _fail(f"{context}: file denominator changed")
    previous_path: str | None = None
    seen: set[str] = set()
    disclosure: dict[str, Any] | None = None
    for index, raw_file in enumerate(files):
        item = _require_exact_dict(
            raw_file,
            {"byte_count", "path", "sha256"},
            context=f"{context}.files[{index}]",
        )
        _require_nonnegative(
            item["byte_count"], context=f"{context}.files[{index}].byte_count"
        )
        path = _require_string(item["path"], context=f"{context}.files[{index}].path")
        _require_sha256(item["sha256"], context=f"{context}.files[{index}].sha256")
        pure = PurePosixPath(path)
        if (
            pure.is_absolute()
            or "\\" in path
            or any(part in {"", ".", ".."} for part in pure.parts)
            or path in seen
            or (previous_path is not None and path <= previous_path)
        ):
            _fail(f"{context}.files: paths must be safe, unique, and sorted")
        if (
            path.startswith("diagnostics/")
            or path in KNOWN_PRIVATE_SOURCE_PATHS
            or any(path.endswith(suffix) for suffix in PRIVATE_SOURCE_SUFFIXES)
        ):
            _fail(f"{context}.files: closure contains a private source path")
        if path == DISCLOSURE_RELATIVE_PATH:
            if disclosure is not None:
                _fail(f"{context}.files: sanitized disclosure is not unique")
            disclosure = item
        seen.add(path)
        previous_path = path
    if disclosure is None or disclosure["sha256"] != DISCLOSURE_FILE_SHA256:
        _fail(f"{context}.files: sanitized disclosure is missing or changed")
    runtime = closure["runtime_environment"]
    if type(runtime) is not dict:
        _fail(f"{context}.runtime_environment must be an exact object")
    payload = {"files": files, "runtime_environment": runtime}
    if (
        closure["closure_sha256"] != sha256_record(payload)
        or closure["closure_sha256_scope"] != EXECUTION_SOURCE_CLOSURE_SHA256_SCOPE
    ):
        _fail(f"{context}: self-binding changed")
    return closure


def _validate_failure_records(
    value: object,
    *,
    stages: Mapping[str, str],
    stage_order: Sequence[str],
    context: str,
) -> list[dict[str, Any]]:
    failures = _require_list(value, context=context)
    phases: list[str] = []
    for index, raw_failure in enumerate(failures):
        failure = _require_exact_dict(
            raw_failure,
            {"exception_message", "exception_type", "phase"},
            context=f"{context}[{index}]",
        )
        message = failure["exception_message"]
        exception_type = failure["exception_type"]
        phase = failure["phase"]
        if (
            type(message) is not str
            or len(message) > 4096
            or type(exception_type) is not str
            or not exception_type
            or type(phase) is not str
            or phase not in stage_order
            or stages.get(phase) != "failed"
        ):
            _fail(f"{context}[{index}]: failure is not bound to a failed stage")
        phases.append(phase)
    if len(phases) != len(set(phases)):
        _fail(f"{context}: duplicate failure phases")
    failed = {name for name, status in stages.items() if status == "failed"}
    if failed != set(phases):
        _fail(f"{context}: failed-stage and failure-record sets differ")
    return failures


def _validate_stage_statuses(
    value: object,
    *,
    stage_order: Sequence[str],
    context: str,
) -> dict[str, str]:
    stages = _require_exact_dict(value, set(stage_order), context=context)
    if any(
        type(status) is not str or status not in STAGE_STATUS_VALUES
        for status in stages.values()
    ):
        _fail(f"{context}: unsupported stage status")
    return stages


def _validate_tree_record(value: object, *, context: str) -> dict[str, Any]:
    tree = _require_exact_dict(
        value,
        {"edges", "root_pe", "terminal_pes", "value_id"},
        context=context,
    )
    value_id = _require_nonnegative(tree["value_id"], context=f"{context}.value_id")
    root = _require_nonnegative(tree["root_pe"], context=f"{context}.root_pe")
    terminals = _require_list(tree["terminal_pes"], context=f"{context}.terminal_pes")
    if not terminals or any(type(pe) is not int or pe < 0 for pe in terminals):
        _fail(f"{context}.terminal_pes changed shape")
    if terminals != sorted(set(terminals)) or root not in terminals:
        _fail(f"{context}.terminal_pes must be sorted, unique, and include root")
    edges = _require_list(tree["edges"], context=f"{context}.edges")
    parsed: list[tuple[int, int]] = []
    parents: dict[int, int] = {}
    nodes = {root}
    for index, edge in enumerate(edges):
        if (
            type(edge) is not list
            or len(edge) != 2
            or any(type(pe) is not int or pe < 0 for pe in edge)
        ):
            _fail(f"{context}.edges[{index}] changed shape")
        sender, receiver = edge
        if sender == receiver or receiver == root or receiver in parents:
            _fail(f"{context}.edges do not form an arborescence")
        parents[receiver] = sender
        nodes.update((sender, receiver))
        parsed.append((sender, receiver))
    if parsed != sorted(set(parsed)) or not set(terminals).issubset(nodes):
        _fail(f"{context}: edges are noncanonical or omit a terminal")
    for node in nodes - {root}:
        cursor = node
        visited: set[int] = set()
        while cursor != root:
            if cursor in visited or cursor not in parents:
                _fail(f"{context}: tree is cyclic or disconnected")
            visited.add(cursor)
            cursor = parents[cursor]
    if value_id < 0:
        _fail(f"{context}.value_id changed")
    return tree


def _validate_workload_record(value: object, *, context: str) -> dict[str, Any]:
    workload = _require_exact_dict(
        value,
        {"demands", "kind", "label", "mesh", "provenance", "schema", "version"},
        context=context,
    )
    mesh = _require_exact_dict(
        workload["mesh"], {"height", "width"}, context=f"{context}.mesh"
    )
    width = _require_positive(mesh["width"], context=f"{context}.mesh.width")
    height = _require_positive(mesh["height"], context=f"{context}.mesh.height")
    if (
        workload["schema"] != "waferqeq.wse-multicast-workload"
        or workload["version"] != 1
        or workload["kind"] != "workload"
    ):
        _fail(f"{context}: workload identity changed")
    _require_string(workload["label"], context=f"{context}.label")
    if type(workload["provenance"]) is not dict:
        _fail(f"{context}.provenance must be an object")
    demands = _require_list(workload["demands"], context=f"{context}.demands")
    if not demands:
        _fail(f"{context}.demands is empty")
    pe_count = width * height
    for index, raw_demand in enumerate(demands):
        demand = _require_exact_dict(
            raw_demand,
            {"payload_words", "source_pe", "terminal_pes", "value_id"},
            context=f"{context}.demands[{index}]",
        )
        terminals = _require_list(
            demand["terminal_pes"], context=f"{context}.demands[{index}].terminal_pes"
        )
        if (
            demand["value_id"] != index
            or type(demand["source_pe"]) is not int
            or not 0 <= demand["source_pe"] < pe_count
            or type(demand["payload_words"]) is not int
            or demand["payload_words"] <= 0
            or not terminals
            or any(type(pe) is not int or not 0 <= pe < pe_count for pe in terminals)
            or terminals != sorted(set(terminals))
            or demand["source_pe"] not in terminals
        ):
            _fail(f"{context}.demands[{index}] changed shape")
    return workload


def _validate_schedule_record(
    value: object,
    *,
    expected_sha256: object,
    expected_profile: Mapping[str, Any],
    context: str,
) -> dict[str, Any]:
    schedule = _require_exact_dict(
        value,
        {
            "abstract_profile_sha256",
            "algorithm",
            "batches",
            "kind",
            "provenance",
            "schema",
            "trees",
            "version",
            "workload",
            "workload_sha256",
        },
        context=context,
    )
    if (
        schedule["schema"] != "waferqeq.wse-multicast-schedule"
        or schedule["version"] != 1
        or schedule["kind"] != "schedule"
    ):
        _fail(f"{context}: schedule identity changed")
    _require_string(schedule["algorithm"], context=f"{context}.algorithm")
    _require_sha256(
        schedule["abstract_profile_sha256"],
        context=f"{context}.abstract_profile_sha256",
    )
    if type(schedule["provenance"]) is not dict:
        _fail(f"{context}.provenance must be an object")
    workload = _validate_workload_record(
        schedule["workload"], context=f"{context}.workload"
    )
    if schedule["workload_sha256"] != sha256_record(workload):
        _fail(f"{context}.workload_sha256 changed")
    trees = _require_list(schedule["trees"], context=f"{context}.trees")
    if len(trees) != len(workload["demands"]):
        _fail(f"{context}.trees denominator changed")
    for index, raw_tree in enumerate(trees):
        tree = _validate_tree_record(raw_tree, context=f"{context}.trees[{index}]")
        demand = workload["demands"][index]
        if (
            tree["value_id"] != index
            or tree["root_pe"] != demand["source_pe"]
            or tree["terminal_pes"] != demand["terminal_pes"]
        ):
            _fail(f"{context}.trees[{index}] differs from its demand")
    batches = _require_list(schedule["batches"], context=f"{context}.batches")
    batch_keys: list[tuple[object, ...]] = []
    edge_values: Counter[tuple[int, int, int]] = Counter()
    for index, raw_batch in enumerate(batches):
        batch = _require_exact_dict(
            raw_batch,
            {
                "epoch",
                "receiver_pe",
                "receive_resource",
                "sender_pe",
                "send_resource",
                "slot",
                "value_ids",
            },
            context=f"{context}.batches[{index}]",
        )
        values = _require_list(
            batch["value_ids"], context=f"{context}.batches[{index}].value_ids"
        )
        for name in ("epoch", "slot", "sender_pe", "receiver_pe"):
            _require_nonnegative(
                batch[name], context=f"{context}.batches[{index}].{name}"
            )
        if (
            batch["sender_pe"] == batch["receiver_pe"]
            or not values
            or any(
                type(item) is not int or not 0 <= item < len(trees) for item in values
            )
            or values != sorted(set(values))
        ):
            _fail(f"{context}.batches[{index}] changed shape")
        send_resource = _require_string(
            batch["send_resource"], context=f"{context}.batches[{index}].send_resource"
        )
        receive_resource = _require_string(
            batch["receive_resource"],
            context=f"{context}.batches[{index}].receive_resource",
        )
        key = (
            batch["epoch"],
            batch["slot"],
            batch["sender_pe"],
            batch["receiver_pe"],
            tuple(values),
            send_resource,
            receive_resource,
        )
        batch_keys.append(key)
        for value_id in values:
            edge_values[(value_id, batch["sender_pe"], batch["receiver_pe"])] += 1
    if batch_keys != sorted(set(batch_keys)):
        _fail(f"{context}.batches are not canonical and unique")
    expected_edges = Counter(
        (tree["value_id"], edge[0], edge[1]) for tree in trees for edge in tree["edges"]
    )
    if edge_values != expected_edges:
        _fail(f"{context}.batches do not launch each tree edge exactly once")
    profile = _require_exact_dict(
        expected_profile,
        {
            "kind",
            "max_batch_words",
            "max_incoming_batches_per_pe_slot",
            "max_outgoing_batches_per_pe_slot",
            "max_resident_words_per_pe",
            "profile_id",
            "resource_capacities",
            "schema",
            "slots_per_epoch",
            "version",
        },
        context=f"{context}.frozen_profile",
    )
    if (
        profile["schema"] != "waferqeq.abstract-link-slot-profile"
        or profile["version"] != 1
        or profile["kind"] != "abstract-profile"
        or schedule["abstract_profile_sha256"] != sha256_record(profile)
    ):
        _fail(f"{context}: schedule differs from exact frozen abstract profile")
    _validate_schedule_semantics_and_resources(
        schedule, profile=profile, context=context
    )
    if expected_sha256 != sha256_record(schedule):
        _fail(f"{context}: schedule digest changed")
    return schedule


def _objective_from_schedule(schedule: Mapping[str, Any]) -> dict[str, Any]:
    trees = schedule["trees"]
    batches = schedule["batches"]
    demands = schedule["workload"]["demands"]
    state_bytes = canonical_json_bytes(
        {
            "schema": "waferqeq.a2-semantic-schedule-state",
            "version": 1,
            "trees": trees,
            "batches": batches,
        }
    )
    links = Counter((batch["sender_pe"], batch["receiver_pe"]) for batch in batches)
    transit = 0
    for demand, tree in zip(demands, trees, strict=True):
        nodes = {tree["root_pe"]}
        for sender, receiver in tree["edges"]:
            nodes.update((sender, receiver))
        transit += demand["payload_words"] * len(nodes - set(demand["terminal_pes"]))
    return {
        "schema": "waferqeq.a2-objective",
        "version": 1,
        "occupied_epochs": max((batch["epoch"] for batch in batches), default=-1) + 1,
        "launched_batches": len(batches),
        "maximum_directed_link_batches": max(links.values(), default=0),
        "payload_word_hops": sum(
            demands[value_id]["payload_words"]
            for batch in batches
            for value_id in batch["value_ids"]
        ),
        "transit_resident_words": transit,
        "canonical_state_hex": state_bytes.hex(),
        "canonical_state_sha256": sha256_bytes(state_bytes),
    }


def _validate_objective_record(
    value: object,
    *,
    schedule: Mapping[str, Any] | None,
    expected_sha256: object,
    context: str,
) -> dict[str, Any]:
    objective = _require_exact_dict(
        value,
        {
            "canonical_state_hex",
            "canonical_state_sha256",
            "launched_batches",
            "maximum_directed_link_batches",
            "occupied_epochs",
            "payload_word_hops",
            "schema",
            "transit_resident_words",
            "version",
        },
        context=context,
    )
    if objective["schema"] != "waferqeq.a2-objective" or objective["version"] != 1:
        _fail(f"{context}: objective identity changed")
    for name in SCIENTIFIC_FIELDS:
        _require_nonnegative(objective[name], context=f"{context}.{name}")
    encoded = objective["canonical_state_hex"]
    if type(encoded) is not str or not encoded or len(encoded) % 2:
        _fail(f"{context}.canonical_state_hex changed")
    try:
        state_bytes = bytes.fromhex(encoded)
    except ValueError as error:
        raise CausalShardValidationError(
            f"{context}.canonical_state_hex changed"
        ) from error
    if state_bytes.hex() != encoded or objective[
        "canonical_state_sha256"
    ] != sha256_bytes(state_bytes):
        _fail(f"{context}: canonical state binding changed")
    if schedule is not None and objective != _objective_from_schedule(schedule):
        _fail(f"{context}: objective differs from independent schedule evaluation")
    if expected_sha256 != sha256_record(objective):
        _fail(f"{context}: objective digest changed")
    return objective


_FIXED_RESULT_KEYS = {
    "capped_reason",
    "claim_boundary",
    "expanded_layer_state_count",
    "explored_layer_state_count",
    "frontier_state_counts",
    "full_fixed_tree_a2_objective_oracle",
    "generated_epoch_action_combination_count",
    "inputs",
    "objective",
    "optimal_batch_count",
    "optimal_epoch_count",
    "optimal_maximum_directed_link_batches",
    "proof_method",
    "schedule_sha256",
    "scope",
    "status",
    "witness_selection",
}
_FIXED_CLAIM_BOUNDARY = {
    "abstract_profile_only": True,
    "capped_means_infeasible": False,
    "csl_or_physical_wse_claimed": False,
    "fixed_workload_and_trees": True,
    "full_fixed_tree_a2_objective_oracle": True,
    "milp_canonical_witness_identity_claimed": False,
    "payload_word_hops_fixed_tree_invariant": True,
    "transit_resident_words_fixed_tree_invariant": True,
    "variable_tree_optimality_claimed": False,
}


def _fixed_tree_sha256(workload: Mapping[str, Any], trees: object) -> str:
    return sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "trees": trees,
            "version": 1,
            "workload_sha256": sha256_record(workload),
        }
    )


def _validate_fixed_tree_result(
    value: object,
    *,
    expected_sha256: object,
    cell: Mapping[str, Any] | None,
    schedule: Mapping[str, Any] | None,
    context: str,
) -> dict[str, Any]:
    result = _require_exact_dict(value, _FIXED_RESULT_KEYS, context=context)
    inputs = _require_exact_dict(
        result["inputs"],
        {"abstract_profile_sha256", "trees_sha256", "workload_sha256"},
        context=f"{context}.inputs",
    )
    for name in inputs:
        _require_sha256(inputs[name], context=f"{context}.inputs.{name}")
    status = result["status"]
    if status not in {"optimal", "capped", "infeasible"}:
        _fail(f"{context}.status changed")
    for name in (
        "explored_layer_state_count",
        "expanded_layer_state_count",
        "generated_epoch_action_combination_count",
    ):
        _require_nonnegative(result[name], context=f"{context}.{name}")
    frontier = _require_list(
        result["frontier_state_counts"], context=f"{context}.frontier_state_counts"
    )
    if any(type(item) is not int or item < 0 for item in frontier):
        _fail(f"{context}.frontier_state_counts changed")
    if (
        result["scope"]
        != "complete-fixed-tree-event-state-enumeration-under-abstract-profile-v1"
        or result["objective"]
        != "min-epochs-then-total-batches-then-maximum-directed-link-batches-then-exact-semantic-state-bytes-v1"
        or result["full_fixed_tree_a2_objective_oracle"] is not True
        or result["proof_method"]
        != "complete-layered-fixed-tree-event-and-directed-link-vector-dynamic-programming-v2"
        or result["witness_selection"]
        != "minimum-total-batches-then-minimum-maximum-directed-link-batches-then-exact-a2-semantic-state-bytes-v2"
        or not _exact_typed_record(result["claim_boundary"], _FIXED_CLAIM_BOUNDARY)
    ):
        _fail(f"{context}: proof scope or claim boundary changed")
    optimal_fields = (
        "optimal_epoch_count",
        "optimal_batch_count",
        "optimal_maximum_directed_link_batches",
    )
    if status == "optimal":
        for name in optimal_fields:
            _require_nonnegative(result[name], context=f"{context}.{name}")
        if result["capped_reason"] is not None or schedule is None:
            _fail(f"{context}: optimal result is incomplete")
        if (
            result["schedule_sha256"] != sha256_record(schedule)
            or inputs["workload_sha256"] != schedule["workload_sha256"]
            or inputs["abstract_profile_sha256"] != schedule["abstract_profile_sha256"]
            or inputs["trees_sha256"]
            != _fixed_tree_sha256(schedule["workload"], schedule["trees"])
            or result["optimal_epoch_count"]
            != _objective_from_schedule(schedule)["occupied_epochs"]
            or result["optimal_batch_count"] != len(schedule["batches"])
            or result["optimal_maximum_directed_link_batches"]
            != _objective_from_schedule(schedule)["maximum_directed_link_batches"]
        ):
            _fail(f"{context}: optimal result differs from retained schedule")
    else:
        if (
            any(result[name] is not None for name in optimal_fields)
            or result["schedule_sha256"] is not None
        ):
            _fail(f"{context}: nonoptimal result retained an optimality claim")
        if status == "capped":
            _require_string(result["capped_reason"], context=f"{context}.capped_reason")
        elif result["capped_reason"] is not None:
            _fail(f"{context}: uncapped result retained a capped reason")
    if cell is not None:
        if (
            inputs["workload_sha256"] != cell["workload_sha256"]
            or inputs["trees_sha256"] != cell["sham_fixed_tree_sha256"]
        ):
            _fail(f"{context}: result inputs differ from frozen S cell")
    if expected_sha256 != sha256_record(result):
        _fail(f"{context}: result digest changed")
    return result


def _validate_restricted_outcome(
    outcome: object,
    *,
    cell: Mapping[str, Any],
) -> None:
    frozen_profile = _abstract_profile_record_from_cell(cell)
    frozen_profile_sha256 = sha256_record(frozen_profile)
    value = _require_exact_dict(
        outcome,
        {
            "all_stages_passed",
            "cap_status",
            "failures",
            "fixed_tree_result",
            "fixed_tree_result_sha256",
            "objective",
            "objective_sha256",
            "schedule",
            "schedule_sha256",
            "stage_statuses",
            "status",
        },
        context="restricted outcome",
    )
    stages = _validate_stage_statuses(
        value["stage_statuses"], stage_order=S_STAGE_ORDER, context="restricted stages"
    )
    failures = _validate_failure_records(
        value["failures"],
        stages=stages,
        stage_order=S_STAGE_ORDER,
        context="restricted failures",
    )
    if stages[S_STAGE_ORDER[0]] != "passed" or stages[S_STAGE_ORDER[1]] != "passed":
        _fail("restricted outcome retained a campaign-fatal reconstruction state")
    result = value["fixed_tree_result"]
    schedule = value["schedule"]
    objective = value["objective"]
    if result is None:
        expected_stages = {
            S_STAGE_ORDER[0]: "passed",
            S_STAGE_ORDER[1]: "passed",
            S_STAGE_ORDER[2]: "failed",
            S_STAGE_ORDER[3]: "not-attempted",
            S_STAGE_ORDER[4]: "not-attempted",
        }
        if (
            stages != expected_stages
            or len(failures) != 1
            or value["fixed_tree_result_sha256"] is not None
            or value["cap_status"] is not None
            or schedule is not None
            or value["schedule_sha256"] is not None
            or objective is not None
            or value["objective_sha256"] is not None
            or value["status"] != "failed"
        ):
            _fail("restricted producer-failure state changed")
        derived_all = False
    else:
        result_record = _validate_fixed_tree_result(
            result,
            expected_sha256=value["fixed_tree_result_sha256"],
            cell=cell,
            schedule=schedule if type(schedule) is dict else None,
            context="restricted fixed-tree result",
        )
        if result_record["inputs"]["abstract_profile_sha256"] != frozen_profile_sha256:
            _fail("restricted fixed-tree result differs from frozen profile")
        cap = _require_exact_dict(
            value["cap_status"],
            {"capped", "capped_reason", "solver_status"},
            context="restricted cap status",
        )
        if (
            type(cap["capped"]) is not bool
            or cap["solver_status"] != result_record["status"]
            or cap["capped"] is not (result_record["status"] == "capped")
            or cap["capped_reason"] != result_record["capped_reason"]
            or stages[S_STAGE_ORDER[2]] != "passed"
        ):
            _fail("restricted cap status differs from fixed-tree result")
        if result_record["status"] != "optimal":
            expected_stages = {
                S_STAGE_ORDER[0]: "passed",
                S_STAGE_ORDER[1]: "passed",
                S_STAGE_ORDER[2]: "passed",
                S_STAGE_ORDER[3]: "failed",
                S_STAGE_ORDER[4]: "not-attempted",
            }
            expected_status = (
                "censored" if result_record["status"] == "capped" else "inconclusive"
            )
            if (
                stages != expected_stages
                or len(failures) != 1
                or schedule is not None
                or value["schedule_sha256"] is not None
                or objective is not None
                or value["objective_sha256"] is not None
                or value["status"] != expected_status
            ):
                _fail("restricted nonoptimal terminal state changed")
            derived_all = False
        else:
            schedule_record = _validate_schedule_record(
                schedule,
                expected_sha256=value["schedule_sha256"],
                expected_profile=frozen_profile,
                context="restricted schedule",
            )
            objective_record_value = _validate_objective_record(
                objective,
                schedule=schedule_record,
                expected_sha256=value["objective_sha256"],
                context="restricted objective",
            )
            prediction = cell["structural_sham_prediction"]
            predicted = {name: prediction[name] for name in SCIENTIFIC_FIELDS}
            observed = {
                name: objective_record_value[name] for name in SCIENTIFIC_FIELDS
            }
            prediction_passed = (
                observed == predicted
                and prediction["occupied_epochs_prediction_status"]
                == "closed-form-fixed-route-prediction-R"
            )
            expected_last = "passed" if prediction_passed else "failed"
            expected_stages = {name: "passed" for name in S_STAGE_ORDER}
            expected_stages[S_STAGE_ORDER[4]] = expected_last
            if stages != expected_stages:
                _fail("restricted structural prediction stage changed")
            if (prediction_passed and failures) or (
                not prediction_passed and len(failures) != 1
            ):
                _fail("restricted structural prediction failures changed")
            derived_all = prediction_passed
            if value["status"] != ("completed" if derived_all else "failed"):
                _fail("restricted completion status changed")
    if (
        type(value["all_stages_passed"]) is not bool
        or value["all_stages_passed"] is not derived_all
    ):
        _fail("restricted all_stages_passed is not independently derived")


def _operation_set_sha256(policy_id: str, operation_ids: Sequence[str]) -> str:
    return sha256_record(
        {
            "operation_ids": list(operation_ids),
            "policy_id": policy_id,
            "schema": "waferqeq.wse-device-operation-set",
            "version": 2,
        }
    )


def _synthetic_device_binding_sha256s(
    mesh: Mapping[str, Any],
) -> tuple[str, str]:
    """Rebuild deterministic synthetic fixture profile/image digests."""

    routes = [
        {
            "capacity": 2,
            "color_id": 0,
            "direction": "east",
            "receiver_input_queue": 20,
            "sender_output_queue": 10,
        },
        {
            "capacity": 2,
            "color_id": 3,
            "direction": "north",
            "receiver_input_queue": 23,
            "sender_output_queue": 13,
        },
        {
            "capacity": 2,
            "color_id": 2,
            "direction": "south",
            "receiver_input_queue": 22,
            "sender_output_queue": 12,
        },
        {
            "capacity": 2,
            "color_id": 1,
            "direction": "west",
            "receiver_input_queue": 21,
            "sender_output_queue": 11,
        },
    ]
    queues = [
        {
            "capacity": 2,
            "color_id": color,
            "direction": direction,
            "owner": "fixture-backend",
            "queue_id": queue_id,
            "role": role,
        }
        for queue_id, role, direction, color in (
            (10, "send", "east", 0),
            (11, "send", "west", 1),
            (12, "send", "south", 2),
            (13, "send", "north", 3),
            (20, "receive", "west", 0),
            (21, "receive", "east", 1),
            (22, "receive", "north", 2),
            (23, "receive", "south", 3),
        )
    ]
    tasks = [
        {
            "capacity": 2,
            "owner": "fixture-backend",
            "role": role,
            "task_id": task_id,
        }
        for task_id, role in ((30, "send"), (31, "receive"), (32, "stage"))
    ]
    dsrs = [
        {
            "allow_same_operation_alias": True,
            "capacity": 2,
            "dsr_id": 50,
            "owner": "fixture-backend",
            "roles": ["send_destination", "send_source"],
        },
        {
            "allow_same_operation_alias": True,
            "capacity": 2,
            "dsr_id": 51,
            "owner": "fixture-backend",
            "roles": ["receive_destination", "receive_source"],
        },
    ]
    microthreads = [
        {
            "capacity": 2,
            "owner": "fixture-backend",
            "permitted_operation": "send",
            "ut_id": 60,
        }
    ]
    profile = {
        "address_spaces": [
            {
                "alias_class": "local-sram",
                "capacity_bytes": 10_000,
                "name": "local",
            }
        ],
        "architecture_id": "synthetic-mesh",
        "dsrs": dsrs,
        "fabric_scalar_type": "f32",
        "kind": "device-profile",
        "max_descriptor_bytes_per_pe": 512,
        "max_descriptors_per_pe": 128,
        "max_dynamic_dsd_words": 64,
        "max_pack_buffer_bytes": 512,
        "max_payload_words": 64,
        "max_pending_receives": 2,
        "max_receive_buffer_bytes": 512,
        "max_terminal_slot_bytes": 512,
        "max_transit_buffer_bytes": 512,
        "memory_safety_margin_percent": 30,
        "mesh": dict(mesh),
        "microthreads": microthreads,
        "minimum_alignment_bytes": 4,
        "owner": "fixture-backend",
        "permitted_entrypoints": ["fixture-entrypoint"],
        "permitted_state_machines": ["strict-epoch-barrier"],
        "permitted_storage_kinds": [
            "descriptor",
            "pack_buffer",
            "receive_buffer",
            "resident_value",
            "status",
            "terminal_slot",
            "transit_slot",
        ],
        "profile_id": "device-lowering-synthetic-profile",
        "queues": queues,
        "reserved_task_ids": [40],
        "route_bindings": routes,
        "scalar_types": [
            {"name": "f32", "size_bytes": 4},
            {"name": "u8", "size_bytes": 1},
        ],
        "schema": "waferqeq.wse-device-program-profile",
        "sdk_identity": "no-sdk-synthetic-test",
        "tasks": tasks,
        "total_local_memory_bytes": 10_000,
        "version": 2,
    }
    profile_sha256 = sha256_record(profile)
    pe_count = mesh["width"] * mesh["height"]
    image = {
        "actual_dsrs": dsrs,
        "actual_microthreads": microthreads,
        "actual_queues": queues,
        "actual_route_bindings": routes,
        "actual_tasks": tasks,
        "architecture_id": "synthetic-mesh",
        "artifact_digests": [
            {
                "name": "synthetic-structure-ledger",
                "sha256": sha256_bytes(b"ledger"),
            }
        ],
        "compile_receipt_sha256": None,
        "compiler_version": "synthetic-test-no-compiler",
        "complete_tree_sha256": sha256_bytes(b"synthetic-tree"),
        "entrypoint_template": "fixture-entrypoint",
        "exports": ["fixture_entry"],
        "import_digests": [],
        "kind": "compiled-image-contract",
        "memory_receipts": [
            {
                "code_bytes": 1_000,
                "descriptor_bytes": 500,
                "pe": pe,
                "remaining_bytes": 4_000,
                "stack_bytes": 500,
                "static_data_bytes": 4_000,
                "total_bytes": 10_000,
            }
            for pe in range(pe_count)
        ],
        "normalized_command": ["cslc", "synthetic-fixture.csl"],
        "normalized_options": [],
        "parameters": [
            {
                "name": "mesh_height",
                "value": str(mesh["height"]),
                "value_type": "u16",
            },
            {
                "name": "mesh_width",
                "value": str(mesh["width"]),
                "value_type": "u16",
            },
        ],
        "profile_sha256": profile_sha256,
        "receipt_kind": "synthetic-test-fixture",
        "schema": "waferqeq.wse-compiled-image-contract",
        "sdk_identity": "no-sdk-synthetic-test",
        "source_digests": [
            {
                "name": "synthetic-fixture.csl",
                "sha256": sha256_bytes(b"source"),
            }
        ],
        "state_machine_template": "strict-epoch-barrier",
        "version": 2,
    }
    return profile_sha256, sha256_record(image)


def _expected_device_allocations(
    logical_schedule: Mapping[str, Any],
    *,
    slots_per_epoch: int,
) -> list[dict[str, Any]]:
    """Rebuild the fixture lowerer's exact aligned local-storage ledger."""

    workload = logical_schedule["workload"]
    demands = workload["demands"]
    pe_count = workload["mesh"]["width"] * workload["mesh"]["height"]
    last_step = max(
        (
            batch["epoch"] * slots_per_epoch + batch["slot"]
            for batch in logical_schedule["batches"]
        ),
        default=0,
    )
    offsets = [0] * pe_count
    allocations: list[dict[str, Any]] = []

    def allocate(
        *,
        storage_id: str,
        pe: int,
        kind: str,
        scalar_type: str,
        element_count: int,
        value_id: int | None = None,
        descriptor_count: int | None = None,
    ) -> None:
        scalar_bytes = 4 if scalar_type == "f32" else 1
        size_bytes = element_count * scalar_bytes
        byte_offset = ((offsets[pe] + 3) // 4) * 4
        offsets[pe] = byte_offset + size_bytes
        allocations.append(
            {
                "address_space": "local",
                "alignment_bytes": 4,
                "byte_offset": byte_offset,
                "compiler_symbol": "wq_" + storage_id.replace("-", "_"),
                "descriptor_count": descriptor_count,
                "descriptor_offset": None,
                "element_count": element_count,
                "kind": kind,
                "lifetime_end_step": last_step,
                "lifetime_start_step": 0,
                "pe": pe,
                "scalar_type": scalar_type,
                "size_bytes": size_bytes,
                "storage_id": storage_id,
                "value_id": value_id,
            }
        )

    for demand, tree in zip(demands, logical_schedule["trees"], strict=True):
        nodes = {tree["root_pe"]}
        for sender, receiver in tree["edges"]:
            nodes.update((sender, receiver))
        for pe in sorted(nodes):
            kind = (
                "resident_value"
                if pe == demand["source_pe"]
                else "terminal_slot"
                if pe in demand["terminal_pes"]
                else "transit_slot"
            )
            allocate(
                storage_id=f"value-v{demand['value_id']:08d}-pe{pe:08d}",
                pe=pe,
                kind=kind,
                scalar_type="f32",
                element_count=demand["payload_words"],
                value_id=demand["value_id"],
            )
    for index, batch in enumerate(logical_schedule["batches"]):
        payload_words = sum(
            demands[value_id]["payload_words"] for value_id in batch["value_ids"]
        )
        allocate(
            storage_id=f"pack-op{index:08d}",
            pe=batch["sender_pe"],
            kind="pack_buffer",
            scalar_type="f32",
            element_count=payload_words,
        )
        allocate(
            storage_id=f"receive-op{index:08d}",
            pe=batch["receiver_pe"],
            kind="receive_buffer",
            scalar_type="f32",
            element_count=payload_words,
        )
        allocate(
            storage_id=f"descriptor-op{index:08d}",
            pe=batch["sender_pe"],
            kind="descriptor",
            scalar_type="u8",
            element_count=32,
            descriptor_count=1,
        )
    return sorted(
        allocations,
        key=lambda item: (item["pe"], item["byte_offset"], item["storage_id"]),
    )


def _validate_device_structural_lowering(
    value: object,
    *,
    logical_schedule: Mapping[str, Any],
    expected_provenance: Mapping[str, str],
    context: str,
) -> dict[str, Any]:
    record = _require_exact_dict(
        value,
        {
            "device_schedule",
            "device_schedule_sha256",
            "support_nonclaims",
            "support_scope",
            "verification_report",
        },
        context=context,
    )
    device = _require_exact_dict(
        record["device_schedule"],
        {
            "active_operation_ids",
            "active_set_policy_id",
            "active_set_sha256",
            "backend_algorithm",
            "descriptor_layout_version",
            "device_profile_sha256",
            "envelope_operation_ids",
            "envelope_policy_id",
            "envelope_sha256",
            "image_contract_sha256",
            "kind",
            "logical_schedule_sha256",
            "operations",
            "provenance_digests",
            "schema",
            "storage_allocations",
            "terminal_slots",
            "version",
            "workload_sha256",
        },
        context=f"{context}.device_schedule",
    )
    for name in (
        "device_profile_sha256",
        "image_contract_sha256",
        "logical_schedule_sha256",
        "workload_sha256",
        "envelope_sha256",
        "active_set_sha256",
    ):
        _require_sha256(device[name], context=f"{context}.device_schedule.{name}")
    operations = _require_list(
        device["operations"], context=f"{context}.device_schedule.operations"
    )
    allocations = _require_list(
        device["storage_allocations"],
        context=f"{context}.device_schedule.storage_allocations",
    )
    terminal_slots = _require_list(
        device["terminal_slots"],
        context=f"{context}.device_schedule.terminal_slots",
    )
    logical_digest = sha256_record(logical_schedule)
    expected_device_profile, expected_image_contract = (
        _synthetic_device_binding_sha256s(logical_schedule["workload"]["mesh"])
    )
    if (
        device["kind"] != "device-schedule"
        or device["schema"] != "waferqeq.wse-device-schedule"
        or device["version"] != 2
        or device["backend_algorithm"] != "structural-uniform-route-fixture-v1"
        or device["descriptor_layout_version"] != "opaque-32-byte-fixture-v0"
        or device["envelope_policy_id"] != "exact-operation-ledger-v1"
        or device["active_set_policy_id"] != "all-active-v1"
        or device["device_profile_sha256"] != expected_device_profile
        or device["image_contract_sha256"] != expected_image_contract
        or device["logical_schedule_sha256"] != logical_digest
        or device["workload_sha256"] != logical_schedule["workload_sha256"]
        or record["device_schedule_sha256"] != sha256_record(device)
        or record["support_scope"] != DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
        or record["support_nonclaims"] != DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS
    ):
        _fail(f"{context}: synthetic lowering identity or digest changed")

    raw_provenance = _require_list(
        device["provenance_digests"],
        context=f"{context}.device_schedule.provenance_digests",
    )
    provenance: dict[str, str] = {}
    provenance_names: list[str] = []
    for index, raw_digest in enumerate(raw_provenance):
        digest = _require_exact_dict(
            raw_digest,
            {"name", "sha256"},
            context=f"{context}.device_schedule.provenance_digests[{index}]",
        )
        name = _require_string(
            digest["name"],
            context=f"{context}.device_schedule.provenance_digests[{index}].name",
        )
        _require_sha256(
            digest["sha256"],
            context=f"{context}.device_schedule.provenance_digests[{index}].sha256",
        )
        if name in provenance:
            _fail(f"{context}: duplicate device provenance name")
        provenance[name] = digest["sha256"]
        provenance_names.append(name)
    if provenance_names != sorted(provenance_names) or provenance != dict(
        expected_provenance
    ):
        _fail(f"{context}: device provenance differs from causal bindings")

    operation_ids = [f"op-{index:08d}" for index in range(len(operations))]
    envelope_ids = _require_list(
        device["envelope_operation_ids"],
        context=f"{context}.device_schedule.envelope_operation_ids",
    )
    active_ids = _require_list(
        device["active_operation_ids"],
        context=f"{context}.device_schedule.active_operation_ids",
    )
    if (
        envelope_ids != operation_ids
        or active_ids != operation_ids
        or device["envelope_sha256"]
        != _operation_set_sha256(device["envelope_policy_id"], operation_ids)
        or device["active_set_sha256"]
        != _operation_set_sha256(device["active_set_policy_id"], operation_ids)
        or len(operations) != len(logical_schedule["batches"])
    ):
        _fail(f"{context}: device operation set differs from logical batches")

    workload = logical_schedule["workload"]
    demands = workload["demands"]
    trees = logical_schedule["trees"]
    width = workload["mesh"]["width"]
    route_resources = {
        "east": (0, 10, 20),
        "west": (1, 11, 21),
        "south": (2, 12, 22),
        "north": (3, 13, 23),
    }

    def direction(sender: int, receiver: int) -> str:
        sender_x, sender_y = sender % width, sender // width
        receiver_x, receiver_y = receiver % width, receiver // width
        delta = (receiver_x - sender_x, receiver_y - sender_y)
        exact = {(1, 0): "east", (-1, 0): "west", (0, 1): "south", (0, -1): "north"}
        if delta not in exact:
            _fail(f"{context}: device operation uses a non-neighbor link")
        return exact[delta]

    pending: Counter[tuple[int, int, int]] = Counter()
    allocation_references: set[str] = set()
    for index, (raw_operation, batch) in enumerate(
        zip(operations, logical_schedule["batches"], strict=True)
    ):
        operation = _require_exact_dict(
            raw_operation,
            {
                "abstract_batch_index",
                "color_id",
                "completion_dependencies",
                "descriptor_storage_id",
                "direction",
                "epoch",
                "installed_receive_words",
                "installed_send_words",
                "installed_unpack_words",
                "operation_id",
                "pack_lanes",
                "payload_words",
                "pending_receive_token",
                "receive_buffer_storage_id",
                "receive_dest_dsr_id",
                "receive_source_dsr_id",
                "receive_task_id",
                "receiver_input_queue",
                "receiver_pe",
                "send_buffer_storage_id",
                "send_dest_dsr_id",
                "send_source_dsr_id",
                "send_task_id",
                "send_ut_id",
                "sender_output_queue",
                "sender_pe",
                "slot",
                "stage_task_id",
            },
            context=f"{context}.device_schedule.operations[{index}]",
        )
        expected_direction = direction(batch["sender_pe"], batch["receiver_pe"])
        color, sender_queue, receiver_queue = route_resources[expected_direction]
        payload_words = sum(
            demands[value_id]["payload_words"] for value_id in batch["value_ids"]
        )
        expected_operation_id = operation_ids[index]
        pending_token = f"receive-{expected_operation_id}"
        if (
            operation["operation_id"] != expected_operation_id
            or operation["abstract_batch_index"] != index
            or operation["epoch"] != batch["epoch"]
            or operation["slot"] != batch["slot"]
            or operation["sender_pe"] != batch["sender_pe"]
            or operation["receiver_pe"] != batch["receiver_pe"]
            or operation["direction"] != expected_direction
            or operation["payload_words"] != payload_words
            or any(
                operation[name] != payload_words
                for name in (
                    "installed_send_words",
                    "installed_receive_words",
                    "installed_unpack_words",
                )
            )
            or (
                operation["color_id"],
                operation["sender_output_queue"],
                operation["receiver_input_queue"],
            )
            != (color, sender_queue, receiver_queue)
            or operation["send_task_id"] != 30
            or operation["receive_task_id"] != 31
            or operation["stage_task_id"] != 32
            or operation["send_dest_dsr_id"] != 50
            or operation["send_source_dsr_id"] != 50
            or operation["receive_dest_dsr_id"] != 51
            or operation["receive_source_dsr_id"] != 51
            or operation["send_ut_id"] != 60
            or operation["send_buffer_storage_id"] != f"pack-op{index:08d}"
            or operation["receive_buffer_storage_id"] != f"receive-op{index:08d}"
            or operation["descriptor_storage_id"] != f"descriptor-op{index:08d}"
            or operation["pending_receive_token"] != pending_token
            or operation["completion_dependencies"]
            != sorted((f"receive:{pending_token}", f"send:{expected_operation_id}"))
        ):
            _fail(f"{context}: device operation {index} differs from logical batch")
        allocation_references.update(
            (
                operation["send_buffer_storage_id"],
                operation["receive_buffer_storage_id"],
                operation["descriptor_storage_id"],
            )
        )
        lanes = _require_list(
            operation["pack_lanes"],
            context=f"{context}.device_schedule.operations[{index}].pack_lanes",
        )
        if len(lanes) != len(batch["value_ids"]):
            _fail(f"{context}: operation {index} pack-lane denominator changed")
        offset = 0
        for lane_index, (raw_lane, value_id) in enumerate(
            zip(lanes, batch["value_ids"], strict=True)
        ):
            lane = _require_exact_dict(
                raw_lane,
                {
                    "batch_word_offset",
                    "destination_kind",
                    "destination_storage_id",
                    "destination_word_offset",
                    "source_storage_id",
                    "source_word_offset",
                    "value_id",
                    "word_count",
                },
                context=f"{context}.device_schedule.operations[{index}].pack_lanes[{lane_index}]",
            )
            demand = demands[value_id]
            tree = trees[value_id]
            receiver_terminal = batch["receiver_pe"] in demand["terminal_pes"]
            receiver_transit = any(
                sender == batch["receiver_pe"] for sender, _receiver in tree["edges"]
            )
            destination_kind = (
                "terminal_and_transit"
                if receiver_terminal and receiver_transit
                else "terminal"
                if receiver_terminal
                else "transit"
            )
            expected_source = f"value-v{value_id:08d}-pe{batch['sender_pe']:08d}"
            expected_destination = f"value-v{value_id:08d}-pe{batch['receiver_pe']:08d}"
            if (
                lane["value_id"] != value_id
                or lane["source_storage_id"] != expected_source
                or lane["source_word_offset"] != 0
                or lane["batch_word_offset"] != offset
                or lane["word_count"] != demand["payload_words"]
                or lane["destination_storage_id"] != expected_destination
                or lane["destination_word_offset"] != 0
                or lane["destination_kind"] != destination_kind
            ):
                _fail(f"{context}: operation {index} pack lane changed")
            allocation_references.update((expected_source, expected_destination))
            offset += demand["payload_words"]
        pending[(batch["epoch"], batch["slot"], batch["receiver_pe"])] += 1

    expected_allocations = _expected_device_allocations(
        logical_schedule,
        slots_per_epoch=1,
    )
    if allocations != expected_allocations:
        _fail(f"{context}: storage ledger differs from exact fixture lowering")
    allocation_map = {
        allocation["storage_id"]: allocation for allocation in expected_allocations
    }
    if not allocation_references <= set(allocation_map):
        _fail(f"{context}: operation references an absent exact allocation")
    expected_terminal_slots: list[dict[str, Any]] = []
    slot_counts: Counter[int] = Counter()
    for demand in demands:
        for terminal in demand["terminal_pes"]:
            expected_terminal_slots.append(
                {
                    "consumer_id": f"consumer-pe{terminal:08d}",
                    "local_slot": slot_counts[terminal],
                    "storage_id": f"value-v{demand['value_id']:08d}-pe{terminal:08d}",
                    "terminal_pe": terminal,
                    "value_id": demand["value_id"],
                    "word_count": demand["payload_words"],
                    "word_offset": 0,
                }
            )
            slot_counts[terminal] += 1
    expected_terminal_slots.sort(
        key=lambda item: (item["value_id"], item["terminal_pe"], item["local_slot"])
    )
    if terminal_slots != expected_terminal_slots or any(
        item["storage_id"] not in allocation_map for item in terminal_slots
    ):
        _fail(f"{context}: terminal slots differ from logical workload")

    report = record["verification_report"]
    if report is not None:
        report_record = _require_exact_dict(
            report,
            {
                "compiler_receipt_verified",
                "device_profile_sha256",
                "device_schedule_sha256",
                "image_binding_verified",
                "image_contract_sha256",
                "logical_schedule_sha256",
                "maximum_payload_words",
                "maximum_pending_receives",
                "memory_safety_margin_percent",
                "minimum_remaining_memory_bytes",
                "nonclaims",
                "operation_count",
                "scope",
                "simulator_launch_eligible",
                "storage_allocation_count",
                "terminal_slot_count",
            },
            context=f"{context}.verification_report",
        )
        maximum_payload = max(
            (operation["payload_words"] for operation in operations), default=0
        )
        maximum_pending = max(pending.values(), default=0)
        if (
            report_record["device_schedule_sha256"] != record["device_schedule_sha256"]
            or report_record["logical_schedule_sha256"] != logical_digest
            or report_record["device_profile_sha256"] != device["device_profile_sha256"]
            or report_record["image_contract_sha256"] != device["image_contract_sha256"]
            or report_record["scope"] != DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
            or report_record["compiler_receipt_verified"] is not False
            or report_record["image_binding_verified"] is not False
            or report_record["simulator_launch_eligible"] is not False
            or report_record["nonclaims"] != DEVICE_NONCLAIMS
            or report_record["operation_count"] != len(operations)
            or report_record["storage_allocation_count"] != len(allocations)
            or report_record["terminal_slot_count"] != len(terminal_slots)
            or report_record["maximum_payload_words"] != maximum_payload
            or report_record["maximum_pending_receives"] != maximum_pending
            or report_record["minimum_remaining_memory_bytes"] != 4_000
            or report_record["memory_safety_margin_percent"] != 30
        ):
            _fail(f"{context}: verification report differs from device schedule")
    return record


def _objective_selection_tuple(value: Mapping[str, Any]) -> tuple[object, ...]:
    return tuple(value[name] for name in SCIENTIFIC_FIELDS) + (
        bytes.fromhex(value["canonical_state_hex"]),
    )


def _validate_candidate_neighborhood(
    value: object,
    *,
    expected_sha256: str,
    explicit: bool,
    context: str,
) -> dict[str, Any]:
    common = {
        "candidate_order",
        "max_values_per_move",
        "phase_order",
        "schema",
        "selection_rule",
        "tree_candidate_family_order",
        "version",
    }
    extra = {
        "explicit_candidate_alias_policy",
        "explicit_candidate_entry_count",
        "explicit_candidate_merge_order",
        "explicit_candidate_portfolio_sha256",
        "legacy_candidate_neighborhood_sha256",
    }
    record = _require_exact_dict(
        value, common | (extra if explicit else set()), context=context
    )
    max_values = record["max_values_per_move"]
    if (
        record["schema"] != CANDIDATE_NEIGHBORHOOD_SCHEMA
        or type(max_values) is not int
        or max_values not in {1, 2}
        or type(record["phase_order"]) is not list
        or type(record["tree_candidate_family_order"]) is not list
        or not all(
            type(item) is str and item for item in record["tree_candidate_family_order"]
        )
        or record["selection_rule"] != CANDIDATE_SELECTION_RULE
        or sha256_record(record) != expected_sha256
    ):
        _fail(f"{context}: neighborhood identity or digest changed")
    if explicit:
        _require_sha256(
            record["explicit_candidate_portfolio_sha256"],
            context=f"{context}.explicit_candidate_portfolio_sha256",
        )
        _require_sha256(
            record["legacy_candidate_neighborhood_sha256"],
            context=f"{context}.legacy_candidate_neighborhood_sha256",
        )
        _require_nonnegative(
            record["explicit_candidate_entry_count"],
            context=f"{context}.explicit_candidate_entry_count",
        )
        if record["version"] != 2:
            _fail(f"{context}: explicit neighborhood version changed")
    else:
        expected_phases = ["incumbent-repack", "one-value-reroute"]
        if max_values == 2:
            expected_phases.append("two-value-reroute")
        if (
            record["version"] != 1
            or record["tree_candidate_family_order"] != list(TREE_CANDIDATE_FAMILIES)
            or record["phase_order"] != expected_phases
            or record["candidate_order"] != CANDIDATE_NEIGHBORHOOD_ORDER
        ):
            _fail(f"{context}: legacy neighborhood changed")
    return record


def _validate_legacy_result(
    value: object,
    *,
    design_id: str,
    cell: Mapping[str, Any],
    final_schedule: Mapping[str, Any],
    expected_sha256: object,
) -> tuple[dict[str, Any], dict[str, int], dict[str, int]]:
    explicit = design_id == DESIGN_L_NEW_SHAM
    keys = {
        "candidate_neighborhood",
        "candidate_neighborhood_sha256",
        "candidate_solve_count",
        "claim_boundary",
        "descent_steps",
        "development_scope_sha256",
        "evidence_eligible",
        "final_objective",
        "final_schedule_sha256",
        "hard_caps",
        "initial_objective",
        "initial_schedule_sha256",
        "scope",
        "stop_reason",
        "trials",
    }
    if explicit:
        keys |= {"explicit_candidate_portfolio", "explicit_candidate_portfolio_sha256"}
    result = _require_exact_dict(value, keys, context="optimizer result")
    if expected_sha256 != sha256_record(result):
        _fail("optimizer result digest changed")
    context = cell["legacy_main_context"] if design_id == DESIGN_L else cell
    frozen_profile = _abstract_profile_record_from_cell(cell)
    frozen_profile_sha256 = sha256_record(frozen_profile)
    if (
        context["initial_abstract_profile_sha256"] != frozen_profile_sha256
        or final_schedule["abstract_profile_sha256"] != frozen_profile_sha256
        or final_schedule["workload_sha256"] != context["workload_sha256"]
    ):
        _fail("optimizer result differs from frozen workload/profile context")
    expected_neighborhood = (
        context["legacy_candidate_neighborhood_sha256"]
        if design_id == DESIGN_L
        else context["candidate_neighborhood_sha256"]
    )
    if (
        result["scope"] != A2_DEVELOPMENT_SCOPE
        or result["evidence_eligible"] is not False
        or result["development_scope_sha256"] != context["development_scope_sha256"]
        or result["initial_schedule_sha256"] != context["initial_schedule_sha256"]
        or result["final_schedule_sha256"] != sha256_record(final_schedule)
        or result["stop_reason"] not in LEGACY_STOP_REASONS
    ):
        _fail("optimizer result scope, schedule, or termination binding changed")
    if explicit:
        if (
            result["explicit_candidate_portfolio_sha256"] != cell["portfolio_sha256"]
            or sha256_record(result["explicit_candidate_portfolio"])
            != result["explicit_candidate_portfolio_sha256"]
        ):
            _fail("optimizer explicit portfolio differs from frozen L-new-sham cell")
    neighborhood = _validate_candidate_neighborhood(
        result["candidate_neighborhood"],
        expected_sha256=result["candidate_neighborhood_sha256"],
        explicit=explicit,
        context="optimizer candidate neighborhood",
    )
    if result["candidate_neighborhood_sha256"] != expected_neighborhood:
        _fail("optimizer candidate neighborhood differs from frozen cell")
    if (
        explicit
        and neighborhood["explicit_candidate_portfolio_sha256"]
        != cell["portfolio_sha256"]
    ):
        _fail("optimizer neighborhood portfolio binding changed")
    hard_caps = _require_exact_dict(
        result["hard_caps"],
        {
            "candidate_solve_cap",
            "fixed_tree_exhaustive",
            "max_values_per_move",
            "strict_descent_step_cap",
        },
        context="optimizer hard caps",
    )
    fixed_caps = _require_exact_dict(
        hard_caps["fixed_tree_exhaustive"],
        set(FIXED_TREE_LIMITS),
        context="optimizer fixed-tree caps",
    )
    for name in (
        "candidate_solve_cap",
        "strict_descent_step_cap",
        "max_values_per_move",
    ):
        _require_positive(hard_caps[name], context=f"optimizer hard_caps.{name}")
    if (
        fixed_caps != FIXED_TREE_LIMITS
        or hard_caps["candidate_solve_cap"] != context["max_candidate_solves"]
        or hard_caps["max_values_per_move"] != context["max_values_per_move"]
        or (
            design_id == DESIGN_L
            and hard_caps["strict_descent_step_cap"] != context["max_descent_steps"]
        )
    ):
        _fail("optimizer hard caps differ from frozen cell")
    expected_claim_keys = {
        "all_pair_local_optimality",
        "all_tree_local_optimality",
        "deterministic_fixed_portfolio_only",
        "global_joint_optimality",
        "one_value_portfolio_is_exact_prefix",
        "two_value_cartesian_neighborhood",
    }
    if explicit:
        expected_claim_keys |= {
            "complete_legacy_neighborhood_is_exact_prefix",
            "explicit_aliases_are_deduplicated_by_exact_tree",
        }
    claim = _require_exact_dict(
        result["claim_boundary"],
        expected_claim_keys,
        context="optimizer claim boundary",
    )
    expected_true = {
        "deterministic_fixed_portfolio_only",
        "one_value_portfolio_is_exact_prefix",
    }
    if explicit:
        expected_true |= {
            "complete_legacy_neighborhood_is_exact_prefix",
            "explicit_aliases_are_deduplicated_by_exact_tree",
        }
    if (
        any(claim[name] is not True for name in expected_true)
        or claim["two_value_cartesian_neighborhood"]
        is not (hard_caps["max_values_per_move"] == 2)
        or any(
            claim[name] is not False
            for name in (
                "all_tree_local_optimality",
                "all_pair_local_optimality",
                "global_joint_optimality",
            )
        )
    ):
        _fail("optimizer claim boundary changed")
    initial_objective = _validate_objective_record(
        result["initial_objective"],
        schedule=None,
        expected_sha256=sha256_record(result["initial_objective"]),
        context="optimizer initial objective",
    )
    final_objective = _validate_objective_record(
        result["final_objective"],
        schedule=final_schedule,
        expected_sha256=sha256_record(result["final_objective"]),
        context="optimizer final objective",
    )
    trials = _require_list(result["trials"], context="optimizer trials")
    steps = _require_list(result["descent_steps"], context="optimizer descent steps")
    disposition_counts: Counter[str] = Counter()
    solver_counts: Counter[str] = Counter()
    invoked_count = 0
    solver_cache: dict[str, tuple[object, ...]] = {}
    frozen_demands = final_schedule["workload"]["demands"]
    for index, raw_trial in enumerate(trials):
        trial = _require_exact_dict(
            raw_trial,
            {
                "attempt_index",
                "candidate_identity",
                "candidate_trees",
                "disposition",
                "family",
                "iteration",
                "objective",
                "phase",
                "schedule_sha256",
                "secondary_family",
                "secondary_value_id",
                "solver_invoked",
                "solver_result_sha256",
                "solver_status",
                "trees_sha256",
                "value_id",
            },
            context=f"optimizer trials[{index}]",
        )
        identity = _require_exact_dict(
            trial["candidate_identity"],
            {"families", "value_ids"},
            context=f"optimizer trials[{index}].candidate_identity",
        )
        candidate_trees = _require_list(
            trial["candidate_trees"],
            context=f"optimizer trials[{index}].candidate_trees",
        )
        if len(candidate_trees) != len(frozen_demands):
            _fail(f"optimizer trials[{index}] candidate-tree denominator changed")
        for tree_index, (tree, demand) in enumerate(
            zip(candidate_trees, frozen_demands, strict=True)
        ):
            _validate_tree_record(
                tree, context=f"optimizer trials[{index}].candidate_trees[{tree_index}]"
            )
            if (
                tree["value_id"] != tree_index
                or tree["root_pe"] != demand["source_pe"]
                or tree["terminal_pes"] != demand["terminal_pes"]
            ):
                _fail(
                    f"optimizer trials[{index}] candidate tree differs from frozen demand"
                )
        if (
            trial["attempt_index"] != index
            or type(trial["iteration"]) is not int
            or trial["iteration"] < 0
            or type(trial["solver_invoked"]) is not bool
            or trial["solver_status"] not in {"optimal", "capped", "infeasible"}
            or trial["disposition"] not in LEGACY_TRIAL_DISPOSITIONS
            or type(identity["families"]) is not list
            or type(identity["value_ids"]) is not list
            or len(identity["families"]) != len(identity["value_ids"])
            or trial["trees_sha256"]
            != _fixed_tree_sha256(final_schedule["workload"], candidate_trees)
        ):
            _fail(f"optimizer trials[{index}] custody changed")
        # The legacy serialized trial intentionally omits the solver-result
        # record. Validate the opaque digest's format, chronological cache use,
        # and agreement with its retained status/schedule/objective identity;
        # do not treat this as recomputation of the first-query solver proof.
        _require_sha256(
            trial["solver_result_sha256"],
            context=f"optimizer trials[{index}].solver_result_sha256",
        )
        solver_identity = (
            trial["solver_result_sha256"],
            trial["solver_status"],
            trial["schedule_sha256"],
            trial["objective"],
        )
        first_query = trial["trees_sha256"] not in solver_cache
        if trial["solver_invoked"] is not first_query:
            _fail(f"optimizer trials[{index}] solver cache invocation changed")
        if first_query:
            solver_cache[trial["trees_sha256"]] = solver_identity
            invoked_count += 1
        elif solver_cache[trial["trees_sha256"]] != solver_identity:
            _fail(f"optimizer trials[{index}] cached solver identity changed")
        if trial["solver_status"] == "optimal":
            if trial["schedule_sha256"] is None or trial["objective"] is None:
                _fail(f"optimizer trials[{index}] optimal claim is incomplete")
            _require_sha256(
                trial["schedule_sha256"],
                context=f"optimizer trials[{index}].schedule_sha256",
            )
            _validate_objective_record(
                trial["objective"],
                schedule=None,
                expected_sha256=sha256_record(trial["objective"]),
                context=f"optimizer trials[{index}].objective",
            )
            if trial["disposition"] in {"solver-capped", "solver-infeasible"}:
                _fail(f"optimizer trials[{index}] optimal disposition changed")
        elif trial["schedule_sha256"] is not None or trial["objective"] is not None:
            _fail(f"optimizer trials[{index}] nonoptimal result retained a claim")
        elif trial["disposition"] != f"solver-{trial['solver_status']}":
            _fail(f"optimizer trials[{index}] nonoptimal disposition changed")
        disposition_counts[trial["disposition"]] += 1
        solver_counts[trial["solver_status"]] += 1
    _require_nonnegative(
        result["candidate_solve_count"],
        context="optimizer result candidate_solve_count",
    )
    if (
        result["candidate_solve_count"] != invoked_count
        or invoked_count > hard_caps["candidate_solve_cap"]
    ):
        _fail("optimizer candidate solve count or cap changed")
    before_schedule = result["initial_schedule_sha256"]
    before_objective = initial_objective
    accepted: set[int] = set()
    for index, raw_step in enumerate(steps):
        step = _require_exact_dict(
            raw_step,
            {
                "accepted_attempt_index",
                "after_objective",
                "after_schedule_sha256",
                "before_objective",
                "before_schedule_sha256",
                "iteration",
            },
            context=f"optimizer descent_steps[{index}]",
        )
        attempt = _require_nonnegative(
            step["accepted_attempt_index"],
            context=f"optimizer descent_steps[{index}].accepted_attempt_index",
        )
        if attempt >= len(trials) or attempt in accepted:
            _fail("optimizer descent step attempt index changed")
        trial = trials[attempt]
        before = _validate_objective_record(
            step["before_objective"],
            schedule=None,
            expected_sha256=sha256_record(step["before_objective"]),
            context=f"optimizer descent_steps[{index}].before_objective",
        )
        after = _validate_objective_record(
            step["after_objective"],
            schedule=None,
            expected_sha256=sha256_record(step["after_objective"]),
            context=f"optimizer descent_steps[{index}].after_objective",
        )
        if (
            trial["disposition"] != "accepted"
            or step["iteration"] != trial["iteration"]
            or step["before_schedule_sha256"] != before_schedule
            or step["before_objective"] != before_objective
            or step["after_schedule_sha256"] != trial["schedule_sha256"]
            or step["after_objective"] != trial["objective"]
            or not _objective_selection_tuple(after)
            < _objective_selection_tuple(before)
        ):
            _fail("optimizer strict descent chain changed")
        accepted.add(attempt)
        before_schedule = step["after_schedule_sha256"]
        before_objective = after
    if accepted != {
        index
        for index, trial in enumerate(trials)
        if trial["disposition"] == "accepted"
    }:
        _fail("optimizer accepted-trial and descent-step sets differ")
    if (
        before_schedule != result["final_schedule_sha256"]
        or before_objective != final_objective
    ):
        _fail("optimizer terminal descent state differs from final schedule")
    if len(steps) > hard_caps["strict_descent_step_cap"]:
        _fail("optimizer descent count exceeds cap")
    if (
        result["stop_reason"] == "candidate-solve-cap"
        and invoked_count != hard_caps["candidate_solve_cap"]
    ):
        _fail("optimizer candidate cap termination changed")
    if (
        result["stop_reason"] == "descent-step-cap"
        and len(steps) != hard_caps["strict_descent_step_cap"]
    ):
        _fail("optimizer descent cap termination changed")
    return (
        result,
        dict(sorted(disposition_counts.items())),
        dict(sorted(solver_counts.items())),
    )


def _validate_legacy_certificate(
    value: object,
    *,
    design_id: str,
    cell: Mapping[str, Any],
    result: Mapping[str, Any],
    result_sha256: str,
    expected_sha256: object,
) -> dict[str, Any]:
    keys = {
        "all_pair_local_optimality_claimed",
        "all_tree_local_optimality_claimed",
        "candidate_attempt_count",
        "candidate_neighborhood_sha256",
        "candidate_solve_cap",
        "candidate_solve_count",
        "deterministic_candidate_sequence_replayed",
        "development_scope_sha256",
        "evidence_eligible",
        "explicit_candidate_portfolio_sha256",
        "final_schedule_sha256",
        "global_joint_optimality_claimed",
        "initial_schedule_sha256",
        "max_values_per_move",
        "result_sha256",
        "scope",
        "strict_descent_replayed",
        "strict_descent_step_cap",
        "strict_descent_step_count",
        "termination_replayed",
        "verifier_replayed",
    }
    certificate = _require_exact_dict(value, keys, context="optimizer certificate")
    if expected_sha256 != sha256_record(certificate):
        _fail("optimizer certificate digest changed")
    hard_caps = result["hard_caps"]
    expected_portfolio = (
        cell["portfolio_sha256"] if design_id == DESIGN_L_NEW_SHAM else None
    )
    if (
        certificate["result_sha256"] != result_sha256
        or certificate["initial_schedule_sha256"] != result["initial_schedule_sha256"]
        or certificate["final_schedule_sha256"] != result["final_schedule_sha256"]
        or certificate["candidate_attempt_count"] != len(result["trials"])
        or certificate["candidate_solve_count"] != result["candidate_solve_count"]
        or certificate["strict_descent_step_count"] != len(result["descent_steps"])
        or certificate["candidate_solve_cap"] != hard_caps["candidate_solve_cap"]
        or certificate["strict_descent_step_cap"]
        != hard_caps["strict_descent_step_cap"]
        or certificate["development_scope_sha256"] != result["development_scope_sha256"]
        or certificate["candidate_neighborhood_sha256"]
        != result["candidate_neighborhood_sha256"]
        or certificate["max_values_per_move"] != hard_caps["max_values_per_move"]
        or certificate["explicit_candidate_portfolio_sha256"] != expected_portfolio
        or certificate["scope"] != A2_DEVELOPMENT_SCOPE
        or certificate["evidence_eligible"] is not False
        or any(
            certificate[name] is not True
            for name in (
                "verifier_replayed",
                "strict_descent_replayed",
                "deterministic_candidate_sequence_replayed",
                "termination_replayed",
            )
        )
        or any(
            certificate[name] is not False
            for name in (
                "all_tree_local_optimality_claimed",
                "all_pair_local_optimality_claimed",
                "global_joint_optimality_claimed",
            )
        )
    ):
        _fail("optimizer certificate differs from retained result")
    return certificate


def _validate_optimizer_outcome(
    outcome: object,
    *,
    design_id: str,
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> None:
    frozen_profile = _abstract_profile_record_from_cell(cell)
    value = _require_exact_dict(
        outcome,
        {
            "all_stages_passed",
            "certificate",
            "certificate_record_sha256",
            "device_structural_lowering",
            "failures",
            "final_schedule",
            "final_schedule_sha256",
            "optimizer",
            "stage_statuses",
            "status",
        },
        context="optimizer outcome",
    )
    stages = _validate_stage_statuses(
        value["stage_statuses"],
        stage_order=OPTIMIZER_STAGE_ORDER,
        context="optimizer stages",
    )
    failures = _validate_failure_records(
        value["failures"],
        stages=stages,
        stage_order=OPTIMIZER_STAGE_ORDER,
        context="optimizer failures",
    )
    if (
        stages[OPTIMIZER_STAGE_ORDER[0]] != "passed"
        or stages[OPTIMIZER_STAGE_ORDER[1]] != "passed"
    ):
        _fail("optimizer outcome retained a campaign-fatal reconstruction state")
    optimizer = value["optimizer"]
    if optimizer is None:
        expected = {
            OPTIMIZER_STAGE_ORDER[0]: "passed",
            OPTIMIZER_STAGE_ORDER[1]: "passed",
            OPTIMIZER_STAGE_ORDER[2]: "failed",
            OPTIMIZER_STAGE_ORDER[3]: "not-attempted",
            OPTIMIZER_STAGE_ORDER[4]: "not-attempted",
            OPTIMIZER_STAGE_ORDER[5]: "not-attempted",
        }
        if (
            stages != expected
            or len(failures) != 1
            or value["certificate"] is not None
            or value["certificate_record_sha256"] is not None
            or value["device_structural_lowering"] is not None
            or value["final_schedule"] is not None
            or value["final_schedule_sha256"] is not None
            or value["status"] != "failed"
        ):
            _fail("optimizer producer-failure state changed")
        derived_all = False
    else:
        optimizer_record = _require_exact_dict(
            optimizer,
            {
                "budget_censored",
                "candidate_attempt_count",
                "candidate_solve_count",
                "result",
                "result_sha256",
                "stop_reason",
                "trial_disposition_counts",
                "trial_solver_status_counts",
            },
            context="optimizer summary",
        )
        final_schedule = _validate_schedule_record(
            value["final_schedule"],
            expected_sha256=value["final_schedule_sha256"],
            expected_profile=frozen_profile,
            context="optimizer final schedule",
        )
        result, dispositions, solver_counts = _validate_legacy_result(
            optimizer_record["result"],
            design_id=design_id,
            cell=cell,
            final_schedule=final_schedule,
            expected_sha256=optimizer_record["result_sha256"],
        )
        for name in ("candidate_attempt_count", "candidate_solve_count"):
            _require_nonnegative(
                optimizer_record[name], context=f"optimizer summary.{name}"
            )
        budget_censored = result["stop_reason"] == "candidate-solve-cap"
        if (
            stages[OPTIMIZER_STAGE_ORDER[2]] != "passed"
            or optimizer_record["budget_censored"] is not budget_censored
            or optimizer_record["candidate_attempt_count"] != len(result["trials"])
            or optimizer_record["candidate_solve_count"]
            != result["candidate_solve_count"]
            or optimizer_record["stop_reason"] != result["stop_reason"]
            or optimizer_record["trial_disposition_counts"] != dispositions
            or optimizer_record["trial_solver_status_counts"] != solver_counts
        ):
            _fail("optimizer summary differs from retained result")
        certificate = value["certificate"]
        if stages[OPTIMIZER_STAGE_ORDER[3]] == "passed":
            _validate_legacy_certificate(
                certificate,
                design_id=design_id,
                cell=cell,
                result=result,
                result_sha256=optimizer_record["result_sha256"],
                expected_sha256=value["certificate_record_sha256"],
            )
        elif stages[OPTIMIZER_STAGE_ORDER[3]] == "failed":
            if (
                certificate is not None
                or value["certificate_record_sha256"] is not None
            ):
                _fail("failed certifier retained a certificate")
        else:
            _fail("result-bearing optimizer did not attempt certifier")
        device = value["device_structural_lowering"]
        if stages[OPTIMIZER_STAGE_ORDER[4]] == "passed":
            plan_provenance_name = (
                "causal-legacy-only-plan-cell"
                if design_id == DESIGN_L
                else "primary-sham-plan-cell"
            )
            plan_cell_digest = (
                cell["cell_sha256"]
                if design_id == DESIGN_L
                else cell["plan_cell_sha256"]
            )
            device_record = _validate_device_structural_lowering(
                device,
                logical_schedule=final_schedule,
                expected_provenance={
                    "execution-source-closure": execution_closure["closure_sha256"],
                    "optimizer-result": optimizer_record["result_sha256"],
                    plan_provenance_name: plan_cell_digest,
                },
                context="optimizer device lowering",
            )
            if (
                device_record["device_schedule"]["logical_schedule_sha256"]
                != value["final_schedule_sha256"]
            ):
                _fail("optimizer device schedule differs from final logical schedule")
            if stages[OPTIMIZER_STAGE_ORDER[5]] == "passed":
                if device_record["verification_report"] is None:
                    _fail("passed device verification lacks a report")
            elif stages[OPTIMIZER_STAGE_ORDER[5]] == "failed":
                if device_record["verification_report"] is not None:
                    _fail("failed device verification retained a report")
            else:
                _fail("passed lowering did not attempt verification")
        elif stages[OPTIMIZER_STAGE_ORDER[4]] == "failed":
            if (
                device is not None
                or stages[OPTIMIZER_STAGE_ORDER[5]] != "not-attempted"
            ):
                _fail(
                    "failed device lowering retained evidence or attempted verification"
                )
        else:
            _fail("result-bearing optimizer did not attempt device lowering")
        derived_all = not failures and all(
            status == "passed" for status in stages.values()
        )
        if value["status"] != ("completed" if derived_all else "failed"):
            _fail("optimizer completion status changed")
    if (
        type(value["all_stages_passed"]) is not bool
        or value["all_stages_passed"] is not derived_all
    ):
        _fail("optimizer all_stages_passed is not independently derived")


MASKED_RESULT_CLAIM_BOUNDARY = {
    "candidate_policy": MASKED_CANDIDATE_POLICY,
    "evidence_eligible": False,
    "global_optimality_claimed": False,
    "legacy_candidate_generation_used": False,
    "route_synthesis_used": False,
}
MASKED_CERTIFICATE_CHECK_KEYS = {
    "candidate_sequence_replayed",
    "exact_gate_outcomes_replayed",
    "gate_cache_cap_and_call_audit_replayed",
    "strict_selection_and_termination_replayed",
}
MASKED_CERTIFICATE_CLAIM_BOUNDARY = {
    "evidence_eligible": False,
    "fabric_or_wse3_execution_certified": False,
    "global_optimality_certified": False,
    "masked_four_state_execution_only": True,
}


def _validate_masked_gate_request(
    value: object,
    *,
    spec: Mapping[str, Any],
    spec_sha256: str,
    context: str,
) -> dict[str, Any]:
    request = _require_exact_dict(
        value,
        {
            "candidate_trees",
            "fixed_tree_sha256",
            "schema",
            "spec_sha256",
            "state_id",
            "version",
        },
        context=context,
    )
    trees = _require_list(
        request["candidate_trees"], context=f"{context}.candidate_trees"
    )
    if len(trees) != 2:
        _fail(f"{context}: candidate tree denominator changed")
    for index, tree in enumerate(trees):
        _validate_tree_record(tree, context=f"{context}.candidate_trees[{index}]")
    expected_fixed = sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "trees": trees,
            "version": 1,
            "workload_sha256": spec["workload_sha256"],
        }
    )
    if (
        [tree["value_id"] for tree in trees] != [0, 1]
        or request["schema"] != MASKED_GATE_REQUEST_SCHEMA
        or request["version"] != MASKED_SCHEMA_VERSION
        or request["spec_sha256"] != spec_sha256
        or request["state_id"] not in MASKED_STATE_ORDER
        or request["fixed_tree_sha256"] != expected_fixed
    ):
        _fail(f"{context}: request binding changed")
    return request


def _validate_masked_gate_outcome(
    value: object,
    *,
    request: Mapping[str, Any],
    spec: Mapping[str, Any],
    spec_sha256: str,
    gate_identity_sha256: str,
    profile: Mapping[str, Any],
    context: str,
) -> dict[str, Any]:
    outcome = _require_exact_dict(
        value,
        {
            "gate_receipt_record",
            "gate_receipt_sha256",
            "objective",
            "objective_sha256",
            "request_sha256",
            "schedule",
            "schedule_sha256",
            "schema",
            "solver_result_record",
            "solver_result_sha256",
            "status",
            "version",
        },
        context=context,
    )
    status = outcome["status"]
    request_digest = sha256_record(request)
    if (
        outcome["schema"] != MASKED_GATE_OUTCOME_SCHEMA
        or outcome["version"] != MASKED_SCHEMA_VERSION
        or status not in MASKED_GATE_STATUSES
        or outcome["request_sha256"] != request_digest
    ):
        _fail(f"{context}: outcome identity changed")
    schedule: dict[str, Any] | None = None
    if status == "optimal":
        schedule = _validate_schedule_record(
            outcome["schedule"],
            expected_sha256=outcome["schedule_sha256"],
            expected_profile=profile,
            context=f"{context}.schedule",
        )
        if (
            schedule["trees"] != request["candidate_trees"]
            or schedule["workload_sha256"] != spec["workload_sha256"]
            or schedule["abstract_profile_sha256"]
            != spec["initial_abstract_profile_sha256"]
        ):
            _fail(f"{context}: optimal schedule differs from request/spec")
        _validate_objective_record(
            outcome["objective"],
            schedule=schedule,
            expected_sha256=outcome["objective_sha256"],
            context=f"{context}.objective",
        )
    elif any(
        outcome[name] is not None
        for name in ("objective", "objective_sha256", "schedule", "schedule_sha256")
    ):
        _fail(f"{context}: nonoptimal outcome retained a claim")
    solver = _validate_fixed_tree_result(
        outcome["solver_result_record"],
        expected_sha256=outcome["solver_result_sha256"],
        cell=None,
        schedule=schedule,
        context=f"{context}.solver_result_record",
    )
    if (
        solver["status"] != status
        or solver["inputs"]["workload_sha256"] != spec["workload_sha256"]
        or solver["inputs"]["abstract_profile_sha256"]
        != spec["initial_abstract_profile_sha256"]
        or solver["inputs"]["trees_sha256"] != request["fixed_tree_sha256"]
        or solver["schedule_sha256"] != outcome["schedule_sha256"]
    ):
        _fail(f"{context}: solver evidence differs from request/spec")
    receipt = _require_exact_dict(
        outcome["gate_receipt_record"],
        {
            "gate_identity_sha256",
            "objective_sha256",
            "request_sha256",
            "schedule_sha256",
            "schema",
            "solver_result_sha256",
            "spec_sha256",
            "status",
            "version",
        },
        context=f"{context}.gate_receipt_record",
    )
    if (
        outcome["gate_receipt_sha256"] != sha256_record(receipt)
        or receipt["schema"] != MASKED_GATE_RECEIPT_SCHEMA
        or receipt["version"] != MASKED_SCHEMA_VERSION
        or receipt["gate_identity_sha256"] != gate_identity_sha256
        or receipt["spec_sha256"] != spec_sha256
        or receipt["request_sha256"] != request_digest
        or receipt["solver_result_sha256"] != outcome["solver_result_sha256"]
        or receipt["status"] != status
        or receipt["schedule_sha256"] != outcome["schedule_sha256"]
        or receipt["objective_sha256"] != outcome["objective_sha256"]
    ):
        _fail(f"{context}: gate receipt custody changed")
    return outcome


def _masked_expected_identities(
    current_state: str,
    *,
    move_arm: str,
) -> list[dict[str, object]]:
    """Rebuild the producer's monotone role-0, role-1, then joint order."""

    state_bits = {
        "II": (False, False),
        "X0I1": (True, False),
        "I0A1": (False, True),
        "X0A1": (True, True),
    }
    role0_active, role1_active = state_bits[current_state]
    identities: list[dict[str, object]] = []
    if not role0_active:
        identities.append(
            {
                "family_id": MASKED_ROLE0_FAMILY_ID,
                "from_state": current_state,
                "phase": "one-value-reroute",
                "secondary_family_id": None,
                "to_state": "X0A1" if role1_active else "X0I1",
            }
        )
    if not role1_active:
        identities.append(
            {
                "family_id": MASKED_ROLE1_FAMILY_ID,
                "from_state": current_state,
                "phase": "one-value-reroute",
                "secondary_family_id": None,
                "to_state": "X0A1" if role0_active else "I0A1",
            }
        )
    if move_arm == "A2" and not role0_active and not role1_active:
        identities.append(
            {
                "family_id": MASKED_ROLE0_FAMILY_ID,
                "from_state": "II",
                "phase": "two-value-reroute",
                "secondary_family_id": MASKED_ROLE1_FAMILY_ID,
                "to_state": "X0A1",
            }
        )
    elif move_arm != "A1":
        if move_arm != "A2":
            _fail("masked move arm must be exact A1 or A2")
    return identities


def _masked_request_for_state(
    *,
    state_id: str,
    initial_trees: Sequence[Mapping[str, Any]],
    spec: Mapping[str, Any],
    spec_sha256: str,
) -> dict[str, Any]:
    role0_active, role1_active = {
        "II": (False, False),
        "X0I1": (True, False),
        "I0A1": (False, True),
        "X0A1": (True, True),
    }[state_id]
    trees = [
        spec["role0_target_tree"] if role0_active else initial_trees[0],
        spec["role1_target_tree"] if role1_active else initial_trees[1],
    ]
    return {
        "candidate_trees": trees,
        "fixed_tree_sha256": sha256_record(
            {
                "schema": "waferqeq.fixed-multicast-trees",
                "trees": trees,
                "version": 1,
                "workload_sha256": spec["workload_sha256"],
            }
        ),
        "schema": MASKED_GATE_REQUEST_SCHEMA,
        "spec_sha256": spec_sha256,
        "state_id": state_id,
        "version": MASKED_SCHEMA_VERSION,
    }


def _validate_masked_transcript(
    result: Mapping[str, Any],
    *,
    spec: Mapping[str, Any],
    spec_sha256: str,
    gate_identity_sha256: str,
    profile: Mapping[str, Any],
) -> tuple[dict[str, int], dict[str, int], str]:
    audit = _require_exact_dict(
        result["gate_audit"],
        {
            "candidate_solve_count",
            "cap_request",
            "cap_request_sha256",
            "events",
            "max_candidate_solves",
            "schema",
            "spec_sha256",
            "version",
        },
        context="masked gate audit",
    )
    trials = _require_list(result["trials"], context="masked trials")
    events = _require_list(audit["events"], context="masked gate events")
    if (
        not trials
        or len(events) != len(trials)
        or audit["schema"] != "waferqeq.experiment017-exact-masked-gate-audit"
        or audit["version"] != MASKED_SCHEMA_VERSION
        or audit["spec_sha256"] != spec_sha256
        or audit["max_candidate_solves"] != spec["max_candidate_solves"]
    ):
        _fail("masked trial/event denominator or audit binding changed")
    _require_nonnegative(
        audit["candidate_solve_count"],
        context="masked gate audit candidate_solve_count",
    )
    seen: dict[str, dict[str, Any]] = {}
    dispositions: Counter[str] = Counter()
    statuses: Counter[str] = Counter()
    sequence: list[dict[str, Any]] = []
    initial_trees: list[dict[str, Any]] | None = None
    state_bits = {
        "II": (False, False),
        "X0I1": (True, False),
        "I0A1": (False, True),
        "X0A1": (True, True),
    }
    validated_trials: list[dict[str, Any]] = []
    for index, (raw_trial, raw_event) in enumerate(zip(trials, events, strict=True)):
        event = _require_exact_dict(
            raw_event,
            {
                "event_index",
                "outcome",
                "outcome_sha256",
                "request",
                "request_sha256",
                "schema",
                "solver_invoked",
                "version",
            },
            context=f"masked gate events[{index}]",
        )
        request = _validate_masked_gate_request(
            event["request"],
            spec=spec,
            spec_sha256=spec_sha256,
            context=f"masked gate events[{index}].request",
        )
        if initial_trees is None:
            initial_trees = request["candidate_trees"]
        role0_active, role1_active = state_bits[request["state_id"]]
        expected_trees = [
            spec["role0_target_tree"] if role0_active else initial_trees[0],
            spec["role1_target_tree"] if role1_active else initial_trees[1],
        ]
        gate_outcome = _validate_masked_gate_outcome(
            event["outcome"],
            request=request,
            spec=spec,
            spec_sha256=spec_sha256,
            gate_identity_sha256=gate_identity_sha256,
            profile=profile,
            context=f"masked gate events[{index}].outcome",
        )
        request_digest = sha256_record(request)
        outcome_digest = sha256_record(gate_outcome)
        expected_invoked = request_digest not in seen
        if (
            event["event_index"] != index
            or event["schema"] != MASKED_GATE_EVENT_SCHEMA
            or event["version"] != MASKED_SCHEMA_VERSION
            or type(event["solver_invoked"]) is not bool
            or event["solver_invoked"] is not expected_invoked
            or event["request_sha256"] != request_digest
            or event["outcome_sha256"] != outcome_digest
            or request["candidate_trees"] != expected_trees
            or (not expected_invoked and seen[request_digest] != gate_outcome)
        ):
            _fail("masked gate event/cache custody changed")
        if expected_invoked:
            seen[request_digest] = gate_outcome
        trial = _require_exact_dict(
            raw_trial,
            {
                "attempt_index",
                "disposition",
                "gate_event_index",
                "gate_event_sha256",
                "gate_outcome",
                "gate_outcome_sha256",
                "gate_request",
                "gate_request_sha256",
                "identity",
                "iteration",
                "solver_invoked",
            },
            context=f"masked trials[{index}]",
        )
        identity = _require_exact_dict(
            trial["identity"],
            {"family_id", "from_state", "phase", "secondary_family_id", "to_state"},
            context=f"masked trials[{index}].identity",
        )
        if (
            trial["attempt_index"] != index
            or trial["gate_event_index"] != index
            or trial["gate_event_sha256"] != sha256_record(event)
            or trial["gate_request"] != request
            or trial["gate_request_sha256"] != request_digest
            or trial["gate_outcome"] != gate_outcome
            or trial["gate_outcome_sha256"] != outcome_digest
            or trial["solver_invoked"] is not event["solver_invoked"]
            or type(trial["iteration"]) is not int
            or trial["iteration"] < 0
            or identity["from_state"] not in MASKED_STATE_ORDER
            or identity["to_state"] != request["state_id"]
            or type(identity["family_id"]) is not str
            or not identity["family_id"]
            or type(identity["phase"]) is not str
            or not identity["phase"]
            or (
                identity["secondary_family_id"] is not None
                and type(identity["secondary_family_id"]) is not str
            )
            or (
                gate_outcome["status"] == "optimal"
                and trial["disposition"] not in MASKED_OPTIMAL_DISPOSITIONS
            )
            or (
                gate_outcome["status"] != "optimal"
                and trial["disposition"] != f"solver-{gate_outcome['status']}"
            )
        ):
            _fail("masked trial/event custody changed")
        dispositions[trial["disposition"]] += 1
        statuses[gate_outcome["status"]] += 1
        sequence.append(
            {
                "attempt_index": index,
                "gate_event_sha256": trial["gate_event_sha256"],
                "identity": identity,
                "request_sha256": request_digest,
            }
        )
        validated_trials.append(trial)
    first = validated_trials[0]
    if (
        first["iteration"] != 0
        or first["identity"]
        != {
            "family_id": "incumbent",
            "from_state": "II",
            "phase": "incumbent-repack",
            "secondary_family_id": None,
            "to_state": "II",
        }
        or first["disposition"] != "duplicate-state"
        or first["solver_invoked"] is not True
        or first["gate_outcome"]["status"] != "optimal"
        or first["gate_request"]["fixed_tree_sha256"]
        != spec["initial_fixed_tree_sha256"]
        or first["gate_outcome"]["schedule_sha256"] != spec["initial_schedule_sha256"]
        or first["gate_outcome"]["objective"] != result["initial_objective"]
    ):
        _fail("masked incumbent transcript changed")
    if initial_trees is None:
        raise AssertionError("nonempty masked transcript lost its initial trees")

    # Replay the producer's complete-group policy over the already validated,
    # retained gate outcomes. This establishes candidate order, cache/cap
    # position, duplicate handling, strict selection, and termination; it does
    # not rerun the fixed-tree solver.
    replay_cache = {
        first["gate_request_sha256"]: first["gate_outcome"],
    }
    seen_states = {result["initial_objective"]["canonical_state_hex"]}
    trial_cursor = 1
    step_cursor = 0
    incumbent_state = "II"
    incumbent_schedule = spec["initial_schedule_sha256"]
    incumbent_objective = result["initial_objective"]
    expected_cap_request: dict[str, Any] | None = None
    expected_stop_reason = "candidate-portfolio-local-optimum"
    iteration = 1
    while True:
        if step_cursor >= spec["max_descent_steps"]:
            expected_stop_reason = "descent-step-cap"
            break
        drafts: list[tuple[dict[str, Any], bool]] = []
        solve_cap_reached = False
        fixed_tree_solver_cap_reached = False
        for expected_identity in _masked_expected_identities(
            incumbent_state,
            move_arm=spec["move_arm"],
        ):
            expected_request = _masked_request_for_state(
                state_id=str(expected_identity["to_state"]),
                initial_trees=initial_trees,
                spec=spec,
                spec_sha256=spec_sha256,
            )
            request_digest = sha256_record(expected_request)
            if (
                request_digest not in replay_cache
                and len(replay_cache) >= spec["max_candidate_solves"]
            ):
                expected_cap_request = expected_request
                solve_cap_reached = True
                break
            if trial_cursor >= len(validated_trials):
                _fail("masked result is missing an expected candidate")
            trial = validated_trials[trial_cursor]
            if (
                trial["iteration"] != iteration
                or trial["identity"] != expected_identity
                or trial["gate_request"] != expected_request
            ):
                _fail("masked candidate sequence differs from exact policy replay")
            outcome = trial["gate_outcome"]
            if request_digest in replay_cache:
                if outcome != replay_cache[request_digest]:
                    _fail("masked cached outcome differs during policy replay")
            else:
                replay_cache[request_digest] = outcome
            objective = outcome["objective"]
            duplicate = (
                objective is not None
                and objective["canonical_state_hex"] in seen_states
            )
            if objective is not None and not duplicate:
                seen_states.add(objective["canonical_state_hex"])
            drafts.append((trial, duplicate))
            trial_cursor += 1
            if outcome["status"] == "capped":
                fixed_tree_solver_cap_reached = True
                break

        improving = (
            []
            if solve_cap_reached or fixed_tree_solver_cap_reached
            else [
                local_index
                for local_index, (trial, duplicate) in enumerate(drafts)
                if (
                    trial["gate_outcome"]["objective"] is not None
                    and not duplicate
                    and _objective_selection_tuple(trial["gate_outcome"]["objective"])
                    < _objective_selection_tuple(incumbent_objective)
                )
            ]
        )
        selected_index = (
            min(
                improving,
                key=lambda local_index: _objective_selection_tuple(
                    drafts[local_index][0]["gate_outcome"]["objective"]
                ),
            )
            if improving
            else None
        )
        selected_trial: dict[str, Any] | None = None
        for local_index, (trial, duplicate) in enumerate(drafts):
            outcome = trial["gate_outcome"]
            objective = outcome["objective"]
            if outcome["status"] != "optimal":
                expected_disposition = f"solver-{outcome['status']}"
            elif solve_cap_reached:
                expected_disposition = "cap-incomplete-group"
            elif fixed_tree_solver_cap_reached:
                expected_disposition = "fixed-tree-solver-cap-incomplete-group"
            elif duplicate:
                expected_disposition = "duplicate-state"
            elif objective is None:
                raise AssertionError("optimal masked outcome lost its objective")
            elif _objective_selection_tuple(objective) >= _objective_selection_tuple(
                incumbent_objective
            ):
                expected_disposition = "not-improving"
            elif local_index == selected_index:
                expected_disposition = "accepted"
                selected_trial = trial
            else:
                expected_disposition = "dominated"
            if trial["disposition"] != expected_disposition:
                _fail("masked disposition differs from strict policy replay")

        if selected_index is not None:
            if selected_trial is None:
                raise AssertionError("selected masked candidate lost custody")
            selected_outcome = selected_trial["gate_outcome"]
            expected_step = {
                "accepted_attempt_index": selected_trial["attempt_index"],
                "after_objective": selected_outcome["objective"],
                "after_schedule_sha256": selected_outcome["schedule_sha256"],
                "after_state": selected_trial["identity"]["to_state"],
                "before_objective": incumbent_objective,
                "before_schedule_sha256": incumbent_schedule,
                "before_state": incumbent_state,
                "iteration": iteration,
            }
            if (
                step_cursor >= len(result["descent_steps"])
                or result["descent_steps"][step_cursor] != expected_step
            ):
                _fail("masked descent step differs from strict policy replay")
            step_cursor += 1
            incumbent_state = str(selected_trial["identity"]["to_state"])
            incumbent_schedule = str(selected_outcome["schedule_sha256"])
            incumbent_objective = selected_outcome["objective"]

        if solve_cap_reached:
            expected_stop_reason = "candidate-solve-cap"
            break
        if fixed_tree_solver_cap_reached:
            expected_stop_reason = "fixed-tree-solver-cap"
            break
        if selected_index is None:
            expected_stop_reason = "candidate-portfolio-local-optimum"
            break
        iteration += 1

    if (
        trial_cursor != len(validated_trials)
        or step_cursor != len(result["descent_steps"])
        or audit["cap_request"] != expected_cap_request
        or result["stop_reason"] != expected_stop_reason
        or result["final_state"] != incumbent_state
        or result["final_schedule_sha256"] != incumbent_schedule
        or result["final_objective"] != incumbent_objective
    ):
        _fail("masked final state or termination differs from exact policy replay")
    cap_request = audit["cap_request"]
    if cap_request is None:
        if audit["cap_request_sha256"] is not None:
            _fail("masked cap request digest changed")
    else:
        cap_request = _validate_masked_gate_request(
            cap_request,
            spec=spec,
            spec_sha256=spec_sha256,
            context="masked cap request",
        )
        cap_digest = sha256_record(cap_request)
        if (
            audit["cap_request_sha256"] != cap_digest
            or cap_digest in seen
            or len(seen) != spec["max_candidate_solves"]
        ):
            _fail("masked cap request custody changed")
    if (
        audit["candidate_solve_count"] != len(seen)
        or len(seen) > spec["max_candidate_solves"]
        or (
            (result["stop_reason"] == "candidate-solve-cap")
            != (cap_request is not None)
        )
    ):
        _fail("masked gate cache/cap count changed")
    steps = _require_list(result["descent_steps"], context="masked descent steps")
    before_state = "II"
    before_schedule = spec["initial_schedule_sha256"]
    before_objective = result["initial_objective"]
    accepted: set[int] = set()
    for index, raw_step in enumerate(steps):
        step = _require_exact_dict(
            raw_step,
            {
                "accepted_attempt_index",
                "after_objective",
                "after_schedule_sha256",
                "after_state",
                "before_objective",
                "before_schedule_sha256",
                "before_state",
                "iteration",
            },
            context=f"masked descent steps[{index}]",
        )
        attempt = _require_nonnegative(
            step["accepted_attempt_index"],
            context=f"masked descent steps[{index}].accepted_attempt_index",
        )
        if attempt >= len(validated_trials) or attempt in accepted:
            _fail("masked descent accepted attempt changed")
        trial = validated_trials[attempt]
        before = _validate_objective_record(
            step["before_objective"],
            schedule=None,
            expected_sha256=sha256_record(step["before_objective"]),
            context=f"masked descent steps[{index}].before_objective",
        )
        after = _validate_objective_record(
            step["after_objective"],
            schedule=None,
            expected_sha256=sha256_record(step["after_objective"]),
            context=f"masked descent steps[{index}].after_objective",
        )
        if (
            trial["disposition"] != "accepted"
            or step["iteration"] != trial["iteration"]
            or step["before_state"] != before_state
            or step["after_state"] != trial["identity"]["to_state"]
            or step["before_schedule_sha256"] != before_schedule
            or step["after_schedule_sha256"] != trial["gate_outcome"]["schedule_sha256"]
            or step["before_objective"] != before_objective
            or step["after_objective"] != trial["gate_outcome"]["objective"]
            or not _objective_selection_tuple(after)
            < _objective_selection_tuple(before)
        ):
            _fail("masked strict descent chain changed")
        accepted.add(attempt)
        before_state = step["after_state"]
        before_schedule = step["after_schedule_sha256"]
        before_objective = after
    if accepted != {
        index
        for index, trial in enumerate(validated_trials)
        if trial["disposition"] == "accepted"
    } or (before_state, before_schedule, before_objective) != (
        result["final_state"],
        result["final_schedule_sha256"],
        result["final_objective"],
    ):
        _fail("masked terminal descent custody changed")
    capped = [
        index
        for index, trial in enumerate(validated_trials)
        if trial["gate_outcome"]["status"] == "capped"
    ]
    if result["stop_reason"] == "fixed-tree-solver-cap":
        if capped != [len(validated_trials) - 1]:
            _fail("masked fixed-tree cap position changed")
    elif capped:
        _fail("masked unexpected fixed-tree capped outcome")
    if (
        result["stop_reason"] == "descent-step-cap"
        and len(steps) != spec["max_descent_steps"]
    ):
        _fail("masked descent-step cap boundary changed")
    certified = sha256_record(
        {
            "schema": MASKED_SEQUENCE_SCHEMA,
            "spec_sha256": spec_sha256,
            "trials": sequence,
            "version": MASKED_SCHEMA_VERSION,
        }
    )
    return dict(sorted(dispositions.items())), dict(sorted(statuses.items())), certified


def _validate_masked_outcome(
    outcome: object,
    *,
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
    catalog: FrozenCellCatalog,
) -> None:
    frozen_profile = _abstract_profile_record_from_cell(cell)
    value = _require_exact_dict(
        outcome,
        {
            "all_stages_passed",
            "certificate",
            "certificate_record_sha256",
            "device_structural_lowering",
            "failures",
            "final_schedule",
            "final_schedule_sha256",
            "optimizer",
            "stage_statuses",
            "status",
        },
        context="masked outcome",
    )
    stages = _validate_stage_statuses(
        value["stage_statuses"], stage_order=M_STAGE_ORDER, context="masked stages"
    )
    failures = _validate_failure_records(
        value["failures"],
        stages=stages,
        stage_order=M_STAGE_ORDER,
        context="masked failures",
    )
    if stages[M_STAGE_ORDER[0]] != "passed" or stages[M_STAGE_ORDER[1]] != "passed":
        _fail("masked outcome retained a campaign-fatal reconstruction state")
    optimizer = _require_exact_dict(
        value["optimizer"],
        {
            "budget_censored",
            "candidate_attempt_count",
            "candidate_solve_count",
            "censor_reason",
            "descent_step_count",
            "final_state",
            "gate_audit_sha256",
            "gate_identity_sha256",
            "masked_spec",
            "masked_spec_sha256",
            "result",
            "result_sha256",
            "stop_reason",
            "trial_disposition_counts",
            "trial_solver_status_counts",
        },
        context="masked optimizer summary",
    )
    expected_spec = _masked_spec_from_cell(
        cell,
        execution_source_closure_sha256=execution_closure["closure_sha256"],
        gate_identity_sha256=MASKED_GATE_IDENTITY_SHA256,
    )
    spec = optimizer["masked_spec"]
    if spec != expected_spec:
        _fail("masked spec differs from independent frozen-cell adaptation")
    spec_sha256 = sha256_record(spec)
    if spec["initial_abstract_profile_sha256"] != sha256_record(frozen_profile):
        _fail("masked spec differs from exact frozen abstract profile")
    normalized = dict(spec)
    normalized.pop("execution_source_closure_sha256")
    ordinal = cell["ordinal"]
    if (
        optimizer["masked_spec_sha256"] != spec_sha256
        or optimizer["gate_identity_sha256"] != MASKED_GATE_IDENTITY_SHA256
        or sha256_record(normalized) != catalog.masked_spec_template_sha256s[ordinal]
    ):
        _fail("masked spec digest, gate identity, or frozen template changed")
    result = optimizer["result"]
    if result is None:
        nullable = (
            "candidate_attempt_count",
            "candidate_solve_count",
            "censor_reason",
            "descent_step_count",
            "final_state",
            "gate_audit_sha256",
            "result_sha256",
            "stop_reason",
            "trial_disposition_counts",
            "trial_solver_status_counts",
        )
        expected_stages = {
            M_STAGE_ORDER[0]: "passed",
            M_STAGE_ORDER[1]: "passed",
            M_STAGE_ORDER[2]: "failed",
            M_STAGE_ORDER[3]: "not-attempted",
            M_STAGE_ORDER[4]: "not-attempted",
            M_STAGE_ORDER[5]: "not-attempted",
        }
        if (
            optimizer["budget_censored"] is not False
            or any(optimizer[name] is not None for name in nullable)
            or stages != expected_stages
            or len(failures) != 1
            or value["certificate"] is not None
            or value["certificate_record_sha256"] is not None
            or value["device_structural_lowering"] is not None
            or value["final_schedule"] is not None
            or value["final_schedule_sha256"] is not None
            or value["status"] != "failed"
        ):
            _fail("masked producer-failure state changed")
        derived_all = False
    else:
        result_record = _require_exact_dict(
            result,
            {
                "candidate_solve_count",
                "claim_boundary",
                "descent_steps",
                "final_objective",
                "final_schedule_sha256",
                "final_state",
                "gate_audit",
                "gate_audit_sha256",
                "initial_objective",
                "initial_schedule_sha256",
                "schema",
                "spec",
                "spec_sha256",
                "stop_reason",
                "trials",
                "version",
            },
            context="masked result",
        )
        if (
            result_record["schema"] != MASKED_RESULT_SCHEMA
            or result_record["version"] != MASKED_SCHEMA_VERSION
            or not _exact_typed_record(
                result_record["claim_boundary"], MASKED_RESULT_CLAIM_BOUNDARY
            )
            or result_record["spec"] != spec
            or result_record["spec_sha256"] != spec_sha256
            or result_record["initial_schedule_sha256"]
            != spec["initial_schedule_sha256"]
            or result_record["stop_reason"] not in MASKED_STOP_REASONS
            or result_record["final_state"] not in MASKED_STATE_ORDER
            or result_record["gate_audit_sha256"]
            != sha256_record(result_record["gate_audit"])
            or optimizer["result_sha256"] != sha256_record(result_record)
        ):
            _fail("masked result identity, claims, spec, or audit binding changed")
        _validate_objective_record(
            result_record["initial_objective"],
            schedule=None,
            expected_sha256=sha256_record(result_record["initial_objective"]),
            context="masked initial objective",
        )
        final_schedule = _validate_schedule_record(
            value["final_schedule"],
            expected_sha256=value["final_schedule_sha256"],
            expected_profile=frozen_profile,
            context="masked final schedule",
        )
        final_objective = _validate_objective_record(
            result_record["final_objective"],
            schedule=final_schedule,
            expected_sha256=sha256_record(result_record["final_objective"]),
            context="masked final objective",
        )
        dispositions, solver_statuses, certified_sequence = _validate_masked_transcript(
            result_record,
            spec=spec,
            spec_sha256=spec_sha256,
            gate_identity_sha256=MASKED_GATE_IDENTITY_SHA256,
            profile=frozen_profile,
        )
        trials = result_record["trials"]
        steps = result_record["descent_steps"]
        terminal = trials[steps[-1]["accepted_attempt_index"]] if steps else trials[0]
        for name in (
            "candidate_attempt_count",
            "candidate_solve_count",
            "descent_step_count",
        ):
            _require_nonnegative(
                optimizer[name], context=f"masked optimizer summary.{name}"
            )
        budget_censored = result_record["stop_reason"] in MASKED_CENSOR_REASONS
        if (
            result_record["candidate_solve_count"]
            != result_record["gate_audit"]["candidate_solve_count"]
            or result_record["final_schedule_sha256"] != value["final_schedule_sha256"]
            or final_schedule != terminal["gate_outcome"]["schedule"]
            or final_objective != terminal["gate_outcome"]["objective"]
            or optimizer["candidate_attempt_count"] != len(trials)
            or optimizer["candidate_solve_count"]
            != result_record["candidate_solve_count"]
            or optimizer["descent_step_count"] != len(steps)
            or optimizer["final_state"] != result_record["final_state"]
            or optimizer["gate_audit_sha256"] != result_record["gate_audit_sha256"]
            or optimizer["stop_reason"] != result_record["stop_reason"]
            or optimizer["trial_disposition_counts"] != dispositions
            or optimizer["trial_solver_status_counts"] != solver_statuses
            or optimizer["budget_censored"] is not budget_censored
            or optimizer["censor_reason"]
            != (result_record["stop_reason"] if budget_censored else None)
        ):
            _fail("masked optimizer summary differs from result/transcript")
        certificate = _require_exact_dict(
            value["certificate"],
            {
                "candidate_solve_count",
                "certified_sequence_sha256",
                "checks",
                "claim_boundary",
                "descent_step_count",
                "execution_source_closure_sha256",
                "final_state",
                "gate_audit_sha256",
                "gate_identity_sha256",
                "result_sha256",
                "schema",
                "spec_sha256",
                "stop_reason",
                "trial_count",
                "version",
            },
            context="masked certificate",
        )
        for name in ("trial_count", "candidate_solve_count", "descent_step_count"):
            _require_nonnegative(
                certificate[name], context=f"masked certificate.{name}"
            )
        checks = _require_exact_dict(
            certificate["checks"],
            MASKED_CERTIFICATE_CHECK_KEYS,
            context="masked certificate checks",
        )
        if (
            stages[M_STAGE_ORDER[2]] != "passed"
            or stages[M_STAGE_ORDER[3]] != "passed"
            or value["certificate_record_sha256"] != sha256_record(certificate)
            or certificate["schema"] != MASKED_CERTIFICATE_SCHEMA
            or certificate["version"] != MASKED_SCHEMA_VERSION
            or certificate["result_sha256"] != optimizer["result_sha256"]
            or certificate["spec_sha256"] != spec_sha256
            or certificate["execution_source_closure_sha256"]
            != execution_closure["closure_sha256"]
            or certificate["gate_identity_sha256"] != MASKED_GATE_IDENTITY_SHA256
            or certificate["gate_audit_sha256"] != result_record["gate_audit_sha256"]
            or certificate["certified_sequence_sha256"] != certified_sequence
            or certificate["trial_count"] != len(trials)
            or certificate["candidate_solve_count"]
            != result_record["candidate_solve_count"]
            or certificate["descent_step_count"] != len(steps)
            or certificate["final_state"] != result_record["final_state"]
            or certificate["stop_reason"] != result_record["stop_reason"]
            or not all(item is True for item in checks.values())
            or not _exact_typed_record(
                certificate["claim_boundary"], MASKED_CERTIFICATE_CLAIM_BOUNDARY
            )
        ):
            _fail("masked certificate differs from result or external bindings")
        device = value["device_structural_lowering"]
        if stages[M_STAGE_ORDER[4]] == "passed":
            device_record = _validate_device_structural_lowering(
                device,
                logical_schedule=final_schedule,
                expected_provenance={
                    "execution-source-closure": execution_closure["closure_sha256"],
                    "masked-certificate": value["certificate_record_sha256"],
                    "masked-plan-cell": cell["cell_sha256"],
                    "masked-result": optimizer["result_sha256"],
                },
                context="masked device lowering",
            )
            if (
                device_record["device_schedule"]["logical_schedule_sha256"]
                != value["final_schedule_sha256"]
            ):
                _fail("masked device schedule differs from final logical schedule")
            if stages[M_STAGE_ORDER[5]] == "passed":
                if device_record["verification_report"] is None:
                    _fail("passed masked device verification lacks a report")
            elif stages[M_STAGE_ORDER[5]] == "failed":
                if device_record["verification_report"] is not None:
                    _fail("failed masked device verification retained a report")
            else:
                _fail("passed masked lowering did not attempt verification")
        elif stages[M_STAGE_ORDER[4]] == "failed":
            if device is not None or stages[M_STAGE_ORDER[5]] != "not-attempted":
                _fail(
                    "failed masked lowering retained evidence or attempted verification"
                )
        else:
            _fail("result-bearing masked outcome did not attempt lowering")
        allowed_failed = {M_STAGE_ORDER[4], M_STAGE_ORDER[5]}
        if any(failure["phase"] not in allowed_failed for failure in failures):
            _fail("masked result-bearing outcome retained an impossible failure phase")
        derived_all = not failures and all(
            status == "passed" for status in stages.values()
        )
        expected_status = (
            "failed" if failures else "censored" if budget_censored else "completed"
        )
        if value["status"] != expected_status:
            _fail("masked completion/censor/failure status changed")
    if (
        type(value["all_stages_passed"]) is not bool
        or value["all_stages_passed"] is not derived_all
    ):
        _fail("masked all_stages_passed is not independently derived")


def validate_shard_envelope(
    envelope: object,
    *,
    design_id: str,
    ordinal: int,
    expected_execution_source_closure: Mapping[str, Any] | str | None = None,
    catalog: FrozenCellCatalog | None = None,
) -> dict[str, Any]:
    """Validate one already-parsed causal shard and return its exact envelope.

    The returned object is the authoritative validated envelope.  No scientific
    outcome is executed or regenerated by this API.
    """

    if type(design_id) is not str or design_id not in DESIGN_ORDER:
        _fail("unknown causal design ID")
    if type(ordinal) is not int or not 0 <= ordinal < CELL_COUNTS[design_id]:
        _fail("causal ordinal is outside the frozen design denominator")
    if catalog is None:
        catalog = load_frozen_cell_catalog()
    if type(catalog) is not FrozenCellCatalog:
        raise TypeError("catalog must be exactly FrozenCellCatalog or None")
    outer = _require_exact_dict(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="causal shard envelope",
    )
    record = _require_exact_dict(
        outer["record"],
        {
            "claim_boundary",
            "design_id",
            "execution_plan_sha256",
            "execution_source_closure",
            "matrix_complete",
            "outcome",
            "pair_custody",
            "plan_cell",
            "plan_cell_sha256",
            "protocol_design_key",
            "protocol_file_sha256",
            "protocol_sha256",
            "protocol_verification_file_sha256",
            "schema",
            "self_hash_security_scope",
            "version",
        },
        context="causal shard record",
    )
    expected_cell = catalog.expected_cell(design_id, ordinal)
    expected_cell_digest = catalog.cell_sha256s[design_id][ordinal]
    closure = _validate_execution_closure(
        record["execution_source_closure"], context="causal execution source closure"
    )
    if expected_execution_source_closure is not None:
        if type(expected_execution_source_closure) is dict:
            expected_closure = _validate_execution_closure(
                expected_execution_source_closure,
                context="expected causal execution source closure",
            )
            if closure != expected_closure:
                _fail("causal shard execution closure differs from campaign closure")
        elif type(expected_execution_source_closure) is str:
            _require_sha256(
                expected_execution_source_closure,
                context="expected execution closure SHA-256",
            )
            if closure["closure_sha256"] != expected_execution_source_closure:
                _fail(
                    "causal shard execution closure digest differs from campaign closure"
                )
        else:
            raise TypeError(
                "expected_execution_source_closure must be a mapping, SHA-256 string, or None"
            )
    if (
        outer["record_sha256"] != sha256_record(record)
        or outer["record_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-record-field-v1"
        or record["schema"] != SHARD_SCHEMA
        or record["version"] != VERSION
        or record["design_id"] != design_id
        or record["execution_plan_sha256"] != catalog.plan_sha256s[design_id]
        or record["plan_cell"] != expected_cell
        or canonical_json_bytes(record["plan_cell"])
        != catalog._cell_bytes[design_id][ordinal]
        or record["plan_cell_sha256"] != expected_cell_digest
        or record["claim_boundary"] != CLAIM_BOUNDARY
        or record["pair_custody"] != PAIR_CUSTODY
        or record["protocol_design_key"] != PROTOCOL_DESIGN_KEY[design_id]
        or record["protocol_file_sha256"] != PROTOCOL_FILE_SHA256
        or record["protocol_sha256"] != PROTOCOL_SHA256
        or record["protocol_verification_file_sha256"] != PROTOCOL_RECEIPT_FILE_SHA256
        or record["self_hash_security_scope"] != "integrity-not-authenticity-v1"
        or record["matrix_complete"] is not False
    ):
        _fail("causal shard frozen binding, cell ordinal, or self-hash changed")
    if design_id == DESIGN_S:
        _validate_restricted_outcome(record["outcome"], cell=expected_cell)
    elif design_id == DESIGN_M:
        _validate_masked_outcome(
            record["outcome"],
            cell=expected_cell,
            execution_closure=closure,
            catalog=catalog,
        )
    else:
        _validate_optimizer_outcome(
            record["outcome"],
            design_id=design_id,
            cell=expected_cell,
            execution_closure=closure,
        )
    return outer


def validate_shard_bytes(
    raw: bytes,
    *,
    design_id: str,
    ordinal: int,
    expected_execution_source_closure: Mapping[str, Any] | str | None = None,
    catalog: FrozenCellCatalog | None = None,
) -> dict[str, Any]:
    """Strictly parse and independently validate one canonical shard byte string."""

    envelope = _parse_canonical_json(
        raw,
        trailing_lf=True,
        byte_limit=MAX_SHARD_BYTES,
        context="causal shard",
    )
    return validate_shard_envelope(
        envelope,
        design_id=design_id,
        ordinal=ordinal,
        expected_execution_source_closure=expected_execution_source_closure,
        catalog=catalog,
    )


__all__ = [
    "CausalShardValidationError",
    "DESIGN_L",
    "DESIGN_L_NEW_SHAM",
    "DESIGN_M",
    "DESIGN_ORDER",
    "DESIGN_S",
    "EXECUTION_SOURCE_CLOSURE_SHA256_SCOPE",
    "FrozenCellCatalog",
    "canonical_json_bytes",
    "load_frozen_cell_catalog",
    "sha256_record",
    "validate_shard_bytes",
    "validate_shard_envelope",
]


def _abstract_profile_record_from_cell(cell: Mapping[str, Any]) -> dict[str, Any]:
    """Independently rebuild the exact Experiment 017 abstract profile."""

    parameters = _require_exact_dict(
        cell.get("parameters"), {"a", "b", "c"}, context="frozen cell parameters"
    )
    for name in ("a", "b", "c"):
        _require_positive(parameters[name], context=f"frozen cell parameters.{name}")
    payload_words = _require_positive(
        cell.get("payload_words"), context="frozen cell payload_words"
    )
    capacity_factor = cell.get("capacity_factor")
    if type(capacity_factor) is not int or capacity_factor not in {1, 2}:
        _fail("frozen cell capacity_factor must be exact 1 or 2")
    a, b, c = (parameters[name] for name in ("a", "b", "c"))
    return {
        "kind": "abstract-profile",
        "max_batch_words": capacity_factor * payload_words,
        "max_incoming_batches_per_pe_slot": 1,
        "max_outgoing_batches_per_pe_slot": 1,
        "max_resident_words_per_pe": 4 * payload_words,
        "profile_id": (
            "experiment017-rectilinear-source-probe-"
            f"a{a}-b{b}-c{c}-p{payload_words}-capacity-{capacity_factor}p"
        ),
        "resource_capacities": {
            "receiver:recv0": 1,
            "sender:send0": 1,
        },
        "schema": "waferqeq.abstract-link-slot-profile",
        "slots_per_epoch": 1,
        "version": 1,
    }


def _validate_schedule_semantics_and_resources(
    schedule: Mapping[str, Any],
    *,
    profile: Mapping[str, Any],
    context: str,
) -> None:
    """Stdlib port of the exact abstract tree, epoch, and profile verifier."""

    workload = schedule["workload"]
    width = workload["mesh"]["width"]
    height = workload["mesh"]["height"]
    pe_count = width * height
    demands = workload["demands"]
    trees = schedule["trees"]
    batches = schedule["batches"]

    def require_pe(pe: object, *, where: str) -> int:
        if type(pe) is not int or not 0 <= pe < pe_count:
            _fail(f"{where}: PE lies outside the workload mesh")
        return pe

    def adjacent(sender: int, receiver: int) -> bool:
        sender_x, sender_y = sender % width, sender // width
        receiver_x, receiver_y = receiver % width, receiver // width
        return abs(sender_x - receiver_x) + abs(sender_y - receiver_y) == 1

    tree_nodes: list[set[int]] = []
    tree_edges: set[tuple[int, int, int]] = set()
    for value_id, (tree, demand) in enumerate(zip(trees, demands, strict=True)):
        root = require_pe(tree["root_pe"], where=f"{context}.trees[{value_id}].root_pe")
        for terminal in tree["terminal_pes"]:
            require_pe(terminal, where=f"{context}.trees[{value_id}].terminal_pes")
        nodes = {root}
        indegree: Counter[int] = Counter()
        children: dict[int, list[int]] = {}
        for sender, receiver in tree["edges"]:
            sender = require_pe(sender, where=f"{context}.trees[{value_id}].edges")
            receiver = require_pe(receiver, where=f"{context}.trees[{value_id}].edges")
            if not adjacent(sender, receiver):
                _fail(f"{context}.trees[{value_id}]: non-Manhattan-adjacent edge")
            nodes.update((sender, receiver))
            indegree[receiver] += 1
            children.setdefault(sender, []).append(receiver)
            tree_edges.add((value_id, sender, receiver))
        if indegree[root] != 0 or any(
            indegree[node] != 1 for node in nodes if node != root
        ):
            _fail(f"{context}.trees[{value_id}]: invalid arborescence indegree")
        if len(tree["edges"]) != len(nodes) - 1:
            _fail(f"{context}.trees[{value_id}]: invalid arborescence edge count")
        reached = {root}
        frontier = [root]
        while frontier:
            sender = frontier.pop()
            for receiver in children.get(sender, []):
                if receiver in reached:
                    _fail(f"{context}.trees[{value_id}]: directed cycle")
                reached.add(receiver)
                frontier.append(receiver)
        if reached != nodes or not set(demand["terminal_pes"]).issubset(reached):
            _fail(f"{context}.trees[{value_id}]: disconnected or misses terminal")
        tree_nodes.append(nodes)

    scheduled_edges: Counter[tuple[int, int, int]] = Counter()
    batch_words: dict[int, int] = {}
    batches_by_epoch: dict[int, list[Mapping[str, Any]]] = {}
    batches_by_step: dict[tuple[int, int], list[Mapping[str, Any]]] = {}
    capacities = profile["resource_capacities"]
    for index, batch in enumerate(batches):
        sender = require_pe(
            batch["sender_pe"], where=f"{context}.batches[{index}].sender_pe"
        )
        receiver = require_pe(
            batch["receiver_pe"], where=f"{context}.batches[{index}].receiver_pe"
        )
        if not adjacent(sender, receiver):
            _fail(f"{context}.batches[{index}]: non-Manhattan-adjacent link")
        words = 0
        for value_id in batch["value_ids"]:
            edge = (value_id, sender, receiver)
            if edge not in tree_edges:
                _fail(f"{context}.batches[{index}]: edge absent from exact tree")
            scheduled_edges[edge] += 1
            words += demands[value_id]["payload_words"]
        if batch["slot"] >= profile["slots_per_epoch"]:
            _fail(f"{context}.batches[{index}]: slot exceeds frozen profile")
        if words > profile["max_batch_words"]:
            _fail(f"{context}.batches[{index}]: payload exceeds frozen profile")
        send_name = f"sender:{batch['send_resource']}"
        receive_name = f"receiver:{batch['receive_resource']}"
        if send_name not in capacities or receive_name not in capacities:
            _fail(f"{context}.batches[{index}]: unknown abstract resource")
        batch_words[index] = words
        batches_by_epoch.setdefault(batch["epoch"], []).append(batch)
        batches_by_step.setdefault((batch["epoch"], batch["slot"]), []).append(batch)
    if scheduled_edges != Counter({edge: 1 for edge in tree_edges}):
        _fail(f"{context}: every tree edge must be scheduled exactly once")
    occupied_epochs = sorted(batches_by_epoch)
    if occupied_epochs != list(range(len(occupied_epochs))):
        _fail(f"{context}: occupied epochs are not contiguous from zero")

    resident: list[set[int]] = [set() for _ in range(pe_count)]
    for demand in demands:
        resident[demand["source_pe"]].add(demand["value_id"])
    for epoch in occupied_epochs:
        epoch_start = tuple(frozenset(values) for values in resident)
        additions: set[tuple[int, int]] = set()
        for batch in batches_by_epoch[epoch]:
            for value_id in batch["value_ids"]:
                if value_id not in epoch_start[batch["sender_pe"]]:
                    _fail(f"{context}: downstream edge launches before value residency")
                delivery = (batch["receiver_pe"], value_id)
                if (
                    value_id in epoch_start[batch["receiver_pe"]]
                    or delivery in additions
                ):
                    _fail(f"{context}: duplicate same-epoch value delivery")
                additions.add(delivery)
        for receiver, value_id in additions:
            resident[receiver].add(value_id)
    for demand, expected_nodes in zip(demands, tree_nodes, strict=True):
        observed = {
            pe for pe, values in enumerate(resident) if demand["value_id"] in values
        }
        if observed != expected_nodes:
            _fail(f"{context}: final residency differs from exact tree nodes")

    for step, step_batches in batches_by_step.items():
        directed_links: set[tuple[int, int]] = set()
        resource_uses: Counter[tuple[int, str]] = Counter()
        outgoing: Counter[int] = Counter()
        incoming: Counter[int] = Counter()
        for batch in step_batches:
            link = (batch["sender_pe"], batch["receiver_pe"])
            if link in directed_links:
                _fail(f"{context}: step {step} reuses a directed link")
            directed_links.add(link)
            send_name = f"sender:{batch['send_resource']}"
            receive_name = f"receiver:{batch['receive_resource']}"
            resource_uses[(batch["sender_pe"], send_name)] += 1
            resource_uses[(batch["receiver_pe"], receive_name)] += 1
            outgoing[batch["sender_pe"]] += 1
            incoming[batch["receiver_pe"]] += 1
        if any(
            count > capacities[name] for (_pe, name), count in resource_uses.items()
        ):
            _fail(f"{context}: step {step} exceeds named resource capacity")
        if (
            outgoing
            and max(outgoing.values()) > profile["max_outgoing_batches_per_pe_slot"]
        ):
            _fail(f"{context}: step {step} exceeds outgoing capacity")
        if (
            incoming
            and max(incoming.values()) > profile["max_incoming_batches_per_pe_slot"]
        ):
            _fail(f"{context}: step {step} exceeds incoming capacity")
    maximum_resident_words = max(
        (
            sum(demands[value_id]["payload_words"] for value_id in values)
            for values in resident
        ),
        default=0,
    )
    if maximum_resident_words > profile["max_resident_words_per_pe"]:
        _fail(f"{context}: resident words exceed frozen profile")
