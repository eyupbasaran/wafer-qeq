"""Regression test and freeze a pure result-label correction."""
from datetime import datetime,timezone
from pathlib import Path
import audit_v3
from common import ROOT,read,save,sha,need

def main():
    local=Path(__file__).resolve().parent;ext=audit_v3.EXTERNAL
    cap=read(ext/'audit-capture-v1/result.json')
    need(cap['known_terminated'] and cap['returncode']==1,'Known failed audit')
    c=dict(case='synthetic',candidate_arm='dense-fixed-cubic',baseline_arm='jacobi-cubic',
           **audit_v3.gate([.7,.71,.72],[1.,1.01,1.02]))
    need(c['robust_gate'] and c['candidate_arm']=='dense-fixed-cubic' and c['candidate']==[.7,.71,.72],'Complete comparison schema')
    need(not audit_v3.gate([.99,1.,1.01],[1.,1.01,1.02])['robust_gate'],'Gate unchanged')
    files={p.relative_to(ROOT).as_posix():sha(p) for p in
        [local/n for n in ('audit_v3.py','supervise_audit_v3.py','prepare_audit_v3.py','AUDIT_REPAIR.md')]}
    save(local/'AUDIT_V3_FREEZE.json',dict(files=files,regression_test_passed=True,
        previous_failed_capture_sha256=sha(ext/'audit-capture-v1/result.json'),
        candidate_terminal_sha256=sha(ext/'evidence-v1/candidates-terminal.json'),utc=datetime.now(timezone.utc).isoformat()))
    print('PASS_COMPLETE_COMPARISON_SCHEMA_REGRESSION')

if __name__=='__main__':main()
