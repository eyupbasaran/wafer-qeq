"""Zero-order method-owned warm seeds; no solve or file writes at import."""
import ast,hashlib,importlib.util,sys,types
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;CHO=HERE.parent
PINS={
 'additional_runner':(CHO/'additional_frames_v1/run_case.py','e84422da82251ccdd0c57d5a0be4830bf1fc6e6e2cb69bc47738fdad590e5290'),
 'additional_prepare':(CHO/'additional_frames_v1/prepare.py','6189524cd84116d4427822473faa3ed8f2ba74f0d609b385006327b715097c3e'),
 'aux_adapter':(CHO/'auxiliary_baseline_v1/adapter.py','613b03267b346aee8c9ac72e6851fa3eedcbb476cbe3ae7c36f7b9f101e17254'),
 'aux_derive':(CHO/'auxiliary_baseline_v1/derive.py','0ca7fea0b18caf79a9000a30c3a97c6ab0105e158782b10dba1f51fc92d150ab'),
 'aux_kernel':(CHO/'auxiliary_baseline_v1/candidate-v1/kernel.py','9d08a243cec694b8a520a2d8fdcd93d7dbabbe15d12a75dfb7f05b88d9316531'),
 'residual_derive':(CHO.parent/'constraint_residual_update_host_v1/derive.py','a556ce010de5b479c795ebd5d0c7c90873c1aaa45dd1978718dfddf0c302f22c'),
}
def need(v,label):
 if not bool(v):raise ValueError(label)
def identity(p):
 p=Path(p);need(p.is_file() and not p.is_symlink(),'Regular bound file');b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def load(p,sha,name):
 need(identity(p)['sha256']==sha,'Exact source '+str(p));s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def once(s,a,b):need(s.count(a)==1,'Exact warm adaptation '+a[:60]);return s.replace(a,b,1)
def regular(v):
 need(isinstance(v,np.ndarray) and v.dtype==np.dtype('f4') and v.shape==(105,),'105 FP32 seed words')
 b=v.view('u4')&np.uint32(0x7fffffff);need(np.all((b==0)|((b>=0x00800000)&(b<0x7f800000))),'Finite normal-or-zero seeds');return v

def projected_source(parent_source):
 s=parent_source.decode();s=once(s,'arm, maxiter=MAXITER, state=None, guard=None):','arm, q_initial, maxiter=MAXITER, state=None, guard=None):')
 s=once(s,'    q = np.zeros_like(chi)',"    require(isinstance(q_initial,np.ndarray) and q_initial.dtype==np.float32 and q_initial.shape==chi.shape and np.isfinite(q_initial).all(), 'Explicit previous-owned charge')\n    q = q_initial.copy()\n    op.count['warm_seed_copy_elements'] += len(q)\n    save(state, 'initial_q_input', q)")
 s=once(s,"    save(state, 'initial_r', r)","    save(state, 'initial_projected_rhs', r)")
 s=once(s,'recursive_eta=float(recursive_eta),','recursive_eta=None if recursive_eta is None else float(recursive_eta),')
 old="    if den == 0:\n        q, _, cp = checkpoint(0, ['ZERO_PROJECTED_RHS'], np.float32(0), q, r)\n        status = 'ONLINE_CANDIDATE_RETURNED' if cp['online_candidate'] else 'ZERO_RHS_ONLINE_CHECK_FAIL'\n        return q, dict(status=status, reason='ZERO_PROJECTED_RHS'), state"
 new="""    op.count['initial_paid_checkpoints'] += 1
    q, r, initial_check = checkpoint(0, ['INITIAL_PAID_CHECKPOINT'], None, q, r)
    initial_check['initial_r_before_semantics'] = 'negative two-pass projected chi, used only for denominator setup'
    save(state, 'initial_r', r)
    if initial_check['online_candidate']:
        return q, dict(status='ONLINE_CANDIDATE_RETURNED', reason='INITIAL_FP32_ONLINE_GATE'), state
    if den == 0:
        return q, dict(status='ZERO_RHS_ONLINE_CHECK_FAIL', reason='ZERO_PROJECTED_RHS'), state"""
 s=once(s,old,new);compile(s,'warm_residual_update.py','exec');return s.encode()

def auxiliary_source():
 p,sha=PINS['aux_kernel'];need(identity(p)['sha256']==sha,'Exact auxiliary parent');s=p.read_text()
 old="""            s = np.subtract(np.multiply(F(4),np.add(sh[0],sh[2],dtype=F),dtype=F),
                np.add(np.multiply(F(6),sh[1],dtype=F),sh[3],dtype=F),dtype=F)
            t = np.add(th[2],np.multiply(F(3),np.subtract(th[0],th[1],dtype=F),dtype=F),dtype=F)"""
 s=once(s,old,'            s = sh[0].copy()\n            t = th[0].copy()')
 s=once(s,"            extra['predictor_multiplies'] += 3*n; extra['predictor_add_sub'] += 5*n","            extra['previous_state_seed_copy_elements'] += 2*n")
 compile(s,'warm_auxiliary.py','exec');return s.encode()

def projected(plan,seed,guard=lambda:None):
 regular(seed);old=load(*PINS['additional_runner'],'warm_original_projected_loader')
 core=old.projected(plan,'residual_update',guard)
 # The authenticated old loader established the Ops class and core source pin.
 path=Path(plan['projected_sources']['dependencies']['derive']['path']);sha=plan['projected_sources']['dependencies']['derive']['sha256']
 raw=load(path,sha,'warm_residual_derive').source();source=projected_source(raw)
 node=next(n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name=='iterate')
 exec(compile(ast.Module(body=[node],type_ignores=[]),'warm_residual_iterate','exec'),core.__dict__)
 original=core.iterate
 def iterate(H,chi,B,w,arm,**kwargs):return original(H,chi,B,w,arm,seed.copy(),**kwargs)
 core.iterate=iterate;return core

def auxiliary(plan,s_seed,t_seed,guard=lambda:None):
 regular(s_seed);regular(t_seed);load(*PINS['aux_derive'],'derive');a=load(*PINS['aux_adapter'],'warm_original_auxiliary')
 def run(h,v,kernel_bytes,guard=guard,emit=None,state=None):
  need(hashlib.sha256(kernel_bytes).hexdigest()==PINS['aux_kernel'][1],'Unmodified kernel lineage input')
  k,c,calls=a.build(auxiliary_source(),guard);sh=np.zeros((4,105),dtype='f4');th=sh.copy();sh[0]=s_seed;th[0]=t_seed
  r=k.run_frame(h,v['chi'],v['B'],v['w'],sh,th,c,guard=guard,state=state,emit=emit)
  r.update(fullrow_model_calls=calls,source_association='7x5 owners; local left-fold3; SDK row then column source order',native_prediction=False,reference_read_by_solver=False)
  return r
 return types.SimpleNamespace(run=run)
