"""Fixed local-only selective compensation ablation; no native execution."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
sys.dont_write_bytecode=True
import numpy as np

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'parallel_checkpoint_screen_v1/compensation_local_v1/model.py'
PARENT_SHA='a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'
ARMS={'naive':('naive','naive'),'owner_only':('naive','neumaier'),
      'local_only':('neumaier','naive'),'both':('neumaier','neumaier')}
ORDERS=(('forward','ascending'),('forward','descending'),('reverse','ascending'),('reverse','descending'))

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def digest(raw):return hashlib.sha256(raw).hexdigest()

def model():
    raw=PARENT.read_bytes();need(digest(raw)==PARENT_SHA,'Pinned unmodified parent model')
    spec=importlib.util.spec_from_file_location('selective_parent_model',PARENT)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def compose(m,h,q,arm,local_reverse=False,merge_reverse=False,width=40,band=75):
    need(arm in ARMS,'Fixed selective arm')
    local,owner=ARMS[arm]
    partials,counts=m.local_partials(h,q,local,local_reverse,width,band)
    return m.owner_merge(partials,owner,merge_reverse),counts

def run(output):
    start=time.monotonic();m=model();s=m.load_screen()
    output=Path(output).resolve()
    need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned output')
    dependencies={name:s.ident(s.read(HERE/name)) for name in ('PROTOCOL.md','run.py','test_run.py')}
    problem=s.load_problem(check_coefficients=True)
    h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    need(h.shape==(3000,3000),'Fixed full problem')
    output.mkdir(exist_ok=False)
    s.write_json(output/'intent.json',dict(source_hashes=dependencies,parent_model_sha256=PARENT_SHA,
        numerical_auditor_sha256=m.SCREEN_SHA,input_identities=problem['source_identities'],
        arms=ARMS,orders=ORDERS,checkpoint_updates=list(s.STEPS),native_execution=False))
    products={arm+'__'+local+'__'+owner:np.zeros((3,3000),dtype='<f4')
              for arm in ARMS for local,owner in ORDERS}
    count_sha=None
    for i,step in enumerate(s.STEPS):
        for local_order in ('forward','reverse'):
            cached={}
            for local_arm in ('naive','neumaier'):
                partials,counts=m.local_partials(h,problem['q'][i],local_arm,local_order=='reverse')
                current=digest(counts.tobytes())
                if count_sha is None:count_sha=current
                need(current==count_sha and int(counts.sum())==h.nnz,'Identical complete term accounting')
                cached[local_arm]=partials
            for arm,(local_arm,owner_arm) in ARMS.items():
                for owner_order in ('ascending','descending'):
                    products[arm+'__'+local_order+'__'+owner_order][i]=m.owner_merge(cached[local_arm],owner_arm,owner_order=='descending')
            need(time.monotonic()-start<105,'Cooperative local time cap')
    audits={key:s.audit_arrays(problem,np.asarray(s.STEPS,dtype='<i4'),value) for key,value in products.items()}
    summaries={}
    for arm in ARMS:
        cases=[case for local,owner in ORDERS for case in audits[arm+'__'+local+'__'+owner]['cases']]
        summaries[arm]=dict(all_12_product_screens_pass=all(audits[arm+'__'+l+'__'+o]['all_cases_pass_screen'] for l,o in ORDERS),
            maximum_projected_product_error=max(c['projected_product_error_relative'] for c in cases),
            maximum_unprojected_error_norm=max(c['product_error_norm'] for c in cases),
            maximum_unprojected_absolute_error=max(c['product_max_abs_error'] for c in cases),
            q55_host_residual_proxy_by_order={l+'__'+o:audits[arm+'__'+l+'__'+o]['cases'][2]['host_fp64_proxy_residual'] for l,o in ORDERS})
    for name,pin in dependencies.items():need(s.ident(s.read(HERE/name))==pin,'Unchanged local source '+name)
    need(digest(PARENT.read_bytes())==PARENT_SHA,'Parent unchanged')
    need(digest(s.read(m.SCREEN))==m.SCREEN_SHA,'Unchanged numerical auditor')
    arrays={**products,'checkpoint_updates':np.asarray(s.STEPS,dtype='<i4')}
    s.write_archive(output/'modeled-products.npz',arrays)
    result=dict(status='COMPLETE_FIXED_SELECTIVE_HOST_ABLATION',source_hashes=dependencies,
        parent_model_sha256=PARENT_SHA,numerical_auditor_sha256=m.SCREEN_SHA,
        input_identities=problem['source_identities'],coefficient_check=problem['coefficient_check'],
        term_counts_sha256=count_sha,modeled_products=48,arms=ARMS,orders=ORDERS,thresholds=s.thresholds(),
        summaries=summaries,audits=audits,products_archive=s.ident(s.read(output/'modeled-products.npz')),
        output_arrays={name:dict(shape=list(a.shape),dtype=a.dtype.str,raw_sha256=digest(a.tobytes())) for name,a in arrays.items()},
        native_execution=False,native_accuracy_predicted=False,full_solver_qualified=False,performance_claimed=False,
        scope='Fixed host groupings only; native train splitting, arrival order and compiler lowering are not emulated.',
        elapsed_seconds_operational=time.monotonic()-start)
    s.write_json(output/'result.json',result)
    print(json.dumps({key:result[key] for key in ('status','summaries','elapsed_seconds_operational')},indent=2,allow_nan=False))
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.output)
