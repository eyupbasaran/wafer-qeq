"""Direct Fraction sparse-product audit of all thirty decisive states."""
import argparse
from fractions import Fraction as Q
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;GATE=Q(1,1000000)
METHODS={'stationary':'charge_check_correction_20260930_v1','pcg':'charge_check_pcg_20260930_v1'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def decode(x):return Q(int(x['numerator']),int(x['denominator']))
def load(p):
    with np.load(p,allow_pickle=False) as f:return {k:f[k] for k in f.files}
def ceilingsqrt(x):
    a=math.isqrt(x);return a+(a*a<x)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);a=parser.parse_args();a.output.mkdir()
    start=time.perf_counter();report=json.loads((HERE/'states-v1/result.json').read_text())
    constants=json.loads((HERE/'audit-v1/result.json').read_text())
    assert report['script_sha256']==sha(HERE/'check_states.py')
    assert report['constants_audit_sha256']==sha(HERE/'audit-v1/result.json')
    assert report['certificate_result_sha256']==sha(HERE/'build-v1/result.json')
    assert json.loads((HERE/'states-capture-v1/result.json').read_text())['passed']
    inputs=ROOT/METHODS['stationary']/'inputs-v1';metadata=json.loads((inputs/'manifest.json').read_text())
    out=dict(status='PASS_DIRECT_FRACTION_DECISION_AUDIT',audit_sha256=sha(Path(__file__)),
        addendum_sha256=sha(HERE/'DECISION_AUDIT_ADDENDUM.md'),state_result_sha256=sha(HERE/'states-v1/result.json'),
        reference_charge_loads=0,independent_raw_state_scope='All thirty first accepting or first violating method-vector decisions, not all 150 raw residuals',problems={})
    algebra=0;direct=0
    for name,meta in metadata['problems'].items():
        begun=time.perf_counter();file=inputs/meta['file'];assert sha(file)==meta['sha256'];v=load(file);n=meta['n']
        # Distinct from the candidate's shared-exponent integer kernel.
        H=[Q(float(x)) for x in v['H_data']];chi=[Q(float(x)) for x in v['chi']]
        ptr=list(map(int,v['H_indptr']));cols=list(map(int,v['H_indices']))
        c=constants['problems'][name]['constants'];C=decode(c['C_upper']);z=decode(c['z_upper']);methods={}
        for method,dirname in METHODS.items():
            old=ROOT/dirname/'check-v1';oldresult=json.loads((old/'result.json').read_text());arm=oldresult['problems'][name]['arms']['fsai']
            assert sha(old/arm['trace_file'])==arm['trace_sha256'];trace=load(old/arm['trace_file']);verified=[]
            rows=report['problems'][name]['methods'][method]['rows'];assert [r['id'] for r in rows]==meta['ids']
            for i,row in enumerate(rows):
                for record in row['records']:
                    p=record['exact_residual_proof'];num=int(p['residual_square_numerator']);den=int(p['residual_square_denominator'])
                    root=ceilingsqrt(num);rd=int(p['residual_denominator'])
                    assert root==int(p['ceil_root_numerator']) and den==rd*rd
                    remainder=C*Q(root,rd)+z*abs(decode(p['neutrality']));tm=decode(p['correction_max'])
                    lower=max(Q(0),tm-remainder);upper=tm+remainder
                    assert lower==decode(record['charge_error_lower']) and upper==decode(record['charge_error_upper'])
                    assert remainder==decode(record['remainder_upper'])
                    assert (upper<=GATE)==record['certified_accept_under_arithmetic_assumptions']
                    assert (lower>GATE)==record['certified_violation_under_arithmetic_assumptions'];algebra+=1
                step=row['first_certified_accept'] if row['kind']=='saved_native_endpoint' else row['first_certified_violation']
                assert step is not None;record=row['records'][step];proof=record['exact_residual_proof']
                q=[Q(float(x)) for x in v['q'][i]];t=[Q(float(x)) for x in trace[f'q{i}_k{step}_t']]
                x=[u-w for u,w in zip(q,t)];gradient=[]
                for j in range(n):
                    gradient.append(sum((H[k]*x[cols[k]] for k in range(ptr[j],ptr[j+1])),Q(0))+chi[j])
                mean=sum(gradient,Q(0))/n;square=sum(((g-mean)**2 for g in gradient),Q(0))
                assert square==Q(int(proof['residual_square_numerator']),int(proof['residual_square_denominator']))
                assert sum(x,Q(0))==decode(proof['neutrality'])
                assert max(map(abs,t))==decode(proof['correction_max'])
                direct+=1;verified.append(dict(id=row['id'],step=step,kind=row['kind'],exact_fraction_residual_match=True))
            methods[method]=verified
        out['problems'][name]=dict(methods=methods,wall_seconds_not_performance=time.perf_counter()-begun)
        print(name,'direct rational decisions verified',flush=True)
    assert algebra==150 and direct==30
    out.update(bound_algebra_states_checked=algebra,raw_decision_states_checked=direct,
        wall_seconds_not_performance=time.perf_counter()-start)
    with (a.output/'result.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True)
if __name__=='__main__':main()
