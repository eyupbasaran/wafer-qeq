"""Independent predictor/history ABI; never imports candidate code or source I/O."""
import hashlib
import numpy as np
from audit_common import need

F=np.float32
PREDICTOR_POLICY='own_returned_linear_q_separate_fp32_multiply_subtract'
HISTORY_SCOPE='At most two owned FP32 history data vectors; excludes incoming temporary, core working arrays, saved traces, NumPy validation temporaries and Python metadata.'
PREDICTOR_KEYS=('fp32_multiplies','fp32_subtracts','input_copy_elements','input_copy_bytes','zero_initialization_elements')
COMMIT_KEYS=('history_copy_elements','history_copy_bytes')


def exact(actual,expected,label):
    """Reject extra keys and bool-as-integer counter substitutions."""
    need(type(actual) is type(expected),label+' type')
    if isinstance(expected,dict):
        need(set(actual)==set(expected),label+' keys')
        for key in expected:exact(actual[key],expected[key],label+'.'+key)
    elif isinstance(expected,list):
        need(len(actual)==len(expected),label+' length')
        for i,(a,b) in enumerate(zip(actual,expected)):exact(a,b,label+f'[{i}]')
    else:need(actual==expected,label+' value')


def charge(value,n):
    need(isinstance(value,np.ndarray) and value.dtype==F and value.shape==(n,) and np.isfinite(value).all(),
         'Finite FP32 charge vector')
    return value


def digest(value):
    return hashlib.sha256(value.tobytes(order='C')).hexdigest()


def expected_prediction(step,histories,n):
    """Histories supplied exclusively by this audit's preceding saved endpoints."""
    need(type(step) is int and 997<=step<=1016 and type(n) is int and 0<n<=3000,'Fixed predictor domain')
    expected_steps=list(range(max(997,step-2),step))
    need([s for s,_ in histories]==expected_steps,'Exactly current-sequence immediate predecessors')
    for _,value in histories:charge(value,n)
    if step==997:
        incoming=np.zeros(n,dtype=F)
    elif step==998:
        incoming=histories[-1][1].copy()
    else:
        # Two explicitly separate binary32 operations; widened/fused formation is not accepted.
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            product=np.multiply(histories[-1][1],F(2),dtype=F)
            incoming=np.subtract(product,histories[-2][1],dtype=F)
    charge(incoming,n)
    meta=dict(kind='zero' if step==997 else 'previous_charge' if step==998 else 'linear_charge',
        predecessors=[dict(step=s,charge_sha256=digest(v)) for s,v in histories],
        fp32_multiplies=n if step>=999 else 0,fp32_subtracts=n if step>=999 else 0,
        input_copy_elements=n if step==998 else 0,input_copy_bytes=4*n if step==998 else 0,
        zero_initialization_elements=n if step==997 else 0,
        algorithm_history_vectors_before=len(histories),algorithm_history_bytes_before=4*n*len(histories),
        algorithm_history_capacity_vectors=2,algorithm_history_capacity_bytes=8*n,temporary_input_bytes=4*n,
        incoming_charge_sha256=digest(incoming))
    return incoming,meta


def expected_commit(step,histories,returned,status,n):
    accepted=status=='ONLINE_CANDIDATE_RETURNED'
    need(status in ('ONLINE_CANDIDATE_RETURNED','ITERATION_CAP','ZERO_RHS_ONLINE_CHECK_FAIL','NUMERICAL_BREAKDOWN'),
         'Known terminal frame disposition')
    if accepted:
        charge(returned,n)
        next_history=(histories+[(step,returned.copy())])[-2:]
    else:next_history=histories
    meta=dict(committed=accepted,returned_charge_sha256=digest(returned) if accepted else None,
        history_copy_elements=n if accepted else 0,history_copy_bytes=4*n if accepted else 0,
        algorithm_history_vectors_after=len(next_history),algorithm_history_bytes_after=4*n*len(next_history),
        retained_steps=[s for s,_ in next_history])
    return next_history,meta


def external_counts(prediction,commit):
    return {**{k:prediction[k] for k in PREDICTOR_KEYS},**{k:commit[k] for k in COMMIT_KEYS}}


def distinguishing_metrics(record,trace):
    """Read only checkpoints whose values/reasons were already independently checked."""
    checkpoints=record['checkpoints']
    first=next((cp['step'] for cp in checkpoints if 'RECURSIVE_CANDIDATE' in cp['reasons']),None)
    need(checkpoints[0]['step']==trace['checkpoint_quality'][0]['step']==0,'Initial checkpoint metric source')
    return dict(first_recursive_candidate_step=first,
        updates_after_first_recursive_candidate=None if first is None else trace['updates']-first,
        initial_eta_true=trace['checkpoint_quality'][0]['eta_true'],
        initial_eta_online=checkpoints[0]['eta_online'])
