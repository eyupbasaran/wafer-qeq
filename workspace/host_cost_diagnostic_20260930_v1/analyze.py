"""Saved timing accounting only; stdlib, no solver or network."""
import argparse
from collections import defaultdict
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
import statistics as st
import time

ROOT=Path(__file__).resolve().parent.parent
ARMS=('jacobi-cold','jacobi-cubic','fixed-cold','fixed-cubic','fresh-cold','fresh-cubic')
GROUPS={
 'input_and_ordering':('input_load','permutation','jacobi_inverse_setup'),
 'factor_construction':('factor_conversion','pattern','factor_build'),
 'operator_setup':('operator_setup',),
 'history':('history_predict','history_commit'),
 'solve':('solve',),
}
COMPONENTS={k for keys in GROUPS.values() for k in keys}
REPLAY_PIN='3b0cbc94166d593d38297dce05ad46e741e998080ca6e4cf3973cfa7f392942d'

def need(v,msg):
    if not v:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def same(a,b,tol=1e-10):need(math.isclose(a,b,rel_tol=0,abs_tol=tol),'accounting mismatch')
def gate(c,b):return bool(all(x<y for x,y in zip(c,b)) and max(c)<min(b) and 1-st.median(c)/st.median(b)>=.1)

def decompose(candidate,baseline):
    delta={k:candidate[k]-baseline[k] for k in GROUPS}
    saving=baseline['solve']-candidate['solve']
    overhead=math.fsum(v for k,v in delta.items() if k!='solve')
    difference=math.fsum(candidate.values())-math.fsum(baseline.values())
    same(difference,overhead-saving)
    return dict(component_delta_seconds=delta,solve_saving_seconds=saving,
                extra_nonsolve_seconds=overhead,total_delta_seconds=difference,
                nonsolve_offset_fraction=overhead/saving if saving>0 else None)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    a.output.mkdir(exist_ok=False);started=time.monotonic();sources={};pop=[];comparisons=[];chronology=[];campaigns=[]
    def load(rel,pin=None):
        need(time.monotonic()-started<120,'120s internal bound')
        p=ROOT/rel;h=digest(p)
        if pin:need(h==pin,'source pin '+rel)
        sources[rel]=h
        return json.loads(p.read_bytes())
    replay=load('host_recurrence_replay_20260930_v1/replay-v1/result.json',REPLAY_PIN)
    for case,study,first,last in [('water','fsai_reuse_decision_20260929_v1',997,1017),('cho','fsai_cho_feasibility_20260929_v1',0,16)]:
        base=study+'/';ev=base+'evidence-v1/'
        terminal=load(ev+'candidates-terminal.json',replay['sources'][ev+'candidates-terminal.json'])
        need(terminal['status']=='COMPLETE_ONLINE_CAMPAIGN' and not terminal['fatal'],'complete terminal')
        freeze=load(base+'FREEZE.json',terminal['freeze_sha256'])
        for name in ('candidate.py','common.py','PROTOCOL.md'):
            rel=base+name;p=ROOT/rel;sources[rel]=digest(p)
            if rel in freeze['files']:need(sources[rel]==freeze['files'][rel],'frozen source '+rel)
        ledger=load(base+'summary-v1/COST_LEDGER.json')
        audit=load(base+'audit-v1/audit.json',ledger['audit_sha256'])
        need(audit['terminal_sha256']==ledger['terminal_sha256']==sources[ev+'candidates-terminal.json'],'acceptance/ledger binding')
        accepted={(x['repeat'],x['arm'],x['step']):x for x in audit['records']}
        expected={(r,arm,s) for r in range(3) for arm in ARMS for s in range(first,last)}
        need(len(audit['records'])==len(expected) and set(accepted)==expected,'complete acceptance population')
        intent=load(ev+'intent.json');order=[(r,arm,s) for r in range(3) for arm in ARMS[2*r:]+ARMS[:2*r] for s in range(first,last)]
        need(intent['orders']==[list(ARMS[2*r:]+ARMS[:2*r]) for r in range(3)],'saved order')
        actual_order=[(x['repeat'],x['arm'],x['step']) for x in terminal['frames']]
        need(actual_order==order,'complete exact candidate execution order')
        records={};buckets=defaultdict(list)
        for position,item in enumerate(terminal['frames']):
            rel=ev+item['result_path'];need(item['result_sha256']==replay['sources'][rel],'previous replay identity')
            rec=load(rel,item['result_sha256']);key=(rec['repeat'],rec['arm'],rec['step'])
            need(key==order[position] and key not in records,'unique keyed row')
            old=accepted[key];need(old['accepted_sequence_eligible'] and old['numerical_accepted'],'independent endpoint accepted')
            need(rec['status']=='ONLINE_CANDIDATE_RETURNED' and rec['error'] is None,'candidate terminal')
            c=rec['components_seconds'];need(set(c)==COMPONENTS,'closed disjoint component schema')
            need(all(math.isfinite(v) and v>=0 for v in c.values()),'finite nonnegative times')
            same(math.fsum(c.values()),rec['method_seconds'],1e-12)
            same(old['method_seconds'],rec['method_seconds'],1e-12)
            need(old['components_seconds']==c,'audit component equality')
            groups={name:math.fsum(c[k] for k in keys) for name,keys in GROUPS.items()}
            row=dict(case=case,repeat=key[0],arm=key[1],frame=key[2],position=position,source=rel,
                     method_seconds=rec['method_seconds'],evidence_seconds=rec['evidence_seconds'],
                     groups_seconds=groups,H=rec['total_H'],updates=rec['updates'],factor_products=rec['counts'].get('factor_products',0))
            pop.append(row);records[key]=rec;buckets[key[:2]].append(row)
        scope='all'+str(last-first)
        totals={}
        for (repeat,arm),rows in buckets.items():
            groups={k:math.fsum(r['groups_seconds'][k] for r in rows) for k in GROUPS}
            primary=math.fsum(r['method_seconds'] for r in rows);same(math.fsum(groups.values()),primary)
            old=next(r for r in ledger['rows'] if (r['repeat'],r['arm'],r['scope'])==(repeat,arm,scope))
            same(primary,old['method_seconds'])
            for name in COMPONENTS:same(math.fsum(records[repeat,arm,r['frame']]['components_seconds'][name] for r in rows),old['components_seconds'][name])
            counts={k:sum(r[k] for r in rows) for k in ('H','updates','factor_products')}
            for k,v in counts.items():need(v==old[k],'saved count reconciliation')
            row=dict(case=case,repeat=repeat,arm=arm,block_position=min(r['position'] for r in rows)//(last-first),
                     method_seconds=primary,evidence_seconds=math.fsum(r['evidence_seconds'] for r in rows),groups_seconds=groups,**counts)
            totals[repeat,arm]=row;chronology.append(row)
        for r in range(3):
            c=totals[r,'fixed-cubic'];b=totals[r,'jacobi-cubic']
            d=decompose(c['groups_seconds'],b['groups_seconds'])
            comparisons.append(dict(case=case,repeat=r,candidate='fixed-cubic',baseline='jacobi-cubic',
                                    candidate_total_seconds=c['method_seconds'],baseline_total_seconds=b['method_seconds'],
                                    paired_saving_fraction=1-c['method_seconds']/b['method_seconds'],
                                    candidate_groups_seconds=c['groups_seconds'],baseline_groups_seconds=b['groups_seconds'],**d))
        c=[totals[r,'fixed-cubic']['method_seconds'] for r in range(3)]
        b=[totals[r,'jacobi-cubic']['method_seconds'] for r in range(3)]
        original=next(x for x in ledger['comparisons'] if x['candidate']=='fixed-cubic' and x['baseline']=='jacobi-cubic')
        need(gate(c,b)==original['predeclared_stable_host_benefit_gate']==False,'unchanged failed gate')
        adjusted=[c[r]-max(0,totals[r,'fixed-cubic']['groups_seconds']['operator_setup']-totals[r,'jacobi-cubic']['groups_seconds']['operator_setup']) for r in range(3)]
        records_here=[r for r in pop if r['case']==case]
        method=math.fsum(r['method_seconds'] for r in records_here);evidence=math.fsum(r['evidence_seconds'] for r in records_here)
        same(method,ledger['method_seconds_all_records']);same(evidence,ledger['evidence_seconds_all_records'])
        remaining=terminal['wall_seconds']-method-evidence;same(remaining,ledger['orchestration_residual_seconds'])
        campaigns.append(dict(case=case,records=len(records_here),wall_seconds=terminal['wall_seconds'],process_cpu_seconds=terminal['process_cpu_seconds'],
            method_seconds=method,evidence_seconds=evidence,orchestration_residual_seconds=remaining,
            original_candidate_seconds=c,original_baseline_seconds=b,original_gate=False,
            ratio_of_medians_saving_fraction=1-st.median(c)/st.median(b),
            median_paired_saving_fraction=st.median(1-x/y for x,y in zip(c,b)),
            operator_gap_only_sensitivity=dict(hypothetical_candidate_seconds=adjusted,
                paired_saving_fraction=[1-x/y for x,y in zip(adjusted,b)],
                ratio_of_medians_saving_fraction=1-st.median(adjusted)/st.median(b),gate=gate(adjusted,b),
                measured=False,causal=False,changes_original_gate=False)))
    for rel,pin in sources.items():need(digest(ROOT/rel)==pin,'unchanged input '+rel)
    result=dict(status='PASS_SAVED_HOST_COST_RECONCILIATION',utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                population=pop,comparisons=comparisons,chronology=chronology,campaigns=campaigns,sources=sources,
                timing_tolerances_seconds=dict(per_frame=1e-12,grouped=1e-10),
                scope='Retrospective disjoint instrumented host cost accounting, not causal diagnosis or production/native performance.',
                new_solver_runs=0,new_timing_runs=0,publication_ready=False,wall_seconds=time.monotonic()-started)
    with (a.output/'result.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],records=len(pop),comparisons=comparisons,campaigns=campaigns),indent=2))

if __name__=='__main__':main()
