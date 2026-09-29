"""Local SDK native-custody release. No SSH, SDK, compiler or ACK dispatch."""
import argparse
import base64
import hashlib
import importlib.util
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
FIXTURE = WINDOW/'sdk_bridge_fixture_v1/fixture-v1'
MATRIX = WINDOW.parent/'continuation_research_20260912/full3000_operator_v1/partition_candidate_v1/input-v1/arrays.npz'
HARNESS = WINDOW/'sdk_bridge_harness_v1'
PINS = {
    'sdk_bridge_harness_v1/contract.py': 'c077f96a9588258f532b182eb779b1bbaff107a0069cd72e490d53e1f028d6ec',
    'sdk_bridge_harness_v1/audit.py': 'ff632dedeece3639a2342fb002cf8da5be563f77dd8be61875413bab50ebc698',
    'sdk_bridge_harness_v1/driver.py': '0d9b5d416a28b92a98ecae08ff7505f1d85adb9e07b8df4271bca3c0293ecc38',
    'sdk_bridge_harness_v1/FREEZE.json': '30f8ce0d2191b89087c3bc8e4ec4b30e0c3b7f4182f4cfed609fdf241e53073a'}
RUNTIME_PINS = {
    'sdk_bridge_runtime_tools_v1/adapter.py': '08de761d78a78327122408c813701cc0cac86f4e510e7adaa7e94fb90498cf5a',
    'sdk_bridge_runtime_tools_v1/provenance.py': 'fe1445fdb26ed5cb3a762427600ec72336cf3edb7a2eebf03aff2878b53d3cc7',
    'sdk_bridge_runtime_tools_v1/remote_runtime.py': '3795a9f6d405dd896b5d606c55c4f831a716b3b0f75c0333d15ba0961782fa0d'}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path,limit=64*1024**2):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(),'Regular local evidence '+str(path))
    before = path.stat()
    need(before.st_size <= limit,'Bounded evidence file')
    raw = path.read_bytes()
    after = path.stat()
    need((before.st_size,before.st_mtime_ns) == (after.st_size,after.st_mtime_ns),'Stable evidence file')
    return raw


def doc(raw):
    def pairs(items):
        out = {}
        for key,value in items:
            need(key not in out,'Unique JSON key')
            out[key] = value
        return out
    return json.loads(raw,object_pairs_hook=pairs)


def safe(name):
    p = PurePosixPath(name)
    need(name and name != '.' and not p.is_absolute() and '..' not in p.parts and
         '\\' not in name and ':' not in name and p.as_posix() == name,'Canonical receipt member')


def inventory(root):
    root = Path(root)
    need(root.is_dir() and not root.is_symlink(),'Regular evidence directory')
    out = {}
    for path in root.rglob('*'):
        need(not path.is_symlink(),'No evidence symlinks')
        if path.is_file():
            name = path.relative_to(root).as_posix(); safe(name)
            out[name] = identity(read(path))
    return out


def load(path,name):
    spec = importlib.util.spec_from_file_location(name,path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def dependencies():
    need(set(RUNTIME_PINS) == {'sdk_bridge_runtime_tools_v1/'+n for n in ('adapter.py','remote_runtime.py','provenance.py')},
         'Final authenticated runtime controls required')
    pins = {**PINS,**RUNTIME_PINS}
    for name,sha in pins.items():
        need(identity(read(WINDOW/name))['sha256'] == sha,'Reviewed dependency '+name)
    contract = load(HARNESS/'contract.py','contract')
    local = load(HARNESS/'audit.py','sdk_bridge_frozen_raw_audit')
    adapter = load(WINDOW/'sdk_bridge_runtime_tools_v1/adapter.py','sdk_bridge_local_custody_adapter')
    remote = load(WINDOW/'sdk_bridge_runtime_tools_v1/remote_runtime.py','sdk_bridge_local_session_grammar')
    support_path = WINDOW.parent/'continuation_research_20260923/row_owned_1d_baseline_v1/packing_tax_dsd_runtime_control_v1/process_support.py'
    need(identity(read(support_path))['sha256'] == adapter.p.FATAL_SUPPORT_SHA,'Authenticated fatal-aware supervisor')
    support = load(support_path,'sdk_bridge_local_fatal_parser')
    pins.update(adapter.DEPENDENCIES)
    pins[str(support_path)] = adapter.p.FATAL_SUPPORT_SHA
    return contract,local,adapter,remote,support,pins


def clean_transport(value):
    need(value['automatic_retry'] is False and type(value['ssh_processes_requested']) is int and
         value['ssh_processes_requested'] == 1 and type(value['returncode']) is int and
         value['returncode'] == 0 and value['ssh_known_terminated'] is True,'One successful terminal transport')
    need('error' not in value or value['error'] is None,'No transport exception')


def transport_source(capture,command,source,timeout):
    capture = Path(capture)
    clean_transport(doc(read(capture/'transport-result.json')))
    source = source.encode() if isinstance(source,str) else source
    need(read(capture/'remote-source.py') == source,'Exact executed transport source')
    need(doc(read(capture/'intent.json')) == dict(command=command,source=identity(source),timeout_seconds=timeout,
         automatic_retry=False,ssh_processes_requested=1),'Exact transport source/command intent')


def closed_receipt(root,receipt,receipt_raw):
    need('retrieval-manifest.json' not in receipt['files'],'Nonrecursive receipt')
    for name in receipt['files']:
        safe(name)
    expected = {**receipt['files'],'retrieval-manifest.json':identity(receipt_raw)}
    need(inventory(root) == expected,'Closed complete retrieved inventory')
    return expected


def clean_sdk(status,operation,manifest):
    need(status['status'] == 'PASS_COMMAND' and type(status['returncode']) is int and status['returncode'] == 0 and
         status['known_terminated'] is True,'Known terminal successful SDK process')
    for key in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded'):
        need(status[key] is False,'No runtime limit failure '+key)
    for key in ('simulator_fatal','monitor_error','termination','spawn_error'):
        need(status[key] is None,'No runtime failure '+key)
    need(status['descendants_after_leader_exit'] == [],'No surviving runtime descendants')
    fixed = dict(status='PASS_SDK_BRIDGE3000_TWO_H_READBACK_ONLY',compile_invocations=0,runtime_sessions_requested=1,
                 known_terminated=True,runtime_returncode=0,simulator_fatal=None,all_input_files_preserved=True,
                 automatic_retry=False,cleanup=False,full_solver_executed=False,native_correctness_proven=False,
                 performance_claimed=False,start_entrypoints_max=1,H_applications_max=2,input_H2D_max=2,
                 numerical_clock_audit_required=True,driver_result_status='PASS_SDK_TWO_H_READBACK_ONLY',geometry=[40,25])
    for key,value in fixed.items():
        need(key in operation and type(operation[key]) is type(value) and operation[key] == value,'Exact operation '+key)
    need('error' not in operation,'No operation exception')
    ns = manifest['namespace']
    expected = ['/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python','-B',ns+'/driver.py',
                '--build',ns+'/build','--fixture',ns+'/fixture','--output',ns+'/output',
                '--admission',ns+'/admission.json','--admission-sha256',manifest['files']['admission.json']['sha256'],'--arm','sdk']
    need(status['args'] == expected,'Exact one-session SDK subprocess command')


def clean_ack(value,captured,job,receipt_sha):
    expected = dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=job,receipt_sha256=receipt_sha,
                    shutdown_requested=False,deadline_uptime=None,all_jobs_received=True,remote_evidence_modified=False)
    need(value == captured == expected and all(type(value[k]) is type(v) and type(captured[k]) is type(v)
         for k,v in expected.items()),'Exact actual ACK, all jobs received, shutdown unarmed')


def root_clock_interleaving(capture,c):
    local = [int(x) for x in c.stamps(capture['final_bridge_time_words'])[24,39]]
    root = [int(x) for x in c.stamps(capture['final_root_time'])[24,39]]
    history = [int(x) for x in c.stamps(capture['final_time_history_words'])[24,39]]
    need(root[1] == history[3],'Root endpoint identity')
    ordered = [root[0],*local[:4],history[0],*local[4:6],history[1],local[6],history[2],
               *local[7:9],history[3],local[9]]
    deltas = [(b-a) % (1<<48) for a,b in zip(ordered,ordered[1:])]
    need(all(0 < d < (1<<40) for d in deltas) and sum(deltas) < (1<<40),
         'Same-root BOOT/setup/READY/native/DONE/history interleaving')
    return dict(same_root_local_and_common_clock_interleaving=True,
                no_cross_PE_absolute_timestamp_subtraction=True)


def ack_join(folder,manifest,receipt_sha,command,source):
    path = Path(folder)/'acknowledgement-v1'
    raw = read(path/'result.json')
    clean_ack(doc(raw),doc(read(path/'stdout.txt')),manifest['job'],receipt_sha)
    transport_source(path,command,source,120)
    return dict(result=identity(raw),transport=identity(read(path/'transport-result.json')),
                executed_source=identity(read(path/'remote-source.py')),actual_ACK_joined=True)


def launch_join(folder,target,prepared):
    path = folder/'launch-v1'
    transport_source(path,prepared['command'],read(folder/'bootstrap.py'),180)
    lines = read(path/'stdout.txt').decode().splitlines()
    need(len(lines) == 1 and lines[0].startswith('DETACHED '),'One actual detached launch record')
    result = doc(read(path/'result.json'))
    need(result == doc(lines[0][9:]),'Launch result equals captured response')
    m = prepared['manifest']
    need(result['job'] == m['job'] and result['namespace'] == m['namespace'] and result['boot_id'] == m['boot_id'] and
         result['operation_complete'] is False and result['automatic_retry'] is False,'Exact detached launch scope')
    roles = [('.transport/bootstrap-owner.json','detached-bootstrap'),
             ('.transport/supervisor-owner.json','runtime-supervisor'),('logs/runtime.owner.json','runtime')]
    owners = []
    for filename,role in roles:
        owner = doc(read(target/filename))
        need(owner['role'] == role and type(owner['pid']) is int and owner['pid'] > 1 and
             owner['pgid'] == owner['pid'] and type(owner['start_ticks']) is int and owner['start_ticks'] > 0,
             'Exact owned process record '+role)
        if role != 'runtime':
            need(owner['sid'] == owner['pid'],'Detached process session '+role)
        owners.append(owner)
    need(type(result['pid']) is int and result['pid'] == owners[0]['pid'] and
         len({r['pid'] for r in owners}) == 3,'Actual launch binds distinct owned processes')
    return dict(result=identity(read(path/'result.json')),transport=identity(read(path/'transport-result.json')),
                owned_processes=owners,terminal_state_is_from_supervised_receipt=True)


def compile_join(admission,adapter):
    evidence = admission['evidence_files']
    for name,pin in evidence.items():
        need(identity(read(name)) == pin,'Original admission evidence unchanged '+name)
    candidates = [Path(name) for name,pin in evidence.items() if Path(name).name == 'candidate-manifest.json' and
                  pin['sha256'] == admission['source_manifest_sha256']]
    need(len(candidates) == 1,'One exact retained compile candidate')
    target = candidates[0].parent
    folder = target.parent.parent
    need(target == folder/'retrieval-v1/retrieved','Canonical retained compile evidence')
    raw = read(target/'retrieval-manifest.json'); receipt = doc(raw)
    need(identity(raw)['sha256'] == admission['compile_receipt_sha256'] and receipt['returncode'] == 0 and
         receipt['job'] == admission['compile_job'],'Actual successful admitted compile receipt')
    count = len(closed_receipt(target,receipt,raw))
    candidate = doc(read(candidates[0]))
    need(candidate['arm'] == 'sdk' and candidate['execution_policy'] == admission['execution_policy'] and
         candidate['fault_model'] == admission['fault_model'],'Exact SDK source/fault policy')
    need(candidate['sources'] == admission['source_inventory'] == inventory(target/'source'),'Every actual compiled source byte')
    need(inventory(target/'build') == admission['build_inventory'],'Every admitted compiled byte')
    ack_module,_ = adapter.compile_verifier(folder)
    preparation,returned = ack_module.verify(folder)
    need(returned['receipt_sha256'] == admission['compile_receipt_sha256'],'Actual compile receipt verification')
    manifest = preparation['manifest']
    source = 'manifest='+repr(manifest)+'\nreceipt_sha='+repr(admission['compile_receipt_sha256'])+'\n'+ack_module.REMOTE
    ack = ack_join(folder,manifest,admission['compile_receipt_sha256'],preparation['command'],source)
    need(ack['result']['sha256'] == admission['compile_ack_sha256'],'Exact admitted compile ACK bytes')
    return dict(receipt=identity(raw),closed_compile_files=count,source_files=len(candidate['sources']),
                compiled_files=len(admission['build_inventory']),actual_compile_ACK=ack,
                initialized_matrix_objects=admission['initialized_matrix_objects'],
                transpose_plan_proof_scope=admission['transpose_plan_proof_scope'],
                direct_compiled_transpose_initializer_proof=False,runtime_placement_verified=False,
                max_low_memory_end=admission['max_low_memory_end'],max_low_load_end=admission['max_low_load_end'])


def archive_join(folder,manifest,expected,adapter,command):
    capture = folder/'retrieval-v1'
    transport_source(capture,command,adapter.collector_source(manifest,False),240)
    stdout = read(capture/'stdout.txt',768*1024**2)
    frame,done = adapter.c.collector().parse(stdout)
    archive = base64.b64decode(frame['base64'],validate=True)
    need(identity(archive) == {k:frame[k] for k in ('bytes','sha256')} and
         read(capture/'evidence.tar.gz',516*1024**2) == archive,'Exact returned evidence archive')
    need(done['job'] == manifest['job'] and type(done['returncode']) is int and done['returncode'] == 0,'Terminal collection frame')
    with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as tar:
        members = tar.getmembers()
        need(len(members) <= 4097 and len({m.name for m in members}) == len(members) and
             sum(m.size for m in members) <= 516*1024**2,'Bounded unique archive')
        actual = {}
        for member in members:
            safe(member.name); need(member.isfile(),'Regular archive evidence')
            actual[member.name] = identity(tar.extractfile(member).read())
        need(actual == expected,'Transport archive equals complete actual retrieved tree')
    return dict(archive=identity(archive),transport=identity(read(capture/'transport-result.json')),
                executed_source=identity(read(capture/'remote-source.py')))


def audit(folder,admission_path,admission_sha,require_ack=False):
    c,local,adapter,remote,support,pins = dependencies()
    folder,admission_path = Path(folder).resolve(),Path(admission_path).resolve()
    need(re.fullmatch('[0-9a-f]{64}',admission_sha or ''),'Explicit actual admission SHA')
    admission_raw = read(admission_path)
    need(identity(admission_raw)['sha256'] == admission_sha,'Frozen actual admission')
    admission = c.check_admission(doc(admission_raw))
    need(not admission.get('synthetic') and not admission.get('synthetic_only'),'No synthetic native admission')
    compile_proof = compile_join(admission,adapter)
    prepared = adapter.prepared(folder); manifest = prepared['manifest']
    need(manifest['files']['admission.json'] == identity(admission_raw),'Prepared runtime admission binding')
    local_review = adapter.acknowledge(folder,verify_only=True)  # Read-only, never dispatch ACK.
    target = folder/'retrieval-v1/retrieved'
    receipt_raw = read(target/'retrieval-manifest.json'); receipt = doc(receipt_raw)
    need(receipt['job'] == manifest['job'] and type(receipt['returncode']) is int and receipt['returncode'] == 0,'Successful runtime receipt')
    expected = closed_receipt(target,receipt,receipt_raw)
    launch = launch_join(folder,target,prepared)
    need(read(target/'package-manifest.json') == json.dumps(manifest,indent=2,allow_nan=False).encode(),
         'Exact returned prepared package bytes')
    for name,pin in manifest['files'].items():
        need(identity(read(target/name)) == pin,'All runtime inputs preserved '+name)
    provenance = adapter.p.validate(target,manifest)
    need(read(target/'admission.json') == admission_raw,'Same admitted bytes in both chains')
    transport = archive_join(folder,manifest,expected,adapter,prepared['command'])
    status = doc(read(target/'logs/runtime.status.json'))
    operation = doc(read(target/'operation.json'))
    clean_sdk(status,operation,manifest)
    log = target/'sim.log'
    need(log.is_file() and 0 < len(read(log,1024**2)) <= 1024**2,'Present bounded simulator log')
    need(support.explicit_simulator_fatal(log) is None,'No explicit simulator FATAL in retained log')
    traces = support.trace_inventory(target)
    need(traces == dict(files=[],total_bytes=0) and doc(read(target/'trace-state.json')) == traces,'No simulator traces')
    memory = doc(read(target/'preruntime-memory.json'))
    need(memory == doc(read(target/'provenance/compile-memory.json')),'Exact preruntime stored-image proof')
    # Authenticated parser only; this reads original/generated ELF bytes and
    # does not load, materialize or execute the compiled tree.
    elf = load(target/'elf_gate.py','sdk_bridge_read_only_postruntime_elf_parser')
    post = elf.recheck(target/'build',memory,manifest['params'])
    need(post == doc(read(target/'postruntime-memory.json')),'Exact unchanged original ELF/generated auxiliary replay')
    for suffix in ('stdout','stderr'):
        read(target/('logs/runtime.'+suffix),16777216)
    session = doc(read(target/'output/result.json'))
    remote.verify_session(session,contract_path=target/'contract.py',admission_path=target/'admission.json')
    numeric = local.audit(target/'output',FIXTURE,MATRIX,admission_path,admission_sha)
    clock_join = root_clock_interleaving(c.arrays(c.read(target/'output/capture.npz')),c)
    custody = dict(job=manifest['job'],runtime_receipt=identity(receipt_raw),closed_runtime_files=len(expected),
                   local_receipt_review=local_review,launch=launch,transport=transport,compile=compile_proof,provenance=provenance,
                   simulator_log=identity(read(log)),actual_runtime_source=manifest['files']['remote_runtime.py'],
                   runtime_host_wall_seconds=status['wall_seconds'],host_wall_is_device_performance=False,
                   actual_runtime_ACK_joined=False,additional_clock_join=clock_join,
                   postruntime_elf_replayed=True,generated_auxiliary_loader_semantics_verified=False)
    if require_ack:
        ack = ack_join(folder,manifest,identity(receipt_raw)['sha256'],prepared['command'],
                       adapter.acknowledgement_source(manifest,identity(receipt_raw)['sha256']))
        custody.update(actual_runtime_ACK=ack,actual_runtime_ACK_joined=True)
    need(read(admission_path) == admission_raw,'Admission stable through full audit')
    dependencies()
    return dict(status='PASS_SDK_ORDINARY_TWO_H_NATIVE_SIMULATOR_RELEASE' if require_ack else
                'PASS_SDK_TWO_H_LOCAL_AUDIT_PENDING_ACTUAL_ACK',arm='sdk',
                native_simulator_execution_proven=require_ack,actual_receipts_and_ACKs_joined=require_ack,
                actual_ACK_required=not require_ack,all_dynamic_numerical_status_and_clock_checks_pass=True,
                execution_policy=c.POLICY,fault_model=c.FAULT_MODEL,equivalent_to_old_debug_fault_detection=False,
                scope='One frame, 3000 rows, q55 then q48, seed-0 SDK ordinary 2D operator, continuous BOOT-to-second-DONE root bracket',
                observations=1,physical_wafer_execution=False,full_solver_executed=False,publication_claim=False,
                comparative_speedup_claim=False,bitwise_Neumaier_equivalence_claim=False,
                numerical_epoch_identity_proven=False,universal_repeated_call_correctness_proven=False,
                exact_two_native_entry_completion_counters_verified=True,
                epoch_identity_basis='Authenticated source sequencing plus exact both-epoch input/x/transpose/status histories and lifecycle; gamma117 alone accepts swapped or stale sufficiently close outputs',
                same_partition_as_geometric_pair=False,same_row_arithmetic_as_geometric_pair=False,
                same_instrumentation_as_geometric_pair=False,complete_host_entry_latency=False,
                host_prevalidation_cost_in_device_clock=False,custody=custody,local_raw_audit=numeric,
                dependencies=pins,audit_source=identity(read(__file__)))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('single','final'))
    for name in ('runtime-root','admission','output'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--admission-sha256',required=True)
    args = p.parse_args()
    output = args.output.resolve()
    need(output.parent == HERE and not output.exists(),'Fresh result under owned native audit folder')
    result = audit(args.runtime_root,args.admission,args.admission_sha256,args.mode == 'final')
    with output.open('x',encoding='utf8') as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
    print(json.dumps(dict(status=result['status'],output=str(output),publication_claim=False,
                         native_simulator_execution_proven=result['native_simulator_execution_proven'])))
