"""Independent saved cohort precision audit; no factorizations or trajectories."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse,hashlib,importlib.util,json,math,re,time
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'source_precision_cohort_v1'
HELPER=HERE.parent/'source_precision_saved_audit_v1/verify_saved.py'
HELPER_SHA='346060d349a9969764c9facfd9360572a23873f53c62a01b179cc07c64bb54de'
FRAMES=(1004,1010,1016)
IDS=tuple(f'frame-{f}-{a}' for f in FRAMES for a in ('ordinary','pairwise','neumaier'))

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Bounded regular artifact '+str(path))
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def archive(path):
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def helper():
    need(identity(HELPER)['sha256']==HELPER_SHA,'Pinned independently tested quality/reference checker')
    spec=importlib.util.spec_from_file_location('cohort_saved_equations_only',HELPER);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def close(x,y,label):
    if isinstance(y,dict):
        need(isinstance(x,dict) and set(x)==set(y),label+' keys')
        for k in y:close(x[k],y[k],label+'/'+k)
    elif isinstance(y,list):
        need(isinstance(x,list) and len(x)==len(y),label+' list')
        for i,(a,b) in enumerate(zip(x,y)):close(a,b,label+'/'+str(i))
    elif type(y) is float:need(type(x) in (int,float) and math.isfinite(x) and math.isfinite(y) and math.isclose(x,y,rel_tol=1e-10,abs_tol=1e-14),label+' numeric')
    else:need(type(x) is type(y) and x==y,label+' exact')
def population(plan,result):
    need(plan['case_order']==list(IDS) and [c['case_id'] for c in plan['cases']]==list(IDS),'Fixed nine planned cases')
    need(result['planned_case_count']==9 and result['no_case_omitted'] is True and [c['case_id'] for c in result['cases']]==list(IDS),'Fixed nine retained outcomes')
    need(set(plan['frames'])==set(result['frames'])==set(map(str,FRAMES)),'Exactly three remaining frames')
def input_pins(plan):
    pins={}
    def walk(v):
        if isinstance(v,dict):
            if {'path','bytes','sha256'}<=set(v):
                path=Path(v['path']);pin={k:v[k] for k in ('bytes','sha256')};need(path not in pins or pins[path]==pin,'Consistent source pins');pins[path]=pin
            for x in v.values():walk(x)
        elif isinstance(v,list):
            for x in v:walk(x)
    walk(plan)
    for name,pin in plan['local_files'].items():need(Path(name).name==name,'Simple source filename');pins[SOURCE/name]=pin
    return pins
def custody(plan,sha,pins):
    folder=SOURCE/'capture-v1'
    for name in ('intent.json','result.json','stdout.txt','stderr.txt'):pins[folder/name]=identity(folder/name)
    intent=read(folder/'intent.json');cap=read(folder/'result.json');command=cap['command']
    need(intent['command']==command and len(command)==5 and command[1]=='-B' and Path(command[2]).resolve()==(SOURCE/'run.py').resolve()
         and command[3:]==['--plan-sha256',sha],'Exact diagnostic process command')
    need(intent['processes']==0 and intent['known_terminated'] is False and intent['failure'] is None
         and intent['limit_seconds']==cap['limit_seconds']==plan['outer_seconds'],'Fixed outer watchdog')
    need(cap['processes']==1 and cap['returncode']==0 and cap['passed'] is True and cap['known_terminated'] is True and cap['failure'] is None
         and 0<=cap['wall_seconds']<=plan['outer_seconds'] and 0<=cap['cpu_seconds']<=plan['outer_seconds'],'Completed clean diagnostic custody')
    return cap

def verify(plan_sha,result_sha):
    start=time.monotonic()
    for sha in (plan_sha,result_sha):need(isinstance(sha,str) and re.fullmatch('[0-9a-f]{64}',sha),'Explicit SHA256')
    pp=SOURCE/'plan.json';rp=SOURCE/'output-v1/result.json'
    need(identity(pp)['sha256']==plan_sha and identity(rp)['sha256']==result_sha,'Actual plan/result identity')
    plan=read(pp);result=read(rp);population(plan,result)
    need(result['status']=='PASS_SOURCE_PRECISION_COHORT_DIAGNOSTIC' and result['plan']==identity(pp),'Successful fixed diagnostic')
    need(plan['residual_limit']==plan['charge_limit']==1e-6 and plan['neutrality_limit']==2**-24,'Unchanged numerical limits')
    for k,v in dict(posthoc_exploratory=True,old_acceptances_modified=False,native_execution=False,performance_claimed=False,new_solver_trajectories=0).items():need(result[k]==v and type(result[k]) is type(v),'Honest scope '+k)
    pins=input_pins(plan);pins[pp]=identity(pp);pins[rp]=identity(rp);pins[HELPER]=dict(bytes=identity(HELPER)['bytes'],sha256=HELPER_SHA)
    for f in FRAMES:
        for stem,key in (('source-reference','source_reference'),('signed-errors','signed_errors')):pins[SOURCE/'output-v1'/f'{stem}-{f}.npz']=result['frames'][str(f)][key]
    cap=custody(plan,plan_sha,pins)
    need(read(SOURCE/'capture-v1/stdout.txt')==result,'Diagnostic output matches successful watchdog stdout')
    ip=SOURCE/'output-v1/intent.json';pins[ip]=identity(ip)
    need(read(ip)==dict(plan=identity(pp),attempt=1,automatic_retry=False),'Exclusive diagnostic intent')
    need(result['source_frame998_recomputed'] is False and result['retained_frame998']==plan['retained_frame998']
         and result['total_factorizations']==6 and result['total_solve_calls']==6 and result['total_rhs']==9,'Fixed three-frame source scope')
    for path,pin in pins.items():need(identity(path)==pin,'Before-read hash '+str(path))
    m=helper();reports=[];frames={}
    for f in FRAMES:
        frame=plan['frames'][str(f)];info=result['frames'][str(f)];inp=frame['inputs']
        h=sparse.load_npz(inp['source_hessian_csr.npz']['path']);h32=sparse.load_npz(inp['solver-only/h32_csr.npz']['path'])
        raw=archive(inp['source_vectors.npz']['path'])['raw_atom_values'];v=archive(inp['solver-only/solver-inputs.npz']['path'])
        need(frame['frame']==f and frame['n']==3000 and h.shape==h32.shape==(3000,3000) and h.nnz==h32.nnz==frame['nnz']
             and h.dtype==np.float64 and h32.dtype==np.float32 and h.has_canonical_format and h32.has_canonical_format
             and (h-h.T).nnz==(h32-h32.T).nnz==0 and np.isfinite(h.data).all(),'Finite canonical same-coordinate frame matrices')
        need(raw.dtype==np.float64 and raw.shape==(3000,13) and np.isfinite(raw).all(),'Exact source atom ABI')
        need(np.array_equal(h.indptr,h32.indptr) and np.array_equal(h.indices,h32.indices)
             and np.array_equal(h.data.astype('f4').view('u4'),h32.data.view('u4')),'Every coefficient cast')
        need(set(v)=={'chi','B','w'} and all(x.dtype==np.float32 and x.shape==(3000,) and np.isfinite(x).all() for x in v.values()),'Represented vector ABI')
        chi=raw[:,0];chi32=v['chi'].astype('f8');b=(1/h32.diagonal().astype('f8')).astype('f4')
        need(np.array_equal(v['chi'].view('u4'),chi.astype('f4').view('u4')) and np.array_equal(v['B'].view('u4'),b.view('u4')) and np.array_equal(v['w'].view('u4'),b.view('u4')),'Every vector cast/inverse')
        z=archive(SOURCE/'output-v1'/f'source-reference-{f}.npz');z32=archive(inp['reference/reference-vectors.npz']['path']);h32d=h32.astype('f8')
        for matrix,c,ref,prefix in ((h,chi,z,'source'),(h32d,chi32,z32,'represented')):
            metrics,gates=m.reference_check(matrix,c,ref);close(metrics,info[prefix+'_reference_metrics'],prefix+' metrics');close(gates,info[prefix+'_reference_gates'],prefix+' gates')
        qs=[];selected=[(c,r) for c,r in zip(plan['cases'],result['cases']) if c['frame']==f]
        need(len(selected)==3,'Every arm retained for frame')
        for case,r in selected:
            need(r['frame']==f,'Reported frame');trace=archive(case['files']['vectors.npz']['path']);perm=archive(case['permutation']['path']);q=trace['last_q']
            p,inv=perm['new_to_old'],perm['old_to_new'];ids=np.arange(3000,dtype='i8')
            need(set(perm)=={'new_to_old','old_to_new'} and p.dtype==inv.dtype==np.int64 and p.shape==inv.shape==(3000,)
                 and np.array_equal(inv[p],ids) and np.array_equal(p,np.random.Generator(np.random.PCG64(0)).permutation(3000)),'Exact seed0/inverse')
            need(q.dtype==np.float32 and q.shape==(3000,) and np.isfinite(q).all() and np.array_equal(q.view('u4'),trace['checkpoint_q_after'][-1].view('u4')),'Final checkpoint only')
            q=q[inv].astype('f8');qs.append(q)
            represented=m.quality(h32d,chi32,q,z32['q_kkt']);source=m.quality(h,chi,q,z['q_kkt'])
            close(represented,case['prior_endpoint'],'Prior represented endpoint');close(represented,r['represented_H32'],'Reported represented endpoint');close(source,r['source_H64'],'Source endpoint')
            for key in ('case_id','prior_status','prior_qualified','prior_counts'):need(r[key]==case[key],'Unchanged original '+key)
            old=read(case['files']['result.json']['path']);need(old['case_id']==case['case_id'] and old['counts']==case['prior_counts'],'Original saved result/counters')
            reports.append(dict(case_id=case['case_id'],frame=f,represented_H32=represented,source_H64=source,prior_status=case['prior_status'],prior_qualified=case['prior_qualified']))
        errors=archive(SOURCE/'output-v1'/f'signed-errors-{f}.npz');q=np.stack(qs);delta=z32['q_kkt']-z['q_kkt'];er=q-z32['q_kkt'];total=q-z['q_kkt']
        expected=dict(case_ids=np.asarray([c['case_id'] for c,_ in selected]),q_original=q,e_represented=er,e_quantization=delta,e_total=total,represented_reference=z32['q_kkt'],source_reference=z['q_kkt'])
        need(set(errors)==set(expected),'Closed signed archive')
        for k,x in expected.items():need(errors[k].dtype==x.dtype and errors[k].shape==x.shape and np.array_equal(errors[k],x),'Exact reconstructed '+k)
        closure=er+delta-total;need(np.all(np.abs(closure)<=4*np.finfo('f8').eps*np.maximum(1,np.abs(q))),'Signed decomposition')
        difference=dict(max_abs=float(np.max(np.abs(delta))),l2=math.sqrt(math.fsum(float(x)*float(x) for x in delta)))
        close(difference,info['reference_charge_difference'],'Reference shift');frames[str(f)]=dict(reference_charge_difference=difference,reference_equations_verified=True,decomposition_verified=True)
    need([c['case_id'] for c in reports]==list(IDS),'All nine independently checked')
    for path,pin in pins.items():need(identity(path)==pin,'After-read hash '+str(path))
    return dict(status='PASS_INDEPENDENT_SOURCE_PRECISION_COHORT_AUDIT',plan=pins[pp],diagnostic_result=pins[rp],case_count=9,no_case_omitted=True,cases=reports,frames=frames,
        watchdog=cap,checked_input_files=len(pins),all_input_identities_rechecked=True,old_acceptances_modified=False,
        factorization_calls=0,solver_calls=0,native_execution=False,performance_claimed=False,chemical_accuracy_claimed=False,
        verifier=identity(Path(__file__)),elapsed_seconds_operational=time.monotonic()-start)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--result-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need(a.output.parent.resolve()==HERE.resolve() and not a.output.exists(),'Exclusive owned verifier output')
    value=verify(a.plan_sha256,a.result_sha256)
    with a.output.open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)
    print(json.dumps(value,indent=2,allow_nan=False))
