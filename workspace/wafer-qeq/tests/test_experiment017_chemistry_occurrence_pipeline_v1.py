from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys

from jsonschema import Draft202012Validator
import pytest


ROOT = Path(__file__).resolve().parents[1]
BUILDER_PATH = (
    ROOT / "tools" / "build_experiment017_chemistry_occurrence_synthetic_v1.py"
)
VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_chemistry_occurrence_synthetic_v1.py"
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

EXPECTED_METRICS = {
    "atom_count": 9,
    "possible_source_pairs": 36,
    "logical_pair_count": 4,
    "common_source_pairs": 3,
    "common_neighbor_triples": 3,
    "suffix_source_pairs": 2,
    "suffix_edge_sum": 4,
    "fused_suffix_word_edge_sum": 8,
}
ACTIVATION_FIELDS = (
    "graph_null_replicate_count",
    "placement_null_replicate_count",
    "periodic_distance_bin_grid",
    "graph_swap_proposal_budget",
    "graph_swap_mixing_diagnostic",
    "graph_swap_mixing_floor",
    "domain_separated_seed_registry",
    "suffix_pair_fraction_practical_effect_floor",
    "suffix_edge_mass_practical_effect_floor",
)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


builder = _load(
    "experiment017_chemistry_occurrence_synthetic_builder_v1",
    BUILDER_PATH,
)
verifier = _load(
    "experiment017_chemistry_occurrence_synthetic_independent_verifier_v1",
    VERIFIER_PATH,
)


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


@pytest.fixture(scope="module")
def pipeline() -> tuple[dict[str, object], dict[str, object]]:
    return builder.build_synthetic_pipeline_v1()


@pytest.fixture(scope="module")
def pipeline_bytes(
    pipeline: tuple[dict[str, object], dict[str, object]],
) -> tuple[bytes, bytes]:
    return _canonical_bytes(pipeline[0]), _canonical_bytes(pipeline[1])


def test_closed_schemas_are_valid_and_accept_only_the_pipeline(
    pipeline: tuple[dict[str, object], dict[str, object]],
) -> None:
    plan_schema = json.loads(PLAN_SCHEMA_PATH.read_text(encoding="utf-8"))
    receipt_schema = json.loads(RECEIPT_SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(plan_schema)
    Draft202012Validator.check_schema(receipt_schema)
    Draft202012Validator(plan_schema).validate(pipeline[0])
    Draft202012Validator(receipt_schema).validate(pipeline[1])
    assert plan_schema["additionalProperties"] is False
    assert receipt_schema["additionalProperties"] is False

    mutated_plan = copy.deepcopy(pipeline[0])
    mutated_plan["unknown"] = False
    assert list(Draft202012Validator(plan_schema).iter_errors(mutated_plan))
    mutated_receipt = copy.deepcopy(pipeline[1])
    mutated_receipt["ordered_parent_receipts"][0]["unknown"] = False
    assert list(
        Draft202012Validator(receipt_schema).iter_errors(mutated_receipt)
    )


def test_plan_is_identity_only_and_all_activation_fields_remain_null(
    pipeline: tuple[dict[str, object], dict[str, object]],
) -> None:
    plan, receipt = pipeline
    assert plan["status"] == "synthetic-software-qualification-only"
    assert plan["evidence_eligible"] is False
    assert set(plan["activation_required_parameters"]) == set(
        ACTIVATION_FIELDS
    )
    assert all(
        plan["activation_required_parameters"][field] is None
        for field in ACTIVATION_FIELDS
    )
    assert receipt["activation_required_parameters"] == (
        plan["activation_required_parameters"]
    )
    assert receipt["activation_receipt_sha256"] is None
    assert plan["source_closure"]["activation_receipt_sha256"] is None

    parent = plan["ordered_parents"][0]
    assert parent["graph_null_replicate_ids"] == []
    assert parent["placement_null_replicate_ids"] == []
    assert len(parent["verification_child_ids"]) == 7
    forbidden_plan_keys = {
        "adjacency",
        "logical_demands",
        "common_pairs",
        "common_neighbor_triples",
        "suffix_pairs",
        "suffix_edge_sum",
        "null_center",
        "candidate_trees",
        "schedule",
        "objective",
        "cycles",
        "wall_time",
    }

    def all_keys(value: object) -> set[str]:
        if type(value) is dict:
            return set(value) | {
                key
                for item in value.values()
                for key in all_keys(item)
            }
        if type(value) is list:
            return {key for item in value for key in all_keys(item)}
        return set()

    assert not (all_keys(plan) & forbidden_plan_keys)


def test_receipt_binds_plan_fixture_metrics_and_all_d4_children(
    pipeline: tuple[dict[str, object], dict[str, object]],
    pipeline_bytes: tuple[bytes, bytes],
) -> None:
    plan, receipt = pipeline
    plan_raw, _receipt_raw = pipeline_bytes
    assert receipt["parent_lift_plan_sha256"] == hashlib.sha256(
        plan_raw
    ).hexdigest()
    parent_plan = plan["ordered_parents"][0]
    parent_receipt = receipt["ordered_parent_receipts"][0]
    assert parent_receipt["parent_plan_record_sha256"] == hashlib.sha256(
        _canonical_bytes(parent_plan)
    ).hexdigest()
    frame = parent_receipt["ordered_frame_receipts"][0]
    assert {field: frame[field] for field in EXPECTED_METRICS} == (
        EXPECTED_METRICS
    )
    assert frame["c0_manifest_sha256"] is None
    assert frame["c0_payload_sha256"] is None
    assert frame["raw_source_reconstruction_receipt_sha256"] is None
    assert frame["graph_null_receipt_sha256"] is None
    assert frame["placement_null_receipt_sha256"] is None
    assert len(frame["d4_verification_children"]) == 7
    assert [
        child["action_id"] for child in frame["d4_verification_children"]
    ] == parent_plan["verification_child_ids"]
    assert all(
        child["metrics"] == EXPECTED_METRICS
        and child["equals_primary_metric_tuple"] is True
        and child["independent_sample"] is False
        for child in frame["d4_verification_children"]
    )
    assert parent_receipt["parent_summary"]["equal_frame_mean_metrics"] == (
        EXPECTED_METRICS
    )
    assert parent_receipt["parent_summary"]["inference_performed"] is False
    assert parent_receipt["parent_summary"]["null_center_computed"] is False
    assert all(value is False for value in receipt["claim_boundary"].values())


def test_independent_verifier_reconstructs_every_binding(
    pipeline_bytes: tuple[bytes, bytes],
) -> None:
    result = verifier.verify_pipeline_bytes(*pipeline_bytes)
    assert result["status"] == "pass"
    assert result["verified_parent_count"] == 1
    assert result["verified_frame_count"] == 1
    assert result["verified_d4_action_count"] == 8
    assert result["verified_metric_tuple"] == EXPECTED_METRICS
    assert result["producer_imported"] is False
    assert result["chemistry_contract_imported"] is False
    assert result["c0_imported"] is False
    assert result["compiler_imported"] is False
    assert result["real_activation"] is False
    body = dict(result)
    digest = body.pop("verification_sha256")
    assert digest == hashlib.sha256(_canonical_bytes(body)).hexdigest()


@pytest.mark.parametrize(
    ("artifact", "mutation"),
    (
        ("plan", "unknown"),
        ("plan", "parent-id"),
        ("plan", "frame-order"),
        ("plan", "activation"),
        ("plan", "claim"),
        ("receipt", "unknown"),
        ("receipt", "plan-hash"),
        ("receipt", "graph-hash"),
        ("receipt", "metric"),
        ("receipt", "d4-action"),
        ("receipt", "activation"),
        ("receipt", "claim"),
    ),
)
def test_independent_verifier_rejects_canonical_mutations(
    pipeline: tuple[dict[str, object], dict[str, object]],
    artifact: str,
    mutation: str,
) -> None:
    plan = copy.deepcopy(pipeline[0])
    receipt = copy.deepcopy(pipeline[1])
    target = plan if artifact == "plan" else receipt
    if mutation == "unknown":
        target["unknown"] = False
    elif mutation == "parent-id":
        plan["ordered_parents"][0]["parent_id"] += "-mutated"
    elif mutation == "frame-order":
        plan["ordered_parents"][0]["ordered_frame_slots"][0][
            "frame_index"
        ] = 1
    elif mutation == "plan-hash":
        receipt["parent_lift_plan_sha256"] = "0" * 64
    elif mutation == "graph-hash":
        receipt["ordered_parent_receipts"][0]["ordered_frame_receipts"][0][
            "logical_demand_graph_sha256"
        ] = "0" * 64
    elif mutation == "metric":
        receipt["ordered_parent_receipts"][0]["ordered_frame_receipts"][0][
            "suffix_edge_sum"
        ] += 1
    elif mutation == "d4-action":
        receipt["ordered_parent_receipts"][0]["ordered_frame_receipts"][0][
            "d4_verification_children"
        ][0]["action_id"] = "mirror-y"
    elif mutation == "activation":
        target["activation_required_parameters"][
            "graph_null_replicate_count"
        ] = 1
    elif mutation == "claim":
        target["claim_boundary"]["evidence_eligible"] = True
    else:
        raise AssertionError("unknown mutation")
    with pytest.raises(verifier.SyntheticOccurrenceVerificationV1Error):
        verifier.verify_pipeline_bytes(
            _canonical_bytes(plan),
            _canonical_bytes(receipt),
        )


def test_duplicate_keys_floats_and_noncanonical_bytes_are_rejected(
    pipeline_bytes: tuple[bytes, bytes],
) -> None:
    plan_raw, receipt_raw = pipeline_bytes
    bad_pairs = (
        (b'{"schema":1,"schema":2}', receipt_raw, "duplicate"),
        (b'{"schema":1.5}', receipt_raw, "floating-point"),
        (plan_raw + b"\n", receipt_raw, "not exact canonical"),
        (plan_raw, b" " + receipt_raw, "not exact canonical"),
    )
    for bad_plan, bad_receipt, message in bad_pairs:
        with pytest.raises(
            verifier.SyntheticOccurrenceVerificationV1Error,
            match=message,
        ):
            verifier.verify_pipeline_bytes(bad_plan, bad_receipt)


def test_builder_and_verifier_refuse_real_activation(
    pipeline_bytes: tuple[bytes, bytes],
) -> None:
    with pytest.raises(Exception, match="real activation"):
        builder.build_synthetic_pipeline_v1(request_real_activation=True)
    with pytest.raises(
        verifier.SyntheticOccurrenceVerificationV1Error,
        match="real activation",
    ):
        verifier.verify_pipeline_bytes(
            *pipeline_bytes,
            request_real_activation=True,
        )


def _run_builder(
    directory: Path,
    *,
    hashseed: str,
) -> tuple[bytes, bytes]:
    directory.mkdir()
    plan_path = directory / "plan.json"
    receipt_path = directory / "receipt.json"
    environment = dict(os.environ)
    environment["PYTHONHASHSEED"] = hashseed
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            str(BUILDER_PATH),
            "--plan-output",
            str(plan_path),
            "--receipt-output",
            str(receipt_path),
        ],
        cwd=ROOT,
        env=environment,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.stderr == ""
    summary = json.loads(completed.stdout)
    plan_raw = plan_path.read_bytes()
    receipt_raw = receipt_path.read_bytes()
    assert summary["plan_sha256"] == hashlib.sha256(plan_raw).hexdigest()
    assert summary["receipt_sha256"] == hashlib.sha256(receipt_raw).hexdigest()
    return plan_raw, receipt_raw


def test_cli_is_hashseed_invariant_and_independently_verifiable(
    tmp_path: Path,
) -> None:
    first = _run_builder(tmp_path / "seed-1", hashseed="1")
    second = _run_builder(tmp_path / "seed-99991", hashseed="99991")
    assert first == second
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            str(VERIFIER_PATH),
            "--plan",
            str(tmp_path / "seed-1" / "plan.json"),
            "--receipt",
            str(tmp_path / "seed-1" / "receipt.json"),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.stderr == ""
    verification = json.loads(completed.stdout)
    assert verification["status"] == "pass"
    assert completed.stdout == _canonical_bytes(verification).decode("ascii")


def test_real_activation_cli_creates_no_outputs(tmp_path: Path) -> None:
    plan_path = tmp_path / "forbidden-plan.json"
    receipt_path = tmp_path / "forbidden-receipt.json"
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            str(BUILDER_PATH),
            "--plan-output",
            str(plan_path),
            "--receipt-output",
            str(receipt_path),
            "--request-real-activation",
        ],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert completed.returncode == 1
    assert "real activation" in completed.stderr
    assert not plan_path.exists()
    assert not receipt_path.exists()


def test_independent_verifier_has_no_forbidden_imports() -> None:
    source = VERIFIER_PATH.read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports: set[str] = set()
    dynamic_import_calls: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.add(node.module or "")
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in {"__import__", "eval", "exec"}
        ):
            dynamic_import_calls.append(node.func.id)
    assert imports <= {
        "__future__",
        "argparse",
        "hashlib",
        "json",
        "math",
        "os",
        "pathlib",
        "stat",
        "sys",
        "typing",
    }
    assert not dynamic_import_calls
    assert "importlib" not in imports
    assert all(not name.startswith("waferqeq") for name in imports)
