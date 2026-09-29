"""Reconstruct all16 CHO operators; never parse source q/history or make a reference."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
import json
import math
import time
from pathlib import Path
import numpy as np
from scipy import sparse
from common import HERE,ROOT,INPUTS,N,STEPS,need,sha,save
import input_io

DATA=ROOT/'wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1'
RAW=ROOT/'waferqeq-lammps-export/exports'
PINS={'manifest.json':'2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b',
      'arrays.npz':'1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83'}

def run():
    began=time.monotonic()
    def guard():
        need(time.monotonic()-began<90,'90s input preparation cap')
        need(input_io.rss()<2*1024**3,'2GiB RSS cap')
    need(not INPUTS.exists(),'Fresh solver-only input namespace')
    for name,pin in PINS.items():need(sha(DATA/name)==pin,'Pinned archive source '+name)
    manifest=json.loads((DATA/'manifest.json').read_bytes())
    rawframes=manifest['source']['input']['frames']
    need([f['timestep'] for f in rawframes]==list(STEPS),'Exact sixteen ordered source frames')
    # Only these two named arrays are materialized; archive solved q is not read.
    with np.load(DATA/'arrays.npz',allow_pickle=False) as z:
        archive_H=z['hessian'].copy();archive_chi=z['electronegativity'].copy()
    need(archive_H.shape==(16,N,N) and archive_chi.shape==(16,N),'Archive geometry')
    INPUTS.mkdir();frames=[];proof=[];sources={str((DATA/k).relative_to(ROOT)):v for k,v in PINS.items()}
    for step,f in zip(STEPS,rawframes):
        guard();raw=RAW/f['file'];need(raw.parent==RAW and sha(raw)==f['sha256'],'Pinned raw frame')
        sources[raw.relative_to(ROOT).as_posix()]=f['sha256']
        lines=raw.read_text(encoding='utf-8').splitlines()
        need(lines[0]=='WAFERQEQ_QEQ_SYSTEM 1' and f'timestep {step}' in lines and 'n_atoms 105' in lines,'Raw frame schema/extent')
        count=[int(row.split()[1]) for row in lines if row.startswith('n_offdiag_entries ')]
        need(len(count)==1 and 0<count[0]<=N*N,'Finite edge extent')
        ai=lines.index('atoms tag type chi eta gamma x y z b_s b_t s0 t0 s t charge')+1
        ei=lines.index('offdiag tag_i tag_j dx dy dz value')+1
        H=np.zeros((N,N),np.float64);chi=np.empty(N,np.float64);tags=[]
        for row in lines[ai:ai+N]:
            fields=row.split();tag=int(fields[0]);tags.append(tag)
            need(1<=tag<=N,'Atom tag bounds')
            chi[tag-1]=float(fields[2]);H[tag-1,tag-1]=float(fields[3])
            # Deliberately ignore saved b/s/t/history/charge columns.
        need(tags==list(range(1,N+1)),'Original identity atom order')
        for row in lines[ei:ei+count[0]]:
            fields=row.split();i,j=int(fields[0])-1,int(fields[1])-1;value=float(fields[5])
            need(0<=i<N and 0<=j<N and math.isfinite(value),'Finite edge')
            H[i,j]+=value;H[j,i]+=value
        need(np.array_equal(H,archive_H[step]) and np.array_equal(chi,archive_chi[step]),'Raw reconstruction exactly equals archive')
        H32=H.astype(np.float32);chi32=chi.astype(np.float32)
        need(np.isfinite(H32).all() and np.isfinite(chi32).all() and np.array_equal(H32,H32.T) and np.all(H32.diagonal()>0),'Represented operator validity')
        B=np.divide(np.float32(1),H32.diagonal(),dtype=np.float32)
        csr=sparse.csr_matrix(H32);csr.sort_indices()
        out=INPUTS/f'frame-{step}'/'solver-only';out.mkdir(parents=True)
        with (out/'h32_csr.npz').open('xb') as stream:sparse.save_npz(stream,csr,compressed=True)
        with (out/'solver-inputs.npz').open('xb') as stream:np.savez_compressed(stream,chi=chi32,B=B,w=B.copy())
        meta=dict(schema='temporal-fp32-solver-only-v1',case_id=f'CHO105_{step}',files={name:sha(out/name) for name in sorted(input_io.DATA)},n=N,nnz=csr.nnz,vector_names=['chi','B','w'],vector_dtype='float32')
        save(out/'manifest.json',meta);pin=sha(out/'manifest.json');input_io.load_bundle(out,pin,step)
        frames.append(dict(step=step,manifest_sha256=pin));proof.append(dict(step=step,raw_edges=count[0],H_nnz=csr.nnz,raw_equals_archive=True,reciprocal='FP32 divide(1,FP32 diagonal)'))
    with (INPUTS/'initialization.npz').open('xb') as stream:np.savez_compressed(stream,permutation_new_to_old=np.arange(N,dtype=np.int64),permutation_old_to_new=np.arange(N,dtype=np.int64))
    save(INPUTS/'solver-sequence.json',dict(schema='temporal-previous-charge-inputs-v1',frames=frames))
    input_io.load_sequence(INPUTS/'solver-sequence.json',sha(INPUTS/'solver-sequence.json'))
    for rel,pin in sources.items():need(sha(ROOT/rel)==pin,'Preserved input source')
    guard();save(HERE/'INPUT_PREPARATION.json',dict(status='PASS',frames=proof,source_identities=sources,
        sequence_sha256=sha(INPUTS/'solver-sequence.json'),initialization_sha256=sha(INPUTS/'initialization.npz'),
        script_sha256=sha(Path(__file__)),loader_sha256=sha(HERE/'input_io.py'),wall_seconds=time.monotonic()-began,
        reference_generated=False,source_charge_or_history_parsed=False,candidate_executed=False,
        source_archive_named_arrays_read=['hessian','electronegativity'],identity_order=True,independent_holdout=False,
        redistribution_status='local-only-pending-review; no public-data clearance claimed'))
    print(json.dumps(dict(status='PASS',frames=len(frames),seconds=time.monotonic()-began)))

if __name__=='__main__':run()
