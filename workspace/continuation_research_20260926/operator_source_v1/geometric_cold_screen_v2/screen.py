"""One pinned method-input-only geometric cold host screen; no native calls."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import traceback
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
OLD=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/full_p2_host_control_v1/plan.json'
FIXTURE=ROOT/'continuation_research_20260926/operator_harness_v1/fixture-v1'
REDUCE=ROOT/'continuation_research_20260923/resident_compensated_probe_v1/driver_tools/native_reduce_model.py'
REDUCE_SHA='79fbc41a05d262822b69cc5fb6309cd86fd8954b265474c2b2504f6993b38bde'
FIXTURE_SHA='a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b'
FILES=('screen.py','audit.py','test_screen.py','PROTOCOL.md','derive.py')
CASES={'all-neumaier':'all-neumaier','selective':'ordinary-Hp-Neumaier-Hq'}

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular input '+str(path))
    raw=path.read_bytes();need(len(raw)<=128*1024**2,'Bounded input')
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def write(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)

def record_failure(result,exc):
    result.update(status='FAIL_HOST_SCREEN',error=repr(exc),traceback=traceback.format_exc())

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m

def freeze():
    need(not(HERE/'plan.json').exists() and not any((HERE/c).exists() for c in CASES),'Fresh preparation')
    old=json.loads(OLD.read_bytes())
    deps={k:old['core_modules'][k] for k in ('core.py','blocked_model.py','kahan_model.py')}
    deps.update({k:old['dependencies'][k] for k in ('fullrow_model','fp32_primitives','outer_watchdog')})
    deps['native_reduce']=dict(path=str(REDUCE),**identity(REDUCE))
    need(deps['native_reduce']['sha256']==REDUCE_SHA,'Exact reduction model')
    inputs={k:old['inputs'][k] for k in ('h32_csr.npz','solver-inputs.npz')}
    inputs['initialization.npz']=dict(path=str(FIXTURE/'initialization.npz'),**identity(FIXTURE/'initialization.npz'))
    need(inputs['initialization.npz']['sha256']==FIXTURE_SHA,'Exact geometric operator fixture')
    for group in (deps,inputs):
        for key,pin in group.items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Preserved dependency '+key)
    test=json.loads((HERE/'tests-v2/result.json').read_bytes())
    need(test['passed'] and test['known_terminated'] and test['returncode']==0,'Passed synthetic tests')
    plan=dict(schema='geometric3000-cold-native-reduction-host-screen-v2',cases=CASES,
        dependencies=deps,inputs=inputs,local_files={n:identity(HERE/n) for n in FILES},
        tests=identity(HERE/'tests-v2/result.json'),method_inputs_only=True,reference_read_by_candidate=False,
        geometry=[40,25],rows_per_owner=3,n=3000,nnz=1259670,frame=997,
        scientific_attempts_total=2,scientific_attempts_per_case=1,automatic_retry=False,outer_seconds=120,cooperative_seconds=110,
        cold_start=True,reduction='local ((a+b)+c), pinned SDK 40x25 ADD association',
        maxiter=200,period=16,online_residual=5e-7,offline_residual=1e-6,charge_max_abs=1e-6,neutrality=2**-24,
        native_execution=False,native_prediction=False,performance_claimed=False)
    write(HERE/'plan.json',plan);return identity(HERE/'plan.json')

def verify(pin):
    need(identity(HERE/'plan.json')['sha256']==pin,'Explicit frozen plan SHA')
    p=json.loads((HERE/'plan.json').read_bytes())
    need(p['schema']=='geometric3000-cold-native-reduction-host-screen-v2' and p['scientific_attempts_total']==2 and p['scientific_attempts_per_case']==1
         and p['cases']==CASES and p['maxiter']==200 and p['period']==16
         and p['online_residual']==5e-7 and p['neutrality']==2**-24,'One unchanged prospective policy')
    for group in ('dependencies','inputs'):
        for name,item in p[group].items():need(identity(item['path'])=={k:item[k] for k in ('bytes','sha256')},'Pinned '+name)
    for name,item in p['local_files'].items():need(identity(HERE/name)==item,'Pinned local source '+name)
    return p

def regular(value):
    import numpy as np
    a=np.asarray(value,dtype='f4');u=a.view('u4');e=(u>>23)&255
    need(np.all(e!=255) and np.all((e!=0)|((u&0x7fffff)==0)),'Normal/zero FP32 intermediates')
    return value

def make_ops(base,apply,reduce,guard,policy):
    need(policy in CASES.values(),'Fixed prospective arithmetic policy')
    import numpy as np
    class GeometricOps(base):
        def sum32(self,v,purpose):
            guard();regular(v);a=np.asarray(v,dtype='f4').reshape(1000,3)
            local=regular(np.add(regular(np.add(a[:,0],a[:,1],dtype='f4')),a[:,2],dtype='f4'))
            self.count['sum32_'+purpose]+=1;self.count['global_scalar_reductions_fp32']+=1
            return regular(reduce(local))
        def Hproduct(self,v,purpose):
            guard();need(purpose in ('krylov','checkpoint'),'Bounded H purpose');regular(v)
            arm='naive' if policy=='ordinary-Hp-Neumaier-Hq' and purpose=='krylov' else 'neumaier'
            self.count['H32_'+purpose]+=1
            if not hasattr(self,'calls'):self.calls=[]
            rec=dict(index=len(self.calls)+1,purpose=purpose,arm=arm,completed=False);self.calls.append(rec)
            out,counts=apply(self.H,v,arm)
            need(np.array_equal(counts,np.diff(self.H.indptr)) and int(counts.sum())==1259670,'Every coefficient once')
            regular(out);rec.update(completed=True,rows=3000,terms=int(counts.sum()));guard();return out
        def mul(self,a,b,purpose):return regular(super().mul(a,b,purpose))
        def add(self,a,b,purpose):return regular(super().add(a,b,purpose))
        def sub(self,a,b,purpose):return regular(super().sub(a,b,purpose))
        def neg(self,a,purpose):return regular(super().neg(a,purpose))
        def div(self,a,b,purpose):return regular(super().div(a,b,purpose))
        def norm(self,v,purpose):return regular(super().norm(v,purpose))
        def precondition(self,r,d):
            result=super().precondition(r,d)
            for item in result:regular(item)
            return result
    return GeometricOps

def matrix_and_inputs(plan):
    import numpy as np
    from scipy import sparse
    h=sparse.load_npz(plan['inputs']['h32_csr.npz']['path'])
    need(h.format=='csr' and h.dtype==np.dtype('f4') and h.shape==(3000,3000) and h.nnz==1259670
         and h.has_canonical_format and h.has_sorted_indices,'Exact original represented H32')
    with np.load(plan['inputs']['solver-inputs.npz']['path'],allow_pickle=False) as z:
        need(set(z.files)=={'chi','B','w'},'Closed method inputs');v={k:z[k].copy() for k in z.files}
    for a in v.values():need(a.shape==(3000,) and a.dtype==np.dtype('f4'),'FP32 input vector');regular(a)
    need(np.array_equal(v['B'].view('u4'),v['w'].view('u4')) and np.all(v['B']>0),'Frozen positive B=w')
    with np.load(plan['inputs']['initialization.npz']['path'],allow_pickle=False) as z:
        p=z['permutation_new_to_old'].copy();inv=z['permutation_old_to_new'].copy()
        need(p.shape==inv.shape==(3000,) and np.array_equal(np.sort(p),np.arange(3000))
             and np.array_equal(inv[p],np.arange(3000)),'Geometric permutation inverse')
        matrix=h[p,:][:,p].tocsr();matrix.sort_indices()
        values=z['csr_values'];columns=z['csr_columns_global'];rowptr=z['csr_rowptr']
        for owner in range(1000):
            begin,end=map(int,matrix.indptr[[3*owner,3*owner+3]]);n=end-begin
            need(np.array_equal(values[owner,:n].view('u4'),matrix.data[begin:end].view('u4'))
                 and np.array_equal(columns[owner,:n],matrix.indices[begin:end])
                 and np.array_equal(rowptr[owner],matrix.indptr[3*owner:3*owner+4]-begin),'Every owner exact active operator CSR')
    return matrix,{k:a[p].copy() for k,a in v.items()},p,inv

def run(pin,case_id):
    need(case_id in CASES,'Explicit prospective case')
    started=time.monotonic();plan=verify(pin);output=HERE/case_id;output.mkdir()
    write(output/'intent.json',dict(plan=identity(HERE/'plan.json'),attempt=1,automatic_retry=False))
    state={};core=None
    result=dict(status='FAIL_HOST_SCREEN',case_id=case_id,policy=CASES[case_id],scientific_attempts=0,reference_read_by_candidate=False,
        native_execution=False,native_prediction=False,performance_claimed=False,
        fp32_division_and_sqrt='NumPy host; native bitwise equivalence not established')
    def guard():
        if time.monotonic()-started>=110:raise TimeoutError('110-second cooperative bound; no retry')
    try:
        import numpy as np
        for n in ('blocked_model.py','kahan_model.py'):load(plan['dependencies'][n]['path'],n[:-3])
        core=load(plan['dependencies']['core.py']['path'],'geometric_unchanged_core')
        model=load(plan['dependencies']['fullrow_model']['path'],'geometric_fullrow_model')
        red=load(plan['dependencies']['native_reduce']['path'],'geometric_sdk_reduce')
        need(core.MAXITER==200 and core.PERIOD==16 and core.ONLINE_TOL==np.float32(5e-7)
             and core.U32==np.float32(2**-24),'Unchanged recurrence gates')
        matrix,v,p,inverse=matrix_and_inputs(plan);guard()
        core.Ops=make_ops(core.Ops,model.modeled_spmv,red.native_reduce,guard,CASES[case_id])
        result['scientific_attempts']=1
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            _,stop,state=core.iterate(matrix,v['chi'],v['B'],v['w'],'csr',maxiter=200,state=state,guard=guard)
        result.update(status=stop['status'],stop=stop);verify(pin);guard()
    except BaseException as exc:
        record_failure(result,exc)
    finally:
        import numpy as np
        arrays=core.arrays(state) if core is not None else {}
        with (output/'vectors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
        result.update(plan=identity(HERE/'plan.json'),vectors=identity(output/'vectors.npz'),
            counts=dict(state.get('counts',{})),steps=state.get('steps',[]),checkpoints=state.get('checkpoints',[]),
            endpoint_online=state.get('endpoint_online'),H_calls=getattr(state.get('op'),'calls',[]),
            host_wall_seconds_operational=time.monotonic()-started)
        write(output/'result.json',result)
    print(json.dumps({k:result.get(k) for k in ('status','scientific_attempts','counts','endpoint_online','error')},indent=2))
    return 0 if result['status'] in ('ONLINE_CANDIDATE_RETURNED','ITERATION_CAP') else 2

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--freeze',action='store_true');ap.add_argument('--plan-sha256');ap.add_argument('--case-id',choices=tuple(CASES));args=ap.parse_args()
    if args.freeze:print(json.dumps(freeze(),indent=2))
    else:raise SystemExit(run(args.plan_sha256,args.case_id))
