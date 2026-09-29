"""Read-only scientific custody checks and a fresh local closeout receipt."""
from datetime import datetime, timezone
import json
import time
from common import HERE, ROOT, check_freeze, need, save, sha

def main():
    start=time.monotonic()
    freeze=check_freeze(HERE/'FREEZE.json')
    captures={}
    for rel in ('campaign-capture-v1','reference-capture-v1','audit-capture-v1',
                'summary-capture-v1','reconciliation-capture-v1',
                'native_feasibility/topology-capture-v1'):
        p=HERE/rel
        result=json.loads((p/'result.json').read_bytes())
        need(result['known_terminated'] and result['returncode']==0 and
             not result['timed_out'] and result['failure'] is None,'Clean owned termination '+rel)
        for name in ('stdout','stderr'):
            need(sha(p/(name+'.txt'))==result[name+'_sha256'],'Capture SHA '+rel)
        captures[rel]=dict(result_sha256=sha(p/'result.json'),pid=result['pid'],known_terminated=True)
    a=json.loads((HERE/'audit-v1/audit.json').read_bytes())
    need(a['all288_accepted'],'All endpoints accepted')
    rec=json.loads((HERE/'RECONCILIATION.json').read_bytes())
    chart=json.loads((HERE/'presentation/timing-chart.json').read_bytes())
    labels={'Jacobi cubic':'jacobi-cubic','Fixed cubic':'fixed-cubic'}
    byarm={row['arm']:row for row in rec['arms']}
    for row in chart['rows']:
        repeat=int(row['repeat'].split()[-1])
        need(row['seconds']==byarm[labels[row['method']]]['seconds'][repeat],'Chart exact source values')
    need(len(chart['rows'])==6,'Two arms and all three repeats')
    docs=('DECISION.md','FINAL_REVIEW.md','PUBLICATION_GAPS.md',
          'native_feasibility/TOPOLOGY_AND_DECISION_ADDENDUM_V1.md',
          'native_feasibility/OWNER_CENSUS_V1.csv','native_feasibility/ADDENDUM_CHECKS_V1.json')
    need(time.monotonic()-start<30,'Closure bound')
    save(HERE/'LOCAL_CLOSURE.json',dict(status='PASS_FROZEN_IDENTITIES_AND_OWNED_TERMINAL_CUSTODY',
        checked_utc=datetime.now(timezone.utc).isoformat(),frozen_files=len(freeze['files']),
        freeze_sha256=sha(HERE/'FREEZE.json'),captures=captures,chart_source_values_exact=True,
        documents={name:sha(HERE/name) for name in docs},all288_accepted=True,
        all_practical_host_gates=rec['all_practical_host_gates'],
        scope='Saved-file identity and process receipts only; no new science, native/VM inspection, global process isolation or independent elapsed-time measurement',
        wall_seconds=time.monotonic()-start))
    print('PASS_FROZEN_IDENTITIES_AND_OWNED_TERMINAL_CUSTODY')

if __name__=='__main__':main()
