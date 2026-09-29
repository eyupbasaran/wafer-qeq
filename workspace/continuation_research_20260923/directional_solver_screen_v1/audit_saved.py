"""Audit saved directional solver outputs only; never execute a solver or H model."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys
import time
import numpy as np
from scipy import sparse
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'single_pass_inner_v1/audit_saved.py'
PARENT_SHA='52a27909518b42af8cc36d1e175ef4c5976c6b198f4ba5a3def82756ded40484'
PLAN_SHA='b81517d7d59f962449c0598cb63b191c7a6f465978ef34ba597078ac44874ce9'
CASES=tuple(dict(case_id=f'{mode}-{own}-{owner}',mode=mode,own=own,owner=owner)
    for mode in ('checkpoint_only','all_products') for own,owner in (('north','ascending'),('south','descending')))
PASS='PASS_DIRECTIONAL_HOST_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded audit input')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):return json.loads(Path(path).read_bytes())

def replay_helpers():
    need(identity(PARENT)['sha256']==PARENT_SHA,'Pinned preserved P1 recurrence auditor')
    spec=importlib.util.spec_from_file_location('directional_saved_p1_auditor',PARENT)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def verify_plan():
    path=HERE/'plan.json';need(identity(path)['sha256']==PLAN_SHA,'Exact prospective directional plan')
    plan=read(path)
    need(plan['cases']==list(CASES) and plan['n']==3000 and plan['nnz']==1259670 and plan['frame']==997,'Exact four cases and matrix')
    need(plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110,'Unchanged finite bounds')
    need(plan['online_eta']==5e-7 and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24,'Unchanged numerical gates')
    need(plan['inner_search_passes']==plan['inner_residual_passes']==1
        and plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'Unchanged P1/P2 recurrence')
    need(plan['scientific_attempts_total']==4 and plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'Frozen attempt limits')
    need(identity(HERE.parent/'single_pass_inner_v1/plan.json')['sha256']==plan['parent_plan_sha256'],'Preserved parent plan')
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Unchanged '+group+' '+name)
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Unchanged local source '+name)
    return plan

def direction_terms(matrix,own,row_band=120,column_band=75,chunk=3):
    """Integer grouping census only; no floating-point matrix-vector products."""
    need(own in ('north','south'),'Frozen own-chunk direction')
    rows=np.repeat(np.arange(matrix.shape[0],dtype=np.int64),np.diff(matrix.indptr))
    boundary=(rows//row_band)*chunk+(0 if own=='north' else chunk)
    north=int(np.count_nonzero(matrix.indices%column_band>=boundary))
    return dict(north=north,south=int(matrix.nnz)-north)

def load_problem(plan,a):
    inputs=plan['inputs'];h=sparse.load_npz(inputs['h32_csr.npz']['path'])
    need(h.format=='csr' and h.shape==(3000,3000) and h.dtype==np.float32 and h.nnz==1259670
        and h.has_sorted_indices and h.has_canonical_format,'Exact represented H32 input')
    v=a.archive(inputs['solver-inputs.npz']['path']);pfile=a.archive(inputs['permutation.npz']['path'])
    need(set(v)=={'chi','B','w'} and all(x.dtype==np.float32 and x.shape==(3000,) for x in v.values()),'Closed reference-free input vectors')
    need(set(pfile)=={'new_to_old','old_to_new'},'Closed permutation ABI')
    p=pfile['new_to_old'];inverse=pfile['old_to_new']
    need(p.dtype==inverse.dtype==np.int64 and p.shape==inverse.shape==(3000,)
        and np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Permutation and inverse')
    matrix=h[p,:][:,p].tocsr();matrix.sort_indices()
    terms={own:direction_terms(matrix,own) for own in ('north','south')}
    refpath=a.BASE/'audit_inputs/reference.npz';refaudit=a.BASE/'audit_inputs/reference-audit.json'
    need(identity(refpath)['sha256']==a.REFERENCE_SHA and identity(refaudit)['sha256']==a.REFERENCE_AUDIT_SHA,'Pinned independent saved reference')
    need(read(refaudit)['status']=='PASS_FRAME997_NUMERICAL_SETUP','Qualified reference setup')
    reference=a.archive(refpath);ref=reference['q_reference'];kkt=reference['kkt_reference']
    need(ref.dtype==np.float64 and ref.shape==(3000,) and kkt.dtype==np.float64 and kkt.shape==(3001,)
        and np.isfinite(kkt).all() and np.array_equal(ref,kkt[:3000]),'Complete FP64 KKT reference')
    original=a.original_auditor();h64=h.astype(np.float64);chi=v['chi'].astype(np.float64)
    kkt_error=original.norm(np.append(h64@ref+chi+kkt[3000],math.fsum(map(float,ref))))/original.norm(chi)
    need(kkt_error<1e-11,'Independent saved KKT equation check')
    return dict(h64=h64,chi=chi,reference=ref,inverse=inverse,vectors={k:x[p].copy() for k,x in v.items()},
        terms=terms,original=original,kkt_relative_residual=kkt_error,
        reference_identity=identity(refpath),reference_audit_identity=identity(refaudit))

def verify_watchdog(intent,result,case_id,python=sys.executable):
    command=[python,'-B',str((HERE/'run_case.py').resolve()),'--plan-sha256',PLAN_SHA,'--case-id',case_id]
    need(intent==dict(command=command,processes=0,limit_seconds=120.0,known_terminated=False,failure=None),'Exact one-process watchdog intent')
    need(result['command']==command and result['processes']==1 and result['limit_seconds']==120.0,'Exact case watchdog command and count')
    need(result['known_terminated'] is True,'Candidate child known terminated')
    # Nonzero/failed attempts remain unqualified; their actual records are preserved.
    clean=(result.get('returncode')==0 and result.get('failure') is None and not result.get('cpu_accounting_error')
        and all(type(result.get(k)) in (int,float) and math.isfinite(result[k]) and 0<=result[k]<=120 for k in ('wall_seconds','cpu_seconds')))
    need(result.get('passed') is clean,'Watchdog pass flag agrees with recorded fields')
    return clean

def verify_model_ledger(result,case,nnz,terms):
    """Check recorded calls and geometric counts, not the numerical H outputs."""
    counts=result['counts'];k=len(result['steps']);c=len(result['checkpoints'])
    need(type(nnz) is int and nnz>0 and set(terms)=={'north','south'}
        and all(type(x) is int and x>=0 for x in terms.values()) and sum(terms.values())==nnz,'Exact geometric term census')
    expected={}
    modeled=dict(krylov=k if case['mode']=='all_products' else 0,checkpoint=c)
    total=sum(modeled.values())
    for suffix in ('requested','completed'):
        expected['directional_model_calls_'+suffix]=total
        for purpose,value in modeled.items():expected['directional_model_calls_'+suffix+'_'+purpose]=value
    for purpose,value in (('krylov',k),('checkpoint',c)):
        expected['H32_'+purpose]=value;expected['coefficient_multiplications_'+purpose]=value*nnz
        expected['directional_neumaier_products_'+purpose]=modeled[purpose]
        expected['directional_neumaier_terms_'+purpose]=modeled[purpose]*nnz
        ordinary=value-modeled[purpose]
        expected['csr_products_'+purpose]=ordinary
        expected['csr_logical_accumulated_entries_'+purpose]=ordinary*nnz
    relevant=lambda key:key.startswith(('H32_','coefficient_multiplications_','directional_','csr_','kahan_','pairwise_','blocked_'))
    observed={key:value for key,value in counts.items() if relevant(key)}
    need(set(observed)<=set(expected),'No unaccounted H arithmetic counters')
    for key,value in expected.items():
        actual=observed.get(key,0)
        need(type(actual) is int and actual==value,'Exact H/model ledger '+key)
    cp_steps={cp['step'] for cp in result['checkpoints']};purposes=[]
    for step in result['steps']:
        if case['mode']=='all_products':purposes.append('krylov')
        if step['step'] in cp_steps:purposes.append('checkpoint')
    records=result['directional_model_calls'];need(len(records)==total==len(purposes),'Every modeled call recorded')
    for i,(record,purpose) in enumerate(zip(records,purposes),1):
        expected_record=dict(index=i,purpose=purpose,own=case['own'],owner=case['owner'],completed=True,coefficient_terms=terms)
        need(record==expected_record,'Exact chronological modeled-call record '+str(i))
    return dict(requested_calls=total,completed_calls=total,by_purpose=modeled,
        coefficient_terms_per_call=terms,record_order_and_grouping_verified=True,
        recorded_counts_verified=True,H_products_independently_replayed=False)

def audit_case(case,plan,a,problem):
    case_id=case['case_id'];folder=HERE/'cases'/case_id;capture=HERE/('capture-'+case_id+'-v1')
    report=dict(case_id=case_id,case=case,status='FAIL_SAVED_CASE_AUDIT',qualified=False,
        cpu_only=True,native_execution=False,native_prediction=False,performance_claimed=False,
        H_products_independently_replayed=False)
    try:
        outer_intent=read(capture/'intent.json');outer=read(capture/'result.json')
        report['watchdog']=outer
        report['watchdog_files']={name:identity(capture/name) for name in ('intent.json','result.json','stdout.txt','stderr.txt')}
        clean=verify_watchdog(outer_intent,outer,case_id)
        intent=read(folder/'intent.json');result=read(folder/'result.json')
        plan_id=identity(HERE/'plan.json');runner_id=identity(HERE/'run_case.py')
        need(intent==dict(case=case,plan=plan_id,runner=runner_id,scientific_attempts_max=1,
            automatic_retry=False,outer_seconds=120,cooperative_seconds=110),'Exact source-case exclusive intent')
        need(result['case_id']==case_id and result['case']==case and result['plan']==plan_id and result['runner']==runner_id,'Case/source/plan binding')
        need(result['frame']==997 and result['cpu_only'] is True and result['native_execution'] is False
            and result['native_prediction'] is False and result['reference_read_by_candidate'] is False
            and result['compiler_invocations']==0 and result['performance_claimed'] is False,'CPU-only reference-free source scope')
        need(type(result['scientific_attempts']) is int and 0<=result['scientific_attempts']<=1,'At most one source attempt')
        need(result['inner_search_passes']==result['inner_residual_passes']==1 and result['model_scope']==plan['model_scope'],'Frozen recurrence/model interpretation')
        report.update(candidate_status=result['status'],scientific_attempts=result['scientific_attempts'],actual_reported_counts=result['counts'],
            source_case_files={name:identity(folder/name) for name in ('intent.json','result.json','vectors.npz')})
        need(identity(folder/'vectors.npz')==result['vectors'],'Saved vector archive binding')
        trace=a.archive(folder/'vectors.npz')
        need(result['arrays']=={n:dict(shape=list(v.shape),dtype=str(v.dtype)) for n,v in trace.items()},'Complete saved trace ABI')
        # Preserve a last-saved endpoint for nonaccepted cases too; never select an earlier best iterate.
        if 'last_q' in trace:
            q=trace['last_q'];need(q.dtype==np.float32 and q.shape==(3000,) and np.isfinite(q).all(),'Finite last saved endpoint')
            report['endpoint']=problem['original'].quality(problem['h64'],problem['chi'],q[problem['inverse']].astype(np.float64),problem['reference'])
        if result['status']!='ONLINE_CANDIDATE_RETURNED' or not clean:
            report['status']='NOT_QUALIFIED_INCOMPLETE_OR_NONACCEPTED_CPU_CASE'
            report['full_replay_performed']=False;return report
        need(result['scientific_attempts']==1 and result['stop']['status']=='ONLINE_CANDIDATE_RETURNED','One completed online candidate attempt')
        replay=a.replay(result,trace,*(problem['vectors'][n] for n in ('chi','B','w')))
        ledger=verify_model_ledger(result,case,plan['nnz'],problem['terms'][case['own']])
        checks=[dict(step=cp['step'],online_pass=cp['online_candidate'],restart=cp['restart'],
            **problem['original'].quality(problem['h64'],problem['chi'],trace['checkpoint_q_after'][i][problem['inverse']].astype(np.float64),problem['reference']))
            for i,cp in enumerate(result['checkpoints'])]
        accepted=report['endpoint']['offline_joint_pass'] is True
        report.update(status=PASS if accepted else 'FAIL_INDEPENDENT_ENDPOINT_GATES',qualified=accepted,
            replay=replay,model_ledger=ledger,checkpoints=checks,full_replay_performed=True,
            endpoint_acceptance_proven=accepted,all_floating_operations_independently_replayed=False)
    except Exception as exc:
        report.update(status='FAIL_SAVED_CASE_AUDIT',qualified=False,error=repr(exc))
    return report

def qualified(report):
    replay=report.get('replay',{});ledger=report.get('model_ledger',{})
    return (report.get('status')==PASS and report.get('qualified') is True and report.get('scientific_attempts')==1
        and report.get('endpoint',{}).get('offline_joint_pass') is True and report.get('full_replay_performed') is True
        and replay.get('vector_scalar_recurrence_replayed') is True
        and replay.get('checkpoint_projection_and_online_gate_bits_verified') is True
        and ledger.get('record_order_and_grouping_verified') is True and ledger.get('recorded_counts_verified') is True
        and type(ledger.get('requested_calls')) is int and ledger['requested_calls']>0
        and ledger['requested_calls']==ledger.get('completed_calls')
        and all(type(replay.get(key)) is int and replay[key]>0 for key in ('updates','checkpoints','total_H','logical_scalar_reductions')))

def summarize(reports):
    need(len(reports)==4 and [r['case_id'] for r in reports]==[c['case_id'] for c in CASES],'All four fixed cases in prospective order')
    accepted=[r['case_id'] for r in reports if qualified(r)]
    return dict(status='PASS_ALL_FOUR_HOST_DIRECTIONAL_SOLVER_SCREENS' if len(accepted)==4 else 'NOT_ALL_FOUR_HOST_SCREENS_QUALIFIED',
        qualified_case_ids=accepted,qualified_case_count=len(accepted),planned_case_count=4,
        no_case_omitted=True,cpu_only=True,native_execution=False,native_prediction=False,performance_claimed=False,
        count_to_native_SUM_phases_claimed=False,H_products_independently_replayed=False,
        scope='Saved FP32 recurrence conditional on Hp/Hq, model-call ledger, and independent represented-H32 KKT endpoints; no solver or H-model rerun.',
        cases=reports)

def audit_all():
    started=time.monotonic();plan=verify_plan();a=replay_helpers();problem=load_problem(plan,a)
    report=summarize([audit_case(case,plan,a,problem) for case in CASES])
    report.update(plan=identity(HERE/'plan.json'),auditor=identity(Path(__file__)),parent_auditor=identity(PARENT),
        kkt_relative_residual=problem['kkt_relative_residual'],reference=problem['reference_identity'],reference_audit=problem['reference_audit_identity'],
        elapsed_seconds_operational=time.monotonic()-started)
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(args.plan_sha256==PLAN_SHA,'Explicit fixed plan identity')
    need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Fresh owned audit output')
    result=audit_all()
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result['status']=='PASS_ALL_FOUR_HOST_DIRECTIONAL_SOLVER_SCREENS' else 2)
