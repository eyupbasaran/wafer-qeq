from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import pytest

from waferqeq_compiler.a2_activation import A2Authorization
from waferqeq_compiler.a2_joint_optimizer import (
    A2JointDevelopmentOptions,
    certify_development_joint_result,
    generate_development_tree_candidates,
    open_development_optimizer_scope,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
)
from waferqeq_compiler.lexicographic_fixed_tree import (
    solve_fixed_tree_lexicographic_exhaustive,
)


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT_DIR = ROOT / "experiments" / "017_a2_critical_pair_development"
PRODUCER_PATH = EXPERIMENT_DIR / "strict_pair_family_contract_v1.py"
VERIFIER_PATH = ROOT / "tools" / "verify_experiment017_strict_pair_family.py"

EXPECTED_MEMBER_SHA256 = {
    1: "68420d78bf760146fc49ba015c8fe4e1335a93318b7c3a90df53942743897f7a",
    2: "8de649df248c58d1a3c29a4ef230fc0948b0001b22ae6602cdf79e4cc8534bb9",
    3: "782e2db057432d9f53ad585241ada5762624b5e0e1a36d9b268ae0b1fd739cb8",
}
EXPECTED_REGISTRY_SHA256 = (
    "1935961345c774ae462740f37f0bf16defc207327a1f9b7a30f8af073fb43207"
)
EXPECTED_CAPACITY_P_ENDPOINT = {
    1: ("IA", ("incumbent", "pruned-xy")),
    2: (
        "A0+C1",
        ("pruned-xy", "congestion-priced-terminal-attachment"),
    ),
    3: (
        "I0+C1",
        ("incumbent", "congestion-priced-terminal-attachment"),
    ),
}
EXPECTED_CONGESTION_PATHS = {
    2: (
        ((2, 2), (1, 2), (1, 1), (0, 1), (0, 0)),
        (
            (4, 2),
            (3, 2),
            (3, 1),
            (2, 1),
            (1, 1),
            (0, 1),
            (0, 0),
        ),
    ),
    3: (
        (
            (3, 3),
            (2, 3),
            (2, 2),
            (2, 1),
            (1, 1),
            (0, 1),
            (0, 0),
        ),
        (
            (6, 3),
            (5, 3),
            (5, 2),
            (5, 1),
            (4, 1),
            (3, 1),
            (2, 1),
            (1, 1),
            (0, 1),
            (0, 0),
        ),
    ),
}


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


producer = _load("experiment017_strict_pair_family_producer_v1", PRODUCER_PATH)
verifier = _load(
    "experiment017_strict_pair_family_independent_verifier_v1",
    VERIFIER_PATH,
)


def _coordinate_to_pe(width: int, coordinate: list[int]) -> int:
    return coordinate[1] * width + coordinate[0]


def _path_tree(
    record: dict[str, object],
    role: int,
    key: str,
) -> MulticastTree:
    width = record["dimensions"]["width"]
    role_record = record["roles"][role]
    path = role_record[key]
    root = _coordinate_to_pe(width, role_record["source"])
    terminal = _coordinate_to_pe(width, role_record["remote_terminal"])
    edges = tuple(
        sorted(
            (
                _coordinate_to_pe(width, source),
                _coordinate_to_pe(width, target),
            )
            for source, target in zip(path, path[1:])
        )
    )
    return MulticastTree(
        value_id=role,
        root_pe=root,
        terminal_pes=tuple(sorted((root, terminal))),
        edges=edges,
    )


def _state_trees(
    record: dict[str, object],
    state: str,
) -> tuple[MulticastTree, ...]:
    return tuple(
        _path_tree(
            record,
            role,
            "alternative_path" if state[role] == "A" else "incumbent_path",
        )
        for role in range(2)
    )


def _workload(
    record: dict[str, object],
    payload_words: int,
) -> WorkloadIR:
    width = record["dimensions"]["width"]
    demands = []
    for role, role_record in enumerate(record["roles"]):
        source = _coordinate_to_pe(width, role_record["source"])
        terminal = _coordinate_to_pe(width, role_record["remote_terminal"])
        demands.append(
            ValueDemand(
                value_id=role,
                source_pe=source,
                terminal_pes=tuple(sorted((source, terminal))),
                payload_words=payload_words,
            )
        )
    return WorkloadIR(
        mesh=MeshSpec(width, width),
        demands=tuple(demands),
        label=f"experiment017-square-family-m{record['m']}-p{payload_words}",
        provenance=(("cohort", "development"),),
    )


def _profile(
    record: dict[str, object],
    payload_words: int,
    capacity_multiplier: int,
) -> AbstractProfile:
    shared = record["capacity_contract"]["shared_profile_fields"]
    return AbstractProfile(
        profile_id=(
            f"experiment017-square-family-m{record['m']}-"
            f"p{payload_words}-capacity-{capacity_multiplier}p"
        ),
        slots_per_epoch=shared["slots_per_epoch"],
        max_batch_words=capacity_multiplier * payload_words,
        max_outgoing_batches_per_pe_slot=shared["max_outgoing_batches_per_pe_slot"],
        max_incoming_batches_per_pe_slot=shared["max_incoming_batches_per_pe_slot"],
        max_resident_words_per_pe=(
            shared["max_resident_words_multiplier"] * payload_words
        ),
        resource_capacities=tuple(sorted(shared["resource_capacities"].items())),
    )


def _solve(
    record: dict[str, object],
    *,
    state: str,
    payload_words: int,
    capacity_multiplier: int,
):
    result = solve_fixed_tree_lexicographic_exhaustive(
        _workload(record, payload_words),
        _state_trees(record, state),
        _profile(record, payload_words, capacity_multiplier),
    )
    assert result.status == "optimal"
    assert result.schedule is not None
    assert result.verification is not None
    return result


def _scientific_tuple(result, payload_words: int) -> tuple[int, ...]:
    return (
        result.optimal_epoch_count,
        result.optimal_batch_count,
        result.optimal_maximum_directed_link_batches,
        result.verification.tree_edge_count * payload_words,
        result.verification.transit_only_memberships * payload_words,
    )


def _scope(
    schedule,
    profile: AbstractProfile,
):
    authorization = A2Authorization(
        cohort="development",
        protocol_sha256=hashlib.sha256(
            b"experiment017-square-family-development-v1"
        ).hexdigest(),
        activation_closure_sha256=None,
    )
    return open_development_optimizer_scope(
        schedule.workload,
        profile,
        authorization,
    )


def _candidate_family_for_tree(
    tree: MulticastTree,
    *,
    incumbent: MulticastTree,
    candidates,
) -> str:
    if tree == incumbent:
        return "incumbent"
    matches = [candidate.family for candidate in candidates if candidate.tree == tree]
    assert len(matches) == 1
    return matches[0]


def _expected_scaled_tuple(
    unit_payload_tuple: list[int],
    payload_words: int,
) -> tuple[int, ...]:
    return (
        *unit_payload_tuple[:3],
        unit_payload_tuple[3] * payload_words,
        unit_payload_tuple[4] * payload_words,
    )


def test_registry_and_member_hashes_are_exact_and_independently_verified() -> None:
    assert producer.REGISTERED_EXACT_M_VALUES == (1, 2, 3)
    for m, expected_sha256 in EXPECTED_MEMBER_SHA256.items():
        record = producer.strict_pair_family_member_record_v1(m)
        assert producer.strict_pair_family_member_sha256_v1(m) == (expected_sha256)
        receipt = verifier.verify_family_record(record)
        assert receipt["record_kind"] == "member"
        assert receipt["m"] == m
        assert receipt["record_sha256"] == expected_sha256
        assert receipt["verified"] is True
        assert receipt["independent_exact_cell_count"] == 16
        assert receipt["independent_exact_solver_used"] is True
        assert receipt["structural_formulas_replayed"] is True
        assert receipt["producer_contract_imported"] is False
        assert receipt["compiler_or_scheduler_imported"] is False
        assert receipt["execution_or_outcome_observed"] is False
        assert receipt["evidence_eligible"] is False

    registry = producer.strict_pair_family_registry_record_v1()
    assert producer.strict_pair_family_registry_sha256_v1() == (
        EXPECTED_REGISTRY_SHA256
    )
    assert [member["member_sha256"] for member in registry["members"]] == list(
        EXPECTED_MEMBER_SHA256.values()
    )
    receipt = verifier.verify_family_record(registry)
    assert receipt["record_kind"] == "registry"
    assert receipt["m"] is None
    assert receipt["record_sha256"] == EXPECTED_REGISTRY_SHA256
    assert receipt["independent_exact_cell_count"] == 48
    assert receipt["independent_exact_solver_used"] is True
    assert receipt["structural_formulas_replayed"] is True


@pytest.mark.parametrize("m", (1, 2, 3))
def test_member_geometry_and_formula_scaling_are_exact(m: int) -> None:
    record = producer.strict_pair_family_member_record_v1(m)
    assert record["dimensions"] == {
        "width": 2 * m + 1,
        "height": 2 * m + 1,
    }
    assert [role["terminal_depth"] for role in record["roles"]] == [
        2 * m,
        3 * m,
    ]
    invariants = record["structural_invariants"]
    assert invariants["directed_cross_role_overlap_counts"] == [
        m,
        0,
        0,
        2 * m,
    ]
    assert invariants["total_focal_edge_incidence_by_state"] == [5 * m] * 4
    assert invariants["occupied_epoch_prediction"] == 3 * m
    assert invariants["payload_word_hop_coefficient"] == 5 * m
    assert invariants["transit_resident_word_coefficient"] == 5 * m - 2
    assert invariants["local_plus_transit_merge_required_in_aa"] is True
    assert record["exact_oracle_boundary"] == {
        "event_count": 5 * m,
        "validated_event_cap": 16,
        "registered_exact_member": True,
    }
    assert all(
        value is False
        for key, value in record["claim_boundary"].items()
        if key != "structural_all_positive_m_theorem_recorded_separately"
    )


@pytest.mark.parametrize(
    ("m", "payload_words"),
    ((1, 1), (2, 1), (3, 1), (1, 2), (2, 2), (3, 2)),
)
def test_exact_four_state_oracle_reproduces_registered_formulas(
    m: int,
    payload_words: int,
) -> None:
    record = producer.strict_pair_family_member_record_v1(m)
    for capacity_key, capacity_multiplier in (("capacity_2p", 2), ("capacity_p", 1)):
        expected = record["capacity_contract"][capacity_key][
            "unit_payload_objectives_by_state"
        ]
        observed = [
            _scientific_tuple(
                _solve(
                    record,
                    state=state,
                    payload_words=payload_words,
                    capacity_multiplier=capacity_multiplier,
                ),
                payload_words,
            )
            for state in producer.STATE_ORDER
        ]
        expected_scaled = [
            _expected_scaled_tuple(item, payload_words) for item in expected
        ]
        independently_observed = [
            verifier.independent_fixed_path_objective(
                m=m,
                payload_words=payload_words,
                capacity_multiplier=capacity_multiplier,
                state=state,
            )
            for state in producer.STATE_ORDER
        ]
        assert observed == expected_scaled
        assert independently_observed == expected_scaled
        assert independently_observed == observed


@pytest.mark.parametrize("m", (1, 2, 3))
def test_current_production_portfolio_matches_scale_specific_registration(
    m: int,
) -> None:
    record = producer.strict_pair_family_member_record_v1(m)
    initial = _solve(
        record,
        state="II",
        payload_words=1,
        capacity_multiplier=2,
    ).schedule
    profile = _profile(record, 1, 2)
    development_scope = _scope(initial, profile)
    candidates = tuple(
        generate_development_tree_candidates(
            initial,
            value_id=role,
            development_scope=development_scope,
        )
        for role in range(2)
    )
    expected = record["production_portfolio_expectation"]
    assert [
        [candidate.family for candidate in role_candidates]
        for role_candidates in candidates
    ] == expected["candidate_families_by_role"]
    assert tuple(
        role_candidates[0].tree for role_candidates in candidates
    ) == _state_trees(record, "AA")

    if m == 1:
        assert all(len(role_candidates) == 1 for role_candidates in candidates)
        return
    width = record["dimensions"]["width"]
    for role, path in enumerate(EXPECTED_CONGESTION_PATHS[m]):
        expected_edges = tuple(
            sorted(
                (
                    source[1] * width + source[0],
                    target[1] * width + target[0],
                )
                for source, target in zip(path, path[1:])
            )
        )
        assert candidates[role][1].tree.edges == expected_edges


@pytest.mark.parametrize("m", (1, 2, 3))
@pytest.mark.parametrize("payload_words", (1, 2))
def test_a1_a2_scale_at_2p_and_capacity_p_endpoint_is_not_overgeneralized(
    m: int,
    payload_words: int,
) -> None:
    record = producer.strict_pair_family_member_record_v1(m)
    expectation = record["production_portfolio_expectation"]
    results_by_capacity = {}
    for capacity_multiplier in (2, 1):
        profile = _profile(record, payload_words, capacity_multiplier)
        initial = _solve(
            record,
            state="II",
            payload_words=payload_words,
            capacity_multiplier=capacity_multiplier,
        ).schedule
        development_scope = _scope(initial, profile)
        candidates = tuple(
            generate_development_tree_candidates(
                initial,
                value_id=role,
                development_scope=development_scope,
            )
            for role in range(2)
        )
        a1 = optimize_development_joint_tree_pack_epoch(
            initial,
            profile=profile,
            development_scope=development_scope,
            options=A2JointDevelopmentOptions(max_values_per_move=1),
        )
        a2 = optimize_development_joint_tree_pack_epoch(
            initial,
            profile=profile,
            development_scope=development_scope,
            options=A2JointDevelopmentOptions(max_values_per_move=2),
        )
        certify_development_joint_result(
            a1,
            profile=profile,
            development_scope=development_scope,
        )
        certify_development_joint_result(
            a2,
            profile=profile,
            development_scope=development_scope,
        )
        results_by_capacity[capacity_multiplier] = (
            initial,
            candidates,
            a1,
            a2,
        )

    initial_2p, _candidates_2p, a1_2p, a2_2p = results_by_capacity[2]
    assert a1_2p.final_schedule.trees == initial_2p.trees
    assert not a1_2p.descent_steps
    assert a2_2p.final_schedule.trees == _state_trees(record, "AA")
    assert len(a2_2p.descent_steps) == 1
    accepted = a2_2p.trials[a2_2p.descent_steps[0].accepted_attempt_index]
    assert accepted.phase == "two-value-reroute"
    assert accepted.families == ("pruned-xy", "pruned-xy")

    initial_p, _candidates_p, a1_p, a2_p = results_by_capacity[1]
    assert a1_p.final_schedule.trees == a2_p.final_schedule.trees
    assert a1_p.final_objective == a2_p.final_objective
    final_families_list = ["incumbent", "incumbent"]
    for step in a1_p.descent_steps:
        trial = a1_p.trials[step.accepted_attempt_index]
        for role, family in zip(trial.value_ids, trial.families):
            final_families_list[role] = family
    final_families = tuple(final_families_list)
    expected_state, expected_families = EXPECTED_CAPACITY_P_ENDPOINT[m]
    assert expectation["capacity_p_expected_state_id"] == expected_state
    assert final_families == expected_families
    assert tuple(expectation["capacity_p_expected_families_by_role"]) == (
        expected_families
    )
    assert all(
        a2_p.trials[step.accepted_attempt_index].phase == "one-value-reroute"
        for step in a2_p.descent_steps
    )
    assert expectation["capacity_p_ia_generalized_beyond_m1"] is False
    if m == 1:
        assert a1_p.final_schedule.trees == _state_trees(record, "IA")
    else:
        assert a1_p.final_schedule.trees not in {
            _state_trees(record, state) for state in producer.STATE_ORDER
        }


@pytest.mark.parametrize(
    "mutation",
    (
        "extra",
        "m",
        "dimension",
        "path",
        "overlap",
        "transit",
        "portfolio",
        "generalized-ia",
        "objective",
        "runtime-claim",
    ),
)
def test_independent_verifier_rejects_registered_mutations(
    mutation: str,
) -> None:
    record = copy.deepcopy(producer.strict_pair_family_member_record_v1(2))
    if mutation == "extra":
        record["extra"] = False
    elif mutation == "m":
        record["m"] = 3
    elif mutation == "dimension":
        record["dimensions"]["width"] += 1
    elif mutation == "path":
        record["roles"][0]["alternative_path"][1] = [2, 1]
    elif mutation == "overlap":
        record["structural_invariants"]["directed_cross_role_overlap_counts"][0] += 1
    elif mutation == "transit":
        record["structural_invariants"]["transit_resident_word_coefficient"] += 1
    elif mutation == "portfolio":
        record["production_portfolio_expectation"]["candidate_families_by_role"][
            0
        ].pop()
    elif mutation == "generalized-ia":
        record["production_portfolio_expectation"][
            "capacity_p_ia_generalized_beyond_m1"
        ] = True
    elif mutation == "objective":
        record["capacity_contract"]["capacity_2p"]["unit_payload_objectives_by_state"][
            3
        ][1] += 1
    elif mutation == "runtime-claim":
        record["claim_boundary"]["runtime_merge_support_claimed"] = True
    else:
        raise AssertionError("unknown mutation")
    with pytest.raises(verifier.StrictPairFamilyVerificationError):
        verifier.verify_family_record(record)


@pytest.mark.parametrize("bad_m", (0, 4, True, 1.0, "1"))
def test_producer_and_verifier_reject_unregistered_m(bad_m: object) -> None:
    with pytest.raises(producer.StrictPairFamilyContractV1Error):
        producer.strict_pair_family_member_record_v1(bad_m)
    record = copy.deepcopy(producer.strict_pair_family_member_record_v1(1))
    record["m"] = bad_m
    with pytest.raises(verifier.StrictPairFamilyVerificationError):
        verifier.verify_family_record(record)


def test_parser_rejects_duplicate_non_ascii_and_huge_integer_inputs() -> None:
    with pytest.raises(
        verifier.StrictPairFamilyVerificationError,
        match="duplicate JSON",
    ):
        verifier.parse_and_verify_family_bytes(b'{"schema":1,"schema":2}')
    with pytest.raises(
        verifier.StrictPairFamilyVerificationError,
        match="strict ASCII",
    ):
        verifier.parse_and_verify_family_bytes("é".encode())
    with pytest.raises(
        verifier.StrictPairFamilyVerificationError,
        match="too large",
    ):
        verifier.parse_and_verify_family_bytes(b'{"schema":1,"m":' + b"9" * 100 + b"}")


def test_verifier_has_no_producer_compiler_or_scheduler_import() -> None:
    source = VERIFIER_PATH.read_text(encoding="utf-8")
    assert "import strict_pair_family_contract_v1" not in source
    assert "from strict_pair_family_contract_v1" not in source
    assert "import waferqeq_compiler" not in source
    assert "from waferqeq_compiler" not in source
    assert "ScheduleIR" not in source
    assert "MulticastTree" not in source
    assert "optimize_" not in source


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("payload_words", 0),
        ("payload_words", 3),
        ("payload_words", True),
        ("capacity_multiplier", 0),
        ("capacity_multiplier", 3),
        ("capacity_multiplier", True),
        ("state", "XX"),
        ("state", 1),
    ),
)
def test_independent_solver_rejects_out_of_domain_arguments(
    field: str,
    value: object,
) -> None:
    arguments = {
        "m": 1,
        "payload_words": 1,
        "capacity_multiplier": 2,
        "state": "II",
    }
    arguments[field] = value
    with pytest.raises(verifier.StrictPairFamilyVerificationError):
        verifier.independent_fixed_path_objective(**arguments)


def test_standalone_cli_emits_canonical_receipt(tmp_path: Path) -> None:
    input_path = tmp_path / "square-family-m3.json"
    input_path.write_bytes(producer.strict_pair_family_member_bytes_v1(3))
    completed = subprocess.run(
        [
            sys.executable,
            "-I",
            str(VERIFIER_PATH),
            "--input",
            str(input_path),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    receipt = json.loads(completed.stdout)
    assert receipt["verified"] is True
    assert receipt["m"] == 3
    assert completed.stdout == (
        json.dumps(
            receipt,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
        + "\n"
    )
