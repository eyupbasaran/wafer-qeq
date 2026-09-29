"""Source-only ABI30 outer runner; parent supervision remains unchanged."""
import hashlib
import importlib.util
from pathlib import Path

_PARENT=Path(__file__).resolve().parents[1]/'cho105_runtime_tools_v1/remote_runtime.py'
_PARENT_SHA='874ee0370d3badb131df84c948c9ed807c95634d24b96128bd176ca82d61325a'

def adapted_source():
    raw=_PARENT.read_bytes()
    if _PARENT.is_symlink() or hashlib.sha256(raw).hexdigest()!=_PARENT_SHA:raise ValueError('Qualified CHO105 supervisor changed')
    spec=importlib.util.spec_from_file_location('selective_parent_supervisor_source',_PARENT)
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    source=parent.adapted_source()
    edits=[
      ('whole_operation_seconds=4380','whole_operation_seconds=4800'),
      ("manifest['schema'] == 'cho105-resident-runtime-v1'","manifest['schema'] == 'cho105-selective-runtime-v1'"),
      ('local_out_vec_sz=3,y_pad_start_row_idx=15)',"local_out_vec_sz=3,y_pad_start_row_idx=15,accumulation_policy=manifest['accumulation_policy'])"),
      ("BOUNDS=bounds(manifest['bounds']['runtime_seconds'])","need(type(manifest['accumulation_policy']) is int and manifest['accumulation_policy'] in (0,1),'Explicit runtime policy')\n        result['accumulation_policy']=manifest['accumulation_policy']\n        BOUNDS=bounds(manifest['bounds']['runtime_seconds'])"),
      ("'--arm',manifest['arm']]","'--arm',manifest['arm'],'--accumulation-policy',str(manifest['accumulation_policy'])]"),
      ('verify_session(driver)',"verify_session(driver,manifest['accumulation_policy'],binding_sha=manifest['binding_sha256'])"),
      ("status='PASS_CHO105_RESIDENT_READBACK_ONLY'","status='PASS_CHO105_SELECTIVE_READBACK_ONLY'"),
    ]
    for old,new in edits:
        if source.count(old)!=1:raise ValueError('Unique selective runtime adaptation '+old)
        source=source.replace(old,new,1)
    return source

exec(compile(adapted_source(),str(Path(__file__))+'::qualified-selective-supervisor','exec'),globals())

def verify_session(value,expected_policy,contract_path=None,admission_path=None,binding_path=None,binding_sha=None):
    path=ROOT/'contract.py' if contract_path is None else Path(contract_path)
    proof=module('provenance');expected_policy=proof.policy(expected_policy)
    need(path.is_file() and not path.is_symlink() and ident(path.read_bytes())==proof.HARNESS_PINS['contract.py'],'Exact portable session contract')
    need(value['status']=='PASS_CHO105_SELECTIVE_READBACK_ABI30_ONLY' and value['arm']=='sdk' and
         proof.policy(value['accumulation_policy'])==expected_policy,'ABI30 expected-policy readback status')
    need(value['error'] is None and value['stop_error'] is None and value['sdk_stop_returned'] is True and
         value['readback_complete'] is True,'Clean returned SDK lifecycle')
    counts=dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=85,stops=1)
    need(value['counters']==counts and all(type(x) is int for x in value['counters'].values()),'Exact85-read session census')
    need(type(value['runtime_sessions_requested']) is int and value['runtime_sessions_requested']==1,'One runtime session')
    need(type(value['H_applications_cap']) is int and value['H_applications_cap']==400,'Exact compiled H cap')
    for key in ('compiler_invocations','expected_output_h2d','matrix_h2d'):need(type(value[key]) is int and value[key]==0,'Forbidden operation '+key)
    for key in ('automatic_retry','native_execution_proven','performance_claimed','full_solver_qualified','numerical_acceptance','unread_static_tail_bytes_observed'):
        need(value[key] is False,'Evidence limitation '+key)
    for key in ('input_h2d_only','external_native_custody_required','independent_terminal_numerical_clock_audit_required',
                'full_runtime_matrix_persistence_verified','all_dynamic_initial_terminal_words_preserved'):
        need(value[key] is True,'Required custody property '+key)
    need(value['readback_protocol']=='cho105_abi30_policy_all_dynamic_full_static_initial_final_v1','Exact full-static policy readback protocol')
    bp=ROOT/'prelaunch-binding.json' if binding_path is None else Path(binding_path)
    need(bp.is_file() and not bp.is_symlink(),'Exact packaged binding file')
    binding=proof.check_binding(bp.read_bytes(),binding_sha)
    proof.check_admission(value['provenance'],expected_policy,binding)
    ap=ROOT/'admission.json' if admission_path is None else Path(admission_path)
    need(ap.is_file() and not ap.is_symlink(),'Regular admission')
    raw=ap.read_bytes()
    need(ident(raw)['sha256']==binding['policies'][str(expected_policy)]['admission_sha256'] and
         value['provenance']==json.loads(raw),'Exact bound actual admission returned')
    return counts

if __name__=='__main__':raise SystemExit(main())
