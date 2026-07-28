#!/usr/bin/env python3
"""Preselect and verify deterministic privacy-safe Experiment 017 v2 replays.

This verifier executes no cell.  From frozen protocol and plan identities
alone it selects a fixed, source-code-preregistered reporting subset of
complete S quartets, M pairs, or L/L-new-sham ordinals.  The subset never
narrows campaign acceptance: every source and replay input must contain and
validate the complete registered campaign denominator.

Byte comparison is deliberately dormant unless ``--replay-campaign`` is
explicitly provided.  When provided, compact validated digests are compared
for every ordinal in the full denominator; the selected subset remains only a
preregistered reporting/audit view.  Both campaigns require valid append-only
lifecycle custody and an identical execution closure.  This tool never invokes the runner, solver,
optimizer, certifier, compiler, simulator, or runtime.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
import hashlib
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
    run_experiment017_primary_sham_causal_followups_v2 as runner,
)

from tools import (  # noqa: E402
    verify_experiment017_primary_sham_causal_shards_v2 as shard_validator,
)


VERIFIER_PATH = Path(__file__).resolve()
VERIFICATION_SCHEMA = "waferqeq.experiment017-primary-sham-causal-replay-verification"
VERIFICATION_VERSION = 2
SELECTION_SCHEMA = "waferqeq.experiment017-primary-sham-causal-replay-selection"
ENVELOPE_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"
SELECTION_DOMAIN = "waferqeq-experiment017-causal-replay-selection-v2"
REPLAY_DESIGNS = tuple(runner.DESIGN_ORDER)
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
GROUP_SIZE = {
    runner.DESIGN_S: 4,
    runner.DESIGN_M: 2,
    runner.DESIGN_L: 1,
    runner.DESIGN_L_NEW_SHAM: 1,
}
SELECTED_GROUP_COUNT = {
    runner.DESIGN_S: 4,
    runner.DESIGN_M: 8,
    runner.DESIGN_L: 16,
    runner.DESIGN_L_NEW_SHAM: 16,
}
PREREGISTERED_ORDINALS = {
    runner.DESIGN_S: [
        204,
        205,
        206,
        207,
        724,
        725,
        726,
        727,
        1000,
        1001,
        1002,
        1003,
        1104,
        1105,
        1106,
        1107,
    ],
    runner.DESIGN_M: [
        274,
        275,
        318,
        319,
        386,
        387,
        544,
        545,
        610,
        611,
        874,
        875,
        1008,
        1009,
        1062,
        1063,
    ],
    runner.DESIGN_L: [
        19,
        50,
        75,
        101,
        148,
        186,
        188,
        206,
        249,
        305,
        321,
        384,
        411,
        444,
        515,
        520,
    ],
    runner.DESIGN_L_NEW_SHAM: [
        19,
        50,
        75,
        101,
        148,
        186,
        188,
        206,
        249,
        305,
        321,
        384,
        411,
        444,
        515,
        520,
    ],
}
CLAIM_BOUNDARY = {
    "byte_equality_implies_scientific_validity": False,
    "chemistry_relevance_verified": False,
    "compiler_or_csl_execution_verified": False,
    "cryptographic_authenticity_verified": False,
    "device_legality_verified": False,
    "evidence_eligible": False,
    "fabric_simulator_execution_verified": False,
    "physical_wse3_execution_verified": False,
    "prior_campaign_a_wall_time_eligible": False,
    "replay_selection_uses_outcomes_or_shard_bytes": False,
    "replay_selection_verifies_full_denominator": False,
    "source_and_replay_inputs_require_full_registered_denominator": True,
    "byte_comparison_scope_is_full_registered_denominator": True,
    "runtime_execution_verified": False,
    "scientific_wall_time_or_throughput_eligible": False,
    "self_hash_establishes_authenticity": False,
    "timing_or_throughput_claimed": False,
}


class CausalReplayVerificationError(ValueError):
    """Raised when replay selection or custody verification fails closed."""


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
        raise CausalReplayVerificationError(
            "privacy-v2 protocol, plan, or census changed"
        )


def _validate_privacy_safe_source_paths(files: Sequence[Mapping[str, Any]]) -> None:
    expected_disclosure = runner.DISCLOSURE_RELATIVE_PATH.as_posix()
    paths = [item["path"] for item in files]
    if paths.count(expected_disclosure) != 1:
        raise CausalReplayVerificationError(
            "execution closure lacks the unique sanitized Campaign-A disclosure"
        )
    disclosure = files[paths.index(expected_disclosure)]
    if disclosure["sha256"] != FROZEN_DISCLOSURE_FILE_SHA256:
        raise CausalReplayVerificationError(
            "sanitized Campaign-A disclosure binding changed"
        )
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
            raise CausalReplayVerificationError(
                "execution closure contains a private or noncanonical source path"
            )


def _reject_outcome_timing_evidence(value: object, *, context: str) -> None:
    if type(value) is dict:
        for key, nested in value.items():
            if type(key) is not str:
                raise CausalReplayVerificationError(
                    f"{context} contains a non-string key"
                )
            normalized = key.lower().replace("-", "_")
            if (
                "throughput" in normalized
                or "elapsed" in normalized
                or "duration" in normalized
                or ("wall" in normalized and "time" in normalized)
            ):
                raise CausalReplayVerificationError(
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
            raise CausalReplayVerificationError(
                f"{context} contains scientifically ineligible timing evidence"
            )


def _is_sha256(value: object) -> bool:
    return (
        type(value) is str
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _require_design(design_id: str) -> str:
    _assert_privacy_v2_contract()
    if type(design_id) is not str or design_id not in REPLAY_DESIGNS:
        raise CausalReplayVerificationError("unknown causal replay design")
    return design_id


def _require_directory(path: Path, *, context: str) -> Path:
    if path.is_symlink() or not path.is_dir():
        raise CausalReplayVerificationError(f"{context} is not a nonsymlink directory")
    return path.resolve(strict=True)


def _selection_seed(design_id: str) -> str:
    design_id = _require_design(design_id)
    if design_id in {runner.DESIGN_L, runner.DESIGN_L_NEW_SHAM}:
        identity = (
            f"L-paired|{runner.COMPARATOR_PLAN_SHA256}|"
            f"{runner.CURRENT_SHAM_ENABLED_PLAN_SHA256}"
        )
    else:
        identity = f"{design_id}|{runner.PLAN_SHA256[design_id]}"
    return (
        f"{SELECTION_DOMAIN}|{runner.PROTOCOL_FILE_SHA256}|"
        f"{runner.PROTOCOL_SHA256}|{identity}"
    )


def _selection_record(design_id: str) -> dict[str, Any]:
    """Select fixed replay groups without reading any campaign or outcome."""

    design_id = _require_design(design_id)
    group_size = GROUP_SIZE[design_id]
    cell_count = runner.CELL_COUNTS[design_id]
    if cell_count % group_size:
        raise CausalReplayVerificationError(
            "frozen plan is not divisible into registered replay groups"
        )
    group_count = cell_count // group_size
    selected_group_count = SELECTED_GROUP_COUNT[design_id]
    seed = _selection_seed(design_id)
    ranked = sorted(
        (
            hashlib.sha256(f"{seed}|group={group_index}".encode("ascii")).hexdigest(),
            group_index,
        )
        for group_index in range(group_count)
    )
    selected_groups = sorted(
        group_index for _score, group_index in ranked[:selected_group_count]
    )
    ordinals = [
        ordinal
        for group_index in selected_groups
        for ordinal in range(
            group_index * group_size,
            (group_index + 1) * group_size,
        )
    ]
    ranges = [
        {
            "end_ordinal": (group_index + 1) * group_size - 1,
            "start_ordinal": group_index * group_size,
        }
        for group_index in selected_groups
    ]
    if ordinals != PREREGISTERED_ORDINALS[design_id]:
        raise CausalReplayVerificationError(
            "derived replay ordinals differ from the frozen preregistration"
        )
    record = {
        "algorithm": (
            "sha256-rank-all-registered-contiguous-scientific-units-then-take-lowest-v2"
        ),
        "campaign_a_privacy_custody": dict(PRIVACY_CUSTODY_BOUNDARY),
        "cell_count": cell_count,
        "design_id": design_id,
        "execution_ranges": ranges,
        "group_count": group_count,
        "group_size": group_size,
        "ordered_group_indices": selected_groups,
        "ordered_ordinals": ordinals,
        "outcome_or_shard_input_count": 0,
        "plan_sha256": runner.PLAN_SHA256[design_id],
        "registered_new_execution_cell_denominator": (
            FROZEN_NEW_EXECUTION_CELL_DENOMINATOR
        ),
        "protocol_file_sha256": runner.PROTOCOL_FILE_SHA256,
        "protocol_sha256": runner.PROTOCOL_SHA256,
        "protocol_version": 2,
        "schema": SELECTION_SCHEMA,
        "shard_schema": runner.SHARD_SCHEMA,
        "shard_version": 2,
        "seed_ascii": seed,
        "seed_sha256": runner.sha256_bytes(seed.encode("ascii")),
        "selected_group_count": selected_group_count,
        "selected_ordinal_count": len(ordinals),
        "version": VERIFICATION_VERSION,
    }
    record["selection_sha256"] = runner.sha256_record(record)
    record["selection_sha256_scope"] = (
        "sha256-of-canonical-selection-record-before-selection-hash-fields-v1"
    )
    return record


def _validate_selected_index(
    value: object,
    *,
    design_id: str,
    selection: Mapping[str, Any],
) -> list[Mapping[str, Any]]:
    expected_ordinals = selection.get("ordered_ordinals")
    if type(value) not in {list, tuple} or type(expected_ordinals) is not list:
        raise CausalReplayVerificationError("selected replay index shape changed")
    expected_filenames = _expected_filenames(design_id, expected_ordinals)
    if len(value) != len(expected_ordinals):
        raise CausalReplayVerificationError("selected replay index denominator changed")
    expected_keys = {
        "filename",
        "ordinal",
        "outcome_record_sha256",
        "outcome_status",
        "record_sha256",
        "shard_file_sha256",
    }
    for expected_ordinal, expected_filename, item in zip(
        expected_ordinals,
        expected_filenames,
        value,
        strict=True,
    ):
        if (
            type(item) is not dict
            or set(item) != expected_keys
            or item["ordinal"] != expected_ordinal
            or item["filename"] != expected_filename
            or type(item["outcome_status"]) is not str
            or not item["outcome_status"]
            or not _is_sha256(item["outcome_record_sha256"])
            or not _is_sha256(item["record_sha256"])
            or not _is_sha256(item["shard_file_sha256"])
        ):
            raise CausalReplayVerificationError(
                "selected replay index is reordered, duplicated, or tampered"
            )
    return list(value)


def _validate_closure(value: object) -> dict[str, Any]:
    if type(value) is not dict or set(value) != {
        "closure_sha256",
        "closure_sha256_scope",
        "file_count",
        "files",
        "runtime_environment",
    }:
        raise CausalReplayVerificationError("execution source closure shape changed")
    files = value["files"]
    if type(files) is not list or not files or value["file_count"] != len(files):
        raise CausalReplayVerificationError(
            "execution source closure denominator changed"
        )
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
            raise CausalReplayVerificationError("execution source file binding changed")
        paths.append(item["path"])
    if paths != sorted(paths) or len(paths) != len(set(paths)):
        raise CausalReplayVerificationError(
            "execution source closure paths are not sorted and unique"
        )
    expected = runner.sha256_record(
        {
            "files": files,
            "runtime_environment": value["runtime_environment"],
        }
    )
    if (
        value["closure_sha256_scope"] != EXECUTION_CLOSURE_SCOPE
        or not _is_sha256(value["closure_sha256"])
        or value["closure_sha256"] != expected
    ):
        raise CausalReplayVerificationError(
            "execution source closure self-hash changed"
        )
    _validate_privacy_safe_source_paths(files)
    return value


def _campaign_snapshot(
    campaign_root: Path,
    design_id: str,
    *,
    expected_ordinals: Sequence[int],
) -> dict[str, Any]:
    root = _require_directory(campaign_root, context="campaign root")
    expected = list(range(runner.CELL_COUNTS[design_id]))
    if list(expected_ordinals) != expected:
        raise CausalReplayVerificationError(
            "replay verification requires a full completed campaign"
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
        raise CausalReplayVerificationError(str(error)) from error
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
        raise CausalReplayVerificationError("complete campaign audit contract changed")
    binding_map: dict[int, dict[str, Any]] = {}
    for ordinal, filename in enumerate(_expected_filenames(design_id, expected)):
        try:
            binding = campaign._validate_shard(
                root / "shards" / filename,
                ordinal=ordinal,
                preflight=preflight,
            )
        except (OSError, campaign.CampaignError) as error:
            raise CausalReplayVerificationError(str(error)) from error
        binding_map[ordinal] = {"ordinal": ordinal, **binding}
    return {
        "audit_record_sha256": runner.sha256_record(audit),
        "binding_map": binding_map,
        "execution_source_closure": closure,
        "ordinals": expected,
        "root": root,
        "shard_paths": shard_paths,
        "shard_resource_usage": shard_resources,
    }


def _plan_for(
    context: Mapping[str, Any],
    design_id: str,
) -> Mapping[str, Any]:
    try:
        plan = runner._mode_plan(context, design_id)
    except (KeyError, TypeError, runner.CausalFollowupRunnerError) as error:
        raise CausalReplayVerificationError(
            "frozen replay plan is unavailable"
        ) from error
    cells = plan.get("cells") if type(plan) is dict else None
    if (
        type(cells) is not list
        or len(cells) != runner.CELL_COUNTS[design_id]
        or plan.get("plan_sha256") != runner.PLAN_SHA256[design_id]
        or [cell.get("ordinal") for cell in cells]
        != list(range(runner.CELL_COUNTS[design_id]))
    ):
        raise CausalReplayVerificationError("frozen replay plan identity changed")
    return plan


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
        raise CausalReplayVerificationError("campaign shard entry budget exceeded")
    shard_dir = _require_directory(root / "shards", context="campaign shards")
    entries: list[Path] = []
    total_bytes = 0
    with os.scandir(shard_dir) as iterator:
        for directory_entry in iterator:
            if len(entries) >= MAX_CAMPAIGN_SHARD_ENTRIES:
                raise CausalReplayVerificationError(
                    "campaign shard entry budget exceeded"
                )
            path = shard_dir / directory_entry.name
            if (
                path.is_symlink()
                or directory_entry.is_symlink()
                or not directory_entry.is_file(follow_symlinks=False)
            ):
                raise CausalReplayVerificationError(
                    "campaign shard set contains a symlink or non-file"
                )
            size = directory_entry.stat(follow_symlinks=False).st_size
            if size < 0 or size > runner.MAX_JSON_BYTES:
                raise CausalReplayVerificationError(
                    "campaign shard byte budget exceeded"
                )
            total_bytes += size
            if total_bytes > MAX_CAMPAIGN_TOTAL_SHARD_BYTES:
                raise CausalReplayVerificationError(
                    "campaign-wide shard byte budget exceeded"
                )
            entries.append(path)
    names = [entry.name for entry in entries]
    expected_names = _expected_filenames(design_id, ordinals)
    observed = set(names)
    expected = set(expected_names)
    if len(names) != len(observed) or observed != expected:
        raise CausalReplayVerificationError(
            "campaign shard set differs from exact lifecycle custody: "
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


def _exact_paths(
    root: Path,
    design_id: str,
    ordinals: Sequence[int],
) -> tuple[Path, ...]:
    paths, _resources = _bounded_shard_inventory(root, design_id, ordinals)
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
        raise CausalReplayVerificationError(str(error)) from error
    record = envelope.get("record") if type(envelope) is dict else None
    if (
        type(record) is not dict
        or record.get("schema") != runner.SHARD_SCHEMA
        or record.get("version") != 2
        or record.get("protocol_file_sha256") != FROZEN_PROTOCOL_FILE_SHA256
        or record.get("protocol_sha256") != FROZEN_PROTOCOL_SHA256
        or record.get("execution_plan_sha256") != FROZEN_PLAN_SHA256[design_id]
    ):
        raise CausalReplayVerificationError(
            "validated replay shard privacy-v2 binding changed"
        )
    _reject_outcome_timing_evidence(
        record.get("outcome"),
        context=f"validated replay shard ordinal {ordinal}",
    )
    return envelope


def _read_shard_digests(
    snapshot: Mapping[str, Any],
    design_id: str,
    *,
    plan: Mapping[str, Any],
    selected_ordinals: Sequence[int],
    catalog: object | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    ordinals = snapshot["ordinals"]
    paths = snapshot.get("shard_paths")
    if type(paths) is not tuple:
        paths = _exact_paths(snapshot["root"], design_id, ordinals)
    closure = snapshot["execution_source_closure"]
    if len(plan.get("cells", [])) != len(ordinals):
        raise CausalReplayVerificationError("streamed replay plan denominator changed")
    selected = set(selected_ordinals)
    if len(selected) != len(selected_ordinals) or not selected.issubset(set(ordinals)):
        raise CausalReplayVerificationError("selected replay ordinal set changed")
    selected_index: list[dict[str, Any]] = []
    digests: list[dict[str, Any]] = []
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
                context=f"validated replay shard ordinal {ordinal}",
            )
        except (OSError, runner.CausalFollowupRunnerError) as error:
            raise CausalReplayVerificationError(str(error)) from error
        digest = runner.sha256_bytes(raw)
        binding = snapshot["binding_map"][ordinal]
        if (
            binding["file_sha256"] != digest
            or binding["record_sha256"] != envelope["record_sha256"]
        ):
            raise CausalReplayVerificationError(
                f"lifecycle no longer binds replay shard ordinal {ordinal}"
            )
        digest_record = {
            "ordinal": ordinal,
            "record_sha256": envelope["record_sha256"],
            "shard_file_sha256": digest,
        }
        digests.append(digest_record)
        if ordinal in selected:
            outcome = envelope["record"]["outcome"]
            selected_index.append(
                {
                    "filename": path.name,
                    "ordinal": ordinal,
                    "outcome_record_sha256": runner.sha256_record(outcome),
                    "outcome_status": outcome["status"],
                    "record_sha256": envelope["record_sha256"],
                    "shard_file_sha256": digest,
                }
            )
    if _exact_paths(snapshot["root"], design_id, ordinals) != paths:
        raise CausalReplayVerificationError(
            "campaign shard identity changed during replay verification"
        )
    for path, digest_record in zip(paths, digests, strict=True):
        try:
            observed = runner._read_regular(path)
        except (OSError, runner.CausalFollowupRunnerError) as error:
            raise CausalReplayVerificationError(str(error)) from error
        if runner.sha256_bytes(observed) != digest_record["shard_file_sha256"]:
            raise CausalReplayVerificationError(
                f"campaign shard changed after validation: {path.name}"
            )
    if [item["ordinal"] for item in selected_index] != list(selected_ordinals):
        raise CausalReplayVerificationError("selected source shard order changed")
    return selected_index, digests


def _selected_from_complete(
    source_snapshot: Mapping[str, Any],
    design_id: str,
    selection: Mapping[str, Any],
    *,
    plan: Mapping[str, Any],
    catalog: object | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    return _read_shard_digests(
        source_snapshot,
        design_id,
        plan=plan,
        selected_ordinals=selection["ordered_ordinals"],
        catalog=catalog,
    )


def _reject_shared_shard_files(
    source_snapshot: Mapping[str, Any],
    replay_snapshot: Mapping[str, Any],
    design_id: str,
) -> None:
    ordinals = list(range(runner.CELL_COUNTS[design_id]))
    source_paths = _exact_paths(source_snapshot["root"], design_id, ordinals)
    replay_paths = _exact_paths(replay_snapshot["root"], design_id, ordinals)
    for ordinal, (source_path, replay_path) in enumerate(
        zip(source_paths, replay_paths, strict=True)
    ):
        if os.path.samefile(source_path, replay_path):
            raise CausalReplayVerificationError(
                "source and replay shard are the same filesystem object at "
                f"ordinal {ordinal}"
            )


def _stream_canonical_byte_equalities(
    source_snapshot: Mapping[str, Any],
    replay_snapshot: Mapping[str, Any],
    design_id: str,
    source_digests: Sequence[Mapping[str, Any]],
    replay_digests: Sequence[Mapping[str, Any]],
) -> list[bool]:
    ordinals = list(range(runner.CELL_COUNTS[design_id]))
    source_paths = _exact_paths(source_snapshot["root"], design_id, ordinals)
    replay_paths = _exact_paths(replay_snapshot["root"], design_id, ordinals)
    if len(source_digests) != len(ordinals) or len(replay_digests) != len(ordinals):
        raise CausalReplayVerificationError(
            "direct byte comparison denominator changed"
        )
    equalities = []
    for ordinal, (source_path, replay_path) in enumerate(
        zip(source_paths, replay_paths, strict=True)
    ):
        try:
            source_raw = runner._read_regular(source_path)
            replay_raw = runner._read_regular(replay_path)
        except (OSError, runner.CausalFollowupRunnerError) as error:
            raise CausalReplayVerificationError(str(error)) from error
        if (
            runner.sha256_bytes(source_raw)
            != source_digests[ordinal]["shard_file_sha256"]
            or runner.sha256_bytes(replay_raw)
            != replay_digests[ordinal]["shard_file_sha256"]
        ):
            raise CausalReplayVerificationError(
                f"campaign shard changed before direct byte comparison at {ordinal}"
            )
        equalities.append(source_raw == replay_raw)
    return equalities


def _comparison_records(
    source_digests: Sequence[Mapping[str, Any]],
    replay_digests: Sequence[Mapping[str, Any]],
    canonical_byte_equalities: Sequence[bool],
    design_id: str,
) -> tuple[list[dict[str, Any]], bool]:
    denominator = runner.CELL_COUNTS[design_id]
    if (
        len(source_digests) != denominator
        or len(replay_digests) != denominator
        or len(canonical_byte_equalities) != denominator
        or any(type(value) is not bool for value in canonical_byte_equalities)
    ):
        raise CausalReplayVerificationError(
            "source and replay full denominators differ"
        )
    comparison = []
    all_equal = True
    for ordinal, (source_digest, replay_digest, equal) in enumerate(
        zip(
            source_digests,
            replay_digests,
            canonical_byte_equalities,
            strict=True,
        )
    ):
        if (
            type(source_digest) is not dict
            or type(replay_digest) is not dict
            or set(source_digest) != {"ordinal", "record_sha256", "shard_file_sha256"}
            or set(replay_digest) != {"ordinal", "record_sha256", "shard_file_sha256"}
            or source_digest["ordinal"] != ordinal
            or replay_digest["ordinal"] != ordinal
            or not _is_sha256(source_digest["record_sha256"])
            or not _is_sha256(replay_digest["record_sha256"])
            or not _is_sha256(source_digest["shard_file_sha256"])
            or not _is_sha256(replay_digest["shard_file_sha256"])
        ):
            raise CausalReplayVerificationError(
                "full replay compact digest order differs from frozen plan"
            )
        if equal != (
            source_digest["shard_file_sha256"] == replay_digest["shard_file_sha256"]
        ):
            raise CausalReplayVerificationError(
                "direct byte equality and canonical shard digest equality disagree"
            )
        all_equal = all_equal and equal
        comparison.append(
            {
                "canonical_shard_bytes_equal": equal,
                "ordinal": ordinal,
                "replay_record_sha256": replay_digest["record_sha256"],
                "replay_shard_file_sha256": replay_digest["shard_file_sha256"],
                "source_record_sha256": source_digest["record_sha256"],
                "source_shard_file_sha256": source_digest["shard_file_sha256"],
            }
        )
    return comparison, all_equal


def _verification_record_from_verified(
    design_id: str,
    *,
    selection: Mapping[str, Any],
    source_snapshot: Mapping[str, Any],
    source_index: Sequence[Mapping[str, Any]],
    replay_snapshot: Mapping[str, Any] | None,
    comparison: Sequence[Mapping[str, Any]] | None,
    all_equal: bool | None,
    verifier_source_bytes: bytes,
) -> dict[str, Any]:
    design_id = _require_design(design_id)
    expected_selection = _selection_record(design_id)
    if type(selection) is not dict or dict(selection) != expected_selection:
        raise CausalReplayVerificationError("frozen replay selection changed")
    _validate_closure(source_snapshot.get("execution_source_closure"))
    source_index = _validate_selected_index(
        source_index,
        design_id=design_id,
        selection=selection,
    )
    if (replay_snapshot is None) != (comparison is None):
        raise CausalReplayVerificationError("replay comparison state is inconsistent")
    if replay_snapshot is None and all_equal is not None:
        raise CausalReplayVerificationError("selection-only replay equality changed")
    if replay_snapshot is not None and type(all_equal) is not bool:
        raise CausalReplayVerificationError("replay equality result is malformed")
    if replay_snapshot is not None:
        _validate_closure(replay_snapshot.get("execution_source_closure"))
    if replay_snapshot is not None and replay_snapshot.get(
        "execution_source_closure"
    ) != source_snapshot.get("execution_source_closure"):
        raise CausalReplayVerificationError(
            "source and replay execution closures differ"
        )
    mismatch_ordinals = (
        [
            item["ordinal"]
            for item in comparison
            if not item["canonical_shard_bytes_equal"]
        ]
        if comparison is not None
        else None
    )
    comparison_performed = replay_snapshot is not None
    replay_verified = comparison_performed and all_equal is True
    body = {
        "byte_comparison": {
            "all_full_denominator_canonical_shard_bytes_equal": all_equal,
            "comparison_denominator": (
                len(comparison) if comparison is not None else 0
            ),
            "comparison_performed": comparison_performed,
            "comparison_method": (
                "streamed-direct-canonical-shard-byte-equality-with-sha256-custody"
                if comparison_performed
                else None
            ),
            "deterministic_replay_tested": comparison_performed,
            "deterministic_replay_verified": replay_verified,
            "mismatch_count": (
                len(mismatch_ordinals) if mismatch_ordinals is not None else None
            ),
            "mismatch_ordinals": mismatch_ordinals,
            "ordered_comparisons": comparison,
            "ordered_comparisons_sha256": (
                runner.sha256_record(comparison) if comparison is not None else None
            ),
            "replay_campaign_audit_record_sha256": (
                replay_snapshot["audit_record_sha256"]
                if replay_snapshot is not None
                else None
            ),
            "replay_campaign_input_resource_budget": (
                replay_snapshot.get("shard_resource_usage")
                if replay_snapshot is not None
                else None
            ),
        },
        "campaign_a_privacy_custody": dict(PRIVACY_CUSTODY_BOUNDARY),
        "claim_boundary": dict(CLAIM_BOUNDARY),
        "design_id": design_id,
        "execution_source_closure": source_snapshot["execution_source_closure"],
        "frozen_plan_sha256": dict(FROZEN_PLAN_SHA256),
        "protocol_file_sha256": runner.PROTOCOL_FILE_SHA256,
        "protocol_sha256": runner.PROTOCOL_SHA256,
        "protocol_verification_file_sha256": (runner.PROTOCOL_RECEIPT_FILE_SHA256),
        "protocol_version": 2,
        "registered_new_execution_cell_denominator": (
            FROZEN_NEW_EXECUTION_CELL_DENOMINATOR
        ),
        "replay_execution_invoked_by_this_tool": False,
        "schema": VERIFICATION_SCHEMA,
        "selection": dict(selection),
        "shard_schema": runner.SHARD_SCHEMA,
        "shard_version": 2,
        "selection_alone_establishes_deterministic_replay": False,
        "source_campaign_audit_record_sha256": source_snapshot["audit_record_sha256"],
        "source_campaign_input_resource_budget": source_snapshot.get(
            "shard_resource_usage"
        ),
        "source_complete_denominator_verified": True,
        "source_selected_shards": list(source_index),
        "source_selected_shards_sha256": runner.sha256_record(source_index),
        "status": (
            "replay-not-tested-selection-only"
            if replay_snapshot is None
            else "full-denominator-deterministic-replay-verified"
            if replay_verified
            else "full-denominator-deterministic-replay-mismatch"
        ),
        "verification_source_file_sha256": runner.sha256_bytes(verifier_source_bytes),
        "version": VERIFICATION_VERSION,
    }
    return body


def build_replay_verification(
    source_campaign_root: Path,
    design_id: str,
    *,
    replay_campaign_root: Path | None = None,
) -> dict[str, Any]:
    """Build a self-hashed replay selection/verification without execution."""

    design_id = _require_design(design_id)
    selection = _selection_record(design_id)
    try:
        verifier_source_bytes = runner._read_regular(VERIFIER_PATH)
        context = runner.load_causal_context()
        current_closure, source_snapshot_bytes = runner.snapshot_execution_sources()
    except (OSError, runner.CausalFollowupRunnerError) as error:
        raise CausalReplayVerificationError(str(error)) from error
    complete_ordinals = list(range(runner.CELL_COUNTS[design_id]))
    source_snapshot = _campaign_snapshot(
        source_campaign_root,
        design_id,
        expected_ordinals=complete_ordinals,
    )
    if source_snapshot["execution_source_closure"] != current_closure:
        raise CausalReplayVerificationError(
            "source campaign closure differs from current frozen source"
        )
    plan = _plan_for(context, design_id)
    catalog = shard_validator.load_frozen_cell_catalog()
    source_index, source_digests = _selected_from_complete(
        source_snapshot,
        design_id,
        selection,
        plan=plan,
        catalog=catalog,
    )
    replay_snapshot = None
    comparison = None
    all_equal = None
    if replay_campaign_root is not None:
        replay_root = _require_directory(
            replay_campaign_root,
            context="replay campaign root",
        )
        if os.path.samefile(source_snapshot["root"], replay_root):
            raise CausalReplayVerificationError(
                "source and replay campaigns must be physically distinct"
            )
        replay_snapshot = _campaign_snapshot(
            replay_root,
            design_id,
            expected_ordinals=complete_ordinals,
        )
        if replay_snapshot["execution_source_closure"] != current_closure:
            raise CausalReplayVerificationError(
                "replay campaign closure differs from current frozen source"
            )
        if (
            replay_snapshot["execution_source_closure"]
            != source_snapshot["execution_source_closure"]
        ):
            raise CausalReplayVerificationError(
                "source and replay execution closures differ"
            )
        _reject_shared_shard_files(source_snapshot, replay_snapshot, design_id)
        _replay_selected, replay_digests = _read_shard_digests(
            replay_snapshot,
            design_id,
            plan=plan,
            selected_ordinals=[],
            catalog=catalog,
        )
        byte_equalities = _stream_canonical_byte_equalities(
            source_snapshot,
            replay_snapshot,
            design_id,
            source_digests,
            replay_digests,
        )
        comparison, all_equal = _comparison_records(
            source_digests,
            replay_digests,
            byte_equalities,
            design_id,
        )
    body = _verification_record_from_verified(
        design_id,
        selection=selection,
        source_snapshot=source_snapshot,
        source_index=source_index,
        replay_snapshot=replay_snapshot,
        comparison=comparison,
        all_equal=all_equal,
        verifier_source_bytes=verifier_source_bytes,
    )
    try:
        runner._assert_execution_context_unchanged(
            source_snapshot_bytes,
            current_closure["runtime_environment"],
        )
        if runner._read_regular(VERIFIER_PATH) != verifier_source_bytes:
            raise CausalReplayVerificationError(
                "replay verifier source changed during verification"
            )
    except (OSError, runner.CausalFollowupRunnerError) as error:
        raise CausalReplayVerificationError(str(error)) from error
    return {
        "record": body,
        "record_sha256": runner.sha256_record(body),
        "record_sha256_scope": ENVELOPE_SCOPE,
    }


def _publish_no_clobber(path: Path, data: bytes) -> None:
    if path.exists() or path.is_symlink():
        raise CausalReplayVerificationError(
            "verification output exists; immutable no-clobber applies"
        )
    parent = _require_directory(path.parent, context="verification output parent")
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
        raise CausalReplayVerificationError(
            f"no-clobber replay verification publication failed: {error}"
        ) from error
    finally:
        if stage is not None and stage.exists():
            stage.unlink()


def publish_replay_verification(
    source_campaign_root: Path,
    design_id: str,
    output_path: Path,
    *,
    replay_campaign_root: Path | None = None,
) -> dict[str, Any]:
    """Validate and immutably publish a replay verification artifact."""

    source = _require_directory(
        source_campaign_root,
        context="source campaign root",
    )
    prohibited = {source, source / "shards", source / "lifecycle"}
    if replay_campaign_root is not None:
        replay = _require_directory(
            replay_campaign_root,
            context="replay campaign root",
        )
        if os.path.samefile(source, replay):
            raise CausalReplayVerificationError(
                "source and replay campaigns must be physically distinct"
            )
        prohibited.update({replay, replay / "shards", replay / "lifecycle"})
    output_parent = _require_directory(
        output_path.parent,
        context="verification output parent",
    )
    if output_parent in prohibited:
        raise CausalReplayVerificationError(
            "verification output must be outside immutable campaigns"
        )
    verification = build_replay_verification(
        source,
        design_id,
        replay_campaign_root=replay_campaign_root,
    )
    data = runner.canonical_json_bytes(verification) + b"\n"
    if len(data) > runner.MAX_JSON_BYTES:
        raise CausalReplayVerificationError(
            "replay verification exceeds publication byte limit"
        )
    _publish_no_clobber(output_path, data)
    return verification


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", type=Path, required=True)
    parser.add_argument("--design-id", choices=REPLAY_DESIGNS, required=True)
    parser.add_argument(
        "--replay-campaign",
        type=Path,
        help=(
            "explicitly enable comparison against a distinct campaign "
            "containing the complete registered design denominator; the "
            "preregistered ordinals are a reporting subset only"
        ),
    )
    parser.add_argument("--output", type=Path, required=True)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        verification = publish_replay_verification(
            arguments.campaign,
            arguments.design_id,
            arguments.output,
            replay_campaign_root=arguments.replay_campaign,
        )
    except (OSError, CausalReplayVerificationError) as error:
        print(
            f"experiment017 causal replay verification failed: {error}",
            file=os.sys.stderr,
        )
        return 2
    record = verification["record"]
    print(
        runner.canonical_json_bytes(
            {
                "byte_comparison_performed": record["byte_comparison"][
                    "comparison_performed"
                ],
                "design_id": arguments.design_id,
                "output": str(arguments.output),
                "record_sha256": verification["record_sha256"],
                "selected_ordinal_count": record["selection"]["selected_ordinal_count"],
                "status": record["status"],
            }
        ).decode("ascii")
    )
    if (
        record["byte_comparison"]["comparison_performed"]
        and not record["byte_comparison"][
            "all_full_denominator_canonical_shard_bytes_equal"
        ]
    ):
        return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
