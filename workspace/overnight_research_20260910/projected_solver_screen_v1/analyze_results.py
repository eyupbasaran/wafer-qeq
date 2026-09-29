"""Canonical endpoint comparison only; no new iterative solves."""
from pathlib import Path
import csv
import json
import math
import numpy as np
from projected_screen import HERE,OLD,CASES,TOLS,helpers,project,require,sha,write_json,case_name


def main():
    out=HERE/'analysis-v1';out.mkdir(exist_ok=False)
    old=helpers();h,_,v,_,ref,inputs=old.load_inputs()
    chi=v['raw_atom_values'][:,0];denom=float(np.linalg.norm(project(chi)))
    evidence=HERE/'evidence-v1';batch=json.loads((evidence/'batch.json').read_bytes())
    require(batch['status']=='PASS_ALL_8' and len(batch['cases'])==8,'Expected fixed completed inventory')
    old_analysis=OLD/'analysis-v1/result.json'
    require(sha(old_analysis)=='68066e2994f3fb5cd9909861092571e516e8a7f511f227fa16da46f15802c385','Old fixed analysis identity')
    prior=json.loads(old_analysis.read_bytes())
    prior_vec=OLD/'analysis-v1/pair_vectors.npz'
    require(sha(prior_vec)==prior['pair_vectors_sha256'],'Old pair vectors identity')
    preserved={evidence/'batch.json':sha(evidence/'batch.json'),old_analysis:sha(old_analysis),prior_vec:sha(prior_vec)}
    rows=[];checks=[];numeric={};audit_calls=0
    with np.load(prior_vec,allow_pickle=False) as old_vectors:
        for order,block in CASES:
            for tol in TOLS:
                name=case_name(order,block,tol)
                entry=next(x for x in batch['cases'] if x['name']==name)
                rp=evidence/name/'result.json';require(sha(rp)==entry['result_sha256'],'Current result identity')
                result=json.loads(rp.read_bytes());vp=evidence/name/'vectors.npz'
                require(sha(vp)==result['vectors_sha256'],'Current vectors identity')
                preserved[rp]=sha(rp);preserved[vp]=sha(vp)
                with np.load(vp,allow_pickle=False) as z:
                    q=z['solution_original_order'];trace_q=z['q'];trace_r=z['r'];perm=z['permutation']
                    require(np.array_equal(q[perm],trace_q[-1]),'Canonical/trace endpoint agreement')
                    g=project(h@q+chi);audit_calls+=1
                    eta=float(np.linalg.norm(g)/denom);qerr=float(np.max(np.abs(q-ref['q_kkt'])))
                    require(abs(eta-result['true_eta'])<=2e-13*max(1e-15,eta),'Canonical direct eta recheck')
                    require(qerr==result['q_error_reference_max_abs'],'Canonical direct charge error recheck')
                    require(result['iterations']==len(trace_q)-1==len(z['p'])==len(z['alpha'])==len(z['Hp'])==len(z['PHp']),'Trace count identity')
                    require(len(z['z'])==len(z['rho'])==result['iterations'] and len(z['beta'])==result['iterations']-1,'Preconditioner recurrence count identity')
                    require(np.all(z['pHp']>0) and np.all(z['pPHp']>0) and np.all(z['rho']>0),'Recorded positivity')
                    recursive_gap=float(np.linalg.norm(trace_r[-1]+g[perm])/denom)
                old_name=f'{order}_b{block}_tol{tol:.0e}'.replace('-','m')
                qd=old_vectors[old_name+'_q']
                gd=project(h@qd+chi);audit_calls+=1
                dual=next(x for x in prior['pairs'] if x['ordering']==order and x['block_size']==block and x['rtol']==tol)
                dual_eta=float(np.linalg.norm(gd)/denom);dual_qerr=float(np.max(np.abs(qd-ref['q_kkt'])))
                require(dual_qerr==dual['q_error_reference_max_abs'],'Old pair charge error recheck')
                ks,kt=dual['iterations_s_t'];k=result['iterations']
                rows.append({'ordering':order,'block_size':block,'numeric_tolerance_label':tol,
                    'projected_eta_target':tol,'dual_auxiliary_relative_targets':[tol,tol],
                    'projected_iterations':k,'dual_iterations_s_t':[ks,kt],
                    'projected_scalar_krylov_H_products':k,'dual_scalar_krylov_H_products':ks+kt,
                    'projected_true_eta':eta,'dual_true_eta':dual_eta,
                    'projected_q_error_max_abs':qerr,'dual_q_error_max_abs':dual_qerr,
                    'projected_charge_sum_abs':abs(math.fsum(q)),'dual_charge_sum_abs':abs(math.fsum(qd)),
                    'projected_error_no_larger_on_both_endpoint_metrics':eta<=dual_eta and qerr<=dual_qerr,
                    'recursive_true_residual_gap_relative_to_Pchi':recursive_gap,
                    'scalar_work_fraction_saved_at_these_endpoints':1-k/(ks+kt),
                    'projected_to_dual_ideal_paired_halo_round_count_ratio':k/max(ks,kt),
                    'accuracy_matching_caveat':'Targets use different definitions. These are fixed endpoint comparisons, not equal-accuracy stopping policies or measured times.',
                    'counts':result['counts']})
                numeric[name+'_projected_q']=q;numeric[name+'_projected_stationarity']=g
                numeric[name+'_dual_q']=qd;numeric[name+'_dual_stationarity']=gd
                checks.append({'case':name,'endpoint_and_count_recheck':'PASS'})
    with (out/'endpoint_vectors.npz').open('xb') as f:np.savez_compressed(f,**numeric)
    result={'schema':'projected-vs-dual-canonical-endpoints-v1','status':'PASS_ENDPOINT_RECHECKS',
            'projected_Pchi_norm':denom,'rows':rows,'checks':checks,
            'analysis_audit_H_applications':audit_calls,'iterative_solves_executed':0,
            'batch_sha256':sha(evidence/'batch.json'),'prior_analysis_sha256':sha(old_analysis),
            'prior_pair_vectors_sha256':sha(prior_vec),'script_sha256':sha(Path(__file__)),
            'endpoint_vectors_sha256':sha(out/'endpoint_vectors.npz'),'performance_result':None,
            'limits':['One exact source initial frame and FP64 only; no MD trajectory, force accuracy or device performance.',
                      'Standard projected CG and fixed conventional preconditioners; no novelty claim.',
                      'Same numeric tolerance label is not matched projected/auxiliary residual accuracy.',
                      'Ideal paired halo ratio excludes projection reductions, setup, payload, route and memory costs.']}
    for p,d in {**inputs,**preserved}.items():require(sha(p)==d,'Preserved artifact changed')
    write_json(out/'result.json',result)
    cols=['ordering','block_size','numeric_tolerance_label','projected_iterations','dual_iterations_s_t',
          'projected_true_eta','dual_true_eta','projected_q_error_max_abs','dual_q_error_max_abs',
          'projected_charge_sum_abs','scalar_work_fraction_saved_at_these_endpoints']
    with (out/'summary.csv').open('x',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=cols);writer.writeheader()
        for row in rows:writer.writerow({k:row[k] for k in cols})
    print(json.dumps(rows,indent=2))


if __name__=='__main__':main()
