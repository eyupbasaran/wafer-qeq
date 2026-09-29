"""Independent saved source-precision audit; no factorization or solver import."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import time
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'source_precision_diagnostic_v1'
IDS=tuple(f'frame-998-{o}-{a}' for o in ('seed0','identity','seed1') for a in ('ordinary','pairwise','neumaier'))


def need(ok,message):
    if not bool(ok):raise ValueError(message)


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Bounded regular artifact '+str(path))
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):return json.loads(Path(path).read_bytes())
def archive(path):
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def project(v):return v-math.fsum(map(float,v))/len(v)
def norm(v):return math.sqrt(math.fsum(float(x)*float(x) for x in np.ravel(v)))


def close(actual,expected,label):
    if isinstance(expected,dict):
        need(isinstance(actual,dict) and set(actual)==set(expected),label+' keys')
        for k in expected:close(actual[k],expected[k],label+'/'+k)
    elif isinstance(expected,list):
        need(isinstance(actual,list) and len(actual)==len(expected),label+' list')
        for i,(x,y) in enumerate(zip(actual,expected)):close(x,y,label+'/'+str(i))
    elif type(expected) is float:
        need(type(actual) in (float,int) and math.isfinite(actual) and math.isfinite(expected)
             and math.isclose(actual,expected,rel_tol=1e-10,abs_tol=1e-14),label+' numerical agreement')
    else:need(type(actual) is type(expected) and actual==expected,label+' exact agreement')


def quality(h,chi,q,ref):
    r=project(h@q+chi);den=norm(project(chi));num=norm(r)
    total=math.fsum(map(float,q));l1=math.fsum(map(float,np.abs(q)))
    eta=num/den if den else num;xi=abs(total)/l1 if l1 else 0.;err=float(np.max(np.abs(q-ref)))
    return dict(projected_relative_residual=eta,charge_max_abs_error=err,charge_sum=total,scaled_neutrality=xi,
        old_absolute_neutrality_pass=abs(total)<=1e-10,offline_joint_pass=bool(eta<=1e-6 and err<=1e-6 and xi<=2**-24))


def reference_check(h,chi,z):
    n=len(chi);need(set(z)=={'aux_s','aux_t','q_aux','q_kkt','u_aux','lambda_kkt'},'Closed reference ABI')
    for k,v in z.items():need(v.dtype==np.float64 and v.shape==(() if k in ('u_aux','lambda_kkt') else (n,)) and np.isfinite(v).all(),'Finite FP64 reference '+k)
    u=math.fsum(z['aux_s'])/math.fsum(z['aux_t'])
    need(float(z['u_aux'])==u and np.array_equal(z['q_aux'],z['aux_s']-u*z['aux_t']),'Auxiliary reconstruction and multiplier')
    rhs=np.column_stack((-chi,-np.ones(n)));res=rhs-h@np.column_stack((z['aux_s'],z['aux_t']))
    relative=np.linalg.norm(res,axis=0)/np.linalg.norm(rhs,axis=0)
    den=float(np.linalg.norm(project(chi)));need(den>0,'Nonzero projected RHS')
    ga=h@z['q_aux']+chi;gk=h@z['q_kkt']+chi;kkt=gk+float(z['lambda_kkt'])
    cross=float(np.max(np.abs(z['q_aux']-z['q_kkt'])));limit=1e-10*max(1.,float(np.max(np.abs(z['q_kkt']))))
    metrics=dict(auxiliary_relative_residuals=relative.tolist(),true_projected_eta_aux=float(np.linalg.norm(project(ga))/den),
        true_projected_eta_kkt=float(np.linalg.norm(project(gk))/den),charge_sum_aux_abs=abs(math.fsum(z['q_aux'])),
        charge_sum_kkt_abs=abs(math.fsum(z['q_kkt'])),q_aux_kkt_max_abs=cross,q_aux_kkt_limit=limit,
        kkt_equation_linf=float(np.max(np.abs(kkt))),kkt_full_relative_l2=float(np.linalg.norm(np.r_[kkt,math.fsum(z['q_kkt'])])/np.linalg.norm(chi)),
        lambda_plus_u_abs=abs(float(z['lambda_kkt'])+float(z['u_aux'])),canonical_projected_rhs_l2=den)
    gates=dict(auxiliary_relative_residuals=bool(np.all(relative<=1e-11)),true_projected_stationarity_aux=metrics['true_projected_eta_aux']<=1e-11,
        true_projected_stationarity_kkt=metrics['true_projected_eta_kkt']<=1e-11,neutrality_aux=metrics['charge_sum_aux_abs']<=1e-10,
        neutrality_kkt=metrics['charge_sum_kkt_abs']<=1e-10,auxiliary_kkt_charge_agreement=cross<=limit,
        saved_kkt_full_relative_residual=metrics['kkt_full_relative_l2']<=1e-11)
    need(all(gates.values()),'Independent saved reference equations/neutrality/agreement')
    need(metrics['lambda_plus_u_abs']<=1e-10*max(1.,abs(float(z['lambda_kkt']))),'Independent auxiliary/KKT multiplier sign')
    return metrics,gates


def input_pins(plan):
    pins={}
    def walk(value):
        if isinstance(value,dict):
            if {'path','bytes','sha256'}<=set(value):
                path=Path(value['path']);pin={k:value[k] for k in ('bytes','sha256')}
                need(path not in pins or pins[path]==pin,'No contradictory input pins');pins[path]=pin
            for v in value.values():walk(v)
        elif isinstance(value,list):
            for v in value:walk(v)
    walk(plan)
    for name,pin in plan['local_files'].items():
        need(Path(name).name==name,'Simple diagnostic source filename');pins[SOURCE/name]=pin
    return pins


def population(plan,result):
    need(plan['case_order']==list(IDS) and [c['case_id'] for c in plan['cases']]==list(IDS),'Fixed nine planned cases')
    need(result['case_count']==9 and result['no_case_omitted'] is True
         and [c['case_id'] for c in result['cases']]==list(IDS),'Fixed nine retained outcomes')


def verify(plan_sha,result_sha):
    started=time.monotonic()
    for digest in (plan_sha,result_sha):need(isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest),'Explicit SHA256')
    planpath=SOURCE/'plan.json';resultpath=SOURCE/'output-v1/result.json'
    need(identity(planpath)['sha256']==plan_sha and identity(resultpath)['sha256']==result_sha,'Actual frozen plan and result')
    plan=read(planpath);result=read(resultpath)
    population(plan,result)
    need(plan['schema']=='frame998-source-precision-posthoc-v1' and plan['n']==3000 and plan['frame']==998
         and plan['case_order']==list(IDS) and [c['case_id'] for c in plan['cases']]==list(IDS),'Fixed nine cases')
    need(plan['residual_limit']==plan['charge_limit']==1e-6 and plan['neutrality_limit']==2**-24,'Unchanged endpoint gates')
    need(result['status']=='PASS_SOURCE_REFERENCE_SENSITIVITY_DIAGNOSTIC' and result['plan']==identity(planpath)
         and result['case_count']==9 and result['no_case_omitted'] is True and [c['case_id'] for c in result['cases']]==list(IDS),'Complete successful diagnostic only')
    for key,value in dict(posthoc_exploratory=True,old_acceptances_modified=False,native_execution=False,performance_claimed=False,new_solver_trajectories=0,
        source_reference_is_pre_rounding=True,provided_prior_reference_targets_represented_H32=True).items():need(result[key]==value and type(result[key]) is type(value),'Honest scope '+key)
    pins=input_pins(plan);pins[planpath]=identity(planpath);pins[resultpath]=identity(resultpath)
    out=SOURCE/'output-v1'
    for name,key in (('source-reference.npz','source_reference'),('signed-errors.npz','signed_errors')):pins[out/name]=result[key]
    for path,pin in pins.items():need(identity(path)==pin,'Before-read input identity '+str(path))
    inp=plan['inputs'];h=sparse.load_npz(inp['source_hessian_csr.npz']['path']);h32=sparse.load_npz(inp['solver-only/h32_csr.npz']['path'])
    raw=archive(inp['source_vectors.npz']['path'])['raw_atom_values'];v=archive(inp['solver-only/solver-inputs.npz']['path'])
    need(h.dtype==np.float64 and h32.dtype==np.float32 and h.shape==h32.shape==(3000,3000) and h.nnz==h32.nnz==plan['nnz']
         and h.has_canonical_format and h32.has_canonical_format and (h-h.T).nnz==(h32-h32.T).nnz==0,'Canonical symmetric source/represented matrices')
    need(np.isfinite(h.data).all() and raw.dtype==np.float64 and raw.shape==(3000,13) and np.isfinite(raw).all(),'Finite source ABI')
    need(np.array_equal(h.indptr,h32.indptr) and np.array_equal(h.indices,h32.indices)
         and np.array_equal(h.data.astype('f4').view('u4'),h32.data.view('u4')),'Every FP32 coefficient cast and coordinate')
    chi=raw[:,0];chi32=v['chi'].astype('f8');b=(1/h32.diagonal().astype('f8')).astype('f4')
    need(set(v)=={'chi','B','w'} and all(x.dtype==np.float32 and x.shape==(3000,) and np.isfinite(x).all() for x in v.values()),'Represented vector ABI')
    need(np.array_equal(v['chi'].view('u4'),chi.astype('f4').view('u4')) and np.array_equal(v['B'].view('u4'),b.view('u4')) and np.array_equal(v['w'].view('u4'),b.view('u4')),'Every vector cast/diagonal inverse')
    z=archive(out/'source-reference.npz');z32=archive(inp['reference/reference-vectors.npz']['path']);h32d=h32.astype('f8')
    for matrix,c,reference,prefix in ((h,chi,z,'source'),(h32d,chi32,z32,'represented')):
        metrics,gates=reference_check(matrix,c,reference);close(metrics,result[prefix+'_reference_metrics'],prefix+' metrics');close(gates,result[prefix+'_reference_gates'],prefix+' gates')
    close(quality(h,chi,z32['q_kkt'],z['q_kkt']),result['represented_reference_under_source'],'Represented reference under source')
    close(quality(h32d,chi32,z['q_kkt'],z32['q_kkt']),result['source_reference_under_represented'],'Source reference under represented')
    qs=[];reports=[]
    for case,reported in zip(plan['cases'],result['cases']):
        trace=archive(case['files']['vectors.npz']['path']);perm=archive(case['permutation']['path']);q=trace['last_q']
        p,inv=perm['new_to_old'],perm['old_to_new'];ids=np.arange(3000,dtype='i8')
        need(set(perm)=={'new_to_old','old_to_new'} and p.dtype==inv.dtype==np.int64 and p.shape==inv.shape==(3000,)
             and np.array_equal(np.sort(p),ids) and np.array_equal(inv[p],ids),'Exact inverse coordinates')
        expected=ids if case['ordering']=='identity' else np.random.Generator(np.random.PCG64(0 if case['ordering']=='seed0' else 1)).permutation(3000)
        need(np.array_equal(p,expected),'Named coordinate ordering')
        need(q.dtype==np.float32 and q.shape==(3000,) and np.isfinite(q).all() and np.array_equal(q.view('u4'),trace['checkpoint_q_after'][-1].view('u4')),'Final saved q, no iterate selection')
        q=q[inv].astype('f8');qs.append(q)
        represented=quality(h32d,chi32,q,z32['q_kkt']);source=quality(h,chi,q,z['q_kkt'])
        close(represented,case['prior_endpoint'],'Original represented endpoint');close(represented,reported['represented_H32'],'Reported represented endpoint');close(source,reported['source_H64'],'Reported source endpoint')
        for key in ('case_id','prior_status','prior_qualified','prior_counts'):need(reported[key]==case[key],'Unchanged original outcome '+key)
        original=read(case['files']['result.json']['path']);need(original['case_id']==case['source_case_id'] and original['counts']==case['prior_counts'],'Original case and complete counts')
        reports.append(dict(case_id=case['case_id'],represented_H32=represented,source_H64=source,prior_status=case['prior_status'],prior_qualified=case['prior_qualified']))
    errors=archive(out/'signed-errors.npz');q=np.stack(qs);delta=z32['q_kkt']-z['q_kkt'];er=q-z32['q_kkt'];total=q-z['q_kkt']
    expected=dict(case_ids=np.asarray(IDS),q_original=q,e_represented=er,e_quantization=delta,e_total=total,represented_reference=z32['q_kkt'],source_reference=z['q_kkt'])
    need(set(errors)==set(expected),'Closed signed error archive')
    for k,x in expected.items():need(errors[k].dtype==x.dtype and errors[k].shape==x.shape and np.array_equal(errors[k],x),'Exact reconstructed signed array '+k)
    closure=er+delta-total;need(np.all(np.abs(closure)<=4*np.finfo('f8').eps*np.maximum(1,np.abs(q))),'Componentwise signed decomposition')
    close(float(np.max(np.abs(closure))),result['decomposition_max_abs_closure'],'Closure metric')
    close(dict(max_abs=float(np.max(np.abs(delta))),l2=norm(delta)),result['reference_charge_difference'],'Reference charge difference')
    for path,pin in pins.items():need(identity(path)==pin,'After-read input identity '+str(path))
    return dict(status='PASS_INDEPENDENT_SAVED_SOURCE_PRECISION_AUDIT',plan=pins[planpath],diagnostic_result=pins[resultpath],cases=reports,
        case_count=9,no_case_omitted=True,all_input_identities_rechecked=True,checked_input_files=len(pins),source_reference_equations_verified=True,
        represented_reference_equations_verified=True,signed_decomposition_verified=True,old_acceptances_modified=False,
        factorization_calls=0,solver_calls=0,native_execution=False,performance_claimed=False,chemical_accuracy_claimed=False,
        verifier=identity(Path(__file__)),elapsed_seconds_operational=time.monotonic()-started)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--result-sha256',required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    need(args.output.resolve().is_relative_to(HERE) and args.output.parent.resolve()==HERE.resolve() and not args.output.exists(),'Exclusive owned verifier output')
    report=verify(args.plan_sha256,args.result_sha256)
    with args.output.open('x',encoding='utf8') as stream:json.dump(report,stream,indent=2,allow_nan=False)
    print(json.dumps(report,indent=2,allow_nan=False))
