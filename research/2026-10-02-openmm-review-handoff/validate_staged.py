"""Check the staged packet, unchanged source lineage, links and numerical counts."""
import ast
import datetime as dt
import hashlib
import json
from pathlib import Path
import re

R = Path(__file__).resolve().parent
W = R.parent
D = W/'github_publication_20260929_v1/repository/research/2026-10-02-openmm-review-handoff'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    manifest = json.loads((R/'MANIFEST.json').read_text())
    for row in manifest['files']:
        assert sha(W/row['source']) == row['sha256']
        assert sha(D/'evidence'/row['path']) == row['sha256']
        if row['path'].endswith('.py'):
            ast.parse((D/'evidence'/row['path']).read_text(encoding='utf-8'))
    stage = json.loads((D/'STAGE_RECEIPT.json').read_text())
    for row in stage['controls']:
        assert sha(D/row['path']) == row['sha256']
    assert sha(D/'README.md') == stage['report_readme_sha256']
    assert sha(D.parent/'2026-10-02-openmm-disorder-and-repair/PUBLICATION_RECEIPT.json') == stage['previous_receipt_sha256']
    links = 0
    for p in [D/'README.md',D/'evidence/openmm_review_handoff_20261002_v1/README.md',D/'evidence/PACKAGE_README.md']:
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
            if not target.startswith(('http:','https:','#')):
                assert (p.parent/target.split('#')[0]).exists(),(p,target)
                links += 1
    audit = json.loads((D/'evidence/openmm_exact_stopping_model_20261002_v1/AUDIT.json').read_text())
    assert audit['independently_checked_trace_rows'] == 102 and audit['scaled_trajectories'] == 24
    assert audit['new_OpenMM_endpoints'] == 0 and len(audit['constructed_counterexamples']) == 3
    assert [x['unsafe_residual_squared_ratio'] for x in audit['constructed_counterexamples']] == ['9','5/2','9']
    archive = json.loads((R/'ARCHIVE_RECEIPT.json').read_text())
    assert archive['payload_files'] == 31 and archive['archive_bytes'] == 129888
    assert archive['all_payload_bytes_restored_and_verified'] and archive['restored_exact_model_unit_tests'] == 9
    assert sha(R/archive['archive']) == archive['archive_sha256']
    for name in ['package.py','stage.py','validate_staged.py','publish.py']:
        ast.parse((R/name).read_text())
    result = {'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'STAGED_PACKET_AND_COUNTS_VERIFIED',
              'payloads':31,'local_links_checked':links,'source_bytes_unchanged':True,
              'new_OpenMM_endpoints':0,'scope':'Hashes, saved counts, local navigation and Python syntax; not rendered PDF/GitHub review or external replication.'}
    with (R/'STAGED_VALIDATION.json').open('x',encoding='utf-8') as f:
        json.dump(result,f,indent=2)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
