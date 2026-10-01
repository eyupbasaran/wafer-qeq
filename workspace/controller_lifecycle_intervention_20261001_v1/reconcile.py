"""Independent exact endpoint-union gate; descriptive paired diagnostic only."""
from statistics import median
from common import *
def main():
    driver=read(HERE/'campaign-driver-v1/result.json');need(driver['status']=='COMPLETE' and len(driver['shards'])==40,'Complete science')
    seen=set();metrics=[];checks=0;sources={}
    for policy in POLICIES:
        comparison=read(HERE/policy/'PARENT_COMPARISON.json');need(comparison['status']=='PASS_1800_EXACT_NUMERICAL_TRACES','Exact parent traces')
        for case in CASES:
            for part in range(2 if case=='water' else 1):
                p=HERE/policy/f'audit-{case}-p{part}-v1/result.json';a=read(p);need(a['status']=='PASS_ALL_SELECTED_ENDPOINTS' and not a['failed_endpoints'],'Independent audit passed')
                for path,pin in a['sources'].items():need(sha(Path(path))==pin,'Unchanged audited evidence')
                for row in a['endpoints']:
                    key=(policy,case,row['repeat'],row['arm'],row['step']);need(key not in seen and row['joint_pass'],'Unique accepted endpoint');seen.add(key);metrics.append(row)
                checks+=a['checkpoint_arithmetic_checks'];sources[p.relative_to(ROOT).as_posix()]=sha(p)
    expected={(p,c,r,a,f['step']) for p in POLICIES for c in CASES for r in range(10) for a in ARMS for f in read(INPUT_ROOT/f'inputs-v1/{c}/INDEX.json')['frames']}
    need(seen==expected and len(seen)==3600,'Complete exact union')
    ledger=read(HERE/'LEDGER_CHECK.json');need(ledger['status']=='PASS_ALL3600_INTEGER_COST_AND_LIFETIME_LEDGERS','All costs qualified')
    pairs={};positions={}
    for case in CASES:
        rows=[]
        for rep in range(10):
            pair={r['policy']:r for r in ledger['shards'] if r['case']==case and r['repeat']==rep};b=pair['legacy'];r=pair['release']
            rows.append(dict(repeat=rep,legacy_paid_ns=b['whole_paid_wall_ns'],release_paid_ns=r['whole_paid_wall_ns'],paid_saving_fraction=1-r['whole_paid_wall_ns']/b['whole_paid_wall_ns'],legacy_shard_ns=b['shard_wall_ns'],release_shard_ns=r['shard_wall_ns'],shard_saving_fraction=1-r['shard_wall_ns']/b['shard_wall_ns'],legacy_cpu_ns=b['whole_paid_cpu_ns'],release_cpu_ns=r['whole_paid_cpu_ns'],legacy_retained=b['retained_returns'],release_retained=r['retained_returns']))
        pairs[case]=dict(pairs=rows,median_paired_paid_saving_fraction=median(x['paid_saving_fraction'] for x in rows),positive_paid_pairs=sum(x['paid_saving_fraction']>0 for x in rows),median_paired_shard_saving_fraction=median(x['shard_saving_fraction'] for x in rows),positive_shard_pairs=sum(x['shard_saving_fraction']>0 for x in rows))
        positions[case]={}
        for policy in POLICIES:
            positions[case][policy]={}
            for arm in ARMS:
                selected=[s['method_diagnostics'][arm] for s in ledger['shards'] if s['case']==case and s['policy']==policy]
                first=[x['wall_ns'] for x in selected if x['position']==0];later=[x['wall_ns'] for x in selected if x['position']!=0]
                need(len(first)==2 and len(later)==8,'Position diagnostic scope')
                positions[case][policy][arm]=dict(first_ns=first,later_ns=later,first_vs_later_median_fraction=median(first)/median(later)-1)
    save(HERE/'SUMMARY.json',dict(status='PASS_ALL3600_ENDPOINTS_AND_LIFECYCLE_AUDITS',endpoints=len(seen),checkpoint_scalar_checks=checks,paired_diagnostics=pairs,position_diagnostics=positions,audit_sources=sources,freeze_sha256=sha(HERE/'FREEZE.json'),not_algorithm_speedup=True,full_library_recurrence_replayed=False,all_checkpoint_H_replayed=False,publication_ready=False))
    print('PASS_ALL3600_ENDPOINTS_AND_LIFECYCLE_AUDITS',checks)
if __name__=='__main__':main()
