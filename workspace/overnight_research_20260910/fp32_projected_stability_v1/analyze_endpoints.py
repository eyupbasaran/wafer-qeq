"""Saved-case endpoint/accounting recheck; no new iterative solves."""
import csv
import json
import math
from pathlib import Path
import numpy as np
from scipy import sparse
from fp32_screen import HERE,PRECONDS,ARMS,TOLS,name,sha,require,endpoint,write_json


def main():
    out=HERE/'analysis-v1';out.mkdir(exist_ok=False)
    prep=HERE/'preparation-v1';ep=HERE/'evidence-v1'
    pm=json.loads((prep/'result.json').read_bytes());batch=json.loads((ep/'batch.json').read_bytes())
    require(sha(prep/'result.json')==batch['preparation_sha256'],'Preparation identity')
    require(sha(prep/'h32_csr.npz')==pm['h32_sha256'] and sha(prep/'arrays.npz')==pm['arrays_sha256'],'Prepared arrays identity')
    H=sparse.load_npz(prep/'h32_csr.npz')
    with np.load(prep/'arrays.npz',allow_pickle=False) as z:chi=z['chi32'];ref=z['q_reference_h32']
    planned=[name(p,a,t) for p in PRECONDS for a in ARMS for t in TOLS]
    require(batch['case_sequence']==planned and [r['name'] for r in batch['cases']]==planned,'Exactly12fixedcases')
    preserved={prep/'result.json':sha(prep/'result.json'),prep/'h32_csr.npz':pm['h32_sha256'],prep/'arrays.npz':pm['arrays_sha256'],
               ep/'batch.json':sha(ep/'batch.json'),HERE/'fp32_screen.py':batch['script_sha256'],HERE/'PLAN.md':batch['plan_sha256']}
    rows=[];audit_H=0
    for item in batch['cases']:
        rp=ep/item['name']/'result.json';require(sha(rp)==item['result_sha256'],'Case result identity')
        r=json.loads(rp.read_bytes());vp=rp.parent/'vectors.npz';require(sha(vp)==r['vectors_sha256'],'Case vectors identity')
        preserved[rp]=sha(rp);preserved[vp]=sha(vp)
        with np.load(vp,allow_pickle=False) as z:
            require(all(z[k].dtype==np.float32 for k in ('q','r','p','Hp','PHp','z')),'Vector dtype')
            scalar_dtype=np.float32 if r['scalar_arm']=='fp32' else np.float64
            require(all(z[k].dtype==scalar_dtype for k in ('rho','alpha','beta','pHp','pPHp','recursive_eta')),'Scalar arm dtype')
            require(np.array_equal(z['solution'],z['q'][-1]),'Trace endpoint agreement')
            met,g,_=endpoint(H,chi,z['solution'],ref);audit_H+=1
            for k,v in met.items():require(v==r[k],'Canonical metric differs:'+k)
            require(np.array_equal(g,z['canonical_true_stationarity']),'True vector differs')
            c=r['counts'];k=c['completed_updates']
            require(k==len(z['q'])-1==len(z['r'])-1==len(z['alpha']),'Completed update counts')
            require(c['krylov_H_applications']==len(z['Hp'])==len(z['pHp'])==len(z['p']),'H-call counts')
            require(c['operator_output_projections']==len(z['PHp'])==len(z['pPHp']),'Projection counts')
            require(c['constrained_preconditioner_actions']==len(z['rho'])==len(z['z']),'C-action counts')
            require(c['true_check_H_applications']==1,'One canonical case H check')
            require(all(c[key]==0 for key in ('q_reprojections','r_reprojections','p_reprojections','residual_replacements')),'No hidden repair')
            neutral=[abs(math.fsum(x.astype(float))) for x in z['q']]
            rows.append(dict(name=item['name'],preconditioner=r['preconditioner'],scalar_arm=r['scalar_arm'],target=r['eta_target'],
                             status=r['status'],updates=k,recursive_eta_last=float(z['recursive_eta'][-1]),**met,
                             maximum_recorded_charge_sum_abs=max(neutral),
                             minimum_recorded_pHp=float(np.min(z['pHp'])),minimum_recorded_pPHp=float(np.min(z['pPHp'])),
                             minimum_recorded_rCr=float(np.min(z['rho'])),
                             krylov_H_applications=c['krylov_H_applications'],case_true_check_H_applications=1,
                             constrained_preconditioner_actions=c['constrained_preconditioner_actions'],
                             operator_output_projections=c['operator_output_projections'],
                             initial_projection=1,canonical_final_FP64_projection_calls=3,
                             final_projection_accounting='One centered true gradient, one true denominator and one separately reevaluated residual-gap denominator; source case counters recorded H but omitted these three p64 helper calls.',
                             exception=r.get('exception'),recursive_true_residual_gap_relative=r['recursive_true_residual_gap_relative']))
    for p,d in preserved.items():require(sha(p)==d,'Preserved artifact changed')
    counts={status:sum(r['status']==status for r in rows) for status in sorted(set(r['status'] for r in rows))}
    result={'status':'PASS_SAVED_ENDPOINT_AND_DTYPE_RECHECKS','cases':rows,'status_counts':counts,
            'preparation_sha256':sha(prep/'result.json'),'batch_sha256':sha(ep/'batch.json'),'quantization':pm['quantization'],
            'independent_reference_gates':pm['reference'],'analysis_H_applications':audit_H,'iterative_solver_runs':0,
            'canonical_projection_ledger_addendum':{'per_case':3,'total':36,'reprojections_or_repairs':0},
            'script_sha256':sha(Path(__file__)),
            'scope':'One host FP32 CSR implementation with fixed explicit vector/scalar arithmetic; no physical QEq acceptance, device stability or timing claim.',
            'independent_raw_trace_review':'pending separate reviewer'}
    write_json(out/'result.json',result)
    columns=['preconditioner','scalar_arm','target','status','updates','krylov_H_applications','true_eta','charge_sum_abs','charge_sum_scaled_l1','charge_error_max_abs']
    with (out/'summary.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns);w.writeheader()
        for r in rows:w.writerow({k:r[k] for k in columns})
    print(json.dumps({'status_counts':counts,'quantization':pm['quantization'],'cases':rows},indent=2))


if __name__=='__main__':main()
