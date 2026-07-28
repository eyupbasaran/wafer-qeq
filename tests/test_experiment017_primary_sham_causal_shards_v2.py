"""Adversarial tests for the privacy-refrozen Experiment 017 v2 shard validator."""

from __future__ import annotations

import ast
import copy
import hashlib
from pathlib import Path
import shutil
from types import SimpleNamespace
from typing import Any

import pytest

from tools import (
    build_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_builder,
)
from tools import (
    verify_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_verifier,
)
from tools import verify_experiment017_primary_sham_causal_shards_v2 as validator


ROOT = Path(__file__).resolve().parents[1]


def _known_private_source_paths() -> frozenset[str]:
    return frozenset(
        {
            "docs/hardware/" + "EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md",
            "docs/paper/"
            + "EXPERIMENT017_PRIMARY_SHAM_CAUSAL_FOLLOWUP_ROADMAP_V1_"
            + "2026-07-27.md",
            "experiments/009_exact_schedule_oracle/evidence/"
            + "m4-fixed-tree-19/controller.json",
            "experiments/017_a2_critical_pair_development/"
            + "hardware_contract_closure_plan_"
            + "v1.json",
            "experiments/017_a2_critical_pair_development/"
            + "primary_sham_causal_followup_protocol_"
            + "v1.json",
            "tools/build_experiment017_primary_sham_causal_followup_protocol_"
            + "v1.py",
            "tools/verify_experiment017_primary_sham_causal_followup_protocol_"
            + "v1.py",
        }
    )


def _disclosure_bytes() -> bytes:
    record = protocol_verifier._expected_disclosure_record()
    envelope = {
        "record": record,
        "record_sha256": protocol_verifier.sha256_record(record),
        "record_sha256_scope": protocol_verifier.ENVELOPE_SCOPE,
    }
    raw = protocol_verifier.canonical_json_bytes(envelope) + b"\n"
    assert hashlib.sha256(raw).hexdigest() == protocol_builder.DISCLOSURE_FILE_SHA256
    return raw


def _copy_public_support_inputs(root: Path) -> None:
    for relative in (
        protocol_builder.MANIFEST_RELATIVE_PATH,
        protocol_builder.ANALYSIS_RELATIVE_PATH,
        protocol_builder.CUSTODY_RELATIVE_PATH,
        protocol_builder.EXECUTION_POLICY_RELATIVE_PATH,
    ):
        source = ROOT.joinpath(*relative.parts)
        target = root.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    disclosure = root.joinpath(*protocol_builder.DISCLOSURE_RELATIVE_PATH.parts)
    disclosure.parent.mkdir(parents=True, exist_ok=True)
    disclosure.write_bytes(_disclosure_bytes())


@pytest.fixture(scope="module")
def isolated_protocol_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("experiment017-shard-v2-layout").resolve()
    _copy_public_support_inputs(root)
    raw = protocol_builder.build_protocol_candidate_bytes(
        protocol_builder.ProtocolBuildLayout(root=root)
    )
    protocol = root.joinpath(*protocol_builder.OUTPUT_RELATIVE_PATH.parts)
    protocol.parent.mkdir(parents=True, exist_ok=True)
    protocol.write_bytes(raw)
    return root


@pytest.fixture(scope="module")
def catalog(isolated_protocol_root: Path) -> validator.FrozenCellCatalog:
    patch = pytest.MonkeyPatch()
    try:
        patch.setattr(
            validator,
            "PROTOCOL_PATH",
            isolated_protocol_root.joinpath(
                *protocol_builder.OUTPUT_RELATIVE_PATH.parts
            ),
        )
        patch.setattr(
            validator,
            "MANIFEST_PATH",
            isolated_protocol_root.joinpath(
                *protocol_builder.MANIFEST_RELATIVE_PATH.parts
            ),
        )
        return validator.load_frozen_cell_catalog()
    finally:
        patch.undo()


def _closure(tag: str = "fixture") -> dict[str, Any]:
    files = [
        {
            "byte_count": 6012,
            "path": validator.DISCLOSURE_RELATIVE_PATH,
            "sha256": validator.DISCLOSURE_FILE_SHA256,
        },
        {
            "byte_count": len(tag),
            "path": f"tests/{tag}.txt",
            "sha256": validator.sha256_record({"tag": tag}),
        },
    ]
    runtime = {
        "implementation": "synthetic-test-only",
        "platform": "outcome-free",
        "version": 1,
    }
    payload = {"files": files, "runtime_environment": runtime}
    return {
        "closure_sha256": validator.sha256_record(payload),
        "closure_sha256_scope": (validator.EXECUTION_SOURCE_CLOSURE_SHA256_SCOPE),
        "file_count": len(files),
        "files": files,
        "runtime_environment": runtime,
    }


def _failure(phase: str) -> dict[str, str]:
    return {
        "exception_message": "deterministic synthetic retained failure",
        "exception_type": "builtins.RuntimeError",
        "phase": phase,
    }


def _restricted_retained_failure() -> dict[str, Any]:
    stages = {stage: "not-attempted" for stage in validator.S_STAGE_ORDER}
    stages[validator.S_STAGE_ORDER[0]] = "passed"
    stages[validator.S_STAGE_ORDER[1]] = "passed"
    stages[validator.S_STAGE_ORDER[2]] = "failed"
    return {
        "all_stages_passed": False,
        "cap_status": None,
        "failures": [_failure(validator.S_STAGE_ORDER[2])],
        "fixed_tree_result": None,
        "fixed_tree_result_sha256": None,
        "objective": None,
        "objective_sha256": None,
        "schedule": None,
        "schedule_sha256": None,
        "stage_statuses": stages,
        "status": "failed",
    }


def _legacy_retained_failure() -> dict[str, Any]:
    stages = {stage: "not-attempted" for stage in validator.OPTIMIZER_STAGE_ORDER}
    stages[validator.OPTIMIZER_STAGE_ORDER[0]] = "passed"
    stages[validator.OPTIMIZER_STAGE_ORDER[1]] = "passed"
    stages[validator.OPTIMIZER_STAGE_ORDER[2]] = "failed"
    return {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [_failure(validator.OPTIMIZER_STAGE_ORDER[2])],
        "final_schedule": None,
        "final_schedule_sha256": None,
        "optimizer": None,
        "stage_statuses": stages,
        "status": "failed",
    }


def _masked_retained_failure(
    *,
    cell: dict[str, Any],
    closure: dict[str, Any],
) -> dict[str, Any]:
    stages = {stage: "not-attempted" for stage in validator.M_STAGE_ORDER}
    stages[validator.M_STAGE_ORDER[0]] = "passed"
    stages[validator.M_STAGE_ORDER[1]] = "passed"
    stages[validator.M_STAGE_ORDER[2]] = "failed"
    spec = validator._masked_spec_from_cell(
        cell,
        execution_source_closure_sha256=closure["closure_sha256"],
        gate_identity_sha256=validator.MASKED_GATE_IDENTITY_SHA256,
    )
    optimizer = {
        "budget_censored": False,
        "candidate_attempt_count": None,
        "candidate_solve_count": None,
        "censor_reason": None,
        "descent_step_count": None,
        "final_state": None,
        "gate_audit_sha256": None,
        "gate_identity_sha256": validator.MASKED_GATE_IDENTITY_SHA256,
        "masked_spec": spec,
        "masked_spec_sha256": validator.sha256_record(spec),
        "result": None,
        "result_sha256": None,
        "stop_reason": None,
        "trial_disposition_counts": None,
        "trial_solver_status_counts": None,
    }
    return {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [_failure(validator.M_STAGE_ORDER[2])],
        "final_schedule": None,
        "final_schedule_sha256": None,
        "optimizer": optimizer,
        "stage_statuses": stages,
        "status": "failed",
    }


def _outcome(
    design_id: str,
    *,
    cell: dict[str, Any],
    closure: dict[str, Any],
) -> dict[str, Any]:
    if design_id == validator.DESIGN_S:
        return _restricted_retained_failure()
    if design_id == validator.DESIGN_M:
        return _masked_retained_failure(cell=cell, closure=closure)
    return _legacy_retained_failure()


def _envelope(
    catalog: validator.FrozenCellCatalog,
    design_id: str,
    ordinal: int,
    *,
    closure: dict[str, Any] | None = None,
) -> dict[str, Any]:
    execution_closure = copy.deepcopy(closure if closure is not None else _closure())
    cell = catalog.expected_cell(design_id, ordinal)
    record = {
        "claim_boundary": copy.deepcopy(validator.CLAIM_BOUNDARY),
        "design_id": design_id,
        "execution_plan_sha256": catalog.plan_sha256s[design_id],
        "execution_source_closure": execution_closure,
        "matrix_complete": False,
        "outcome": _outcome(design_id, cell=cell, closure=execution_closure),
        "pair_custody": copy.deepcopy(validator.PAIR_CUSTODY),
        "plan_cell": cell,
        "plan_cell_sha256": catalog.cell_sha256s[design_id][ordinal],
        "protocol_design_key": validator.PROTOCOL_DESIGN_KEY[design_id],
        "protocol_file_sha256": validator.PROTOCOL_FILE_SHA256,
        "protocol_sha256": validator.PROTOCOL_SHA256,
        "protocol_verification_file_sha256": (validator.PROTOCOL_RECEIPT_FILE_SHA256),
        "schema": validator.SHARD_SCHEMA,
        "self_hash_security_scope": "integrity-not-authenticity-v1",
        "version": validator.VERSION,
    }
    return {
        "record": record,
        "record_sha256": validator.sha256_record(record),
        "record_sha256_scope": ("sha256-of-canonical-ascii-json-of-record-field-v1"),
    }


def _rehash(envelope: dict[str, Any]) -> bytes:
    envelope["record_sha256"] = validator.sha256_record(envelope["record"])
    return validator.canonical_json_bytes(envelope) + b"\n"


@pytest.mark.parametrize("design_id", validator.DESIGN_ORDER)
def test_synthetic_runner_shaped_retained_failures_validate(
    catalog: validator.FrozenCellCatalog,
    design_id: str,
) -> None:
    closure = _closure(design_id[:1])
    envelope = _envelope(catalog, design_id, 0, closure=closure)
    raw = validator.canonical_json_bytes(envelope) + b"\n"

    observed = validator.validate_shard_bytes(
        raw,
        design_id=design_id,
        ordinal=0,
        expected_execution_source_closure=closure,
        catalog=catalog,
    )

    assert observed == envelope
    assert observed["record"]["schema"] == validator.SHARD_SCHEMA
    assert observed["record"]["version"] == validator.VERSION
    assert observed["record_sha256"] == validator.sha256_record(observed["record"])
    assert observed["record_sha256_scope"] == (
        "sha256-of-canonical-ascii-json-of-record-field-v1"
    )


def test_frozen_catalog_has_exact_ordered_denominators(
    catalog: validator.FrozenCellCatalog,
) -> None:
    assert tuple(catalog.cell_sha256s) == validator.DESIGN_ORDER
    assert [len(catalog.cell_sha256s[item]) for item in validator.DESIGN_ORDER] == [
        1120,
        1120,
        560,
        560,
    ]
    for design_id in validator.DESIGN_ORDER:
        assert catalog.expected_cell(design_id, 0)["ordinal"] == 0
        assert catalog.expected_cell(design_id, 1)["ordinal"] == 1
        assert catalog.expected_cell(design_id, 0) != catalog.expected_cell(
            design_id, 1
        )


def test_wrong_frozen_cell_is_rejected_after_canonical_rehash(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    envelope["record"]["plan_cell"] = catalog.expected_cell(validator.DESIGN_S, 1)
    envelope["record"]["plan_cell_sha256"] = catalog.cell_sha256s[validator.DESIGN_S][1]

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_empty_stage_map_is_rejected_even_when_outer_hash_is_recomputed(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    envelope["record"]["outcome"]["stage_statuses"] = {}

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_arbitrary_s_tuple_and_claimed_completion_are_rejected(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    outcome = envelope["record"]["outcome"]
    arbitrary = {
        "canonical_state_hex": "00",
        "canonical_state_sha256": validator.sha256_bytes(b"\x00"),
        "launched_batches": 999,
        "maximum_directed_link_batches": 999,
        "occupied_epochs": 999,
        "payload_word_hops": 999,
        "schema": "waferqeq.a2-objective",
        "transit_resident_words": 999,
        "version": 1,
    }
    outcome["objective"] = arbitrary
    outcome["objective_sha256"] = validator.sha256_record(arbitrary)
    outcome["failures"] = []
    outcome["stage_statuses"] = {stage: "passed" for stage in validator.S_STAGE_ORDER}
    outcome["all_stages_passed"] = True
    outcome["status"] = "completed"

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


@pytest.mark.parametrize(
    "design_id",
    [validator.DESIGN_L, validator.DESIGN_L_NEW_SHAM],
)
def test_missing_l_result_certificate_and_lowering_are_not_completion(
    catalog: validator.FrozenCellCatalog,
    design_id: str,
) -> None:
    envelope = _envelope(catalog, design_id, 0)
    outcome = envelope["record"]["outcome"]
    outcome["failures"] = []
    outcome["stage_statuses"] = {
        stage: "passed" for stage in validator.OPTIMIZER_STAGE_ORDER
    }
    outcome["all_stages_passed"] = True
    outcome["status"] = "completed"

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=design_id,
            ordinal=0,
            catalog=catalog,
        )


def test_malformed_m_spec_is_rejected_after_all_available_rehashes(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_M, 0)
    optimizer = envelope["record"]["outcome"]["optimizer"]
    spec = optimizer["masked_spec"]
    spec["condition"] = "sham-S0" if spec["condition"] == "main-A0" else "main-A0"
    optimizer["masked_spec_sha256"] = validator.sha256_record(spec)

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_M,
            ordinal=0,
            catalog=catalog,
        )


def test_all_stages_passed_is_derived_not_trusted(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    envelope["record"]["outcome"]["all_stages_passed"] = True

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_execution_closure_must_match_campaign_closure(
    catalog: validator.FrozenCellCatalog,
) -> None:
    shard_closure = _closure("shard")
    expected_closure = _closure("campaign")
    envelope = _envelope(
        catalog,
        validator.DESIGN_L,
        0,
        closure=shard_closure,
    )

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            validator.canonical_json_bytes(envelope) + b"\n",
            design_id=validator.DESIGN_L,
            ordinal=0,
            expected_execution_source_closure=expected_closure,
            catalog=catalog,
        )


def test_bytes_api_rejects_noncanonical_or_missing_lf(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    canonical = validator.canonical_json_bytes(envelope)
    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            canonical,
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )
    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            canonical + b"\r\n",
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_execution_closure_rejects_complete_private_set_and_disclosure_drift() -> None:
    base = _closure("privacy-boundary")
    expected_private = _known_private_source_paths()
    assert validator.KNOWN_PRIVATE_SOURCE_PATHS == expected_private
    probes = expected_private | {
        "diagnostics/"
        + "experiment017-primary-sham-local-windows-"
        + "campaign-a-v1/raw.json",
        "alternate/primary_sham_causal_followup_protocol_" + "v1.json",
        "alternate/primary_sham_causal_followup_protocol_verification_" + "v1.json",
    }

    def rehash(closure: dict[str, Any]) -> None:
        closure["file_count"] = len(closure["files"])
        closure["closure_sha256"] = validator.sha256_record(
            {
                "files": closure["files"],
                "runtime_environment": closure["runtime_environment"],
            }
        )

    for path in sorted(probes):
        mutated = copy.deepcopy(base)
        mutated["files"].append({"byte_count": 1, "path": path, "sha256": "a" * 64})
        mutated["files"].sort(key=lambda item: item["path"])
        rehash(mutated)
        with pytest.raises(validator.CausalShardValidationError, match="private"):
            validator._validate_execution_closure(mutated, context="closure")

    missing = copy.deepcopy(base)
    missing["files"] = [
        item
        for item in missing["files"]
        if item["path"] != validator.DISCLOSURE_RELATIVE_PATH
    ]
    rehash(missing)
    with pytest.raises(validator.CausalShardValidationError, match="disclosure"):
        validator._validate_execution_closure(missing, context="closure")

    wrong_hash = copy.deepcopy(base)
    next(
        item
        for item in wrong_hash["files"]
        if item["path"] == validator.DISCLOSURE_RELATIVE_PATH
    )["sha256"] = "0" * 64
    rehash(wrong_hash)
    with pytest.raises(validator.CausalShardValidationError, match="disclosure"):
        validator._validate_execution_closure(wrong_hash, context="closure")


def test_read_pinned_json_rejects_path_identity_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "identity-drift.json"
    raw = b"{}\n"
    target.write_bytes(raw)
    path_type = type(target)
    original_lstat = path_type.lstat
    calls = 0

    def drifting_lstat(path: Path) -> Any:
        nonlocal calls
        observed = original_lstat(path)
        if path == target:
            calls += 1
            if calls >= 2:
                return SimpleNamespace(
                    st_dev=observed.st_dev,
                    st_ino=observed.st_ino + 1,
                    st_mode=observed.st_mode,
                    st_mtime_ns=observed.st_mtime_ns,
                    st_size=observed.st_size,
                )
        return observed

    monkeypatch.setattr(path_type, "lstat", drifting_lstat)
    with pytest.raises(
        validator.CausalShardValidationError,
        match="changed during catalog construction",
    ):
        validator._read_pinned_json(
            target,
            hashlib.sha256(raw).hexdigest(),
            context="identity-drift",
        )


def test_validator_imports_only_python_standard_library() -> None:
    source_path = Path(validator.__file__)
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.add(node.module.split(".", 1)[0])
    assert imports <= {
        "__future__",
        "collections",
        "dataclasses",
        "hashlib",
        "json",
        "os",
        "pathlib",
        "stat",
        "types",
        "typing",
    }


def _schedule_fixture(
    profile: dict[str, Any],
    *,
    width: int,
    height: int,
    terminals: list[int],
    edges: list[list[int]],
    epochs: list[int],
) -> dict[str, Any]:
    workload = {
        "demands": [
            {
                "payload_words": 1,
                "source_pe": 0,
                "terminal_pes": terminals,
                "value_id": 0,
            }
        ],
        "kind": "workload",
        "label": "standalone-validator-adversarial-fixture",
        "mesh": {"height": height, "width": width},
        "provenance": {"fixture": True},
        "schema": "waferqeq.wse-multicast-workload",
        "version": 1,
    }
    tree = {
        "edges": edges,
        "root_pe": 0,
        "terminal_pes": terminals,
        "value_id": 0,
    }
    batches = [
        {
            "epoch": epoch,
            "receiver_pe": receiver,
            "receive_resource": "recv0",
            "sender_pe": sender,
            "send_resource": "send0",
            "slot": 0,
            "value_ids": [0],
        }
        for (sender, receiver), epoch in zip(edges, epochs, strict=True)
    ]
    return {
        "abstract_profile_sha256": validator.sha256_record(profile),
        "algorithm": "standalone-validator-adversarial-fixture-v1",
        "batches": batches,
        "kind": "schedule",
        "provenance": {"fixture": True},
        "schema": "waferqeq.wse-multicast-schedule",
        "trees": [tree],
        "version": 1,
        "workload": workload,
        "workload_sha256": validator.sha256_record(workload),
    }


def _legacy_neighborhood(cell: dict[str, Any]) -> dict[str, Any]:
    context = cell["legacy_main_context"]
    max_values = context["max_values_per_move"]
    phases = ["incumbent-repack", "one-value-reroute"]
    if max_values == 2:
        phases.append("two-value-reroute")
    record = {
        "candidate_order": validator.CANDIDATE_NEIGHBORHOOD_ORDER,
        "max_values_per_move": max_values,
        "phase_order": phases,
        "schema": validator.CANDIDATE_NEIGHBORHOOD_SCHEMA,
        "selection_rule": validator.CANDIDATE_SELECTION_RULE,
        "tree_candidate_family_order": list(validator.TREE_CANDIDATE_FAMILIES),
        "version": 1,
    }
    assert (
        validator.sha256_record(record)
        == context["legacy_candidate_neighborhood_sha256"]
    )
    return record


def _minimal_legacy_result(
    cell: dict[str, Any],
    schedule: dict[str, Any],
    *,
    solver_result_sha256: str,
    bridge_from_frozen_initial: bool,
) -> dict[str, Any]:
    context = cell["legacy_main_context"]
    neighborhood = _legacy_neighborhood(cell)
    final_objective = validator._objective_from_schedule(schedule)
    initial_objective = copy.deepcopy(final_objective)
    disposition = "duplicate-state"
    steps: list[dict[str, Any]] = []
    if bridge_from_frozen_initial:
        initial_objective["occupied_epochs"] += 1
        disposition = "accepted"
    schedule_digest = validator.sha256_record(schedule)
    trial = {
        "attempt_index": 0,
        "candidate_identity": {
            "families": [] if not bridge_from_frozen_initial else ["fixture-family"],
            "value_ids": [] if not bridge_from_frozen_initial else [0],
        },
        "candidate_trees": schedule["trees"],
        "disposition": disposition,
        "family": "incumbent" if not bridge_from_frozen_initial else "fixture-family",
        "iteration": 0 if not bridge_from_frozen_initial else 1,
        "objective": final_objective,
        "phase": (
            "incumbent-repack"
            if not bridge_from_frozen_initial
            else "one-value-reroute"
        ),
        "schedule_sha256": schedule_digest,
        "secondary_family": None,
        "secondary_value_id": None,
        "solver_invoked": True,
        "solver_result_sha256": solver_result_sha256,
        "solver_status": "optimal",
        "trees_sha256": validator._fixed_tree_sha256(
            schedule["workload"], schedule["trees"]
        ),
        "value_id": None if not bridge_from_frozen_initial else 0,
    }
    if bridge_from_frozen_initial:
        steps.append(
            {
                "accepted_attempt_index": 0,
                "after_objective": final_objective,
                "after_schedule_sha256": schedule_digest,
                "before_objective": initial_objective,
                "before_schedule_sha256": context["initial_schedule_sha256"],
                "iteration": 1,
            }
        )
    return {
        "candidate_neighborhood": neighborhood,
        "candidate_neighborhood_sha256": validator.sha256_record(neighborhood),
        "candidate_solve_count": 1,
        "claim_boundary": {
            "all_pair_local_optimality": False,
            "all_tree_local_optimality": False,
            "deterministic_fixed_portfolio_only": True,
            "global_joint_optimality": False,
            "one_value_portfolio_is_exact_prefix": True,
            "two_value_cartesian_neighborhood": (context["max_values_per_move"] == 2),
        },
        "descent_steps": steps,
        "development_scope_sha256": context["development_scope_sha256"],
        "evidence_eligible": False,
        "final_objective": final_objective,
        "final_schedule_sha256": schedule_digest,
        "hard_caps": {
            "candidate_solve_cap": context["max_candidate_solves"],
            "fixed_tree_exhaustive": dict(validator.FIXED_TREE_LIMITS),
            "max_values_per_move": context["max_values_per_move"],
            "strict_descent_step_cap": context["max_descent_steps"],
        },
        "initial_objective": initial_objective,
        "initial_schedule_sha256": context["initial_schedule_sha256"],
        "scope": validator.A2_DEVELOPMENT_SCOPE,
        "stop_reason": "candidate-portfolio-local-optimum",
        "trials": [trial],
    }


@pytest.fixture(scope="module")
def frozen_l_initial_schedule(
    catalog: validator.FrozenCellCatalog,
) -> tuple[dict[str, Any], dict[str, Any], Any, Any]:
    # Production reconstruction is used only to obtain an authentic frozen
    # schedule fixture. The validator itself remains stdlib-only and imports no
    # runner, solver, or optimizer module.
    from tools import run_experiment017_primary_sham_causal_followups_v2 as runner

    cell = catalog.expected_cell(validator.DESIGN_L, 0)
    registered = {
        item["member_id"]: item
        for item in runner.primary.base.CONTRACT.REGISTRY["members"]
    }[cell["member_id"]]
    profile, solved, _objective = runner.primary.base._solve_initial(
        registered,
        payload_words=cell["payload_words"],
        capacity_factor=cell["capacity_factor"],
    )
    assert solved.status == "optimal" and solved.schedule is not None
    schedule = runner.schedule_record(solved.schedule)
    assert (
        validator.sha256_record(schedule)
        == cell["legacy_main_context"]["initial_schedule_sha256"]
    )
    validator._validate_schedule_record(
        schedule,
        expected_sha256=validator.sha256_record(schedule),
        expected_profile=validator._abstract_profile_record_from_cell(cell),
        context="authentic frozen L fixture",
    )
    return cell, schedule, profile, solved.schedule


def test_self_rehashed_capped_s_result_cannot_substitute_profile(
    catalog: validator.FrozenCellCatalog,
) -> None:
    cell = catalog.expected_cell(validator.DESIGN_S, 0)
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    forged_profile = validator._abstract_profile_record_from_cell(cell)
    forged_profile["profile_id"] += "-forged"
    result = {
        "capped_reason": "synthetic cap",
        "claim_boundary": copy.deepcopy(validator._FIXED_CLAIM_BOUNDARY),
        "expanded_layer_state_count": 0,
        "explored_layer_state_count": 0,
        "frontier_state_counts": [],
        "full_fixed_tree_a2_objective_oracle": True,
        "generated_epoch_action_combination_count": 0,
        "inputs": {
            "abstract_profile_sha256": validator.sha256_record(forged_profile),
            "trees_sha256": cell["sham_fixed_tree_sha256"],
            "workload_sha256": cell["workload_sha256"],
        },
        "objective": (
            "min-epochs-then-total-batches-then-maximum-directed-link-batches-"
            "then-exact-semantic-state-bytes-v1"
        ),
        "optimal_batch_count": None,
        "optimal_epoch_count": None,
        "optimal_maximum_directed_link_batches": None,
        "proof_method": (
            "complete-layered-fixed-tree-event-and-directed-link-vector-"
            "dynamic-programming-v2"
        ),
        "schedule_sha256": None,
        "scope": (
            "complete-fixed-tree-event-state-enumeration-under-abstract-profile-v1"
        ),
        "status": "capped",
        "witness_selection": (
            "minimum-total-batches-then-minimum-maximum-directed-link-batches-"
            "then-exact-a2-semantic-state-bytes-v2"
        ),
    }
    outcome = envelope["record"]["outcome"]
    outcome.update(
        {
            "all_stages_passed": False,
            "cap_status": {
                "capped": True,
                "capped_reason": "synthetic cap",
                "solver_status": "capped",
            },
            "failures": [_failure(validator.S_STAGE_ORDER[3])],
            "fixed_tree_result": result,
            "fixed_tree_result_sha256": validator.sha256_record(result),
            "objective": None,
            "objective_sha256": None,
            "schedule": None,
            "schedule_sha256": None,
            "stage_statuses": {
                validator.S_STAGE_ORDER[0]: "passed",
                validator.S_STAGE_ORDER[1]: "passed",
                validator.S_STAGE_ORDER[2]: "passed",
                validator.S_STAGE_ORDER[3]: "failed",
                validator.S_STAGE_ORDER[4]: "not-attempted",
            },
            "status": "censored",
        }
    )

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_self_rehashed_l_result_cannot_substitute_workload_or_profile(
    catalog: validator.FrozenCellCatalog,
) -> None:
    cell = catalog.expected_cell(validator.DESIGN_L, 0)
    forged_profile = validator._abstract_profile_record_from_cell(cell)
    forged_profile["profile_id"] += "-foreign"
    schedule = _schedule_fixture(
        forged_profile,
        width=2,
        height=1,
        terminals=[0, 1],
        edges=[[0, 1]],
        epochs=[0],
    )
    result = _minimal_legacy_result(
        cell,
        schedule,
        solver_result_sha256="a" * 64,
        bridge_from_frozen_initial=True,
    )
    envelope = _envelope(catalog, validator.DESIGN_L, 0)
    stages = {
        validator.OPTIMIZER_STAGE_ORDER[0]: "passed",
        validator.OPTIMIZER_STAGE_ORDER[1]: "passed",
        validator.OPTIMIZER_STAGE_ORDER[2]: "passed",
        validator.OPTIMIZER_STAGE_ORDER[3]: "failed",
        validator.OPTIMIZER_STAGE_ORDER[4]: "failed",
        validator.OPTIMIZER_STAGE_ORDER[5]: "not-attempted",
    }
    envelope["record"]["outcome"] = {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [
            _failure(validator.OPTIMIZER_STAGE_ORDER[3]),
            _failure(validator.OPTIMIZER_STAGE_ORDER[4]),
        ],
        "final_schedule": schedule,
        "final_schedule_sha256": validator.sha256_record(schedule),
        "optimizer": {
            "budget_censored": False,
            "candidate_attempt_count": 1,
            "candidate_solve_count": 1,
            "result": result,
            "result_sha256": validator.sha256_record(result),
            "stop_reason": "candidate-portfolio-local-optimum",
            "trial_disposition_counts": {"accepted": 1},
            "trial_solver_status_counts": {"optimal": 1},
        },
        "stage_statuses": stages,
        "status": "failed",
    }

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_L,
            ordinal=0,
            catalog=catalog,
        )


@pytest.mark.parametrize(
    ("width", "height", "terminals", "edges", "epochs"),
    [
        (2, 1, [0, 1], [[0, 2], [2, 1]], [0, 1]),
        (3, 1, [0, 2], [[0, 2]], [0]),
        (3, 1, [0, 2], [[0, 1], [1, 2]], [0, 0]),
        (2, 2, [0, 1, 2], [[0, 1], [0, 2]], [0, 0]),
    ],
    ids=[
        "out-of-mesh-transit",
        "non-neighbor-link",
        "same-epoch-forwarding",
        "sender-resource-capacity-collision",
    ],
)
def test_schedule_semantic_counterexamples_are_rejected(
    catalog: validator.FrozenCellCatalog,
    width: int,
    height: int,
    terminals: list[int],
    edges: list[list[int]],
    epochs: list[int],
) -> None:
    profile = validator._abstract_profile_record_from_cell(
        catalog.expected_cell(validator.DESIGN_S, 0)
    )
    schedule = _schedule_fixture(
        profile,
        width=width,
        height=height,
        terminals=terminals,
        edges=edges,
        epochs=epochs,
    )
    with pytest.raises(validator.CausalShardValidationError):
        validator._validate_schedule_record(
            schedule,
            expected_sha256=validator.sha256_record(schedule),
            expected_profile=profile,
            context="semantic counterexample",
        )


def test_empty_provenance_device_lowering_is_rejected(
    frozen_l_initial_schedule: tuple[dict[str, Any], dict[str, Any], Any, Any],
) -> None:
    _cell, schedule, _profile, _schedule_ir = frozen_l_initial_schedule
    operation_ids: list[str] = []
    device = {
        "active_operation_ids": operation_ids,
        "active_set_policy_id": "all-active-v1",
        "active_set_sha256": validator._operation_set_sha256(
            "all-active-v1", operation_ids
        ),
        "backend_algorithm": "structural-uniform-route-fixture-v1",
        "descriptor_layout_version": "opaque-32-byte-fixture-v0",
        "device_profile_sha256": "0" * 64,
        "envelope_operation_ids": operation_ids,
        "envelope_policy_id": "exact-operation-ledger-v1",
        "envelope_sha256": validator._operation_set_sha256(
            "exact-operation-ledger-v1", operation_ids
        ),
        "image_contract_sha256": "1" * 64,
        "kind": "device-schedule",
        "logical_schedule_sha256": validator.sha256_record(schedule),
        "operations": [],
        "provenance_digests": [],
        "schema": "waferqeq.wse-device-schedule",
        "storage_allocations": [],
        "terminal_slots": [],
        "version": 2,
        "workload_sha256": schedule["workload_sha256"],
    }
    lowering = {
        "device_schedule": device,
        "device_schedule_sha256": validator.sha256_record(device),
        "support_nonclaims": copy.deepcopy(
            validator.DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS
        ),
        "support_scope": validator.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE,
        "verification_report": None,
    }
    with pytest.raises(validator.CausalShardValidationError):
        validator._validate_device_structural_lowering(
            lowering,
            logical_schedule=schedule,
            expected_provenance={"execution-source-closure": "2" * 64},
            context="forged empty device lowering",
        )


def test_legacy_solver_digest_is_explicitly_custody_only(
    frozen_l_initial_schedule: tuple[dict[str, Any], dict[str, Any], Any, Any],
) -> None:
    cell, schedule, _profile, _schedule_ir = frozen_l_initial_schedule
    opaque_digest = "f" * 64
    result = _minimal_legacy_result(
        cell,
        schedule,
        solver_result_sha256=opaque_digest,
        bridge_from_frozen_initial=False,
    )

    validated, dispositions, statuses = validator._validate_legacy_result(
        result,
        design_id=validator.DESIGN_L,
        cell=cell,
        final_schedule=schedule,
        expected_sha256=validator.sha256_record(result),
    )

    assert validated["trials"][0]["solver_result_sha256"] == opaque_digest
    assert dispositions == {"duplicate-state": 1}
    assert statuses == {"optimal": 1}


def test_masked_candidate_identity_order_is_exact() -> None:
    assert validator._masked_expected_identities("II", move_arm="A1") == [
        {
            "family_id": validator.MASKED_ROLE0_FAMILY_ID,
            "from_state": "II",
            "phase": "one-value-reroute",
            "secondary_family_id": None,
            "to_state": "X0I1",
        },
        {
            "family_id": validator.MASKED_ROLE1_FAMILY_ID,
            "from_state": "II",
            "phase": "one-value-reroute",
            "secondary_family_id": None,
            "to_state": "I0A1",
        },
    ]
    assert validator._masked_expected_identities("II", move_arm="A2")[-1] == {
        "family_id": validator.MASKED_ROLE0_FAMILY_ID,
        "from_state": "II",
        "phase": "two-value-reroute",
        "secondary_family_id": validator.MASKED_ROLE1_FAMILY_ID,
        "to_state": "X0A1",
    }
    assert validator._masked_expected_identities("X0I1", move_arm="A2") == [
        {
            "family_id": validator.MASKED_ROLE1_FAMILY_ID,
            "from_state": "X0I1",
            "phase": "one-value-reroute",
            "secondary_family_id": None,
            "to_state": "X0A1",
        }
    ]


def _synthetic_plan(cells: list[dict[str, Any]]) -> dict[str, Any]:
    body = {
        "cell_count": len(cells),
        "cells": cells,
        "schema": "waferqeq.synthetic-phase3-plan",
        "version": validator.PLAN_VERSION,
    }
    return {**body, "plan_sha256": validator.sha256_record(body)}


def _synthetic_plan_cell(ordinal: int) -> dict[str, Any]:
    body = {"ordinal": ordinal, "payload": f"synthetic-{ordinal}"}
    return {**body, "cell_sha256": validator.sha256_record(body)}


def test_v2_artifact_and_nested_plan_versions_are_distinct(
    catalog: validator.FrozenCellCatalog,
) -> None:
    assert validator.VERSION == 2
    assert validator.PLAN_VERSION == 1
    assert validator.PROTOCOL_FILE_SHA256 == (
        "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
    )
    assert validator.PROTOCOL_SHA256 == (
        "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
    )
    assert catalog.plan_sha256s == validator.PLAN_SHA256


def test_v2_shard_version_is_bound_even_after_self_rehash(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    envelope["record"]["version"] = 1

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_duplicate_json_envelope_key_is_rejected_before_validation(
    catalog: validator.FrozenCellCatalog,
) -> None:
    raw = (
        validator.canonical_json_bytes(_envelope(catalog, validator.DESIGN_S, 0))
        + b"\n"
    )
    duplicated = raw.replace(b'{"record":', b'{"record":null,"record":', 1)
    assert duplicated != raw

    with pytest.raises(
        validator.CausalShardValidationError,
        match="duplicate JSON object key",
    ):
        validator.validate_shard_bytes(
            duplicated,
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


@pytest.mark.parametrize("mutation", ["reversed", "duplicate"])
def test_plan_order_and_duplicate_cells_fail_closed(mutation: str) -> None:
    cells = [_synthetic_plan_cell(0), _synthetic_plan_cell(1)]
    if mutation == "reversed":
        cells.reverse()
    else:
        cells[1] = copy.deepcopy(cells[0])
    plan = _synthetic_plan(cells)

    with pytest.raises(
        validator.CausalShardValidationError,
        match="frozen cell order",
    ):
        validator._verify_protocol_plan(
            plan,
            schema="waferqeq.synthetic-phase3-plan",
            count=2,
            plan_sha256=plan["plan_sha256"],
        )


def test_v2_validator_source_has_no_private_campaign_inputs_or_v1_import() -> None:
    source = Path(validator.__file__).read_text(encoding="utf-8")
    forbidden = (
        "primary_sham_causal_followup_protocol_" + "v1.json",
        "primary_sham_masked_execution_preflight_" + "v1.json",
        "experiment017-primary-sham-local-windows-campaign-a-" + "v1",
        "verify_experiment017_primary_sham_causal_shards_" + "v1",
        "AppData" + "/Local/Temp",
    )
    assert all(item not in source for item in forbidden)
    assert "MASKED_PREFLIGHT_PATH" not in source


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("execution_plan_sha256", "a" * 64),
        ("protocol_file_sha256", "b" * 64),
        ("protocol_sha256", "c" * 64),
        ("protocol_verification_file_sha256", "d" * 64),
        ("schema", "waferqeq.foreign-shard"),
        ("self_hash_security_scope", "authenticity-claimed"),
    ],
)
def test_self_rehashed_custody_or_plan_binding_tamper_is_rejected(
    catalog: validator.FrozenCellCatalog,
    field: str,
    replacement: str,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_M, 0)
    envelope["record"][field] = replacement

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_M,
            ordinal=0,
            catalog=catalog,
        )


@pytest.mark.parametrize("ordinal", [0, 559, 560, 1119])
def test_normalized_masked_template_matches_runner_v2_exactly(
    catalog: validator.FrozenCellCatalog,
    ordinal: int,
) -> None:
    from tools import run_experiment017_primary_sham_causal_followups_v2 as runner

    cell = catalog.expected_cell(validator.DESIGN_M, ordinal)
    spec = runner.adapt_frozen_masked_cell(
        cell=cell,
        protocol_file_sha256=validator.PROTOCOL_FILE_SHA256,
        protocol_sha256=validator.PROTOCOL_SHA256,
        masked_plan_sha256=validator.MASKED_PLAN_SHA256,
        execution_source_closure_sha256="9" * 64,
        gate_identity_sha256=validator.MASKED_GATE_IDENTITY_SHA256,
    )
    normalized = runner.masked_spec_record(spec)
    assert normalized.pop("execution_source_closure_sha256") == "9" * 64
    assert (
        validator.sha256_record(normalized)
        == (catalog.masked_spec_template_sha256s[ordinal])
    )


def test_execution_closure_scope_accepts_v2_and_rejects_v1(
    catalog: validator.FrozenCellCatalog,
) -> None:
    closure = _closure("scope-regression")
    envelope = _envelope(
        catalog,
        validator.DESIGN_S,
        0,
        closure=closure,
    )
    raw = validator.canonical_json_bytes(envelope) + b"\n"

    assert closure["closure_sha256_scope"] == (
        validator.EXECUTION_SOURCE_CLOSURE_SHA256_SCOPE
    )
    assert (
        validator.validate_shard_bytes(
            raw,
            design_id=validator.DESIGN_S,
            ordinal=0,
            expected_execution_source_closure=closure,
            catalog=catalog,
        )
        == envelope
    )

    envelope["record"]["execution_source_closure"]["closure_sha256_scope"] = (
        "sha256-of-canonical-causal-execution-source-files-and-runtime-environment-v1"
    )
    with pytest.raises(
        validator.CausalShardValidationError,
        match="causal execution source closure: self-binding changed",
    ):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )
