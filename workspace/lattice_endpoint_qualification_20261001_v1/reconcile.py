"""Reconcile disjoint independent audits and every measured paid-method ledger."""
import math,statistics,time
from decimal import Decimal
from common import *
from io_contract import verify,index
OUT=HERE/'evidence-v1';START=time.monotonic()
def main():
    verify();need(read(HERE/'campaign-driver-v1/result.json')['status']=='COMPLETE','Timing campaign complete')
    all_endpoints=[];cases=[];sources={};checkpoint_count=0
    for case in CASES:
        info=index(case);endpoints=[];audit_pins=[]
        for part in range(2 if case=='water' else 1):
            cap=HERE/f'audit-capture-{case}-p{part}-v1/result.json';c=read(cap);need(c['passed'] and c['known_terminated'],'Bounded auditor')
            path=HERE/f'audit-{case}-p{part}-v1/result.json';a=read(path)
            need(a['status'] in ('PASS_ALL_SELECTED_ENDPOINTS','FAIL_INDEPENDENT_ACCEPTANCE'),'Explicit numerical audit outcome')
            need(a['full_case_custody_history_cost_verified'],'Complete custody in each part')
            need(len(a['endpoints'])==a['count'] and len(a['selected_steps'])==len({e['step'] for e in a['endpoints']}),'Part counts')
            endpoints.extend(a['endpoints']);checkpoint_count+=a['checkpoint_arithmetic_checks'];audit_pins.append(dict(path=str(path),sha256=sha(path),capture_sha256=sha(cap)))
            for source,pin in a['sources'].items():
                need(source not in sources or sources[source]==pin,'Audits agree on identity');sources[source]=pin
        keys=[(e['repeat'],e['arm'],e['step']) for e in endpoints]
        expected={(r,a,f['step']) for r in range(REPEATS) for a in ARMS for f in info['frames']}
        need(len(keys)==len(expected) and set(keys)==expected,'Exact disjoint audit union')
        all_endpoints.extend(endpoints);rows=[]
        for rep in range(REPEATS):
            terminal=read(OUT/f'{case}-r{rep}/terminal.json')
            for entry in terminal['frames']:
                path=OUT/entry['result_path'];need(sha(path)==entry['result_sha256'],'Bounded complete record');r=read(path)
                need(abs(sum(Decimal(str(v)) for v in r['components_seconds'].values())-Decimal(str(r['method_seconds'])))<Decimal('1e-12'),'Full independent Decimal ledger')
                rows.append(r)
        totals={arm:[sum(r['method_seconds'] for r in rows if r['arm']==arm and r['repeat']==rep) for rep in range(REPEATS)] for arm in ARMS}
        accepted={arm:all(e['joint_pass'] for e in endpoints if e['arm']==arm) for arm in ARMS}
        comparisons=[]
        for candidate in (): # Qualification only: no performance decision
            for baseline in ARMS:
                if candidate==baseline:continue
                c,b=totals[candidate],totals[baseline];saving=100*(1-statistics.median(c)/statistics.median(b));eligible=accepted[candidate] and accepted[baseline]
                comparisons.append(dict(candidate=candidate,baseline=baseline,eligible=eligible,median_saving_percent=saving,
                    paired_savings_percent=[100*(1-x/y) for x,y in zip(c,b)],all_pairs_faster=all(x<y for x,y in zip(c,b)),
                    nonoverlap=max(c)<min(b),registered_gate=eligible and saving>=10 and all(x<y for x,y in zip(c,b)) and max(c)<min(b)))
        components={arm:{key:[sum(r['components_seconds'][key] for r in rows if r['arm']==arm and r['repeat']==rep) for rep in range(REPEATS)] for key in COMPONENTS} for arm in ARMS}
        counters={arm:[dict(repeat=rep,H=sum(r['total_H'] for r in rows if r['arm']==arm and r['repeat']==rep),
            updates=sum(r['updates'] for r in rows if r['arm']==arm and r['repeat']==rep),
            **{k:sum(r['inverse_calls'][k] for r in rows if r['arm']==arm and r['repeat']==rep) for k in ('B','G','GT','C')}) for rep in range(REPEATS)] for arm in ARMS}
        prefixes=[]
        for count in range(1,len(info['frames'])+1):
            steps={f['step'] for f in info['frames'][:count]}
            prefixes.append(dict(frames=count,median_cumulative_method_seconds={arm:statistics.median([
                sum(r['method_seconds'] for r in rows if r['arm']==arm and r['repeat']==rep and r['step'] in steps) for rep in range(REPEATS)]) for arm in ARMS}))
        cases.append(dict(case=case,n=info['n'],frames=len(info['frames']),endpoint_count=len(endpoints),
            accepted=accepted,failed_endpoints=[e for e in endpoints if not e['joint_pass']],totals=totals,
            medians={arm:statistics.median(totals[arm]) for arm in ARMS},components=components,counters=counters,comparisons=comparisons,
            exploratory_prefixes=prefixes,prefix_limit='Post-hoc descriptive prefixes only; no extrapolated longer-trajectory or first-crossing performance claim',audits=audit_pins,
            max_charge_error=max(e['max_charge_error'] for e in endpoints),max_residual=max(e['eta'] for e in endpoints),max_scaled_neutrality=max(e['scaled_neutrality'] for e in endpoints)))
    need(len(all_endpoints)==420,'All420 endpoints independently classified')
    for path,pin in sources.items():need(sha(Path(path))==pin,'Unchanged complete evidence')
    failed=[e for e in all_endpoints if not e['joint_pass']]
    save(HERE/'SUMMARY.json',dict(status='PASS_ALL_420_ENDPOINTS' if not failed else 'COMPLETED_WITH_INDEPENDENT_FAILURES',
        total_endpoints=420,independently_accepted=420-len(failed),failed_endpoints=failed,cases=cases,
        checkpoint_arithmetic_checks=checkpoint_count,freeze_sha256=sha(HERE/'FREEZE.json'),
        all_checkpoint_H_replayed=False,full_library_recurrence_replayed=False,native_speedup=False,publication_ready=False,performance_study=False,only_correctness_qualification=True,
        wall_seconds=time.monotonic()-START,utc=datetime.now(timezone.utc).isoformat()))
    print('RECONCILED',420,'accepted',420-len(failed))
    for c in cases:print(c['case'],c['medians'],'FSAI gates',[(x['baseline'],x['median_saving_percent'],x['registered_gate']) for x in c['comparisons'] if x['candidate']=='constrained-fsai'])
if __name__=='__main__':main()
