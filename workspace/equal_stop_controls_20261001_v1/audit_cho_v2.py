"""Complete the independent acceptance census after a genuine CHO rejection.

No solver rerun or threshold change. Preserve the first fail-fast audit.
All old custody/checkpoint/history assertions stay active. Failed endpoint
quality is retained, and a failing arm is ineligible for accepted-cost claims.
"""
from pathlib import Path
import hashlib
p=Path(__file__).with_name('audit.py');raw=p.read_bytes()
# Identity bound by the prospective source freeze; verify it before executing.
import json
f=json.loads(p.with_name('FREEZE.json').read_bytes())
assert hashlib.sha256(raw).hexdigest()==f['files']['equal_stop_controls_20261001_v1/audit.py']
source=raw.decode()
changes=[
 ("out=HERE/f'audit-{case}-v1'", "out=HERE/f'audit-{case}-v2'"),
 ("need(quality['joint_pass'],'Independent original equations and charge reference')", "r['independent_joint_pass']=bool(quality['joint_pass'])"),
 ("comparisons.append(dict(candidate=candidate,baseline=baseline,reduction_of_medians_percent=saving,", "comparisons.append(dict(candidate=candidate,baseline=baseline,eligible_accepted_solution_comparison=all(r['independent_joint_pass'] for r in rows if r['arm'] in (candidate,baseline)),reduction_of_medians_percent=saving,"),
 ("result=dict(status='PASS_ALL_ENDPOINTS',case=case,count=len(rows),", "result=dict(status='PASS_ALL_ENDPOINTS' if all(e['joint_pass'] for e in endpoints) else 'FAIL_INDEPENDENT_ACCEPTANCE',case=case,count=len(rows),failed_endpoints=[e for e in endpoints if not e['joint_pass']],"),
 ("print('PASS_ALL_ENDPOINTS',case,len(rows),totals,flush=True)", "print(result['status'],case,len(rows),'failures',len(result['failed_endpoints']),totals,flush=True)")]
for before,after in changes:
    assert source.count(before)==1,before
    source=source.replace(before,after)
exec(compile(source,str(p)+'-complete-cho-census-v2','exec'))
