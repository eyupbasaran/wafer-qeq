"""Qualification only; no performance conclusion from these timings."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[k]='1'
import argparse
from datetime import datetime, timezone
import time
import numpy as np
from scipy import sparse
import builder
from common import HERE, ROOT, OLD, need, sha, save, read, load, case_info, check_freeze

def same(a,b,label):
    if sparse.issparse(a):
        need(a.shape==b.shape,label+' shape')
        for k in ('data','indices','indptr'):same(getattr(a,k),getattr(b,k),label+' '+k)
    else:
        need(a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes(),label+' bytes')

def run(out):
    out.mkdir(); began=time.perf_counter();freeze=check_freeze()
    original=load('original_builder',OLD/'fsai_screen_v1/screen.py')
    def guard():
        need(time.perf_counter()-began<165,'165s qualification boundary')
    original.guard=guard
    tests=[]
    for name,A in [('singleton',np.array([[2.]])),('disconnected',np.diag([2.,3.,4.])),
            ('spd',np.array([[4.,1.,.5],[1.,3.,.25],[.5,.25,2.]])),
            ('permuted',np.array([[2.,.5,.25],[.5,4.,1.],[.25,1.,3.]]))]:
        H=sparse.csr_matrix(A);g=original.mutual_pattern(H,np.arange(len(A))[::-1],31)
        for i,(a,b) in enumerate(zip(original.build_factor(H,g),builder.build_factor(H,g,guard))):same(a,b,name+str(i))
        tests.append(name)
    for name,A in [('indefinite',np.array([[1.,2.],[2.,1.]])),('asymmetric',np.array([[2.,1.],[.5,2.]]))]:
        H=sparse.csr_matrix(A);g=sparse.csr_matrix(np.array([[0,1],[1,0]],dtype=np.int8))
        for f in (original.build_factor,lambda h,g:builder.build_factor(h,g,guard)):
            try:f(H,g)
            except (ValueError,np.linalg.LinAlgError):pass
            else:raise ValueError('Negative fixture not rejected '+name)
        tests.append(name)
    records=[]
    for case in ('water','cho'):
        info=case_info(case)
        with np.load(info['init'],allow_pickle=False) as z:p=z['permutation_new_to_old'].copy()
        for step in info['steps']:
            guard();path=info['inputs']/f'frame-{step}'/'solver-only/h32_csr.npz'
            H=sparse.load_npz(path).astype(np.float64);H=H[p,:][:,p].tocsr();H.sort_indices()
            graph=original.mutual_pattern(H,p,31)
            old=original.build_factor(H,graph);new=builder.build_factor(H,graph,guard)
            for i,(a,b) in enumerate(zip(old,new)):same(a,b,case+str(step)+' '+str(i))
            prior=info['base']/'evidence-v1/r0/fresh-cubic'/f'frame-{step}'/'factor.npz'
            with np.load(prior,allow_pickle=False) as z:
                for key,arr in [('G_data',new[2].data),('G64_data',new[0].data),('G_indices',new[0].indices),
                    ('G_indptr',new[0].indptr),('graph_indices',graph.indices),('graph_indptr',graph.indptr),
                    ('local_solve_error',new[3]),('local_normalization',new[4])]:same(arr,z[key],case+str(step)+' saved '+key)
            records.append(dict(case=case,step=step,input_sha256=sha(path),prior_factor_sha256=sha(prior),
                all_arrays_bit_equal=True,dense_temporary_bytes=8*info['n']**2))
            print(case,step,'BYTE_EQUAL',flush=True)
    check_freeze();guard()
    save(out/'result.json',dict(status='PASS_ALL_36_FACTORS_AND_6_SYNTHETIC_TESTS',records=records,tests=tests,
        source_freeze_sha256=sha(HERE/'FREEZE.json'),reference_reads=0,performance_result=False,
        wall_seconds=time.perf_counter()-began,utc=datetime.now(timezone.utc).isoformat()))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=__import__('pathlib').Path,required=True)
    with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):run(p.parse_args().output)
