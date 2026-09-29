"""Audit stored completed dual traces. Never imports or reruns a solver."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;WS=ROOT.parents[1]
PREVIOUS=ROOT.parent/'saved_control_accuracy_screen_v1'
PREP_SHA='b1c246c44cdc10f1afd8d7855147b72c257c2ef8f20af670fa53e1489008fa64'
BATCH_SHA='9b3e7a03e0e8476a3c921cac5e675824f0e1ff7ef0ca85b869ad767924397534'
PRIOR_PREP='6e4e50db01c1fb771634d9059b1488b369ea2efe64a575c5b5cdc925a9a90452'
PRIOR_BATCH='8c72c6b9555158b17f53b1b41ba28430a53669654f9be2110c5de40f9e410344'
PRIOR_AUDIT='8b76b91b9e2fc141b2bbb77c8a5d0e49d04fe25bc3ca1ef4ffd210d611aba0ef'
H_SHA='7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236'
V_SHA='48498d4f7561b66f2e0107462cf8651713596ee759e1ba06dfdfc9bdf2096e49'
REF_SHA='2752b5f70a18ee55aeed15096abf47f8050326cdc5d1a8b8e561f7207c8093ed'
PINS={'base_contract.py':'b6b1045b814cc94ba8f29324f4dbda71074e6a2087e8c02bd836c2d0141897cf',
      'dual_core.py':'4af5c40aa1aec4457650a2bbd162049e899848fd0d67ab0a0b577b4c23da11d1',
      'inputs.py':'a9639c6800e9bdc1ee788c673d5effa3c38315486c59756005603d941b357e68',
      'screen.py':'9611416a57d5bf05f4cce10a7e0bc7d7c7f6ca17df6966e9c7f1df9f79dea0bf',
      'PLAN.md':'19c7c6b0e94adef0aebadf4f50f1f760ce561462c8495f188481f60e2079bf22'}
CASES=('jacobi','strength_greedy_r3')
GLOBAL_REDUCTIONS=('sum_initial_projection','norm_joint_rhs','sum_s','sum_t','sum_certificate_projection',
                   'norm_certificate','sum_neutrality','max_charge_error')
RHS_REDUCTIONS=('norm_rhs','norm_recursive','norm_aux_certificate','dot_rho','dot_pHp','dot_pnorm_diagnostic')


def require(ok,message):
    if not bool(ok):raise ValueError(message)
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(path):return json.loads(Path(path).read_bytes())
def arrays(path):
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
def same(a,b,message):require(np.asarray(a).shape==np.asarray(b).shape and np.array_equal(a,b),message)
def near(a,b,message):
    a,b=np.asarray(a),np.asarray(b)
    require(a.shape==b.shape and np.isfinite(a).all() and np.isfinite(b).all(),message+' shape/finite')
    require(np.all(np.abs(a-b)<=3e-12*np.maximum(1.,np.maximum(np.abs(a),np.abs(b)))),message+' arithmetic')
def project(v):return v-math.fsum(v)/len(v)
def metrics(h,chi,q,qref,denom):
    hq=h@q;gradient=hq+chi;stationarity=project(gradient)
    values=dict(true_eta=float(np.linalg.norm(stationarity)/denom),charge_error_max=float(np.max(np.abs(q-qref))),neutrality_abs=abs(math.fsum(q)))
    return values,hq,gradient,stationarity
def passed(values,tol):return values['true_eta']<=tol and values['charge_error_max']<=tol and values['neutrality_abs']<=1e-10


def nofreeze_counts(rounds,continue_recurrence):
    """Closed-form ledger for this observed no-freeze completed-trace branch."""
    k=rounds;b=max(0,k-1)+int(continue_recurrence and k>0)
    c=dict(sum_initial_projection=1,norm_joint_rhs=1,sum_s=k,sum_t=k,sum_certificate_projection=k,
           norm_certificate=k+1,sum_neutrality=k+1,max_charge_error=k+1,H_charge_certificate=k,
           pair_attempts=k,completed_pair_rounds=k,scalar_reconstruction_divisions=k,scalar_projection_divisions=k+1,
           scalar_joint_ratio_divisions=k+1,scalar_lambda_negations=k,charge_axpy=k,gradient_add=k,
           projection_vector_subtractions=k+1,B_setup_actions=0,C_actions=0,residual_replacements=0,
           restarts=0,q_reprojections=0,auxiliary_unfreezes=0)
    for label in ('s','t'):
        values=dict(norm_rhs=1,norm_recursive=k,norm_aux_certificate=0,dot_rho=1+b,dot_pHp=k,dot_pnorm_diagnostic=k,
                    H_krylov=k,H_aux_certificate=0,B_initial_actions=1,B_recurrence_actions=b,attempts=k,updates=k,
                    x_axpy=k,r_axpy=k,p_axpy=b,aux_residual_subtractions=0,scalar_alpha_divisions=k,scalar_beta_divisions=b,
                    scalar_residual_ratio_divisions=k,freeze_candidates=0,false_freeze_candidates=0,freezes=0)
        c.update({label+'_'+key:value for key,value in values.items()})
    return dict(c,H_total=3*k,B_total_actions=2+2*b,logical_scalar_reductions=sum(c[n] for n in GLOBAL_REDUCTIONS)+sum(c[l+'_'+n] for l in ('s','t') for n in RHS_REDUCTIONS),scalar_updates=2*k)


def numerical_trace(path,h,chi,qref,groups,case,result):
    n=len(chi);denom=float(np.linalg.norm(project(chi)))
    require(denom>0 and result['status']=='PASS_TIGHT_JOINT_GATE' and result['error'] is None,'Complete successful source trajectory')
    require(result['freeze_tolerance']==1e-12 and result['max_pair_rounds']==500,'Frozen policy')
    k=int(result['last_completed_pair']);require(0<k<=500 and result['last_attempted_pair']==k,'Completed pair cap')
    require(result['frozen']=={'s':False,'t':False},'Observed no-freeze branch')
    expected_names=['initial']+[f'pair-{i:04d}' for i in range(1,k+1)]
    require([item['name'] for item in result['checkpoints']]==expected_names,'Complete ordered checkpoint inventory')
    records=[]
    for item in result['checkpoints']:
        require(item['npz']=='trace/'+item['name']+'.npz' and item['json']=='trace/'+item['name']+'.json','Safe exact checkpoint names')
        npz,jp=path/item['npz'],path/item['json']
        require(sha(npz)==item['npz_sha256'] and sha(jp)==item['json_sha256'],'Checkpoint custody')
        record=read(jp);require(record['arrays_sha256']==sha(npz),'JSON binds arrays')
        a=arrays(npz)
        for name,v in a.items():require(v.dtype==np.dtype('f8') and np.isfinite(v).all() and v.shape in ((),(n,)),'Finite trace FP64 ABI '+name)
        records.append((a,record))
    require({p.name for p in (path/'trace').iterdir()}=={name+'.'+ext for name in expected_names for ext in ('npz','json')},'Exact trace closure')
    require(sha(path/'preconditioner.npz')==result['preconditioner_sha256'],'Factor custody')
    factor=arrays(path/'preconditioner.npz');same(factor['groups'],groups,'Same placed memberships');same(factor['diagonal'],h.diagonal(),'Source diagonal')
    require(groups.shape==(n//3,3) and np.array_equal(np.sort(groups.ravel()),np.arange(n)),'Complete3-row grouping')
    inverse=None
    if case=='jacobi':require(set(factor)=={'groups','diagonal'},'Jacobi factor inventory')
    else:
        require(set(factor)=={'groups','diagonal','cholesky_lower'},'Block factor inventory')
        blocks=np.array([h[rows][:,rows].toarray() for rows in groups]);lower=factor['cholesky_lower']
        same(lower,np.tril(lower),'Triangular stored factors');require(np.all(np.diagonal(lower,axis1=1,axis2=2)>0),'Positive factor diagonal')
        near(lower@lower.transpose(0,2,1),blocks,'Source3x3 factor reconstruction')
        inverse=np.linalg.inv(blocks) # independent small-block witness; no full-system inverse
    def b_action(v):
        if inverse is None:return v/h.diagonal()
        z=np.empty(n);z[groups]=np.einsum('bij,bj->bi',inverse,v[groups]);return z
    initial,record=records[0]
    required={'q','projected_chi'}|{l+'_'+f for l in ('s','t') for f in ('b','rho','bnorm','x_initial','r_initial','p_initial','z_initial')}
    require(set(initial)==required,'Exact initial arrays')
    same(initial['q'],np.zeros(n),'Zero q start');same(initial['projected_chi'],project(chi),'Initial projected chi')
    near(record['denominator'],denom,'Fixed joint normalization')
    initial_metrics=dict(true_eta=1.,charge_error_max=float(np.max(np.abs(qref))),neutrality_abs=0.)
    for key in initial_metrics:near(record['metrics'][key],initial_metrics[key],'Initial quality '+key)
    require(record['counts']==nofreeze_counts(0,False),'Initial full count ledger')
    states={}
    for label,rhs in [('s',-chi),('t',-np.ones(n))]:
        same(initial[label+'_b'],rhs,'Actual auxiliary RHS sign');same(initial[label+'_r_initial'],rhs,'Initial residual');same(initial[label+'_x_initial'],np.zeros(n),'Initial auxiliaryzero')
        near(initial[label+'_z_initial'],b_action(rhs),'Initial B action');same(initial[label+'_p_initial'],initial[label+'_z_initial'],'Initial p=z')
        rho=float(np.dot(rhs,initial[label+'_z_initial']));bnorm=float(np.linalg.norm(rhs))
        near(initial[label+'_rho'],rho,'Initial rho');near(initial[label+'_bnorm'],bnorm,'Initial RHS norm');require(rho>0 and bnorm>0,'Positive initial products')
        states[label]=dict(x=initial[label+'_x_initial'],r=rhs,p=initial[label+'_p_initial'],z=initial[label+'_z_initial'],rho=float(initial[label+'_rho']),bnorm=bnorm)
    expected_q=initial['q'];milestones={'primary':None,'sensitivity':None};minimum_recursive={'s':math.inf,'t':math.inf}
    for step,(a,r) in enumerate(records[1:],1):
        terminal=step==k
        require(r['pair_round']==step and r['status']=='COMPLETED_PAIR' and r['active_before']=={'s':True,'t':True} and r['frozen_after']=={'s':False,'t':False},'Complete active pair')
        required={'q_before','q_after','Hq','true_gradient','true_stationarity'}
        for label in ('s','t'):
            required|={label+'_'+f for f in ('x_before','r_before','p_before','z_before','Hp','x_updated','r_updated','x_after','r_after','p_after','z_after')}
            if not terminal:required|={label+'_z_next',label+'_p_next'}
        require(set(a)==required,'Exact no-hidden-freeze or repair arrays')
        same(a['q_before'],expected_q,'Continuous q')
        for label in ('s','t'):
            st=states[label];rr=r['rhs'][label]
            require(set(rr)==({'frozen_before','pnorm2','pHp','rho','alpha','recursive_relative','status'}|({'rho_next','beta'} if not terminal else set())),'Exact active RHS scalar fields')
            require(rr['frozen_before'] is False and rr['status']=='UPDATED','Observed active un-frozen RHS')
            for field in ('x','r','p','z'):same(a[label+'_'+field+'_before'],st[field],'Continuous '+label+field)
            hp=h@a[label+'_p_before'];near(a[label+'_Hp'],hp,'Canonical stored Hp')
            pp=float(np.dot(a[label+'_p_before'],a[label+'_p_before']));php=float(np.dot(a[label+'_p_before'],hp))
            near(rr['pnorm2'],pp,'Diagnostic p norm');near(rr['pHp'],php,'Curvature');near(rr['rho'],st['rho'],'Continuous rho')
            require(pp>0 and php>0 and st['rho']>0,'Encountered positive products')
            near(rr['alpha'],st['rho']/php,'Alpha recurrence')
            same(a[label+'_x_updated'],a[label+'_x_before']+rr['alpha']*a[label+'_p_before'],'Auxiliary x update bits')
            same(a[label+'_r_updated'],a[label+'_r_before']-rr['alpha']*a[label+'_Hp'],'Auxiliary r update bits')
            recnorm=float(np.linalg.norm(a[label+'_r_updated'])/st['bnorm']);near(rr['recursive_relative'],recnorm,'Recursive residual norm')
            require(recnorm>1e-12,'No omitted auxiliary freeze candidate')
            minimum_recursive[label]=min(minimum_recursive[label],recnorm)
            same(a[label+'_x_after'],a[label+'_x_updated'],'No post-update x mutation');same(a[label+'_r_after'],a[label+'_r_updated'],'No residual replacement')
            st.update(x=a[label+'_x_after'],r=a[label+'_r_after'])
            if not terminal:
                near(a[label+'_z_next'],b_action(st['r']),'Independent B action')
                newrho=float(np.dot(st['r'],a[label+'_z_next']));near(rr['rho_next'],newrho,'Next rho');require(newrho>0,'Positive new rho')
                near(rr['beta'],newrho/st['rho'],'Beta recurrence')
                same(a[label+'_p_next'],a[label+'_z_next']+rr['beta']*a[label+'_p_before'],'p update bits')
                st.update(p=a[label+'_p_next'],z=a[label+'_z_next'],rho=rr['rho_next'])
            for field in ('p','z'):same(a[label+'_'+field+'_after'],st[field],'Final or continuous direction')
        sum_s=math.fsum(states['s']['x']);sum_t=math.fsum(states['t']['x']);require(sum_t<0,'Negative raw-ones denominator')
        near(r['sum_s'],sum_s,'sum(s)');near(r['sum_t'],sum_t,'sum(t)');near(r['u'],sum_s/sum_t,'u');near(r['lambda_kkt'],-r['u'],'KKT multiplier sign')
        same(a['q_after'],states['s']['x']-r['u']*states['t']['x'],'Charge reconstruction bits')
        m,hq,grad,sta=metrics(h,chi,a['q_after'],qref,denom)
        near(a['Hq'],hq,'True source Hq');near(a['true_gradient'],grad,'True gradient');near(a['true_stationarity'],sta,'True projected stationarity')
        for key in m:near(r['metrics'][key],m[key],'True joint metric')
        for name,tol in [('primary',1e-6),('sensitivity',1e-8)]:
            if milestones[name] is None and passed(m,tol):milestones[name]=dict(pair_round=step,metrics=m.copy(),counts=nofreeze_counts(step,False))
        require(terminal==passed(m,1e-8),'Stop exactly at first tight joint crossing')
        require(r['counts']==nofreeze_counts(step,not terminal),'All per-pair counts including diagnostics')
        expected_q=a['q_after']
    require(result['counts']==nofreeze_counts(k,False),'Final count ledger')
    for name,expected in milestones.items():
        require(expected is not None,'Both first joint milestones reached');captured=result['milestones'][name]
        require(captured['pair_round']==expected['pair_round'] and captured['counts']==expected['counts'],'First joint milestone costs')
        for key in expected['metrics']:near(captured['metrics'][key],expected['metrics'][key],'Milestone accuracy')
    endpoint=arrays(path/'endpoint.npz');require(sha(path/'endpoint.npz')==result['endpoint_sha256'],'Endpoint custody')
    require(set(endpoint)=={'q','s','t','q_error_last_certified'},'Endpoint array inventory')
    same(endpoint['q'],expected_q,'Endpoint q');same(endpoint['q_error_last_certified'],expected_q-qref,'Endpoint error')
    for label in ('s','t'):same(endpoint[label],states[label]['x'],'Endpoint auxiliary')
    require(result['endpoint_q_matches_latest_auxiliaries'] is True,'No uncaptured partial pair')
    near(result['u'],r['u'],'Final u');near(result['lambda_kkt'],r['lambda_kkt'],'Final lambda')
    for key in m:near(result['final_metrics'][key],m[key],'Final quality')
    require(result['global_spd_certificate'] is False and result['performance_result'] is None and result['new_reference_H_calls']==0 and result['standard_partition_comparison_complete'] is False,'Scope gates')
    return dict(case_id=case,status=result['status'],pair_rounds=k,scalar_updates=2*k,milestones=milestones,counts=result['counts'],
                final_metrics=m,minimum_recursive_rhs_ratios=minimum_recursive,auxiliary_freezes=0,audited_checkpoints=k+1,
                audit_only_H_applications=3*k,reference_recomputed=False)


def audit():
    prep_path=ROOT/'preparation-v1/preparation.json';batch_path=ROOT/'batch-v1/batch.json'
    require(sha(prep_path)==PREP_SHA and sha(batch_path)==BATCH_SHA,'Parent-sealed preparation and completed batch')
    prep,batch=read(prep_path),read(batch_path);pr=prep_path.parent;br=batch_path.parent
    require(prep['scripts']==PINS,'Reviewed source pins')
    for file,pin in PINS.items():require(sha(ROOT/file)==pin,'Source code unchanged')
    require(prep['schema']=='quality-matched-dual-fp64-preparation-v1' and prep['status']=='PASS_PREPARATION_NO_SOLVES' and prep['case_ids']==list(CASES),'Prepared two-case contract')
    require(prep['max_pair_rounds']==500 and prep['freeze_tolerance']==1e-12 and prep['maximum_new_case_seconds']==120 and prep['maximum_new_solver_seconds']==240 and prep['new_reference_H_calls']==0,'Fixed limits/reference reuse')
    require(prep['milestones']==[dict(name=name,true_eta=tol,max_charge_error=tol,absolute_neutrality=1e-10) for name,tol in [('primary',1e-6),('sensitivity',1e-8)]],'Exact common quality targets')
    require(prep['standard_partition_comparison_complete'] is False,'Missing METIS comparison retained')
    source_pins=prep['source_inputs'];require(len(source_pins)==92,'Prepared custody extent')
    for p,digest in source_pins.items():require(sha(p)==digest,'Preserved input/source custody')
    require(sha(PREVIOUS/'preparation-v1/preparation.json')==PRIOR_PREP and sha(PREVIOUS/'batch-v1/batch.json')==PRIOR_BATCH and sha(PREVIOUS/'review/actual-audit-v1/result.json')==PRIOR_AUDIT,'Prior independently audited source/control pins')
    oldprep=read(PREVIOUS/'preparation-v1/preparation.json');oldbatch=read(PREVIOUS/'batch-v1/batch.json');oldaudit=read(PREVIOUS/'review/actual-audit-v1/result.json')
    require(oldaudit['status']=='PASS_INDEPENDENT_FOUR_SAVED_CONTROL_AUDIT','Prior numerical/traffic qualification')
    require(batch['partition_cases']==prep['prior']['partition_cases']==oldbatch['partition_cases']==oldprep['partition_cases'],'All six adverse partition states unchanged')
    require(batch['status']=='COMPLETE_TWO_DUAL_CONTROL_SCREEN' and batch['standard_partition_comparison_complete'] is False and batch['unrun_case_ids']==[],'Two complete cases only')
    require([c['case_id'] for c in batch['cases']]==list(CASES),'Fixed case order')
    for file,key in [('groups.npz','groups_sha256'),('problem.npz','problem_sha256')]:require(sha(pr/file)==prep[key],'Prepared array identities')
    groups=arrays(pr/'groups.npz');problem=arrays(pr/'problem.npz');oldgroups=arrays(PREVIOUS/'preparation-v1/groups.npz')
    require(tuple(groups)==CASES and set(problem)=={'chi','q_reference'},'Prepared exact array keys')
    for case in CASES:same(groups[case],oldgroups[case],'Unchanged projected-control membership/placement')
    source=WS/'water3000_source_qualification_20260909/v1'
    for rel,pin in [('validation-v1/source_hessian_csr.npz',H_SHA),('validation-v1/source_vectors.npz',V_SHA),('reference-audit-v1/reference_vectors.npz',REF_SHA)]:require(sha(source/rel)==pin,'Original source/reference pins')
    h=sparse.load_npz(source/'validation-v1/source_hessian_csr.npz');v=arrays(source/'validation-v1/source_vectors.npz');reference=arrays(source/'reference-audit-v1/reference_vectors.npz')
    chi,qref=v['raw_atom_values'][:,0],reference['q_kkt']
    same(problem['chi'],chi,'Source chi');same(problem['q_reference'],qref,'Independent same-H KKT reference')
    require(h.shape==(3000,3000) and h.nnz==1259866 and h.dtype==np.dtype('f8') and h.has_canonical_format and h.has_sorted_indices,'Canonical H64 source')
    intent=read(br/'intent.json');require(intent['case_ids']==list(CASES) and intent['scripts']==PINS and intent['preparation_sha256']==PREP_SHA and intent['no_retries'] is True,'Fixed no-retry batch intent')
    results=[];elapsed=0.
    for process,case in zip(batch['cases'],CASES):
        require(process['result_accepted'] is True and process['returncode']==0 and process['status']==process['reported_status']=='PASS_TIGHT_JOINT_GATE','Completed accepted child')
        require(process['allowance_seconds']==min(120.,763.9798823980236-elapsed,240-elapsed),'Shared reduced allowance')
        seconds=process['subprocess_wall_seconds'];require(math.isfinite(seconds) and 0<=seconds<=process['allowance_seconds'],'Observed child under allowance')
        elapsed+=seconds;path=br/case;result=read(path/'result.json')
        require(sha(path/'result.json')==process['result_sha256'],'Returned result pin')
        require(read(br/(case+'-capture/result.json'))==process,'Captured child receipt closure')
        require(result['case_id']==case and result['preparation_sha256']==PREP_SHA and result['source_matrix_sha256']==H_SHA,'Case source/preparation binding')
        ci=read(path/'intent.json');require(ci['case_id']==case and ci['preparation_sha256']==PREP_SHA and ci['scripts']==PINS and ci['allowance_seconds']==process['allowance_seconds'],'Case intent')
        require(0<=result['peak_sampled_rss_bytes']<=2*1024**3 and 0<=result['host_case_seconds']<=seconds,'Captured case resource/time')
        review=numerical_trace(path,h,chi,qref,groups[case],case,result);review['child_wall_seconds']=seconds
        require({p.name for p in path.iterdir()}=={'trace','intent.json','preconditioner.npz','endpoint.npz','result.json'},'Case file closure')
        results.append(review)
    expected_budget=dict(partition_seconds=126.38024930197571,prior_saved_control_seconds=9.639868300000671,new_dual_case_seconds=elapsed,
        shared_limit_seconds=900,remaining_seconds=900-126.38024930197571-9.639868300000671-elapsed,maximum_new_solver_seconds=240)
    require(batch['shared_budget']==expected_budget and elapsed<=240,'Original full budget including new observations')
    require(intent['shared_budget']==dict(expected_budget,new_dual_case_seconds=0.,remaining_seconds=763.9798823980236),'Initial budget is not reset')
    comparisons=[]
    for result in results:
        previous=next(item for item in oldaudit['cases'] if item['case_id']==result['case_id'])
        for gate in ('primary','sensitivity'):
            d=result['milestones'][gate];p=previous['milestones'][gate];dc,pc=d['counts'],p['counts']
            comparisons.append(dict(case_id=result['case_id'],gate=gate,dual_pair_rounds=d['pair_round'],projected_updates=p['iteration'],
                dual_krylov_scalar_H=dc['s_H_krylov']+dc['t_H_krylov'],projected_krylov_scalar_H=pc['H_krylov'],
                dual_certificate_scalar_H=dc['H_charge_certificate']+dc['s_H_aux_certificate']+dc['t_H_aux_certificate'],projected_certificate_scalar_H=pc['H_certificate'],
                dual_total_scalar_H=dc['H_total'],projected_total_scalar_H=pc['H_total'],
                dual_B_actions=dc['B_total_actions'],projected_B_actions=pc['B_total_actions'],
                dual_logical_scalar_reductions=dc['logical_scalar_reductions'],projected_logical_scalar_reductions=pc['logical_scalar_reductions'],
                dual_pnorm_diagnostic_reductions=dc['s_dot_pnorm_diagnostic']+dc['t_dot_pnorm_diagnostic'],
                projected_curvature_pnorm_diagnostic_reductions=pc['dot_pHp_diagnostic']+pc['dot_pnorm_diagnostic'],
                dual_metrics=d['metrics'],projected_metrics=p['metrics']))
    return dict(status='PASS_INDEPENDENT_QUALITY_MATCHED_DUAL_ACTUAL',preparation_sha256=PREP_SHA,batch_sha256=BATCH_SHA,
        source_matrix_sha256=H_SHA,cases=results,comparisons=comparisons,shared_budget=expected_budget,source_input_files=92,
        audited_checkpoints=sum(x['audited_checkpoints'] for x in results),audit_only_H_applications=sum(x['audit_only_H_applications'] for x in results),
        standard_partition_comparison_complete=False,iterative_solver_called=False,source_reference_solve_called=False,
        scope='Read-only numerical/custody audit of two completed no-freeze traces. Extra audit H products are separate from experiment counts. Counts are logical CPU work, not measured device latency or communication.',
        numerical_check_tolerance='3e-12*max(1,abs(a),abs(b)) for arithmetic cross-checks; exact custody and linked update arrays; actual quality predicates independently recomputed without tolerance.')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture-complete',required=True,action='store_true');p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir();record=dict(status='FAIL_INDEPENDENT_DUAL_ACTUAL_AUDIT')
    try:record.update(audit())
    except Exception as exc:record['error']=repr(exc)
    record['auditor_sha256']=sha(__file__)
    with (args.output/'result.json').open('x') as f:json.dump(record,f,indent=2,allow_nan=False)
    print(json.dumps(record,indent=2));raise SystemExit(0 if record['status'].startswith('PASS') else 2)
