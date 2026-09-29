#!/usr/bin/env python3
"""Validate and immutably aggregate all Experiment 017 outcome shards.

This tool performs no optimization.  It freshly verifies the sealed,
outcome-free manifest, derives the runner's exact 560-cell plan and current
execution-source closure, validates every terminal shard through the runner's
cross-binding validator, and publishes a deterministic checksum index.

The aggregate is local synthetic-development bookkeeping.  It is evidence
ineligible and makes no chemistry, CSL, Fabric Simulator, runtime, device
legality, physical WSE-3, behavior, or performance claim.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping, Sequence
import json
import os
from pathlib import Path
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in os.sys.path:
    os.sys.path.insert(0, str(ROOT))

from tools import run_experiment017_primary_sham_outcomes as runner  # noqa: E402


AGGREGATOR_PATH = Path(__file__).resolve()
AGGREGATE_SCHEMA = "waferqeq.experiment017-primary-sham-outcome-aggregate"
AGGREGATE_VERSION = 1
CUSTODY_LEDGER_RELATIVE_PATH = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_outcome_analysis_custody_v1.json"
)
CUSTODY_LEDGER_PATH = ROOT / CUSTODY_LEDGER_RELATIVE_PATH
CUSTODY_LEDGER_FILE_SHA256 = (
    "056775d176d84c6f6dc12cb12a54add1c284ac38b33eb58a63abfa63ca221fb2"
)
EXECUTION_POLICY_RELATIVE_PATH = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_outcome_execution_policy_v1.json"
)
EXECUTION_POLICY_PATH = ROOT / EXECUTION_POLICY_RELATIVE_PATH
EXECUTION_POLICY_FILE_SHA256 = (
    "2b07a8dbb92dcb6a1ccd0e488a006dd16ac1866986bf4610daa1b4f822ddaba3"
)
EXPECTED_FILENAMES = tuple(
    f"outcome-{ordinal:04d}.json"
    for ordinal in range(runner.PLAN_CELL_COUNT)
)
OPTIMIZER_STOP_REASONS = {
    "candidate-portfolio-local-optimum",
    "candidate-solve-cap",
    "descent-step-cap",
}
AGGREGATE_CLAIM_BOUNDARY = {
    "candidate_solve_cap_counts_as_local_optimum": False,
    "chemistry_relevance_verified": False,
    "compiler_execution_verified": False,
    "cryptographic_authenticity_verified": False,
    "csl_generated_or_compiled": False,
    "descent_step_cap_counts_as_local_optimum": False,
    "device_legality_verified": False,
    "evidence_eligible": False,
    "fabric_simulator_execution_verified": False,
    "matrix_complete_is_only_an_exact_terminal_shard_custody_claim": True,
    "outcome_analysis_preregistered": False,
    "physical_wse3_execution_verified": False,
    "runtime_execution_verified": False,
    "strict_preregistered_outcome_claim_allowed": False,
    "wse3_behavior_or_performance_claimed": False,
}


def _counter_record(counter: Counter[str]) -> dict[str, int]:
    return {key: counter[key] for key in sorted(counter)}


def _boolean_label(value: bool) -> str:
    return "true" if value else "false"


def _validate_custody_ledger() -> dict[str, Any]:
    if (
        runner.ANALYSIS_CUSTODY_PATH.resolve(strict=True)
        != CUSTODY_LEDGER_PATH.resolve(strict=True)
        or runner.ANALYSIS_CUSTODY_FILE_SHA256
        != CUSTODY_LEDGER_FILE_SHA256
    ):
        raise runner.PrimaryShamOutcomeError(
            "runner and aggregate custody bindings differ"
        )
    raw = runner._read_regular(CUSTODY_LEDGER_PATH, byte_limit=64 * 1024)
    if runner.sha256_bytes(raw) != CUSTODY_LEDGER_FILE_SHA256:
        raise runner.PrimaryShamOutcomeError(
            "frozen analysis custody ledger digest changed"
        )
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=runner._strict_object,
            parse_int=runner._bounded_integer,
            parse_float=runner._reject_float,
            parse_constant=runner._reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise runner.PrimaryShamOutcomeError(
            "frozen analysis custody ledger is invalid JSON"
        ) from error
    runner._assert_json_budget(value)
    if type(value) is not dict:
        raise runner.PrimaryShamOutcomeError(
            "frozen analysis custody ledger must be an object"
        )
    current = value.get("analysis_artifacts", {}).get(
        "current_corrected_addendum",
        {},
    )
    conclusion = value.get("ordering_conclusion")
    boundary = value.get("claim_boundary")
    if (
        value.get("schema")
        != "waferqeq.experiment017-primary-sham-outcome-analysis-custody"
        or value.get("version") != 1
        or value.get("status")
        != "frozen-before-any-further-optimizer-execution"
        or type(current) is not dict
        or current.get("path")
        != (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_outcome_analysis_v1.json"
        )
        or current.get("sha256") != runner.ANALYSIS_PLAN_FILE_SHA256
        or type(conclusion) is not dict
        or conclusion.get(
            "formal_external_preregistration_claim_allowed"
        )
        is not False
        or type(boundary) is not dict
        or boundary.get("evidence_eligible") is not False
        or boundary.get("strict_preregistered_outcome_claim_allowed")
        is not False
    ):
        raise runner.PrimaryShamOutcomeError(
            "frozen analysis custody ledger policy changed"
        )
    return value


def _validate_execution_policy() -> dict[str, Any]:
    if (
        runner.EXECUTION_POLICY_PATH.resolve(strict=True)
        != EXECUTION_POLICY_PATH.resolve(strict=True)
        or runner.EXECUTION_POLICY_FILE_SHA256
        != EXECUTION_POLICY_FILE_SHA256
    ):
        raise runner.PrimaryShamOutcomeError(
            "runner and aggregate execution-policy bindings differ"
        )
    raw = runner._read_regular(EXECUTION_POLICY_PATH, byte_limit=64 * 1024)
    if runner.sha256_bytes(raw) != EXECUTION_POLICY_FILE_SHA256:
        raise runner.PrimaryShamOutcomeError(
            "frozen fail-closed execution policy digest changed"
        )
    try:
        value = json.loads(
            raw.decode("ascii"),
            object_pairs_hook=runner._strict_object,
            parse_int=runner._bounded_integer,
            parse_float=runner._reject_float,
            parse_constant=runner._reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise runner.PrimaryShamOutcomeError(
            "frozen fail-closed execution policy is invalid JSON"
        ) from error
    runner._assert_json_budget(value)
    if type(value) is not dict:
        raise runner.PrimaryShamOutcomeError(
            "frozen fail-closed execution policy must be an object"
        )
    bindings = value.get("bindings")
    resume = value.get("resume_policy")
    scientific = value.get("scientific_policy_unchanged")
    boundary = value.get("claim_boundary")
    if (
        value.get("schema")
        != "waferqeq.experiment017-primary-sham-outcome-execution-policy"
        or value.get("version") != 1
        or value.get("status")
        != (
            "frozen-after-one-disclosed-post-policy-diagnostic-before-"
            "sentinel-and-matrix-execution"
        )
        or type(bindings) is not dict
        or bindings.get("manifest_sha256") != runner.MANIFEST_SHA256
        or bindings.get("analysis_addendum_sha256")
        != runner.ANALYSIS_PLAN_FILE_SHA256
        or bindings.get("analysis_custody_sha256")
        != CUSTODY_LEDGER_FILE_SHA256
        or bindings.get("sentinel_plan_sha256")
        != runner.SENTINEL_PLAN_FILE_SHA256
        or type(resume) is not dict
        or resume.get("preexisting_shard_skips_execution") is not False
        or resume.get("exact_cell_is_always_reexecuted") is not True
        or resume.get("fresh_and_preexisting_canonical_bytes_must_match")
        is not True
        or resume.get("self_hash_establishes_integrity_not_authenticity")
        is not True
        or resume.get("committed_shard_may_be_replaced") is not False
        or type(scientific) is not dict
        or scientific.get("planned_cell_count") != runner.PLAN_CELL_COUNT
        or scientific.get(
            "matrix_members_payloads_capacities_or_arms_changed"
        )
        is not False
        or scientific.get("objective_contract_changed") is not False
        or scientific.get("candidate_solve_cap_changed") is not False
        or scientific.get("success_filtering_allowed") is not False
        or scientific.get("failed_or_capped_cell_exclusion_allowed")
        is not False
        or type(boundary) is not dict
        or boundary.get("evidence_eligible") is not False
        or boundary.get("formal_external_preregistration_claim_allowed")
        is not False
    ):
        raise runner.PrimaryShamOutcomeError(
            "frozen fail-closed execution policy changed"
        )
    return value


def _require_directory(path: Path, *, context: str) -> Path:
    if path.is_symlink() or not path.is_dir():
        raise runner.PrimaryShamOutcomeError(
            f"{context} is not a regular directory"
        )
    return path.resolve(strict=True)


def _exact_shard_paths(shard_dir: Path) -> tuple[Path, ...]:
    resolved = _require_directory(shard_dir, context="shard directory")
    entries = tuple(resolved.iterdir())
    observed = {entry.name for entry in entries}
    expected = set(EXPECTED_FILENAMES)
    duplicate_names = len(observed) != len(entries)
    if duplicate_names or observed != expected:
        raise runner.PrimaryShamOutcomeError(
            "shard directory entries differ from the exact 560-file set: "
            f"missing={sorted(expected - observed)}, "
            f"extra={sorted(observed - expected)}"
        )
    by_name = {entry.name: entry for entry in entries}
    ordered = tuple(by_name[name] for name in EXPECTED_FILENAMES)
    if any(path.is_symlink() or not path.is_file() for path in ordered):
        raise runner.PrimaryShamOutcomeError(
            "shard set contains a symlink or non-file"
        )
    return ordered


def _manifest_member_metadata(
    envelope: Mapping[str, Any],
) -> dict[str, dict[str, Any]]:
    manifest = envelope.get("manifest")
    if type(manifest) is not dict:
        raise runner.PrimaryShamOutcomeError(
            "verified manifest envelope has no exact manifest object"
        )
    members = manifest.get("member_records")
    if type(members) is not list:
        raise runner.PrimaryShamOutcomeError(
            "verified manifest member records changed"
        )
    result: dict[str, dict[str, Any]] = {}
    for member in members:
        if type(member) is not dict:
            raise runner.PrimaryShamOutcomeError(
                "verified manifest member record changed"
            )
        member_id = member.get("member_id")
        resolution_class = member.get("expected_resolution_class")
        core = member.get("confirmatory_core_member")
        if (
            type(member_id) is not str
            or member_id in result
            or resolution_class
            not in {"explicit-retained", "legacy-alias"}
            or type(core) is not bool
        ):
            raise runner.PrimaryShamOutcomeError(
                "verified manifest stratum metadata changed"
            )
        result[member_id] = {
            "confirmatory_core_member": core,
            "resolution_stratum": resolution_class,
        }
    if (
        Counter(
            value["resolution_stratum"]
            for value in result.values()
        )
        != {"explicit-retained": 50, "legacy-alias": 20}
        or Counter(
            (
                value["resolution_stratum"],
                value["confirmatory_core_member"],
            )
            for value in result.values()
        )
        != {
            ("explicit-retained", False): 34,
            ("explicit-retained", True): 16,
            ("legacy-alias", False): 12,
            ("legacy-alias", True): 8,
        }
    ):
        raise runner.PrimaryShamOutcomeError(
            "verified manifest stratum cardinalities changed"
        )
    return result


def _read_and_validate_shards(
    shard_dir: Path,
    *,
    plan: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    paths = _exact_shard_paths(shard_dir)
    cells = plan.get("cells")
    plan_sha256 = plan.get("plan_sha256")
    if (
        type(cells) is not list
        or len(cells) != runner.PLAN_CELL_COUNT
        or type(plan_sha256) is not str
    ):
        raise runner.PrimaryShamOutcomeError(
            "derived execution plan shape changed"
        )
    envelopes: list[dict[str, Any]] = []
    file_digests: dict[str, str] = {}
    for ordinal, path in enumerate(paths):
        raw = runner._read_regular(path)
        envelope = runner._validate_resume(
            raw,
            cell=cells[ordinal],
            plan_sha256=plan_sha256,
            execution_closure=execution_closure,
        )
        envelopes.append(envelope)
        file_digests[path.name] = runner.sha256_bytes(raw)

    if _exact_shard_paths(shard_dir) != paths:
        raise runner.PrimaryShamOutcomeError(
            "shard directory identity changed during aggregation"
        )
    for path in paths:
        if runner.sha256_bytes(runner._read_regular(path)) != (
            file_digests[path.name]
        ):
            raise runner.PrimaryShamOutcomeError(
                f"shard changed after validation: {path.name}"
            )
    return envelopes, file_digests


def _build_counts(
    index: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    terminal_status = Counter[str]()
    all_stages_passed = Counter[str]()
    terminal_stage = Counter[str]()
    failure_phase = Counter[str]()
    failure_exception_type = Counter[str]()
    optimizer_stop_reason = Counter[str]()
    candidate_solve_cap = Counter[str]()
    descent_step_cap = Counter[str]()
    configured_search_censoring = Counter[str]()
    resolution_stratum = Counter[str]()
    confirmatory_core = Counter[str]()
    payload_words = Counter[str]()
    capacity_id = Counter[str]()
    arm_id = Counter[str]()
    reporting_slice = Counter[str]()
    stage_status = {
        stage: Counter[str]() for stage in runner.STAGE_ORDER
    }
    total_failure_records = 0

    for item in index:
        terminal_status[str(item["terminal_status"])] += 1
        all_stages_passed[
            _boolean_label(bool(item["all_stages_passed"]))
        ] += 1
        terminal_stage[str(item["terminal_stage"])] += 1
        optimizer_stop_reason[
            str(item["optimizer_stop_reason"])
        ] += 1
        candidate_solve_cap[
            str(item["candidate_solve_cap"])
        ] += 1
        descent_step_cap[str(item["descent_step_cap"])] += 1
        configured_search_censoring[
            str(item["configured_search_censoring"])
        ] += 1
        resolution_stratum[str(item["resolution_stratum"])] += 1
        core_label = _boolean_label(
            bool(item["confirmatory_core_member"])
        )
        confirmatory_core[core_label] += 1
        payload_words[str(item["payload_words"])] += 1
        capacity_id[str(item["capacity_id"])] += 1
        arm_id[str(item["arm_id"])] += 1
        reporting_slice[
            f"{item['resolution_stratum']}|core={core_label}"
        ] += 1
        statuses = item["stage_statuses"]
        for stage in runner.STAGE_ORDER:
            stage_status[stage][str(statuses[stage])] += 1
        failures = item["failures"]
        total_failure_records += len(failures)
        for failure in failures:
            failure_phase[str(failure["phase"])] += 1
            failure_exception_type[
                str(failure["exception_type"])
            ] += 1

    result = {
        "all_stages_passed": _counter_record(all_stages_passed),
        "arm_id": _counter_record(arm_id),
        "candidate_solve_cap": _counter_record(candidate_solve_cap),
        "capacity_id": _counter_record(capacity_id),
        "configured_search_censoring": _counter_record(
            configured_search_censoring
        ),
        "confirmatory_core_member": _counter_record(confirmatory_core),
        "descent_step_cap": _counter_record(descent_step_cap),
        "failure_exception_type": _counter_record(
            failure_exception_type
        ),
        "failure_phase": _counter_record(failure_phase),
        "optimizer_stop_reason": _counter_record(
            optimizer_stop_reason
        ),
        "payload_words": _counter_record(payload_words),
        "prespecified_reporting_slice": _counter_record(
            reporting_slice
        ),
        "resolution_stratum": _counter_record(resolution_stratum),
        "stage_status": {
            stage: _counter_record(stage_status[stage])
            for stage in runner.STAGE_ORDER
        },
        "terminal_stage": _counter_record(terminal_stage),
        "terminal_status": _counter_record(terminal_status),
        "total_failure_records": total_failure_records,
    }
    denominator_records = (
        all_stages_passed,
        terminal_stage,
        optimizer_stop_reason,
        candidate_solve_cap,
        descent_step_cap,
        configured_search_censoring,
        resolution_stratum,
        confirmatory_core,
        payload_words,
        capacity_id,
        arm_id,
        reporting_slice,
        terminal_status,
        *stage_status.values(),
    )
    if any(
        sum(counter.values()) != runner.PLAN_CELL_COUNT
        for counter in denominator_records
    ):
        raise runner.PrimaryShamOutcomeError(
            "aggregate count denominator changed"
        )
    return result


def _ordered_index(
    envelopes: Sequence[Mapping[str, Any]],
    file_digests: Mapping[str, str],
    *,
    member_metadata: Mapping[str, Mapping[str, Any]],
) -> list[dict[str, Any]]:
    index: list[dict[str, Any]] = []
    for ordinal, envelope in enumerate(envelopes):
        record = envelope["record"]
        cell = record["plan_cell"]
        outcome = record["outcome"]
        member_id = cell["member_id"]
        metadata = member_metadata.get(member_id)
        if metadata is None:
            raise runner.PrimaryShamOutcomeError(
                "plan cell has no verified manifest stratum"
            )
        if (
            metadata["confirmatory_core_member"]
            is not cell["confirmatory_core_member"]
        ):
            raise runner.PrimaryShamOutcomeError(
                "plan core flag differs from verified manifest"
            )
        failed_stages = [
            stage
            for stage in runner.STAGE_ORDER
            if outcome["stage_statuses"][stage] == "failed"
        ]
        terminal_stage = (
            "all-stages-passed"
            if outcome["all_stages_passed"]
            else failed_stages[0]
        )
        optimizer = outcome["optimizer"]
        if optimizer is None:
            stop_reason = "not-reached"
            cap_status = "not-reached"
            descent_cap_status = "not-reached"
            censoring = "not-reached"
        else:
            stop_reason = optimizer["stop_reason"]
            if stop_reason not in OPTIMIZER_STOP_REASONS:
                raise runner.PrimaryShamOutcomeError(
                    "optimizer stop reason is outside the registered "
                    "vocabulary"
                )
            cap_status = (
                "hit" if optimizer["budget_censored"] else "not-hit"
            )
            descent_cap_status = (
                "hit"
                if stop_reason == "descent-step-cap"
                else "not-hit"
            )
            censoring = (
                stop_reason
                if stop_reason
                in {"candidate-solve-cap", "descent-step-cap"}
                else "none"
            )
        filename = EXPECTED_FILENAMES[ordinal]
        index.append(
            {
                "all_stages_passed": outcome["all_stages_passed"],
                "arm_id": cell["arm_id"],
                "candidate_solve_cap": cap_status,
                "capacity_id": cell["capacity_id"],
                "confirmatory_core_member": (
                    cell["confirmatory_core_member"]
                ),
                "configured_search_censoring": censoring,
                "descent_step_cap": descent_cap_status,
                "failed_stages": failed_stages,
                "failures": outcome["failures"],
                "filename": filename,
                "member_id": member_id,
                "optimizer_stop_reason": stop_reason,
                "ordinal": ordinal,
                "payload_words": cell["payload_words"],
                "plan_cell_sha256": cell["plan_cell_sha256"],
                "record_sha256": envelope["record_sha256"],
                "resolution_stratum": metadata["resolution_stratum"],
                "selected_context_sha256": (
                    cell["selected_context_sha256"]
                ),
                "shard_file_sha256": file_digests[filename],
                "stage_statuses": outcome["stage_statuses"],
                "terminal_stage": terminal_stage,
                "terminal_status": outcome["status"],
            }
        )
    if [item["ordinal"] for item in index] != list(
        range(runner.PLAN_CELL_COUNT)
    ):
        raise runner.PrimaryShamOutcomeError(
            "aggregate index order changed"
        )
    return index


def _aggregate_record(
    shard_dir: Path,
    *,
    envelope: Mapping[str, Any],
    plan: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
    source_snapshot: Mapping[Path, bytes],
    aggregator_source_bytes: bytes,
) -> dict[str, Any]:
    custody = _validate_custody_ledger()
    execution_policy = _validate_execution_policy()
    envelopes, file_digests = _read_and_validate_shards(
        shard_dir,
        plan=plan,
        execution_closure=execution_closure,
    )
    index = _ordered_index(
        envelopes,
        file_digests,
        member_metadata=_manifest_member_metadata(envelope),
    )
    counts = _build_counts(index)
    all_passed = counts["all_stages_passed"] == {
        "true": runner.PLAN_CELL_COUNT
    }
    no_configured_cap_hit = counts[
        "configured_search_censoring"
    ] == {"none": runner.PLAN_CELL_COUNT}
    body = {
        "aggregation_source_file_sha256": runner.sha256_bytes(
            aggregator_source_bytes
        ),
        "all_stages_passed": all_passed,
        "analysis_custody_ledger": {
            "file_sha256": CUSTODY_LEDGER_FILE_SHA256,
            "path": CUSTODY_LEDGER_RELATIVE_PATH,
            "status": custody["status"],
        },
        "analysis_plan_file_sha256": runner.ANALYSIS_PLAN_FILE_SHA256,
        "claim_boundary": AGGREGATE_CLAIM_BOUNDARY,
        "counts": counts,
        "execution_plan_sha256": plan["plan_sha256"],
        "execution_policy": {
            "file_sha256": EXECUTION_POLICY_FILE_SHA256,
            "path": EXECUTION_POLICY_RELATIVE_PATH,
            "status": execution_policy["status"],
        },
        "execution_source_closure": execution_closure,
        "independent_manifest_verification_file_sha256": (
            runner.VERIFICATION_FILE_SHA256
        ),
        "independent_manifest_verification_sha256": (
            runner.VERIFICATION_SHA256
        ),
        "implementation_complete_gate": {
            "all_stages_passed": all_passed,
            "deterministic_replay_verified": False,
            "no_configured_cap_hit": no_configured_cap_hit,
            "passed": False,
            "reason": (
                "one terminal shard per cell does not establish the "
                "prespecified deterministic-replay requirement"
            ),
        },
        "integrity_boundary": {
            "digital_signature_or_authentication_provided": False,
            "self_hash_role": (
                "deterministic-error-detecting-integrity-and-cross-binding-"
                "only-not-cryptographic-authenticity"
            ),
        },
        "manifest_file_sha256": runner.MANIFEST_FILE_SHA256,
        "manifest_sha256": runner.MANIFEST_SHA256,
        "matrix_complete": True,
        "one_identical_execution_source_closure_required_for_all_shards": (
            True
        ),
        "ordered_shard_index": index,
        "ordered_shard_index_sha256": runner.sha256_record(index),
        "producer_source_closure_sha256": (
            runner.PRODUCER_SOURCE_CLOSURE_SHA256
        ),
        "schema": AGGREGATE_SCHEMA,
        "shard_count": runner.PLAN_CELL_COUNT,
        "status": "complete-terminal-matrix-aggregated",
        "status_semantics": {
            "all_stages_passed": (
                "all 560 runner-schema-valid shard records bound to the "
                "exact plan and execution closure report every local stage "
                "passed; aggregation does not rerun the optimizer or "
                "certifier"
            ),
            "matrix_complete": (
                "exactly one runner-valid terminal shard is retained for "
                "each of the 560 planned cells, including failures and caps"
            ),
        },
        "version": AGGREGATE_VERSION,
    }
    runner._assert_execution_context_unchanged(
        source_snapshot,
        execution_closure["runtime_environment"],
    )
    if AGGREGATOR_PATH.read_bytes() != aggregator_source_bytes:
        raise runner.PrimaryShamOutcomeError(
            "aggregation source changed during aggregation"
        )
    runner._validate_bundle_files()
    _validate_custody_ledger()
    _validate_execution_policy()
    return body


def build_aggregate(shard_dir: Path) -> dict[str, Any]:
    """Freshly validate all custody inputs and return a self-hashed aggregate."""

    aggregator_source_bytes = runner._read_regular(AGGREGATOR_PATH)
    envelope = runner.load_sealed_manifest()
    plan = runner.build_execution_plan(envelope)
    execution_closure, source_snapshot = (
        runner.snapshot_execution_sources()
    )
    body = _aggregate_record(
        shard_dir,
        envelope=envelope,
        plan=plan,
        execution_closure=execution_closure,
        source_snapshot=source_snapshot,
        aggregator_source_bytes=aggregator_source_bytes,
    )
    return {
        "record": body,
        "record_sha256": runner.sha256_record(body),
        "record_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-record-field-v1"
        ),
    }


def _publish_no_clobber(path: Path, data: bytes) -> None:
    if path.exists() or path.is_symlink():
        raise runner.PrimaryShamOutcomeError(
            "aggregate output already exists; immutable no-clobber applies"
        )
    parent = _require_directory(
        path.parent,
        context="aggregate output parent",
    )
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
        raise runner.PrimaryShamOutcomeError(
            f"no-clobber aggregate publication failed: {error}"
        ) from error
    finally:
        if stage is not None and stage.exists():
            stage.unlink()


def publish_aggregate(shard_dir: Path, output_path: Path) -> dict[str, Any]:
    """Build and atomically publish one immutable canonical aggregate."""

    shard_resolved = _require_directory(
        shard_dir,
        context="shard directory",
    )
    output_parent = _require_directory(
        output_path.parent,
        context="aggregate output parent",
    )
    if output_parent == shard_resolved:
        raise runner.PrimaryShamOutcomeError(
            "aggregate output must be outside the exact shard directory"
        )
    aggregate = build_aggregate(shard_resolved)
    data = runner.canonical_json_bytes(aggregate) + b"\n"
    if len(data) > runner.MAX_JSON_BYTES:
        raise runner.PrimaryShamOutcomeError(
            "aggregate exceeds the canonical publication byte limit"
        )
    _publish_no_clobber(output_path, data)
    return aggregate


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--shard-dir",
        type=Path,
        required=True,
        help="directory containing exactly outcome-0000.json..outcome-0559.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="new aggregate JSON path outside the shard directory",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        aggregate = publish_aggregate(
            arguments.shard_dir,
            arguments.output,
        )
    except (OSError, runner.PrimaryShamOutcomeError) as error:
        print(f"experiment017 aggregate failed: {error}", file=os.sys.stderr)
        return 2
    print(
        runner.canonical_json_bytes(
            {
                "all_stages_passed": aggregate["record"][
                    "all_stages_passed"
                ],
                "matrix_complete": aggregate["record"]["matrix_complete"],
                "output": str(arguments.output),
                "record_sha256": aggregate["record_sha256"],
                "shard_count": aggregate["record"]["shard_count"],
                "status": "published",
            }
        ).decode("ascii")
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
