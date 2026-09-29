from __future__ import annotations

from collections import Counter
from dataclasses import replace
import importlib.util
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIR = (
    ROOT / "experiments" / "017_a2_critical_pair_development"
)
MODULE_PATH = EXPERIMENT_DIR / "design_v2.py"
TABLE_PATH = EXPERIMENT_DIR / "design_v2_tables.py"
SPEC = importlib.util.spec_from_file_location(
    "experiment017_design_v2",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
design = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = design
SPEC.loader.exec_module(design)


def _base_plans(namespace: str):
    return tuple(
        plan
        for plan in design.build_case_plans(namespace)
        if plan.variant == "base"
    )


def test_v2_counts_namespaces_and_development_boundary_are_exact() -> None:
    plans = design.build_all_case_plans()

    assert len(plans) == 672
    assert Counter(plan.namespace for plan in plans) == {
        design.CALIBRATION_NAMESPACE: 96,
        design.ORACLE_NAMESPACE: 384,
        design.SCALE_NAMESPACE: 192,
    }
    assert Counter(plan.variant for plan in plans) == {
        "base": 480,
        "metamorphic": 192,
    }
    assert len({plan.case_id for plan in plans}) == len(plans)
    assert all(plan.cohort == "development" for plan in plans)
    assert all(plan.status == design.STATUS for plan in plans)
    assert all(plan.execution_status == "planned-unexecuted" for plan in plans)
    assert all(plan.activated is False for plan in plans)
    assert all(plan.evidence_eligible is False for plan in plans)


@pytest.mark.parametrize(
    ("namespace", "replicates"),
    [
        (design.CALIBRATION_NAMESPACE, 12),
        (design.ORACLE_NAMESPACE, 24),
        (design.SCALE_NAMESPACE, 24),
    ],
)
def test_every_motif_uses_the_exact_unique_literal_row_count(
    namespace: str,
    replicates: int,
) -> None:
    plans = _base_plans(namespace)

    for motif in design.MOTIFS:
        motif_plans = tuple(
            plan for plan in plans if plan.motif == motif
        )
        assert len(motif_plans) == replicates
        assert len({plan.axes for plan in motif_plans}) == replicates
        assert tuple(plan.replicate for plan in motif_plans) == tuple(
            range(replicates)
        )


def test_structural_background_counts_are_realizable_and_hash_bound() -> None:
    plans = (
        *_base_plans(design.CALIBRATION_NAMESPACE),
        *_base_plans(design.ORACLE_NAMESPACE),
    )

    for plan in plans:
        axes = plan.axis_mapping
        if axes["value_count"] == 2:
            assert axes["background_load"] == "zero"
        assert (plan.background_value_count > 0) == (
            axes["background_load"] != "zero"
        )
        record = design.case_plan_record(plan)
        assert record["structural_value_counts"] == {
            "focal": 2,
            "nonfocal": axes["value_count"] - 2,
            "background": design.derive_background_value_count(
                axes["value_count"],
                axes["background_load"],
            ),
        }

    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="no realizable nonfocal",
    ):
        design.derive_background_value_count(2, "one-third")


def test_calibration_joint_counts_and_pairwise_floors_are_exact() -> None:
    audit = design.design_balance_audit_record(
        design.CALIBRATION_NAMESPACE
    )

    for motif_record in audit["motifs"]:
        projections = motif_record["pairwise"]["projections"]
        for projection in projections:
            cardinalities = {
                projection["first_level_count"],
                projection["second_level_count"],
            }
            if projection["structural_value_background_pair"]:
                minimum = 7
            elif cardinalities == {4}:
                minimum = 10
            elif cardinalities == {3, 4}:
                minimum = 9
            else:
                minimum = 8
            assert projection["observed_supported_cell_count"] >= minimum
        background_counts = {
            item["level"]: item["count"]
            for item in motif_record["marginals"]["background_load"]
        }
        assert background_counts == {
            "zero": 6,
            "one-third": 3,
            "two-thirds": 3,
        }
        assert motif_record["pairwise"][
            "axis_effect_inference_allowed"
        ] is False


@pytest.mark.parametrize(
    "namespace",
    [design.ORACLE_NAMESPACE, design.SCALE_NAMESPACE],
)
def test_oracle_and_scale_pass_full_pair_support_and_imbalance_gate(
    namespace: str,
) -> None:
    audit = design.design_balance_audit_record(namespace)

    for motif_record in audit["motifs"]:
        for projection in motif_record["pairwise"]["projections"]:
            assert projection["support_deficit"] == 0
            assert projection["maximum_product_marginal_deviation"] <= 1


def test_oracle_value_background_support_is_exactly_seven_cells() -> None:
    audit = design.design_balance_audit_record(design.ORACLE_NAMESPACE)

    for motif_record in audit["motifs"]:
        projection = next(
            item
            for item in motif_record["pairwise"]["projections"]
            if item["structural_value_background_pair"]
        )
        observed = {
            (cell["first"], cell["second"]): cell["count"]
            for cell in projection["cells"]
            if cell["count"]
        }
        if projection["first_field"] == "background_load":
            observed = {
                (value_count, background): count
                for (background, value_count), count in observed.items()
            }
        assert observed == {
            (2, "zero"): 8,
            (4, "zero"): 2,
            (4, "one-third"): 3,
            (4, "two-thirds"): 3,
            (8, "zero"): 2,
            (8, "one-third"): 3,
            (8, "two-thirds"): 3,
        }


def test_oracle_transforms_are_balanced_and_exactly_parent_bound() -> None:
    plans = design.build_case_plans(design.ORACLE_NAMESPACE)
    bases = {
        plan.case_id: plan for plan in plans if plan.variant == "base"
    }
    children = tuple(
        plan for plan in plans if plan.variant == "metamorphic"
    )

    assert len(bases) == len(children) == 192
    for motif in design.MOTIFS:
        assert Counter(
            child.transform
            for child in children
            if child.motif == motif
        ) == {transform: 8 for transform in design.TRANSFORMS}
    assert all(
        child.parent_case_id in bases
        and child.cluster_id == child.parent_case_id
        and child.axes == bases[child.parent_case_id].axes
        for child in children
    )


def test_literal_tables_audits_case_set_and_manifest_are_deterministic() -> None:
    first = design.build_all_case_plans()
    second = design.build_all_case_plans()

    assert first == second
    assert design.case_set_sha256(first) == (
        "2b320d2546817b34b6b939ebccf787df3b7db4c59b675a0bce5317639e517990"
    )
    assert design.case_set_sha256(second) == design.case_set_sha256(first)
    assert design.case_set_sha256(reversed(first)) != (
        design.case_set_sha256(first)
    )
    expected_table_hashes = {
        design.CALIBRATION_NAMESPACE: (
            "202f25745ec464039113713f1b222168eb596c1e6b8c264c2590138e3b0e9a3b"
        ),
        design.ORACLE_NAMESPACE: (
            "8e5f1ff4bf28873fe678b2f8af42a9b8a812709609f5f727de71eccfe61828f8"
        ),
        design.SCALE_NAMESPACE: (
            "7e90891a87592e02783e00500111485ea0bef1a5605ca0d05e6e236e665007a6"
        ),
    }
    expected_audit_hashes = {
        design.CALIBRATION_NAMESPACE: (
            "d51fc5d4a6799016c8244ed31095dc3a3002be7ceb4ed7913b1228b43ea595c2"
        ),
        design.ORACLE_NAMESPACE: (
            "385b1d56adf037d199860d4db7ac89b2e726f208632a215915ca9a36a0d1de7b"
        ),
        design.SCALE_NAMESPACE: (
            "a427b853a18520d415fc4124530989ad78cf4b6439aa6260419eaa8294d2ef20"
        ),
    }
    for namespace in design.NAMESPACES:
        assert design.literal_table_sha256(namespace) == (
            expected_table_hashes[namespace]
        )
        assert design.design_balance_audit_sha256(namespace) == (
            expected_audit_hashes[namespace]
        )
    assert design.design_manifest_record() == design.design_manifest_record()
    assert design.design_manifest_sha256() == (
        "5345dc3859a8db3241beac41037604fc758f97819c260760502842b957c84f29"
    )


def test_manifest_binds_v1_rejection_treatments_and_claim_boundaries() -> None:
    manifest = design.design_manifest_record()
    rejected = manifest["supersedes_by_version_not_mutation"]
    registry = manifest["method_registry_candidate"]

    assert rejected["v1_design_id"] == "A2-CP-DEV-v1"
    assert rejected["unrealizable_nonfocal_background_rows"] == {
        "dev-cal-v1": 10,
        "dev-oracle-v1-base": 48,
    }
    assert rejected["executed"] is False
    assert registry["neighborhood_sizes_move_arity"] == [1, 2, 4, 8]
    assert registry["executed_move_arities"] == [1, 2]
    assert registry["critical_frontier_widths"] == [1, 2, 4, 8]
    assert manifest["constraint_contract"][
        "value_count_2_implies_background_zero"
    ] is True
    assert manifest["constraint_contract"][
        "background_zero_implies_value_count_2"
    ] is False
    assert manifest["claim_boundary"][
        "calibration_axis_effect_inference_allowed"
    ] is False
    assert manifest["claim_boundary"]["workloads_generated"] is False
    assert manifest["claim_boundary"]["optimizer_executed"] is False
    assert manifest["claim_boundary"]["oracle_labels_computed"] is False
    assert manifest["claim_boundary"][
        "validation_or_held_out_opened"
    ] is False
    assert manifest["claim_boundary"]["simulator_or_device_used"] is False
    assert manifest["claim_boundary"]["artifacts_written"] is False


@pytest.mark.parametrize(
    ("field", "replacement", "match"),
    [
        ("case_id", "substituted", "cluster must equal"),
        ("cluster_id", "substituted", "cluster must equal"),
        ("replicate", 999, "outside"),
        ("cohort", "validation", "development boundary"),
        ("activated", True, "development boundary"),
        ("evidence_eligible", True, "development boundary"),
    ],
)
def test_v2_plan_boundary_rejects_identity_and_scope_substitution(
    field: str,
    replacement: object,
    match: str,
) -> None:
    plan = design.build_case_plans(design.CALIBRATION_NAMESPACE)[0]

    with pytest.raises(design.DevelopmentDesignV2Error, match=match):
        replace(plan, **{field: replacement})


def test_v2_plan_rejects_allowed_axis_and_transform_substitution() -> None:
    plan = design.build_case_plans(design.CALIBRATION_NAMESPACE)[0]
    changed_axes = dict(plan.axes)
    choices = design._axis_levels_for_namespace(plan.namespace)["mesh"]
    changed_axes["mesh"] = next(
        choice
        for choice in choices
        if choice != changed_axes["mesh"]
    )
    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="exact counter/table reconstruction",
    ):
        replace(plan, axes=tuple(sorted(changed_axes.items())))

    child = next(
        item
        for item in design.build_case_plans(design.ORACLE_NAMESPACE)
        if item.variant == "metamorphic"
    )
    changed_transform = next(
        transform
        for transform in design.TRANSFORMS
        if transform != child.transform
    )
    with pytest.raises(
        design.DevelopmentDesignV2Error,
        match="exact v2 reconstruction",
    ):
        replace(child, transform=changed_transform)


def test_v2_sources_have_no_rng_external_data_or_artifact_io() -> None:
    source = MODULE_PATH.read_text(encoding="utf-8")
    tables = TABLE_PATH.read_text(encoding="utf-8")
    combined = source + tables

    assert "import random" not in combined
    assert "from random" not in combined
    assert "requests" not in combined
    assert "urllib" not in combined
    assert "validation" not in tables
    assert "heldout" not in tables
    assert "write_text" not in combined
    assert "write_bytes" not in combined
