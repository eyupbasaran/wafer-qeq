"""One bounded saved-endpoint evaluation; no solver, factorization or native API."""
import os
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[name]='1'
import argparse,json,time,traceback
import numpy as np
import prepare as p
import model as m

def archive(path):
    with np.load(path,allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}

def replay_prior_quality(got,prior):
    aliases={'projected_relative_residual':('projected_relative_residual','true_projected_relative_residual'),
        'charge_max_abs_error_e':('charge_max_abs_error','charge_max_abs_error'),
        'scaled_neutrality':('scaled_neutrality','scaled_neutrality'),
        'charge_sum_e':('charge_sum','charge_sum')}
    for key,names in aliases.items():
        source=next(n for n in names if n in prior)
        p.need(abs(got[key]-prior[source])<=1e-13*max(1.,abs(prior[source])),'Unchanged saved represented-quality '+key)

def evaluate(expected):
    plan=p.verify(expected);out=p.HERE/'evaluation-v1';p.need(not out.exists(),'Exactly one exclusive saved evaluation');out.mkdir()
    intent=dict(plan_sha256=expected,attempts=1,solver_trajectories=0,reference_factorizations=0,native_invocations=0)
    with(out/'intent.json').open('x') as f:json.dump(intent,f,indent=2)
    result=dict(status='FAIL_SAVED_QEQ_OBSERVABLES',case_denominator=6,cases=[],frames={},
        plan_sha256=expected,solver_trajectories=0,reference_factorizations=0,new_native_invocations=0,
        existing_acceptances_modified=False,new_acceptance_claims=False,full_ReaxFF_force=False,
        charge_response_derivative=False,MD_stability_claim=False,force_definition=plan['force_definition'],
        held_out=False,performance_claimed=False)
    start=time.monotonic();saved={}
    def guard():p.need(time.monotonic()-start<110,'110-second cooperative saved-only bound')
    try:
        arrays=archive(plan['data']['arrays']);source=archive(plan['data']['source']);frames={}
        for index in p.FRAMES:
            guard();f=m.frame_model(arrays,source,index);refs={k:archive(v) for k,v in plan['frames'][str(index)]['references'].items()}
            h32=f['h'].astype('f4').astype('f8');chi32=f['chi'].astype('f4').astype('f8')
            checks={'source':m.reference_check(f['h'],f['chi'],refs['source']),
                'represented':m.reference_check(h32,chi32,refs['represented'])}
            q64=refs['source']['q_kkt'];q32=refs['represented']['q_kkt'];lam=checks['source']['lambda_eV_per_e']
            metrics,vectors=m.observables(f['h'],f['chi'],q32,q64,lam,f['ii'],f['jj'],f['d'],f['dh'])
            result['frames'][str(index)]=dict(**f['info'],reference_checks=checks,
                represented_H32_reference_evaluated_under_source_H64=metrics)
            for key,val in vectors.items():saved[f'frame{index}_quantization_{key}']=val
            for kind,ref in refs.items():
                for key,val in ref.items():saved[f'frame{index}_{kind}_reference_{key}']=val
            f.update(refs=refs,h32=h32,chi32=chi32,lam=lam);frames[index]=f
        for case in plan['cases']:
            guard();f=frames[case['frame']];qraw=p.read_q(case)
            p.need(p.identity(qraw.view('u4').tobytes())['sha256']==case['q_bits_sha256'],'Exact frozen unaltered endpoint bits')
            q=qraw.astype('f8');q64=f['refs']['source']['q_kkt'];q32=f['refs']['represented']['q_kkt']
            represented=m.quality(f['h32'],f['chi32'],q,q32);replay_prior_quality(represented,case['prior_quality'])
            metrics,vectors=m.observables(f['h'],f['chi'],q,q64,f['lam'],f['ii'],f['jj'],f['d'],f['dh'])
            error_solver=q-q32;error_cast=q32-q64
            p.need(np.max(np.abs((error_solver+error_cast)-(q-q64)))<=4*m.EPS*max(1.,np.max(np.abs(q))),'Signed charge-error decomposition')
            prefix=case['case_id'].replace('-','_')
            for key,val in vectors.items():saved[prefix+'_'+key]=val
            saved[prefix+'_q_raw_u32']=qraw.view('u4');saved[prefix+'_q_minus_represented_reference']=error_solver
            saved[prefix+'_represented_minus_source_reference']=error_cast
            result['cases'].append(dict(case_id=case['case_id'],frame=case['frame'],kind=case['kind'],
                prior_audit=case['prior_audit'],q_bits_sha256=case['q_bits_sha256'],raw_q_changed=False,
                prior_represented_quality_replayed=True,represented_quality=represented,**metrics))
        guard();p.verify(expected)
        with(out/'vectors.npz').open('xb') as f:np.savez_compressed(f,**saved)
        result.update(status='PASS_SIX_SAVED_QEQ_OBSERVABLES_EVALUATED',evaluated_cases=6,
            outputs={'vectors.npz':p.identity((out/'vectors.npz').read_bytes())},
            scope='Posthoc fixed-charge exported-QEq objective sensitivity; no force/MD accuracy acceptance threshold asserted')
    except Exception as exc:result.update(status='FAIL_SAVED_QEQ_OBSERVABLES',error=repr(exc),traceback=traceback.format_exc())
    result['wall_seconds_operational']=time.monotonic()-start
    with(out/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result[k] for k in ('status','case_denominator','wall_seconds_operational')}))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True);args=parser.parse_args()
    raise SystemExit(0 if evaluate(args.plan_sha256)['status']=='PASS_SIX_SAVED_QEQ_OBSERVABLES_EVALUATED' else 2)
