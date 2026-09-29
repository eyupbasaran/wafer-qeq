from __future__ import annotations

import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tools import experiment017_masked_plan_adapter_v1 as adapter
from tools.experiment017_masked_contract_v1 import (
    Experiment017MaskedContractError,
    candidate_order,
    masked_spec_record,
    masked_spec_sha256,
    sha256_record,
)


ROOT = Path(__file__).resolve().parents[1]
ADAPTER_PATH = ROOT / "tools/experiment017_masked_plan_adapter_v1.py"
PROTOCOL_PATH = (
    ROOT
    / "experiments/017_a2_critical_pair_development"
    / "primary_sham_causal_followup_protocol_v1.json"
)
DESIGN_ID = "masked_main_vs_sham_optimizer_intervention"
FAKE_EXECUTION_CLOSURE_SHA256 = hashlib.sha256(
    b"outcome-blind-adapter-test-execution-closure"
).hexdigest()
FAKE_GATE_IDENTITY_SHA256 = hashlib.sha256(
    b"outcome-blind-adapter-test-gate-identity"
).hexdigest()


def _protocol_inputs() -> tuple[
    dict[str, Any],
    dict[str, Any],
    str,
    str,
    str,
]:
    payload = PROTOCOL_PATH.read_bytes()
    wrapper = json.loads(payload)
    assert type(wrapper) is dict
    assert set(wrapper) == {
        "protocol",
        "protocol_sha256",
        "protocol_sha256_scope",
    }
    protocol = wrapper["protocol"]
    assert wrapper["protocol_sha256"] == sha256_record(protocol)
    plan = protocol["designs"][DESIGN_ID]
    plan_body = {key: value for key, value in plan.items() if key != "plan_sha256"}
    assert plan["plan_sha256"] == sha256_record(plan_body)
    return (
        wrapper,
        plan,
        hashlib.sha256(payload).hexdigest(),
        wrapper["protocol_sha256"],
        plan["plan_sha256"],
    )


def _adapt(
    cell: dict[str, Any],
    *,
    protocol_file_sha256: str | None = None,
    protocol_sha256: str | None = None,
    masked_plan_sha256: str | None = None,
) -> Any:
    (
        wrapper,
        plan,
        actual_file_sha256,
        actual_protocol_sha256,
        actual_plan_sha256,
    ) = _protocol_inputs()
    del wrapper, plan
    return adapter.adapt_frozen_masked_cell(
        cell=cell,
        protocol_file_sha256=(
            actual_file_sha256 if protocol_file_sha256 is None else protocol_file_sha256
        ),
        protocol_sha256=(
            actual_protocol_sha256 if protocol_sha256 is None else protocol_sha256
        ),
        masked_plan_sha256=(
            actual_plan_sha256 if masked_plan_sha256 is None else masked_plan_sha256
        ),
        execution_source_closure_sha256=(FAKE_EXECUTION_CLOSURE_SHA256),
        gate_identity_sha256=FAKE_GATE_IDENTITY_SHA256,
    )


def _rehash(cell: dict[str, Any]) -> None:
    context = cell["masked_context"]
    cell["masked_context_sha256"] = sha256_record(context)
    body = {key: value for key, value in cell.items() if key != "cell_sha256"}
    cell["cell_sha256"] = sha256_record(body)


def test_all_frozen_cells_map_outcome_blind_in_exact_order_and_quartets() -> None:
    (
        wrapper,
        plan,
        protocol_file_sha256,
        protocol_sha256,
        masked_plan_sha256,
    ) = _protocol_inputs()
    del wrapper
    cells = plan["cells"]
    assert plan["cell_count"] == adapter.FROZEN_MASKED_CELL_COUNT == 1_120
    assert [cell["ordinal"] for cell in cells] == list(range(1_120))

    specs = [
        adapter.adapt_frozen_masked_cell(
            cell=cell,
            protocol_file_sha256=protocol_file_sha256,
            protocol_sha256=protocol_sha256,
            masked_plan_sha256=masked_plan_sha256,
            execution_source_closure_sha256=(FAKE_EXECUTION_CLOSURE_SHA256),
            gate_identity_sha256=FAKE_GATE_IDENTITY_SHA256,
        )
        for cell in cells
    ]
    assert len(specs) == 1_120
    assert len({masked_spec_sha256(spec) for spec in specs}) == 1_120
    assert [spec.plan_cell_sha256 for spec in specs] == [
        cell["cell_sha256"] for cell in cells
    ]

    for offset in range(0, len(specs), 4):
        a1_main, a1_sham, a2_main, a2_sham = specs[offset : offset + 4]
        quartet = (a1_main, a1_sham, a2_main, a2_sham)
        assert [spec.move_arm for spec in quartet] == [
            "A1",
            "A1",
            "A2",
            "A2",
        ]
        assert [spec.condition for spec in quartet] == [
            "main-A0",
            "sham-S0",
            "main-A0",
            "sham-S0",
        ]

        for main, sham in ((a1_main, a1_sham), (a2_main, a2_sham)):
            assert main.role1_target_tree == sham.role1_target_tree
            assert main.role1_target_tree_sha256 == sham.role1_target_tree_sha256
            assert main.role0_target_tree != sham.role0_target_tree
            assert main.role0_target_tree_sha256 != sham.role0_target_tree_sha256
            assert main.workload_sha256 == sham.workload_sha256
            assert main.initial_schedule_sha256 == sham.initial_schedule_sha256
            assert main.initial_fixed_tree_sha256 == sham.initial_fixed_tree_sha256
            assert (
                main.initial_abstract_profile_sha256
                == sham.initial_abstract_profile_sha256
            )
            assert (
                masked_spec_record(main)["candidate_neighborhood"]["candidate_order"]
                == masked_spec_record(sham)["candidate_neighborhood"]["candidate_order"]
                == list(candidate_order(main.move_arm))
            )

        for main_arm, sham_arm in (
            (a1_main, a2_main),
            (a1_sham, a2_sham),
        ):
            assert main_arm.role0_target_tree == sham_arm.role0_target_tree
            assert main_arm.role1_target_tree == sham_arm.role1_target_tree
            assert main_arm.workload_sha256 == sham_arm.workload_sha256
            assert main_arm.initial_schedule_sha256 == sham_arm.initial_schedule_sha256

        assert all(
            spec.execution_source_closure_sha256 == FAKE_EXECUTION_CLOSURE_SHA256
            for spec in quartet
        )
        assert all(
            spec.gate_identity_sha256 == FAKE_GATE_IDENTITY_SHA256 for spec in quartet
        )


def test_adapter_static_import_and_call_surface_is_solver_free() -> None:
    syntax = ast.parse(ADAPTER_PATH.read_text(encoding="utf-8"))
    imported_modules: set[str] = set()
    for node in ast.walk(syntax):
        if isinstance(node, ast.Import):
            imported_modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_modules.add(node.module)

    project_imports = {
        module
        for module in imported_modules
        if module.startswith("tools.") or module.startswith("waferqeq_compiler.")
    }
    assert project_imports == {
        "tools.experiment017_masked_contract_v1",
        "waferqeq_compiler.ir",
    }
    forbidden_fragments = {
        "a2_joint_optimizer",
        "certif",
        "exact_fixed_tree",
        "masked_exact_gate",
        "masked_optimizer",
        "primary_sham_causal_followups",
        "protocol_builder",
        "run_experiment017",
    }
    assert not any(
        fragment in module
        for module in imported_modules
        for fragment in forbidden_fragments
    )

    called_names: list[str] = []
    for node in ast.walk(syntax):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        if isinstance(function, ast.Name):
            called_names.append(function.id)
        elif isinstance(function, ast.Attribute):
            called_names.append(function.attr)
    assert not any(
        fragment in name.casefold()
        for name in called_names
        for fragment in ("solve", "optimize", "certify", "execute", "run_cell")
    )


def test_rejects_stale_cell_and_context_self_hashes() -> None:
    _, plan, *_ = _protocol_inputs()
    stale_cell = deepcopy(plan["cells"][0])
    stale_cell["ordinal"] = 1
    with pytest.raises(
        Experiment017MaskedContractError,
        match="cell_sha256",
    ):
        _adapt(stale_cell)

    stale_context = deepcopy(plan["cells"][0])
    stale_context["masked_context"]["max_descent_steps"] = 7
    body = {key: value for key, value in stale_context.items() if key != "cell_sha256"}
    stale_context["cell_sha256"] = sha256_record(body)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="masked_context.*SHA-256",
    ):
        _adapt(stale_context)


@pytest.mark.parametrize(
    ("target", "key"),
    [
        ("cell", "unexpected_cell_field"),
        ("context", "unexpected_context_field"),
        ("tree", "unexpected_tree_field"),
        ("limits", "unexpected_limit_field"),
    ],
)
def test_rejects_rehashed_non_frozen_nested_key_sets(
    target: str,
    key: str,
) -> None:
    _, plan, *_ = _protocol_inputs()
    cell = deepcopy(plan["cells"][0])
    if target == "cell":
        cell[key] = 1
    elif target == "context":
        cell["masked_context"][key] = 1
    elif target == "tree":
        cell["masked_context"]["role0_candidate_tree"][key] = 1
        cell["masked_context"]["role0_candidate_tree_sha256"] = sha256_record(
            cell["masked_context"]["role0_candidate_tree"]
        )
    else:
        cell["masked_context"]["fixed_tree_solver_options"][key] = 1
    _rehash(cell)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="non-frozen key set",
    ):
        _adapt(cell)


def test_rejects_rehashed_index_arm_condition_cap_and_limit_drift() -> None:
    _, plan, *_ = _protocol_inputs()
    mutations = [
        ("ordinal", lambda cell: cell.__setitem__("ordinal", 1)),
        (
            "max_values_per_move",
            lambda cell: cell["masked_context"].__setitem__(
                "max_values_per_move",
                2,
            ),
        ),
        (
            "candidate_order",
            lambda cell: cell["masked_context"]["candidate_order"].__setitem__(
                1,
                "role0-S0",
            ),
        ),
        (
            "max_candidate_solves",
            lambda cell: cell["masked_context"].__setitem__(
                "max_candidate_solves",
                319,
            ),
        ),
        (
            "max_events",
            lambda cell: cell["masked_context"][
                "fixed_tree_solver_options"
            ].__setitem__("max_events", 15),
        ),
    ]
    for expected_message, mutate in mutations:
        cell = deepcopy(plan["cells"][0])
        mutate(cell)
        _rehash(cell)
        with pytest.raises(
            Experiment017MaskedContractError,
            match=expected_message,
        ):
            _adapt(cell)


def test_rejects_rehashed_tree_digest_and_value_id_drift() -> None:
    _, plan, *_ = _protocol_inputs()

    stale_tree_digest = deepcopy(plan["cells"][0])
    stale_tree_digest["masked_context"]["role0_candidate_tree"]["edges"].append([8, 7])
    _rehash(stale_tree_digest)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="retained SHA-256",
    ):
        _adapt(stale_tree_digest)

    wrong_value = deepcopy(plan["cells"][0])
    wrong_value["masked_context"]["role0_candidate_tree"]["value_id"] = 1
    wrong_value["masked_context"]["role0_candidate_tree_sha256"] = sha256_record(
        wrong_value["masked_context"]["role0_candidate_tree"],
    )
    _rehash(wrong_value)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="value_id must be exactly 0",
    ):
        _adapt(wrong_value)


@pytest.mark.parametrize(
    "field",
    [
        "protocol_file_sha256",
        "protocol_sha256",
        "masked_plan_sha256",
    ],
)
def test_rejects_non_digest_external_bindings(field: str) -> None:
    _, plan, *_ = _protocol_inputs()
    kwargs = {field: "not-a-sha256"}
    with pytest.raises(
        Experiment017MaskedContractError,
        match=field,
    ):
        _adapt(plan["cells"][0], **kwargs)
