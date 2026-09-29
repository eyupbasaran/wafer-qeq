"""Independent fixed-cohort saved-output audit; never imports a solver core."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import ast
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import time
import numpy as np
from scipy import sparse
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'single_pass_inner_v1/audit_saved.py'
PARENT_SHA='52a27909518b42af8cc36d1e175ef4c5976c6b198f4ba5a3def82756ded40484'
FRAMES=(998,1004,1010,1016)
ARMS={'baseline':2,'candidate':1}
PLAN_SHA='361bf22d1c1d582cc51126feb819ad404b20ce2ccae33d8f2630309a8b737198'
AUDIT_INPUT_SHA='ff5489e995320ce37664fb55ac62dfb7cac6a8fdcf0a68ff0b749d2ea2c99c4f'
def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded evidence')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def changed(text,before,after):
    need(text.count(before)==1,'Unique audited function anchor: '+before)
    return text.replace(before,after,1)
def replay_module():
    raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Pinned frame997 saved-result auditor')
    spec=importlib.util.spec_from_file_location('cohort_parent_audit',PARENT)
    m=importlib.util.module_from_spec(spec);exec(compile(raw,str(PARENT),'exec'),m.__dict__)
    tree=ast.parse(raw);lines=raw.decode().splitlines(keepends=True)
    functions={node.name:''.join(lines[node.lineno-1:node.end_lineno]) for node in tree.body if isinstance(node,ast.FunctionDef)}
    count=functions['count_ledger']
    for before,after in [('def count_ledger(result):','def count_ledger(result,passes):\n    need(type(passes) is int and passes in (1,2), "Fixed per-arm projection passes")'),
        ("'projection_search':k","'projection_search':passes*k"),("'projection_residual':k","'projection_residual':passes*k"),
        ('expected_total==8*k+4+7*c','expected_total==(6+2*passes)*k+4+7*c'),("('search',k)","('search',passes*k)"),
        ("('residual',k)","('residual',passes*k)"),
        ("formula='8*completed_updates + 4 + 7*checkpoints'","formula=f'{6+2*passes}*completed_updates + 4 + 7*checkpoints'")]:count=changed(count,before,after)
    replay=functions['replay']
    for before,after in [('def replay(result,t,chi,B,w):','def replay(result,t,chi,B,w,passes):'),
        ('ledger=count_ledger(result)','ledger=count_ledger(result,passes)'),('p=project(p,1)','p=project(p,passes)'),
        ('r=project(sub(r,mul(alpha,v)),1)','r=project(sub(r,mul(alpha,v)),passes)'),
        ('before==8*number+4+7*ci','before==(6+2*passes)*number+4+7*ci'),
        ("'changed P1 search'","'configured search projection'"),("'changed P1 residual'","'configured residual projection'")]:replay=changed(replay,before,after)
    exec(compile(count+'\n'+replay,str(PARENT)+'#explicit-pass-adapter','exec'),m.__dict__)
    m.adapter_identity=dict(parent_auditor_sha256=PARENT_SHA,adapted_function_sha256=hashlib.sha256((count+'\n'+replay).encode()).hexdigest(),
        altered_functions=['count_ledger','replay'],changes='Explicit fixed 1/1 or 2/2 inner projection pass count only')
    return m

def qualified(report):
    if report['status']!='PASS_COHORT_CASE_ENDPOINT_AND_REPLAY':return False
    replay=report.get('replay');counts=report['reported_counts'];endpoint=report.get('endpoint')
    need(report.get('attempt_verified') is True and isinstance(replay,dict) and isinstance(endpoint,dict)
         and endpoint.get('offline_joint_pass') is True,'PASS requires verified attempt, endpoint and replay')
    need(replay.get('vector_scalar_recurrence_replayed') is True and replay.get('changed_search_and_residual_projections_bitwise_verified') is True
         and replay.get('all_floating_operations_independently_replayed') is False,'Precisely scoped successful recurrence replay')
    for field,key in [('completed_updates','updates'),('H32_checkpoint','checkpoints'),('global_scalar_reductions_fp32','logical_scalar_reductions')]:
        need(type(counts.get(field)) is int and counts[field]==replay.get(key),'Reported count matches validated replay '+field)
    need(counts.get('H32_krylov')==replay['updates'] and replay.get('total_H')==counts['H32_krylov']+counts['H32_checkpoint'],'Qualified H counts')
    return True

def summarize(reports):
    expected={f'frame-{f}-{arm}' for f in FRAMES for arm in ARMS}
    need(set(reports)==expected,'All eight fixed case reports required; no subset selection')
    for case,value in reports.items():
        need(value['case_id']==case and value['frame'] in FRAMES and value['arm'] in ARMS
             and case==f"frame-{value['frame']}-{value['arm']}",'Case/frame/arm identity')
    validity={key:qualified(value) for key,value in reports.items()}
    all_pass=all(validity.values())
    totals={}
    for arm in ARMS:
        entries=[reports[f'frame-{f}-{arm}'] for f in FRAMES]
        totals[arm]=dict(cases=4,qualified=sum(validity[v['case_id']] for v in entries),
            failed_or_nonaccepted=sum(not validity[v['case_id']] for v in entries),
            reported_completed_updates=sum(v['reported_counts'].get('completed_updates',0) for v in entries),
            reported_scalar_reductions=sum(v['reported_counts'].get('global_scalar_reductions_fp32',0) for v in entries),
            reported_ordinary_H=sum(v['reported_counts'].get('H32_krylov',0) for v in entries),
            reported_accurate_H=sum(v['reported_counts'].get('H32_checkpoint',0) for v in entries),
            reported_H_products=sum(v['reported_counts'].get('H32_krylov',0)+v['reported_counts'].get('H32_checkpoint',0) for v in entries),
            all_counts_independently_qualified=all(validity[v['case_id']] for v in entries))
    pairs=[]
    for frame in FRAMES:
        base=reports[f'frame-{frame}-baseline'];candidate=reports[f'frame-{frame}-candidate']
        valid=validity[base['case_id']] and validity[candidate['case_id']]
        pairs.append(dict(frame=frame,both_endpoints_qualified=valid,
            logical_reduction_change=candidate['reported_counts'].get('global_scalar_reductions_fp32',0)-base['reported_counts'].get('global_scalar_reductions_fp32',0),
            ordinary_H_change=candidate['reported_counts'].get('H32_krylov',0)-base['reported_counts'].get('H32_krylov',0),
            accurate_H_change=candidate['reported_counts'].get('H32_checkpoint',0)-base['reported_counts'].get('H32_checkpoint',0),
            comparison_qualified=valid))
    return dict(status='PASS_FIXED_EIGHT_CASE_COHORT' if all_pass else 'COMPLETE_FIXED_COHORT_WITH_FAILED_OR_NONACCEPTED_CASES',
        expected_cases=8,reported_cases=8,all_cases_independently_qualified=all_pass,totals=totals,pairs=pairs,
        aggregate_logical_reduction_change=totals['candidate']['reported_scalar_reductions']-totals['baseline']['reported_scalar_reductions'],
        aggregate_ordinary_H_change=totals['candidate']['reported_ordinary_H']-totals['baseline']['reported_ordinary_H'],
        aggregate_accurate_H_change=totals['candidate']['reported_accurate_H']-totals['baseline']['reported_accurate_H'],
        aggregate_comparison_qualified=all_pass,cpu_only=True,native_prediction=False,performance_claimed=False,best_iterate_selection=False)

def pinned(record):
    need(identity(record['path'])=={k:record[k] for k in ('bytes','sha256')},'Pinned input/reference identity')
    return Path(record['path'])

def load_contract(plan_sha,audit_input_sha):
    need(identity(HERE/'plan.json')['sha256']==plan_sha==PLAN_SHA and identity(HERE/'audit-inputs.json')['sha256']==audit_input_sha==AUDIT_INPUT_SHA,'Exact prospectively frozen cohort and audit inputs')
    plan=read(HERE/'plan.json');audit=read(HERE/'audit-inputs.json')
    expected=[f'frame-{f}-{arm}' for f in FRAMES for arm in ARMS]
    need(plan['schema']=='single-pass-inner-cohort-v1' and plan['case_order']==expected and [c['case_id'] for c in plan['cases']]==expected,'Exactly eight ordered frozen cases')
    need(plan['scientific_attempts_max']==8 and plan['zero_start_each_case'] is True and plan['frame997_rerun'] is False
         and plan['arm']=='kahan_hq' and plan['maxiter']==200 and plan['period']==16 and plan['outer_seconds']==120,'Frozen cohort scope')
    need(plan['online_eta']==5e-7 and plan['offline_eta']==plan['offline_charge_max']==1e-6 and plan['neutrality']==2**-24
         and plan['initial_passes']==plan['checkpoint_charge_passes']==plan['checkpoint_gradient_passes']==2,'Unchanged gates and protected projections')
    for name,pin in plan['local_files'].items():need(identity(HERE/name)==pin,'Unchanged cohort producer '+name)
    for arm in ARMS:
        for name,pin in plan['modules'][arm].items():need(identity(HERE/'code-v1'/arm/name)==pin,'Unchanged per-arm module '+name)
    pinned(plan['local_once'])
    need(audit['schema']=='single-pass-cohort-audit-inputs-v1' and set(audit['frames'])==set(map(str,FRAMES)) and audit['solver_may_read'] is False,'Audit-only fixed reference inventory')
    pinned(audit['source_preparation'])
    for case in plan['cases']:
        need(case['frame'] in FRAMES and case['variant'] in ARMS and case['inner_passes']==ARMS[case['variant']]
             and case['case_id']==f"frame-{case['frame']}-{case['variant']}" and case['n']==3000
             and case['output']=='cases-v1/'+case['case_id'] and case['capture']=='captures-v1/'+case['case_id'],'Fixed case fields')
        need(set(case['inputs'])=={'h32_csr.npz','solver-inputs.npz','permutation.npz'},'Closed reference-free solver input inventory')
        for value in case['inputs'].values():pinned(value)
    for frame in FRAMES:
        pair=[c for c in plan['cases'] if c['frame']==frame]
        need(len(pair)==2 and pair[0]['inputs']==pair[1]['inputs'] and pair[0]['nnz']==pair[1]['nnz'],'Identical per-frame paired inputs')
    return plan,audit

def frame_data(case,audit,m):
    frame=case['frame'];records=audit['frames'][str(frame)]
    prep=read(pinned(records['preparation_result']));reference_path=pinned(records['reference_vectors'])
    need(prep['status']=='PASS_REPRESENTED_H32_REFERENCE' and prep['timestep']==frame and not prep['failed_gates']
         and prep['geometry']['n']==3000 and prep['geometry']['nnz']==case['nnz'],'Qualified frame-specific represented reference')
    for name,record in [('solver-only/h32_csr.npz',case['inputs']['h32_csr.npz']),('solver-only/solver-inputs.npz',case['inputs']['solver-inputs.npz']),('reference/reference-vectors.npz',records['reference_vectors'])]:
        need(prep['outputs'][name]=={k:record[k] for k in ('bytes','sha256')},'Same represented matrix/vector/reference preparation')
    h=sparse.load_npz(case['inputs']['h32_csr.npz']['path']);v=m.archive(case['inputs']['solver-inputs.npz']['path']);perm=m.archive(case['inputs']['permutation.npz']['path'])
    p=perm['new_to_old'];inverse=perm['old_to_new']
    need(h.shape==(3000,3000) and h.dtype==np.float32 and h.nnz==case['nnz'] and h.has_sorted_indices and h.has_canonical_format,'Represented canonical H32')
    need(set(v)=={'chi','B','w'} and all(x.dtype==np.float32 and x.shape==(3000,) for x in v.values()),'Original FP32 input vectors')
    need(p.dtype==inverse.dtype==np.int64 and p.shape==inverse.shape==(3000,) and np.array_equal(np.sort(p),np.arange(3000)) and np.array_equal(inverse[p],np.arange(3000)),'Exact shared permutation')
    reference=m.archive(reference_path);ref=reference['q_kkt'];lam=reference['lambda_kkt']
    need(ref.dtype==np.float64 and ref.shape==(3000,) and lam.dtype==np.float64 and lam.shape==() and np.isfinite(ref).all() and np.isfinite(lam),'Saved frame-specific FP64 KKT reference')
    original=m.original_auditor();h64=h.astype(np.float64);chi=v['chi'].astype(np.float64)
    kkt_error=original.norm(np.append(h64@ref+chi+lam,math.fsum(map(float,ref))))/original.norm(chi)
    need(kkt_error<1e-11,'Independent frame-specific saved KKT equation check')
    return dict(h64=h64,chi64=chi,reference=ref,p=p,inverse=inverse,inputs=v,kkt_relative_residual=kkt_error,original=original,
        reference_identity=identity(reference_path),preparation_identity=identity(records['preparation_result']['path']))

def audit_case(case,plan,data,m):
    cid=case['case_id'];folder=HERE/case['output'];capture_path=HERE/case['capture']/'result.json'
    cap=read(capture_path);result=read(folder/'result.json')
    need(cap['processes']==1 and cap['limit_seconds']==120 and cap['known_terminated'] is True
         and cap['command'][1:]==['-B',str((HERE/'run_case.py').resolve()),'--plan-sha256',PLAN_SHA,'--case',cid],'One bounded exact case process')
    need(result['case_id']==cid and result['frame']==case['frame'] and result['variant']==case['variant']
         and result['inner_search_passes']==result['inner_residual_passes']==case['inner_passes']
         and result['plan']==identity(HERE/'plan.json') and result['runner']==identity(HERE/'run_case.py') and result['inputs']==case['inputs'],'Saved case identity and frozen producer')
    need(type(result['scientific_attempts']) is int and result['scientific_attempts'] in (0,1) and result['cpu_only'] is True
         and result['native_execution'] is False and result['reference_read_by_candidate'] is False and result['zero_start'] is True,'Independent reference-free zero start')
    counts=result['counts'];need(all(type(x) is int and x>=0 for x in counts.values()),'Nonnegative integer reported counts')
    report=dict(case_id=cid,frame=case['frame'],arm=case['variant'],inner_passes=case['inner_passes'],status='NONACCEPTED_COHORT_CASE',
        source_case_status=result['status'],reported_counts=counts,attempt_verified=True,source_case_result=identity(folder/'result.json'),
        outer_capture=identity(capture_path),endpoint=None,replay=None,checkpoints=[],reference=data['reference_identity'],
        kkt_relative_residual=data['kkt_relative_residual'],source_case_error=result.get('error'),outer_failure=cap['failure'],
        cpu_only=True,native_prediction=False,performance_claimed=False,best_iterate_selection=False,
        all_floating_operations_independently_replayed=False,H_products_independently_replayed=False)
    if 'vectors' not in result:
        need(result['status']!='ONLINE_CANDIDATE_RETURNED','An accepted case must return its complete trace')
        return report
    need(identity(folder/'vectors.npz')==result['vectors'],'Exact saved cohort trace')
    t=m.archive(folder/'vectors.npz');need(result['arrays']=={n:dict(shape=list(v.shape),dtype=str(v.dtype)) for n,v in t.items()},'Complete saved trace metadata')
    report['vectors']=identity(folder/'vectors.npz')
    if 'last_q' in t:
        q=t['last_q'];need(q.shape==(3000,) and q.dtype==np.float32,'Saved last charge ABI')
        if np.isfinite(q).all():report['endpoint']=data['original'].quality(data['h64'],data['chi64'],q[data['inverse']].astype(np.float64),data['reference'])
    if result['status']!='ONLINE_CANDIDATE_RETURNED':
        report['scope']='Failed or nonaccepted case; retained last charge only, no complete recurrence or count-formula qualification.'
        return report
    need(cap['returncode']==0 and cap['passed'] is True and cap['failure'] is None and not cap.get('cpu_accounting_error') and result['scientific_attempts']==1,'Clean successful bounded online return')
    vectors=data['inputs'];p=data['p']
    replayed=m.replay(result,t,*(vectors[n][p].copy() for n in ('chi','B','w')),passes=case['inner_passes'])
    report['replay']=replayed
    report['checkpoints']=[dict(step=cp['step'],online_pass=cp['online_candidate'],restart=cp['restart'],
        **data['original'].quality(data['h64'],data['chi64'],t['checkpoint_q_after'][i][data['inverse']].astype(np.float64),data['reference'])) for i,cp in enumerate(result['checkpoints'])]
    report['status']='PASS_COHORT_CASE_ENDPOINT_AND_REPLAY' if report['endpoint']['offline_joint_pass'] else 'FAIL_COHORT_CASE_INDEPENDENT_ENDPOINT'
    return report

def audit_cohort(plan_sha,audit_input_sha):
    started=time.monotonic();plan,audit=load_contract(plan_sha,audit_input_sha);m=replay_module()
    batch=read(HERE/'batch-v1/result.json');intent=read(HERE/'batch-v1/intent.json')
    need(batch['plan']==intent['plan']==identity(HERE/'plan.json') and intent['case_order']==plan['case_order']
         and batch['max_scientific_attempts']==8 and batch['source_case_retries']==0 and batch['native_execution'] is False,'Fixed batch custody')
    attempted=[x['case_id'] for x in batch['cases']]
    need(attempted==plan['case_order'][:len(attempted)] and len(attempted)==len(set(attempted)),'Only ordered single attempts; no hidden extra case')
    for item in batch['cases']:need(item['capture']==identity(HERE/'captures-v1'/item['case_id']/'result.json'),'Batch binds every child capture')
    reports={};data={}
    for case in plan['cases']:
        cid=case['case_id'];basic=dict(case_id=cid,frame=case['frame'],arm=case['variant'],reported_counts={},replay=None,endpoint=None,attempt_verified=False)
        try:
            need(cid in attempted,'Frozen case was not attempted; cohort incomplete')
            if case['frame'] not in data:data[case['frame']]=frame_data(case,audit,m)
            reports[cid]=audit_case(case,plan,data[case['frame']],m)
        except BaseException as exc:
            path=HERE/case['output']/'result.json'
            if path.is_file():
                raw=read(path);basic['reported_counts']={n:v for n,v in raw.get('counts',{}).items() if type(v) is int and v>=0};basic['source_case_status']=raw.get('status')
            reports[cid]=dict(basic,status='FAIL_COHORT_CASE_AUDIT',error=repr(exc),counts_independently_qualified=False)
    report=summarize(reports);report.update(cases=reports,attempted_cases=len(attempted),plan=identity(HERE/'plan.json'),audit_inputs=identity(HERE/'audit-inputs.json'),
        batch_result=identity(HERE/'batch-v1/result.json'),replay_adapter=m.adapter_identity,source_schema='fixed four temporal frame pairs',
        all_floating_operations_independently_replayed=False,H_products_independently_replayed=False,
        endpoint_reference='Each frame represented H32 promoted to FP64 and its saved KKT charge; inputs unpermuted by exact old_to_new.',
        elapsed_seconds_operational=time.monotonic()-started)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--plan-sha256',required=True);p.add_argument('--audit-inputs-sha256',required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args();need(args.output.resolve().is_relative_to(HERE),'Owned exclusive audit output')
    result=audit_cohort(args.plan_sha256,args.audit_inputs_sha256);result['auditor']=identity(Path(__file__))
    with args.output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['all_cases_independently_qualified'] else 2)
