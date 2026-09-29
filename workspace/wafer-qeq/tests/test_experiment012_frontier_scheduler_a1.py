from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / 'experiments/012_frontier_scheduler_a1'
DATASET = REPO / 'data/generated/lammps-reaxff-cho105-exact-v1'
CHO105_ARTIFACT_REASON = (
    'external content-addressed CHO105 artifact is not installed'
)
# Skip only genuine absence. A file or broken symlink at the artifact path is
# malformed installed state and must reach the fail-closed validation path.
CHO105_ARTIFACT_ABSENT = not DATASET.exists() and not DATASET.is_symlink()
pytestmark = pytest.mark.artifact_required
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import run_experiment as A1  # noqa: E402


FROZEN_EVIDENCE_SHA256 = (
    '20e4ca052222dfe66e6f91e5d520d4d110ad67d6a3d700e7a7945cf0b408fde7'
)


@pytest.fixture(scope='module')
def replayed_evidence() -> dict[str, object]:
    if CHO105_ARTIFACT_ABSENT:
        pytest.skip(CHO105_ARTIFACT_REASON)
    return A1.build_evidence()


def test_canonical_evidence_is_frozen_and_byte_replayable(
    replayed_evidence: dict[str, object],
) -> None:
    payload = A1.EVIDENCE.read_bytes()
    assert hashlib.sha256(payload).hexdigest() == FROZEN_EVIDENCE_SHA256
    assert payload == A1.encode_evidence_bytes(replayed_evidence)
    assert payload == A1.canonical_bytes(json.loads(payload)) + b'\n'


def test_evidence_preserves_all_exact_and_m4_results(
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
    assert all(case['a1']['epoch_gap'] == 0 for case in corpus['cases'])

    frozen_m4 = replayed_evidence['frozen_m4']
    assert frozen_m4['value_edge_operation_count'] == 6288
    assert frozen_m4['legacy_incumbent'] == {
        'batch_count': 2017,
        'epoch_count': 20,
    }
    reference = frozen_m4['epoch_optimal_fixed_tree_reference']
    assert reference['exact_epoch_count'] == 19
    assert reference['epoch_optimal_witness_batch_count'] == 1406
    assert reference['batch_count_optimality_claimed'] is False
    assert frozen_m4['a1']['epoch_count'] == 19
    assert frozen_m4['a1']['batch_count'] == 2084
    assert frozen_m4['a1']['matched_lower_bound'] is True
    assert (
        frozen_m4['batch_count_limitation'][
            'a1_minus_epoch_optimal_witness_batches'
        ]
        == 678
    )
    assert frozen_m4['batch_count_limitation']['a1_minus_legacy_batches'] == 67


def test_evidence_claims_and_timing_boundary_are_explicit(
    replayed_evidence: dict[str, object],
) -> None:
    claims = replayed_evidence['claim_boundary']
    assert replayed_evidence['version'] == 3
    supersedes = replayed_evidence['supersedes']
    assert supersedes['version'] == 2
    assert supersedes['evidence_sha256'] == A1.SUPERSEDED_V2_EVIDENCE_SHA256
    assert supersedes['numerical_results_or_schedule_counts_changed'] is False
    assert supersedes['claim_boundary_changed'] is False
    assert supersedes['revision_is_binding_and_portability_only'] is True
    assert claims['abstract_profile_only'] is True
    assert claims['fixed_placement_and_trees'] is True
    assert claims['heuristic_failure_proves_infeasibility'] is False
    assert claims['global_variable_tree_optimum'] is False
    assert claims['general_a1_optimum'] is False
    assert claims['m4_batch_count_optimality_claimed'] is False
    assert claims['frozen_corpus_exactness_generalizes'] is False
    assert claims['known_fixed_tree_counterexamples_recorded'] is True
    assert claims['csl_image_legality'] is False
    assert claims['fabric_simulator_execution'] is False
    assert claims['physical_wse_performance'] is False
    assert claims['host_timing_is_performance_datum'] is False
    correction = replayed_evidence['semantic_correction']
    assert correction['supersedes_version'] == 1
    assert correction['underlying_schedules_and_counts_changed'] is False
    assert replayed_evidence['timing_policy'] == {
        'elapsed_seconds_in_canonical_evidence': False,
        'runner_stdout_timing_is_diagnostic_only': True,
    }
    assert 'runtime_environment' not in replayed_evidence
    assert b'diagnostic_host_elapsed_seconds' not in A1.EVIDENCE.read_bytes()
    assert b'python_version' not in A1.EVIDENCE.read_bytes()
    assert b'numpy_version' not in A1.EVIDENCE.read_bytes()
    assert b'platform' not in A1.EVIDENCE.read_bytes()


def test_known_adversaries_bound_the_frozen_corpus_observation(
    replayed_evidence: dict[str, object],
) -> None:
    adversaries = replayed_evidence['known_adversaries']
    assert adversaries['general_a1_optimality_claim'] is False
    assert adversaries['future_schedulers_may_and_should_improve_these_cases']
    cases = {case['case_id']: case for case in adversaries['cases']}
    assert set(cases) == {'edge-gap', 'packing-gap'}

    edge_gap = cases['edge-gap']
    assert edge_gap['a1_observation']['epoch_count'] == 4
    assert edge_gap['exact_fixed_tree_optimum']['epoch_count'] == 3
    assert edge_gap['exact_fixed_tree_optimum']['witness_verifier_replayed']
    assert edge_gap['epoch_gap'] == 1
    assert edge_gap['not_a_regression_target_for_future_schedulers']
    trace_limit = edge_gap['failure_trace_limitation']
    assert trace_limit['reported_missed_operation_link'] == [2, 5]
    assert trace_limit['reported_missed_sender_pe'] == 2
    assert trace_limit['reported_missed_receiver_pe'] == 5
    assert trace_limit['reviewed_actual_contention'] == 'receiver PE 5 only'
    assert trace_limit['trace_sets_name_the_missed_operation_not_root_cause']

    packing_gap = cases['packing-gap']
    assert packing_gap['a1_observation']['epoch_count'] == 3
    assert packing_gap['exact_fixed_tree_optimum']['epoch_count'] == 2
    assert packing_gap['exact_fixed_tree_optimum']['witness_verifier_replayed']
    assert packing_gap['epoch_gap'] == 1
    assert packing_gap['not_a_regression_target_for_future_schedulers']


def test_runner_fails_closed_on_frozen_manifest_hash_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_file_sha256 = A1.file_sha256
    manifest = (A1.CORPUS / 'manifest.json').resolve()

    def changed_digest(path: Path) -> str:
        if Path(path).resolve() == manifest:
            return '0' * 64
        return real_file_sha256(Path(path))

    monkeypatch.setattr(A1, 'file_sha256', changed_digest)
    with pytest.raises(A1.ExperimentDrift, match='corpus manifest SHA-256'):
        A1.build_evidence()


def test_evidence_comparison_rejects_one_byte_mutation() -> None:
    expected = A1.EVIDENCE.read_bytes()
    mutated = expected[:-2] + b'0\n'
    with pytest.raises(A1.ExperimentDrift, match='evidence bytes drifted'):
        A1.verify_evidence_bytes(mutated, expected)


def test_runner_uses_no_exact_solver_or_milp_import() -> None:
    source = (EXPERIMENT / 'run_experiment.py').read_text(encoding='ascii')
    assert 'import scipy' not in source
    assert 'import exact_fixed_tree' not in source
    assert 'from waferqeq_compiler.exact_fixed_tree' not in source


def test_source_records_cover_transitive_local_reconstruction_modules(
    replayed_evidence: dict[str, object],
) -> None:
    paths = {record['path'] for record in replayed_evidence['source_files']}
    assert {
        'src/waferqeq/__init__.py',
        'src/waferqeq/chemistry.py',
        'src/waferqeq/direct.py',
        'src/waferqeq/lammps_export.py',
        'src/waferqeq/observables.py',
        'src/waferqeq/pcg.py',
        'src/waferqeq/problem.py',
        'src/waferqeq/solution.py',
        'src/waferqeq_compiler/__init__.py',
        'src/waferqeq_compiler/exact_fixed_tree.py',
        'src/waferqeq_compiler/oracle.py',
    } <= paths


@pytest.mark.skipif(CHO105_ARTIFACT_ABSENT, reason=CHO105_ARTIFACT_REASON)
def test_default_cli_replays_without_writing() -> None:
    before = A1.EVIDENCE.read_bytes()
    completed = subprocess.run(
        [sys.executable, str(EXPERIMENT / 'run_experiment.py')],
        cwd=REPO,
        check=False,
        capture_output=True,
        text=True,
    )
    assert completed.returncode == 0, completed.stderr
    result = json.loads(completed.stdout)
    assert result['status'] == 'verified'
    assert result['evidence_sha256'] == FROZEN_EVIDENCE_SHA256
    assert result['host_timing_is_performance_datum'] is False
    assert A1.EVIDENCE.read_bytes() == before
