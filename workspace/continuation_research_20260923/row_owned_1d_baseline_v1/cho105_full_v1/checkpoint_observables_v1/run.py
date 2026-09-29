"""Exactly one saved-only eight-check evaluation; no solver or new reference."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import argparse,json,time,traceback
import numpy as np
import prepare as p

def archive(path):
    with np.load(path,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}

def evaluate(expected):
    plan=p.verify(expected);out=p.HERE/'evaluation-v1';p.need(not out.exists(),'One exclusive saved-only evaluation');out.mkdir()
    with(out/'intent.json').open('x') as f:json.dump(dict(plan_sha256=expected,attempts=1,solver_trajectories=0,reference_factorizations=0),f,indent=2)
    result=dict(status='FAIL_CHECKPOINT_OBSERVABLES',plan_sha256=expected,case_denominator=8,trajectory_denominator=4,
        cases=[],frames={},new_solver_trajectories=0,new_reference_factorizations=0,new_native_invocations=0,
        existing_acceptances_modified=False,new_acceptance_claims=False,performance_claimed=False,held_out=False,
        full_ReaxFF_force=False,charge_response_derivative=False,MD_stability_claim=False,
        force_levels_are_acceptance_thresholds=False,force_RMSE_plot_guides_eV_per_angstrom=list(p.LEVELS))
    start=time.monotonic();saved={}
    def guard():p.need(time.monotonic()-start<110,'110-second cooperative saved-only limit')
    try:
        model=p.load('model.py');independent=p.load('audit_saved.py')
        arrays=archive(plan['data']['arrays']);source=archive(plan['data']['source']);frames={}
        for frame in p.FRAMES:
            guard();m=model.frame_model(arrays,source,frame);refs={k:archive(v) for k,v in plan['frames'][str(frame)]['references'].items()}
            ih,ic,edges=independent.independent_edges(arrays,source,frame)
            p.need(np.array_equal(ih,m['h']) and np.array_equal(ic,m['chi']),'Independent source model join')
            checks={k:model.reference_check(m['h'] if k=='source' else m['h'].astype('f4').astype('f8'),
                m['chi'] if k=='source' else m['chi'].astype('f4').astype('f8'),v) for k,v in refs.items()}
            q64=refs['source']['q_kkt'];q32=refs['represented']['q_kkt'];lam=checks['source']['lambda_eV_per_e']
            metrics,vectors=model.observables(m['h'],m['chi'],q32,q64,lam,m['ii'],m['jj'],m['d'],m['dh'])
            prefix=f'frame{frame}_quantization_'
            for key,val in vectors.items():saved[prefix+key]=val
            independent.replay(ih,ic,edges,q32,q64,lam,metrics,saved,prefix)
            result['frames'][str(frame)]=dict(**m['info'],reference_checks=checks,represented_H32_reference_under_original_H64=metrics)
            frames[frame]=(m,refs,lam,edges)
        for case in plan['cases']:
            guard();m,refs,lam,edges=frames[case['frame']];raw=p.checked_q(case['q_archive'])
            p.need(p.identity(raw.view('u4').tobytes())['sha256']==case['q_bits_sha256'],'Unmodified saved checkpoint bits')
            q=raw.astype('f8');q64=refs['source']['q_kkt'];q32=refs['represented']['q_kkt']
            metrics,vectors=model.observables(m['h'],m['chi'],q,q64,lam,m['ii'],m['jj'],m['d'],m['dh'])
            prefix=case['case_id'].replace('-','_')+'_'
            for key,val in vectors.items():saved[prefix+key]=val
            saved[prefix+'raw_q_u32']=raw.view('u4');saved[prefix+'error_to_H32_reference']=q-q32
            saved[prefix+'H32_minus_H64_reference']=q32-q64
            proof=independent.replay(m['h'],m['chi'],edges,q,q64,lam,metrics,saved,prefix)
            represented=model.quality(m['h'].astype('f4').astype('f8'),m['chi'].astype('f4').astype('f8'),q,q32)
            result['cases'].append(dict(**case,raw_q_changed=False,represented_quality=represented,
                **metrics,independent_replay=proof))
        guard();p.verify(expected)
        with(out/'vectors.npz').open('xb') as f:np.savez_compressed(f,**saved)
        result.update(status='PASS_ALL_EIGHT_SAVED_CHECKPOINT_OBSERVABLES',evaluated_cases=8,
            retained_original_failed_checks=4,retained_original_accepted_checks=4,
            outputs={'vectors.npz':p.identity((out/'vectors.npz').read_bytes())},
            energy_caveat='Raw nonneutral energy gap changes by c*sum(q-qref) under chi+c; report quadratic and neutrality terms separately.',
            curve_limit='Only two saved checks per trajectory; no interpolation or cheapest-iteration inference.',
            work_caveat='H/SUM counts are paid host work. Paired traversals/phases are a saved-event mathematical schedule, excluding guards and native latency.')
    except Exception as exc:result.update(status='FAIL_CHECKPOINT_OBSERVABLES',error=repr(exc),traceback=traceback.format_exc())
    result['wall_seconds_operational']=time.monotonic()-start
    with(out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result[k] for k in ('status','case_denominator','wall_seconds_operational')}));return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);args=parser.parse_args()
    raise SystemExit(0 if evaluate(args.plan_sha256)['status']=='PASS_ALL_EIGHT_SAVED_CHECKPOINT_OBSERVABLES' else 2)
