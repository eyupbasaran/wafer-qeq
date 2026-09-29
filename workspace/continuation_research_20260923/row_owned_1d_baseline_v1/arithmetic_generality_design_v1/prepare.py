"""Prospective twelve-case preparation; no-clobber freeze only after root review."""
import hashlib
import importlib.util
import json
from pathlib import Path
import derive

HERE=Path(__file__).resolve().parent
WORK=HERE.parents[2]
PRIOR=WORK/'continuation_research_20260923/single_pass_cohort_v1'
PRIOR_PLAN_SHA='361bf22d1c1d582cc51126feb819ad404b20ce2ccae33d8f2630309a8b737198'
PRIOR_AUDIT_INPUT_SHA='ff5489e995320ce37664fb55ac62dfb7cac6a8fdcf0a68ff0b749d2ea2c99c4f'
PRIOR_PREP_SHA='ed2ed3c6a9245fbcf91fe6fe91bf9361de257835061c1feb25ec4f1f0edb17dd'
CPU=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
FRAMES=(998,1004,1010,1016)
LABELS=('ordinary','pairwise','neumaier')
POLICIES={'ordinary':('naive_all','naive','increasing_column'),
          'pairwise':('naive_hp_pairwise_hq','pairwise','purpose_specific'),
          'neumaier':('naive_hp_neumaier_hq','neumaier','increasing_column')}
CASES=tuple(dict(case_id=f'frame-{f}-{label}',frame=f,checkpoint_label=label,arm=POLICIES[label][0],
    mode='all_products',krylov_arm='naive',checkpoint_arm=POLICIES[label][1],accumulation_order=POLICIES[label][2],owner_merge=False)
    for f in FRAMES for label in LABELS)
CORE_PINS={'core.py':'b809648c7b8f53dd1e1be172478243d6e296e0b236bbb5768046212932c37e6f',
    'blocked_model.py':'743b7ceb692ad9705dd3108a663a3f3125a1bf845e6707bade36eb6b9ce25144',
    'kahan_model.py':'a6d7c36e15cd46718dd8100aee9f692f97d032c291bc9bfe7e9859fdac90b0bc'}
DEPENDENCIES={
    'fp32_primitives':(WORK/'continuation_research_20260923/parallel_checkpoint_screen_v1/compensation_local_v1/model.py','a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'),
    'fullrow_model':(HERE.parent/'fullrow_solver_screen_v1/model.py','9d7afb5a1767edc926b191d091df96dffde499dc7475bb201db6313e55ef179b'),
    'pairwise_model':(HERE.parent/'pairwise_checkpoint_host_v1/model.py','a7a0205fcd0038b7826d13fd8b9789684f7126a7d8e54cd7cbdf66e87cf50c08'),
    'ordinary_neumaier_adapter':(HERE.parent/'selective_stop_policy_v1/adapter.py','0d28e0ebe67d3e040930c597d5fd678571a5d94ea40996753d6eb08cf243dce3'),
    'pairwise_adapter':(HERE.parent/'pairwise_stop_policy_v1/adapter.py','fd0b8daf44bb42f34b00a6f494d5f6bd6ca695c99992f8c2f69f0063b301f39a'),
    'outer_watchdog':(WORK/'continuation_research_20260910/r1_1000_qeq_v1/local_once.py','ba3bacba7da9ca563376d4fa24f4d67fb0782a1f9932c20e55198ba32f2734a4')}
FILES=('derive.py','adapter.py','prepare.py','run_case.py','run_batch.py','test_control.py','audit_saved.py','test_audit_saved.py','PROTOCOL.md','PROPOSAL.md')
need=derive.need


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Bounded regular file')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):return json.loads(Path(path).read_bytes())


def pin(path,sha=None):
    record=identity(path);need(sha is None or record['sha256']==sha,'Exact source/input pin '+str(path))
    return dict(path=str(Path(path).resolve()),**record)


def input_bindings():
    need(identity(PRIOR/'plan.json')['sha256']==PRIOR_PLAN_SHA and identity(PRIOR/'audit-inputs.json')['sha256']==PRIOR_AUDIT_INPUT_SHA,'Exact previous fixed cohort contracts')
    prior=read(PRIOR/'plan.json');audit=read(PRIOR/'audit-inputs.json');frames={}
    for frame in FRAMES:
        case=next(c for c in prior['cases'] if c['frame']==frame and c['variant']=='baseline')
        need(case['n']==3000 and set(case['inputs'])=={'h32_csr.npz','solver-inputs.npz','permutation.npz'},'Closed qualified frame input')
        refs=audit['frames'][str(frame)]
        for rec in list(case['inputs'].values())+list(refs.values()):need(identity(rec['path'])=={k:rec[k] for k in ('bytes','sha256')},'Preserved frame/reference bytes')
        prep=read(refs['preparation_result']['path'])
        need(prep['status']=='PASS_REPRESENTED_H32_REFERENCE' and prep['timestep']==frame and not prep['failed_gates']
            and prep['geometry']['n']==3000 and prep['geometry']['nnz']==case['nnz'],'Qualified represented frame')
        for rel,rec in [('solver-only/h32_csr.npz',case['inputs']['h32_csr.npz']),('solver-only/solver-inputs.npz',case['inputs']['solver-inputs.npz']),('reference/reference-vectors.npz',refs['reference_vectors'])]:
            need(prep['outputs'][rel]=={k:rec[k] for k in ('bytes','sha256')},'Qualified output binding '+rel)
        frames[str(frame)]=dict(frame=frame,n=3000,nnz=case['nnz'],inputs=case['inputs'])
    need(set(audit['frames'])==set(map(str,FRAMES)) and audit['solver_may_read'] is False,'Separate audit-only references')
    need(identity(audit['source_preparation']['path'])=={k:audit['source_preparation'][k] for k in ('bytes','sha256')},'Original complete temporal preparation')
    return frames,audit


def prospective():
    frames,_=input_bindings();need((HERE/'run_case.py').read_bytes()==derive.source(),'Exact reviewed runner derivative')
    return dict(schema='temporal-fullrow-P2-arithmetic-online1e6-v1',n=3000,frames_order=list(FRAMES),frames=frames,
        cases=list(CASES),case_order=[c['case_id'] for c in CASES],checkpoint_policies=list(LABELS),
        scientific_attempts_total=12,scientific_attempts_per_case=1,automatic_retry=False,
        online_eta=1e-6,parent_online_eta=5e-7,offline_eta=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        maxiter=200,period=16,outer_seconds=120,cooperative_seconds=110,batch_seconds=1440,
        cold_start=True,initial_passes=2,inner_search_passes=2,inner_residual_passes=2,checkpoint_charge_passes=2,checkpoint_gradient_passes=2,
        all_product_grouping=dict(width=1,column_band=3000,local_reverse=False,owner_merge=False),
        arithmetic_assumption='Finite normal or zero FP32 intermediates; no fallback; separately rounded products',
        coordinate_order='seed0 H[p,:][:,p] sorted CSR; chi/B/w[p]',
        model_scope='Four previously used correlated temporal matrices, fixed cold P2 arithmetic comparison; not held-out/native/general chemistry validation',
        reference_free_control_flow=True,independent_saved_output_audit_required=True,
        core_modules={n:pin(CPU/'code'/n,sha) for n,sha in CORE_PINS.items()},
        dependencies={n:pin(path,sha) for n,(path,sha) in DEPENDENCIES.items()},
        local_files={n:identity(HERE/n) for n in FILES},
        source_cohort_plan=pin(PRIOR/'plan.json',PRIOR_PLAN_SHA),source_audit_inputs=pin(PRIOR/'audit-inputs.json',PRIOR_AUDIT_INPUT_SHA),
        stop_policy_sensitivity=True,original_online_policy_qualified=False,old_traces_reused_as_counterfactual=False,
        frame997_rerun=False,native_execution=False,performance_claimed=False)


def prepare():
    for name in ('plan.json','audit-inputs.json','cases','batch-v1'):
        need(not(HERE/name).exists(),'Fresh production preparation, no overwrite')
    need(not list(HERE.glob('capture-frame-*-v1')),'No previous cohort attempts')
    for name in ('tests-v3','audit-tests-v2'):
        test=read(HERE/name/'result.json');need(test['passed'] is True and test['known_terminated'] is True
            and test['returncode']==0 and test['failure'] is None,'Bounded source/audit tests passed')
    plan=prospective();_,audit=input_bindings()
    for name,value in [('audit-inputs.json',audit),('plan.json',plan)]:
        with (HERE/name).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_FIXED_TWELVE_CASES_FROZEN_ONLY',plan=identity(HERE/'plan.json'),
        audit_inputs=identity(HERE/'audit-inputs.json'),source_cases_run=0),indent=2))


if __name__=='__main__':prepare()
