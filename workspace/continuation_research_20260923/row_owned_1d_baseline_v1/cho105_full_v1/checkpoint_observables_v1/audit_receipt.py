"""Independent final provenance/work/raw-array join; no new physical evaluation."""
import hashlib,json,math,sys,traceback
from pathlib import Path
import numpy as np
import prepare as p
PLAN='ae8052747188756e7e1c61256acf81bb1783c3c618ddbf19ba24227ee5144668'
RESULT='f585f3a66bf9f3146c6a8ae372b05b2cf55811ef39a2e60398dd5778f787f853'

def closed_capture(capture):
    p.need(capture['passed'] is True and capture['known_terminated'] is True and capture['returncode']==0
        and capture['failure'] is None and capture['processes']==1 and capture['limit_seconds']==120,'Closed single bounded evaluator')
    command=capture['command']
    p.need(len(command)==5 and Path(command[0]).resolve()==Path(sys.executable).resolve() and command[1]=='-B'
        and Path(command[2]).resolve()==(p.HERE/'run.py').resolve() and command[3:] == ['--plan-sha256',PLAN],'Exact evaluator command and frozen plan')

def near(a,b,label):p.need(abs(a-b)<=2e-13+2e-12*abs(b),'Saved-array metric '+label)

def recheck_work(event,schedule,reported):
    meta=event['metadata'];c=meta['counts_after'];a=c['auxiliary'];ch=c['charge'];ex=c['extra'];cut=event['index']
    h=a['source_returned_matvecs']+a.get('fresh_residual_H_products',0)+ch['H32_checkpoint']
    sums=a['logical_sum_reductions']+ch['global_scalar_reductions_fp32']+ex['reconstruction_reductions']+ex['centering_logical_SUM']
    hprefix=[]
    for t in schedule['H_traversals']:
        if all(l['event']<=cut for l in t['lanes']):hprefix.append(t)
        else:p.need(all(l['event']>cut for l in t['lanes']),'No mixed old/future H traversal')
    p.need([t['index'] for t in hprefix]==list(range(len(hprefix))),'Independent H prefix ordering')
    ids=[l['source_H_call'] for t in hprefix for l in t['lanes']]
    p.need(sorted(ids)==list(range(1,h+1)),'Independent paid H identity coverage')
    tail=f'check{meta["round"]}:charge_L1';end=[i for i,t in enumerate(schedule['scalar_phases']) if t['stage']==tail]
    p.need(len(end)==1,'One scalar prefix endpoint');sp=schedule['scalar_phases'][:end[0]+1]
    p.need(sum(len(t['lanes']) for t in sp)==sums,'Independent paid SUM lane coverage')
    expected={'total_H':h,'logical_SUM_lanes':sums,'prospective_paired_H_traversals':len(hprefix),
        'prospective_paired_SUM_phases':len(sp),'completed_updates':a['completed_updates']}
    for name,value in expected.items():p.need(reported[name]==value,'Independent work join '+name)
    return expected

def audit():
    out=p.HERE/'audit-result-v1.json';p.need(not out.exists(),'Exclusive independent receipt audit')
    report=dict(status='FAIL_CHECKPOINT_OBSERVABLE_RECEIPT',case_denominator=8,verified_cases=0,checks=[],
        new_solver_trajectories=0,new_reference_factorizations=0,new_native_invocations=0,new_acceptance_claims=False)
    try:
        plan=p.verify(PLAN);prior=p.load('prepare.py');rd=prior.Reader()
        result=rd.json(p.HERE/'evaluation-v1/result.json',RESULT)
        capture=rd.json(p.HERE/'evaluation-capture-v1/result.json');closed_capture(capture)
        rd.read(p.HERE/'evaluation-capture-v1/stdout.txt');rd.read(p.HERE/'evaluation-capture-v1/stderr.txt')
        p.need(result['status']=='PASS_ALL_EIGHT_SAVED_CHECKPOINT_OBSERVABLES' and not result.get('error') and not result.get('traceback'),'Successful closed saved evaluation')
        p.need(result['plan_sha256']==PLAN and result['case_denominator']==result['evaluated_cases']==8,'All eight preserved outputs')
        p.need(len(result['cases'])==8 and result['retained_original_failed_checks']==result['retained_original_accepted_checks']==4,'No selection by outcome')
        p.need(all(result[k] is False for k in ('new_acceptance_claims','existing_acceptances_modified','performance_claimed','full_ReaxFF_force','charge_response_derivative','MD_stability_claim')),'Scope flags unchanged')
        intent=rd.json(p.HERE/'evaluation-v1/intent.json');p.need(intent==dict(plan_sha256=PLAN,attempts=1,solver_trajectories=0,reference_factorizations=0),'Exactly one saved-only attempt')
        rd.read(p.HERE/'evaluation-v1/vectors.npz',result['outputs']['vectors.npz'])
        with np.load(p.HERE/'evaluation-v1/vectors.npz',allow_pickle=False) as z:vectors={n:z[n].copy() for n in z.files}
        cohort=rd.json(p.CHO/'centered_cohort_v1/audit-result-v1.json');first=rd.json(p.CHO/'centering_screen_v1/auditv2/result-v1.json')
        for fixed,row in zip(plan['cases'],result['cases']):
            for k,value in fixed.items():p.need(row[k]==value,'Frozen case metadata '+k)
            frame=fixed['frame'];folder=Path(fixed['q_archive']).parent.parent
            original=rd.json(folder/'result.json');event=original['events'][fixed['event_index']]
            p.need(event['identity']==fixed['event_identity'] and event['kind']=='check','Exact saved check identity')
            assessment=first if frame==0 else next(a for a in cohort['cases'] if a['frame']==frame)
            work=recheck_work(event,assessment['schedule'],row['work'])
            raw=p.checked_q(fixed['q_archive']);prefix=fixed['case_id'].replace('-','_')+'_'
            np.testing.assert_array_equal(vectors[prefix+'raw_q_u32'],raw.view('u4'))
            np.testing.assert_array_equal(vectors[prefix+'q'],raw.astype('f8'))
            p.need(hashlib.sha256(raw.view('u4').tobytes()).hexdigest()==fixed['q_bits_sha256'] and row['raw_q_changed'] is False,'Raw q custody')
            df=vectors[prefix+'force_error'];p.need(df.shape==(105,3) and np.isfinite(df).all(),'Full saved force error shape')
            rmse=math.sqrt(math.fsum(float(x)*float(x) for x in df.ravel())/315)
            maxatom=max(math.sqrt(math.fsum(float(x)*float(x) for x in v)) for v in df)
            near(row['fixed_charge_force_component_RMSE_eV_per_angstrom'],rmse,'force RMSE')
            near(row['fixed_charge_force_atom_vector_max_eV_per_angstrom'],maxatom,'force maxatom')
            near(row['stable_energy_difference_eV'],sum(row[k] for k in ('energy_quadratic_eV','energy_neutrality_term_eV','reference_KKT_roundoff_term_eV')),'gauge/neutrality decomposition')
            p.need(row['independent_replay']['energy_and_force_replay'] is True and row['independent_replay']['raw_q_changed'] is False,'Independent per-observation replay completed')
            report['checks'].append(dict(case_id=row['case_id'],original_online_accepted=row['original_online_accepted'],work=work,
                force_RMSE_eV_per_angstrom=rmse,force_max_atom_vector_eV_per_angstrom=maxatom,
                below_plot_guides={str(v):rmse<=v for v in p.LEVELS},plot_guides_are_acceptance_thresholds=False))
        p.verify(PLAN);rd.finish()
        report.update(status='PASS_ALL_EIGHT_CHECKPOINT_RECEIPTS_AND_ARRAYS_JOINED',verified_cases=8,
            plan_sha256=PLAN,result_sha256=RESULT,input_files=rd.files,
            audit_source=p.identity(Path(__file__).read_bytes()),new_physical_evaluation=False)
    except Exception as exc:report.update(status='FAIL_CHECKPOINT_OBSERVABLE_RECEIPT',error=repr(exc),traceback=traceback.format_exc())
    with out.open('x') as f:json.dump(report,f,indent=2,allow_nan=False)
    print(json.dumps({k:report[k] for k in ('status','case_denominator','verified_cases')}));return report

if __name__=='__main__':raise SystemExit(0 if audit()['status']=='PASS_ALL_EIGHT_CHECKPOINT_RECEIPTS_AND_ARRAYS_JOINED' else 2)
