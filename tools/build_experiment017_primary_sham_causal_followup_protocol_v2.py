#!/usr/bin/env python3
"""Build the privacy-refrozen Experiment 017 causal follow-up protocol v2.

The protocol contains no new follow-up outcomes.  It freezes three plans:

* 1,120 exact fixed-state sham cells (70 x 2 x 2 x 4); and
* 1,120 masked A0-versus-S0 optimizer cells (70 x 2 x 2 x 2 x 2); and
* 560 legacy-only optimizer cells matched to the existing 560 sham-enabled
  cells.

The legacy-only design identifies candidate-set augmentation, not a pure
main-versus-sham route replacement.  Version 2 preserves the three scientific
plans exactly and replaces the private, path-bearing Campaign-A lifecycle
history with one fixed sanitized disclosure.  It never reads a raw lifecycle
receipt or an outcome shard.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
import sys
from pathlib import Path, PurePosixPath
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
ANALYSIS_PATH = EXPERIMENT / "primary_sham_outcome_analysis_v1.json"
CUSTODY_PATH = EXPERIMENT / "primary_sham_outcome_analysis_custody_v1.json"
EXECUTION_POLICY_PATH = EXPERIMENT / "primary_sham_outcome_execution_policy_v1.json"
OUTPUT_PATH = EXPERIMENT / "primary_sham_causal_followup_protocol_v2.json"

MANIFEST_FILE_SHA256 = (
    "e8efd824c232265e7f8db78a16da07615e8c768dba99a2eeaf00d79d3f787d29"
)
MANIFEST_SHA256 = "eab5c6a223ea0009a20137c4bbb2c88a8c129ed2d0181d84994b6cbffb460693"
ANALYSIS_SHA256 = "2ceff15691bc87220c3ad36b27add15706f2da8db8426ec21fc1d632730ef52b"
CUSTODY_SHA256 = "056775d176d84c6f6dc12cb12a54add1c284ac38b33eb58a63abfa63ca221fb2"
EXECUTION_POLICY_SHA256 = (
    "2b07a8dbb92dcb6a1ccd0e488a006dd16ac1866986bf4610daa1b4f822ddaba3"
)
PRODUCER_SOURCE_CLOSURE_SHA256 = (
    "ad68925a2f0c658bfd9eb41a99f168ae02bacaf36f5401f103ab7c490e59088a"
)
GEOMETRY_RECEIPT_FILE_SHA256 = (
    "13a2c1a9b53ea387f9e33d8573a92809a428405365280c909515a72dd26d84f8"
)
GEOMETRY_RECEIPT_INNER_SHA256 = (
    "4aa7159190674713a36f0ba1783a384d437d3de403e32a5fa24303ab6c587032"
)
CURRENT_SHAM_ENABLED_PLAN_SHA256 = (
    "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"
)
SENTINEL_PLAN_FILE_SHA256 = (
    "c8aaa400322e85efa12d465ad6898c3489954b01fe011395973685f3d5389bcc"
)
PRIOR_SENTINEL_ORDINALS = (0, 1, 78, 79, 146, 147, 204, 205)
DISCLOSURE_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "campaign_a_administrative_custody_disclosure_v1.json"
)
DISCLOSURE_FILE_SHA256 = (
    "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
)
DISCLOSURE_RECORD_SHA256 = (
    "a2ffb33cecc1bee83629c34164f3753c537bec9c78488dcfd5dd42d57e861c86"
)
DISCLOSURE_SCHEMA = (
    "waferqeq.experiment017-campaign-a-administrative-custody-disclosure"
)
DISCLOSURE_STATUS = (
    "sanitized-derived-disclosure-of-private-pre-freeze-administrative-history"
)
PREDECESSOR_PROTOCOL_FILE_SHA256 = (
    "709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203"
)
PREDECESSOR_PROTOCOL_SHA256 = (
    "53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e"
)

PROTOCOL_SCHEMA = "waferqeq.experiment017-primary-sham-causal-followup-protocol"
RESTRICTED_PLAN_SCHEMA = (
    "waferqeq.experiment017-primary-sham-restricted-four-state-plan"
)
COMPARATOR_PLAN_SCHEMA = (
    "waferqeq.experiment017-primary-sham-legacy-main-comparator-plan"
)
MASKED_PLAN_SCHEMA = (
    "waferqeq.experiment017-primary-sham-masked-route-intervention-plan"
)
PROTOCOL_VERSION = 2
PLAN_VERSION = 1
STATE_ORDER = ("II", "S0I1", "I0A1", "S0A1")
MAIN_STATE_ORDER = ("II", "A0I1", "I0A1", "A0A1")
ARM_ORDER = ("A1", "A2")
CAPACITY_ORDER = ("p", "2p")
MASKED_CONDITION_ORDER = ("main-A0", "sham-S0")
SCIENTIFIC_FIELDS = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
)


class ProtocolBuildError(ValueError):
    """Raised when a frozen input or derived protocol invariant changes."""


MANIFEST_RELATIVE_PATH = PurePosixPath(
    "evidence/experiment017-primary-sham-portfolio-20260727/"
    "primary-sham-portfolio-manifest.json"
)
ANALYSIS_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/primary_sham_outcome_analysis_v1.json"
)
CUSTODY_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_outcome_analysis_custody_v1.json"
)
EXECUTION_POLICY_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_outcome_execution_policy_v1.json"
)
OUTPUT_RELATIVE_PATH = PurePosixPath(
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_followup_protocol_v2.json"
)
ENVELOPE_SCOPE = "sha256-of-canonical-ascii-json-of-record-field-v1"


@dataclass(frozen=True)
class ProtocolBuildLayout:
    """One repository root with fixed, nonredirectable relative inputs."""

    root: Path


def production_layout() -> ProtocolBuildLayout:
    return ProtocolBuildLayout(root=ROOT)


def _layout_root(layout: ProtocolBuildLayout | None) -> Path:
    selected = production_layout() if layout is None else layout
    if type(selected) is not ProtocolBuildLayout:
        raise ProtocolBuildError("layout has the wrong type")
    root = Path(selected.root)
    if not root.is_absolute():
        raise ProtocolBuildError("layout root must be absolute")
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ProtocolBuildError("layout root is not a directory")
    return root


def _fixed_path(root: Path, relative: PurePosixPath) -> Path:
    candidate = root.joinpath(*relative.parts)
    parent = candidate.parent.resolve(strict=True)
    if parent != root and root not in parent.parents:
        raise ProtocolBuildError("fixed protocol path escapes the layout root")
    return candidate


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
        raise ProtocolBuildError("value is not canonical JSON compatible") from error


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_record(value: object) -> str:
    return sha256_bytes(canonical_json_bytes(value))


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise ProtocolBuildError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def _reject_float(_text: str) -> float:
    raise ProtocolBuildError("floating-point JSON is forbidden")


def _reject_constant(_text: str) -> object:
    raise ProtocolBuildError("non-finite JSON is forbidden")


def _load_json(path: Path, expected_sha256: str) -> tuple[bytes, Any]:
    raw = path.read_bytes()
    if sha256_bytes(raw) != expected_sha256:
        raise ProtocolBuildError(f"frozen file digest changed: {path}")
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_float=_reject_float,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ProtocolBuildError(f"frozen file is invalid JSON: {path}") from error
    return raw, value


def _load_disclosure(path: Path) -> tuple[bytes, dict[str, Any]]:
    if path.is_symlink() or not path.is_file():
        raise ProtocolBuildError("sanitized disclosure is not a regular file")
    raw, envelope = _load_json(path, DISCLOSURE_FILE_SHA256)
    if (
        len(raw) != 6012
        or not raw.endswith(b"\n")
        or raw.endswith(b"\n\n")
        or type(envelope) is not dict
        or set(envelope) != {"record", "record_sha256", "record_sha256_scope"}
        or envelope.get("record_sha256") != DISCLOSURE_RECORD_SHA256
        or envelope.get("record_sha256_scope") != ENVELOPE_SCOPE
        or type(envelope.get("record")) is not dict
        or sha256_record(envelope["record"]) != DISCLOSURE_RECORD_SHA256
        or canonical_json_bytes(envelope) + b"\n" != raw
    ):
        raise ProtocolBuildError("sanitized disclosure envelope changed")
    record = envelope["record"]
    if (
        set(record)
        != {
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
        or record.get("schema") != DISCLOSURE_SCHEMA
        or record.get("status") != DISCLOSURE_STATUS
        or record.get("version") != 1
        or record.get("claim_boundary")
        != {
            "causal_evidence": False,
            "derived_disclosure_not_original_receipt": True,
            "external_preregistration": False,
            "matched_future_pair_eligible": False,
            "raw_receipts_private_and_not_publicly_reverified": True,
            "scientific_outcome_result": False,
            "self_hash_establishes_authenticity": False,
            "timing_evidence": False,
        }
        or record.get("concurrency_and_timing")
        != {
            "administrative_timing_eligible": False,
            "concurrent_workload_observed": True,
            "sentinel_execution_claimed_uncontended": False,
            "wall_time_or_throughput_claim_allowed": False,
        }
    ):
        raise ProtocolBuildError("sanitized disclosure claim projection changed")
    identities = record.get("historical_receipt_identities")
    prior = record.get("prior_exposure")
    pointers = record.get("redaction_manifest", {}).get("pointers")
    if (
        type(identities) is not list
        or [item.get("role") for item in identities]
        != ["preflight", "start", "completion"]
        or type(prior) is not dict
        or prior.get("known_prior_sham_enabled_cell_execution_count") != 9
        or prior.get("known_prior_sham_enabled_unique_ordinal_count") != 8
        or prior.get("known_prior_sham_enabled_unique_ordinals")
        != list(PRIOR_SENTINEL_ORDINALS)
        or prior.get("prior_unretained_diagnostic")
        != {"execution_count": 1, "ordinal": 0, "shard_written": False}
        or [item.get("ordinal") for item in prior.get("retained_shards", [])]
        != list(PRIOR_SENTINEL_ORDINALS)
        or type(pointers) is not list
        or len(pointers) != 13
        or pointers
        != sorted(
            pointers,
            key=lambda item: (item.get("source_role"), item.get("pointer")),
        )
    ):
        raise ProtocolBuildError("sanitized disclosure custody projection changed")
    return raw, record


def _pe(width: int, coordinate: tuple[int, int]) -> int:
    return coordinate[1] * width + coordinate[0]


def _walk(
    start: tuple[int, int],
    directions: Sequence[str],
) -> list[tuple[tuple[int, int], tuple[int, int]]]:
    current = start
    edges = []
    deltas = {"W": (-1, 0), "D": (0, -1)}
    for direction in directions:
        dx, dy = deltas[direction]
        following = (current[0] + dx, current[1] + dy)
        if following[0] < 0 or following[1] < 0:
            raise ProtocolBuildError("derived route leaves the mesh")
        edges.append((current, following))
        current = following
    if current != (0, 0):
        raise ProtocolBuildError("derived route does not reach the consumer")
    return edges


def _tree(
    *,
    width: int,
    value_id: int,
    source: tuple[int, int],
    directions: Sequence[str],
) -> dict[str, Any]:
    edges = sorted(
        [_pe(width, tail), _pe(width, head)] for tail, head in _walk(source, directions)
    )
    root = _pe(width, source)
    return {
        "edges": edges,
        "root_pe": root,
        "terminal_pes": sorted([0, root]),
        "value_id": value_id,
    }


def _member_trees(member: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    parameters = member["parameters"]
    a = parameters["a"]
    b = parameters["b"]
    c = parameters["c"]
    width = a + b + 1
    k = a - (0 if a == 1 else max(1, a - c + 1))
    r = a - k
    trees = {
        "I0": _tree(
            width=width,
            value_id=0,
            source=(a, c),
            directions=["D"] * c + ["W"] * a,
        ),
        "I1": _tree(
            width=width,
            value_id=1,
            source=(a + b, c),
            directions=["D"] * c + ["W"] * (a + b),
        ),
        "S0": _tree(
            width=width,
            value_id=0,
            source=(a, c),
            directions=(["W"] * r + ["D"] * (c - k) + ["W"] * k + ["D"] * k),
        ),
        "A0": _tree(
            width=width,
            value_id=0,
            source=(a, c),
            directions=["W"] * a + ["D"] * c,
        ),
        "A1": _tree(
            width=width,
            value_id=1,
            source=(a + b, c),
            directions=["W"] * (a + b) + ["D"] * c,
        ),
    }
    if trees["S0"] != member["role0_A0"]["tree"]:
        raise ProtocolBuildError("independent S0 tree differs from sealed manifest")
    if trees["A1"] != member["role1_A1"]["tree"]:
        raise ProtocolBuildError("independent A1 tree differs from sealed manifest")
    return trees


def _fixed_tree_sha256(
    workload_sha256: str,
    role0: Mapping[str, Any],
    role1: Mapping[str, Any],
) -> str:
    return sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "trees": [dict(role0), dict(role1)],
            "version": 1,
            "workload_sha256": workload_sha256,
        }
    )


def _state_trees(
    trees: Mapping[str, Mapping[str, Any]],
    state: str,
    *,
    main: bool,
) -> tuple[Mapping[str, Any], Mapping[str, Any]]:
    if state == "II":
        return trees["I0"], trees["I1"]
    if state == "I0A1":
        return trees["I0"], trees["A1"]
    if state in {"S0I1", "A0I1"}:
        return trees["A0" if main else "S0"], trees["I1"]
    if state in {"S0A1", "A0A1"}:
        return trees["A0" if main else "S0"], trees["A1"]
    raise ProtocolBuildError(f"unknown state: {state}")


def _scientific_prediction(
    *,
    a: int,
    b: int,
    c: int,
    payload_words: int,
    capacity_factor: int,
    state_index: int,
    main: bool,
) -> dict[str, Any]:
    total = 2 * a + b + 2 * c
    longest_route = a + b + c
    overlap = 0
    if state_index == 0:
        overlap = a
    elif state_index == 3:
        overlap = a + c if main else a
    launched = total if capacity_factor == 1 else total - overlap
    maximum_link = 2 if capacity_factor == 1 and overlap > 0 else 1
    return {
        "launched_batches": launched,
        "maximum_directed_link_batches": maximum_link,
        "occupied_epochs": longest_route,
        "occupied_epochs_prediction_status": ("closed-form-fixed-route-prediction-R"),
        "payload_word_hops": payload_words * total,
        "transit_resident_words": payload_words * (total - 2),
    }


def _current_plan(
    manifest: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], str]:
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
                        "confirmatory_core_member": member["confirmatory_core_member"],
                        "development_scope_sha256": resolution["initial_fixed_ii"][
                            "development_scope_sha256"
                        ],
                        "initial_abstract_profile_sha256": resolution[
                            "initial_fixed_ii"
                        ]["abstract_profile_sha256"],
                        "initial_fixed_tree_sha256": resolution["initial_fixed_ii"][
                            "fixed_tree_sha256"
                        ],
                        "initial_schedule_sha256": resolution["initial_fixed_ii"][
                            "initial_schedule_sha256"
                        ],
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
    body = {
        "analysis_custody_file_sha256": CUSTODY_SHA256,
        "analysis_plan_file_sha256": ANALYSIS_SHA256,
        "cell_count": 560,
        "cells": cells,
        "execution_policy_file_sha256": EXECUTION_POLICY_SHA256,
        "formal_cost_ceiling": {
            "certifier_fixed_tree_replay_ceiling": 179200,
            "combined_optimizer_and_certifier_ceiling": 358400,
            "initial_fixed_tree_reconstruction_unique_context_count": 280,
            "optimizer_fixed_tree_solve_ceiling": 179200,
            "per_shard_initial_fixed_tree_reconstruction_ceiling": 560,
            "total_per_shard_execution_ceiling": 358960,
        },
        "manifest_file_sha256": MANIFEST_FILE_SHA256,
        "manifest_sha256": MANIFEST_SHA256,
        "ordering": (
            "member_records-then-payload_records-then-"
            "initial_candidate_resolutions-then-optimizer_arms-v1"
        ),
        "schema": "waferqeq.experiment017-primary-sham-outcome-plan",
        "sentinel_ordinals": [0, 1, 78, 79, 146, 147, 204, 205],
        "sentinel_plan_file_sha256": SENTINEL_PLAN_FILE_SHA256,
        "version": 1,
    }
    observed = sha256_record(body)
    if observed != CURRENT_SHAM_ENABLED_PLAN_SHA256:
        raise ProtocolBuildError("current sham-enabled 560 plan changed")
    return cells, observed


def _restricted_plan(manifest: Mapping[str, Any]) -> dict[str, Any]:
    cells = []
    ordinal = 0
    for member_index, member in enumerate(manifest["member_records"]):
        a = member["parameters"]["a"]
        b = member["parameters"]["b"]
        c = member["parameters"]["c"]
        trees = _member_trees(member)
        for payload_index, payload in enumerate(member["payload_records"]):
            workload_sha256 = payload["workload_sha256"]
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                for state_index, (state, main_state) in enumerate(
                    zip(STATE_ORDER, MAIN_STATE_ORDER, strict=True)
                ):
                    sham_pair = _state_trees(trees, state, main=False)
                    main_pair = _state_trees(
                        trees,
                        main_state,
                        main=True,
                    )
                    sham_fixed_sha = _fixed_tree_sha256(
                        workload_sha256,
                        *sham_pair,
                    )
                    main_fixed_sha = _fixed_tree_sha256(
                        workload_sha256,
                        *main_pair,
                    )
                    if state == "II" and (
                        sham_fixed_sha
                        != resolution["initial_fixed_ii"]["fixed_tree_sha256"]
                    ):
                        raise ProtocolBuildError("independent II tree digest changed")
                    cell = {
                        "capacity_factor": resolution["capacity_factor"],
                        "capacity_id": resolution["capacity_id"],
                        "capacity_index": capacity_index,
                        "confirmatory_core_member": member["confirmatory_core_member"],
                        "geometry_record_sha256": member["geometry_record_sha256"],
                        "main_benchmark_fixed_tree_sha256": main_fixed_sha,
                        "main_benchmark_state": main_state,
                        "member_id": member["member_id"],
                        "member_index": member_index,
                        "ordinal": ordinal,
                        "parameters": dict(member["parameters"]),
                        "payload_index": payload_index,
                        "payload_words": payload["payload_words"],
                        "production_resolution_stratum": member[
                            "expected_resolution_class"
                        ],
                        "legacy_alias_exact_negative_control_expected": (
                            member["expected_resolution_class"] == "legacy-alias"
                        ),
                        "registry_ordinal": member["registry_ordinal"],
                        "sham_fixed_tree_sha256": sham_fixed_sha,
                        "sham_state": state,
                        "sham_state_factor": {
                            "role0_uses_S0": state_index in {1, 3},
                            "role1_uses_A1": state_index in {2, 3},
                        },
                        "state_index": state_index,
                        "structural_main_prediction": (
                            _scientific_prediction(
                                a=a,
                                b=b,
                                c=c,
                                payload_words=payload["payload_words"],
                                capacity_factor=resolution["capacity_factor"],
                                state_index=state_index,
                                main=True,
                            )
                        ),
                        "structural_sham_prediction": (
                            _scientific_prediction(
                                a=a,
                                b=b,
                                c=c,
                                payload_words=payload["payload_words"],
                                capacity_factor=resolution["capacity_factor"],
                                state_index=state_index,
                                main=False,
                            )
                        ),
                        "workload_sha256": workload_sha256,
                    }
                    cell["cell_sha256"] = sha256_record(cell)
                    cells.append(cell)
                    ordinal += 1
    body = {
        "cell_count": len(cells),
        "cells": cells,
        "ordering": ("sealed-manifest-member-then-payload-then-capacity-then-state-v1"),
        "schema": RESTRICTED_PLAN_SCHEMA,
        "state_order": list(STATE_ORDER),
        "version": PLAN_VERSION,
    }
    if len(cells) != 1120:
        raise ProtocolBuildError("restricted sham plan is not exactly 1120 cells")
    if [cell["ordinal"] for cell in cells] != list(range(1120)):
        raise ProtocolBuildError("restricted sham ordinals changed")
    result = dict(body)
    result["plan_sha256"] = sha256_record(body)
    return result


def _comparator_plan(
    manifest: Mapping[str, Any],
    current_cells: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    cells = []
    ordinal = 0
    for member_index, member in enumerate(manifest["member_records"]):
        for payload_index, payload in enumerate(member["payload_records"]):
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                for arm_index, arm in enumerate(payload["optimizer_arms"]):
                    matched = current_cells[ordinal]
                    legacy_sha256 = arm["candidate_neighborhood"][
                        "legacy_candidate_neighborhood_sha256"
                    ]
                    context = {
                        "arm_id": arm["arm_id"],
                        "candidate_policy": (
                            "complete-current-legacy-neighborhood-with-"
                            "zero-explicit-portfolio-entries"
                        ),
                        "capacity_factor": resolution["capacity_factor"],
                        "development_scope_sha256": resolution["initial_fixed_ii"][
                            "development_scope_sha256"
                        ],
                        "fixed_tree_solver_options": arm["options"][
                            "fixed_tree_exhaustive"
                        ],
                        "initial_abstract_profile_sha256": resolution[
                            "initial_fixed_ii"
                        ]["abstract_profile_sha256"],
                        "initial_fixed_tree_sha256": resolution["initial_fixed_ii"][
                            "fixed_tree_sha256"
                        ],
                        "initial_schedule_sha256": resolution["initial_fixed_ii"][
                            "initial_schedule_sha256"
                        ],
                        "legacy_candidate_neighborhood_sha256": legacy_sha256,
                        "max_candidate_solves": arm["options"]["max_candidate_solves"],
                        "max_descent_steps": arm["options"]["max_descent_steps"],
                        "max_values_per_move": arm["options"]["max_values_per_move"],
                        "member_id": member["member_id"],
                        "payload_words": payload["payload_words"],
                        "workload_sha256": payload["workload_sha256"],
                    }
                    cell = {
                        "arm_id": arm["arm_id"],
                        "arm_index": arm_index,
                        "capacity_factor": resolution["capacity_factor"],
                        "capacity_id": resolution["capacity_id"],
                        "capacity_index": capacity_index,
                        "confirmatory_core_member": member["confirmatory_core_member"],
                        "legacy_main_context": context,
                        "legacy_main_context_sha256": sha256_record(context),
                        "matched_sham_enabled_candidate_neighborhood_sha256": (
                            arm["candidate_neighborhood_sha256"]
                        ),
                        "matched_sham_enabled_ordinal": ordinal,
                        "matched_sham_enabled_plan_cell_sha256": matched[
                            "plan_cell_sha256"
                        ],
                        "matched_sham_enabled_selected_context_sha256": matched[
                            "selected_context_sha256"
                        ],
                        "member_id": member["member_id"],
                        "member_index": member_index,
                        "ordinal": ordinal,
                        "parameters": dict(member["parameters"]),
                        "payload_index": payload_index,
                        "payload_words": payload["payload_words"],
                        "prior_unretained_diagnostic_execution": (ordinal == 0),
                        "prior_retained_sham_enabled_sentinel_shard": (
                            ordinal in PRIOR_SENTINEL_ORDINALS
                        ),
                        "production_resolution_stratum": member[
                            "expected_resolution_class"
                        ],
                        "legacy_alias_exact_negative_control_expected": (
                            member["expected_resolution_class"] == "legacy-alias"
                        ),
                        "registry_ordinal": member["registry_ordinal"],
                    }
                    cell["cell_sha256"] = sha256_record(cell)
                    cells.append(cell)
                    ordinal += 1
    body = {
        "cell_count": len(cells),
        "cells": cells,
        "matched_sham_enabled_plan_sha256": (CURRENT_SHAM_ENABLED_PLAN_SHA256),
        "prior_exposure_flag_scope": (
            "flags describe only the matched current sham-enabled plan cell; "
            "no new legacy-only comparator outcome existed before this freeze"
        ),
        "ordering": (
            "exact-current-sham-enabled-ordinal-order-member-payload-capacity-arm-v1"
        ),
        "schema": COMPARATOR_PLAN_SCHEMA,
        "version": PLAN_VERSION,
    }
    if len(cells) != 560 or [item["ordinal"] for item in cells] != list(range(560)):
        raise ProtocolBuildError("legacy-main comparator is not exactly 560 cells")
    if Counter(item["prior_unretained_diagnostic_execution"] for item in cells) != {
        False: 559,
        True: 1,
    }:
        raise ProtocolBuildError("unretained diagnostic disclosure changed")
    if Counter(
        item["prior_retained_sham_enabled_sentinel_shard"] for item in cells
    ) != {False: 552, True: 8}:
        raise ProtocolBuildError("retained sentinel disclosure changed")
    result = dict(body)
    result["plan_sha256"] = sha256_record(body)
    return result


def _masked_plan(manifest: Mapping[str, Any]) -> dict[str, Any]:
    cells = []
    ordinal = 0
    for member_index, member in enumerate(manifest["member_records"]):
        trees = _member_trees(member)
        for payload_index, payload in enumerate(member["payload_records"]):
            workload_sha256 = payload["workload_sha256"]
            common_a1_sha256 = sha256_record(trees["A1"])
            for capacity_index, resolution in enumerate(
                payload["initial_candidate_resolutions"]
            ):
                for arm_index, arm in enumerate(payload["optimizer_arms"]):
                    for condition_index, condition in enumerate(MASKED_CONDITION_ORDER):
                        role0_name = "A0" if condition == "main-A0" else "S0"
                        role0_tree = trees[role0_name]
                        context = {
                            "arm_id": arm["arm_id"],
                            "candidate_order": [
                                "incumbent-II-repack",
                                f"role0-{role0_name}",
                                "role1-A1",
                                (
                                    f"role0-{role0_name}-plus-role1-A1"
                                    if arm["arm_id"] == "A2"
                                    else "joint-move-disabled"
                                ),
                            ],
                            "capacity_factor": resolution["capacity_factor"],
                            "development_scope_sha256": resolution["initial_fixed_ii"][
                                "development_scope_sha256"
                            ],
                            "fixed_tree_solver_options": arm["options"][
                                "fixed_tree_exhaustive"
                            ],
                            "initial_abstract_profile_sha256": resolution[
                                "initial_fixed_ii"
                            ]["abstract_profile_sha256"],
                            "initial_fixed_tree_sha256": resolution["initial_fixed_ii"][
                                "fixed_tree_sha256"
                            ],
                            "initial_schedule_sha256": resolution["initial_fixed_ii"][
                                "initial_schedule_sha256"
                            ],
                            "masked_condition": condition,
                            "max_candidate_solves": arm["options"][
                                "max_candidate_solves"
                            ],
                            "max_descent_steps": arm["options"]["max_descent_steps"],
                            "max_values_per_move": arm["options"][
                                "max_values_per_move"
                            ],
                            "member_id": member["member_id"],
                            "role0_candidate_tree": role0_tree,
                            "role0_candidate_tree_sha256": sha256_record(role0_tree),
                            "role1_common_A1_tree": trees["A1"],
                            "role1_common_A1_tree_sha256": common_a1_sha256,
                            "workload_sha256": workload_sha256,
                        }
                        cell = {
                            "arm_id": arm["arm_id"],
                            "arm_index": arm_index,
                            "capacity_factor": resolution["capacity_factor"],
                            "capacity_id": resolution["capacity_id"],
                            "capacity_index": capacity_index,
                            "condition_index": condition_index,
                            "confirmatory_core_member": member[
                                "confirmatory_core_member"
                            ],
                            "masked_condition": condition,
                            "masked_context": context,
                            "masked_context_sha256": sha256_record(context),
                            "member_id": member["member_id"],
                            "member_index": member_index,
                            "ordinal": ordinal,
                            "parameters": dict(member["parameters"]),
                            "payload_index": payload_index,
                            "payload_words": payload["payload_words"],
                            "production_resolution_stratum": member[
                                "expected_resolution_class"
                            ],
                            "registry_ordinal": member["registry_ordinal"],
                        }
                        cell["cell_sha256"] = sha256_record(cell)
                        cells.append(cell)
                        ordinal += 1
    body = {
        "cell_count": len(cells),
        "cells": cells,
        "condition_order": list(MASKED_CONDITION_ORDER),
        "ordering": (
            "sealed-manifest-member-then-payload-then-capacity-"
            "then-move-arm-then-masked-condition-v1"
        ),
        "schema": MASKED_PLAN_SCHEMA,
        "version": PLAN_VERSION,
    }
    if len(cells) != 1120 or [item["ordinal"] for item in cells] != list(range(1120)):
        raise ProtocolBuildError("masked intervention is not exactly 1120 cells")
    result = dict(body)
    result["plan_sha256"] = sha256_record(body)
    return result


def _strata(manifest: Mapping[str, Any]) -> dict[str, Any]:
    members = manifest["member_records"]
    parent_counts = Counter(
        (
            member["expected_resolution_class"],
            member["confirmatory_core_member"],
        )
        for member in members
    )
    c_counts = Counter(member["parameters"]["c"] for member in members)
    a1 = sum(member["parameters"]["a"] == 1 for member in members)
    a_ge_2 = len(members) - a1
    return {
        "a1_source_edge_unmatched": {
            "masked_cell_count": a1 * 16,
            "parent_count": a1,
            "restricted_cell_count": a1 * 16,
            "role": "prespecified nuisance stratum; source-local edge cannot be matched",
        },
        "a_ge_2_source_edge_matched": {
            "masked_cell_count": a_ge_2 * 16,
            "parent_count": a_ge_2,
            "restricted_cell_count": a_ge_2 * 16,
            "role": "prespecified source-local/transit-edge-matched stratum",
        },
        "c_strata": {
            str(c): {
                "masked_cell_count": count * 16,
                "parent_count": count,
                "restricted_cell_count": count * 16,
            }
            for c, count in sorted(c_counts.items())
        },
        "explicit_retained": {
            "comparator_cell_count": 400,
            "confirmatory_core_comparator_cell_count": 128,
            "confirmatory_core_masked_cell_count": 256,
            "confirmatory_core_parent_count": parent_counts[
                ("explicit-retained", True)
            ],
            "masked_cell_count": 800,
            "parent_count": 50,
            "restricted_cell_count": 800,
            "role": "primary production-availability stratum",
        },
        "legacy_alias": {
            "comparator_cell_count": 160,
            "confounded_with_a_equals_2": True,
            "confirmatory_core_comparator_cell_count": 64,
            "confirmatory_core_masked_cell_count": 128,
            "confirmatory_core_parent_count": parent_counts[("legacy-alias", True)],
            "masked_cell_count": 320,
            "parent_count": 20,
            "restricted_cell_count": 320,
            "role": "production identity/negative implementation-control stratum",
        },
        "exact_denominators": {
            "admitted_parent_count": 70,
            "confirmatory_core_parent_count": 24,
            "legacy_only_new_cell_count": 560,
            "masked_main_vs_sham_cell_count": 1120,
            "matched_existing_sham_enabled_cell_count": 560,
            "restricted_fixed_state_cell_count": 1120,
        },
        "pooling_policy": {
            "a_strata_may_be_pooled_for_primary_claim": False,
            "c_strata_must_be_reported": True,
            "core_and_all70_reported_separately": True,
            "explicit_and_alias_may_be_pooled_for_primary_claim": False,
            "payloads_or_capacities_are_statistical_replicates": False,
            "pooled_all70_is_robustness_only": True,
        },
    }


def build_protocol(
    layout: ProtocolBuildLayout | None = None,
) -> dict[str, Any]:
    root = _layout_root(layout)
    _manifest_raw, envelope = _load_json(
        _fixed_path(root, MANIFEST_RELATIVE_PATH),
        MANIFEST_FILE_SHA256,
    )
    _load_json(_fixed_path(root, ANALYSIS_RELATIVE_PATH), ANALYSIS_SHA256)
    _load_json(_fixed_path(root, CUSTODY_RELATIVE_PATH), CUSTODY_SHA256)
    _load_json(
        _fixed_path(root, EXECUTION_POLICY_RELATIVE_PATH),
        EXECUTION_POLICY_SHA256,
    )
    disclosure_raw, disclosure = _load_disclosure(
        _fixed_path(root, DISCLOSURE_RELATIVE_PATH)
    )
    if (
        type(envelope) is not dict
        or envelope.get("manifest_sha256") != MANIFEST_SHA256
        or sha256_record(envelope.get("manifest")) != MANIFEST_SHA256
    ):
        raise ProtocolBuildError("sealed manifest envelope changed")
    manifest = envelope["manifest"]
    if (
        len(manifest.get("member_records", [])) != 70
        or manifest.get("summary", {}).get("excluded_c1_parent_count") != 42
        or manifest.get("registered_source", {}).get("semantic_source_closure_sha256")
        != PRODUCER_SOURCE_CLOSURE_SHA256
    ):
        raise ProtocolBuildError("sealed manifest population changed")
    current_cells, current_plan_sha256 = _current_plan(manifest)
    restricted = _restricted_plan(manifest)
    comparator = _comparator_plan(manifest, current_cells)
    masked = _masked_plan(manifest)
    body = {
        "amendment": {
            "predecessor_protocol_file_sha256": (PREDECESSOR_PROTOCOL_FILE_SHA256),
            "predecessor_protocol_sha256": PREDECESSOR_PROTOCOL_SHA256,
            "predecessor_raw_bytes_required_for_v2_verification": False,
            "scope": "custody-privacy-only-no-scientific-design-change",
            "scientific_commitments_changed": False,
            "scientific_plan_hashes": {
                "current_sham_enabled": current_plan_sha256,
                "legacy_main_optimizer_comparator": comparator["plan_sha256"],
                "masked_main_vs_sham_optimizer_intervention": masked["plan_sha256"],
                "restricted_four_state_sham": restricted["plan_sha256"],
            },
        },
        "bindings": {
            "analysis_custody_file_sha256": CUSTODY_SHA256,
            "analysis_file_sha256": ANALYSIS_SHA256,
            "campaign_a_administrative_custody_disclosure_file_sha256": (
                DISCLOSURE_FILE_SHA256
            ),
            "campaign_a_administrative_custody_disclosure_record_sha256": (
                DISCLOSURE_RECORD_SHA256
            ),
            "current_sham_enabled_plan_sha256": current_plan_sha256,
            "execution_policy_file_sha256": EXECUTION_POLICY_SHA256,
            "geometry_receipt_file_sha256": GEOMETRY_RECEIPT_FILE_SHA256,
            "geometry_receipt_inner_sha256": GEOMETRY_RECEIPT_INNER_SHA256,
            "manifest_file_sha256": MANIFEST_FILE_SHA256,
            "manifest_sha256": MANIFEST_SHA256,
            "producer_semantic_source_closure_sha256": (PRODUCER_SOURCE_CLOSURE_SHA256),
        },
        "claim_gates": {
            "G0_protocol_custody": (
                "protocol v2 bytes and independent verification are privacy-"
                "refrozen from unchanged scientific plans after disclosed "
                "Campaign-A sentinel exposure and before any restricted, "
                "masked, or new legacy-only follow-up outcome; each future "
                "campaign separately freezes its source closure, environment, "
                "and preflight"
            ),
            "G1_fixed_state_integrity": (
                "all 1120 sham cells reconstruct the exact bound trees and "
                "all route-level predictions verify independently"
            ),
            "G2_fixed_state_solver": (
                "all 1120 fixed-tree schedules are optimal, independently "
                "certified, uncapped, and retained"
            ),
            "G3_structural_interaction": (
                "every complete parent-payload quartet has sham interaction "
                "0 at p and -2a at 2p; the registered main benchmark is 0 at "
                "p and -(2a+c) at 2p; main-minus-sham is -c"
            ),
            "G4_nuisance_scope": (
                "a=1 and a>=2, turn-count, boundary-edge, c, payload, "
                "capacity, core, explicit, and alias strata are reported "
                "without claiming every nuisance is matched"
            ),
            "G5_matched_optimizer_comparator": (
                "all new 560 legacy-only and matched 560 sham-enabled cells "
                "use one exact current-code/environment closure, identical "
                "initial contexts, caps, solver options, certification, and "
                "lowering, with every failure and cap retained"
            ),
            "G6_candidate_augmentation_claim": (
                "allowed only for complete uncensored exact pairs and called "
                "the effect of adding the sham candidate to the full legacy "
                "neighborhood"
            ),
            "G7_alias_falsification": (
                "all 160 legacy-alias matched cells preserve the scientific "
                "tuple, final schedule/tree bytes, stop and cap status, "
                "candidate-solve count, and ordered trial dispositions"
            ),
            "G8_masked_route_identity": (
                "all 1120 masked cells bind exact A0 or S0 as the only "
                "condition difference, with exact common I0, I1, A1, code, "
                "initial state, options, caps, certification, and lowering"
            ),
            "G9_production_main_vs_sham_optimizer_claim": (
                "required: all masked pairs are complete, certified, and "
                "uncensored; the observed main-versus-sham relation matches "
                "the prespecified endpoint and null policies"
            ),
            "G10_fabric_or_hardware_claim": (
                "forbidden until separately frozen paired Fabric Simulator "
                "or physical WSE-3 execution with runtime correctness gates"
            ),
            "gate_failure_action": (
                "retain and report the full denominator; narrow or withhold "
                "the affected claim without replacement, imputation, or "
                "post-outcome cap changes"
            ),
        },
        "custody_disclosure": {
            "known_prior_sham_enabled_cell_execution_count": 9,
            "known_prior_sham_enabled_unique_ordinal_count": 8,
            "known_prior_sham_enabled_unique_ordinals": list(PRIOR_SENTINEL_ORDINALS),
            "legacy_only_comparator_outcome_count_before_freeze": 0,
            "legacy_only_comparator_outcomes_observed_before_freeze": False,
            "masked_main_vs_sham_outcome_count_before_freeze": 0,
            "masked_main_vs_sham_outcomes_observed_before_freeze": False,
            "prior_retained_campaign_a": {
                "custody_source": "sanitized-derived-disclosure-v1",
                "disclosure_file_byte_count": len(disclosure_raw),
                "disclosure_file_sha256": DISCLOSURE_FILE_SHA256,
                "disclosure_path": DISCLOSURE_RELATIVE_PATH.as_posix(),
                "disclosure_record_sha256": DISCLOSURE_RECORD_SHA256,
                "disclosure_schema": DISCLOSURE_SCHEMA,
                "disclosure_status": DISCLOSURE_STATUS,
                "disclosure_version": 1,
                "raw_lifecycle_receipts_read_by_v2_builder": False,
                "raw_outcome_shards_read_by_v2_builder": False,
                "redaction_pointer_count": len(
                    disclosure["redaction_manifest"]["pointers"]
                ),
            },
            "prior_unretained_diagnostic": {
                "execution_count": 1,
                "ordinal": 0,
                "shard_written": False,
            },
            "reason": (
                "the privacy-refrozen v2 protocol binds a sanitized derived "
                "disclosure of eight retained sentinel shards and one older "
                "unretained ordinal-0 diagnostic; it does not publish or "
                "publicly reverify the private lifecycle receipts"
            ),
            "restricted_sham_fixed_state_outcome_count_before_freeze": 0,
            "restricted_sham_fixed_state_outcomes_observed_before_freeze": (False),
            "scientific_outcome_values_inspected_before_protocol_freeze": (False),
            "scientific_outcome_values_inspected_before_protocol_freeze_provenance": {
                "evidence_class": (
                    "inherited-operator-declaration-from-v1-protocol-not-"
                    "proven-by-disclosure-or-lifecycle-receipts"
                ),
                "predecessor_protocol_file_sha256": (PREDECESSOR_PROTOCOL_FILE_SHA256),
                "predecessor_protocol_sha256": PREDECESSOR_PROTOCOL_SHA256,
            },
            "strict_external_preregistration_claim_allowed": False,
        },
        "designs": {
            "legacy_main_optimizer_comparator": comparator,
            "masked_main_vs_sham_optimizer_intervention": masked,
            "restricted_four_state_sham": restricted,
        },
        "execution_roadmap": [
            {
                "phase": 0,
                "required_action": (
                    "independently verify and externally timestamp or commit "
                    "these exact outcome-free protocol bytes"
                ),
            },
            {
                "phase": 1,
                "required_action": (
                    "implement a fixed-tree-only runner for the exact 1120 "
                    "cells; candidate generation and joint search are disabled"
                ),
            },
            {
                "phase": 2,
                "required_action": (
                    "implement legacy-only, sham-enabled, and exact masked "
                    "A0-versus-S0 modes in one combined runner before any "
                    "new outcome-bearing campaign"
                ),
            },
            {
                "phase": 3,
                "required_action": (
                    "seal common source/environment closures, dry plans, "
                    "campaign lifecycle drivers, aggregators, and replay checks"
                ),
            },
            {
                "phase": 4,
                "required_action": (
                    "execute bounded immutable shards without sentinel-based "
                    "selection, filtering, cap changes, or replacement"
                ),
            },
            {
                "phase": 5,
                "required_action": (
                    "aggregate all denominators; evaluate fixed-state "
                    "interaction first, masked main-versus-sham behavior "
                    "second, and candidate augmentation third"
                ),
            },
            {
                "phase": 6,
                "required_action": (
                    "only after local gates, lower and compile paired main/sham "
                    "kernels and run separately frozen Fabric measurements"
                ),
            },
        ],
        "failure_and_cap_policy": {
            "candidate_solve_cap": 320,
            "candidate_solve_cap_applies_to_masked_and_comparator_plans": True,
            "candidate_solve_cap_applies_to_restricted_fixed_state_plan": False,
            "candidate_solve_cap_is_local_optimum": False,
            "candidate_solve_cap_is_right_censoring": True,
            "candidate_solve_cap_post_outcome_increase_allowed": False,
            "descent_step_cap": 8,
            "exception_or_failure_exclusion_allowed": False,
            "fixed_state_solver_limits": {
                "max_epoch_action_combinations": 2000000,
                "max_events": 16,
                "max_layer_states": 250000,
                "max_slot_subsets_per_state": 1000000,
            },
            "fixed_state_solver_nonoptimal_or_limit_status": (
                "retained-censored-or-inconclusive; not a structural "
                "counterexample and not eligible for a universal solver claim"
            ),
            "infrastructure_retry_policy": (
                "new immutable attempt and new campaign when required; never "
                "replace or delete an earlier receipt or shard"
            ),
            "matrix_complete_implies_all_stages_passed": False,
            "one_terminal_shard_per_planned_cell_required": True,
            "partial_quartet_or_pair_inference_allowed": False,
            "success_filtering_allowed": False,
        },
        "identification": {
            "legacy_main_optimizer_comparator": {
                "identified_intervention": (
                    "append the exact preregistered S0 candidate to role 0 of "
                    "the complete current legacy neighborhood"
                ),
                "matched_unit": (
                    "member, payload, capacity, move arm, initial II schedule, "
                    "profile, scope, solver options, caps, code, and environment"
                ),
                "not_identified": [
                    "pure main-route versus sham-route replacement",
                    "the restricted four-state interaction",
                    "the -c main-minus-sham structural contrast",
                ],
                "reason": (
                    "both conditions contain all legacy main candidates; only "
                    "the sham-enabled condition adds S0"
                ),
            },
            "masked_main_vs_sham_optimizer_intervention": {
                "condition_difference": (
                    "the sole route-level intervention is exact role0 A0 "
                    "versus exact role0 S0 in an otherwise identical masked "
                    "four-state candidate neighborhood"
                ),
                "conditions": ["main-A0", "sham-S0"],
                "matched_unit": (
                    "member, payload, capacity, move arm, initial II state, "
                    "common I0/I1/A1 trees, code, environment, solver options, "
                    "candidate and descent caps, certification, and lowering"
                ),
                "primary_endpoint": (
                    "paired lexicographic relation of the five-field "
                    "scientific tuple, sham condition versus main condition"
                ),
                "primary_scope": (
                    "production optimizer behavior in the exact masked "
                    "candidate neighborhood, not the full legacy neighborhood"
                ),
                "required_for_any_production_optimizer_main_vs_sham_claim": (True),
            },
            "restricted_four_state_sham": {
                "factor_role0": "I0 versus exact S0",
                "factor_role1": "I1 versus exact A1",
                "matched_unit": "member, payload, and capacity",
                "primary_endpoint": "launched_batches",
                "primary_estimand": ("B(S0A1)+B(II)-B(S0I1)-B(I0A1)"),
                "route_assignment_is_deterministic_not_randomized": True,
                "scope": (
                    "finite registered c>=2 fixed-route family under the "
                    "abstract batching/scheduling model"
                ),
            },
        },
        "nonclaims": {
            "canonical_state_bytes_are_scientific_gain": False,
            "chemistry_relevance_verified": False,
            "compiler_or_csl_execution_verified": False,
            "current_560_is_a_causal_main_vs_sham_comparison": False,
            "current_560_is_pure_sham_only": False,
            "device_legality_verified": False,
            "fabric_simulator_execution_verified": False,
            "fixed_parent_cells_are_independent_statistical_replicates": False,
            "global_optimizer_optimality_claimed": False,
            "physical_wse3_execution_verified": False,
            "production_optimizer_main_vs_sham_verified_before_execution": False,
            "protocol_self_hash_establishes_authenticity": False,
        },
        "objective_and_endpoints": {
            "canonical_state_bytes_role": ("identity and deterministic tie-break only"),
            "comparator_primary_endpoint": (
                "paired lexicographic relation of the five scientific fields"
            ),
            "masked_intervention_primary_endpoint": (
                "paired lexicographic scientific-tuple relation, sham-S0 "
                "versus main-A0, within member/payload/capacity/move-arm"
            ),
            "masked_intervention_secondary_endpoints": [
                "A2-minus-A1 batch delta within each condition",
                "capacity-modulated A2-minus-A1 interaction",
                "main-minus-sham masked escape contrast",
            ],
            "fixed_state_primary_endpoint": "launched_batches",
            "fixed_state_secondary_endpoint": (
                "the complete five-field scientific tuple"
            ),
            "lexicographic_batch_attribution_gate": (
                "when an earlier field differs, report batch differences but "
                "do not attribute the lexicographic preference to batches"
            ),
            "scientific_field_order": list(SCIENTIFIC_FIELDS),
            "selection_tuple_and_scientific_tuple_reported_separately": True,
        },
        "predictions_and_estimands": {
            "at_capacity_2p": {
                "main_interaction": "-(2a+c)",
                "main_minus_sham_interaction": "-c",
                "sham_coordinated_gain_over_II": "0",
                "sham_interaction": "-2a",
                "sham_unilateral_penalties": ["a", "a"],
            },
            "at_capacity_p": {
                "main_interaction": "0",
                "main_minus_sham_interaction": "0",
                "sham_interaction": "0",
            },
            "legacy_alias_negative_control": {
                "cell_count": 160,
                "expected_equal_fields": [
                    "five-field scientific tuple",
                    "final schedule and fixed-tree bytes",
                    "stop reason and candidate-cap status",
                    "candidate-solve count",
                    "ordered trial tree/objective/disposition sequence",
                ],
                "raw_envelope_or_certificate_bytes_required_equal": False,
                "reason": (
                    "for a=2 the requested S0 resolves by exact-tree "
                    "deduplication to an existing legacy candidate"
                ),
            },
            "capacity_modulated_interaction": {
                "definition": "interaction(2p)-interaction(p)",
                "main": "-(2a+c)",
                "main_minus_sham": "-c",
                "sham": "-2a",
            },
            "interaction_sign_convention": (
                "joint+incumbent-role-pair minus the two unilateral states"
            ),
            "legacy_optimizer_comparator_directional_prediction": None,
            "legacy_optimizer_comparator_policy": (
                "report exact paired relations and differences without "
                "substituting them for fixed-state predictions"
            ),
            "masked_optimizer_predictions": {
                "capacity_p": {
                    "A1_main_vs_sham_scientific_relation": "equal",
                    "A2_main_vs_sham_scientific_relation": "equal",
                    "main_A2_minus_A1_batch_delta": "0",
                    "sham_A2_minus_A1_batch_delta": "0",
                },
                "capacity_2p": {
                    "A1_main_vs_sham_scientific_relation": "equal-at-II",
                    "A2_main_minus_sham_batch_difference": "-c",
                    "main_A2_minus_A1_batch_delta": "-c",
                    "sham_A2_minus_A1_batch_delta": "0",
                },
                "capacity_modulated_main_minus_sham_escape_contrast": "-c",
                "canonical_endpoint_bytes_prediction": None,
                "prediction_scope": (
                    "exact masked production neighborhood only; all claimed "
                    "cells must be uncapped, certified, and scientifically "
                    "matched on earlier lexicographic fields"
                ),
            },
            "main_prediction_status": (
                "registered restricted-main theorem benchmark, not an outcome "
                "of the new 560 legacy-only optimizer comparator"
            ),
        },
        "reporting": {
            "all_failures_caps_stops_endpoints_and_stage_statuses_reported": True,
            "all70_and_core24_reported_separately": True,
            "canonical_byte_ties_reported_separately": True,
            "counterexamples_listed_individually": True,
            "descriptive_percentages_are_not_pvalues": True,
            "explicit_and_alias_strata_reported_separately": True,
            "familywise_universal_claim_requires_every_named_cell": True,
            "no_post_outcome_threshold_selection": True,
            "payload_and_capacity_strata_reported_separately": True,
            "prior_campaign_a_administrative_timing_excluded": True,
            "prior_campaign_a_not_described_as_uncontended": True,
            "prior_retained_campaign_a_shards_reported_separately": True,
            "prior_unretained_ordinal0_diagnostic_reported_separately": True,
            "restricted_masked_and_augmentation_estimands_may_be_pooled": False,
            "three_design_report_order": [
                "S-restricted-fixed-state-mechanism",
                "M-masked-main-vs-sham-production-causality",
                "L-legacy-only-candidate-augmentation-control",
            ],
        },
        "schema": PROTOCOL_SCHEMA,
        "status": (
            "privacy-refrozen-outcome-free-three-part-followup-design-v2-"
            "with-unchanged-scientific-plans-and-sanitized-campaign-a-"
            "administrative-custody-before-any-new-followup-outcomes"
        ),
        "strata": _strata(manifest),
        "version": PROTOCOL_VERSION,
    }
    return {
        "protocol": body,
        "protocol_sha256": sha256_record(body),
        "protocol_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-protocol-field-v1"
        ),
    }


def build_protocol_candidate_bytes(
    layout: ProtocolBuildLayout | None = None,
) -> bytes:
    return canonical_json_bytes(build_protocol(layout)) + b"\n"


def retain_protocol_candidate(
    layout: ProtocolBuildLayout | None = None,
) -> bytes:
    root = _layout_root(layout)
    path = _fixed_path(root, OUTPUT_RELATIVE_PATH)
    data = build_protocol_candidate_bytes(layout)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() or path.is_symlink():
        raise ProtocolBuildError("protocol output already exists")
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=path.parent,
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
    return data


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--retain",
        action="store_true",
        help="exclusively retain the fixed production v2 protocol",
    )
    arguments = parser.parse_args(argv)
    try:
        output = (
            retain_protocol_candidate()
            if arguments.retain
            else build_protocol_candidate_bytes()
        )
    except (OSError, ProtocolBuildError) as error:
        raise SystemExit(f"causal follow-up protocol v2 build failed: {error}")
    sys.stdout.buffer.write(output)
    sys.stdout.buffer.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
