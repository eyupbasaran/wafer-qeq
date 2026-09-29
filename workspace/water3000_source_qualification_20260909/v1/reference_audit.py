"""Independent local sparse-direct numerical reference for one qualified frame.

This checks the captured source CG result, not chemistry accuracy or SPD.
Thresholds are fixed before execution; source error is measured, not a new gate
that silently changes the official source solve tolerance.
"""
import hashlib
import json
from pathlib import Path
import math
import numpy as np
import scipy
from scipy import sparse
from scipy.sparse.linalg import splu

HERE=Path(__file__).resolve().parent

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

def maxabs(a): return float(np.max(np.abs(a)))

def main():
    source=HERE/'validation-v1'
    validation=json.loads((source/'validation.json').read_text())
    if validation['status']!='PASS_SOURCE_FRAME': raise ValueError('Source qualification must pass first')
    for name in ['source_hessian_csr.npz','source_vectors.npz']:
        if sha(source/name)!=validation['outputs'][name]['sha256']:
            raise ValueError('Qualified input changed '+name)
    out=HERE/'reference-audit-v1'; out.mkdir()
    thresholds={'auxiliary_relative_l2':1e-11,'augmented_relative_l2':1e-11,
                'kkt_scaled_backward_error':1e-12,'charge_crosscheck_max_abs':1e-10,
                'reference_charge_sum_abs':1e-10}
    record={'schema':'water3000-independent-sparse-direct-audit-v1','status':'FAIL',
            'method':'SuperLU FP64 on H for both auxiliary RHS; separate augmented KKT factorization for charge',
            'thresholds':thresholds,'script_sha256':sha(Path(__file__)),
            'numpy':np.__version__,'scipy':scipy.__version__,
            'inputs':{p.name:sha(p) for p in [source/'validation.json',source/'source_hessian_csr.npz',source/'source_vectors.npz']},
            'limitations':['No SPD certificate; successful LU is not a positivity test.',
              'One source initial frame; no equilibrated trajectory, force/energy or chemical accuracy claim.',
              'Source and reference use the same qualified operator; solver comparison does not independently validate that physical model.',
              'Small backward residual alone does not certify forward error without conditioning information.',
              'No device or source performance claim; source charge differences are descriptive at its unchanged native tolerance 1e-6.']}
    with (out/'intent.json').open('x',encoding='utf8') as f: json.dump(record,f,indent=2)
    try:
        h=sparse.load_npz(source/'source_hessian_csr.npz').tocsc()
        with np.load(source/'source_vectors.npz',allow_pickle=False) as z:
            atoms=z['raw_atom_values']; types=z['atom_types']
        n=h.shape[0]; chi=atoms[:,0]; b=atoms[:,6:8]
        factor=splu(h,permc_spec='COLAMD')
        x=factor.solve(b)
        del factor
        tsum=math.fsum(x[:,1])
        if not np.isfinite(x).all() or abs(tsum)<=np.finfo(float).eps*max(1.,math.fsum(abs(x[:,1]))):
            raise ValueError('Nonfinite auxiliary solution or singular neutral-charge denominator')
        u=math.fsum(x[:,0])/tsum
        q_aux=x[:,0]-u*x[:,1]
        ones=sparse.csc_matrix(np.ones((n,1)))
        kkt=sparse.bmat([[h,ones],[ones.T,sparse.csc_matrix((1,1))]],format='csc')
        rhs=np.concatenate((-chi,[0.]))
        factor=splu(kkt,permc_spec='COLAMD')
        solution=factor.solve(rhs)
        del factor
        q,lam=solution[:n],float(solution[n])
        rr=b-h@x
        rel=np.linalg.norm(rr,axis=0)/np.linalg.norm(b,axis=0)
        kr=kkt@solution-rhs
        krel=float(np.linalg.norm(kr)/np.linalg.norm(rhs))
        scale=float(abs(kkt).sum(axis=1).max())*maxabs(solution)+maxabs(rhs)
        backward=maxabs(kr)/scale
        cross=maxabs(q-q_aux); qsum=abs(math.fsum(q))
        gates={'finite':bool(np.isfinite(x).all() and np.isfinite(solution).all()),
           'auxiliary_residual':bool(np.all(rel<=thresholds['auxiliary_relative_l2'])),
           'augmented_residual':krel<=thresholds['augmented_relative_l2'],
           'kkt_backward_error':backward<=thresholds['kkt_scaled_backward_error'],
           'charge_crosscheck':cross<=thresholds['charge_crosscheck_max_abs'],
           'neutrality':qsum<=thresholds['reference_charge_sum_abs']}
        difference=atoms[:,12]-q
        record.update(status='PASS_REFERENCE_AUDIT' if all(gates.values()) else 'FAIL',gates=gates,
            reference_metrics={'auxiliary_relative_l2_s_t_raw':rel.tolist(),
              'augmented_relative_l2':krel,'kkt_scaled_backward_error':backward,
              'charge_aux_vs_augmented_max_abs':cross,'charge_sum_abs':qsum,
              'lambda_augmented':lam,'lambda_from_auxiliary':-u},
            source_difference={'q_max_abs':maxabs(difference),'q_rms':float(np.sqrt(np.mean(difference**2))),
               'q_relative_l2':float(np.linalg.norm(difference)/np.linalg.norm(q)),
               's_max_abs':maxabs(atoms[:,10]-x[:,0]),'t_raw_max_abs':maxabs(atoms[:,11]-x[:,1])},
            reference_charge_by_type={str(int(t)):{'count':int(np.count_nonzero(types==t)),
               'min':float(q[types==t].min()),'max':float(q[types==t].max()),'mean':float(q[types==t].mean())}
               for t in np.unique(types)})
        np.savez_compressed(out/'reference_vectors.npz',s=x[:,0],t_raw=x[:,1],t_wafer=-x[:,1],
                            q_aux=q_aux,q_kkt=q,lambda_kkt=np.array(lam))
        record['outputs']={'reference_vectors.npz':{'sha256':sha(out/'reference_vectors.npz'),
                                                   'size':(out/'reference_vectors.npz').stat().st_size}}
    except Exception as e:
        record.update(status='FAIL',exception={'type':type(e).__name__,'message':str(e)})
    with (out/'reference-audit.json').open('x',encoding='utf8') as f: json.dump(record,f,indent=2,allow_nan=False)
    print(json.dumps(record,indent=2)); return 0 if record['status']=='PASS_REFERENCE_AUDIT' else 2

if __name__=='__main__': raise SystemExit(main())
