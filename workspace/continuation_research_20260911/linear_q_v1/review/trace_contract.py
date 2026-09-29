"""Strict trace ABI and within-case prefix comparisons; no source I/O."""
import numpy as np
from audit_trace import check,same

STEP_VECTOR=('q_before','r_before','p_candidate','p','Hp','PHp','q_after','r_after')
STEP_SCALAR=('rho','pHp','pPHp','alpha','recursive_eta')
CP_VECTOR=('q_before','r_before','q_after','Hq32','g32','r_fresh32')
CP_SCALAR=('eta32','charge_sum32','charge_l1_32','xi32')


def trace_inventory(arrays,record,n,arm):
    check(arm == 'kahan_hq','fixed previous-charge Kahan arm')
    k=len(record['steps']);c=len(record['checkpoints']);p=len(record['preconditioner_events'])
    b=sum(s['transition']=='BETA' for s in record['steps']);r=sum(cp['restart'] is True for cp in record['checkpoints'])
    expected={'initial_r':(1,n),'initial_projected_rhs':(1,n),'initial_q_input':(1,n),
              'last_q':(n,),'denominator':(),'d':()}
    for name in STEP_VECTOR:
        if k:expected['step_'+name]=(k,n)
    for name in STEP_SCALAR:
        if k:expected['step_'+name]=(k,)
    for name in ('r','y','z'):
        if p:expected['prec_'+name]=(p,n)
    if p:expected['prec_rho']=(p,)
    for name in CP_VECTOR:
        if c:expected['checkpoint_'+name]=(c,n)
    for name in CP_SCALAR:
        if c:expected['checkpoint_'+name]=(c,)
    if arm=='blocked':expected['checkpoint_block_partials']=(c,n,40) if c else (0,)
    if r:expected['replacement_r32']=(r,n)
    if b:
        for name in ('beta','rho_next','beta_step'):expected['ordinary_'+name]=(b,)
    check(set(arrays)==set(expected),'exact complete-trace array inventory')
    for name,shape in expected.items():
        check(arrays[name].shape==shape,'exact trace shape '+name)
        check(arrays[name].dtype==(np.int64 if name=='ordinary_beta_step' else np.float32),'exact trace dtype '+name)
        check(np.isfinite(arrays[name]).all(),'finite completed trace '+name)
    return dict(array_count=len(arrays),updates=k,checkpoints=c,preconditioners=p,arm=arm)


def prefix_check(current,record,previous,previous_record):
    """Compare only two authenticated runs of this same newly qualified case.

    Extend the common prefix until the first checkpoint whose Hq bits differ;
    compare that checkpoint's input/projected charge, not the changed Hq output.
    This has no fixed first-step, old endpoint or old trajectory assumptions.
    """
    for key in ('initial_r','denominator','d'):same(current[key],previous[key],'same setup '+key)
    ca=record['checkpoints'];cb=previous_record['checkpoints'];shared=min(len(ca),len(cb))
    change=None
    for i in range(shared):
        check(ca[i]['step']==cb[i]['step'] and ca[i]['reasons']==cb[i]['reasons'],'same prechange checkpoint schedule')
        for key in ('checkpoint_q_before','checkpoint_r_before','checkpoint_q_after'):
            same(current[key][i],previous[key][i],'same prechange checkpoint boundary '+key)
        left=current['checkpoint_Hq32'][i];right=previous['checkpoint_Hq32'][i]
        if not np.array_equal(left.view(np.uint32),right.view(np.uint32)):
            change=i;break
        for key in ('checkpoint_g32','checkpoint_r_fresh32','checkpoint_eta32','checkpoint_charge_sum32',
                    'checkpoint_charge_l1_32','checkpoint_xi32'):
            same(current[key][i],previous[key][i],'same unchanged checkpoint '+key)
    if change is not None:k=ca[change]['step']
    else:
        k=min(sum(v['completed'] is True for v in record['steps']),
              sum(v['completed'] is True for v in previous_record['steps']))
    for suffix in STEP_VECTOR+STEP_SCALAR:
        name='step_'+suffix
        if k:same(current[name][:k],previous[name][:k],'same prechange step prefix '+name)
    return dict(completed_update_prefix=k,first_changed_checkpoint_index=change,
        first_changed_checkpoint_step=None if change is None else ca[change]['step'],
        setup_fields=3,step_fields=len(STEP_VECTOR)+len(STEP_SCALAR),
        comparison_scope='within newly qualified R1_1000 runs only')
