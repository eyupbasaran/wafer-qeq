from __future__ import annotations

from collections import Counter
from dataclasses import replace
import importlib.util
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "design.py"
)
SPEC = importlib.util.spec_from_file_location(
    "experiment017_design",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
design = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = design
SPEC.loader.exec_module(design)


def test_case_plan_counts_are_exact_and_development_only() -> None:
    plans = design.build_all_case_plans()
    namespace_counts = Counter(plan.namespace for plan in plans)

    assert len(plans) == 624
    assert namespace_counts == {
        design.CALIBRATION_NAMESPACE: 48,
        design.ORACLE_NAMESPACE: 384,
        design.SCALE_NAMESPACE: 192,
    }
    assert len({plan.case_id for plan in plans}) == len(plans)
    assert all(plan.cohort == "development" for plan in plans)
    assert all(plan.status == design.STATUS for plan in plans)
    assert all(plan.execution_status == "planned-unexecuted" for plan in plans)
    assert all(plan.activated is False for plan in plans)
    assert all(plan.evidence_eligible is False for plan in plans)


def test_oracle_metamorphic_cases_have_one_exact_parent_cluster() -> None:
    plans = design.build_case_plans(design.ORACLE_NAMESPACE)
    bases = {
        plan.case_id: plan for plan in plans if plan.variant == "base"
    }
    children = tuple(
        plan for plan in plans if plan.variant == "metamorphic"
    )

    assert len(bases) == 192
    assert len(children) == 192
    assert Counter(
        child.parent_case_id for child in children
    ) == {case_id: 1 for case_id in bases}
    assert all(
        child.parent_case_id in bases
        and child.cluster_id == child.parent_case_id
        and child.axes == bases[child.parent_case_id].axes
        and child.transform in design.TRANSFORMS
        for child in children
    )
    assert set(child.transform for child in children) == set(
        design.TRANSFORMS
    )


@pytest.mark.parametrize("namespace", design.NAMESPACES)
def test_all_axis_levels_belong_to_the_literal_namespace_table(
    namespace: str,
) -> None:
    allowed = design._axis_levels_for_namespace(namespace)
    plans = design.build_case_plans(namespace)

    assert all(
        tuple(plan.axis_mapping) == tuple(sorted(allowed))
        for plan in plans
    )
    for plan in plans:
        for field, value in plan.axes:
            assert value in allowed[field]


def test_design_and_case_hashes_are_deterministic_and_order_bound() -> None:
    first = design.build_all_case_plans()
    second = design.build_all_case_plans()

    assert first == second
    assert design.case_set_sha256(first) == design.case_set_sha256(second)
    assert design.design_manifest_record() == design.design_manifest_record()
    assert design.design_manifest_sha256() == (
        design.design_manifest_sha256()
    )
    assert design.case_set_sha256(reversed(first)) != (
        design.case_set_sha256(first)
    )


def test_manifest_separates_move_arity_from_selector_width() -> None:
    manifest = design.design_manifest_record()
    registry = manifest["method_registry_candidate"]

    assert manifest["case_count"] == 624
    assert registry["neighborhood_sizes_move_arity"] == [1, 2, 4, 8]
    assert registry["executed_move_arities"] == [1, 2]
    assert registry["critical_frontier_widths"] == [1, 2, 4, 8]
    assert registry["objective_order"] == list(design.OBJECTIVE_ORDER)
    assert manifest["generator_contract"] == {
        "counter": "sha256-length-prefixed-ascii-v1",
        "library_rng_used": False,
        "outcome_adaptive_generation": False,
        "parent_transform_clustered": True,
    }
    assert manifest["claim_boundary"] == {
        "case_plans_only": True,
        "workloads_generated": False,
        "optimizer_executed": False,
        "oracle_labels_computed": False,
        "validation_or_held_out_opened": False,
        "simulator_or_device_used": False,
    }


@pytest.mark.parametrize(
    ("field", "value", "match"),
    [
        ("cohort", "validation", "development boundary"),
        ("status", "activated", "development boundary"),
        ("execution_status", "complete", "development boundary"),
        ("activated", True, "development boundary"),
        ("evidence_eligible", True, "development boundary"),
        ("replicate", True, "nonnegative integer"),
        ("namespace", "unknown", "not registered"),
        ("motif", "unknown", "not registered"),
    ],
)
def test_case_plan_boundary_is_fail_closed(
    field: str,
    value: object,
    match: str,
) -> None:
    plan = design.build_case_plans(design.CALIBRATION_NAMESPACE)[0]
    with pytest.raises(design.DevelopmentDesignError, match=match):
        replace(plan, **{field: value})


def test_unknown_namespace_and_duplicate_case_set_fail_closed() -> None:
    with pytest.raises(
        design.DevelopmentDesignError,
        match="unknown development namespace",
    ):
        design.build_case_plans("dev-unknown-v1")

    plan = design.build_case_plans(design.CALIBRATION_NAMESPACE)[0]
    with pytest.raises(
        design.DevelopmentDesignError,
        match="repeats a case ID",
    ):
        design.case_set_record((plan, plan))


def test_design_source_has_no_library_rng_or_external_io() -> None:
    source = MODULE_PATH.read_text(encoding="utf-8")

    assert "import random" not in source
    assert "from random" not in source
    assert "requests" not in source
    assert "urllib" not in source
    assert "open(" not in source
    assert "write_text" not in source
    assert "write_bytes" not in source
