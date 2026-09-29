"""Twelve fixed host directional Kahan/Neumaier products; no native execution."""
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

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[1]
PARENT=WORKSPACE/'continuation_research_20260923/compensated_spmv_candidate_v1/directional_model/model.py'
PARENT_SHA='2e42b1ced630062aa4639359d530d4d4f02bc5b4625c180aaabf451925fae61a'


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def digest(raw):return hashlib.sha256(raw).hexdigest()


def load_parent():
    raw=PARENT.read_bytes();need(digest(raw)==PARENT_SHA,'Pinned directional model source')
    spec=importlib.util.spec_from_file_location('kahan_directional_parent',PARENT)
    module=importlib.util.module_from_spec(spec);exec(compile(raw,str(PARENT),'exec'),module.__dict__)
    return module


DIRECTIONAL=load_parent()
P=DIRECTIONAL.PRIMITIVE
VARIANTS=DIRECTIONAL.VARIANTS


def merge_directions(sN,sS):
    """Kahan finalizes as s; only these two words enter the fresh Neumaier merge."""
    P.regular(sN);P.regular(sS);need(sN.shape==sS.shape,'Matching directional outputs')
    s=np.zeros_like(sN);c=np.zeros_like(s)
    for value in (sN,sS):s,c=P.update(s,c,value,'neumaier')
    return P.finish(s,c,'neumaier')


def local_partials(h,q,own,width=40,band=75,row_band=120,chunk=3):
    P.validate_matrix(h,q,width,band)
    need(own in ('north','south'),'Two fixed own-chunk assignments')
    need(type(row_band) is int and type(chunk) is int and row_band>0 and chunk>0
         and h.shape[0]%row_band==0 and (h.shape[0]//row_band)*chunk==band,'Row/chunk ownership geometry')
    n=h.shape[0];lengths=np.diff(h.indptr);products=P.mul(h.data,q[h.indices])
    sums={d:np.zeros((n,width),dtype='f4') for d in ('north','south')}
    corrections={d:np.zeros((n,width),dtype='f4') for d in ('north','south')}
    counts={d:np.zeros((n,width),dtype='<i4') for d in ('north','south')}
    for direction in ('north','south'):
        for k in range(int(lengths.max(initial=0))):
            rows=np.flatnonzero(lengths>k)
            at=h.indptr[rows+1]-1-k if direction=='north' else h.indptr[rows]+k
            columns=h.indices[at];within=columns%band;own_low=(rows//row_band)*chunk
            north=within>=own_low+(0 if own=='north' else chunk)
            chosen=north if direction=='north' else ~north
            rows=rows[chosen];at=at[chosen];blocks=columns[chosen]//band;index=(rows,blocks)
            sums[direction][index],corrections[direction][index]=P.update(
                sums[direction][index],corrections[direction][index],products[at],'kahan')
            counts[direction][index]+=1
    expected=np.zeros((n,width),dtype='<i4');row_ids=np.repeat(np.arange(n),lengths)
    np.add.at(expected,(row_ids,h.indices//band),1)
    need(np.array_equal(counts['north']+counts['south'],expected) and int(expected.sum())==h.nnz,'Every term assigned once')
    # Standard Kahan finish is s, not s+c or s-c. Corrections remain diagnostic.
    north=P.finish(sums['north'],corrections['north'],'kahan')
    south=P.finish(sums['south'],corrections['south'],'kahan')
    partials=merge_directions(north,south)
    need(np.all(partials[expected==0]==np.float32(0)),'Empty blocks remain zero')
    return partials,counts,dict(sN=sums['north'],cN=corrections['north'],sS=sums['south'],cS=corrections['south'])


def modeled_spmv(h,q,own,owner,width=40,band=75,row_band=120,chunk=3):
    need(owner in ('ascending','descending'),'Frozen owner order')
    partials,counts,states=local_partials(h,q,own,width,band,row_band,chunk)
    return P.owner_merge(partials,'neumaier',owner=='descending'),counts,states


def run(output):
    started=time.monotonic();screen=P.load_screen();output=Path(output).resolve()
    need(output.is_relative_to(HERE) and output!=HERE and not output.exists(),'Fresh owned output')
    dependencies={n:screen.ident(screen.read(HERE/n)) for n in ('PROTOCOL.md','model.py','test_model.py')}
    need(digest(screen.read(DIRECTIONAL.SOURCE))==DIRECTIONAL.SOURCE_SHA,'Retained traversal source')
    problem=screen.load_problem(check_coefficients=True)
    h=problem['h'][problem['p'],:][:,problem['p']].tocsr();h.sort_indices()
    output.mkdir(exist_ok=False)
    screen.write_json(output/'intent.json',dict(source_identities=dependencies,parent_sha256=PARENT_SHA,
        primitive_sha256=DIRECTIONAL.PARENT_SHA,numerical_auditor_sha256=P.SCREEN_SHA,
        retained_source_sha256=DIRECTIONAL.SOURCE_SHA,input_identities=problem['source_identities'],
        variants=[list(v) for v in VARIANTS],checkpoints=list(screen.STEPS),merge_words=['sN','sS'],
        kahan_finish='s only',native_execution=False,cooperative_cap_seconds=105,external_cap_seconds=120))
    products={own+'__'+owner:np.zeros((3,3000),dtype='f4') for own,owner in VARIANTS}
    accounting={};count_arrays={};q55_states={}
    for i,step in enumerate(screen.STEPS):
        for own in ('north','south'):
            partials,counts,states=local_partials(h,problem['q'][i],own)
            summary={d:dict(total=int(a.sum()),minimum=int(a.min()),maximum=int(a.max()),
                zero_row_blocks=int(np.count_nonzero(a==0)),raw_sha256=digest(a.tobytes())) for d,a in counts.items()}
            if own in accounting:need(accounting[own]==summary,'Input-independent term allocation')
            else:
                accounting[own]=summary
                for d,a in counts.items():count_arrays[own+'__'+d]=a.copy()
            for owner in ('ascending','descending'):products[own+'__'+owner][i]=P.owner_merge(partials,'neumaier',owner=='descending')
            if step==55:
                for name,a in states.items():q55_states[own+'__'+name]=a.copy()
                q55_states[own+'__partial']=partials.copy()
            need(time.monotonic()-started<105,'Cooperative local cap')
    audits={name:screen.audit_arrays(problem,np.asarray(screen.STEPS,dtype='<i4'),a) for name,a in products.items()}
    passed=all(v['all_cases_pass_screen'] for v in audits.values())
    cases=[c for a in audits.values() for c in a['cases']]
    for name,pin in dependencies.items():need(screen.ident(screen.read(HERE/name))==pin,'Frozen local source '+name)
    need(digest(PARENT.read_bytes())==PARENT_SHA and digest(DIRECTIONAL.PARENT.read_bytes())==DIRECTIONAL.PARENT_SHA,'Frozen parent primitives')
    need(digest(screen.read(DIRECTIONAL.SOURCE))==DIRECTIONAL.SOURCE_SHA and digest(screen.read(P.SCREEN))==P.SCREEN_SHA,'Frozen traversal/auditor')
    screen.write_archive(output/'modeled-products.npz',dict(products,checkpoint_updates=np.asarray(screen.STEPS,dtype='<i4')))
    screen.write_archive(output/'directional-counts.npz',count_arrays)
    screen.write_archive(output/'q55-directional-states.npz',q55_states)
    result=dict(status='PASS_FIXED_DIRECTIONAL_KAHAN_HOST_SCREEN_ONLY' if passed else 'STOP_DIRECTIONAL_KAHAN_HOST_SCREEN_NOT_ACCEPTED',
        all_12_cases_pass_screen=passed,modeled_products=12,source_identities=dependencies,parent_sha256=PARENT_SHA,
        primitive_sha256=DIRECTIONAL.PARENT_SHA,retained_source_sha256=DIRECTIONAL.SOURCE_SHA,numerical_auditor_sha256=P.SCREEN_SHA,
        input_identities=problem['source_identities'],coefficient_check=problem['coefficient_check'],
        geometry=dict(n=3000,width=40,height=25,column_band=75,row_band=120,chunk=3),
        local_accumulator='standard FP32 Kahan per direction',directional_finish='s only; stored c not consumed',
        directional_merge='fresh Neumaier(sN,sS) then FP32(s+c)',owner_accumulator='Neumaier then FP32(s+c)',
        variants=[list(v) for v in VARIANTS],directional_accounting=accounting,
        maximum_projected_product_error=max(c['projected_product_error_relative'] for c in cases),
        q55_by_variant={name:a['cases'][2] for name,a in audits.items()},audits=audits,thresholds=screen.thresholds(),
        output_archives={name:screen.ident(screen.read(output/name)) for name in ('modeled-products.npz','directional-counts.npz','q55-directional-states.npz')},
        per_array_hashes={name:digest(a.tobytes()) for name,a in products.items()},
        native_execution=False,native_accuracy_predicted=False,actual_device_online_acceptance_proven=False,
        full_solver_qualified=False,current_50x30_qualified=False,performance_claimed=False,novelty_claimed=False,
        scope='Four fixed host associations; mixed native own-chunk selection, task order, arrival order and fusion are not emulated.',
        elapsed_seconds_operational=time.monotonic()-started)
    screen.write_json(output/'result.json',result)
    print(json.dumps({k:result[k] for k in ('status','all_12_cases_pass_screen','maximum_projected_product_error','q55_by_variant','elapsed_seconds_operational')},indent=2,allow_nan=False))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True,type=Path);run(p.parse_args().output)
