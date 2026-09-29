"""Two ordinary FP64 PCG recurrences, fixed joint charge-quality screen."""
import math
import numpy as np
from base_contract import require,CholeskyBlocks,MILESTONES,NEUTRALITY

FREEZE_TOL=1e-12
LABELS=('s','t')
RHS_REDUCTIONS=('norm_rhs','norm_recursive','norm_aux_certificate','dot_rho','dot_pHp','dot_pnorm_diagnostic')
GLOBAL_REDUCTIONS=('sum_initial_projection','norm_joint_rhs','sum_s','sum_t','sum_certificate_projection',
                   'norm_certificate','sum_neutrality','max_charge_error')
def counters():
    c={name:0 for name in GLOBAL_REDUCTIONS+('H_charge_certificate','pair_attempts','completed_pair_rounds',
        'scalar_reconstruction_divisions','scalar_projection_divisions','scalar_joint_ratio_divisions','scalar_lambda_negations',
        'charge_axpy','gradient_add','projection_vector_subtractions','B_setup_actions','C_actions',
        'residual_replacements','restarts','q_reprojections','auxiliary_unfreezes')}
    for label in LABELS:
        for name in RHS_REDUCTIONS+('H_krylov','H_aux_certificate','B_initial_actions','B_recurrence_actions','attempts','updates',
            'x_axpy','r_axpy','p_axpy','aux_residual_subtractions','scalar_alpha_divisions','scalar_beta_divisions',
            'scalar_residual_ratio_divisions','freeze_candidates','false_freeze_candidates','freezes'):
            c[label+'_'+name]=0
    return c
def snapshot(c):
    h=sum(c[label+'_H_krylov']+c[label+'_H_aux_certificate'] for label in LABELS)+c['H_charge_certificate']
    b=sum(c[label+'_B_initial_actions']+c[label+'_B_recurrence_actions'] for label in LABELS)
    reductions=sum(c[name] for name in GLOBAL_REDUCTIONS)+sum(c[label+'_'+name] for label in LABELS for name in RHS_REDUCTIONS)
    return dict(c,H_total=h,B_total_actions=b,logical_scalar_reductions=reductions,
                scalar_updates=sum(c[label+'_updates'] for label in LABELS))
def observe(h,chi,qref,base,maxiter=500,checkpoint=None,guard=None):
    chi=np.asarray(chi);qref=np.asarray(qref);n=len(chi)
    require(chi.dtype==qref.dtype==np.dtype('f8') and chi.shape==qref.shape==(n,) and n==base.n,'FP64 vector ABI')
    require(h.shape==(n,n) and np.isfinite(chi).all() and np.isfinite(qref).all(),'Problem shape/finiteness')
    require(type(maxiter) is int and 0<maxiter<=500,'Pair-round cap')
    checkpoint=checkpoint or (lambda name,arrays,record:None);guard=guard or (lambda:None)
    c=counters();states={};milestones={name:None for name,_,_ in MILESTONES};trace=[];attempted=set()
    q=np.zeros(n,dtype='f8');u=None;lam=None;last_metrics=None;last_attempt=0;last_complete=0;q_consistent=True
    reason='BREAKDOWN_OR_ERROR';failure=None;initial={}
    def emit(name,arrays,record):
        require(name not in attempted,'Duplicate checkpoint attempt');attempted.add(name)
        item=dict(record,counts=snapshot(c));trace.append(dict(name=name,record=item));checkpoint(name,arrays,item)
    def state_arrays(where):
        out={}
        for label,st in states.items():
            for key in ('x','r','p','z'):
                if st.get(key) is not None:out[label+'_'+key+'_'+where]=st[key].copy()
        return out
    def metrics(gradient):
        c['sum_certificate_projection']+=1;c['scalar_projection_divisions']+=1;c['projection_vector_subtractions']+=1
        projected=gradient-math.fsum(gradient)/n
        require(np.isfinite(projected).all(),'Finite true stationarity')
        c['norm_certificate']+=1;c['sum_neutrality']+=1;c['max_charge_error']+=1
        norm=float(np.linalg.norm(projected));c['scalar_joint_ratio_divisions']+=int(denominator!=0)
        eta=norm/denominator if denominator else (0. if norm==0 else math.inf)
        result=dict(true_eta=eta,charge_error_max=float(np.max(np.abs(q-qref))),neutrality_abs=abs(math.fsum(q)))
        require(all(math.isfinite(v) for v in result.values()),'Finite joint metrics')
        return projected,result
    def check_milestones(values,step):
        for name,eta,qerror in MILESTONES:
            if milestones[name] is None and values['true_eta']<=eta and values['charge_error_max']<=qerror and values['neutrality_abs']<=NEUTRALITY:
                milestones[name]=dict(pair_round=step,metrics=values.copy(),counts=snapshot(c))
        return milestones['sensitivity'] is not None
    def apply_base(label,residual,initial=False):
        c[label+('_B_initial_actions' if initial else '_B_recurrence_actions')]+=1
        z=base.apply(residual);c[label+'_dot_rho']+=1;rho=float(np.dot(residual,z))
        return z,rho
    try:
        guard();c['sum_initial_projection']+=1;c['scalar_projection_divisions']+=1;c['projection_vector_subtractions']+=1
        projected_chi=chi-math.fsum(chi)/n;c['norm_joint_rhs']+=1;denominator=float(np.linalg.norm(projected_chi))
        # Initial gradient is chi exactly. No H*0, auxiliary solve or q division.
        c['norm_certificate']+=1;c['sum_neutrality']+=1;c['max_charge_error']+=1
        norm=float(np.linalg.norm(projected_chi));c['scalar_joint_ratio_divisions']+=int(denominator!=0)
        last_metrics=dict(true_eta=norm/denominator if denominator else 0.,charge_error_max=float(np.max(np.abs(q-qref))),neutrality_abs=abs(math.fsum(q)))
        initial=dict(q=q.copy(),projected_chi=projected_chi.copy())
        if check_milestones(last_metrics,0):reason='PASS_TIGHT_JOINT_GATE';emit('initial',initial,dict(metrics=last_metrics,denominator=denominator))
        else:
            require(denominator>0,'Zero projected RHS inconsistent with reference gate')
            for label,b in (('s',-chi),('t',-np.ones(n,dtype='f8'))):
                c[label+'_norm_rhs']+=1;bnorm=float(np.linalg.norm(b));require(bnorm>0 and math.isfinite(bnorm),'Positive finite auxiliary norm')
                z,rho=apply_base(label,b,True)
                states[label]=dict(b=b.copy(),x=np.zeros(n,dtype='f8'),r=b.copy(),z=z,p=z.copy(),rho=rho,bnorm=bnorm,frozen=False)
                initial[label+'_b']=b.copy();initial[label+'_rho']=np.array(rho);initial[label+'_bnorm']=np.array(bnorm)
                require(np.isfinite(z).all() and math.isfinite(rho) and rho>0,'Nonpositive/nonfinite '+label+' r^T B r')
            initial.update(state_arrays('initial'));emit('initial',initial,dict(metrics=last_metrics,denominator=denominator))
            for step in range(1,maxiter+1):
                last_attempt=step;payload=dict(q_before=q.copy(),**state_arrays('before'))
                record=dict(pair_round=step,status='PAIR_ATTEMPT_FAILED',rhs={},active_before={l:not states[l]['frozen'] for l in LABELS})
                try:
                    guard();c['pair_attempts']+=1
                    for label in LABELS:
                        st=states[label];rr=dict(frozen_before=st['frozen']);record['rhs'][label]=rr
                        if st['frozen']:rr['status']='FROZEN_NO_WORK';continue
                        guard();c[label+'_attempts']+=1;c[label+'_H_krylov']+=1;a=h@st['p'];payload[label+'_Hp']=a.copy()
                        c[label+'_dot_pnorm_diagnostic']+=1;pp=float(np.dot(st['p'],st['p']))
                        c[label+'_dot_pHp']+=1;curvature=float(np.dot(st['p'],a));rr.update(pnorm2=pp,pHp=curvature,rho=st['rho'])
                        require(np.isfinite(a).all() and math.isfinite(pp) and pp>0 and math.isfinite(curvature) and curvature>0,'Nonpositive/nonfinite '+label+' p^T H p')
                        c[label+'_scalar_alpha_divisions']+=1;alpha=st['rho']/curvature;rr['alpha']=alpha
                        c[label+'_x_axpy']+=1;st['x']=st['x']+alpha*st['p'];c[label+'_r_axpy']+=1;st['r']=st['r']-alpha*a;q_consistent=False
                        payload[label+'_x_updated']=st['x'].copy();payload[label+'_r_updated']=st['r'].copy()
                        require(np.isfinite(st['x']).all() and np.isfinite(st['r']).all(),'Finite '+label+' update')
                        c[label+'_updates']+=1;c[label+'_norm_recursive']+=1;c[label+'_scalar_residual_ratio_divisions']+=1
                        recursive=float(np.linalg.norm(st['r'])/st['bnorm']);rr.update(recursive_relative=recursive,status='UPDATED')
                        if recursive<=FREEZE_TOL:
                            c[label+'_freeze_candidates']+=1;c[label+'_H_aux_certificate']+=1;hx=h@st['x']
                            c[label+'_aux_residual_subtractions']+=1;true=st['b']-hx
                            c[label+'_norm_aux_certificate']+=1;c[label+'_scalar_residual_ratio_divisions']+=1
                            ratio=float(np.linalg.norm(true)/st['bnorm']);payload[label+'_Hx_freeze']=hx.copy();payload[label+'_true_residual_freeze']=true.copy()
                            require(np.isfinite(true).all() and math.isfinite(ratio),'Finite auxiliary freeze certificate')
                            rr['true_freeze_relative']=ratio
                            if ratio<=FREEZE_TOL:st['frozen']=True;c[label+'_freezes']+=1;rr['status']='FROZEN_TRUE_CERTIFICATE'
                            else:c[label+'_false_freeze_candidates']+=1;rr['status']='FALSE_RECURSIVE_FREEZE_CANDIDATE'
                    # Certify the represented charge directly; do not substitute a residual identity.
                    c['sum_s']+=1;sum_s=math.fsum(states['s']['x']);c['sum_t']+=1;sum_t=math.fsum(states['t']['x'])
                    require(math.isfinite(sum_s) and math.isfinite(sum_t) and sum_t<0,'Finite strictly negative t reconstruction denominator')
                    c['scalar_reconstruction_divisions']+=1;u=sum_s/sum_t;c['scalar_lambda_negations']+=1;lam=-u
                    c['charge_axpy']+=1;q=states['s']['x']-u*states['t']['x'];require(np.isfinite(q).all(),'Finite reconstructed charge')
                    q_consistent=True;record.update(sum_s=sum_s,sum_t=sum_t,u=u,lambda_kkt=lam)
                    c['H_charge_certificate']+=1;hq=h@q;c['gradient_add']+=1;gradient=hq+chi
                    projected,last_metrics=metrics(gradient);payload.update(q_after=q.copy(),Hq=hq.copy(),true_gradient=gradient.copy(),true_stationarity=projected.copy())
                    c['completed_pair_rounds']+=1;last_complete=step;record.update(status='COMPLETED_PAIR',metrics=last_metrics.copy())
                    reached=check_milestones(last_metrics,step)
                    if reached:reason='PASS_TIGHT_JOINT_GATE'
                    elif all(st['frozen'] for st in states.values()):reason='AUXILIARIES_FROZEN_WITHOUT_JOINT_TARGET'
                    elif step==maxiter:reason='CAP_WITHOUT_TIGHT_GATE'
                    else:
                        for label in LABELS:
                            st=states[label]
                            if st['frozen']:continue
                            newz,newrho=apply_base(label,st['r']);payload[label+'_z_next']=newz.copy();rr=record['rhs'][label];rr['rho_next']=newrho
                            require(np.isfinite(newz).all() and math.isfinite(newrho) and newrho>0,'Nonpositive/nonfinite '+label+' r^T B r')
                            c[label+'_scalar_beta_divisions']+=1;beta=newrho/st['rho'];rr['beta']=beta
                            c[label+'_p_axpy']+=1;newp=newz+beta*st['p'];require(np.isfinite(newp).all(),'Finite next direction')
                            st.update(p=newp,z=newz,rho=newrho);payload[label+'_p_next']=newp.copy()
                    payload.update(state_arrays('after'));record['frozen_after']={l:states[l]['frozen'] for l in LABELS}
                    emit(f'pair-{step:04d}',payload,record)
                    if reason in ('PASS_TIGHT_JOINT_GATE','AUXILIARIES_FROZEN_WITHOUT_JOINT_TARGET','CAP_WITHOUT_TIGHT_GATE'):break
                except BaseException as exc:
                    record['error']=repr(exc);payload.update(state_arrays('failure'));record['frozen_after']={l:states[l]['frozen'] for l in LABELS}
                    if f'pair-{step:04d}' not in attempted:emit(f'pair-{step:04d}',payload,record)
                    raise
    except BaseException as exc:
        failure=repr(exc);reason='RESOURCE_OR_TIME_BOUND' if isinstance(exc,TimeoutError) else 'BREAKDOWN_OR_ERROR'
        if not trace and initial:emit('initial-failed',initial,dict(error=failure))
    endpoint=dict(q=q.copy(),s=states['s']['x'].copy() if 's' in states else np.zeros(n,dtype='f8'),
                  t=states['t']['x'].copy() if 't' in states else np.zeros(n,dtype='f8'))
    summary=dict(status=reason,error=failure,counts=snapshot(c),milestones=milestones,final_metrics=last_metrics,
        last_attempted_pair=last_attempt,last_completed_pair=last_complete,endpoint_q_matches_latest_auxiliaries=q_consistent,
        u=u,lambda_kkt=lam,freeze_tolerance=FREEZE_TOL,frozen={l:states[l]['frozen'] for l in states},max_pair_rounds=maxiter,
        preconditioner=base.info,global_spd_certificate=False,performance_result=None,
        scalar_semantics='FP64 NumPy dot/norm; math.fsum charge and projected-stationarity sums',
        scope='Ordinary independent auxiliary PCG; same-H64 joint charge-quality screen; no device performance claim')
    return endpoint,summary,trace
