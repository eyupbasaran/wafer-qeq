from __future__ import annotations

import math
from dataclasses import replace
from decimal import Decimal, localcontext

import pytest

from waferqeq_compiler.a2_analysis import (
    A2_METHOD_ID,
    A2_DECIMAL_CONTEXT,
    BOOTSTRAP_DOMAIN_PREFIX,
    BOOTSTRAP_SEED,
    A2AnalysisError,
    CaseKey,
    EvaluationDataset,
    GroupLogRatio,
    MethodOutcome,
    MissingIncumbentError,
    analyze_protocol_comparison,
    bootstrap_group_log_ratios,
    bootstrap_sample_index,
    canonical_decimal_text,
    compute_group_log_ratios,
    constant_comparator_map,
    envelope_comparator_map,
    select_validation_primary_control,
    select_whole_group_control_envelope,
)


CONTROLS = ("control-a", "control-b")
METHODS = tuple(sorted((A2_METHOD_ID, *CONTROLS)))
FAMILY_RANK = {"chemistry-derived": 0, "adversarial": 1}


def _case_order(case):
    return (FAMILY_RANK[case.family_id], case.group_id, case.case_id)


def _outcome_order(outcome):
    return (*_case_order(outcome.case), outcome.method_id)


def _decimal_log(value: str) -> Decimal:
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        return context.ln(Decimal(value))


def _cases(groups_per_family: int = 2, cases_per_group: int = 2):
    return tuple(
        sorted(
            (
                CaseKey(family, f"{family}-g{group}", f"c{case}")
                for family in ("chemistry-derived", "adversarial")
                for group in range(groups_per_family)
                for case in range(cases_per_group)
            ),
            key=_case_order,
        )
    )


def _dataset(
    *,
    cohort: str,
    groups_per_family: int = 2,
    cases_per_group: int = 2,
    epoch_fn=None,
):
    cases = _cases(groups_per_family, cases_per_group)
    if epoch_fn is None:

        def epoch_fn(case, method):
            del case
            return {
                A2_METHOD_ID: 8,
                "control-a": 10,
                "control-b": 12,
            }[method]

    outcomes = []
    for case in cases:
        for method_id in METHODS:
            epochs = epoch_fn(case, method_id)
            outcomes.append(
                MethodOutcome(
                    case=case,
                    method_id=method_id,
                    applicable=True,
                    status="verified",
                    occupied_epochs=epochs,
                )
            )
    return EvaluationDataset(
        cohort=cohort,
        method_ids=METHODS,
        cases=cases,
        outcomes=tuple(sorted(outcomes, key=_outcome_order)),
    )


def test_outcome_contract_rejects_imputed_or_inconsistent_failures() -> None:
    case = CaseKey("chemistry-derived", "g0", "c0")
    with pytest.raises(A2AnalysisError, match="inapplicable"):
        MethodOutcome(case, "m", False, "unsupported", 100)
    with pytest.raises(A2AnalysisError, match="failed"):
        MethodOutcome(case, "m", True, "wall-cap", 100)
    with pytest.raises(A2AnalysisError, match="invalid status"):
        MethodOutcome(case, "m", True, "unsupported", None)


def test_decimal_contract_is_frozen_and_canonical() -> None:
    assert A2_DECIMAL_CONTEXT.prec == 50
    assert A2_DECIMAL_CONTEXT.rounding == "ROUND_HALF_EVEN"
    assert canonical_decimal_text(Decimal("-0.000")) == "0"
    assert canonical_decimal_text(Decimal("12.340000")) == "12.34"
    with pytest.raises(A2AnalysisError, match="ASCII"):
        CaseKey("chemistry-derived", "grüp", "c0")


def test_dataset_requires_one_outcome_per_case_and_method() -> None:
    dataset = _dataset(cohort="development")
    with pytest.raises(A2AnalysisError, match="rectangular"):
        replace(dataset, outcomes=dataset.outcomes[:-1])
    with pytest.raises(A2AnalysisError, match="duplicate"):
        replace(
            dataset,
            outcomes=tuple(
                sorted(
                    (*dataset.outcomes, dataset.outcomes[0]),
                    key=_outcome_order,
                )
            ),
        )


def test_primary_control_is_global_equal_family_equal_group() -> None:
    dataset = _dataset(cohort="validation")
    selection = select_validation_primary_control(dataset, control_ids=CONTROLS)
    assert selection.method_id == "control-a"
    assert len(selection.group_estimates) == 4
    assert float(selection.global_mean_log_epochs) == pytest.approx(math.log(10))


def test_primary_control_requires_complete_global_coverage() -> None:
    dataset = _dataset(cohort="validation")
    target = next(item for item in dataset.outcomes if item.method_id == "control-a")
    failed = replace(
        target,
        applicable=True,
        status="wall-cap",
        occupied_epochs=None,
    )
    outcomes = tuple(
        sorted(
            (failed if item == target else item for item in dataset.outcomes),
            key=_outcome_order,
        )
    )
    selection = select_validation_primary_control(
        replace(dataset, outcomes=outcomes), control_ids=CONTROLS
    )
    assert selection.method_id == "control-b"


def test_whole_group_envelope_never_uses_per_case_oracle() -> None:
    def epochs(case, method):
        case_number = int(case.case_id[1:])
        if method == A2_METHOD_ID:
            return 9
        if method == "control-a":
            return 5 if case_number == 0 else 20
        return 20 if case_number == 0 else 5

    dataset = _dataset(cohort="held-out", epoch_fn=epochs)
    choices = select_whole_group_control_envelope(dataset, control_ids=CONTROLS)
    assert {item.method_id for item in choices} == {"control-a"}
    ratios = compute_group_log_ratios(
        dataset,
        numerator_method_id=A2_METHOD_ID,
        comparator_by_group=envelope_comparator_map(choices),
    )
    expected = (math.log(9 / 5) + math.log(9 / 20)) / 2
    assert all(float(item.mean_log_ratio) == pytest.approx(expected) for item in ratios)
    per_case_oracle = math.log(9 / 5)
    assert expected < per_case_oracle


def test_missing_required_incumbent_fails_without_imputation() -> None:
    dataset = _dataset(cohort="held-out")
    target = next(item for item in dataset.outcomes if item.method_id == A2_METHOD_ID)
    failed = replace(
        target,
        applicable=True,
        status="no-verified-incumbent",
        occupied_epochs=None,
    )
    outcomes = tuple(
        sorted(
            (failed if item == target else item for item in dataset.outcomes),
            key=_outcome_order,
        )
    )
    with pytest.raises(MissingIncumbentError, match="comparison numerator"):
        compute_group_log_ratios(
            replace(dataset, outcomes=outcomes),
            numerator_method_id=A2_METHOD_ID,
            comparator_by_group=constant_comparator_map(dataset, "control-a"),
        )


def test_bootstrap_sampler_matches_frozen_golden_vector() -> None:
    vector = [
        bootstrap_sample_index(
            comparison_id="a2-versus-whole-group-control-envelope",
            family_id="chemistry-derived",
            replicate=0,
            draw=draw,
            group_count=7,
        )
        for draw in range(5)
    ]
    assert vector == [3, 4, 3, 3, 3]
    assert BOOTSTRAP_SEED == 20_260_809
    assert BOOTSTRAP_DOMAIN_PREFIX == "WaferQEq-A2-bootstrap-v1"


def test_bootstrap_is_deterministic_and_uses_requested_order_indices() -> None:
    records = tuple(
        GroupLogRatio(
            family_id=family,
            group_id=f"{family}-{index}",
            numerator_method_id=A2_METHOD_ID,
            comparator_method_id="control-a",
            case_count=2,
            mean_log_ratio=value,
        )
        for family, values in (
            ("chemistry-derived", (Decimal("-0.2"), Decimal("-0.1"))),
            ("adversarial", (Decimal("-0.4"), Decimal("-0.3"))),
        )
        for index, value in enumerate(values)
    )
    first = bootstrap_group_log_ratios(
        records,
        comparison_id="synthetic-comparison",
        replicate_count=101,
        lower_order_index=2,
        upper_order_index=98,
    )
    second = bootstrap_group_log_ratios(
        records,
        comparison_id="synthetic-comparison",
        replicate_count=101,
        lower_order_index=2,
        upper_order_index=98,
    )
    assert first == second
    assert first.lower_log_ratio == first.sorted_estimates[2]
    assert first.upper_log_ratio == first.sorted_estimates[98]
    assert len(first.replicate_stream_sha256) == 64
    reordered = bootstrap_group_log_ratios(
        tuple(reversed(records)),
        comparison_id="synthetic-comparison",
        replicate_count=101,
        lower_order_index=2,
        upper_order_index=98,
    )
    assert reordered == first


def test_exact_protocol_analysis_passes_strong_synthetic_result() -> None:
    records = tuple(
        GroupLogRatio(
            family_id=family,
            group_id=f"{family}-{index}",
            numerator_method_id=A2_METHOD_ID,
            comparator_method_id="control-a",
            case_count=2,
            mean_log_ratio=_decimal_log(
                "0.90" if family == "chemistry-derived" else "0.80"
            ),
        )
        for family in ("chemistry-derived", "adversarial")
        for index in range(8)
    )
    analysis = analyze_protocol_comparison(
        records, comparison_id="synthetic-strong-result"
    )
    assert analysis.passes
    assert analysis.minimum_groups_satisfied
    assert analysis.upper_bound_below_zero
    assert float(analysis.chemistry_ratio) == pytest.approx(0.90)
    assert float(analysis.adversarial_ratio) == pytest.approx(0.80)
    assert len(analysis.bootstrap.sorted_estimates) == 100_000


def test_protocol_analysis_fails_small_cohort_and_point_target() -> None:
    records = tuple(
        GroupLogRatio(
            family_id=family,
            group_id=f"{family}-{index}",
            numerator_method_id=A2_METHOD_ID,
            comparator_method_id="control-a",
            case_count=1,
            mean_log_ratio=_decimal_log("0.97"),
        )
        for family in ("chemistry-derived", "adversarial")
        for index in range(2)
    )
    analysis = analyze_protocol_comparison(
        records, comparison_id="synthetic-weak-result"
    )
    assert not analysis.passes
    assert analysis.upper_bound_below_zero
    assert analysis.failure_reasons == (
        "fewer-than-eight-independent-groups-per-family",
        "chemistry-point-ratio-above-0.95",
        "adversarial-point-ratio-above-0.90",
    )


def test_comparator_mapping_must_cover_whole_groups_exactly() -> None:
    dataset = _dataset(cohort="held-out")
    mapping = constant_comparator_map(dataset, "control-a")
    mapping.pop(next(iter(mapping)))
    with pytest.raises(A2AnalysisError, match="every whole group"):
        compute_group_log_ratios(
            dataset,
            numerator_method_id=A2_METHOD_ID,
            comparator_by_group=mapping,
        )
