"""Saved CHO105 references, endpoints, checkpoint arithmetic and source ledgers.

No solver import, factorization, scientific trajectory or native operation.
"""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[k]='1'
import argparse,collections,hashlib,importlib.util,json,math
from pathlib import Path
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
HOST=HERE.parent/'host_tools'
CASES=('strict_p2','residual_update')
REF_SHA='cac960f74267af6a81978f2af3b9f12a2ca9fe16ffe4593236e2eecb80a131a9'
ONLINE=np.float32(5e-7);NEUTRAL=2**-24

def need(v,label):
    if not bool(v):raise ValueError(label)
def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink(),'Regular preserved file '+str(path))
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def archive(path):
    with np.load(path,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
def checked(row):
    path=Path(row['path']);need(identity(path)=={k:row[k] for k in ('bytes','sha256')},'Bound source '+str(path));return path
def norm(v):return math.sqrt(math.fsum(float(x)*float(x) for x in v))
def project(v):return v-math.fsum(map(float,v))/len(v)
def quality(h,chi,q,ref):
    need(q.dtype==ref.dtype==np.dtype('f8') and q.shape==ref.shape==(105,) and np.isfinite(q).all(),'Full finite endpoint/reference')
    den=norm(project(chi));need(den>0,'Nonzero projected chi')
    eta=norm(project(h@q+chi))/den;err=float(np.max(np.abs(q-ref)))
    total=math.fsum(map(float,q));l1=math.fsum(abs(float(v)) for v in q);xi=abs(total)/l1 if l1 else 0.
    return dict(projected_relative_residual=eta,charge_max_abs_error=err,scaled_neutrality=xi,charge_sum=total,
        residual_pass=eta<=1e-6,charge_pass=err<=1e-6,neutrality_pass=xi<=NEUTRAL,
        offline_joint_pass=bool(eta<=1e-6 and err<=1e-6 and xi<=NEUTRAL))

def regular(a):
    a=np.asarray(a);need(a.dtype==np.dtype('f4'),'Stored FP32 words')
    mag=a.view('u4')&np.uint32(0x7fffffff)
    need(np.all((mag==0)|((mag>=0x00800000)&(mag<0x7f800000))),'Finite normal/zero arithmetic');return a
def same(a,b,label):
    a=regular(np.asarray(a));b=regular(np.asarray(b));need(a.shape==b.shape and np.array_equal(a.view('u4'),b.view('u4')),label)
def sum32(v):
    v=regular(np.asarray(v));need(v.shape==(105,),'Fixed105 FP32 lanes')
    rows=v.reshape(35,3)
    grid=regular(np.add(np.add(rows[:,0],rows[:,1],dtype='f4'),rows[:,2],dtype='f4')).reshape(5,7)
    totals=grid[:,6].copy()
    for x in range(6):totals=regular(np.add(totals,grid[:,x],dtype='f4'))
    value=totals[4]
    for y in range(4):value=regular(np.add(value,totals[y],dtype='f4'))
    return np.float32(value)
def p2(v):
    v=regular(v.copy())
    for _ in range(2):v=regular(np.subtract(v,np.divide(sum32(v),np.float32(105),dtype='f4'),dtype='f4'))
    return v
def norm32(v):return np.sqrt(sum32(regular(np.multiply(v,v,dtype='f4'))),dtype='f4')

def checkpoint_replay(arrays,result,chi):
    den=norm32(regular(np.negative(p2(chi),dtype='f4')))
    same(arrays['denominator'],np.asarray(den),'Saved setup denominator')
    for i,cp in enumerate(result['checkpoints']):
        q=p2(arrays['checkpoint_q_before'][i]);same(q,arrays['checkpoint_q_after'][i],'Checkpoint charge P2')
        raw=regular(np.add(arrays['checkpoint_Hq32'][i],chi,dtype='f4'));same(raw,arrays['checkpoint_g32'][i],'Saved Hq plus chi')
        fresh=regular(np.negative(p2(raw),dtype='f4'));same(fresh,arrays['checkpoint_r_fresh32'][i],'Checkpoint fresh residual P2')
        eta=np.divide(norm32(fresh),den,dtype='f4') if den!=0 else norm32(fresh)
        total=sum32(q);l1=sum32(np.abs(q));xi=np.divide(np.abs(total),l1,dtype='f4') if l1 else np.float32(0)
        for key,value in [('checkpoint_eta32',eta),('checkpoint_charge_sum32',total),('checkpoint_charge_l1_32',l1),('checkpoint_xi32',xi)]:same(arrays[key][i],np.asarray(value),'Stored online '+key)
        for key,value in [('eta_online',eta),('charge_sum_online',total),('charge_l1_online',l1),('xi_online',xi)]:need(cp[key]==float(value),'Checkpoint scalar '+key)
        need(cp['online_candidate']==bool(eta<=ONLINE and xi<=NEUTRAL),'Unchanged strict online decision')
    return dict(checkpoints_replayed=len(result['checkpoints']),source_associated_FP32_checkpoint_arithmetic_replayed=True,
        H_products_independently_replayed=False,entire_recurrence_replayed=False,native_division_sqrt_or_tasks_predicted=False)

def ledger(result,case):
    need(case in CASES,'Fixed arm');counts=result['counts'];steps=result['steps'];checks=result['checkpoints']
    k=len(steps);c=len(checks);need(1<=k<=200 and [s['step'] for s in steps]==list(range(1,k+1)) and all(s['completed'] is True for s in steps),'Complete bounded update sequence')
    cpmap={x['step']:x for x in checks};need(len(cpmap)==c and set(cpmap).issubset(range(1,k+1)) and checks[-1]['step']==k,'Unique ordered checkpoints through terminal update')
    need([x['step'] for x in checks]==sorted(cpmap),'Checkpoint chronological order')
    restarts=sum(cp['restart'] is True for cp in checks)
    need(counts['completed_updates']==k and counts.get('restarts',0)==counts.get('residual_replacements',0)==restarts,'Exact update/restart counters')
    expected=[['projection_initial'],['projection_initial'],['recursive_denominator'],['constraint_setup']]
    prec=[['constraint'],['rho']] if case=='strict_p2' else [['constraint'],['rho','recentered_norm']]
    expected+=prec;purposes=[];precs=[('INITIAL',0)]
    for row in steps:
        step=row['step'];cp=cpmap.get(step)
        if case=='strict_p2':expected += [[v] for v in ['projection_search','projection_search','pHp','projection_operator','pPHp','projection_residual','projection_residual','recursive_norm']]
        else:expected += [['pHp']]+prec
        purposes.append('krylov')
        if cp is not None:
            why=[]
            if step%16==0:why.append('PERIOD16')
            if cp['recursive_eta']<=float(ONLINE):why.append('RECURSIVE_CANDIDATE')
            if step==200:why.append('CAP')
            need(cp['reasons']==why and why,'Frozen checkpoint trigger policy')
            expected += [[v] for v in ['projection_charge_checkpoint','projection_charge_checkpoint','projection_replacement','projection_replacement','online_norm','online_charge','online_abs_charge']]
            purposes.append('checkpoint')
        if step==k:
            need(cp is not None and cp['restart'] is False,'Terminal paid checkpoint, no restart')
            need(row['transition']==('RETURN_ONLINE_CANDIDATE' if result['status']=='ONLINE_CANDIDATE_RETURNED' else 'RETURN_CAP'),'Retained terminal transition')
        elif cp is not None:
            need(cp['restart'] is True and not cp['online_candidate'] and row['transition']=='RESTART','Every failed nonterminal checkpoint restarts')
            expected+=prec;precs.append(('RESTART',step))
        else:
            need(row['transition']=='BETA','Ordinary recurrence transition')
            if case=='strict_p2':expected+=prec
            precs.append(('RECURRENCE',step))
    phases=result['prospective_reduction_phases']
    need([v['index'] for v in phases]==list(range(1,len(expected)+1)) and [v['purposes'] for v in phases]==expected,'Complete source-ordered phase ledger')
    need(all(v['width']==len(v['purposes'])==len(v['values']) and np.isfinite(v['values']).all() for v in phases),'Finite exact phase widths')
    totals=collections.Counter(x for phase in expected for x in phase);lanes=sum(totals.values())
    need(counts['global_scalar_reductions_fp32']==lanes and counts['prospective_SUM_phases']==len(expected),'Exact logical lanes/phases')
    for purpose,n in totals.items():need(counts['sum32_'+purpose]==n,'Exact reduction purpose '+purpose)
    need(sum(v for n,v in counts.items() if n.startswith('sum32_'))==lanes,'No hidden scalar lane')
    for width in (1,2,3):need(counts.get('prospective_SUM_phases_width_'+str(width),0)==sum(len(x)==width for x in expected),'Exact phase width census')
    need(counts['source_associated_scalar_lanes']==lanes and counts['source_associated_local_FP32_additions']==70*lanes
        and counts['source_associated_global_FP32_additions']==34*lanes,'Every SUM uses7x5/L3 association')
    calls=result['fullrow_model_calls'];need(len(calls)==k+c and [v['purpose'] for v in calls]==purposes,'All H purposes in source order')
    need(counts['fullrow_model_calls_requested']==counts['fullrow_model_calls_completed']==k+c,'No hidden or partial H calls')
    for i,call in enumerate(calls,1):
        need(call['index']==i and call['completed'] is True and call['arm']==('naive' if call['purpose']=='krylov' else 'neumaier')
            and call['rows_completed']==105 and call['coefficient_terms']==4239 and call['owner_merge'] is False
            and call['accumulation_order']=='increasing_column','Complete full105 product census')
    for purpose,n in [('krylov',k),('checkpoint',c)]:need(counts['H32_'+purpose]==n and counts['coefficient_multiplications_'+purpose]==4239*n,'H term census')
    if case=='strict_p2':
        need([(v['origin'],v['step']) for v in result['preconditioners']]==precs,'P2 preconditioner placements')
        need(lanes==10*k+4+7*c,'P2 complete-path independent lane count')
    else:
        need(lanes==4*k+3*restarts+7*c+7 and len(expected)==3*k+2*restarts+7*c+6,'Residual-update independent lane/phase count')
        need(all(counts.get(n,0)==0 for n in ('projection32_search','projection32_residual','projection32_operator','dot32_pPHp')),'No inner P2 in residual-update arm')
    return dict(updates=k,checkpoints=c,restarts=restarts,H=k+c,logical_SUM_lanes=lanes,prospective_SUM_phases=len(expected),native_guard_phases_included=False)

def problem(plan,audit):
    need(audit['schema']=='complete-cho105-audit-only-references-v1' and audit['solver_may_read'] is False,'Separate audit references')
    fixture_result=checked(audit['fixture_result']);fixture=read(fixture_result);fixture_plan=read(checked(audit['fixture_plan']))
    need(fixture['status']=='PASS_COMPLETE_CHO105_SOURCE_AND_REPRESENTED_REFERENCES' and fixture['plan']==identity(checked(audit['fixture_plan']))
        and not fixture.get('error') and not fixture.get('traceback'),'Complete qualified reference preparation')
    capture=read(fixture_result.parent.parent/'prepare-capture-v1/result.json')
    need(capture['known_terminated'] is True and capture['processes']==1 and capture['returncode']==0 and capture['failure'] is None
        and capture['limit_seconds']==120,'Actual bounded reference preparation completed')
    for rel,w in fixture['outputs'].items():need(identity(fixture_result.parent/rel)==w,'Closed fixture output '+rel)
    for row in fixture_plan['local_files'].items():need(identity(fixture_result.parent.parent/row[0])==row[1],'Frozen reference preparation source')
    for name,row in fixture['provenance']['files'].items():checked(row)
    for name,row in plan['inputs'].items():need({k:row[k] for k in ('bytes','sha256')}==fixture['outputs']['solver-only/'+name],'Same prepared solver input '+name)
    for name,row in audit['references'].items():need({k:row[k] for k in ('bytes','sha256')}==fixture['outputs']['reference/'+name+'-reference.npz'],'Same prepared reference '+name)
    need({k:audit['source_system'][k] for k in ('bytes','sha256')}==fixture['outputs']['source/system.npz'],'Same prepared original source')
    h=sparse.load_npz(checked(plan['inputs']['h32_csr.npz']));vectors=archive(checked(plan['inputs']['solver-inputs.npz']));perm=archive(checked(plan['inputs']['permutation.npz']))
    need(h.shape==(105,105) and h.nnz==4239 and h.dtype==np.dtype('f4') and h.has_canonical_format and (h-h.T).nnz==0,'Full represented105 matrix')
    need(set(vectors)=={'chi','B','w'} and all(v.dtype==np.dtype('f4') and v.shape==(105,) for v in vectors.values()),'Only solver vectors')
    need(set(perm)=={'new_to_old','old_to_new'} and all(np.array_equal(v,np.arange(105)) for v in perm.values()),'Original atom order')
    src=archive(checked(audit['source_system']));need(set(src)=={'h64','chi64'} and src['h64'].dtype==src['chi64'].dtype==np.dtype('f8'),'Complete original FP64 source')
    need(src['h64'].shape==(105,105) and src['chi64'].shape==(105,),'Source shape')
    same(h.toarray(),src['h64'].astype('f4'),'Every represented coefficient exact cast');same(vectors['chi'],src['chi64'].astype('f4'),'Every represented chi exact cast')
    same(vectors['B'],(1/h.diagonal().astype('f8')).astype('f4'),'Jacobi inverse');same(vectors['w'],vectors['B'],'Constraint weight')
    refpath=checked(audit['reference_module']);need(identity(refpath)['sha256']==REF_SHA,'Pinned reference checker only')
    spec=importlib.util.spec_from_file_location('cho_saved_reference_checker',refpath);ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
    refs={};metrics={}
    for name,matrix,chi in [('represented',h.astype('f8'),vectors['chi'].astype('f8')),('source',sparse.csr_matrix(src['h64']),src['chi64'])]:
        refs[name]=archive(checked(audit['references'][name]));m,g=ref.reference_metrics(matrix,chi,refs[name]);need(all(g.values()),'All saved '+name+' reference gates')
        need(m==fixture['references'][name]['metrics'] and g==fixture['references'][name]['gates'],'Exact saved reference validation replay')
        need(m['lambda_plus_u_abs']<=1e-10*max(1.,abs(float(refs[name]['lambda_kkt']))),'KKT multiplier sign')
        need(fixture['counts'][name]==dict(factorizations_started=2,factorizations_completed=2,solve_calls_started=2,solve_calls_completed=2,scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4),'Bounded prepared reference work')
        need(fixture['SPD'][name]['cholesky_pass'] is True and fixture['SPD'][name]['minimum_cholesky_diagonal']>0,'Recorded SPD preparation check')
        metrics[name]=m
    return h,vectors,src,refs,metrics

def verify_plan(expected,audit_sha):
    need(identity(HOST/'plan.json')['sha256']==expected and identity(HOST/'audit-inputs.json')['sha256']==audit_sha,'Explicit frozen solver/audit contracts')
    plan=read(HOST/'plan.json');audit=read(HOST/'audit-inputs.json')
    need(plan['cases']==plan['case_order']==list(CASES) and plan['n']==105 and plan['nnz']==4239
        and plan['width']==7 and plan['height']==5 and plan['rows_per_owner']==3
        and plan['online_tolerance']==5e-7 and plan['offline_residual_tolerance']==plan['offline_charge_tolerance']==1e-6
        and plan['neutrality_tolerance']==NEUTRAL and plan['period']==16 and plan['maxiter']==200 and plan['automatic_retry'] is False,'Fixed matched two-case policy')
    for group in ('inputs','core_modules','dependencies'):
        for row in plan[group].values():checked(row)
    for n,w in plan['local_files'].items():need(identity(HOST/n)==w,'Frozen runner source '+n)
    need(plan['reference_read_by_solver'] is False and plan['cold_start'] is True and plan['identity_order'] is True,'No reference feedback/warm start')
    need(plan['audit_inputs_identity']==identity(HOST/'audit-inputs.json'),'Prospectively frozen separate audit contract')
    return plan,audit

def audit_case(plan,case,problem_data):
    path=HOST/'cases'/case;result=read(path/'result.json');arrays=archive(path/'vectors.npz');capture=read(HOST/('capture-'+case+'-v1')/'result.json')
    need(result['plan']==identity(HOST/'plan.json') and result['vectors']==identity(path/'vectors.npz') and result['runner']==identity(HOST/'run_case.py'),'Exact source/result/vector joins')
    intent=read(path/'intent.json');need(intent==dict(plan=identity(HOST/'plan.json'),case_id=case,runner=identity(HOST/'run_case.py'),attempts=1),'Single frozen-case intent')
    need(result['case_id']==case and result['reference_read_by_solver'] is False and result['scientific_attempts']==1,'One reference-free trajectory')
    need(capture['processes']==1 and capture['limit_seconds']==120 and capture['known_terminated'] is True,'Closed bounded child')
    cmd=capture['command'];need(len(cmd)==7 and Path(cmd[2]).resolve()==(HOST/'run_case.py').resolve() and cmd[1]=='-B'
        and cmd[3:]==['--plan-sha256',identity(HOST/'plan.json')['sha256'],'--case-id',case],'Exact watchdog command')
    identities={n:identity(path/n) for n in ('intent.json','result.json','vectors.npz')}
    base=dict(case_id=case,qualified=False,candidate_status=result['status'],source_case_files=identities,
        watchdog=identity(HOST/('capture-'+case+'-v1')/'result.json'),reported_counts=result['counts'],native_prediction=False,native_execution=False)
    if result['status'] not in ('ONLINE_CANDIDATE_RETURNED','ITERATION_CAP') or capture['failure'] is not None or result.get('error') or result.get('traceback'):
        return base|dict(status='AUDITED_INCOMPLETE_OR_FAILED_OUTCOME_RETAINED',endpoint=None,ledger=None,complete_path_qualified=False)
    need(capture['returncode']==(0 if result['status']=='ONLINE_CANDIDATE_RETURNED' else 2),'Recorded outcome/exit agree')
    h,vectors,src,refs,reference_metrics=problem_data
    counts=ledger(result,case);replay=checkpoint_replay(arrays,result,vectors['chi'])
    q=regular(arrays['last_q']);need(q.shape==(105,),'Full endpoint');same(q,arrays['checkpoint_q_after'][-1],'Final iterate is last paid checkpoint')
    endpoint=quality(h.astype('f8'),vectors['chi'].astype('f8'),q.astype('f8'),refs['represented']['q_kkt'])
    source=quality(sparse.csr_matrix(src['h64']),src['chi64'],q.astype('f8'),refs['source']['q_kkt'])
    last=result['checkpoints'][-1];online=result['endpoint_online']
    need(all(online[n]==last[n] for n in ('eta_online','charge_sum_online','charge_l1_online','xi_online')),'Last online record')
    declared=bool(online['eta_online']<=float(ONLINE) and online['xi_online']<=NEUTRAL)
    need(declared==last['online_candidate']==(result['status']=='ONLINE_CANDIDATE_RETURNED'),'Strict online gate/return')
    if result['status']=='ITERATION_CAP':need(counts['updates']==200,'Fixed cap reached')
    return base|dict(status='PASS_SAVED_CHO105_ENDPOINT_CHECKPOINT_AND_LEDGER_AUDITED',qualified=bool(declared and endpoint['offline_joint_pass']),
        endpoint=endpoint,source_H64_endpoint_diagnostic=source,ledger=counts,checkpoint_replay=replay,reference_metrics=reference_metrics,
        full_recurrence_replayed=False,FP32_H_products_replayed=False,complete_path_qualified=True,original_acceptance_system='represented_H32_chi32')

def audit_all(expected,audit_sha):
    plan,audit=verify_plan(expected,audit_sha);data=problem(plan,audit);out=[]
    for case in CASES:
        try:out.append(audit_case(plan,case,data))
        except Exception as exc:out.append(dict(case_id=case,status='FAIL_SAVED_EVIDENCE_AUDIT',qualified=False,error=repr(exc)))
    verify_plan(expected,audit_sha)
    return dict(status='PASS_BOTH_CHO105_OUTCOMES_AUDITED' if all(v['status'].startswith(('PASS_','AUDITED_')) for v in out) else 'FAIL_CHO105_CLOSED_COHORT_AUDIT',
        cases=out,case_denominator=2,qualified_cases=sum(v['qualified'] for v in out),plan_sha256=expected,audit_inputs_sha256=audit_sha,
        scientific_factorizations_executed=0,solver_trajectories_executed=0,native_execution=False,performance_claimed=False,
        scope='Saved endpoints/checkpoint arithmetic/source ledgers; no full recurrence or FP32 H-product replay; two complete-system cold host controls only.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--audit-inputs-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();need(not a.output.exists(),'Fresh additive audit');report=audit_all(a.plan_sha256,a.audit_inputs_sha256)
    with a.output.open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps(report,indent=2));raise SystemExit(0 if report['status']=='PASS_BOTH_CHO105_OUTCOMES_AUDITED' else 2)
