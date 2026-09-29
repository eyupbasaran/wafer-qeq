"""Release one matched simulator component comparison after both receipt ACKs.

Read-only except one exclusive local result. No SSH, SDK, retry or model timing.
Nested raw-pipeline pending flags describe that narrower check; this outer join
supplies actual custody. Neither layer claims a solver or publication result.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ADMISSION={'dense':'8b8f47f7c6e1a197a840d305cf67f99f603a6d9b486f70276cc2e8e0507aabdb',
    'sparse':'37c87f1c8645a4708d09495a08a9f8e5bc3b680caf4eeba94d2663a05cebf38f'}
sys.path.insert(0,str(HERE/'operator_harness_v2'))
import contract as c


def pinned_dependencies():
    pins={'operator_harness_v2/contract.py':'844f586364db51b1c290843f63154990b9fb307d25b3e9bbe5852f45c58676a8',
        'operator_harness_v2/pipeline.py':'e96d1e2ff3d5b5211cb6478be34859257b39f053a5df6635ee5d345a431360fd',
        'operator_harness_v2/audit_saved.py':'d8e25bccd2a7543702da0b55139ddf5a806aa549013316cfa280bfbfb9568c21',
        'runtime_control_tools_v2/adapter.py':'8de3276a22b9ccb0e294b92c626b00e0784b4ae1fab580c25c26a35ff464fb8b',
        'runtime_control_tools_v2/provenance.py':'8b0fd7e0d109a6d31693207501d42cce0fdb13915d0dc08ef4a39295a776fd95',
        'runtime_control_tools_v2/remote_runtime.py':'bd29d0ae7872785b2a526656355bc9b8ca278b3fbe83e7ba4a456f884a68f4fc'}
    for name,sha in pins.items():
        c.need(c.identity(c.read(HERE/name))['sha256']==sha,'Fixed matched audit dependency '+name)
    return pins


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec); sys.modules[name]=module
    spec.loader.exec_module(module)
    return module


def clean_terminal(status, operation, ack, ack_capture, transport, job, receipt):
    c.need(status['status']=='PASS_COMMAND' and status['returncode']==0 and status['known_terminated'] is True,
        'Known terminal successful SDK process')
    c.need(not any(status[k] for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded',
        'simulator_fatal','hostlog_limit_exceeded','monitor_error','termination','spawn_error',
        'descendants_after_leader_exit')),'No runtime supervision failure or surviving descendants')
    c.need(operation['status']=='PASS_MATCHED3000_TWO_H_READBACK_ONLY' and
        operation['compile_invocations']==0 and operation['runtime_sessions_requested']==1 and
        operation['known_terminated'] is True and operation['runtime_returncode']==0 and
        operation['simulator_fatal'] is None and operation['all_input_files_preserved'] is True,
        'Closed one-session operator outcome')
    c.need(ack==ack_capture and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and
        ack['job']==job and ack['receipt_sha256']==receipt and ack['all_jobs_received'] is True and
        ack['remote_evidence_modified'] is False and ack['shutdown_requested'] is False and
        ack['deadline_uptime'] is None,'Exact actual ACK and VM kept on')
    c.need(transport['automatic_retry'] is False and type(transport['ssh_processes_requested']) is int and
        transport['ssh_processes_requested']==1 and transport['returncode']==0 and
        transport['ssh_known_terminated'] is True,'Actual completed ACK transport')


def main(output):
    c.need(not output.exists(),'Fresh outer pair result')
    pins=pinned_dependencies()
    import pipeline
    adapter=load(HERE/'runtime_control_tools_v2/adapter.py','matched_pair_actual_adapter')
    remote=load(HERE/'runtime_control_tools_v2/remote_runtime.py','matched_pair_remote_grammar')
    results={}; values={}; custody={}
    for arm,admission_sha in ADMISSION.items():
        folder=HERE/(arm+'_natural_runtime_v1'); retrieved=folder/'retrieval-v1/retrieved'
        local_review=adapter.acknowledge(folder,verify_only=True)
        preparation=adapter.prepared(folder); manifest=preparation['manifest']
        receipt_raw=c.read(retrieved/'retrieval-manifest.json'); receipt=c.closed_json(receipt_raw)
        expected={**receipt['files'],'retrieval-manifest.json':c.identity(receipt_raw)}
        actual={}
        for path in retrieved.rglob('*'):
            c.need(not path.is_symlink(),'No retrieved link')
            if path.is_file(): actual[path.relative_to(retrieved).as_posix()]=c.identity(c.read(path))
        c.need(actual==expected,'Closed complete actual runtime inventory')
        c.need(receipt['returncode']==0,'Runtime must have succeeded')
        acknowledgement=folder/'acknowledgement-v1'
        ack_raw=c.read(acknowledgement/'result.json'); ack=c.closed_json(ack_raw)
        status=c.closed_json(c.read(retrieved/'logs/runtime.status.json'))
        operation=c.closed_json(c.read(retrieved/'operation.json'))
        clean_terminal(status,operation,ack,c.closed_json(c.read(acknowledgement/'stdout.txt')),
            c.closed_json(c.read(acknowledgement/'transport-result.json')),manifest['job'],c.identity(receipt_raw)['sha256'])
        remote.verify_session(c.closed_json(c.read(retrieved/'output/result.json')),arm)
        results[arm],values[arm]=pipeline.joined_audit(retrieved/'output',HERE/'operator_harness_v1/fixture-v1',
            arm,HERE/(arm+'-natural-compile-admission-v1.json'),admission_sha)
        custody[arm]=dict(receipt=c.identity(receipt_raw),acknowledgement=c.identity(ack_raw),
            local_receipt_review=local_review,job=manifest['job'],actual_runtime_source=manifest['files']['remote_runtime.py'],
            simulator_host_wall_seconds=status['wall_seconds'],host_wall_is_device_performance=False)
    paired=pipeline.pair(results['dense'],results['sparse'],values['dense'],values['sparse'])
    result=dict(status='PASS_MATCHED_NATIVE_SIMULATOR_TWO_H_PAIR',native_simulator_execution_proven=True,
        all_dynamic_numerical_status_and_clock_checks_pass=True,actual_receipts_and_ACKs_joined=True,
        observations_per_arm=1,physical_wafer_execution=False,full_solver_executed=False,
        complete_host_entry_latency=False,publication_claim=False,prior_SDK_speedup_claim=False,
        scope='One frame, 3000 rows, q55 then q48, matched checked natural Neumaier, root cold-plus-two-H bracket',
        custody=custody,local_pipeline=paired,dependencies=pins,outer_audit_source=c.identity(c.read(__file__)))
    with output.open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],comparison=paired['clock_comparison']['root_common_paid_bracket']['comparison'],
        publication_claim=False,full_solver_executed=False),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    main(parser.parse_args().output)
