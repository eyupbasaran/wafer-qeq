"""One fixed local gradient-fusion screen; no solver or native runtime."""
import os
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
sys.dont_write_bytecode=True
import numpy as np
HERE=Path(__file__).resolve().parent
MODEL=HERE.parent/'compensated_spmv_candidate_v1/directional_model/model.py'
MODEL_SHA='2e42b1ced630062aa4639359d530d4d4f02bc5b4625c180aaabf451925fae61a'
ARMS=('rounded_then_chi','owner_seed_chi','owner_seed_centered_chi')

def need(ok,msg):
    if not bool(ok):raise ValueError(msg)

def ident(path):
    p=Path(path);need(p.is_file() and not p.is_symlink(),'Regular file')
    raw=p.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def model():
    need(ident(MODEL)['sha256']==MODEL_SHA,'Pinned directional model')
    spec=importlib.util.spec_from_file_location('fusion_directional',MODEL)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def gradients(m,partials,chi,reverse=False):
    p=m.PRIMITIVE
    p.regular(chi);need(chi.shape==(partials.shape[0],),'Matched owner chi')
    hq=p.owner_merge(partials,'neumaier',reverse)
    result={'rounded_then_chi':p.add(hq,chi)}
    gauge=np.divide(np.sum(chi,dtype=np.float32),np.float32(len(chi)),dtype=np.float32)
    centered=p.sub(chi,gauge)
    order=range(partials.shape[1]-1,-1,-1) if reverse else range(partials.shape[1])
    for name,seed in [('owner_seed_chi',chi),('owner_seed_centered_chi',centered)]:
        sums=seed.copy();correction=np.zeros_like(sums)
        for col in order:sums,correction=p.update(sums,correction,partials[:,col],'neumaier')
        result[name]=p.finish(sums,correction,'neumaier')
    return result,gauge

def run():
    started=time.monotonic();out=HERE/'result-v1';need(not out.exists(),'No source-case retry')
    m=model();s=m.PRIMITIVE.load_screen()
    source={n:ident(HERE/n) for n in ('PROTOCOL.md','run.py','test_run.py')}
    problem=s.load_problem(check_coefficients=True)
    h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    chi=problem['chi'][problem['p']].astype(np.float32)
    out.mkdir(exist_ok=False)
    s.write_json(out/'intent.json',dict(sources=source,model_sha256=MODEL_SHA,
        source_identities=problem['source_identities'],arms=ARMS,orders=m.VARIANTS,
        checkpoints=list(s.STEPS),outer_seconds=120,cooperative_seconds=105,native_execution=False))
    arrays={};records=[];den=s.norm(s.project(problem['chi']))
    for i,step in enumerate(s.STEPS):
        exact=problem['h64']@problem['q_original'][i].astype(np.float64)+problem['chi']
        exact_projected=s.project(exact)
        endpoint,_=s.quality(problem,problem['q_original'][i])
        for own in ('north','south'):
            partials,counts,_=m.local_partials(h,problem['q'][i],own)
            need(sum(int(x.sum()) for x in counts.values())==h.nnz,'Every coefficient once')
            for owner in ('ascending','descending'):
                result,gauge=gradients(m,partials,chi,owner=='descending')
                for arm,g in result.items():
                    key=f'q{step}__{own}__{owner}__{arm}';arrays[key]=g
                    projected=s.project(g[problem['inverse']].astype(np.float64))
                    error=s.norm(projected-exact_projected)/den;eta=s.norm(projected)/den
                    records.append(dict(key=key,checkpoint_update=step,own=own,owner=owner,arm=arm,
                        normalized_projected_gradient_error=error,host_fp64_projected_residual_proxy=eta,
                        frozen_error_budget_pass=bool(error<=5e-7),proxy_online_pass=bool(eta<=5e-7),
                        input_chi_mean_fp32=float(gauge),endpoint=endpoint))
            need(time.monotonic()-started<105,'Fixed cooperative time bound')
    need(len(records)==36,'All fixed outputs retained')
    for n,pin in source.items():need(ident(HERE/n)==pin,'Unchanged local source')
    need(ident(MODEL)['sha256']==MODEL_SHA,'Unchanged model')
    s.write_archive(out/'gradients.npz',arrays)
    summary={a:dict(maximum_projected_gradient_error=max(r['normalized_projected_gradient_error'] for r in records if r['arm']==a),
        q55_proxies=[r['host_fp64_projected_residual_proxy'] for r in records if r['arm']==a and r['checkpoint_update']==55]) for a in ARMS}
    result=dict(status='COMPLETE_FIXED_HOST_GRADIENT_FUSION_SCREEN',records=records,summary=summary,
        sources=source,model_sha256=MODEL_SHA,outputs=ident(out/'gradients.npz'),native_execution=False,
        native_accuracy_predicted=False,performance_claimed=False,full_solver_qualified=False,
        changed_source_charge=False,oracle_scalar_used=False,elapsed_seconds=time.monotonic()-started)
    s.write_json(out/'result.json',result);print(json.dumps(summary,indent=2))

if __name__=='__main__':run()
