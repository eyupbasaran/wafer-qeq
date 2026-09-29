"""One ABI29 cold CHO105 entry; reuse authenticated process supervision."""
import hashlib
from pathlib import Path

_BASE=Path(__file__).resolve().parents[2]/'continuation_research_20260926/sdk_bridge_runtime_tools_v1/remote_runtime.py'
_PIN='3795a9f6d405dd896b5d606c55c4f831a716b3b0f75c0333d15ba0961782fa0d'

def adapted_source():
    raw=_BASE.read_bytes()
    if _BASE.is_symlink() or hashlib.sha256(raw).hexdigest()!=_PIN:raise ValueError('Qualified remote supervisor changed')
    source=raw.decode()
    edits=[
       ('Frozen SDK-only 3600 second runtime bound','Frozen CHO105 3600 second simulator bound'),
       ('simlog_limit_bytes=1048576)','simlog_limit_bytes=1048576,retrieval_seconds=240,acknowledgement_seconds=120,whole_operation_seconds=4380)'),
       ('H_applications_max=2, input_H2D_max=2, geometry=[40,25]','H_applications_max=400, input_H2D_max=1, geometry=[5,7]'),
       ('full_solver_executed=False','full_solver_requested=True, scientific_acceptance_proven=False'),
       ("manifest['schema'] == 'sdk-bridge3000-runtime-v1'","manifest['schema'] == 'cho105-resident-runtime-v1'"),
       ('dict(nrows=3000,ncols=3000,pcols=40,prows=25,max_local_nnz=1380,max_local_nnz_cols=75,max_local_nnz_rows=120,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=120)',
        'dict(nrows=105,ncols=105,pcols=5,prows=7,max_local_nnz=294,max_local_nnz_cols=21,max_local_nnz_rows=15,local_vec_sz=3,local_out_vec_sz=3,y_pad_start_row_idx=15)'),
       ("manifest['H_applications_max'] == 2","manifest['H_applications_max'] == 400"),
       ("manifest['input_H2D_max'] == 2","manifest['input_H2D_max'] == 1"),
       ('fabric_width=47,offset_x=4,offset_y=1','fabric_width=12,offset_x=4,offset_y=1'),
       ("status='PASS_SDK_BRIDGE3000_TWO_H_READBACK_ONLY'","status='PASS_CHO105_RESIDENT_READBACK_ONLY'"),
    ]
    for old,new in edits:
        if source.count(old)!=1:raise ValueError('Unique remote adaptation '+old)
        source=source.replace(old,new,1)
    begin=source.index('def verify_session(');end=source.index('\ndef main():',begin)
    source=source[:begin]+source[end:]
    return source.split("\nif __name__ == '__main__':",1)[0]

# During local author/testing imports the qualified source exists. Preparation
# packages the self-contained expanded source, never this path-dependent wrapper.
exec(compile(adapted_source(),str(Path(__file__))+'::CHO105-supervisor','exec'),globals())

def verify_session(value,contract_path=None,admission_path=None):
    path=ROOT/'contract.py' if contract_path is None else Path(contract_path)
    proof=module('provenance')
    need(path.is_file() and not path.is_symlink() and ident(path.read_bytes())==proof.HARNESS_PINS['contract.py'],'Exact portable session contract')
    need(value['status']=='PASS_CHO105_RESIDENT_READBACK_ABI29_ONLY' and value['arm']=='sdk','ABI29 readback-only host status')
    need(value['error'] is None and value['stop_error'] is None and value['sdk_stop_returned'] is True and
         value['readback_complete'] is True,'Clean returned SDK lifecycle')
    counts=dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=83,stops=1)
    need(value['counters']==counts and all(type(x) is int for x in value['counters'].values()),'Exact83-read session census')
    need(type(value['runtime_sessions_requested']) is int and value['runtime_sessions_requested']==1,'One runtime session')
    need(type(value['H_applications_cap']) is int and value['H_applications_cap']==400,'Exact compiled H cap')
    for key in ('compiler_invocations','expected_output_h2d','matrix_h2d'):need(type(value[key]) is int and value[key]==0,'Forbidden operation '+key)
    for key in ('automatic_retry','native_execution_proven','performance_claimed','full_solver_qualified','numerical_acceptance','unread_static_tail_bytes_observed'):
        need(value[key] is False,'Evidence limitation '+key)
    for key in ('input_h2d_only','external_native_custody_required','independent_terminal_numerical_clock_audit_required',
                'full_runtime_matrix_persistence_verified','all_dynamic_initial_terminal_words_preserved'):
        need(value[key] is True,'Required custody property '+key)
    need(value['readback_protocol']=='cho105_abi29_all_dynamic_full_static_initial_final_v1','Exact full-static readback protocol')
    proof.check_admission(value['provenance'])
    ap=ROOT/'admission.json' if admission_path is None else Path(admission_path)
    need(ap.is_file() and not ap.is_symlink() and value['provenance']==json.loads(ap.read_bytes()),'Exact actual admission returned')
    return counts

if __name__=='__main__':raise SystemExit(main())
