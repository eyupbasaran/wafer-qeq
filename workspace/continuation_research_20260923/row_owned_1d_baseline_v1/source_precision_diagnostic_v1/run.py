"""One post-hoc source-H64 reference diagnostic; never reruns a candidate solver."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[key]='1'
import argparse
import importlib.util
import json
import math
from pathlib import Path
import time
import numpy as np
from scipy import sparse
import prepare as p


def load(record,name):
    p.record(record['path'],{k:record[k] for k in ('bytes','sha256')})
    spec=importlib.util.spec_from_file_location(name,record['path']);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def archive(record):
    p.record(record['path'],{k:record[k] for k in ('bytes','sha256')})
    with np.load(record['path'],allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}


def cast_check(h64,raw,h32,vectors,ref):
    represented,expected,quantization=ref.represented_inputs(h64,raw,expected_n=h64.shape[0])
    p.need(h32.dtype==np.float32 and h32.has_canonical_format and h32.shape==h64.shape,'Canonical represented matrix')
    p.need(np.array_equal(h32.indptr,represented.indptr) and np.array_equal(h32.indices,represented.indices)
        and np.array_equal(h32.data.view('u4'),represented.data.view('u4')),'Every source-H64 cast coefficient and coordinate exact')
    p.need(set(vectors)==set(expected) and all(vectors[k].dtype==np.float32 and vectors[k].shape==expected[k].shape
        and np.array_equal(vectors[k].view('u4'),expected[k].view('u4')) for k in expected),'Exact chi/B/w cast and diagonal preparation')
    return quantization


def endpoint(case,n):
    arrays=archive(case['files']['vectors.npz']);perm=archive(case['permutation'])
    q=arrays['last_q'];p.need(q.dtype==np.float32 and q.shape==(n,) and np.isfinite(q).all(),'Saved finite final FP32 q')
    p.need(arrays['checkpoint_q_after'].dtype==np.float32 and arrays['checkpoint_q_after'].shape[1:]==(n,)
        and np.array_equal(q.view('u4'),arrays['checkpoint_q_after'][-1].view('u4')),'Final saved checkpoint without iterate selection')
    p.need(set(perm)=={'new_to_old','old_to_new'},'Closed permutation archive')
    at,inv=perm['new_to_old'],perm['old_to_new'];ids=np.arange(n,dtype=np.int64)
    p.need(at.dtype==inv.dtype==np.int64 and at.shape==inv.shape==(n,)
        and np.array_equal(np.sort(at),ids) and np.array_equal(inv[at],ids),'Exact inverse mapping')
    expected=ids if case['ordering']=='identity' else np.random.Generator(np.random.PCG64(0 if case['ordering']=='seed0' else 1)).permutation(n)
    p.need(np.array_equal(at,expected),'Independent named original-coordinate permutation')
    return q[inv].astype(np.float64)


def evaluate(h,chi,q,reference,quality):
    p.need(np.isfinite(q).all() and np.isfinite(reference).all(),'Finite endpoint and reference')
    result=quality.quality(h,chi,q,reference)
    p.need(all(math.isfinite(v) for v in result.values() if type(v) is float),'Finite metrics')
    return result


def run(expected):
    started=time.monotonic();output=p.HERE/'output-v1'
    p.need(p.identity(p.HERE/'plan.json')['sha256']==expected,'Explicit frozen diagnostic plan')
    plan=p.read(p.HERE/'plan.json');p.need(plan==p.prospective(),'Every frozen endpoint, audit, source and local file remains exact')
    p.need(plan['case_order']==list(p.IDS) and len(plan['cases'])==9,'Closed nine-endpoint set')
    output.mkdir(exist_ok=False)
    with (output/'intent.json').open('x',encoding='utf8') as stream:json.dump(dict(plan=p.identity(p.HERE/'plan.json'),attempt=1,automatic_retry=False),stream,indent=2)
    result=dict(status='FAIL_SOURCE_REFERENCE_DIAGNOSTIC',posthoc_exploratory=True,old_acceptances_modified=False,
        native_execution=False,performance_claimed=False,new_solver_trajectories=0,case_count=9,plan=p.identity(p.HERE/'plan.json'))
    counts={};source_arrays={}
    def guard():p.need(time.monotonic()-started<160,'160-second cooperative bound; outer180-second watchdog required')
    try:
        ref=load(plan['reference_module'],'source_precision_reference');quality=load(plan['quality_module'],'source_precision_quality')
        inp=plan['inputs'];h64=sparse.load_npz(inp['source_hessian_csr.npz']['path']);h32=sparse.load_npz(inp['solver-only/h32_csr.npz']['path'])
        raw=archive(inp['source_vectors.npz'])['raw_atom_values'];vectors=archive(inp['solver-only/solver-inputs.npz'])
        result['cast_validation']=cast_check(h64,raw,h32,vectors,ref)
        saved=archive(inp['reference/reference-vectors.npz'])
        oldmetrics,oldgates=ref.reference_metrics(h32,vectors['chi'],saved)
        p.need(all(oldgates.values()),'Existing represented-H32 reference remains independently qualified')
        qs=[endpoint(case,plan['n']) for case in plan['cases']]
        old=[]
        for case,q in zip(plan['cases'],qs):
            value=evaluate(h32.astype(np.float64),vectors['chi'].astype(np.float64),q,saved['q_kkt'],quality)
            p.need(value==case['prior_endpoint'],'Exactly replay prior represented-H32 endpoint metrics')
            old.append(value)
        guard()
        # The pinned function accepts generic matrix/vector inputs and keeps them FP64.
        source_arrays,metrics,gates=ref.compute_reference(h64,raw[:,0],state=source_arrays,counts=counts,guard=guard)
        p.need(all(gates.values()),'Independent source-H64 auxiliary and KKT reference gates')
        p.need(counts==dict(factorizations_started=2,factorizations_completed=2,solve_calls_started=2,
            solve_calls_completed=2,scalar_rhs_solutions_completed=3,validation_scalar_H_applications=4),'Exactly two factorizations and three RHS solutions')
        with (output/'source-reference.npz').open('xb') as stream:np.savez_compressed(stream,**source_arrays)
        cases=[]
        for case,q,represented in zip(plan['cases'],qs,old):
            guard();source=evaluate(h64,raw[:,0],q,source_arrays['q_kkt'],quality)
            cases.append(dict(case_id=case['case_id'],prior_status=case['prior_status'],prior_qualified=case['prior_qualified'],
                represented_H32=represented,source_H64=source,prior_counts=case['prior_counts']))
        delta=saved['q_kkt']-source_arrays['q_kkt']
        q_original=np.stack(qs)
        e_represented=q_original-saved['q_kkt'][None,:]
        e_total=q_original-source_arrays['q_kkt'][None,:]
        closure=e_represented+delta[None,:]-e_total
        tolerance=4*np.finfo(np.float64).eps*np.maximum(1,np.abs(q_original))
        p.need(np.all(np.abs(closure)<=tolerance),'Signed charge-error decomposition within FP64 roundoff')
        with (output/'signed-errors.npz').open('xb') as stream:
            np.savez_compressed(stream,case_ids=np.asarray(plan['case_order']),q_original=q_original,
                e_represented=e_represented,e_quantization=delta,e_total=e_total,
                represented_reference=saved['q_kkt'],source_reference=source_arrays['q_kkt'])
        result.update(status='PASS_SOURCE_REFERENCE_SENSITIVITY_DIAGNOSTIC',cases=cases,no_case_omitted=True,
            source_reference_metrics=metrics,source_reference_gates=gates,represented_reference_metrics=oldmetrics,
            represented_reference_gates=oldgates,reference_charge_difference=dict(max_abs=float(np.max(np.abs(delta))),l2=quality.norm(delta)),
            represented_reference_under_source=evaluate(h64,raw[:,0],saved['q_kkt'],source_arrays['q_kkt'],quality),
            source_reference_under_represented=evaluate(h32.astype(np.float64),vectors['chi'].astype(np.float64),source_arrays['q_kkt'],saved['q_kkt'],quality),
            source_reference=p.identity(output/'source-reference.npz'),source_reference_is_pre_rounding=True,
            signed_errors=p.identity(output/'signed-errors.npz'),decomposition_max_abs_closure=float(np.max(np.abs(closure))),
            provided_prior_reference_targets_represented_H32=True,
            interpretation='Post-hoc reference-model sensitivity on one previously used frame; prior represented-H32 outcomes remain unchanged.')
        p.need(plan==p.prospective(),'All inputs and code still frozen after diagnostic')
    except BaseException as exc:result['error']=repr(exc)
    result.update(source_reference_counts=counts,elapsed_seconds_operational=time.monotonic()-started)
    with (output/'result.json').open('x',encoding='utf8') as stream:json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result['status']=='PASS_SOURCE_REFERENCE_SENSITIVITY_DIAGNOSTIC' else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--plan-sha256',required=True)
    raise SystemExit(run(parser.parse_args().plan_sha256))
