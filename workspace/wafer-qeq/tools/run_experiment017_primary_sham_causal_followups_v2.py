#!/usr/bin/env python3
"""Run privacy-safe bounded Experiment 017 causal follow-up cells.

This is a local synthetic development runner.  It verifies the exact frozen
causal protocol and its independent receipt before exposing any plan or
executing any cell.  It supports:

* S: the restricted fixed-state sham mechanism plan;
* M: the exact four-state A0-versus-S0 masked optimizer intervention;
* L: the new legacy-only candidate-augmentation control; and
* L-new-sham: the newly executed sham-enabled counterpart required for L.

M uses a source-bound masked producer, a separate exact gate, and an
independent full-transcript certifier.  It remains non-executable unless a
fresh outcome-blind preflight exactly reproduces the frozen readiness receipt
before any output directory is created.

No command can execute a full plan.  ``run`` accepts exactly one ordinal or an
inclusive increasing range of at most 16 ordinals.  Shards are canonical,
self-hashed, immutable, and replay-before-resume.  They do not establish
authenticity, chemistry relevance, compiler or CSL execution, Fabric
Simulator behavior, physical WSE-3 behavior, or scientific performance.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import sys
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from tools import run_experiment017_primary_sham_outcomes as primary  # noqa: E402
from tools import verify_experiment017_masked_execution_preflight_v2 as preflight  # noqa: E402
from tools import (  # noqa: E402
    verify_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_verifier,
)
from tools.certify_experiment017_masked_neighborhood_v1 import (  # noqa: E402
    CERTIFICATE_SCHEMA as MASKED_CERTIFICATE_SCHEMA,
    SEQUENCE_SCHEMA as MASKED_SEQUENCE_SCHEMA,
    Experiment017MaskedCertificationError,
    certificate_record as masked_certificate_record,
    certificate_sha256 as masked_certificate_sha256,
    certify_experiment017_masked_result,
)
from tools.experiment017_masked_contract_v1 import (  # noqa: E402
    CANDIDATE_POLICY as MASKED_CANDIDATE_POLICY,
    GATE_EVENT_SCHEMA as MASKED_GATE_EVENT_SCHEMA,
    GATE_OUTCOME_SCHEMA as MASKED_GATE_OUTCOME_SCHEMA,
    GATE_RECEIPT_SCHEMA as MASKED_GATE_RECEIPT_SCHEMA,
    GATE_REQUEST_SCHEMA as MASKED_GATE_REQUEST_SCHEMA,
    GATE_STATUSES as MASKED_GATE_STATUSES,
    OPTIMAL_DISPOSITIONS as MASKED_OPTIMAL_DISPOSITIONS,
    RESULT_SCHEMA as MASKED_RESULT_SCHEMA,
    SCHEMA_VERSION as MASKED_SCHEMA_VERSION,
    SPEC_SCHEMA as MASKED_SPEC_SCHEMA,
    STATE_ORDER as MASKED_STATE_ORDER,
    STOP_REASONS as MASKED_STOP_REASONS,
    Experiment017MaskedContractError,
    masked_result_record,
    masked_result_sha256,
    masked_spec_record,
    masked_spec_sha256,
    tree_record as masked_tree_record,
)
from tools.experiment017_masked_exact_gate_v1 import (  # noqa: E402
    Experiment017ExactMaskedGate,
    Experiment017MaskedExactGateError,
    exact_gate_identity_sha256,
)
from tools.experiment017_masked_optimizer_v1 import (  # noqa: E402
    Experiment017MaskedOptimizerError,
    optimize_experiment017_masked,
)
from tools.experiment017_masked_plan_adapter_v1 import (  # noqa: E402
    adapt_frozen_masked_cell,
)
from waferqeq_compiler.a2_joint_optimizer import (  # noqa: E402
    A2JointDevelopmentOptions,
    candidate_neighborhood_sha256,
)
from waferqeq_compiler.a2_objective import (  # noqa: E402
    evaluate_a2_objective,
    objective_record,
    objective_sha256,
)
from waferqeq_compiler.exact_fixed_tree import fixed_tree_sha256  # noqa: E402
from waferqeq_compiler.ir import (  # noqa: E402
    abstract_profile_sha256,
    schedule_record,
    schedule_sha256,
    workload_sha256,
)
from waferqeq_compiler.lexicographic_fixed_tree import (  # noqa: E402
    FixedTreeExhaustiveOptions,
    exhaustive_lexicographic_result_record,
    exhaustive_lexicographic_result_sha256,
    solve_fixed_tree_lexicographic_exhaustive,
)


EXPERIMENT_RELATIVE_PATH = PurePosixPath("experiments/017_a2_critical_pair_development")
PROTOCOL_RELATIVE_PATH = EXPERIMENT_RELATIVE_PATH / (
    "primary_sham_causal_followup_protocol_v2.json"
)
PROTOCOL_RECEIPT_RELATIVE_PATH = EXPERIMENT_RELATIVE_PATH / (
    "primary_sham_causal_followup_protocol_verification_v2.json"
)
DISCLOSURE_RELATIVE_PATH = EXPERIMENT_RELATIVE_PATH / (
    "campaign_a_administrative_custody_disclosure_v1.json"
)
MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH = EXPERIMENT_RELATIVE_PATH / (
    "primary_sham_masked_execution_preflight_v2.json"
)

EXPERIMENT = ROOT.joinpath(*EXPERIMENT_RELATIVE_PATH.parts)
PROTOCOL_PATH = ROOT.joinpath(*PROTOCOL_RELATIVE_PATH.parts)
PROTOCOL_RECEIPT_PATH = ROOT.joinpath(*PROTOCOL_RECEIPT_RELATIVE_PATH.parts)
DISCLOSURE_PATH = ROOT.joinpath(*DISCLOSURE_RELATIVE_PATH.parts)
PROTOCOL_VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_primary_sham_causal_followup_protocol_v2.py"
)
RUNNER_PATH = Path(__file__).resolve()
MASKED_CONTRACT_PATH = ROOT / "tools" / "experiment017_masked_contract_v1.py"
MASKED_ADAPTER_PATH = ROOT / "tools" / "experiment017_masked_plan_adapter_v1.py"
MASKED_OPTIMIZER_PATH = ROOT / "tools" / "experiment017_masked_optimizer_v1.py"
MASKED_EXACT_GATE_PATH = ROOT / "tools" / "experiment017_masked_exact_gate_v1.py"
MASKED_CERTIFIER_PATH = (
    ROOT / "tools" / "certify_experiment017_masked_neighborhood_v1.py"
)
MASKED_PREFLIGHT_VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_masked_execution_preflight_v2.py"
)
MASKED_PREFLIGHT_RECEIPT_PATH = ROOT.joinpath(
    *MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH.parts
)
MASKED_FOCUSED_TEST_PATHS = (
    ROOT / "tests" / "test_experiment017_masked_optimizer_v1.py",
    ROOT / "tests" / "test_experiment017_masked_plan_adapter_v2.py",
    ROOT / "tests" / "test_experiment017_masked_certifier_v1.py",
    ROOT / "tests" / "test_experiment017_primary_sham_causal_followup_runner_v2.py",
)
PROTOCOL_FILE_SHA256 = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
PROTOCOL_SHA256 = "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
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
PROTOCOL_RECEIPT_FILE_SHA256 = (
    "ab95aca4cd211906a3afae074596fd69c83cb2ad15247b7a3b0a28a74d9dd656"
)
PROTOCOL_RECEIPT_RECORD_SHA256 = (
    "85286f1922b740c26d5584969a85fc13ead928b9ce431a3c78e54154a9a31835"
)
PROTOCOL_VERIFIER_SOURCE_SHA256 = (
    "d44ddbe97d7e0ed95432040ef62b0292d9c2769817643604d5714a2884b4768c"
)
DISCLOSURE_FILE_SHA256 = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
DISCLOSURE_RECORD_SHA256 = (
    "a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86"
)
PINNED_MASKED_SOURCE_SHA256 = {
    MASKED_CONTRACT_PATH: (
        "4e53c62701aa2b8d8d6e1caf380dc99d61509b9d779be6ea2a9b1340a0737ce4"
    ),
    MASKED_ADAPTER_PATH: (
        "634ed0ca4ef739bed3f1b4393c75d120acded51fa1266542a3586079b56d4441"
    ),
    MASKED_OPTIMIZER_PATH: (
        "2e986f4536aa87107ebd72e9425aceee3ddb0b7da559f2429f0503be36ccec4f"
    ),
    MASKED_EXACT_GATE_PATH: (
        "b092cb195997fc3c97d2cc5c760896f1ba30cbabe6f95393c07940c42917faf8"
    ),
    MASKED_CERTIFIER_PATH: (
        "1d106decac1827cd4af7a856f811f1440e29e89d4bfcbeaab7b773d615b87e73"
    ),
}

PROTOCOL_SCHEMA = "waferqeq.experiment017-primary-sham-causal-followup-protocol"
MASKED_PREFLIGHT_SCHEMA = (
    "waferqeq.experiment017-masked-execution-outcome-blind-preflight"
)
MASKED_PREFLIGHT_SOURCE_SCHEMA = (
    "waferqeq.experiment017-masked-execution-preflight-source-binding"
)
MASKED_PREFLIGHT_CLOSURE_PLACEHOLDER_SHA256 = "0" * 64
PROTOCOL_VERSION = 2
PLAN_VERSION = 1
SHARD_SCHEMA = "waferqeq.experiment017-primary-sham-causal-followup-outcome-shard"
VERSION = 2
MAX_CELLS_PER_INVOCATION = 16
MAX_JSON_BYTES = 64 * 1024 * 1024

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
    DESIGN_S: RESTRICTED_PLAN_SHA256,
    DESIGN_M: MASKED_PLAN_SHA256,
    DESIGN_L: COMPARATOR_PLAN_SHA256,
    DESIGN_L_NEW_SHAM: CURRENT_SHAM_ENABLED_PLAN_SHA256,
}

STATE_ORDER = ("II", "S0I1", "I0A1", "S0A1")
SCIENTIFIC_FIELDS = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
)
S_STAGE_ORDER = (
    "registered-input-reconstruction",
    "fixed-tree-context-reconstruction",
    "fixed-tree-exhaustive-solve",
    "fixed-tree-optimality-and-verification",
    "structural-prediction-check",
)
OPTIMIZER_STAGE_ORDER = primary.STAGE_ORDER
M_STAGE_ORDER = (
    "registered-input-reconstruction",
    "initial-fixed-tree-reconstruction",
    "exact-masked-optimizer",
    "independent-masked-neighborhood-certifier",
    "synthetic-structural-device-lowering",
    "synthetic-structural-device-verification",
)
MASKED_CENSOR_REASONS = frozenset(
    {
        "candidate-solve-cap",
        "descent-step-cap",
        "fixed-tree-solver-cap",
    }
)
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
STAGE_STATUS_VALUES = primary.STAGE_STATUS_VALUES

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


@dataclass(frozen=True)
class RunnerLayout:
    """Separate imported repository sources from relocatable artifacts."""

    repository_root: Path
    artifact_root: Path


def production_layout() -> RunnerLayout:
    return RunnerLayout(repository_root=ROOT, artifact_root=ROOT)


def _normalized_layout(layout: RunnerLayout | None) -> RunnerLayout:
    selected = production_layout() if layout is None else layout
    if type(selected) is not RunnerLayout:
        raise CausalFollowupRunnerError("runner layout type changed")
    if selected.repository_root.is_symlink() or selected.artifact_root.is_symlink():
        raise CausalFollowupRunnerError("runner layout root is a symlink")
    try:
        repository_root = selected.repository_root.resolve(strict=True)
        artifact_root = selected.artifact_root.resolve(strict=True)
    except OSError as error:
        raise CausalFollowupRunnerError("runner layout root is unavailable") from error
    if repository_root != ROOT.resolve(strict=True):
        raise CausalFollowupRunnerError(
            "runner repository root differs from the imported source tree"
        )
    if not repository_root.is_dir() or not artifact_root.is_dir():
        raise CausalFollowupRunnerError("runner layout root is not a directory")
    return RunnerLayout(repository_root=repository_root, artifact_root=artifact_root)


def _fixed_artifact_path(root: Path, relative: PurePosixPath) -> Path:
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise CausalFollowupRunnerError("artifact path is not fixed and relative")
    candidate = root.joinpath(*relative.parts)
    try:
        parent = candidate.parent.resolve(strict=True)
        parent.relative_to(root)
    except (OSError, ValueError) as error:
        raise CausalFollowupRunnerError(
            f"artifact path escapes or traverses a symlink: {relative.as_posix()}"
        ) from error
    return parent / candidate.name


def _relative_source_path(path: Path, layout: RunnerLayout) -> str:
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
    raise CausalFollowupRunnerError(
        f"causal execution source escaped the fixed roots: {path}"
    )


class CausalFollowupRunnerError(ValueError):
    """Raised when a causal runner input or immutable shard fails closed."""


def canonical_json_bytes(value: object) -> bytes:
    """Encode the exact canonical ASCII JSON used by this runner."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise CausalFollowupRunnerError(
            "value is not canonical ASCII JSON compatible"
        ) from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _read_regular(path: Path, *, byte_limit: int = MAX_JSON_BYTES) -> bytes:
    try:
        return primary._read_regular(path, byte_limit=byte_limit)
    except (OSError, primary.PrimaryShamOutcomeError) as error:
        raise CausalFollowupRunnerError(str(error)) from error


def _parse_canonical(raw: bytes, *, trailing_lf: bool) -> dict[str, Any]:
    try:
        return primary._parse_canonical(raw, trailing_lf=trailing_lf)
    except primary.PrimaryShamOutcomeError as error:
        raise CausalFollowupRunnerError(str(error)) from error


def _require_exact_keys(
    value: object,
    expected: set[str],
    *,
    context: str,
) -> dict[str, Any]:
    if type(value) is not dict:
        raise CausalFollowupRunnerError(f"{context} must be an exact object")
    observed = set(value)
    if observed != expected:
        raise CausalFollowupRunnerError(
            f"{context} fields differ: "
            f"missing={sorted(expected - observed)}, "
            f"unknown={sorted(observed - expected)}"
        )
    return value


def _verify_plan(
    plan: object,
    *,
    schema: str,
    expected_count: int,
    expected_sha256: str,
) -> dict[str, Any]:
    if type(plan) is not dict:
        raise CausalFollowupRunnerError("protocol design plan is not an object")
    if (
        plan.get("schema") != schema
        or plan.get("version") != PLAN_VERSION
        or plan.get("cell_count") != expected_count
        or plan.get("plan_sha256") != expected_sha256
    ):
        raise CausalFollowupRunnerError(f"frozen plan identity changed for {schema}")
    cells = plan.get("cells")
    if (
        type(cells) is not list
        or len(cells) != expected_count
        or [cell.get("ordinal") for cell in cells] != list(range(expected_count))
    ):
        raise CausalFollowupRunnerError(f"frozen plan cell order changed for {schema}")
    body = dict(plan)
    body.pop("plan_sha256")
    if sha256_record(body) != expected_sha256:
        raise CausalFollowupRunnerError(
            f"frozen plan inner digest changed for {schema}"
        )
    for cell in cells:
        if type(cell) is not dict:
            raise CausalFollowupRunnerError("plan cell is not an object")
        cell_body = dict(cell)
        observed_cell_sha256 = cell_body.pop("cell_sha256", None)
        if observed_cell_sha256 != sha256_record(cell_body):
            raise CausalFollowupRunnerError("protocol cell digest changed")
    return plan


def _load_sealed_manifest_without_solver() -> dict[str, Any]:
    """Validate retained sealed bytes without launching the solver verifier."""

    try:
        manifest_raw, verification_raw = primary._validate_bundle_files()
    except primary.PrimaryShamOutcomeError as error:
        raise CausalFollowupRunnerError(str(error)) from error
    if sha256_bytes(manifest_raw) != primary.MANIFEST_FILE_SHA256:
        raise CausalFollowupRunnerError("sealed manifest file digest changed")
    verification = _parse_canonical(
        verification_raw,
        trailing_lf=False,
    )
    if (
        verification.get("verification_sha256") != primary.VERIFICATION_SHA256
        or verification.get("manifest_file_sha256") != primary.MANIFEST_FILE_SHA256
        or verification.get("manifest_sha256") != primary.MANIFEST_SHA256
        or verification.get("semantic_source_closure_sha256")
        != primary.PRODUCER_SOURCE_CLOSURE_SHA256
        or verification.get("status") != "pass"
        or verification.get("evidence_eligible") is not False
    ):
        raise CausalFollowupRunnerError(
            "sealed manifest verification receipt binding changed"
        )
    envelope = _parse_canonical(manifest_raw, trailing_lf=True)
    if (
        set(envelope) != {"manifest", "manifest_sha256", "manifest_sha256_scope"}
        or envelope["manifest_sha256"] != primary.MANIFEST_SHA256
        or sha256_record(envelope["manifest"]) != primary.MANIFEST_SHA256
        or envelope["manifest"]
        .get("registered_source", {})
        .get("semantic_source_closure_sha256")
        != primary.PRODUCER_SOURCE_CLOSURE_SHA256
    ):
        raise CausalFollowupRunnerError("sealed manifest envelope changed")
    return envelope


def load_causal_context(
    layout: RunnerLayout | None = None,
) -> dict[str, Any]:
    """Verify protocol v2, safe receipt/disclosure, plans, and manifest."""

    selected = _normalized_layout(layout)
    protocol_path = _fixed_artifact_path(
        selected.artifact_root,
        PROTOCOL_RELATIVE_PATH,
    )
    receipt_path = _fixed_artifact_path(
        selected.artifact_root,
        PROTOCOL_RECEIPT_RELATIVE_PATH,
    )
    disclosure_path = _fixed_artifact_path(
        selected.artifact_root,
        DISCLOSURE_RELATIVE_PATH,
    )
    protocol_raw = _read_regular(protocol_path)
    if sha256_bytes(protocol_raw) != PROTOCOL_FILE_SHA256:
        raise CausalFollowupRunnerError("causal protocol file digest changed")
    envelope = _parse_canonical(protocol_raw, trailing_lf=True)
    _require_exact_keys(
        envelope,
        {"protocol", "protocol_sha256", "protocol_sha256_scope"},
        context="causal protocol envelope",
    )
    protocol = envelope["protocol"]
    if (
        type(protocol) is not dict
        or protocol.get("schema") != PROTOCOL_SCHEMA
        or protocol.get("version") != PROTOCOL_VERSION
        or envelope["protocol_sha256"] != PROTOCOL_SHA256
        or sha256_record(protocol) != PROTOCOL_SHA256
        or envelope["protocol_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-protocol-field-v1"
    ):
        raise CausalFollowupRunnerError(
            "causal protocol identity or inner digest changed"
        )
    designs = protocol.get("designs")
    if type(designs) is not dict or set(designs) != {
        "legacy_main_optimizer_comparator",
        "masked_main_vs_sham_optimizer_intervention",
        "restricted_four_state_sham",
    }:
        raise CausalFollowupRunnerError("causal protocol design set changed")
    restricted = _verify_plan(
        designs["restricted_four_state_sham"],
        schema=("waferqeq.experiment017-primary-sham-restricted-four-state-plan"),
        expected_count=1120,
        expected_sha256=RESTRICTED_PLAN_SHA256,
    )
    masked = _verify_plan(
        designs["masked_main_vs_sham_optimizer_intervention"],
        schema=("waferqeq.experiment017-primary-sham-masked-route-intervention-plan"),
        expected_count=1120,
        expected_sha256=MASKED_PLAN_SHA256,
    )
    comparator = _verify_plan(
        designs["legacy_main_optimizer_comparator"],
        schema=("waferqeq.experiment017-primary-sham-legacy-main-comparator-plan"),
        expected_count=560,
        expected_sha256=COMPARATOR_PLAN_SHA256,
    )
    custody = protocol.get("custody_disclosure", {})
    retained = custody.get("prior_retained_campaign_a", {})
    provenance = custody.get(
        "scientific_outcome_values_inspected_before_protocol_freeze_provenance",
        {},
    )
    declaration_class = (
        "inherited-operator-declaration-from-v1-protocol-not-proven-by-"
        "disclosure-or-lifecycle-receipts"
    )
    if (
        restricted.get("state_order") != list(STATE_ORDER)
        or masked.get("condition_order") != ["main-A0", "sham-S0"]
        or comparator.get("matched_sham_enabled_plan_sha256")
        != CURRENT_SHAM_ENABLED_PLAN_SHA256
        or retained.get("disclosure_file_sha256") != DISCLOSURE_FILE_SHA256
        or retained.get("disclosure_record_sha256") != DISCLOSURE_RECORD_SHA256
        or retained.get("raw_lifecycle_receipts_read_by_v2_builder") is not False
        or retained.get("raw_outcome_shards_read_by_v2_builder") is not False
        or custody.get("scientific_outcome_values_inspected_before_protocol_freeze")
        is not False
        or provenance.get("evidence_class") != declaration_class
        or custody.get("strict_external_preregistration_claim_allowed") is not False
    ):
        raise CausalFollowupRunnerError(
            "causal plan ordering, counterpart, or privacy custody changed"
        )

    disclosure_raw = _read_regular(disclosure_path)
    if sha256_bytes(disclosure_raw) != DISCLOSURE_FILE_SHA256:
        raise CausalFollowupRunnerError("sanitized disclosure file digest changed")
    disclosure = _parse_canonical(disclosure_raw, trailing_lf=True)
    if disclosure.get("record_sha256") != DISCLOSURE_RECORD_SHA256 or disclosure.get(
        "record_sha256"
    ) != sha256_record(disclosure.get("record")):
        raise CausalFollowupRunnerError("sanitized disclosure record digest changed")

    verifier_raw = _read_regular(PROTOCOL_VERIFIER_PATH)
    if sha256_bytes(verifier_raw) != PROTOCOL_VERIFIER_SOURCE_SHA256:
        raise CausalFollowupRunnerError(
            "causal independent verifier source digest changed"
        )
    receipt_raw = _read_regular(receipt_path)
    if sha256_bytes(receipt_raw) != PROTOCOL_RECEIPT_FILE_SHA256:
        raise CausalFollowupRunnerError(
            "causal independent receipt file digest changed"
        )
    receipt = _parse_canonical(receipt_raw, trailing_lf=True)
    fresh_receipt = protocol_verifier.build_verification_candidate_bytes(
        protocol_verifier.ProtocolVerificationLayout(
            root=selected.artifact_root,
        )
    )
    if _read_regular(protocol_path) != protocol_raw:
        raise CausalFollowupRunnerError(
            "causal protocol changed during independent verification"
        )
    if fresh_receipt != receipt_raw:
        raise CausalFollowupRunnerError(
            "fresh causal verification differs from frozen receipt bytes"
        )
    receipt_record = receipt.get("record", {})
    receipt_checks = receipt_record.get("checks", {})
    receipt_custody = receipt_record.get("campaign_a_custody", {})
    if (
        receipt.get("record_sha256") != PROTOCOL_RECEIPT_RECORD_SHA256
        or receipt.get("record_sha256") != sha256_record(receipt_record)
        or receipt_record.get("version") != PROTOCOL_VERSION
        or receipt_record.get("protocol_file_sha256") != PROTOCOL_FILE_SHA256
        or receipt_record.get("protocol_sha256") != PROTOCOL_SHA256
        or receipt_record.get("restricted_plan_sha256") != RESTRICTED_PLAN_SHA256
        or receipt_record.get("masked_plan_sha256") != MASKED_PLAN_SHA256
        or receipt_record.get("comparator_plan_sha256") != COMPARATOR_PLAN_SHA256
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
        != declaration_class
    ):
        raise CausalFollowupRunnerError("causal independent receipt binding changed")

    manifest_envelope = _load_sealed_manifest_without_solver()
    try:
        current_plan = primary.build_execution_plan(manifest_envelope)
    except primary.PrimaryShamOutcomeError as error:
        raise CausalFollowupRunnerError(str(error)) from error
    if (
        current_plan.get("plan_sha256") != CURRENT_SHAM_ENABLED_PLAN_SHA256
        or current_plan.get("cell_count") != 560
    ):
        raise CausalFollowupRunnerError("matched sham-enabled current plan changed")
    for cell in comparator["cells"]:
        current = current_plan["cells"][cell["ordinal"]]
        if (
            cell["matched_sham_enabled_ordinal"] != current["ordinal"]
            or cell["matched_sham_enabled_plan_cell_sha256"]
            != current["plan_cell_sha256"]
            or cell["matched_sham_enabled_selected_context_sha256"]
            != current["selected_context_sha256"]
            or cell["matched_sham_enabled_candidate_neighborhood_sha256"]
            != current["candidate_neighborhood_sha256"]
        ):
            raise CausalFollowupRunnerError(
                "legacy comparator counterpart binding changed"
            )
    return {
        "current_plan": current_plan,
        "manifest_envelope": manifest_envelope,
        "protocol_envelope": envelope,
        "protocol_receipt": receipt,
    }


def _load_masked_preflight_receipt(
    layout: RunnerLayout | None = None,
) -> tuple[bytes, dict[str, Any]]:
    selected = _normalized_layout(layout)
    path = _fixed_artifact_path(
        selected.artifact_root,
        MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH,
    )
    raw = _read_regular(path)
    envelope = _parse_canonical(raw, trailing_lf=True)
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="masked execution preflight envelope",
    )
    record = _require_exact_keys(
        envelope["record"],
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
        },
        context="masked execution preflight record",
    )
    adapter = _require_exact_keys(
        record["adapter"],
        {
            "cell_count",
            "condition_counts",
            "move_arm_counts",
            "normalization",
            "ordered_spec_template_hashes",
            "spec_template_sequence_sha256",
            "spec_template_sequence_sha256_scope",
        },
        context="masked preflight adapter",
    )
    normalization = _require_exact_keys(
        adapter["normalization"],
        {
            "placeholder_name",
            "placeholder_sha256",
            "removed_field",
            "removed_field_count_per_template",
        },
        context="masked preflight normalization",
    )
    gate_identity = _require_exact_keys(
        record["gate_identity"],
        {"record", "sha256", "sha256_scope"},
        context="masked preflight gate identity",
    )
    protocol = _require_exact_keys(
        record["protocol"],
        {
            "file_sha256",
            "receipt_file_sha256",
            "sha256",
            "verifier_source_sha256",
        },
        context="masked preflight protocol binding",
    )
    source_binding = _require_exact_keys(
        record["source_binding"],
        {
            "file_count",
            "files",
            "primary_execution_source_file_count",
            "primary_execution_source_path_set_sha256",
            "schema",
            "source_binding_sha256",
            "source_binding_sha256_scope",
            "version",
        },
        context="masked preflight source binding",
    )
    templates = adapter["ordered_spec_template_hashes"]
    if type(templates) is not list or len(templates) != CELL_COUNTS[DESIGN_M]:
        raise CausalFollowupRunnerError("masked preflight template denominator changed")
    for ordinal, template in enumerate(templates):
        item = _require_exact_keys(
            template,
            {"ordinal", "plan_cell_sha256", "spec_template_sha256"},
            context=f"masked preflight template {ordinal}",
        )
        if item["ordinal"] != ordinal:
            raise CausalFollowupRunnerError("masked preflight template order changed")
    files = source_binding["files"]
    if type(files) is not list or source_binding["file_count"] != len(files):
        raise CausalFollowupRunnerError("masked preflight source denominator changed")
    for source in files:
        _require_exact_keys(
            source,
            {"byte_count", "path", "sha256"},
            context="masked preflight source file",
        )
    if [source["path"] for source in files] != sorted(
        source["path"] for source in files
    ) or len({source["path"] for source in files}) != len(files):
        raise CausalFollowupRunnerError(
            "masked preflight source order or uniqueness changed"
        )
    checks = _require_exact_keys(
        record["checks"],
        {
            "all_1120_frozen_cells_adapted",
            "campaign_a_sanitized_disclosure_pinned",
            "causal_protocol_and_receipt_pinned",
            "exact_gate_identity_bound_without_gate_execution",
            "no_causal_runner_or_protocol_builder_imported",
            "no_gate_instantiated_or_evaluated",
            "no_masked_producer_or_certifier_imported_or_called",
            "no_raw_campaign_a_receipt_or_shard_read",
            "no_solver_directly_imported_or_called",
            "only_runtime_execution_source_closure_field_removed",
            "ordered_normalized_spec_templates_hashed",
            "source_membership_and_bytes_bound",
        },
        context="masked preflight checks",
    )
    campaign_a_custody = _require_exact_keys(
        record["campaign_a_custody"],
        {
            "disclosure_file_sha256",
            "disclosure_record_sha256",
            "raw_lifecycle_receipt_read_count",
            "raw_outcome_shard_read_count",
            "redaction_pointer_count",
            "sanitized_disclosure_verified",
            "scientific_outcome_inspection_declaration_evidence_class",
        },
        context="masked preflight Campaign-A custody",
    )
    census = _require_exact_keys(
        record["execution_census"],
        {
            "certifier_invocation_count",
            "frozen_masked_outcome_count",
            "gate_evaluation_count",
            "gate_instantiation_count",
            "masked_producer_invocation_count",
            "solver_invocation_count",
        },
        context="masked preflight execution census",
    )
    nonclaims = _require_exact_keys(
        record["nonclaims"],
        {
            "authenticity_established_by_self_hash",
            "fabric_or_wse3_execution_verified",
            "frozen_masked_outcomes_observed",
            "runtime_execution_source_closure_frozen",
            "scientific_result_established",
        },
        context="masked preflight nonclaims",
    )
    _require_exact_keys(
        gate_identity["record"],
        {
            "cache_key",
            "candidate_solve_cap",
            "event_policy",
            "fixed_tree_solver",
            "objective_replay",
            "schema",
            "version",
        },
        context="masked preflight gate identity record",
    )
    if (
        envelope["record_sha256"] != sha256_record(record)
        or envelope["record_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-record-field-v1"
        or record["schema"] != MASKED_PREFLIGHT_SCHEMA
        or record["version"] != VERSION
        or record["status"]
        != "privacy-safe-outcome-blind-masked-execution-preflight-v2-verified"
        or record["masked_plan_sha256"] != MASKED_PLAN_SHA256
        or adapter["cell_count"] != CELL_COUNTS[DESIGN_M]
        or adapter["condition_counts"] != {"main-A0": 560, "sham-S0": 560}
        or adapter["move_arm_counts"] != {"A1": 560, "A2": 560}
        or normalization["placeholder_name"]
        != "all-zero-outcome-blind-execution-source-closure-placeholder-v2"
        or normalization["placeholder_sha256"]
        != MASKED_PREFLIGHT_CLOSURE_PLACEHOLDER_SHA256
        or normalization["removed_field"] != "execution_source_closure_sha256"
        or normalization["removed_field_count_per_template"] != 1
        or type(checks) is not dict
        or not checks
        or set(checks.values()) != {True}
        or campaign_a_custody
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
        or type(census) is not dict
        or not census
        or set(census.values()) != {0}
        or type(nonclaims) is not dict
        or not nonclaims
        or set(nonclaims.values()) != {False}
        or protocol
        != {
            "file_sha256": PROTOCOL_FILE_SHA256,
            "receipt_file_sha256": PROTOCOL_RECEIPT_FILE_SHA256,
            "sha256": PROTOCOL_SHA256,
            "verifier_source_sha256": PROTOCOL_VERIFIER_SOURCE_SHA256,
        }
        or gate_identity["sha256"] != exact_gate_identity_sha256()
        or gate_identity["sha256"] != sha256_record(gate_identity["record"])
        or source_binding["schema"] != MASKED_PREFLIGHT_SOURCE_SCHEMA
        or source_binding["version"] != VERSION
        or source_binding["source_binding_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-files-schema-and-version-v2"
        or source_binding["source_binding_sha256"]
        != sha256_record(
            {
                "files": files,
                "schema": MASKED_PREFLIGHT_SOURCE_SCHEMA,
                "version": VERSION,
            }
        )
    ):
        raise CausalFollowupRunnerError(
            "masked execution preflight binding or nonexecution boundary changed"
        )
    return raw, envelope


def verify_masked_execution_preflight(
    layout: RunnerLayout | None = None,
) -> dict[str, Any]:
    """Freshly reproduce and verify the retained privacy-safe M receipt."""

    selected = _normalized_layout(layout)
    retained_raw, retained = _load_masked_preflight_receipt(selected)
    fresh_raw = preflight.build_preflight_candidate_bytes(
        preflight.PreflightLayout(
            repository_root=selected.repository_root,
            artifact_root=selected.artifact_root,
        )
    )
    path = _fixed_artifact_path(
        selected.artifact_root,
        MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH,
    )
    if fresh_raw != retained_raw or _read_regular(path) != retained_raw:
        raise CausalFollowupRunnerError(
            "fresh masked execution preflight differs from frozen receipt bytes"
        )
    return {
        "receipt_file_sha256": sha256_bytes(retained_raw),
        "record": retained["record"],
        "record_sha256": retained["record_sha256"],
        "status": "masked-execution-preflight-v2-ready-outcomes-unobserved",
    }


def _verify_masked_spec_record_against_preflight(
    *,
    spec_record: object,
    ordinal: int,
) -> None:
    """Bind one serialized runtime spec to its outcome-blind template."""

    if type(ordinal) is not int or not 0 <= ordinal < CELL_COUNTS[DESIGN_M]:
        raise CausalFollowupRunnerError(
            "masked runtime spec ordinal is outside the frozen plan"
        )
    if type(spec_record) is not dict:
        raise CausalFollowupRunnerError("masked runtime spec record changed type")
    _raw, envelope = _load_masked_preflight_receipt()
    normalized = dict(spec_record)
    runtime_closure = normalized.pop("execution_source_closure_sha256", None)
    retained = envelope["record"]["adapter"]["ordered_spec_template_hashes"][ordinal]
    if (
        runtime_closure == MASKED_PREFLIGHT_CLOSURE_PLACEHOLDER_SHA256
        or type(runtime_closure) is not str
        or len(runtime_closure) != 64
        or retained["ordinal"] != ordinal
        or retained["plan_cell_sha256"] != normalized["plan_cell_sha256"]
        or retained["spec_template_sha256"] != sha256_record(normalized)
    ):
        raise CausalFollowupRunnerError(
            "runtime masked spec differs from its outcome-blind template"
        )


def _verify_runtime_masked_spec_against_preflight(
    *,
    spec: object,
    ordinal: int,
) -> None:
    """Bind one runtime-closure spec to its outcome-blind template."""

    _verify_masked_spec_record_against_preflight(
        spec_record=masked_spec_record(spec),
        ordinal=ordinal,
    )


def _execution_source_paths(
    layout: RunnerLayout | None = None,
) -> tuple[Path, ...]:
    selected = _normalized_layout(layout)
    try:
        paths = set(primary._execution_source_paths())
    except primary.PrimaryShamOutcomeError as error:
        raise CausalFollowupRunnerError(str(error)) from error
    paths.update(PINNED_MASKED_SOURCE_SHA256)
    paths.update(MASKED_FOCUSED_TEST_PATHS)
    paths.update(
        {
            RUNNER_PATH,
            _fixed_artifact_path(selected.artifact_root, PROTOCOL_RELATIVE_PATH),
            _fixed_artifact_path(
                selected.artifact_root,
                PROTOCOL_RECEIPT_RELATIVE_PATH,
            ),
            _fixed_artifact_path(selected.artifact_root, DISCLOSURE_RELATIVE_PATH),
            PROTOCOL_VERIFIER_PATH,
            MASKED_PREFLIGHT_VERIFIER_PATH,
            _fixed_artifact_path(
                selected.artifact_root,
                MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH,
            ),
        }
    )
    if any(path.is_symlink() or not path.is_file() for path in paths):
        raise CausalFollowupRunnerError(
            "causal execution source closure is incomplete or contains a symlink"
        )
    resolved = {path.resolve(strict=True) for path in paths}
    relative = [_relative_source_path(path, selected) for path in resolved]
    if len(relative) != len(set(relative)):
        raise CausalFollowupRunnerError(
            "causal execution closure has duplicate relative paths"
        )
    return tuple(
        sorted(resolved, key=lambda path: _relative_source_path(path, selected))
    )


def snapshot_execution_sources(
    masked_preflight: Mapping[str, Any] | None = None,
    layout: RunnerLayout | None = None,
) -> tuple[dict[str, Any], dict[Path, bytes]]:
    """Snapshot exact safe sources and deterministic runtime identity."""

    selected = _normalized_layout(layout)
    if masked_preflight is None:
        masked_preflight = verify_masked_execution_preflight(selected)
    paths = _execution_source_paths(selected)
    snapshot = {path: _read_regular(path) for path in paths}
    protocol_path = _fixed_artifact_path(
        selected.artifact_root,
        PROTOCOL_RELATIVE_PATH,
    ).resolve(strict=True)
    protocol_receipt_path = _fixed_artifact_path(
        selected.artifact_root,
        PROTOCOL_RECEIPT_RELATIVE_PATH,
    ).resolve(strict=True)
    disclosure_path = _fixed_artifact_path(
        selected.artifact_root,
        DISCLOSURE_RELATIVE_PATH,
    ).resolve(strict=True)
    pinned = {
        protocol_path: PROTOCOL_FILE_SHA256,
        protocol_receipt_path: PROTOCOL_RECEIPT_FILE_SHA256,
        disclosure_path: DISCLOSURE_FILE_SHA256,
        PROTOCOL_VERIFIER_PATH.resolve(): PROTOCOL_VERIFIER_SOURCE_SHA256,
        **{
            path.resolve(): digest
            for path, digest in PINNED_MASKED_SOURCE_SHA256.items()
        },
    }
    if any(
        sha256_bytes(snapshot[path]) != expected for path, expected in pinned.items()
    ):
        raise CausalFollowupRunnerError(
            "pinned causal execution input changed during snapshot"
        )
    files = [
        {
            "byte_count": len(snapshot[path]),
            "path": _relative_source_path(path, selected),
            "sha256": sha256_bytes(snapshot[path]),
        }
        for path in paths
    ]
    receipt_relative = MASKED_PREFLIGHT_RECEIPT_RELATIVE_PATH.as_posix()
    bound_files = [item for item in files if item["path"] != receipt_relative]
    if (
        type(masked_preflight) is not dict
        or masked_preflight.get("record", {}).get("source_binding", {}).get("files")
        != bound_files
        or not any(
            item["path"] == receipt_relative
            and item["sha256"] == masked_preflight.get("receipt_file_sha256")
            for item in files
        )
    ):
        raise CausalFollowupRunnerError(
            "runtime source snapshot differs from masked preflight binding"
        )
    try:
        environment = primary.runtime_environment_record()
    except primary.PrimaryShamOutcomeError as error:
        raise CausalFollowupRunnerError(str(error)) from error
    payload = {
        "files": files,
        "runtime_environment": environment,
    }
    closure = {
        "closure_sha256": sha256_record(payload),
        "closure_sha256_scope": (
            "sha256-of-canonical-causal-execution-source-files-and-"
            "runtime-environment-v2"
        ),
        "file_count": len(files),
        "files": files,
        "runtime_environment": environment,
    }
    return closure, snapshot


def _assert_execution_context_unchanged(
    snapshot: Mapping[Path, bytes],
    expected_environment: Mapping[str, Any],
    layout: RunnerLayout | None = None,
) -> None:
    selected = _normalized_layout(layout)
    if tuple(snapshot) != _execution_source_paths(selected):
        raise CausalFollowupRunnerError(
            "causal execution source closure membership changed"
        )
    changed = [
        _relative_source_path(path, selected)
        for path, original in snapshot.items()
        if _read_regular(path) != original
    ]
    if changed:
        raise CausalFollowupRunnerError(
            "causal execution source changed: " + ", ".join(changed)
        )
    try:
        observed = primary.runtime_environment_record()
    except primary.PrimaryShamOutcomeError as error:
        raise CausalFollowupRunnerError(str(error)) from error
    if observed != expected_environment:
        raise CausalFollowupRunnerError("causal execution runtime environment changed")


def _mode_plan(
    context: Mapping[str, Any],
    design_id: str,
) -> Mapping[str, Any]:
    protocol = context["protocol_envelope"]["protocol"]
    if design_id == DESIGN_L_NEW_SHAM:
        return context["current_plan"]
    return protocol["designs"][PROTOCOL_DESIGN_KEY[design_id]]


def dry_plan_summary(
    context: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
    masked_preflight: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Return an outcome-free summary of all exact execution modes."""

    if masked_preflight is None:
        masked_preflight = verify_masked_execution_preflight()
    modes = []
    for design_id in DESIGN_ORDER:
        plan = _mode_plan(context, design_id)
        modes.append(
            {
                "cell_count": CELL_COUNTS[design_id],
                "design_id": design_id,
                "execution_status": EXECUTION_STATUS[design_id],
                "plan_sha256": PLAN_SHA256[design_id],
                "protocol_design_key": PROTOCOL_DESIGN_KEY[design_id],
                "verified_plan_cell_count": len(plan["cells"]),
            }
        )
    return {
        "claim_boundary": CLAIM_BOUNDARY,
        "execution_modes": modes,
        "execution_source_closure": execution_closure,
        "masked_execution_readiness": {
            "execution_census": masked_preflight["record"]["execution_census"],
            "gate_identity_sha256": masked_preflight["record"]["gate_identity"][
                "sha256"
            ],
            "outcomes_observed": False,
            "receipt_file_sha256": masked_preflight["receipt_file_sha256"],
            "record_sha256": masked_preflight["record_sha256"],
            "source_binding_sha256": masked_preflight["record"]["source_binding"][
                "source_binding_sha256"
            ],
            "status": masked_preflight["status"],
            "validated_spec_template_count": masked_preflight["record"]["adapter"][
                "cell_count"
            ],
        },
        "pair_custody": PAIR_CUSTODY,
        "protocol_file_sha256": PROTOCOL_FILE_SHA256,
        "protocol_sha256": PROTOCOL_SHA256,
        "status": "causal-followup-dry-plan-verified",
    }


def _select_ordinals(
    *,
    ordinal: int | None,
    start_ordinal: int | None,
    end_ordinal: int | None,
    cell_count: int,
) -> tuple[int, ...]:
    if ordinal is not None:
        if start_ordinal is not None or end_ordinal is not None:
            raise CausalFollowupRunnerError("--ordinal cannot be combined with a range")
        selected = (ordinal,)
    else:
        if start_ordinal is None or end_ordinal is None:
            raise CausalFollowupRunnerError(
                "run requires --ordinal or both bounded range endpoints"
            )
        if end_ordinal < start_ordinal:
            raise CausalFollowupRunnerError("ordinal range is reversed")
        selected = tuple(range(start_ordinal, end_ordinal + 1))
    if (
        not selected
        or len(selected) > MAX_CELLS_PER_INVOCATION
        or any(type(item) is not int for item in selected)
        or min(selected) < 0
        or max(selected) >= cell_count
    ):
        raise CausalFollowupRunnerError(
            "selection must contain 1-16 ordinals within the chosen design"
        )
    return selected


def _pe(width: int, coordinate: tuple[int, int]) -> int:
    return coordinate[1] * width + coordinate[0]


def _tree_record(
    *,
    width: int,
    value_id: int,
    source: tuple[int, int],
    directions: Sequence[str],
) -> dict[str, Any]:
    current = source
    edges: list[list[int]] = []
    delta = {"D": (0, -1), "W": (-1, 0)}
    for direction in directions:
        if direction not in delta:
            raise CausalFollowupRunnerError("unknown route direction")
        dx, dy = delta[direction]
        following = (current[0] + dx, current[1] + dy)
        if following[0] < 0 or following[1] < 0:
            raise CausalFollowupRunnerError("derived route leaves the mesh")
        edges.append([_pe(width, current), _pe(width, following)])
        current = following
    if current != (0, 0):
        raise CausalFollowupRunnerError("derived route does not reach the consumer")
    root = _pe(width, source)
    return {
        "edges": sorted(edges),
        "root_pe": root,
        "terminal_pes": sorted([0, root]),
        "value_id": value_id,
    }


def _member_tree_records(
    member: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    parameters = member["parameters"]
    a = parameters["a"]
    b = parameters["b"]
    c = parameters["c"]
    width = a + b + 1
    k = a - (0 if a == 1 else max(1, a - c + 1))
    r = a - k
    trees = {
        "I0": _tree_record(
            width=width,
            value_id=0,
            source=(a, c),
            directions=["D"] * c + ["W"] * a,
        ),
        "I1": _tree_record(
            width=width,
            value_id=1,
            source=(a + b, c),
            directions=["D"] * c + ["W"] * (a + b),
        ),
        "S0": _tree_record(
            width=width,
            value_id=0,
            source=(a, c),
            directions=(["W"] * r + ["D"] * (c - k) + ["W"] * k + ["D"] * k),
        ),
        "A0": _tree_record(
            width=width,
            value_id=0,
            source=(a, c),
            directions=["W"] * a + ["D"] * c,
        ),
        "A1": _tree_record(
            width=width,
            value_id=1,
            source=(a + b, c),
            directions=["W"] * (a + b) + ["D"] * c,
        ),
    }
    if (
        trees["S0"] != member["role0_A0"]["tree"]
        or trees["A1"] != member["role1_A1"]["tree"]
    ):
        raise CausalFollowupRunnerError(
            "independently derived sham trees differ from sealed manifest"
        )
    return trees


def _state_tree_records(
    trees: Mapping[str, Mapping[str, Any]],
    state: str,
) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    if state == "II":
        return trees["I0"], trees["I1"]
    if state == "S0I1":
        return trees["S0"], trees["I1"]
    if state == "I0A1":
        return trees["I0"], trees["A1"]
    if state == "S0A1":
        return trees["S0"], trees["A1"]
    raise CausalFollowupRunnerError("unknown restricted sham state")


def _failure_record(error: Exception, phase: str) -> dict[str, str]:
    try:
        return primary._failure_record(error, phase)
    except primary.PrimaryShamOutcomeError as nested:
        raise CausalFollowupRunnerError(str(nested)) from nested


def _retained_failure(error: Exception, phase: str) -> dict[str, str]:
    try:
        return primary._retained_stage_failure(error, phase)
    except primary.PrimaryShamOutcomeError as nested:
        raise CausalFollowupRunnerError(str(nested)) from nested


def _execute_restricted_cell(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    _execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    stages = {stage: "not-attempted" for stage in S_STAGE_ORDER}
    failures: list[dict[str, str]] = []
    result_record: dict[str, Any] | None = None
    schedule: dict[str, Any] | None = None
    objective: dict[str, Any] | None = None
    phase = S_STAGE_ORDER[0]
    try:
        member = manifest["member_records"][cell["member_index"]]
        payload = member["payload_records"][cell["payload_index"]]
        resolution = payload["initial_candidate_resolutions"][cell["capacity_index"]]
        registered = {
            item["member_id"]: item
            for item in primary.base.CONTRACT.REGISTRY["members"]
        }[cell["member_id"]]
        if (
            member["member_id"] != cell["member_id"]
            or member["parameters"] != cell["parameters"]
            or registered["parameters"] != cell["parameters"]
            or payload["payload_words"] != cell["payload_words"]
            or payload["workload_sha256"] != cell["workload_sha256"]
            or resolution["capacity_factor"] != cell["capacity_factor"]
            or resolution["capacity_id"] != cell["capacity_id"]
            or member["geometry_record_sha256"] != cell["geometry_record_sha256"]
        ):
            raise CausalFollowupRunnerError(
                "restricted cell differs from sealed manifest context"
            )
        stages[phase] = "passed"

        phase = S_STAGE_ORDER[1]
        tree_records = _member_tree_records(member)
        selected_records = _state_tree_records(
            tree_records,
            cell["sham_state"],
        )
        trees = tuple(primary._tree_from_record(item) for item in selected_records)
        workload = primary.base.build_workload(
            registered,
            cell["payload_words"],
        )
        profile = primary.base.build_profile(
            registered,
            cell["payload_words"],
            cell["capacity_factor"],
        )
        if (
            workload_sha256(workload) != cell["workload_sha256"]
            or abstract_profile_sha256(profile)
            != resolution["initial_fixed_ii"]["abstract_profile_sha256"]
            or fixed_tree_sha256(workload, trees) != cell["sham_fixed_tree_sha256"]
            or cell["sham_state"] != STATE_ORDER[cell["state_index"]]
        ):
            raise CausalFollowupRunnerError(
                "restricted fixed-tree reconstruction changed"
            )
        stages[phase] = "passed"
    except Exception as error:
        detail = _failure_record(error, phase)
        raise CausalFollowupRunnerError(
            "campaign-fatal restricted integrity/reconstruction failure at "
            f"{phase}: {detail['exception_type']}: "
            f"{detail['exception_message']}"
        ) from error

    phase = S_STAGE_ORDER[2]
    try:
        limits = {
            "max_epoch_action_combinations": 2_000_000,
            "max_events": 16,
            "max_layer_states": 250_000,
            "max_slot_subsets_per_state": 1_000_000,
        }
        solved = solve_fixed_tree_lexicographic_exhaustive(
            workload,
            trees,
            profile,
            options=FixedTreeExhaustiveOptions(**limits),
        )
        result_record = exhaustive_lexicographic_result_record(solved)
        stages[phase] = "passed"
    except Exception as error:
        stages[phase] = "failed"
        failures.append(_retained_failure(error, phase))
        return {
            "all_stages_passed": False,
            "cap_status": None,
            "failures": failures,
            "fixed_tree_result": None,
            "fixed_tree_result_sha256": None,
            "objective": None,
            "objective_sha256": None,
            "schedule": None,
            "schedule_sha256": None,
            "stage_statuses": stages,
            "status": "failed",
        }

    phase = S_STAGE_ORDER[3]
    if solved.status != "optimal":
        stages[phase] = "failed"
        status_error = RuntimeError(
            f"retained fixed-tree terminal status: {solved.status}; "
            f"reason={solved.capped_reason!r}"
        )
        failures.append(_failure_record(status_error, phase))
        return {
            "all_stages_passed": False,
            "cap_status": {
                "capped": solved.status == "capped",
                "capped_reason": solved.capped_reason,
                "solver_status": solved.status,
            },
            "failures": failures,
            "fixed_tree_result": result_record,
            "fixed_tree_result_sha256": (
                exhaustive_lexicographic_result_sha256(solved)
            ),
            "objective": None,
            "objective_sha256": None,
            "schedule": None,
            "schedule_sha256": None,
            "stage_statuses": stages,
            "status": ("censored" if solved.status == "capped" else "inconclusive"),
        }
    try:
        if solved.schedule is None or solved.verification is None:
            raise CausalFollowupRunnerError(
                "optimal fixed-tree result lacks schedule or verification"
            )
        evaluated = evaluate_a2_objective(solved.schedule, profile=profile)
        if evaluated.verification != solved.verification:
            raise CausalFollowupRunnerError(
                "independent schedule verification differs from solver"
            )
        schedule = schedule_record(solved.schedule)
        objective = objective_record(evaluated.objective)
        stages[phase] = "passed"
    except Exception as error:
        stages[phase] = "failed"
        failures.append(_retained_failure(error, phase))
        return {
            "all_stages_passed": False,
            "cap_status": {
                "capped": False,
                "capped_reason": None,
                "solver_status": solved.status,
            },
            "failures": failures,
            "fixed_tree_result": result_record,
            "fixed_tree_result_sha256": (
                exhaustive_lexicographic_result_sha256(solved)
            ),
            "objective": None,
            "objective_sha256": None,
            "schedule": None,
            "schedule_sha256": None,
            "stage_statuses": stages,
            "status": "failed",
        }

    phase = S_STAGE_ORDER[4]
    try:
        prediction = cell["structural_sham_prediction"]
        observed = {
            name: getattr(evaluated.objective, name) for name in SCIENTIFIC_FIELDS
        }
        expected = {name: prediction[name] for name in SCIENTIFIC_FIELDS}
        if (
            observed != expected
            or prediction["occupied_epochs_prediction_status"]
            != "closed-form-fixed-route-prediction-R"
        ):
            raise CausalFollowupRunnerError(
                "fixed-state outcome differs from frozen structural prediction"
            )
        stages[phase] = "passed"
    except Exception as error:
        stages[phase] = "failed"
        failures.append(_retained_failure(error, phase))

    all_passed = not failures and set(stages.values()) == {"passed"}
    return {
        "all_stages_passed": all_passed,
        "cap_status": {
            "capped": False,
            "capped_reason": None,
            "solver_status": solved.status,
        },
        "failures": failures,
        "fixed_tree_result": result_record,
        "fixed_tree_result_sha256": (exhaustive_lexicographic_result_sha256(solved)),
        "objective": objective,
        "objective_sha256": objective_sha256(evaluated.objective),
        "schedule": schedule,
        "schedule_sha256": schedule_sha256(solved.schedule),
        "stage_statuses": stages,
        "status": "completed" if all_passed else "failed",
    }


def _legacy_options(
    context: Mapping[str, Any],
) -> A2JointDevelopmentOptions:
    options = A2JointDevelopmentOptions(
        max_candidate_solves=context["max_candidate_solves"],
        max_descent_steps=context["max_descent_steps"],
        max_values_per_move=context["max_values_per_move"],
        exhaustive_options=FixedTreeExhaustiveOptions(
            **context["fixed_tree_solver_options"]
        ),
    )
    if (
        candidate_neighborhood_sha256(options.max_values_per_move)
        != context["legacy_candidate_neighborhood_sha256"]
    ):
        raise CausalFollowupRunnerError("legacy candidate neighborhood digest changed")
    return options


def _execute_legacy_cell(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    member, payload, resolution, arm = primary._selected_context(
        manifest,
        {
            "arm_index": cell["arm_index"],
            "capacity_index": cell["capacity_index"],
            "member_index": cell["member_index"],
            "payload_index": cell["payload_index"],
        },
    )
    context = cell["legacy_main_context"]
    if (
        sha256_record(context) != cell["legacy_main_context_sha256"]
        or context["candidate_policy"]
        != ("complete-current-legacy-neighborhood-with-zero-explicit-portfolio-entries")
        or context["member_id"] != member["member_id"]
        or context["workload_sha256"] != payload["workload_sha256"]
        or context["initial_schedule_sha256"]
        != resolution["initial_fixed_ii"]["initial_schedule_sha256"]
        or context["initial_fixed_tree_sha256"]
        != resolution["initial_fixed_ii"]["fixed_tree_sha256"]
        or context["development_scope_sha256"]
        != resolution["initial_fixed_ii"]["development_scope_sha256"]
        or context["initial_abstract_profile_sha256"]
        != resolution["initial_fixed_ii"]["abstract_profile_sha256"]
        or context["arm_id"] != arm["arm_id"]
    ):
        raise CausalFollowupRunnerError(
            "legacy-only context differs from sealed manifest"
        )
    options = _legacy_options(context)
    return _execute_optimizer_cell(
        manifest,
        cell,
        execution_closure,
        options=options,
        expected_portfolio_sha256=None,
        provenance_name="causal-legacy-only-plan-cell",
    )


def _execute_new_sham_cell(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    return primary._execute_cell(manifest, cell, execution_closure)


def _execute_optimizer_cell(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
    *,
    options: A2JointDevelopmentOptions,
    expected_portfolio_sha256: str | None,
    provenance_name: str,
) -> dict[str, Any]:
    with primary._deterministic_scipy_milp():
        return _execute_optimizer_cell_body(
            manifest,
            cell,
            execution_closure,
            options=options,
            expected_portfolio_sha256=expected_portfolio_sha256,
            provenance_name=provenance_name,
        )


def _execute_optimizer_cell_body(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
    *,
    options: A2JointDevelopmentOptions,
    expected_portfolio_sha256: str | None,
    provenance_name: str,
) -> dict[str, Any]:
    member_record = manifest["member_records"][cell["member_index"]]
    payload = member_record["payload_records"][cell["payload_index"]]
    resolution = payload["initial_candidate_resolutions"][cell["capacity_index"]]
    stages = {stage: "not-attempted" for stage in OPTIMIZER_STAGE_ORDER}
    failures: list[dict[str, str]] = []
    optimizer_record: dict[str, Any] | None = None
    certificate_record: dict[str, Any] | None = None
    device_record: dict[str, Any] | None = None
    final_schedule_record: dict[str, Any] | None = None
    final_schedule_digest: str | None = None

    phase = OPTIMIZER_STAGE_ORDER[0]
    try:
        registered = {
            item["member_id"]: item
            for item in primary.base.CONTRACT.REGISTRY["members"]
        }[cell["member_id"]]
        if (
            registered["parameters"] != cell["parameters"]
            or member_record["member_id"] != cell["member_id"]
            or payload["payload_words"] != cell["payload_words"]
            or resolution["capacity_factor"] != cell["capacity_factor"]
        ):
            raise CausalFollowupRunnerError(
                "optimizer cell differs from registered source"
            )
        stages[phase] = "passed"

        phase = OPTIMIZER_STAGE_ORDER[1]
        profile, solved, _initial_objective = primary.base._solve_initial(
            registered,
            payload_words=cell["payload_words"],
            capacity_factor=cell["capacity_factor"],
        )
        if solved.schedule is None or solved.status != "optimal":
            raise CausalFollowupRunnerError(
                f"initial fixed-tree status is {solved.status!r}"
            )
        initial_schedule = solved.schedule
        scope = primary.base._development_scope(initial_schedule, profile)
        context = cell["legacy_main_context"]
        observed_initial = {
            "abstract_profile_sha256": abstract_profile_sha256(profile),
            "development_scope_sha256": scope.scope_sha256,
            "fixed_tree_sha256": fixed_tree_sha256(
                initial_schedule.workload,
                initial_schedule.trees,
            ),
            "initial_schedule_sha256": schedule_sha256(initial_schedule),
            "workload_sha256": workload_sha256(initial_schedule.workload),
        }
        expected_initial = {
            "abstract_profile_sha256": context["initial_abstract_profile_sha256"],
            "development_scope_sha256": context["development_scope_sha256"],
            "fixed_tree_sha256": context["initial_fixed_tree_sha256"],
            "initial_schedule_sha256": context["initial_schedule_sha256"],
            "workload_sha256": context["workload_sha256"],
        }
        if observed_initial != expected_initial:
            raise CausalFollowupRunnerError(
                "reconstructed optimizer initial context changed"
            )
        stages[phase] = "passed"

        phase = OPTIMIZER_STAGE_ORDER[2]
        result = primary.optimize_development_joint_tree_pack_epoch(
            initial_schedule,
            profile=profile,
            development_scope=scope,
            options=options,
        )
        optimizer_record = {
            "budget_censored": result.stop_reason == "candidate-solve-cap",
            "candidate_attempt_count": len(result.trials),
            "candidate_solve_count": result.candidate_solve_count,
            "result": primary.a2_joint_result_record(result),
            "result_sha256": primary.a2_joint_result_sha256(result),
            "stop_reason": result.stop_reason,
            "trial_disposition_counts": dict(
                sorted(Counter(item.disposition for item in result.trials).items())
            ),
            "trial_solver_status_counts": dict(
                sorted(
                    Counter(item.solver_result.status for item in result.trials).items()
                )
            ),
        }
        final_schedule_record = schedule_record(result.final_schedule)
        final_schedule_digest = schedule_sha256(result.final_schedule)
        stages[phase] = "passed"
    except Exception as error:
        if phase in OPTIMIZER_STAGE_ORDER[:2]:
            detail = _failure_record(error, phase)
            raise CausalFollowupRunnerError(
                "campaign-fatal optimizer integrity/reconstruction failure at "
                f"{phase}: {detail['exception_type']}: "
                f"{detail['exception_message']}"
            ) from error
        stages[phase] = "failed"
        failures.append(_retained_failure(error, phase))
        return {
            "all_stages_passed": False,
            "certificate": None,
            "certificate_record_sha256": None,
            "device_structural_lowering": None,
            "failures": failures,
            "final_schedule": None,
            "final_schedule_sha256": None,
            "optimizer": None,
            "stage_statuses": stages,
            "status": "failed",
        }

    phase = OPTIMIZER_STAGE_ORDER[3]
    try:
        certificate = primary.certify_development_joint_result(
            result,
            profile=profile,
            development_scope=scope,
            expected_explicit_candidate_portfolio_sha256=(expected_portfolio_sha256),
        )
        certificate_record = primary._certificate_record(certificate)
        stages[phase] = "passed"
    except Exception as error:
        stages[phase] = "failed"
        failures.append(_retained_failure(error, phase))

    phase = OPTIMIZER_STAGE_ORDER[4]
    support = None
    device = None
    try:
        support = primary.synthetic_device.build_development_synthetic_device_support(
            result.final_schedule.workload.mesh
        )
        provenance = tuple(
            sorted(
                (
                    primary.NamedDigest(
                        "execution-source-closure",
                        execution_closure["closure_sha256"],
                    ),
                    primary.NamedDigest(
                        "optimizer-result",
                        optimizer_record["result_sha256"],
                    ),
                    primary.NamedDigest(
                        provenance_name,
                        cell["cell_sha256"],
                    ),
                ),
                key=lambda item: item.name,
            )
        )
        device = primary.lower_schedule_structure(
            result.final_schedule,
            abstract_profile=profile,
            device_profile=support.device_profile,
            image_contract=support.image_contract,
            plan=support.lowering_plan,
            provenance_digests=provenance,
        )
        device_record = {
            "device_schedule": primary.device_schedule_record(device),
            "device_schedule_sha256": primary.device_schedule_sha256(device),
            "support_nonclaims": list(support.nonclaims),
            "support_scope": support.scope,
            "verification_report": None,
        }
        stages[phase] = "passed"
    except Exception as error:
        stages[phase] = "failed"
        failures.append(_retained_failure(error, phase))

    if stages[OPTIMIZER_STAGE_ORDER[4]] == "passed":
        assert support is not None
        assert device is not None
        phase = OPTIMIZER_STAGE_ORDER[5]
        try:
            report = primary.verify_device_schedule(
                device,
                logical_schedule=result.final_schedule,
                abstract_profile=profile,
                device_profile=support.device_profile,
                image_contract=support.image_contract,
                allow_synthetic_test_fixture=True,
            )
            if (
                report.scope
                != primary.synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
                or report.compiler_receipt_verified is not False
                or report.image_binding_verified is not False
                or report.simulator_launch_eligible is not False
                or support.evidence_eligible is not False
            ):
                raise CausalFollowupRunnerError(
                    "synthetic verification crossed its claim boundary"
                )
            assert device_record is not None
            device_record["verification_report"] = primary._plain(report)
            stages[phase] = "passed"
        except Exception as error:
            stages[phase] = "failed"
            failures.append(_retained_failure(error, phase))

    all_passed = not failures and set(stages.values()) == {"passed"}
    return {
        "all_stages_passed": all_passed,
        "certificate": certificate_record,
        "certificate_record_sha256": (
            sha256_record(certificate_record)
            if certificate_record is not None
            else None
        ),
        "device_structural_lowering": device_record,
        "failures": failures,
        "final_schedule": final_schedule_record,
        "final_schedule_sha256": final_schedule_digest,
        "optimizer": optimizer_record,
        "stage_statuses": stages,
        "status": "completed" if all_passed else "failed",
    }


def _masked_campaign_fatal(
    error: Exception,
    *,
    phase: str,
    boundary: str,
) -> CausalFollowupRunnerError:
    detail = _failure_record(error, phase)
    return CausalFollowupRunnerError(
        f"campaign-fatal masked {boundary} failure at {phase}: "
        f"{detail['exception_type']}: {detail['exception_message']}"
    )


def _masked_failed_outcome(
    *,
    stages: Mapping[str, str],
    failures: Sequence[Mapping[str, str]],
    optimizer_record: Mapping[str, Any] | None,
) -> dict[str, Any]:
    return {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [dict(item) for item in failures],
        "final_schedule": None,
        "final_schedule_sha256": None,
        "optimizer": (dict(optimizer_record) if optimizer_record is not None else None),
        "stage_statuses": dict(stages),
        "status": "failed",
    }


def _execute_masked_cell(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    """Execute one exact M cell under deterministic solve controls."""

    with primary._deterministic_scipy_milp():
        return _execute_masked_cell_body(
            manifest,
            cell,
            execution_closure,
        )


def _execute_masked_cell_body(
    manifest: Mapping[str, Any],
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    stages = {stage: "not-attempted" for stage in M_STAGE_ORDER}
    failures: list[dict[str, str]] = []
    optimizer_record: dict[str, Any] | None = None
    certificate_record: dict[str, Any] | None = None
    device_record: dict[str, Any] | None = None
    final_schedule_record: dict[str, Any] | None = None
    final_schedule_digest: str | None = None

    phase = M_STAGE_ORDER[0]
    try:
        member_record, payload, resolution, arm = primary._selected_context(
            manifest,
            cell,
        )
        registered = {
            item["member_id"]: item
            for item in primary.base.CONTRACT.REGISTRY["members"]
        }[cell["member_id"]]
        if (
            registered["parameters"] != cell["parameters"]
            or registered["confirmatory_core_member"]
            is not cell["confirmatory_core_member"]
            or member_record["member_id"] != cell["member_id"]
            or member_record["parameters"] != cell["parameters"]
            or member_record["registry_ordinal"] != cell["registry_ordinal"]
            or member_record["confirmatory_core_member"]
            is not cell["confirmatory_core_member"]
            or member_record["expected_resolution_class"]
            != cell["production_resolution_stratum"]
            or payload["payload_words"] != cell["payload_words"]
            or resolution["capacity_factor"] != cell["capacity_factor"]
            or arm["arm_id"] != cell["arm_id"]
        ):
            raise CausalFollowupRunnerError(
                "masked cell differs from registered or sealed source"
            )
        gate_identity_digest = exact_gate_identity_sha256()
        spec = adapt_frozen_masked_cell(
            cell=dict(cell),
            protocol_file_sha256=PROTOCOL_FILE_SHA256,
            protocol_sha256=PROTOCOL_SHA256,
            masked_plan_sha256=MASKED_PLAN_SHA256,
            execution_source_closure_sha256=(execution_closure["closure_sha256"]),
            gate_identity_sha256=gate_identity_digest,
        )
        _verify_runtime_masked_spec_against_preflight(
            spec=spec,
            ordinal=cell["ordinal"],
        )
        expected_spec_digest = masked_spec_sha256(spec)
        spec_record = masked_spec_record(spec)
        trees = _member_tree_records(member_record)
        role0_name = "A0" if spec.condition == "main-A0" else "S0"
        if (
            masked_tree_record(spec.role0_target_tree) != trees[role0_name]
            or masked_tree_record(spec.role1_target_tree) != trees["A1"]
        ):
            raise CausalFollowupRunnerError(
                "masked target trees differ from independent derivation"
            )
        optimizer_record = {
            "budget_censored": False,
            "candidate_attempt_count": None,
            "candidate_solve_count": None,
            "censor_reason": None,
            "descent_step_count": None,
            "final_state": None,
            "gate_audit_sha256": None,
            "gate_identity_sha256": gate_identity_digest,
            "masked_spec": spec_record,
            "masked_spec_sha256": expected_spec_digest,
            "result": None,
            "result_sha256": None,
            "stop_reason": None,
            "trial_disposition_counts": None,
            "trial_solver_status_counts": None,
        }
        stages[phase] = "passed"
    except Exception as error:
        raise _masked_campaign_fatal(
            error,
            phase=phase,
            boundary="registration/spec/preflight",
        ) from error

    phase = M_STAGE_ORDER[1]
    try:
        profile, solved, _initial_objective = primary.base._solve_initial(
            registered,
            payload_words=cell["payload_words"],
            capacity_factor=cell["capacity_factor"],
        )
        if solved.schedule is None or solved.status != "optimal":
            raise CausalFollowupRunnerError(
                f"initial fixed-tree status is {solved.status!r}"
            )
        initial_schedule = solved.schedule
        scope = primary.base._development_scope(initial_schedule, profile)
        observed_initial = {
            "abstract_profile_sha256": abstract_profile_sha256(profile),
            "development_scope_sha256": scope.scope_sha256,
            "fixed_tree_sha256": fixed_tree_sha256(
                initial_schedule.workload,
                initial_schedule.trees,
            ),
            "initial_schedule_sha256": schedule_sha256(initial_schedule),
            "workload_sha256": workload_sha256(initial_schedule.workload),
        }
        expected_initial = {
            "abstract_profile_sha256": spec.initial_abstract_profile_sha256,
            "development_scope_sha256": spec.development_scope_sha256,
            "fixed_tree_sha256": spec.initial_fixed_tree_sha256,
            "initial_schedule_sha256": spec.initial_schedule_sha256,
            "workload_sha256": spec.workload_sha256,
        }
        manifest_initial = resolution["initial_fixed_ii"]
        expected_manifest_initial = {
            "abstract_profile_sha256": manifest_initial["abstract_profile_sha256"],
            "development_scope_sha256": manifest_initial["development_scope_sha256"],
            "fixed_tree_sha256": manifest_initial["fixed_tree_sha256"],
            "initial_schedule_sha256": manifest_initial["initial_schedule_sha256"],
            "workload_sha256": payload["workload_sha256"],
        }
        if (
            observed_initial != expected_initial
            or observed_initial != expected_manifest_initial
            or [masked_tree_record(tree) for tree in initial_schedule.trees]
            != [trees["I0"], trees["I1"]]
        ):
            raise CausalFollowupRunnerError(
                "reconstructed masked II context differs from frozen sources"
            )
        stages[phase] = "passed"
    except Exception as error:
        raise _masked_campaign_fatal(
            error,
            phase=phase,
            boundary="initial-context",
        ) from error

    phase = M_STAGE_ORDER[2]
    try:
        gate = Experiment017ExactMaskedGate(
            initial_schedule=initial_schedule,
            profile=profile,
            spec=spec,
        )
        result = optimize_experiment017_masked(
            initial_schedule,
            spec=spec,
            gate=gate,
        )
        result_record = masked_result_record(result)
        result_digest = masked_result_sha256(result)
        budget_censored = result.stop_reason in MASKED_CENSOR_REASONS
        optimizer_record.update(
            {
                "budget_censored": budget_censored,
                "candidate_attempt_count": len(result.trials),
                "candidate_solve_count": result.candidate_solve_count,
                "censor_reason": (result.stop_reason if budget_censored else None),
                "descent_step_count": len(result.descent_steps),
                "final_state": result.final_state,
                "gate_audit_sha256": result.gate_audit_sha256,
                "result": result_record,
                "result_sha256": result_digest,
                "stop_reason": result.stop_reason,
                "trial_disposition_counts": dict(
                    sorted(Counter(item.disposition for item in result.trials).items())
                ),
                "trial_solver_status_counts": dict(
                    sorted(
                        Counter(item.outcome.status for item in result.trials).items()
                    )
                ),
            }
        )
        final_schedule_record = schedule_record(result.final_schedule)
        final_schedule_digest = schedule_sha256(result.final_schedule)
        stages[phase] = "passed"
    except (
        Experiment017MaskedContractError,
        Experiment017MaskedExactGateError,
        Experiment017MaskedOptimizerError,
    ) as error:
        raise _masked_campaign_fatal(
            error,
            phase=phase,
            boundary="contract/gate-audit",
        ) from error
    except primary.CAMPAIGN_FATAL_RUNTIME_EXCEPTIONS as error:
        raise _masked_campaign_fatal(
            error,
            phase=phase,
            boundary="infrastructure",
        ) from error
    except primary.FixedTreeMilpError as error:
        stages[phase] = "failed"
        failures.append(_failure_record(error, phase))
        return _masked_failed_outcome(
            stages=stages,
            failures=failures,
            optimizer_record=optimizer_record,
        )
    except Exception as error:
        raise _masked_campaign_fatal(
            error,
            phase=phase,
            boundary="ambiguous-producer",
        ) from error

    phase = M_STAGE_ORDER[3]
    try:
        certificate = certify_experiment017_masked_result(
            result,
            profile=profile,
            expected_spec_sha256=expected_spec_digest,
            expected_execution_source_closure_sha256=(
                execution_closure["closure_sha256"]
            ),
            expected_gate_identity_sha256=gate_identity_digest,
        )
        certificate_record = masked_certificate_record(certificate)
        certificate_digest = masked_certificate_sha256(certificate)
        if (
            certificate.result_sha256 != result_digest
            or certificate.spec_sha256 != expected_spec_digest
            or certificate.execution_source_closure_sha256
            != execution_closure["closure_sha256"]
            or certificate.gate_identity_sha256 != gate_identity_digest
            or certificate_digest != sha256_record(certificate_record)
        ):
            raise Experiment017MaskedCertificationError(
                "masked certificate differs from external execution bindings"
            )
        stages[phase] = "passed"
    except Exception as error:
        raise _masked_campaign_fatal(
            error,
            phase=phase,
            boundary="independent-certificate",
        ) from error

    phase = M_STAGE_ORDER[4]
    support = None
    device = None
    try:
        support = primary.synthetic_device.build_development_synthetic_device_support(
            result.final_schedule.workload.mesh
        )
        provenance = tuple(
            sorted(
                (
                    primary.NamedDigest(
                        "execution-source-closure",
                        execution_closure["closure_sha256"],
                    ),
                    primary.NamedDigest(
                        "masked-certificate",
                        certificate_digest,
                    ),
                    primary.NamedDigest(
                        "masked-plan-cell",
                        cell["cell_sha256"],
                    ),
                    primary.NamedDigest(
                        "masked-result",
                        result_digest,
                    ),
                ),
                key=lambda item: item.name,
            )
        )
        device = primary.lower_schedule_structure(
            result.final_schedule,
            abstract_profile=profile,
            device_profile=support.device_profile,
            image_contract=support.image_contract,
            plan=support.lowering_plan,
            provenance_digests=provenance,
        )
        device_record = {
            "device_schedule": primary.device_schedule_record(device),
            "device_schedule_sha256": primary.device_schedule_sha256(device),
            "support_nonclaims": list(support.nonclaims),
            "support_scope": support.scope,
            "verification_report": None,
        }
        stages[phase] = "passed"
    except Exception as error:
        stages[phase] = "failed"
        failures.append(_retained_failure(error, phase))

    if stages[M_STAGE_ORDER[4]] == "passed":
        assert support is not None
        assert device is not None
        phase = M_STAGE_ORDER[5]
        try:
            report = primary.verify_device_schedule(
                device,
                logical_schedule=result.final_schedule,
                abstract_profile=profile,
                device_profile=support.device_profile,
                image_contract=support.image_contract,
                allow_synthetic_test_fixture=True,
            )
            if (
                report.scope
                != primary.synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
                or report.compiler_receipt_verified is not False
                or report.image_binding_verified is not False
                or report.simulator_launch_eligible is not False
                or support.evidence_eligible is not False
            ):
                raise CausalFollowupRunnerError(
                    "synthetic verification crossed its claim boundary"
                )
            assert device_record is not None
            device_record["verification_report"] = primary._plain(report)
            stages[phase] = "passed"
        except Exception as error:
            stages[phase] = "failed"
            failures.append(_retained_failure(error, phase))

    all_passed = not failures and set(stages.values()) == {"passed"}
    outcome_status = (
        "failed"
        if failures
        else "censored"
        if optimizer_record["budget_censored"]
        else "completed"
    )
    return {
        "all_stages_passed": all_passed,
        "certificate": certificate_record,
        "certificate_record_sha256": certificate_digest,
        "device_structural_lowering": device_record,
        "failures": failures,
        "final_schedule": final_schedule_record,
        "final_schedule_sha256": final_schedule_digest,
        "optimizer": optimizer_record,
        "stage_statuses": stages,
        "status": outcome_status,
    }


def _execute_design_cell(
    context: Mapping[str, Any],
    design_id: str,
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    manifest = context["manifest_envelope"]["manifest"]
    if design_id == DESIGN_S:
        return _execute_restricted_cell(manifest, cell, execution_closure)
    if design_id == DESIGN_L:
        return _execute_legacy_cell(manifest, cell, execution_closure)
    if design_id == DESIGN_L_NEW_SHAM:
        return _execute_new_sham_cell(manifest, cell, execution_closure)
    if design_id == DESIGN_M:
        return _execute_masked_cell(manifest, cell, execution_closure)
    raise CausalFollowupRunnerError("unknown causal design ID")


def _cell_sha256(design_id: str, cell: Mapping[str, Any]) -> str:
    key = "plan_cell_sha256" if design_id == DESIGN_L_NEW_SHAM else "cell_sha256"
    value = cell.get(key)
    if type(value) is not str or len(value) != 64:
        raise CausalFollowupRunnerError("causal plan cell digest is absent")
    return value


def _shard_envelope(
    *,
    design_id: str,
    plan_sha256: str,
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
    outcome: Mapping[str, Any],
) -> dict[str, Any]:
    body = {
        "claim_boundary": CLAIM_BOUNDARY,
        "design_id": design_id,
        "execution_plan_sha256": plan_sha256,
        "execution_source_closure": execution_closure,
        "matrix_complete": False,
        "outcome": dict(outcome),
        "pair_custody": PAIR_CUSTODY,
        "plan_cell": dict(cell),
        "plan_cell_sha256": _cell_sha256(design_id, cell),
        "protocol_design_key": PROTOCOL_DESIGN_KEY[design_id],
        "protocol_file_sha256": PROTOCOL_FILE_SHA256,
        "protocol_sha256": PROTOCOL_SHA256,
        "protocol_verification_file_sha256": (PROTOCOL_RECEIPT_FILE_SHA256),
        "schema": SHARD_SCHEMA,
        "self_hash_security_scope": "integrity-not-authenticity-v1",
        "version": VERSION,
    }
    return {
        "record": body,
        "record_sha256": sha256_record(body),
        "record_sha256_scope": ("sha256-of-canonical-ascii-json-of-record-field-v1"),
    }


def _matches_exact_typed_record(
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


def _require_masked_sha256(value: object, *, context: str) -> str:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise CausalFollowupRunnerError(
            f"masked resume {context} is not a lowercase SHA-256 digest"
        )
    return value


def _require_masked_nonnegative(value: object, *, context: str) -> int:
    if type(value) is not int or value < 0:
        raise CausalFollowupRunnerError(
            f"masked resume {context} must be a nonnegative exact integer"
        )
    return value


def _validate_masked_tree_record(value: object, *, context: str) -> dict[str, Any]:
    tree = _require_exact_keys(
        value,
        {"edges", "root_pe", "terminal_pes", "value_id"},
        context=f"masked resume {context}",
    )
    edges = tree["edges"]
    terminals = tree["terminal_pes"]
    if (
        type(tree["root_pe"]) is not int
        or tree["root_pe"] < 0
        or type(tree["value_id"]) is not int
        or tree["value_id"] < 0
        or type(terminals) is not list
        or not all(type(item) is int and item >= 0 for item in terminals)
        or type(edges) is not list
        or not all(
            type(edge) is list
            and len(edge) == 2
            and all(type(item) is int and item >= 0 for item in edge)
            for edge in edges
        )
    ):
        raise CausalFollowupRunnerError(f"masked resume {context} tree shape changed")
    return tree


def _validate_masked_objective_record(
    value: object,
    *,
    context: str,
) -> tuple[int, int, int, int, int, bytes]:
    objective = _require_exact_keys(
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
        context=f"masked resume {context}",
    )
    scientific = tuple(
        _require_masked_nonnegative(objective[name], context=f"{context} {name}")
        for name in SCIENTIFIC_FIELDS
    )
    encoded = objective["canonical_state_hex"]
    if type(encoded) is not str or not encoded or len(encoded) % 2:
        raise CausalFollowupRunnerError(
            f"masked resume {context} canonical state hex changed"
        )
    try:
        state_bytes = bytes.fromhex(encoded)
    except ValueError as error:
        raise CausalFollowupRunnerError(
            f"masked resume {context} canonical state hex changed"
        ) from error
    if (
        state_bytes.hex() != encoded
        or objective["schema"] != "waferqeq.a2-objective"
        or type(objective["version"]) is not int
        or objective["version"] != 1
        or objective["canonical_state_sha256"] != sha256_bytes(state_bytes)
    ):
        raise CausalFollowupRunnerError(
            f"masked resume {context} objective binding changed"
        )
    return (*scientific, state_bytes)


def _validate_masked_request_record(
    value: object,
    *,
    spec: Mapping[str, Any],
    spec_sha256: str,
    context: str,
) -> dict[str, Any]:
    request = _require_exact_keys(
        value,
        {
            "candidate_trees",
            "fixed_tree_sha256",
            "schema",
            "spec_sha256",
            "state_id",
            "version",
        },
        context=f"masked resume {context}",
    )
    trees = request["candidate_trees"]
    if type(trees) is not list or len(trees) != 2:
        raise CausalFollowupRunnerError(
            f"masked resume {context} candidate tree denominator changed"
        )
    validated_trees = [
        _validate_masked_tree_record(tree, context=f"{context} tree {index}")
        for index, tree in enumerate(trees)
    ]
    expected_fixed_tree_sha256 = sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "trees": validated_trees,
            "version": 1,
            "workload_sha256": spec["workload_sha256"],
        }
    )
    if (
        [tree["value_id"] for tree in validated_trees] != [0, 1]
        or request["schema"] != MASKED_GATE_REQUEST_SCHEMA
        or type(request["version"]) is not int
        or request["version"] != MASKED_SCHEMA_VERSION
        or request["spec_sha256"] != spec_sha256
        or request["state_id"] not in MASKED_STATE_ORDER
        or request["fixed_tree_sha256"] != expected_fixed_tree_sha256
    ):
        raise CausalFollowupRunnerError(
            f"masked resume {context} request binding changed"
        )
    return request


def _validate_masked_schedule_record(
    value: object,
    *,
    request: Mapping[str, Any],
    spec: Mapping[str, Any],
    expected_sha256: object,
    context: str,
) -> dict[str, Any]:
    schedule = _require_exact_keys(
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
        context=f"masked resume {context}",
    )
    workload = _require_exact_keys(
        schedule["workload"],
        {"demands", "kind", "label", "mesh", "provenance", "schema", "version"},
        context=f"masked resume {context} workload",
    )
    if (
        schedule["kind"] != "schedule"
        or type(schedule["version"]) is not int
        or schedule["version"] != 1
        or type(schedule["algorithm"]) is not str
        or type(schedule["batches"]) is not list
        or type(schedule["provenance"]) is not dict
        or schedule["abstract_profile_sha256"]
        != spec["initial_abstract_profile_sha256"]
        or schedule["workload_sha256"] != spec["workload_sha256"]
        or schedule["workload_sha256"] != sha256_record(workload)
        or schedule["trees"] != request["candidate_trees"]
        or expected_sha256 != sha256_record(schedule)
    ):
        raise CausalFollowupRunnerError(
            f"masked resume {context} schedule binding changed"
        )
    return schedule


def _validate_masked_solver_record(
    value: object,
    *,
    request: Mapping[str, Any],
    spec: Mapping[str, Any],
    status: str,
    schedule_sha256_value: object,
    context: str,
) -> dict[str, Any]:
    solver = _require_exact_keys(
        value,
        {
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
        },
        context=f"masked resume {context}",
    )
    inputs = _require_exact_keys(
        solver["inputs"],
        {"abstract_profile_sha256", "trees_sha256", "workload_sha256"},
        context=f"masked resume {context} inputs",
    )
    counts = (
        solver["explored_layer_state_count"],
        solver["expanded_layer_state_count"],
        solver["generated_epoch_action_combination_count"],
    )
    frontier = solver["frontier_state_counts"]
    optimal_values = (
        solver["optimal_epoch_count"],
        solver["optimal_batch_count"],
        solver["optimal_maximum_directed_link_batches"],
    )
    if (
        solver["status"] != status
        or inputs["workload_sha256"] != spec["workload_sha256"]
        or inputs["abstract_profile_sha256"] != spec["initial_abstract_profile_sha256"]
        or inputs["trees_sha256"] != request["fixed_tree_sha256"]
        or solver["schedule_sha256"] != schedule_sha256_value
        or solver["full_fixed_tree_a2_objective_oracle"] is not True
        or any(type(item) is not int or item < 0 for item in counts)
        or type(frontier) is not list
        or any(type(item) is not int or item < 0 for item in frontier)
        or (
            status == "optimal"
            and (
                not all(type(item) is int and item >= 0 for item in optimal_values)
                or solver["capped_reason"] is not None
            )
        )
        or (status != "optimal" and any(item is not None for item in optimal_values))
        or (
            status == "capped"
            and (
                type(solver["capped_reason"]) is not str or not solver["capped_reason"]
            )
        )
        or (status != "capped" and solver["capped_reason"] is not None)
    ):
        raise CausalFollowupRunnerError(
            f"masked resume {context} solver evidence changed"
        )
    return solver


def _validate_masked_outcome_record(
    value: object,
    *,
    request: Mapping[str, Any],
    spec: Mapping[str, Any],
    spec_sha256: str,
    gate_identity_sha256: str,
    context: str,
) -> dict[str, Any]:
    outcome = _require_exact_keys(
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
        context=f"masked resume {context}",
    )
    request_digest = sha256_record(request)
    status = outcome["status"]
    if (
        outcome["schema"] != MASKED_GATE_OUTCOME_SCHEMA
        or type(outcome["version"]) is not int
        or outcome["version"] != MASKED_SCHEMA_VERSION
        or status not in MASKED_GATE_STATUSES
        or outcome["request_sha256"] != request_digest
    ):
        raise CausalFollowupRunnerError(
            f"masked resume {context} outcome identity changed"
        )
    optimal = status == "optimal"
    if optimal:
        objective = outcome["objective"]
        _validate_masked_objective_record(objective, context=f"{context} objective")
        if outcome["objective_sha256"] != sha256_record(objective):
            raise CausalFollowupRunnerError(
                f"masked resume {context} objective digest changed"
            )
        _validate_masked_schedule_record(
            outcome["schedule"],
            request=request,
            spec=spec,
            expected_sha256=outcome["schedule_sha256"],
            context=f"{context} schedule",
        )
    elif any(
        outcome[name] is not None
        for name in ("objective", "objective_sha256", "schedule", "schedule_sha256")
    ):
        raise CausalFollowupRunnerError(
            f"masked resume {context} nonoptimal outcome retained a claim"
        )
    solver = _validate_masked_solver_record(
        outcome["solver_result_record"],
        request=request,
        spec=spec,
        status=status,
        schedule_sha256_value=outcome["schedule_sha256"],
        context=f"{context} solver result",
    )
    receipt = _require_exact_keys(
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
        context=f"masked resume {context} gate receipt",
    )
    if (
        outcome["solver_result_sha256"] != sha256_record(solver)
        or outcome["gate_receipt_sha256"] != sha256_record(receipt)
        or receipt["schema"] != MASKED_GATE_RECEIPT_SCHEMA
        or type(receipt["version"]) is not int
        or receipt["version"] != MASKED_SCHEMA_VERSION
        or receipt["gate_identity_sha256"] != gate_identity_sha256
        or receipt["spec_sha256"] != spec_sha256
        or receipt["request_sha256"] != request_digest
        or receipt["solver_result_sha256"] != outcome["solver_result_sha256"]
        or receipt["status"] != status
        or receipt["schedule_sha256"] != outcome["schedule_sha256"]
        or receipt["objective_sha256"] != outcome["objective_sha256"]
    ):
        raise CausalFollowupRunnerError(
            f"masked resume {context} solver/receipt custody changed"
        )
    return outcome


def _validate_masked_transcript_records(
    result: Mapping[str, Any],
    *,
    spec: Mapping[str, Any],
    spec_sha256: str,
    gate_identity_sha256: str,
) -> tuple[dict[str, int], dict[str, int], str]:
    audit = _require_exact_keys(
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
        context="masked resume gate audit",
    )
    trials = result["trials"]
    events = audit["events"]
    if (
        type(trials) is not list
        or not trials
        or type(events) is not list
        or len(events) != len(trials)
        or audit["schema"] != "waferqeq.experiment017-exact-masked-gate-audit"
        or type(audit["version"]) is not int
        or audit["version"] != MASKED_SCHEMA_VERSION
        or audit["spec_sha256"] != spec_sha256
        or type(audit["candidate_solve_count"]) is not int
        or audit["candidate_solve_count"] < 0
        or type(audit["max_candidate_solves"]) is not int
        or audit["max_candidate_solves"] != spec["max_candidate_solves"]
    ):
        raise CausalFollowupRunnerError(
            "masked resume trial/event denominator or audit binding changed"
        )

    seen: dict[str, dict[str, Any]] = {}
    disposition_counts: Counter[str] = Counter()
    solver_status_counts: Counter[str] = Counter()
    sequence: list[dict[str, Any]] = []
    initial_trees: list[dict[str, Any]] | None = None
    state_bits = {
        "II": (False, False),
        "X0I1": (True, False),
        "I0A1": (False, True),
        "X0A1": (True, True),
    }
    for index, (raw_trial, raw_event) in enumerate(zip(trials, events, strict=True)):
        event = _require_exact_keys(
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
            context=f"masked resume gate event {index}",
        )
        request = _validate_masked_request_record(
            event["request"],
            spec=spec,
            spec_sha256=spec_sha256,
            context=f"event {index} request",
        )
        if initial_trees is None:
            initial_trees = request["candidate_trees"]
        role0_active, role1_active = state_bits[request["state_id"]]
        expected_trees = [
            spec["role0_target_tree"] if role0_active else initial_trees[0],
            spec["role1_target_tree"] if role1_active else initial_trees[1],
        ]
        outcome = _validate_masked_outcome_record(
            event["outcome"],
            request=request,
            spec=spec,
            spec_sha256=spec_sha256,
            gate_identity_sha256=gate_identity_sha256,
            context=f"event {index} outcome",
        )
        request_digest = sha256_record(request)
        outcome_digest = sha256_record(outcome)
        expected_invoked = request_digest not in seen
        if (
            type(event["event_index"]) is not int
            or event["event_index"] != index
            or event["schema"] != MASKED_GATE_EVENT_SCHEMA
            or type(event["version"]) is not int
            or event["version"] != MASKED_SCHEMA_VERSION
            or type(event["solver_invoked"]) is not bool
            or event["solver_invoked"] is not expected_invoked
            or event["request_sha256"] != request_digest
            or event["outcome_sha256"] != outcome_digest
            or request["candidate_trees"] != expected_trees
            or (not expected_invoked and seen[request_digest] != outcome)
        ):
            raise CausalFollowupRunnerError(
                "masked resume gate event/cache custody changed"
            )
        if expected_invoked:
            seen[request_digest] = outcome

        trial = _require_exact_keys(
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
            context=f"masked resume trial {index}",
        )
        identity = _require_exact_keys(
            trial["identity"],
            {"family_id", "from_state", "phase", "secondary_family_id", "to_state"},
            context=f"masked resume trial {index} identity",
        )
        if (
            type(trial["attempt_index"]) is not int
            or trial["attempt_index"] != index
            or type(trial["gate_event_index"]) is not int
            or trial["gate_event_index"] != index
            or trial["gate_event_sha256"] != sha256_record(event)
            or trial["gate_request"] != request
            or trial["gate_request_sha256"] != request_digest
            or trial["gate_outcome"] != outcome
            or trial["gate_outcome_sha256"] != outcome_digest
            or trial["solver_invoked"] is not event["solver_invoked"]
            or type(trial["iteration"]) is not int
            or trial["iteration"] < 0
            or identity["from_state"] not in MASKED_STATE_ORDER
            or identity["to_state"] != request["state_id"]
            or type(identity["family_id"]) is not str
            or type(identity["phase"]) is not str
            or (
                identity["secondary_family_id"] is not None
                and type(identity["secondary_family_id"]) is not str
            )
            or (
                outcome["status"] == "optimal"
                and trial["disposition"] not in MASKED_OPTIMAL_DISPOSITIONS
            )
            or (
                outcome["status"] != "optimal"
                and trial["disposition"] != f"solver-{outcome['status']}"
            )
        ):
            raise CausalFollowupRunnerError("masked resume trial/event custody changed")
        disposition_counts[trial["disposition"]] += 1
        solver_status_counts[outcome["status"]] += 1
        sequence.append(
            {
                "attempt_index": index,
                "gate_event_sha256": trial["gate_event_sha256"],
                "identity": identity,
                "request_sha256": request_digest,
            }
        )

    first = trials[0]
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
        or first["gate_outcome"]["schedule_sha256"] != spec["initial_schedule_sha256"]
        or first["gate_outcome"]["objective"] != result["initial_objective"]
    ):
        raise CausalFollowupRunnerError("masked resume incumbent transcript changed")

    cap_request = audit["cap_request"]
    cap_digest = audit["cap_request_sha256"]
    if cap_request is None:
        if cap_digest is not None:
            raise CausalFollowupRunnerError("masked resume cap request digest changed")
    else:
        cap_request = _validate_masked_request_record(
            cap_request,
            spec=spec,
            spec_sha256=spec_sha256,
            context="gate cap request",
        )
        if (
            cap_digest != sha256_record(cap_request)
            or cap_digest in seen
            or len(seen) != spec["max_candidate_solves"]
        ):
            raise CausalFollowupRunnerError("masked resume cap request custody changed")
    if (
        audit["candidate_solve_count"] != len(seen)
        or len(seen) > spec["max_candidate_solves"]
        or (result["stop_reason"] == "candidate-solve-cap") is (cap_request is None)
    ):
        raise CausalFollowupRunnerError("masked resume gate cache/cap count changed")

    steps = result["descent_steps"]
    if type(steps) is not list:
        raise CausalFollowupRunnerError("masked resume descent steps must be a list")
    before_state = "II"
    before_schedule_sha256 = spec["initial_schedule_sha256"]
    before_objective = result["initial_objective"]
    before_tuple = _validate_masked_objective_record(
        before_objective,
        context="initial objective",
    )
    accepted_indices: set[int] = set()
    for index, raw_step in enumerate(steps):
        step = _require_exact_keys(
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
            context=f"masked resume descent step {index}",
        )
        attempt = step["accepted_attempt_index"]
        if type(attempt) is not int or not 0 <= attempt < len(trials):
            raise CausalFollowupRunnerError(
                "masked resume descent accepted attempt changed"
            )
        trial = trials[attempt]
        after_tuple = _validate_masked_objective_record(
            step["after_objective"],
            context=f"descent step {index} after objective",
        )
        _validate_masked_objective_record(
            step["before_objective"],
            context=f"descent step {index} before objective",
        )
        if (
            attempt in accepted_indices
            or trial["disposition"] != "accepted"
            or step["iteration"] != trial["iteration"]
            or step["before_state"] != before_state
            or step["after_state"] != trial["identity"]["to_state"]
            or step["before_schedule_sha256"] != before_schedule_sha256
            or step["after_schedule_sha256"] != trial["gate_outcome"]["schedule_sha256"]
            or step["before_objective"] != before_objective
            or step["after_objective"] != trial["gate_outcome"]["objective"]
            or not after_tuple < before_tuple
        ):
            raise CausalFollowupRunnerError("masked resume descent chain changed")
        accepted_indices.add(attempt)
        before_state = step["after_state"]
        before_schedule_sha256 = step["after_schedule_sha256"]
        before_objective = step["after_objective"]
        before_tuple = after_tuple
    if accepted_indices != {
        index
        for index, trial in enumerate(trials)
        if trial["disposition"] == "accepted"
    } or (
        before_state,
        before_schedule_sha256,
        before_objective,
    ) != (
        result["final_state"],
        result["final_schedule_sha256"],
        result["final_objective"],
    ):
        raise CausalFollowupRunnerError(
            "masked resume terminal descent custody changed"
        )

    capped_indices = [
        index
        for index, trial in enumerate(trials)
        if trial["gate_outcome"]["status"] == "capped"
    ]
    if result["stop_reason"] == "fixed-tree-solver-cap":
        if capped_indices != [len(trials) - 1]:
            raise CausalFollowupRunnerError(
                "masked resume fixed-tree cap position changed"
            )
    elif capped_indices:
        raise CausalFollowupRunnerError(
            "masked resume unexpected fixed-tree capped outcome"
        )
    if (
        result["stop_reason"] == "descent-step-cap"
        and len(steps) != spec["max_descent_steps"]
    ):
        raise CausalFollowupRunnerError(
            "masked resume descent-step cap boundary changed"
        )

    certified_sequence_sha256 = sha256_record(
        {
            "schema": MASKED_SEQUENCE_SCHEMA,
            "spec_sha256": spec_sha256,
            "trials": sequence,
            "version": MASKED_SCHEMA_VERSION,
        }
    )
    return (
        dict(sorted(disposition_counts.items())),
        dict(sorted(solver_status_counts.items())),
        certified_sequence_sha256,
    )


def _validate_masked_resume_outcome(
    outcome: object,
    *,
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> None:
    value = _require_exact_keys(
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
        context="masked resume outcome",
    )
    stages = _require_exact_keys(
        value["stage_statuses"],
        set(M_STAGE_ORDER),
        context="masked resume stages",
    )
    if any(status not in STAGE_STATUS_VALUES for status in stages.values()):
        raise CausalFollowupRunnerError("masked resume stage status changed")
    failures = value["failures"]
    if type(failures) is not list:
        raise CausalFollowupRunnerError("masked resume failures must be a list")
    failure_phases: list[str] = []
    for failure in failures:
        item = _require_exact_keys(
            failure,
            {"exception_message", "exception_type", "phase"},
            context="masked resume failure",
        )
        if (
            type(item["exception_message"]) is not str
            or len(item["exception_message"]) > 4096
            or type(item["exception_type"]) is not str
            or not item["exception_type"]
            or type(item["phase"]) is not str
            or item["phase"] not in M_STAGE_ORDER
            or stages[item["phase"]] != "failed"
        ):
            raise CausalFollowupRunnerError(
                "masked resume failure does not bind a failed stage"
            )
        failure_phases.append(item["phase"])
    if len(failure_phases) != len(set(failure_phases)):
        raise CausalFollowupRunnerError(
            "masked resume contains duplicate failure phases"
        )
    if {stage for stage, status in stages.items() if status == "failed"} != {
        failure["phase"] for failure in failures
    }:
        raise CausalFollowupRunnerError(
            "masked resume failed-stage and failure-record sets differ"
        )
    optimizer = _require_exact_keys(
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
        context="masked resume optimizer",
    )
    spec = _require_exact_keys(
        optimizer["masked_spec"],
        {
            "candidate_neighborhood",
            "condition",
            "development_scope_sha256",
            "execution_source_closure_sha256",
            "fixed_tree_gate_limits",
            "gate_identity_sha256",
            "initial_abstract_profile_sha256",
            "initial_fixed_tree_sha256",
            "initial_schedule_sha256",
            "masked_context_sha256",
            "masked_plan_sha256",
            "max_candidate_solves",
            "max_descent_steps",
            "move_arm",
            "plan_cell_sha256",
            "protocol_file_sha256",
            "protocol_sha256",
            "role0_target_tree",
            "role0_target_tree_sha256",
            "role1_target_tree",
            "role1_target_tree_sha256",
            "schema",
            "version",
            "workload_sha256",
        },
        context="masked resume spec",
    )
    try:
        expected_spec = adapt_frozen_masked_cell(
            cell=dict(cell),
            protocol_file_sha256=PROTOCOL_FILE_SHA256,
            protocol_sha256=PROTOCOL_SHA256,
            masked_plan_sha256=MASKED_PLAN_SHA256,
            execution_source_closure_sha256=execution_closure["closure_sha256"],
            gate_identity_sha256=exact_gate_identity_sha256(),
        )
        expected_spec_record = masked_spec_record(expected_spec)
    except Exception as error:
        raise CausalFollowupRunnerError(
            "masked resume fresh outcome-blind spec adaptation failed"
        ) from error
    if spec != expected_spec_record:
        raise CausalFollowupRunnerError(
            "masked resume spec differs from fresh outcome-blind adaptation"
        )
    _verify_masked_spec_record_against_preflight(
        spec_record=spec,
        ordinal=cell["ordinal"],
    )
    if (
        optimizer["masked_spec_sha256"] != sha256_record(spec)
        or spec["schema"] != MASKED_SPEC_SCHEMA
        or type(spec["version"]) is not int
        or spec["version"] != MASKED_SCHEMA_VERSION
        or spec["protocol_file_sha256"] != PROTOCOL_FILE_SHA256
        or spec["protocol_sha256"] != PROTOCOL_SHA256
        or spec["masked_plan_sha256"] != MASKED_PLAN_SHA256
        or spec["plan_cell_sha256"] != cell["cell_sha256"]
        or spec["masked_context_sha256"] != cell["masked_context_sha256"]
        or spec["execution_source_closure_sha256"]
        != execution_closure["closure_sha256"]
        or spec["gate_identity_sha256"] != exact_gate_identity_sha256()
        or optimizer["gate_identity_sha256"] != exact_gate_identity_sha256()
        or spec["condition"] != cell["masked_condition"]
        or spec["move_arm"] != cell["arm_id"]
    ):
        raise CausalFollowupRunnerError(
            "masked resume spec or external binding changed"
        )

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
        if (
            optimizer["budget_censored"] is not False
            or any(optimizer[name] is not None for name in nullable)
            or value["status"] != "failed"
            or value["all_stages_passed"] is not False
            or not failures
            or value["certificate"] is not None
            or value["certificate_record_sha256"] is not None
            or value["device_structural_lowering"] is not None
            or value["final_schedule"] is not None
            or value["final_schedule_sha256"] is not None
            or stages[M_STAGE_ORDER[0]] != "passed"
            or stages[M_STAGE_ORDER[1]] != "passed"
            or stages[M_STAGE_ORDER[2]] != "failed"
            or any(stages[stage] != "not-attempted" for stage in M_STAGE_ORDER[3:])
        ):
            raise CausalFollowupRunnerError(
                "masked resume producer-failure state changed"
            )
        return

    result_record = _require_exact_keys(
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
        context="masked resume result",
    )
    trials = result_record["trials"]
    steps = result_record["descent_steps"]
    audit = result_record["gate_audit"]
    if type(trials) is not list or type(steps) is not list or type(audit) is not dict:
        raise CausalFollowupRunnerError("masked resume transcript types changed")
    (
        disposition_counts,
        solver_status_counts,
        certified_sequence_sha256,
    ) = _validate_masked_transcript_records(
        result_record,
        spec=spec,
        spec_sha256=optimizer["masked_spec_sha256"],
        gate_identity_sha256=optimizer["gate_identity_sha256"],
    )
    terminal_trial = trials[steps[-1]["accepted_attempt_index"]] if steps else trials[0]
    final_schedule = value["final_schedule"]
    certificate = _require_exact_keys(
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
        context="masked resume certificate",
    )
    for count_context, count_value in (
        ("optimizer candidate attempt count", optimizer["candidate_attempt_count"]),
        ("optimizer candidate solve count", optimizer["candidate_solve_count"]),
        ("optimizer descent step count", optimizer["descent_step_count"]),
        ("result candidate solve count", result_record["candidate_solve_count"]),
        ("certificate trial count", certificate["trial_count"]),
        ("certificate candidate solve count", certificate["candidate_solve_count"]),
        ("certificate descent step count", certificate["descent_step_count"]),
    ):
        _require_masked_nonnegative(count_value, context=count_context)
    if type(optimizer["budget_censored"]) is not bool:
        raise CausalFollowupRunnerError(
            "masked resume optimizer censor flag changed type"
        )
    stop_reason = result_record["stop_reason"]
    budget_censored = stop_reason in MASKED_CENSOR_REASONS
    if (
        optimizer["result_sha256"] != sha256_record(result_record)
        or result_record["schema"] != MASKED_RESULT_SCHEMA
        or type(result_record["version"]) is not int
        or result_record["version"] != MASKED_SCHEMA_VERSION
        or not _matches_exact_typed_record(
            result_record["claim_boundary"],
            MASKED_RESULT_CLAIM_BOUNDARY,
        )
        or stop_reason not in MASKED_STOP_REASONS
        or result_record["spec"] != spec
        or result_record["spec_sha256"] != optimizer["masked_spec_sha256"]
        or result_record["initial_schedule_sha256"] != spec["initial_schedule_sha256"]
        or result_record["gate_audit_sha256"] != sha256_record(audit)
        or result_record["candidate_solve_count"] != audit.get("candidate_solve_count")
        or optimizer["candidate_attempt_count"] != len(trials)
        or optimizer["candidate_solve_count"] != result_record["candidate_solve_count"]
        or optimizer["descent_step_count"] != len(steps)
        or optimizer["final_state"] != result_record["final_state"]
        or optimizer["gate_audit_sha256"] != result_record["gate_audit_sha256"]
        or optimizer["stop_reason"] != stop_reason
        or optimizer["trial_disposition_counts"] != disposition_counts
        or optimizer["trial_solver_status_counts"] != solver_status_counts
        or optimizer["budget_censored"] is not budget_censored
        or optimizer["censor_reason"] != (stop_reason if budget_censored else None)
        or type(final_schedule) is not dict
        or final_schedule != terminal_trial["gate_outcome"]["schedule"]
        or value["final_schedule_sha256"] != sha256_record(final_schedule)
        or value["final_schedule_sha256"] != result_record["final_schedule_sha256"]
        or value["certificate_record_sha256"] != sha256_record(certificate)
        or certificate["schema"] != MASKED_CERTIFICATE_SCHEMA
        or type(certificate["version"]) is not int
        or certificate["version"] != MASKED_SCHEMA_VERSION
        or certificate["result_sha256"] != optimizer["result_sha256"]
        or certificate["spec_sha256"] != optimizer["masked_spec_sha256"]
        or certificate["execution_source_closure_sha256"]
        != execution_closure["closure_sha256"]
        or certificate["gate_identity_sha256"] != exact_gate_identity_sha256()
        or certificate["gate_audit_sha256"] != result_record["gate_audit_sha256"]
        or certificate["certified_sequence_sha256"] != certified_sequence_sha256
        or certificate["trial_count"] != len(trials)
        or certificate["candidate_solve_count"]
        != result_record["candidate_solve_count"]
        or certificate["descent_step_count"] != len(steps)
        or certificate["final_state"] != result_record["final_state"]
        or certificate["stop_reason"] != stop_reason
        or type(certificate["checks"]) is not dict
        or set(certificate["checks"]) != MASKED_CERTIFICATE_CHECK_KEYS
        or not all(value is True for value in certificate["checks"].values())
        or not _matches_exact_typed_record(
            certificate["claim_boundary"],
            MASKED_CERTIFICATE_CLAIM_BOUNDARY,
        )
    ):
        raise CausalFollowupRunnerError(
            "masked resume result/certificate coherence changed"
        )

    device_record = value["device_structural_lowering"]
    if device_record is not None:
        device_record = _require_exact_keys(
            device_record,
            {
                "device_schedule",
                "device_schedule_sha256",
                "support_nonclaims",
                "support_scope",
                "verification_report",
            },
            context="masked resume device lowering",
        )
        if (
            type(device_record["device_schedule"]) is not dict
            or device_record["device_schedule_sha256"]
            != sha256_record(device_record["device_schedule"])
            or type(device_record["support_nonclaims"]) is not list
            or not all(type(item) is str for item in device_record["support_nonclaims"])
            or device_record["support_scope"]
            != primary.synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
            or (
                device_record["verification_report"] is not None
                and type(device_record["verification_report"]) is not dict
            )
        ):
            raise CausalFollowupRunnerError(
                "masked resume device lowering binding changed"
            )

    if not failures:
        expected_stages = {stage: "passed" for stage in M_STAGE_ORDER}
    elif len(failures) == 1 and failures[0]["phase"] == M_STAGE_ORDER[4]:
        expected_stages = {
            stage: (
                "passed" if index < 4 else "failed" if index == 4 else "not-attempted"
            )
            for index, stage in enumerate(M_STAGE_ORDER)
        }
    elif len(failures) == 1 and failures[0]["phase"] == M_STAGE_ORDER[5]:
        expected_stages = {
            stage: "passed" if index < 5 else "failed"
            for index, stage in enumerate(M_STAGE_ORDER)
        }
    else:
        raise CausalFollowupRunnerError(
            "masked resume result-bearing failure sequence changed"
        )
    all_passed = not failures
    if (
        value["all_stages_passed"] is not all_passed
        or stages != expected_stages
        or (stages[M_STAGE_ORDER[4]] == "passed") != (device_record is not None)
        or (
            stages[M_STAGE_ORDER[5]] == "passed"
            and device_record["verification_report"] is None
        )
        or (
            stages[M_STAGE_ORDER[5]] == "failed"
            and device_record["verification_report"] is not None
        )
    ):
        raise CausalFollowupRunnerError(
            "masked resume pipeline-stage coherence changed"
        )
    expected_status = (
        "failed" if failures else "censored" if budget_censored else "completed"
    )
    if value["status"] != expected_status:
        raise CausalFollowupRunnerError(
            "masked resume completed/censored/failed status changed"
        )


def _validate_resume(
    raw: bytes,
    *,
    design_id: str,
    plan_sha256: str,
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> dict[str, Any]:
    envelope = _parse_canonical(raw, trailing_lf=True)
    _require_exact_keys(
        envelope,
        {"record", "record_sha256", "record_sha256_scope"},
        context="causal shard envelope",
    )
    record = _require_exact_keys(
        envelope["record"],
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
    if (
        envelope["record_sha256"] != sha256_record(record)
        or envelope["record_sha256_scope"]
        != "sha256-of-canonical-ascii-json-of-record-field-v1"
        or record.get("schema") != SHARD_SCHEMA
        or record.get("version") != VERSION
        or record.get("design_id") != design_id
        or record.get("execution_plan_sha256") != plan_sha256
        or record.get("plan_cell") != cell
        or record.get("plan_cell_sha256") != _cell_sha256(design_id, cell)
        or record.get("execution_source_closure") != execution_closure
        or record.get("claim_boundary") != CLAIM_BOUNDARY
        or record.get("pair_custody") != PAIR_CUSTODY
        or record.get("protocol_design_key") != PROTOCOL_DESIGN_KEY[design_id]
        or record.get("protocol_file_sha256") != PROTOCOL_FILE_SHA256
        or record.get("protocol_sha256") != PROTOCOL_SHA256
        or record.get("protocol_verification_file_sha256")
        != PROTOCOL_RECEIPT_FILE_SHA256
        or record.get("self_hash_security_scope") != "integrity-not-authenticity-v1"
        or record.get("matrix_complete") is not False
    ):
        raise CausalFollowupRunnerError(
            "existing causal shard binding or self-hash changed"
        )
    outcome = record.get("outcome")
    if (
        type(outcome) is not dict
        or type(outcome.get("stage_statuses")) is not dict
        or any(
            status not in STAGE_STATUS_VALUES
            for status in outcome["stage_statuses"].values()
        )
        or type(outcome.get("failures")) is not list
        or type(outcome.get("all_stages_passed")) is not bool
        or outcome.get("status")
        not in {"censored", "completed", "failed", "inconclusive"}
    ):
        raise CausalFollowupRunnerError("existing causal shard outcome shape changed")
    if design_id == DESIGN_M:
        _validate_masked_resume_outcome(
            outcome,
            cell=cell,
            execution_closure=execution_closure,
        )
    return envelope


def _publish_or_resume(
    path: Path,
    data: bytes,
    *,
    design_id: str,
    plan_sha256: str,
    cell: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> str:
    if path.exists() or path.is_symlink():
        if path.is_symlink() or not path.is_file():
            raise CausalFollowupRunnerError("resume target is not a regular file")
        existing = _read_regular(path)
        _validate_resume(
            existing,
            design_id=design_id,
            plan_sha256=plan_sha256,
            cell=cell,
            execution_closure=execution_closure,
        )
        if existing != data:
            raise CausalFollowupRunnerError(
                "existing valid self-hashed causal shard differs byte-for-byte "
                "from the freshly replayed outcome"
            )
        return "resumed"
    parent = path.parent.resolve(strict=True)
    target = parent / path.name
    stage: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=parent,
            prefix=f".{path.name}.",
            suffix=".stage",
            delete=False,
        ) as handle:
            stage = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(stage, target)
        if os.name == "posix":
            directory_fd = os.open(
                parent,
                os.O_RDONLY | getattr(os, "O_DIRECTORY", 0),
            )
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
    except Exception as error:
        raise CausalFollowupRunnerError(
            f"no-clobber causal shard publication failed: {error}"
        ) from error
    finally:
        if stage is not None and stage.exists():
            stage.unlink()
    return "written"


def run_ordinals(
    context: Mapping[str, Any],
    design_id: str,
    ordinals: Sequence[int],
    *,
    output_dir: Path,
) -> list[dict[str, Any]]:
    """Run 1-16 exact cells and publish immutable canonical shards."""

    if design_id not in DESIGN_ORDER:
        raise CausalFollowupRunnerError("unknown causal design ID")

    if (
        type(ordinals) not in {tuple, list}
        or not ordinals
        or len(ordinals) > MAX_CELLS_PER_INVOCATION
        or any(type(item) is not int for item in ordinals)
        or tuple(ordinals) != tuple(sorted(set(ordinals)))
        or min(ordinals) < 0
        or max(ordinals) >= CELL_COUNTS[design_id]
    ):
        raise CausalFollowupRunnerError(
            "ordinals must be 1-16 unique increasing in-range integers"
        )
    masked_preflight = verify_masked_execution_preflight()
    closure, snapshot = snapshot_execution_sources(masked_preflight)
    output_dir.mkdir(parents=True, exist_ok=True)
    if output_dir.is_symlink() or not output_dir.is_dir():
        raise CausalFollowupRunnerError("output directory is not a regular directory")
    plan = _mode_plan(context, design_id)
    plan_sha256 = PLAN_SHA256[design_id]
    summaries = []
    for ordinal in ordinals:
        cell = plan["cells"][ordinal]
        _assert_execution_context_unchanged(
            snapshot,
            closure["runtime_environment"],
        )
        outcome = _execute_design_cell(
            context,
            design_id,
            cell,
            closure,
        )
        _assert_execution_context_unchanged(
            snapshot,
            closure["runtime_environment"],
        )
        shard = _shard_envelope(
            design_id=design_id,
            plan_sha256=plan_sha256,
            cell=cell,
            execution_closure=closure,
            outcome=outcome,
        )
        data = canonical_json_bytes(shard) + b"\n"
        if len(data) > MAX_JSON_BYTES:
            raise CausalFollowupRunnerError(
                "causal outcome shard exceeds publication byte limit"
            )
        path = (
            output_dir / f"{DESIGN_FILE_PREFIX[design_id]}-outcome-{ordinal:04d}.json"
        )
        publication = _publish_or_resume(
            path,
            data,
            design_id=design_id,
            plan_sha256=plan_sha256,
            cell=cell,
            execution_closure=closure,
        )
        summaries.append(
            {
                "design_id": design_id,
                "ordinal": ordinal,
                "outcome_status": outcome["status"],
                "path": str(path),
                "publication": publication,
                "record_sha256": shard["record_sha256"],
            }
        )
    return summaries


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify or execute bounded local synthetic Experiment 017 causal "
            "follow-up cells."
        )
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser(
        "plan",
        help=(
            "verify exact S/M/L plans and print an outcome-free preflight "
            "with source/runtime closure"
        ),
    )
    run = subparsers.add_parser(
        "run",
        help="execute one exact cell or an inclusive range of at most 16",
    )
    run.add_argument("--design-id", choices=DESIGN_ORDER, required=True)
    run.add_argument("--output-dir", required=True, type=Path)
    run.add_argument("--ordinal", type=int)
    run.add_argument("--start-ordinal", type=int)
    run.add_argument("--end-ordinal", type=int)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        context = load_causal_context()
        if arguments.command == "plan":
            masked_preflight = verify_masked_execution_preflight()
            closure, snapshot = snapshot_execution_sources(masked_preflight)
            _assert_execution_context_unchanged(
                snapshot,
                closure["runtime_environment"],
            )
            summary = dry_plan_summary(
                context,
                closure,
                masked_preflight,
            )
            sys.stdout.write(canonical_json_bytes(summary).decode("ascii"))
            return 0
        ordinals = _select_ordinals(
            ordinal=arguments.ordinal,
            start_ordinal=arguments.start_ordinal,
            end_ordinal=arguments.end_ordinal,
            cell_count=CELL_COUNTS[arguments.design_id],
        )
        summaries = run_ordinals(
            context,
            arguments.design_id,
            ordinals,
            output_dir=arguments.output_dir,
        )
        response = {
            "administrative_timing_omitted_and_scientifically_ineligible": True,
            "claim_boundary": CLAIM_BOUNDARY,
            "design_id": arguments.design_id,
            "shards": summaries,
            "status": "completed-bounded-causal-run",
        }
        sys.stdout.write(canonical_json_bytes(response).decode("ascii"))
        return 0
    except (
        CausalFollowupRunnerError,
        OSError,
    ) as error:
        sys.stderr.write(f"causal follow-up runner failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
