"""Independent calculation path; imports neither diagnostic nor frozen reader."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import time
import numpy as np
import scipy.linalg as sla
import scipy.sparse as sparse

PIN='31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def loadz(p):
    with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}


def residual(H,chi,q):
    y=[]
    for row in range(len(q)):
        lo,hi=H.indptr[row:row+2]
        y.append(math.fsum(float(H.data[j])*float(q[H.indices[j]]) for j in range(lo,hi))+float(chi[row]))
    avg=math.fsum(y)/len(y)
    return np.array([v-avg for v in y])


def l2(x):return math.sqrt(math.fsum(float(v)**2 for v in x))


def metrics(H,chi,q,ref):
    r=residual(H,chi,q)
    mean=math.fsum(map(float,chi))/len(chi)
    den=l2([float(x)-mean for x in chi])
    eta=l2(r)/den
    err=max(abs(float(x)-float(y)) for x,y in zip(q,ref))
    s=math.fsum(map(float,q)); l1=math.fsum(abs(float(x)) for x in q)
    xi=abs(s)/l1 if l1 else 0.
    return dict(eta=eta,max_charge_error=err,neutrality=xi,sum=s,denominator=den,
                counterexample=bool(eta<=1e-6 and xi<=2**-24 and err>1e-6),
                online_counterexample=bool(eta<=5e-7 and xi<=2**-24 and err>1e-6))


def formula_tests():
    # Analytic constrained inverse, rather than the diagnostic's factorization.
    H=np.diag([2.,4.]); L=np.array([[1.,-1.],[-1.,1.]])/6
    z=np.array([2.,1.])/3; ref=np.array([-1.,1.])/3; chi=np.array([1.,-1.])
    for e in (np.array([1.,-1.]),np.array([.7,.2]),np.array([0.,0.])):
        q=ref+e; r=H@q+chi; r-=np.mean(r); s=sum(q)
        assert np.allclose(L@r+z*s,e,rtol=0,atol=1e-15)
        assert max(abs(e))<=math.sqrt(2)/6*l2(r)+max(abs(z))*abs(s)+1e-15
    assert np.allclose(L@np.ones(2),0)
    # A zero operator has no invertible neutral KKT problem: reject explicitly.
    singular=np.array([[0.,0.,1.],[0.,0.,1.],[1.,1.,0.]])
    try:sla.solve(singular,np.eye(3))
    except np.linalg.LinAlgError:pass
    else:raise AssertionError('Singular problem should fail')
    return 5


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--bundle',type=Path,required=True)
    ap.add_argument('--diagnostic',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args(); a.output.mkdir(); start=time.perf_counter()
    assert sha(a.bundle/'MANIFEST.json')==PIN
    manifest=json.loads((a.bundle/'MANIFEST.json').read_text())
    for p,record in manifest['files'].items():
        f=a.bundle/p
        assert f.stat().st_size==record['bytes'] and sha(f)==record['sha256']
    report=json.loads((a.diagnostic/'result.json').read_text())
    assert report['source_manifest_sha256']==PIN
    assert report['protocol_sha256']==sha(Path(__file__).with_name('PROTOCOL.md'))
    assert report['script_sha256']==sha(Path(__file__).with_name('diagnose.py'))
    result={'status':'PASS_INDEPENDENT_LOCAL_DIAGNOSTIC_AUDIT','certified_bound':False,
            'external_replication':False,'formula_tests':formula_tests(),
            'audit_script_sha256':sha(Path(__file__)),'diagnostic_sha256':sha(a.diagnostic/'result.json'),
            'problems':{}}
    actual_count=synthetic_count=0
    for name in ('cho105','water3000'):
        paths=manifest['problems'][name]
        refz=loadz(a.bundle/paths['reference']); ref=refz['q_reference']
        if name=='cho105':
            H=sparse.csr_matrix(refz['H32'].astype('f8')); chi=refz['chi32'].astype('f8')
            inv=np.arange(len(ref))
        else:
            mz=loadz(a.bundle/paths['matrix'])
            H=sparse.csr_matrix((mz['data'].astype('f8'),mz['indices'],mz['indptr']),shape=tuple(mz['shape']))
            chi=loadz(a.bundle/paths['inputs'])['chi'].astype('f8')
            inv=loadz(a.bundle/paths['fixture'])['permutation_old_to_new']
        n=len(ref); assert H.shape==(n,n) and (H-H.T).nnz==0
        prior=report['problems'][name]
        vecfile=a.diagnostic/(name+'-vectors.npz')
        assert sha(vecfile)==prior['vector_file_sha256']
        vectors=loadz(vecfile)
        assert np.array_equal(ref,vectors['q_reference'])
        # General pivoted LU differs from the first script's symmetric solver.
        K=np.empty((n+1,n+1));K[:n,:n]=H.toarray();K[n,:n]=K[:n,n]=1.;K[n,n]=0.
        t=time.perf_counter(); inverse=sla.solve(K,np.eye(n+1),assume_a='gen')
        inversion_seconds=time.perf_counter()-t
        L=inverse[:n,:n]; z=inverse[:n,n]
        rownorm=np.sqrt(np.sum(L**2,axis=1)); C=float(max(rownorm))
        assert math.isclose(C,prior['C_2_to_inf'],rel_tol=1e-11)
        assert np.allclose(rownorm,vectors['C_rows'],rtol=1e-11,atol=1e-13)
        assert np.allclose(z,vectors['z'],rtol=1e-11,atol=1e-13)
        assert int(np.argmax(rownorm))==prior['max_sensitivity_row_original_index']
        v=vectors['stress_residual_direction']; direction=vectors['stress_charge_direction']
        assert abs(l2(v)-1)<1e-13 and abs(math.fsum(map(float,v)))<1e-12
        assert np.max(np.abs(L@v-direction))<1e-11
        boundref=metrics(H,chi,ref,ref); assert boundref['eta']<1e-11
        checked=[]
        for row in prior['rows']:
            label=row['id']; q=vectors[label]
            assert q.shape==(n,) and q.dtype==np.float64 and np.isfinite(q).all()
            if row['kind']=='actual_native_endpoint':
                case=next(c for c in manifest['cases'] if c['id']==label)
                raw=loadz(a.bundle/case['raw']['pilot_vectors'])
                shape=(case['height'],case['width'],12)
                decoded=raw['wire_u32'].reshape(shape,order='F')
                assert np.array_equal(decoded,raw['values'])
                expected=decoded.reshape(-1,12)[:,:3].copy().view(np.float32).reshape(n)[inv].astype('f8')
                assert np.array_equal(q,expected)
                actual_count+=1
            else:
                assert row['kind']=='constructed_not_solver_iterate'
                target=row['target_relative_residual']; assert target in (9e-7,4.5e-7)
                expected=ref+direction*(row['endpoint']['normalization_Pchi_norm']*target)
                if row['precision']=='fp32':expected=expected.astype('f4').astype('f8')
                else:assert row['precision']=='fp64'
                assert np.array_equal(q,expected)
                synthetic_count+=1
            m=metrics(H,chi,q,ref)
            for our,their in [('eta','true_projected_relative_residual'),('max_charge_error','charge_max_abs_error'),
                               ('neutrality','scaled_neutrality'),('sum','charge_sum'),('denominator','normalization_Pchi_norm')]:
                assert math.isclose(m[our],row['endpoint'][their],rel_tol=1e-12,abs_tol=1e-16)
            assert m['counterexample']==row['residual_neutrality_counterexample']
            if row['kind']=='actual_native_endpoint':
                assert m['eta']<=1e-6 and m['max_charge_error']<=1e-6 and m['neutrality']<=2**-24
            recomputed_bound=C*l2(residual(H,chi,q))+max(abs(z))*abs(m['sum'])
            assert math.isclose(recomputed_bound,row['estimated_charge_bound'],rel_tol=1e-10,abs_tol=1e-15)
            checked.append(dict(id=label,kind=row['kind'],**m))
        assert len(checked)==(10 if name=='cho105' else 5)
        result['problems'][name]=dict(n=n,C=C,LU_seconds_not_solver_speed=inversion_seconds,
                                     vectors=checked,reference=boundref)
    assert actual_count==7 and synthetic_count==8
    result.update(actual_endpoints_checked=actual_count,synthetic_vectors_checked=synthetic_count,
                  wall_seconds_not_performance=time.perf_counter()-start)
    with (a.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
