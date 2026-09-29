"""Deterministic descriptive aggregation; no solver and no native extrapolation."""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import statistics
from common import HERE,ARMS,COMPONENTS,sha,save,need

def run(args):
    campaign=args.campaign.resolve();terminal=json.loads((campaign/'candidates-terminal.json').read_bytes())
    out=args.output.resolve();out.mkdir()
    audit=json.loads(args.audit.read_bytes())
    need(audit.get('terminal_sha256')==sha(campaign/'candidates-terminal.json'),'Independent audit binds this terminal')
    need(audit.get('source_freeze_sha256')==terminal['freeze_sha256'],'Independent audit binds this source/input freeze')
    accepted={(r['repeat'],r['arm'],r['step']):r['accepted_sequence_eligible'] for r in audit.get('records',[])}
    # The root reviews the independent report before using the descriptive
    # results. Never manufacture acceptance from the candidate's online status.
    records=[]
    for item in terminal['frames']:
        path=campaign/item['result_path'];need(sha(path)==item['result_sha256'],'Unchanged record')
        rec=json.loads(path.read_bytes());records.append(rec)
    rows=[];groups={}
    for repeat in range(3):
        for arm in ARMS:
            selected=sorted([r for r in records if r['repeat']==repeat and r['arm']==arm],key=lambda r:r['step'])
            if len(selected)!=16:continue
            for name,part in [('all16',selected),('bootstrap4',selected[:4]),('evaluation12',selected[4:])]:
                counts=Counter();components=Counter();nested=Counter()
                for rec in part:
                    counts.update(rec['counts']);components.update(rec['components_seconds']);nested.update(rec['nested_seconds'])
                    need(math.isclose(math.fsum(rec['components_seconds'][c] for c in COMPONENTS),rec['method_seconds'],abs_tol=1e-12),'Disjoint method cost')
                row=dict(repeat=repeat,arm=arm,scope=name,frames=len(part),method_seconds=math.fsum(r['method_seconds'] for r in part),
                    evidence_seconds=math.fsum(r['evidence_seconds'] for r in part),H=counts['H32_krylov']+counts['H32_checkpoint'],
                    updates=counts['completed_updates'],checkpoints=counts['H32_checkpoint'],restarts=counts['restarts'],
                    factor_products=counts['factor_products'],reductions=counts['global_scalar_reductions_fp32'],
                    components_seconds=dict(components),nested_seconds=dict(nested),counts=dict(counts))
                groups[(repeat,arm,name)]=row;rows.append(row)
    flat=[]
    for row in rows:
        flat.append({k:v for k,v in row.items() if not isinstance(v,dict)}|{k+'_seconds':row['components_seconds'][k] for k in COMPONENTS})
    with (out/'COST_LEDGER.csv').open('x',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(flat[0]) if flat else ['no_completed_sequence']);writer.writeheader();writer.writerows(flat)
    with (out/'FRAME_LEDGER.csv').open('x',newline='',encoding='utf-8') as f:
        cols=['repeat','arm','step','status','total_H','updates','method_seconds','evidence_seconds',*COMPONENTS]
        writer=csv.DictWriter(f,fieldnames=cols);writer.writeheader()
        for r in records:writer.writerow({k:r[k] for k in cols if k not in COMPONENTS}|r['components_seconds'])
    summary=[]
    for arm in ARMS:
        for scope in ('all16','bootstrap4','evaluation12'):
            items=[groups[(r,arm,scope)] for r in range(3) if (r,arm,scope) in groups]
            if len(items)!=3:continue
            times=[i['method_seconds'] for i in items]
            summary.append(dict(arm=arm,scope=scope,method_seconds_by_repeat=times,minimum=min(times),median=statistics.median(times),maximum=max(times),
                H_by_repeat=[i['H'] for i in items],factor_products_by_repeat=[i['factor_products'] for i in items]))
    comparisons=[]
    pairs=[(a,b) for a in ARMS if not a.startswith('jacobi-') for b in ('jacobi-cold','jacobi-cubic')]
    pairs += [(k+'-cubic',k+'-cold') for k in ('jacobi','fixed','fresh')]
    for candidate,base in pairs:
        if not all((r,a,'all16') in groups for r in range(3) for a in (candidate,base)):continue
        ct=[groups[(r,candidate,'all16')]['method_seconds'] for r in range(3)]
        bt=[groups[(r,base,'all16')]['method_seconds'] for r in range(3)]
        saving=1-statistics.median(ct)/statistics.median(bt)
        eligible=all(accepted.get((r,a,s),False) for r in range(3) for a in (candidate,base) for s in range(16))
        crossovers=[]
        for rep in range(3):
            cr=sorted([r for r in records if r['repeat']==rep and r['arm']==candidate],key=lambda r:r['step'])
            br=sorted([r for r in records if r['repeat']==rep and r['arm']==base],key=lambda r:r['step'])
            gaps=[];cg=bg=0.
            for c,b in zip(cr,br):
                cg+=c['method_seconds'];bg+=b['method_seconds'];gaps.append(dict(step=c['step'],candidate_cumulative=cg,baseline_cumulative=bg,difference=cg-bg))
            first=next((g['step'] for g in gaps if g['difference']<0),None)
            sustained=next((g['step'] for j,g in enumerate(gaps) if all(x['difference']<0 for x in gaps[j:])),None)
            crossovers.append(dict(repeat=rep,first_observed_faster_prefix=first,sustained_through_last_frame_from=sustained,cumulative=gaps))
        comparisons.append(dict(candidate=candidate,baseline=base,scope='all16_setup_included',candidate_seconds=ct,baseline_seconds=bt,
            paired_savings_fraction=[1-c/b for c,b in zip(ct,bt)],median_saving_fraction=saving,
            all_matched_endpoints_accepted=eligible,
            timing_only_gate=bool(all(c<b for c,b in zip(ct,bt)) and max(ct)<min(bt) and saving>=.10),
            predeclared_stable_host_benefit_gate=bool(eligible and all(c<b for c,b in zip(ct,bt)) and max(ct)<min(bt) and saving>=.10),
            numerical_acceptance_is_separate=True,crossovers=crossovers))
    method=math.fsum(r['method_seconds'] for r in records);evidence=math.fsum(r['evidence_seconds'] for r in records)
    cost=dict(scope='instrumented Python/scipy host model; no native result',rows=rows,summary=summary,comparisons=comparisons,
        campaign_wall_seconds=terminal['wall_seconds'],method_seconds_all_records=method,evidence_seconds_all_records=evidence,
        orchestration_residual_seconds=terminal['wall_seconds']-method-evidence,
        audit_path=str(args.audit.resolve()),audit_sha256=sha(args.audit),audit_status=audit.get('status'),
        terminal_sha256=sha(campaign/'candidates-terminal.json'),record_count=len(records),native_speedup_established=False,
        independent_holdout=False,uncertainty_note='Three repeat spread only; no confidence interval or independent data replication.')
    need(cost['orchestration_residual_seconds']>=-1e-9,'No double counted primary timers')
    save(out/'COST_LEDGER.json',cost)
    print(json.dumps(dict(status='DESCRIPTIVE_COST_LEDGER_WRITTEN',records=len(records),audit_status=cost['audit_status'],summary=summary,comparisons=[{k:v for k,v in c.items() if k!='crossovers'} for c in comparisons])),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--campaign',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output',type=Path,required=True);run(p.parse_args())
