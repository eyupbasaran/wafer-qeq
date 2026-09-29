"""Frozen, local-only FP32 compensation feasibility model; no native emulator."""
import os
for _key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[_key]='1'
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
sys.dont_write_bytecode=True
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
SCREEN=HERE.parent/'numerics/screen_numerics.py'
SCREEN_SHA='6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6'
PROTOCOL_SHA='80cdeca2732a6fbfc466f995696f2c8c50ea7f71ae946ca2bbcc08d831d2326e'
ARMS=('naive','kahan','neumaier')
ORDERS=(('forward','ascending'),('forward','descending'),('reverse','ascending'),('reverse','descending'))


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def load_screen():
    raw=SCREEN.read_bytes()
    need(hashlib.sha256(raw).hexdigest()==SCREEN_SHA,'Unchanged pinned numerical auditor')
    spec=importlib.util.spec_from_file_location('fixed_compensation_screen',SCREEN)
    module=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(SCREEN),'exec'),module.__dict__)
    return module


def regular(value,label='FP32 arithmetic'):
    value=np.asarray(value)
    need(value.dtype==np.dtype('f4'),label+': explicit FP32')
    bits=value.view('u4');magnitude=bits&np.uint32(0x7fffffff)
    need(np.all((magnitude==0)|((magnitude>=np.uint32(0x00800000))&(magnitude<np.uint32(0x7f800000)))),
         label+': finite normal or zero')
    return value


def add(a,b):return regular(np.add(a,b,dtype=np.float32))
def sub(a,b):return regular(np.subtract(a,b,dtype=np.float32))
def mul(a,b):return regular(np.multiply(a,b,dtype=np.float32))


def update(s,c,x,arm):
    need(arm in ARMS,'Frozen accumulation arm')
    regular(s);regular(c);regular(x)
    if arm=='naive':return add(s,x),c
    if arm=='kahan':
        adjusted=sub(x,c);t=add(s,adjusted)
        return t,sub(sub(t,s),adjusted)
    t=add(s,x)
    correction=np.where(np.abs(s)>=np.abs(x),add(sub(s,t),x),add(sub(x,t),s))
    return t,add(c,correction)


def finish(s,c,arm):
    need(arm in ARMS,'Frozen accumulation arm')
    return add(s,c) if arm=='neumaier' else regular(s.copy())


def accumulate(values,arm):
    """Small scalar-sequence helper for unit tests, with identical updates."""
    values=regular(np.asarray(values))
    need(values.ndim==1,'One-dimensional FP32 sequence')
    s=np.zeros((),dtype='f4');c=np.zeros((),dtype='f4')
    for x in values:s,c=update(s,c,np.asarray(x),arm)
    return finish(s,c,arm)


def validate_matrix(h,q,width,band):
    need(sparse.isspmatrix_csr(h) and h.dtype==np.dtype('f4') and h.has_canonical_format
         and h.has_sorted_indices and h.shape[0]==h.shape[1],'Canonical square FP32 CSR')
    need(type(width) is int and type(band) is int and width>0 and band>0 and width*band==h.shape[1],
         'Complete fixed column partition')
    regular(h.data,'Matrix coefficients');regular(q,'Charge input')
    need(q.shape==(h.shape[1],),'Complete charge vector')


def local_partials(h,q,arm,reverse=False,width=40,band=75):
    validate_matrix(h,q,width,band)
    need(type(reverse) is bool,'Explicit local order')
    n=h.shape[0];lengths=np.diff(h.indptr)
    sums=np.zeros((n,width),dtype='f4');correction=np.zeros_like(sums)
    counts=np.zeros((n,width),dtype='i4')
    products=mul(h.data,q[h.indices])
    for k in range(int(lengths.max(initial=0))):
        rows=np.flatnonzero(lengths>k)
        at=h.indptr[rows+1]-1-k if reverse else h.indptr[rows]+k
        blocks=h.indices[at]//band;index=(rows,blocks)
        sums[index],correction[index]=update(sums[index],correction[index],products[at],arm)
        counts[index]+=1
    expected=np.zeros((n,width),dtype='i4')
    row_index=np.repeat(np.arange(n),lengths)
    np.add.at(expected,(row_index,h.indices//band),1)
    need(np.array_equal(counts,expected) and int(counts.sum())==h.nnz,'Every term visited once in its row/block')
    partials=finish(sums,correction,arm)
    need(np.all(partials[counts==0]==np.float32(0)),'Zero blocks produce zero partials')
    return partials,counts


def owner_merge(partials,arm,reverse=False):
    regular(partials,'Local partials')
    need(partials.ndim==2 and partials.shape[1]>0 and type(reverse) is bool,'Complete owner partial matrix')
    sums=np.zeros(partials.shape[0],dtype='f4');correction=np.zeros_like(sums)
    columns=range(partials.shape[1]-1,-1,-1) if reverse else range(partials.shape[1])
    for col in columns:sums,correction=update(sums,correction,partials[:,col],arm)
    return finish(sums,correction,arm)


def modeled_spmv(h,q,arm,local_reverse=False,merge_reverse=False,width=40,band=75):
    partials,counts=local_partials(h,q,arm,local_reverse,width,band)
    return owner_merge(partials,arm,merge_reverse),counts


def run(output):
    started=time.monotonic();screen=load_screen()
    output=Path(output).resolve()
    need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned exclusive result path')
    protocol=screen.read(HERE/'PROTOCOL.md')
    need(screen.digest(protocol)==PROTOCOL_SHA,'Protocol frozen before experiment')
    dependencies={name:screen.ident(screen.read(HERE/name)) for name in ('PROTOCOL.md','model.py','test_model.py')}
    problem=screen.load_problem(check_coefficients=True)
    h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    need(h.shape==(3000,3000),'Frozen geometry size')
    output.mkdir(exist_ok=False)
    screen.write_json(output/'intent.json',dict(protocol_sha256=PROTOCOL_SHA,source_hashes=dependencies,
        numerical_auditor_sha256=SCREEN_SHA,input_identities=problem['source_identities'],arms=list(ARMS),
        associations=[list(x) for x in ORDERS],checkpoint_updates=list(screen.STEPS),native_execution=False))
    products={arm+'__'+local+'__'+merge:np.zeros((3,3000),dtype='f4')
              for arm in ARMS for local,merge in ORDERS}
    count_hash=None;count_summary=None
    for i,step in enumerate(screen.STEPS):
        for arm in ARMS:
            for local in ('forward','reverse'):
                partials,counts=local_partials(h,problem['q'][i],arm,local=='reverse')
                current_hash=screen.digest(counts.tobytes())
                if count_hash is None:
                    count_hash=current_hash
                    count_summary=dict(total=int(counts.sum()),minimum=int(counts.min()),maximum=int(counts.max()),
                        zero_row_blocks=int(np.count_nonzero(counts==0)),shape=list(counts.shape),sha256=count_hash)
                need(current_hash==count_hash,'Identical term/partition accounting across all arms and orders')
                for merge in ('ascending','descending'):
                    products[arm+'__'+local+'__'+merge][i]=owner_merge(partials,arm,merge=='descending')
                need(time.monotonic()-started<105,'Cooperative local time bound')
    audits={key:screen.audit_arrays(problem,np.asarray(screen.STEPS,dtype='<i4'),values)
            for key,values in products.items()}
    all_pass={arm:all(audits[arm+'__'+local+'__'+merge]['all_cases_pass_screen'] for local,merge in ORDERS)
              for arm in ARMS}
    summary={}
    for arm in ARMS:
        cases=[c for local,merge in ORDERS for c in audits[arm+'__'+local+'__'+merge]['cases']]
        summary[arm]=dict(all_12_fixed_cases_pass_screen=all_pass[arm],
            maximum_projected_product_error=max(c['projected_product_error_relative'] for c in cases),
            maximum_unprojected_error_norm=max(c['product_error_norm'] for c in cases),
            maximum_unprojected_absolute_error=max(c['product_max_abs_error'] for c in cases),
            q55_proxy_eta_by_order={local+'__'+merge:audits[arm+'__'+local+'__'+merge]['cases'][2]['host_fp64_proxy_residual']
                                   for local,merge in ORDERS})
    for name,identity in dependencies.items():need(screen.ident(screen.read(HERE/name))==identity,'Unchanged experiment dependency '+name)
    need(screen.digest(screen.read(SCREEN))==SCREEN_SHA,'Unchanged numerical auditor after experiment')
    archive_values=dict(products,checkpoint_updates=np.asarray(screen.STEPS,dtype='<i4'))
    screen.write_archive(output/'modeled-products.npz',archive_values)
    result=dict(status='COMPLETE_FIXED_HOST_COMPENSATION_FEASIBILITY_MODEL',protocol_sha256=PROTOCOL_SHA,
        source_hashes=dependencies,numerical_auditor_sha256=SCREEN_SHA,input_identities=problem['source_identities'],
        coefficient_coordinate_check=problem['coefficient_check'],term_accounting=count_summary,
        geometry=dict(width=40,height=25,n=3000,column_band=75,row_band=120),
        candidate='neumaier__local_and_owner_merge',candidate_passes_all_frozen_inputs_and_orders=all_pass['neumaier'],
        arm_summaries=summary,audits=audits,thresholds=screen.thresholds(),
        products_archive=screen.ident(screen.read(output/'modeled-products.npz')),
        output_arrays={key:dict(shape=list(value.shape),dtype=value.dtype.str,raw_sha256=screen.digest(value.tobytes()))
                       for key,value in archive_values.items()},modeled_products=36,
        candidate_arithmetic='FP32 only, separate rounded products; final local and owner Neumaier sum+correction rounded to FP32',
        scope='Chosen host associations; native north/south splitting, task order, fusion and train reduction are not emulated.',
        native_execution=False,native_accuracy_predicted=False,actual_device_online_acceptance_proven=False,
        current_50x30_qualified=False,full_solver_qualified=False,performance_claimed=False,
        elapsed_seconds_operational=time.monotonic()-started)
    screen.write_json(output/'result.json',result)
    print(json.dumps({key:result[key] for key in ('status','candidate_passes_all_frozen_inputs_and_orders','arm_summaries','elapsed_seconds_operational')},indent=2,allow_nan=False))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    run(parser.parse_args().output)
