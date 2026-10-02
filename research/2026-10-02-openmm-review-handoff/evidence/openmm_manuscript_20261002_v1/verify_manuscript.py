"""Bind principal manuscript claims to evidence; no TeX compiler or science run."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

R = Path(__file__).resolve().parent
W = R.parent


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    paths = {
        'principal_summary': 'openmm_followup_synthesis_20261002_v1/EVIDENCE_SUMMARY.json',
        'exact_gradient_audit': 'openmm_followup_publication_20261002_v1/EXACT_GRADIENT_WORD_AUDIT.json',
        'guarded_gauge': 'openmm_guarded_gauge_diagnostic_20261002_v1/RESULTS.json',
        'guarded_gauge_audit': 'openmm_guarded_gauge_diagnostic_20261002_v1/AUDIT.json',
        'disordered_warm': 'openmm_disordered_pair_20261002_v1/RESULTS.json',
        'disordered_warm_audit': 'openmm_disordered_pair_20261002_v1/AUDIT.json',
        'disordered_zero': 'openmm_disordered_zero_20261002_v2/RESULTS.json',
        'disordered_zero_audit': 'openmm_disordered_zero_20261002_v2/AUDIT.json',
        'small_artifact': 'openmm_disordered_zero_artifact_20261002_v1/QUALIFICATION.json',
        'previous_publication': 'openmm_followup_publication_20261002_v1/PUBLICATION_RECEIPT.json',
    }
    values = {key: json.loads((W / p).read_text(encoding='utf-8')) for key, p in paths.items()}
    summary = values['principal_summary']
    for source in summary['sources']:
        assert sha(W / source['path']) == source['sha256']
    assert summary['native_pme_distinct_response_endpoints'] == 504
    assert summary['native_pme_counts'] == {'passes_native_pme': 460, 'violates_native_pme': 44}
    assert summary['boundary_endpoints_not_in_native_pme_count'] == 30 and summary['boundary_predictions_matched'] == 12
    assert summary['replay_numerical_correspondence_pass_count'] == 3 and summary['replay_case_count'] == 4
    assert summary['water_response_endpoints'] == 0 and summary['selected_upstream_static_calls_passed'] == 68
    guard = values['guarded_gauge']
    assert guard['native_evaluations'] == 38 and guard['true_residual_passes'] == 8
    assert values['guarded_gauge_audit']['exact_passes'] == 8
    for case in guard['cases']:
        expected = 4 if case['arm'] == 'guarded-exit' and 'gauge' in case['fixture'] else 1
        assert case['updates'] == expected and case['passes_native_residual'] and case['cold_charge_gate_passed']
    assert values['disordered_warm']['endpoints'] == 15 and values['disordered_warm']['pcg_inconsistent_pairs'] == 0
    assert values['disordered_warm_audit']['controls_failed'] == 5 and values['disordered_warm_audit']['controls_passed'] == 1
    assert values['disordered_zero']['endpoints'] == 9 and values['disordered_zero']['small_pcg_exact_violations'] == 3
    assert values['disordered_zero_audit']['prior_lost_charge_calls_excluded_from_endpoints'] == 1
    assert values['small_artifact']['same_host_qualification_passed'] and values['small_artifact']['all_nine_full_vector_hashes_match']
    assert values['small_artifact']['unit_tests'] == 7 and values['small_artifact']['charge_calls'] == 9
    tex = (R / 'manuscript.tex').read_text(encoding='utf-8')
    labels = re.findall(r'\\label\{([^}]+)\}', tex)
    assert len(labels) == len(set(labels))
    assert set(re.findall(r'\\(?:eqref|ref)\{([^}]+)\}', tex)) <= set(labels)
    bib = set(re.findall(r'\\bibitem\{([^}]+)\}', tex))
    cites = {key for group in re.findall(r'\\cite\{([^}]+)\}', tex) for key in group.split(',')}
    assert cites <= bib and len(bib) == 10
    environments = []
    for match in re.finditer(r'\\(begin|end)\{([^}]+)\}', tex):
        action, name = match.groups()
        if action == 'begin':
            environments.append(name)
        else:
            assert environments and environments.pop() == name
    assert not environments
    assert tex.count('\\begin{document}') == tex.count('\\end{document}') == 1
    assert '\\input{' not in tex and '\\include{' not in tex and '\\includegraphics' not in tex
    required = ['44 tolerance violations', 'five of the six', 'post-negative', 'Human author review',
                'not a new preconditioner', 'not a held-out rescue', 'not counted as additional independent']
    for text in required:
        assert text.lower() in tex.lower(), text
    compilation = json.loads((R / 'COMPILE_STATUS.json').read_text())
    assert compilation['pdf_success_claimed'] is False
    out = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(),
           'status': 'PRINCIPAL_COUNTS_SOURCE_HASHES_AND_LIMITED_LATEX_STRUCTURE_CHECKED',
           'source_files': [{'id': key, 'path': path, 'sha256': sha(W / path)} for key, path in paths.items()],
           'summary_backlinks_verified': len(summary['sources']), 'bibliography_entries': len(bib),
           'latex_labels': labels, 'manuscript_sha256': sha(R / 'manuscript.tex'),
           'negative_disordered_prediction_retained': True, 'failed_replay_gate_retained': True,
           'prior_harness_loss_retained': True, 'new_science_calls': 0,
           'pdf_compiled': False, 'rendered_layout_verified': False,
           'scope': 'Principal count and provenance checks plus label/citation/environment structure. Not a TeX compile, full citation verification, proof checker, external peer review or all-sentence audit.'}
    with (R / 'EVIDENCE_MAP.json').open('x', encoding='utf-8') as f:
        json.dump(out, f, indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != 'source_files'}))


if __name__ == '__main__':
    main()
