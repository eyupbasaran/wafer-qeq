"""Saved-result audit only. Never imports or executes the candidate solver."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import time
import zipfile
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
BASE=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
AUDITOR_SHA='0cb71b84c63f840d5e08c9b86eb22ea6f9de01985237e9638e2a32ed6f268085'
REFERENCE_SHA='c4982c3643fa4061200017bdbf6db91b1015471e859d7a692711acef0fcba8e9'
REFERENCE_AUDIT_SHA='8b5fa6e2f5edfaf978629ac9f2a427ce9aec45a7f8b7d73a9af29c6203178ad6'
PLAN_SHA='5ceda552b77c96167a8f37d5b05f037df4ae8fba90bf9b3ee8de4b1696539039'
BASE_RESULT_SHA='4f8133cde293e9eb93ddc13b42bdbdff8d052c2d2d1b799484c75d1fe58b68ab'
BASE_AUDIT_SHA='f2dd79ca9d7baa55d0f5d44a52bbeb577a1e10e5043b63b0be88225aaf5c9bfc'
ONLINE=np.float32(5e-7);XI=np.float32(2**-24)
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def original_auditor():
    path=BASE/'audit_control.py';need(identity(path)['sha256']==AUDITOR_SHA,'Pinned original independent auditor')
    spec=importlib.util.spec_from_file_location('original_saved_endpoint_auditor',path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def archive(path):
    with zipfile.ZipFile(path) as z:
        need(len(z.infolist())<=64 and len(z.namelist())==len(set(z.namelist())),'Bounded unique trace keys')
        need(sum(i.file_size for i in z.infolist())<=128*1024**2,'Bounded decoded trace')
    with np.load(path,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
def same(actual,expected,label):
    actual=np.asarray(actual);expected=np.asarray(expected,dtype=np.float32)
    need(actual.dtype==np.dtype('f4') and actual.shape==expected.shape and actual.tobytes()==expected.tobytes(),'FP32 bits: '+label)
def add(a,b):return np.add(a,b,dtype=np.float32)
def sub(a,b):return np.subtract(a,b,dtype=np.float32)
def mul(a,b):return np.multiply(a,b,dtype=np.float32)
def div(a,b):return np.divide(np.float32(a),np.float32(b),dtype=np.float32)
def total(v):return np.sum(np.ascontiguousarray(v,dtype=np.float32),dtype=np.float32)
def dot(a,b):return total(mul(a,b))
def norm(v):return np.sqrt(dot(v,v),dtype=np.float32)
def project(v,passes):
    v=np.asarray(v,dtype=np.float32).copy()
    for _ in range(passes):v=sub(v,div(total(v),len(v)))
    return v
def count_ledger(result):
    counts=result['counts'];steps=result['steps'];checks=result['checkpoints'];prec=result['preconditioners']
    k=counts['completed_updates'];c=len(checks)
    need(type(k) is int and 0<k<=200 and k==len(steps)==counts['H32_krylov'],'Complete Krylov updates')
    need([s['step'] for s in steps]==list(range(1,k+1)) and all(s['completed'] is True for s in steps),'Consecutive complete steps')
    need(c==counts['H32_checkpoint'] and c>0 and checks[0]['step']>0,'Paid checks only after updates')
    need([x['step'] for x in checks]==[s['step'] for s in steps if s['transition']!='BETA'],'Every checkpoint transition')
    need(steps[-1]['transition']=='RETURN_ONLINE_CANDIDATE' and checks[-1]['step']==k,'First online return terminates')
    need(sum(x['restart'] for x in checks)==counts.get('restarts',0)==c-1,'Restart accounting')
    need(len(prec)==k and prec[0]['origin']=='INITIAL' and prec[0]['step']==0,'One constrained action per completed update')
    expected={'projection_initial':2,'recursive_denominator':1,'constraint_setup':1,'constraint':k,'rho':k,
        'projection_search':k,'pHp':k,'projection_operator':k,'pPHp':k,'projection_residual':k,'recursive_norm':k,
        'projection_charge_checkpoint':2*c,'projection_replacement':2*c,'online_norm':c,'online_charge':c,'online_abs_charge':c}
    sums={n[6:]:v for n,v in counts.items() if n.startswith('sum32_')}
    need(sums==expected,'Exact per-purpose logical scalar reduction counts')
    expected_total=sum(expected.values());need(expected_total==8*k+4+7*c,'Derived successful-path reduction formula')
    need(counts['global_scalar_reductions_fp32']==expected_total,'Recorded literal reduction total')
    for purpose,value in [('initial',2),('search',k),('operator',k),('residual',k),('charge_checkpoint',2*c),('replacement',2*c)]:
        need(counts['projection32_'+purpose]==value,'Projection-pass ledger '+purpose)
    return dict(updates=k,checkpoints=c,restarts=c-1,total_H=k+c,logical_scalar_reductions=expected_total,
        formula='8*completed_updates + 4 + 7*checkpoints',per_purpose_sums=expected)

def replay(result,t,chi,B,w):
    """Replay vector/scalar recurrence using saved Hp/Hq, not recomputed products."""
    ledger=count_ledger(result);k=ledger['updates'];n=len(chi)
    c=ledger['checkpoints'];ordinary=k-c
    shapes={'last_q':(n,),'denominator':(),'d':(),'initial_r':(1,n)}
    for prefix,names,length in [('step','q_before r_before p_candidate p Hp PHp q_after r_after',k),('prec','r y z',k),
                              ('checkpoint','q_before r_before q_after Hq32 g32 r_fresh32',c)]:
        for name in names.split():shapes[prefix+'_'+name]=(length,n)
    for prefix,names,length in [('step','rho pHp pPHp alpha recursive_eta',k),('prec','rho',k),
                              ('checkpoint','eta32 charge_sum32 charge_l1_32 xi32',c)]:
        for name in names.split():shapes[prefix+'_'+name]=(length,)
    if c>1:shapes['replacement_r32']=(c-1,n)
    if ordinary:
        for name in ('ordinary_rho_next','ordinary_beta','ordinary_beta_step'):shapes[name]=(ordinary,)
    need(set(t)==set(shapes),'Closed complete trace key set')
    for name,shape in shapes.items():need(t[name].shape==shape and t[name].dtype==np.dtype('i8' if name=='ordinary_beta_step' else 'f4'),'Exact trace shape/dtype '+name)
    need(chi.dtype==B.dtype==w.dtype==np.dtype('f4') and chi.shape==B.shape==w.shape==(n,),'FP32 vectors')
    need(np.array_equal(B.view('u4'),w.view('u4')) and np.all(B>0),'Preserved Jacobi constraint')
    for name,value in t.items():
        if value.dtype==np.dtype('f4'):need(np.isfinite(value).all(),'Finite saved trace '+name)
    q=np.zeros(n,dtype='f4');r=np.negative(project(chi,2),dtype=np.float32);den=norm(r);d=total(w)
    need(den>0 and d>0,'Nonzero cold path')
    same(t['initial_r'][0],r,'initial P2');same(t['denominator'],den,'denominator');same(t['d'],d,'constraint sum')
    prec=result['preconditioners'];pi=0;bi=0;ci=0;checks=result['checkpoints']
    def precondition(residual,origin,step):
        nonlocal pi
        event=prec[pi];need(event==dict(origin=origin,step=step,trace_index=pi),'Ordered constrained-action event')
        y=mul(B,residual);z=sub(y,mul(w,div(total(y),d)));rho=dot(residual,z)
        same(t['prec_r'][pi],residual,'precondition input');same(t['prec_y'][pi],y,'precondition diagonal action')
        same(t['prec_z'][pi],z,'constrained output');same(t['prec_rho'][pi],rho,'rho')
        need(rho>0,'Positive rho');pi+=1;return z,rho
    p,rho=precondition(r,'INITIAL',0)
    for i,step in enumerate(result['steps']):
        number=i+1
        for key,value in [('step_q_before',q),('step_r_before',r),('step_p_candidate',p),('step_rho',rho)]:same(t[key][i],value,key)
        p=project(p,1);same(t['step_p'][i],p,'changed P1 search')
        hp=t['step_Hp'][i];need(hp.shape==(n,) and hp.dtype==np.dtype('f4'),'Saved ordinary H product ABI')
        php=dot(p,hp);same(t['step_pHp'][i],php,'first curvature');need(php>0,'Positive pHp')
        v=project(hp,1);same(t['step_PHp'][i],v,'unchanged operator P1')
        pv=dot(p,v);same(t['step_pPHp'][i],pv,'second curvature');need(pv>0,'Positive pPHp')
        alpha=div(rho,pv);same(t['step_alpha'][i],alpha,'alpha')
        q=add(q,mul(alpha,p));r=project(sub(r,mul(alpha,v)),1)
        same(t['step_q_after'][i],q,'q update');same(t['step_r_after'][i],r,'changed P1 residual')
        eta=div(norm(r),den);same(t['step_recursive_eta'][i],eta,'recursive eta')
        why=[]
        if number%16==0:why.append('PERIOD16')
        if eta<=ONLINE:why.append('RECURSIVE_CANDIDATE')
        if number==200:why.append('CAP')
        if why:
            cp=checks[ci];need(cp['step']==number and cp['reasons']==why and cp['recursive_eta']==float(eta),'Frozen checkpoint trigger')
            before=cp['counts_before']['global_scalar_reductions_fp32'];after=cp['counts_after_online']['global_scalar_reductions_fp32']
            need(before==8*number+4+7*ci and after==before+7,'Checkpoint literal reduction ledger')
            same(t['checkpoint_q_before'][ci],q,'checkpoint input q');same(t['checkpoint_r_before'][ci],r,'checkpoint input residual')
            q=project(q,2);same(t['checkpoint_q_after'][ci],q,'unchanged checkpoint charge P2')
            hq=t['checkpoint_Hq32'][ci];need(hq.shape==(n,) and hq.dtype==np.dtype('f4'),'Saved checkpoint Hq ABI')
            g=add(hq,chi);fresh=np.negative(project(g,2),dtype=np.float32)
            online=div(norm(fresh),den);charge=total(q);l1=total(np.abs(q));xi=div(np.abs(charge),l1) if l1 else np.float32(0)
            for key,value in [('checkpoint_g32',g),('checkpoint_r_fresh32',fresh),('checkpoint_eta32',online),
                ('checkpoint_charge_sum32',charge),('checkpoint_charge_l1_32',l1),('checkpoint_xi32',xi)]:same(t[key][ci],value,key)
            passed=bool(online<=ONLINE and xi<=XI)
            need(cp['eta_online']==float(online) and cp['xi_online']==float(xi) and cp['charge_sum_online']==float(charge)
                and cp['charge_l1_online']==float(l1) and cp['online_candidate'] is passed,'Saved online scalar/gate equality')
            need(passed==(number==k) and cp['restart'] is (not passed),'First online gate only at final checkpoint')
            if passed:need(step['transition']=='RETURN_ONLINE_CANDIDATE','Online return transition')
            else:
                need(step['transition']=='RESTART','Fresh residual restart transition')
                need(cp['counts_after_restart']['global_scalar_reductions_fp32']==after+2,'Constrained restart adds two reductions')
                same(t['replacement_r32'][ci],fresh,'Restart replacement residual');r=fresh;p,rho=precondition(r,'RESTART',number)
            ci+=1
        else:
            need(number<k and step['transition']=='BETA','Only ordinary recurrence before final checkpoint')
            z,newrho=precondition(r,'RECURRENCE',number);beta=div(newrho,rho)
            need(int(t['ordinary_beta_step'][bi])==number,'Beta step index');same(t['ordinary_rho_next'][bi],newrho,'new rho')
            same(t['ordinary_beta'][bi],beta,'beta');p=add(z,mul(beta,p));rho=newrho;bi+=1
    same(t['last_q'],q,'Final charge equals final checkpoint charge')
    need(pi==len(prec)==k and ci==len(checks) and bi==sum(s['transition']=='BETA' for s in result['steps']),'Complete trace/event use')
    return dict(**ledger,vector_scalar_recurrence_replayed=True,changed_search_and_residual_projections_bitwise_verified=True,
        checkpoint_projection_and_online_gate_bits_verified=True,all_floating_operations_independently_replayed=False,
        H_products_independently_replayed=False,scope='FP32 vector/scalar replay conditional on saved Hp and Hq; no solver rerun.')

def audit_saved(case,plan_sha):
    start=time.monotonic();case=Path(case);plan_path=HERE/'plan.json';need(identity(plan_path)['sha256']==plan_sha==PLAN_SHA,'Explicit frozen candidate plan')
    need(case.resolve()==(HERE/'case-v1').resolve(),'Exact sole saved source case')
    outer=read(HERE/'case-capture-v1/result.json')
    need(outer['passed'] is True and outer['known_terminated'] is True and outer['returncode']==0 and outer['failure'] is None
         and outer['processes']==1 and outer['limit_seconds']==120
         and outer['command'][1:]==['-B',str((HERE/'run_case.py').resolve()),'--plan-sha256',PLAN_SHA],'Successful bounded sole candidate process')
    plan=read(plan_path);result=read(case/'result.json')
    need(result['plan']==identity(plan_path) and result['runner']==identity(HERE/'run_case.py'),'Saved result producer/plan binding')
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Unchanged candidate source '+name)
    for name,pin in plan['candidate_modules'].items():need(identity(HERE/'candidate-v1/code'/name)==pin,'Unchanged candidate module '+name)
    for name,pin in plan['inputs'].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned input '+name)
    need(plan['inner_search_passes']==plan['inner_residual_passes']==1 and plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'Only inner projection policy changed')
    need(plan['online_eta']==5e-7 and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24,'Unchanged numerical thresholds')
    need(result['scientific_attempts']==1 and result['cpu_only'] is True and result['native_execution'] is False and result['reference_read_by_candidate'] is False,'One reference-free CPU attempt')
    need(identity(case/'vectors.npz')==result['vectors'],'Saved complete vector archive identity');t=archive(case/'vectors.npz')
    need(result['arrays']=={n:dict(shape=list(v.shape),dtype=str(v.dtype)) for n,v in t.items()},'Complete saved trace ABI')
    if result['status']!='ONLINE_CANDIDATE_RETURNED':
        return dict(status='NOT_QUALIFIED_INCOMPLETE_OR_NONACCEPTED_CPU_CASE',candidate_status=result['status'],cpu_only=True,
            source_and_trace_hashes_verified=True,all_floating_operations_independently_replayed=False,
            endpoint_acceptance_proven=False,native_prediction=False,performance_claimed=False)
    inputs=plan['inputs'];h=sparse.load_npz(inputs['h32_csr.npz']['path']);vectors=archive(inputs['solver-inputs.npz']['path'])
    permutation=archive(inputs['permutation.npz']['path']);p=permutation['new_to_old'];inverse=permutation['old_to_new']
    need(np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Exact permutation inverse')
    replayed=replay(result,t,*(vectors[n][p].copy() for n in ('chi','B','w')))
    original=original_auditor();reference_path=BASE/'audit_inputs/reference.npz';reference_audit_path=BASE/'audit_inputs/reference-audit.json'
    need(identity(reference_path)['sha256']==REFERENCE_SHA and identity(reference_audit_path)['sha256']==REFERENCE_AUDIT_SHA,'Pinned saved independent reference')
    need(read(reference_audit_path)['status']=='PASS_FRAME997_NUMERICAL_SETUP','Prior reference setup')
    reference=archive(reference_path);ref=reference['q_reference'];kkt=reference['kkt_reference']
    need(ref.shape==(3000,) and ref.dtype==np.float64 and np.array_equal(ref,kkt[:3000]),'FP64 KKT reference equality')
    h64=h.astype(np.float64);chi=vectors['chi'].astype(np.float64)
    # Use the original auditor's fsum convention for the constraint equation.
    import math
    kkt_error=original.norm(np.append(h64@ref+chi+kkt[3000],math.fsum(map(float,ref))))/original.norm(chi)
    need(kkt_error<1e-11,'Independent saved KKT equation check')
    endpoint=original.quality(h64,chi,t['last_q'][inverse].astype(np.float64),ref)
    checks=[dict(step=cp['step'],online_pass=cp['online_candidate'],restart=cp['restart'],
        **original.quality(h64,chi,t['checkpoint_q_after'][i][inverse].astype(np.float64),ref)) for i,cp in enumerate(result['checkpoints'])]
    need(identity(BASE/'output/result.json')['sha256']==BASE_RESULT_SHA and identity(BASE/'audit-result.json')['sha256']==BASE_AUDIT_SHA,'Pinned preserved baseline evidence')
    baseline=read(BASE/'output/result.json');baseline_audit=read(BASE/'audit-result.json')
    need(baseline_audit['status']=='PASS_CPU_CONTROL_ENDPOINT_AND_LEDGER' and baseline_audit['control_result']==identity(BASE/'output/result.json')
        and baseline['counts']['completed_updates']==55 and len(baseline['checkpoints'])==6 and baseline['counts']['global_scalar_reductions_fp32']==596,'Preserved baseline audit/counts')
    reductions=replayed['logical_scalar_reductions'];accepted=endpoint['offline_joint_pass']
    return dict(status='PASS_SINGLE_PASS_ENDPOINT_LEDGER_AND_VECTOR_REPLAY' if accepted else 'FAIL_SINGLE_PASS_INDEPENDENT_ENDPOINT_GATES',
        endpoint=endpoint,checkpoints=checks,replay=replayed,kkt_relative_residual=kkt_error,
        baseline=dict(updates=55,checkpoints=6,logical_scalar_reductions=596),literal_reduction_change=reductions-596,
        source_case_result=identity(case/'result.json'),source_case_vectors=identity(case/'vectors.npz'),plan=identity(plan_path),
        original_auditor_sha256=AUDITOR_SHA,cpu_only=True,native_prediction=False,performance_claimed=False,
        all_floating_operations_independently_replayed=False,native_rounding_or_convergence_proven=False,
        elapsed_seconds_operational=time.monotonic()-start)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--case',type=Path,required=True);p.add_argument('--plan-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();need(a.output.resolve().is_relative_to(HERE),'Owned audit output')
    report=audit_saved(a.case,a.plan_sha256);report['auditor']=identity(Path(__file__))
    with a.output.open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps(report,indent=2));raise SystemExit(0 if report['status'].startswith('PASS_') else 2)
