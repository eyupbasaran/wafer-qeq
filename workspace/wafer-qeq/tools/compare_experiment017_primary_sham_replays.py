#!/usr/bin/env python3
"""Compare two complete Experiment 017 campaigns without executing a cell.

The comparator freshly verifies the sealed manifest, derives the current
560-cell plan and execution closure, validates and double-reads every shard in
two distinct campaign directories, and publishes an immutable comparison
report.  It never invokes the optimizer, certifier, lowering path, simulator,
or runtime.

The report establishes deterministic byte equality only.  It provides no
cryptographic authentication and is ineligible as chemistry, CSL, Fabric
Simulator, device-legality, physical WSE-3, behavior, or performance evidence.
"""

from __future__ import annotations

import argparse
from collections.abc import Mapping, Sequence
import os
from pathlib import Path
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in os.sys.path:
    os.sys.path.insert(0, str(ROOT))

from tools import run_experiment017_primary_sham_outcomes as runner  # noqa: E402


COMPARATOR_PATH = Path(__file__).resolve()
REPORT_SCHEMA = "waferqeq.experiment017-primary-sham-replay-comparison"
REPORT_VERSION = 1
EXPECTED_FILENAMES = tuple(
    f"outcome-{ordinal:04d}.json"
    for ordinal in range(runner.PLAN_CELL_COUNT)
)
SCIENTIFIC_FIELDS = (
    "occupied_epochs",
    "launched_batches",
    "maximum_directed_link_batches",
    "payload_word_hops",
    "transit_resident_words",
)
ENDPOINT_CLASSES = (
    "II",
    "designated-sham-A0-plus-I1",
    "I0-plus-designated-A1",
    "designated-sham-AA",
    "legacy-main-or-other-candidate",
    "unclassified",
    "not-reached",
)
REPORT_CLAIM_BOUNDARY = {
    "chemistry_relevance_verified": False,
    "compiler_execution_verified": False,
    "cryptographic_authenticity_verified": False,
    "csl_generated_or_compiled": False,
    "device_legality_verified": False,
    "evidence_eligible": False,
    "fabric_simulator_execution_verified": False,
    "physical_wse3_execution_verified": False,
    "runtime_execution_verified": False,
    "self_hash_establishes_cryptographic_authenticity": False,
    "wse3_behavior_or_performance_claimed": False,
}


def _require_directory(path: Path, *, context: str) -> Path:
    if path.is_symlink() or not path.is_dir():
        raise runner.PrimaryShamOutcomeError(
            f"{context} is not a nonsymlink directory"
        )
    return path.resolve(strict=True)


def _distinct_campaign_directories(
    left: Path,
    right: Path,
) -> tuple[Path, Path]:
    left_resolved = _require_directory(left, context="left campaign")
    right_resolved = _require_directory(right, context="right campaign")
    if left_resolved == right_resolved or os.path.samefile(
        left_resolved,
        right_resolved,
    ):
        raise runner.PrimaryShamOutcomeError(
            "campaign directories must be physically distinct"
        )
    return left_resolved, right_resolved


def _exact_shard_paths(campaign: Path) -> tuple[Path, ...]:
    resolved = _require_directory(campaign, context="campaign")
    entries = tuple(resolved.iterdir())
    observed = {entry.name for entry in entries}
    expected = set(EXPECTED_FILENAMES)
    if len(observed) != len(entries) or observed != expected:
        raise runner.PrimaryShamOutcomeError(
            "campaign entries differ from the exact 560-file set: "
            f"missing={sorted(expected - observed)}, "
            f"extra={sorted(observed - expected)}"
        )
    by_name = {entry.name: entry for entry in entries}
    ordered = tuple(by_name[name] for name in EXPECTED_FILENAMES)
    if any(path.is_symlink() or not path.is_file() for path in ordered):
        raise runner.PrimaryShamOutcomeError(
            "campaign shard set contains a symlink or non-file"
        )
    return ordered


def _read_campaign(
    campaign: Path,
    *,
    plan: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[bytes], list[str]]:
    paths = _exact_shard_paths(campaign)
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
    first_reads: list[bytes] = []
    file_sha256s: list[str] = []
    for ordinal, path in enumerate(paths):
        raw = runner._read_regular(path)
        parsed = runner._validate_resume(
            raw,
            cell=cells[ordinal],
            plan_sha256=plan_sha256,
            execution_closure=execution_closure,
        )
        envelopes.append(parsed)
        first_reads.append(raw)
        file_sha256s.append(runner.sha256_bytes(raw))

    if _exact_shard_paths(campaign) != paths:
        raise runner.PrimaryShamOutcomeError(
            "campaign directory identity changed during comparison"
        )
    for ordinal, path in enumerate(paths):
        if runner._read_regular(path) != first_reads[ordinal]:
            raise runner.PrimaryShamOutcomeError(
                f"campaign shard changed after validation: {path.name}"
            )
    return envelopes, first_reads, file_sha256s


def _tree_record(tree: object) -> dict[str, Any]:
    return {
        "edges": [list(edge) for edge in tree.edges],
        "root_pe": tree.root_pe,
        "terminal_pes": list(tree.terminal_pes),
        "value_id": tree.value_id,
    }


def _member_maps(
    envelope: Mapping[str, Any],
) -> tuple[dict[str, dict[str, Any]], dict[str, Mapping[str, Any]]]:
    manifest = envelope.get("manifest")
    if type(manifest) is not dict:
        raise runner.PrimaryShamOutcomeError(
            "verified manifest object changed"
        )
    manifest_members = manifest.get("member_records")
    registry_members = runner.base.CONTRACT.REGISTRY.get("members")
    if type(manifest_members) is not list or type(registry_members) is not list:
        raise runner.PrimaryShamOutcomeError(
            "manifest or registry member arrays changed"
        )
    by_manifest: dict[str, dict[str, Any]] = {}
    for member in manifest_members:
        if type(member) is not dict:
            raise runner.PrimaryShamOutcomeError(
                "manifest member record changed"
            )
        member_id = member.get("member_id")
        if type(member_id) is not str or member_id in by_manifest:
            raise runner.PrimaryShamOutcomeError(
                "manifest member identity changed"
            )
        by_manifest[member_id] = member
    by_registry = {
        member["member_id"]: member
        for member in registry_members
        if type(member) is dict and type(member.get("member_id")) is str
    }
    if len(by_registry) != len(registry_members):
        raise runner.PrimaryShamOutcomeError(
            "registered member identities changed"
        )
    for member_id, member in by_manifest.items():
        registered = by_registry.get(member_id)
        if (
            registered is None
            or registered.get("parameters") != member.get("parameters")
        ):
            raise runner.PrimaryShamOutcomeError(
                "manifest member differs from registered geometry"
            )
    return by_manifest, by_registry


def _endpoint_class(
    outcome: Mapping[str, Any],
    *,
    manifest_member: Mapping[str, Any],
    registry_member: Mapping[str, Any],
) -> str:
    if outcome.get("optimizer") is None:
        return "not-reached"
    final_schedule = outcome.get("final_schedule")
    if type(final_schedule) is not dict:
        return "unclassified"
    trees = final_schedule.get("trees")
    if type(trees) is not list or len(trees) != 2:
        return "unclassified"

    ii_trees = [
        _tree_record(tree)
        for tree in runner.base.state_trees(registry_member, "II")
    ]
    try:
        sham_role0 = manifest_member["role0_A0"]["tree"]
        designated_role1 = manifest_member["role1_A1"]["tree"]
    except (KeyError, TypeError):
        return "unclassified"
    candidates = {
        "II": ii_trees,
        "designated-sham-A0-plus-I1": [
            sham_role0,
            ii_trees[1],
        ],
        "I0-plus-designated-A1": [
            ii_trees[0],
            designated_role1,
        ],
        "designated-sham-AA": [
            sham_role0,
            designated_role1,
        ],
    }
    matches = [
        label for label, expected in candidates.items() if trees == expected
    ]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        return "unclassified"
    return "legacy-main-or-other-candidate"


def _scientific_tuple(outcome: Mapping[str, Any]) -> list[int] | None:
    optimizer = outcome.get("optimizer")
    if optimizer is None:
        return None
    if type(optimizer) is not dict or type(optimizer.get("result")) is not dict:
        raise runner.PrimaryShamOutcomeError(
            "optimizer record lacks its result during tuple comparison"
        )
    objective = optimizer["result"].get("final_objective")
    if type(objective) is not dict:
        raise runner.PrimaryShamOutcomeError(
            "optimizer result lacks its final scientific objective"
        )
    values = [objective.get(field) for field in SCIENTIFIC_FIELDS]
    if any(type(value) is not int or value < 0 for value in values):
        raise runner.PrimaryShamOutcomeError(
            "final scientific tuple is malformed"
        )
    return values


def _search_state(
    outcome: Mapping[str, Any],
    *,
    cell: Mapping[str, Any],
) -> dict[str, Any]:
    optimizer = outcome.get("optimizer")
    if optimizer is None:
        return {
            "candidate_solve_cap": "not-reached",
            "candidate_solve_count": None,
            "configured_candidate_solve_cap": cell["max_candidate_solves"],
            "configured_search_censoring": "not-reached",
            "descent_step_cap": "not-reached",
            "optimizer_stop_reason": "not-reached",
        }
    if type(optimizer) is not dict:
        raise runner.PrimaryShamOutcomeError(
            "optimizer search record is malformed"
        )
    stop_reason = optimizer.get("stop_reason")
    solve_count = optimizer.get("candidate_solve_count")
    budget_censored = optimizer.get("budget_censored")
    if (
        type(stop_reason) is not str
        or type(solve_count) is not int
        or solve_count < 0
        or type(budget_censored) is not bool
    ):
        raise runner.PrimaryShamOutcomeError(
            "optimizer stop or cap record is malformed"
        )
    candidate_cap = "hit" if budget_censored else "not-hit"
    descent_cap = (
        "hit" if stop_reason == "descent-step-cap" else "not-hit"
    )
    censoring = (
        stop_reason
        if stop_reason in {"candidate-solve-cap", "descent-step-cap"}
        else "none"
    )
    return {
        "candidate_solve_cap": candidate_cap,
        "candidate_solve_count": solve_count,
        "configured_candidate_solve_cap": cell["max_candidate_solves"],
        "configured_search_censoring": censoring,
        "descent_step_cap": descent_cap,
        "optimizer_stop_reason": stop_reason,
    }


def _comparison_item(
    ordinal: int,
    *,
    cell: Mapping[str, Any],
    left_envelope: Mapping[str, Any],
    right_envelope: Mapping[str, Any],
    left_raw: bytes,
    right_raw: bytes,
    manifest_member: Mapping[str, Any],
    registry_member: Mapping[str, Any],
) -> dict[str, Any]:
    left_record = left_envelope["record"]
    right_record = right_envelope["record"]
    left_outcome = left_record["outcome"]
    right_outcome = right_record["outcome"]
    left_tuple = _scientific_tuple(left_outcome)
    right_tuple = _scientific_tuple(right_outcome)
    left_search = _search_state(left_outcome, cell=cell)
    right_search = _search_state(right_outcome, cell=cell)
    left_endpoint = _endpoint_class(
        left_outcome,
        manifest_member=manifest_member,
        registry_member=registry_member,
    )
    right_endpoint = _endpoint_class(
        right_outcome,
        manifest_member=manifest_member,
        registry_member=registry_member,
    )
    if left_endpoint not in ENDPOINT_CLASSES or right_endpoint not in ENDPOINT_CLASSES:
        raise runner.PrimaryShamOutcomeError(
            "endpoint classifier returned an unknown class"
        )

    exact_bytes_equal = left_raw == right_raw
    record_equal = left_record == right_record
    outcome_equal = left_outcome == right_outcome
    tuple_equal = left_tuple == right_tuple
    search_equal = left_search == right_search
    stages_equal = (
        left_outcome["stage_statuses"]
        == right_outcome["stage_statuses"]
    )
    endpoint_equal = left_endpoint == right_endpoint
    return {
        "all_compared_fields_equal": (
            exact_bytes_equal
            and record_equal
            and outcome_equal
            and tuple_equal
            and search_equal
            and stages_equal
            and endpoint_equal
        ),
        "endpoint_class": {
            "equal": endpoint_equal,
            "left": left_endpoint,
            "right": right_endpoint,
        },
        "exact_canonical_shard_bytes_equal": exact_bytes_equal,
        "filename": EXPECTED_FILENAMES[ordinal],
        "ordinal": ordinal,
        "outcome": {
            "equal": outcome_equal,
            "left_sha256": runner.sha256_record(left_outcome),
            "right_sha256": runner.sha256_record(right_outcome),
        },
        "plan_cell_sha256": cell["plan_cell_sha256"],
        "record": {
            "equal": record_equal,
            "left_sha256": left_envelope["record_sha256"],
            "right_sha256": right_envelope["record_sha256"],
        },
        "scientific_tuple": {
            "equal": tuple_equal,
            "field_order": list(SCIENTIFIC_FIELDS),
            "left": left_tuple,
            "right": right_tuple,
        },
        "search_stop_and_caps": {
            "equal": search_equal,
            "left": left_search,
            "right": right_search,
        },
        "selected_context_sha256": cell["selected_context_sha256"],
        "stage_statuses": {
            "equal": stages_equal,
            "left": left_outcome["stage_statuses"],
            "right": right_outcome["stage_statuses"],
        },
    }


def _comparison_record(
    left_campaign: Path,
    right_campaign: Path,
    *,
    envelope: Mapping[str, Any],
    plan: Mapping[str, Any],
    execution_closure: Mapping[str, Any],
    source_snapshot: Mapping[Path, bytes],
    comparator_source_bytes: bytes,
) -> dict[str, Any]:
    left, right = _distinct_campaign_directories(
        left_campaign,
        right_campaign,
    )
    runner._assert_execution_context_unchanged(
        source_snapshot,
        execution_closure["runtime_environment"],
    )
    left_envelopes, left_raws, left_hashes = _read_campaign(
        left,
        plan=plan,
        execution_closure=execution_closure,
    )
    runner._assert_execution_context_unchanged(
        source_snapshot,
        execution_closure["runtime_environment"],
    )
    right_envelopes, right_raws, right_hashes = _read_campaign(
        right,
        plan=plan,
        execution_closure=execution_closure,
    )
    runner._assert_execution_context_unchanged(
        source_snapshot,
        execution_closure["runtime_environment"],
    )

    manifest_members, registry_members = _member_maps(envelope)
    cells = plan["cells"]
    index = []
    for ordinal, cell in enumerate(cells):
        member_id = cell["member_id"]
        index.append(
            _comparison_item(
                ordinal,
                cell=cell,
                left_envelope=left_envelopes[ordinal],
                right_envelope=right_envelopes[ordinal],
                left_raw=left_raws[ordinal],
                right_raw=right_raws[ordinal],
                manifest_member=manifest_members[member_id],
                registry_member=registry_members[member_id],
            )
        )

    equality_counts = {
        field: sum(bool(item[field]) for item in index)
        for field in (
            "all_compared_fields_equal",
            "exact_canonical_shard_bytes_equal",
        )
    }
    for field in (
        "endpoint_class",
        "outcome",
        "record",
        "scientific_tuple",
        "search_stop_and_caps",
        "stage_statuses",
    ):
        equality_counts[field] = sum(
            bool(item[field]["equal"]) for item in index
        )
    mismatch_ordinals = [
        item["ordinal"]
        for item in index
        if not item["exact_canonical_shard_bytes_equal"]
    ]
    same_plan = all(
        item["record"]["execution_plan_sha256"] == plan["plan_sha256"]
        for item in (*left_envelopes, *right_envelopes)
    )
    same_closure = all(
        item["record"]["execution_source_closure"] == execution_closure
        for item in (*left_envelopes, *right_envelopes)
    )
    deterministic = (
        len(index) == runner.PLAN_CELL_COUNT
        and not mismatch_ordinals
        and same_plan
        and same_closure
    )
    body = {
        "campaigns": {
            "left": {
                "ordered_shard_file_sha256s_sha256": runner.sha256_record(
                    left_hashes
                ),
                "shard_count": len(left_hashes),
            },
            "right": {
                "ordered_shard_file_sha256s_sha256": runner.sha256_record(
                    right_hashes
                ),
                "shard_count": len(right_hashes),
            },
        },
        "claim_boundary": REPORT_CLAIM_BOUNDARY,
        "comparison_source_file_sha256": runner.sha256_bytes(
            comparator_source_bytes
        ),
        "deterministic_replay_verified": deterministic,
        "equality_counts": equality_counts,
        "execution_plan_sha256": plan["plan_sha256"],
        "execution_policy_file_sha256": (
            runner.EXECUTION_POLICY_FILE_SHA256
        ),
        "execution_source_closure": execution_closure,
        "independent_manifest_verification_file_sha256": (
            runner.VERIFICATION_FILE_SHA256
        ),
        "independent_manifest_verification_sha256": (
            runner.VERIFICATION_SHA256
        ),
        "manifest_file_sha256": runner.MANIFEST_FILE_SHA256,
        "manifest_sha256": runner.MANIFEST_SHA256,
        "mismatch_count": len(mismatch_ordinals),
        "mismatch_ordinals": mismatch_ordinals,
        "ordered_comparison_index": index,
        "ordered_comparison_index_sha256": runner.sha256_record(index),
        "same_execution_plan_verified": same_plan,
        "same_execution_source_closure_verified": same_closure,
        "schema": REPORT_SCHEMA,
        "shard_count_per_campaign": runner.PLAN_CELL_COUNT,
        "status": (
            "byte-identical-deterministic-replay-verified"
            if deterministic
            else "deterministic-replay-mismatch"
        ),
        "status_semantics": (
            "all 560 canonical shard files are byte-identical and bound to "
            "one exact current plan and execution closure"
            if deterministic
            else "one or more canonical shard files differ; no deterministic "
            "replay claim is made"
        ),
        "version": REPORT_VERSION,
    }
    runner._assert_execution_context_unchanged(
        source_snapshot,
        execution_closure["runtime_environment"],
    )
    if runner._read_regular(COMPARATOR_PATH) != comparator_source_bytes:
        raise runner.PrimaryShamOutcomeError(
            "replay comparator source changed during comparison"
        )
    return body


def build_comparison(
    left_campaign: Path,
    right_campaign: Path,
) -> dict[str, Any]:
    """Freshly validate two campaigns and return a self-hashed report."""

    comparator_source_bytes = runner._read_regular(COMPARATOR_PATH)
    envelope = runner.load_sealed_manifest()
    plan = runner.build_execution_plan(envelope)
    execution_closure, source_snapshot = runner.snapshot_execution_sources()
    body = _comparison_record(
        left_campaign,
        right_campaign,
        envelope=envelope,
        plan=plan,
        execution_closure=execution_closure,
        source_snapshot=source_snapshot,
        comparator_source_bytes=comparator_source_bytes,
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
            "comparison output already exists; immutable no-clobber applies"
        )
    parent = _require_directory(
        path.parent,
        context="comparison output parent",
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
            f"no-clobber comparison publication failed: {error}"
        ) from error
    finally:
        if stage is not None and stage.exists():
            stage.unlink()


def publish_comparison(
    left_campaign: Path,
    right_campaign: Path,
    output_path: Path,
) -> dict[str, Any]:
    """Build and atomically publish one immutable comparison report."""

    left, right = _distinct_campaign_directories(
        left_campaign,
        right_campaign,
    )
    output_parent = _require_directory(
        output_path.parent,
        context="comparison output parent",
    )
    if output_parent in {left, right}:
        raise runner.PrimaryShamOutcomeError(
            "comparison output must be outside both exact shard directories"
        )
    comparison = build_comparison(left, right)
    data = runner.canonical_json_bytes(comparison) + b"\n"
    if len(data) > runner.MAX_JSON_BYTES:
        raise runner.PrimaryShamOutcomeError(
            "comparison report exceeds the publication byte limit"
        )
    _publish_no_clobber(output_path, data)
    return comparison


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--left-campaign",
        type=Path,
        required=True,
        help="first directory containing exactly outcome-0000..0559",
    )
    parser.add_argument(
        "--right-campaign",
        type=Path,
        required=True,
        help="second physically distinct 560-shard directory",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="new immutable comparison JSON path outside both campaigns",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = _argument_parser().parse_args(argv)
    try:
        comparison = publish_comparison(
            arguments.left_campaign,
            arguments.right_campaign,
            arguments.output,
        )
    except (OSError, runner.PrimaryShamOutcomeError) as error:
        print(f"experiment017 replay comparison failed: {error}", file=os.sys.stderr)
        return 2
    record = comparison["record"]
    print(
        runner.canonical_json_bytes(
            {
                "deterministic_replay_verified": record[
                    "deterministic_replay_verified"
                ],
                "mismatch_count": record["mismatch_count"],
                "output": str(arguments.output),
                "record_sha256": comparison["record_sha256"],
                "status": record["status"],
            }
        ).decode("ascii")
    )
    return 0 if record["deterministic_replay_verified"] else 3


if __name__ == "__main__":
    raise SystemExit(main())
