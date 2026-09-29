#!/usr/bin/env python3
"""Build the pre-C0 synthetic chemistry occurrence plan and receipt.

The builder imports only the source-independent chemistry occurrence contract.
It never reads C0, a chemistry trajectory, a compiler result, or a simulator
result.  Real activation is deliberately unsupported and fails closed.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import os
import sys
import tempfile
from pathlib import Path
from types import ModuleType


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIR = ROOT / "experiments" / "017_a2_critical_pair_development"
CONTRACT_PATH = EXPERIMENT_DIR / "chemistry_occurrence_contract_v1.py"
PROTOCOL_PATH = (
    ROOT / "docs" / "paper" / "qeq-packing-occurrence-catalog-v1-prefreeze.json"
)
NARRATIVE_PATH = (
    ROOT / "docs" / "paper" / "QEQ_PACKING_OCCURRENCE_CATALOG_V1_PREFREEZE.md"
)
PLAN_SCHEMA_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "schemas"
    / "qeq-packing-parent-lift-plan-v1.schema.json"
)
RECEIPT_SCHEMA_PATH = (
    ROOT
    / "docs"
    / "paper"
    / "schemas"
    / "qeq-packing-occurrence-receipt-v1.schema.json"
)
BUILDER_PATH = Path(__file__).resolve()
VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_chemistry_occurrence_synthetic_v1.py"
)

PLAN_SCHEMA_ID = "waferqeq.qeq-packing-parent-lift-plan"
RECEIPT_SCHEMA_ID = "waferqeq.qeq-packing-occurrence-receipt"
PLAN_ID = "synthetic-qeq-packing-parent-lift-plan-v1"
RECEIPT_ID = "synthetic-qeq-packing-occurrence-receipt-v1"
PARENT_ID = "synthetic-parent-9atom-v1"
PARTITION_ID = "synthetic-software-qualification"
FRAME_ID = "synthetic-frame-000000"
FIXTURE_ID = "synthetic-explicit-graph-9atom-v1"

ATOM_IDS = tuple(range(1, 10))
EXPLICIT_IMAGE_EDGES = (
    (1, 6, (0, 0, 0)),
    (1, 8, (0, 0, 0)),
    (1, 8, (1, 0, 0)),
    (3, 8, (0, 0, 0)),
    (6, 7, (0, 0, 0)),
)

FAILURE_PRECEDENCE = (
    "schema-invalid",
    "source-closure-drift",
    "parent-partition-invalid",
    "frame-chain-invalid",
    "source-authority-invalid",
    "raw-source-reconstruction-invalid",
    "c0-envelope-invalid",
    "demand-graph-mismatch",
    "atom-set-drift",
    "mesh-infeasible",
    "lift-mismatch",
    "d4-equivariance-invalid",
    "witness-reconstruction-mismatch",
    "graph-null-construction-failed",
    "placement-null-construction-failed",
    "independent-verifier-mismatch",
    "feasible",
)

PROHIBITED_INPUTS = (
    "logical graph statistics",
    "occurrence metrics",
    "candidate trees",
    "schedules",
    "objectives",
    "optimizer traces",
    "cycle counts",
    "wall time",
    "simulator observations",
    "device observations",
)

METRIC_FIELDS = (
    "atom_count",
    "possible_source_pairs",
    "logical_pair_count",
    "common_source_pairs",
    "common_neighbor_triples",
    "suffix_source_pairs",
    "suffix_edge_sum",
    "fused_suffix_word_edge_sum",
)


class SyntheticOccurrencePipelineV1Error(ValueError):
    """Raised when the synthetic-only builder contract is violated."""


def _load_contract() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "experiment017_chemistry_occurrence_contract_for_synthetic_builder_v1",
        CONTRACT_PATH,
    )
    if spec is None or spec.loader is None:
        raise SyntheticOccurrencePipelineV1Error(
            "cannot load the chemistry occurrence contract"
        )
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


contract = _load_contract()


def _file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sha256_record(record: object) -> str:
    return hashlib.sha256(contract.canonical_ascii_bytes_v1(record)).hexdigest()


def _strict_false_claims() -> dict[str, bool]:
    record = contract.chemistry_occurrence_contract_record_v1()
    claims = record["claim_boundary"]
    if type(claims) is not dict or any(value is not False for value in claims.values()):
        raise AssertionError("contract did not return a strict false claim boundary")
    return dict(claims)


def _activation_nulls() -> dict[str, None]:
    record = contract.activation_required_nulls_record_v1()
    contract.validate_activation_required_nulls_v1(record)
    return dict(record)


def _source_closure() -> dict[str, object]:
    builder_sha256 = _file_sha256(BUILDER_PATH)
    return {
        "protocol_sha256": _file_sha256(PROTOCOL_PATH),
        "narrative_document_sha256": _file_sha256(NARRATIVE_PATH),
        "parent_lift_plan_schema_sha256": _file_sha256(PLAN_SCHEMA_PATH),
        "occurrence_receipt_schema_sha256": _file_sha256(RECEIPT_SCHEMA_PATH),
        "contract_source_sha256": _file_sha256(CONTRACT_PATH),
        "plan_builder_sha256": builder_sha256,
        "occurrence_builder_sha256": builder_sha256,
        "independent_verifier_sha256": _file_sha256(VERIFIER_PATH),
        "activation_receipt_sha256": None,
    }


def synthetic_explicit_graph_fixture_v1() -> dict[str, object]:
    """Return the only graph-bearing synthetic input in this pipeline."""

    return {
        "schema": "waferqeq.synthetic-explicit-logical-graph-fixture",
        "version": 1,
        "fixture_id": FIXTURE_ID,
        "atom_ids": list(ATOM_IDS),
        "explicit_image_edges": [
            {
                "edge_lo_id": left,
                "edge_hi_id": right,
                "image": list(image),
            }
            for left, right, image in EXPLICIT_IMAGE_EDGES
        ],
        "current_frame_only": True,
        "protected_data": False,
        "real_chemistry": False,
        "source_exact_chemistry_claimed": False,
    }


def _simple_edges() -> tuple[tuple[int, int], ...]:
    return tuple(
        sorted(
            {
                (min(left, right), max(left, right))
                for left, right, _image in EXPLICIT_IMAGE_EDGES
            }
        )
    )


def _synthetic_acquisition_protocol() -> dict[str, object]:
    return {
        "schema": "waferqeq.synthetic-occurrence-acquisition-protocol",
        "version": 1,
        "fixture_id": FIXTURE_ID,
        "current_frame_only": True,
        "real_chemistry": False,
        "protected_data": False,
    }


def _synthetic_identity_manifest() -> dict[str, object]:
    fixture = synthetic_explicit_graph_fixture_v1()
    return {
        "schema": "waferqeq.synthetic-occurrence-identity-manifest",
        "version": 1,
        "parent_id": PARENT_ID,
        "source_system_id": FIXTURE_ID,
        "frame_slots": [
            {
                "frame_id": FRAME_ID,
                "frame_index": 0,
                "source_timestep": 0,
                "raw_frame_sha256": _sha256_record(fixture),
            }
        ],
        "protected_data": False,
    }


def _synthetic_partition_manifest() -> dict[str, object]:
    return {
        "schema": "waferqeq.synthetic-occurrence-partition-manifest",
        "version": 1,
        "partition_id": PARTITION_ID,
        "ordered_parent_ids": [PARENT_ID],
        "whole_parent_partitioning": True,
        "protected_data": False,
    }


def build_synthetic_parent_lift_plan_v1(
    *,
    request_real_activation: bool = False,
) -> dict[str, object]:
    """Build one identity-only plan with no adjacency or occurrence fields."""

    nulls = _activation_nulls()
    contract.validate_activation_required_nulls_v1(
        nulls,
        request_real_activation=request_real_activation,
    )
    fixture = synthetic_explicit_graph_fixture_v1()
    identity_manifest = _synthetic_identity_manifest()
    partition_manifest = _synthetic_partition_manifest()
    acquisition_protocol = _synthetic_acquisition_protocol()
    claim_boundary = _strict_false_claims()
    return {
        "schema": PLAN_SCHEMA_ID,
        "version": 1,
        "plan_id": PLAN_ID,
        "status": "synthetic-software-qualification-only",
        "evidence_eligible": False,
        "protocol_sha256": _file_sha256(PROTOCOL_PATH),
        "source_closure": _source_closure(),
        "acquisition_manifest_sha256": _sha256_record(identity_manifest),
        "partition_manifest_sha256": _sha256_record(partition_manifest),
        "activation_required_parameters": nulls,
        "ordered_parents": [
            {
                "parent_id": PARENT_ID,
                "partition_id": PARTITION_ID,
                "regime_id": "synthetic-not-chemistry",
                "source_system_id": FIXTURE_ID,
                "condition_id": "synthetic-single-frame",
                "replication_id": "synthetic-replication-000",
                "trajectory_seed_id": "none-synthetic",
                "upstream_input_manifest_sha256": _sha256_record(
                    identity_manifest
                ),
                "acquisition_protocol_sha256": _sha256_record(
                    acquisition_protocol
                ),
                "ordered_frame_slots": [
                    {
                        "frame_id": FRAME_ID,
                        "frame_index": 0,
                        "source_timestep": 0,
                        "raw_frame_sha256": _sha256_record(fixture),
                        "previous_frame_slot_id": None,
                    }
                ],
                "atom_set_contract": {
                    "atom_count": len(ATOM_IDS),
                    "ascending_atom_ids": list(ATOM_IDS),
                    "atom_ids_sha256": _sha256_record(list(ATOM_IDS)),
                    "constant_across_parent": True,
                },
                "primary_lift_id": contract.LIFT_ID,
                "verification_child_ids": list(contract.D4_ACTIONS[1:]),
                "graph_null_replicate_ids": [],
                "placement_null_replicate_ids": [],
            }
        ],
        "failure_contract": {
            "precedence": list(FAILURE_PRECEDENCE),
            "one_terminal_disposition_per_planned_unit": True,
            "failure_witness_required": True,
            "failure_retained": True,
            "failure_replacement_allowed": False,
            "occurrence_based_failure_or_exclusion_allowed": False,
        },
        "prohibited_inputs": list(PROHIBITED_INPUTS),
        "claim_boundary": claim_boundary,
    }


def _metric_projection(record: dict[str, object]) -> dict[str, int]:
    projection: dict[str, int] = {}
    for field in METRIC_FIELDS:
        value = record[field]
        if type(value) is not int:
            raise AssertionError(f"metric {field} is not an exact integer")
        projection[field] = value
    return projection


def build_synthetic_occurrence_receipt_v1(
    plan: dict[str, object],
    *,
    request_real_activation: bool = False,
) -> dict[str, object]:
    """Bind the exact synthetic plan to source-independent occurrence records."""

    if type(plan) is not dict:
        raise SyntheticOccurrencePipelineV1Error("plan must be an exact dictionary")
    expected_plan = build_synthetic_parent_lift_plan_v1(
        request_real_activation=request_real_activation
    )
    if contract.canonical_ascii_bytes_v1(plan) != (
        contract.canonical_ascii_bytes_v1(expected_plan)
    ):
        raise SyntheticOccurrencePipelineV1Error(
            "plan differs from the closed synthetic parent/lift plan"
        )
    nulls = _activation_nulls()
    contract.validate_activation_required_nulls_v1(
        nulls,
        request_real_activation=request_real_activation,
    )
    edges = _simple_edges()
    graph_record = contract.simple_undirected_graph_record_v1(ATOM_IDS, edges)
    primary_placement = contract.rank_grid_placement_record_v1(ATOM_IDS)
    d4_registry = contract.d4_mapped_placement_registry_record_v1(ATOM_IDS)
    primary_witness = contract.occurrence_witness_record_v1(
        ATOM_IDS,
        edges,
        action_id=contract.IDENTITY,
    )
    primary_metrics_record = contract.occurrence_metric_record_v1(
        ATOM_IDS,
        edges,
        action_id=contract.IDENTITY,
    )
    primary_metrics = _metric_projection(primary_metrics_record)

    verification_children = []
    for action_id in contract.D4_ACTIONS[1:]:
        placement = contract.mapped_rank_grid_placement_record_v1(
            ATOM_IDS,
            action_id=action_id,
        )
        witness = contract.occurrence_witness_record_v1(
            ATOM_IDS,
            edges,
            action_id=action_id,
        )
        metric_record = contract.occurrence_metric_record_v1(
            ATOM_IDS,
            edges,
            action_id=action_id,
        )
        metrics = _metric_projection(metric_record)
        if metrics != primary_metrics:
            raise AssertionError("D4 verification child changed occurrence metrics")
        verification_children.append(
            {
                "action_id": action_id,
                "placement_record_sha256": _sha256_record(placement),
                "witness_record_sha256": _sha256_record(witness),
                "metric_record_sha256": _sha256_record(metric_record),
                "metrics": metrics,
                "equals_primary_metric_tuple": True,
                "independent_sample": False,
            }
        )

    fixture = synthetic_explicit_graph_fixture_v1()
    parent_plan = plan["ordered_parents"][0]  # type: ignore[index]
    claim_boundary = _strict_false_claims()
    frame_receipt: dict[str, object] = {
        "frame_slot_id": FRAME_ID,
        "source_kind": "synthetic-explicit-graph-v1",
        "status": "synthetic-software-qualification-pass",
        "raw_frame_sha256": _sha256_record(fixture),
        "c0_manifest_sha256": None,
        "c0_payload_sha256": None,
        "raw_source_reconstruction_receipt_sha256": None,
        "logical_demand_graph_kind": (
            "synthetic-simple-undirected-fixture-not-c0"
        ),
        "logical_demand_graph_sha256": _sha256_record(graph_record),
        "primary_placement_sha256": _sha256_record(primary_placement),
        "d4_placement_registry_sha256": _sha256_record(d4_registry),
        "witness_record_sha256": _sha256_record(primary_witness),
        "graph_null_receipt_sha256": None,
        "placement_null_receipt_sha256": None,
        **primary_metrics,
        "d4_verification_children": verification_children,
        "claim_boundary": claim_boundary,
    }
    return {
        "schema": RECEIPT_SCHEMA_ID,
        "version": 1,
        "receipt_id": RECEIPT_ID,
        "status": "synthetic-software-qualification-pass",
        "evidence_eligible": False,
        "protocol_sha256": plan["protocol_sha256"],
        "parent_lift_plan_sha256": _sha256_record(plan),
        "activation_receipt_sha256": None,
        "source_closure": plan["source_closure"],
        "activation_required_parameters": nulls,
        "ordered_parent_receipts": [
            {
                "parent_id": PARENT_ID,
                "partition_id": PARTITION_ID,
                "parent_plan_record_sha256": _sha256_record(parent_plan),
                "status": "synthetic-software-qualification-pass",
                "ordered_frame_receipts": [frame_receipt],
                "parent_summary": {
                    "status": "synthetic-software-qualification-pass",
                    "frame_count": 1,
                    "equal_frame_mean_metrics": primary_metrics,
                    "inference_performed": False,
                    "null_center_computed": False,
                },
                "claim_boundary": claim_boundary,
            }
        ],
        "aggregate_claim_flags": claim_boundary,
        "claim_boundary": claim_boundary,
    }


def build_synthetic_pipeline_v1(
    *,
    request_real_activation: bool = False,
) -> tuple[dict[str, object], dict[str, object]]:
    """Return the closed synthetic plan and its bound receipt."""

    plan = build_synthetic_parent_lift_plan_v1(
        request_real_activation=request_real_activation
    )
    receipt = build_synthetic_occurrence_receipt_v1(
        plan,
        request_real_activation=request_real_activation,
    )
    return plan, receipt


def _new_output_path(path: Path) -> Path:
    """Resolve one absent output below an existing directory."""

    if not isinstance(path, Path):
        raise SyntheticOccurrencePipelineV1Error(
            "output path must be a pathlib.Path"
        )
    if not path.name or path.name in {".", ".."}:
        raise SyntheticOccurrencePipelineV1Error(
            f"output path must name a file: {path}"
        )
    try:
        parent = path.parent.resolve(strict=True)
    except OSError as error:
        raise SyntheticOccurrencePipelineV1Error(
            f"output parent directory does not exist: {path.parent}"
        ) from error
    if not parent.is_dir():
        raise SyntheticOccurrencePipelineV1Error(
            f"output parent is not a directory: {path.parent}"
        )
    final_path = parent / path.name
    if final_path.is_symlink() or final_path.exists():
        raise SyntheticOccurrencePipelineV1Error(
            f"refusing to replace output path: {path}"
        )
    return final_path


def _stage_output(final_path: Path, data: bytes) -> Path:
    """Durably stage bytes beside their final output."""

    descriptor, raw_path = tempfile.mkstemp(
        prefix=f".{final_path.name}.",
        suffix=".tmp",
        dir=final_path.parent,
    )
    staged_path = Path(raw_path)
    try:
        with os.fdopen(descriptor, "wb", closefd=True) as stream:
            descriptor = -1
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    except BaseException:
        if descriptor >= 0:
            try:
                os.close(descriptor)
            except OSError:
                pass
        try:
            staged_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return staged_path


def _same_output_name(left: Path, right: Path) -> bool:
    return os.path.normcase(str(left)) == os.path.normcase(str(right))


def _publish_output_pair(
    plan_path: Path,
    plan_bytes: bytes,
    receipt_path: Path,
    receipt_bytes: bytes,
) -> None:
    """Publish a no-clobber pair, rolling back a partial linked pair."""

    final_plan = _new_output_path(plan_path)
    final_receipt = _new_output_path(receipt_path)
    if _same_output_name(final_plan, final_receipt):
        raise SyntheticOccurrencePipelineV1Error(
            "plan and receipt output paths must be distinct"
        )

    staged: list[tuple[Path, Path]] = []
    published: list[tuple[Path, Path]] = []
    try:
        staged.append(
            (final_plan, _stage_output(final_plan, plan_bytes))
        )
        staged.append(
            (final_receipt, _stage_output(final_receipt, receipt_bytes))
        )
        for final_path, staged_path in staged:
            os.link(staged_path, final_path)
            published.append((final_path, staged_path))
    except BaseException as error:
        rollback_errors: list[str] = []
        for final_path, staged_path in reversed(published):
            try:
                if final_path.exists() and os.path.samefile(
                    final_path, staged_path
                ):
                    final_path.unlink()
            except OSError as rollback_error:
                rollback_errors.append(
                    f"{final_path}: {rollback_error}"
                )
        for _, staged_path in staged:
            try:
                staged_path.unlink(missing_ok=True)
            except OSError as cleanup_error:
                rollback_errors.append(
                    f"{staged_path}: {cleanup_error}"
                )
        if rollback_errors:
            details = "; ".join(rollback_errors)
            raise SyntheticOccurrencePipelineV1Error(
                f"output pair publication failed and rollback was incomplete: {details}"
            ) from error
        raise SyntheticOccurrencePipelineV1Error(
            f"output pair publication failed: {error}"
        ) from error

    for _, staged_path in staged:
        try:
            staged_path.unlink(missing_ok=True)
        except OSError:
            # Both no-clobber final hard links are already durable. An orphaned
            # hidden staging name does not alter either published artifact.
            pass


def _build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Build the synthetic-only Experiment 017 chemistry occurrence "
            "parent/lift plan and bound receipt."
        )
    )
    parser.add_argument("--plan-output", required=True, type=Path)
    parser.add_argument("--receipt-output", required=True, type=Path)
    parser.add_argument("--request-real-activation", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _build_argument_parser().parse_args(argv)
    try:
        plan, receipt = build_synthetic_pipeline_v1(
            request_real_activation=arguments.request_real_activation
        )
        plan_bytes = contract.canonical_ascii_bytes_v1(plan)
        receipt_bytes = contract.canonical_ascii_bytes_v1(receipt)
        _publish_output_pair(
            arguments.plan_output,
            plan_bytes,
            arguments.receipt_output,
            receipt_bytes,
        )
        summary = {
            "schema": "waferqeq.synthetic-occurrence-build-summary",
            "version": 1,
            "status": "pass",
            "plan_sha256": hashlib.sha256(plan_bytes).hexdigest(),
            "receipt_sha256": hashlib.sha256(receipt_bytes).hexdigest(),
            "real_activation": False,
            "evidence_eligible": False,
        }
        sys.stdout.write(contract.canonical_ascii_bytes_v1(summary).decode("ascii"))
        return 0
    except (
        OSError,
        SyntheticOccurrencePipelineV1Error,
        contract.ChemistryOccurrenceContractV1Error,
    ) as error:
        sys.stderr.write(f"synthetic occurrence build failed: {error}\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
