"""Fixed source-informed directional Neumaier host feasibility model only."""
import os
for _key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[_key]='1'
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
WORKSPACE=HERE.parents[2]
PARENT=WORKSPACE/'continuation_research_20260923/parallel_checkpoint_screen_v1/compensation_local_v1/model.py'
PARENT_SHA='a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'
SOURCE=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/source/hypersparse_spmv/pe.csl'
SOURCE_SHA='cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b'
VARIANTS=(('north','ascending'),('north','descending'),('south','ascending'),('south','descending'))


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def digest(raw):return hashlib.sha256(raw).hexdigest()


def load_parent():
    raw=PARENT.read_bytes();need(digest(raw)==PARENT_SHA,'Pinned previously tested FP32 primitives')
    spec=importlib.util.spec_from_file_location('directional_fixed_fp32',PARENT)
    module=importlib.util.module_from_spec(spec);exec(compile(raw,str(PARENT),'exec'),module.__dict__)
    return module


PRIMITIVE=load_parent()


def local_partials(h,q,own,width=40,band=75,row_band=120,chunk=3):
    PRIMITIVE.validate_matrix(h,q,width,band)
    need(own in ('north','south'),'Exactly two frozen own-chunk assignments')
    need(type(row_band) is int and type(chunk) is int and row_band>0 and chunk>0
         and h.shape[0]%row_band==0 and (h.shape[0]//row_band)*chunk==band,'Row ownership matches column chunk geometry')
    n=h.shape[0];lengths=np.diff(h.indptr)
    products=PRIMITIVE.mul(h.data,q[h.indices])
    sums={name:np.zeros((n,width),dtype='f4') for name in ('north','south')}
    corrections={name:np.zeros((n,width),dtype='f4') for name in ('north','south')}
    counts={name:np.zeros((n,width),dtype='<i4') for name in ('north','south')}
    for direction in ('north','south'):
        for k in range(int(lengths.max(initial=0))):
            rows=np.flatnonzero(lengths>k)
            at=h.indptr[rows+1]-1-k if direction=='north' else h.indptr[rows]+k
            columns=h.indices[at];within=columns%band
            own_low=(rows//row_band)*chunk
            north=within >= own_low+(0 if own=='north' else chunk)
            chosen=north if direction=='north' else ~north
            rows=rows[chosen];at=at[chosen];blocks=columns[chosen]//band
            index=(rows,blocks)
            sums[direction][index],corrections[direction][index]=PRIMITIVE.update(
                sums[direction][index],corrections[direction][index],products[at],'neumaier')
            counts[direction][index]+=1
    expected=np.zeros((n,width),dtype='<i4')
    row_ids=np.repeat(np.arange(n),lengths)
    np.add.at(expected,(row_ids,h.indices//band),1)
    need(np.array_equal(counts['north']+counts['south'],expected)
         and int(expected.sum())==h.nnz,'Every row/block term assigned exactly once')
    s=np.zeros((n,width),dtype='f4');c=np.zeros_like(s)
    for value in (sums['north'],corrections['north'],sums['south'],corrections['south']):
        s,c=PRIMITIVE.update(s,c,value,'neumaier')
    partials=PRIMITIVE.finish(s,c,'neumaier')
    need(np.all(partials[expected==0]==np.float32(0)),'Empty blocks remain zero')
    return partials,counts,dict(sN=sums['north'],cN=corrections['north'],sS=sums['south'],cS=corrections['south'])


def modeled_spmv(h,q,own,owner,width=40,band=75,row_band=120,chunk=3):
    need(owner in ('ascending','descending'),'Frozen owner merge order')
    partials,counts,states=local_partials(h,q,own,width,band,row_band,chunk)
    result=PRIMITIVE.owner_merge(partials,'neumaier',owner=='descending')
    return result,counts,states


def run(output):
    started=time.monotonic();screen=PRIMITIVE.load_screen()
    output=Path(output).resolve();need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned result')
    source=screen.read(SOURCE);need(digest(source)==SOURCE_SHA,'Retained source traversal identity')
    dependencies={name:screen.ident(screen.read(HERE/name)) for name in ('PROTOCOL.md','model.py','test_model.py')}
    problem=screen.load_problem(check_coefficients=True)
    h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    output.mkdir(exist_ok=False)
    screen.write_json(output/'intent.json',dict(source_hashes=dependencies,parent_sha256=PARENT_SHA,
        retained_source_sha256=SOURCE_SHA,numerical_auditor_sha256=PRIMITIVE.SCREEN_SHA,
        variants=[list(x) for x in VARIANTS],charges=list(screen.STEPS),source_identities=problem['source_identities'],
        native_execution=False,cooperative_cap_seconds=105,external_cap_seconds=120))
    products={own+'__'+owner:np.zeros((3,3000),dtype='f4') for own,owner in VARIANTS}
    accounting={};count_arrays={}
    for i,step in enumerate(screen.STEPS):
        for own in ('north','south'):
            partials,counts,_=local_partials(h,problem['q'][i],own)
            summary={name:dict(total=int(value.sum()),zero_row_blocks=int(np.count_nonzero(value==0)),
                minimum=int(value.min()),maximum=int(value.max()),raw_sha256=digest(value.tobytes())) for name,value in counts.items()}
            if own in accounting:need(accounting[own]==summary,'Directional assignment independent of input values')
            else:
                accounting[own]=summary
                for name,value in counts.items():count_arrays[own+'__'+name]=value.copy()
            for owner in ('ascending','descending'):
                products[own+'__'+owner][i]=PRIMITIVE.owner_merge(partials,'neumaier',owner=='descending')
            need(time.monotonic()-started<105,'Cooperative local time bound')
    audits={name:screen.audit_arrays(problem,np.asarray(screen.STEPS,dtype='<i4'),value) for name,value in products.items()}
    passed=all(value['all_cases_pass_screen'] for value in audits.values())
    for name,pin in dependencies.items():need(screen.ident(screen.read(HERE/name))==pin,'Frozen source '+name)
    need(digest(PARENT.read_bytes())==PARENT_SHA and digest(screen.read(SOURCE))==SOURCE_SHA,'Dependencies preserved')
    screen.write_archive(output/'modeled-products.npz',dict(products,checkpoint_updates=np.asarray(screen.STEPS,dtype='<i4')))
    screen.write_archive(output/'directional-counts.npz',count_arrays)
    cases=[case for value in audits.values() for case in value['cases']]
    result=dict(status='PASS_FIXED_DIRECTIONAL_HOST_GATE_ONLY' if passed else 'STOP_FIXED_DIRECTIONAL_HOST_GATE_NOT_ACCEPTED',
        all_12_cases_pass_screen=passed,stop_full_compile_if_false=not passed,
        source_hashes=dependencies,parent_sha256=PARENT_SHA,retained_source_sha256=SOURCE_SHA,
        numerical_auditor_sha256=PRIMITIVE.SCREEN_SHA,source_identities=problem['source_identities'],
        geometry=dict(width=40,height=25,n=3000,column_band=75,row_band=120,chunk=3),
        merge_sequence=['sN','cN','sS','cS'],variants=[list(x) for x in VARIANTS],modeled_products=12,
        directional_accounting=accounting,coefficient_check=problem['coefficient_check'],
        maximum_projected_product_error=max(c['projected_product_error_relative'] for c in cases),
        q55_by_variant={name:value['cases'][2] for name,value in audits.items()},audits=audits,thresholds=screen.thresholds(),
        output_archives={name:screen.ident(screen.read(output/name)) for name in ('modeled-products.npz','directional-counts.npz')},
        per_array_output_hashes={name:digest(value.tobytes()) for name,value in products.items()},
        native_execution=False,native_accuracy_predicted=False,full_solver_qualified=False,
        current_50x30_qualified=False,performance_claimed=False,
        scope='Four fixed host groupings only. Mixed per-PE own-chunk choices, task interleaving, fusion and train arrival order are not reproduced.',
        elapsed_seconds_operational=time.monotonic()-started)
    screen.write_json(output/'result.json',result)
    print(json.dumps({name:result[name] for name in ('status','maximum_projected_product_error','q55_by_variant','elapsed_seconds_operational')},indent=2,allow_nan=False))
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path)
    run(parser.parse_args().output)
