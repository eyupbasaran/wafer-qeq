"""Prospective non-central gates for the WaferQEq A2 evaluation.

This module freezes exact-quality, factorial-ablation, gap-recovery, and
leave-one-grammar-out robustness decisions before protocol activation.  It is
safe to exercise only with synthetic fixtures while the A2 protocol remains
inactive.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, localcontext

from .a2_analysis import (
    A2_DECIMAL_CONTEXT,
    A2_METHOD_ID,
    FAMILY_IDS,
    A2AnalysisError,
    CaseKey,
    ComparisonAnalysis,
    EvaluationDataset,
    GroupControlChoice,
    GroupLogRatio,
    MethodOutcome,
    MissingIncumbentError,
    VERIFIED_STATUS,
    analyze_protocol_comparison,
    compute_group_log_ratios,
    envelope_comparator_map,
    select_whole_group_control_envelope,
)
from .a2_gate_scope import (
    A2GateScope,
    A2GateScopeCase,
    A2GateScopeGroup,
    require_gate_scope_integrity,
)
from .a2_methods import ABLATION_METHOD_IDS, REQUIRED_CONTROL_IDS


EXACT_CASES_PER_FAMILY = 50
EXACT_MEDIAN_GAP_MAX = Decimal("0.10")
EXACT_P95_GAP_MAX = Decimal("0.20")
PAIRWISE_ABLATION_METHOD_IDS = (
    "a2-ablation-ps",
    "a2-ablation-tp",
    "a2-ablation-ts",
)
FACTORIAL_METHOD_IDS = tuple(sorted((A2_METHOD_ID, *ABLATION_METHOD_IDS)))
GAP_RECOVERY_THRESHOLD_NUMERATOR = 1
GAP_RECOVERY_THRESHOLD_DENOMINATOR = 3
FACTORIAL_COMPARISON_ID = "a2-tps-versus-best-whole-group-pairwise-ablation"
CONTROL_ENVELOPE_METHOD_IDS = tuple(sorted(REQUIRED_CONTROL_IDS))


def _ascii(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise A2AnalysisError(f"{name} must be a nonempty string")
    try:
        value.encode("ascii")
    except UnicodeEncodeError as error:
        raise A2AnalysisError(f"{name} must be ASCII") from error


def _nonnegative_integer(name: str, value: object) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise A2AnalysisError(f"{name} must be a nonnegative integer")


def _family_rank(family_id: str) -> int:
    try:
        return FAMILY_IDS.index(family_id)
    except ValueError as error:
        raise A2AnalysisError(f"unknown family {family_id!r}") from error


def _mean(values: tuple[Decimal, ...]) -> Decimal:
    if not values:
        raise A2AnalysisError("cannot average an empty sequence")
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        total = Decimal(0)
        for value in values:
            if not value.is_finite():
                raise A2AnalysisError("analysis value must be finite")
            total = context.add(total, value)
        result = context.divide(total, Decimal(len(values)))
        return Decimal(0) if result.is_zero() else +result


def _median(sorted_values: tuple[Decimal, ...]) -> Decimal:
    if not sorted_values:
        raise A2AnalysisError("cannot take the median of an empty sequence")
    midpoint = len(sorted_values) // 2
    if len(sorted_values) % 2:
        return sorted_values[midpoint]
    return _mean((sorted_values[midpoint - 1], sorted_values[midpoint]))


def _nearest_rank_index(count: int, percentile_numerator: int) -> int:
    if count <= 0:
        raise A2AnalysisError("nearest-rank percentile requires observations")
    if not 1 <= percentile_numerator <= 100:
        raise A2AnalysisError("percentile must be in [1, 100]")
    return (percentile_numerator * count + 99) // 100 - 1


def _require_held_out_scope(scope: object) -> A2GateScope:
    if not isinstance(scope, A2GateScope):
        raise TypeError("scope must be an already-open A2GateScope")
    require_gate_scope_integrity(scope)
    if scope.cohort_id != "held-out":
        raise A2AnalysisError("confirmatory gates require a held-out A2GateScope")
    return scope


def _scope_cases(
    scope: A2GateScope,
) -> tuple[tuple[A2GateScopeGroup, A2GateScopeCase, CaseKey], ...]:
    return tuple(
        (
            group,
            case,
            CaseKey(
                family_id=group.family_id,
                group_id=group.group_id,
                case_id=case.case_id,
            ),
        )
        for group in scope.groups
        for case in group.cases
    )


def _require_scope_dataset(
    scope: A2GateScope,
    dataset: EvaluationDataset,
) -> tuple[tuple[A2GateScopeGroup, A2GateScopeCase, CaseKey], ...]:
    if not isinstance(dataset, EvaluationDataset):
        raise TypeError("dataset must be an EvaluationDataset")
    if dataset.cohort != scope.cohort_id:
        raise A2AnalysisError("dataset cohort differs from the opened gate scope")
    scoped = _scope_cases(scope)
    expected_cases = tuple(item[2] for item in scoped)
    if dataset.cases != expected_cases:
        expected = set(expected_cases)
        observed = set(dataset.cases)
        raise A2AnalysisError(
            "dataset cases differ from the exact activated gate scope: "
            f"{len(expected - observed)} missing, {len(observed - expected)} extra"
        )
    return scoped


def _outcome_index(
    dataset: EvaluationDataset,
) -> dict[tuple[CaseKey, str], MethodOutcome]:
    return {(item.case, item.method_id): item for item in dataset.outcomes}


def _require_method_rectangle(
    *,
    scoped_cases: tuple[
        tuple[A2GateScopeGroup, A2GateScopeCase, CaseKey], ...
    ],
    dataset: EvaluationDataset,
    method_ids: tuple[str, ...],
) -> dict[tuple[CaseKey, str], MethodOutcome]:
    missing_methods = set(method_ids) - set(dataset.method_ids)
    if missing_methods:
        raise A2AnalysisError(
            "dataset omits required gate methods: "
            f"{sorted(missing_methods)}"
        )
    outcomes = _outcome_index(dataset)
    for _, scoped_case, case_key in scoped_cases:
        for method_id in method_ids:
            if method_id not in scoped_case.required_method_ids:
                raise A2AnalysisError(
                    "activated scope does not require the complete gate "
                    f"rectangle for {case_key.family_id}/{case_key.group_id}/"
                    f"{case_key.case_id}/{method_id}"
                )
            if method_id not in scoped_case.applicable_method_ids:
                raise A2AnalysisError(
                    "activated scope marks a required gate method inapplicable "
                    f"for {case_key.family_id}/{case_key.group_id}/"
                    f"{case_key.case_id}/{method_id}"
                )
            outcome = outcomes[(case_key, method_id)]
            if not outcome.applicable:
                raise A2AnalysisError(
                    "outcome applicability differs from the activated scope for "
                    f"{case_key.family_id}/{case_key.group_id}/"
                    f"{case_key.case_id}/{method_id}"
                )
    return outcomes


def _verified_epochs(
    outcome: MethodOutcome,
    *,
    context: str,
) -> int:
    if (
        not outcome.applicable
        or outcome.status != VERIFIED_STATUS
        or outcome.occupied_epochs is None
    ):
        raise MissingIncumbentError(
            f"{context} lacks a verified applicable incumbent: "
            f"{outcome.case.family_id}/{outcome.case.group_id}/"
            f"{outcome.case.case_id}/{outcome.method_id}/{outcome.status}"
        )
    return outcome.occupied_epochs


@dataclass(frozen=True, slots=True)
class ExactQualityCase:
    family_id: str
    group_id: str
    case_id: str
    candidate_epochs: int
    exact_optimum_epochs: int
    optimum_receipt_sha256: str

    def __post_init__(self) -> None:
        if self.family_id not in FAMILY_IDS:
            raise A2AnalysisError("exact-quality family is invalid")
        _ascii("group_id", self.group_id)
        _ascii("case_id", self.case_id)
        _nonnegative_integer("candidate_epochs", self.candidate_epochs)
        _nonnegative_integer("exact_optimum_epochs", self.exact_optimum_epochs)
        _ascii("optimum_receipt_sha256", self.optimum_receipt_sha256)
        if self.candidate_epochs < self.exact_optimum_epochs:
            raise A2AnalysisError(
                "candidate epochs cannot beat a certified exact optimum"
            )


@dataclass(frozen=True, slots=True)
class ExactFamilyQuality:
    family_id: str
    case_count: int
    cases: tuple[ExactQualityCase, ...]
    sorted_relative_gaps: tuple[Decimal, ...]
    median_relative_gap: Decimal | None
    p95_relative_gap: Decimal | None
    count_satisfied: bool
    median_satisfied: bool
    p95_satisfied: bool
    passes: bool
    failure_reasons: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ExactQualityGate:
    cohort_id: str
    scope_sha256: str
    evidence_eligible: bool
    family_results: tuple[ExactFamilyQuality, ...]
    passes: bool
    failure_reasons: tuple[str, ...]


def _relative_exact_gap(case: ExactQualityCase) -> Decimal:
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        numerator = Decimal(case.candidate_epochs - case.exact_optimum_epochs)
        denominator = Decimal(max(1, case.exact_optimum_epochs))
        result = context.divide(numerator, denominator)
        return Decimal(0) if result.is_zero() else +result


def analyze_exact_quality(
    scope: A2GateScope,
    dataset: EvaluationDataset,
) -> ExactQualityGate:
    """Apply exact-quality gates to the full activation-bound case ledger.

    The relative gap is ``(candidate - optimum) / max(1, optimum)``.  This
    convention gives an empty/local zero-epoch optimum a finite, non-forgiving
    denominator.  Candidate epochs are read from the registered A2 outcome;
    optimum values and membership are read only from ``scope``.  The caller
    cannot provide an optimum or select a case subset.
    """

    opened = _require_held_out_scope(scope)
    scoped_cases = _require_scope_dataset(opened, dataset)
    outcomes = _require_method_rectangle(
        scoped_cases=scoped_cases,
        dataset=dataset,
        method_ids=(A2_METHOD_ID,),
    )
    cases = []
    for group, scoped_case, case_key in scoped_cases:
        membership = scoped_case.exact_quality_membership
        if membership is None:
            continue
        candidate_epochs = _verified_epochs(
            outcomes[(case_key, A2_METHOD_ID)],
            context="exact-quality candidate",
        )
        cases.append(
            ExactQualityCase(
                family_id=group.family_id,
                group_id=group.group_id,
                case_id=scoped_case.case_id,
                candidate_epochs=candidate_epochs,
                exact_optimum_epochs=membership.certified_optimum_epochs,
                optimum_receipt_sha256=membership.optimum_receipt_sha256,
            )
        )
    exact_cases = tuple(cases)
    observed_identities = tuple(
        (item.family_id, item.group_id, item.case_id) for item in exact_cases
    )
    if observed_identities != opened.exact_quality_identities:
        raise AssertionError("derived exact-quality membership differs from scope")

    family_results = []
    global_reasons = []
    for family_id in FAMILY_IDS:
        family_cases = tuple(
            item for item in exact_cases if item.family_id == family_id
        )
        gaps = tuple(sorted(_relative_exact_gap(item) for item in family_cases))
        count_satisfied = len(gaps) == EXACT_CASES_PER_FAMILY
        median = _median(gaps) if gaps else None
        p95 = gaps[_nearest_rank_index(len(gaps), 95)] if gaps else None
        median_satisfied = median is not None and median <= EXACT_MEDIAN_GAP_MAX
        p95_satisfied = p95 is not None and p95 <= EXACT_P95_GAP_MAX
        reasons = []
        if not count_satisfied:
            reasons.append("exact-case-count-not-50")
        if not median_satisfied:
            reasons.append("median-relative-gap-above-0.10-or-missing")
        if not p95_satisfied:
            reasons.append("p95-relative-gap-above-0.20-or-missing")
        if reasons:
            global_reasons.extend(f"{family_id}:{reason}" for reason in reasons)
        family_results.append(
            ExactFamilyQuality(
                family_id=family_id,
                case_count=len(gaps),
                cases=family_cases,
                sorted_relative_gaps=gaps,
                median_relative_gap=median,
                p95_relative_gap=p95,
                count_satisfied=count_satisfied,
                median_satisfied=median_satisfied,
                p95_satisfied=p95_satisfied,
                passes=not reasons,
                failure_reasons=tuple(reasons),
            )
        )
    return ExactQualityGate(
        cohort_id=opened.cohort_id,
        scope_sha256=opened.scope_sha256,
        evidence_eligible=opened.evidence_eligible,
        family_results=tuple(family_results),
        passes=not global_reasons,
        failure_reasons=tuple(global_reasons),
    )


@dataclass(frozen=True, slots=True)
class FactorialGate:
    cohort_id: str
    scope_sha256: str
    evidence_eligible: bool
    pairwise_choices: tuple[GroupControlChoice, ...]
    comparison: ComparisonAnalysis
    passes: bool
    failure_reasons: tuple[str, ...]


def analyze_factorial_gate(
    scope: A2GateScope,
    dataset: EvaluationDataset,
) -> FactorialGate:
    """Compare TPS to TP/TS/PS over the exact activation-bound rectangle."""

    opened = _require_held_out_scope(scope)
    scoped_cases = _require_scope_dataset(opened, dataset)
    outcomes = _require_method_rectangle(
        scoped_cases=scoped_cases,
        dataset=dataset,
        method_ids=FACTORIAL_METHOD_IDS,
    )
    for _, _, case_key in scoped_cases:
        for method_id in FACTORIAL_METHOD_IDS:
            _verified_epochs(
                outcomes[(case_key, method_id)],
                context="factorial required rectangle",
            )
    choices = select_whole_group_control_envelope(
        dataset,
        control_ids=PAIRWISE_ABLATION_METHOD_IDS,
    )
    ratios = compute_group_log_ratios(
        dataset,
        numerator_method_id=A2_METHOD_ID,
        comparator_by_group=envelope_comparator_map(choices),
    )
    comparison = analyze_protocol_comparison(
        ratios,
        comparison_id=FACTORIAL_COMPARISON_ID,
    )
    reasons = []
    if not comparison.minimum_groups_satisfied:
        reasons.append("fewer-than-eight-independent-groups-per-family")
    if not comparison.upper_bound_below_zero:
        reasons.append("factorial-upper-95-log-ratio-not-below-zero")
    return FactorialGate(
        cohort_id=opened.cohort_id,
        scope_sha256=opened.scope_sha256,
        evidence_eligible=opened.evidence_eligible,
        pairwise_choices=choices,
        comparison=comparison,
        passes=not reasons,
        failure_reasons=tuple(reasons),
    )


@dataclass(frozen=True, slots=True)
class GapRecoveryCase:
    family_id: str
    group_id: str
    case_id: str
    comparator_method_id: str
    comparator_epochs: int
    tps_epochs: int
    certified_lower_bound_epochs: int
    lower_bound_receipt_sha256: str

    def __post_init__(self) -> None:
        if self.family_id not in FAMILY_IDS:
            raise A2AnalysisError("gap-recovery family is invalid")
        for name in ("group_id", "case_id", "comparator_method_id"):
            _ascii(name, getattr(self, name))
        for name in (
            "comparator_epochs",
            "tps_epochs",
            "certified_lower_bound_epochs",
        ):
            _nonnegative_integer(name, getattr(self, name))
        _ascii("lower_bound_receipt_sha256", self.lower_bound_receipt_sha256)
        if self.certified_lower_bound_epochs > self.comparator_epochs:
            raise A2AnalysisError("certified lower bound exceeds comparator")
        if self.tps_epochs < self.certified_lower_bound_epochs:
            raise A2AnalysisError("TPS epochs violate the certified lower bound")


@dataclass(frozen=True, slots=True)
class GapRecoveryEstimate:
    family_id: str
    group_id: str
    case_id: str
    comparator_method_id: str
    recovered_fraction: Decimal


@dataclass(frozen=True, slots=True)
class GapRecoveryGate:
    cohort_id: str
    scope_sha256: str
    evidence_eligible: bool
    scope_case_count: int
    cases: tuple[GapRecoveryCase, ...]
    eligible_estimates: tuple[GapRecoveryEstimate, ...]
    excluded_zero_room_cases: int
    median_recovered_fraction: Decimal | None
    threshold: Decimal
    passes: bool
    failure_reasons: tuple[str, ...]


def _validated_envelope(
    *,
    scope: A2GateScope,
    dataset: EvaluationDataset,
    choices: tuple[GroupControlChoice, ...],
    outcomes: dict[tuple[CaseKey, str], MethodOutcome],
) -> dict[tuple[str, str], str]:
    if not isinstance(choices, tuple) or not choices:
        raise A2AnalysisError("whole-group envelope must be a nonempty tuple")
    if not all(isinstance(item, GroupControlChoice) for item in choices):
        raise TypeError("envelope must contain GroupControlChoice objects")
    expected_keys = tuple((item.family_id, item.group_id) for item in scope.groups)
    observed_keys = tuple((item.family_id, item.group_id) for item in choices)
    if observed_keys != expected_keys:
        raise A2AnalysisError(
            "whole-group envelope identities differ from the exact activated scope"
        )
    result = {}
    for group, choice in zip(scope.groups, choices, strict=True):
        if choice.method_id not in dataset.method_ids:
            raise A2AnalysisError("whole-group envelope uses an unregistered method")
        log_epochs = []
        for scoped_case in group.cases:
            case_key = CaseKey(group.family_id, group.group_id, scoped_case.case_id)
            if choice.method_id not in scoped_case.required_method_ids:
                raise A2AnalysisError(
                    "whole-group comparator is not required by the activated scope"
                )
            if choice.method_id not in scoped_case.applicable_method_ids:
                raise A2AnalysisError(
                    "whole-group comparator is inapplicable in the activated scope"
                )
            outcome = outcomes[(case_key, choice.method_id)]
            if not outcome.applicable:
                raise A2AnalysisError(
                    "comparator applicability differs from the activated scope"
                )
            epochs = _verified_epochs(
                outcome,
                context="whole-group comparator envelope",
            )
            with localcontext(A2_DECIMAL_CONTEXT) as context:
                log_epochs.append(+context.ln(Decimal(epochs)))
        if choice.mean_log_epochs != _mean(tuple(log_epochs)):
            raise A2AnalysisError(
                "whole-group envelope mean differs from the complete group ledger"
            )
        result[(group.family_id, group.group_id)] = choice.method_id
    expected_choices = select_whole_group_control_envelope(
        dataset,
        control_ids=CONTROL_ENVELOPE_METHOD_IDS,
    )
    if choices != expected_choices:
        raise A2AnalysisError(
            "whole-group envelope is not the internally selected strongest "
            "predeclared control envelope"
        )
    return result


def analyze_gap_recovery(
    scope: A2GateScope,
    dataset: EvaluationDataset,
    *,
    whole_group_envelope: tuple[GroupControlChoice, ...],
) -> GapRecoveryGate:
    """Derive every un-clamped gap-recovery row from authoritative inputs."""

    opened = _require_held_out_scope(scope)
    scoped_cases = _require_scope_dataset(opened, dataset)
    outcomes = _require_method_rectangle(
        scoped_cases=scoped_cases,
        dataset=dataset,
        method_ids=(A2_METHOD_ID,),
    )
    comparator_by_group = _validated_envelope(
        scope=opened,
        dataset=dataset,
        choices=whole_group_envelope,
        outcomes=outcomes,
    )

    cases = []
    estimates = []
    excluded = 0
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        for group, scoped_case, case_key in scoped_cases:
            comparator_method_id = comparator_by_group[
                (group.family_id, group.group_id)
            ]
            comparator_epochs = _verified_epochs(
                outcomes[(case_key, comparator_method_id)],
                context="gap-recovery comparator",
            )
            tps_epochs = _verified_epochs(
                outcomes[(case_key, A2_METHOD_ID)],
                context="gap-recovery TPS",
            )
            lower_bound = (
                scoped_case.certified_lower_bound.certified_lower_bound_epochs
            )
            if lower_bound > comparator_epochs:
                raise A2AnalysisError(
                    "certified lower bound exceeds the comparator epochs"
                )
            if tps_epochs < lower_bound:
                raise A2AnalysisError(
                    "TPS epochs violate the activated certified lower bound"
                )
            cases.append(
                GapRecoveryCase(
                    family_id=group.family_id,
                    group_id=group.group_id,
                    case_id=scoped_case.case_id,
                    comparator_method_id=comparator_method_id,
                    comparator_epochs=comparator_epochs,
                    tps_epochs=tps_epochs,
                    certified_lower_bound_epochs=lower_bound,
                    lower_bound_receipt_sha256=(
                        scoped_case.certified_lower_bound.lower_bound_receipt_sha256
                    ),
                )
            )
            available = comparator_epochs - lower_bound
            if available == 0:
                excluded += 1
                continue
            recovered = comparator_epochs - tps_epochs
            fraction = context.divide(Decimal(recovered), Decimal(available))
            estimates.append(
                GapRecoveryEstimate(
                    family_id=group.family_id,
                    group_id=group.group_id,
                    case_id=scoped_case.case_id,
                    comparator_method_id=comparator_method_id,
                    recovered_fraction=(
                        Decimal(0) if fraction.is_zero() else +fraction
                    ),
                )
            )
        threshold = context.divide(
            Decimal(GAP_RECOVERY_THRESHOLD_NUMERATOR),
            Decimal(GAP_RECOVERY_THRESHOLD_DENOMINATOR),
        )
    values = tuple(sorted(item.recovered_fraction for item in estimates))
    median = _median(values) if values else None
    threshold_satisfied = median is not None and median >= threshold
    reasons = ()
    if median is None:
        reasons = ("no-cases-with-certified-improvement-room",)
    elif not threshold_satisfied:
        reasons = ("median-gap-recovery-below-one-third",)
    case_records = tuple(cases)
    if tuple(
        (item.family_id, item.group_id, item.case_id) for item in case_records
    ) != opened.case_identities:
        raise AssertionError("derived gap-recovery cases differ from scope")
    return GapRecoveryGate(
        cohort_id=opened.cohort_id,
        scope_sha256=opened.scope_sha256,
        evidence_eligible=opened.evidence_eligible,
        scope_case_count=len(scoped_cases),
        cases=case_records,
        eligible_estimates=tuple(estimates),
        excluded_zero_room_cases=excluded,
        median_recovered_fraction=median,
        threshold=threshold,
        passes=not reasons,
        failure_reasons=reasons,
    )


@dataclass(frozen=True, slots=True)
class AdversarialGrammarGroup:
    group_id: str
    grammar_id: str
    mean_log_ratio: Decimal

    def __post_init__(self) -> None:
        _ascii("group_id", self.group_id)
        _ascii("grammar_id", self.grammar_id)
        if (
            not isinstance(self.mean_log_ratio, Decimal)
            or not self.mean_log_ratio.is_finite()
        ):
            raise A2AnalysisError("mean_log_ratio must be a finite Decimal")


@dataclass(frozen=True, slots=True)
class LeaveOneGrammarOut:
    omitted_grammar_id: str
    retained_group_count: int
    mean_log_ratio: Decimal | None
    direction_below_one: bool


@dataclass(frozen=True, slots=True)
class RobustnessGate:
    cohort_id: str
    scope_sha256: str
    evidence_eligible: bool
    grammar_ids: tuple[str, ...]
    group_log_ratios: tuple[GroupLogRatio, ...]
    adversarial_groups: tuple[AdversarialGrammarGroup, ...]
    leave_one_out: tuple[LeaveOneGrammarOut, ...]
    passes: bool
    failure_reasons: tuple[str, ...]


def analyze_adversarial_robustness(
    scope: A2GateScope,
    dataset: EvaluationDataset,
    *,
    whole_group_envelope: tuple[GroupControlChoice, ...],
) -> RobustnessGate:
    """Derive complete group ratios, then apply scope-registered grammar drops."""

    opened = _require_held_out_scope(scope)
    scoped_cases = _require_scope_dataset(opened, dataset)
    outcomes = _require_method_rectangle(
        scoped_cases=scoped_cases,
        dataset=dataset,
        method_ids=(A2_METHOD_ID,),
    )
    comparator_by_group = _validated_envelope(
        scope=opened,
        dataset=dataset,
        choices=whole_group_envelope,
        outcomes=outcomes,
    )
    group_log_ratios = compute_group_log_ratios(
        dataset,
        numerator_method_id=A2_METHOD_ID,
        comparator_by_group=comparator_by_group,
    )
    expected_identities = tuple(
        (group.family_id, group.group_id) for group in opened.groups
    )
    observed_identities = tuple(
        (item.family_id, item.group_id) for item in group_log_ratios
    )
    if observed_identities != expected_identities:
        raise A2AnalysisError(
            "robustness group identities differ from the exact activated scope"
        )
    scope_groups = {
        (group.family_id, group.group_id): group for group in opened.groups
    }
    groups = []
    for ratio in group_log_ratios:
        scoped_group = scope_groups[(ratio.family_id, ratio.group_id)]
        if ratio.case_count != len(scoped_group.cases):
            raise A2AnalysisError(
                "robustness group case count differs from the activated scope"
            )
        if ratio.numerator_method_id != A2_METHOD_ID:
            raise A2AnalysisError("robustness ratios must use TPS as numerator")
        if ratio.family_id != "adversarial":
            continue
        grammar_id = scoped_group.grammar_id
        if grammar_id is None:
            raise AssertionError("opened adversarial scope group lacks a grammar")
        groups.append(
            AdversarialGrammarGroup(
                group_id=ratio.group_id,
                grammar_id=grammar_id,
                mean_log_ratio=ratio.mean_log_ratio,
            )
        )
    adversarial_groups = tuple(groups)
    grammar_ids = opened.adversarial_grammar_ids
    if tuple(sorted({item.grammar_id for item in adversarial_groups})) != grammar_ids:
        raise A2AnalysisError(
            "robustness ratios omit an activated adversarial grammar"
        )
    results = []
    reasons = []
    if len(grammar_ids) < 2:
        reasons.append("fewer-than-two-adversarial-grammars")
    for grammar_id in grammar_ids:
        retained = tuple(
            item.mean_log_ratio
            for item in adversarial_groups
            if item.grammar_id != grammar_id
        )
        mean = _mean(retained) if retained else None
        favorable = mean is not None and mean < Decimal(0)
        if not favorable:
            reasons.append(f"leave-out-{grammar_id}:direction-not-below-one")
        results.append(
            LeaveOneGrammarOut(
                omitted_grammar_id=grammar_id,
                retained_group_count=len(retained),
                mean_log_ratio=mean,
                direction_below_one=favorable,
            )
        )
    return RobustnessGate(
        cohort_id=opened.cohort_id,
        scope_sha256=opened.scope_sha256,
        evidence_eligible=opened.evidence_eligible,
        grammar_ids=grammar_ids,
        group_log_ratios=group_log_ratios,
        adversarial_groups=adversarial_groups,
        leave_one_out=tuple(results),
        passes=not reasons,
        failure_reasons=tuple(reasons),
    )
