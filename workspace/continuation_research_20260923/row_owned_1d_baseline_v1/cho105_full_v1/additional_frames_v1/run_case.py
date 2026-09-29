"""One of nine cold reference-free controls; no reference or auditor import."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import argparse,ast,hashlib,importlib.util,json,re,sys,time,traceback,types
from pathlib import Path
import numpy as np
from scipy import sparse
import prepare,data
HERE=prepare.HERE;need=prepare.need
sys.dont_write_bytecode=True

def plain(v):
    if isinstance(v,np.generic):return v.item()
    if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)):return [plain(x) for x in v]
    return v
def save(path,value):
    with path.open('x') as f:json.dump(plain(value),f,indent=2,allow_nan=False)
def arrays(path,v):
    need(all(isinstance(a,np.ndarray) and not a.dtype.hasobject for a in v.values()),'Typed array capture')
    with path.open('xb') as f:np.savez_compressed(f,**v)
    return dict(arrays_file=path.name,arrays_sha256=prepare.identity(path)['sha256'],array_inventory={k:dict(shape=list(a.shape),dtype=str(a.dtype)) for k,a in v.items()})
def module(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def projected(plan,policy,guard):
    path=prepare.checked(plan['dependencies']['projected_runner']);raw=path.read_text()
    node=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='load')
    scope=dict(need=need,prepare=types.SimpleNamespace(CASES=prepare.POLICIES[:2]),module=module,Path=Path,hashlib=hashlib,types=types)
    exec(compile(ast.get_source_segment(raw,node),str(path)+':load-only','exec'),scope)
    return scope['load'](plan['projected_sources'],policy,guard)
def auxiliary(plan):
    module(prepare.checked(plan['dependencies']['auxiliary_deriver']),'derive')
    return module(prepare.checked(plan['dependencies']['auxiliary_adapter']),'additional_cho_auxiliary')
def inputs(plan,case):
    row=plan['frames'][str(case['frame'])];h=sparse.load_npz(prepare.checked(row['inputs']['h32_csr.npz']))
    need(h.shape==(105,105) and h.nnz==row['nnz'] and h.dtype==np.dtype('f4') and h.has_canonical_format and h.has_sorted_indices,'Entire frozen frame CSR')
    with np.load(prepare.checked(row['inputs']['solver-inputs.npz']),allow_pickle=False) as z:v={k:z[k].copy() for k in z.files}
    with np.load(prepare.checked(row['inputs']['permutation.npz']),allow_pickle=False) as z:need(set(z.files)=={'new_to_old','old_to_new'} and all(np.array_equal(z[k],np.arange(105)) for k in z.files),'Identity atom coordinates')
    need(set(v)=={'chi','B','w'} and all(a.shape==(105,) and a.dtype==np.dtype('f4') for a in v.values()),'Only solver input vectors')
    return h,v

def main(expected,case_id):
    start=time.monotonic();p=prepare.verify(expected);case=next(c for c in prepare.CASES if c['case_id']==case_id)
    out=HERE/'cases'/case_id;out.parent.mkdir(exist_ok=True);out.mkdir(exist_ok=False)
    save(out/'intent.json',dict(plan=prepare.identity(HERE/'plan.json'),case_id=case_id,runner=prepare.identity(__file__),attempts=1))
    result=dict(status='FAIL_ADDITIONAL_CHO_CASE',case_id=case_id,frame=case['frame'],policy=case['policy'],matrix_nnz=p['frames'][str(case['frame'])]['nnz'],
        inputs=p['frames'][str(case['frame'])]['inputs'],scientific_attempts=0,reference_read_by_solver=False,native_execution=False,native_prediction=False,performance_claimed=False,event_receipts=[])
    state={};core=None
    def guard():need(time.monotonic()-start<110,'110s cooperative case bound')
    def emit(kind,label,values,meta):
        need(re.fullmatch('[A-Za-z0-9_-]+',label) is not None and kind in ('prediction','solve','residual','commit','check'),'Safe raw event')
        i=len(result['event_receipts']);stem=f'{i:03d}-{label}';f=out/'events'/(stem+'.npz');spec=arrays(f,values)
        m=out/'events'/(stem+'.json');save(m,dict(index=i,kind=kind,label=label,**spec,metadata=plain(meta)))
        result['event_receipts'].append(dict(index=i,kind=kind,label=label,arrays_file='events/'+f.name,arrays_sha256=spec['arrays_sha256'],metadata_file='events/'+m.name,metadata_sha256=prepare.identity(m)['sha256']));guard()
    try:
        h,v=inputs(p,case);guard()
        if case['policy']=='reliable_auxiliary':
            (out/'events').mkdir();adapter=auxiliary(p);result['scientific_attempts']=1
            solved=adapter.run(h,v,prepare.checked(p['dependencies']['auxiliary_kernel']).read_bytes(),guard,emit,state)
            result.update({n:plain(w) for n,w in solved.items() if n not in ('s','t','q','events')});result['kernel_events']=plain(solved['events'])
        else:
            core=projected(p,case['policy'],guard)
            need(core.ONLINE_TOL==np.float32(5e-7) and core.PERIOD==16 and core.MAXITER==200 and core.U32==np.float32(2**-24),'Unchanged projected gates')
            result['scientific_attempts']=1
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):_,stop,state=core.iterate(h,v['chi'],v['B'],v['w'],'csr',maxiter=200,state=state,guard=guard)
            result.update(status=stop['status'],stop=stop)
        prepare.verify(expected);guard()
    except BaseException as exc:result.update(status='FAIL_ADDITIONAL_CHO_CASE',error=repr(exc),traceback=traceback.format_exc())
    finally:
        if case['policy']=='reliable_auxiliary':
            result['endpoint_arrays']=arrays(out/'endpoint.npz',{k:np.asarray(state[k]).copy() for k in ('s','t','q') if isinstance(state.get(k),np.ndarray)})
            partial={}
            def split(v):
                if isinstance(v,np.ndarray):key='a'+str(len(partial));partial[key]=v;return dict(saved_array=key)
                if isinstance(v,dict):return {k:split(x) for k,x in v.items()}
                if isinstance(v,(list,tuple)):return [split(x) for x in v]
                return plain(v)
            meta=split(state);spec=arrays(out/'partial-state.npz',partial);save(out/'partial-state.json',dict(state=meta,**spec));result['partial_state']=prepare.pin(out/'partial-state.json')
            result['counts']=result.get('counts',state.get('counts',{}))
        else:
            a=core.arrays(state) if core is not None else {};arrays(out/'vectors.npz',a)
            result.update(vectors=prepare.identity(out/'vectors.npz'),counts=dict(state.get('counts',{})),arrays={k:dict(shape=list(v.shape),dtype=str(v.dtype)) for k,v in a.items()},
                steps=state.get('steps',[]),checkpoints=state.get('checkpoints',[]),preconditioners=state.get('preconditioners',[]),endpoint_online=state.get('endpoint_online'),
                fullrow_model_calls=getattr(state.get('op'),'fullrow_model_calls',[]),prospective_reduction_phases=getattr(state.get('op'),'reduction_phases',[]))
        result.update(plan=prepare.identity(HERE/'plan.json'),runner=prepare.identity(__file__),wall_seconds_operational=time.monotonic()-start,independent_saved_audit_required=True)
        save(out/'result.json',result)
    print(json.dumps(dict(status=result['status'],case_id=case_id,counts=result.get('counts')),indent=2))
    return 0 if result['status'] in ('ONLINE_CANDIDATE_RETURNED','FIRST_ACCEPTED') and not result.get('error') else 2
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--plan-sha256',required=True);a.add_argument('--case-id',choices=[c['case_id'] for c in prepare.CASES],required=True);x=a.parse_args();raise SystemExit(main(x.plan_sha256,x.case_id))
