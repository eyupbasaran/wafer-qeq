from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / 'experiments' / '010_cmps_exact_corpus'
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import corpus as K1  # noqa: E402


FROZEN_MANIFEST_SHA256 = (
    '74cb9795ceb3d80327b5176780dfef69e9ba25f6e07540095cb5b6ab87a846c1'
)
FROZEN_CONTENT_SHA256 = (
    '115a16b0711b1212f78c21fd287fcf864c7baa97deaf9aba88c31c095ff8af3d'
)
FROZEN_CASE_RECORD_SET_SHA256 = (
    '9306710f435025939d9061094a34f6b1d5069b655845c3a83f5813d7ff6be9f1'
)
FROZEN_SUMMARY_SHA256 = (
    '077c3f9b4583ff203913a2f645e79c5ff8f9e2a5d300dec6d0499ca135c810c1'
)

SUPERSEDED_V1 = {
    'corpus_id': 'waferqeq-cmps-k1-v1',
    'version': 1,
    'manifest_file_sha256': (
        '028839bfec0fc9968a8d679fd46e6e98c21439514c9afb5b6604f9b55078103d'
    ),
    'content_sha256': (
        '8cd4db24886ef8a40463013d2ac61a621ec80409d08ea05a36b48139e9a66a88'
    ),
    'case_record_set_sha256': (
        '0419f1c2af0fabc1bbad195b294ae49267e9541658727bd277b26b229af3781b'
    ),
    'summary_file_sha256': (
        '0763af78f586e47466f768a2e8d1c39bfaa73ab090e49ee5c799ab4d656dbc3f'
    ),
}


@pytest.fixture(scope='module')
def replay_report():
    return K1.verify_frozen_corpus()


def _frozen_records() -> list[dict[str, object]]:
    manifest = json.loads(K1.MANIFEST_PATH.read_text(encoding='ascii'))
    return [
        json.loads(
            (K1.HERE / entry['path']).read_text(encoding='ascii')
        )
        for entry in manifest['entries']
    ]


def test_frozen_manifest_and_every_case_are_content_addressed() -> None:
    report = K1.verify_frozen_corpus(rerun_solvers=False)
    assert report.case_count == 65
    assert report.completed_count == 61
    assert report.mismatch_count == 0
    assert report.manifest_file_sha256 == FROZEN_MANIFEST_SHA256
    assert report.content_sha256 == FROZEN_CONTENT_SHA256
    summary = json.loads(K1.SUMMARY_PATH.read_text(encoding='ascii'))
    assert summary['case_record_set_sha256'] == (
        FROZEN_CASE_RECORD_SET_SHA256
    )
    assert K1.file_sha256(K1.SUMMARY_PATH) == FROZEN_SUMMARY_SHA256


def test_manifest_provenance_fails_closed_on_wrong_or_changed_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest = json.loads(K1.MANIFEST_PATH.read_text(encoding='ascii'))
    required_sources = {
        'experiments/010_cmps_exact_corpus/corpus.py',
        'experiments/010_cmps_exact_corpus/run_corpus.py',
        'src/waferqeq_compiler/bounds.py',
        'src/waferqeq_compiler/codec.py',
        'src/waferqeq_compiler/exact_fixed_tree.py',
        'src/waferqeq_compiler/ir.py',
        'src/waferqeq_compiler/oracle.py',
        'src/waferqeq_compiler/precedence.py',
        'src/waferqeq_compiler/search_audit.py',
        'src/waferqeq_compiler/verify.py',
    }
    assert {
        entry['path'] for entry in manifest['implementation_sources']
    } == required_sources

    wrong_declaration = deepcopy(manifest)
    wrong_declaration['implementation_sources'][0]['sha256'] = '0' * 64
    with pytest.raises(K1.CorpusMismatch, match='source digests'):
        K1.verify_manifest_provenance(wrong_declaration)

    real_file_sha256 = K1.file_sha256

    def changed_source(path: Path) -> str:
        if path.name == 'bounds.py':
            return 'f' * 64
        return real_file_sha256(path)

    monkeypatch.setattr(K1, 'file_sha256', changed_source)
    with pytest.raises(K1.CorpusMismatch, match='source digests'):
        K1.verify_manifest_provenance(manifest)


def test_manifest_is_runtime_portable_with_noncanonical_diagnostics(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest = json.loads(K1.MANIFEST_PATH.read_text(encoding='ascii'))
    assert 'runtime_environment' not in manifest
    assert manifest['canonical_portability'] == K1.CANONICAL_PORTABILITY
    expected_content = manifest['content_sha256']
    diagnostic = {
        'python_implementation': 'portable-test-runtime',
        'python_version': '0.0.0',
    }
    monkeypatch.setattr(K1, 'runtime_diagnostic_record', lambda: diagnostic)
    report = K1.verify_frozen_corpus(rerun_solvers=False)
    assert report.content_sha256 == expected_content
    assert report.runtime_diagnostic == diagnostic

    nonportable = deepcopy(manifest)
    nonportable['runtime_environment'] = diagnostic
    with pytest.raises(K1.CorpusMismatch, match='nonportable runtime'):
        K1.verify_manifest_provenance(nonportable)


def test_v2_explicitly_binds_the_complete_v1_supersession_tuple() -> None:
    manifest = json.loads(K1.MANIFEST_PATH.read_text(encoding='ascii'))
    summary = json.loads(K1.SUMMARY_PATH.read_text(encoding='ascii'))
    assert manifest['version'] == 2
    assert manifest['corpus_id'] == 'waferqeq-cmps-k1-v2'
    assert manifest['supersession'] == SUPERSEDED_V1
    assert summary['supersession'] == SUPERSEDED_V1


def test_complete_differential_replay_is_practical_and_exact(
    replay_report,
) -> None:
    assert replay_report.reran_solvers is True
    assert replay_report.case_count == 65
    assert replay_report.completed_count == 61
    assert replay_report.optimal_count == 50
    assert replay_report.infeasible_count == 11
    assert replay_report.capped_count == 4
    assert replay_report.differential_checked_count == 50
    assert replay_report.mismatch_count == 0
    assert replay_report.elapsed_seconds < 30.0


def test_feasible_records_agree_and_replay_every_bound_and_certificate() -> None:
    records = _frozen_records()
    optimal = [
        record
        for record in records
        if record['outcome']['classification'] == 'optimal'
    ]
    assert len(optimal) == 50
    for record in optimal:
        outcome = record['outcome']
        assert outcome['differential']['exact_epoch_agreement'] is True
        assert outcome['differential']['oracle_epoch_count'] == (
            outcome['differential']['fixed_tree_milp_epoch_count']
        )
        assert outcome['lower_bounds'][
            'all_checked_bounds_leq_exact_optimum'
        ] is True
        bound_report = outcome['lower_bounds']['report']
        assert bound_report['workload_sha256'] == record['input'][
            'workload_sha256'
        ]
        assert bound_report['abstract_profile_sha256'] == record['input'][
            'abstract_profile_sha256'
        ]
        assert bound_report['schedule_sha256'] == outcome['oracle'][
            'schedule_sha256'
        ]
        assert isinstance(bound_report['fixed_tree_set_sha256'], str)
        assert len(bound_report['fixed_tree_set_sha256']) == 64
        optimum = outcome['optimal_epoch_count']
        assert all(
            value <= optimum
            for value in outcome['lower_bounds'][
                'checked_epoch_bounds'
            ].values()
        )
        for key in ('oracle_schedule', 'milp_schedule'):
            evidence = outcome['fixed_batch_precedence'][key]
            assert evidence['replay']['minimum_causal_epochs'] <= optimum
            assert evidence['replay']['scope'] == (
                'fixed-batches-epoch-barrier-v1'
            )
        replay = outcome['fixed_tree_milp']['certificate']['replay']
        assert replay['integer_rows_replayed'] is True
        assert replay['verifier_replayed'] is True
        solver = outcome['fixed_tree_milp']['certificate']['solver']
        assert solver['name'] == 'scipy.optimize.milp/HiGHS'
        assert isinstance(solver['scipy_version'], str)
        assert solver['scipy_version']
        assert isinstance(solver['highs_version'], str)
        assert solver['highs_version']


def test_infeasible_and_capped_records_make_only_supported_claims() -> None:
    records = _frozen_records()
    infeasible = [
        record
        for record in records
        if record['outcome']['classification'] == 'infeasible'
    ]
    capped = [
        record
        for record in records
        if record['outcome']['classification'] == 'capped'
    ]
    assert len(infeasible) == 11
    assert len(capped) == 4
    for record in infeasible:
        outcome = record['outcome']
        assert outcome['claims'][
            'fixed_placement_abstract_infeasibility'
        ] is True
        assert outcome['claims']['optimality'] is False
        assert 'no feasible oracle schedule' in outcome['not_run'][
            'fixed_tree_milp'
        ]
    for record in capped:
        outcome = record['outcome']
        assert outcome['exception_type'] == 'OracleSearchLimit'
        assert outcome['claims']['optimality'] is False
        assert outcome['claims']['infeasibility'] is False
        assert outcome['not_run']['lower_bound_comparison'] == (
            'no finite exact optimum'
        )


def test_corpus_spans_required_random_and_adversarial_dimensions() -> None:
    summary = json.loads(K1.SUMMARY_PATH.read_text(encoding='ascii'))
    assert summary['family_counts'] == {
        'adversarial': 25,
        'cap': 4,
        'random': 36,
    }
    required_tags = {
        'topology',
        'packing',
        'slots',
        'named-resources',
        'resource-bottleneck',
        'memory',
        'explicit-seed',
        'random',
    }
    assert required_tags <= set(summary['tag_counts'])
    records = _frozen_records()
    assert all(
        isinstance(record['input']['seed'], int) for record in records
    )


def test_complete_corpus_digest_is_python_hash_seed_independent() -> None:
    code = '''
import sys
sys.path.insert(0, 'experiments/010_cmps_exact_corpus')
import corpus
_, summary, manifest = corpus.build_corpus()
print(corpus.record_sha256(manifest), manifest['content_sha256'], summary['case_record_set_sha256'], corpus.record_sha256(summary))
'''
    observed = []
    for seed in ('1', '982451653'):
        environment = dict(os.environ)
        environment['PYTHONHASHSEED'] = seed
        environment['PYTHONPATH'] = str(REPO / 'src')
        observed.append(
            subprocess.check_output(
                [sys.executable, '-c', code],
                cwd=REPO,
                env=environment,
                text=True,
            ).strip()
        )
    expected = ' '.join(
        (
            FROZEN_MANIFEST_SHA256,
            FROZEN_CONTENT_SHA256,
            FROZEN_CASE_RECORD_SET_SHA256,
            FROZEN_SUMMARY_SHA256,
        )
    )
    assert observed == [expected] * 2
