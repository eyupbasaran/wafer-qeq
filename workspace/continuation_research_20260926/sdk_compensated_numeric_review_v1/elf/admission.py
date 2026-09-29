"""Assemble SDK runtime admission only from actual compile, replay and ACK.

No SDK/network/execution. One exclusive output JSON; no synthetic actual ACK.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
OLD_TESTS=HERE.parents[1]/'sdk_bridge_elf_audit_v1'
AUDIT_SHA='e38cac74fe40a17059cd66ad31f5a375015962823245d1ccb131e051fc1dc0de'
TESTS_SHA='569f8355a77def28700b4ef9a962b6f51356c342753811971a24f765d1992738'
TEST_SOURCE_PINS={
    'test_audit.py':'22a2eab93dae667093d9c60b1f1ddd8db0c8fd565ec3238b0baba011902c9541',
    'test_admission.py':'a0ab9da5e8554de4919451b31f29a2087a52c974e85d86b7ab4cef49b0d98fa9',
    'run_tests.py':'26f7e25e70ca8396c782903c8cd2a304467d4a68e8f540f1368c5af820ac5ebd',
}
FIXTURE_SHA='91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5'
INPUT_SHA='b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880'
PROOF_SCOPE='authenticated-source-replay-not-direct-ELF-plan-proof'
NEW_TEST_SOURCE_SHA='c3ab8bb9e8a521a67d7f382920e4469704ca1098b46c301eabc18186f2a19a86'


def load_audit():
    import hashlib
    path=HERE/'audit.py'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=AUDIT_SHA:raise ValueError('Pinned ELF audit source')
    spec=importlib.util.spec_from_file_location('admission_sdk_elf_audit',path)
    a=importlib.util.module_from_spec(spec);sys.modules[spec.name]=a;spec.loader.exec_module(a)
    return a


def verify_ack(a,c,ack_module,compile_root,manifest,receipt_sha,ack_sha,record):
    directory=compile_root/'acknowledgement-v1'
    ack_raw=record(directory/'result.json')
    a.need(a.ident(ack_raw)['sha256']==ack_sha,'Explicit actual ACK hash')
    value=json.loads(ack_raw)
    a.need(value==json.loads(record(directory/'stdout.txt')),'Exact captured ACK stdout')
    transport=json.loads(record(directory/'transport-result.json'))
    a.need(transport['returncode']==0 and transport['ssh_known_terminated'] is True and
           transport['ssh_processes_requested']==1 and transport['automatic_retry'] is False,
           'One successful terminal ACK transport')
    a.need(value['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and value['job']==manifest['job'] and
           value['receipt_sha256']==receipt_sha and value['all_jobs_received'] is True and
           value['remote_evidence_modified'] is False and value['shutdown_requested'] is False and
           value['deadline_uptime'] is None,'Actual exact receipt transition with VM kept on')
    code=('manifest='+repr(manifest)+'\nreceipt_sha='+repr(receipt_sha)+'\n'+ack_module.REMOTE).encode()
    a.need(record(directory/'remote-source.py')==code,'Authenticated actual ACK source')
    intent=json.loads(record(directory/'intent.json'))
    a.need(intent['command']==c.ssh('13.49.240.46') and intent['source']==a.ident(code) and
           intent['timeout_seconds']==120 and intent['automatic_retry'] is False and
           intent['ssh_processes_requested']==1,'Actual ACK source/transport intent join')
    return value


def assemble(compile_root,replay_path,replay_sha,receipt_sha,ack_sha,output):
    a=load_audit();compile_root=Path(compile_root).resolve();replay_path=Path(replay_path).resolve()
    output=Path(output).resolve()
    a.need(not output.exists() and output.parent.is_dir(),'Fresh exclusive admission output')
    for digest in (replay_sha,receipt_sha,ack_sha):a.need(re.fullmatch('[0-9a-f]{64}',digest or ''),'Explicit evidence hash')
    evidence={}
    def record(path):
        path=Path(path).resolve();data=a.raw(path);evidence[str(path)]=a.ident(data);return data
    adapter=a.module('admission_sdk_compile_adapter',a.ADAPTER,a.ADAPTER_SHA)
    c,ack_module=adapter.dependencies();preparation=adapter.prepared(c,compile_root)
    _,retrieval=ack_module.verify(compile_root)
    root=compile_root/'retrieval-v1/retrieved';package=preparation['manifest']
    receipt_raw=record(root/'retrieval-manifest.json');receipt=json.loads(receipt_raw)
    a.need(a.ident(receipt_raw)['sha256']==receipt_sha==retrieval['receipt_sha256'],'Exact actual compile receipt')
    a.need(a.inventory(root)=={**receipt['files'],'retrieval-manifest.json':a.ident(receipt_raw)},'Complete closed actual receipt tree')
    a.need(receipt['returncode']==retrieval['operation_returncode']==0 and receipt['job']==package['job'],'Successful compile receipt')
    verify_ack(a,c,ack_module,compile_root,package,receipt_sha,ack_sha,record)
    replay_raw=record(replay_path);a.need(a.ident(replay_raw)['sha256']==replay_sha,'Explicit replay result hash')
    replay=json.loads(replay_raw)
    a.need(replay['status']=='PASS_SDK_BRIDGE_COMPILED_MATRIX_AND_SOURCE_PLAN_ONLY' and
           replay['historical_regression'] is False and replay['new_bridge_build_qualified'] is True,
           'Actual bridge replay, never historical regression')
    a.need(replay['compile_receipt_sha256']==receipt_sha and replay['producer']==a.ident(record(HERE/'audit.py')),
           'Replay exact receipt and pinned producer')
    a.need(replay['compute_images']==1000 and replay['matrix_objects']==9000 and
           replay['matrix_bytes_checked']==8976000 and replay['logical_elements_checked']==3108000 and
           replay['source_plan_owners']==1000 and replay['direct_compiled_transpose_initializer_proof'] is False,
           'Complete matrix and source-only plan denominator')
    a.need(replay['runtime_placement_verified'] is False and replay['authoritative_paddr_coordinate_encoding_verified'] is False,
           'Placement claims remain explicitly unverified')
    for name,pin in replay['local_evidence'].items():
        a.need('/' not in name and '\\' not in name and name.endswith('.json'),'Direct replay evidence names')
        a.need(a.ident(record(replay_path.parent/name))==pin,'Exact replay artifact '+name)
    tests=record(OLD_TESTS/'tests-capture-v2/result.json')
    a.need(a.ident(tests)['sha256']==TESTS_SHA,'Pinned negative-test capture')
    test_result=json.loads(tests)
    a.need(test_result['passed'] is True and test_result['known_terminated'] is True and
           test_result['returncode']==0 and test_result['failure'] is None,'Successful bounded negative tests')
    for name,digest in TEST_SOURCE_PINS.items():
        a.need(a.ident(record(OLD_TESTS/name))['sha256']==digest,'Exact tested source '+name)
    new_tests_path=HERE.parent/'test_adapters.py'
    new_test_capture=HERE.parent/'adapter-tests-v1'
    new_test_identity=a.ident(record(new_tests_path))
    a.need(new_test_identity['sha256']==NEW_TEST_SOURCE_SHA,'Exact new adapter test source')
    test_capture=json.loads(record(new_test_capture/'result.json'))
    a.need(test_capture['passed'] is True and test_capture['known_terminated'] is True and
           test_capture['returncode']==0 and test_capture['failure'] is None,'New bounded adapter tests passed')
    new_report=json.loads(record(new_test_capture/'stdout.txt'))
    a.need(new_report==dict(status='PASS_LOCAL_COMPENSATED_ADAPTER_TESTS',
           audit=a.ident(record(HERE/'audit.py')),admission=a.ident(record(HERE/'admission.py')),
           tests=new_test_identity),'New adapter tests bind actual current producer bytes')
    record(new_test_capture/'stderr.txt');record(new_test_capture/'intent.json')
    init=a.module('admission_sdk_initializer',a.INIT,a.INIT_SHA)
    memory=a.module('admission_sdk_memory',a.MEM,a.MEM_SHA)
    parent,matrix_check=a.parent_and_matrix(init)
    candidate=a.candidate_join(root/'source',parent)
    candidate_raw=record(root/'candidate-manifest.json')
    a.need(a.ident(candidate_raw)['sha256']==package['candidate_manifest_sha256']==a.CANDIDATE_SHA,
           'Exact candidate receipt binding')
    a.need(replay['candidate_manifest']==a.ident(candidate_raw),'Exact replay candidate binding')
    storage,mem,plan,headroom=a.inspect(root/'build',root/'source',parent,init,memory)
    for name,value in [('matrix-replay.json',storage),('memory-replay.json',mem),
                       ('source-plan-replay.json',plan),('load-headroom-replay.json',headroom)]:
        a.need(value==json.loads(record(replay_path.parent/name)),'Independent current replay '+name)
    a.need(mem==json.loads(record(root/'memory.json')) and headroom==json.loads(record(root/'load-headroom.json')),
           'Actual remote memory and PT_LOAD proofs replayed')
    operation=json.loads(record(root/'operation.json'))
    a.need(operation==retrieval['operation'] and operation['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and
           operation['compile_invocations']==1 and operation['runtime_sessions_requested']==0 and
           operation['automatic_retry'] is False and operation['cleanup'] is False,
           'One actual compile-only operation')
    a.need(operation['static_memory_end']==replay['static_memory_end']==mem['max_low_memory_end']<=48128 and
           operation['max_low_load_end']==replay['max_low_load_end']==headroom['max_low_load_end']<=48128,
           'Static fit and load headroom join')
    process=json.loads(record(root/'logs/compile.status.json'))
    a.need(process['status']=='PASS_COMMAND' and process['returncode']==0 and process['known_terminated'] is True and
           all(process[k] is False for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded')) and
           all(process[k] is None for k in ('monitor_error','termination','spawn_error')) and
           process['descendants_after_leader_exit']==[],'Known successful compiler termination')
    build=a.inventory(root/'build');sources=a.inventory(root/'source')
    a.need(json.loads(record(root/'compiled-inventory.json'))=={'build/'+n:v for n,v in build.items()},'Closed compiled inventory')
    a.need(sources==candidate['sources'],'Closed actual source inventory')
    a.need(json.loads(record(root/'package-manifest.json'))==package,'Prepared/returned package binding')
    record(compile_root/'preparation.json');record(compile_root/'retrieval-v1/result.json')
    fixture=a.WINDOW/'sdk_bridge_fixture_v1/fixture-v1'
    a.need(a.ident(record(fixture/'manifest.json'))['sha256']==FIXTURE_SHA,'Exact fixture manifest')
    a.need(a.ident(a.raw(fixture/'inputs.npz'))==candidate['fixture']==dict(bytes=15917,sha256=INPUT_SHA),'Exact input fixture')
    # No local oracle or numeric-output archive enters evidence_files.
    for path in (a.ADAPTER,a.INIT,a.MEM,a.PARENT/'initializer-manifest.json',HERE/'admission.py'):
        record(path)
    result=dict(schema='sdk-parallel-neumaier-two-h-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm='sdk',
        source_manifest_sha256=a.CANDIDATE_SHA,fixture_manifest_sha256=FIXTURE_SHA,input_archive_sha256=INPUT_SHA,
        matrix_archive_sha256=a.MATRIX_SHA,
        execution_policy=candidate['execution_policy'],fault_model=candidate['fault_model'],compiler_params=a.PARAMS,
        stored_compute_images=1000,all_initializers_verified=True,initialized_matrix_objects=9000,
        initialized_objects_verified=9000,all_transpose_plans_verified=True,transpose_plan_proof_scope=PROOF_SCOPE,
        direct_compiled_transpose_initializer_proof=False,full_runtime_matrix_persistence_verified=False,
        runtime_placement_verified=False,authoritative_paddr_coordinate_encoding_verified=False,
        compile_ack_verified=True,compile_receipt_sha256=receipt_sha,compile_ack_sha256=ack_sha,
        compile_job=package['job'],compile_namespace=package['namespace'],initializer_replay_sha256=replay_sha,
        initializer_replay_result_sha256=replay_sha,initializer_replay_status=replay['status'],
        max_low_memory_end=mem['max_low_memory_end'],max_low_load_end=headroom['max_low_load_end'],
        build_inventory=build,source_inventory=sources,evidence_files=evidence,
        assembler_source=a.ident(a.raw(Path(__file__))),runtime_sessions_requested=0,
        numerical_execution_proven=False,performance_claimed=False)
    for path,pin in evidence.items():a.need(a.ident(a.raw(path))==pin,'Admission evidence unchanged')
    a.write(output,result)
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('compile-root','replay','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('replay-sha256','receipt-sha256','ack-sha256'):p.add_argument('--'+name,required=True)
    args=p.parse_args();r=assemble(args.compile_root,args.replay,args.replay_sha256,args.receipt_sha256,args.ack_sha256,args.output)
    print(json.dumps(dict(status=r['status'],compile_receipt_sha256=r['compile_receipt_sha256'],stored_compute_images=r['stored_compute_images'])))
