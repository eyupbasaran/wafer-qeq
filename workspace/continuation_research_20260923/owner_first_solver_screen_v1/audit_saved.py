"""Independent saved-evidence audit; no solver/model execution and no network."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import ast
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
HELPER=HERE.parent/'directional_solver_screen_v1/audit_saved.py'
HELPER_SHA='d26f2541c4a6cbc3a3fbfddb0ad6d0ac301680de4d009ad42092be2ab91c8c3a'
PLAN_SHA='d789697484158514435aeaefc76e00159c717ce299c7ebca16d209f0b1a4bc66'
CASES=tuple(dict(case_id=arm+'-'+order,arm=arm,mode='checkpoint_only',own='north',owner_interleave=order)
    for arm in ('naive','neumaier') for order in ('east_then_west','west_then_east'))
PASS='PASS_OWNER_FIRST_HOST_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'
CAP_PASS='PASS_AUDITED_ITERATION_CAP_OUTCOME'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded evidence file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):return json.loads(Path(path).read_bytes())

def helpers():
    need(identity(HELPER)['sha256']==HELPER_SHA,'Pinned previous saved-evidence audit helpers')
    spec=importlib.util.spec_from_file_location('owner_first_preserved_audit_helpers',HELPER)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    # Only scope constants differ; the watchdog, endpoint and recurrence helper bodies are unchanged.
    value.HERE=HERE;value.PLAN_SHA=PLAN_SHA;value.CASES=CASES;value.PASS=PASS
    return value

def recurrence_helpers(g):
    """Extend only terminal handling of pinned P1 replay; all arithmetic is unchanged."""
    a=g.replay_helpers();raw=g.PARENT.read_text(encoding='utf-8');tree=ast.parse(raw)
    names=('count_ledger','replay');parts={n.name:ast.get_source_segment(raw,n) for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names}
    need(set(parts)==set(names),'Both exact preserved recurrence helpers')
    def replace(text,old,new):
        need(text.count(old)==1,'One terminal-audit adaptation anchor '+old[:65]);return text.replace(old,new)
    parts['count_ledger']=replace(parts['count_ledger'],
        "need(steps[-1]['transition']=='RETURN_ONLINE_CANDIDATE' and checks[-1]['step']==k,'First online return terminates')",
        "terminal=result.get('status','ONLINE_CANDIDATE_RETURNED')\n"
        "    need(terminal in ('ONLINE_CANDIDATE_RETURNED','ITERATION_CAP'),'Complete scientific termination')\n"
        "    transition='RETURN_ONLINE_CANDIDATE' if terminal=='ONLINE_CANDIDATE_RETURNED' else 'RETURN_CAP'\n"
        "    need(steps[-1]['transition']==transition and checks[-1]['step']==k,'Exact final scientific transition')\n"
        "    need(terminal!='ITERATION_CAP' or k==200,'Cap only at the frozen maximum update')")
    parts['replay']=replace(parts['replay'],
        "need(passed==(number==k) and cp['restart'] is (not passed),'First online gate only at final checkpoint')",
        "terminal=result.get('status','ONLINE_CANDIDATE_RETURNED')\n"
        "            need(passed==(number==k and terminal=='ONLINE_CANDIDATE_RETURNED')\n"
        "                and cp['restart'] is (number<k),'First online return or exact unrestarted cap')")
    parts['replay']=replace(parts['replay'],
        "if passed:need(step['transition']=='RETURN_ONLINE_CANDIDATE','Online return transition')\n            else:",
        "if passed:need(step['transition']=='RETURN_ONLINE_CANDIDATE','Online return transition')\n"
        "            elif number==k:\n"
        "                need(terminal=='ITERATION_CAP' and number==200 and step['transition']=='RETURN_CAP'\n"
        "                    and 'CAP' in why,'Full capped path has no final restart')\n"
        "            else:")
    scope=dict(a.__dict__)
    for name in names:exec(compile(parts[name],str(Path(__file__))+':'+name,'exec'),scope)
    a.count_ledger=scope['count_ledger'];a.replay=scope['replay']
    a.terminal_adaptation_sha256=hashlib.sha256(('\n\n'.join(parts[n] for n in names)).encode()).hexdigest()
    return a

def complete_process(outer,status,clean):
    if status=='ONLINE_CANDIDATE_RETURNED':return clean
    return (status=='ITERATION_CAP' and outer.get('returncode')==2 and outer.get('failure') is None
        and not outer.get('cpu_accounting_error') and outer.get('known_terminated') is True
        and outer.get('passed') is False
        and all(type(outer.get(key)) in (int,float) and math.isfinite(outer[key]) and 0<=outer[key]<=120 for key in ('wall_seconds','cpu_seconds')))

def terminal_interpretation(status,endpoint):
    true_budget=bool(endpoint['projected_relative_residual']<=5e-7 and endpoint['scaled_neutrality']<=2**-24)
    if status!='ITERATION_CAP':label='ONLINE_CANDIDATE_WITH_INDEPENDENT_ENDPOINT_AUDIT'
    elif not endpoint['offline_joint_pass']:label='CAPPED_TERMINAL_INDEPENDENT_ENDPOINT_FAILURE'
    elif true_budget:label='CAPPED_FP32_ONLINE_REJECTION_DESPITE_REFERENCE_ONLINE_BUDGET_PASS'
    else:label='CAPPED_OFFLINE_ACCEPTABLE_BUT_STRICTER_REFERENCE_ONLINE_BUDGET_NOT_MET'
    return dict(classification=label,reference_fp64_online_budget_pass=true_budget,
        independent_endpoint_gates_pass=endpoint['offline_joint_pass'],actual_device_gate_evaluated=False,
        scope='FP64 reference residual/neutrality use the same numerical online thresholds; this is a host diagnostic, not native gate replay.')

def verify_plan():
    path=HERE/'plan.json';need(identity(path)['sha256']==PLAN_SHA,'Exact prospective four-case owner-first plan')
    plan=read(path)
    need(plan['schema']=='frame997-owner-first-solver-screen-v1' and plan['cases']==list(CASES),'Exact prospective cases')
    need(plan['frame']==997 and plan['n']==3000 and plan['nnz']==1259670 and plan['geometry']==dict(width=40,height=25,column_band=75,row_band=120,chunk=3),'Exact frozen input geometry')
    need(plan['online_eta']==5e-7 and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24,'Unchanged numerical gates')
    need(plan['inner_search_passes']==plan['inner_residual_passes']==1 and plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'Unchanged P1/P2 recurrence')
    need(plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110,'Exact per-case finite caps')
    need(plan['scientific_attempts_total']==4 and plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'One attempt per fixed case')
    need(identity(HERE.parent/'directional_solver_screen_v1/plan.json')['sha256']==plan['parent_plan_sha256'],'Preserved preceding association-screen plan')
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Frozen '+group+' '+name)
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Frozen local source '+name)
    for arm,record in plan['source_proof'].items():
        for name,pin in record.items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Frozen source proof '+arm+' '+name)
        need(read(record['manifest']['path'])['sources']['hypersparse_spmv/pe.csl']=={k:record['pe'][k] for k in ('bytes','sha256')},'Manifest-bound source arithmetic')
    return plan

def geometry_census(matrix):
    """Integer structure census only; never compute H times any candidate vector."""
    need(matrix.format=='csr' and matrix.shape==(3000,3000) and matrix.has_canonical_format and matrix.has_sorted_indices,'Permuted canonical geometry')
    rows=np.repeat(np.arange(3000,dtype=np.int64),np.diff(matrix.indptr))
    north=int(np.count_nonzero(matrix.indices%75 >= (rows//120)*3))
    present=int(np.unique(rows*40+matrix.indices//75).size)
    return dict(coefficient_terms=dict(north=north,south=int(matrix.nnz)-north),present_row_blocks=present)

def verify_model_ledger(result,case,nnz,census,complete=False):
    """Audit actual recorded partial or complete paths, without inferring successful-path work."""
    counts=result['counts'];records=result['owner_first_model_calls']
    need(case in CASES,'One frozen policy')
    def count(key):
        value=counts.get(key,0);need(type(value) is int and value>=0,'Nonnegative integer counter '+key);return value
    requested=count('owner_first_model_calls_requested');completed=count('owner_first_model_calls_completed')
    need(len(records)==requested and 0<=requested-completed<=1,'Actual requested/completed model calls')
    terms=census['coefficient_terms'];present=census['present_row_blocks']
    need(set(terms)=={'north','south'} and all(type(x) is int and x>=0 for x in terms.values()) and sum(terms.values())==nnz
        and type(present) is int and 0<present<=nnz,'Integer matrix term and sparse-presence census')
    for i,record in enumerate(records,1):
        done=i<=completed
        expected=dict(index=i,purpose='checkpoint',arm=case['arm'],own='north',owner_interleave=case['owner_interleave'],completed=done)
        if done:expected.update(coefficient_terms=terms,owner_partials_consumed=present)
        need(record==expected,'Exact chronological model record '+str(i))
    krylov=count('H32_krylov')
    expected=dict(H32_krylov=krylov,H32_checkpoint=requested,coefficient_multiplications_krylov=krylov*nnz,
        coefficient_multiplications_checkpoint=requested*nnz,csr_products_krylov=krylov,csr_logical_accumulated_entries_krylov=krylov*nnz,
        owner_first_model_calls_requested=requested,owner_first_model_calls_completed=completed,
        owner_first_present_partials_checkpoint=completed*present)
    expected['owner_first_'+case['arm']+'_products_checkpoint']=completed
    expected['owner_first_'+case['arm']+'_terms_checkpoint']=completed*nnz
    relevant=lambda key:key.startswith(('H32_','coefficient_multiplications_','csr_','owner_first_','directional_','kahan_','pairwise_','blocked_'))
    observed={key:value for key,value in counts.items() if relevant(key)}
    need(set(observed)<=set(expected),'No unaccounted H/model counter')
    for key,value in expected.items():need(count(key)==value,'Exact model accounting '+key)
    if complete:
        need(requested==completed==len(result['checkpoints'])>0,'All accepted-path checkpoint calls complete')
        need(krylov==len(result['steps'])==counts['completed_updates']>0,'Accepted-path ordinary Hp count')
    return dict(requested_calls=requested,completed_calls=completed,by_purpose=dict(checkpoint=completed),
        coefficient_terms_per_call=terms,present_row_blocks_per_completed_call=present,
        record_order_and_grouping_verified=True,recorded_counts_verified=True,
        complete_successful_path=complete,H_products_independently_replayed=False,
        interpretation='Recorded execution ledger and integer geometry verified; numerical Hp/Hq values are not recomputed.')

def audit_case(case,plan,g,a,problem,census):
    case_id=case['case_id'];folder=HERE/'cases'/case_id;capture=HERE/('capture-'+case_id+'-v1')
    report=dict(case_id=case_id,case=case,status='FAIL_SAVED_CASE_AUDIT',qualified=False,cpu_only=True,
        native_execution=False,native_prediction=False,performance_claimed=False,H_products_independently_replayed=False,
        fixed_own_chunk_assumption='north',native_schedule_reproduced=False)
    try:
        outer=read(capture/'result.json');report['watchdog']=outer
        report['watchdog_files']={name:identity(capture/name) for name in ('intent.json','result.json','stdout.txt','stderr.txt')}
        clean=g.verify_watchdog(read(capture/'intent.json'),outer,case_id)
        result=read(folder/'result.json');plan_id=identity(HERE/'plan.json');runner_id=identity(HERE/'run_case.py')
        report.update(candidate_status=result['status'],scientific_attempts=result['scientific_attempts'],actual_reported_counts=result['counts'])
        need(read(folder/'intent.json')==dict(case=case,plan=plan_id,runner=runner_id,scientific_attempts_max=1,
            automatic_retry=False,outer_seconds=120,cooperative_seconds=110),'Exact source-case intent')
        need(result['case_id']==case_id and result['case']==case and result['plan']==plan_id and result['runner']==runner_id,'Exact case/source/plan binding')
        need(result['frame']==997 and result['cpu_only'] is True and result['native_execution'] is False
            and result['native_prediction'] is False and result['reference_read_by_candidate'] is False
            and result['compiler_invocations']==0 and result['performance_claimed'] is False,'Reference-free local source scope')
        need(type(result['scientific_attempts']) is int and 0<=result['scientific_attempts']<=1,'At most one recorded scientific attempt')
        need(result['inner_search_passes']==result['inner_residual_passes']==1 and result['model_scope']==plan['model_scope'],'Unchanged recurrence and model scope')
        report['source_case_files']={name:identity(folder/name) for name in ('intent.json','result.json','vectors.npz')}
        need(identity(folder/'vectors.npz')==result['vectors'],'Complete saved vector archive binding')
        trace=a.archive(folder/'vectors.npz')
        need(result['arrays']=={name:dict(shape=list(value.shape),dtype=str(value.dtype)) for name,value in trace.items()},'Complete trace ABI record')
        report['model_ledger']=verify_model_ledger(result,case,plan['nnz'],census,complete=False)
        if 'last_q' in trace:
            q=trace['last_q'];need(q.dtype==np.float32 and q.shape==(3000,) and np.isfinite(q).all(),'Finite last saved endpoint')
            report['endpoint']=problem['original'].quality(problem['h64'],problem['chi'],q[problem['inverse']].astype(np.float64),problem['reference'])
        if not complete_process(outer,result['status'],clean):
            report.update(status='NOT_QUALIFIED_INCOMPLETE_OR_NONACCEPTED_CPU_CASE',full_replay_performed=False)
            return report
        need(result['scientific_attempts']==1 and result['stop']['status']==result['status']
            and 'error' not in result,'One complete scientific outcome without an execution exception')
        replay=a.replay(result,trace,*(problem['vectors'][name] for name in ('chi','B','w')))
        report['model_ledger']=verify_model_ledger(result,case,plan['nnz'],census,complete=True)
        last=result['checkpoints'][-1]
        need(result['endpoint_online']=={key:last[key] for key in ('eta_online','charge_sum_online','charge_l1_online','xi_online')},'Saved endpoint summary agrees with replayed final checkpoint')
        checks=[dict(step=cp['step'],online_pass=cp['online_candidate'],restart=cp['restart'],
            **problem['original'].quality(problem['h64'],problem['chi'],trace['checkpoint_q_after'][i][problem['inverse']].astype(np.float64),problem['reference']))
            for i,cp in enumerate(result['checkpoints'])]
        endpoint_pass=report['endpoint']['offline_joint_pass'] is True
        accepted=endpoint_pass and result['status']=='ONLINE_CANDIDATE_RETURNED'
        audited_status=CAP_PASS if result['status']=='ITERATION_CAP' else (PASS if accepted else 'FAIL_INDEPENDENT_ENDPOINT_GATES')
        report.update(status=audited_status,qualified=accepted,replay=replay,completed_scientific_outcome=True,
            full_replay_performed=True,checkpoints=checks,endpoint_acceptance_proven=accepted,
            independent_endpoint_gates_pass=endpoint_pass,terminal_interpretation=terminal_interpretation(result['status'],report['endpoint']),
            all_floating_operations_independently_replayed=False)
    except Exception as exc:report.update(status='FAIL_SAVED_CASE_AUDIT',qualified=False,error=repr(exc))
    return report

def summarize(reports,g):
    need(len(reports)==4 and [r['case_id'] for r in reports]==[c['case_id'] for c in CASES],'All four cases retained in prospective order')
    accepted=[r['case_id'] for r in reports if g.qualified(r) and r['model_ledger'].get('complete_successful_path') is True]
    audited=[r['case_id'] for r in reports if r.get('completed_scientific_outcome') is True
        and r.get('full_replay_performed') is True and r.get('replay',{}).get('vector_scalar_recurrence_replayed') is True
        and r.get('model_ledger',{}).get('complete_successful_path') is True
        and r.get('model_ledger',{}).get('recorded_counts_verified') is True
        and 'endpoint' in r and r.get('status') in (PASS,CAP_PASS,'FAIL_INDEPENDENT_ENDPOINT_GATES')]
    return dict(status='PASS_ALL_FOUR_OWNER_FIRST_OUTCOMES_AUDITED' if len(audited)==4 else 'NOT_ALL_FOUR_OWNER_FIRST_OUTCOMES_AUDITED',
        qualified_case_count=len(accepted),qualified_case_ids=accepted,planned_case_count=4,cases=reports,no_case_omitted=True,
        audited_outcome_count=len(audited),audited_case_ids=audited,cap_outcomes_are_scientific_results_not_infrastructure_failures=True,
        cpu_only=True,native_execution=False,native_prediction=False,performance_claimed=False,
        H_products_independently_replayed=False,count_to_native_SUM_phases_claimed=False,
        fixed_own_chunk_assumption='north',native_schedule_reproduced=False,
        scope='Matched saved-output host checkpoint controls, fixed own=north and two owner-first train-preserving interleaves. Recurrence replay is conditional on saved Hp/Hq; no H model or solver rerun.',
        compensation_necessity_assumed=False)

def audit_all():
    tick=time.monotonic();plan=verify_plan();g=helpers();a=recurrence_helpers(g);problem=g.load_problem(plan,a)
    h=sparse.load_npz(plan['inputs']['h32_csr.npz']['path']);permutation=a.archive(plan['inputs']['permutation.npz']['path'])['new_to_old']
    matrix=h[permutation,:][:,permutation].tocsr();matrix.sort_indices();census=geometry_census(matrix)
    need(census['coefficient_terms']==problem['terms']['north'],'Independent integer north-branch census agrees')
    result=summarize([audit_case(case,plan,g,a,problem,census) for case in CASES],g)
    result.update(plan=identity(HERE/'plan.json'),auditor=identity(Path(__file__)),preserved_audit_helper=identity(HELPER),
        recurrence_auditor=identity(g.PARENT),kkt_relative_residual=problem['kkt_relative_residual'],
        terminal_adaptation_sha256=a.terminal_adaptation_sha256,
        reference=problem['reference_identity'],reference_audit=problem['reference_audit_identity'],
        geometry_census=census,elapsed_seconds_operational=time.monotonic()-tick)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(args.plan_sha256==PLAN_SHA,'Explicit prospective plan SHA')
    need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive owned audit output')
    result=audit_all()
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result['status']=='PASS_ALL_FOUR_OWNER_FIRST_OUTCOMES_AUDITED' else 2)
