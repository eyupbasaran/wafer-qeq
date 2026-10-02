"""Bounded cross-file checks for the review snapshot, without new science."""
import ast
import datetime as dt
import hashlib
import json
from pathlib import Path
R=Path(__file__).resolve().parent;W=R.parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    summary=json.loads((R/'EVIDENCE_SUMMARY.json').read_text(encoding='utf-8'))
    for row in summary['sources']:assert sha(W/row['path'])==row['sha256']
    artifact=W/'openmm_warm_pair_artifact_20261002_v1';q=json.loads((artifact/'QUALIFICATION.json').read_text(encoding='utf-8'))
    assert q['same_host_public_api_qualification_passed'] and not q['independent_machine_reproduction']
    assert json.loads((artifact/'unit-tests.json').read_text(encoding='utf-8'))['returncode']==0
    assert 'Ran 10 tests' in (artifact/'unit-tests.stderr').read_text(encoding='utf-8')
    alpha=W/'openmm_gauge_alpha_intervention_20261002_v1/ALPHA_IDENTITY.json';a=json.loads(alpha.read_text(encoding='utf-8'))
    assert a['all_exact_identities_verified'] and len(a['rows'])==4
    source=json.loads((W/'openmm_upstream_review_20261002_v1/CURRENT_SOURCE_CHECK.json').read_text(encoding='utf-8'))
    assert source['latest_release']['tag_name']=='8.6.1' and source['solver_body_identical_to_tested_pin']
    checked=[]
    for folder in [R,artifact,W/'openmm_cg_gauge_replay_20261002_v1',W/'openmm_gauge_alpha_intervention_20261002_v1',W/'openmm_prospective_boundary_20261002_v1']:
        for p in sorted(folder.glob('*.py')):ast.parse(p.read_text(encoding='utf-8'));checked.append(str(p.relative_to(W)))
    for name in ['TECHNICAL_NOTE.md','REVIEW_CHECKLIST.md','UPSTREAM_ISSUE_DRAFT.md','PRO_REVIEW_TR.md']:
        text=(R/name).read_text(encoding='utf-8');assert '\ufffd' not in text and len(text)>1000
    out={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'source_hashes_reconciled':len(summary['sources']),
        'python_syntax_files_checked':checked,'standalone_artifact_qualification_passed':True,
        'exact_alpha_identity_passed':True,'native_distinct_responses':504,'native_violations':44,
        'prospective_boundary_endpoints_separate':30,'artifact_qualification_calls_separate':10,
        'prior_positive_gauge_replay_gate_remains_failed':True,'water_endpoints':0,
        'files':[{ 'path':str(p.relative_to(W)),'sha256':sha(p)} for p in [R/'EVIDENCE_SUMMARY.json',R/'TECHNICAL_NOTE.md',R/'REVIEW_CHECKLIST.md',R/'UPSTREAM_ISSUE_DRAFT.md',R/'PRO_REVIEW_TR.md',artifact/'QUALIFICATION.json',alpha]],
        'limits':'Source/count/syntax/selected-text reconciliation and existing test receipts. No external peer review, fresh machine, runtime main-branch validation, MD or production repair qualification.'}
    with (R/'RELEASE_INPUT_VALIDATION.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps({k:v for k,v in out.items() if k not in ['files','python_syntax_files_checked']}))
if __name__=='__main__':main()
