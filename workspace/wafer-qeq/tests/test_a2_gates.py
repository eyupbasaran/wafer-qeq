from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path

import pytest

from waferqeq_compiler.a2_activation import (
    ACTIVE_STATUS,
    REQUIRED_BINDING_NAMES,
    ActivationBinding,
    ActivationClosure,
    validate_synthetic_a2_activation_fixture,
)
from waferqeq_compiler.a2_analysis import (
    A2_DECIMAL_CONTEXT,
    A2_METHOD_ID,
    FAMILY_IDS,
    A2AnalysisError,
    CaseKey,
    EvaluationDataset,
    GroupControlChoice,
    GroupLogRatio,
    MethodOutcome,
    compute_group_log_ratios,
    envelope_comparator_map,
    select_whole_group_control_envelope,
)
from waferqeq_compiler.a2_gate_scope import (
    GATE_SCOPE_SCHEMA,
    GATE_SCOPE_VERSION,
    A2GateScope,
    open_synthetic_gate_scope_fixture,
)
from waferqeq_compiler.a2_methods import REQUIRED_CONTROL_IDS, REQUIRED_METHOD_IDS
from waferqeq_compiler.a2_gates import (
    FACTORIAL_METHOD_IDS,
    analyze_adversarial_robustness,
    analyze_exact_quality,
    analyze_factorial_gate,
    analyze_gap_recovery,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = (
    ROOT / "docs/paper/a2-cmps-evaluation-protocol-v1-freeze-candidate.json"
)
CONTROL_IDS = tuple(sorted(REQUIRED_CONTROL_IDS))
FAST_CONTROL_ID = CONTROL_IDS[0]
SLOW_CONTROL_ID = CONTROL_IDS[1]
ALL_METHOD_IDS = tuple(sorted(REQUIRED_METHOD_IDS))


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _canonical(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _scope_record(*, cohort: str) -> dict[str, object]:
    groups = []
    for family_id in FAMILY_IDS:
        for group_index in range(8):
            case_count = 7 if group_index < 2 else 6
            cases = []
            for case_index in range(case_count):
                identity = f"{family_id}-{group_index:02d}-{case_index:02d}"
                cases.append(
                    {
                        "case_id": f"case-{case_index:02d}",
                        "case_manifest_sha256": _digest(
                            f"case-manifest-{identity}"
                        ),
                        "input_artifact_sha256": _digest(f"input-{identity}"),
                        "required_method_ids": list(ALL_METHOD_IDS),
                        "applicable_method_ids": list(ALL_METHOD_IDS),
                        "exact_quality_membership": {
                            "certified_optimum_epochs": 10,
                            "optimum_receipt_sha256": _digest(
                                f"optimum-{identity}"
                            ),
                        },
                        "certified_lower_bound": {
                            "certified_lower_bound_epochs": 5,
                            "lower_bound_receipt_sha256": _digest(
                                f"lower-bound-{identity}"
                            ),
                        },
                    }
                )
            groups.append(
                {
                    "family_id": family_id,
                    "group_id": f"{family_id}-group-{group_index:02d}",
                    "grammar_id": (
                        None
                        if family_id == "chemistry-derived"
                        else f"grammar-{group_index % 3}"
                    ),
                    "cases": cases,
                }
            )
    return {
        "schema": GATE_SCOPE_SCHEMA,
        "version": GATE_SCOPE_VERSION,
        "protocol_id": "waferqeq-a2-cmps-evaluation-v1",
        "scope_id": f"synthetic-{cohort}-gate-scope",
        "cohort_id": cohort,
        "method_registry_sha256": _digest("method-registry"),
        "split_seed_record_sha256": _digest("split-seed-record"),
        "groups": groups,
    }


def _actual_bindings(scope_payload: bytes) -> dict[str, str]:
    scope = json.loads(scope_payload)
    values = {name: _digest(f"binding-{name}") for name in REQUIRED_BINDING_NAMES}
    values["cohort-manifest"] = hashlib.sha256(scope_payload).hexdigest()
    values["method-adapter-registry"] = scope["method_registry_sha256"]
    values["split-seed-record"] = scope["split_seed_record_sha256"]
    return values


def _artifact_payloads(scope_payload: bytes) -> dict[str, bytes]:
    payloads = {
        name: f"binding-{name}".encode("ascii")
        for name in REQUIRED_BINDING_NAMES
    }
    payloads["cohort-manifest"] = scope_payload
    payloads["method-adapter-registry"] = b"method-registry"
    payloads["split-seed-record"] = b"split-seed-record"
    return payloads


def _active_protocol(actual_bindings: dict[str, str]) -> bytes:
    record = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    record["document_status"] = ACTIVE_STATUS
    record["activation_contract"]["current_status"] = ACTIVE_STATUS
    record["cohort_contract"]["held_out_group_counts"] = dict.fromkeys(
        FAMILY_IDS, 8
    )
    record["cohort_contract"]["validation_group_counts"] = dict.fromkeys(
        FAMILY_IDS, 8
    )
    for binding_name, section, field in (
        ("cohort-manifest", "cohort_contract", "group_manifest_sha256"),
        ("split-seed-record", "cohort_contract", "split_seed_record_sha256"),
        (
            "method-adapter-registry",
            "method_registry",
            "registry_manifest_sha256",
        ),
        (
            "a2-optimizer-source-closure",
            "a2_search_contract",
            "optimizer_source_sha256",
        ),
        (
            "price-and-repair-rule",
            "a2_search_contract",
            "price_and_repair_rule_sha256",
        ),
        (
            "numeric-budget-profiles",
            "budget_contract",
            "numeric_profiles_manifest_sha256",
        ),
        (
            "host-environment-isolation-manifest",
            "execution_contract",
            "host_environment_manifest_sha256",
        ),
        (
            "seed-and-restart-manifest",
            "execution_contract",
            "seed_and_restart_manifest_sha256",
        ),
    ):
        record[section][field] = actual_bindings[binding_name]
    record["activation_blockers"] = []
    return _canonical(record)


def _open_scope(cohort: str = "held-out") -> A2GateScope:
    scope_payload = _canonical(_scope_record(cohort=cohort))
    artifact_payloads = _artifact_payloads(scope_payload)
    actual = {
        name: hashlib.sha256(payload).hexdigest()
        for name, payload in artifact_payloads.items()
    }
    protocol = _active_protocol(actual)
    closure = ActivationClosure(
        activation_id=f"synthetic-{cohort}-gate-activation",
        protocol_sha256=hashlib.sha256(protocol).hexdigest(),
        activated_utc="2026-08-09T12:00:00Z",
        bindings=tuple(
            ActivationBinding(name=name, sha256=actual[name])
            for name in REQUIRED_BINDING_NAMES
        ),
    )
    validation = validate_synthetic_a2_activation_fixture(
        cohort=cohort,
        protocol_payload=protocol,
        closure=closure,
        artifact_payloads=artifact_payloads,
    )
    return open_synthetic_gate_scope_fixture(
        validation=validation,
        protocol_payload=protocol,
        scope_payload=scope_payload,
    )


@pytest.fixture(scope="module")
def held_out_scope() -> A2GateScope:
    return _open_scope()


def _case_key(case: CaseKey) -> tuple[int, str, str]:
    return (FAMILY_IDS.index(case.family_id), case.group_id, case.case_id)


def _outcome_key(outcome: MethodOutcome) -> tuple[int, str, str, str]:
    return (*_case_key(outcome.case), outcome.method_id)


def _scope_case_keys(scope: A2GateScope) -> tuple[CaseKey, ...]:
    return tuple(CaseKey(*identity) for identity in scope.case_identities)


def _dataset(
    scope: A2GateScope,
    *,
    method_ids: tuple[str, ...],
    epochs: Callable[[CaseKey, str], int],
    cases: tuple[CaseKey, ...] | None = None,
    cohort: str | None = None,
) -> EvaluationDataset:
    selected_cases = _scope_case_keys(scope) if cases is None else cases
    outcomes = tuple(
        sorted(
            (
                MethodOutcome(
                    case=case,
                    method_id=method_id,
                    applicable=True,
                    status="verified",
                    occupied_epochs=epochs(case, method_id),
                )
                for case in selected_cases
                for method_id in method_ids
            ),
            key=_outcome_key,
        )
    )
    return EvaluationDataset(
        cohort=scope.cohort_id if cohort is None else cohort,
        method_ids=method_ids,
        cases=selected_cases,
        outcomes=outcomes,
    )


def _factorial_dataset(scope: A2GateScope) -> EvaluationDataset:
    values = dict.fromkeys(FACTORIAL_METHOD_IDS, 16)
    values.update({
        A2_METHOD_ID: 8,
        "a2-ablation-ps": 10,
        "a2-ablation-tp": 12,
        "a2-ablation-ts": 11,
    })
    return _dataset(
        scope,
        method_ids=FACTORIAL_METHOD_IDS,
        epochs=lambda _case, method_id: values[method_id],
    )


def _control_dataset(
    scope: A2GateScope,
    *,
    epochs: Callable[[CaseKey, str], int] | None = None,
) -> EvaluationDataset:
    if epochs is None:
        values = dict.fromkeys(CONTROL_IDS, 12)
        values[A2_METHOD_ID] = 5
        values[FAST_CONTROL_ID] = 10

        def default_epochs(_case: CaseKey, method_id: str) -> int:
            return values[method_id]

        epochs = default_epochs
    return _dataset(
        scope,
        method_ids=tuple(sorted((A2_METHOD_ID, *CONTROL_IDS))),
        epochs=epochs,
    )


def _control_envelope(
    dataset: EvaluationDataset,
) -> tuple[GroupControlChoice, ...]:
    return select_whole_group_control_envelope(
        dataset,
        control_ids=CONTROL_IDS,
    )


def _control_ratios(
    dataset: EvaluationDataset,
    envelope: tuple[GroupControlChoice, ...],
) -> tuple[GroupLogRatio, ...]:
    return compute_group_log_ratios(
        dataset,
        numerator_method_id=A2_METHOD_ID,
        comparator_by_group=envelope_comparator_map(envelope),
    )


def test_exact_quality_uses_scope_optima_and_binds_result(
    held_out_scope: A2GateScope,
) -> None:
    high_gap = {
        family_id: set(
            tuple(
                case
                for case in _scope_case_keys(held_out_scope)
                if case.family_id == family_id
            )[-3:]
        )
        for family_id in FAMILY_IDS
    }
    dataset = _dataset(
        held_out_scope,
        method_ids=(A2_METHOD_ID,),
        epochs=lambda case, _method: 12
        if case in high_gap[case.family_id]
        else 11,
    )

    gate = analyze_exact_quality(held_out_scope, dataset)

    assert gate.passes
    assert gate.scope_sha256 == held_out_scope.scope_sha256
    assert gate.cohort_id == "held-out"
    assert not gate.evidence_eligible
    assert all(item.case_count == 50 for item in gate.family_results)
    assert all(
        item.median_relative_gap == Decimal("0.1")
        for item in gate.family_results
    )
    assert all(
        item.p95_relative_gap == Decimal("0.2")
        for item in gate.family_results
    )
    assert all(
        case.exact_optimum_epochs == 10
        and len(case.optimum_receipt_sha256) == 64
        for family in gate.family_results
        for case in family.cases
    )


def test_exact_quality_nearest_rank_failure_is_family_specific(
    held_out_scope: A2GateScope,
) -> None:
    adversarial = tuple(
        case
        for case in _scope_case_keys(held_out_scope)
        if case.family_id == "adversarial"
    )
    high_gap = set(adversarial[-3:])
    dataset = _dataset(
        held_out_scope,
        method_ids=(A2_METHOD_ID,),
        epochs=lambda case, _method: 13 if case in high_gap else 10,
    )
    gate = analyze_exact_quality(held_out_scope, dataset)
    assert not gate.passes
    assert gate.failure_reasons == (
        "adversarial:p95-relative-gap-above-0.20-or-missing",
    )


def test_exact_quality_rejects_candidate_below_scope_optimum(
    held_out_scope: A2GateScope,
) -> None:
    first = _scope_case_keys(held_out_scope)[0]
    dataset = _dataset(
        held_out_scope,
        method_ids=(A2_METHOD_ID,),
        epochs=lambda case, _method: 9 if case == first else 10,
    )
    with pytest.raises(A2AnalysisError, match="cannot beat"):
        analyze_exact_quality(held_out_scope, dataset)


@pytest.mark.parametrize("attack", ("deletion", "substitution", "extra"))
def test_gates_reject_caller_selected_case_sets(
    held_out_scope: A2GateScope,
    attack: str,
) -> None:
    cases = list(_scope_case_keys(held_out_scope))
    if attack == "deletion":
        cases.pop()
    elif attack == "substitution":
        original = cases[0]
        cases[0] = CaseKey(
            original.family_id,
            original.group_id,
            "case-substitution",
        )
    else:
        first = cases[0]
        cases.append(CaseKey(first.family_id, first.group_id, "case-extra"))
    attacked = tuple(sorted(cases, key=_case_key))
    dataset = _dataset(
        held_out_scope,
        method_ids=(A2_METHOD_ID,),
        epochs=lambda _case, _method: 10,
        cases=attacked,
    )
    with pytest.raises(A2AnalysisError, match="exact activated gate scope"):
        analyze_exact_quality(held_out_scope, dataset)


def test_scope_and_dataset_cohorts_are_not_interchangeable(
    held_out_scope: A2GateScope,
) -> None:
    validation_dataset = _dataset(
        held_out_scope,
        method_ids=(A2_METHOD_ID,),
        epochs=lambda _case, _method: 10,
        cohort="validation",
    )
    with pytest.raises(A2AnalysisError, match="cohort differs"):
        analyze_exact_quality(held_out_scope, validation_dataset)

    validation_scope = _open_scope("validation")
    proper_validation_dataset = _dataset(
        validation_scope,
        method_ids=(A2_METHOD_ID,),
        epochs=lambda _case, _method: 10,
    )
    with pytest.raises(A2AnalysisError, match="held-out A2GateScope"):
        analyze_exact_quality(validation_scope, proper_validation_dataset)
    with pytest.raises(TypeError, match="already-open"):
        analyze_exact_quality(object(), proper_validation_dataset)  # type: ignore[arg-type]


def test_factorial_gate_uses_every_scope_case_and_one_arm_per_group(
    held_out_scope: A2GateScope,
) -> None:
    gate = analyze_factorial_gate(
        held_out_scope,
        _factorial_dataset(held_out_scope),
    )
    assert gate.passes
    assert gate.scope_sha256 == held_out_scope.scope_sha256
    assert len(gate.pairwise_choices) == len(held_out_scope.groups)
    assert {item.method_id for item in gate.pairwise_choices} == {
        "a2-ablation-ps"
    }
    assert gate.comparison.upper_bound_below_zero


def test_factorial_rejects_missing_arm_and_missing_outcome(
    held_out_scope: A2GateScope,
) -> None:
    missing_arm_ids = tuple(
        item
        for item in FACTORIAL_METHOD_IDS
        if item != "a2-ablation-t"
    )
    values = dict.fromkeys(missing_arm_ids, 16)
    values.update({
        A2_METHOD_ID: 8,
        "a2-ablation-ps": 10,
        "a2-ablation-tp": 12,
        "a2-ablation-ts": 11,
    })
    missing_arm = _dataset(
        held_out_scope,
        method_ids=missing_arm_ids,
        epochs=lambda _case, method_id: values[method_id],
    )
    with pytest.raises(A2AnalysisError, match="omits required gate methods"):
        analyze_factorial_gate(held_out_scope, missing_arm)

    complete = _factorial_dataset(held_out_scope)
    with pytest.raises(A2AnalysisError, match="not rectangular"):
        EvaluationDataset(
            cohort=complete.cohort,
            method_ids=complete.method_ids,
            cases=complete.cases,
            outcomes=complete.outcomes[:-1],
        )

    failed_arm = EvaluationDataset(
        cohort=complete.cohort,
        method_ids=complete.method_ids,
        cases=complete.cases,
        outcomes=tuple(
            replace(item, status="wall-cap", occupied_epochs=None)
            if item.case == complete.cases[0]
            and item.method_id == "a2-ablation-none"
            else item
            for item in complete.outcomes
        ),
    )
    with pytest.raises(A2AnalysisError, match="factorial required rectangle"):
        analyze_factorial_gate(held_out_scope, failed_arm)


def test_gap_recovery_is_full_scope_unclamped_and_group_coherent(
    held_out_scope: A2GateScope,
) -> None:
    first = _scope_case_keys(held_out_scope)[0]
    values = dict.fromkeys(CONTROL_IDS, 12)
    values[A2_METHOD_ID] = 5
    values[FAST_CONTROL_ID] = 10
    dataset = _control_dataset(
        held_out_scope,
        epochs=lambda case, method_id: 12
        if case == first and method_id == A2_METHOD_ID
        else values[method_id],
    )
    envelope = _control_envelope(dataset)

    gate = analyze_gap_recovery(
        held_out_scope,
        dataset,
        whole_group_envelope=envelope,
    )

    assert gate.passes
    assert gate.scope_case_count == len(held_out_scope.case_identities)
    assert len(gate.cases) == gate.scope_case_count
    assert all(
        item.certified_lower_bound_epochs == 5
        and len(item.lower_bound_receipt_sha256) == 64
        for item in gate.cases
    )
    assert len(gate.eligible_estimates) == gate.scope_case_count
    assert gate.excluded_zero_room_cases == 0
    assert gate.eligible_estimates[0].recovered_fraction < 0
    assert {
        (item.family_id, item.group_id, item.case_id)
        for item in gate.eligible_estimates
    } == set(held_out_scope.case_identities)


def test_gap_recovery_exact_one_third_and_internal_zero_room_rule(
    held_out_scope: A2GateScope,
) -> None:
    boundary_values = dict.fromkeys(CONTROL_IDS, 9)
    boundary_values[A2_METHOD_ID] = 7
    boundary_values[FAST_CONTROL_ID] = 8
    boundary_dataset = _control_dataset(
        held_out_scope,
        epochs=lambda _case, method_id: boundary_values[method_id],
    )
    boundary = analyze_gap_recovery(
        held_out_scope,
        boundary_dataset,
        whole_group_envelope=_control_envelope(boundary_dataset),
    )
    with localcontext(A2_DECIMAL_CONTEXT) as context:
        expected = context.divide(Decimal(1), Decimal(3))
    assert boundary.median_recovered_fraction == expected
    assert boundary.passes

    first = _scope_case_keys(held_out_scope)[0]

    def zero_room_epochs(case: CaseKey, method_id: str) -> int:
        if method_id == A2_METHOD_ID:
            return 5
        if method_id == SLOW_CONTROL_ID:
            return 12
        if method_id == FAST_CONTROL_ID:
            return 5 if case == first else 10
        return 12

    zero_room_dataset = _control_dataset(
        held_out_scope,
        epochs=zero_room_epochs,
    )
    zero_room = analyze_gap_recovery(
        held_out_scope,
        zero_room_dataset,
        whole_group_envelope=_control_envelope(zero_room_dataset),
    )
    assert zero_room.excluded_zero_room_cases == 1
    assert (
        len(zero_room.eligible_estimates) + zero_room.excluded_zero_room_cases
        == zero_room.scope_case_count
    )


def test_gap_recovery_rejects_incomplete_or_fabricated_envelope(
    held_out_scope: A2GateScope,
) -> None:
    dataset = _control_dataset(held_out_scope)
    envelope = _control_envelope(dataset)
    with pytest.raises(A2AnalysisError, match="identities differ"):
        analyze_gap_recovery(
            held_out_scope,
            dataset,
            whole_group_envelope=envelope[:-1],
        )

    first = envelope[0]
    wrong_group = (
        GroupControlChoice(
            family_id=first.family_id,
            group_id=f"{first.group_id}-substitution",
            method_id=first.method_id,
            mean_log_epochs=first.mean_log_epochs,
        ),
        *envelope[1:],
    )
    with pytest.raises(A2AnalysisError, match="identities differ"):
        analyze_gap_recovery(
            held_out_scope,
            dataset,
            whole_group_envelope=wrong_group,
        )

    wrong_mean = (
        GroupControlChoice(
            family_id=first.family_id,
            group_id=first.group_id,
            method_id=first.method_id,
            mean_log_epochs=first.mean_log_epochs + Decimal("0.1"),
        ),
        *envelope[1:],
    )
    with pytest.raises(A2AnalysisError, match="mean differs"):
        analyze_gap_recovery(
            held_out_scope,
            dataset,
            whole_group_envelope=wrong_mean,
        )

    weaker = tuple(
        GroupControlChoice(
            family_id=choice.family_id,
            group_id=choice.group_id,
            method_id=SLOW_CONTROL_ID,
            mean_log_epochs=next(
                candidate.mean_log_epochs
                for candidate in select_whole_group_control_envelope(
                    dataset,
                    control_ids=(SLOW_CONTROL_ID,),
                )
                if candidate.family_id == choice.family_id
                and candidate.group_id == choice.group_id
            ),
        )
        for choice in envelope
    )
    with pytest.raises(A2AnalysisError, match="internally selected strongest"):
        analyze_gap_recovery(
            held_out_scope,
            dataset,
            whole_group_envelope=weaker,
        )


def test_gap_recovery_uses_scope_lower_bound(
    held_out_scope: A2GateScope,
) -> None:
    first = _scope_case_keys(held_out_scope)[0]
    values = dict.fromkeys(CONTROL_IDS, 12)
    values[A2_METHOD_ID] = 5
    values[FAST_CONTROL_ID] = 10
    dataset = _control_dataset(
        held_out_scope,
        epochs=lambda case, method_id: 4
        if case == first and method_id == A2_METHOD_ID
        else values[method_id],
    )
    with pytest.raises(A2AnalysisError, match="activated certified lower bound"):
        analyze_gap_recovery(
            held_out_scope,
            dataset,
            whole_group_envelope=_control_envelope(dataset),
        )


def test_robustness_derives_registered_grammars_from_scope(
    held_out_scope: A2GateScope,
) -> None:
    dataset = _control_dataset(held_out_scope)
    envelope = _control_envelope(dataset)
    gate = analyze_adversarial_robustness(
        held_out_scope,
        dataset,
        whole_group_envelope=envelope,
    )
    assert gate.passes
    assert gate.scope_sha256 == held_out_scope.scope_sha256
    assert len(gate.group_log_ratios) == len(held_out_scope.groups)
    assert gate.grammar_ids == held_out_scope.adversarial_grammar_ids
    assert {item.grammar_id for item in gate.adversarial_groups} == set(
        held_out_scope.adversarial_grammar_ids
    )


def test_robustness_rejects_omitted_grammar_and_bad_group_identity(
    held_out_scope: A2GateScope,
) -> None:
    grammar_by_group = {
        group.group_id: group.grammar_id
        for group in held_out_scope.groups
        if group.family_id == "adversarial"
    }
    omitted_cases = tuple(
        case
        for case in _scope_case_keys(held_out_scope)
        if not (
            case.family_id == "adversarial"
            and grammar_by_group[case.group_id] == "grammar-2"
        )
    )
    values = dict.fromkeys(CONTROL_IDS, 12)
    values[A2_METHOD_ID] = 5
    values[FAST_CONTROL_ID] = 10
    omitted_dataset = _dataset(
        held_out_scope,
        method_ids=tuple(sorted((A2_METHOD_ID, *CONTROL_IDS))),
        epochs=lambda _case, method_id: values[method_id],
        cases=omitted_cases,
    )
    with pytest.raises(A2AnalysisError, match="exact activated gate scope"):
        analyze_adversarial_robustness(
            held_out_scope,
            omitted_dataset,
            whole_group_envelope=_control_envelope(omitted_dataset),
        )

    cases_with_extra = tuple(
        sorted(
            (
                *_scope_case_keys(held_out_scope),
                CaseKey("adversarial", "zz-extra-group", "case-00"),
            ),
            key=_case_key,
        )
    )
    extra_dataset = _dataset(
        held_out_scope,
        method_ids=tuple(sorted((A2_METHOD_ID, *CONTROL_IDS))),
        epochs=lambda _case, method_id: values[method_id],
        cases=cases_with_extra,
    )
    with pytest.raises(A2AnalysisError, match="exact activated gate scope"):
        analyze_adversarial_robustness(
            held_out_scope,
            extra_dataset,
            whole_group_envelope=_control_envelope(extra_dataset),
        )


def test_robustness_rejects_incomplete_envelope_and_unfavorable_direction(
    held_out_scope: A2GateScope,
) -> None:
    dataset = _control_dataset(held_out_scope)
    envelope = _control_envelope(dataset)
    with pytest.raises(A2AnalysisError, match="identities differ"):
        analyze_adversarial_robustness(
            held_out_scope,
            dataset,
            whole_group_envelope=envelope[:-1],
        )

    values = dict.fromkeys(CONTROL_IDS, 12)
    values[A2_METHOD_ID] = 8
    values[FAST_CONTROL_ID] = 10
    unfavorable = _control_dataset(
        held_out_scope,
        epochs=lambda case, method_id: 12
        if case.family_id == "adversarial" and method_id == A2_METHOD_ID
        else values[method_id],
    )
    gate = analyze_adversarial_robustness(
        held_out_scope,
        unfavorable,
        whole_group_envelope=_control_envelope(unfavorable),
    )
    assert not gate.passes
    assert all(not item.direction_below_one for item in gate.leave_one_out)
