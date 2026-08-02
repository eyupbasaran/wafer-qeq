#!/usr/bin/env python3
"""Reproduce the Experiment 017 rectilinear production-source probe.

This is a synthetic, development-only source-behavior probe.  It exercises
the current Python candidate generator and exact development optimizer.  It
does not execute a Fabric Simulator program, a chemistry workload, or WSE-3
hardware, and it makes no runtime-equivalence or performance claim.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import sys
import time
from types import ModuleType
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from waferqeq_compiler.a2_activation import A2Authorization  # noqa: E402
from waferqeq_compiler.a2_joint_optimizer import (  # noqa: E402
    A2DevelopmentOptimizerScope,
    A2JointDevelopmentOptions,
    A2JointDevelopmentResult,
    a2_joint_result_sha256,
    certify_development_joint_result,
    generate_development_tree_candidates,
    open_development_optimizer_scope,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.a2_objective import (  # noqa: E402
    A2Objective,
    evaluate_a2_objective,
)
from waferqeq_compiler.exact_fixed_tree import fixed_tree_sha256  # noqa: E402
from waferqeq_compiler.ir import (  # noqa: E402
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    ValueDemand,
    WorkloadIR,
    schedule_sha256,
)
from waferqeq_compiler.lexicographic_fixed_tree import (  # noqa: E402
    FixedTreeLexicographicExhaustiveResult,
    solve_fixed_tree_lexicographic_exhaustive,
)


SCHEMA_ID = "waferqeq.experiment017.rectilinear-production-source-probe"
SCHEMA_VERSION = 1
PROBE_ID = "experiment017-rectilinear-production-source-probe-v1"
CONTRACT_PATH = (
    ROOT
    / "experiments"
    / "017_a2_critical_pair_development"
    / "rectilinear_strict_pair_family_contract_v1.py"
)
INDEPENDENT_VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_rectilinear_strict_pair_family.py"
)
PROTOCOL_SHA256 = hashlib.sha256(
    b"experiment017-rectilinear-production-source-probe-v1"
).hexdigest()
CAPACITY_FACTORS = (2, 1)
PAYLOAD_WORDS = (1, 2)
STATE_ORDER = ("II", "AI", "IA", "AA")
SMOKE_TRIPLES = ((1, 1, 1), (2, 1, 2), (2, 1, 4))
SOURCE_PATHS = (
    Path("experiments/017_a2_critical_pair_development/")
    / "rectilinear_strict_pair_family_contract_v1.py",
    Path("tools/verify_experiment017_rectilinear_strict_pair_family.py"),
    Path("tools/run_experiment017_rectilinear_production_probe.py"),
    Path("src/waferqeq_compiler/a2_activation.py"),
    Path("src/waferqeq_compiler/a2_joint_optimizer.py"),
    Path("src/waferqeq_compiler/a2_objective.py"),
    Path("src/waferqeq_compiler/exact_fixed_tree.py"),
    Path("src/waferqeq_compiler/ir.py"),
    Path("src/waferqeq_compiler/lexicographic_fixed_tree.py"),
    Path("src/waferqeq_compiler/verify.py"),
)
FAMILY_SYMBOL = {
    "incumbent": "I",
    "pruned-xy": "A",
    "pruned-yx": "Y",
    "shortest-path-union": "U",
    "congestion-priced-terminal-attachment": "C",
}


def canonical_json_bytes(value: Any) -> bytes:
    """Encode a JSON-compatible value as canonical ASCII JSON."""

    encoded = json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")
    if json.loads(encoded.decode("ascii")) != value:
        raise ValueError("canonical JSON round trip changed the value")
    return encoded


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_contract() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "experiment017_rectilinear_strict_pair_contract_probe_v1",
        CONTRACT_PATH,
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load contract from {CONTRACT_PATH}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


CONTRACT = _load_contract()


def _coordinate_to_pe(width: int, coordinate: Sequence[int]) -> int:
    if len(coordinate) != 2:
        raise ValueError("coordinate must contain exactly x and y")
    return coordinate[1] * width + coordinate[0]


def _member_parameters(member: Mapping[str, Any]) -> tuple[int, int, int]:
    parameters = member["parameters"]
    return parameters["a"], parameters["b"], parameters["c"]


def _member_identity(member: Mapping[str, Any]) -> dict[str, Any]:
    a, b, c = _member_parameters(member)
    return {
        "member_id": member["member_id"],
        "parameters": {"a": a, "b": b, "c": c},
    }


def _path_tree(
    member: Mapping[str, Any],
    *,
    role: int,
    state_symbol: str,
) -> MulticastTree:
    width = member["canonical_template_mesh"]["width"]
    role_name = f"role{role}"
    path = member["paths"][role_name][state_symbol]
    source = member["terminals"][f"{role_name}_source"]
    consumer = member["terminals"]["consumer"]
    root = _coordinate_to_pe(width, source)
    terminal = _coordinate_to_pe(width, consumer)
    edges = tuple(
        sorted(
            (
                _coordinate_to_pe(width, edge[0]),
                _coordinate_to_pe(width, edge[1]),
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


def state_trees(
    member: Mapping[str, Any],
    state: str,
) -> tuple[MulticastTree, ...]:
    """Reconstruct one registered II/AI/IA/AA fixed-tree state."""

    if state not in STATE_ORDER:
        raise ValueError(f"unknown registered state: {state!r}")
    return tuple(
        _path_tree(member, role=role, state_symbol=state[role])
        for role in range(2)
    )


def build_workload(
    member: Mapping[str, Any],
    payload_words: int,
) -> WorkloadIR:
    """Reconstruct the exact synthetic workload for a registered member."""

    width = member["canonical_template_mesh"]["width"]
    height = member["canonical_template_mesh"]["height"]
    consumer = member["terminals"]["consumer"]
    terminal = _coordinate_to_pe(width, consumer)
    demands = []
    for role in range(2):
        source = member["terminals"][f"role{role}_source"]
        root = _coordinate_to_pe(width, source)
        demands.append(
            ValueDemand(
                value_id=role,
                source_pe=root,
                terminal_pes=tuple(sorted((root, terminal))),
                payload_words=payload_words,
            )
        )
    a, b, c = _member_parameters(member)
    return WorkloadIR(
        mesh=MeshSpec(width=width, height=height),
        demands=tuple(demands),
        label=(
            "experiment017-rectilinear-source-probe-"
            f"a{a}-b{b}-c{c}-p{payload_words}"
        ),
        provenance=(("cohort", "development"),),
    )


def build_profile(
    member: Mapping[str, Any],
    payload_words: int,
    capacity_factor: int,
) -> AbstractProfile:
    """Construct the abstract one-slot profile used by the source probe."""

    if capacity_factor not in CAPACITY_FACTORS:
        raise ValueError("capacity_factor must be exactly 1 or 2")
    a, b, c = _member_parameters(member)
    return AbstractProfile(
        profile_id=(
            "experiment017-rectilinear-source-probe-"
            f"a{a}-b{b}-c{c}-p{payload_words}-capacity-{capacity_factor}p"
        ),
        slots_per_epoch=1,
        max_batch_words=capacity_factor * payload_words,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=4 * payload_words,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )


def _registered_objective(
    member: Mapping[str, Any],
    *,
    payload_words: int,
    capacity_id: str,
    state: str,
) -> tuple[int, int, int, int, int]:
    matches = [
        cell["objective"]
        for cell in member["expected_abstract_cells"]
        if (
            cell["payload_words"] == payload_words
            and cell["capacity_id"] == capacity_id
            and cell["state"] == state
        )
    ]
    if len(matches) != 1:
        raise ValueError("registered abstract objective lookup is not unique")
    return tuple(matches[0])


def _development_scope(
    schedule: ScheduleIR,
    profile: AbstractProfile,
) -> A2DevelopmentOptimizerScope:
    authorization = A2Authorization(
        cohort="development",
        protocol_sha256=PROTOCOL_SHA256,
        activation_closure_sha256=None,
    )
    return open_development_optimizer_scope(
        schedule.workload,
        profile,
        authorization,
    )


def _solve_initial(
    member: Mapping[str, Any],
    *,
    payload_words: int,
    capacity_factor: int,
) -> tuple[
    AbstractProfile,
    FixedTreeLexicographicExhaustiveResult,
    A2Objective,
]:
    workload = build_workload(member, payload_words)
    profile = build_profile(member, payload_words, capacity_factor)
    solved = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        state_trees(member, "II"),
        profile,
    )
    if (
        solved.status != "optimal"
        or solved.schedule is None
        or solved.verification is None
    ):
        raise RuntimeError(
            f"registered II exact solve was not optimal: {solved.status}"
        )
    objective = evaluate_a2_objective(
        solved.schedule,
        profile=profile,
    ).objective
    return profile, solved, objective


def _endpoint_families(
    result: A2JointDevelopmentResult,
) -> tuple[str, str]:
    families = ["incumbent", "incumbent"]
    for step in result.descent_steps:
        trial = result.trials[step.accepted_attempt_index]
        for value_id, family in zip(
            trial.value_ids,
            trial.families,
            strict=True,
        ):
            families[value_id] = family
    return families[0], families[1]


def _endpoint_id(families: tuple[str, str]) -> str:
    registered = {
        ("incumbent", "incumbent"): "II",
        ("pruned-xy", "incumbent"): "AI",
        ("incumbent", "pruned-xy"): "IA",
        ("pruned-xy", "pruned-xy"): "AA",
    }
    if families in registered:
        return registered[families]
    try:
        return "+".join(
            f"{FAMILY_SYMBOL[family]}{role}"
            for role, family in enumerate(families)
        )
    except KeyError as error:
        raise ValueError(f"unknown endpoint family: {error.args[0]}") from error


def _literal_state_id(
    member: Mapping[str, Any],
    trees: tuple[MulticastTree, ...],
) -> str | None:
    matches = [
        state for state in STATE_ORDER if trees == state_trees(member, state)
    ]
    if len(matches) > 1:
        raise ValueError("registered literal states are unexpectedly identical")
    return matches[0] if matches else None


def _accepted_moves(
    result: A2JointDevelopmentResult,
) -> list[dict[str, Any]]:
    records = []
    for step in result.descent_steps:
        trial = result.trials[step.accepted_attempt_index]
        records.append(
            {
                "iteration": step.iteration,
                "attempt_index": step.accepted_attempt_index,
                "phase": trial.phase,
                "value_ids": list(trial.value_ids),
                "families": list(trial.families),
                "before_scientific_tuple": list(
                    step.before_objective.scientific_tuple
                ),
                "after_scientific_tuple": list(
                    step.after_objective.scientific_tuple
                ),
                "before_schedule_sha256": step.before_schedule_sha256,
                "after_schedule_sha256": step.after_schedule_sha256,
            }
        )
    return records


def _optimizer_result_record(
    member: Mapping[str, Any],
    result: A2JointDevelopmentResult,
    *,
    certificate: object | None,
) -> dict[str, Any]:
    families = _endpoint_families(result)
    objective = result.final_objective
    certificate_record = asdict(certificate) if certificate is not None else None
    return {
        "endpoint_id": _endpoint_id(families),
        "endpoint_families_by_role": list(families),
        "literal_registered_state_id": _literal_state_id(
            member,
            result.final_schedule.trees,
        ),
        "scientific_tuple": list(objective.scientific_tuple),
        "canonical_state_sha256": sha256_bytes(
            objective.canonical_state_bytes
        ),
        "final_schedule_sha256": schedule_sha256(result.final_schedule),
        "final_trees_sha256": fixed_tree_sha256(
            result.final_schedule.workload,
            result.final_schedule.trees,
        ),
        "result_sha256": a2_joint_result_sha256(result),
        "candidate_attempt_count": len(result.trials),
        "candidate_solve_count": result.candidate_solve_count,
        "strict_descent_step_count": len(result.descent_steps),
        "stop_reason": result.stop_reason,
        "accepted_moves": _accepted_moves(result),
        "independent_certificate_replayed": certificate is not None,
        "certificate": certificate_record,
    }


class ProbeRunner:
    """In-process cache and exact production-source probe runner."""

    def __init__(
        self,
        *,
        certify: bool,
        progress: Callable[[str], None] | None = None,
    ) -> None:
        self.certify = certify
        self.progress = progress
        self._initial_cache: dict[
            tuple[str, int, int],
            tuple[
                AbstractProfile,
                FixedTreeLexicographicExhaustiveResult,
                A2Objective,
            ],
        ] = {}

    def _initial(
        self,
        member: Mapping[str, Any],
        *,
        payload_words: int,
        capacity_factor: int,
    ) -> tuple[
        AbstractProfile,
        FixedTreeLexicographicExhaustiveResult,
        A2Objective,
    ]:
        key = member["member_id"], payload_words, capacity_factor
        if key not in self._initial_cache:
            self._initial_cache[key] = _solve_initial(
                member,
                payload_words=payload_words,
                capacity_factor=capacity_factor,
            )
        return self._initial_cache[key]

    def candidate_record(
        self,
        member: Mapping[str, Any],
    ) -> dict[str, Any]:
        profile, solved, _objective = self._initial(
            member,
            payload_words=1,
            capacity_factor=2,
        )
        assert solved.schedule is not None
        scope = _development_scope(solved.schedule, profile)
        candidates = tuple(
            generate_development_tree_candidates(
                solved.schedule,
                value_id=role,
                development_scope=scope,
            )
            for role in range(2)
        )
        families = [
            [candidate.family for candidate in role_candidates]
            for role_candidates in candidates
        ]
        intended = state_trees(member, "AA")
        pruned_matches = []
        for role, role_candidates in enumerate(candidates):
            xy = [
                candidate.tree
                for candidate in role_candidates
                if candidate.family == "pruned-xy"
            ]
            pruned_matches.append(len(xy) == 1 and xy[0] == intended[role])
        return {
            **_member_identity(member),
            "probe_payload_words": 1,
            "probe_capacity_id": "2p",
            "candidate_families_by_role": families,
            "pruned_xy_matches_registered_alternative_by_role": (
                pruned_matches
            ),
            "candidate_generation_succeeded": True,
        }

    def optimizer_cell(
        self,
        member: Mapping[str, Any],
        *,
        payload_words: int,
        capacity_factor: int,
    ) -> dict[str, Any]:
        profile, solved, initial_objective = self._initial(
            member,
            payload_words=payload_words,
            capacity_factor=capacity_factor,
        )
        assert solved.schedule is not None
        initial = solved.schedule
        scope = _development_scope(initial, profile)
        results = {}
        certificates = {}
        for arm, max_values_per_move in (("a1", 1), ("a2", 2)):
            result = optimize_development_joint_tree_pack_epoch(
                initial,
                profile=profile,
                development_scope=scope,
                options=A2JointDevelopmentOptions(
                    max_values_per_move=max_values_per_move
                ),
            )
            results[arm] = result
            certificates[arm] = (
                certify_development_joint_result(
                    result,
                    profile=profile,
                    development_scope=scope,
                )
                if self.certify
                else None
            )

        capacity_id = f"{capacity_factor}p" if capacity_factor == 2 else "p"
        registered_ii = _registered_objective(
            member,
            payload_words=payload_words,
            capacity_id=capacity_id,
            state="II",
        )
        registered_aa = _registered_objective(
            member,
            payload_words=payload_words,
            capacity_id=capacity_id,
            state="AA",
        )
        initial_tuple = initial_objective.scientific_tuple
        a1_tuple = results["a1"].final_objective.scientific_tuple
        a2_tuple = results["a2"].final_objective.scientific_tuple
        a1_schedule_sha256 = schedule_sha256(results["a1"].final_schedule)
        a2_schedule_sha256 = schedule_sha256(results["a2"].final_schedule)
        record = {
            **_member_identity(member),
            "payload_words": payload_words,
            "capacity_id": capacity_id,
            "max_batch_words": profile.max_batch_words,
            "registered_scientific_tuples": {
                "II": list(registered_ii),
                "AA": list(registered_aa),
            },
            "initial": {
                "literal_registered_state_id": "II",
                "scientific_tuple": list(initial_tuple),
                "schedule_sha256": schedule_sha256(initial),
                "trees_sha256": fixed_tree_sha256(
                    initial.workload,
                    initial.trees,
                ),
                "equals_registered_ii_scientific_tuple": (
                    initial_tuple == registered_ii
                ),
            },
            "a1": _optimizer_result_record(
                member,
                results["a1"],
                certificate=certificates["a1"],
            ),
            "a2": _optimizer_result_record(
                member,
                results["a2"],
                certificate=certificates["a2"],
            ),
            "representation_invariant_checks": {
                "a1_scientific_equals_registered_ii": (
                    a1_tuple == registered_ii
                ),
                "a2_scientific_equals_registered_aa": (
                    a2_tuple == registered_aa
                ),
                "a1_a2_scientific_equal": a1_tuple == a2_tuple,
            },
            "canonical_tie_diagnostics": {
                "a1_literal_state_id": _literal_state_id(
                    member,
                    results["a1"].final_schedule.trees,
                ),
                "a2_literal_state_id": _literal_state_id(
                    member,
                    results["a2"].final_schedule.trees,
                ),
                "a1_a2_final_schedule_bytes_equal": (
                    a1_schedule_sha256 == a2_schedule_sha256
                ),
                "a1_a2_final_tree_bytes_equal": (
                    results["a1"].final_schedule.trees
                    == results["a2"].final_schedule.trees
                ),
            },
        }
        return record


def summarize_candidate_records(
    records: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Summarize exact candidate portfolios without timing dependence."""

    portfolio_distribution: Counter[str] = Counter()
    extra_pattern_distribution: Counter[str] = Counter()
    construction_failures = []
    pruned_xy_mismatches = []
    role0_formula_mismatches = []
    role1_formula_mismatches = []
    for record in records:
        member_id = record["member_id"]
        if record.get("candidate_generation_succeeded") is not True:
            construction_failures.append(member_id)
            continue
        families = record["candidate_families_by_role"]
        portfolio_key = (
            f"role0={','.join(families[0])};"
            f"role1={','.join(families[1])}"
        )
        portfolio_distribution[portfolio_key] += 1
        if record["pruned_xy_matches_registered_alternative_by_role"] != [
            True,
            True,
        ]:
            pruned_xy_mismatches.append(member_id)
        has_extra = [
            any(family != "pruned-xy" for family in role_families)
            for role_families in families
        ]
        pattern = {
            (False, False): "neither_role",
            (True, False): "role0_only",
            (False, True): "role1_only",
            (True, True): "both_roles",
        }[tuple(has_extra)]
        extra_pattern_distribution[pattern] += 1
        parameters = record["parameters"]
        expected_role0_congestion = (
            parameters["c"] >= 2 and parameters["a"] >= 2
        )
        expected_role1_congestion = (
            parameters["c"] >= 2
            and parameters["a"] + parameters["b"] >= 3
        )
        observed_role0 = (
            "congestion-priced-terminal-attachment" in families[0]
        )
        observed_role1 = (
            "congestion-priced-terminal-attachment" in families[1]
        )
        if observed_role0 != expected_role0_congestion:
            role0_formula_mismatches.append(member_id)
        if observed_role1 != expected_role1_congestion:
            role1_formula_mismatches.append(member_id)
    return {
        "parent_count": len(records),
        "construction_failure_member_ids": construction_failures,
        "pruned_xy_registered_tree_mismatch_member_ids": (
            pruned_xy_mismatches
        ),
        "portfolio_distribution": dict(sorted(portfolio_distribution.items())),
        "extra_candidate_role_pattern_distribution": dict(
            sorted(extra_pattern_distribution.items())
        ),
        "congestion_presence_formula": {
            "role0": "c>=2 and a>=2",
            "role1": "c>=2 and a+b>=3",
            "role0_mismatch_member_ids": role0_formula_mismatches,
            "role1_mismatch_member_ids": role1_formula_mismatches,
        },
        "all_candidate_checks_passed": not (
            construction_failures
            or pruned_xy_mismatches
            or role0_formula_mismatches
            or role1_formula_mismatches
        ),
    }


def _diagnostic_identity(record: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "member_id": record["member_id"],
        "parameters": record["parameters"],
        "a1_endpoint_id": record["a1"]["endpoint_id"],
        "a2_endpoint_id": record["a2"]["endpoint_id"],
        "a1_scientific_tuple": record["a1"]["scientific_tuple"],
        "a2_scientific_tuple": record["a2"]["scientific_tuple"],
        "registered_aa_scientific_tuple": record[
            "registered_scientific_tuples"
        ]["AA"],
    }


def summarize_optimizer_records(
    records: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build representation-invariant checks and separate byte diagnostics."""

    by_cell: dict[str, Any] = {}
    for payload_words in PAYLOAD_WORDS:
        for capacity_id in ("2p", "p"):
            selected = [
                record
                for record in records
                if (
                    record["payload_words"] == payload_words
                    and record["capacity_id"] == capacity_id
                )
            ]
            if not selected:
                continue
            a1_endpoints = Counter(
                record["a1"]["endpoint_id"] for record in selected
            )
            a2_endpoints = Counter(
                record["a2"]["endpoint_id"] for record in selected
            )
            a1_ii_failures = [
                record["member_id"]
                for record in selected
                if not record["representation_invariant_checks"][
                    "a1_scientific_equals_registered_ii"
                ]
            ]
            a2_aa_failures = [
                record["member_id"]
                for record in selected
                if not record["representation_invariant_checks"][
                    "a2_scientific_equals_registered_aa"
                ]
            ]
            a1_a2_failures = [
                record["member_id"]
                for record in selected
                if not record["representation_invariant_checks"][
                    "a1_a2_scientific_equal"
                ]
            ]
            nonliteral_aa = [
                _diagnostic_identity(record)
                for record in selected
                if (
                    capacity_id == "2p"
                    and record["a2"]["literal_registered_state_id"] != "AA"
                )
            ]
            schedule_mismatches = [
                _diagnostic_identity(record)
                for record in selected
                if (
                    capacity_id == "p"
                    and not record["canonical_tie_diagnostics"][
                        "a1_a2_final_schedule_bytes_equal"
                    ]
                )
            ]
            by_cell[f"p{payload_words}-{capacity_id}"] = {
                "parent_count": len(selected),
                "a1_endpoint_distribution": dict(
                    sorted(a1_endpoints.items())
                ),
                "a2_endpoint_distribution": dict(
                    sorted(a2_endpoints.items())
                ),
                "primary_representation_invariant_checks": {
                    "a1_scientific_equals_registered_ii_failure_ids": (
                        a1_ii_failures
                    ),
                    "a2_scientific_equals_registered_aa_failure_ids": (
                        a2_aa_failures
                    ),
                    "a1_a2_scientific_equal_failure_ids": a1_a2_failures,
                },
                "canonical_tie_diagnostics": {
                    "a2_nonliteral_aa_records": nonliteral_aa,
                    "a1_a2_schedule_byte_mismatch_records": (
                        schedule_mismatches
                    ),
                },
            }

    cap2 = [record for record in records if record["capacity_id"] == "2p"]
    capacity_p = [record for record in records if record["capacity_id"] == "p"]
    cap2_a1_failures = [
        record["member_id"]
        for record in cap2
        if not record["representation_invariant_checks"][
            "a1_scientific_equals_registered_ii"
        ]
    ]
    cap2_a2_failures = [
        record["member_id"]
        for record in cap2
        if not record["representation_invariant_checks"][
            "a2_scientific_equals_registered_aa"
        ]
    ]
    capacity_p_agreement_failures = [
        record["member_id"]
        for record in capacity_p
        if not record["representation_invariant_checks"][
            "a1_a2_scientific_equal"
        ]
    ]

    def unique_ids(items: Sequence[Mapping[str, Any]]) -> list[str]:
        return sorted({item["member_id"] for item in items})

    cap2_nonliteral = [
        record
        for record in cap2
        if record["a2"]["literal_registered_state_id"] != "AA"
    ]
    capacity_p_byte_mismatches = [
        record
        for record in capacity_p
        if not record["canonical_tie_diagnostics"][
            "a1_a2_final_schedule_bytes_equal"
        ]
    ]
    primary_passed = not (
        cap2_a1_failures
        or cap2_a2_failures
        or capacity_p_agreement_failures
    )
    return {
        "optimizer_cell_count": len(records),
        "parent_count": len({record["member_id"] for record in records}),
        "payload_values": sorted(
            {record["payload_words"] for record in records}
        ),
        "by_payload_and_capacity": by_cell,
        "primary_representation_invariant_checks": {
            "capacity_2p_a1_scientific_equals_registered_ii": {
                "observation_count": len(cap2),
                "failure_member_ids": cap2_a1_failures,
                "passed": not cap2_a1_failures,
            },
            "capacity_2p_a2_scientific_equals_registered_aa": {
                "observation_count": len(cap2),
                "failure_member_ids": cap2_a2_failures,
                "passed": not cap2_a2_failures,
            },
            "capacity_p_a1_a2_scientific_equal": {
                "observation_count": len(capacity_p),
                "failure_member_ids": capacity_p_agreement_failures,
                "passed": not capacity_p_agreement_failures,
            },
            "all_primary_checks_passed": primary_passed,
        },
        "canonical_tie_diagnostics_not_primary_failures": {
            "capacity_2p_a2_nonliteral_aa_parent_ids": unique_ids(
                cap2_nonliteral
            ),
            "capacity_2p_a2_nonliteral_aa_records": [
                _diagnostic_identity(record) for record in cap2_nonliteral
            ],
            "capacity_p_a1_a2_schedule_byte_mismatch_parent_ids": (
                unique_ids(capacity_p_byte_mismatches)
            ),
            "capacity_p_a1_a2_schedule_byte_mismatch_records": [
                _diagnostic_identity(record)
                for record in capacity_p_byte_mismatches
            ],
        },
    }


def _source_hashes() -> list[dict[str, Any]]:
    records = []
    for relative_path in SOURCE_PATHS:
        path = ROOT / relative_path
        raw = path.read_bytes()
        records.append(
            {
                "path": relative_path.as_posix(),
                "byte_count": len(raw),
                "sha256": sha256_bytes(raw),
            }
        )
    return records


def _registry_members() -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]]]:
    registry = CONTRACT.REGISTRY
    CONTRACT.verify_registry(registry)
    members = list(registry["members"])
    member_by_id = {member["member_id"]: member for member in members}
    core = [
        member_by_id[member_id]
        for member_id in registry["confirmatory_core"]["member_ids"]
    ]
    if len(members) != 112 or len(core) != 36:
        raise ValueError("rectilinear registry/core cardinality changed")
    return members, core


def _select_case_members(
    members: Sequence[Mapping[str, Any]],
    triples: Sequence[tuple[int, int, int]],
) -> list[Mapping[str, Any]]:
    by_triple = {_member_parameters(member): member for member in members}
    if len(set(triples)) != len(triples):
        raise ValueError("case triples must be unique")
    missing = [triple for triple in triples if triple not in by_triple]
    if missing:
        raise ValueError(f"case triples are not registered: {missing!r}")
    selected = {by_triple[triple]["member_id"] for triple in triples}
    return [member for member in members if member["member_id"] in selected]


def build_receipt(
    *,
    scope: str,
    case_triples: Sequence[tuple[int, int, int]] = (),
    certify: bool = False,
    progress: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    """Run the requested exact probe scope and return its canonical envelope."""

    members, core = _registry_members()
    if scope == "full":
        candidate_members = members
        optimizer_members = core
        payloads = PAYLOAD_WORDS
    elif scope == "core":
        candidate_members = core
        optimizer_members = core
        payloads = PAYLOAD_WORDS
    elif scope == "smoke":
        candidate_members = _select_case_members(members, SMOKE_TRIPLES)
        optimizer_members = candidate_members
        payloads = (1,)
    elif scope == "case":
        if not case_triples:
            raise ValueError("case scope requires at least one triple")
        candidate_members = _select_case_members(members, case_triples)
        optimizer_members = candidate_members
        payloads = PAYLOAD_WORDS
    else:
        raise ValueError(f"unknown probe scope: {scope!r}")

    runner = ProbeRunner(certify=certify, progress=progress)
    candidate_records = []
    for index, member in enumerate(candidate_members, start=1):
        candidate_records.append(runner.candidate_record(member))
        if progress is not None and (
            index == len(candidate_members) or index % 16 == 0
        ):
            progress(
                f"candidate audit {index}/{len(candidate_members)} parents"
            )

    optimizer_records = []
    for index, member in enumerate(optimizer_members, start=1):
        for payload_words in payloads:
            for capacity_factor in CAPACITY_FACTORS:
                optimizer_records.append(
                    runner.optimizer_cell(
                        member,
                        payload_words=payload_words,
                        capacity_factor=capacity_factor,
                    )
                )
        if progress is not None:
            progress(
                f"optimizer replay {index}/{len(optimizer_members)} parents"
            )

    candidate_summary = summarize_candidate_records(candidate_records)
    optimizer_summary = summarize_optimizer_records(optimizer_records)
    registry_bytes = CONTRACT.canonical_json_bytes(CONTRACT.REGISTRY)
    receipt = {
        "schema": SCHEMA_ID,
        "schema_version": SCHEMA_VERSION,
        "probe_id": PROBE_ID,
        "artifact_status": "synthetic-development-source-behavior-only",
        "requested_scope": scope,
        "requested_scope_complete": True,
        "run_definition": {
            "candidate_parent_domain": (
                "all-112-registered-parents"
                if scope == "full"
                else "selected-parents"
            ),
            "optimizer_parent_domain": (
                "registered-36-parent-core"
                if scope in {"full", "core"}
                else "selected-parents"
            ),
            "payload_words": list(payloads),
            "capacity_ids": ["2p", "p"],
            "optimizer_arms": {
                "A1": {"max_values_per_move": 1},
                "A2": {"max_values_per_move": 2},
            },
            "independent_optimizer_certificate_replay_requested": certify,
            "timings_excluded_from_canonical_receipt": True,
        },
        "claim_boundary": {
            "development_only": True,
            "synthetic_registered_geometry_only": True,
            "current_production_python_candidate_generator_exercised": True,
            "current_production_python_optimizer_exercised": True,
            "confirmatory_result_claimed": False,
            "evidence_eligible": False,
            "statistical_independence_claimed": False,
            "runtime_execution_verified": False,
            "runtime_equivalence_claimed": False,
            "device_ir_lowering_verified": False,
            "fabric_simulator_execution_verified": False,
            "fabric_simulator_performance_claimed": False,
            "chemistry_input_used": False,
            "chemistry_relevance_verified": False,
            "physical_wse3_execution_verified": False,
            "hardware_performance_claimed": False,
            "all_tree_local_optimality_claimed": False,
            "all_pair_local_optimality_claimed": False,
            "global_joint_optimality_claimed": False,
            "repository_wide_source_closure_claimed": False,
        },
        "environment": {
            "python_implementation": platform.python_implementation(),
            "python_version": platform.python_version(),
        },
        "source_hashes": _source_hashes(),
        "registered_source": {
            "registry_id": CONTRACT.REGISTRY["registry_id"],
            "registry_sha256": CONTRACT.REGISTRY_SHA256,
            "canonical_registry_byte_count": len(registry_bytes),
            "member_count": len(members),
            "core_member_count": len(core),
            "core_member_ids": [
                member["member_id"] for member in core
            ],
            "core_member_hashes": list(
                CONTRACT.REGISTRY["confirmatory_core"]["member_hashes"]
            ),
            "producer_registry_verified_in_process": True,
            "independent_registry_verifier_invoked": False,
            "independent_verifier_source_hashed": (
                INDEPENDENT_VERIFIER_PATH
                in [ROOT / path for path in SOURCE_PATHS]
            ),
        },
        "candidate_audit": {
            "records": candidate_records,
            "summary": candidate_summary,
        },
        "optimizer_replay": {
            "records": optimizer_records,
            "summary": optimizer_summary,
        },
    }
    receipt_bytes = canonical_json_bytes(receipt)
    return {
        "receipt": receipt,
        "receipt_sha256": sha256_bytes(receipt_bytes),
        "receipt_sha256_scope": (
            "sha256-of-canonical-ascii-json-bytes-of-receipt-field"
        ),
    }


def _parse_triple(value: str) -> tuple[int, int, int]:
    try:
        fields = tuple(int(field) for field in value.split(","))
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "case must be three comma-separated integers"
        ) from error
    if len(fields) != 3 or any(field <= 0 for field in fields):
        raise argparse.ArgumentTypeError(
            "case must be three positive comma-separated integers"
        )
    return fields


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run the synthetic development-only Experiment 017 rectilinear "
            "production-source probe and emit one canonical JSON receipt."
        )
    )
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument(
        "--full",
        action="store_true",
        help=(
            "audit candidates on all 112 parents and replay A1/A2 on the "
            "complete 36-parent core for p=1,2 and capacities 2p,p"
        ),
    )
    scope.add_argument(
        "--core",
        action="store_true",
        help=(
            "audit and replay the complete 36-parent core for p=1,2 and "
            "capacities 2p,p"
        ),
    )
    scope.add_argument(
        "--smoke",
        action="store_true",
        help="run three representative parents at p=1 (the default)",
    )
    scope.add_argument(
        "--case",
        action="append",
        type=_parse_triple,
        metavar="A,B,C",
        help=(
            "run one registered parent for p=1,2 and both capacities; "
            "repeat to select multiple parents"
        ),
    )
    parser.add_argument(
        "--certify",
        action="store_true",
        help=(
            "independently replay every optimizer result; substantially "
            "slower and intended for explicit manual runs"
        ),
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write canonical JSON plus newline to this path instead of stdout",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _argument_parser()
    args = parser.parse_args(argv)
    if args.full:
        scope = "full"
    elif args.core:
        scope = "core"
    elif args.case:
        scope = "case"
    else:
        scope = "smoke"

    started = time.perf_counter()

    def progress(message: str) -> None:
        print(f"[{PROBE_ID}] {message}", file=sys.stderr, flush=True)

    try:
        envelope = build_receipt(
            scope=scope,
            case_triples=tuple(args.case or ()),
            certify=args.certify,
            progress=progress,
        )
        encoded = canonical_json_bytes(envelope) + b"\n"
        if args.output is None:
            sys.stdout.buffer.write(encoded)
            sys.stdout.buffer.flush()
        else:
            args.output.write_bytes(encoded)
        elapsed = time.perf_counter() - started
        progress(
            f"complete in {elapsed:.3f}s; "
            f"receipt_sha256={envelope['receipt_sha256']}"
        )
        primary_passed = envelope["receipt"]["optimizer_replay"]["summary"][
            "primary_representation_invariant_checks"
        ]["all_primary_checks_passed"]
        candidate_passed = envelope["receipt"]["candidate_audit"]["summary"][
            "all_candidate_checks_passed"
        ]
        return 0 if primary_passed and candidate_passed else 2
    except Exception as error:
        print(f"{PROBE_ID}: error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
