"""Independent saved P2/all-product host evidence audit; never run a solver/model."""
import argparse
import ast
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import types
import numpy as np
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'fullrow_solver_screen_v1/audit_saved.py'
PARENT_SHA='955ebfe74244cd5ebdf9272bf82f719e627a1504232256d5c6dfc7897ea5cb93'
CASES=(dict(case_id='fullrow-P2-neumaier-all',arm='neumaier',mode='all_products',accumulation_order='increasing_column',owner_merge=False),)
PASS='PASS_P2_ALLPRODUCT_HOST_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def changed(text,old,new):
    need(text.count(old)==1,'One P2 audit anchor '+old[:65]);return text.replace(old,new)

def adapt_parent(p):
    # Derive only the pinned terminal-aware recurrence adapter and case pass check.
    raw=p.__file__ and Path(p.__file__).read_text(encoding='utf-8')
    nodes={n.name:ast.get_source_segment(raw,n) for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef)}
    code=nodes['recurrence_helpers']
    edits={
        'count_ledger':[("'projection_search':k","'projection_search':2*k"),("'projection_residual':k","'projection_residual':2*k"),
            ('expected_total==8*k+4+7*c','expected_total==10*k+4+7*c'),("('search',k)","('search',2*k)"),
            ("('residual',k)","('residual',2*k)"),('8*completed_updates + 4 + 7*checkpoints','10*completed_updates + 4 + 7*checkpoints')],
        'replay':[('p=project(p,1)','p=project(p,2)'),('r=project(sub(r,mul(alpha,v)),1)','r=project(sub(r,mul(alpha,v)),2)'),
            ('before==8*number+4+7*ci','before==10*number+4+7*ci'),('changed P1 search','restored P2 search'),('changed P1 residual','restored P2 residual')],
    }
    injection="for name, edits in "+repr(edits)+".items():\n        for old,new in edits:parts[name]=replace(parts[name],old,new)\n    scope=dict(a.__dict__)"
    code=changed(code,'scope=dict(a.__dict__)',injection)
    case=changed(nodes['audit_case'],"result['inner_search_passes']==result['inner_residual_passes']==1", "result['inner_search_passes']==result['inner_residual_passes']==2")
    exec(compile(code+'\n\n'+case,str(HERE/'audit_saved.py')+':P2','exec'),p.__dict__)
    return p

def verify_plan(expected):
    import prepare
    need(identity(HERE/'plan.json')['sha256']==expected,'Explicit frozen one-case plan')
    plan=json.loads((HERE/'plan.json').read_bytes())
    need(plan['schema']=='frame997-fullrow-P2-allproducts-control-v1' and plan['cases']==list(CASES),'One fixed all-product case')
    need(plan['frame']==997 and plan['n']==3000 and plan['nnz']==1259670,'Exact source problem')
    need(plan['inner_search_passes']==plan['inner_residual_passes']==plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'P2 protected/inner projections')
    need(plan['online_eta']==5e-7 and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24,'Unchanged numerical gates')
    need(plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120 and plan['cooperative_seconds']==110,'Fixed bounds')
    need(plan['scientific_attempts_total']==plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'One attempt, no retry')
    need(plan['all_product_grouping']==dict(width=1,column_band=3000,local_reverse=False,owner_merge=False),'Complete full-row arithmetic for both purposes')
    need(identity(prepare.PARENT/'plan.json')['sha256']==plan['parent_plan_sha256']==prepare.PARENT_SHA,'Preserved checkpoint-only predecessor')
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in plan[group].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Pinned '+group+' '+name)
    need(plan['core_modules']['core.py']['sha256']==prepare.CORE_SHA,'Original P2 core, no P1 ablation')
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Exact local producer '+name)
    for name,pin in plan['source_proof'].items():need(identity(pin['path'])=={k:pin[k] for k in ('bytes','sha256')},'Exact native policy source '+name)
    need(plan['source_proof']['manifest']['sha256']==prepare.NATIVE_SHA,'Frozen ABI5 source correspondence only')
    return plan

def verify_model_ledger(result,case,nnz,census,complete=False):
    need(case==CASES[0],'Exactly one prospective case')
    rows=census['rows'];need(type(rows) is int and rows>0 and census['coefficient_terms']==nnz,'Integer row census')
    counts=result['counts'];records=result['fullrow_model_calls']
    def count(key):
        value=counts.get(key,0);need(type(value) is int and value>=0,'Nonnegative integer '+key);return value
    requested=count('fullrow_model_calls_requested');completed=count('fullrow_model_calls_completed')
    need(len(records)==requested and 0<=requested-completed<=1,'All actual calls, at most one interrupted')
    requested_p={purpose:0 for purpose in ('krylov','checkpoint')};completed_p=dict(requested_p)
    for index,record in enumerate(records,1):
        purpose=record['purpose'];need(purpose in requested_p,'Exact product purpose');requested_p[purpose]+=1
        done=index<=completed
        expected=dict(index=index,purpose=purpose,arm='neumaier',accumulation_order='increasing_column',owner_merge=False,completed=done)
        if done:expected.update(coefficient_terms=nnz,rows_completed=rows);completed_p[purpose]+=1
        need(record==expected,'Exact chronological all-product record')
    expected=dict(fullrow_model_calls_requested=requested,fullrow_model_calls_completed=completed)
    for purpose in requested_p:
        r=requested_p[purpose];c=completed_p[purpose]
        expected.update({'H32_'+purpose:r,'coefficient_multiplications_'+purpose:r*nnz,
            'fullrow_model_calls_requested_'+purpose:r,'fullrow_model_calls_completed_'+purpose:c,
            'fullrow_neumaier_products_'+purpose:c,'fullrow_neumaier_terms_'+purpose:c*nnz,
            'fullrow_rows_completed_'+purpose:c*rows})
    relevant=lambda key:key.startswith(('H32_','coefficient_multiplications_','csr_','fullrow_','owner_first_','directional_','kahan_','pairwise_','blocked_'))
    need(set(key for key in counts if relevant(key))<=set(expected),'No CSR fallback or unaccounted H arithmetic')
    for key,value in expected.items():need(count(key)==value,'Exact all-product count '+key)
    if complete:
        need(requested==completed and requested_p['krylov']==len(result['steps'])==counts['completed_updates']>0
            and requested_p['checkpoint']==len(result['checkpoints'])>0,'All complete scientific path calls')
        cp_steps={cp['step'] for cp in result['checkpoints']};sequence=[]
        for step in result['steps']:
            sequence.append('krylov')
            if step['step'] in cp_steps:sequence.append('checkpoint')
        need([r['purpose'] for r in records]==sequence,'One Hp before each optional Hq, no hidden launches')
    return dict(requested_calls=requested,completed_calls=completed,by_purpose=completed_p,
        coefficient_terms_per_call=nnz,rows_per_completed_call=rows,record_order_and_grouping_verified=True,
        recorded_counts_verified=True,complete_successful_path=complete,H_products_independently_replayed=False)

def summarize(reports,g):
    need(len(reports)==1 and reports[0]['case_id']==CASES[0]['case_id'],'The single prospective outcome must be retained')
    r=reports[0];accepted=g.qualified(r) and r.get('model_ledger',{}).get('complete_successful_path') is True
    audited=(r.get('completed_scientific_outcome') is True and r.get('full_replay_performed') is True
        and r.get('replay',{}).get('vector_scalar_recurrence_replayed') is True and 'endpoint' in r
        and r.get('model_ledger',{}).get('recorded_counts_verified') is True
        and r.get('model_ledger',{}).get('complete_successful_path') is True
        and r.get('status') in (PASS,'PASS_AUDITED_ITERATION_CAP_OUTCOME','FAIL_INDEPENDENT_ENDPOINT_GATES'))
    return dict(status='PASS_SINGLE_P2_ALLPRODUCT_OUTCOME_AUDITED' if audited else 'NOT_SINGLE_P2_ALLPRODUCT_OUTCOME_AUDITED',
        cases=reports,planned_case_count=1,qualified_case_count=int(accepted),audited_outcome_count=int(audited),no_case_omitted=True,
        cpu_only=True,native_execution=False,native_prediction=False,performance_claimed=False,
        H_products_independently_replayed=False,all_floating_operations_independently_replayed=False,
        native_reduction_order_reproduced=False,cap_outcomes_are_scientific_results_not_infrastructure_failures=True)

def helpers(expected):
    need(isinstance(expected,str) and re.fullmatch('[0-9a-f]{64}',expected) is not None,'Explicit plan SHA')
    need(identity(PARENT)['sha256']==PARENT_SHA,'Pinned full-row saved auditor')
    spec=importlib.util.spec_from_file_location('P2_fullrow_saved_audit_base',PARENT)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.HERE=HERE;m.CASES=CASES;m.PASS=PASS;m.verify_plan=verify_plan;m.verify_model_ledger=verify_model_ledger;m.summarize=summarize
    original_parent=m.parent
    m.parent=lambda sha:adapt_parent(original_parent(sha))
    return m

def audit_all(expected):
    m=helpers(expected);result=m.audit_all(expected)
    result.update(auditor=identity(Path(__file__)),preserved_fullrow_auditor=identity(PARENT),
        policy='P2 inner projections and Neumaier full-row arithmetic for Hp and Hq',
        native_reduction_order_reproduced=False,source_solver_or_H_model_rerun=False)
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive local audit output')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf-8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False));raise SystemExit(0 if result['status']=='PASS_SINGLE_P2_ALLPRODUCT_OUTCOME_AUDITED' else 2)
