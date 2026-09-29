"""Independent descriptive ledger reconciliation; no solver/reference execution."""
import csv
import json
import math
import statistics
from common import HERE,ROOT,ARMS,sha,save,need,check_freeze

def main():
    check_freeze(HERE/'FREEZE.json')
    a=json.loads((HERE/'audit-v1/audit.json').read_bytes())
    s=json.loads((HERE/'summary-v1/COST_LEDGER.json').read_bytes())
    t=json.loads((HERE/'evidence-v1/candidates-terminal.json').read_bytes())
    need(a['all288_accepted'] and a['complete_288_record_audit'] and not a['errors'],'Independent complete acceptance')
    need(a['terminal_sha256']==s['terminal_sha256']==sha(HERE/'evidence-v1/candidates-terminal.json'),'Exact same terminal')
    with (HERE/'summary-v1/FRAME_LEDGER.csv').open(newline='',encoding='utf-8') as f:rows=list(csv.DictReader(f))
    need(len(rows)==288 and len({(r['repeat'],r['arm'],r['step']) for r in rows})==288,'CSV full unique coverage')
    output=[]
    for arm in ARMS:
        times=[];hs=[];factors=[];updates=[];reductions=[]
        for rep in range(3):
            rr=[r for r in rows if r['arm']==arm and int(r['repeat'])==rep]
            need(sorted(int(r['step']) for r in rr)==list(range(16)),'Complete chronology')
            total=math.fsum(float(r['method_seconds']) for r in rr);h=sum(int(r['total_H']) for r in rr)
            ar=next(r for r in a['aggregates'] if r['arm']==arm and r['repeat']==rep)
            need(math.isclose(total,ar['all16_method_seconds'],abs_tol=1e-12) and h==ar['all16_H'],'CSV independent aggregation equals audit')
            sr=next(r for r in s['rows'] if r['arm']==arm and r['repeat']==rep and r['scope']=='all16')
            need(math.isclose(total,sr['method_seconds'],abs_tol=1e-12),'Summary aggregation agrees')
            times.append(total);hs.append(h);factors.append(sr['factor_products']);updates.append(sr['updates']);reductions.append(sr['reductions'])
        need(len(set(hs))==len(set(factors))==len(set(updates))==len(set(reductions))==1,'Deterministic counts across repeats')
        output.append(dict(arm=arm,seconds=times,median_seconds=statistics.median(times),range_seconds=[min(times),max(times)],H=hs[0],factor_products=factors[0],updates=updates[0],logical_reductions=reductions[0]))
    for c in s['comparisons']:
        if c['candidate'].startswith('jacobi') or not c['baseline'].startswith('jacobi'):continue
        x=next(v for v in a['host_comparisons'] if v['candidate_arm']==c['candidate'] and v['baseline_arm']==c['baseline'])
        need(c['predeclared_stable_host_benefit_gate']==x['stable_instrumented_host_benefit'],'Independent host gates agree')
        need(math.isclose(c['median_saving_fraction'],x['median_reduction_fraction'],abs_tol=1e-12),'Independent median ratios agree')
        need([v['sustained_through_last_frame_from'] for v in c['crossovers']]==[v['sustained_to_frame15_crossover'] for v in x['cumulative']],'Independent strict crossover agreement')
    endpoints=[r['endpoint'] for r in a['records']]
    maxima={key:max(r[key] for r in endpoints) for key in ('eta','max_charge_error','scaled_neutrality')}
    primary=next(c for c in s['comparisons'] if c['candidate']=='fixed-cubic' and c['baseline']=='jacobi-cubic')
    record=dict(status='PASS_INDEPENDENT_LEDGER_RECONCILIATION',records=288,arms=output,endpoint_maxima=maxima,
        primary_paired_savings=primary['paired_savings_fraction'],primary_ratio_of_medians=primary['median_saving_fraction'],
        primary_sustained_crossover_frame=[v['sustained_through_last_frame_from'] for v in primary['crossovers']],
        primary_H_reduction_fraction=1-next(x['H'] for x in output if x['arm']=='fixed-cubic')/next(x['H'] for x in output if x['arm']=='jacobi-cubic'),
        all_practical_host_gates=a['practical_host_gates_against_both_jacobi'],campaign_wall_seconds=t['wall_seconds'],
        method_seconds_all_records=s['method_seconds_all_records'],evidence_seconds_all_records=s['evidence_seconds_all_records'],orchestration_residual_seconds=s['orchestration_residual_seconds'],
        input_hashes={str(p.relative_to(ROOT)):sha(p) for p in [HERE/'audit-v1/audit.json',HERE/'summary-v1/COST_LEDGER.json',HERE/'summary-v1/FRAME_LEDGER.csv',HERE/'evidence-v1/candidates-terminal.json']},
        native_speedup=False,independent_holdout=False,full_recurrence_replay=False)
    save(HERE/'RECONCILIATION.json',record);print(json.dumps(record,indent=2))

if __name__=='__main__':main()
