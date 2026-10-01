"""Post-campaign descriptive summaries from complete independent audits."""
import statistics
from common import *
summary=dict(schema='library-controls-descriptive-result-v1',cases={},utc=datetime.now(timezone.utc).isoformat(),inference=False)
for case in ('water','cho'):
    version='v2' if case=='water' else 'v1'
    a=read(HERE/f'audit-{case}-{version}/result.json')
    cap=read(HERE/f'audit-capture-{case}-{version}/result.json');need(cap['passed'] and cap['known_terminated'],'Completed independent audit')
    records=[read(p) for p in sorted((OUT).glob(f'{case}-r*/*/frame-*/result.json'))]
    need(len(records)==a['count'],'Complete descriptive census')
    arms={}
    for arm in ARMS:
        recs=[r for r in records if r['arm']==arm];es=[e for e in a['endpoints'] if e['arm']==arm]
        parts={k:[sum(r['components_seconds'][k] for r in recs if r['repeat']==rep) for rep in range(REPEATS)] for k in COMPONENTS}
        arms[arm]=dict(sequence_seconds=a['totals'][arm],median_seconds=statistics.median(a['totals'][arm]),
            component_sequence_seconds=parts,accepted=sum(e['joint_pass'] for e in es),rejected=sum(not e['joint_pass'] for e in es),
            maximum_eta=max(e['eta'] for e in es),maximum_charge_error=max(e['max_charge_error'] for e in es),
            maximum_scaled_neutrality=max(e['scaled_neutrality'] for e in es),counters=a['counters'][arm])
    eligible=[k for k,v in arms.items() if v['rejected']==0]
    summary['cases'][case]=dict(status=a['status'],endpoints=a['count'],checkpoint_arithmetic_checks=a['checkpoint_arithmetic_checks'],
        fastest_accepted_median=min(eligible,key=lambda x:arms[x]['median_seconds']) if eligible else None,
        arms=arms,comparisons=a['comparisons'],all_pcg_traces_bitwise_equal_to_preserved_r0=a['all_pcg_traces_bitwise_equal_to_preserved_r0'])
save(HERE/'SUMMARY.json',summary)
for case,c in summary['cases'].items():
    print(case,c['status'],'fastest',c['fastest_accepted_median'],'checkpoints',c['checkpoint_arithmetic_checks'])
    for name,v in c['arms'].items():print(name, v['median_seconds'],v['accepted'],v['rejected'],'maxcharge',v['maximum_charge_error'],'H0',v['counters'][0])
    for x in c['comparisons']:
        if x['candidate'] in ('fsai-pcg',c['fastest_accepted_median']):print(x)
