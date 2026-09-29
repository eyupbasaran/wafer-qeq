"""Freeze input/reference preparation first; execute only with reviewed plan SHA."""
import os
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[name]='1'
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse
import data

HERE = Path(__file__).resolve().parent
OUT = HERE/'fixture-v1'
REF = data.WORK/'continuation_research_20260911/warm_start_v1/inputs/reference_math.py'
REF_SHA = 'cac960f74267af6a81978f2af3b9f12a2ca9fe16ffe4593236e2eecb80a131a9'
FILES = ('data.py','prepare.py','test_fixture.py','PROTOCOL.md')
need = data.need
identity = data.identity


def prospective():
    frame = data.load_frame()
    need(identity(REF)['sha256'] == REF_SHA, 'Qualified independent reference helper')
    return dict(schema='complete-cho105-frame0-fixture-plan-v1',status='SOURCE_PLAN_NO_REFERENCE_SOLVES',
        provenance=frame['provenance'],local_files={n:identity(HERE/n) for n in FILES},
        reference_module=dict(path=str(REF),**identity(REF)),
        reference_systems=['represented_H32_chi32_promoted_FP64','original_H64_chi64'],
        reference_factorizations=4,reference_solve_calls=4,reference_scalar_rhs=6,SPD_Cholesky_checks=2,
        auxiliary_residual_limit=1e-11,reference_projected_residual_limit=1e-11,reference_neutrality_abs_limit=1e-10,
        reference_cross_charge_scale=1e-10,outer_seconds=120,cooperative_seconds=110,
        solver_trajectories=0,scientific_attempts=1,automatic_retry=False,
        downstream=dict(cold_start=True,online_eta=5e-7,offline_eta=1e-6,offline_charge_max=1e-6,neutrality=2**-24,period=16,maxiter=200),
        inputs_contain_reference_charges=False,native_execution=False,performance_claimed=False)


def freeze():
    need(not (HERE/'plan.json').exists() and not OUT.exists(), 'Exclusive reviewed fixture plan')
    tests=json.loads((HERE/'tests-v1/result.json').read_bytes())
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0,'Tiny/source tests passed')
    p=prospective();p['tests']=identity(HERE/'tests-v1/result.json')
    with (HERE/'plan.json').open('x') as f:json.dump(p,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status='PASS_CHO105_FIXTURE_PLAN_FROZEN_ONLY',plan=identity(HERE/'plan.json'),solves=0)))


def write_npz(path,arrays):
    with path.open('xb') as f:np.savez_compressed(f,**arrays)


def prepare(expected):
    start=time.monotonic();need(identity(HERE/'plan.json')['sha256']==expected,'Explicit frozen reference-preparation plan')
    p=json.loads((HERE/'plan.json').read_bytes());expected_plan=prospective();expected_plan['tests']=identity(HERE/'tests-v1/result.json')
    need(p==expected_plan,'Every frozen source and input remains exact')
    need(not OUT.exists(),'One exclusive fixture/reference preparation')
    OUT.mkdir();(OUT/'solver-only').mkdir();(OUT/'reference').mkdir();(OUT/'source').mkdir()
    def guard():need(time.monotonic()-start<110,'110s cooperative preparation bound')
    result=dict(status='FAIL_CHO105_REFERENCE_PREPARATION',plan=identity(HERE/'plan.json'),counts={},references={},solver_trajectories=0,native_execution=False)
    outputs=[]
    try:
        f=data.load_frame();guard()
        sparse.save_npz(OUT/'solver-only/h32_csr.npz',f['h32'])
        write_npz(OUT/'solver-only/solver-inputs.npz',dict(chi=f['chi32'],B=f['B32'],w=f['w32']))
        write_npz(OUT/'solver-only/permutation.npz',dict(new_to_old=np.arange(105,dtype='i8'),old_to_new=np.arange(105,dtype='i8')))
        write_npz(OUT/'source/system.npz',dict(h64=f['h64'],chi64=f['chi64']))
        spec=importlib.util.spec_from_file_location('qualified_reference_math_CHO105',REF)
        ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
        spd={}
        for name,h,chi in [('represented',f['h32'].astype('f8'),f['chi32'].astype('f8')),
                           ('source',sparse.csr_matrix(f['h64']),f['chi64'])]:
            guard();chol=np.linalg.cholesky(h.toarray());spd[name]=dict(cholesky_pass=True,minimum_cholesky_diagonal=float(np.diag(chol).min()))
            counts={};state={}
            try:
                arrays,metrics,gates=ref.compute_reference(h,chi,state=state,counts=counts,guard=guard)
                need(all(gates.values()),'Every independent '+name+' reference gate')
                need(metrics['lambda_plus_u_abs']<=1e-10*max(1.0,abs(float(arrays['lambda_kkt']))),'KKT multiplier sign agrees')
                result['references'][name]=dict(metrics=metrics,gates=gates)
            finally:
                write_npz(OUT/'reference'/(name+'-reference.npz'),state);result['counts'][name]=counts
        result.update(status='PASS_COMPLETE_CHO105_SOURCE_AND_REPRESENTED_REFERENCES',SPD=spd,
            provenance=f['provenance'],reference_charges_in_solver_inputs=False,
            represented_reference_role='solver acceptance for exact stored H32/chi32',
            source_reference_role='separate source-precision diagnostic; no solver feedback')
        guard();final_plan=prospective();final_plan['tests']=identity(HERE/'tests-v1/result.json')
        need(final_plan==expected_plan,'Source inputs remain unchanged')
    except BaseException as exc:result.update(error=repr(exc))
    finally:
        result['outputs']={p.relative_to(OUT).as_posix():identity(p) for p in OUT.rglob('*') if p.is_file()}
        result['wall_seconds_operational']=time.monotonic()-start
        with (OUT/'result.json').open('x') as out:json.dump(result,out,indent=2,allow_nan=False)
    print(json.dumps({k:v for k,v in result.items() if k not in ('provenance','outputs')},indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['freeze','prepare']);p.add_argument('--plan-sha256')
    args=p.parse_args()
    if args.mode=='freeze':freeze()
    else:
        need(args.plan_sha256 is not None,'Explicit reviewed plan SHA required')
        raise SystemExit(prepare(args.plan_sha256))
