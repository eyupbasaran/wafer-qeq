"""Local evidence join; no network, simulation, solver or numerical replay."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
LONGRUN = HERE.parent
WORKSPACE = LONGRUN.parents[1]
JOB = 'qeq-denseabi27-20260928-longrun-v1'
OUT = LONGRUN / JOB
RETURNED = OUT / 'retrieval-v1/retrieved'
AUDIT_SHA = '7c8f96ac5f3dc6f770373039332067c2e0ef2f4bcccd374234e0ff741393dbeb'
RECEIPT_SHA = '43116ec3763dd873d7936612f9e26c0985befdfe1136a49c79d1121c2ae12459'


def need(ok, label):
    if not ok:
        raise ValueError(label)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def pinned(path, expected):
    raw = path.read_bytes()
    need(identity(raw)['sha256'] == expected, 'Exact preserved evidence: ' + str(path))
    return raw


def main():
    need(len(sys.argv) == 1, 'No alternative input or gate parameters')
    producer = pinned(HERE / 'audit_once.py', '28527ba639c2063428911e07cfd243e3f93d8041a0ba20df6b622fe5888f9afc')
    runner = pinned(WORKSPACE / 'continuation_research_20260910/r1_1000_qeq_v1/local_once.py',
                    'ba3bacba7da9ca563376d4fa24f4d67fb0782a1f9932c20e55198ba32f2734a4')
    process_raw = pinned(HERE / 'capture-v1/result.json', '5661667900d109bd149482dce9479ea202b570163539502a7dab13f3916241c8')
    process = json.loads(process_raw)
    need(process['passed'] is True and process['known_terminated'] is True and
         process['returncode'] == 0 and process['processes'] == 1 and process['failure'] is None and
         process['limit_seconds'] == 180 and process['wall_seconds'] <= 180 and process['cpu_seconds'] <= 180,
         'One completed bounded independent audit process')
    need(Path(process['command'][-1]).resolve() == (HERE / 'audit_once.py').resolve(), 'Exact audit invocation')
    need((HERE / 'capture-v1/stderr.txt').read_bytes() == b'', 'Clean independent audit stderr')
    audit_raw = pinned(HERE / 'capture-v1/stdout.txt', AUDIT_SHA)
    audit = json.loads(audit_raw)
    adapter_path = LONGRUN.parent / 'dense_runtime_tools_v1/adapter.py'
    adapter_raw = pinned(adapter_path, '0108d324782116a5b22d3e806cfa15d69e53953db94f0b354e60eafe2d3e9dd6')
    spec = importlib.util.spec_from_file_location('terminal_join_adapter', adapter_path)
    adapter = importlib.util.module_from_spec(spec)
    exec(compile(adapter_raw, str(adapter_path), 'exec'), adapter.__dict__)
    manifest = json.loads((RETURNED / 'package-manifest.json').read_bytes())
    session = adapter.module('provenance').verify_session(RETURNED, manifest)
    classification = adapter.module('abi27_contract').classify_audit(audit_raw, AUDIT_SHA, session)
    need(classification['status'] == 'NUMERICALLY_ACCEPTED_PENDING_OUTER_CUSTODY', 'Unchanged frozen numerical classification')
    receipt_raw = pinned(RETURNED / 'retrieval-manifest.json', RECEIPT_SHA)
    receipt = json.loads(receipt_raw)
    retrieval_raw = pinned(OUT / 'retrieval-v1/result.json', '4d6435960e969d811eca0dbd3cced332b181febff6657b155bf8a84972377704')
    retrieval = json.loads(retrieval_raw)
    need(retrieval['status'] == 'PASS_COMPLETE_RUNTIME_RETRIEVAL' and retrieval['job'] == JOB and
         receipt['job'] == JOB and retrieval['receipt_sha256'] == RECEIPT_SHA and
         retrieval['operation_returncode'] == receipt['returncode'] == 0 and retrieval['file_count'] == len(receipt['files']),
         'Complete exact terminal archive')
    operation = json.loads((RETURNED / 'operation.json').read_bytes())
    runtime = json.loads((RETURNED / 'logs/runtime.status.json').read_bytes())
    need(operation == retrieval['operation'] and operation['known_terminated'] is True and
         operation['runtime_returncode'] == 0 and operation['simulator_fatal'] is None and
         operation['runtime_sessions_requested'] == 1 and operation['compile_invocations'] == 0,
         'Single clean simulator session')
    need(runtime['known_terminated'] is True and runtime['returncode'] == 0 and
         runtime['descendants_after_leader_exit'] == [] and runtime['simulator_fatal'] is None and
         runtime['timeout'] is False and runtime['monitor_error'] is None, 'Known clean runtime termination')
    ack_raw = (OUT / 'acknowledgement-v1/result.json').read_bytes()
    ack = json.loads(ack_raw)
    ack_transport_raw = (OUT / 'acknowledgement-v1/transport-result.json').read_bytes()
    ack_transport = json.loads(ack_transport_raw)
    need(ack['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job'] == JOB and
         ack['receipt_sha256'] == RECEIPT_SHA and ack['all_jobs_received'] is True and
         ack['remote_evidence_modified'] is False and ack['shutdown_requested'] is False and
         ack['deadline_uptime'] is None, 'Exact preserved terminal receipt ACK and keep-on state')
    need(ack_transport['returncode'] == 0 and ack_transport['ssh_known_terminated'] is True and
         ack_transport['ssh_processes_requested'] == 1 and ack_transport['automatic_retry'] is False,
         'One completed ACK transport')
    need(manifest['boot_id'] == 'f8e6ec29-0289-483e-b26e-de0fb325fd54' and
         manifest['instance_id'] == 'i-05427334d0e0bf830' and manifest['deadline_epoch'] == 1790690400,
         'Pinned original instance/boot and authorized deadline')
    n = audit['numerical']
    result = dict(status='PASS_INDEPENDENT_3000_ROW_COLD_SOLVE_ENDPOINT_WITH_CUSTODY',
        job=JOB, rows=3000, simulator_only=True, hardware_execution=False,
        frozen_numerical_classification=classification, endpoint=n['endpoint'], terminal=n['terminal'],
        first_Hp_exact_replay_from_actual_p=n['first_Hp_exact_replay_from_actual_p'],
        final_Hq_exact_replay_from_actual_q=n['final_Hq_exact_replay_from_actual_q'],
        audit_producer=identity(producer), bounded_runner=identity(runner), audit_process=identity(process_raw),
        raw_audit=identity(audit_raw), receipt=identity(receipt_raw), retrieval=identity(retrieval_raw),
        acknowledgement=identity(ack_raw), acknowledgement_transport=identity(ack_transport_raw),
        session_result=session['session_result'], session_metadata=session['session_metadata'],
        source_build_and_raw_session_custody='Frozen collect and ACK verified immutable package bytes and complete retained archive',
        orchestration_wall_seconds=runtime['wall_seconds'], orchestration_is_not_device_performance=True,
        whole_trajectory_replayed=False, complete_runtime_CSR_persistence_verified=False,
        actual_ELF_dynamic_symbol_addresses_replayed=False,
        gradient_replay_conditioned_on_captured_division_words=True,
        no_comparative_speedup_established=True, publication_claim=False,
        replication_count=1, shutdown_requested=False,
        timing_scope='Recorded frozen root bracket; consult source timing boundary review before comparisons')
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))


if __name__ == '__main__':
    main()
