"""Separate raw-ledger reconstruction; does not import the analysis code."""
import json,hashlib,statistics
from decimal import Decimal as D
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'lattice_endpoint_controls_20261001_v1'
def read(p):return json.loads(p.read_bytes(),parse_float=D)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    result=read(HERE/'RESULT.json');records=[]
    for rel,pin in result['source_records'].items():
        p=ROOT/rel;assert digest(p)==pin;records.append(read(p))
    assert len(records)==2100
    assert len({(r['case'],r['arm'],r['repeat'],r['step']) for r in records})==2100
    verified=0
    for case in result['cases']:
        name=case['case'];rows=[r for r in records if r['case']==name]
        arms=tuple(case['medians'])
        total={};groups={}
        for arm in arms:
            for rep in range(5):
                subset=[r for r in rows if r['arm']==arm and r['repeat']==rep]
                assert len(subset)==(20 if name=='water' else 16)
                raw={k:sum(r['components_seconds'][k] for r in subset) for k in subset[0]['components_seconds']}
                assert abs(sum(raw.values())-sum(r['method_seconds'] for r in subset))<D('1e-10')
                total[arm,rep]=sum(raw.values());groups[arm,rep]=raw
            assert D(case['medians'][arm])==statistics.median(total[arm,r] for r in range(5))
        assert case['fastest_median_alternative']==min((a for a in arms if a!='constrained-fsai'),key=lambda a:D(case['medians'][a]))
        for row in case['comparisons']:
            other=row['baseline'];rep=row['repeat'];a=groups['constrained-fsai',rep];b=groups[other,rep]
            solve=b['solve']-a['solve'];delta=total['constrained-fsai',rep]-total[other,rep]
            offset=sum(a.values())-a['solve']-(sum(b.values())-b['solve'])
            assert D(row['solve_saving'])==solve and D(row['total_delta'])==delta and D(row['non_solve_offset'])==offset
            assert delta==offset-solve
            for bucket,parts in result['buckets'].items():assert D(row['differences'][bucket])==sum(a[k]-b[k] for k in parts)
            assert (D(row['offset_fraction_of_positive_solve_saving']) if row['offset_fraction_of_positive_solve_saving'] is not None else None)==(offset/solve if solve>0 else None)
            verified+=1
        for row in case['position']:
            arm=row['arm'];first=row['first_repeat']
            intent=read(STUDY/f'evidence-v1/{name}-r{first}/intent.json');assert intent['order'][0]==arm
            later=[r for r in range(5) if r!=first]
            first_value=total[arm,first];later_value=statistics.median(total[arm,r] for r in later)
            parts=('input_load','permutation','jacobi_inverse_setup')
            common_first=sum(groups[arm,first][k] for k in parts)
            common_later=statistics.median(sum(groups[arm,r][k] for k in parts) for r in later)
            assert D(row['first_total'])==first_value and D(row['later_total_median'])==later_value
            assert D(row['first_common'])==common_first and D(row['later_common_median'])==common_later
            assert D(row['first_vs_later_total_percent'])==100*(first_value/later_value-1)
            assert D(row['first_vs_later_common_percent'])==100*(common_first/common_later-1)
        for arm,v in case['work'].items():
            for key,expected in v.items():
                for rep in range(5):assert sum(r[key] for r in rows if r['arm']==arm and r['repeat']==rep)==expected
    assert verified==100
    out=dict(status='PASS_INDEPENDENT_RAW_DECIMAL_RECONCILIATION',records=2100,paired_decompositions=verified,position_comparisons=25,
             analysis_imported=False,solver_calls=0,result_sha256=digest(HERE/'RESULT.json'))
    with (HERE/'CHECK.json').open('x') as f:json.dump(out,f,indent=2)
    print(json.dumps(out))
if __name__=='__main__':main()
