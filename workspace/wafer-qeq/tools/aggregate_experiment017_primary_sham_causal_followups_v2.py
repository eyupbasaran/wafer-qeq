#!/usr/bin/env python3
"""Validate and aggregate complete privacy-safe Experiment 017 v2 campaigns.

This tool executes no causal cell.  It accepts one explicit frozen scientific
design, revalidates the append-only campaign lifecycle and every canonical
shard, retains every terminal outcome/failure/censor in the exact denominator,
and emits a canonical self-hashed descriptive artifact.

Design L is a two-campaign design: the legacy-only campaign and its newly run
matched sham-enabled counterpart are both required and must share one exact
execution-source/environment closure.  No prior Campaign A shard is accepted.

The artifact is estimand-ready bookkeeping, not an inferential result.  It
does not establish authentication, preregistration, chemistry relevance,
compiler/runtime/Fabric/WSE-3 execution, global optimizer optimality, or
performance.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
import os
from pathlib import Path
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in os.sys.path:
    os.sys.path.insert(0, str(ROOT))

from tools import (  # noqa: E402
    run_experiment017_primary_sham_causal_campaign_v2 as campaign,
)
from tools import (  # noqa: E402
    certify_experiment017_restricted_fixed_state_optimality_v2 as optimality_certifier,
)
from tools import (  # noqa: E402
    run_experiment017_primary_sham_causal_followups_v2 as runner,
)
from tools import (  # noqa: E402
    verify_experiment017_primary_sham_causal_shards_v2 as shard_validator,
)


AGGREGATOR_PATH = Path(__file__).resolve()
GEOMETRY_RECEIPT_PATH = (
    ROOT
    / "evidence"
    / "experiment017-rectilinear-development-20260727"
    / "rectilinear-primary-sham-geometry-search-receipt.json"
)
AGGREGATE_SCHEMA = "waferqeq.experiment017-primary-sham-causal-followup-aggregate"
BUNDLE_SCHEMA = "waferqeq.experiment017-primary-sham-causal-followup-aggregate-bundle"
AGGREGATE_VERSION = 2
ENVELOPE_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"
SCIENTIFIC_DESIGNS = (
    runner.DESIGN_S,
    runner.DESIGN_M,
    runner.DESIGN_L,
)
SCIENTIFIC_FIELDS = tuple(runner.SCIENTIFIC_FIELDS)
ANALYTICAL_PROOF_CHECKS = {
    "all_five_scientific_fields_attain_exact_bound": True,
    "canonical_state_binding_recomputed": True,
    "directed_edge_payload_bounds_recomputed": True,
    "fixed_tree_and_workload_bindings_recomputed": True,
    "payload_word_hops_and_transit_words_fixed": True,
    "root_terminal_depth_bound_recomputed": True,
    "schedule_legality_and_resources_recomputed": True,
    "validated_exact_frozen_S_cell_consumed": True,
}
ANALYTICAL_PROOF_RECORD_KEYS = {
    "abstract_profile_sha256",
    "analytical_edge_batch_lower_bounds",
    "analytical_lower_bounds",
    "checks",
    "claim_boundary",
    "design_id",
    "execution_plan_sha256",
    "execution_source_closure_sha256",
    "fixed_objective_terms",
    "fixed_tree_sha256",
    "input_shard_record_sha256",
    "observed_scientific_tuple",
    "ordinal",
    "plan_cell_sha256",
    "proof_method",
    "protocol_file_sha256",
    "protocol_sha256",
    "schedule_sha256",
    "schema",
    "status",
    "version",
    "workload_sha256",
}
MAX_CAMPAIGN_SHARD_ENTRIES = max(runner.CELL_COUNTS.values())
MAX_CAMPAIGN_TOTAL_SHARD_BYTES = MAX_CAMPAIGN_SHARD_ENTRIES * runner.MAX_JSON_BYTES
FROZEN_PROTOCOL_FILE_SHA256 = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
FROZEN_PROTOCOL_SHA256 = (
    "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
)
FROZEN_DISCLOSURE_FILE_SHA256 = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
FROZEN_DISCLOSURE_RECORD_SHA256 = (
    "a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86"
)
FROZEN_PLAN_SHA256 = {
    runner.DESIGN_S: "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3",
    runner.DESIGN_M: "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251",
    runner.DESIGN_L: "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab",
    runner.DESIGN_L_NEW_SHAM: (
        "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
    ),
}
FROZEN_CELL_COUNTS = {
    runner.DESIGN_S: 1120,
    runner.DESIGN_M: 1120,
    runner.DESIGN_L: 560,
    runner.DESIGN_L_NEW_SHAM: 560,
}
FROZEN_NEW_EXECUTION_CELL_DENOMINATOR = 3360
EXECUTION_CLOSURE_SCOPE = (
    "sha256-of-canonical-causal-execution-source-files-and-runtime-environment-v2"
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
PRIVACY_CUSTODY_BOUNDARY = {
    "campaign_a_raw_lifecycle_receipts_read": False,
    "campaign_a_raw_outcome_shards_read": False,
    "campaign_a_sanitized_disclosure_file_sha256": FROZEN_DISCLOSURE_FILE_SHA256,
    "campaign_a_sanitized_disclosure_record_sha256": FROZEN_DISCLOSURE_RECORD_SHA256,
    "prior_campaign_a_wall_time_eligible": False,
}
REGISTERED_STRATUM_DENOMINATORS = {
    "a": {"1": 480, "2": 320, "3": 192, "4": 96, "5": 32},
    "a_source_edge_scope": {
        "a=1-source-edge-unmatched": 480,
        "a>=2-source-edge-matched": 640,
    },
    "b_parameter": {
        "1": 240,
        "2": 240,
        "3": 160,
        "4": 160,
        "5": 96,
        "6": 96,
        "7": 48,
        "8": 48,
        "9": 16,
        "10": 16,
    },
    "c": {"2": 480, "3": 320, "4": 192, "5": 96, "6": 32},
    "capacity_id": {"2p": 560, "p": 560},
    "confirmatory_core_member": {"false": 736, "true": 384},
    "payload_words": {"1": 560, "2": 560},
    "path_turn_count_stratum": {
        "main(A0,A1,I0,I1)=1,1,1,1|sham(A0,A1,I0,I1)=2,1,1,1": 480,
        "main(A0,A1,I0,I1)=1,1,1,1|sham(A0,A1,I0,I1)=3,1,1,1": 640,
    },
    "production_resolution_stratum": {
        "explicit-retained": 800,
        "legacy-alias": 320,
    },
}
REGISTERED_PARENT_DENOMINATORS = {
    "all70": 70,
    "confirmatory_core24": 24,
}
CLAIM_BOUNDARY = {
    "aggregate_streams_shards_with_bounded_compact_retention": True,
    "artifact_is_descriptive_and_estimand_ready_not_inferential": True,
    "candidate_or_solver_cap_is_right_censoring_not_local_optimality": True,
    "chemistry_relevance_verified": False,
    "compiler_or_csl_execution_verified": False,
    "cryptographic_authenticity_verified": False,
    "descriptive_percentages_are_p_values": False,
    "device_legality_verified": False,
    "evidence_eligible": False,
    "fabric_simulator_execution_verified": False,
    "failed_or_censored_cells_excluded": False,
    "global_optimizer_optimality_claimed": False,
    "partial_pair_or_quartet_inference_allowed": False,
    "physical_wse3_execution_verified": False,
    "prior_campaign_a_shards_pair_eligible": False,
    "prior_campaign_a_wall_time_eligible": False,
    "runtime_execution_verified": False,
    "scientific_wall_time_or_throughput_eligible": False,
    "self_hash_establishes_authenticity": False,
    "timing_or_throughput_claimed": False,
}


class CausalAggregateError(ValueError):
    """Raised when causal campaign aggregation cannot remain fail closed."""


def _assert_privacy_v2_contract() -> None:
    if (
        runner.VERSION != 2
        or runner.PROTOCOL_VERSION != 2
        or runner.SHARD_SCHEMA
        != "waferqeq.experiment017-primary-sham-causal-followup-outcome-shard"
        or runner.PROTOCOL_FILE_SHA256 != FROZEN_PROTOCOL_FILE_SHA256
        or runner.PROTOCOL_SHA256 != FROZEN_PROTOCOL_SHA256
        or runner.DISCLOSURE_FILE_SHA256 != FROZEN_DISCLOSURE_FILE_SHA256
        or runner.DISCLOSURE_RECORD_SHA256 != FROZEN_DISCLOSURE_RECORD_SHA256
        or runner.PLAN_SHA256 != FROZEN_PLAN_SHA256
        or runner.CELL_COUNTS != FROZEN_CELL_COUNTS
        or sum(runner.CELL_COUNTS.values()) != FROZEN_NEW_EXECUTION_CELL_DENOMINATOR
    ):
        raise CausalAggregateError("privacy-v2 protocol, plan, or census changed")


def _validate_privacy_safe_source_paths(files: Sequence[Mapping[str, Any]]) -> None:
    expected_disclosure = runner.DISCLOSURE_RELATIVE_PATH.as_posix()
    paths = [item["path"] for item in files]
    if paths.count(expected_disclosure) != 1:
        raise CausalAggregateError(
            "execution closure lacks the unique sanitized Campaign-A disclosure"
        )
    disclosure = files[paths.index(expected_disclosure)]
    if disclosure["sha256"] != FROZEN_DISCLOSURE_FILE_SHA256:
        raise CausalAggregateError("sanitized Campaign-A disclosure binding changed")
    for path in paths:
        normalized = path.replace("\\", "/")
        parts = normalized.split("/")
        if (
            normalized != path
            or path.startswith("/")
            or ":" in parts[0]
            or any(part in {"", ".", ".."} for part in parts)
            or parts[0].lower() == "diagnostics"
            or path in KNOWN_PRIVATE_SOURCE_PATHS
            or any(path.endswith(suffix) for suffix in PRIVATE_SOURCE_SUFFIXES)
        ):
            raise CausalAggregateError(
                "execution closure contains a private or noncanonical source path"
            )


def _reject_outcome_timing_evidence(value: object, *, context: str) -> None:
    if type(value) is dict:
        for key, nested in value.items():
            if type(key) is not str:
                raise CausalAggregateError(f"{context} contains a non-string key")
            normalized = key.lower().replace("-", "_")
            if (
                "throughput" in normalized
                or "elapsed" in normalized
                or "duration" in normalized
                or ("wall" in normalized and "time" in normalized)
            ):
                raise CausalAggregateError(
                    f"{context} contains scientifically ineligible timing evidence"
                )
            _reject_outcome_timing_evidence(nested, context=context)
    elif type(value) is list:
        for nested in value:
            _reject_outcome_timing_evidence(nested, context=context)
    elif type(value) is str:
        normalized = value.lower().replace("-", "_")
        if any(
            token in normalized
            for token in (
                "wall_time",
                "wall clock",
                "throughput",
                "elapsed_seconds",
                "duration_seconds",
            )
        ):
            raise CausalAggregateError(
                f"{context} contains scientifically ineligible timing evidence"
            )


def _is_sha256(value: object) -> bool:
    return (
        type(value) is str
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _require_directory(path: Path, *, context: str) -> Path:
    if path.is_symlink() or not path.is_dir():
        raise CausalAggregateError(f"{context} is not a nonsymlink directory")
    return path.resolve(strict=True)


def _require_scientific_design(design_id: str) -> str:
    _assert_privacy_v2_contract()
    if type(design_id) is not str or design_id not in SCIENTIFIC_DESIGNS:
        raise CausalAggregateError("aggregate design must be exactly one of S, M, or L")
    return design_id


def _counter_record(counter: Counter[str]) -> dict[str, int]:
    return {key: counter[key] for key in sorted(counter)}


def _bool_label(value: bool) -> str:
    return "true" if value else "false"


def _plan_for(
    context: Mapping[str, Any],
    design_id: str,
) -> Mapping[str, Any]:
    try:
        plan = runner._mode_plan(context, design_id)
    except (KeyError, TypeError, runner.CausalFollowupRunnerError) as error:
        raise CausalAggregateError("frozen causal plan is unavailable") from error
    expected_count = runner.CELL_COUNTS[design_id]
    cells = plan.get("cells") if type(plan) is dict else None
    if (
        type(cells) is not list
        or len(cells) != expected_count
        or plan.get("plan_sha256") != runner.PLAN_SHA256[design_id]
        or [cell.get("ordinal") for cell in cells] != list(range(expected_count))
    ):
        raise CausalAggregateError("frozen causal plan identity or order changed")
    return plan


def _boundary_edge_geometry_bindings(
    context: Mapping[str, Any],
) -> dict[str, dict[str, str]]:
    manifest = context.get("manifest_envelope", {}).get("manifest", {})
    members = manifest.get("member_records") if type(manifest) is dict else None
    if type(members) is not list or len(members) != 70:
        raise CausalAggregateError("geometry parent catalog changed")
    try:
        raw = runner._read_regular(GEOMETRY_RECEIPT_PATH)
        envelope = runner._parse_canonical(raw, trailing_lf=True)
    except (OSError, runner.CausalFollowupRunnerError) as error:
        raise CausalAggregateError(str(error)) from error
    registered_source = manifest.get("registered_source")
    receipt = envelope.get("receipt") if type(envelope) is dict else None
    receipt_members = receipt.get("member_records") if type(receipt) is dict else None
    if (
        type(registered_source) is not dict
        or runner.sha256_bytes(raw)
        != registered_source.get("geometry_receipt_file_sha256")
        or type(receipt) is not dict
        or envelope.get("receipt_sha256")
        != registered_source.get("geometry_receipt_inner_sha256")
        or runner.sha256_record(receipt) != envelope.get("receipt_sha256")
        or type(receipt_members) is not list
    ):
        raise CausalAggregateError("pinned geometry receipt changed")
    receipt_by_member = {
        item.get("member_id"): item
        for item in receipt_members
        if type(item) is dict and type(item.get("member_id")) is str
    }
    bindings: dict[str, dict[str, str]] = {}
    for member in members:
        if type(member) is not dict:
            raise CausalAggregateError("geometry parent record changed")
        member_id = member.get("member_id")
        geometry_sha256 = member.get("geometry_record_sha256")
        geometry_record = receipt_by_member.get(member_id)
        if (
            type(member_id) is not str
            or not member_id
            or member_id in bindings
            or not _is_sha256(geometry_sha256)
            or type(geometry_record) is not dict
            or runner.sha256_record(geometry_record) != geometry_sha256
        ):
            raise CausalAggregateError("geometry binding changed")
        nuisance = geometry_record.get("nuisance_ledger")
        residual = (
            nuisance.get("mechanism_and_residual_differences")
            if type(nuisance) is dict
            else None
        )
        boundary_counts = (
            residual.get("canonical_mesh_boundary_edge_counts")
            if type(residual) is dict
            else None
        )
        turn_counts = (
            residual.get("path_turn_counts") if type(residual) is dict else None
        )

        def vector_label(ledger: object, *, name: str) -> str:
            if (
                type(ledger) is not dict
                or set(ledger) != {"equal", "main", "sham"}
                or type(ledger["equal"]) is not bool
            ):
                raise CausalAggregateError(f"{name} nuisance record changed")
            vectors = []
            for condition in ("main", "sham"):
                value = ledger[condition]
                if (
                    type(value) is not dict
                    or set(value) != {"A0", "A1", "I0", "I1"}
                    or any(
                        type(value[key]) is not int or value[key] < 0 for key in value
                    )
                ):
                    raise CausalAggregateError(f"{name} count tuple changed")
                vectors.append(
                    f"{condition}(A0,A1,I0,I1)="
                    + ",".join(str(value[key]) for key in ("A0", "A1", "I0", "I1"))
                )
            if ledger["equal"] is not (ledger["main"] == ledger["sham"]):
                raise CausalAggregateError(f"{name} equality flag changed")
            return "|".join(vectors)

        bindings[member_id] = {
            "count_stratum": vector_label(boundary_counts, name="boundary-edge"),
            "geometry_record_sha256": geometry_sha256,
            "turn_count_stratum": vector_label(turn_counts, name="path-turn"),
        }
    return bindings


def _bind_boundary_edge_geometry(
    index: Sequence[Mapping[str, Any]],
    bindings: Mapping[str, Mapping[str, str]],
) -> list[dict[str, Any]]:
    result = []
    for item in index:
        member_id = item.get("member_id")
        if member_id not in bindings:
            raise CausalAggregateError("outcome parent lacks geometry binding")
        result.append(
            {
                **item,
                "boundary_edge_count_stratum": bindings[member_id]["count_stratum"],
                "boundary_edge_geometry_record_sha256": bindings[member_id][
                    "geometry_record_sha256"
                ],
                "path_turn_count_stratum": bindings[member_id]["turn_count_stratum"],
            }
        )
    return result


def _validate_closure(value: object) -> dict[str, Any]:
    if type(value) is not dict or set(value) != {
        "closure_sha256",
        "closure_sha256_scope",
        "file_count",
        "files",
        "runtime_environment",
    }:
        raise CausalAggregateError("execution source closure shape changed")
    files = value["files"]
    if type(files) is not list or value["file_count"] != len(files) or not files:
        raise CausalAggregateError("execution source closure denominator changed")
    paths: list[str] = []
    for item in files:
        if (
            type(item) is not dict
            or set(item) != {"byte_count", "path", "sha256"}
            or type(item["byte_count"]) is not int
            or item["byte_count"] < 0
            or type(item["path"]) is not str
            or not item["path"]
            or not _is_sha256(item["sha256"])
        ):
            raise CausalAggregateError("execution source file binding changed")
        paths.append(item["path"])
    if paths != sorted(paths) or len(set(paths)) != len(paths):
        raise CausalAggregateError(
            "execution source closure paths are not sorted and unique"
        )
    payload = {
        "files": files,
        "runtime_environment": value["runtime_environment"],
    }
    if (
        value["closure_sha256_scope"] != EXECUTION_CLOSURE_SCOPE
        or not _is_sha256(value["closure_sha256"])
        or value["closure_sha256"] != runner.sha256_record(payload)
    ):
        raise CausalAggregateError("execution source closure self-hash changed")
    _validate_privacy_safe_source_paths(files)
    return value


def _campaign_snapshot(
    campaign_root: Path,
    design_id: str,
    *,
    require_complete: bool,
    expected_ordinals: Sequence[int] | None = None,
) -> dict[str, Any]:
    """Adapt and independently cross-check the lifecycle driver's audit."""

    root = _require_directory(campaign_root, context="campaign root")
    if require_complete is not True:
        raise CausalAggregateError(
            "causal aggregation accepts only exact completed campaigns"
        )
    expected = list(range(runner.CELL_COUNTS[design_id]))
    if expected_ordinals is not None and list(expected_ordinals) != expected:
        raise CausalAggregateError(
            "aggregate campaign ordinal request is not the full denominator"
        )
    shard_paths, shard_resources = _bounded_shard_inventory(
        root,
        design_id,
        expected,
    )
    try:
        audit = campaign.audit_campaign(root, design_id)
        preflight = campaign._load_preflight(root, design_id)
    except (OSError, campaign.CampaignError) as error:
        raise CausalAggregateError(str(error)) from error
    expected_audit_keys = {
        "administrative_timing_omitted_and_scientifically_ineligible",
        "all_stages_passed_not_implied",
        "campaign_root",
        "design_id",
        "execution_plan_sha256",
        "execution_source_closure_sha256",
        "invocation_count",
        "matrix_complete",
        "ordinal_sequence_sha256",
        "preflight_record_sha256",
        "registered_denominator",
        "shard_count",
        "status",
    }
    closure = _validate_closure(
        preflight.get("record", {}).get("execution_source_closure")
    )
    if (
        type(audit) is not dict
        or set(audit) != expected_audit_keys
        or audit.get("status") != "exact-denominator-causal-campaign-audit-complete"
        or audit.get("campaign_root") != str(root)
        or audit.get("design_id") != design_id
        or audit.get("execution_plan_sha256") != runner.PLAN_SHA256[design_id]
        or audit.get("execution_source_closure_sha256") != closure["closure_sha256"]
        or audit.get("registered_denominator") != len(expected)
        or audit.get("shard_count") != len(expected)
        or audit.get("matrix_complete") is not True
        or audit.get("all_stages_passed_not_implied") is not True
        or audit.get("ordinal_sequence_sha256") != runner.sha256_record(expected)
        or audit.get("preflight_record_sha256") != preflight.get("record_sha256")
    ):
        raise CausalAggregateError("complete campaign audit contract changed")
    binding_map: dict[int, dict[str, Any]] = {}
    for ordinal, filename in enumerate(_expected_filenames(design_id, expected)):
        try:
            binding = campaign._validate_shard(
                root / "shards" / filename,
                ordinal=ordinal,
                preflight=preflight,
            )
        except (OSError, campaign.CampaignError) as error:
            raise CausalAggregateError(str(error)) from error
        binding_map[ordinal] = {"ordinal": ordinal, **binding}
    return {
        "audit_record_sha256": runner.sha256_record(audit),
        "binding_map": binding_map,
        "completed_ordinals": expected,
        "execution_source_closure": closure,
        "root": root,
        "shard_paths": shard_paths,
        "shard_resource_usage": shard_resources,
    }


def _expected_filenames(
    design_id: str,
    ordinals: Sequence[int],
) -> tuple[str, ...]:
    prefix = runner.DESIGN_FILE_PREFIX[design_id]
    return tuple(f"{prefix}-outcome-{ordinal:04d}.json" for ordinal in ordinals)


def _bounded_shard_inventory(
    root: Path,
    design_id: str,
    ordinals: Sequence[int],
) -> tuple[tuple[Path, ...], dict[str, int]]:
    if len(ordinals) > MAX_CAMPAIGN_SHARD_ENTRIES:
        raise CausalAggregateError("campaign shard entry budget exceeded")
    shard_dir = _require_directory(root / "shards", context="campaign shard path")
    entries: list[Path] = []
    total_bytes = 0
    with os.scandir(shard_dir) as iterator:
        for directory_entry in iterator:
            if len(entries) >= MAX_CAMPAIGN_SHARD_ENTRIES:
                raise CausalAggregateError("campaign shard entry budget exceeded")
            path = shard_dir / directory_entry.name
            if (
                path.is_symlink()
                or directory_entry.is_symlink()
                or not directory_entry.is_file(follow_symlinks=False)
            ):
                raise CausalAggregateError(
                    "campaign shard set contains a symlink or non-file"
                )
            size = directory_entry.stat(follow_symlinks=False).st_size
            if size < 0 or size > runner.MAX_JSON_BYTES:
                raise CausalAggregateError("campaign shard byte budget exceeded")
            total_bytes += size
            if total_bytes > MAX_CAMPAIGN_TOTAL_SHARD_BYTES:
                raise CausalAggregateError("campaign-wide shard byte budget exceeded")
            entries.append(path)
    observed_names = [entry.name for entry in entries]
    expected_names = _expected_filenames(design_id, ordinals)
    observed = set(observed_names)
    expected = set(expected_names)
    if len(observed) != len(observed_names) or observed != expected:
        raise CausalAggregateError(
            "campaign shard set differs from the exact design denominator: "
            f"missing={sorted(expected - observed)}, "
            f"extra={sorted(observed - expected)}"
        )
    by_name = {entry.name: entry for entry in entries}
    ordered = tuple(by_name[name] for name in expected_names)
    return ordered, {
        "maximum_campaign_shard_bytes": MAX_CAMPAIGN_TOTAL_SHARD_BYTES,
        "maximum_campaign_shard_entries": MAX_CAMPAIGN_SHARD_ENTRIES,
        "observed_campaign_shard_bytes": total_bytes,
        "observed_campaign_shard_entries": len(ordered),
    }


def _exact_shard_paths(
    root: Path,
    design_id: str,
    ordinals: Sequence[int],
) -> tuple[Path, ...]:
    paths, _resource_usage = _bounded_shard_inventory(root, design_id, ordinals)
    return paths


def _validate_shard_bytes(
    raw: bytes,
    *,
    design_id: str,
    ordinal: int,
    execution_closure: Mapping[str, Any],
    catalog: object | None,
) -> dict[str, Any]:
    try:
        envelope = shard_validator.validate_shard_bytes(
            raw,
            design_id=design_id,
            ordinal=ordinal,
            expected_execution_source_closure=execution_closure,
            catalog=catalog,
        )
    except shard_validator.CausalShardValidationError as error:
        raise CausalAggregateError(str(error)) from error
    record = envelope.get("record") if type(envelope) is dict else None
    if (
        type(record) is not dict
        or record.get("schema") != runner.SHARD_SCHEMA
        or record.get("version") != 2
        or record.get("protocol_file_sha256") != FROZEN_PROTOCOL_FILE_SHA256
        or record.get("protocol_sha256") != FROZEN_PROTOCOL_SHA256
        or record.get("execution_plan_sha256") != FROZEN_PLAN_SHA256[design_id]
    ):
        raise CausalAggregateError("validated shard privacy-v2 binding changed")
    _reject_outcome_timing_evidence(
        record.get("outcome"),
        context=f"validated shard ordinal {ordinal}",
    )
    return envelope


def _validate_analytical_proof_envelope(
    value: object,
    *,
    expected_ordinal: int,
    expected_input_shard_record_sha256: str,
    expected_plan_cell_sha256: str,
    expected_scientific_tuple: object,
    expected_execution_source_closure_sha256: str | None = None,
    expected_execution_plan_sha256: str | None = None,
    expected_protocol_file_sha256: str | None = None,
    expected_protocol_sha256: str | None = None,
    expected_schedule_sha256: str | None = None,
    expected_workload_sha256: str | None = None,
    expected_fixed_tree_sha256: str | None = None,
) -> dict[str, Any]:
    if type(value) is not dict or set(value) != {
        "record",
        "record_sha256",
        "record_sha256_scope",
    }:
        raise CausalAggregateError("restricted analytical proof envelope is malformed")
    record = value["record"]
    if type(record) is not dict or set(record) != ANALYTICAL_PROOF_RECORD_KEYS:
        raise CausalAggregateError("restricted analytical proof record is malformed")
    digest = value["record_sha256"]
    if (
        not _is_sha256(digest)
        or digest != optimality_certifier.proof_record_sha256(record)
        or value["record_sha256_scope"] != optimality_certifier.PROOF_SCOPE
    ):
        raise CausalAggregateError("restricted analytical proof self-binding changed")
    if (
        record["schema"] != optimality_certifier.PROOF_SCHEMA
        or record["version"] != optimality_certifier.PROOF_VERSION
        or record["status"] != "fixed-tree-five-field-scientific-optimality-certified"
        or record["proof_method"]
        != (
            "independent-fixed-tree-depth-edge-payload-and-fixed-term-"
            "analytical-lower-bounds-v1"
        )
        or record["design_id"] != runner.DESIGN_S
        or record["checks"] != ANALYTICAL_PROOF_CHECKS
        or record["claim_boundary"] != optimality_certifier.CLAIM_BOUNDARY
    ):
        raise CausalAggregateError("restricted analytical proof claim changed")
    if (
        record["ordinal"] != expected_ordinal
        or record["input_shard_record_sha256"] != expected_input_shard_record_sha256
        or record["plan_cell_sha256"] != expected_plan_cell_sha256
    ):
        raise CausalAggregateError("restricted analytical proof shard binding changed")
    expected_bindings = {
        "execution_source_closure_sha256": expected_execution_source_closure_sha256,
        "execution_plan_sha256": expected_execution_plan_sha256,
        "fixed_tree_sha256": expected_fixed_tree_sha256,
        "protocol_file_sha256": expected_protocol_file_sha256,
        "protocol_sha256": expected_protocol_sha256,
        "schedule_sha256": expected_schedule_sha256,
        "workload_sha256": expected_workload_sha256,
    }
    for name, expected in expected_bindings.items():
        if not _is_sha256(record[name]) or (
            expected is not None and record[name] != expected
        ):
            raise CausalAggregateError(
                f"restricted analytical proof {name} binding changed"
            )
    if not _is_sha256(record["abstract_profile_sha256"]):
        raise CausalAggregateError(
            "restricted analytical proof abstract profile binding changed"
        )
    if (
        type(expected_scientific_tuple) is not list
        or len(expected_scientific_tuple) != len(SCIENTIFIC_FIELDS)
        or any(type(item) is not int or item < 0 for item in expected_scientific_tuple)
    ):
        raise CausalAggregateError(
            "restricted analytical proof lacks an estimand-ready scientific tuple"
        )
    observed = record["observed_scientific_tuple"]
    lower_bounds = record["analytical_lower_bounds"]
    fixed_terms = record["fixed_objective_terms"]
    if (
        type(observed) is not dict
        or set(observed) != set(SCIENTIFIC_FIELDS)
        or type(lower_bounds) is not dict
        or set(lower_bounds)
        != {
            "launched_batches",
            "maximum_directed_link_batches",
            "occupied_epochs",
        }
        or type(fixed_terms) is not dict
        or set(fixed_terms) != {"payload_word_hops", "transit_resident_words"}
        or any(type(item) is not int or item < 0 for item in observed.values())
        or any(type(item) is not int or item < 0 for item in lower_bounds.values())
        or any(type(item) is not int or item < 0 for item in fixed_terms.values())
        or [observed[field] for field in SCIENTIFIC_FIELDS] != expected_scientific_tuple
        or observed != {**lower_bounds, **fixed_terms}
    ):
        raise CausalAggregateError(
            "restricted analytical proof does not attain the five-field bound"
        )
    edge_bounds = record["analytical_edge_batch_lower_bounds"]
    if type(edge_bounds) is not list or not edge_bounds:
        raise CausalAggregateError("restricted analytical edge proof is malformed")
    edge_keys = []
    minimum_batch_counts = []
    for edge in edge_bounds:
        if type(edge) is not dict or set(edge) != {
            "directed_edge",
            "minimum_batch_count",
            "total_payload_words",
            "value_ids",
        }:
            raise CausalAggregateError("restricted analytical edge proof is malformed")
        directed_edge = edge["directed_edge"]
        value_ids = edge["value_ids"]
        if (
            type(directed_edge) is not list
            or len(directed_edge) != 2
            or any(type(pe) is not int or pe < 0 for pe in directed_edge)
            or directed_edge[0] == directed_edge[1]
            or type(edge["minimum_batch_count"]) is not int
            or edge["minimum_batch_count"] <= 0
            or type(edge["total_payload_words"]) is not int
            or edge["total_payload_words"] <= 0
            or type(value_ids) is not list
            or not value_ids
            or value_ids != sorted(set(value_ids))
            or any(type(value_id) is not int or value_id < 0 for value_id in value_ids)
        ):
            raise CausalAggregateError("restricted analytical edge proof is malformed")
        edge_keys.append(tuple(directed_edge))
        minimum_batch_counts.append(edge["minimum_batch_count"])
    if (
        edge_keys != sorted(set(edge_keys))
        or lower_bounds["launched_batches"] != sum(minimum_batch_counts)
        or lower_bounds["maximum_directed_link_batches"] != max(minimum_batch_counts)
    ):
        raise CausalAggregateError(
            "restricted analytical edge bounds do not compose to B and L"
        )
    return value


def _analytical_proof_valid_for_index_item(item: Mapping[str, Any]) -> bool:
    proof = item.get("restricted_fixed_state_analytical_proof_envelope")
    try:
        validated = _validate_analytical_proof_envelope(
            proof,
            expected_ordinal=item["ordinal"],
            expected_input_shard_record_sha256=item["record_sha256"],
            expected_plan_cell_sha256=item["plan_cell_sha256"],
            expected_scientific_tuple=item["scientific_tuple"],
        )
    except (CausalAggregateError, KeyError, TypeError):
        return False
    return (
        item.get("restricted_fixed_state_analytical_proof_record_sha256")
        == validated["record_sha256"]
    )


def _read_verified_index(
    snapshot: Mapping[str, Any],
    design_id: str,
    *,
    plan: Mapping[str, Any],
    catalog: object | None = None,
    production_resolution_strata: Sequence[str] | None = None,
) -> list[dict[str, Any]]:
    ordinals = snapshot["completed_ordinals"]
    paths = snapshot.get("shard_paths")
    if type(paths) is not tuple:
        paths = _exact_shard_paths(snapshot["root"], design_id, ordinals)
    closure = snapshot["execution_source_closure"]
    bindings = snapshot["binding_map"]
    if len(plan.get("cells", [])) != len(ordinals):
        raise CausalAggregateError("streamed plan denominator changed")
    if production_resolution_strata is not None and len(
        production_resolution_strata
    ) != len(ordinals):
        raise CausalAggregateError("registered production strata denominator changed")
    index: list[dict[str, Any]] = []
    for ordinal, path in zip(ordinals, paths, strict=True):
        try:
            raw = runner._read_regular(path)
            envelope = _validate_shard_bytes(
                raw,
                design_id=design_id,
                ordinal=ordinal,
                execution_closure=closure,
                catalog=catalog,
            )
            _reject_outcome_timing_evidence(
                envelope["record"]["outcome"],
                context=f"validated shard ordinal {ordinal}",
            )
        except (OSError, runner.CausalFollowupRunnerError) as error:
            raise CausalAggregateError(str(error)) from error
        file_sha256 = runner.sha256_bytes(raw)
        binding = bindings[ordinal]
        if (
            binding["file_sha256"] != file_sha256
            or binding["record_sha256"] != envelope["record_sha256"]
        ):
            raise CausalAggregateError(
                f"lifecycle receipt no longer binds shard ordinal {ordinal}"
            )
        analytical_proof = None
        if design_id == runner.DESIGN_S:
            try:
                analytical_proof = optimality_certifier.certify_validated_s_envelope(
                    envelope,
                    ordinal=ordinal,
                    catalog=catalog,
                    expected_execution_source_closure=closure,
                )
            except optimality_certifier.RestrictedFixedStateOptimalityError as error:
                raise CausalAggregateError(str(error)) from error
            shard_record = envelope["record"]
            cell = shard_record["plan_cell"]
            outcome = shard_record["outcome"]
            schedule = outcome.get("schedule")
            _validate_analytical_proof_envelope(
                analytical_proof,
                expected_ordinal=ordinal,
                expected_input_shard_record_sha256=envelope["record_sha256"],
                expected_plan_cell_sha256=shard_record["plan_cell_sha256"],
                expected_scientific_tuple=_scientific_tuple(outcome),
                expected_execution_source_closure_sha256=closure["closure_sha256"],
                expected_execution_plan_sha256=shard_record.get(
                    "execution_plan_sha256"
                ),
                expected_protocol_file_sha256=shard_record.get("protocol_file_sha256"),
                expected_protocol_sha256=shard_record.get("protocol_sha256"),
                expected_schedule_sha256=outcome.get("schedule_sha256"),
                expected_workload_sha256=cell.get("workload_sha256"),
                expected_fixed_tree_sha256=cell.get("sham_fixed_tree_sha256"),
            )
            if type(schedule) is not dict:
                raise CausalAggregateError(
                    "restricted analytical proof lacks its retained schedule"
                )
        index.append(
            _index_item(
                envelope,
                path.name,
                file_sha256,
                production_resolution_stratum=(
                    production_resolution_strata[ordinal]
                    if production_resolution_strata is not None
                    else None
                ),
                restricted_fixed_state_analytical_proof=analytical_proof,
            )
        )

    if _exact_shard_paths(snapshot["root"], design_id, ordinals) != paths:
        raise CausalAggregateError("campaign shard identity changed during read")
    for path, item in zip(paths, index, strict=True):
        try:
            observed = runner._read_regular(path)
        except (OSError, runner.CausalFollowupRunnerError) as error:
            raise CausalAggregateError(str(error)) from error
        if runner.sha256_bytes(observed) != item["shard_file_sha256"]:
            raise CausalAggregateError(
                f"campaign shard changed after validation: {path.name}"
            )
    if [item["ordinal"] for item in index] != list(ordinals):
        raise CausalAggregateError("ordered outcome index changed")
    return index


def _scientific_tuple(outcome: Mapping[str, Any]) -> list[int] | None:
    objective = outcome.get("objective")
    if objective is None:
        optimizer = outcome.get("optimizer")
        result = optimizer.get("result") if type(optimizer) is dict else None
        objective = result.get("final_objective") if type(result) is dict else None
    if objective is None:
        return None
    if type(objective) is not dict:
        raise CausalAggregateError("outcome scientific objective is malformed")
    values = [objective.get(field) for field in SCIENTIFIC_FIELDS]
    if any(type(value) is not int or value < 0 for value in values):
        raise CausalAggregateError("outcome scientific tuple is malformed")
    return values


def _prediction_tuple(value: object) -> list[int] | None:
    if value is None:
        return None
    if type(value) is not dict:
        raise CausalAggregateError("structural prediction is malformed")
    result = [value.get(field) for field in SCIENTIFIC_FIELDS]
    if any(type(item) is not int or item < 0 for item in result):
        raise CausalAggregateError("structural prediction tuple is malformed")
    return result


def _censor_record(outcome: Mapping[str, Any]) -> dict[str, Any]:
    status = outcome["status"]
    cap_status = outcome.get("cap_status")
    optimizer = outcome.get("optimizer")
    if type(cap_status) is dict:
        censored = bool(cap_status.get("capped")) or status in {
            "censored",
            "inconclusive",
        }
        reason = cap_status.get("capped_reason")
        stop_reason = cap_status.get("solver_status")
        candidate_solve_count = None
    elif type(optimizer) is dict:
        stop_reason = optimizer.get("stop_reason")
        result = optimizer.get("result")
        trials = result.get("trials") if type(result) is dict else None
        retained_capped_trial = type(trials) is list and any(
            type(trial) is dict and trial.get("solver_status") == "capped"
            for trial in trials
        )
        censored = (
            bool(optimizer.get("budget_censored"))
            or stop_reason in {"candidate-solve-cap", "descent-step-cap"}
            or retained_capped_trial
            or status == "censored"
        )
        reason = optimizer.get("censor_reason")
        if reason is None and censored:
            reason = (
                "retained-fixed-tree-trial-capped"
                if retained_capped_trial
                and stop_reason not in {"candidate-solve-cap", "descent-step-cap"}
                else stop_reason
            )
        candidate_solve_count = optimizer.get("candidate_solve_count")
    else:
        censored = status in {"censored", "inconclusive"}
        reason = status if censored else None
        stop_reason = None
        candidate_solve_count = None
    return {
        "candidate_solve_count": candidate_solve_count,
        "censor_reason": reason,
        "censored": censored,
        "stop_reason": stop_reason,
    }


def _index_item(
    envelope: Mapping[str, Any],
    filename: str,
    file_sha256: str,
    *,
    production_resolution_stratum: str | None = None,
    restricted_fixed_state_analytical_proof: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    record = envelope["record"]
    cell = record["plan_cell"]
    outcome = record["outcome"]
    failures = outcome["failures"]
    if any(type(item) is not dict for item in failures):
        raise CausalAggregateError("outcome failure ledger is malformed")
    censor = _censor_record(outcome)
    final_schedule = outcome.get("final_schedule")
    optimizer = outcome.get("optimizer")
    optimizer_result = optimizer.get("result") if type(optimizer) is dict else None
    trials = optimizer_result.get("trials") if type(optimizer_result) is dict else None
    trial_signature = None
    if trials is not None:
        if type(trials) is not list or any(type(item) is not dict for item in trials):
            raise CausalAggregateError("optimizer trial ledger is malformed")
        trial_signature = [
            {
                "candidate_trees": trial.get("candidate_trees"),
                "disposition": trial.get("disposition"),
                "objective": trial.get("objective"),
            }
            for trial in trials
        ]
    item = {
        "all_stages_passed": outcome["all_stages_passed"],
        "arm_id": cell.get("arm_id"),
        "capacity_id": cell.get("capacity_id"),
        "censor": censor,
        "confirmatory_core_member": cell.get("confirmatory_core_member"),
        "failures": failures,
        "filename": filename,
        "final_schedule_record_sha256": (
            runner.sha256_record(final_schedule)
            if type(final_schedule) is dict
            else None
        ),
        "final_schedule_tree_bytes_sha256": (
            runner.sha256_record(final_schedule.get("trees"))
            if type(final_schedule) is dict
            and type(final_schedule.get("trees")) is list
            else None
        ),
        "legacy_alias_exact_negative_control_expected": cell.get(
            "legacy_alias_exact_negative_control_expected"
        ),
        "masked_condition": cell.get("masked_condition"),
        "member_id": cell.get("member_id"),
        "ordinal": cell["ordinal"],
        "ordered_trial_tree_objective_disposition_sha256": (
            runner.sha256_record(trial_signature)
            if trial_signature is not None
            else None
        ),
        "outcome_record_sha256": runner.sha256_record(outcome),
        "outcome_status": outcome["status"],
        "parameters": cell.get("parameters"),
        "payload_words": cell.get("payload_words"),
        "plan_cell_sha256": record["plan_cell_sha256"],
        "production_resolution_stratum": (
            production_resolution_stratum
            if production_resolution_stratum is not None
            else cell.get("production_resolution_stratum")
        ),
        "record_sha256": envelope["record_sha256"],
        "scientific_tuple": _scientific_tuple(outcome),
        "sham_state": cell.get("sham_state"),
        "shard_file_sha256": file_sha256,
        "stage_statuses": outcome["stage_statuses"],
        "structural_main_prediction_tuple": _prediction_tuple(
            cell.get("structural_main_prediction")
        ),
        "structural_sham_prediction_tuple": _prediction_tuple(
            cell.get("structural_sham_prediction")
        ),
    }
    if restricted_fixed_state_analytical_proof is not None:
        item["restricted_fixed_state_analytical_proof_envelope"] = dict(
            restricted_fixed_state_analytical_proof
        )
        item["restricted_fixed_state_analytical_proof_record_sha256"] = (
            restricted_fixed_state_analytical_proof["record_sha256"]
        )
    return item


def _build_counts(index: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    counters: dict[str, Counter[str]] = {
        "all_stages_passed": Counter(),
        "arm_id": Counter(),
        "capacity_id": Counter(),
        "censor_reason": Counter(),
        "censored": Counter(),
        "confirmatory_core_member": Counter(),
        "masked_condition": Counter(),
        "outcome_status": Counter(),
        "payload_words": Counter(),
        "production_resolution_stratum": Counter(),
        "sham_state": Counter(),
    }
    stage_status: dict[str, Counter[str]] = {}
    failure_phase: Counter[str] = Counter()
    failure_exception_type: Counter[str] = Counter()
    total_failures = 0
    for item in index:
        counters["all_stages_passed"][_bool_label(bool(item["all_stages_passed"]))] += 1
        for field in (
            "arm_id",
            "capacity_id",
            "masked_condition",
            "outcome_status",
            "payload_words",
            "production_resolution_stratum",
            "sham_state",
        ):
            counters[field]["absent" if item[field] is None else str(item[field])] += 1
        core = item["confirmatory_core_member"]
        counters["confirmatory_core_member"][
            "absent" if core is None else _bool_label(bool(core))
        ] += 1
        censor = item["censor"]
        counters["censored"][_bool_label(bool(censor["censored"]))] += 1
        counters["censor_reason"][
            "none" if censor["censor_reason"] is None else str(censor["censor_reason"])
        ] += 1
        for stage, status in item["stage_statuses"].items():
            stage_status.setdefault(stage, Counter())[str(status)] += 1
        for failure in item["failures"]:
            total_failures += 1
            failure_phase[str(failure.get("phase", "absent"))] += 1
            failure_exception_type[str(failure.get("exception_type", "absent"))] += 1
    denominator = len(index)
    if any(sum(counter.values()) != denominator for counter in counters.values()):
        raise CausalAggregateError("descriptive count denominator changed")
    if any(sum(counter.values()) != denominator for counter in stage_status.values()):
        raise CausalAggregateError("stage-status denominator changed")
    return {
        **{
            field: _counter_record(counter)
            for field, counter in sorted(counters.items())
        },
        "failure_exception_type": _counter_record(failure_exception_type),
        "failure_phase": _counter_record(failure_phase),
        "stage_status": {
            stage: _counter_record(counter)
            for stage, counter in sorted(stage_status.items())
        },
        "total_failure_records": total_failures,
    }


def _slice_record(items: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    return {
        "all_stages_passed": sum(item["all_stages_passed"] is True for item in items),
        "censored_or_inconclusive": sum(
            bool(item["censor"]["censored"]) for item in items
        ),
        "denominator": len(items),
        "estimand_ready": sum(_ready(item) for item in items),
        "failed": sum(item["outcome_status"] == "failed" for item in items),
    }


def _prespecified_strata(
    index: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    dimensions: dict[str, dict[str, list[Mapping[str, Any]]]] = {
        "a": {},
        "a_source_edge_scope": {},
        "b_parameter": {},
        "boundary_edge_count_stratum": {},
        "c": {},
        "capacity_id": {},
        "confirmatory_core_member": {},
        "path_turn_count_stratum": {},
        "payload_words": {},
        "production_resolution_stratum": {},
    }
    core: list[Mapping[str, Any]] = []
    parent_ids: set[str] = set()
    core_parent_ids: set[str] = set()
    for item in index:
        member_id = item["member_id"]
        if type(member_id) is not str or not member_id:
            raise CausalAggregateError("registered parent identity is malformed")
        parent_ids.add(member_id)
        if item["confirmatory_core_member"] is True:
            core.append(item)
            core_parent_ids.add(member_id)
        parameters = item["parameters"]
        if type(parameters) is not dict:
            raise CausalAggregateError("plan parameter strata are malformed")
        a = parameters.get("a")
        b = parameters.get("b")
        c = parameters.get("c")
        if any(type(value) is not int for value in (a, b, c)):
            raise CausalAggregateError("plan nuisance parameter strata changed")
        labels = {
            "a": str(a),
            "a_source_edge_scope": (
                "a=1-source-edge-unmatched" if a == 1 else "a>=2-source-edge-matched"
            ),
            "b_parameter": str(b),
            "boundary_edge_count_stratum": str(item.get("boundary_edge_count_stratum")),
            "c": str(c),
            "capacity_id": str(item["capacity_id"]),
            "confirmatory_core_member": _bool_label(
                item["confirmatory_core_member"] is True
            ),
            "path_turn_count_stratum": str(item.get("path_turn_count_stratum")),
            "payload_words": str(item["payload_words"]),
            "production_resolution_stratum": str(item["production_resolution_stratum"]),
        }
        for dimension, label in labels.items():
            dimensions[dimension].setdefault(label, []).append(item)
    if len(index) not in {560, 1120}:
        raise CausalAggregateError("registered stratum cell denominator changed")
    divisor = 1 if len(index) == 1120 else 2
    registered = {
        dimension: {label: count // divisor for label, count in counts.items()}
        for dimension, counts in REGISTERED_STRATUM_DENOMINATORS.items()
    }
    boundary_groups = dimensions["boundary_edge_count_stratum"]
    boundary_repeat = 16 if len(index) == 1120 else 8
    if len(boundary_groups) != 70 or any(
        not label.startswith("main(A0,A1,I0,I1)=") or "|sham(A0,A1,I0,I1)=" not in label
        for label in boundary_groups
    ):
        raise CausalAggregateError("boundary-edge registered strata changed")
    registered["boundary_edge_count_stratum"] = {
        label: boundary_repeat for label in sorted(boundary_groups)
    }
    observed = {
        dimension: {label: len(items) for label, items in sorted(groups.items())}
        for dimension, groups in sorted(dimensions.items())
    }
    parent_observed = {
        "all70": len(parent_ids),
        "confirmatory_core24": len(core_parent_ids),
    }
    boundary_custody: dict[str, str] = {}
    turn_custody: dict[str, dict[str, str]] = {}
    for item in index:
        member_id = item.get("member_id")
        boundary_label = item.get("boundary_edge_count_stratum")
        turn_label = item.get("path_turn_count_stratum")
        digest = item.get("boundary_edge_geometry_record_sha256")
        turn_record = {
            "geometry_record_sha256": digest,
            "path_turn_count_stratum": turn_label,
        }
        if (
            type(boundary_label) is not str
            or not _is_sha256(digest)
            or (
                boundary_label in boundary_custody
                and boundary_custody[boundary_label] != digest
            )
        ):
            raise CausalAggregateError("boundary-edge stratum custody changed")
        if (
            type(member_id) is not str
            or not member_id
            or type(turn_label) is not str
            or not turn_label.startswith("main(A0,A1,I0,I1)=")
            or "|sham(A0,A1,I0,I1)=" not in turn_label
            or (member_id in turn_custody and turn_custody[member_id] != turn_record)
        ):
            raise CausalAggregateError("path-turn stratum custody changed")
        boundary_custody[boundary_label] = digest
        turn_custody[member_id] = turn_record
    if len(boundary_custody) != 70:
        raise CausalAggregateError("boundary-edge custody denominator changed")
    if len(turn_custody) != 70:
        raise CausalAggregateError("path-turn custody denominator changed")
    ordered_turn_custody = [
        {"member_id": member_id, **turn_custody[member_id]}
        for member_id in sorted(turn_custody)
    ]
    exact_match = (
        observed == registered and parent_observed == REGISTERED_PARENT_DENOMINATORS
    )
    return {
        "all70_registered_scope": _slice_record(index),
        "boundary_edge_stratum_geometry_record_sha256": {
            label: boundary_custody[label] for label in sorted(boundary_custody)
        },
        "confirmatory_core24_scope": _slice_record(core),
        "dimensions": {
            dimension: {
                label: _slice_record(items) for label, items in sorted(groups.items())
            }
            for dimension, groups in sorted(dimensions.items())
        },
        "exact_registered_denominators_match": exact_match,
        "observed_parent_denominators": parent_observed,
        "observed_stratum_denominators": observed,
        "path_turn_stratum_parent_bindings": ordered_turn_custody,
        "path_turn_stratum_parent_bindings_sha256": runner.sha256_record(
            ordered_turn_custody
        ),
        "pooling_performed": False,
        "registered_parent_denominators": REGISTERED_PARENT_DENOMINATORS,
        "registered_stratum_denominators": registered,
        "reporting_note": (
            "all70/core24, explicit/alias, payload, capacity, a/source-edge, "
            "b-parameter, actual path-turn-vector, boundary-edge geometry-record, "
            "and c strata remain separate descriptive slices; each geometry-record "
            "SHA-256 binds the frozen outcome-free turn and boundary-edge nuisance "
            "ledger"
        ),
    }


def _ready(item: Mapping[str, Any]) -> bool:
    return (
        item["all_stages_passed"] is True
        and item["outcome_status"] == "completed"
        and item["censor"]["censored"] is False
        and item["scientific_tuple"] is not None
    )


def _strata_by_campaign(
    design_id: str,
    primary_index: Sequence[Mapping[str, Any]],
    counterpart_index: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    if design_id != runner.DESIGN_L:
        if counterpart_index is not None:
            raise CausalAggregateError("non-L strata received a counterpart campaign")
        return _prespecified_strata(primary_index)
    if counterpart_index is None:
        raise CausalAggregateError("L strata require both registered campaigns")
    campaigns = {
        "legacy_only": _prespecified_strata(primary_index),
        "matched_new_sham": _prespecified_strata(counterpart_index),
    }
    return {
        "campaigns_reported_separately": campaigns,
        "exact_registered_denominators_match": all(
            item["exact_registered_denominators_match"] for item in campaigns.values()
        ),
        "pooling_performed": False,
        "registered_campaign_cell_denominators": {
            "legacy_only": 560,
            "matched_new_sham": 560,
        },
        "reporting_note": (
            "L reports its 560 legacy-only and 560 matched-new-sham strata "
            "separately; the two campaigns are not pooled"
        ),
    }


def _tuple_relation(left: Sequence[int], right: Sequence[int]) -> str:
    if tuple(left) < tuple(right):
        return "left-less-than-right"
    if tuple(left) > tuple(right):
        return "left-greater-than-right"
    return "equal"


def _restricted_quartets(
    index: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    expected_states = list(runner.STATE_ORDER)
    if len(index) != runner.CELL_COUNTS[runner.DESIGN_S]:
        raise CausalAggregateError("restricted denominator changed")
    groups = []
    for start in range(0, len(index), 4):
        items = list(index[start : start + 4])
        if (
            len(items) != 4
            or [item["ordinal"] for item in items] != list(range(start, start + 4))
            or [item["sham_state"] for item in items] != expected_states
            or len(
                {
                    (
                        item["member_id"],
                        item["payload_words"],
                        item["capacity_id"],
                        runner.sha256_record(item["parameters"]),
                    )
                    for item in items
                }
            )
            != 1
        ):
            raise CausalAggregateError("restricted quartet custody changed")
        parameters = items[0]["parameters"]
        if (
            type(parameters) is not dict
            or type(parameters.get("a")) is not int
            or type(parameters.get("c")) is not int
        ):
            raise CausalAggregateError("restricted quartet parameters changed")
        ready = all(_ready(item) for item in items)
        analytical_proof_validity = [
            _analytical_proof_valid_for_index_item(item) for item in items
        ]
        analytical_certificate_count = sum(analytical_proof_validity)
        analytical_proof_envelopes = [
            item.get("restricted_fixed_state_analytical_proof_envelope")
            for item in items
        ]
        analytical_proof_record_sha256s = [
            item.get("restricted_fixed_state_analytical_proof_record_sha256")
            for item in items
        ]
        observed_sham_interaction = None
        per_cell_prediction_matches = False
        per_cell_prediction_match_count = 0
        registered_sham_interaction = None
        registered_main_interaction = None
        registered_main_minus_sham = None
        theorem_benchmarks_match = False
        prediction_matches = False
        sham_predictions = [
            item.get("structural_sham_prediction_tuple") for item in items
        ]
        main_predictions = [
            item.get("structural_main_prediction_tuple") for item in items
        ]
        if all(value is not None for value in sham_predictions + main_predictions):
            registered_sham_interaction = (
                sham_predictions[3][1]
                + sham_predictions[0][1]
                - sham_predictions[1][1]
                - sham_predictions[2][1]
            )
            registered_main_interaction = (
                main_predictions[3][1]
                + main_predictions[0][1]
                - main_predictions[1][1]
                - main_predictions[2][1]
            )
            registered_main_minus_sham = (
                registered_main_interaction - registered_sham_interaction
            )
            if items[0]["capacity_id"] == "p":
                expected_sham, expected_main, expected_contrast = 0, 0, 0
            else:
                expected_sham = -2 * parameters["a"]
                expected_main = -(2 * parameters["a"] + parameters["c"])
                expected_contrast = -parameters["c"]
            theorem_benchmarks_match = (
                registered_sham_interaction == expected_sham
                and registered_main_interaction == expected_main
                and registered_main_minus_sham == expected_contrast
            )
        if ready:
            batches = [item["scientific_tuple"][1] for item in items]
            observed_sham_interaction = (
                batches[3] + batches[0] - batches[1] - batches[2]
            )
            per_cell_prediction_match_count = sum(
                item["scientific_tuple"] == prediction
                for item, prediction in zip(items, sham_predictions, strict=True)
            )
            per_cell_prediction_matches = per_cell_prediction_match_count == 4
            prediction_matches = (
                per_cell_prediction_matches
                and theorem_benchmarks_match
                and observed_sham_interaction == registered_sham_interaction
            )
        groups.append(
            {
                "analytical_certificate_count": analytical_certificate_count,
                "analytical_optimality_proof_envelopes": (analytical_proof_envelopes),
                "analytical_optimality_proof_record_sha256s": (
                    analytical_proof_record_sha256s
                ),
                "analytical_optimality_proof_validity": analytical_proof_validity,
                "analytically_certified": analytical_certificate_count == 4,
                "capacity_id": items[0]["capacity_id"],
                "complete": True,
                "estimand_ready": ready,
                "frozen_interaction_prediction_matches": prediction_matches,
                "frozen_per_cell_prediction_matches": per_cell_prediction_matches,
                "frozen_per_cell_prediction_match_count": (
                    per_cell_prediction_match_count
                ),
                "launched_batch_interaction": observed_sham_interaction,
                "member_id": items[0]["member_id"],
                "ordinals": [item["ordinal"] for item in items],
                "parameters": parameters,
                "payload_words": items[0]["payload_words"],
                "scientific_tuples": [item["scientific_tuple"] for item in items],
                "states": expected_states,
                "statuses": [item["outcome_status"] for item in items],
                "registered_main_interaction_benchmark_not_observed": (
                    registered_main_interaction
                ),
                "registered_main_minus_sham_benchmark_not_observed": (
                    registered_main_minus_sham
                ),
                "registered_sham_interaction_benchmark": registered_sham_interaction,
                "registered_theorem_benchmarks_match": theorem_benchmarks_match,
            }
        )
    if len(groups) != 280:
        raise CausalAggregateError("restricted quartet denominator is not 280")
    return {
        "analytical_certificate_count": sum(
            item["analytical_certificate_count"] for item in groups
        ),
        "analytical_certificate_denominator": 1120,
        "analytically_certified_quartet_count": sum(
            bool(item["analytically_certified"]) for item in groups
        ),
        "complete_quartet_count": 280,
        "estimand_ready_quartet_count": sum(
            bool(item["estimand_ready"]) for item in groups
        ),
        "frozen_interaction_prediction_match_count": sum(
            bool(item["frozen_interaction_prediction_matches"]) for item in groups
        ),
        "frozen_per_cell_prediction_match_count": sum(
            item["frozen_per_cell_prediction_match_count"] for item in groups
        ),
        "ordered_quartets": groups,
        "ordered_quartets_sha256": runner.sha256_record(groups),
        "partial_quartet_count": 0,
        "registered_state_order": expected_states,
        "registered_theorem_benchmark_match_count": sum(
            bool(item["registered_theorem_benchmarks_match"]) for item in groups
        ),
        "registered_theorem_benchmarks_are_outcome_free": True,
    }


def _masked_pairs(index: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    expected_conditions = ["main-A0", "sham-S0"]
    if len(index) != runner.CELL_COUNTS[runner.DESIGN_M]:
        raise CausalAggregateError("masked denominator changed")
    pairs = []
    for start in range(0, len(index), 2):
        items = list(index[start : start + 2])
        if (
            len(items) != 2
            or [item["ordinal"] for item in items] != [start, start + 1]
            or [item["masked_condition"] for item in items] != expected_conditions
            or len(
                {
                    (
                        item["member_id"],
                        item["payload_words"],
                        item["capacity_id"],
                        item["arm_id"],
                        runner.sha256_record(item["parameters"]),
                    )
                    for item in items
                }
            )
            != 1
        ):
            raise CausalAggregateError("masked pair custody changed")
        parameters = items[0]["parameters"]
        if type(parameters) is not dict or type(parameters.get("c")) is not int:
            raise CausalAggregateError("masked pair parameters changed")
        ready = all(_ready(item) for item in items)
        main_tuple = items[0]["scientific_tuple"]
        sham_tuple = items[1]["scientific_tuple"]
        prediction_matches = False
        if ready:
            if items[0]["capacity_id"] == "p" or items[0]["arm_id"] == "A1":
                prediction_matches = main_tuple == sham_tuple
            else:
                prediction_matches = (
                    main_tuple[0] == sham_tuple[0]
                    and main_tuple[1] - sham_tuple[1] == -parameters["c"]
                )
        pairs.append(
            {
                "arm_id": items[0]["arm_id"],
                "capacity_id": items[0]["capacity_id"],
                "complete": True,
                "conditions": expected_conditions,
                "estimand_ready": ready,
                "frozen_endpoint_policy_matches": prediction_matches,
                "main_minus_sham_scientific_difference": (
                    [
                        main_tuple[field_index] - sham_tuple[field_index]
                        for field_index in range(len(SCIENTIFIC_FIELDS))
                    ]
                    if ready
                    else None
                ),
                "member_id": items[0]["member_id"],
                "ordinals": [start, start + 1],
                "paired_lexicographic_relation_sham_vs_main": (
                    _tuple_relation(sham_tuple, main_tuple) if ready else None
                ),
                "parameters": parameters,
                "payload_words": items[0]["payload_words"],
                "scientific_tuples": {
                    "main-A0": main_tuple,
                    "sham-S0": sham_tuple,
                },
                "statuses": [item["outcome_status"] for item in items],
            }
        )
    if len(pairs) != 560:
        raise CausalAggregateError("masked pair denominator is not 560")
    quartets = []
    expected_arms = ["A1", "A1", "A2", "A2"]
    expected_quartet_conditions = expected_conditions * 2
    for start in range(0, len(index), 4):
        items = list(index[start : start + 4])
        if (
            len(items) != 4
            or [item["ordinal"] for item in items] != list(range(start, start + 4))
            or [item["arm_id"] for item in items] != expected_arms
            or [item["masked_condition"] for item in items]
            != expected_quartet_conditions
            or len(
                {
                    (
                        item["member_id"],
                        item["payload_words"],
                        item["capacity_id"],
                        runner.sha256_record(item["parameters"]),
                    )
                    for item in items
                }
            )
            != 1
        ):
            raise CausalAggregateError(
                "masked condition-by-arm quartet custody changed"
            )
        ready = all(_ready(item) for item in items)
        main_delta = None
        sham_delta = None
        escape_contrast = None
        earlier_fields_matched = False
        within_condition_matches = False
        quartet_prediction_matches = False
        if ready:
            main_a1, sham_a1, main_a2, sham_a2 = (
                item["scientific_tuple"] for item in items
            )
            main_delta = [
                main_a2[field] - main_a1[field]
                for field in range(len(SCIENTIFIC_FIELDS))
            ]
            sham_delta = [
                sham_a2[field] - sham_a1[field]
                for field in range(len(SCIENTIFIC_FIELDS))
            ]
            earlier_fields_matched = (
                main_a2[0] == main_a1[0] and sham_a2[0] == sham_a1[0]
            )
            c = items[0]["parameters"]["c"]
            expected_main_batch_delta = 0 if items[0]["capacity_id"] == "p" else -c
            within_condition_matches = (
                earlier_fields_matched
                and main_delta[1] == expected_main_batch_delta
                and sham_delta[1] == 0
            )
            escape_contrast = main_delta[1] - sham_delta[1]
            expected_escape = 0 if items[0]["capacity_id"] == "p" else -c
            pair_slice = pairs[start // 2 : start // 2 + 2]
            quartet_prediction_matches = (
                all(pair["frozen_endpoint_policy_matches"] for pair in pair_slice)
                and within_condition_matches
                and escape_contrast == expected_escape
            )
        quartets.append(
            {
                "arm_order": ["A1", "A2"],
                "capacity_id": items[0]["capacity_id"],
                "complete": True,
                "condition_order_within_arm": expected_conditions,
                "estimand_ready": ready,
                "frozen_condition_by_arm_policy_matches": quartet_prediction_matches,
                "main_A2_minus_A1_scientific_difference": main_delta,
                "main_minus_sham_escape_contrast": escape_contrast,
                "member_id": items[0]["member_id"],
                "occupied_epochs_matched_before_batch_attribution": (
                    earlier_fields_matched
                ),
                "ordinals": list(range(start, start + 4)),
                "parameters": items[0]["parameters"],
                "payload_words": items[0]["payload_words"],
                "sham_A2_minus_A1_scientific_difference": sham_delta,
                "within_condition_arm_contrasts_match": within_condition_matches,
            }
        )
    if len(quartets) != 280:
        raise CausalAggregateError("masked quartet denominator is not 280")
    capacity_contrasts = []
    for start in range(0, len(quartets), 2):
        p_quartet, two_p_quartet = quartets[start : start + 2]
        if (
            p_quartet["capacity_id"] != "p"
            or two_p_quartet["capacity_id"] != "2p"
            or (
                p_quartet["member_id"],
                p_quartet["payload_words"],
                runner.sha256_record(p_quartet["parameters"]),
            )
            != (
                two_p_quartet["member_id"],
                two_p_quartet["payload_words"],
                runner.sha256_record(two_p_quartet["parameters"]),
            )
        ):
            raise CausalAggregateError(
                "masked capacity-spanning contrast custody changed"
            )
        ready = p_quartet["estimand_ready"] and two_p_quartet["estimand_ready"]
        main_modulation = None
        sham_modulation = None
        escape_modulation = None
        prediction_matches = False
        if ready:
            main_modulation = (
                two_p_quartet["main_A2_minus_A1_scientific_difference"][1]
                - p_quartet["main_A2_minus_A1_scientific_difference"][1]
            )
            sham_modulation = (
                two_p_quartet["sham_A2_minus_A1_scientific_difference"][1]
                - p_quartet["sham_A2_minus_A1_scientific_difference"][1]
            )
            escape_modulation = (
                two_p_quartet["main_minus_sham_escape_contrast"]
                - p_quartet["main_minus_sham_escape_contrast"]
            )
            prediction_matches = (
                p_quartet["frozen_condition_by_arm_policy_matches"]
                and two_p_quartet["frozen_condition_by_arm_policy_matches"]
                and main_modulation == -p_quartet["parameters"]["c"]
                and sham_modulation == 0
                and escape_modulation == -p_quartet["parameters"]["c"]
            )
        capacity_contrasts.append(
            {
                "capacity_modulated_main_A2_minus_A1_batch_interaction": (
                    main_modulation
                ),
                "capacity_modulated_main_minus_sham_escape_contrast": (
                    escape_modulation
                ),
                "capacity_modulated_sham_A2_minus_A1_batch_interaction": (
                    sham_modulation
                ),
                "complete": True,
                "estimand_ready": ready,
                "frozen_capacity_modulation_matches": prediction_matches,
                "member_id": p_quartet["member_id"],
                "ordinals": p_quartet["ordinals"] + two_p_quartet["ordinals"],
                "parameters": p_quartet["parameters"],
                "payload_words": p_quartet["payload_words"],
                "registered_capacity_order": ["p", "2p"],
            }
        )
    if len(capacity_contrasts) != 140:
        raise CausalAggregateError("masked capacity contrast denominator is not 140")
    return {
        "complete_capacity_contrast_count": 140,
        "complete_pair_count": 560,
        "complete_condition_by_arm_quartet_count": 280,
        "estimand_ready_capacity_contrast_count": sum(
            bool(item["estimand_ready"]) for item in capacity_contrasts
        ),
        "estimand_ready_pair_count": sum(
            bool(item["estimand_ready"]) for item in pairs
        ),
        "estimand_ready_condition_by_arm_quartet_count": sum(
            bool(item["estimand_ready"]) for item in quartets
        ),
        "frozen_capacity_modulation_match_count": sum(
            bool(item["frozen_capacity_modulation_matches"])
            for item in capacity_contrasts
        ),
        "frozen_condition_by_arm_policy_match_count": sum(
            bool(item["frozen_condition_by_arm_policy_matches"]) for item in quartets
        ),
        "frozen_endpoint_policy_match_count": sum(
            bool(item["frozen_endpoint_policy_matches"]) for item in pairs
        ),
        "ordered_capacity_contrasts": capacity_contrasts,
        "ordered_capacity_contrasts_sha256": runner.sha256_record(capacity_contrasts),
        "ordered_condition_by_arm_quartets": quartets,
        "ordered_condition_by_arm_quartets_sha256": runner.sha256_record(quartets),
        "ordered_pairs": pairs,
        "ordered_pairs_sha256": runner.sha256_record(pairs),
        "partial_pair_count": 0,
        "partial_capacity_contrast_count": 0,
        "partial_condition_by_arm_quartet_count": 0,
        "registered_condition_order": expected_conditions,
        "registered_move_arm_order": ["A1", "A2"],
        "registered_capacity_order": ["p", "2p"],
    }


def _alias_evidence_issues(item: Mapping[str, Any]) -> list[str]:
    issues: list[str] = []
    censor = item.get("censor")
    if type(censor) is not dict or set(censor) != {
        "candidate_solve_count",
        "censor_reason",
        "censored",
        "stop_reason",
    }:
        return ["censor-record"]
    candidate_solve_count = censor["candidate_solve_count"]
    if type(candidate_solve_count) is not int or candidate_solve_count < 0:
        issues.append("candidate-solve-count")
    if type(censor["censored"]) is not bool:
        issues.append("censored-status")
    if not (
        censor["censor_reason"] is None
        or (type(censor["censor_reason"]) is str and censor["censor_reason"])
    ):
        issues.append("censor-reason")
    if type(censor["stop_reason"]) is not str or not censor["stop_reason"]:
        issues.append("stop-reason")
    for field in (
        "final_schedule_record_sha256",
        "final_schedule_tree_bytes_sha256",
        "ordered_trial_tree_objective_disposition_sha256",
    ):
        if not _is_sha256(item.get(field)):
            issues.append(field.replace("_", "-"))
    scientific_tuple = item.get("scientific_tuple")
    if (
        type(scientific_tuple) is not list
        or len(scientific_tuple) != len(SCIENTIFIC_FIELDS)
        or any(type(value) is not int or value < 0 for value in scientific_tuple)
    ):
        issues.append("scientific-tuple")
    return issues


def _legacy_pairs(
    legacy_index: Sequence[Mapping[str, Any]],
    sham_index: Sequence[Mapping[str, Any]],
    *,
    legacy_plan: Mapping[str, Any],
    sham_plan: Mapping[str, Any],
) -> dict[str, Any]:
    if len(legacy_index) != 560 or len(sham_index) != 560:
        raise CausalAggregateError("legacy matched pair denominator changed")
    pairs = []
    for ordinal, (legacy, sham) in enumerate(
        zip(legacy_index, sham_index, strict=True)
    ):
        legacy_cell = legacy_plan["cells"][ordinal]
        sham_cell = sham_plan["cells"][ordinal]
        if (
            legacy["ordinal"] != ordinal
            or sham["ordinal"] != ordinal
            or legacy_cell.get("matched_sham_enabled_ordinal") != ordinal
            or legacy_cell.get("matched_sham_enabled_plan_cell_sha256")
            != sham_cell.get("plan_cell_sha256")
            or legacy_cell.get("matched_sham_enabled_selected_context_sha256")
            != sham_cell.get("selected_context_sha256")
            or (
                legacy["member_id"],
                legacy["payload_words"],
                legacy["capacity_id"],
                legacy["arm_id"],
            )
            != (
                sham["member_id"],
                sham["payload_words"],
                sham["capacity_id"],
                sham["arm_id"],
            )
        ):
            raise CausalAggregateError("legacy/new-sham pair custody changed")
        ready = _ready(legacy) and _ready(sham)
        legacy_tuple = legacy["scientific_tuple"]
        sham_tuple = sham["scientific_tuple"]
        alias_expected = legacy_cell.get("legacy_alias_exact_negative_control_expected")
        if type(alias_expected) is not bool:
            raise CausalAggregateError("legacy alias-control flag changed")
        legacy_evidence_issues = _alias_evidence_issues(legacy)
        sham_evidence_issues = _alias_evidence_issues(sham)
        alias_evidence_complete = (
            not legacy_evidence_issues and not sham_evidence_issues
        )
        alias_equalities = {
            "candidate_solve_count": False,
            "final_schedule_bytes": False,
            "final_tree_bytes": False,
            "ordered_trial_tree_objective_disposition_sequence": False,
            "scientific_tuple": False,
            "stop_and_cap_status": False,
        }
        if alias_evidence_complete:
            alias_equalities = {
                "candidate_solve_count": (
                    legacy["censor"]["candidate_solve_count"]
                    == sham["censor"]["candidate_solve_count"]
                ),
                "final_schedule_bytes": (
                    legacy["final_schedule_record_sha256"]
                    == sham["final_schedule_record_sha256"]
                ),
                "final_tree_bytes": (
                    legacy["final_schedule_tree_bytes_sha256"]
                    == sham["final_schedule_tree_bytes_sha256"]
                ),
                "ordered_trial_tree_objective_disposition_sequence": (
                    legacy["ordered_trial_tree_objective_disposition_sha256"]
                    == sham["ordered_trial_tree_objective_disposition_sha256"]
                ),
                "scientific_tuple": legacy_tuple == sham_tuple,
                "stop_and_cap_status": legacy["censor"] == sham["censor"],
            }
        alias_gate_matches = (
            alias_expected
            and ready
            and alias_evidence_complete
            and set(alias_equalities.values()) == {True}
        )
        pairs.append(
            {
                "alias_expected": alias_expected,
                "alias_evidence_complete": (
                    alias_evidence_complete if alias_expected else None
                ),
                "alias_evidence_issues": (
                    {
                        "legacy_only": legacy_evidence_issues,
                        "matched_new_sham": sham_evidence_issues,
                    }
                    if alias_expected
                    else None
                ),
                "alias_gate_equalities": (alias_equalities if alias_expected else None),
                "alias_gate_matches": alias_gate_matches,
                "arm_id": legacy["arm_id"],
                "capacity_id": legacy["capacity_id"],
                "complete": True,
                "estimand_ready": ready,
                "legacy_only_ordinal": ordinal,
                "legacy_only_status": legacy["outcome_status"],
                "legacy_only_tuple": legacy_tuple,
                "matched_new_sham_ordinal": ordinal,
                "matched_new_sham_status": sham["outcome_status"],
                "matched_new_sham_tuple": sham_tuple,
                "member_id": legacy["member_id"],
                "paired_lexicographic_relation_new_sham_vs_legacy": (
                    _tuple_relation(sham_tuple, legacy_tuple) if ready else None
                ),
                "payload_words": legacy["payload_words"],
                "scientific_difference_new_sham_minus_legacy": (
                    [
                        sham_tuple[field_index] - legacy_tuple[field_index]
                        for field_index in range(len(SCIENTIFIC_FIELDS))
                    ]
                    if ready
                    else None
                ),
            }
        )
    alias_count = sum(bool(item["alias_expected"]) for item in pairs)
    if alias_count != 160:
        raise CausalAggregateError("legacy alias-control denominator is not 160")
    return {
        "alias_evidence_complete_pair_count": sum(
            bool(item["alias_evidence_complete"])
            for item in pairs
            if item["alias_expected"]
        ),
        "alias_expected_pair_count": alias_count,
        "alias_gate_match_count": sum(
            bool(item["alias_gate_matches"]) for item in pairs
        ),
        "complete_pair_count": 560,
        "estimand_ready_pair_count": sum(
            bool(item["estimand_ready"]) for item in pairs
        ),
        "ordered_pairs": pairs,
        "ordered_pairs_sha256": runner.sha256_record(pairs),
        "partial_pair_count": 0,
        "prior_campaign_a_pair_count": 0,
        "raw_envelope_or_certificate_bytes_compared_for_alias_gate": False,
    }


def _scientific_gate_status(
    design_id: str,
    custody: Mapping[str, Any],
    strata: Mapping[str, Any],
) -> dict[str, Any]:
    g4 = strata.get("exact_registered_denominators_match") is True
    if design_id == runner.DESIGN_S:
        gate_values = {
            "G1_fixed_state_integrity_all_1120": (
                custody["complete_quartet_count"] == 280
                and custody["partial_quartet_count"] == 0
                and custody["estimand_ready_quartet_count"] == 280
            ),
            "G2_fixed_state_solver_all_optimal_certified_uncapped": (
                custody["estimand_ready_quartet_count"] == 280
                and custody["analytical_certificate_count"] == 1120
                and custody["analytical_certificate_denominator"] == 1120
                and custody["analytically_certified_quartet_count"] == 280
            ),
            "G3_registered_structural_interaction_all_quartets": (
                custody["frozen_interaction_prediction_match_count"] == 280
                and custody["frozen_per_cell_prediction_match_count"] == 1120
                and custody["registered_theorem_benchmark_match_count"] == 280
            ),
            "G4_exact_registered_nuisance_strata_and_denominators": g4,
        }
        affected_claim = "restricted-fixed-state-mechanism"
    elif design_id == runner.DESIGN_M:
        gate_values = {
            "G8_exact_masked_route_identity_all_1120": (
                custody["complete_pair_count"] == 560
                and custody["partial_pair_count"] == 0
                and custody["complete_condition_by_arm_quartet_count"] == 280
                and custody["partial_condition_by_arm_quartet_count"] == 0
                and custody["complete_capacity_contrast_count"] == 140
                and custody["partial_capacity_contrast_count"] == 0
            ),
            "G9_production_main_vs_sham_all_pairs": (
                custody["estimand_ready_pair_count"] == 560
                and custody["frozen_endpoint_policy_match_count"] == 560
                and custody["estimand_ready_condition_by_arm_quartet_count"] == 280
                and custody["frozen_condition_by_arm_policy_match_count"] == 280
                and custody["estimand_ready_capacity_contrast_count"] == 140
                and custody["frozen_capacity_modulation_match_count"] == 140
            ),
            "G4_exact_registered_nuisance_strata_and_denominators": g4,
        }
        affected_claim = "masked-production-main-versus-sham"
    else:
        gate_values = {
            "G5_same_closure_matched_optimizer_comparator": (
                custody["complete_pair_count"] == 560
                and custody["partial_pair_count"] == 0
                and custody["prior_campaign_a_pair_count"] == 0
            ),
            "G6_candidate_augmentation_all_pairs_uncensored": (
                custody["estimand_ready_pair_count"] == 560
            ),
            "G7_all_160_legacy_alias_negative_controls": (
                custody["alias_expected_pair_count"] == 160
                and custody["alias_evidence_complete_pair_count"] == 160
                and custody["alias_gate_match_count"] == 160
            ),
            "G4_exact_registered_nuisance_strata_and_denominators": g4,
        }
        affected_claim = "legacy-candidate-augmentation"
    all_passed = set(gate_values.values()) == {True}
    return {
        "affected_claim": affected_claim,
        "affected_claim_disposition": (
            "local-protocol-gates-satisfied-not-independent-claim-authorization"
            if all_passed
            else "withheld-because-one-or-more-frozen-gates-failed"
        ),
        "all_frozen_gates_passed": all_passed,
        "gate_pass": gate_values,
        "scientific_failures_or_censors_cause_aggregation_abort": False,
    }


def _campaign_record(
    snapshot: Mapping[str, Any],
    design_id: str,
    index: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    return {
        "campaign_audit_record_sha256": snapshot["audit_record_sha256"],
        "design_id": design_id,
        "execution_plan_sha256": runner.PLAN_SHA256[design_id],
        "execution_source_closure": snapshot["execution_source_closure"],
        "input_resource_budget": snapshot.get("shard_resource_usage"),
        "ordered_shard_index": list(index),
        "ordered_shard_index_sha256": runner.sha256_record(index),
        "shard_count": len(index),
    }


def _aggregate_record_from_verified(
    design_id: str,
    *,
    context: Mapping[str, Any],
    primary_snapshot: Mapping[str, Any],
    primary_index: Sequence[Mapping[str, Any]],
    counterpart_snapshot: Mapping[str, Any] | None,
    counterpart_index: Sequence[Mapping[str, Any]] | None,
    aggregator_source_bytes: bytes,
) -> dict[str, Any]:
    design_id = _require_scientific_design(design_id)
    _validate_closure(primary_snapshot.get("execution_source_closure"))
    if counterpart_snapshot is not None:
        _validate_closure(counterpart_snapshot.get("execution_source_closure"))
    boundary_bindings = _boundary_edge_geometry_bindings(context)
    primary_index = _bind_boundary_edge_geometry(primary_index, boundary_bindings)
    if counterpart_index is not None:
        counterpart_index = _bind_boundary_edge_geometry(
            counterpart_index,
            boundary_bindings,
        )
    if len(primary_index) != runner.CELL_COUNTS[design_id] or [
        item.get("ordinal") for item in primary_index
    ] != list(range(runner.CELL_COUNTS[design_id])):
        raise CausalAggregateError(
            "primary compact index denominator or canonical order changed"
        )
    campaigns = {
        "primary": _campaign_record(
            primary_snapshot,
            design_id,
            primary_index,
        )
    }
    total_index = list(primary_index)
    if design_id == runner.DESIGN_S:
        custody = _restricted_quartets(primary_index)
        estimand = (
            "B(S0A1)+B(II)-B(S0I1)-B(I0A1), reported per complete "
            "member/payload/capacity quartet"
        )
    elif design_id == runner.DESIGN_M:
        custody = _masked_pairs(primary_index)
        estimand = (
            "paired lexicographic scientific-tuple relation, sham-S0 versus "
            "main-A0, plus within-condition A2-minus-A1 and capacity-modulated "
            "main-minus-sham escape contrasts, per member/payload"
        )
    else:
        if counterpart_snapshot is None or counterpart_index is None:
            raise CausalAggregateError(
                "design L requires the complete matched new-sham campaign"
            )
        if (
            primary_snapshot["execution_source_closure"]
            != counterpart_snapshot["execution_source_closure"]
        ):
            raise CausalAggregateError(
                "L and matched new-sham campaigns have different source closures"
            )
        if len(counterpart_index) != runner.CELL_COUNTS[runner.DESIGN_L_NEW_SHAM] or [
            item.get("ordinal") for item in counterpart_index
        ] != list(range(runner.CELL_COUNTS[runner.DESIGN_L_NEW_SHAM])):
            raise CausalAggregateError(
                "matched compact index denominator or canonical order changed"
            )
        campaigns["matched_new_sham"] = _campaign_record(
            counterpart_snapshot,
            runner.DESIGN_L_NEW_SHAM,
            counterpart_index,
        )
        total_index.extend(counterpart_index)
        custody = _legacy_pairs(
            primary_index,
            counterpart_index,
            legacy_plan=_plan_for(context, runner.DESIGN_L),
            sham_plan=_plan_for(context, runner.DESIGN_L_NEW_SHAM),
        )
        estimand = (
            "paired lexicographic scientific-tuple relation after appending "
            "exact S0 to the complete legacy neighborhood"
        )
    counts = _build_counts(total_index)
    expected_total = (
        1120 if design_id == runner.DESIGN_L else (runner.CELL_COUNTS[design_id])
    )
    if len(total_index) != expected_total:
        raise CausalAggregateError("aggregate exact denominator changed")
    all_passed = counts["all_stages_passed"] == {"true": expected_total}
    no_censor = counts["censored"] == {"false": expected_total}
    strata = _strata_by_campaign(design_id, primary_index, counterpart_index)
    gate_status = _scientific_gate_status(design_id, custody, strata)
    body = {
        "aggregation_source_file_sha256": runner.sha256_bytes(aggregator_source_bytes),
        "all_terminal_outcomes_retained": True,
        "campaign_a_privacy_custody": dict(PRIVACY_CUSTODY_BOUNDARY),
        "campaigns": campaigns,
        "claim_boundary": dict(CLAIM_BOUNDARY),
        "counts": counts,
        "design_id": design_id,
        "descriptive_gate_summary": {
            "all_stages_passed": all_passed,
            "complete_exact_denominator": True,
            "no_censor": no_censor,
            "scientific_claim_passed": gate_status["all_frozen_gates_passed"],
            "scientific_claim_reason": gate_status["affected_claim_disposition"],
        },
        "estimand_description": estimand,
        "execution_source_closure": primary_snapshot["execution_source_closure"],
        "exact_cell_denominator": expected_total,
        "failure_or_censor_exclusion_count": 0,
        "frozen_gate_status": gate_status,
        "frozen_plan_sha256": dict(FROZEN_PLAN_SHA256),
        "integrity_boundary": {
            "digital_signature_or_external_timestamp_provided": False,
            "self_hash_role": "integrity-and-cross-binding-not-authenticity",
        },
        "pair_or_quartet_custody": custody,
        "prespecified_strata": strata,
        "protocol_file_sha256": runner.PROTOCOL_FILE_SHA256,
        "protocol_sha256": runner.PROTOCOL_SHA256,
        "protocol_verification_file_sha256": (runner.PROTOCOL_RECEIPT_FILE_SHA256),
        "protocol_version": 2,
        "registered_new_execution_cell_denominator": (
            FROZEN_NEW_EXECUTION_CELL_DENOMINATOR
        ),
        "report_order": list(SCIENTIFIC_DESIGNS),
        "shard_schema": runner.SHARD_SCHEMA,
        "shard_version": 2,
        "schema": AGGREGATE_SCHEMA,
        "status": "complete-causal-design-descriptively-aggregated",
        "version": AGGREGATE_VERSION,
    }
    return body


def build_aggregate(
    campaign_root: Path,
    design_id: str,
    *,
    matched_campaign_root: Path | None = None,
) -> dict[str, Any]:
    """Return a canonical self-hashed aggregate without executing a cell."""

    design_id = _require_scientific_design(design_id)
    if (design_id == runner.DESIGN_L) != (matched_campaign_root is not None):
        raise CausalAggregateError(
            "--matched-campaign is required exactly for design L"
        )
    try:
        source_bytes = runner._read_regular(AGGREGATOR_PATH)
        context = runner.load_causal_context()
        current_closure, source_snapshot = runner.snapshot_execution_sources()
    except (OSError, runner.CausalFollowupRunnerError) as error:
        raise CausalAggregateError(str(error)) from error
    primary_snapshot = _campaign_snapshot(
        campaign_root,
        design_id,
        require_complete=True,
    )
    if primary_snapshot["execution_source_closure"] != current_closure:
        raise CausalAggregateError(
            "campaign execution closure differs from the current frozen source"
        )
    primary_plan = _plan_for(context, design_id)
    catalog = shard_validator.load_frozen_cell_catalog()
    primary_index = _read_verified_index(
        primary_snapshot,
        design_id,
        plan=primary_plan,
        catalog=catalog,
    )
    counterpart_snapshot = None
    counterpart_index = None
    if matched_campaign_root is not None:
        counterpart_snapshot = _campaign_snapshot(
            matched_campaign_root,
            runner.DESIGN_L_NEW_SHAM,
            require_complete=True,
        )
        if counterpart_snapshot["execution_source_closure"] != current_closure:
            raise CausalAggregateError(
                "matched campaign closure differs from current frozen source"
            )
        counterpart_plan = _plan_for(context, runner.DESIGN_L_NEW_SHAM)
        counterpart_index = _read_verified_index(
            counterpart_snapshot,
            runner.DESIGN_L_NEW_SHAM,
            plan=counterpart_plan,
            catalog=catalog,
            production_resolution_strata=[
                cell["production_resolution_stratum"] for cell in primary_plan["cells"]
            ],
        )
    body = _aggregate_record_from_verified(
        design_id,
        context=context,
        primary_snapshot=primary_snapshot,
        primary_index=primary_index,
        counterpart_snapshot=counterpart_snapshot,
        counterpart_index=counterpart_index,
        aggregator_source_bytes=source_bytes,
    )
    try:
        runner._assert_execution_context_unchanged(
            source_snapshot,
            current_closure["runtime_environment"],
        )
        if runner._read_regular(AGGREGATOR_PATH) != source_bytes:
            raise CausalAggregateError("aggregation source changed during aggregation")
    except (OSError, runner.CausalFollowupRunnerError) as error:
        raise CausalAggregateError(str(error)) from error
    return {
        "record": body,
        "record_sha256": runner.sha256_record(body),
        "record_sha256_scope": ENVELOPE_SCOPE,
    }


def _bundle_record_from_aggregates(
    aggregates: Sequence[Mapping[str, Any]],
    *,
    aggregator_source_bytes: bytes,
) -> dict[str, Any]:
    _assert_privacy_v2_contract()
    if type(aggregates) not in {list, tuple} or len(aggregates) != 3:
        raise CausalAggregateError("aggregate bundle requires exactly S, M, and L")
    records = []
    closures = []
    for expected_design, envelope in zip(
        SCIENTIFIC_DESIGNS,
        aggregates,
        strict=True,
    ):
        if (
            type(envelope) is not dict
            or set(envelope) != {"record", "record_sha256", "record_sha256_scope"}
            or envelope.get("record_sha256_scope") != ENVELOPE_SCOPE
            or type(envelope.get("record")) is not dict
            or envelope.get("record_sha256") != runner.sha256_record(envelope["record"])
            or envelope["record"].get("schema") != AGGREGATE_SCHEMA
            or envelope["record"].get("design_id") != expected_design
            or envelope["record"].get("protocol_sha256") != runner.PROTOCOL_SHA256
            or envelope["record"].get("protocol_version") != 2
            or envelope["record"].get("version") != AGGREGATE_VERSION
            or envelope["record"].get("shard_schema") != runner.SHARD_SCHEMA
            or envelope["record"].get("shard_version") != 2
            or envelope["record"].get("frozen_plan_sha256") != FROZEN_PLAN_SHA256
            or envelope["record"].get("campaign_a_privacy_custody")
            != PRIVACY_CUSTODY_BOUNDARY
            or envelope["record"].get("registered_new_execution_cell_denominator")
            != FROZEN_NEW_EXECUTION_CELL_DENOMINATOR
            or envelope["record"].get("exact_cell_denominator") != 1120
        ):
            raise CausalAggregateError(
                "bundle aggregate is missing, reordered, or substituted"
            )
        records.append(
            {
                "aggregate_envelope": dict(envelope),
                "aggregate_record_sha256": envelope["record_sha256"],
                "design_id": expected_design,
                "exact_cell_denominator": envelope["record"]["exact_cell_denominator"],
                "frozen_gate_status": envelope["record"]["frozen_gate_status"],
            }
        )
        closures.append(envelope["record"]["execution_source_closure"])
    if any(closure != closures[0] for closure in closures[1:]):
        raise CausalAggregateError(
            "S, M, and L aggregates do not share one exact source closure"
        )
    return {
        "aggregation_source_file_sha256": runner.sha256_bytes(aggregator_source_bytes),
        "campaign_a_privacy_custody": dict(PRIVACY_CUSTODY_BOUNDARY),
        "claim_boundary": dict(CLAIM_BOUNDARY),
        "complete_phase5_denominator_verified": True,
        "design_aggregates": records,
        "design_aggregates_sha256": runner.sha256_record(records),
        "exact_new_execution_cell_denominator": 3360,
        "execution_source_closure": closures[0],
        "frozen_plan_sha256": dict(FROZEN_PLAN_SHA256),
        "missing_design_count": 0,
        "pooled_estimand": None,
        "pooling_performed": False,
        "protocol_file_sha256": runner.PROTOCOL_FILE_SHA256,
        "protocol_sha256": runner.PROTOCOL_SHA256,
        "protocol_version": 2,
        "report_order": list(SCIENTIFIC_DESIGNS),
        "schema": BUNDLE_SCHEMA,
        "shard_schema": runner.SHARD_SCHEMA,
        "shard_version": 2,
        "status": "complete-phase5-S-then-M-then-L-bundle",
        "version": AGGREGATE_VERSION,
    }


def _distinct_bundle_roots(
    roots: Sequence[Path],
) -> tuple[Path, ...]:
    if type(roots) not in {list, tuple} or len(roots) != 4:
        raise CausalAggregateError("bundle requires exactly four campaign roots")
    resolved = tuple(
        _require_directory(path, context="bundle campaign root") for path in roots
    )
    for left_index, left in enumerate(resolved):
        for right in resolved[left_index + 1 :]:
            if left == right or os.path.samefile(left, right):
                raise CausalAggregateError(
                    "bundle campaign roots must be physically distinct"
                )
    return resolved


def build_aggregate_bundle(
    s_campaign_root: Path,
    m_campaign_root: Path,
    l_campaign_root: Path,
    matched_campaign_root: Path,
) -> dict[str, Any]:
    """Build the exact non-pooled 3,360-cell S, M, L package."""

    roots = _distinct_bundle_roots(
        [
            s_campaign_root,
            m_campaign_root,
            l_campaign_root,
            matched_campaign_root,
        ]
    )
    aggregates = [
        build_aggregate(roots[0], runner.DESIGN_S),
        build_aggregate(roots[1], runner.DESIGN_M),
        build_aggregate(
            roots[2],
            runner.DESIGN_L,
            matched_campaign_root=roots[3],
        ),
    ]
    try:
        source_bytes = runner._read_regular(AGGREGATOR_PATH)
    except (OSError, runner.CausalFollowupRunnerError) as error:
        raise CausalAggregateError(str(error)) from error
    body = _bundle_record_from_aggregates(
        aggregates,
        aggregator_source_bytes=source_bytes,
    )
    return {
        "record": body,
        "record_sha256": runner.sha256_record(body),
        "record_sha256_scope": ENVELOPE_SCOPE,
    }


def _publish_no_clobber(path: Path, data: bytes) -> None:
    if path.exists() or path.is_symlink():
        raise CausalAggregateError(
            "aggregate output already exists; immutable no-clobber applies"
        )
    parent = _require_directory(path.parent, context="aggregate output parent")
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
        raise CausalAggregateError(
            f"no-clobber aggregate publication failed: {error}"
        ) from error
    finally:
        if stage is not None and stage.exists():
            stage.unlink()


def publish_aggregate(
    campaign_root: Path,
    design_id: str,
    output_path: Path,
    *,
    matched_campaign_root: Path | None = None,
) -> dict[str, Any]:
    """Validate and immutably publish one complete design aggregate."""

    primary = _require_directory(campaign_root, context="campaign root")
    output_parent = _require_directory(
        output_path.parent,
        context="aggregate output parent",
    )
    prohibited = {primary, primary / "shards", primary / "lifecycle"}
    if matched_campaign_root is not None:
        matched = _require_directory(
            matched_campaign_root,
            context="matched campaign root",
        )
        if os.path.samefile(primary, matched):
            raise CausalAggregateError(
                "L and matched new-sham campaigns must be physically distinct"
            )
        prohibited.update({matched, matched / "shards", matched / "lifecycle"})
    if output_parent in prohibited:
        raise CausalAggregateError(
            "aggregate output must be outside immutable campaign directories"
        )
    aggregate = build_aggregate(
        primary,
        design_id,
        matched_campaign_root=matched_campaign_root,
    )
    data = runner.canonical_json_bytes(aggregate) + b"\n"
    if len(data) > runner.MAX_JSON_BYTES:
        raise CausalAggregateError(
            "aggregate exceeds the canonical publication byte limit"
        )
    _publish_no_clobber(output_path, data)
    return aggregate


def publish_aggregate_bundle(
    s_campaign_root: Path,
    m_campaign_root: Path,
    l_campaign_root: Path,
    matched_campaign_root: Path,
    output_path: Path,
) -> dict[str, Any]:
    """Build and immutably publish the complete non-pooled package."""

    roots = _distinct_bundle_roots(
        [
            s_campaign_root,
            m_campaign_root,
            l_campaign_root,
            matched_campaign_root,
        ]
    )
    output_parent = _require_directory(
        output_path.parent,
        context="bundle output parent",
    )
    prohibited = {
        path for root in roots for path in (root, root / "shards", root / "lifecycle")
    }
    if output_parent in prohibited:
        raise CausalAggregateError("bundle output must be outside immutable campaigns")
    bundle = build_aggregate_bundle(*roots)
    data = runner.canonical_json_bytes(bundle) + b"\n"
    if len(data) > runner.MAX_JSON_BYTES:
        raise CausalAggregateError(
            "bundle exceeds the canonical publication byte limit"
        )
    _publish_no_clobber(output_path, data)
    return bundle


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--bundle",
        action="store_true",
        help="require and aggregate exact S, M, L, and matched-new-sham roots",
    )
    parser.add_argument("--campaign", type=Path)
    parser.add_argument("--design-id", choices=SCIENTIFIC_DESIGNS)
    parser.add_argument("--s-campaign", type=Path)
    parser.add_argument("--m-campaign", type=Path)
    parser.add_argument("--l-campaign", type=Path)
    parser.add_argument(
        "--matched-campaign",
        type=Path,
        help="L-matched-new-sham root for either L design or full bundle",
    )
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        if arguments.bundle:
            bundle_roots = (
                arguments.s_campaign,
                arguments.m_campaign,
                arguments.l_campaign,
                arguments.matched_campaign,
            )
            if (
                arguments.campaign is not None
                or arguments.design_id is not None
                or any(path is None for path in bundle_roots)
            ):
                raise CausalAggregateError(
                    "--bundle requires exactly --s-campaign, --m-campaign, "
                    "--l-campaign, and --matched-campaign"
                )
            aggregate = publish_aggregate_bundle(
                *bundle_roots,
                arguments.output,
            )
            summary = {
                "exact_cell_denominator": 3360,
                "output": str(arguments.output),
                "record_sha256": aggregate["record_sha256"],
                "status": "bundle-published",
            }
        else:
            if (
                arguments.campaign is None
                or arguments.design_id is None
                or any(
                    path is not None
                    for path in (
                        arguments.s_campaign,
                        arguments.m_campaign,
                        arguments.l_campaign,
                    )
                )
            ):
                raise CausalAggregateError(
                    "single-design mode requires --campaign and --design-id"
                )
            aggregate = publish_aggregate(
                arguments.campaign,
                arguments.design_id,
                arguments.output,
                matched_campaign_root=arguments.matched_campaign,
            )
            summary = {
                "design_id": arguments.design_id,
                "exact_cell_denominator": aggregate["record"]["exact_cell_denominator"],
                "output": str(arguments.output),
                "record_sha256": aggregate["record_sha256"],
                "status": "published",
            }
    except (OSError, CausalAggregateError) as error:
        print(f"experiment017 causal aggregate failed: {error}", file=os.sys.stderr)
        return 2
    print(runner.canonical_json_bytes(summary).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
