"""Bounded development-only joint tree, packing, and epoch descent.

This module is an algorithmic A2 kernel, not an activation or evidence path.
For each move emitted by one fixed deterministic one- and two-value tree
portfolio, it reoptimizes packing and causal epochs for the complete workload
with the full
fixed-tree A2 exhaustive oracle.  It accepts only a strict decrease of the
independently verifier-derived scientific metrics plus exact semantic-byte
tie-break.

The implementation requires a private-constructor development scope bound to
the exact workload, abstract profile, protocol authorization, and singleton
development provenance.  It performs no file or dataset access and marks
every result and certificate evidence ineligible.  Completion is only over
the fixed candidate portfolio; it never claims all-tree locality or global
joint optimality.  Its exact solver is intentionally bounded to tiny
development and synthetic cases.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator
from dataclasses import InitVar, dataclass, field
import hashlib
import heapq
import json
from typing import Callable

from .a2_activation import A2Authorization
from .a2_explicit_portfolio import (
    A2ExplicitCandidatePortfolio,
    explicit_candidate_families,
    explicit_candidate_for_family,
    explicit_candidate_portfolio_record,
    explicit_candidate_portfolio_sha256,
    explicit_family_is_registered,
    is_explicit_candidate_family,
)
from .a2_objective import (
    A2Objective,
    evaluate_a2_objective,
    objective_record,
)
from .exact_fixed_tree import fixed_tree_sha256
from .ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from .lexicographic_fixed_tree import (
    FixedTreeExhaustiveOptions,
    FixedTreeLexicographicExhaustiveResult,
    exhaustive_lexicographic_result_sha256,
    solve_fixed_tree_lexicographic_exhaustive,
)
from .verify import verify_multicast_trees


A2_DEVELOPMENT_SCOPE = (
    "a2-joint-tree-pack-epoch-development-synthetic-v2"
)
A2_DEVELOPMENT_OPTIMIZER_SCOPE_SCHEMA = (
    "waferqeq.a2-development-optimizer-scope"
)
A2_DEVELOPMENT_OPTIMIZER_SCOPE_VERSION = 2
_OPEN_DEVELOPMENT_OPTIMIZER_SCOPE_TOKEN = object()
_A2_DESCENT_CERTIFICATE_MINT_TOKEN = object()
TREE_CANDIDATE_FAMILIES = (
    "pruned-xy",
    "pruned-yx",
    "shortest-path-union",
    "congestion-priced-terminal-attachment",
)
MAX_VALUES_PER_MOVE = frozenset({1, 2})
CANDIDATE_NEIGHBORHOOD_SCHEMA = (
    "waferqeq.a2-development-candidate-neighborhood"
)
CANDIDATE_NEIGHBORHOOD_VERSION = 1
CANDIDATE_NEIGHBORHOOD_EXPLICIT_VERSION = 2
CANDIDATE_NEIGHBORHOOD_ORDER = (
    "incumbent-then-one-value-by-value-family-then-two-value-by-"
    "increasing-value-pair-and-family-cartesian-product-v1"
)
CANDIDATE_SELECTION_RULE = (
    "best-strict-selection-tuple-across-complete-configured-neighborhood-v1"
)
TRIAL_DISPOSITIONS = {
    "accepted",
    "dominated",
    "duplicate-state",
    "not-improving",
    "solver-capped",
    "solver-infeasible",
}
STOP_REASONS = {
    "candidate-solve-cap",
    "candidate-portfolio-local-optimum",
    "descent-step-cap",
}


class A2JointOptimizationError(ValueError):
    """Raised when a development optimizer result cannot be certified."""


def _positive_integer(name: str, value: object) -> None:
    if type(value) is not int or value <= 0:
        raise ValueError(f"{name} must be a positive integer")


def _sha256(name: str, value: object) -> None:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise A2JointOptimizationError(
            f"{name} must be a lowercase SHA-256 digest"
        )


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def candidate_neighborhood_record(
    max_values_per_move: int,
    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None = None,
) -> dict[str, object]:
    if (
        type(max_values_per_move) is not int
        or max_values_per_move not in MAX_VALUES_PER_MOVE
    ):
        raise ValueError("max_values_per_move must be exactly 1 or 2")
    if (
        explicit_candidate_portfolio is not None
        and type(
            explicit_candidate_portfolio
        ) is not A2ExplicitCandidatePortfolio
    ):
        raise TypeError(
            "explicit_candidate_portfolio must be an "
            "A2ExplicitCandidatePortfolio or None"
        )
    phases = ["incumbent-repack", "one-value-reroute"]
    if max_values_per_move == 2:
        phases.append("two-value-reroute")
    record: dict[str, object] = {
        "schema": CANDIDATE_NEIGHBORHOOD_SCHEMA,
        "version": CANDIDATE_NEIGHBORHOOD_VERSION,
        "max_values_per_move": max_values_per_move,
        "tree_candidate_family_order": list(TREE_CANDIDATE_FAMILIES),
        "phase_order": phases,
        "candidate_order": CANDIDATE_NEIGHBORHOOD_ORDER,
        "selection_rule": CANDIDATE_SELECTION_RULE,
    }
    if explicit_candidate_portfolio is None:
        return record
    explicit_families = explicit_candidate_families(
        explicit_candidate_portfolio
    )
    explicit_phases = [
        "incumbent-repack",
        "legacy-one-value-reroute",
    ]
    if max_values_per_move == 2:
        explicit_phases.append("legacy-two-value-reroute")
    explicit_phases.append("explicit-one-value-reroute")
    if max_values_per_move == 2:
        explicit_phases.append("explicit-involving-two-value-reroute")
    return {
        **record,
        "version": CANDIDATE_NEIGHBORHOOD_EXPLICIT_VERSION,
        "tree_candidate_family_order": [
            *TREE_CANDIDATE_FAMILIES,
            *explicit_families,
        ],
        "phase_order": explicit_phases,
        "candidate_order": (
            "incumbent-then-complete-legacy-one-value-then-complete-legacy-"
            "two-value-if-enabled-then-explicit-one-value-then-explicit-"
            "involving-two-value-if-enabled-v2"
        ),
        "explicit_candidate_merge_order": (
            "complete-legacy-neighborhood-prefix-then-explicit-one-value-"
            "then-explicit-involving-two-value-v1"
        ),
        "explicit_candidate_alias_policy": (
            "deduplicate-by-exact-tree-and-resolve-to-incumbent-first-then-"
            "first-legacy-family-else-explicit-local-identity-v2"
        ),
        "legacy_candidate_neighborhood_sha256": hashlib.sha256(
            _canonical_bytes(record)
        ).hexdigest(),
        "explicit_candidate_entry_count": len(explicit_families),
        "explicit_candidate_portfolio_sha256": (
            explicit_candidate_portfolio_sha256(
                explicit_candidate_portfolio
            )
        ),
    }


def candidate_neighborhood_sha256(
    max_values_per_move: int,
    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None = None,
) -> str:
    return hashlib.sha256(
        _canonical_bytes(
            candidate_neighborhood_record(
                max_values_per_move,
                explicit_candidate_portfolio,
            )
        )
    ).hexdigest()


def _family_is_syntactically_allowed(family: object) -> bool:
    if type(family) is not str:
        return False
    return (
        family in TREE_CANDIDATE_FAMILIES
        or is_explicit_candidate_family(family)
    )


def _family_is_registered_for_portfolio(
    family: object,
    portfolio: A2ExplicitCandidatePortfolio | None,
) -> bool:
    if type(family) is not str:
        return False
    if family in TREE_CANDIDATE_FAMILIES:
        return True
    return (
        portfolio is not None
        and explicit_family_is_registered(portfolio, family)
    )


def _require_development_provenance(workload: WorkloadIR) -> None:
    if (
        type(workload.provenance) is not tuple
        or len(workload.provenance) != 1
        or type(workload.provenance[0]) is not tuple
        or workload.provenance[0] != ("cohort", "development")
        or any(type(value) is not str for value in workload.provenance[0])
    ):
        raise A2JointOptimizationError(
            "development provenance must be exactly the singleton "
            "('cohort', 'development') entry"
        )


def _development_optimizer_scope_record_from_fields(
    *,
    exact_workload_sha256: str,
    exact_abstract_profile_sha256: str,
    protocol_sha256: str,
    cohort: str,
    evidence_eligible: bool,
) -> dict[str, object]:
    return {
        "schema": A2_DEVELOPMENT_OPTIMIZER_SCOPE_SCHEMA,
        "version": A2_DEVELOPMENT_OPTIMIZER_SCOPE_VERSION,
        "workload_sha256": exact_workload_sha256,
        "abstract_profile_sha256": exact_abstract_profile_sha256,
        "protocol_sha256": protocol_sha256,
        "cohort": cohort,
        "evidence_eligible": evidence_eligible,
    }


@dataclass(frozen=True, slots=True, init=False)
class A2DevelopmentOptimizerScope:
    """Opaque authorization-bound scope for synthetic development search."""

    workload_sha256: str
    abstract_profile_sha256: str
    protocol_sha256: str
    scope_sha256: str
    cohort: str
    evidence_eligible: bool

    def __init__(
        self,
        *,
        workload_sha256: str,
        abstract_profile_sha256: str,
        protocol_sha256: str,
        scope_sha256: str,
        cohort: str,
        evidence_eligible: bool,
        _token: object,
    ) -> None:
        if _token is not _OPEN_DEVELOPMENT_OPTIMIZER_SCOPE_TOKEN:
            raise TypeError(
                "A2DevelopmentOptimizerScope can only be constructed by "
                "open_development_optimizer_scope"
            )
        for name, value in (
            ("workload_sha256", workload_sha256),
            ("abstract_profile_sha256", abstract_profile_sha256),
            ("protocol_sha256", protocol_sha256),
            ("scope_sha256", scope_sha256),
        ):
            _sha256(name, value)
            object.__setattr__(self, name, value)
        if type(cohort) is not str or cohort != "development":
            raise A2JointOptimizationError(
                "development optimizer scope cohort changed"
            )
        if evidence_eligible is not False:
            raise A2JointOptimizationError(
                "development optimizer scope cannot authorize evidence"
            )
        object.__setattr__(self, "cohort", cohort)
        object.__setattr__(self, "evidence_eligible", evidence_eligible)


def development_optimizer_scope_record(
    scope: A2DevelopmentOptimizerScope,
) -> dict[str, object]:
    """Return the canonical scope record, excluding its self-digest."""

    if type(scope) is not A2DevelopmentOptimizerScope:
        raise TypeError(
            "scope must be an A2DevelopmentOptimizerScope"
        )
    for name in (
        "workload_sha256",
        "abstract_profile_sha256",
        "protocol_sha256",
        "scope_sha256",
    ):
        _sha256(name, getattr(scope, name))
    if (
        type(scope.cohort) is not str
        or scope.cohort != "development"
        or scope.evidence_eligible is not False
    ):
        raise A2JointOptimizationError(
            "development optimizer scope claim boundary changed"
        )
    record = _development_optimizer_scope_record_from_fields(
        exact_workload_sha256=scope.workload_sha256,
        exact_abstract_profile_sha256=scope.abstract_profile_sha256,
        protocol_sha256=scope.protocol_sha256,
        cohort=scope.cohort,
        evidence_eligible=scope.evidence_eligible,
    )
    if hashlib.sha256(_canonical_bytes(record)).hexdigest() != scope.scope_sha256:
        raise A2JointOptimizationError(
            "development optimizer scope digest is inconsistent"
        )
    return record


def open_development_optimizer_scope(
    workload: WorkloadIR,
    profile: AbstractProfile,
    authorization: A2Authorization,
) -> A2DevelopmentOptimizerScope:
    """Bind synthetic development authority to exact workload/profile bytes."""

    if type(workload) is not WorkloadIR:
        raise TypeError("workload must be exactly a WorkloadIR")
    if type(profile) is not AbstractProfile:
        raise TypeError("profile must be exactly an AbstractProfile")
    if type(authorization) is not A2Authorization:
        raise TypeError("authorization must be exactly an A2Authorization")
    WorkloadIR.__post_init__(workload)
    AbstractProfile.__post_init__(profile)
    A2Authorization.__post_init__(authorization)
    _require_development_provenance(workload)
    if (
        type(authorization.cohort) is not str
        or authorization.cohort != "development"
        or type(authorization.authorization_status) is not str
        or authorization.authorization_status != "development-only"
        or authorization.structural_validation_passed is not True
        or authorization.activation_closure_sha256 is not None
        or authorization.confirmatory_eligible is not False
        or authorization.evidence_eligible is not False
    ):
        raise A2JointOptimizationError(
            "authorization is not exact development-only authority"
        )
    _sha256("authorization protocol_sha256", authorization.protocol_sha256)
    exact_workload_digest = workload_sha256(workload)
    exact_profile_digest = abstract_profile_sha256(profile)
    record = _development_optimizer_scope_record_from_fields(
        exact_workload_sha256=exact_workload_digest,
        exact_abstract_profile_sha256=exact_profile_digest,
        protocol_sha256=authorization.protocol_sha256,
        cohort="development",
        evidence_eligible=False,
    )
    scope_digest = hashlib.sha256(_canonical_bytes(record)).hexdigest()
    return A2DevelopmentOptimizerScope(
        workload_sha256=exact_workload_digest,
        abstract_profile_sha256=exact_profile_digest,
        protocol_sha256=authorization.protocol_sha256,
        scope_sha256=scope_digest,
        cohort="development",
        evidence_eligible=False,
        _token=_OPEN_DEVELOPMENT_OPTIMIZER_SCOPE_TOKEN,
    )


def require_development_optimizer_scope(
    scope: A2DevelopmentOptimizerScope,
    workload: WorkloadIR,
    profile: AbstractProfile | None = None,
) -> A2DevelopmentOptimizerScope:
    """Recompute every available binding before each development-only use."""

    if type(scope) is not A2DevelopmentOptimizerScope:
        raise TypeError(
            "development_scope must be an A2DevelopmentOptimizerScope"
        )
    if type(workload) is not WorkloadIR:
        raise TypeError("workload must be exactly a WorkloadIR")
    if profile is not None and type(profile) is not AbstractProfile:
        raise TypeError("profile must be exactly an AbstractProfile")
    WorkloadIR.__post_init__(workload)
    if profile is not None:
        AbstractProfile.__post_init__(profile)
    _require_development_provenance(workload)
    for name in (
        "workload_sha256",
        "abstract_profile_sha256",
        "protocol_sha256",
        "scope_sha256",
    ):
        _sha256(name, getattr(scope, name))
    if (
        type(scope.cohort) is not str
        or scope.cohort != "development"
        or scope.evidence_eligible is not False
    ):
        raise A2JointOptimizationError(
            "development optimizer scope claim boundary changed"
        )
    observed_scope_digest = hashlib.sha256(
        _canonical_bytes(development_optimizer_scope_record(scope))
    ).hexdigest()
    if observed_scope_digest != scope.scope_sha256:
        raise A2JointOptimizationError(
            "development optimizer scope digest is inconsistent"
        )
    if workload_sha256(workload) != scope.workload_sha256:
        raise A2JointOptimizationError(
            "development optimizer scope workload digest differs"
        )
    if (
        profile is not None
        and abstract_profile_sha256(profile)
        != scope.abstract_profile_sha256
    ):
        raise A2JointOptimizationError(
            "development optimizer scope profile digest differs"
        )
    return scope


@dataclass(frozen=True, slots=True)
class A2TreeCandidate:
    """One concrete deterministic multicast-tree candidate."""

    family: str
    tree: MulticastTree

    def __post_init__(self) -> None:
        if not _family_is_syntactically_allowed(self.family):
            raise A2JointOptimizationError("unknown A2 tree-candidate family")
        if type(self.tree) is not MulticastTree:
            raise TypeError("tree must be a MulticastTree")


@dataclass(frozen=True, slots=True)
class A2JointDevelopmentOptions:
    """Hard bounds for the tiny development-only descent kernel."""

    max_descent_steps: int = 8
    max_candidate_solves: int = 128
    max_values_per_move: int = 2
    exhaustive_options: FixedTreeExhaustiveOptions = field(
        default_factory=FixedTreeExhaustiveOptions
    )

    def __post_init__(self) -> None:
        _positive_integer("max_descent_steps", self.max_descent_steps)
        _positive_integer(
            "max_candidate_solves",
            self.max_candidate_solves,
        )
        candidate_neighborhood_record(self.max_values_per_move)
        if type(self.exhaustive_options) is not FixedTreeExhaustiveOptions:
            raise TypeError(
                "exhaustive_options must be FixedTreeExhaustiveOptions"
            )
        for name in (
            "max_events",
            "max_layer_states",
            "max_epoch_action_combinations",
            "max_slot_subsets_per_state",
        ):
            _positive_integer(
                f"exhaustive_options.{name}",
                getattr(self.exhaustive_options, name),
            )


@dataclass(frozen=True, slots=True)
class A2ExplicitPortfolioDevelopmentOptions(A2JointDevelopmentOptions):
    """Opt-in hard bounds retaining one exact preregistered portfolio."""

    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None = None

    def __post_init__(self) -> None:
        A2JointDevelopmentOptions.__post_init__(self)
        if type(self.explicit_candidate_portfolio) is not (
            A2ExplicitCandidatePortfolio
        ):
            raise TypeError(
                "explicit_candidate_portfolio must be exactly an "
                "A2ExplicitCandidatePortfolio"
            )
        candidate_neighborhood_record(
            self.max_values_per_move,
            self.explicit_candidate_portfolio,
        )


def _explicit_portfolio_from_options(
    options: A2JointDevelopmentOptions,
) -> A2ExplicitCandidatePortfolio | None:
    if type(options) is A2JointDevelopmentOptions:
        return None
    if type(options) is A2ExplicitPortfolioDevelopmentOptions:
        portfolio = options.explicit_candidate_portfolio
        if type(portfolio) is not A2ExplicitCandidatePortfolio:
            raise TypeError(
                "explicit_candidate_portfolio must be exactly an "
                "A2ExplicitCandidatePortfolio"
            )
        return portfolio
    raise TypeError(
        "options must be exactly A2JointDevelopmentOptions or "
        "A2ExplicitPortfolioDevelopmentOptions"
    )


def _validated_explicit_portfolio_from_options(
    options: A2JointDevelopmentOptions,
) -> A2ExplicitCandidatePortfolio | None:
    A2JointDevelopmentOptions.__post_init__(options)
    portfolio = _explicit_portfolio_from_options(options)
    if portfolio is not None:
        if type(portfolio) is not A2ExplicitCandidatePortfolio:
            raise TypeError(
                "explicit_candidate_portfolio must be exactly an "
                "A2ExplicitCandidatePortfolio"
            )
        candidate_neighborhood_record(
            options.max_values_per_move,
            portfolio,
        )
    return portfolio


@dataclass(frozen=True, slots=True)
class A2CandidateTrial:
    """One concrete fixed-tree repack/reschedule query and its disposition."""

    attempt_index: int
    iteration: int
    phase: str
    value_id: int | None
    family: str
    secondary_value_id: int | None
    secondary_family: str | None
    candidate_trees: tuple[MulticastTree, ...]
    trees_sha256: str
    solver_invoked: bool
    solver_result: FixedTreeLexicographicExhaustiveResult
    objective: A2Objective | None
    disposition: str

    def __post_init__(self) -> None:
        for name in ("attempt_index", "iteration"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        if type(self.phase) is not str or self.phase not in {
            "incumbent-repack", "one-value-reroute", "two-value-reroute"
        }:
            raise A2JointOptimizationError("unknown candidate-trial phase")
        if self.phase == "incumbent-repack":
            if (
                self.value_id is not None
                or type(self.family) is not str
                or self.family != "incumbent"
                or self.secondary_value_id is not None
                or self.secondary_family is not None
            ):
                raise A2JointOptimizationError(
                    "incumbent repack has invalid candidate identity"
                )
        elif self.phase == "one-value-reroute":
            if (
                type(self.value_id) is not int
                or self.value_id < 0
                or not _family_is_syntactically_allowed(self.family)
                or self.secondary_value_id is not None
                or self.secondary_family is not None
            ):
                raise A2JointOptimizationError(
                    "one-value reroute has invalid candidate identity"
                )
        else:
            if (
                type(self.value_id) is not int
                or self.value_id < 0
                or not _family_is_syntactically_allowed(self.family)
                or type(self.secondary_value_id) is not int
                or self.secondary_value_id <= self.value_id
                or not _family_is_syntactically_allowed(self.secondary_family)
            ):
                raise A2JointOptimizationError(
                    "two-value reroute has invalid canonical candidate identity"
                )
        if (
            type(self.candidate_trees) is not tuple
            or not self.candidate_trees
            or not all(
                type(tree) is MulticastTree
                for tree in self.candidate_trees
            )
        ):
            raise TypeError(
                "candidate_trees must be a nonempty tuple of trees"
            )
        for tree in self.candidate_trees:
            MulticastTree.__post_init__(tree)
        if tuple(tree.value_id for tree in self.candidate_trees) != tuple(
            range(len(self.candidate_trees))
        ):
            raise A2JointOptimizationError(
                "candidate trees are not aligned with value indices"
            )
        if any(
            value_id >= len(self.candidate_trees) for value_id in self.value_ids
        ):
            raise A2JointOptimizationError(
                "candidate identity value is outside candidate trees"
            )
        _sha256("trees_sha256", self.trees_sha256)
        if type(self.solver_invoked) is not bool:
            raise TypeError("solver_invoked must be bool")
        if type(self.solver_result) is not FixedTreeLexicographicExhaustiveResult:
            raise TypeError(
                "solver_result must be an exhaustive fixed-tree result"
            )
        FixedTreeLexicographicExhaustiveResult.__post_init__(self.solver_result)
        if type(self.solver_result.status) is not str:
            raise TypeError("solver result status must be exactly str")
        if type(self.disposition) is not str:
            raise TypeError("trial disposition must be exactly str")
        if self.solver_result.status == "optimal":
            if type(self.objective) is not A2Objective:
                raise A2JointOptimizationError(
                    "optimal trial lacks its verifier-derived objective"
                )
            A2Objective.__post_init__(self.objective)
            if self.disposition not in {
                "accepted",
                "dominated",
                "duplicate-state",
                "not-improving",
            }:
                raise A2JointOptimizationError(
                    "optimal trial has invalid disposition"
                )
        else:
            if self.objective is not None:
                raise A2JointOptimizationError(
                    "non-optimal trial cannot contain an objective"
                )
            if self.disposition != f"solver-{self.solver_result.status}":
                raise A2JointOptimizationError(
                    "non-optimal trial disposition differs from solver status"
                )
        if self.disposition not in TRIAL_DISPOSITIONS:
            raise A2JointOptimizationError("unknown trial disposition")

    @property
    def value_ids(self) -> tuple[int, ...]:
        if self.value_id is None:
            return ()
        if self.secondary_value_id is None:
            return (self.value_id,)
        return (self.value_id, self.secondary_value_id)

    @property
    def families(self) -> tuple[str, ...]:
        if self.value_id is None:
            return ()
        if self.secondary_family is None:
            return (self.family,)
        return (self.family, self.secondary_family)


@dataclass(frozen=True, slots=True)
class A2StrictDescentStep:
    """One independently replayable strict incumbent transition."""

    iteration: int
    accepted_attempt_index: int
    before_schedule_sha256: str
    after_schedule_sha256: str
    before_objective: A2Objective
    after_objective: A2Objective

    def __post_init__(self) -> None:
        for name in ("iteration", "accepted_attempt_index"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        _sha256(
            "before_schedule_sha256",
            self.before_schedule_sha256,
        )
        _sha256("after_schedule_sha256", self.after_schedule_sha256)
        if (
            type(self.before_objective) is not A2Objective
            or type(self.after_objective) is not A2Objective
        ):
            raise TypeError("descent objectives must be A2Objective values")
        A2Objective.__post_init__(self.before_objective)
        A2Objective.__post_init__(self.after_objective)
        if not (
            self.after_objective.selection_tuple
            < self.before_objective.selection_tuple
        ):
            raise A2JointOptimizationError(
                "accepted transition is not a strict A2-objective descent"
            )


@dataclass(frozen=True, slots=True)
class A2JointDevelopmentResult:
    """A complete bounded development search result with exact retained state."""

    initial_schedule: ScheduleIR
    initial_objective: A2Objective
    final_schedule: ScheduleIR
    final_objective: A2Objective
    trials: tuple[A2CandidateTrial, ...]
    descent_steps: tuple[A2StrictDescentStep, ...]
    candidate_solve_count: int
    options: A2JointDevelopmentOptions
    stop_reason: str
    development_scope_sha256: str
    scope: str = A2_DEVELOPMENT_SCOPE
    evidence_eligible: bool = False
    all_pair_local_optimality_claimed: bool = False

    def __post_init__(self) -> None:
        if type(self.scope) is not str or self.scope != A2_DEVELOPMENT_SCOPE:
            raise A2JointOptimizationError("joint optimizer scope changed")
        _sha256(
            "development_scope_sha256",
            self.development_scope_sha256,
        )
        if self.evidence_eligible is not False:
            raise A2JointOptimizationError(
                "development optimizer results cannot be evidence eligible"
            )
        if self.all_pair_local_optimality_claimed is not False:
            raise A2JointOptimizationError(
                "configured pair portfolio cannot claim all-pair locality"
            )
        if (
            type(self.initial_schedule) is not ScheduleIR
            or type(self.final_schedule) is not ScheduleIR
        ):
            raise TypeError("result schedules must be ScheduleIR values")
        if (
            type(self.initial_objective) is not A2Objective
            or type(self.final_objective) is not A2Objective
        ):
            raise TypeError("result objectives must be A2Objective values")
        ScheduleIR.__post_init__(self.initial_schedule)
        ScheduleIR.__post_init__(self.final_schedule)
        A2Objective.__post_init__(self.initial_objective)
        A2Objective.__post_init__(self.final_objective)
        if type(self.trials) is not tuple or not all(
            type(item) is A2CandidateTrial for item in self.trials
        ):
            raise TypeError("trials must contain A2CandidateTrial values")
        for trial in self.trials:
            A2CandidateTrial.__post_init__(trial)
        if type(self.descent_steps) is not tuple or not all(
            type(item) is A2StrictDescentStep
            for item in self.descent_steps
        ):
            raise TypeError(
                "descent_steps must contain A2StrictDescentStep values"
            )
        for step in self.descent_steps:
            A2StrictDescentStep.__post_init__(step)
        if (
            type(self.candidate_solve_count) is not int
            or self.candidate_solve_count < 0
        ):
            raise ValueError(
                "candidate_solve_count must be a nonnegative integer"
            )
        portfolio = _validated_explicit_portfolio_from_options(self.options)
        for trial in self.trials:
            for value_id, family in zip(
                trial.value_ids,
                trial.families,
                strict=True,
            ):
                if not _family_is_registered_for_portfolio(
                    family,
                    portfolio,
                ):
                    raise A2JointOptimizationError(
                        "trial family is not registered by retained options"
                    )
                if family not in TREE_CANDIDATE_FAMILIES:
                    spec = (
                        explicit_candidate_for_family(portfolio, family)
                        if portfolio is not None
                        else None
                    )
                    if (
                        spec is None
                        or trial.candidate_trees[value_id] != spec.tree
                    ):
                        raise A2JointOptimizationError(
                            "explicit trial family does not resolve to its "
                            "retained exact tree"
                        )
        if self.candidate_solve_count > self.options.max_candidate_solves:
            raise A2JointOptimizationError(
                "candidate solve count exceeds its retained hard cap"
            )
        if len(self.descent_steps) > self.options.max_descent_steps:
            raise A2JointOptimizationError(
                "descent-step count exceeds its retained hard cap"
            )
        if type(self.stop_reason) is not str or self.stop_reason not in STOP_REASONS:
            raise A2JointOptimizationError("unknown optimizer stop reason")
        if (
            self.stop_reason == "candidate-solve-cap"
            and self.candidate_solve_count
            != self.options.max_candidate_solves
        ):
            raise A2JointOptimizationError(
                "candidate-solve-cap stop does not equal its retained cap"
            )
        if (
            self.stop_reason == "descent-step-cap"
            and len(self.descent_steps) != self.options.max_descent_steps
        ):
            raise A2JointOptimizationError(
                "descent-step-cap stop does not equal its retained cap"
            )


@dataclass(frozen=True, slots=True)
class A2DevelopmentDescentCertificate:
    """Independent replay result for one development optimizer execution."""

    result_sha256: str
    initial_schedule_sha256: str
    final_schedule_sha256: str
    candidate_attempt_count: int
    candidate_solve_count: int
    strict_descent_step_count: int
    candidate_solve_cap: int
    strict_descent_step_cap: int
    development_scope_sha256: str
    candidate_neighborhood_sha256: str
    max_values_per_move: int
    explicit_candidate_portfolio_sha256: str | None = None
    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None = field(
        default=None,
        repr=False,
    )
    _mint_token: InitVar[object] = None
    verifier_replayed: bool = True
    strict_descent_replayed: bool = True
    deterministic_candidate_sequence_replayed: bool = True
    termination_replayed: bool = True
    all_tree_local_optimality_claimed: bool = False
    all_pair_local_optimality_claimed: bool = False
    global_joint_optimality_claimed: bool = False
    scope: str = A2_DEVELOPMENT_SCOPE
    evidence_eligible: bool = False

    def __post_init__(self, _mint_token: object) -> None:
        for name in (
            "result_sha256",
            "initial_schedule_sha256",
            "final_schedule_sha256",
            "development_scope_sha256",
            "candidate_neighborhood_sha256",
        ):
            _sha256(name, getattr(self, name))
        candidate_neighborhood_record(self.max_values_per_move)
        legacy_neighborhood_sha256 = candidate_neighborhood_sha256(
            self.max_values_per_move
        )
        portfolio = self.explicit_candidate_portfolio
        if portfolio is None:
            if self.explicit_candidate_portfolio_sha256 is not None:
                raise A2JointOptimizationError(
                    "legacy certificate cannot retain an explicit digest"
                )
            if self.candidate_neighborhood_sha256 != legacy_neighborhood_sha256:
                raise A2JointOptimizationError(
                    "legacy certificate candidate-neighborhood digest is "
                    "inconsistent"
                )
        else:
            if type(portfolio) is not A2ExplicitCandidatePortfolio:
                raise TypeError(
                    "certificate explicit portfolio must be exactly an "
                    "A2ExplicitCandidatePortfolio"
                )
            if self.explicit_candidate_portfolio_sha256 is None:
                raise A2JointOptimizationError(
                    "explicit certificate lacks its portfolio digest"
                )
            _sha256(
                "explicit_candidate_portfolio_sha256",
                self.explicit_candidate_portfolio_sha256,
            )
            if self.explicit_candidate_portfolio_sha256 != (
                explicit_candidate_portfolio_sha256(portfolio)
            ):
                raise A2JointOptimizationError(
                    "certificate explicit portfolio digest is inconsistent"
                )
            if self.candidate_neighborhood_sha256 != (
                candidate_neighborhood_sha256(
                    self.max_values_per_move,
                    portfolio,
                )
            ):
                raise A2JointOptimizationError(
                    "certificate explicit candidate neighborhood is "
                    "inconsistent"
                )
        for name in (
            "candidate_attempt_count",
            "candidate_solve_count",
            "strict_descent_step_count",
        ):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")
        for name in (
            "candidate_solve_cap",
            "strict_descent_step_cap",
        ):
            _positive_integer(name, getattr(self, name))
        if self.candidate_solve_count > self.candidate_solve_cap:
            raise A2JointOptimizationError(
                "certified candidate solve count exceeds its hard cap"
            )
        if self.strict_descent_step_count > self.strict_descent_step_cap:
            raise A2JointOptimizationError(
                "certified descent-step count exceeds its hard cap"
            )
        if (
            self.verifier_replayed is not True
            or self.strict_descent_replayed is not True
            or self.deterministic_candidate_sequence_replayed is not True
            or self.termination_replayed is not True
        ):
            raise A2JointOptimizationError(
                "development certificate must replay verifier, descent, "
                "candidate sequence, and termination"
            )
        if (
            self.all_tree_local_optimality_claimed is not False
            or self.all_pair_local_optimality_claimed is not False
            or self.global_joint_optimality_claimed is not False
        ):
            raise A2JointOptimizationError(
                "development certificate is limited to the fixed candidate "
                "portfolio and cannot claim all-tree, all-pair, or global "
                "optimality"
            )
        if type(self.scope) is not str or self.scope != A2_DEVELOPMENT_SCOPE:
            raise A2JointOptimizationError("certificate scope changed")
        if self.evidence_eligible is not False:
            raise A2JointOptimizationError(
                "development certificate cannot be evidence eligible"
            )
        if _mint_token is not _A2_DESCENT_CERTIFICATE_MINT_TOKEN:
            raise TypeError(
                "A2DevelopmentDescentCertificate can only be minted by "
                "certify_development_joint_result"
            )


def _neighbors(mesh: MeshSpec, pe: int) -> tuple[int, ...]:
    x, y = mesh.coordinates(pe)
    result = []
    for next_x, next_y in (
        (x - 1, y),
        (x + 1, y),
        (x, y - 1),
        (x, y + 1),
    ):
        if 0 <= next_x < mesh.width and 0 <= next_y < mesh.height:
            result.append(mesh.rank(next_x, next_y))
    return tuple(sorted(result))


def _dimension_order_path(
    mesh: MeshSpec,
    source: int,
    terminal: int,
    *,
    horizontal_first: bool,
) -> tuple[int, ...]:
    x, y = mesh.coordinates(source)
    terminal_x, terminal_y = mesh.coordinates(terminal)
    path = [source]

    def move_x() -> None:
        nonlocal x
        while x != terminal_x:
            x += 1 if terminal_x > x else -1
            path.append(mesh.rank(x, y))

    def move_y() -> None:
        nonlocal y
        while y != terminal_y:
            y += 1 if terminal_y > y else -1
            path.append(mesh.rank(x, y))

    if horizontal_first:
        move_x()
        move_y()
    else:
        move_y()
        move_x()
    return tuple(path)


def _path_union_tree(
    workload: WorkloadIR,
    value_id: int,
    *,
    horizontal_first: bool,
) -> MulticastTree:
    demand = workload.demands[value_id]
    edges: set[tuple[int, int]] = set()
    for terminal in sorted(demand.terminal_pes):
        path = _dimension_order_path(
            workload.mesh,
            demand.source_pe,
            terminal,
            horizontal_first=horizontal_first,
        )
        edges.update(zip(path, path[1:]))
    return MulticastTree(
        value_id=value_id,
        root_pe=demand.source_pe,
        terminal_pes=demand.terminal_pes,
        edges=tuple(sorted(edges)),
    )


def _attachment_path(
    mesh: MeshSpec,
    tree_nodes: set[int],
    terminal: int,
    *,
    edge_cost: Callable[[int, int], int],
) -> tuple[int, ...]:
    best: dict[int, tuple[int, int, tuple[int, ...]]] = {}
    frontier: list[tuple[int, int, tuple[int, ...], int]] = []
    for node in sorted(tree_nodes):
        key = (0, 0, (node,))
        best[node] = key
        heapq.heappush(frontier, (*key, node))
    while frontier:
        cost, hops, path, node = heapq.heappop(frontier)
        if best.get(node) != (cost, hops, path):
            continue
        if node == terminal:
            return path
        for neighbor in _neighbors(mesh, node):
            if neighbor in tree_nodes:
                continue
            step_cost = edge_cost(node, neighbor)
            _positive_integer("tree attachment edge cost", step_cost)
            candidate = (
                cost + step_cost,
                hops + 1,
                path + (neighbor,),
            )
            if neighbor not in best or candidate < best[neighbor]:
                best[neighbor] = candidate
                heapq.heappush(
                    frontier,
                    (*candidate, neighbor),
                )
    raise A2JointOptimizationError("mesh terminal is unreachable")


def _terminal_attachment_tree(
    workload: WorkloadIR,
    value_id: int,
    *,
    edge_cost: Callable[[int, int], int],
) -> MulticastTree:
    demand = workload.demands[value_id]
    tree_nodes = {demand.source_pe}
    edges: set[tuple[int, int]] = set()
    terminal_order = tuple(
        sorted(
            demand.terminal_pes,
            key=lambda pe: (
                workload.mesh.manhattan(demand.source_pe, pe),
                pe,
            ),
        )
    )
    for terminal in terminal_order:
        if terminal in tree_nodes:
            continue
        path = _attachment_path(
            workload.mesh,
            tree_nodes,
            terminal,
            edge_cost=edge_cost,
        )
        for sender, receiver in zip(path, path[1:]):
            edges.add((sender, receiver))
            tree_nodes.add(receiver)
    return MulticastTree(
        value_id=value_id,
        root_pe=demand.source_pe,
        terminal_pes=demand.terminal_pes,
        edges=tuple(sorted(edges)),
    )


def _family_tree(
    schedule: ScheduleIR,
    value_id: int,
    family: str,
) -> MulticastTree:
    workload = schedule.workload
    if family == "pruned-xy":
        return _path_union_tree(
            workload,
            value_id,
            horizontal_first=True,
        )
    if family == "pruned-yx":
        return _path_union_tree(
            workload,
            value_id,
            horizontal_first=False,
        )
    if family == "shortest-path-union":
        return _terminal_attachment_tree(
            workload,
            value_id,
            edge_cost=lambda _sender, _receiver: 1,
        )
    if family == "congestion-priced-terminal-attachment":
        link_batches = Counter(
            (batch.sender_pe, batch.receiver_pe)
            for batch in schedule.batches
        )
        payload = workload.demands[value_id].payload_words
        return _terminal_attachment_tree(
            workload,
            value_id,
            edge_cost=lambda sender, receiver: (
                1 + payload * link_batches[(sender, receiver)]
            ),
        )
    raise A2JointOptimizationError("unknown A2 tree-candidate family")


def _require_explicit_candidate_portfolio_for_schedule(
    schedule: ScheduleIR,
    portfolio: A2ExplicitCandidatePortfolio,
) -> None:
    if type(portfolio) is not A2ExplicitCandidatePortfolio:
        raise TypeError(
            "explicit_candidate_portfolio must be exactly an "
            "A2ExplicitCandidatePortfolio"
        )
    A2ExplicitCandidatePortfolio.__post_init__(portfolio)
    if portfolio.workload_sha256 != workload_sha256(schedule.workload):
        raise A2JointOptimizationError(
            "explicit candidate portfolio is bound to a different workload"
        )
    for entry in portfolio.entries:
        value_id = entry.tree.value_id
        if not 0 <= value_id < len(schedule.workload.demands):
            raise A2JointOptimizationError(
                "explicit candidate value is outside the workload"
            )
        candidate_trees = list(schedule.trees)
        candidate_trees[value_id] = entry.tree
        verify_multicast_trees(
            schedule.workload,
            tuple(candidate_trees),
        )


def generate_development_tree_candidates(
    schedule: ScheduleIR,
    *,
    value_id: int,
    development_scope: A2DevelopmentOptimizerScope,
    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None = None,
) -> tuple[A2TreeCandidate, ...]:
    """Generate unique deterministic real tree candidates for one value."""

    if type(schedule) is not ScheduleIR:
        raise TypeError("schedule must be a ScheduleIR")
    ScheduleIR.__post_init__(schedule)
    require_development_optimizer_scope(
        development_scope,
        schedule.workload,
    )
    if (
        type(value_id) is not int
        or not 0 <= value_id < len(schedule.workload.demands)
    ):
        raise ValueError("value_id is outside the workload")
    if explicit_candidate_portfolio is not None:
        _require_explicit_candidate_portfolio_for_schedule(
            schedule,
            explicit_candidate_portfolio,
        )

    incumbent = schedule.trees[value_id]
    seen = {incumbent}
    candidates: list[A2TreeCandidate] = []
    for family in TREE_CANDIDATE_FAMILIES:
        tree = _family_tree(schedule, value_id, family)
        if tree in seen:
            continue
        candidate_trees = list(schedule.trees)
        candidate_trees[value_id] = tree
        verify_multicast_trees(
            schedule.workload,
            tuple(candidate_trees),
        )
        seen.add(tree)
        candidates.append(A2TreeCandidate(family=family, tree=tree))
    if explicit_candidate_portfolio is None:
        return tuple(candidates)
    for entry in explicit_candidate_portfolio.entries:
        tree = entry.tree
        if tree.value_id != value_id or tree in seen:
            continue
        candidate_trees = list(schedule.trees)
        candidate_trees[value_id] = tree
        verify_multicast_trees(
            schedule.workload,
            tuple(candidate_trees),
        )
        seen.add(tree)
        candidates.append(A2TreeCandidate(family=entry.family, tree=tree))
    return tuple(candidates)


@dataclass(frozen=True, slots=True)
class _CachedSolve:
    result: FixedTreeLexicographicExhaustiveResult
    objective: A2Objective | None


@dataclass(frozen=True, slots=True)
class _TrialDraft:
    iteration: int
    phase: str
    value_id: int | None
    family: str
    secondary_value_id: int | None
    secondary_family: str | None
    candidate_trees: tuple[MulticastTree, ...]
    trees_sha256: str
    solver_invoked: bool
    solver_result: FixedTreeLexicographicExhaustiveResult
    objective: A2Objective | None
    duplicate_state: bool


def _tree_record(tree: MulticastTree) -> dict[str, object]:
    return {
        "value_id": tree.value_id,
        "root_pe": tree.root_pe,
        "terminal_pes": list(tree.terminal_pes),
        "edges": [list(edge) for edge in tree.edges],
    }


def a2_joint_result_record(
    result: A2JointDevelopmentResult,
) -> dict[str, object]:
    """Return a canonical audit record; exact states remain in the result."""

    if type(result) is not A2JointDevelopmentResult:
        raise TypeError("result must be an A2JointDevelopmentResult")
    A2JointDevelopmentResult.__post_init__(result)
    portfolio = _validated_explicit_portfolio_from_options(result.options)
    return {
        "scope": result.scope,
        **(
            {
                "explicit_candidate_portfolio": (
                    explicit_candidate_portfolio_record(portfolio)
                ),
                "explicit_candidate_portfolio_sha256": (
                    explicit_candidate_portfolio_sha256(portfolio)
                ),
            }
            if portfolio is not None
            else {}
        ),
        "development_scope_sha256": (
            result.development_scope_sha256
        ),
        "evidence_eligible": result.evidence_eligible,
        "initial_schedule_sha256": schedule_sha256(
            result.initial_schedule
        ),
        "initial_objective": objective_record(result.initial_objective),
        "final_schedule_sha256": schedule_sha256(result.final_schedule),
        "final_objective": objective_record(result.final_objective),
        "candidate_solve_count": result.candidate_solve_count,
        "candidate_neighborhood": candidate_neighborhood_record(
            result.options.max_values_per_move,
            portfolio,
        ),
        "candidate_neighborhood_sha256": candidate_neighborhood_sha256(
            result.options.max_values_per_move,
            portfolio,
        ),
        "hard_caps": {
            "candidate_solve_cap": result.options.max_candidate_solves,
            "strict_descent_step_cap": result.options.max_descent_steps,
            "max_values_per_move": result.options.max_values_per_move,
            "fixed_tree_exhaustive": {
                "max_epoch_action_combinations": (
                    result.options.exhaustive_options
                    .max_epoch_action_combinations
                ),
                "max_events": result.options.exhaustive_options.max_events,
                "max_layer_states": (
                    result.options.exhaustive_options.max_layer_states
                ),
                "max_slot_subsets_per_state": (
                    result.options.exhaustive_options
                    .max_slot_subsets_per_state
                ),
            },
        },
        "stop_reason": result.stop_reason,
        "claim_boundary": {
            "deterministic_fixed_portfolio_only": True,
            "one_value_portfolio_is_exact_prefix": True,
            **(
                {
                    "complete_legacy_neighborhood_is_exact_prefix": True,
                    "explicit_aliases_are_deduplicated_by_exact_tree": True,
                }
                if portfolio is not None
                else {}
            ),
            "two_value_cartesian_neighborhood": (
                result.options.max_values_per_move == 2
            ),
            "all_tree_local_optimality": False,
            "all_pair_local_optimality": False,
            "global_joint_optimality": False,
        },
        "trials": [
            {
                "attempt_index": trial.attempt_index,
                "iteration": trial.iteration,
                "phase": trial.phase,
                "value_id": trial.value_id,
                "family": trial.family,
                "secondary_value_id": trial.secondary_value_id,
                "secondary_family": trial.secondary_family,
                "candidate_identity": {
                    "value_ids": list(trial.value_ids),
                    "families": list(trial.families),
                },
                "candidate_trees": [
                    _tree_record(tree)
                    for tree in trial.candidate_trees
                ],
                "trees_sha256": trial.trees_sha256,
                "solver_invoked": trial.solver_invoked,
                "solver_status": trial.solver_result.status,
                "solver_result_sha256": (
                    exhaustive_lexicographic_result_sha256(
                        trial.solver_result
                    )
                ),
                "schedule_sha256": (
                    schedule_sha256(trial.solver_result.schedule)
                    if trial.solver_result.schedule is not None
                    else None
                ),
                "objective": (
                    objective_record(trial.objective)
                    if trial.objective is not None
                    else None
                ),
                "disposition": trial.disposition,
            }
            for trial in result.trials
        ],
        "descent_steps": [
            {
                "iteration": step.iteration,
                "accepted_attempt_index": step.accepted_attempt_index,
                "before_schedule_sha256": (
                    step.before_schedule_sha256
                ),
                "after_schedule_sha256": step.after_schedule_sha256,
                "before_objective": objective_record(
                    step.before_objective
                ),
                "after_objective": objective_record(
                    step.after_objective
                ),
            }
            for step in result.descent_steps
        ],
    }


def encode_a2_joint_result_bytes(
    result: A2JointDevelopmentResult,
) -> bytes:
    return _canonical_bytes(a2_joint_result_record(result))


def a2_joint_result_sha256(
    result: A2JointDevelopmentResult,
) -> str:
    return hashlib.sha256(encode_a2_joint_result_bytes(result)).hexdigest()


def _finalize_trial_group(
    drafts: tuple[_TrialDraft, ...],
    *,
    attempt_offset: int,
    incumbent_schedule: ScheduleIR,
    incumbent_objective: A2Objective,
) -> tuple[
    tuple[A2CandidateTrial, ...],
    A2StrictDescentStep | None,
    ScheduleIR,
    A2Objective,
]:
    improving = [
        draft
        for draft in drafts
        if (
            draft.objective is not None
            and not draft.duplicate_state
            and draft.objective.selection_tuple
            < incumbent_objective.selection_tuple
        )
    ]
    selected = min(
        improving,
        key=lambda draft: draft.objective.selection_tuple,
        default=None,
    )
    trials: list[A2CandidateTrial] = []
    selected_attempt: int | None = None
    for local_index, draft in enumerate(drafts):
        attempt_index = attempt_offset + local_index
        if draft.solver_result.status != "optimal":
            disposition = f"solver-{draft.solver_result.status}"
        elif draft.duplicate_state:
            disposition = "duplicate-state"
        elif draft.objective is None:
            raise A2JointOptimizationError(
                "optimal draft unexpectedly lacks an objective"
            )
        elif (
            draft.objective.selection_tuple
            >= incumbent_objective.selection_tuple
        ):
            disposition = "not-improving"
        elif draft is selected:
            disposition = "accepted"
            selected_attempt = attempt_index
        else:
            disposition = "dominated"
        trials.append(
            A2CandidateTrial(
                attempt_index=attempt_index,
                iteration=draft.iteration,
                phase=draft.phase,
                value_id=draft.value_id,
                family=draft.family,
                secondary_value_id=draft.secondary_value_id,
                secondary_family=draft.secondary_family,
                candidate_trees=draft.candidate_trees,
                trees_sha256=draft.trees_sha256,
                solver_invoked=draft.solver_invoked,
                solver_result=draft.solver_result,
                objective=draft.objective,
                disposition=disposition,
            )
        )
    if selected is None:
        return (
            tuple(trials),
            None,
            incumbent_schedule,
            incumbent_objective,
        )
    if (
        selected.solver_result.schedule is None
        or selected.objective is None
        or selected_attempt is None
    ):
        raise A2JointOptimizationError(
            "selected candidate lacks an exact schedule or objective"
        )
    next_schedule = selected.solver_result.schedule
    step = A2StrictDescentStep(
        iteration=selected.iteration,
        accepted_attempt_index=selected_attempt,
        before_schedule_sha256=schedule_sha256(incumbent_schedule),
        after_schedule_sha256=schedule_sha256(next_schedule),
        before_objective=incumbent_objective,
        after_objective=selected.objective,
    )
    return tuple(trials), step, next_schedule, selected.objective


def optimize_development_joint_tree_pack_epoch(
    initial_schedule: ScheduleIR,
    *,
    profile: AbstractProfile,
    development_scope: A2DevelopmentOptimizerScope,
    options: A2JointDevelopmentOptions | None = None,
) -> A2JointDevelopmentResult:
    """Run bounded fixed-portfolio descent with joint rescheduling."""

    if type(initial_schedule) is not ScheduleIR:
        raise TypeError("initial_schedule must be a ScheduleIR")
    if type(profile) is not AbstractProfile:
        raise TypeError("profile must be an AbstractProfile")
    ScheduleIR.__post_init__(initial_schedule)
    AbstractProfile.__post_init__(profile)
    require_development_optimizer_scope(
        development_scope,
        initial_schedule.workload,
        profile,
    )
    active_options = A2JointDevelopmentOptions() if options is None else options
    active_portfolio = _validated_explicit_portfolio_from_options(active_options)
    if active_portfolio is not None:
        _require_explicit_candidate_portfolio_for_schedule(
            initial_schedule,
            active_portfolio,
        )

    initial_evaluation = evaluate_a2_objective(
        initial_schedule,
        profile=profile,
    )
    incumbent_schedule = initial_schedule
    incumbent_objective = initial_evaluation.objective
    seen_states = {incumbent_objective.canonical_state_bytes}
    solve_cache: dict[tuple[MulticastTree, ...], _CachedSolve] = {}
    solve_count = 0
    trials: list[A2CandidateTrial] = []
    steps: list[A2StrictDescentStep] = []

    def candidate_draft(
        *,
        iteration: int,
        phase: str,
        value_id: int | None,
        family: str,
        secondary_value_id: int | None,
        secondary_family: str | None,
        candidate_trees: tuple[MulticastTree, ...],
    ) -> tuple[_TrialDraft | None, bool]:
        nonlocal solve_count
        cached = solve_cache.get(candidate_trees)
        solver_invoked = cached is None
        if cached is None:
            if solve_count >= active_options.max_candidate_solves:
                return None, True
            solver_result = solve_fixed_tree_lexicographic_exhaustive(
                initial_schedule.workload,
                candidate_trees,
                profile,
                options=active_options.exhaustive_options,
            )
            solve_count += 1
            objective = (
                evaluate_a2_objective(
                    solver_result.schedule,
                    profile=profile,
                ).objective
                if solver_result.schedule is not None
                else None
            )
            cached = _CachedSolve(
                result=solver_result,
                objective=objective,
            )
            solve_cache[candidate_trees] = cached
        objective = cached.objective
        duplicate_state = (
            objective is not None
            and objective.canonical_state_bytes in seen_states
        )
        if objective is not None and not duplicate_state:
            seen_states.add(objective.canonical_state_bytes)
        return (
            _TrialDraft(
                iteration=iteration,
                phase=phase,
                value_id=value_id,
                family=family,
                secondary_value_id=secondary_value_id,
                secondary_family=secondary_family,
                candidate_trees=candidate_trees,
                trees_sha256=fixed_tree_sha256(
                    initial_schedule.workload,
                    candidate_trees,
                ),
                solver_invoked=solver_invoked,
                solver_result=cached.result,
                objective=objective,
                duplicate_state=duplicate_state,
            ),
            False,
        )

    initial_draft, blocked = candidate_draft(
        iteration=0,
        phase="incumbent-repack",
        value_id=None,
        family="incumbent",
        secondary_value_id=None,
        secondary_family=None,
        candidate_trees=incumbent_schedule.trees,
    )
    if blocked or initial_draft is None:
        raise A2JointOptimizationError(
            "positive candidate budget failed to admit incumbent repack"
        )
    (
        initial_trials,
        initial_step,
        incumbent_schedule,
        incumbent_objective,
    ) = _finalize_trial_group(
        (initial_draft,),
        attempt_offset=0,
        incumbent_schedule=incumbent_schedule,
        incumbent_objective=incumbent_objective,
    )
    trials.extend(initial_trials)
    if initial_step is not None:
        steps.append(initial_step)

    stop_reason = "candidate-portfolio-local-optimum"
    iteration = 1
    while True:
        if len(steps) >= active_options.max_descent_steps:
            stop_reason = "descent-step-cap"
            break
        drafts: list[_TrialDraft] = []
        solve_cap_reached = False
        if active_portfolio is None:
            identities = _enumerate_reroute_trial_identities(
                incumbent_schedule,
                development_scope=development_scope,
                max_values_per_move=active_options.max_values_per_move,
            )
        else:
            identities = _enumerate_reroute_trial_identities(
                incumbent_schedule,
                development_scope=development_scope,
                max_values_per_move=active_options.max_values_per_move,
                explicit_candidate_portfolio=active_portfolio,
            )
        for identity in identities:
            draft, solve_cap_reached = candidate_draft(
                iteration=iteration,
                phase=identity.phase,
                value_id=identity.value_id,
                family=identity.family,
                secondary_value_id=identity.secondary_value_id,
                secondary_family=identity.secondary_family,
                candidate_trees=identity.candidate_trees,
            )
            if solve_cap_reached:
                break
            if draft is None:
                raise A2JointOptimizationError(
                    "candidate evaluation returned no draft"
                )
            drafts.append(draft)

        if drafts:
            (
                group_trials,
                step,
                incumbent_schedule,
                incumbent_objective,
            ) = _finalize_trial_group(
                tuple(drafts),
                attempt_offset=len(trials),
                incumbent_schedule=incumbent_schedule,
                incumbent_objective=incumbent_objective,
            )
            trials.extend(group_trials)
            if step is not None:
                steps.append(step)
        else:
            step = None

        if solve_cap_reached:
            stop_reason = "candidate-solve-cap"
            break
        if step is None:
            stop_reason = "candidate-portfolio-local-optimum"
            break
        iteration += 1

    return A2JointDevelopmentResult(
        initial_schedule=initial_schedule,
        initial_objective=initial_evaluation.objective,
        final_schedule=incumbent_schedule,
        final_objective=incumbent_objective,
        trials=tuple(trials),
        descent_steps=tuple(steps),
        candidate_solve_count=solve_count,
        options=active_options,
        stop_reason=stop_reason,
        development_scope_sha256=development_scope.scope_sha256,
    )


def _group_trials(
    trials: tuple[A2CandidateTrial, ...],
) -> tuple[tuple[A2CandidateTrial, ...], ...]:
    groups: list[list[A2CandidateTrial]] = []
    previous_iteration: int | None = None
    for trial in trials:
        if trial.iteration != previous_iteration:
            if (
                previous_iteration is not None
                and trial.iteration <= previous_iteration
            ):
                raise A2JointOptimizationError(
                    "trial iterations are not strictly ordered"
                )
            groups.append([])
            previous_iteration = trial.iteration
        groups[-1].append(trial)
    return tuple(tuple(group) for group in groups)


@dataclass(frozen=True, slots=True)
class _RerouteTrialIdentity:
    phase: str
    value_id: int
    family: str
    secondary_value_id: int | None
    secondary_family: str | None
    candidate_trees: tuple[MulticastTree, ...]


def _enumerate_reroute_trial_identities(
    schedule: ScheduleIR,
    *,
    development_scope: A2DevelopmentOptimizerScope,
    max_values_per_move: int,
    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None = None,
) -> Iterator[_RerouteTrialIdentity]:
    """Stream legacy candidates first, then explicit-involving additions."""

    candidate_neighborhood_record(
        max_values_per_move,
        explicit_candidate_portfolio,
    )
    legacy_active = tuple(
        (value_id, candidates)
        for value_id in range(len(schedule.workload.demands))
        if (
            candidates := generate_development_tree_candidates(
                schedule,
                value_id=value_id,
                development_scope=development_scope,
            )
        )
    )
    for value_id, candidates in legacy_active:
        for candidate in candidates:
            changed = list(schedule.trees)
            changed[value_id] = candidate.tree
            candidate_trees = tuple(changed)
            verify_multicast_trees(schedule.workload, candidate_trees)
            yield _RerouteTrialIdentity(
                "one-value-reroute", value_id, candidate.family,
                None, None, candidate_trees,
            )
    if max_values_per_move == 2:
        for first_active_index, (
            first_value_id,
            first_candidates,
        ) in enumerate(legacy_active):
            for second_value_id, second_candidates in legacy_active[
                first_active_index + 1:
            ]:
                for first_candidate in first_candidates:
                    for second_candidate in second_candidates:
                        changed = list(schedule.trees)
                        changed[first_value_id] = first_candidate.tree
                        changed[second_value_id] = second_candidate.tree
                        candidate_trees = tuple(changed)
                        verify_multicast_trees(
                            schedule.workload,
                            candidate_trees,
                        )
                        yield _RerouteTrialIdentity(
                            "two-value-reroute",
                            first_value_id,
                            first_candidate.family,
                            second_value_id,
                            second_candidate.family,
                            candidate_trees,
                        )
    if explicit_candidate_portfolio is None:
        return

    combined_active: list[
        tuple[
            int,
            tuple[A2TreeCandidate, ...],
            tuple[A2TreeCandidate, ...],
        ]
    ] = []
    for value_id in range(len(schedule.workload.demands)):
        augmented = generate_development_tree_candidates(
            schedule,
            value_id=value_id,
            development_scope=development_scope,
            explicit_candidate_portfolio=explicit_candidate_portfolio,
        )
        legacy = tuple(
            candidate
            for candidate in augmented
            if candidate.family in TREE_CANDIDATE_FAMILIES
        )
        explicit = tuple(
            candidate
            for candidate in augmented
            if is_explicit_candidate_family(candidate.family)
        )
        if legacy or explicit:
            combined_active.append((value_id, legacy, explicit))
        for candidate in explicit:
            changed = list(schedule.trees)
            changed[value_id] = candidate.tree
            candidate_trees = tuple(changed)
            verify_multicast_trees(schedule.workload, candidate_trees)
            yield _RerouteTrialIdentity(
                "one-value-reroute", value_id, candidate.family,
                None, None, candidate_trees,
            )

    if max_values_per_move == 2:
        for first_active_index, (
            first_value_id,
            first_legacy,
            first_explicit,
        ) in enumerate(combined_active):
            for (
                second_value_id,
                second_legacy,
                second_explicit,
            ) in combined_active[first_active_index + 1:]:
                for first_candidate in (*first_legacy, *first_explicit):
                    for second_candidate in (*second_legacy, *second_explicit):
                        if not (
                            is_explicit_candidate_family(
                                first_candidate.family
                            )
                            or is_explicit_candidate_family(
                                second_candidate.family
                            )
                        ):
                            continue
                        changed = list(schedule.trees)
                        changed[first_value_id] = first_candidate.tree
                        changed[second_value_id] = second_candidate.tree
                        candidate_trees = tuple(changed)
                        verify_multicast_trees(
                            schedule.workload,
                            candidate_trees,
                        )
                        yield _RerouteTrialIdentity(
                            "two-value-reroute",
                            first_value_id,
                            first_candidate.family,
                            second_value_id,
                            second_candidate.family,
                            candidate_trees,
                        )

def _reconstruct_development_tree_candidates(
    schedule: ScheduleIR,
    *,
    value_id: int,
    development_scope: A2DevelopmentOptimizerScope,
    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None = None,
) -> tuple[A2TreeCandidate, ...]:
    """Independently reconstruct canonical candidates for certification."""

    if type(schedule) is not ScheduleIR:
        raise TypeError("schedule must be a ScheduleIR")
    ScheduleIR.__post_init__(schedule)
    require_development_optimizer_scope(
        development_scope,
        schedule.workload,
    )
    if (
        type(value_id) is not int
        or not 0 <= value_id < len(schedule.workload.demands)
    ):
        raise ValueError("value_id is outside the workload")
    if explicit_candidate_portfolio is not None:
        _require_explicit_candidate_portfolio_for_schedule(
            schedule,
            explicit_candidate_portfolio,
        )

    incumbent = schedule.trees[value_id]
    seen = {incumbent}
    candidates: list[A2TreeCandidate] = []
    for family in TREE_CANDIDATE_FAMILIES:
        tree = _family_tree(schedule, value_id, family)
        if tree in seen:
            continue
        candidate_trees = list(schedule.trees)
        candidate_trees[value_id] = tree
        verify_multicast_trees(
            schedule.workload,
            tuple(candidate_trees),
        )
        seen.add(tree)
        candidates.append(A2TreeCandidate(family=family, tree=tree))
    if explicit_candidate_portfolio is None:
        return tuple(candidates)
    for entry in explicit_candidate_portfolio.entries:
        tree = entry.tree
        if tree.value_id != value_id or tree in seen:
            continue
        candidate_trees = list(schedule.trees)
        candidate_trees[value_id] = tree
        verify_multicast_trees(
            schedule.workload,
            tuple(candidate_trees),
        )
        seen.add(tree)
        candidates.append(A2TreeCandidate(family=entry.family, tree=tree))
    return tuple(candidates)

def _reconstruct_reroute_trial_identities(
    schedule: ScheduleIR,
    *,
    development_scope: A2DevelopmentOptimizerScope,
    max_values_per_move: int,
    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None = None,
) -> Iterator[_RerouteTrialIdentity]:
    """Independently replay legacy-prefix and explicit-involving order."""

    candidate_neighborhood_record(
        max_values_per_move,
        explicit_candidate_portfolio,
    )
    legacy_active = tuple(
        (value_id, candidates)
        for value_id in range(len(schedule.workload.demands))
        if (
            candidates := _reconstruct_development_tree_candidates(
                schedule,
                value_id=value_id,
                development_scope=development_scope,
            )
        )
    )
    for value_id, candidates in legacy_active:
        for candidate in candidates:
            changed = list(schedule.trees)
            changed[value_id] = candidate.tree
            candidate_trees = tuple(changed)
            verify_multicast_trees(schedule.workload, candidate_trees)
            yield _RerouteTrialIdentity(
                "one-value-reroute", value_id, candidate.family,
                None, None, candidate_trees,
            )
    if max_values_per_move == 2:
        for first_active_index, (
            first_value_id,
            first_candidates,
        ) in enumerate(legacy_active):
            for second_value_id, second_candidates in legacy_active[
                first_active_index + 1:
            ]:
                for first_candidate in first_candidates:
                    for second_candidate in second_candidates:
                        changed = list(schedule.trees)
                        changed[first_value_id] = first_candidate.tree
                        changed[second_value_id] = second_candidate.tree
                        candidate_trees = tuple(changed)
                        verify_multicast_trees(
                            schedule.workload,
                            candidate_trees,
                        )
                        yield _RerouteTrialIdentity(
                            "two-value-reroute",
                            first_value_id,
                            first_candidate.family,
                            second_value_id,
                            second_candidate.family,
                            candidate_trees,
                        )
    if explicit_candidate_portfolio is None:
        return

    combined_active: list[
        tuple[
            int,
            tuple[A2TreeCandidate, ...],
            tuple[A2TreeCandidate, ...],
        ]
    ] = []
    for value_id in range(len(schedule.workload.demands)):
        augmented = _reconstruct_development_tree_candidates(
            schedule,
            value_id=value_id,
            development_scope=development_scope,
            explicit_candidate_portfolio=explicit_candidate_portfolio,
        )
        legacy = tuple(
            candidate
            for candidate in augmented
            if candidate.family in TREE_CANDIDATE_FAMILIES
        )
        explicit = tuple(
            candidate
            for candidate in augmented
            if is_explicit_candidate_family(candidate.family)
        )
        if legacy or explicit:
            combined_active.append((value_id, legacy, explicit))
        for candidate in explicit:
            changed = list(schedule.trees)
            changed[value_id] = candidate.tree
            candidate_trees = tuple(changed)
            verify_multicast_trees(schedule.workload, candidate_trees)
            yield _RerouteTrialIdentity(
                "one-value-reroute", value_id, candidate.family,
                None, None, candidate_trees,
            )

    if max_values_per_move == 2:
        for first_active_index, (
            first_value_id,
            first_legacy,
            first_explicit,
        ) in enumerate(combined_active):
            for (
                second_value_id,
                second_legacy,
                second_explicit,
            ) in combined_active[first_active_index + 1:]:
                for first_candidate in (*first_legacy, *first_explicit):
                    for second_candidate in (*second_legacy, *second_explicit):
                        if not (
                            is_explicit_candidate_family(
                                first_candidate.family
                            )
                            or is_explicit_candidate_family(
                                second_candidate.family
                            )
                        ):
                            continue
                        changed = list(schedule.trees)
                        changed[first_value_id] = first_candidate.tree
                        changed[second_value_id] = second_candidate.tree
                        candidate_trees = tuple(changed)
                        verify_multicast_trees(
                            schedule.workload,
                            candidate_trees,
                        )
                        yield _RerouteTrialIdentity(
                            "two-value-reroute",
                            first_value_id,
                            first_candidate.family,
                            second_value_id,
                            second_candidate.family,
                            candidate_trees,
                        )


def _reconstruct_bound_reroute_trial_identities(
    schedule: ScheduleIR,
    *,
    development_scope: A2DevelopmentOptimizerScope,
    max_values_per_move: int,
    explicit_candidate_portfolio: A2ExplicitCandidatePortfolio | None,
) -> Iterator[_RerouteTrialIdentity]:
    """Preserve the exact legacy reconstructor call contract when unbound."""

    if explicit_candidate_portfolio is None:
        return _reconstruct_reroute_trial_identities(
            schedule,
            development_scope=development_scope,
            max_values_per_move=max_values_per_move,
        )
    return _reconstruct_reroute_trial_identities(
        schedule,
        development_scope=development_scope,
        max_values_per_move=max_values_per_move,
        explicit_candidate_portfolio=explicit_candidate_portfolio,
    )


def certify_development_joint_result(
    result: A2JointDevelopmentResult,
    *,
    profile: AbstractProfile,
    development_scope: A2DevelopmentOptimizerScope,
    expected_explicit_candidate_portfolio_sha256: str | None = None,
) -> A2DevelopmentDescentCertificate:
    """Independently replay exact solves, portfolio order, and termination."""

    if type(result) is not A2JointDevelopmentResult:
        raise TypeError("result must be an A2JointDevelopmentResult")
    A2JointDevelopmentResult.__post_init__(result)
    if type(profile) is not AbstractProfile:
        raise TypeError("profile must be an AbstractProfile")
    AbstractProfile.__post_init__(profile)

    workload = result.initial_schedule.workload
    require_development_optimizer_scope(
        development_scope,
        workload,
        profile,
    )
    portfolio = _validated_explicit_portfolio_from_options(result.options)
    observed_portfolio_sha256: str | None = None
    if portfolio is None:
        if expected_explicit_candidate_portfolio_sha256 is not None:
            raise A2JointOptimizationError(
                "legacy result cannot accept an expected explicit portfolio"
            )
    else:
        _require_explicit_candidate_portfolio_for_schedule(
            result.initial_schedule,
            portfolio,
        )
        if expected_explicit_candidate_portfolio_sha256 is None:
            raise A2JointOptimizationError(
                "explicit result certification requires the independently "
                "expected portfolio digest"
            )
        _sha256(
            "expected_explicit_candidate_portfolio_sha256",
            expected_explicit_candidate_portfolio_sha256,
        )
        observed_portfolio_sha256 = explicit_candidate_portfolio_sha256(
            portfolio
        )
        if (
            observed_portfolio_sha256
            != expected_explicit_candidate_portfolio_sha256
        ):
            raise A2JointOptimizationError(
                "retained explicit portfolio differs from the independently "
                "expected digest"
            )
    if result.development_scope_sha256 != development_scope.scope_sha256:
        raise A2JointOptimizationError(
            "result development scope digest differs from supplied scope"
        )
    if (
        type(result.scope) is not str
        or result.scope != A2_DEVELOPMENT_SCOPE
        or result.evidence_eligible is not False
        or result.all_pair_local_optimality_claimed is not False
    ):
        raise A2JointOptimizationError(
            "result is not a development-only optimizer artifact"
        )
    neighborhood_digest = candidate_neighborhood_sha256(
        result.options.max_values_per_move,
        portfolio,
    )

    initial = evaluate_a2_objective(
        result.initial_schedule,
        profile=profile,
    ).objective
    if initial != result.initial_objective:
        raise A2JointOptimizationError(
            "stored initial objective differs from verifier replay"
        )
    if result.final_schedule.workload != workload:
        raise A2JointOptimizationError(
            "final schedule changed the exact workload"
        )
    final = evaluate_a2_objective(
        result.final_schedule,
        profile=profile,
    ).objective
    if final != result.final_objective:
        raise A2JointOptimizationError(
            "stored final objective differs from verifier replay"
        )

    expected_indices = tuple(range(len(result.trials)))
    if tuple(item.attempt_index for item in result.trials) != expected_indices:
        raise A2JointOptimizationError(
            "candidate attempt indices are not canonical"
        )
    groups = _group_trials(result.trials)
    if not groups:
        raise A2JointOptimizationError(
            "candidate trial groups must be nonempty"
        )
    for expected_iteration, group in enumerate(groups):
        if not group or any(
            trial.iteration != expected_iteration for trial in group
        ):
            raise A2JointOptimizationError(
                "candidate group iterations are not contiguous from zero"
            )

    workload_digest = workload_sha256(workload)
    profile_digest = abstract_profile_sha256(profile)
    exact_cache: dict[
        tuple[MulticastTree, ...],
        tuple[str, A2Objective | None],
    ] = {}
    invoked_count = 0
    for trial in result.trials:
        verify_multicast_trees(workload, trial.candidate_trees)
        tree_digest = fixed_tree_sha256(
            workload,
            trial.candidate_trees,
        )
        if tree_digest != trial.trees_sha256:
            raise A2JointOptimizationError(
                "candidate tree digest differs from exact retained trees"
            )
        solver_result = trial.solver_result
        if (
            solver_result.workload_sha256 != workload_digest
            or solver_result.trees_sha256 != tree_digest
            or solver_result.abstract_profile_sha256 != profile_digest
        ):
            raise A2JointOptimizationError(
                "solver result is bound to different exact inputs"
            )
        if solver_result.full_fixed_tree_a2_objective_oracle is not True:
            raise A2JointOptimizationError(
                "trial solver lacks the full fixed-tree A2 objective oracle"
            )

        replayed_objective = None
        if solver_result.status == "optimal":
            if (
                solver_result.schedule is None
                or solver_result.schedule.workload != workload
                or solver_result.schedule.trees != trial.candidate_trees
            ):
                raise A2JointOptimizationError(
                    "optimal solver result changed workload or trees"
                )
            replayed_objective = evaluate_a2_objective(
                solver_result.schedule,
                profile=profile,
            ).objective
            if replayed_objective != trial.objective:
                raise A2JointOptimizationError(
                    "trial objective differs from verifier replay"
                )
        elif trial.objective is not None:
            raise A2JointOptimizationError(
                "non-optimal trial retained an objective"
            )

        solver_digest = exhaustive_lexicographic_result_sha256(
            solver_result
        )
        result_identity = (solver_digest, replayed_objective)
        first_query = trial.candidate_trees not in exact_cache
        if trial.solver_invoked != first_query:
            raise A2JointOptimizationError(
                "solver_invoked differs from chronological first tree query"
            )
        if first_query:
            independent_result = solve_fixed_tree_lexicographic_exhaustive(
                workload,
                trial.candidate_trees,
                profile,
                options=result.options.exhaustive_options,
            )
            if (
                exhaustive_lexicographic_result_sha256(
                    independent_result
                )
                != solver_digest
            ):
                raise A2JointOptimizationError(
                    "independent fixed-tree replay differs from retained "
                    "solver result under retained exhaustive options"
                )
            exact_cache[trial.candidate_trees] = result_identity
            invoked_count += 1
        elif exact_cache[trial.candidate_trees] != result_identity:
            raise A2JointOptimizationError(
                "exact tree-query cache replay is inconsistent"
            )

    if invoked_count != result.candidate_solve_count:
        raise A2JointOptimizationError(
            "candidate solve count differs from cache replay"
        )
    if result.candidate_solve_count > result.options.max_candidate_solves:
        raise A2JointOptimizationError(
            "candidate solve count exceeds retained hard cap"
        )
    if len(result.descent_steps) > result.options.max_descent_steps:
        raise A2JointOptimizationError(
            "descent-step count exceeds retained hard cap"
        )
    if (
        result.stop_reason == "candidate-solve-cap"
        and result.candidate_solve_count
        != result.options.max_candidate_solves
    ):
        raise A2JointOptimizationError(
            "candidate-solve-cap stop differs from retained hard cap"
        )
    if (
        result.stop_reason == "descent-step-cap"
        and len(result.descent_steps)
        != result.options.max_descent_steps
    ):
        raise A2JointOptimizationError(
            "descent-step-cap stop differs from retained hard cap"
        )

    steps_by_iteration = {
        step.iteration: step for step in result.descent_steps
    }
    if len(steps_by_iteration) != len(result.descent_steps):
        raise A2JointOptimizationError(
            "descent steps repeat an iteration"
        )
    seen_states = {initial.canonical_state_bytes}
    incumbent_schedule = result.initial_schedule
    incumbent_objective = initial
    replayed_steps: list[A2StrictDescentStep] = []
    last_group_complete = False
    last_group_selected = False
    short_prefix_next_trees: tuple[MulticastTree, ...] | None = None

    for group_index, group in enumerate(groups):
        if group_index == 0:
            trial = group[0]
            if (
                len(group) != 1
                or trial.phase != "incumbent-repack"
                or trial.value_id is not None
                or trial.family != "incumbent"
                or trial.secondary_value_id is not None
                or trial.secondary_family is not None
                or trial.candidate_trees != result.initial_schedule.trees
            ):
                raise A2JointOptimizationError(
                    "initial candidate group is not the exact incumbent "
                    "singleton"
                )
            group_complete = True
        else:
            expected_identities = _reconstruct_bound_reroute_trial_identities(
                incumbent_schedule,
                development_scope=development_scope,
                max_values_per_move=result.options.max_values_per_move,
                explicit_candidate_portfolio=portfolio,
            )
            for trial in group:
                actual_identity = _RerouteTrialIdentity(
                    trial.phase,
                    trial.value_id,  # type: ignore[arg-type]
                    trial.family,
                    trial.secondary_value_id,
                    trial.secondary_family,
                    trial.candidate_trees,
                )
                if actual_identity != next(expected_identities, None):
                    raise A2JointOptimizationError(
                        "candidate group differs from the deterministic "
                        "generated portfolio prefix"
                    )
            next_expected_identity = next(expected_identities, None)
            group_complete = next_expected_identity is None
            if not group_complete:
                if group_index != len(groups) - 1:
                    raise A2JointOptimizationError(
                        "only the terminal candidate group may be a prefix"
                    )
                assert next_expected_identity is not None
                short_prefix_next_trees = (
                    next_expected_identity.candidate_trees
                )

            for trial in group:
                changed_value_ids = tuple(
                    value_id
                    for value_id, (before, after) in enumerate(
                        zip(
                            incumbent_schedule.trees,
                            trial.candidate_trees,
                            strict=True,
                        )
                    )
                    if before != after
                )
                if changed_value_ids != trial.value_ids:
                    raise A2JointOptimizationError(
                        "candidate trees do not change exactly the retained "
                        "candidate identity values"
                    )

        eligible: list[A2CandidateTrial] = []
        duplicates: set[int] = set()
        for trial in group:
            if trial.solver_result.status != "optimal":
                expected_disposition = (
                    f"solver-{trial.solver_result.status}"
                )
                if trial.disposition != expected_disposition:
                    raise A2JointOptimizationError(
                        "solver failure disposition changed"
                    )
                continue
            if trial.objective is None:
                raise A2JointOptimizationError(
                    "optimal trial lacks an objective"
                )
            state = trial.objective.canonical_state_bytes
            if state in seen_states:
                duplicates.add(trial.attempt_index)
            else:
                seen_states.add(state)
                eligible.append(trial)

        improving = [
            trial
            for trial in eligible
            if trial.objective is not None
            and trial.objective.selection_tuple
            < incumbent_objective.selection_tuple
        ]
        selected = min(
            improving,
            key=lambda trial: trial.objective.selection_tuple,
            default=None,
        )
        for trial in group:
            if trial.solver_result.status != "optimal":
                continue
            if trial.attempt_index in duplicates:
                expected_disposition = "duplicate-state"
            elif trial.objective is None:
                raise A2JointOptimizationError(
                    "optimal trial lost its objective"
                )
            elif (
                trial.objective.selection_tuple
                >= incumbent_objective.selection_tuple
            ):
                expected_disposition = "not-improving"
            elif trial is selected:
                expected_disposition = "accepted"
            else:
                expected_disposition = "dominated"
            if trial.disposition != expected_disposition:
                raise A2JointOptimizationError(
                    "trial disposition differs from deterministic selection"
                )

        recorded_step = steps_by_iteration.get(group_index)
        if selected is None:
            if recorded_step is not None:
                raise A2JointOptimizationError(
                    "descent step exists without an improving candidate"
                )
            if group_index > 0 and group_index < len(groups) - 1:
                raise A2JointOptimizationError(
                    "nonterminal reroute group lacks an accepted descent"
                )
        else:
            if (
                selected.solver_result.schedule is None
                or selected.objective is None
                or recorded_step is None
            ):
                raise A2JointOptimizationError(
                    "selected candidate lacks its descent step"
                )
            expected_step = A2StrictDescentStep(
                iteration=group_index,
                accepted_attempt_index=selected.attempt_index,
                before_schedule_sha256=schedule_sha256(
                    incumbent_schedule
                ),
                after_schedule_sha256=schedule_sha256(
                    selected.solver_result.schedule
                ),
                before_objective=incumbent_objective,
                after_objective=selected.objective,
            )
            if recorded_step != expected_step:
                raise A2JointOptimizationError(
                    "recorded descent step differs from replay"
                )
            replayed_steps.append(expected_step)
            incumbent_schedule = selected.solver_result.schedule
            incumbent_objective = selected.objective

        last_group_complete = group_complete
        last_group_selected = selected is not None

    if tuple(replayed_steps) != result.descent_steps:
        raise A2JointOptimizationError(
            "descent-step sequence differs from trial replay"
        )
    if (
        incumbent_schedule != result.final_schedule
        or incumbent_objective != result.final_objective
    ):
        raise A2JointOptimizationError(
            "final incumbent differs from replayed descent chain"
        )

    if result.stop_reason == "candidate-portfolio-local-optimum":
        if not last_group_complete:
            raise A2JointOptimizationError(
                "terminal candidate group is an unexplained prefix"
            )
        if len(groups) == 1 or last_group_selected:
            if next(
                _reconstruct_bound_reroute_trial_identities(
                    incumbent_schedule,
                    development_scope=development_scope,
                    max_values_per_move=(
                        result.options.max_values_per_move
                    ),
                    explicit_candidate_portfolio=portfolio,
                ),
                None,
            ) is not None:
                raise A2JointOptimizationError(
                    "terminal candidate group is missing from a claimed "
                    "candidate-portfolio local optimum"
                )
    elif result.stop_reason == "descent-step-cap":
        if not last_group_complete or not last_group_selected:
            raise A2JointOptimizationError(
                "terminal candidate group does not end in the accepted "
                "descent required by descent-step-cap"
            )
    elif result.stop_reason == "candidate-solve-cap":
        if short_prefix_next_trees is not None:
            if short_prefix_next_trees in exact_cache:
                raise A2JointOptimizationError(
                    "terminal candidate group prefix stops before a cached "
                    "tree query rather than an unseen solve at the cap"
                )
        else:
            if len(groups) > 1 and not last_group_selected:
                raise A2JointOptimizationError(
                    "terminal candidate group is complete and non-improving, "
                    "so candidate-solve-cap is false"
                )
            next_identity = next(
                _reconstruct_bound_reroute_trial_identities(
                    incumbent_schedule,
                    development_scope=development_scope,
                    max_values_per_move=(
                        result.options.max_values_per_move
                    ),
                    explicit_candidate_portfolio=portfolio,
                ),
                None,
            )
            if (
                next_identity is None
                or next_identity.candidate_trees in exact_cache
            ):
                raise A2JointOptimizationError(
                    "terminal candidate group does not expose a first unseen "
                    "tree query at the exact candidate-solve cap"
                )
    else:
        raise A2JointOptimizationError(
            "unknown optimizer stop reason during termination replay"
        )

    return A2DevelopmentDescentCertificate(
        result_sha256=a2_joint_result_sha256(result),
        initial_schedule_sha256=schedule_sha256(
            result.initial_schedule
        ),
        final_schedule_sha256=schedule_sha256(result.final_schedule),
        candidate_attempt_count=len(result.trials),
        candidate_solve_count=result.candidate_solve_count,
        strict_descent_step_count=len(result.descent_steps),
        candidate_solve_cap=result.options.max_candidate_solves,
        strict_descent_step_cap=result.options.max_descent_steps,
        development_scope_sha256=development_scope.scope_sha256,
        candidate_neighborhood_sha256=neighborhood_digest,
        max_values_per_move=result.options.max_values_per_move,
        explicit_candidate_portfolio_sha256=observed_portfolio_sha256,
        explicit_candidate_portfolio=portfolio,
        _mint_token=_A2_DESCENT_CERTIFICATE_MINT_TOKEN,
        verifier_replayed=True,
        strict_descent_replayed=True,
        deterministic_candidate_sequence_replayed=True,
        termination_replayed=True,
        all_tree_local_optimality_claimed=False,
        all_pair_local_optimality_claimed=False,
        global_joint_optimality_claimed=False,
    )
