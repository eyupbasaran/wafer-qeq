"""Fixed host mixed-stage screen; prior controls are authenticated and reused."""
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
PARENT=HERE.parent/'parallel_checkpoint_screen_v1/compensation_local_v1'
MODEL_SHA='a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'
RESULT_SHA='5881350ec32459e03ebe2ac6a3ce12f79b26a2c8a4b94e23c0f730545764d919'
ARCHIVE_SHA='e7d3b1674e85a413f9f57e3e9dce2d6c1dc90d56755bf6f813be0f338629bbbe'
ARMS={'local_kahan_owner_neumaier':('kahan','neumaier'),
      'local_neumaier_owner_kahan':('neumaier','kahan')}
CONTROLS={'both_kahan':'kahan','both_neumaier':'neumaier'}
ORDERS=(('forward','ascending'),('forward','descending'),('reverse','ascending'),('reverse','descending'))

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def digest(raw):return hashlib.sha256(raw).hexdigest()

def model():
    path=PARENT/'model.py';raw=path.read_bytes()
    need(digest(raw)==MODEL_SHA,'Exact unmodified arithmetic model')
    spec=importlib.util.spec_from_file_location('mixed_stage_parent',path)
    module=importlib.util.module_from_spec(spec);exec(compile(raw,str(path),'exec'),module.__dict__)
    return module

def compose(m,h,q,arm,local_reverse=False,owner_reverse=False,width=40,band=75):
    need(arm in ARMS,'Fixed mixed arm')
    local,owner=ARMS[arm]
    partials,counts=m.local_partials(h,q,local,local_reverse,width,band)
    return m.owner_merge(partials,owner,owner_reverse),counts

def prior_controls(s,problem):
    raw=s.read(PARENT/'result-v1/result.json');archive=s.read(PARENT/'result-v1/modeled-products.npz')
    need(digest(raw)==RESULT_SHA and digest(archive)==ARCHIVE_SHA,'Frozen control evidence')
    result=json.loads(raw)
    need(result['status']=='COMPLETE_FIXED_HOST_COMPENSATION_FEASIBILITY_MODEL'
         and result['source_hashes']['model.py']['sha256']==MODEL_SHA
         and result['numerical_auditor_sha256']==model().SCREEN_SHA
         and result['input_identities']==problem['source_identities']
         and result['thresholds']==s.thresholds(),'Controls use same model, inputs and gates')
    need(result['products_archive']==s.ident(archive),'Recorded control archive identity')
    arrays=s.archive(archive)
    need(set(arrays)==set(result['output_arrays']),'Closed control archive')
    for name,array in arrays.items():
        meta=result['output_arrays'][name]
        need(list(array.shape)==meta['shape'] and array.dtype.str==meta['dtype']
             and digest(array.tobytes())==meta['raw_sha256'],'Exact saved control array: '+name)
    need(np.array_equal(arrays['checkpoint_updates'],np.asarray(s.STEPS,dtype='<i4')),'Fixed control checkpoints')
    products={};audits={}
    for name,parent in CONTROLS.items():
        for local,owner in ORDERS:
            suffix='__'+local+'__'+owner
            products[name+suffix]=arrays[parent+suffix].copy()
            audits[name+suffix]=result['audits'][parent+suffix]
    return products,audits,result['term_accounting']['sha256']

def run(output):
    start=time.monotonic();m=model();s=m.load_screen()
    output=Path(output).resolve()
    need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned exclusive result')
    dependencies={name:s.ident(s.read(HERE/name)) for name in ('PROTOCOL.md','run.py','test_run.py')}
    problem=s.load_problem(check_coefficients=True)
    products,audits,count_sha=prior_controls(s,problem)
    h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    need(h.shape==(3000,3000),'Fixed full problem')
    output.mkdir(exist_ok=False)
    s.write_json(output/'intent.json',dict(source_hashes=dependencies,parent_model_sha256=MODEL_SHA,
        control_result_sha256=RESULT_SHA,control_archive_sha256=ARCHIVE_SHA,
        numerical_auditor_sha256=m.SCREEN_SHA,input_identities=problem['source_identities'],
        computed_arms=ARMS,reused_controls=CONTROLS,orders=ORDERS,checkpoint_updates=list(s.STEPS),native_execution=False))
    for arm in ARMS:
        for local,owner in ORDERS:products[arm+'__'+local+'__'+owner]=np.zeros((3,3000),dtype='<f4')
    for i,step in enumerate(s.STEPS):
        for arm,(local_arm,owner_arm) in ARMS.items():
            for local in ('forward','reverse'):
                partials,counts=m.local_partials(h,problem['q'][i],local_arm,local=='reverse')
                need(digest(counts.tobytes())==count_sha and int(counts.sum())==h.nnz,'Unchanged complete term accounting')
                for owner in ('ascending','descending'):
                    products[arm+'__'+local+'__'+owner][i]=m.owner_merge(partials,owner_arm,owner=='descending')
                need(time.monotonic()-start<105,'Cooperative local time cap')
    for arm in ARMS:
        for local,owner in ORDERS:
            key=arm+'__'+local+'__'+owner
            audits[key]=s.audit_arrays(problem,np.asarray(s.STEPS,dtype='<i4'),products[key])
    summaries={}
    for arm in (*ARMS,*CONTROLS):
        cases=[c for l,o in ORDERS for c in audits[arm+'__'+l+'__'+o]['cases']]
        summaries[arm]=dict(all_12_product_screens_pass=all(audits[arm+'__'+l+'__'+o]['all_cases_pass_screen'] for l,o in ORDERS),
            maximum_projected_product_error=max(c['projected_product_error_relative'] for c in cases),
            maximum_unprojected_error_norm=max(c['product_error_norm'] for c in cases),
            maximum_unprojected_absolute_error=max(c['product_max_abs_error'] for c in cases),
            q55_host_residual_proxy_by_order={l+'__'+o:audits[arm+'__'+l+'__'+o]['cases'][2]['host_fp64_proxy_residual'] for l,o in ORDERS})
    for name,pin in dependencies.items():need(s.ident(s.read(HERE/name))==pin,'Unchanged local source '+name)
    need(digest(s.read(PARENT/'model.py'))==MODEL_SHA and digest(s.read(m.SCREEN))==m.SCREEN_SHA,'Unchanged parent sources')
    need(digest(s.read(PARENT/'result-v1/result.json'))==RESULT_SHA and digest(s.read(PARENT/'result-v1/modeled-products.npz'))==ARCHIVE_SHA,'Preserved controls')
    arrays={**products,'checkpoint_updates':np.asarray(s.STEPS,dtype='<i4')}
    s.write_archive(output/'modeled-products.npz',arrays)
    result=dict(status='COMPLETE_FIXED_MIXED_STAGE_HOST_SCREEN',source_hashes=dependencies,
        parent_model_sha256=MODEL_SHA,numerical_auditor_sha256=m.SCREEN_SHA,
        control_result_sha256=RESULT_SHA,control_archive_sha256=ARCHIVE_SHA,
        computed_products=24,reused_control_products=24,computed_arms=ARMS,reused_controls=CONTROLS,
        input_identities=problem['source_identities'],coefficient_check=problem['coefficient_check'],
        term_counts_sha256=count_sha,orders=ORDERS,thresholds=s.thresholds(),summaries=summaries,audits=audits,
        products_archive=s.ident(s.read(output/'modeled-products.npz')),
        output_arrays={name:dict(shape=list(a.shape),dtype=a.dtype.str,raw_sha256=digest(a.tobytes())) for name,a in arrays.items()},
        native_execution=False,native_accuracy_predicted=False,full_solver_qualified=False,performance_claimed=False,
        scope='Fixed host groupings only; no north/south split, message arrival or compiler emulation.',
        elapsed_seconds_operational=time.monotonic()-start)
    s.write_json(output/'result.json',result)
    print(json.dumps({key:result[key] for key in ('status','summaries','elapsed_seconds_operational')},indent=2,allow_nan=False))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
