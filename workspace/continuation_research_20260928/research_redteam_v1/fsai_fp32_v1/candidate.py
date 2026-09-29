"""Prepared one-pair FP32 experiment. Requires explicit execution flag and freeze."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS',
             'NUMEXPR_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):os.environ[name]='1'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import time
START=time.perf_counter()
import argparse
import importlib.util
import json
from pathlib import Path
import traceback
import numpy as np
import scipy
from scipy import sparse
import ops

HERE=Path(__file__).resolve().parent
ROOT=ops.ROOT
BUNDLE=ROOT/'continuation_research_20260911/warm_start_v1/inputs/evidence-v1/frame-997'
PREVIOUS=HERE.parent/'fsai_screen_v1'
OUT=HERE/'evidence-v1'

class HCap(RuntimeError):pass

def save(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')

def guard():
    if time.perf_counter()-START>150:raise TimeoutError('150-second whole operation allowance')

def run(freeze_sha):
    ops.need(ops.sha(HERE/'FREEZE.json')==freeze_sha,'Caller-pinned source/input freeze')
    freeze=json.loads((HERE/'FREEZE.json').read_bytes())
    for rel,pin in freeze['files'].items():ops.need(ops.sha(ROOT/rel)==pin,'Frozen '+rel)
    OUT.mkdir();save(OUT/'intent.json',dict(freeze=freeze,freeze_sha256=freeze_sha,
       status='ONE_FIXED_FP32_PAIR_STARTED',reference_reads=0,internal_allowance=150,
       python=__import__('sys').version,numpy=np.__version__,scipy=scipy.__version__,
       environment={k:os.environ[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS')}))
    began=time.perf_counter();H32=sparse.load_npz(BUNDLE/'solver-only/h32_csr.npz')
    with np.load(BUNDLE/'solver-only/solver-inputs.npz',allow_pickle=False) as f:
        ops.need(set(f.files)=={'chi','B','w'},'Solver-only vectors')
        original={k:f[k].copy() for k in f.files}
    ops.need(H32.shape==(3000,3000) and H32.dtype==np.float32 and H32.nnz==1259670
       and H32.has_canonical_format and H32.has_sorted_indices and np.isfinite(H32.data).all(),
       'Exact canonical H32')
    ops.need((H32-H32.T).nnz==0,'Exact represented symmetry')
    for x in original.values():ops.need(x.dtype==np.float32 and x.shape==(3000,) and np.isfinite(x).all(),'FP32 input vector')
    ops.need(np.array_equal(original['B'].view('u4'),original['w'].view('u4')) and np.all(original['B']>0),'Frozen Jacobi B=w')
    with np.load(PREVIOUS/'evidence-v1/factors.npz',allow_pickle=False) as f:
        p=f['permutation'].copy();inverse=f['inverse'].copy()
        data=f['G32_data'].copy();indices=f['G_indices'].copy();indptr=f['G_indptr'].copy()
    ops.need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Frozen geometry')
    ops.need(data.dtype==np.float32 and data.size==46397,'Exact stored G32')
    G=sparse.csr_matrix((data,indices,indptr),shape=(3000,3000))
    ops.need(G.has_canonical_format and G.has_sorted_indices,'Frozen canonical G32')
    H=H32[p,:][:,p].tocsr();H.sort_indices()
    chi=original['chi'][p].copy();B=original['B'][p].copy();w=original['w'][p].copy()
    prep_seconds=time.perf_counter()-began
    records=[]
    for kind in ('jacobi','fsai'):
        guard();began=time.perf_counter()
        operator=(ops.QualifiedOps(H,chi,B,w,'kahan_hq') if kind=='jacobi'
                  else ops.FSAIOps(H,chi,B,w,G))
        setup_seconds=time.perf_counter()-began;state={};began=time.perf_counter()
        def bounded():
            guard()
            counts=operator.count
            if sum(v for k,v in counts.items() if k.startswith('H32_'))>=400:
                raise HCap('400 actual H applications reached')
        try:
            q,stop,state=ops.run_with_operator(operator,np.zeros(3000,dtype=np.float32),
                                              maxiter=200,state=state,guard=bounded)
        except (ops.core.NumericalBreakdown,FloatingPointError,HCap) as exc:
            stop=dict(status='H_CAP' if isinstance(exc,HCap) else 'NUMERICAL_BREAKDOWN',error=repr(exc))
            q=state.get('last_q',np.zeros(3000,dtype=np.float32)).copy()
        solve_seconds=time.perf_counter()-began
        packed=ops.core.arrays(state);packed.update(ops.factor_trace(operator));packed['final_q']=q
        with (OUT/(kind+'-trace.npz')).open('xb') as f:np.savez_compressed(f,**packed)
        counts=dict(operator.count);Htotal=sum(v for k,v in counts.items() if k.startswith('H32_'))
        record=dict(kind=kind,stop=stop,counts=counts,total_H=Htotal,
                    updates=counts.get('completed_updates',0),
                    setup_seconds=setup_seconds,solve_seconds=solve_seconds,
                    checkpoints=state.get('checkpoints',[]),steps=state.get('steps',[]),
                    preconditioners=state.get('preconditioners',[]),endpoint_online=state.get('endpoint_online'),
                    trace_sha256=ops.sha(OUT/(kind+'-trace.npz')),reference_reads=0)
        save(OUT/(kind+'-candidate.json'),record);records.append(record)
        print(json.dumps(dict(kind=kind,status=stop['status'],updates=record['updates'],H=Htotal,
                              factor_products=counts.get('factor_products',0))),flush=True)
    save(OUT/'candidates-terminal.json',dict(status='BOTH_ARMS_TERMINAL',reference_reads=0,arms=records))
    # No reference values can enter either arm. Both are now terminal and saved.
    spec=importlib.util.spec_from_file_location('saved_fp64_endpoint_math',PREVIOUS/'screen.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    meta=json.loads((BUNDLE/'result.json').read_bytes());ref=BUNDLE/'reference/reference-vectors.npz'
    ops.need(ops.sha(ref)==meta['outputs']['reference/reference-vectors.npz']['sha256'],'Pinned posthoc reference')
    with np.load(ref,allow_pickle=False) as f:qref=f['q_kkt'].copy()
    H64=H32.astype(np.float64);chi64=original['chi'].astype(np.float64)
    reference_quality=audit.quality(H64,chi64,qref,qref)
    ops.need(reference_quality['eta']<=1e-11 and reference_quality['scaled_neutrality']<=1e-11,'Reference equations')
    for r in records:
        with np.load(OUT/(r['kind']+'-trace.npz'),allow_pickle=False) as f:q=f['final_q'].copy()[inverse]
        r['quality']=audit.quality(H64,chi64,q.astype(np.float64),qref)
        r['accepted']=bool(r['stop']['status']=='ONLINE_CANDIDATE_RETURNED' and r['quality']['joint_pass'])
    base,candidate=records
    candidate['accepted_total_H_gate']=bool(candidate['accepted'] and candidate['total_H']<=12)
    candidate['matched_50percent_H_reduction_gate']=bool(base['accepted'] and candidate['accepted']
                                                       and 2*candidate['total_H']<=base['total_H'])
    candidate['necessary_follow_on_gate']=bool(candidate['accepted_total_H_gate']
                                              and candidate['matched_50percent_H_reduction_gate'])
    prior_stats=json.loads((PREVIOUS/'evidence-v1/factor-stats.json').read_bytes())
    for rel,pin in freeze['files'].items():ops.need(ops.sha(ROOT/rel)==pin,'Final frozen '+rel)
    guard();save(OUT/'result.json',dict(status='COMPLETE_FIXED_FP32_PAIR',arms=records,
        reference_quality=reference_quality,reference_sha256=ops.sha(ref),input_prep_seconds=prep_seconds,
        already_paid_factor_pattern_setup_seconds=prior_stats['pattern_wall_seconds']+prior_stats['factor_wall_seconds'],
        reused_frozen_G32=True,new_factor_constructions=0,extra_factor_products_include_w=True,
        wall_seconds=time.perf_counter()-START,global_SPD_certificate=False,
        native_result=False,native_admission=False,novelty_claim=False,independent_full_recurrence_replay=False,
        prior_FP64_total_H_gate_failed=True))
    print(json.dumps(dict(necessary_follow_on_gate=candidate['necessary_follow_on_gate'],
                         quality={r['kind']:r['quality'] for r in records})),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--execute-water',action='store_true',required=True)
    parser.add_argument('--freeze-sha256',required=True)
    args=parser.parse_args()
    try:
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):run(args.freeze_sha256)
    except BaseException as exc:
        if OUT.exists() and not (OUT/'failure.json').exists():
            save(OUT/'failure.json',dict(error=repr(exc),traceback=traceback.format_exc(),wall_seconds=time.perf_counter()-START))
        raise
