"""Lossless common input-container preparation, separate solver and reference files."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS'):os.environ[k]='1'
import argparse,time
import numpy as np
from scipy import sparse
from common import *
START=time.monotonic()
def guard():need(time.monotonic()-START<150,'Input preparation bound')
def packed(p,**arrays):
    with p.open('xb') as f:np.savez_compressed(f,**arrays)
def main(case):
    need(case in CASES,'Prescribed case');out=HERE/'inputs-v1'/case;out.mkdir(parents=True)
    refs=HERE/'references-v1'/case;refs.mkdir(parents=True);frames=[];references=[]
    audit=load('input_reference_water_audit',ROOT/'fsai_reuse_decision_20260929_v1/audit.py');audit.guard=guard
    if case in ('water','cho'):
        info=base.case_info(case);seq=read(info['inputs']/'solver-sequence.json')
        need(sha(info['inputs']/'solver-sequence.json')==read(info['base']/'FREEZE.json')['sequence_sha256'],'Preserved sequence')
        if case=='cho':
            audit=load('input_reference_cho_audit',ROOT/'fsai_cho_feasibility_20260929_v1/audit.py');audit.guard=guard
            audit.REFERENCE_METADATA=read(ROOT/'fsai_cho_feasibility_20260929_v1/reference-v1/result.json')
        with np.load(info['init'],allow_pickle=False) as z:p=z['permutation_new_to_old'].copy();inv=z['permutation_old_to_new'].copy()
        records=seq['frames'];n=info['n'];source_summary=sha(info['inputs']/'solver-sequence.json')
    else:
        source=ROOT/'prospective_chemistry_sources_20261001_v1';val=source/'validation-v1'/case/'RESULT.json';s=read(val)
        need(s['status']=='PASS_SOURCE_TRAJECTORY_AND_SEPARATE_H32_REFERENCE','New source qualification')
        need(read(source/f'validation-capture-{case}-v1/result.json')['passed'],'Bounded source validation')
        n=s['frames'][0]['n'];p=np.arange(n,dtype=np.int64);inv=p.copy();records=s['frames'];source_summary=sha(val)
    need(np.array_equal(inv[p],np.arange(n)),'Fixed valid permutation');packed(out/'geometry.npz',permutation=p,inverse=inv)
    for record in records:
        guard();step=record['step']
        if case in ('water','cho'):
            H,values,qref,rc=audit.load_frame(step,record['manifest_sha256']);chi=values['chi'];source_pin=record['manifest_sha256']
        else:
            path=source/'validation-v1'/case/'inputs'/f'frame-{step:04d}.npz';need(sha(path)==record['input_sha256'],'New source reference binding')
            with np.load(path,allow_pickle=False) as z:H=sparse.csr_matrix(z['H']);chi=z['chi'].copy();qref=z['q_reference'].copy()
            source_pin=sha(path);rc=audit.quality(H,chi.astype(np.float64),qref,qref)
            need(rc['eta']<1e-11 and rc['scaled_neutrality']<1e-11,'Original represented reference')
        need(H.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices and H.shape==(n,n),'Lossless canonical H32')
        need(chi.dtype==np.float32 and chi.shape==(n,) and np.isfinite(chi).all(),'Chi representation')
        name=f'frame-{step}.npz';packed(out/name,data=H.data,indices=H.indices,indptr=H.indptr,shape=np.asarray(H.shape,dtype=np.int64),chi=chi)
        packed(refs/name,q_reference=qref)
        with np.load(out/name,allow_pickle=False) as z:
            need(set(z.files)=={'data','indices','indptr','shape','chi'},'No reference in solver container')
            for key,value in [('data',H.data),('indices',H.indices),('indptr',H.indptr),('chi',chi)]:
                need(z[key].dtype==value.dtype and z[key].tobytes()==value.tobytes(),'Exact '+key+' roundtrip')
        frames.append(dict(step=step,path=(out/name).relative_to(HERE).as_posix(),sha256=sha(out/name),source_identity=source_pin,nnz=int(H.nnz)))
        references.append(dict(step=step,path=(refs/name).relative_to(HERE).as_posix(),sha256=sha(refs/name),source_reference=rc))
    save(out/'INDEX.json',dict(case=case,n=n,frames=frames,geometry_sha256=sha(out/'geometry.npz'),source_summary_sha256=source_summary,
        representation='Exact original-order H32/chi32; CSR NPZ common container. Shared offline lossless format conversion excluded from all method timings; per-arm reads and permutation paid.',reference_arrays_in_solver_inputs=False))
    save(refs/'INDEX.json',dict(case=case,frames=references));guard()
    print('PREPARED_LOSSLESS_SEPARATE_INPUTS',case,len(frames),time.monotonic()-START)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('case',choices=CASES);main(p.parse_args().case)
