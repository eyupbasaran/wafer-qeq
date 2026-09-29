"""Prospective all-checkpoint selection and paid-work joins; no observables/solves."""
import hashlib,importlib.util,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;CHO=HERE.parent;OLD=CHO/'saved_endpoint_observables_v1'
FRAMES=(0,1,7,15)
PARENT_PLAN='9e02b7e5fe5f406c0b5ced5df7723a041a7c4ae3d73a625cd5b1507406d04a24'
HELPERS={'prepare.py':'b3a1368a7f3bfbca67141398bd282d8528aa847b70fb88f9199de34fe6abafb0',
 'model.py':'3f7ea9dbc058efbd8696e19d33079d058d13ec294b9ed2e0af3223074703bae0',
 'audit_saved.py':'ac0aaeaa306bcf9a2e29f67d7b744fb8be639d90bb52a3ad962c057826721ef8'}
PARENT_AUDIT='d0a3922ce8cb5d9070dcb537bb1c94e9b9acc0d589d9db85b191e191a43c8d31'
FILES=('prepare.py','run.py','test_control.py','PROTOCOL.md')
LEVELS=(1e-8,1e-7,1e-6,1e-5) # eV/angstrom; plotting guides, not acceptance gates.

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_text())
def load(name):
    path=OLD/name;need(identity(path.read_bytes())['sha256']==HELPERS[name],'Pinned saved-only helper '+name)
    spec=importlib.util.spec_from_file_location('checkpoint_'+name.replace('.','_'),path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def checked_q(path):
    with np.load(path,allow_pickle=False) as z:
        need(set(z.files)=={'qraw','u','sum_s','sum_t','q','Hq','g','r_fresh','eta','charge_sum','l1','xi','den'},'Exact saved check ABI')
        q=z['q'].copy();need(q.dtype==np.dtype('f4') and q.shape==(105,) and np.isfinite(q).all(),'Finite unchanged checked q')
    return q

def prefix_work(event,schedule):
    """Join original counts_after to the already audited legal paired schedule."""
    need(event['kind']=='check','Checkpoint only');meta=event['metadata'];round_=meta['round'];cut=event['index']
    need(meta['label']==event['label']==f'check-{round_:02d}','Exact check label')
    hrows=schedule['H_traversals'];srows=schedule['scalar_phases']
    for rows in (hrows,srows):need([r['index'] for r in rows]==list(range(len(rows))),'Contiguous canonical schedule')
    selected=[];past=False
    for row in hrows:
        flags=[lane['event']<=cut for lane in row['lanes']]
        need(all(flags) or not any(flags),'No traversal straddles checkpoint')
        need(row['active_vector_width']==len(flags) and len(flags) in (1,2),'Closed active width')
        if all(flags):need(not past,'H prefix is contiguous');selected.append(row)
        else:past=True
    ends=[i for i,row in enumerate(srows) if row['stage']==f'check{round_}:charge_L1']
    need(len(ends)==1,'One complete checkpoint SUM endpoint');sums=srows[:ends[0]+1]
    expected_stages=('reconstruction','q_project_1','q_project_2','gradient_project_1','gradient_project_2','residual_norm','charge_sum','charge_L1')
    need([r['stage'] for r in sums[-8:]]==[f'check{round_}:{s}' for s in expected_stages],'Complete paid check SUM tail')
    for row in sums:
        need(row['mathematical_width']==len(row['lanes']) and len(row['lanes']) in (1,2),'Closed SUM width')
        for lane in row['lanes']:need('event' not in lane or lane['event']<=cut,'No future scalar lane')
    c=meta['counts_after'];a=c['auxiliary'];ch=c['charge'];extra=c['extra']
    ordinary=a['source_returned_matvecs'];accurate=a.get('fresh_residual_H_products',0)+ch['H32_checkpoint']
    actual_sum=a['logical_sum_reductions']+ch['global_scalar_reductions_fp32']+extra['reconstruction_reductions']+extra['centering_logical_SUM']
    ids=[lane['source_H_call'] for row in selected for lane in row['lanes']]
    need(len(ids)==len(set(ids)) and sorted(ids)==list(range(1,ordinary+accurate+1)),'Every paid H exactly once in prefix')
    need(sum(r['active_vector_width'] for r in selected)==ordinary+accurate,'H products join counts_after')
    need(sum(r['mathematical_width'] for r in sums)==actual_sum,'SUM lanes join counts_after')
    need(a['completed_updates']==sum(meta['cumulative_updates'].values()),'Per-lane cumulative update join')
    return dict(completed_updates=a['completed_updates'],per_rhs_updates=meta['cumulative_updates'],ordinary_H=ordinary,
        accurate_H=accurate,total_H=ordinary+accurate,logical_SUM_lanes=actual_sum,
        prospective_paired_H_traversals=len(selected),prospective_paired_SUM_phases=len(sums),
        double_width_H_traversals=sum(r['active_vector_width']==2 for r in selected),
        single_width_H_traversals=sum(r['active_vector_width']==1 for r in selected),
        completed_checks=round_+1,centering_SUM=extra['centering_logical_SUM'],
        native_guard_phases_included=False,cycles_or_latency_predicted=False)

def prospective():
    prior=load('prepare.py');parent=prior.verify(PARENT_PLAN);rd=prior.Reader()
    audit=rd.json(OLD/'audit-result-v1.json',PARENT_AUDIT)
    need(audit['status']=='PASS_SIX_SAVED_OBSERVABLES_INDEPENDENTLY_REPLAYED','Prior physical-model validation')
    first=rd.json(CHO/'centering_screen_v1/auditv2/result-v1.json',prior.PINS['centering_screen_v1/auditv2/result-v1.json'])
    cohort=rd.json(CHO/'centered_cohort_v1/audit-result-v1.json',prior.PINS['centered_cohort_v1/audit-result-v1.json'])
    rows=[]
    for frame in FRAMES:
        oldcase=next(c for c in parent['cases'] if c['frame']==frame and c['kind']=='host-centered')
        folder=Path(oldcase['q_archive']).parent;result=rd.json(folder/'result.json',parent['input_files'][str((folder/'result.json').resolve())])
        assessment=first if frame==0 else next(r for r in cohort['cases'] if r['frame']==frame)
        need(assessment['qualified'] is True and assessment['all_saved_H_and_event_arithmetic_replayed'] is True,'Complete original trajectory replay')
        need(result['status']=='FIRST_ACCEPTED' and not result.get('error') and not result.get('traceback'),'Preserved successful trajectory')
        checks=[e for e in result['events'] if e['kind']=='check']
        need([(e['index'],e['label'],e['metadata']['accepted']) for e in checks]==[(3,'check-00',False),(9,'check-01',True)],'All available checks including failures')
        for e in checks:
            path=(folder/e['path']).resolve();need(path.is_relative_to(folder),'Contained saved event');rd.read(path,e['identity'])
            q=checked_q(path);work=prefix_work(e,assessment['schedule'])
            if e is checks[-1]:
                need(np.array_equal(q.view('u4'),prior.read_q(oldcase).view('u4')),'Final check equals prior accepted endpoint exactly')
                counts=assessment['counts'];need(work['total_H']==counts['total_H'] and work['logical_SUM_lanes']==counts['logical_SUM_lanes'],'Final work joins complete canonical audit')
            rows.append(dict(case_id=f'frame-{frame}-{e["label"]}',frame=frame,round=e['metadata']['round'],event_index=e['index'],
                original_online_accepted=e['metadata']['accepted'],original_online_eta=e['metadata']['eta'],
                original_online_xi=e['metadata']['xi'],q_archive=str(path),q_bits_sha256=identity(q.view('u4').tobytes())['sha256'],
                event_identity=e['identity'],work=work,prior_audit=oldcase['prior_audit']))
    need(len(rows)==8,'All eight check denominator');rd.finish()
    files=dict(parent['input_files']);files.update(rd.files)
    for name in HELPERS:files[str((OLD/name).resolve())]=identity((OLD/name).read_bytes())
    files[str((OLD/'plan.json').resolve())]=identity((OLD/'plan.json').read_bytes())
    return dict(schema='all-centered-checkpoint-observables-v1',cases=rows,case_denominator=8,trajectory_denominator=4,
        failed_online_checks=4,accepted_online_checks=4,frames=parent['frames'],frame_order=list(FRAMES),data=parent['data'],
        parent_plan_sha256=PARENT_PLAN,input_files=files,local_files={n:identity((HERE/n).read_bytes()) for n in FILES},
        force_RMSE_plot_guides_eV_per_angstrom=list(LEVELS),force_levels_are_acceptance_thresholds=False,
        outer_seconds=120,cooperative_seconds=110,automatic_retry=False,solver_trajectories=0,reference_factorizations=0,
        native_invocations=0,existing_acceptances_modified=False,new_acceptance_claims=False,held_out=False,
        full_ReaxFF_force=False,charge_response_derivative=False,MD_stability_claim=False,
        force_definition=parent['force_definition'],scope='Posthoc all saved checks from four existing centered CHO development trajectories; no interpolated iterations')

def verify(expected):
    raw=(HERE/'plan.json').read_bytes();need(identity(raw)['sha256']==expected,'Exact prospective freeze');plan=json.loads(raw)
    need([(r['frame'],r['round']) for r in plan['cases']]==[(f,r) for f in FRAMES for r in (0,1)],'Closed eight-case denominator')
    for name,w in plan['local_files'].items():need(identity((HERE/name).read_bytes())==w,'Frozen source '+name)
    prior=load('prepare.py');rd=prior.Reader()
    for path,w in plan['input_files'].items():rd.read(path,w)
    return plan

def freeze():
    need(not(HERE/'plan.json').exists() and not(HERE/'evaluation-v1').exists(),'Exclusive new checkpoint evaluation')
    tests=read(HERE/'tests-v2/result.json');need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0 and tests['failure'] is None,'Passed bounded source/tests')
    plan=prospective();plan['tests']=identity((HERE/'tests-v2/result.json').read_bytes())
    with(HERE/'plan.json').open('x') as f:json.dump(plan,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status='PASS_EIGHT_CHECKPOINTS_FROZEN',plan=identity((HERE/'plan.json').read_bytes()),new_evaluations=0)))

if __name__=='__main__':freeze()
