from __future__ import annotations

import hashlib
import importlib.util
import json
import copy
from dataclasses import replace
from pathlib import Path
import subprocess
import sys

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / 'experiments/013_frontier_scheduler_a11'
DATASET = REPO / 'data/generated/lammps-reaxff-cho105-exact-v1'
CHO105_ARTIFACT_REASON = (
    'external content-addressed CHO105 artifact is not installed'
)
# Skip only genuine absence. A file or broken symlink at the artifact path is
# malformed installed state and must reach the fail-closed validation path.
CHO105_ARTIFACT_ABSENT = not DATASET.exists() and not DATASET.is_symlink()
pytestmark = pytest.mark.artifact_required
RUNNER = EXPERIMENT / 'run_experiment.py'
SPEC = importlib.util.spec_from_file_location(
    'waferqeq_experiment013_frontier_scheduler_a11',
    RUNNER,
)
assert SPEC is not None and SPEC.loader is not None
A11 = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = A11
SPEC.loader.exec_module(A11)


FROZEN_EVIDENCE_SHA256 = (
    '12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f'
)
M4_SELECTED_SCHEDULE_SHA256 = (
    '84003bbc426b75d4ee6acac5bb843153cb069527f54c20b652e15218c51eae9b'
)
M4_PRECEDENCE_CERTIFICATE_SHA256 = (
    '41ee7bd605ae1e9fab00c376a97b98ed33c67819062eb2c34f4ccb0c957ac34a'
)


@pytest.fixture(scope='module')
def replayed_evidence() -> dict[str, object]:
    if CHO105_ARTIFACT_ABSENT:
        pytest.skip(CHO105_ARTIFACT_REASON)
    return A11.build_evidence()


def test_canonical_evidence_is_frozen_and_byte_replayable(
    replayed_evidence: dict[str, object],
) -> None:
    payload = A11.EVIDENCE.read_bytes()
    assert hashlib.sha256(payload).hexdigest() == FROZEN_EVIDENCE_SHA256
    assert payload == A11.encode_evidence_bytes(replayed_evidence)
    assert payload == A11.canonical_bytes(json.loads(payload)) + b'\n'


def test_all_fifty_frozen_optimal_cases_match_exact_epochs(
    replayed_evidence: dict[str, object],
) -> None:
    corpus = replayed_evidence['frozen_exact_corpus']
    assert corpus['classification_counts'] == {
        'capped': 4,
        'infeasible': 11,
        'optimal': 50,
    }
    assert corpus['evaluated_optimal_case_count'] == 50
    assert corpus['verified_incumbent_count'] == 50
    assert corpus['exact_epoch_match_count'] == 50
    assert corpus['maximum_epoch_gap'] == 0
    assert len(corpus['cases']) == 50
    assert all(case['epoch_gap'] == 0 for case in corpus['cases'])
    assert all(case['a11']['status'] == 'feasible' for case in corpus['cases'])
    for case in corpus['cases']:
        bound = case['a11']['epoch_lower_bound']
        assert bound['workload_sha256'] == case['workload_sha256']
        assert (
            bound['abstract_profile_sha256']
            == case['abstract_profile_sha256']
        )
        assert bound['fixed_tree_set_sha256'] == case['fixed_tree_set_sha256']
        assert bound['schedule_sha256'] is None
        batch_bound = case['a11']['batch_lower_bounds']
        assert batch_bound['workload_sha256'] == case['workload_sha256']
        assert batch_bound['abstract_profile_id'] == case['abstract_profile_id']
        assert (
            batch_bound['abstract_profile_sha256']
            == case['abstract_profile_sha256']
        )
        assert batch_bound['fixed_tree_set_sha256'] == case['fixed_tree_set_sha256']
        assert batch_bound['max_batch_words'] == case['max_batch_words']

    totals = corpus['primitive_totals_all_attempts']
    assert totals['packing_call_count'] == 1310
    assert totals['packing_exact_mode_call_count'] == 1310
    assert totals['packing_complete_exact_frontier_call_count'] == 1310
    assert totals['packing_fallback_call_count'] == 0
    assert totals['packing_candidate_truncation_count'] == 0
    assert totals['packing_fallback_reason_counts'] == {}
    assert totals['attempt_status_counts'] == {'failed': 10, 'feasible': 500}


def test_m4_replays_both_policy_arms_and_selects_19_962(
    replayed_evidence: dict[str, object],
) -> None:
    frozen_m4 = replayed_evidence['frozen_m4']
    selected = frozen_m4['a11']
    assert frozen_m4['value_edge_operation_count'] == 6288
    assert frozen_m4['policy_arm_count'] == 2
    assert frozen_m4['evaluated_horizons'] == [19, 20, 21, 22, 23]
    assert frozen_m4['evaluated_horizon_count'] == 5
    assert frozen_m4['policy_horizon_attempt_count'] == 10
    assert selected['epoch_count'] == 19
    assert selected['batch_count'] == 962
    assert selected['used_step_count'] == 33
    assert selected['matched_epoch_lower_bound'] is True
    assert selected['selected_admission_policy'] == (
        'reverse-urgency-greedy-admission-v1'
    )
    assert selected['selected_requested_horizon'] == 19
    assert selected['first_feasible_requested_horizon'] == 19
    assert selected['last_evaluated_requested_horizon'] == 23
    assert selected['secondary_slack_horizons'] == 4
    assert selected['secondary_horizon_target'] == 23
    assert selected['secondary_horizon_window_status'] == 'completed'
    assert selected['stop_reason'] == 'bounded-secondary-window-completed'
    assert selected['schedule_sha256'] == M4_SELECTED_SCHEDULE_SHA256
    assert (
        selected['precedence_certificate_sha256']
        == M4_PRECEDENCE_CERTIFICATE_SHA256
    )
    epoch_bound = selected['epoch_lower_bound']
    assert epoch_bound['workload_sha256'] == frozen_m4['workload_sha256']
    assert (
        epoch_bound['abstract_profile_sha256']
        == frozen_m4['abstract_profile_sha256']
    )
    assert (
        epoch_bound['fixed_tree_set_sha256']
        == frozen_m4['fixed_tree_set_sha256']
    )
    assert epoch_bound['schedule_sha256'] is None

    arms = frozen_m4['policy_horizon_attempts']
    assert len(arms) == 10
    assert [
        (arm['admission_policy'], arm['epoch_count'], arm['batch_count'])
        for arm in arms[:2]
    ] == [
        ('due-first-stagewise-capacity-bmatching-v1', 19, 975),
        ('reverse-urgency-greedy-admission-v1', 19, 962),
    ]
    assert [arm['requested_horizon'] for arm in arms] == [
        horizon
        for horizon in range(19, 24)
        for _ in range(2)
    ]
    assert all(arm['status'] == 'feasible' for arm in arms)
    assert all(
        arm['primitive_audit']['packing_fallback_call_count'] == 0
        for arm in arms
    )
    assert all(
        arm['primitive_audit']['admission_objective_algorithmically_exact']
        is False
        for arm in arms
    )
    assert all(
        arm['primitive_audit']['bmatching_stages_algorithmically_exact']
        is (arm['admission_policy'] == 'due-first-stagewise-capacity-bmatching-v1')
        for arm in arms
    )
    precedence = selected['precedence_report']
    assert precedence['independently_replayed'] is True
    assert precedence['schedule_sha256'] == M4_SELECTED_SCHEDULE_SHA256
    assert (
        precedence['certificate_sha256']
        == M4_PRECEDENCE_CERTIFICATE_SHA256
    )
    assert precedence['minimum_causal_epochs'] == 19


def test_m4_bounds_and_comparison_semantics_are_conservative(
    replayed_evidence: dict[str, object],
) -> None:
    frozen_m4 = replayed_evidence['frozen_m4']
    bounds = frozen_m4['a11']['batch_lower_bounds']
    assert bounds['global_volume'] == 420
    assert bounds['sum_directed_link'] == 590
    assert bounds['strongest'] == 590
    assert bounds['fixed_tree_set_sha256'] == frozen_m4['fixed_tree_set_sha256']
    assert bounds['workload_sha256'] == frozen_m4['workload_sha256']
    assert bounds['abstract_profile_id'] == frozen_m4['abstract_profile_id']
    assert (
        bounds['abstract_profile_sha256']
        == frozen_m4['abstract_profile_sha256']
    )
    assert bounds['max_batch_words'] == frozen_m4['max_batch_words']
    assert bounds['tree_edge_operation_count'] == 6288
    assert bounds['directed_link_count'] == 376
    assert len(bounds['directed_links']) == 376
    assert bounds['claim_boundary']['batch_count_optimality_claimed'] is False

    references = frozen_m4['references']
    assert references['a1'] == {'batch_count': 2084, 'epoch_count': 19}
    assert references['legacy'] == {'batch_count': 2017, 'epoch_count': 20}
    witness = references['epoch_optimal_fixed_tree_reference']
    assert witness['exact_epoch_count'] == 19
    assert witness['epoch_optimal_witness_batch_count'] == 1406
    assert witness['batch_count_optimality_claimed'] is False

    comparisons = frozen_m4['batch_comparisons']
    assert comparisons['a11_fewer_batches_than_a1'] == 1122
    assert comparisons['a11_fewer_batches_than_legacy'] == 1055
    assert (
        comparisons['a11_fewer_batches_than_epoch_optimal_witness'] == 444
    )
    assert comparisons['a11_minus_strongest_batch_lower_bound'] == 372
    assert comparisons['batch_optimality_gap_closed'] is False
    assert comparisons['epoch_optimal_witness_is_batch_optimum'] is False


def test_both_sealed_a1_adversaries_are_closed(
    replayed_evidence: dict[str, object],
) -> None:
    adversaries = replayed_evidence['known_adversaries']
    assert adversaries['case_count'] == 2
    assert adversaries['both_a1_epoch_gaps_closed'] is True
    cases = {case['case_id']: case for case in adversaries['cases']}
    assert set(cases) == {'edge-gap', 'packing-gap'}

    edge = cases['edge-gap']
    assert edge['a1_reference']['epoch_count'] == 4
    assert edge['exact_fixed_tree_epoch_count'] == 3
    assert edge['a11']['epoch_count'] == 3
    assert edge['a11']['batch_count'] == 10
    assert edge['closed_a1_epoch_gap'] == 1
    assert edge['a11_epoch_gap'] == 0

    packing = cases['packing-gap']
    assert packing['a1_reference']['epoch_count'] == 3
    assert packing['exact_fixed_tree_epoch_count'] == 2
    assert packing['a11']['epoch_count'] == 2
    assert packing['a11']['batch_count'] == 2
    assert packing['closed_a1_epoch_gap'] == 1
    assert packing['a11_epoch_gap'] == 0
    for case in cases.values():
        bound = case['a11']['batch_lower_bounds']
        inputs = case['input']
        assert bound['workload_sha256'] == inputs['workload_sha256']
        assert bound['abstract_profile_id'] == inputs['abstract_profile_id']
        assert (
            bound['abstract_profile_sha256']
            == inputs['abstract_profile_sha256']
        )
        assert bound['fixed_tree_set_sha256'] == inputs['fixed_tree_set_sha256']
        assert bound['max_batch_words'] == inputs['max_batch_words']


def test_cross_horizon_secondary_window_regression_is_sealed(
    replayed_evidence: dict[str, object],
) -> None:
    regression = replayed_evidence['cross_horizon_regression']
    assert regression['origin'] == {
        'case_index': 88,
        'fixture_is_explicit_and_hash_bound': True,
        'seed': 903781,
    }
    assert regression['first_feasible_horizon_observation'] == {
        'requested_horizon': 5,
        'occupied_epochs': 5,
        'batch_count': 30,
        'used_step_count': 8,
    }
    selected = regression['selected_secondary_horizon_observation']
    assert selected['requested_horizon'] == 6
    assert selected['occupied_epochs'] == 5
    assert selected['batch_count'] == 29
    assert selected['used_step_count'] == 8
    assert selected['schedule_sha256'] == (
        A11.EXPECTED_CROSS_HORIZON_SCHEDULE_SHA256
    )
    assert regression['secondary_window_saved_batches'] == 1
    assert regression['a11']['attempt_count'] == 10
    assert regression['a11']['secondary_horizon_window_status'] == 'completed'
    assert regression['general_or_unbounded_optimality_claimed'] is False


def test_claim_boundary_timing_and_bound_input_are_explicit(
    replayed_evidence: dict[str, object],
) -> None:
    claims = replayed_evidence['claim_boundary']
    assert replayed_evidence['version'] == 2
    assert replayed_evidence['supersedes']['version'] == 1
    assert (
        replayed_evidence['supersedes'][
            'prior_seal_is_valid_for_current_claims'
        ]
        is False
    )
    assert claims['abstract_profile_only'] is True
    assert claims['fixed_workload_placement_and_trees'] is True
    assert claims['m4_fixed_tree_epoch_optimality_established'] is True
    assert claims['m4_batch_count_optimality_claimed'] is False
    assert claims['epoch_optimal_witness_batch_count_is_batch_optimum'] is False
    assert claims['general_horizon_optimality_claimed'] is False
    assert claims['all_configured_horizon_optimality_claimed'] is False
    assert (
        claims[
            'selection_optimality_beyond_explicitly_evaluated_portfolio_claimed'
        ]
        is False
    )
    assert claims['general_batch_count_optimality_claimed'] is False
    assert claims['chemistry_accuracy_or_scientific_result_claimed'] is False
    assert claims['csl_image_legality_claimed'] is False
    assert claims['fabric_simulator_execution_claimed'] is False
    assert claims['physical_wse_execution_or_performance_claimed'] is False
    assert claims['host_timing_is_performance_datum'] is False
    assert replayed_evidence['bound_inputs']['experiment012_v3']['sha256'] == (
        A11.FROZEN_A1_EVIDENCE_SHA256
    )
    assert replayed_evidence['timing_policy'] == {
        'elapsed_seconds_in_canonical_evidence': False,
        'runner_stdout_timing_is_diagnostic_only': True,
    }
    assert 'runtime_environment' not in replayed_evidence
    configuration = replayed_evidence['algorithm_configuration']
    assert configuration['selection_scope'] == A11.EVIDENCE_SELECTION_SCOPE
    assert (
        configuration[
            'selection_optimality_beyond_explicitly_evaluated_bounded_portfolio_claimed'
        ]
        is False
    )
    assert configuration['secondary_slack_horizons'] == 4
    assert 'over-evaluated-bounded-portfolio-v2' in (
        configuration['selection_objective']
    )
    assert b'diagnostic_host_elapsed_seconds' not in A11.EVIDENCE.read_bytes()
    assert b'python_version' not in A11.EVIDENCE.read_bytes()
    assert b'numpy_version' not in A11.EVIDENCE.read_bytes()
    assert b'platform' not in A11.EVIDENCE.read_bytes()


def test_source_records_bind_current_runner_and_scheduler(
    replayed_evidence: dict[str, object],
) -> None:
    sources = {
        record['path']: record
        for record in replayed_evidence['source_files']
    }
    for relative_path in (
        'experiments/013_frontier_scheduler_a11/run_experiment.py',
        'src/waferqeq/chemistry.py',
        'src/waferqeq/lammps_export.py',
        'src/waferqeq_compiler/__init__.py',
        'src/waferqeq_compiler/batch_bounds.py',
        'src/waferqeq_compiler/bmatching.py',
        'src/waferqeq_compiler/exact_fixed_tree.py',
        'src/waferqeq_compiler/frontier_v2.py',
        'src/waferqeq_compiler/packing.py',
        'src/waferqeq_compiler/scalable_v2.py',
        'src/waferqeq_compiler/verify.py',
    ):
        path = REPO / relative_path
        assert sources[relative_path]['bytes'] == path.stat().st_size
        assert sources[relative_path]['sha256'] == hashlib.sha256(
            path.read_bytes()
        ).hexdigest()


def test_runner_fails_closed_on_frozen_manifest_hash_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_file_sha256 = A11.file_sha256
    manifest = (A11.CORPUS / 'manifest.json').resolve()

    def changed_digest(path: Path) -> str:
        if Path(path).resolve() == manifest:
            return '0' * 64
        return real_file_sha256(Path(path))

    monkeypatch.setattr(A11, 'file_sha256', changed_digest)
    with pytest.raises(A11.ExperimentDrift, match='corpus manifest SHA-256'):
        A11.build_evidence()


def test_result_record_rejects_mutated_epoch_and_batch_bound_bindings() -> None:
    workload, trees, profile = A11._single_edge_fixture(
        'experiment013-binding-mutation',
        width=2,
        height=1,
        endpoints=((0, 1),),
        payload_words=(1,),
        maximum_batch_words=1,
    )
    result = A11.compile_fixed_trees_a11(workload, trees, profile)

    with pytest.raises(ValueError, match='epoch bounds refer to different fixed trees'):
        replace(
            result,
            lower_bounds=replace(
                result.lower_bounds,
                fixed_tree_set_sha256='0' * 64,
            ),
        )


def test_result_record_rejects_precedence_transplants_and_mutation() -> None:
    workload, trees, profile = A11._single_edge_fixture(
        'experiment013-precedence-binding-a',
        width=2,
        height=1,
        endpoints=((0, 1),),
        payload_words=(1,),
        maximum_batch_words=1,
    )
    other_workload, other_trees, other_profile = A11._single_edge_fixture(
        'experiment013-precedence-binding-b',
        width=2,
        height=1,
        endpoints=((0, 1),),
        payload_words=(1,),
        maximum_batch_words=1,
    )
    result = A11.compile_fixed_trees_a11(workload, trees, profile)
    other = A11.compile_fixed_trees_a11(
        other_workload,
        other_trees,
        other_profile,
    )

    certificate_transplant = copy.copy(result)
    object.__setattr__(
        certificate_transplant,
        'precedence_certificate',
        other.precedence_certificate,
    )
    with pytest.raises(
        A11.ExperimentDrift,
        match='precedence certificate replay failed',
    ):
        A11._result_record(certificate_transplant, profile)

    report_transplant = copy.copy(result)
    object.__setattr__(
        report_transplant,
        'precedence_report',
        other.precedence_report,
    )
    with pytest.raises(
        A11.ExperimentDrift,
        match='independent precedence report replay',
    ):
        A11._result_record(report_transplant, profile)

    mutated_certificate = replace(
        result.precedence_certificate,
        dependency_edge_count=(
            result.precedence_certificate.dependency_edge_count + 1
        ),
    )
    certificate_mutation = copy.copy(result)
    object.__setattr__(
        certificate_mutation,
        'precedence_certificate',
        mutated_certificate,
    )
    with pytest.raises(
        A11.ExperimentDrift,
        match='precedence certificate replay failed',
    ):
        A11._result_record(certificate_mutation, profile)

    with pytest.raises(ValueError, match='batch bounds refer to different fixed trees'):
        replace(
            result,
            batch_lower_bounds=replace(
                result.batch_lower_bounds,
                fixed_tree_set_sha256='0' * 64,
            ),
        )

    with pytest.raises(ValueError, match='batch bounds use a different profile ID'):
        replace(
            result,
            batch_lower_bounds=replace(
                result.batch_lower_bounds,
                abstract_profile_id='transplanted-profile-id',
            ),
        )

    bad_capacity_result = replace(
        result,
        batch_lower_bounds=replace(
            result.batch_lower_bounds,
            max_batch_words=(result.batch_lower_bounds.max_batch_words + 1),
        ),
    )
    with pytest.raises(A11.ExperimentDrift, match='batch lower-bound capacity'):
        A11._result_record(bad_capacity_result, profile)


def test_evidence_comparison_rejects_one_byte_mutation() -> None:
    expected = A11.EVIDENCE.read_bytes()
    mutated = expected[:-2] + b'0\n'
    with pytest.raises(A11.ExperimentDrift, match='evidence bytes drifted'):
        A11.verify_evidence_bytes(mutated, expected)


def test_runner_uses_no_exact_solver_or_milp_import() -> None:
    source = RUNNER.read_text(encoding='ascii')
    assert 'import scipy' not in source
    assert 'import exact_fixed_tree' not in source
    assert 'from waferqeq_compiler.exact_fixed_tree' not in source


@pytest.mark.skipif(CHO105_ARTIFACT_ABSENT, reason=CHO105_ARTIFACT_REASON)
def test_default_cli_replays_without_writing() -> None:
    before = A11.EVIDENCE.read_bytes()
    completed = subprocess.run(
        [sys.executable, str(RUNNER)],
        cwd=REPO,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result['status'] == 'verified'
    assert result['evidence_sha256'] == FROZEN_EVIDENCE_SHA256
    assert result['m4_epochs'] == 19
    assert result['m4_batches'] == 962
    assert result['host_timing_is_performance_datum'] is False
    assert A11.EVIDENCE.read_bytes() == before
