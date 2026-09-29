"""Freeze all nine cases and input bytes before any reference or solver solve."""
import hashlib,io,json,sys
from pathlib import Path
import numpy as np
from scipy import sparse
import data
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
FRAMES=data.FRAMES
POLICIES=('strict_p2','residual_update','reliable_auxiliary')
CASES=tuple(dict(case_id=f'frame-{f}-{arm}',frame=f,policy=arm) for f in FRAMES for arm in POLICIES)
FILES=('data.py','prepare.py','reference_prepare.py','run_case.py','audit_saved.py','test_source.py','test_audit.py','PROTOCOL.md')
REF=ROOT/'continuation_research_20260911/warm_start_v1/inputs/reference_math.py'
REF_SHA='cac960f74267af6a81978f2af3b9f12a2ca9fe16ffe4593236e2eecb80a131a9'
need=data.need;identity=data.identity
PINS={
    'projected_prepare':(HERE.parent/'host_tools/prepare.py','20afa32c41497a7cb804c85212b7391b8c8c0ace8d1c281a2ada65a9fcd6b55e'),
    'projected_runner':(HERE.parent/'host_tools/run_case.py','ee9a9d4e03d489193a589c30cb35086757db9c093f454cb0ebc460b1213544cf'),
    'auxiliary_adapter':(HERE.parent/'auxiliary_baseline_v1/adapter.py','613b03267b346aee8c9ac72e6851fa3eedcbb476cbe3ae7c36f7b9f101e17254'),
    'auxiliary_deriver':(HERE.parent/'auxiliary_baseline_v1/derive.py','0ca7fea0b18caf79a9000a30c3a97c6ab0105e158782b10dba1f51fc92d150ab'),
    'auxiliary_kernel':(HERE.parent/'auxiliary_baseline_v1/candidate-v1/kernel.py','9d08a243cec694b8a520a2d8fdcd93d7dbabbe15d12a75dfb7f05b88d9316531'),
    'auxiliary_runner':(HERE.parent/'auxiliary_baseline_v1/run_case.py','04e15fddde4a756d6677c89317dfb00c4011830cf3c50fcb115b218aaf52dc8b'),
    'auxiliary_auditor':(HERE.parent/'auxiliary_baseline_v1/audit_saved.py','6c3aa2d3a2409bb2a272a5bc4899ed3ac9a72ab2ff6eff1aeb46bfe461bf08f5'),
    'projected_auditor':(HERE.parent/'audit_tools/audit_saved.py','bdcd21af0fd61b324e3927aa6aa7170796b587ae5fff967d55188d22b3b5d926'),
}
def pin(path,sha=None):
    w=identity(path);need(sha is None or w['sha256']==sha,'Pinned source '+str(path));return dict(path=str(path),**w)
def checked(row):
    p=Path(row['path']);need(identity(p)=={k:row[k] for k in ('bytes','sha256')},'Bound file '+str(p));return p
def npz(values):
    b=io.BytesIO();np.savez_compressed(b,**values);return b.getvalue()
def sparse_npz(h):
    b=io.BytesIO();sparse.save_npz(b,h);return b.getvalue()
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def input_payloads():
    payload={};frames={};audit_frames={}
    for index in FRAMES:
        f=data.frame(index);prefix=f'inputs-v1/frame-{index}'
        files={'solver-only/h32_csr.npz':sparse_npz(f['h32']),
            'solver-only/solver-inputs.npz':npz(dict(chi=f['chi32'],B=f['B32'],w=f['w32'])),
            'solver-only/permutation.npz':npz(dict(new_to_old=np.arange(105,dtype='i8'),old_to_new=np.arange(105,dtype='i8'))),
            'source/system.npz':npz(dict(h64=f['h64'],chi64=f['chi64']))}
        payload.update({prefix+'/'+n:b for n,b in files.items()})
        frames[str(index)]=dict(frame=index,n=105,nnz=int(f['h32'].nnz),capacity=f['capacity'],provenance=f['provenance'],
            inputs={n:dict(path=str(HERE/prefix/'solver-only'/n),**ident(files['solver-only/'+n])) for n in ('h32_csr.npz','solver-inputs.npz','permutation.npz')})
        audit_frames[str(index)]=dict(source_system=dict(path=str(HERE/prefix/'source/system.npz'),**ident(files['source/system.npz'])))
    return payload,frames,audit_frames
def prospective():
    payload,frames,af=input_payloads();deps={n:pin(p,s) for n,(p,s) in PINS.items()}
    parent=data.load(*PINS['projected_prepare'],'cho_projected_source_contract');contract=parent.source_contract()
    # Authentication only: no reference output is opened by any solver loader.
    audit=dict(schema='cho105-additional-frames-audit-contract-v1',solver_may_read=False,frames=af,
        reference_module=pin(REF,REF_SHA),reference_systems=['represented','source'],reference_calls=6,
        factorization_count=12,solve_call_count=12,scalar_rhs_count=18,reference_outer_seconds=120,reference_cooperative_seconds=110)
    p=dict(schema='cho105-fixed-nine-cold-development-cases-v1',cases=list(CASES),frames=frames,frame_order=list(FRAMES),policy_order=list(POLICIES),
        dependencies=deps,projected_sources=contract,local_files={n:identity(HERE/n) for n in FILES},
        geometry=[7,5,3],cold_start=True,identity_order=True,online_tolerance=5e-7,offline_residual_tolerance=1e-6,
        offline_charge_tolerance=1e-6,neutrality_tolerance=2**-24,projected_max_updates=200,period=16,
        auxiliary_max_updates_per_rhs=400,auxiliary_max_refinement_rounds=8,auxiliary_source_tolerance=1e-6,auxiliary_rho_fraction=.01,
        scientific_attempts_total=9,scientific_attempts_per_case=1,outer_seconds=120,cooperative_seconds=110,automatic_retry=False,
        reference_read_by_solver=False,native_execution=False,native_prediction=False,performance_claimed=False,held_out=False,
        scope='Additional complete frames of the already used16-frame development trajectory; no new chemistry or independent held-out validation',
        audit_inputs_identity=ident(json.dumps(audit,indent=2,allow_nan=False).encode()))
    return p,audit,payload
def verify(expected):
    need(identity(HERE/'plan.json')['sha256']==expected,'Explicit frozen nine-case plan');p=json.loads((HERE/'plan.json').read_bytes())
    need(p['cases']==list(CASES) and p['frame_order']==list(FRAMES) and p['policy_order']==list(POLICIES),'All nine prospective case IDs')
    for n,w in p['local_files'].items():need(identity(HERE/n)==w,'Frozen source '+n)
    for row in p['dependencies'].values():checked(row)
    for group in ('core_modules','dependencies'):
        for row in p['projected_sources'][group].values():checked(row)
    for f in p['frames'].values():
        for row in f['inputs'].values():checked(row)
    need(p['online_tolerance']==5e-7 and p['offline_residual_tolerance']==p['offline_charge_tolerance']==1e-6
        and p['neutrality_tolerance']==2**-24 and p['projected_max_updates']==200 and p['period']==16
        and p['auxiliary_max_updates_per_rhs']==400 and p['auxiliary_max_refinement_rounds']==8
        and p['auxiliary_source_tolerance']==1e-6 and p['auxiliary_rho_fraction']==.01
        and p['scientific_attempts_total']==9 and p['scientific_attempts_per_case']==1
        and p['outer_seconds']==120 and p['cooperative_seconds']==110 and p['automatic_retry'] is False,'Unchanged policy and bounds')
    return p
def freeze():
    for n in ('inputs-v1','plan.json','audit-inputs.json','reference-v1','cases'):need(not(HERE/n).exists(),'Exclusive fixed nine-case preparation')
    p,a,payload=prospective();p['tests']={}
    for n in ('source-tests-v1','audit-tests-v1'):
        path=HERE/n/'result.json';r=json.loads(path.read_bytes());need(r['passed'] and r['returncode']==0 and r['known_terminated'] and r['failure'] is None,'Tiny tests passed');p['tests'][n]=pin(path)
    for n,b in payload.items():
        path=HERE/n;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(b)
    for n,v in [('audit-inputs.json',a),('plan.json',p)]:
        with(HERE/n).open('xb') as f:f.write(json.dumps(v,indent=2,allow_nan=False).encode())
    print(json.dumps(dict(status='PASS_NINE_CASE_PLAN_AND_INPUTS_FROZEN_ONLY',plan=identity(HERE/'plan.json'),reference_solves=0,solver_trajectories=0)))
if __name__=='__main__':freeze()
