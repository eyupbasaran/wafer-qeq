"""Independent endpoint and conditional saved-recurrence audit; no H/solver rerun."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import numpy as np
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'full_p2_host_control_v1/audit_saved.py'
PARENT_SHA='967c1cca46b1cab9cf912859486cf4e6ae3d8a5b5d0afd1a477072b3085fbf9f'
PASS='PASS_P2_PAIRWISE_CHECKPOINT_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'
CASES=(dict(case_id='fullrow-P2-naive-Hp-pairwise-Hq',arm='naive_hp_pairwise_hq',mode='all_products',
    krylov_arm='naive',checkpoint_arm='pairwise',accumulation_order='purpose_specific',owner_merge=False),)


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def load_parent():
    need(identity(PARENT)['sha256']==PARENT_SHA,'Pinned P2 accepted/capped saved auditor')
    spec=importlib.util.spec_from_file_location('pairwise_P2_saved_parent',PARENT)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent);return parent


def row_census(matrix):
    need(matrix.format=='csr' and matrix.has_sorted_indices and matrix.has_canonical_format,'Canonical CSR census only')
    lengths=np.diff(matrix.indptr);leaves=0
    # Independently derive the structural tree without executing its products/sums.
    for count in lengths:
        size=1
        while size<int(count):size*=2
        leaves+=size
    rows=int(matrix.shape[0]);terms=int(lengths.sum())
    return dict(rows=rows,coefficient_terms=terms,minimum_row_terms=int(lengths.min()),maximum_row_terms=int(lengths.max()),
                pairwise_padded_leaves=leaves,pairwise_padding_zeros=leaves-terms,pairwise_tree_additions=leaves-rows)


def verify_model_ledger(result,case,nnz,census,complete=False):
    need(case==CASES[0],'One prospective pairwise case')
    rows=census['rows'];need(type(rows) is int and rows>0 and census['coefficient_terms']==nnz,'Exact row census')
    counts=result['counts'];records=result['fullrow_model_calls']
    def count(key):
        value=counts.get(key,0);need(type(value) is int and value>=0,'Nonnegative integer '+key);return value
    requested=count('fullrow_model_calls_requested');completed=count('fullrow_model_calls_completed')
    need(len(records)==requested and 0<=requested-completed<=1,'All calls retained, at most one interrupted')
    requested_p={purpose:0 for purpose in ('krylov','checkpoint')};completed_p=dict(requested_p)
    for index,record in enumerate(records,1):
        purpose=record['purpose'];need(purpose in requested_p,'Exact purpose');requested_p[purpose]+=1
        done=index<=completed
        expected=dict(index=index,purpose=purpose,arm=case[purpose+'_arm'],
            accumulation_order='increasing_column' if purpose=='krylov' else 'adjacent_pairtree_zero_padded',owner_merge=False,completed=done)
        if done:
            expected.update(coefficient_terms=nnz,rows_completed=rows);completed_p[purpose]+=1
            if purpose=='checkpoint':
                for name in ('padded_leaves','padding_zeros','tree_additions'):expected[name]=census['pairwise_'+name]
        need(record==expected,'Exact chronological product record and grouping')
    expected=dict(fullrow_model_calls_requested=requested,fullrow_model_calls_completed=completed)
    for purpose in requested_p:
        r=requested_p[purpose];c=completed_p[purpose];arm=case[purpose+'_arm']
        expected.update({'H32_'+purpose:r,'coefficient_multiplications_'+purpose:r*nnz,
            'fullrow_model_calls_requested_'+purpose:r,'fullrow_model_calls_completed_'+purpose:c,
            'fullrow_'+arm+'_products_'+purpose:c,'fullrow_'+arm+'_terms_'+purpose:c*nnz,
            'fullrow_rows_completed_'+purpose:c*rows})
    for name in ('padded_leaves','padding_zeros','tree_additions'):
        expected['fullrow_pairwise_'+name+'_checkpoint']=completed_p['checkpoint']*census['pairwise_'+name]
    relevant=lambda key:key.startswith(('H32_','coefficient_multiplications_','csr_','fullrow_','owner_first_','directional_','kahan_','pairwise_','blocked_'))
    need(set(key for key in counts if relevant(key))<=set(expected),'No hidden CSR/compensated or alternative arithmetic')
    for key,value in expected.items():need(count(key)==value,'Exact structural count '+key)
    if complete:
        need(requested==completed and requested_p['krylov']==len(result['steps'])==counts['completed_updates']>0
            and requested_p['checkpoint']==len(result['checkpoints'])>0,'Complete accepted or capped path')
        checkpoint_steps={cp['step'] for cp in result['checkpoints']};sequence=[]
        for step in result['steps']:
            sequence.append('krylov')
            if step['step'] in checkpoint_steps:sequence.append('checkpoint')
        need([r['purpose'] for r in records]==sequence,'One Hp then optional Hq for each actual update')
    return dict(requested_calls=requested,completed_calls=completed,by_purpose=completed_p,
        coefficient_terms_per_call=nnz,rows_per_completed_call=rows,record_order_and_grouping_verified=True,
        structural_pairwise_tree_counts_verified=True,recorded_counts_verified=True,complete_successful_path=complete,
        H_products_independently_replayed=False)


def verify_plan(expected):
    import prepare
    need(identity(HERE/'plan.json')['sha256']==expected,'Explicit frozen one-case plan')
    plan=json.loads((HERE/'plan.json').read_bytes())
    need(plan==prepare.prospective(),'Exact prospective plan, every input/dependency/producer and prior outcome unchanged')
    need(plan['cases']==list(CASES)==list(prepare.CASES),'Single fixed case')
    need(plan['cold_start'] is True and plan['online_eta']==5e-7 and plan['offline_eta']==plan['offline_charge_max']==1e-6
         and plan['neutrality']==2**-24,'Unchanged cold input and independent gates')
    need(plan['inner_search_passes']==plan['inner_residual_passes']==plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'Protected and inner P2 passes')
    need(plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110
         and plan['scientific_attempts_total']==plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'One bounded attempt only')
    return plan


def summarize(reports,g):
    need(len(reports)==1 and reports[0]['case_id']==CASES[0]['case_id'],'Retain the sole prospective outcome')
    r=reports[0];accepted=g.qualified(r) and r.get('model_ledger',{}).get('complete_successful_path') is True
    audited=(r.get('completed_scientific_outcome') is True and r.get('full_replay_performed') is True
        and r.get('replay',{}).get('vector_scalar_recurrence_replayed') is True and 'endpoint' in r
        and r.get('model_ledger',{}).get('recorded_counts_verified') is True
        and r.get('model_ledger',{}).get('complete_successful_path') is True
        and r.get('status') in (PASS,'PASS_AUDITED_ITERATION_CAP_OUTCOME','FAIL_INDEPENDENT_ENDPOINT_GATES'))
    return dict(status='PASS_SINGLE_PAIRWISE_CHECKPOINT_OUTCOME_AUDITED' if audited else 'NOT_SINGLE_PAIRWISE_CHECKPOINT_OUTCOME_AUDITED',
        cases=reports,planned_case_count=1,qualified_case_count=int(accepted),audited_outcome_count=int(audited),no_case_omitted=True,
        cpu_only=True,native_execution=False,native_prediction=False,performance_claimed=False,novel_algorithm_claimed=False,
        H_products_independently_replayed=False,all_floating_operations_independently_replayed=False,
        native_reduction_order_reproduced=False,count_to_native_SUM_phases_claimed=False,
        cap_outcomes_are_scientific_results_not_infrastructure_failures=True)


def helpers(expected):
    need(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected) is not None,'Explicit plan SHA')
    p=load_parent();p.HERE=HERE;p.CASES=CASES;p.PASS=PASS
    p.verify_plan=verify_plan;p.verify_model_ledger=verify_model_ledger;p.summarize=summarize
    m=p.helpers(expected);m.row_census=row_census;return m


def audit_all(expected):
    m=helpers(expected);result=m.audit_all(expected);plan=verify_plan(expected)
    for report in result['cases']:
        report['checkpoint_accumulation_order']='adjacent_pairtree_zero_padded'
        report['krylov_accumulation_order']='increasing_column'
    result.update(auditor=identity(Path(__file__)),preserved_P2_auditor=identity(PARENT),
        comparison_reused_without_rerun=plan['comparison_bindings'],pairwise_checkpoint_tree=plan['pairwise_checkpoint_tree'],
        policy='Original P2 recurrence, separately rounded forward naive Hp and fixed adjacent pairwise Hq.',
        source_solver_or_H_model_rerun=False)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive local audit result')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False));raise SystemExit(0 if result['status']=='PASS_SINGLE_PAIRWISE_CHECKPOINT_OUTCOME_AUDITED' else 2)
