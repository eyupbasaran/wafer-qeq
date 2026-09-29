"""Six saved ordering outcomes; independent endpoints and conditional recurrence.

No solver core or arithmetic model is imported or executed. Preserved auditors
replay scalar/vector operations conditional on the saved Hp/Hq arrays.
"""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import ast
import hashlib
import json
from pathlib import Path
import time
import types
import numpy as np
import prepare

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'arithmetic_generality_design_v1/audit_saved.py'
PARENT_SHA='beb8849e5e1007efff8d2c417f5f4a78ce46b31116bd8e19a25e578607b7ccc4'
CASES=prepare.CASES
PASS='PASS_ORDERING_P2_ARITHMETIC_ENDPOINT_LEDGER_AND_CONDITIONAL_REPLAY'
ORDERINGS=('identity','seed1')
LABELS=('ordinary','pairwise','neumaier')
COUNTS=('completed_updates','H32_krylov','H32_checkpoint','global_scalar_reductions_fp32')
need=prepare.need
identity=prepare.identity
read=prepare.read


def parent():
    need(identity(PARENT)['sha256']==PARENT_SHA,'Exact qualified twelve-case auditor source')
    tree=ast.parse(PARENT.read_bytes())
    imports=[n for n in tree.body if isinstance(n,ast.Import) and any(x.name=='prepare' for x in n.names)]
    need(len(imports)==1 and len(imports[0].names)==1,'One explicit preparation dependency')
    tree.body.remove(imports[0])
    m=types.ModuleType('ordering_saved_parent');m.__file__=str(PARENT);m.prepare=prepare
    exec(compile(tree,str(PARENT),'exec'),m.__dict__)
    m.HERE=HERE;m.CASES=CASES;m.PASS=PASS
    return m


M=parent()
verify_model_ledger=M.verify_model_ledger
row_census=M.row_census
audited=M.audited


def helpers(expected):
    p,g,a=M.helpers(expected)
    # M already generated the authenticated frame998/P2/online1e-6 case body.
    # Insert one selected-order guard into that exact generated body.
    source=p.audit_case
    def checked(case,plan,g,a,problem,census):
        try:
            result=read(HERE/'cases'/case['case_id']/'result.json')
            verify_selected_order(result,case,plan)
        except Exception as exc:
            return dict(case_id=case['case_id'],case=case,status='FAIL_SAVED_CASE_AUDIT',qualified=False,error=repr(exc))
        return source(case,plan,g,a,problem,census)
    p.audit_case=checked
    return p,g,a


def verify_selected_order(result,case,plan):
    need(case in CASES and case['frame']==998 and case['ordering_label'] in ORDERINGS,'Exact selected case')
    need(plan['ordering_label']==case['ordering_label']
         and result['ordering_label']==case['ordering_label']
         and result['inputs']==plan['inputs'],'Selected ordering and solver inputs agree')


def verify_plan(expected):
    need(identity(HERE/'plan.json')['sha256']==expected,'Explicit frozen six-case plan')
    plan=read(HERE/'plan.json');need(plan==prepare.prospective(),'All frozen source, ordering and policy identities')
    need(plan['cases']==list(CASES) and plan['case_order']==[c['case_id'] for c in CASES]
         and len(CASES)==6 and plan['scientific_attempts_total']==6,'Closed ordered six-case denominator')
    need([(c['ordering_label'],c['checkpoint_label']) for c in CASES]==[(o,l) for o in ORDERINGS for l in LABELS],'Prospective order without selection')
    need(set(plan['orderings'])==set(ORDERINGS) and set(plan['frames'])=={'998'},'Only frame998 and two named orderings')
    need(plan['online_eta']==plan['offline_eta']==plan['offline_charge_max']==1e-6
         and plan['neutrality']==2**-24 and plan['cold_start'] is True,'Unchanged common gates')
    need(all(plan[n]==2 for n in ('initial_passes','inner_search_passes','inner_residual_passes','checkpoint_charge_passes','checkpoint_gradient_passes')),'All original P2 sites')
    need(plan['period']==16 and plan['maxiter']==200 and plan['cooperative_seconds']==110
         and plan['outer_seconds']==120 and plan['batch_seconds']==720
         and plan['scientific_attempts_per_case']==1 and plan['automatic_retry'] is False,'Single-attempt finite bounds')
    _,expected_audit,_=prepare.input_bindings();audit=read(HERE/'audit-inputs.json')
    need(audit==expected_audit and audit['solver_may_read'] is False,'Separate unchanged reference contract')
    for label,ordering in plan['orderings'].items():
        need(ordering['ordering_label']==label and ordering['frame']==998 and ordering['n']==3000,'Exact ordering record')
        for record in ordering['inputs'].values():
            need(identity(record['path'])=={k:record[k] for k in ('bytes','sha256')},'All selected solver inputs preserved')
        for name in ('h32_csr.npz','solver-inputs.npz'):
            need(ordering['inputs'][name]==plan['frames']['998']['inputs'][name],'Same original matrix and vectors')
    return plan,audit


def frame_problem(case,ordering,refs,a):
    need(ordering['ordering_label']==case['ordering_label'],'Selected order problem')
    perm=a.archive(ordering['inputs']['permutation.npz']['path'])
    expected=np.arange(3000,dtype=np.int64)
    if case['ordering_label']=='seed1':expected=np.random.Generator(np.random.PCG64(1)).permutation(expected)
    need(set(perm)=={'new_to_old','old_to_new'} and np.array_equal(perm['new_to_old'],expected)
         and np.array_equal(perm['old_to_new'],np.argsort(expected)),'Independently specified identity or PCG64(seed1) permutation')
    problem,census=M.frame_problem(case,ordering,refs,a)
    problem['ordering_label']=case['ordering_label']
    return problem,census


def summarize(reports,g):
    need(len(reports)==6 and [r['case_id'] for r in reports]==[c['case_id'] for c in CASES],'Every fixed outcome retained in order')
    for case,r in zip(CASES,reports):need(r['case']==case,'Exact ordering/policy correspondence')
    audit_ids=[r['case_id'] for r in reports if audited(r)]
    valid={r['case_id']:bool(audited(r) and g.qualified(r)) for r in reports}
    totals={}
    for label in LABELS:
        group=[r for r in reports if r['case']['checkpoint_label']==label]
        totals[label]=dict(planned=2,audited=sum(audited(r) for r in group),qualified=sum(valid[r['case_id']] for r in group),
            observed_reported_counts={k:sum(r.get('actual_reported_counts',{}).get(k,0) for r in group
                if type(r.get('actual_reported_counts',{}).get(k,0)) is int and r.get('actual_reported_counts',{}).get(k,0)>=0) for k in COUNTS},
            all_counts_independently_audited=all(audited(r) for r in group),
            accepted_solve_comparison_qualified=all(valid[r['case_id']] for r in group))
    byid={r['case_id']:r for r in reports};comparisons=[]
    for ordering in ORDERINGS:
        for left,right in (('ordinary','pairwise'),('ordinary','neumaier'),('pairwise','neumaier')):
            x=byid[f'frame-998-{ordering}-{left}'];y=byid[f'frame-998-{ordering}-{right}']
            ok=valid[x['case_id']] and valid[y['case_id']]
            comparisons.append(dict(frame=998,ordering_label=ordering,baseline=left,candidate=right,both_accepted=ok,
                candidate_minus_baseline_counts={k:y['actual_reported_counts'][k]-x['actual_reported_counts'][k] for k in COUNTS} if ok else None))
    return dict(status='PASS_ALL_SIX_ORDERING_OUTCOMES_AUDITED' if len(audit_ids)==6 else 'INCOMPLETE_OR_FAILED_SIX_CASE_AUDIT',
        cases=reports,planned_case_count=6,audited_outcome_count=len(audit_ids),audited_case_ids=audit_ids,
        qualified_case_count=sum(valid.values()),qualified_case_ids=[k for k,v in valid.items() if v],no_case_omitted=True,
        totals=totals,paired_comparisons=comparisons,cpu_only=True,native_execution=False,native_prediction=False,
        performance_claimed=False,H_products_independently_replayed=False,all_floating_operations_independently_replayed=False,
        source_solver_or_H_model_rerun=False,count_to_native_SUM_phases_claimed=False,
        original_online_policy_qualified=False,cap_outcomes_are_scientific_results_not_infrastructure_failures=True,
        scope='One previously used frame998 with identity and PCG64(seed1) coordinates; cold P2 sensitivity only, no native or chemical generality claim.')


def batch_attempts(plan):
    folder=HERE/'batch-v1';intent=read(folder/'intent.json');batch=read(folder/'result.json');pin=identity(HERE/'plan.json')
    need(intent==dict(plan=pin,case_order=plan['case_order'],limit_seconds=720),'Exact fixed batch intent')
    need(batch['plan']==pin and batch['max_scientific_attempts']==6 and batch['source_case_retries']==0
         and batch['native_execution'] is False and batch['limit_seconds']==720,'Bounded batch custody')
    ids=[r['case_id'] for r in batch['cases']]
    need(ids==plan['case_order'][:len(ids)] and len(ids)==len(set(ids)),'Ordered unique attempted cases')
    for record in batch['cases']:
        path=HERE/('capture-'+record['case_id']+'-v1')/'result.json'
        need(record['capture']==identity(path),'Every attempted capture bound')
        cap=read(path);need(record['known_terminated']==cap['known_terminated'] and record['passed']==cap['passed'],'Batch and child agree')
    return ids,batch


def audit_all(expected):
    start=time.monotonic();plan,refs=verify_plan(expected);p,g,a=helpers(expected)
    try:attempted,batch=batch_attempts(plan);batch_error=None
    except Exception as exc:attempted=[];batch={};batch_error=repr(exc)
    problems={};reports=[]
    for case in CASES:
        try:
            need(case['case_id'] in attempted,'Case recorded in fixed batch')
            label=case['ordering_label'];ordering=plan['orderings'][label]
            if label not in problems:problems[label]=frame_problem(case,ordering,refs,a)
            problem,census=problems[label]
            selected=dict(plan,frame=998,ordering_label=label,nnz=ordering['nnz'],inputs=ordering['inputs'])
            report=p.audit_case(case,selected,g,a,problem,census)
            report.update(reference=problem['reference_identity'],reference_preparation=problem['reference_audit_identity'],
                kkt_relative_residual=problem['kkt_relative_residual'],row_census=census,
                endpoint_coordinates='original q = saved q[old_to_new]',ordering_label=label)
        except Exception as exc:report=dict(case_id=case['case_id'],case=case,status='FAIL_SAVED_CASE_AUDIT',qualified=False,error=repr(exc))
        report.pop('fixed_own_chunk_assumption',None);report.pop('native_schedule_reproduced',None)
        reports.append(report)
    result=summarize(reports,g)
    result.update(plan=identity(HERE/'plan.json'),audit_inputs=identity(HERE/'audit-inputs.json'),auditor=identity(Path(__file__)),
        attempted_cases=len(attempted),batch_error=batch_error,batch_status=batch.get('status'),
        preserved_auditor=identity(PARENT),case_audit_adaptation_sha256=p.audit_adaptation_sha256,
        terminal_adaptation_sha256=a.terminal_adaptation_sha256,elapsed_seconds_operational=time.monotonic()-start)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();need(args.output.resolve().is_relative_to(HERE) and not args.output.exists(),'Exclusive owned audit output')
    result=audit_all(args.plan_sha256)
    with args.output.open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False));raise SystemExit(0 if result['status']=='PASS_ALL_SIX_ORDERING_OUTCOMES_AUDITED' else 2)
