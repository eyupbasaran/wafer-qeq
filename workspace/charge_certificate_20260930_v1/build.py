"""Build one fixed-scale inverse-defect certificate per frozen represented KKT."""
import argparse
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import platform
import time
from fractions import Fraction
import numpy as np
import scipy
import scipy.linalg as la
import scipy.sparse as sp
from exact_core import D,exact_defect,constants,unpair

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
INPUTS=ROOT/'charge_check_correction_20260930_v1/inputs-v1'
INPUT_PIN='d95ea40c336377fce68fd04798a45e6e5f7b7e1058a81420112f34a69b849589'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,o):
    with p.open('x') as f:json.dump(o,f,indent=2,sort_keys=True,allow_nan=False)

def tests():
    count=0;rng=np.random.default_rng(12345)
    for m in (1,3,17):
        for kind in ('zero','signs','large'):
            if kind=='zero':A=np.zeros((m,m),dtype='i8');B=A.copy()
            else:
                size=(1<<39) if kind=='large' else (1<<25)
                A=rng.integers(-size,size,size=(m,m),dtype='i8')
                B=rng.integers(-size,size,size=(m,m),dtype='i8')
            # Defects may not fit int64 for arbitrary products: use smaller B.
            B=B%(1<<15)
            if kind=='signs':B[:,::2]*=-1
            from exact_core import digit_parts
            aa=digit_parts(A,20);bb=digit_parts(B,20);v=np.zeros((m,m),dtype=object)
            for i in range(2):
                for j in range(2):v+=(aa[i]@bb[j]).astype('i8').astype(object)*(1<<((i+j)*20))
            expected=np.array([[sum(int(A[r,k])*int(B[k,c]) for k in range(m)) for c in range(m)] for r in range(m)],dtype=object)
            assert np.array_equal(v,expected);count+=1
    # Full inner dimension and near-largest digits with both signs.
    A=rng.integers((1<<20)-100,1<<20,size=(4,3001),dtype='i8')
    B=rng.integers((1<<20)-100,1<<20,size=(3001,5),dtype='i8');B[::2]*=-1
    actual=A.astype('f8')@B.astype('f8')
    expected=np.array([[sum(int(A[i,k])*int(B[k,j]) for k in range(3001)) for j in range(5)] for i in range(4)],dtype='i8')
    assert np.array_equal(actual.astype('i8'),expected);count+=1
    # Exact rational inverse of [[2,1],[1,0]] equals [[0,1],[1,-2]].
    K=np.array([[2.,1.],[1.,0.]])
    R=np.array([[0,D],[D,-2*D]],dtype='i8')
    d=exact_defect(np.rint(K*D).astype('i8'),R)
    assert max(map(int,d['row_abs_sums']))==0
    c=constants(K,R,d);assert unpair(c['epsilon'])==0
    assert unpair(c['C_upper'])==0 and unpair(c['z_upper'])==1;count+=1
    K3=np.array([[3.,0.,1.],[0.,4.,1.],[1.,1.,0.]])
    numer=np.array([[1,-1,4],[-1,1,3],[4,3,-12]],dtype='i8')
    R3=np.array([[round(Fraction(int(x)*D,7)) for x in row] for row in numer],dtype='i8')
    c3=constants(K3,R3,exact_defect(np.rint(K3*D).astype('i8'),R3))
    assert unpair(c3['C_upper'])**2>=Fraction(2,49) and unpair(c3['z_upper'])>=Fraction(4,7);count+=1
    # Norm >=1 must never qualify; invalid integer range must fail closed.
    bad=dict(d,row_abs_sums=[str(D*D),str(D*D)])
    try:constants(K,R,bad)
    except AssertionError:count+=1
    else:raise AssertionError('accepted epsilon>=1')
    try:exact_defect(np.full((2,2),1<<41,dtype='i8'),R)
    except AssertionError:count+=1
    else:raise AssertionError('accepted overflowing digit range')
    return dict(passed=count,seed=12345)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();a.output.mkdir()
    start=time.perf_counter();assert sha(INPUTS/'manifest.json')==INPUT_PIN
    meta=json.loads((INPUTS/'manifest.json').read_text());unit=tests();dump(a.output/'unit-tests.json',unit)
    config=io.StringIO()
    with redirect_stdout(config):np.show_config()
    report=dict(status='COMPLETE_INTEGER_DEFECT_CERTIFICATES',protocol_sha256=sha(HERE/'PROTOCOL.md'),
        source_sha256={f:sha(HERE/f) for f in ('build.py','exact_core.py')},input_manifest_sha256=INPUT_PIN,
        reference_loads=0,native_runs=0,publication_ready=False,
        arithmetic_assumptions='Classical conforming IEEE binary64 dot products on guarded integer digits; exact Python integers and rationals; not a BLAS binary proof',
        environment=dict(python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,numpy_config=config.getvalue()),
        unit_tests=unit,problems={})
    for name,m in meta['problems'].items():
        clock=time.perf_counter();file=INPUTS/m['file'];assert sha(file)==m['sha256']
        with np.load(file,allow_pickle=False) as z:
            n=m['n'];H=sp.csr_matrix((z['H_data'].astype('f8'),z['H_indices'],z['H_indptr']),shape=(n,n)).toarray()
        K=np.ones((n+1,n+1));K[:n,:n]=H;K[n,n]=0;assert np.array_equal(K,K.T)
        t=time.perf_counter();R=la.solve(K,np.eye(n+1),assume_a='gen',check_finite=True)
        inverse_seconds=time.perf_counter()-t
        assert np.isfinite(R).all() and np.max(np.abs(R*D))<(1<<39)
        Rint=np.rint(R*D).astype('i8');Kint=np.rint(K*D).astype('i8')
        t=time.perf_counter();defect=exact_defect(Kint,Rint);defect_seconds=time.perf_counter()-t
        t=time.perf_counter();c=constants(K,Rint,defect);norm_seconds=time.perf_counter()-t
        path=a.output/(name+'-inverse-integers.npz')
        with path.open('xb') as f:np.savez_compressed(f,Rint=Rint)
        p=dict(n=n,integer_denominator=str(D),constants=c,defect=defect,
            inverse_file=path.name,inverse_file_sha256=sha(path),input_file_sha256=m['sha256'],
            inverse_build_seconds=inverse_seconds,defect_seconds=defect_seconds,norm_seconds=norm_seconds,
            total_seconds=time.perf_counter()-clock,
            dense_inverse_bytes=R.nbytes,quantized_inverse_bytes=Rint.nbytes,
            named_persistent_dense_bytes=sum(x.nbytes for x in (H,K,R,Kint,Rint)),
            dense_rhs_solves=n+1,complete_inverse_builds=1)
        report['problems'][name]=p
        dump(a.output/(name+'-certificate.json'),p)
        print(name,'epsilon',float(unpair(c['epsilon'])),'C',float(unpair(c['C_upper'])),'z',float(unpair(c['z_upper'])),flush=True)
    report['wall_seconds_not_performance']=time.perf_counter()-start;dump(a.output/'result.json',report)

if __name__=='__main__':main()
