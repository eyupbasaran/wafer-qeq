"""Check the new readable layer against immutable local custody and claim counts."""
import ast
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

R = Path(__file__).resolve().parent
W = R.parent
REPO = W / 'github_publication_20260929_v1/repository'
D = REPO / 'research/2026-10-02-openmm-disorder-and-repair'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    readable = json.loads((D / 'READABLE_MANIFEST.json').read_text())
    complete = json.loads((R / 'MANIFEST.json').read_text())
    for row in complete['files']:
        assert sha(W / row['path']) == row['sha256']
    for row in readable['files']:
        assert sha(REPO / row['repository_path']) == row['sha256']
    for row in readable['post_archive_control_files']:
        assert sha(D / row['source']) == row['sha256']
    assert sha(D / 'README.md') == sha(R / 'REPORT_README.md')
    def data(study, name):
        return json.loads((D / 'evidence' / study / name).read_text())
    warm = data('openmm_disordered_pair_20261002_v1', 'AUDIT.json')
    zero = data('openmm_disordered_zero_20261002_v2', 'AUDIT.json')
    guarded = data('openmm_guarded_gauge_diagnostic_20261002_v1', 'AUDIT.json')
    artifact = data('openmm_disordered_zero_artifact_20261002_v1', 'QUALIFICATION.json')
    assert warm['pcg_pairs_with_contradiction'] == 0 and warm['controls_failed'] == 5
    assert zero['completed_endpoints'] == 9 and zero['exact_violations'] == 3
    assert zero['prior_lost_charge_calls_excluded_from_endpoints'] == 1
    assert guarded['exact_passes'] == 8 and guarded['native_readbacks_checked'] == 38
    assert artifact['all_nine_full_vector_hashes_match'] and artifact['unit_tests'] == 7
    restore = json.loads((R / 'RESTORATION_AUDIT.json').read_text())
    assert restore['logical_files_verified'] == complete['logical_files'] == 310
    assert restore['all_study_file_hashes_match'] and restore['restored_public_api_calls'] == 3
    assert restore['restored_reproducer_output_sha256'] == sha(R / 'restored-reproducer-result.json')
    links = []
    for name in ['README.md', 'CLAIM_DECISION.md']:
        for target in re.findall(r'\]\(([^)]+)\)', (D / name).read_text()):
            if not target.startswith(('http:', 'https:', '#')):
                assert (D / target.split('#')[0]).exists(), (name, target)
                links.append((name, target))
    for row in readable['files']:
        if row['repository_path'].endswith('.py'):
            ast.parse((REPO / row['repository_path']).read_text(encoding='utf-8'))
    for name in ['stage.py', 'publish.py', 'validate_staged.py', 'package.py', 'restore_and_verify.py']:
        ast.parse((R / name).read_text())
    result = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'status': 'STAGED_BYTES_COUNTS_AND_SUMMARY_LINKS_PASSED',
              'complete_files_checked_unchanged': len(complete['files']), 'readable_files_verified': len(readable['files']),
              'control_files_verified': len(readable['post_archive_control_files']), 'summary_links_checked': len(links),
              'failed_warm_prediction_and_harness_loss_retained': True,
              'scope': 'All frozen source hashes, readable/control bytes, principal new counts, current report links and Python syntax. Not a rendered GitHub/LaTeX check or external scientific review.'}
    with (R / 'STAGED_VALIDATION.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
