#!/usr/bin/env python3
"""Build the outcome-blind Experiment 017 compiler-cohort freeze.

This builder reads only frozen, outcome-free design artifacts.  It never
opens Campaign A shards and never imports or executes an optimizer, compiler,
simulator, or runtime.  The resulting record fixes the base compiler cohort
and the only permitted additive augmentation rules before more local outcome
cells are observed.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
MANIFEST_PATH = (
    ROOT
    / "evidence"
    / "experiment017-primary-sham-portfolio-20260727"
    / "primary-sham-portfolio-manifest.json"
)
SENTINEL_PATH = EXPERIMENT / "primary_sham_outcome_sentinel_plan_v1.json"
ANALYSIS_PATH = EXPERIMENT / "primary_sham_outcome_analysis_v1.json"
CUSTODY_PATH = EXPERIMENT / "primary_sham_outcome_analysis_custody_v1.json"
EXECUTION_POLICY_PATH = (
    EXPERIMENT / "primary_sham_outcome_execution_policy_v1.json"
)
CAUSAL_PATH = EXPERIMENT / "primary_sham_causal_followup_protocol_v1.json"
LOCAL_CONTROL_PATH = (
    EXPERIMENT / "zero_edge_local_only_control_manifest_v1.json"
)
LOCAL_CONTROL_VERIFICATION_PATH = (
    EXPERIMENT / "zero_edge_local_only_control_verification_v1.json"
)
OUTPUT_PATH = EXPERIMENT / "compiler_cohort_freeze_v1.json"

MANIFEST_FILE_SHA256 = (
    "e8efd824c232265e7f8db78a16da07615e8c768dba99a2eeaf00d79d3f787d29"
)
MANIFEST_SHA256 = (
    "eab5c6a223ea0009a20137c4bbb2c88a8c129ed2d0181d84994b6cbffb460693"
)
SENTINEL_FILE_SHA256 = (
    "c8aaa400322e85efa12d465ad6898c3489954b01fe011395973685f3d5389bcc"
)
ANALYSIS_FILE_SHA256 = (
    "2ceff15691bc87220c3ad36b27add15706f2da8db8426ec21fc1d632730ef52b"
)
CUSTODY_FILE_SHA256 = (
    "056775d176d84c6f6dc12cb12a54add1c284ac38b33eb58a63abfa63ca221fb2"
)
EXECUTION_POLICY_FILE_SHA256 = (
    "2b07a8dbb92dcb6a1ccd0e488a006dd16ac1866986bf4610daa1b4f822ddaba3"
)
CAUSAL_FILE_SHA256 = (
    "709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203"
)
CAUSAL_SHA256 = (
    "53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e"
)
LOCAL_CONTROL_FILE_SHA256 = (
    "ca7a1d27f83c4f21c84ed7d6d30bc24b9f72acb7a869d7943d0d75b3b13087ed"
)
LOCAL_CONTROL_SHA256 = (
    "14ed7e229ac622c19ee3fe7223beeb715ab461b3a80beb8a71544b031942cc74"
)
LOCAL_CONTROL_VERIFICATION_FILE_SHA256 = (
    "3312eee91d45f81a232596a1ef48c116a13e110ec1a95fb416e0776e2631f77c"
)
RESTRICTED_PLAN_SHA256 = (
    "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
)
CURRENT_PLAN_SHA256 = (
    "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
)
SENTINEL_ORDINALS = (0, 1, 78, 79, 146, 147, 204, 205)
PRECLOSURE_DRAFT_FILE_SHA256 = (
    "852b61e32315b0da3816f52663101a0ea105c8bf74cd153ff318aa91dd35a2bb"
)
PRECLOSURE_DRAFT_SHA256 = (
    "1ac4f232a269023a9db63428392e4c14ce6ba82868d4883cc66d16f3627540ed"
)
PRECLOSURE_DRAFT_RECEIPT_FILE_SHA256 = (
    "ed174bf9e35e13920f44b7ff580a9cf76cd90da2e347c4b881b60241e1613b9a"
)

SCHEMA = "waferqeq.experiment017-compiler-cohort-freeze"
PLAN_SCHEMA = "waferqeq.experiment017-primary-sham-outcome-plan"
VERSION = 1
PLAN_CELL_COUNT = 560
INITIAL_CONTEXT_COUNT = 280
MAX_JSON_BYTES = 32 * 1024 * 1024


class CohortFreezeError(ValueError):
    """Raised when a source or cohort invariant changes."""


def canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as error:
        raise CohortFreezeError("value is not canonical JSON compatible") from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise CohortFreezeError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_float(_text: str) -> float:
    raise CohortFreezeError("floating-point JSON is forbidden")


def _reject_constant(_text: str) -> object:
    raise CohortFreezeError("non-finite JSON is forbidden")


def _load_json(path: Path, expected_sha256: str) -> tuple[bytes, Any]:
    if path.is_symlink() or not path.is_file():
        raise CohortFreezeError(f"not a regular source file: {path}")
    raw = path.read_bytes()
    if not raw or len(raw) > MAX_JSON_BYTES:
        raise CohortFreezeError(f"source violates byte limits: {path}")
    if sha256_bytes(raw) != expected_sha256:
        raise CohortFreezeError(f"source digest changed: {path}")
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CohortFreezeError(f"invalid source JSON: {path}") from error
    return raw, value


def _binding(path: Path, raw: bytes, *, inner: str | None = None) -> dict[str, Any]:
    result: dict[str, Any] = {
        "bytes": len(raw),
        "path": path.relative_to(ROOT).as_posix(),
        "sha256": sha256_bytes(raw),
    }
    if inner is not None:
        result["inner_sha256"] = inner
    return result


def _resolve_sentinel_ordinals(
    cells: Sequence[Mapping[str, Any]],
    sentinel: Mapping[str, Any],
) -> tuple[int, ...]:
    selected: list[int] = []
    for descriptor in sentinel["selected_cells"]:
        for arm_id in descriptor["arms"]:
            matches = [
                int(cell["ordinal"])
                for cell in cells
                if cell["member_id"] == descriptor["member_id"]
                and cell["payload_words"] == descriptor["payload_words"]
                and cell["capacity_factor"] == descriptor["capacity_factor"]
                and cell["capacity_id"] == descriptor["capacity_id"]
                and cell["arm_id"] == arm_id
            ]
            if len(matches) != 1:
                raise CohortFreezeError("sentinel descriptor did not resolve uniquely")
            selected.append(matches[0])
    if tuple(selected) != SENTINEL_ORDINALS:
        raise CohortFreezeError("sentinel ordinals changed")
    return tuple(selected)


def _reconstruct_current_plan(
    manifest_envelope: Mapping[str, Any],
    sentinel: Mapping[str, Any],
) -> dict[str, Any]:
    if manifest_envelope.get("manifest_sha256") != MANIFEST_SHA256:
        raise CohortFreezeError("manifest inner digest changed")
    manifest = manifest_envelope["manifest"]
    if sha256_record(manifest) != MANIFEST_SHA256:
        raise CohortFreezeError("manifest self-digest is invalid")
    cells: list[dict[str, Any]] = []
    ordinal = 0
    for member_index, member in enumerate(manifest["member_records"]):
        for payload_index, payload in enumerate(member["payload_records"]):
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                for arm_index, arm in enumerate(payload["optimizer_arms"]):
                    cell = {
                        "arm_id": arm["arm_id"],
                        "arm_index": arm_index,
                        "candidate_neighborhood_sha256": arm[
                            "candidate_neighborhood_sha256"
                        ],
                        "capacity_factor": resolution["capacity_factor"],
                        "capacity_id": resolution["capacity_id"],
                        "capacity_index": capacity_index,
                        "confirmatory_core_member": member[
                            "confirmatory_core_member"
                        ],
                        "development_scope_sha256": resolution[
                            "initial_fixed_ii"
                        ]["development_scope_sha256"],
                        "initial_abstract_profile_sha256": resolution[
                            "initial_fixed_ii"
                        ]["abstract_profile_sha256"],
                        "initial_fixed_tree_sha256": resolution[
                            "initial_fixed_ii"
                        ]["fixed_tree_sha256"],
                        "initial_schedule_sha256": resolution[
                            "initial_fixed_ii"
                        ]["initial_schedule_sha256"],
                        "max_candidate_solves": arm["options"][
                            "max_candidate_solves"
                        ],
                        "max_values_per_move": arm["options"][
                            "max_values_per_move"
                        ],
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
                    cell["_production_resolution_stratum"] = member[
                        "expected_resolution_class"
                    ]
                    cells.append(cell)
                    ordinal += 1
    if (
        len(cells) != PLAN_CELL_COUNT
        or [cell["ordinal"] for cell in cells] != list(range(PLAN_CELL_COUNT))
        or Counter(cell["arm_id"] for cell in cells) != {"A1": 280, "A2": 280}
    ):
        raise CohortFreezeError("current plan cardinality or order changed")
    sentinel_ordinals = _resolve_sentinel_ordinals(cells, sentinel)
    plan_cells = []
    for cell in cells:
        plain = {key: value for key, value in cell.items() if not key.startswith("_")}
        plan_cells.append(plain)
    optimizer_ceiling = sum(cell["max_candidate_solves"] for cell in plan_cells)
    body = {
        "analysis_custody_file_sha256": CUSTODY_FILE_SHA256,
        "analysis_plan_file_sha256": ANALYSIS_FILE_SHA256,
        "execution_policy_file_sha256": EXECUTION_POLICY_FILE_SHA256,
        "cell_count": PLAN_CELL_COUNT,
        "cells": plan_cells,
        "formal_cost_ceiling": {
            "certifier_fixed_tree_replay_ceiling": optimizer_ceiling,
            "combined_optimizer_and_certifier_ceiling": 2 * optimizer_ceiling,
            "initial_fixed_tree_reconstruction_unique_context_count": (
                INITIAL_CONTEXT_COUNT
            ),
            "per_shard_initial_fixed_tree_reconstruction_ceiling": PLAN_CELL_COUNT,
            "optimizer_fixed_tree_solve_ceiling": optimizer_ceiling,
            "total_per_shard_execution_ceiling": (
                2 * optimizer_ceiling + PLAN_CELL_COUNT
            ),
        },
        "manifest_file_sha256": MANIFEST_FILE_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "ordering": (
            "member_records-then-payload_records-then-"
            "initial_candidate_resolutions-then-optimizer_arms-v1"
        ),
        "schema": PLAN_SCHEMA,
        "sentinel_ordinals": list(sentinel_ordinals),
        "sentinel_plan_file_sha256": SENTINEL_FILE_SHA256,
        "version": VERSION,
    }
    if sha256_record(body) != CURRENT_PLAN_SHA256:
        raise CohortFreezeError("independent current-plan digest changed")
    return {"cells": cells, "plan_sha256": CURRENT_PLAN_SHA256}


def _current_plan_membership(
    cells: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    sentinel = set(SENTINEL_ORDINALS)
    for cell in cells:
        reasons: list[str] = []
        if cell["ordinal"] in sentinel:
            reasons.append("frozen-sentinel")
        if cell["confirmatory_core_member"] is True:
            reasons.append("confirmatory-core-complete-census")
        if cell["_production_resolution_stratum"] == "legacy-alias":
            reasons.append("exact-legacy-alias-negative-control-complete-census")
        if not reasons:
            continue
        records.append(
            {
                "arm_id": cell["arm_id"],
                "capacity_factor": cell["capacity_factor"],
                "capacity_id": cell["capacity_id"],
                "confirmatory_core_member": cell["confirmatory_core_member"],
                "member_id": cell["member_id"],
                "ordinal": cell["ordinal"],
                "payload_words": cell["payload_words"],
                "plan_cell_sha256": cell["plan_cell_sha256"],
                "production_resolution_stratum": cell[
                    "_production_resolution_stratum"
                ],
                "selection_reasons": reasons,
            }
        )
    if len(records) != 292:
        raise CohortFreezeError("current-plan base cohort count changed")
    return records


def _restricted_membership(
    causal_envelope: Mapping[str, Any],
) -> list[dict[str, Any]]:
    if (
        causal_envelope.get("protocol_sha256") != CAUSAL_SHA256
        or sha256_record(causal_envelope["protocol"]) != CAUSAL_SHA256
    ):
        raise CohortFreezeError("causal protocol self-digest changed")
    design = causal_envelope["protocol"]["designs"]["restricted_four_state_sham"]
    if design["plan_sha256"] != RESTRICTED_PLAN_SHA256:
        raise CohortFreezeError("restricted plan digest changed")
    cells = design["cells"]
    for cell in cells:
        body = {key: value for key, value in cell.items() if key != "cell_sha256"}
        if sha256_record(body) != cell["cell_sha256"]:
            raise CohortFreezeError("restricted cell self-digest changed")
    eligible = [cell for cell in cells if cell["confirmatory_core_member"] is True]
    groups: dict[str, list[Mapping[str, Any]]] = {}
    for cell in eligible:
        topology_key_sha256 = sha256_record(
            {
                "main_benchmark_fixed_tree_sha256": cell[
                    "main_benchmark_fixed_tree_sha256"
                ],
                "sham_fixed_tree_sha256": cell["sham_fixed_tree_sha256"],
            }
        )
        groups.setdefault(topology_key_sha256, []).append(cell)
    records: list[dict[str, Any]] = []
    for topology_key_sha256, group in groups.items():
        cell = min(group, key=lambda item: int(item["ordinal"]))
        records.append(
            {
                "capacity_factor": cell["capacity_factor"],
                "capacity_id": cell["capacity_id"],
                "cell_sha256": cell["cell_sha256"],
                "member_id": cell["member_id"],
                "ordinal": cell["ordinal"],
                "payload_words": cell["payload_words"],
                "selection_reason": (
                    "lowest-ordinal-representative-of-distinct-fixed-state-"
                    "topology-in-confirmatory-core"
                ),
                "sham_state": cell["sham_state"],
                "topology_key_sha256": topology_key_sha256,
            }
        )
    records.sort(key=lambda item: int(item["ordinal"]))
    if (
        len(eligible) != 384
        or len(records) != 192
        or len({item["topology_key_sha256"] for item in records}) != 192
    ):
        raise CohortFreezeError("restricted topology cohort count changed")
    return records


def _local_control_membership(
    control_envelope: Mapping[str, Any],
) -> list[dict[str, Any]]:
    if (
        control_envelope.get("manifest_sha256") != LOCAL_CONTROL_SHA256
        or sha256_record(control_envelope["manifest"]) != LOCAL_CONTROL_SHA256
    ):
        raise CohortFreezeError("local control manifest self-digest changed")
    manifest = control_envelope["manifest"]
    if (
        manifest["complete_population_rule"]["control_record_count"] != 6
        or manifest["complete_population_rule"][
            "all_case_arm_cross_product_records_required"
        ]
        is not True
    ):
        raise CohortFreezeError("local control population changed")
    records = []
    for ordinal, record in enumerate(manifest["compile_records"]):
        body = {
            key: value
            for key, value in record.items()
            if key != "record_sha256"
        }
        if sha256_record(body) != record["record_sha256"]:
            raise CohortFreezeError("local control record self-digest changed")
        records.append(
            {
                "arm_id": record["arm_id"],
                "case_id": record["case_id"],
                "case_sha256": record["case_sha256"],
                "ordinal": ordinal,
                "record_sha256": record["record_sha256"],
                "selection_reason": (
                    "complete-prespecified-zero-edge-local-only-control-"
                    "population"
                ),
            }
        )
    if len(records) != 6:
        raise CohortFreezeError("local control membership count changed")
    return records


def build_freeze() -> dict[str, Any]:
    manifest_raw, manifest = _load_json(MANIFEST_PATH, MANIFEST_FILE_SHA256)
    sentinel_raw, sentinel = _load_json(SENTINEL_PATH, SENTINEL_FILE_SHA256)
    analysis_raw, _ = _load_json(ANALYSIS_PATH, ANALYSIS_FILE_SHA256)
    custody_raw, _ = _load_json(CUSTODY_PATH, CUSTODY_FILE_SHA256)
    policy_raw, _ = _load_json(
        EXECUTION_POLICY_PATH, EXECUTION_POLICY_FILE_SHA256
    )
    causal_raw, causal = _load_json(CAUSAL_PATH, CAUSAL_FILE_SHA256)
    local_control_raw, local_control = _load_json(
        LOCAL_CONTROL_PATH, LOCAL_CONTROL_FILE_SHA256
    )
    local_control_verification_raw, _ = _load_json(
        LOCAL_CONTROL_VERIFICATION_PATH,
        LOCAL_CONTROL_VERIFICATION_FILE_SHA256,
    )
    current_plan = _reconstruct_current_plan(manifest, sentinel)
    current_members = _current_plan_membership(current_plan["cells"])
    restricted_members = _restricted_membership(causal)
    local_control_members = _local_control_membership(local_control)
    bindings = [
        _binding(MANIFEST_PATH, manifest_raw, inner=MANIFEST_SHA256),
        _binding(SENTINEL_PATH, sentinel_raw),
        _binding(ANALYSIS_PATH, analysis_raw),
        _binding(CUSTODY_PATH, custody_raw),
        _binding(EXECUTION_POLICY_PATH, policy_raw),
        _binding(CAUSAL_PATH, causal_raw, inner=CAUSAL_SHA256),
        _binding(
            LOCAL_CONTROL_PATH,
            local_control_raw,
            inner=LOCAL_CONTROL_SHA256,
        ),
        _binding(
            LOCAL_CONTROL_VERIFICATION_PATH,
            local_control_verification_raw,
        ),
    ]
    body = {
        "additive_augmentation_policy": {
            "allowed_event_classes": [
                "registered-structural-lowering-failure",
                "registered-compiler-failure",
                "registered-fabric-correctness-failure",
                "registered-scientific-counterexample",
            ],
            "complete_event_census_required": True,
            "deletion_or_replacement_forbidden": True,
            "event_identity_rule": (
                "append every event in an already frozen upstream denominator "
                "in source order; no scientific metric or gain may be queried"
            ),
            "failed_without_compilable_source_disposition": (
                "retain as required-no-compile-artifact; never drop from the "
                "denominator or silently replace"
            ),
            "favorable_outcome_addition_forbidden": True,
            "membership_is_additive_only": True,
            "no_manual_case_choice": True,
        },
        "base_membership": {
            "current_sham_enabled_plan": {
                "count": len(current_members),
                "members": current_members,
                "selection_union": [
                    "all-eight-frozen-sentinel-ordinals",
                    "all-cells-for-all-24-confirmatory-core-parents",
                    "all-cells-for-all-20-legacy-alias-parents",
                ],
                "source_cell_count": PLAN_CELL_COUNT,
                "source_plan_sha256": current_plan["plan_sha256"],
            },
            "restricted_fixed_state_core": {
                "count": len(restricted_members),
                "members": restricted_members,
                "selection_rule": (
                    "within confirmatory_core_member=true, hash the ordered "
                    "(main_benchmark_fixed_tree_sha256,"
                    "sham_fixed_tree_sha256) record and retain the lowest "
                    "source ordinal for every distinct hash"
                ),
                "source_cell_count": 1120,
                "source_plan_sha256": RESTRICTED_PLAN_SHA256,
            },
            "zero_edge_local_only_controls": {
                "count": len(local_control_members),
                "members": local_control_members,
                "selection_rule": (
                    "complete case-by-arm cross product from the independently "
                    "verified analytic zero-edge/local-only control manifest"
                ),
                "source_manifest_sha256": LOCAL_CONTROL_SHA256,
            },
            "total_frozen_base_records": len(current_members)
            + len(restricted_members)
            + len(local_control_members),
        },
        "bindings": bindings,
        "campaign_resume_gate": {
            "compiler_cohort_freeze_must_independently_verify": True,
            "local_zero_edge_control_closure_is_satisfied": True,
            "local_zero_edge_control_closure_is_not_a_reason_to_select_or_filter_local_optimizer_outcomes": True,
            "no_additional_campaign_a_or_causal_outcome_access_before_verification": True,
        },
        "claim_boundary": {
            "compiler_executed": False,
            "compiler_success_rate_known": False,
            "fabric_simulator_executed": False,
            "optimizer_outcomes_used_for_membership": False,
            "physical_wse3_executed": False,
            "scientific_outcome_values_inspected_by_builder": False,
            "structural_lowering_outcomes_used_for_base_membership": False,
        },
        "freeze_boundary": {
            "builder_forbidden_input_classes": [
                "diagnostics/**/shards/outcome-*.json",
                "campaign-aggregate-or-replay-outcomes",
                "optimizer-result-fields",
                "compiler-output-trees",
                "fabric-or-physical-timing",
            ],
            "builder_input_paths": [item["path"] for item in bindings],
            "prior_exposure_disclosure": {
                "campaign_a_retained_shards": 8,
                "campaign_a_unique_retained_ordinals": list(SENTINEL_ORDINALS),
                "older_unretained_diagnostic_executions": 1,
                "older_unretained_diagnostic_unique_ordinal": 0,
                "scientific_values_used_for_this_freeze": False,
                "source_of_custody_facts": (
                    "primary_sham_causal_followup_protocol_v1.json"
                ),
            },
            "status": (
                "base-membership-and-additive-rules-frozen-after-disclosed-"
                "sentinel-exposure-before-any-additional-outcome-access"
            ),
        },
        "mandatory_zero_edge_control_closure": {
            "addition_is_mechanical_not_discretionary": True,
            "compiler_or_source_generation_may_start_before_closure": False,
            "control_id": "qeq-zero-edge-local-only-complete-control-population",
            "exact_control_manifest_bound": True,
            "manifest_file_sha256": LOCAL_CONTROL_FILE_SHA256,
            "manifest_sha256": LOCAL_CONTROL_SHA256,
            "status": "closed-for-base-membership-E17-L4-execution-still-pending",
            "verification_file_sha256": (
                LOCAL_CONTROL_VERIFICATION_FILE_SHA256
            ),
        },
        "ordering": {
            "base_population_order": [
                "current-sham-enabled-plan-by-ordinal",
                "restricted-fixed-state-core-by-source-ordinal",
                "zero-edge-local-only-control-manifest-order",
            ],
            "current_reason_order": [
                "frozen-sentinel",
                "confirmatory-core-complete-census",
                "exact-legacy-alias-negative-control-complete-census",
            ],
            "deduplication": (
                "within a source population use its source ordinal; never "
                "deduplicate across the three scientifically distinct sources"
            ),
        },
        "preclosure_draft_disposition": {
            "additional_optimizer_or_causal_outcome_executions_between_drafts": 0,
            "eligible_as_final_freeze": False,
            "file_sha256": PRECLOSURE_DRAFT_FILE_SHA256,
            "freeze_sha256": PRECLOSURE_DRAFT_SHA256,
            "reason_superseded": (
                "the required zero-edge/local-only population had not yet "
                "been byte-defined or included"
            ),
            "receipt_file_sha256": PRECLOSURE_DRAFT_RECEIPT_FILE_SHA256,
            "retained_repo_relative_root": (
                "diagnostics/experiment017-compiler-cohort-preclosure-draft-v1"
            ),
        },
        "schema": SCHEMA,
        "status": (
            "prospective-base-compiler-cohort-including-zero-edge-controls-"
            "frozen-with-additive-failure-census-frozen"
        ),
        "version": VERSION,
    }
    return {
        "freeze": body,
        "freeze_sha256": sha256_record(body),
        "freeze_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-freeze-field-v1"
        ),
    }


def write_freeze(path: Path) -> dict[str, Any]:
    value = build_freeze()
    data = canonical_json_bytes(value) + b"\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise CohortFreezeError("freeze exists with different bytes")
        return value
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.", suffix=".tmp", dir=path.parent
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
    return value


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT_PATH)
    arguments = parser.parse_args(argv)
    try:
        value = write_freeze(arguments.output.resolve())
    except (OSError, CohortFreezeError) as error:
        raise SystemExit(f"compiler cohort freeze build failed: {error}")
    print(
        canonical_json_bytes(
            {
                "current_plan_member_count": value["freeze"]["base_membership"][
                    "current_sham_enabled_plan"
                ]["count"],
                "freeze_sha256": value["freeze_sha256"],
                "restricted_topology_member_count": value["freeze"][
                    "base_membership"
                ]["restricted_fixed_state_core"]["count"],
                "status": "compiler-cohort-freeze-built",
                "total_frozen_base_records": value["freeze"][
                    "base_membership"
                ]["total_frozen_base_records"],
            }
        ).decode("ascii")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
