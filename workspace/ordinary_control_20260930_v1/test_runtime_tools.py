"""No-network mutation tests against the actual prepared ABI32 custody payload."""
import ast,copy,hashlib,importlib.util,json
from datetime import datetime,timezone
from pathlib import Path
from unittest.mock import patch
H=Path(__file__).resolve().parent
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def ident(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def save(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,indent=2,allow_nan=False)
def main():
    out=H/'runtime-tests-v2';out.mkdir();groups=[]
    def negative(fn,label):
        try:fn()
        except (ValueError,KeyError,AssertionError):groups.append(label);return
        raise AssertionError('Mutation accepted: '+label)
    d=load(H/'runtime-tools-v1/adapter.py','ordinary_test_custody');p=d.p
    checked=d.prepared(H/'runtime-v1');m=checked['manifest'];root=H/'runtime-v1/payload'
    assert len(m['files'])==82 and checked['provenance']['abi']==32
    groups.append('actual_closed82_inputs_plus_manifest_and_all_source_build_receipt_ACK_joins')
    assert d.bounds(3600)==dict(runtime_seconds=3600,runner_seconds=3780,outer_seconds=3840,publication_margin_seconds=180,
        trace_limit_bytes=16777216,hostlog_limit_bytes=16777216,simlog_limit_bytes=1048576,retrieval_seconds=240,acknowledgement_seconds=120,whole_operation_seconds=4800)
    assert d.DEADLINE==1790744400
    groups.append('frozen4800_custody_and_absolute_window')
    for v in (True,False,3599,3601,5400,3600.0,'3600',None):negative(lambda v=v:d.bounds(v),'bad_runtime_cap_'+repr(v))
    binding_raw=(H/'binding-v1/binding.json').read_bytes();sha=ident(binding_raw)['sha256'];b=p.check_binding(binding_raw,sha)
    a=json.loads((H/'admission-v1/admission.json').read_bytes())
    for name,k,value in [('ABI','abi',30),('policy','accumulation_policy',1),('boolean','accumulation_policy',True),('reserve','max_low_memory_end',48129),
            ('receipt','compile_receipt_sha256','9'*64),('ACK','compile_ack_sha256','9'*64),('source','source_manifest_sha256','9'*64),
            ('matrix','matrix_archive_sha256','9'*64),('input','input_archive_sha256','9'*64),('notreceived','compile_ack_verified',False)]:
        bad=copy.deepcopy(a);bad[k]=value;negative(lambda bad=bad:p.check_admission(bad,2,b),'admission_'+name)
    static=json.loads((H/'static-audit-v1/result.json').read_bytes());source=json.loads((H/'source-review-v1/result.json').read_bytes())
    for k,value in [('stored_compute_images',34),('initialized_matrix_objects',314),('all_initializers_verified',False),('arith_status_objects',34),('all_arith_status_initializers_zero',False)]:
        bad=copy.deepcopy(static);bad[k]=value;negative(lambda bad=bad:p.check_source_static_proofs(a,bad,source,2),'static_'+k)
    bad=copy.deepcopy(source);bad['status']='PASS_INDEPENDENT_SOURCE_ONLY'
    negative(lambda:p.check_source_static_proofs(a,static,bad,2),'reject_wrong_independent_source_claim')
    for key in ('binding_sha256','compile_receipt_sha256'):
        bad=copy.deepcopy(m);bad[key]='9'*64;negative(lambda bad=bad:p.validate(root,bad),'package_'+key)
    bad=copy.deepcopy(m);bad['files'].pop('build/out.json');negative(lambda:p.validate(root,bad),'package_missing_build')
    bad=copy.deepcopy(m);bad['files']['oracle.npz']=dict(bytes=1,sha256='0'*64);negative(lambda:p.validate(root,bad),'package_oracle_extra')
    for path in ('../oracle.npz','/tmp/q.npz','a\\b','C:/q','a/../b','.'):
        negative(lambda path=path:p.safe(path),'unsafe_path_'+path)
    negative(lambda:p.check_binding(binding_raw,'9'*64),'wrong_external_binding')
    r=load(H/'runtime-tools-v1/remote_runtime.py','ordinary_test_remote')
    session=json.loads((H/'audit-tests-v2/SYNTHETIC-ordinary/SYNTHETIC-capture/result.json').read_bytes())
    session['provenance']=a
    kwargs=dict(contract_path=root/'contract.py',admission_path=root/'admission.json',binding_path=root/'prelaunch-binding.json',binding_sha=sha)
    assert r.verify_session(session,2,**kwargs)==dict(constructors=1,loads=1,runs=1,h2d=1,launches=1,d2h=85,stops=1)
    groups.append('exact_SDK85_read_semantic_session_gate_synthetic_only')
    for key in session['counters']:
        bad=copy.deepcopy(session);bad['counters'][key]+=1;negative(lambda bad=bad:r.verify_session(bad,2,**kwargs),'session_counter_'+key)
    for key in ('automatic_retry','native_execution_proven','performance_claimed','full_solver_qualified','numerical_acceptance','unread_static_tail_bytes_observed'):
        bad=copy.deepcopy(session);bad[key]=True;negative(lambda bad=bad:r.verify_session(bad,2,**kwargs),'session_limit_'+key)
    for key in ('sdk_stop_returned','readback_complete','full_runtime_matrix_persistence_verified','all_dynamic_initial_terminal_words_preserved'):
        bad=copy.deepcopy(session);bad[key]=False;negative(lambda bad=bad:r.verify_session(bad,2,**kwargs),'session_required_'+key)
    bootstrap=d.bootstrap_source()
    for text in ('signal.alarm(170)','signal.alarm(0)','signal.alarm(120)',"min(manifest['bounds']['publication_margin_seconds'],remaining)",
        "time.time()+manifest['bounds']['whole_operation_seconds']+1800<manifest['deadline_epoch']",'Owned cleanup exceeded 120 seconds; custody unresolved',
        "co['start_ticks']","co['pgid']","'Pinned owned cleanup'"):
        assert text in bootstrap,text
    assert d.acknowledgement_source(m,'9'*64).startswith('import signal\nsignal.alarm(110)\n')
    assert d.collector_source(m,True).startswith('import signal\nsignal.alarm(230)\n')
    compile(bootstrap,'tested-bootstrap','exec');groups.append('bounded_prelaunch_cleanup_publication_collection_ACK_sources')
    for node in ast.walk(ast.parse((H/'runtime-tools-v1/remote_runtime.py').read_bytes())):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            names=[n.name for n in node.names] if isinstance(node,ast.Import) else [node.module]
            assert not any(n and ('cerebras' in n or n=='numpy') for n in names)
    groups.append('outer_supervisor_stdlib_only_no_numerical_oracle')
    review=json.loads((H/'binding-v1/review.json').read_bytes())
    for name,pin in review['files'].items():assert ident((H/name).read_bytes())==pin,name
    result=dict(status='PASS_ABI32_RUNTIME_CUSTODY_MUTATION_TESTS',created_utc=datetime.now(timezone.utc).isoformat(),groups=groups,count=len(groups),
        prepared_input_files=82,package_files_including_manifest=83,source_review_same_author=True,native_execution=False,network_used=False,solver_executed=False,
        synthetic_outputs_not_native_evidence=True,test_source=ident(Path(__file__).read_bytes()),binding_sha256=sha,
        prepared_package=checked['package'],prepared_bootstrap=checked['bootstrap'],adapter=checked['adapter'],fixed_total_bound_seconds=6600)
    save(out/'result.json',result);print(json.dumps(result,indent=2))
if __name__=='__main__':
    with patch('subprocess.Popen',side_effect=AssertionError('NO PROCESS')),patch('socket.socket',side_effect=AssertionError('NO NETWORK')):main()
