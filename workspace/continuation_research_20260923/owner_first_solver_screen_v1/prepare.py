"""Freeze four owner-first checkpoint controls before any scientific execution."""
import hashlib
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'directional_solver_screen_v1'
PARENT_SHA='b81517d7d59f962449c0598cb63b191c7a6f465978ef34ba597078ac44874ce9'
CASES=tuple(dict(case_id=arm+'-'+interleave,arm=arm,mode='checkpoint_only',own='north',owner_interleave=interleave)
    for arm in ('naive','neumaier') for interleave in ('east_then_west','west_then_east'))
SOURCE_PINS={
    'ordinary':('matched_ordinary_candidate_v1','14756e8237099890ecd78241b5acf25587ad8c1799c75640751f6b9245f51b3b',
        'b2fc1b9873a9d000e6ae396a464b51e57d3b62fbf8f76de5d56b297071fbcf19'),
    'compensated':('compensated_spmv_candidate_v1','e6007810ac7954271b0271b48158315fbec6bda843fadb954386849a8e76f5f7',
        '68b0c2ea7c25d511bb1ef20b8a1264a3bf75f134735be6c1306211961deb0955')}

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def read(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Regular bounded file')
    return path.read_bytes()

def identity(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def source_bindings():
    raw=read(PARENT/'plan.json');need(identity(raw)['sha256']==PARENT_SHA,'Preserved preceding association-screen plan')
    parent=json.loads(raw)
    for group in ('core_modules','inputs','dependencies'):
        for name,pin in parent[group].items():need(identity(read(pin['path']))=={k:pin[k] for k in ('bytes','sha256')},'Preserved dependency '+name)
    need(parent['frame']==997 and parent['n']==3000 and parent['nnz']==1259670
        and parent['inner_search_passes']==parent['inner_residual_passes']==1,'Same P1 source problem')
    sources={}
    for arm,(directory,manifest_sha,pe_sha) in SOURCE_PINS.items():
        root=HERE.parent/directory/'candidate-v1';manifest=read(root/'manifest.json');pe=root/'source/hypersparse_spmv/pe.csl'
        need(identity(manifest)['sha256']==manifest_sha and identity(read(pe))['sha256']==pe_sha,'Exact '+arm+' source provenance')
        need(json.loads(manifest)['sources']['hypersparse_spmv/pe.csl']==identity(read(pe)),'Manifest-bound arithmetic source')
        sources[arm]=dict(manifest=dict(path=str(root/'manifest.json'),**identity(manifest)),pe=dict(path=str(pe),**identity(read(pe))))
    dependencies={key:parent['dependencies'][key] for key in ('fp32_primitives','outer_watchdog')}
    dependencies['owner_first_model']=dict(path=str(HERE/'model.py'),**identity(read(HERE/'model.py')))
    return parent,dependencies,sources

def prepare():
    need(not (HERE/'plan.json').exists() and not (HERE/'cases').exists(),'Fresh four-case plan; no executed source cases')
    parent,dependencies,sources=source_bindings()
    import derive
    need(read(HERE/'run_case.py')==derive.source(),'Exact additive runner derivation')
    test=json.loads(read(HERE/'tests-v1/result.json'))
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0 and test['failure'] is None,'Passed bounded synthetic tests')
    keys=('frame','n','nnz','maxiter','period','online_eta','offline_eta','offline_charge_max','neutrality',
        'inner_search_passes','inner_residual_passes','initial_passes','checkpoint_charge_passes','checkpoint_gradient_passes',
        'outer_seconds','cooperative_seconds','cold_start','coordinate_order','geometry','core_modules','inputs')
    plan={key:parent[key] for key in keys}
    plan.update(schema='frame997-owner-first-solver-screen-v1',cases=list(CASES),scientific_attempts_total=4,
        scientific_attempts_per_case=1,automatic_retry=False,dependencies=dependencies,source_proof=sources,
        parent_plan_sha256=PARENT_SHA,parent_runner_sha256=derive.PARENT_SHA,
        local_files={name:identity(read(HERE/name)) for name in ('model.py','adapter.py','derive.py','prepare.py','run_case.py','test_source.py','PROTOCOL.md','tests-v1/result.json')},
        reference_read_by_candidate=False,native_execution=False,native_prediction=False,
        recurrence_policy='Preserved P1 inner recurrence; ordinary CSR Krylov Hp; only checkpoint Hq overridden',
        model_scope='Owner-first, nearest-origin FIFO in each train, two fixed complete side-priority interleaves; fixed north own-chunk branch. No native scheduling, optimizer fusion or convergence prediction.',
        arithmetic_assumption='Every modeled FP32 intermediate finite normal or zero; no fallback; products rounded separately',
        output_root='cases',independent_saved_output_audit_required=True,
        comparison='Matched naive versus Neumaier checkpoint arithmetic; no assumption that ordinary convergence fails',
        owner_policy=dict(owner_column='(row % 120) // 3',own_first=True,east_origin_order='c+1,c+2,...,39',west_origin_order='c-1,c-2,...,0',
            interleaves=['own,east_origins,west_origins','own,west_origins,east_origins'],absent_row_blocks_skipped=True))
    with (HERE/'plan.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(plan,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n')
    print(json.dumps(dict(status='PASS_FOUR_OWNER_FIRST_CASES_FROZEN_ONLY',plan=identity(read(HERE/'plan.json')),source_cases_run=0,network_connections=0),indent=2))

if __name__=='__main__':prepare()
