"""Integer arithmetic gate classifications; no BLAS, diagnostic, or reader import."""
import argparse
from fractions import Fraction as F
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np

ANCHOR='31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def zload(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}


def dyadic(values):
    pairs=[float(x).as_integer_ratio() for x in values]
    exponent=max(d.bit_length()-1 for _,d in pairs)
    nums=[n << (exponent-(d.bit_length()-1)) for n,d in pairs]
    return nums,exponent


def ratio_record(x):return {'numerator':str(x.numerator),'denominator':str(x.denominator)}


def exact(data,he,cols,ptr,chi,ce,q,ref):
    qn,qe=dyadic(q); n=len(qn); e=max(he+qe,ce)
    hs=e-he-qe; cs=e-ce
    y=[(sum(data[j]*qn[int(cols[j])] for j in range(int(ptr[i]),int(ptr[i+1]))) << hs)
       +(chi[i] << cs) for i in range(n)]
    sy=sum(y); sc=sum(chi)
    r=[n*yi-sy for yi in y]; c=[n*ci-sc for ci in chi]
    a=sum(ri*ri for ri in r); b=sum(ci*ci for ci in c)
    assert b>0
    eta2=F(a,b)*F(2)**(2*(ce-e))
    total=sum(qn);l1=sum(abs(v) for v in qn)
    neutrality=F(abs(total),l1) if l1 else F(0)
    errors=[abs(F(v,1<<qe)-F.from_float(float(w))) for v,w in zip(qn,ref)]
    err=max(errors)
    residual_pass=eta2<=F.from_float(1e-6)**2
    online_pass=eta2<=F.from_float(5e-7)**2
    neutrality_pass=neutrality<=F(1,2**24)
    charge_pass=err<=F.from_float(1e-6)
    return dict(eta_squared=ratio_record(eta2),charge_error=ratio_record(err),
        neutrality=ratio_record(neutrality),eta_display=math.sqrt(float(eta2)),
        charge_error_display=float(err),neutrality_display=float(neutrality),
        residual_pass=residual_pass,online_residual_pass=online_pass,
        neutrality_pass=neutrality_pass,charge_pass=charge_pass,
        joint_pass=bool(residual_pass and neutrality_pass and charge_pass),
        counterexample=bool(residual_pass and neutrality_pass and not charge_pass),
        online_counterexample=bool(online_pass and neutrality_pass and not charge_pass),
        decimal_gate_agreement=bool(residual_pass==(eta2<=F(1,10**6)**2) and
            online_pass==(eta2<=F(5,10**7)**2) and charge_pass==(err<=F(1,10**6))))


def tests():
    for q in ([.5,-.5],[.25,.125],[2**-30,-2**-30]):
        H=[[2.,.25],[.25,4.]];chi0=[1.,-1.];ref=[.125,-.25]
        data,he=dyadic([2.,.25,.25,4.]);chi,ce=dyadic(chi0)
        got=exact(data,he,[0,1,0,1],[0,2,4],chi,ce,q,ref)
        y=[sum(F.from_float(H[i][j])*F.from_float(q[j]) for j in range(2))+F.from_float(chi0[i]) for i in range(2)]
        mean=sum(y)/2; expected=sum((v-mean)**2 for v in y)/2
        assert got['eta_squared']==ratio_record(expected)
        assert got['charge_error']==ratio_record(max(abs(F.from_float(x)-F.from_float(y)) for x,y in zip(q,ref)))
    return 3


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--bundle',type=Path,required=True)
    ap.add_argument('--diagnostic',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();a.output.mkdir();start=time.perf_counter()
    assert sha(a.bundle/'MANIFEST.json')==ANCHOR
    m=json.loads((a.bundle/'MANIFEST.json').read_text())
    for path,identity in m['files'].items():
        f=a.bundle/path;assert sha(f)==identity['sha256'] and f.stat().st_size==identity['bytes']
    d=json.loads((a.diagnostic/'result.json').read_text())
    result=dict(status='PASS_EXACT_REPRESENTED_GATE_CHECK',tests=tests(),problems={},
                protocol_sha256=sha(Path(__file__).with_name('EXACT_GATE_PROTOCOL.md')),
                script_sha256=sha(Path(__file__)),diagnostic_sha256=sha(a.diagnostic/'result.json'),
                source_manifest_sha256=ANCHOR,exact_reference_solution_certified=False,
                inverse_bound_certified=False,synthetic_vectors_are_solver_results=False)
    for name in ('cho105','water3000'):
        p=m['problems'][name];refs=zload(a.bundle/p['reference']);ref=refs['q_reference'];n=len(ref)
        if name=='cho105':
            h=refs['H32'];ii,jj=np.nonzero(h);values=h[ii,jj];cols=jj
            ptr=np.r_[0,np.cumsum(np.bincount(ii,minlength=n))];chi0=refs['chi32']
        else:
            h=zload(a.bundle/p['matrix']);values=h['data'];cols=h['indices'];ptr=h['indptr']
            chi0=zload(a.bundle/p['inputs'])['chi']
        data,he=dyadic(values);chi,ce=dyadic(chi0)
        path=a.diagnostic/(name+'-vectors.npz')
        assert sha(path)==d['problems'][name]['vector_file_sha256']
        vectors=zload(path); rows=[]
        for row in d['problems'][name]['rows']:
            q=vectors[row['id']]; g=exact(data,he,cols,ptr,chi,ce,q,ref)
            assert g['counterexample']==row['residual_neutrality_counterexample']
            assert g['joint_pass']==row['endpoint']['endpoint_joint_pass']
            assert g['online_residual_pass']==row['online_residual_gate_pass']
            assert g['decimal_gate_agreement']
            assert math.isclose(g['eta_display'],row['endpoint']['true_projected_relative_residual'],rel_tol=1e-7,abs_tol=1e-14)
            rows.append(dict(id=row['id'],kind=row['kind'],**g))
        result['problems'][name]=dict(n=n,vectors=rows)
        print(name,'exact vectors',len(rows),'counterexamples',sum(r['counterexample'] for r in rows),flush=True)
    assert sum(len(p['vectors']) for p in result['problems'].values())==15
    result['wall_seconds_not_performance']=time.perf_counter()-start
    with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
    print(result['status'],flush=True)


if __name__=='__main__':main()
