"""Exact represented-operator error enclosures for 150 saved FSAI states."""
import argparse
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
PREDECESSORS={
    'stationary':('charge_check_correction_20260930_v1','e890b72ac3f2a324c9556e50ed5fd3ad8e2d9d8cdeefeae905eefeaaae1f8092'),
    'pcg':('charge_check_pcg_20260930_v1','21d2755e3c7baa67925df1641b12704ca1a51038da037e5c4938f99ce9f84971')}
LIMIT=F(1,1000000)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def value(x):return F(int(x['numerator']),int(x['denominator']))
def encoded(x):return dict(numerator=str(x.numerator),denominator=str(x.denominator),display_float=float(x))
def load(p):
    with np.load(p,allow_pickle=False) as f:return {k:f[k] for k in f.files}
def align(v):
    pairs=[float(x).as_integer_ratio() for x in v]
    p=max((d.bit_length()-1 for _,d in pairs),default=0)
    return [a<<(p-(d.bit_length()-1)) for a,d in pairs],p
def ceilroot(x):
    r=math.isqrt(x);return r if r*r==x else r+1

class ExactOperator:
    def __init__(self,data,indices,indptr,chi):
        self.h,self.ph=align(data);self.col=list(map(int,indices));self.ptr=list(map(int,indptr))
        self.chi,self.pc=align(chi);self.n=len(chi)
    def residual(self,q,t):
        n=self.n;xq,pq=align(q);xt,pt=align(t);px=max(pq,pt)
        x=[(a<<(px-pq))-(b<<(px-pt)) for a,b in zip(xq,xt)]
        pg=max(self.ph+px,self.pc);gradient=[]
        for i in range(n):
            total=sum(self.h[k]*x[self.col[k]] for k in range(self.ptr[i],self.ptr[i+1]))
            gradient.append((total<<(pg-self.ph-px))+(self.chi[i]<<(pg-self.pc)))
        totalg=sum(gradient);rn=[n*g-totalg for g in gradient];rden=n*(1<<pg)
        square=sum(a*a for a in rn);root=ceilroot(square)
        norm=F(root,rden);neutrality=F(sum(x),1<<px)
        tmax=F(max(abs(float(x)) for x in t))
        return norm,neutrality,tmax,dict(residual_square_numerator=str(square),
            residual_square_denominator=str(rden*rden),ceil_root_numerator=str(root),
            residual_denominator=str(rden),neutrality=encoded(neutrality),correction_max=encoded(tmax))

def tests():
    # Exact constrained target for diag(3,4), chi=(1,2) is (1/7,-1/7).
    op=ExactOperator(np.array([3.,4.]),np.array([0,1]),np.array([0,1,2]),np.array([1.,2.]))
    count=0
    for q in ((0.,0.),(.5,-.25),(.125,-.125),(1.,-1.)):
        for t in ((0.,0.),(2**-54,0.),(.25,-.25)):
            rn,s,tm,proof=op.residual(q,t)
            x=[F(a)-F(b) for a,b in zip(q,t)];g=[3*x[0]+1,4*x[1]+2];r=[v-sum(g)/2 for v in g]
            assert rn*rn>=sum(v*v for v in r) and s==sum(x)
            # C=1 and zmax=1 safely exceed exact sqrt(2)/7 and 4/7.
            remainder=rn+abs(s);lo=max(F(0),tm-remainder);hi=tm+remainder
            exact=max(abs(F(q[0])-F(1,7)),abs(F(q[1])+F(1,7)))
            assert lo<=exact<=hi;count+=1
    _,s,_,_=op.residual((1.,-1.),(2**-54,0.));assert s==-F(1,2**54);count+=1
    assert ceilroot(0)==0 and ceilroot(4)==2 and ceilroot(5)==3;count+=1
    return dict(passed=count,exact_rational_small_system=True,subtraction_roundoff_case_preserved=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir()
    start=time.perf_counter();unit=tests();build=HERE/'build-v1';audit=HERE/'audit-v1'
    b=json.loads((build/'result.json').read_text());au=json.loads((audit/'result.json').read_text())
    assert au['status']=='PASS_INDEPENDENT_INTEGER_CONSTANTS_AUDIT' and au['source_result_sha256']==sha(build/'result.json')
    assert json.loads((HERE/'audit-capture-v1/result.json').read_text())['passed']
    assert b['protocol_sha256']==sha(HERE/'PROTOCOL.md')
    for name,pin in PREDECESSORS.values():
        base=ROOT/name;assert sha(base/'SHA256_MANIFEST.json')==pin
        for rel,i in json.loads((base/'SHA256_MANIFEST.json').read_text())['files'].items():assert sha(base/rel)==i['sha256']
    inp=ROOT/'charge_check_correction_20260930_v1/inputs-v1'
    assert sha(inp/'manifest.json')==b['input_manifest_sha256'];meta=json.loads((inp/'manifest.json').read_text())
    out=dict(status='COMPLETE_EXACT_REPRESENTED_CHARGE_ENCLOSURES',script_sha256=sha(Path(__file__)),
        certificate_result_sha256=sha(build/'result.json'),constants_audit_sha256=sha(audit/'result.json'),
        exact_arithmetic_after_constants=True,reference_charge_loads=0,new_solver_runs=0,
        physical_model_certified=False,formal_software_verification=False,publication_ready=False,
        arithmetic_assumptions=b['arithmetic_assumptions'],unit_tests=unit,problems={})
    states=0;exact_h_coefficient_products=0;primary={x:True for x in PREDECESSORS};stress_accepts=0
    for name,m in meta['problems'].items():
        begin=time.perf_counter();assert sha(inp/m['file'])==m['sha256'];v=load(inp/m['file'])
        op=ExactOperator(v['H_data'],v['H_indices'],v['H_indptr'],v['chi'])
        c=b['problems'][name]['constants'];C=value(c['C_upper']);z=value(c['z_upper'])
        assert c==au['problems'][name]['constants'];methods={}
        for method,(dirname,_) in PREDECESSORS.items():
            base=ROOT/dirname/'check-v1';r=json.loads((base/'result.json').read_text());arm=r['problems'][name]['arms']['fsai']
            assert sha(base/arm['trace_file'])==arm['trace_sha256'];trace=load(base/arm['trace_file']);rows=[]
            for i,identity in enumerate(m['ids']):
                q=v['q'][i];synthetic=identity.startswith('synthetic_');records=[]
                for k in range(5):
                    t=trace[f'q{i}_k{k}_t'];norm,s,tm,proof=op.residual(q,t)
                    rem=C*norm+z*abs(s);lower=max(F(0),tm-rem);upper=tm+rem
                    accepted=upper<=LIMIT;violation=lower>LIMIT
                    assert not (accepted and violation)
                    records.append(dict(step=k,charge_error_lower=encoded(lower),charge_error_upper=encoded(upper),
                        remainder_upper=encoded(rem),certified_accept_under_arithmetic_assumptions=accepted,
                        certified_violation_under_arithmetic_assumptions=violation,exact_residual_proof=proof))
                    states+=1;exact_h_coefficient_products+=len(v['H_data']);stress_accepts+=int(synthetic and accepted)
                first=next((x['step'] for x in records if x['certified_accept_under_arithmetic_assumptions']),None)
                first_bad=next((x['step'] for x in records if x['certified_violation_under_arithmetic_assumptions']),None)
                expected=1 if name=='cho105' else (3 if method=='stationary' else 2)
                if not synthetic:primary[method]&=bool(first is not None and first<=expected)
                rows.append(dict(id=identity,kind='constructed_stress_vector' if synthetic else 'saved_native_endpoint',
                    first_certified_accept=first,first_certified_violation=first_bad,records=records))
            methods[method]=dict(rows=rows)
        out['problems'][name]=dict(methods=methods,wall_seconds_not_performance=time.perf_counter()-begin)
        print(name,{method:dict(real_accept=sum(x['first_certified_accept'] is not None for x in v['rows'] if x['kind']=='saved_native_endpoint'),
            stress_violations=sum(x['first_certified_violation'] is not None for x in v['rows'] if x['kind']=='constructed_stress_vector')) for method,v in methods.items()},flush=True)
    assert states==150
    out.update(states_checked=states,exact_H_products=states,exact_H_coefficient_products=exact_h_coefficient_products,
        primary_original_checkpoint_acceptance=primary,stress_certified_accepts=stress_accepts,
        wall_seconds_not_performance=time.perf_counter()-start)
    with (a.output/'result.json').open('x') as f:json.dump(out,f,indent=2,sort_keys=True,allow_nan=False)

if __name__=='__main__':main()
