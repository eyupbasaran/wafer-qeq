"""Reconcile two complete, disjoint bounded audits; independently sum all records."""
import statistics,time
from decimal import Decimal
from common import *
start=time.perf_counter();verify();parts=[]
for i in (0,1):
    c=read(HERE/f'audit-capture-water-v2-p{i}/result.json');need(c['passed'] and c['known_terminated'],'Known terminal audit part')
    a=read(HERE/f'audit-water-v2-p{i}/result.json');need(a['audit_part']==i and a['count']==250,'Part identity/census')
    for p,pin in a['sources'].items():need(sha(p)==pin,'Evidence unchanged since part audit')
    parts.append(a)
endpoints=[e for a in parts for e in a['endpoints']];seen={(e['case'],e['repeat'],e['arm'],e['step']) for e in endpoints}
expect={('water',r,arm,step) for r in range(REPEATS) for arm in ARMS for step in case_info('water')['steps']}
need(len(endpoints)==len(seen)==500 and seen==expect,'Disjoint complete union')
rows=[read(p) for p in sorted(OUT.glob('water-r*/*/frame-*/result.json'))];need(len(rows)==500,'Full record census')
totals={arm:[sum(r['method_seconds'] for r in rows if r['arm']==arm and r['repeat']==rep) for rep in range(REPEATS)] for arm in ARMS}
for arm in ARMS:
    for rep in range(REPEATS):
        independently=sum(sum(Decimal(str(x)) for x in r['components_seconds'].values()) for r in rows if r['arm']==arm and r['repeat']==rep)
        need(abs(independently-Decimal(str(totals[arm][rep])))<Decimal('1e-11'),'Whole-case paid ledger')
        need(abs(sum(a['totals'][arm][rep] for a in parts)-totals[arm][rep])<1e-10,'Part cost union')
comparisons=[]
for candidate in ARMS:
    for baseline in ARMS:
        if candidate==baseline:continue
        c,b=totals[candidate],totals[baseline];saving=100*(1-statistics.median(c)/statistics.median(b))
        comparisons.append(dict(candidate=candidate,baseline=baseline,eligible_accepted_solution_comparison=all(e['joint_pass'] for e in endpoints if e['arm'] in (candidate,baseline)),
            reduction_of_medians_percent=saving,paired_savings_percent=[100*(1-x/y) for x,y in zip(c,b)],
            robust_gate=all(x<y for x,y in zip(c,b)) and max(c)<min(b) and saving>=10))
sources={}
for a in parts:
    for p,pin in a['sources'].items():need(p not in sources or sources[p]==pin,'Compatible part identities');sources[p]=pin
out=HERE/'audit-water-v2';out.mkdir()
result=dict(status='PASS_ALL_ENDPOINTS' if all(e['joint_pass'] for e in endpoints) else 'FAIL_INDEPENDENT_ACCEPTANCE',case='water',count=500,
    failed_endpoints=[e for e in endpoints if not e['joint_pass']],checkpoint_arithmetic_checks=sum(a['checkpoint_arithmetic_checks'] for a in parts),
    endpoints=endpoints,references=[r for a in parts for r in a['references']],sources=sources,totals=totals,comparisons=comparisons,
    counters={arm:[dict(repeat=rep,H=sum(r['total_H'] for r in rows if r['arm']==arm and r['repeat']==rep),updates=sum(r['updates'] for r in rows if r['arm']==arm and r['repeat']==rep)) for rep in range(REPEATS)] for arm in ARMS},
    all_pcg_traces_bitwise_equal_to_preserved_r0=all(a['all_pcg_traces_bitwise_equal_to_preserved_r0'] for a in parts),
    all_checkpoint_H_replayed=False,full_minres_recurrence_replayed=False,full_cg_recurrence_replayed=False,native_result=False,unseen_evaluation=False,
    parts=[dict(path=f'audit-water-v2-p{i}/result.json',sha256=sha(HERE/f'audit-water-v2-p{i}/result.json')) for i in (0,1)],
    failed_original_audit_preserved=True,wall_seconds=time.perf_counter()-start,utc=datetime.now(timezone.utc).isoformat())
need(time.perf_counter()-start<150,'Reconciliation cap');verify();save(out/'result.json',result)
print(result['status'],500,'failures',len(result['failed_endpoints']),totals)
