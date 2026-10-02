"""Validate copied bytes, current-summary links and claim counts before any push."""
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
W = ROOT.parent
REPO = W / 'github_publication_20260929_v1/repository'
DEST = REPO / 'research/2026-10-02-openmm-gauge-boundary'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    manifest = json.loads((DEST / 'READABLE_MANIFEST.json').read_text(encoding='utf-8'))
    for row in manifest['files']:
        assert sha(REPO / row['repository_path']) == row['sha256']
    for row in manifest['post_archive_control_files']:
        assert sha(DEST / row['source']) == row['sha256']
    assert sha(DEST / 'README.md') == sha(ROOT / 'REPORT_README.md')
    evidence = json.loads((DEST / 'evidence/openmm_followup_synthesis_20261002_v1/EVIDENCE_SUMMARY.json').read_text(encoding='utf-8'))
    restoration = json.loads((DEST / 'RESTORATION_AUDIT.json').read_text(encoding='utf-8'))
    assert evidence['native_pme_distinct_response_endpoints'] == restoration['exact_gradient_vectors'] == 504
    assert evidence['native_pme_counts'] == restoration['exact_classification_counts'] == {'passes_native_pme': 460, 'violates_native_pme': 44}
    assert evidence['boundary_predictions_matched'] == 12 and evidence['boundary_endpoints_not_in_native_pme_count'] == 30
    assert evidence['water_response_endpoints'] == 0 and evidence['replay_numerical_correspondence_pass_count'] == 3
    links = []
    for name in ['README.md', 'CLAIM_DECISION.md']:
        for match in re.finditer(r'\]\(([^)]+)\)', (DEST / name).read_text(encoding='utf-8')):
            target = match.group(1)
            if not target.startswith(('http:', 'https:', '#')):
                assert (DEST / target.split('#')[0]).exists(), (name, target)
                links.append({'file': name, 'target': target})
    result = {'utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'status': 'STAGED_BYTES_COUNTS_AND_SUMMARY_LINKS_PASSED',
              'readable_study_files': len(manifest['files']), 'controls': len(manifest['post_archive_control_files']),
              'summary_links_checked': len(links), 'scope': 'Exact copied file hashes and current report links/counts; not all historical links or rendered GitHub layout.'}
    with (ROOT / 'STAGED_VALIDATION.json').open('x', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
