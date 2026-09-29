"""Thin saved-output audit adaptation; never run the solver or checkpoint model."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import numpy as np
from scipy import sparse
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
PARENT=HERE.parents[1]/'owner_first_solver_screen_v1/audit_saved.py'
PARENT_SHA='c4f23866ccdf3a02f1a1ca87f23082693d7e9b06ff73c13a76bde97d4cfa0137'
CASES=tuple(dict(case_id='fullrow-'+arm,arm=arm,mode='checkpoint_only',
    accumulation_order='increasing_column',owner_merge=False) for arm in ('naive','neumaier'))
PASS='PASS_FULLROW_HOST_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'
CAP_PASS='PASS_AUDITED_ITERATION_CAP_OUTCOME'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def read(path):return json.loads(Path(path).read_bytes())

def parent(plan_sha):
    need(identity(PARENT)['sha256']==PARENT_SHA,'Pinned accepted/capped saved-evidence auditor')
    spec=importlib.util.spec_from_file_location('fullrow_parent_saved_audit',PARENT)
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p)
    p.HERE=HERE;p.PLAN_SHA=plan_sha;p.CASES=CASES;p.PASS=PASS
    p.verify_model_ledger=verify_model_ledger
    return p

def verify_plan(plan_sha):
    need(identity(HERE/'plan.json')['sha256']==plan_sha,'Explicit frozen two-case plan')
    plan=read(HERE/'plan.json')
    need(plan['schema']=='frame997-fullrow-solver-screen-v1' and plan['cases']==list(CASES),'Exactly two prospective full-row cases')
    need(plan['frame']==997 and plan['n']==3000 and plan['nnz']==1259670,'Unchanged frame and matrix')
    need(plan['online_eta']==5e-7 and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24,'Unchanged acceptance gates')
    need(plan['inner_search_passes']==plan['inner_residual_passes']==1 and plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'Unchanged P1/P2 policy')
    need(plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110,'Exact per-case bounds')
    need(plan['scientific_attempts_total']==2 and plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'Exactly one attempt per case')
    need(plan['checkpoint_grouping']==dict(width=1,column_band=3000,local_reverse=False,owner_merge=False),'Direct full-row checkpoint grouping')
    need(identity(PARENT.parent/'plan.json')['sha256']==plan['parent_plan_sha256']=='d789697484158514435aeaefc76e00159c717ce299c7ebca16d209f0b1a4bc66','Preserved owner-first comparison plan')
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Frozen '+group+' '+name)
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Frozen local source '+name)
    for name,pin in plan['source_proof'].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Frozen full-row source proof '+name)
    proof=plan['source_proof']
    need(read(proof['manifest']['path'])['sources']['kernel.csl']=={k:proof['kernel'][k] for k in ('bytes','sha256')},'Manifest-bound 1D Neumaier kernel')
    return plan

def row_census(matrix):
    need(matrix.format=='csr' and matrix.has_sorted_indices and matrix.has_canonical_format,'Canonical row census, no H product')
    lengths=np.diff(matrix.indptr)
    return dict(rows=int(matrix.shape[0]),coefficient_terms=int(lengths.sum()),
        minimum_row_terms=int(lengths.min()),maximum_row_terms=int(lengths.max()))

def verify_model_ledger(result,case,nnz,census,complete=False):
    counts=result['counts'];records=result['fullrow_model_calls'];need(case in CASES,'One fixed full-row case')
    def count(key):
        value=counts.get(key,0);need(type(value) is int and value>=0,'Nonnegative integer counter '+key);return value
    rows=census['rows'];need(type(rows) is int and rows>0 and census['coefficient_terms']==nnz,'Exact integer row and term census')
    requested=count('fullrow_model_calls_requested');completed=count('fullrow_model_calls_completed')
    need(len(records)==requested and 0<=requested-completed<=1,'Actual requested/completed checkpoint calls')
    for i,record in enumerate(records,1):
        done=i<=completed
        expected=dict(index=i,purpose='checkpoint',arm=case['arm'],accumulation_order='increasing_column',owner_merge=False,completed=done)
        if done:expected.update(coefficient_terms=nnz,rows_completed=rows)
        need(record==expected,'Exact chronological full-row record '+str(i))
    krylov=count('H32_krylov')
    expected=dict(H32_krylov=krylov,H32_checkpoint=requested,coefficient_multiplications_krylov=krylov*nnz,
        coefficient_multiplications_checkpoint=requested*nnz,csr_products_krylov=krylov,csr_logical_accumulated_entries_krylov=krylov*nnz,
        fullrow_model_calls_requested=requested,fullrow_model_calls_completed=completed,fullrow_rows_completed_checkpoint=completed*rows)
    expected['fullrow_'+case['arm']+'_products_checkpoint']=completed
    expected['fullrow_'+case['arm']+'_terms_checkpoint']=completed*nnz
    relevant=lambda key:key.startswith(('H32_','coefficient_multiplications_','csr_','fullrow_','owner_first_','directional_','kahan_','pairwise_','blocked_'))
    need(set(key for key in counts if relevant(key))<=set(expected),'No unaccounted matrix arithmetic')
    for key,value in expected.items():need(count(key)==value,'Exact matrix/model counter '+key)
    if complete:
        need(requested==completed==len(result['checkpoints'])>0,'Every completed-outcome checkpoint model call finished')
        need(krylov==len(result['steps'])==counts['completed_updates']>0,'Exactly one ordinary CSR Hp per update')
    return dict(requested_calls=requested,completed_calls=completed,by_purpose=dict(checkpoint=completed),
        coefficient_terms_per_call=nnz,rows_per_completed_call=rows,record_order_and_grouping_verified=True,
        recorded_counts_verified=True,complete_successful_path=complete,H_products_independently_replayed=False,
        interpretation='Recorded checkpoint policy and structural counts verified; saved numerical Hp/Hq are not recomputed.')

def summarize(reports,g):
    need(len(reports)==2 and [r['case_id'] for r in reports]==[c['case_id'] for c in CASES],'Both prospective cases retained in order')
    accepted=[r['case_id'] for r in reports if g.qualified(r) and r['model_ledger'].get('complete_successful_path') is True]
    audited=[r['case_id'] for r in reports if r.get('completed_scientific_outcome') is True
        and r.get('full_replay_performed') is True and r.get('replay',{}).get('vector_scalar_recurrence_replayed') is True
        and r.get('model_ledger',{}).get('complete_successful_path') is True
        and r.get('model_ledger',{}).get('recorded_counts_verified') is True
        and 'endpoint' in r and r.get('status') in (PASS,CAP_PASS,'FAIL_INDEPENDENT_ENDPOINT_GATES')]
    return dict(status='PASS_BOTH_FULLROW_OUTCOMES_AUDITED' if len(audited)==2 else 'NOT_BOTH_FULLROW_OUTCOMES_AUDITED',
        cases=reports,planned_case_count=2,qualified_case_count=len(accepted),qualified_case_ids=accepted,
        audited_outcome_count=len(audited),audited_case_ids=audited,no_case_omitted=True,
        cap_outcomes_are_scientific_results_not_infrastructure_failures=True,
        cpu_only=True,native_execution=False,native_prediction=False,performance_claimed=False,
        H_products_independently_replayed=False,count_to_native_SUM_phases_claimed=False,
        compensation_necessity_assumed=False,
        scope='Two full-row host checkpoint controls. Unchanged recurrence replay is conditional on saved Hp/Hq; independent represented-H32 endpoints are audited. No solver or H-model rerun.')

def audit_all(plan_sha):
    started=time.monotonic();plan=verify_plan(plan_sha);p=parent(plan_sha);g=p.helpers();a=p.recurrence_helpers(g)
    problem=g.load_problem(plan,a)
    h=sparse.load_npz(plan['inputs']['h32_csr.npz']['path']);permutation=a.archive(plan['inputs']['permutation.npz']['path'])['new_to_old']
    matrix=h[permutation,:][:,permutation].tocsr();matrix.sort_indices();census=row_census(matrix)
    reports=[]
    for case in CASES:
        report=p.audit_case(case,plan,g,a,problem,census)
        report.pop('fixed_own_chunk_assumption',None);report.pop('native_schedule_reproduced',None)
        report.update(checkpoint_accumulation_order='increasing_column',checkpoint_owner_merge=False)
        reports.append(report)
    result=summarize(reports,g)
    result.update(plan=identity(HERE/'plan.json'),auditor=identity(Path(__file__)),preserved_auditor=identity(PARENT),
        recurrence_auditor=identity(g.PARENT),terminal_adaptation_sha256=a.terminal_adaptation_sha256,
        kkt_relative_residual=problem['kkt_relative_residual'],reference=problem['reference_identity'],
        reference_audit=problem['reference_audit_identity'],row_census=census,elapsed_seconds_operational=time.monotonic()-started)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive owned audit output')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False));raise SystemExit(0 if result['status']=='PASS_BOTH_FULLROW_OUTCOMES_AUDITED' else 2)
