"""Reconcile fixed saved solves and charge algebra; no new iterative solves."""
import csv
import json
import math
from pathlib import Path
import numpy as np

from preflight import HERE,ROOT,load_inputs,require,sha
from screen import ORDERS,BLOCKS,TOLERANCES,RHS,case_name


def main():
    evidence=HERE/'evidence-v1'
    output=HERE/'analysis-v1';output.mkdir(exist_ok=False)
    batch=json.loads((evidence/'batch.json').read_bytes())
    require(len(batch['cases'])==36,'Fixed case inventory')
    h,old,v,previous,reference,paths=load_inputs()
    a=v['raw_atom_values'];h_inf=float(abs(h).sum(axis=1).max())
    cases={};snapshots={}
    for item in batch['cases']:
        name=item['name'];result_path=evidence/name/'result.json'
        if result_path.exists():
            require(sha(result_path)==item['result_sha256'],'Case result changed')
            record=json.loads(result_path.read_bytes());cases[name]=record
            if (evidence/name/'vectors.npz').exists():
                require(sha(evidence/name/'vectors.npz')==record['vectors_sha256'],'Raw solve changed')
                with np.load(evidence/name/'vectors.npz',allow_pickle=False) as z:snapshots[name]={k:z[k] for k in z.files}
    with np.load(HERE/'preflight-v1/permutations.npz',allow_pickle=False) as z:perms={k:z[k] for k in z.files}
    ownership={}
    for order in ORDERS:
        B=h[perms[order]][:,perms[order]].tocsr()
        for rows in (3,6):
            halos=[];local=[];nnz=[]
            for start in range(0,3000,rows):
                cols=B.indices[B.indptr[start]:B.indptr[start+rows]]
                localmask=(cols>=start)&(cols<start+rows)
                halos.append(len(np.unique(cols[~localmask])))
                local.append(int(localmask.sum()));nnz.append(len(cols))
            ownership[f'{order}_r{rows}']={'rows_per_owner':rows,'owners':3000//rows,
                'total_unique_remote_inputs':sum(halos),'max_owner_unique_remote_inputs':max(halos),
                'local_nnz_fraction':sum(local)/h.nnz,'total_nnz':sum(nnz),
                'label':'strength6_split_r3' if order=='strength6_seed' and rows==3 else order,
                'caveat':'Structural unique-input counts only, not messages, cycles, device fit or measured communication.'}
    old_independent=json.loads((ROOT/'research_question_20260909/block_pilot/independent_check_v1.json').read_bytes())
    old_strength=json.loads((ROOT/'research_question_20260909/block_pilot/strength_control_results_v1.json').read_bytes())
    old_lookup={}
    for rec in old_independent['records']:
        if rec['rtol']==1e-8:
            key=(rec['ordering'].replace('atom_coordinate_morton','atom_morton'),rec['block_size'],'s' if rec['rhs']=='b_s' else 't_raw')
            old_lookup[key]=rec['iterations']
    for rec in old_strength['records']:
        if rec['ordering']=='strength_greedy_seed_order':
            for run in rec['solves']:
                if run['tolerance']==1e-8:old_lookup[('strength6_seed',rec['block_size'],'s' if run['rhs']=='b_s' else 't_raw')]=run['iterations']
    pairs=[];pair_vectors={}
    for order in ORDERS:
        for block in BLOCKS:
            for tol in TOLERANCES:
                names=[case_name(order,block,tol,rhs) for rhs in RHS]
                record={'ordering':order,'block_size':block,'rtol':tol,'source_case_names':names,
                        'label':'strength6_split_r3' if order=='strength6_seed' and block==3 else order}
                if any(name not in snapshots or cases[name]['status']!='PASS' for name in names):
                    record['status']='MISSING_OR_FAILED_PAIR';pairs.append(record);continue
                s,t=(snapshots[name]['solution_original_order'] for name in names)
                tsum=math.fsum(t)
                require(abs(tsum)>np.finfo(float).eps*max(1,math.fsum(abs(t))),'Neutrality denominator')
                u=math.fsum(s)/tsum;q=s-u*t;lam=-u
                stationarity=h@q+a[:,0]+lam
                r_s,r_t=(snapshots[name]['true_residual_original_order'] for name in names)
                identity_error=float(np.max(np.abs(stationarity-(-r_s+u*r_t))))
                error=q-reference['q_kkt']
                qsum=abs(math.fsum(q));stat_inf=float(np.max(np.abs(stationarity)))
                scale=h_inf*float(np.max(np.abs(q)))+float(np.max(np.abs(a[:,0])))+abs(lam)
                record.update(status='PASS_PAIR_DIAGNOSTICS' if qsum<=1e-10 and identity_error<=1e-10 else 'FAIL_PAIR_ALGEBRA',
                    iterations_s_t=[cases[name]['iterations'] for name in names],
                    total_scalar_krylov_products=sum(cases[name]['krylov_operator_calls'] for name in names),
                    separate_scalar_solve_counts_only=True,
                    true_relative_residuals_s_t=[cases[name]['true_relative_residual'] for name in names],
                    charge_sum_abs=qsum,q_error_reference_max_abs=float(np.max(np.abs(error))),
                    q_error_reference_rms=float(np.sqrt(np.mean(error**2))),
                    q_error_reference_relative_l2=float(np.linalg.norm(error)/np.linalg.norm(reference['q_kkt'])),
                    stationarity_linf=stat_inf,stationarity_l2=float(np.linalg.norm(stationarity)),
                    scaled_kkt_stationarity_backward_error=stat_inf/scale,
                    stationarity_residual_identity_linf=identity_error,lambda_value=lam,
                    lambda_error_reference=abs(lam-float(reference['lambda_kkt'])),
                    audit_stationarity_operator_calls=1,
                    old_same_tolerance_iterations=[old_lookup.get((order,block,rhs)) if tol==1e-8 else None for rhs in RHS])
                name=f'{order}_b{block}_tol{tol:.0e}'.replace('-','m')
                pair_vectors[name+'_q']=q;pair_vectors[name+'_stationarity']=stationarity
                pairs.append(record)
    changed=h.data.astype(np.float32).view(np.uint32)!=old.data.astype(np.float32).view(np.uint32)
    value32_delta=h.data.astype(np.float32).astype(float)-old.data.astype(np.float32).astype(float)
    quantization={'changed_values':int(changed.sum()),
        'changed_value_absolute_magnitude_quantiles':np.quantile(np.abs(h.data[changed]),[0,.5,.9,1]).tolist(),
        'max_abs_fp32_coefficient_delta':float(np.max(np.abs(value32_delta))),
        'frobenius_fp32_delta':float(np.linalg.norm(value32_delta))}
    with (output/'pair_vectors.npz').open('xb') as handle:np.savez_compressed(handle,**pair_vectors)
    record={'schema':'exact-source-fixed-screen-analysis-v1','status':'PASS_ALL_SOLVES_AND_PAIR_DIAGNOSTICS' if batch['status']=='PASS_ALL_36' and all(r['status']=='PASS_PAIR_DIAGNOSTICS' for r in pairs) else 'PARTIAL_OR_FAILED',
        'batch_sha256':sha(evidence/'batch.json'),'preflight':json.loads((HERE/'preflight-v1/result.json').read_bytes()),
        'scalar_cases':list(cases.values()),'pairs':pairs,'ownership':ownership,
        'quantized_candidate_difference':quantization,'pair_vectors_sha256':sha(output/'pair_vectors.npz'),
        'completed_cases':len(cases),'batch_host_wall_seconds':batch['elapsed_host_seconds'],
        'old_same_tolerance_compared_cases':sum(x is not None for r in pairs for x in r.get('old_same_tolerance_iterations',[])),
        'old_same_tolerance_mismatches':[{k:r[k] for k in ('ordering','block_size','rtol','iterations_s_t','old_same_tolerance_iterations')} for r in pairs if r.get('rtol')==1e-8 and any(old is not None and old!=new for old,new in zip(r.get('old_same_tolerance_iterations',[]),r.get('iterations_s_t',[])))],
        'limits':['FP64 CPU results on one exact source initial frame, not a trajectory or physical chemistry result.',
            'Standard strength grouping is not claimed novel; no device benefit or timing conclusion.',
            'Native source stopping metric differs from these Euclidean residual gates.',
            'Old primary pilot used5e-6;1e-6 is a stricter prespecified new threshold.',
            'Old identity/Morton tighter sensitivity used direct Cholesky actions; current cached inverse action is numerically equivalent within measured error, not bit-identical.',
            'Strength6_split_r3 retains six-row group membership then splits it, not independently grown three-row groups.',
            'Positive encountered curvature and local block checks do not certify global SPD.',
            'LU/KKT references are numerical references to the same operator, not independent chemical-model validation.']}
    for path,digest in paths.items():require(sha(path)==digest,'Preserved input changed')
    with (output/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2,allow_nan=False)
    columns=['ordering','block_size','rtol','iterations_s_t','total_scalar_krylov_products','q_error_reference_max_abs','charge_sum_abs','stationarity_linf','scaled_kkt_stationarity_backward_error']
    with (output/'summary.csv').open('x',encoding='utf8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=columns);writer.writeheader()
        for r in pairs:writer.writerow({k:r.get(k) for k in columns})
    print(record['status'],'old matched mismatches',record['old_same_tolerance_mismatches'])
    for pair in pairs:print(pair['ordering'],pair['block_size'],pair['rtol'],pair.get('iterations_s_t'),pair.get('q_error_reference_max_abs'))
    print('QUANTIZED_DELTA',quantization)


if __name__=='__main__':main()
