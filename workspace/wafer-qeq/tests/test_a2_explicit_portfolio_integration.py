from __future__ import annotations

from dataclasses import fields, replace
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any

import pytest

import waferqeq_compiler.a2_joint_optimizer as optimizer
from waferqeq_compiler.a2_explicit_portfolio import (
    A2ExplicitCandidatePortfolio,
    A2ExplicitTreeCandidateSpec,
    A2PortfolioSourceBinding,
    explicit_candidate_portfolio_sha256,
    is_explicit_candidate_family,
)
from waferqeq_compiler.a2_joint_optimizer import (
    A2ExplicitPortfolioDevelopmentOptions,
    A2JointDevelopmentOptions,
    A2JointOptimizationError,
    a2_joint_result_sha256,
    candidate_neighborhood_record,
    candidate_neighborhood_sha256,
    certify_development_joint_result,
    encode_a2_joint_result_bytes,
    generate_development_tree_candidates,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.ir import MulticastTree, workload_sha256


ROOT = Path(__file__).resolve().parents[1]
BASE_PROBE_PATH = ROOT / "tools" / "run_experiment017_rectilinear_production_probe.py"
GEOMETRY_RECEIPT_PATH = (
    ROOT
    / "evidence"
    / "experiment017-rectilinear-development-20260727"
    / "rectilinear-primary-sham-geometry-search-receipt.json"
)
CONTRACT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "rectilinear_strict_pair_family_contract_v1.py"
)
LEGACY_NEIGHBORHOOD_SHA256 = {
    1: "b994a0ecb886dcd371dacf14f15f59e9932366e400d44508e5c48632ae0b6fdd",
    2: "de7e512eec5ce29c4dc1d3f5cab3c24ae344fa03d31ddec44293adfbe7cd6e93",
}
LEGACY_RESULT = {
    1: (
        "13c9e592d19aa5c0b6440e55a015a5883609baffcfd2efec77d1ff8520bc5da4",
        24_628,
        5,
    ),
    2: (
        "e52af1b6788d150cc872c566ebd466bdcf02d4fc677772d8d4d553b0bae27bb3",
        69_447,
        9,
    ),
}


class _AlwaysEqualString(str):
    def __eq__(self, other: object) -> bool:
        return True

    def __ne__(self, other: object) -> bool:
        return False

    def __hash__(self) -> int:
        return hash(str(self))


class _AlwaysEqualInt(int):
    def __eq__(self, other: object) -> bool:
        return True

    def __ne__(self, other: object) -> bool:
        return False

    def __lt__(self, other: object) -> bool:
        return False

    def __le__(self, other: object) -> bool:
        return True

    def __ge__(self, other: object) -> bool:
        return True

    def __hash__(self) -> int:
        return hash(int(self))

def _load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


BASE = _load("experiment017_explicit_portfolio_base_probe", BASE_PROBE_PATH)
ALL_MEMBERS, _CORE_MEMBERS = BASE._registry_members()
MEMBERS_BY_PARAMETERS = {
    tuple(member["parameters"][name] for name in ("a", "b", "c")): member
    for member in ALL_MEMBERS
}
GEOMETRY_OUTER = json.loads(GEOMETRY_RECEIPT_PATH.read_text(encoding="utf-8"))
GEOMETRY_BY_ID = {
    record["member_id"]: record
    for record in GEOMETRY_OUTER["receipt"]["member_records"]
}
SOURCE_BINDINGS = (
    A2PortfolioSourceBinding(
        name="geometry-receipt",
        sha256=hashlib.sha256(GEOMETRY_RECEIPT_PATH.read_bytes()).hexdigest(),
    ),
    A2PortfolioSourceBinding(
        name="rectilinear-contract",
        sha256=hashlib.sha256(CONTRACT_PATH.read_bytes()).hexdigest(),
    ),
)


def _geometry_tree(
    member: dict[str, Any],
    *,
    role: int,
    path_id: str,
) -> MulticastTree:
    width = member["canonical_template_mesh"]["width"]
    geometry = GEOMETRY_BY_ID[member["member_id"]]
    path = geometry["paths"][path_id]
    source = member["terminals"][f"role{role}_source"]
    consumer = member["terminals"]["consumer"]
    root = BASE._coordinate_to_pe(width, source)
    terminal = BASE._coordinate_to_pe(width, consumer)
    edges = tuple(
        sorted(
            (
                BASE._coordinate_to_pe(width, edge[0]),
                BASE._coordinate_to_pe(width, edge[1]),
            )
            for edge in path["directed_edges"]
        )
    )
    return MulticastTree(
        value_id=role,
        root_pe=root,
        terminal_pes=tuple(sorted((root, terminal))),
        edges=edges,
    )


def _case(
    a: int,
    b: int,
    c: int,
) -> tuple[Any, Any, Any, Any, A2ExplicitCandidatePortfolio]:
    member = MEMBERS_BY_PARAMETERS[(a, b, c)]
    geometry = GEOMETRY_BY_ID[member["member_id"]]
    assert geometry["fixed_endpoint_status"] == "feasible"
    profile, solved, _ = BASE._solve_initial(
        member,
        payload_words=1,
        capacity_factor=2,
    )
    assert solved.schedule is not None
    scope = BASE._development_scope(solved.schedule, profile)
    spec = A2ExplicitTreeCandidateSpec(
        candidate_id=f"primary-sham-role0-a{a:02d}-b{b:02d}-c{c:02d}",
        tree=_geometry_tree(member, role=0, path_id="A0"),
    )
    portfolio = A2ExplicitCandidatePortfolio(
        portfolio_id=f"experiment017-primary-sham-{member['member_id']}",
        workload_sha256=workload_sha256(solved.schedule.workload),
        entries=(spec,),
        source_bindings=SOURCE_BINDINGS,
    )
    return member, profile, solved.schedule, scope, portfolio


def _explicit_options(
    portfolio: A2ExplicitCandidatePortfolio,
    *,
    max_values_per_move: int,
    max_candidate_solves: int = 320,
) -> A2ExplicitPortfolioDevelopmentOptions:
    return A2ExplicitPortfolioDevelopmentOptions(
        max_candidate_solves=max_candidate_solves,
        max_values_per_move=max_values_per_move,
        explicit_candidate_portfolio=portfolio,
    )


def test_legacy_options_shape_neighborhood_and_result_bytes_are_frozen() -> None:
    assert [item.name for item in fields(A2JointDevelopmentOptions)] == [
        "max_descent_steps",
        "max_candidate_solves",
        "max_values_per_move",
        "exhaustive_options",
    ]
    for max_values_per_move, expected in LEGACY_NEIGHBORHOOD_SHA256.items():
        assert candidate_neighborhood_sha256(max_values_per_move) == expected

    member = MEMBERS_BY_PARAMETERS[(2, 1, 2)]
    profile, solved, _ = BASE._solve_initial(
        member,
        payload_words=1,
        capacity_factor=2,
    )
    assert solved.schedule is not None
    scope = BASE._development_scope(solved.schedule, profile)
    for max_values_per_move, (
        expected_sha,
        expected_length,
        expected_solves,
    ) in LEGACY_RESULT.items():
        result = optimize_development_joint_tree_pack_epoch(
            solved.schedule,
            profile=profile,
            development_scope=scope,
            options=A2JointDevelopmentOptions(
                max_values_per_move=max_values_per_move
            ),
        )
        assert a2_joint_result_sha256(result) == expected_sha
        assert len(encode_a2_joint_result_bytes(result)) == expected_length
        assert result.candidate_solve_count == expected_solves
        assert result.stop_reason == "candidate-portfolio-local-optimum"


def test_augmented_enumerator_has_complete_legacy_prefix() -> None:
    _member, _profile, schedule, scope, portfolio = _case(1, 1, 2)
    legacy = tuple(
        optimizer._enumerate_reroute_trial_identities(
            schedule,
            development_scope=scope,
            max_values_per_move=2,
        )
    )
    augmented = tuple(
        optimizer._enumerate_reroute_trial_identities(
            schedule,
            development_scope=scope,
            max_values_per_move=2,
            explicit_candidate_portfolio=portfolio,
        )
    )
    assert augmented[: len(legacy)] == legacy
    assert any(
        is_explicit_candidate_family(identity.family)
        or is_explicit_candidate_family(identity.secondary_family)
        for identity in augmented[len(legacy) :]
    )
    record = candidate_neighborhood_record(2, portfolio)
    assert record["version"] == 2
    assert (
        record["legacy_candidate_neighborhood_sha256"]
        == LEGACY_NEIGHBORHOOD_SHA256[2]
    )
    assert record["explicit_candidate_portfolio_sha256"] == (
        explicit_candidate_portfolio_sha256(portfolio)
    )


def test_exact_tree_alias_resolves_to_first_legacy_family() -> None:
    _member, _profile, schedule, scope, portfolio = _case(2, 1, 2)
    candidates = generate_development_tree_candidates(
        schedule,
        value_id=0,
        development_scope=scope,
        explicit_candidate_portfolio=portfolio,
    )
    matches = tuple(
        candidate
        for candidate in candidates
        if candidate.tree == portfolio.entries[0].tree
    )
    assert len(matches) == 1
    assert matches[0].family == "congestion-priced-terminal-attachment"
    assert not any(
        is_explicit_candidate_family(candidate.family)
        for candidate in candidates
    )


def test_explicit_result_requires_external_digest_and_certifies() -> None:
    _member, profile, schedule, scope, portfolio = _case(1, 1, 2)
    expected_sha = explicit_candidate_portfolio_sha256(portfolio)
    result = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=scope,
        options=_explicit_options(portfolio, max_values_per_move=2),
    )
    assert result.stop_reason != "candidate-solve-cap"
    assert any(
        portfolio.entries[0].family in trial.families
        for trial in result.trials
    )
    certificate = certify_development_joint_result(
        result,
        profile=profile,
        development_scope=scope,
        expected_explicit_candidate_portfolio_sha256=expected_sha,
    )
    assert certificate.explicit_candidate_portfolio_sha256 == expected_sha
    assert certificate.candidate_neighborhood_sha256 == (
        candidate_neighborhood_sha256(2, portfolio)
    )
    with pytest.raises(
        A2JointOptimizationError,
        match="requires the independently expected",
    ):
        certify_development_joint_result(
            result,
            profile=profile,
            development_scope=scope,
        )
    with pytest.raises(
        A2JointOptimizationError,
        match="differs from the independently expected",
    ):
        certify_development_joint_result(
            result,
            profile=profile,
            development_scope=scope,
            expected_explicit_candidate_portfolio_sha256="0" * 64,
        )


def test_wrong_workload_and_unreachable_late_entry_fail_before_cap() -> None:
    _member, profile, schedule, scope, portfolio = _case(1, 1, 2)
    wrong_workload = replace(portfolio, workload_sha256="0" * 64)
    with pytest.raises(A2JointOptimizationError, match="different workload"):
        optimize_development_joint_tree_pack_epoch(
            schedule,
            profile=profile,
            development_scope=scope,
            options=_explicit_options(
                wrong_workload,
                max_values_per_move=1,
                max_candidate_solves=1,
            ),
        )

    invalid_late_entry = A2ExplicitTreeCandidateSpec(
        candidate_id="value99-invalid-late-entry",
        tree=MulticastTree(
            value_id=99,
            root_pe=0,
            terminal_pes=(0,),
            edges=(),
        ),
    )
    invalid_portfolio = replace(
        portfolio,
        entries=(*portfolio.entries, invalid_late_entry),
    )
    with pytest.raises(A2JointOptimizationError, match="outside the workload"):
        optimize_development_joint_tree_pack_epoch(
            schedule,
            profile=profile,
            development_scope=scope,
            options=_explicit_options(
                invalid_portfolio,
                max_values_per_move=1,
                max_candidate_solves=1,
            ),
        )


def test_mutated_portfolio_is_revalidated_at_optimizer_use_time() -> None:
    _member, profile, schedule, scope, portfolio = _case(1, 1, 2)
    options = _explicit_options(
        portfolio,
        max_values_per_move=1,
        max_candidate_solves=1,
    )
    object.__setattr__(portfolio, "workload_sha256", "0" * 64)

    with pytest.raises(A2JointOptimizationError, match="different workload"):
        generate_development_tree_candidates(
            schedule,
            value_id=0,
            development_scope=scope,
            explicit_candidate_portfolio=portfolio,
        )
    with pytest.raises(A2JointOptimizationError, match="different workload"):
        optimize_development_joint_tree_pack_epoch(
            schedule,
            profile=profile,
            development_scope=scope,
            options=options,
        )

def test_registered_family_with_substituted_tree_is_rejected() -> None:
    _member, profile, schedule, scope, portfolio = _case(1, 1, 2)
    result = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=scope,
        options=_explicit_options(portfolio, max_values_per_move=1),
    )
    source_trial_index = next(
        index
        for index, trial in enumerate(result.trials)
        if (
            trial.phase == "one-value-reroute"
            and trial.value_id == 0
            and trial.family in optimizer.TREE_CANDIDATE_FAMILIES
            and trial.candidate_trees[0] != portfolio.entries[0].tree
        )
    )
    changed_trials = list(result.trials)
    changed_trials[source_trial_index] = replace(
        changed_trials[source_trial_index],
        family=portfolio.entries[0].family,
    )
    with pytest.raises(
        A2JointOptimizationError,
        match="does not resolve to its retained exact tree",
    ):
        replace(result, trials=tuple(changed_trials))


def test_independent_reconstruction_rejects_producer_omission(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _member, profile, schedule, scope, portfolio = _case(1, 1, 2)
    real_generator = optimizer.generate_development_tree_candidates

    def omit_explicit(*args: Any, **kwargs: Any) -> tuple[Any, ...]:
        return tuple(
            candidate
            for candidate in real_generator(*args, **kwargs)
            if not is_explicit_candidate_family(candidate.family)
        )

    monkeypatch.setattr(
        optimizer,
        "generate_development_tree_candidates",
        omit_explicit,
    )
    result = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=scope,
        options=_explicit_options(portfolio, max_values_per_move=1),
    )
    monkeypatch.undo()
    with pytest.raises(
        A2JointOptimizationError,
        match="candidate group differs|unexplained prefix",
    ):
        certify_development_joint_result(
            result,
            profile=profile,
            development_scope=scope,
            expected_explicit_candidate_portfolio_sha256=(
                explicit_candidate_portfolio_sha256(portfolio)
            ),
        )


def test_augmented_cap_prefix_does_not_starve_legacy_candidates() -> None:
    _member, profile, schedule, scope, portfolio = _case(1, 1, 2)
    legacy = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=scope,
        options=A2JointDevelopmentOptions(
            max_candidate_solves=2,
            max_values_per_move=2,
        ),
    )
    augmented = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=scope,
        options=_explicit_options(
            portfolio,
            max_values_per_move=2,
            max_candidate_solves=2,
        ),
    )
    assert legacy.stop_reason == augmented.stop_reason == "candidate-solve-cap"
    assert tuple(
        (
            trial.phase,
            trial.value_id,
            trial.family,
            trial.secondary_value_id,
            trial.secondary_family,
            trial.candidate_trees,
        )
        for trial in augmented.trials
    ) == tuple(
        (
            trial.phase,
            trial.value_id,
            trial.family,
            trial.secondary_value_id,
            trial.secondary_family,
            trial.candidate_trees,
        )
        for trial in legacy.trials
    )

def test_string_subclasses_cannot_spoof_family_or_external_digest() -> None:
    _member, profile, schedule, scope, portfolio = _case(1, 1, 2)
    result = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=scope,
        options=_explicit_options(portfolio, max_values_per_move=1),
    )
    reroute = next(
        trial for trial in result.trials if trial.phase == "one-value-reroute"
    )
    with pytest.raises(
        A2JointOptimizationError,
        match="invalid candidate identity",
    ):
        replace(
            reroute,
            family=_AlwaysEqualString("forged-family-label"),
        )

    with pytest.raises(
        A2JointOptimizationError,
        match="lowercase SHA-256",
    ):
        certify_development_joint_result(
            result,
            profile=profile,
            development_scope=scope,
            expected_explicit_candidate_portfolio_sha256=_AlwaysEqualString(
                explicit_candidate_portfolio_sha256(portfolio)
            ),
        )

def test_serialized_semantic_identity_subclasses_are_rejected() -> None:
    _member, profile, schedule, scope, portfolio = _case(1, 1, 2)
    result = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=scope,
        options=_explicit_options(portfolio, max_values_per_move=1),
    )
    incumbent = result.trials[0]
    reroute = next(
        trial for trial in result.trials if trial.phase == "one-value-reroute"
    )

    with pytest.raises(
        A2JointOptimizationError,
        match="invalid candidate identity",
    ):
        replace(reroute, value_id=_AlwaysEqualInt(999))
    with pytest.raises(
        A2JointOptimizationError,
        match="unknown candidate-trial phase",
    ):
        replace(
            incumbent,
            phase=_AlwaysEqualString("forged-phase"),
        )
    with pytest.raises(
        A2JointOptimizationError,
        match="joint optimizer scope changed",
    ):
        replace(
            result,
            scope=_AlwaysEqualString("forged-scope"),
        )
    with pytest.raises(
        A2JointOptimizationError,
        match="unknown optimizer stop reason",
    ):
        replace(
            result,
            stop_reason=_AlwaysEqualString("forged-stop"),
        )
    with pytest.raises(
        ValueError,
        match="candidate_solve_count must be a nonnegative integer",
    ):
        replace(
            result,
            candidate_solve_count=_AlwaysEqualInt(
                result.candidate_solve_count
            ),
        )
