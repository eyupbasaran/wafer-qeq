"""Saved FP32 state-machine replay. No solver/core/auditor imports or network."""
import os
for _key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS'):
    os.environ[_key] = '1'
import argparse
from collections import Counter
import ctypes
from ctypes import wintypes
import datetime as dt
import hashlib
import json
from pathlib import Path
import time
import traceback
import numpy as np
from scipy import sparse

ROOT = Path(__file__).resolve().parent.parent
ARMS = ('jacobi-cold','jacobi-cubic','fixed-cold','fixed-cubic','fresh-cold','fresh-cubic')
CASES = {
 'water': ('fsai_reuse_decision_20260929_v1',
           'continuation_research_20260911/warm_start_v1/inputs/evidence-v1',
           'continuation_research_20260926/resident_integration_v1/portable-v1/fixture/initialization.npz',
           997, 1017, 'aebe6bae18e20d495d763dc2c9ed8e87d36d6c21e84e9deefbe91280bcaf454c',
           '67923d4018b851189cb41181476b06b31ce8ada32c12a7ede5c7a85d05bd0514'),
 'cho': ('fsai_cho_feasibility_20260929_v1','fsai_cho_feasibility_20260929_v1/inputs',
         'fsai_cho_feasibility_20260929_v1/inputs/initialization.npz', 0, 16,
         'c73e678ec8d35596006a5db6516c796cf69ed0d441590a148a16adbdacdfa65f',
         '0baa24a2ea8dbc7716a62c53fe2aa1a11732c683188598ff7c161a595eb8f9ce')}

def need(ok, label):
    if not bool(ok): raise ValueError(label)

def sha(path):
    with Path(path).open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def arrays(path):
    with np.load(path, allow_pickle=False) as z: return {k:z[k].copy() for k in z.files}

def bits(a, b, label):
    a,b = np.asarray(a),np.asarray(b)
    need(a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes(), 'bits:'+label)

def total(v): return np.sum(np.ascontiguousarray(v, dtype=np.float32), dtype=np.float32)
def mul(a,b): return np.multiply(a,b,dtype=np.float32)
def add(a,b): return np.add(a,b,dtype=np.float32)
def sub(a,b): return np.subtract(a,b,dtype=np.float32)
def div(a,b): return np.divide(np.float32(a),np.float32(b),dtype=np.float32)
def dot(a,b): return total(mul(a,b))
def norm(a): return np.sqrt(dot(a,a),dtype=np.float32)
def project(v, passes=2):
    for _ in range(passes): v=sub(v,div(total(v),len(v)))
    return v

def product(A, vectors, kahan=False):
    """Batch all vectors across rows; explicit column-ordered scalar association."""
    need(A.format=='csr' and A.dtype==np.float32 and A.has_canonical_format and A.has_sorted_indices,'CSR contract')
    vectors=np.asarray(vectors)
    need(vectors.dtype==np.float32 and vectors.ndim==2 and vectors.shape[1]==A.shape[1],'product shape')
    result=np.zeros((len(vectors),A.shape[0]),dtype=np.float32)
    correction=np.zeros_like(result) if kahan else None
    lengths=np.diff(A.indptr)
    for k in range(int(lengths.max(initial=0))):
        rows=np.flatnonzero(lengths>k); positions=A.indptr[rows]+k
        terms=mul(vectors[:,A.indices[positions]],A.data[positions][None,:])
        old=result[:,rows]
        if kahan:
            adjusted=sub(terms,correction[:,rows]); updated=add(old,adjusted)
            correction[:,rows]=sub(sub(updated,old),adjusted)
        else: updated=add(old,terms)
        result[:,rows]=updated
    need(np.isfinite(result).all(),'finite product')
    return result

def prediction(history,n):
    if not history: return np.zeros(n,dtype=np.float32)
    cs=((1,),(2,-1),(3,-3,1),(4,-6,4,-1))[len(history)-1]
    out=mul(np.float32(cs[0]),history[-1])
    for c,q in zip(cs[1:],history[-2::-1]): out=add(out,mul(np.float32(c),q))
    return out

def rss():
    class PMC(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(key,ctypes.c_size_t) for key in ('peak','working','peak_paged','paged','peak_nonpaged','nonpaged','pagefile','peak_pagefile')]
    info=PMC();info.cb=ctypes.sizeof(info)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
    call=ctypes.WinDLL('psapi',use_last_error=True).GetProcessMemoryInfo
    call.argtypes=[wintypes.HANDLE,ctypes.POINTER(PMC),wintypes.DWORD];call.restype=wintypes.BOOL
    if not call(kernel.GetCurrentProcess(),ctypes.byref(info),info.cb):raise ctypes.WinError(ctypes.get_last_error())
    return int(info.working)

def replay_trace(rec,t,H,chi,B,G,q0):
    """Recompute saved H/factor actions, then check all PCG dependency edges."""
    n=H.shape[0]; updates=rec['updates']; counts=Counter(); seen=Counter()
    need(rec['status']=='ONLINE_CANDIDATE_RETURNED' and 0<=updates<=200,'accepted bounded trace')
    for key,value in t.items():
        need(value.dtype.kind!='O','no objects')
        if value.dtype.kind=='f': need(value.dtype==np.float32 and np.isfinite(value).all(),'finite FP32 '+key)
    for key in ('initial_q_input','initial_projected_rhs','initial_r'):
        need(t[key].shape==(1,n),'one initial state '+key)
    def ck(key,value,index=None):
        bits(t[key] if index is None else t[key][index],np.asarray(value),key)
        seen[key]+=1
    ck('q_initial',q0); ck('initial_q_input',q0,0)
    hp=product(H,t.get('step_p',np.empty((0,n),dtype=np.float32)))
    hq=product(H,t['checkpoint_q_after'],kahan=True)
    if updates: ck('step_Hp',hp)
    ck('checkpoint_Hq32',hq)
    counts['H']=len(hp)+len(hq)
    if G is None:
        w=B.copy(); ys=mul(t.get('prec_r',np.empty((0,n),dtype=np.float32)),B)
    else:
        gt=G.T.tocsr();gt.sort_indices()
        mids=product(G,t['factor_input']); outs=product(gt,mids)
        ck('factor_middle',mids);ck('factor_output',outs)
        bits(t['factor_input'][0],np.ones(n,dtype=np.float32),'factor setup input')
        need(list(t['factor_purpose'])==['SETUP_W']+['PRECONDITION']*updates,'factor purposes')
        need(len(outs)==updates+1,'factor census')
        if updates: bits(t['factor_input'][1:],t['prec_r'],'factor inputs')
        w=outs[0];ys=outs[1:];ck('actual_w',w)
        counts['factor_products']=2*len(outs)
    d=total(w); rhs=np.negative(project(chi),dtype=np.float32); den=norm(rhs)
    need(d>0 and den>0,'setup positive')
    ck('d',d);ck('denominator',den);ck('initial_projected_rhs',rhs,0)
    cp_index=0;pre_index=0;beta_index=0;restart_index=0
    def pre(r,origin,step):
        nonlocal pre_index
        j=pre_index;pre_index+=1
        need(rec['preconditioners'][j]==dict(origin=origin,step=step,trace_index=j),'preconditioner metadata')
        ck('prec_r',r,j); y=ys[j];ck('prec_y',y,j)
        z=sub(y,mul(w,div(total(y),d))); rho=dot(r,z)
        ck('prec_z',z,j);ck('prec_rho',rho,j);need(rho>0,'positive rho')
        return z,rho
    def check(q,r,step,reasons,recursive):
        nonlocal cp_index
        j=cp_index;cp_index+=1
        cp=rec['checkpoints'][j]
        need(cp['step']==step and cp['reasons']==reasons and cp['recursive_eta']==recursive,'checkpoint schedule')
        ck('checkpoint_q_before',q,j);ck('checkpoint_r_before',r,j)
        q=project(q);ck('checkpoint_q_after',q,j)
        raw=add(hq[j],chi); fresh=np.negative(project(raw),dtype=np.float32)
        eta=div(norm(fresh),den); s=total(q);l1=total(np.abs(q));xi=div(np.abs(s),l1) if l1 else np.float32(0)
        for name,value in [('g32',raw),('r_fresh32',fresh),('eta32',eta),('charge_sum32',s),('charge_l1_32',l1),('xi32',xi)]:
            ck('checkpoint_'+name,value,j)
        passed=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))
        need(cp['online_candidate']==passed and cp['eta_online']==float(eta) and cp['xi_online']==float(xi),'checkpoint decision')
        need(cp['charge_sum_online']==float(s) and cp['charge_l1_online']==float(l1),'checkpoint charge scalars')
        need(cp['restart']==bool(not passed and step not in (0,200)),'restart flag')
        return q,fresh,passed
    q,r,passed=check(q0.copy(),rhs,0,['INITIAL_PAID_CHECKPOINT'],None)
    ck('initial_r',r,0)
    if not passed: p,rho=pre(r,'INITIAL',0)
    for j in range(updates):
        need(not passed,'no post-return update');step=j+1
        for key,value in [('q_before',q),('r_before',r),('p_candidate',p),('rho',rho)]:ck('step_'+key,value,j)
        p=project(p);ck('step_p',p,j)
        php=dot(p,hp[j]);v=project(hp[j],1);pv=dot(p,v);alpha=div(rho,pv)
        need(php>0 and pv>0,'positive observed curvature')
        for key,value in [('pHp',php),('PHp',v),('pPHp',pv),('alpha',alpha)]:ck('step_'+key,value,j)
        q=add(q,mul(alpha,p));r=project(sub(r,mul(alpha,v)))
        eta=div(norm(r),den)
        for key,value in [('q_after',q),('r_after',r),('recursive_eta',eta)]:ck('step_'+key,value,j)
        why=[]
        if step%16==0: why.append('PERIOD16')
        if eta<=np.float32(5e-7): why.append('RECURSIVE_CANDIDATE')
        if step==200: why.append('CAP')
        if why:
            q,r,passed=check(q,r,step,why,float(eta))
            transition='RETURN_ONLINE_CANDIDATE' if passed else 'RESTART'
            need(passed or step<200,'no unresolved cap in accepted corpus')
            if not passed:
                ck('replacement_r32',r,restart_index);restart_index+=1
                p,rho=pre(r,'RESTART',step)
        else:
            z,newrho=pre(r,'RECURRENCE',step);beta=div(newrho,rho)
            ck('ordinary_rho_next',newrho,beta_index);ck('ordinary_beta',beta,beta_index)
            ck('ordinary_beta_step',np.int64(step),beta_index);beta_index+=1
            p=add(z,mul(beta,p));rho=newrho;transition='BETA'
        need(rec['steps'][j]==dict(step=step,completed=True,transition=transition),'step transition')
    need(passed and len(rec['steps'])==updates and pre_index==len(rec['preconditioners'])==updates,'complete first return')
    need(cp_index==len(rec['checkpoints'])==len(hq),'checkpoint census')
    ck('final_q',q);ck('last_q',q)
    need(rec['total_H']==counts['H']==updates+cp_index,'H accounting')
    need(rec['counts'].get('factor_products',0)==counts['factor_products'],'factor accounting')
    need(rec['counts'].get('restarts',0)==restart_index,'restart accounting')
    need(rec['counts'].get('H32_krylov',0)==updates and rec['counts']['H32_checkpoint']==cp_index,'H purpose accounting')
    need(rec['counts'].get('coefficient_multiplications_krylov',0)==updates*H.nnz and
         rec['counts']['coefficient_multiplications_checkpoint']==cp_index*H.nnz,'H coefficient accounting')
    need(rec['counts']['global_scalar_reductions_fp32']==4+7*cp_index+8*updates+2*pre_index,'logical reduction census')
    for prefix,num in [('step_',updates),('checkpoint_',cp_index),('prec_',pre_index),('ordinary_',beta_index),('replacement_',restart_index)]:
        for key,value in t.items():
            if key.startswith(prefix):need(len(value)==num and seen[key]>0,'full trace coverage '+key)
    externally_bound={'history_incoming','factor_input','factor_purpose'}
    need(set(t)<=set(seen)|externally_bound,'no unreviewed trace fields')
    counts.update(updates=updates,checkpoints=cp_index,restarts=restart_index,beta_transitions=beta_index,trajectories=1)
    return dict(counts)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    need(dt.datetime.now(dt.timezone.utc)<dt.datetime(2026,9,30,4,15,tzinfo=dt.timezone.utc),'45-minute deadline reserve')
    a.output.mkdir(exist_ok=False);start=time.perf_counter();results=[];sources={};error=None;peak=0
    def remember(path,pin=None):
        path=Path(path); value=sha(path)
        if pin:need(value==pin,'source identity '+str(path))
        sources[path.relative_to(ROOT).as_posix()]=value
    def guard():
        nonlocal peak
        need(time.perf_counter()-start<840,'internal audit time bound')
        peak=max(peak,rss());need(peak<2*1024**3,'sampled RSS bound')
    try:
        for name,(study,inputdir,init,first,end,tpin,fpin) in CASES.items():
            folder=ROOT/study;ev=folder/'evidence-v1';inputs=ROOT/inputdir
            remember(ev/'candidates-terminal.json',tpin);remember(folder/'FREEZE.json',fpin)
            terminal=json.loads((ev/'candidates-terminal.json').read_bytes());freeze=json.loads((folder/'FREEZE.json').read_bytes())
            remember(ROOT/init,freeze['files'][init]);p=arrays(ROOT/init)['permutation_new_to_old']
            n=len(p);need(np.array_equal(np.sort(p),np.arange(n)),'permutation')
            records={(x['repeat'],x['arm'],x['step']):x for x in terminal['frames']}
            expected={(r,arm,s) for r in range(3) for arm in ARMS for s in range(first,end)}
            need(set(records)==expected and len(terminal['frames'])==len(expected),'complete closed population')
            histories={arm:[] for arm in ARMS};fixed={}
            for frame in range(first,end):
                guard();bundle=inputs/f'frame-{frame}'/'solver-only'
                manifest=bundle/'manifest.json';rel=manifest.relative_to(ROOT).as_posix();remember(manifest,freeze['files'][rel])
                meta=json.loads(manifest.read_bytes())
                for fn,pin in meta['files'].items():remember(bundle/fn,pin)
                H=sparse.load_npz(bundle/'h32_csr.npz')[p,:][:,p].tocsr();H.sort_indices()
                vals=arrays(bundle/'solver-inputs.npz');chi=vals['chi'][p];B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
                bits(B,vals['B'][p],'Jacobi B');bits(B,vals['w'][p],'Jacobi w')
                for arm in ARMS:
                    guard();saved=[];traces=[];factor_arrays=[]
                    for repeat in range(3):
                        item=records[repeat,arm,frame];path=ev/item['result_path'];remember(path,item['result_sha256']);rec=json.loads(path.read_bytes())
                        need((rec['repeat'],rec['arm'],rec['step'])==(repeat,arm,frame),'record identity')
                        remember(ev/rec['trace_path'],rec['trace_sha256']);t=arrays(ev/rec['trace_path'])
                        factor=None
                        if rec['factor_path']:
                            fp=ev/rec['factor_path'];remember(fp,rec['factor_sha256']);factor=arrays(fp)
                        saved.append(rec);traces.append(t);factor_arrays.append(factor)
                    for repeat in (1,2):
                        need(set(traces[0])==set(traces[repeat]),'repeat trace schema')
                        for key in traces[0]:bits(traces[0][key],traces[repeat][key],'repeat '+key)
                        for key in ('steps','checkpoints','preconditioners','counts','updates','total_H','status'):
                            need(saved[0][key]==saved[repeat][key],'repeat '+key)
                        if factor_arrays[0] is not None:
                            for key in ('G_data','G_indices','G_indptr'):bits(factor_arrays[0][key],factor_arrays[repeat][key],'repeat factor '+key)
                    rec,t,factor=saved[0],traces[0],factor_arrays[0];G=None
                    if factor is not None:
                        G=sparse.csr_matrix((factor['G_data'],factor['G_indices'],factor['G_indptr']),shape=(n,n))
                        if arm.startswith('fixed'):
                            signature=tuple(factor[k].tobytes() for k in ('G_data','G_indices','G_indptr'))
                            if arm not in fixed:fixed[arm]=signature
                            need(fixed[arm]==signature,'fixed factor persistence')
                    history=histories[arm];incoming=np.stack(history) if history else np.empty((0,n),dtype=np.float32)
                    bits(t['history_incoming'],incoming,'history incoming')
                    q0=prediction(history,n) if arm.endswith('cubic') else np.zeros(n,dtype=np.float32)
                    stats=replay_trace(rec,t,H,chi,B,G,q0)
                    if arm.endswith('cubic'):histories[arm]=(history+[t['final_q'].copy()])[-4:]
                    row=dict(case=name,frame=frame,arm=arm,repetitions_array_matched=2,**stats);results.append(row)
                    print(json.dumps(row),flush=True)
            guard()
        for relative,pin in sources.items():
            guard();need(sha(ROOT/relative)==pin,'end-of-audit identity '+relative)
    except BaseException as exc:
        error=dict(error=repr(exc),traceback=traceback.format_exc())
    result=dict(status='PASS_COMPLETE_SAVED_HOST_RECURRENCE' if error is None else 'FAIL_OR_PARTIAL',
        utc=dt.datetime.now(dt.timezone.utc).isoformat(),records=results,sources=sources,error=error,
        arithmetic_trajectories_recomputed=len(results),repetition_trajectories_array_matched=2*len(results),
        wall_seconds=time.perf_counter()-start,peak_sampled_rss_bytes=peak,new_solver_runs=0,native_replay=False,external_replication=False,
        publication_ready=False,scope='Saved host FP32 arithmetic only; unchanged timing and native-fit failures. Same-author independent implementation, shared NumPy primitives. No factor-construction replay or new reference checks.')
    with (a.output/'result.json').open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k not in ('records','sources')}),flush=True)
    return 0 if error is None else 2

if __name__=='__main__':raise SystemExit(main())
