"""Deterministic whole-group analysis for the prospective A2 protocol.

This module is an analysis implementation candidate.  It does not activate
the A2 protocol and must not be used to inspect held-out outcomes before the
complete protocol closure is externally reviewed and activated.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from itertools import groupby
from typing import Mapping


A2_METHOD_ID = "a2-full-tps"
FAMILY_IDS = ("chemistry-derived", "adversarial")
FAILURE_CODES = {
    "algorithm-crash",
    "artifact-failure",
    "infrastructure-failure",
    "invalid-certificate",
    "memory-cap",
    "no-verified-incumbent",
    "unsupported",
    "wall-cap",
    "work-cap",
}
VERIFIED_STATUS = "verified"
BOOTSTRAP_REPLICATES = 100_000
BOOTSTRAP_SEED = 20_260_809
BOOTSTRAP_DOMAIN_PREFIX = "WaferQEq-A2-bootstrap-v1"
BOOTSTRAP_LOWER_INDEX = 2_499
BOOTSTRAP_UPPER_INDEX = 97_499
MINIMUM_GROUPS_PER_FAMILY = 8
DECIMAL_PRECISION = 50
DECIMAL_ROUNDING = ROUND_HALF_EVEN
A2_DECIMAL_CONTEXT = Context(
    prec=DECIMAL_PRECISION,
    rounding=DECIMAL_ROUNDING,
)


class A2AnalysisError(ValueError):
    """Raised when an A2 analysis contract is incomplete or inconsistent."""


class MissingIncumbentError(A2AnalysisError):
    """Raised instead of imputing a missing required verified incumbent."""


def _text(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise A2AnalysisError(f"{name} must be a nonempty string")
    try:
        value.encode("ascii")
    except UnicodeEncodeError as error:
        raise A2AnalysisError(f"{name} must be ASCII") from error


def _positive_integer(name: str, value: object) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise A2AnalysisError(f"{name} must be a positive integer")


def _finite(name: str, value: Decimal) -> None:
    if not isinstance(value, Decimal) or not value.is_finite():
        raise A2AnalysisError(f"{name} must be finite")


def _family_rank(family_id: str) -> int:
    try:
        return FAMILY_IDS.index(family_id)
    except ValueError as error:
        raise A2AnalysisError(f"unknown family {family_id!r}") from error


def _case_key(case: CaseKey) -> tuple[int, str, str]:
    return (_family_rank(case.family_id), case.group_id, case.case_id)


def _canonical_decimal(value: Decimal) -> Decimal:
    _finite("decimal value", value)
    with localcontext(A2_DECIMAL_CONTEXT):
        canonical = +value
    return Decimal(0) if canonical.is_zero() else canonical


def canonical_decimal_text(value: Decimal) -> str:
    canonical = _canonical_decimal(value)
    if canonical.is_zero():
        return "0"
    with localcontext(A2_DECIMAL_CONTEXT):
        text = format(canonical.normalize(), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def _mean_decimal(
    values: tuple[Decimal, ...] | list[Decimal],
    *,
    context: Context | None = None,
) -> Decimal:
    if not values:
        raise A2AnalysisError("cannot average an empty sequence")

    def compute(active: Context) -> Decimal:
        total = Decimal(0)
        for value in values:
            _finite("mean input", value)
            total = active.add(total, value)
        return active.divide(total, Decimal(len(values)))

    if context is not None:
        result = compute(context)
        return Decimal(0) if result.is_zero() else result
    with localcontext(A2_DECIMAL_CONTEXT) as active:
        return _canonical_decimal(compute(active))


def _log_integer(value: int) -> Decimal:
    _positive_integer("logarithm input", value)
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        return _canonical_decimal(context.ln(Decimal(value)))


def _log_ratio(numerator: int, denominator: int) -> Decimal:
    _positive_integer("ratio numerator", numerator)
    _positive_integer("ratio denominator", denominator)
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        ratio = context.divide(Decimal(numerator), Decimal(denominator))
        return _canonical_decimal(context.ln(ratio))


def _exp(value: Decimal) -> Decimal:
    _finite("exponential input", value)
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        return _canonical_decimal(context.exp(value))


@dataclass(frozen=True, slots=True)
class CaseKey:
    family_id: str
    group_id: str
    case_id: str

    def __post_init__(self) -> None:
        if self.family_id not in FAMILY_IDS:
            raise A2AnalysisError(f"unknown family {self.family_id!r}")
        _text("group_id", self.group_id)
        _text("case_id", self.case_id)


@dataclass(frozen=True, slots=True)
class MethodOutcome:
    case: CaseKey
    method_id: str
    applicable: bool
    status: str
    occupied_epochs: int | None

    def __post_init__(self) -> None:
        if not isinstance(self.case, CaseKey):
            raise TypeError("case must be a CaseKey")
        _text("method_id", self.method_id)
        if not isinstance(self.applicable, bool):
            raise TypeError("applicable must be bool")
        _text("status", self.status)
        if not self.applicable:
            if self.status != "unsupported" or self.occupied_epochs is not None:
                raise A2AnalysisError(
                    "an inapplicable outcome must be unsupported without epochs"
                )
            return
        if self.status == VERIFIED_STATUS:
            _positive_integer("occupied_epochs", self.occupied_epochs)
        elif self.status in FAILURE_CODES - {"unsupported"}:
            if self.occupied_epochs is not None:
                raise A2AnalysisError("a failed outcome cannot contain an epoch value")
        else:
            raise A2AnalysisError("an applicable outcome has an invalid status")


def _outcome_key(outcome: MethodOutcome) -> tuple[int, str, str, str]:
    return (
        _family_rank(outcome.case.family_id),
        outcome.case.group_id,
        outcome.case.case_id,
        outcome.method_id,
    )


@dataclass(frozen=True, slots=True)
class EvaluationDataset:
    cohort: str
    method_ids: tuple[str, ...]
    cases: tuple[CaseKey, ...]
    outcomes: tuple[MethodOutcome, ...]

    def __post_init__(self) -> None:
        if self.cohort not in {"development", "validation", "held-out"}:
            raise A2AnalysisError("cohort is invalid")
        if (
            not isinstance(self.method_ids, tuple)
            or not self.method_ids
            or self.method_ids != tuple(sorted(self.method_ids))
            or len(self.method_ids) != len(set(self.method_ids))
        ):
            raise A2AnalysisError(
                "method_ids must be a nonempty canonical unique tuple"
            )
        if any(not isinstance(item, str) or not item for item in self.method_ids):
            raise A2AnalysisError("method_ids must contain nonempty strings")
        if (
            not isinstance(self.cases, tuple)
            or not self.cases
            or self.cases != tuple(sorted(self.cases, key=_case_key))
            or len(self.cases) != len(set(self.cases))
        ):
            raise A2AnalysisError("cases must be a nonempty canonical unique tuple")
        if not all(isinstance(item, CaseKey) for item in self.cases):
            raise TypeError("cases must contain CaseKey objects")
        if set(item.family_id for item in self.cases) != set(FAMILY_IDS):
            raise A2AnalysisError("both central families must be present")
        group_families: dict[str, str] = {}
        for case in self.cases:
            prior = group_families.setdefault(case.group_id, case.family_id)
            if prior != case.family_id:
                raise A2AnalysisError("one group_id spans multiple families")
        if not isinstance(self.outcomes, tuple) or self.outcomes != tuple(
            sorted(self.outcomes, key=_outcome_key)
        ):
            raise A2AnalysisError("outcomes must be in canonical order")
        observed: dict[tuple[CaseKey, str], MethodOutcome] = {}
        for outcome in self.outcomes:
            if not isinstance(outcome, MethodOutcome):
                raise TypeError("outcomes must contain MethodOutcome objects")
            if outcome.case not in set(self.cases):
                raise A2AnalysisError("outcome references an unregistered case")
            if outcome.method_id not in set(self.method_ids):
                raise A2AnalysisError("outcome references an unregistered method")
            key = (outcome.case, outcome.method_id)
            if key in observed:
                raise A2AnalysisError("duplicate case/method outcome")
            observed[key] = outcome
        expected = {
            (case, method_id) for case in self.cases for method_id in self.method_ids
        }
        missing = expected - set(observed)
        extra = set(observed) - expected
        if missing or extra:
            raise A2AnalysisError(
                f"outcome ledger is not rectangular: "
                f"{len(missing)} missing, {len(extra)} extra"
            )


@dataclass(frozen=True, slots=True)
class GroupMethodEstimate:
    family_id: str
    group_id: str
    method_id: str
    case_count: int
    mean_log_epochs: Decimal

    def __post_init__(self) -> None:
        if self.family_id not in FAMILY_IDS:
            raise A2AnalysisError("group estimate family is invalid")
        _text("group_id", self.group_id)
        _text("method_id", self.method_id)
        _positive_integer("case_count", self.case_count)
        _finite("mean_log_epochs", self.mean_log_epochs)


@dataclass(frozen=True, slots=True)
class ControlSelection:
    method_id: str
    global_mean_log_epochs: Decimal
    group_estimates: tuple[GroupMethodEstimate, ...]

    def __post_init__(self) -> None:
        _text("method_id", self.method_id)
        _finite("global_mean_log_epochs", self.global_mean_log_epochs)
        if not isinstance(self.group_estimates, tuple) or not self.group_estimates:
            raise A2AnalysisError("group_estimates must be a nonempty tuple")
        if any(item.method_id != self.method_id for item in self.group_estimates):
            raise A2AnalysisError("selection contains another method")


@dataclass(frozen=True, slots=True)
class GroupControlChoice:
    family_id: str
    group_id: str
    method_id: str
    mean_log_epochs: Decimal

    def __post_init__(self) -> None:
        if self.family_id not in FAMILY_IDS:
            raise A2AnalysisError("control choice family is invalid")
        _text("group_id", self.group_id)
        _text("method_id", self.method_id)
        _finite("mean_log_epochs", self.mean_log_epochs)


@dataclass(frozen=True, slots=True)
class GroupLogRatio:
    family_id: str
    group_id: str
    numerator_method_id: str
    comparator_method_id: str
    case_count: int
    mean_log_ratio: Decimal

    def __post_init__(self) -> None:
        if self.family_id not in FAMILY_IDS:
            raise A2AnalysisError("group ratio family is invalid")
        _text("group_id", self.group_id)
        _text("numerator_method_id", self.numerator_method_id)
        _text("comparator_method_id", self.comparator_method_id)
        _positive_integer("case_count", self.case_count)
        _finite("mean_log_ratio", self.mean_log_ratio)


@dataclass(frozen=True, slots=True)
class BootstrapResult:
    comparison_id: str
    replicate_count: int
    seed: int
    lower_order_index: int
    upper_order_index: int
    lower_log_ratio: Decimal
    upper_log_ratio: Decimal
    sorted_estimates: tuple[Decimal, ...]
    replicate_stream_sha256: str

    def __post_init__(self) -> None:
        _text("comparison_id", self.comparison_id)
        _positive_integer("replicate_count", self.replicate_count)
        if len(self.sorted_estimates) != self.replicate_count:
            raise A2AnalysisError("bootstrap estimate count is inconsistent")
        if self.sorted_estimates != tuple(sorted(self.sorted_estimates)):
            raise A2AnalysisError("bootstrap estimates are not sorted")
        for value in self.sorted_estimates:
            _finite("bootstrap estimate", value)
        if not (
            0 <= self.lower_order_index <= self.upper_order_index < self.replicate_count
        ):
            raise A2AnalysisError("bootstrap order indices are invalid")
        if self.lower_log_ratio != self.sorted_estimates[self.lower_order_index]:
            raise A2AnalysisError("bootstrap lower endpoint is inconsistent")
        if self.upper_log_ratio != self.sorted_estimates[self.upper_order_index]:
            raise A2AnalysisError("bootstrap upper endpoint is inconsistent")
        if (
            not isinstance(self.replicate_stream_sha256, str)
            or len(self.replicate_stream_sha256) != 64
            or any(
                character not in "0123456789abcdef"
                for character in self.replicate_stream_sha256
            )
        ):
            raise A2AnalysisError("replicate stream digest is invalid")


@dataclass(frozen=True, slots=True)
class ComparisonAnalysis:
    comparison_id: str
    group_log_ratios: tuple[GroupLogRatio, ...]
    chemistry_mean_log_ratio: Decimal
    adversarial_mean_log_ratio: Decimal
    pooled_mean_log_ratio: Decimal
    chemistry_ratio: Decimal
    adversarial_ratio: Decimal
    pooled_ratio: Decimal
    bootstrap: BootstrapResult
    minimum_groups_satisfied: bool
    upper_bound_below_zero: bool
    chemistry_target_satisfied: bool
    adversarial_target_satisfied: bool
    passes: bool
    failure_reasons: tuple[str, ...]


def _index(
    dataset: EvaluationDataset,
) -> dict[tuple[CaseKey, str], MethodOutcome]:
    return {(outcome.case, outcome.method_id): outcome for outcome in dataset.outcomes}


def _groups(
    cases: tuple[CaseKey, ...],
) -> tuple[tuple[tuple[str, str], tuple[CaseKey, ...]], ...]:
    result = []
    for key, members in groupby(
        cases, key=lambda item: (item.family_id, item.group_id)
    ):
        result.append((key, tuple(members)))
    return tuple(result)


def _group_ratio_key(item: GroupLogRatio) -> tuple[int, str]:
    return (_family_rank(item.family_id), item.group_id)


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


def _group_method_estimate(
    cases: tuple[CaseKey, ...],
    *,
    method_id: str,
    outcomes: Mapping[tuple[CaseKey, str], MethodOutcome],
) -> GroupMethodEstimate:
    values = []
    for case in cases:
        epoch_count = _verified_epochs(
            outcomes[(case, method_id)],
            context="group method estimate",
        )
        values.append(_log_integer(epoch_count))
    mean = _mean_decimal(values)
    return GroupMethodEstimate(
        family_id=cases[0].family_id,
        group_id=cases[0].group_id,
        method_id=method_id,
        case_count=len(cases),
        mean_log_epochs=mean,
    )


def select_validation_primary_control(
    dataset: EvaluationDataset,
    *,
    control_ids: tuple[str, ...],
) -> ControlSelection:
    """Select one globally coherent validation control.

    A control is selectable only when it is applicable and verified for every
    registered validation case in both families.  Exact score ties are broken
    by ascending method ID.
    """

    if dataset.cohort != "validation":
        raise A2AnalysisError("primary-control selection requires validation")
    if (
        not isinstance(control_ids, tuple)
        or not control_ids
        or control_ids != tuple(sorted(control_ids))
        or len(control_ids) != len(set(control_ids))
    ):
        raise A2AnalysisError("control_ids must be canonical and unique")
    if not set(control_ids) <= set(dataset.method_ids):
        raise A2AnalysisError("control_ids include an unregistered method")
    outcomes = _index(dataset)
    candidates: list[ControlSelection] = []
    for method_id in control_ids:
        group_estimates = []
        try:
            for _, cases in _groups(dataset.cases):
                group_estimates.append(
                    _group_method_estimate(
                        cases, method_id=method_id, outcomes=outcomes
                    )
                )
        except MissingIncumbentError:
            continue
        family_means = []
        for family_id in FAMILY_IDS:
            values = [
                item.mean_log_epochs
                for item in group_estimates
                if item.family_id == family_id
            ]
            if not values:
                raise A2AnalysisError("validation family has no groups")
            family_means.append(_mean_decimal(values))
        global_mean = _mean_decimal(family_means)
        candidates.append(
            ControlSelection(
                method_id=method_id,
                global_mean_log_epochs=global_mean,
                group_estimates=tuple(group_estimates),
            )
        )
    if not candidates:
        raise MissingIncumbentError(
            "no control covers every validation case in both families"
        )
    return min(
        candidates,
        key=lambda item: (item.global_mean_log_epochs, item.method_id),
    )


def select_whole_group_control_envelope(
    dataset: EvaluationDataset,
    *,
    control_ids: tuple[str, ...],
) -> tuple[GroupControlChoice, ...]:
    """Choose one complete control for each whole parent group.

    A method that is unsupported or lacks one verified case is not eligible
    for that group.  The function never selects a different control per case.
    """

    if dataset.cohort != "held-out":
        raise A2AnalysisError("the control envelope requires held-out data")
    if (
        not isinstance(control_ids, tuple)
        or not control_ids
        or control_ids != tuple(sorted(control_ids))
        or len(control_ids) != len(set(control_ids))
    ):
        raise A2AnalysisError("control_ids must be canonical and unique")
    if not set(control_ids) <= set(dataset.method_ids):
        raise A2AnalysisError("control_ids include an unregistered method")
    outcomes = _index(dataset)
    choices = []
    for (family_id, group_id), cases in _groups(dataset.cases):
        candidates = []
        for method_id in control_ids:
            try:
                estimate = _group_method_estimate(
                    cases, method_id=method_id, outcomes=outcomes
                )
            except MissingIncumbentError:
                continue
            candidates.append(estimate)
        if not candidates:
            raise MissingIncumbentError(
                f"no coherent control covers group {family_id}/{group_id}"
            )
        selected = min(
            candidates,
            key=lambda item: (item.mean_log_epochs, item.method_id),
        )
        choices.append(
            GroupControlChoice(
                family_id=family_id,
                group_id=group_id,
                method_id=selected.method_id,
                mean_log_epochs=selected.mean_log_epochs,
            )
        )
    return tuple(choices)


def compute_group_log_ratios(
    dataset: EvaluationDataset,
    *,
    numerator_method_id: str,
    comparator_by_group: Mapping[tuple[str, str], str],
) -> tuple[GroupLogRatio, ...]:
    if dataset.cohort != "held-out":
        raise A2AnalysisError("central comparisons require held-out data")
    if numerator_method_id not in dataset.method_ids:
        raise A2AnalysisError("numerator method is unregistered")
    expected_groups = {key for key, _ in _groups(dataset.cases)}
    if set(comparator_by_group) != expected_groups:
        raise A2AnalysisError("comparator mapping must cover every whole group exactly")
    if not set(comparator_by_group.values()) <= set(dataset.method_ids):
        raise A2AnalysisError("comparator mapping uses an unregistered method")
    outcomes = _index(dataset)
    records = []
    for (family_id, group_id), cases in _groups(dataset.cases):
        comparator_id = comparator_by_group[(family_id, group_id)]
        values = []
        for case in cases:
            numerator = _verified_epochs(
                outcomes[(case, numerator_method_id)],
                context="comparison numerator",
            )
            comparator = _verified_epochs(
                outcomes[(case, comparator_id)],
                context="comparison denominator",
            )
            values.append(_log_ratio(numerator, comparator))
        mean = _mean_decimal(values)
        records.append(
            GroupLogRatio(
                family_id=family_id,
                group_id=group_id,
                numerator_method_id=numerator_method_id,
                comparator_method_id=comparator_id,
                case_count=len(cases),
                mean_log_ratio=mean,
            )
        )
    return tuple(records)


def bootstrap_sample_index(
    *,
    comparison_id: str,
    family_id: str,
    replicate: int,
    draw: int,
    group_count: int,
    seed: int = BOOTSTRAP_SEED,
    domain_prefix: str = BOOTSTRAP_DOMAIN_PREFIX,
) -> int:
    _text("comparison_id", comparison_id)
    if family_id not in FAMILY_IDS:
        raise A2AnalysisError("family_id is invalid")
    for name, value in (
        ("replicate", replicate),
        ("draw", draw),
        ("seed", seed),
    ):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise A2AnalysisError(f"{name} must be a nonnegative integer")
    _positive_integer("group_count", group_count)
    _text("domain_prefix", domain_prefix)
    limit = 2**256 - (2**256 % group_count)
    retry = 0
    while True:
        payload = "|".join(
            (
                domain_prefix,
                str(seed),
                comparison_id,
                family_id,
                str(replicate),
                str(draw),
                str(retry),
            )
        ).encode("ascii")
        value = int.from_bytes(hashlib.sha256(payload).digest(), "big")
        if value < limit:
            return value % group_count
        retry += 1


def bootstrap_group_log_ratios(
    group_log_ratios: tuple[GroupLogRatio, ...],
    *,
    comparison_id: str,
    replicate_count: int,
    lower_order_index: int,
    upper_order_index: int,
    seed: int = BOOTSTRAP_SEED,
) -> BootstrapResult:
    _text("comparison_id", comparison_id)
    _positive_integer("replicate_count", replicate_count)
    for name, index in (
        ("lower_order_index", lower_order_index),
        ("upper_order_index", upper_order_index),
    ):
        if (
            not isinstance(index, int)
            or isinstance(index, bool)
            or index < 0
            or index >= replicate_count
        ):
            raise A2AnalysisError(f"{name} is outside the replicate stream")
    if lower_order_index > upper_order_index:
        raise A2AnalysisError("bootstrap order indices are reversed")
    if not isinstance(group_log_ratios, tuple) or not group_log_ratios:
        raise A2AnalysisError("group_log_ratios must be a nonempty tuple")
    if not all(isinstance(item, GroupLogRatio) for item in group_log_ratios):
        raise TypeError("group_log_ratios must contain GroupLogRatio objects")
    canonical_records = tuple(sorted(group_log_ratios, key=_group_ratio_key))
    observed_keys = {(item.family_id, item.group_id) for item in canonical_records}
    if len(observed_keys) != len(canonical_records):
        raise A2AnalysisError("group log-ratio rows are not unique")
    by_family = {
        family_id: tuple(
            item.mean_log_ratio
            for item in canonical_records
            if item.family_id == family_id
        )
        for family_id in FAMILY_IDS
    }
    if any(not values for values in by_family.values()):
        raise A2AnalysisError("bootstrap requires both central families")
    stream_digest = hashlib.sha256()
    estimates = []
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        for replicate in range(replicate_count):
            family_estimates = []
            for family_id in FAMILY_IDS:
                values = by_family[family_id]
                selected = [
                    values[
                        bootstrap_sample_index(
                            comparison_id=comparison_id,
                            family_id=family_id,
                            replicate=replicate,
                            draw=draw,
                            group_count=len(values),
                            seed=seed,
                        )
                    ]
                    for draw in range(len(values))
                ]
                family_estimates.append(_mean_decimal(selected, context=context))
            estimate = _mean_decimal(family_estimates, context=context)
            _finite("bootstrap estimate", estimate)
            estimates.append(estimate)
            encoded = canonical_decimal_text(estimate).encode("ascii")
            stream_digest.update(len(encoded).to_bytes(8, "big"))
            stream_digest.update(encoded)
    sorted_estimates = tuple(sorted(estimates))
    return BootstrapResult(
        comparison_id=comparison_id,
        replicate_count=replicate_count,
        seed=seed,
        lower_order_index=lower_order_index,
        upper_order_index=upper_order_index,
        lower_log_ratio=sorted_estimates[lower_order_index],
        upper_log_ratio=sorted_estimates[upper_order_index],
        sorted_estimates=sorted_estimates,
        replicate_stream_sha256=stream_digest.hexdigest(),
    )


def analyze_protocol_comparison(
    group_log_ratios: tuple[GroupLogRatio, ...],
    *,
    comparison_id: str,
) -> ComparisonAnalysis:
    """Apply the exact prospective A2 group weighting, bootstrap, and gates."""

    if not isinstance(group_log_ratios, tuple) or not group_log_ratios:
        raise A2AnalysisError("group_log_ratios must be a nonempty tuple")
    if not all(isinstance(item, GroupLogRatio) for item in group_log_ratios):
        raise TypeError("group_log_ratios must contain GroupLogRatio objects")
    canonical_records = tuple(sorted(group_log_ratios, key=_group_ratio_key))
    if len({(item.family_id, item.group_id) for item in canonical_records}) != len(
        canonical_records
    ):
        raise A2AnalysisError("group log-ratio rows are not unique")
    family_values = {
        family_id: tuple(
            item.mean_log_ratio
            for item in canonical_records
            if item.family_id == family_id
        )
        for family_id in FAMILY_IDS
    }
    if any(not values for values in family_values.values()):
        raise A2AnalysisError("comparison requires both central families")
    chemistry_log = _mean_decimal(family_values["chemistry-derived"])
    adversarial_log = _mean_decimal(family_values["adversarial"])
    pooled_log = _mean_decimal((chemistry_log, adversarial_log))
    chemistry_ratio = _exp(chemistry_log)
    adversarial_ratio = _exp(adversarial_log)
    pooled_ratio = _exp(pooled_log)
    bootstrap = bootstrap_group_log_ratios(
        canonical_records,
        comparison_id=comparison_id,
        replicate_count=BOOTSTRAP_REPLICATES,
        lower_order_index=BOOTSTRAP_LOWER_INDEX,
        upper_order_index=BOOTSTRAP_UPPER_INDEX,
        seed=BOOTSTRAP_SEED,
    )
    group_counts = {
        family_id: len(family_values[family_id]) for family_id in FAMILY_IDS
    }
    minimum_groups = all(
        count >= MINIMUM_GROUPS_PER_FAMILY for count in group_counts.values()
    )
    upper_below_zero = bootstrap.upper_log_ratio < Decimal("0")
    chemistry_target = chemistry_ratio <= Decimal("0.95")
    adversarial_target = adversarial_ratio <= Decimal("0.90")
    reasons = []
    if not minimum_groups:
        reasons.append("fewer-than-eight-independent-groups-per-family")
    if not upper_below_zero:
        reasons.append("upper-95-log-ratio-not-below-zero")
    if not chemistry_target:
        reasons.append("chemistry-point-ratio-above-0.95")
    if not adversarial_target:
        reasons.append("adversarial-point-ratio-above-0.90")
    return ComparisonAnalysis(
        comparison_id=comparison_id,
        group_log_ratios=canonical_records,
        chemistry_mean_log_ratio=chemistry_log,
        adversarial_mean_log_ratio=adversarial_log,
        pooled_mean_log_ratio=pooled_log,
        chemistry_ratio=chemistry_ratio,
        adversarial_ratio=adversarial_ratio,
        pooled_ratio=pooled_ratio,
        bootstrap=bootstrap,
        minimum_groups_satisfied=minimum_groups,
        upper_bound_below_zero=upper_below_zero,
        chemistry_target_satisfied=chemistry_target,
        adversarial_target_satisfied=adversarial_target,
        passes=not reasons,
        failure_reasons=tuple(reasons),
    )


def constant_comparator_map(
    dataset: EvaluationDataset,
    method_id: str,
) -> dict[tuple[str, str], str]:
    if method_id not in dataset.method_ids:
        raise A2AnalysisError("constant comparator is unregistered")
    return {key: method_id for key, _ in _groups(dataset.cases)}


def envelope_comparator_map(
    choices: tuple[GroupControlChoice, ...],
) -> dict[tuple[str, str], str]:
    if not isinstance(choices, tuple) or not choices:
        raise A2AnalysisError("choices must be a nonempty tuple")
    result = {}
    for choice in choices:
        key = (choice.family_id, choice.group_id)
        if key in result:
            raise A2AnalysisError("duplicate whole-group envelope choice")
        result[key] = choice.method_id
    return result
