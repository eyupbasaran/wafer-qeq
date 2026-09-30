"""Independent Decimal reconstruction from all raw saved timing records."""
import argparse
import datetime as dt
from decimal import Decimal as D, getcontext
import hashlib
import json
from pathlib import Path

getcontext().prec=50
ROOT=Path(__file__).resolve().parent.parent
PIN='2a5847420d663eb249e6d522b94934b8bcb35ad5a90bf895a47d796971518db4'
ARMS=('jacobi-cold','jacobi-cubic','fixed-cold','fixed-cubic','fresh-cold','fresh-cubic')
COLUMNS=('input_load','permutation','jacobi_inverse_setup','factor_conversion','pattern',
         'factor_build','operator_setup','history_predict','solve','history_commit')

def need(v,msg):
    if not v:raise ValueError(msg)
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes(),parse_float=D)
def equal(x,y,eps=D('1e-10')):need(abs(D(x)-D(y))<=eps,'Decimal arithmetic reconciliation')
def median(values):return sorted(values)[1]
def passes(c,b):return all(x<y for x,y in zip(c,b)) and max(c)<min(b) and D(1)-median(c)/median(b)>=D('.1')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir(exist_ok=False)
    source=ROOT/'host_cost_diagnostic_20260930_v1/analysis-v1/result.json'
    need(digest(source)==PIN,'pinned result');result=read(source)
    for rel,pin in result['sources'].items():need(digest(ROOT/rel)==pin,'source '+rel)
    keys={(r['case'],r['repeat'],r['arm'],r['frame']):r for r in result['population']}
    need(len(keys)==len(result['population'])==648,'closed result population')
    checked=0;proofs=[]
    for case,folder,start,end in [('water','fsai_reuse_decision_20260929_v1',997,1017),('cho','fsai_cho_feasibility_20260929_v1',0,16)]:
        totals={};method=D(0);evidence=D(0)
        for repeat in range(3):
            for arm in ARMS:
                counts={col:D(0) for col in COLUMNS};times=[]
                for step in range(start,end):
                    rel=f'{folder}/evidence-v1/r{repeat}/{arm}/frame-{step}/result.json'
                    need(rel in result['sources'],'all expected source paths')
                    raw=read(ROOT/rel);row=keys[case,repeat,arm,step]
                    need(row['source']==rel and set(raw['components_seconds'])==set(COLUMNS),'raw key/schema')
                    need((raw['repeat'],raw['arm'],raw['step'])==(repeat,arm,step),'raw identity')
                    c=raw['components_seconds'];total=sum((c[k] for k in COLUMNS),D(0))
                    equal(total,raw['method_seconds'],D('1e-12'));equal(total,row['method_seconds'],D('1e-12'))
                    groups=dict(input_and_ordering=c['input_load']+c['permutation']+c['jacobi_inverse_setup'],
                                factor_construction=c['factor_conversion']+c['pattern']+c['factor_build'],
                                operator_setup=c['operator_setup'],history=c['history_predict']+c['history_commit'],solve=c['solve'])
                    need(set(groups)==set(row['groups_seconds']),'group schema')
                    for k,v in groups.items():equal(v,row['groups_seconds'][k],D('1e-12'))
                    for k in COLUMNS:counts[k]+=c[k]
                    method+=total;evidence+=raw['evidence_seconds'];times.append(total);checked+=1
                groups=dict(input_and_ordering=counts['input_load']+counts['permutation']+counts['jacobi_inverse_setup'],
                            factor_construction=counts['factor_conversion']+counts['pattern']+counts['factor_build'],
                            operator_setup=counts['operator_setup'],history=counts['history_predict']+counts['history_commit'],solve=counts['solve'])
                totals[repeat,arm]=(sum(times,D(0)),groups)
                chron=next(r for r in result['chronology'] if (r['case'],r['repeat'],r['arm'])==(case,repeat,arm))
                equal(chron['method_seconds'],sum(times,D(0)))
                for k,v in groups.items():equal(v,chron['groups_seconds'][k])
        cvalues=[];bvalues=[];adjusted=[]
        for repeat in range(3):
            ct,c=totals[repeat,'fixed-cubic'];bt,b=totals[repeat,'jacobi-cubic']
            cvalues.append(ct);bvalues.append(bt)
            delta={k:c[k]-b[k] for k in c};S=b['solve']-c['solve'];O=sum(v for k,v in delta.items() if k!='solve')
            row=next(r for r in result['comparisons'] if (r['case'],r['repeat'])==(case,repeat))
            for k,v in delta.items():equal(v,row['component_delta_seconds'][k])
            for k,v in dict(candidate_total_seconds=ct,baseline_total_seconds=bt,solve_saving_seconds=S,
                            extra_nonsolve_seconds=O,total_delta_seconds=ct-bt,paired_saving_fraction=D(1)-ct/bt,
                            nonsolve_offset_fraction=O/S).items():equal(v,row[k])
            equal(ct-bt,O-S)
            adjusted.append(ct-max(D(0),delta['operator_setup']))
            proofs.append(dict(case=case,repeat=repeat,solve_saving_seconds=str(S),nonsolve_offset_fraction=str(O/S),
                               construction_offset_fraction=str(delta['factor_construction']/S),total_delta_seconds=str(ct-bt)))
        campaign=next(r for r in result['campaigns'] if r['case']==case)
        equal(method,campaign['method_seconds']);equal(evidence,campaign['evidence_seconds'])
        equal(campaign['wall_seconds']-method-evidence,campaign['orchestration_residual_seconds'])
        equal(D(1)-median(cvalues)/median(bvalues),campaign['ratio_of_medians_saving_fraction'])
        equal(median([D(1)-c/b for c,b in zip(cvalues,bvalues)]),campaign['median_paired_saving_fraction'])
        need(passes(cvalues,bvalues)==campaign['original_gate']==False,'original gate retained')
        sensitivity=campaign['operator_gap_only_sensitivity']
        for x,y in zip(adjusted,sensitivity['hypothetical_candidate_seconds']):equal(x,y)
        for i in range(3):equal(D(1)-adjusted[i]/bvalues[i],sensitivity['paired_saving_fraction'][i])
        equal(D(1)-median(adjusted)/median(bvalues),sensitivity['ratio_of_medians_saving_fraction'])
        need(passes(adjusted,bvalues)==sensitivity['gate']==False,'hypothetical gate remains false')
        need(not sensitivity['measured'] and not sensitivity['causal'] and not sensitivity['changes_original_gate'],'scenario labels')
    output=dict(status='PASS_INDEPENDENT_DECIMAL_COST_RECONSTRUCTION',utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                source_result_sha256=PIN,records_checked=checked,source_files_hashed=len(result['sources']),
                all_six_component_decompositions_checked=True,both_original_and_sensitivity_gates_fail=True,
                original_numerical_acceptance_rerun=False,independent_clock_measurement=False,causal_explanation_established=False,
                publication_ready=False,proofs=proofs)
    with (a.output/'result.json').open('x',encoding='utf-8') as f:json.dump(output,f,indent=2)
    print(json.dumps(output,indent=2))

if __name__=='__main__':main()
