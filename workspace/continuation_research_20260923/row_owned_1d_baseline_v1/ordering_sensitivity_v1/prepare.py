"""Freeze two coordinate permutations and six cold cases before any scientific run."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import derive

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'arithmetic_generality_design_v1'
PARENT_PREP_SHA='cc7d553d37471fe068807ebfb9c652bad6389178f547a83aaa3aca4d983df614'
PARENT_PLAN_SHA='5095b164039e62b13dbbdd34ae2f719c74065251f73162107c607fe870043dd8'
PARENT_AUDIT_SHA='a484b510ccfa77f2ed584740b20110bd2d7ae64504c091e167d54872efb90aec'
PARENT_RESULT_SHA='5e8a6126d78746c67fc839000d5ca24a029619223984c007ecab3e4b5fdbec7d'
LABELS=('ordinary','pairwise','neumaier')
ORDERS=('identity','seed1')
POLICIES={'ordinary':('naive_all','naive','increasing_column'),
    'pairwise':('naive_hp_pairwise_hq','pairwise','purpose_specific'),
    'neumaier':('naive_hp_neumaier_hq','neumaier','increasing_column')}
CASES=tuple(dict(case_id=f'frame-998-{order}-{label}',frame=998,ordering_label=order,
    checkpoint_label=label,arm=POLICIES[label][0],mode='all_products',krylov_arm='naive',
    checkpoint_arm=POLICIES[label][1],accumulation_order=POLICIES[label][2],owner_merge=False)
    for order in ORDERS for label in LABELS)
FILES=('derive.py','prepare.py','run_case.py','run_batch.py','adapter.py','test_control.py',
    'audit_saved.py','test_audit_saved.py','PROTOCOL.md')
need=derive.need


def identity(path):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=128*1024**2,'Bounded regular artifact')
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):return json.loads(Path(path).read_bytes())


def pin(path,sha=None):
    value=identity(path);need(sha is None or value['sha256']==sha,'Pinned parent/source '+str(path))
    return dict(path=str(Path(path).resolve()),**value)


def parent_prepare():
    need(identity(PARENT/'prepare.py')['sha256']==PARENT_PREP_SHA,'Exact qualified cohort preparation')
    spec=importlib.util.spec_from_file_location('ordering_qualified_parent_prepare',PARENT/'prepare.py')
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def permutation(n,label):
    import numpy as np
    need(type(n) is int and n>0 and label in ORDERS,'Fixed positive-size ordering')
    p=np.arange(n,dtype=np.int64) if label=='identity' else np.random.Generator(np.random.PCG64(1)).permutation(n).astype(np.int64)
    inverse=np.empty(n,dtype=np.int64);inverse[p]=np.arange(n,dtype=np.int64)
    need(np.array_equal(inverse[p],np.arange(n)),'Exact new-to-old inverse')
    return p,inverse


def permutation_payload(n,label):
    import numpy as np
    p,inverse=permutation(n,label);stream=io.BytesIO()
    np.savez_compressed(stream,new_to_old=p,old_to_new=inverse)
    raw=stream.getvalue()
    return raw,dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        new_to_old_bits_sha256=hashlib.sha256(p.astype('<i8',copy=False).tobytes()).hexdigest(),
        old_to_new_bits_sha256=hashlib.sha256(inverse.astype('<i8',copy=False).tobytes()).hexdigest())


def input_bindings():
    need(identity(PARENT/'plan.json')['sha256']==PARENT_PLAN_SHA
         and identity(PARENT/'audit-inputs.json')['sha256']==PARENT_AUDIT_SHA,'Frozen original arithmetic cohort')
    old=read(PARENT/'plan.json');parent=parent_prepare();frames,audit=parent.input_bindings()
    frame=frames['998'];need(frame==old['frames']['998'],'Exact original frame998 problem')
    need(identity(PARENT/'audit-result-v1.json')['sha256']==PARENT_RESULT_SHA,'Qualified retained seed0 outcomes')
    saved=read(PARENT/'audit-result-v1.json')
    # Preserve all three original seed0 outcomes, including the ordinary capped outcome.
    retained={}
    for label in LABELS:
        case_id='frame-998-'+label
        directory=PARENT/'cases'/case_id
        matches=[case for case in saved['cases'] if case['case_id']==case_id]
        need(len(matches)==1,'Unique canonical retained seed0 outcome')
        canonical=matches[0]
        for name in ('intent.json','result.json','vectors.npz'):
            need(identity(directory/name)==canonical['source_case_files'][name],'Retained seed0 artifact matches canonical audit '+name)
        capture=PARENT/('capture-'+case_id+'-v1')
        for name in ('intent.json','result.json','stdout.txt','stderr.txt'):
            need(identity(capture/name)==canonical['watchdog_files'][name],'Retained seed0 watchdog matches canonical audit '+name)
        retained[label]=dict(case_id=case_id,intent=pin(directory/'intent.json'),
            result=pin(directory/'result.json'),vectors=pin(directory/'vectors.npz'),capture=pin(capture/'result.json'))
    separate=dict(schema='ordering-sensitivity-audit-inputs-v1',solver_may_read=False,
        frames={'998':audit['frames']['998']},source_preparation=audit['source_preparation'],
        retained_seed0_case_results=retained,retained_seed0_audit=pin(PARENT/'audit-result-v1.json',PARENT_RESULT_SHA),
        source_audit_inputs=pin(PARENT/'audit-inputs.json',PARENT_AUDIT_SHA))
    return frame,separate,old


def prospective():
    import numpy as np
    frame,_,old=input_bindings()
    for name in derive.PINS:need((HERE/name).read_bytes()==derive.source(name),'Exact source derivative '+name)
    orderings={}
    for label in ORDERS:
        _,value=permutation_payload(3000,label)
        inputs=dict(frame['inputs']);inputs['permutation.npz']=dict(path=str((HERE/'permutations-v1'/(label+'.npz')).resolve()),
            bytes=value['bytes'],sha256=value['sha256'])
        orderings[label]=dict(frame=998,n=3000,nnz=frame['nnz'],ordering_label=label,
            seed=None if label=='identity' else 1,inputs=inputs,permutation_bits={k:v for k,v in value.items() if k.endswith('_bits_sha256')})
    return dict(schema='frame998-ordering-sensitivity-P2-v1',frame=998,n=3000,frames={'998':frame},
        orderings=orderings,ordering_order=list(ORDERS),cases=list(CASES),case_order=[c['case_id'] for c in CASES],
        checkpoint_policies=list(LABELS),scientific_attempts_total=6,scientific_attempts_per_case=1,automatic_retry=False,
        online_eta=1e-6,parent_online_eta=5e-7,offline_eta=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        maxiter=200,period=16,outer_seconds=120,cooperative_seconds=110,batch_seconds=720,cold_start=True,
        initial_passes=2,inner_search_passes=2,inner_residual_passes=2,checkpoint_charge_passes=2,checkpoint_gradient_passes=2,
        all_product_grouping=dict(width=1,column_band=3000,local_reverse=False,owner_merge=False),
        permutation_generator=dict(numpy=np.__version__,bitgenerator='PCG64',seed=1,meaning='new_to_old',identity_first=True),
        coordinate_order='H[p,:][:,p] sorted CSR; chi/B/w[p]; endpoint q[inverse] in original coordinates',
        arithmetic_assumption=old['arithmetic_assumption'],model_scope='Reordered same frame998 problem; CPU floating-point association sensitivity, not new chemistry or native prediction',
        reference_free_control_flow=True,independent_saved_output_audit_required=True,
        core_modules=old['core_modules'],dependencies=old['dependencies'],
        local_files={name:identity(HERE/name) for name in FILES},
        source_cohort_plan_sha256=PARENT_PLAN_SHA,seed0_cases_rerun=False,
        stop_policy_sensitivity=True,original_online_policy_qualified=False,old_traces_reused_as_counterfactual=False,
        native_execution=False,performance_claimed=False)


def prepare():
    for name in ('permutations-v1','plan.json','audit-inputs.json','cases','batch-v1'):
        need(not(HERE/name).exists(),'Exclusive preparation; no overwrite')
    need(not list(HERE.glob('capture-frame-*-v1')),'No previous ordering attempt')
    for name in ('tests-v1','audit-tests-v2'):
        record=read(HERE/name/'result.json');need(record['passed'] is True and record['known_terminated'] is True
            and record['returncode']==0 and record['failure'] is None,'Bounded source/audit tests passed')
    plan=prospective();_,audit,_=input_bindings()
    payloads={name:permutation_payload(3000,name)[0] for name in ORDERS}
    for label,raw in payloads.items():
        record=plan['orderings'][label]['inputs']['permutation.npz']
        need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())=={k:record[k] for k in ('bytes','sha256')},'Deterministic permutation archive')
    (HERE/'permutations-v1').mkdir()
    for label,raw in payloads.items():
        with (HERE/'permutations-v1'/(label+'.npz')).open('xb') as stream:stream.write(raw)
    for name,value in [('audit-inputs.json',audit),('plan.json',plan)]:
        with (HERE/name).open('x',encoding='utf8') as stream:json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False)
    print(json.dumps(dict(status='PASS_FIXED_SIX_ORDERING_CASES_FROZEN_ONLY',plan=identity(HERE/'plan.json'),
        audit_inputs=identity(HERE/'audit-inputs.json'),scientific_cases_run=0),indent=2))


if __name__=='__main__':prepare()
