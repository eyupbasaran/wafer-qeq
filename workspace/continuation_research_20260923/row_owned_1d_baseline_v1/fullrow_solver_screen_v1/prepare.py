"""Freeze exactly two full-row host checkpoint controls before scientific execution."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parents[1]/'owner_first_solver_screen_v1'
PARENT_SHA='d789697484158514435aeaefc76e00159c717ce299c7ebca16d209f0b1a4bc66'
CANDIDATE=HERE.parent/'source_tools/candidate-v1'
CANDIDATE_SHA='3f75ffd76a38a3afec74a645707a559e56523c1ccf3d204736199daa55a6ac98'
HOST_SOURCE=HERE.parent/'host_accuracy_v1/run.py'
HOST_SOURCE_SHA='537ce22149fddcb96cc508ffcbfaa33a606374b58bfe563e67237aff498319b0'
CASES=tuple(dict(case_id='fullrow-'+arm,arm=arm,mode='checkpoint_only',
    accumulation_order='increasing_column',owner_merge=False) for arm in ('naive','neumaier'))
LOCAL_FILES=('model.py','adapter.py','derive.py','prepare.py','run_case.py','audit_saved.py','test_source.py','test_audit.py','PROTOCOL.md','tests-v1/result.json')

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded file')
    return path.read_bytes()

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def source_bindings():
    raw=read(PARENT/'plan.json');need(identity(raw)['sha256']==PARENT_SHA,'Frozen owner-first control plan')
    parent=json.loads(raw)
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in parent[group].items():need(identity(read(pin['path']))=={k:pin[k] for k in ('bytes','sha256')},'Pinned parent dependency '+name)
    raw=read(CANDIDATE/'manifest.json');need(identity(raw)['sha256']==CANDIDATE_SHA,'Frozen full-row native source candidate')
    manifest=json.loads(raw);kernel=read(CANDIDATE/'source/kernel.csl')
    need(identity(kernel)==manifest['sources']['kernel.csl'],'Manifest-bound full-row Neumaier kernel')
    # The naive arm is a host counterfactual with the same increasing-column order; no naive native candidate is claimed.
    host=read(HOST_SOURCE);need(identity(host)['sha256']==HOST_SOURCE_SHA,'Preserved full-row host arithmetic screen')
    proof={name:dict(path=str(path),**identity(read(path))) for name,path in {
        'manifest':CANDIDATE/'manifest.json','kernel':CANDIDATE/'source/kernel.csl','host_arithmetic_source':HOST_SOURCE}.items()}
    deps={key:parent['dependencies'][key] for key in ('fp32_primitives','outer_watchdog')}
    deps['fullrow_model']=dict(path=str(HERE/'model.py'),**identity(read(HERE/'model.py')))
    return parent,deps,proof

def prepare():
    need(not (HERE/'plan.json').exists() and not (HERE/'cases').exists(),'Fresh two-case prospective plan')
    parent,deps,proof=source_bindings()
    import derive
    need(read(HERE/'run_case.py')==derive.source(),'Exact additive runner derivation')
    test=json.loads(read(HERE/'tests-v1/result.json'))
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Synthetic qualification passed')
    keys=('frame','n','nnz','maxiter','period','online_eta','offline_eta','offline_charge_max','neutrality',
        'inner_search_passes','inner_residual_passes','initial_passes','checkpoint_charge_passes','checkpoint_gradient_passes',
        'outer_seconds','cooperative_seconds','cold_start','coordinate_order','geometry','core_modules','inputs')
    plan={key:parent[key] for key in keys}
    plan.update(schema='frame997-fullrow-solver-screen-v1',cases=list(CASES),scientific_attempts_total=2,
        scientific_attempts_per_case=1,automatic_retry=False,dependencies=deps,source_proof=proof,
        parent_plan_sha256=PARENT_SHA,parent_runner_sha256=derive.PARENT_SHA,
        local_files={name:identity(read(HERE/name)) for name in LOCAL_FILES},
        reference_read_by_candidate=False,native_execution=False,native_prediction=False,
        recurrence_policy='Preserved P1 inner recurrence; ordinary CSR Krylov Hp; only full-row checkpoint Hq overridden',
        model_scope='Complete CSR row in increasing column order, separately rounded FP32 products, naive or Neumaier accumulation; direct sole partial and no owner merge. Host arithmetic control, not native execution or convergence prediction.',
        arithmetic_assumption='Every modeled FP32 intermediate finite normal or zero; no fallback; separately rounded products',
        output_root='cases',independent_saved_output_audit_required=True,
        comparison='Two full-row checkpoint controls compared with preserved owner-first controls; no assumption of ordinary failure or compensation necessity',
        native_source_correspondence=dict(neumaier='Frozen 1D kernel full-row arithmetic',naive='Host counterfactual, no native naive source candidate'),
        checkpoint_grouping=dict(width=1,column_band=3000,local_reverse=False,owner_merge=False))
    with (HERE/'plan.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(plan,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
    print(json.dumps(dict(status='PASS_TWO_FULLROW_CASES_FROZEN_ONLY',plan=identity(read(HERE/'plan.json')),source_cases_run=0,network_connections=0),indent=2))

if __name__=='__main__':prepare()
