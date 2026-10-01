"""Read-only, hash-bound retrospective diagnosis of all complete host records."""
import hashlib,json,statistics
from decimal import Decimal
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'lattice_endpoint_controls_20261001_v1'
PUB=ROOT/'lattice_controls_publication_20261001_v2'
CASES=('water','cho','AuO','FeOH3','ZnOH2')
ARMS=('projected-jacobi','constrained-jacobi','constrained-fsai','minres-kkt','direct-cholesky')
FSAI='constrained-fsai'
BUCKETS={
 'input_order_jacobi':('input_load','permutation','jacobi_inverse_setup'),
 'factor_inverse':('factor_conversion','pattern','factor_build','inverse_conversion','constraint_setup'),
 'operator_setup':('operator_setup',),
 'history':('history_predict','history_commit'),
 'solve':('solve',)}
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def dec(x):return Decimal(str(x))
def packed(v):
    if isinstance(v,Decimal):return str(v)
    if isinstance(v,dict):return {k:packed(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [packed(x) for x in v]
    return v
def calculate():
    manifest=read(PUB/'MANIFEST.json')['files'];summary=read(STUDY/'SUMMARY.json')
    assert summary['status']=='PASS_ALL_2100_ENDPOINTS'
    assert sha(STUDY/'SUMMARY.json')==manifest['workspace/'+STUDY.name+'/SUMMARY.json']['sha256']
    assert read(PUB/'GITHUB_RECEIPT.json')['status']=='VERIFIED_PRIVATE_BRANCH_RELEASE'
    totals={};buckets={};inputs={};keys=set();sequences={};source={};positions={};traces={};counts={}
    for case in CASES:
        for rep in range(5):
            term=STUDY/f'evidence-v1/{case}-r{rep}/terminal.json'
            intent=STUDY/f'evidence-v1/{case}-r{rep}/intent.json'
            for p in (term,intent):assert sha(p)==manifest['workspace/'+p.relative_to(ROOT).as_posix()]['sha256']
            t=read(term);order=read(intent)['order']
            assert t['status']=='COMPLETE' and order==list(ARMS[rep:]+ARMS[:rep])
            for entry in t['frames']:
                p=STUDY/'evidence-v1'/entry['result_path'];pin=sha(p)
                assert pin==entry['result_sha256']==manifest['workspace/'+p.relative_to(ROOT).as_posix()]['sha256']
                r=read(p);key=(case,rep,r['arm'],r['step']);assert key not in keys;keys.add(key)
                assert r['status']=='ONLINE_CANDIDATE_RETURNED' and r['case']==case and r['repeat']==rep
                c={k:dec(v) for k,v in r['components_seconds'].items()}
                assert set(c)=={v for b in BUCKETS.values() for v in b} and min(c.values())>=0
                total=sum(c.values());assert abs(total-dec(r['method_seconds']))<dec('1e-12')
                group=(case,r['arm'],rep);totals[group]=totals.get(group,Decimal(0))+total
                bucket=buckets.setdefault(group,{k:Decimal(0) for k in BUCKETS})
                for name,parts in BUCKETS.items():bucket[name]+=sum(c[k] for k in parts)
                assert sum(bucket.values())==totals[group]
                positions[group]=order.index(r['arm'])
                sequences.setdefault(group,[]).append(r['step'])
                ik=(case,r['step']);inputs.setdefault(ik,r['input_sha256']);assert inputs[ik]==r['input_sha256']
                tk=(case,r['arm'],r['step']);traces.setdefault(tk,r['trace_sha256']);assert traces[tk]==r['trace_sha256']
                workload={k:r[k] for k in ('counts','updates','total_H','inverse_calls','neutrality_corrections')}
                counts.setdefault(tk,workload);assert counts[tk]==workload
                source[p.relative_to(ROOT).as_posix()]=pin
    assert len(keys)==2100 and len(inputs)==84 and len(traces)==420
    output=[]
    for case in CASES:
        original=next(c for c in summary['cases'] if c['case']==case)
        steps=read(ROOT/f'matched_projected_controls_20261001_v1/inputs-v1/{case}/INDEX.json')['frames']
        wanted=[f['step'] for f in steps]
        for arm in ARMS:
            for rep in range(5):
                assert sorted(sequences[case,arm,rep])==wanted
                assert abs(totals[case,arm,rep]-dec(original['totals'][arm][rep]))<dec('1e-10')
        medians={a:statistics.median([totals[case,a,r] for r in range(5)]) for a in ARMS}
        baseline=min((a for a in ARMS if a!=FSAI),key=medians.get)
        comparisons=[]
        for other in ARMS:
            if other==FSAI:continue
            for rep in range(5):
                f=buckets[case,FSAI,rep];b=buckets[case,other,rep]
                S=b['solve']-f['solve'];O=sum(v for k,v in f.items() if k!='solve')-sum(v for k,v in b.items() if k!='solve')
                delta=totals[case,FSAI,rep]-totals[case,other,rep]
                differences={k:f[k]-b[k] for k in BUCKETS}
                assert delta==O-S==sum(differences.values())
                comparisons.append(dict(baseline=other,repeat=rep,solve_saving=S,non_solve_offset=O,total_delta=delta,
                    offset_fraction_of_positive_solve_saving=O/S if S>0 else None,differences=differences))
        position=[]
        for arm in ARMS:
            first=[r for r in range(5) if positions[case,arm,r]==0];assert len(first)==1
            r=first[0];later=[v for v in range(5) if v!=r]
            total_first=totals[case,arm,r];total_later=statistics.median([totals[case,arm,v] for v in later])
            common_first=buckets[case,arm,r]['input_order_jacobi']
            common_later=statistics.median([buckets[case,arm,v]['input_order_jacobi'] for v in later])
            position.append(dict(arm=arm,first_repeat=r,first_total=total_first,later_total_median=total_later,
                first_vs_later_total_percent=100*(total_first/total_later-1),first_common=common_first,later_common_median=common_later,
                first_vs_later_common_percent=100*(common_first/common_later-1)))
        work={a:{k:sum(counts[case,a,s][k] for s in wanted) for k in ('updates','total_H','neutrality_corrections')} for a in ARMS}
        output.append(dict(case=case,fastest_median_alternative=baseline,medians=medians,comparisons=comparisons,position=position,work=work))
    return packed(dict(status='COMPLETE_2100_RECORD_DIAGNOSIS',cases=output,record_count=len(keys),unique_frames=len(inputs),
        repeated_trace_and_count_groups=len(traces),buckets=BUCKETS,source_records=source,summary_sha256=sha(STUDY/'SUMMARY.json'),
        manifest_sha256=sha(PUB/'MANIFEST.json'),solver_calls=0,causality_established=False,old_gates_changed=False,
        utc=datetime.now(timezone.utc).isoformat()))
if __name__=='__main__':
    out=calculate();save(HERE/'RESULT.json',out)
    for c in out['cases']:
        rows=[x for x in c['comparisons'] if x['baseline']==c['fastest_median_alternative']]
        print(c['case'],c['fastest_median_alternative'],json.dumps(rows))
        print('POSITION',json.dumps(c['position']))
