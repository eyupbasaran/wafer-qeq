from __future__ import annotations

import hashlib
import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = REPO_ROOT / 'docs/paper/a12-e1-preregistration-v1.json'
PROTOCOL_DOC_PATH = (
    REPO_ROOT / 'docs/paper/A12_E1_PREREGISTRATION_2026-07-26.md'
)
EXPERIMENT013_PATH = (
    REPO_ROOT
    / 'experiments/013_frontier_scheduler_a11/evidence/a11-evidence.json'
)
PROTOCOL_SHA256 = (
    '67bb022487be0bf673d74abe7e75a42213d59889e0206d1f4587c9c96da2ccbf'
)
EXPERIMENT013_SHA256 = (
    '12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f'
)
SEALED_SCALABLE_V2_SHA256 = (
    'b8e99a953566a8d6b8a36f8d090f1d56a5b5842999b33de6b1bb391cf793bae8'
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding='utf-8'))


def test_preregistration_is_content_addressed_and_documented() -> None:
    assert _sha256(PROTOCOL_PATH) == PROTOCOL_SHA256
    markdown = PROTOCOL_DOC_PATH.read_text(encoding='utf-8')
    assert PROTOCOL_SHA256 in markdown

    protocol = _load(PROTOCOL_PATH)
    assert protocol['schema'] == 'waferqeq.a12-e1-preregistration'
    assert protocol['version'] == 1
    assert (
        protocol['status']
        == 'preregistered-before-a12-scale-and-new-heldout-results'
    )


def test_preregistration_binds_sealed_a11_without_requiring_old_source_tree() -> None:
    protocol = _load(PROTOCOL_PATH)
    evidence = _load(EXPERIMENT013_PATH)
    baseline = protocol['baseline']

    assert isinstance(baseline, dict)
    assert _sha256(EXPERIMENT013_PATH) == EXPERIMENT013_SHA256
    assert baseline['experiment013_evidence_sha256'] == EXPERIMENT013_SHA256

    source_files = evidence['source_files']
    assert isinstance(source_files, list)
    sealed_source = next(
        record
        for record in source_files
        if record['path'] == 'src/waferqeq_compiler/scalable_v2.py'
    )
    assert sealed_source['sha256'] == SEALED_SCALABLE_V2_SHA256
    assert baseline['scalable_v2_source_sha256'] == SEALED_SCALABLE_V2_SHA256

    frozen_m4 = evidence['frozen_m4']
    protocol_m4 = baseline['m4']
    assert isinstance(frozen_m4, dict)
    assert isinstance(protocol_m4, dict)
    assert protocol_m4['workload_sha256'] == frozen_m4['workload_sha256']
    assert (
        protocol_m4['fixed_tree_set_sha256']
        == frozen_m4['fixed_tree_set_sha256']
    )
    assert (
        protocol_m4['abstract_profile_sha256']
        == frozen_m4['abstract_profile_sha256']
    )
    assert (
        protocol_m4['a11_schedule_sha256']
        == frozen_m4['a11']['schedule_sha256']
    )
    assert protocol_m4['a11_epoch_count'] == frozen_m4['a11']['epoch_count']
    assert protocol_m4['a11_batch_count'] == frozen_m4['a11']['batch_count']


def test_a12_matrix_and_gates_cannot_silently_shrink() -> None:
    protocol = _load(PROTOCOL_PATH)
    experiment = protocol['experiment014_a12_scaling']
    assert isinstance(experiment, dict)
    families = experiment['families']
    assert isinstance(families, list)
    assert {
        family['id']: family['sizes']
        for family in families
    } == {
        'same-directed-link-heterogeneous': [120, 240, 480, 960],
        'directed-row-column-grid': [6, 8, 12, 16],
        'strict-causal-chain': [128, 256, 512, 1024],
        'frozen-m4-quality-anchor': [6288],
    }

    required_counters = experiment['required_work_counters']
    assert isinstance(required_counters, list)
    assert len(required_counters) == 17
    assert len(required_counters) == len(set(required_counters))
    for required in (
        'packing_dp_transitions',
        'matching_edge_relaxations',
        'frontier_record_visits',
        'verifier_batch_value_checks',
    ):
        assert required in required_counters

    growth = experiment['growth_metric']
    quality = experiment['correctness_and_quality_gates']
    assert growth['work_gate'].endswith(
        '<= 2.5 for every adjacent pair after the first pair'
    )
    assert growth['structural_peak_gate'].endswith(
        '<= 2.5 for every adjacent pair after the first pair'
    )
    assert quality['independent_verifier_success_rate'] == 1.0
    assert quality['m4_epoch_count_max'] == 19
    assert quality['m4_batch_count_max'] == 1010
    assert quality['unexpected_fallback_count'] == 0
    assert quality['unexpected_truncation_count'] == 0


def test_truth_objective_blinding_and_claim_boundary_are_frozen() -> None:
    protocol = _load(PROTOCOL_PATH)
    truth = protocol['experiment015_lexicographic_truth']
    assert isinstance(truth, dict)
    assert truth['objective'] == [
        'minimize occupied contiguous epoch count E',
        'fix E=E_star and minimize active directed-link slot batches B',
        (
            'fix E and B and canonicalize the witness without a huge '
            'weighted integer objective'
        ),
    ]

    cohort = truth['future_blind_cohort']
    assert cohort['case_count'] == 240
    assert cohort['generator_group_count'] == 24
    assert cohort['validation_groups'] == 8
    assert cohort['final_blind_groups'] == 16
    assert cohort['generator_and_split_code_freeze_deadline'] == (
        '2026-08-09T23:59:59Z'
    )
    assert 'NIST Randomness Beacon' in cohort['seed_source']

    quality = truth[
        'scalable_scheduler_quality_gates_on_exact_feasible_blind_cases'
    ]
    assert quality['epoch_optimal_fraction_min'] == 0.95
    assert quality['maximum_epoch_excess'] == 1
    assert quality['batch_gap_median_max'] == 0.10
    assert quality['batch_gap_p95_max'] == 0.20

    m4 = truth['bounded_m4_E19_run']
    assert m4['wall_clock_limit_hours'] == 12
    assert m4['memory_limit_gib'] == 80
    assert '866' in m4['near_optimal_language_gate']

    claims = protocol['reporting_and_claim_rules']
    assert claims['host_time_is_wse_performance'] is False
    assert claims['abstract_epoch_or_batch_is_device_cycle'] is False
    assert claims['fabric_simulator_is_physical_wse3'] is False
    assert claims['a12_scalable_claim_requires_every_experiment014_gate'] is True
