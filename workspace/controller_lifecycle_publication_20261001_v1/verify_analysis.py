"""Post-terminal independent Fraction reconstruction of all reported paired deltas."""
import json,hashlib
from fractions import Fraction
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;STUDY=ROOT/'controller_lifecycle_intervention_20261001_v1'
def read(p):return json.loads(p.read_bytes())
def med(xs):
    xs=sorted(xs);n=len(xs);return xs[n//2] if n%2 else (xs[n//2-1]+xs[n//2])/2
def pin(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    summary=read(STUDY/'SUMMARY.json');assert summary['status']=='PASS_ALL3600_ENDPOINTS_AND_LIFECYCLE_AUDITS'
    ledger=read(STUDY/'LEDGER_CHECK.json');assert ledger['status']=='PASS_ALL3600_INTEGER_COST_AND_LIFETIME_LEDGERS'
    results={};sources={};compared=0
    for case in ('water','AuO'):
        pairs=[];telemetry={p:dict(retained_returns=0,returns=0,gc_events=0,gc_wall_ns=0,gc_excluded_from_method_aggregate_ns=0,sampled_rss_bytes=[],terminal_cleanup_ns=[]) for p in ('legacy','release')}
        for rep in range(10):
            terms={};caps={}
            for policy in ('legacy','release'):
                base=STUDY/policy/f'evidence-v1/{case}-r{rep}';tp=base/'terminal.json';t=read(tp);terms[policy]=t;sources[str(tp.relative_to(ROOT))]=pin(tp)
                cp=STUDY/policy/f'capture-{case}-r{rep}/result.json';caps[policy]=read(cp);assert caps[policy]['known_terminated'] and caps[policy]['passed']
                tel=read(base/'telemetry.json');assert pin(base/'telemetry.json')==t['telemetry_sha256'];d=telemetry[policy]
                for e in t['frames']:
                    rp=STUDY/policy/'evidence-v1'/e['result_path'];assert pin(rp)==e['result_sha256'];r=read(rp)
                    d['returns']+=1;d['retained_returns']+=int(any(r['lifetime_after_release'].values()))
                d['gc_events']+=len(tel['gc_events']);d['gc_wall_ns']+=sum(e['wall_ns'] for e in tel['gc_events'])
                d['gc_excluded_from_method_aggregate_ns']+=sum(e['wall_ns'] for e in tel['gc_events'] if e['scope'] in ('evidence','orchestration'))
                d['sampled_rss_bytes'].append(t['peak_sampled_rss_bytes']);d['terminal_cleanup_ns'].append(t['terminal_cleanup_wall_ns'])
            b=terms['legacy'];r=terms['release'];old=summary['paired_diagnostics'][case]['pairs'][rep]
            saving=Fraction(b['complete_paid_wall_ns']-r['complete_paid_wall_ns'],b['complete_paid_wall_ns'])
            whole=Fraction(b['shard_wall_ns']-r['shard_wall_ns'],b['shard_wall_ns'])
            cpu=Fraction(b['shard_cpu_ns']-r['shard_cpu_ns'],b['shard_cpu_ns'])
            assert abs(float(saving)-old['paid_saving_fraction'])<1e-14 and abs(float(whole)-old['shard_saving_fraction'])<1e-14
            supervisor=1-Fraction(str(caps['release']['wall_seconds']))/Fraction(str(caps['legacy']['wall_seconds']))
            pairs.append(dict(repeat=rep,method_aggregate_saving=float(saving),whole_shard_wall_saving=float(whole),whole_shard_cpu_saving=float(cpu),supervisor_wall_saving=float(supervisor)))
            compared+=2
        distributions={k:dict(values=[r[k] for r in pairs],median=med([r[k] for r in pairs]),minimum=min(r[k] for r in pairs),maximum=max(r[k] for r in pairs),positive_pairs=sum(r[k]>0 for r in pairs)) for k in ('method_aggregate_saving','whole_shard_wall_saving','whole_shard_cpu_saving','supervisor_wall_saving')}
        for policy in ('legacy','release'):
            for arm,values in summary['position_diagnostics'][case][policy].items():
                first=[];later=[]
                for s in ledger['shards']:
                    if s['policy']!=policy or s['case']!=case:continue
                    d=s['method_diagnostics'][arm];(first if d['position']==0 else later).append(Fraction(d['wall_ns']))
                assert len(first)==2 and len(later)==8
                assert abs(float(med(first)/med(later)-1)-values['first_vs_later_median_fraction'])<1e-14
                compared+=1
        results[case]=dict(pairs=pairs,distributions=distributions,telemetry=telemetry)
    with (HERE/'ANALYSIS_CHECK.json').open('x',encoding='utf8') as f:json.dump(dict(status='PASS_INDEPENDENT_PAIRED_AND_POSITION_ARITHMETIC',checked_comparisons=compared,results=results,sources=sources,
        primary_scope_addendum_sha256=pin(STUDY/'COST_SCOPE_ADDENDUM.json'),interpretation='Descriptive fixed-order paired intervention on exposed cases; no algorithm superiority test, historical causal proof or statistical inference.'),f,indent=2)
    print('ANALYSIS_CHECK_PASS',compared)
if __name__=='__main__':main()
