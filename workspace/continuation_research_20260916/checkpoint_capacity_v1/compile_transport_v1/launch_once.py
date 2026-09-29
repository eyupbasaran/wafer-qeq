"""One prospective selected Hq capacity compile; never execute its stub grid."""
import argparse
import base64
import importlib.util
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
TRANSPORT = WORKSPACE / 'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA = 'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
SUPPORT = WORKSPACE / 'continuation_research_20260915/ordinary_specialization_v1/compile-v1/retrieved/process_support.py'
PRIOR = WORKSPACE / 'continuation_research_20260916/grid_runtime_v2'
# Root must authenticate and fill both pins after the current runtime is closed.
PRIOR_RECEIPT = ''
PRIOR_JOB = 'resident-grid50x30-runtime-v2-20260916'
PRIOR_NAMESPACE = '/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-runtime-v2'
ACK_SHA = ''
SELECTOR = WORKSPACE / 'continuation_research_20260914/resident_pcg_v1/memory_probe_v1/selection.py'
LINEAGE = HERE.parent / 'lineage-v1/result.json'
JOB = 'resident-hq-capacity-selected-compile-v1-20260916'
SSH = ['C:/Windows/System32/OpenSSH/ssh.exe', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
       '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=13.48.56.68',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=10',
       '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=2',
       'ubuntu@16.171.5.14', '/usr/bin/python3 -B -']


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


import hashlib
if hashlib.sha256(TRANSPORT.read_bytes()).hexdigest() != TRANSPORT_SHA:
    raise ValueError('Preserved transport helper identity changed')
t = module(TRANSPORT, 'grid50_transport')
remote = module(HERE / 'remote_once.py', 'grid50_remote')


def prior():
    t.need(len(PRIOR_RECEIPT) == len(ACK_SHA) == 64
           and all(c in '0123456789abcdef' for c in PRIOR_RECEIPT + ACK_SHA),
           'Runtime-v2 closure receipt and completed acknowledgment pins are not bound')
    attempt = PRIOR / 'runtime-v2'
    receipt = t.regular_bytes(attempt / 'retrieved/retrieval-manifest.json')
    t.need(t.sha(receipt) == PRIOR_RECEIPT, 'Direct preserved predecessor receipt')
    record = json.loads(receipt)
    result = json.loads(t.regular_bytes(attempt / 'result.json'))
    intended = json.loads(t.regular_bytes(attempt / 'intent.json'))['manifest']
    t.need(record['job'] == PRIOR_JOB and result['job'] == PRIOR_JOB
           and result['status'] == 'PASS_COMPLETE_RETRIEVAL'
           and result['receipt_sha256'] == PRIOR_RECEIPT, 'Exact fully retrieved predecessor job')
    complete = dict(job=PRIOR_JOB, returncode=result['operation_returncode'],
                    guard_phase='awaiting_results', shutdown_armed=False)
    proof = t.verify_return(attempt / 'retrieved', intended, PRIOR_JOB, complete)
    t.need(proof['receipt_sha256'] == PRIOR_RECEIPT, 'Every preserved predecessor byte reverified')
    op = proof['operation']
    t.need(type(op['compile_invocations']) is int and op['compile_invocations'] == 0
           and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested'] in (0, 1),
           'Predecessor remained one runtime without compilation')
    t.need(op['status'] in ('FAIL_PREFLIGHT', 'FAIL_RUNTIME', 'FAIL_POSTRUNTIME_CUSTODY',
                          'PASS_RUNTIME_TERMINAL_READBACK_ONLY')
           and (op['runtime_sessions_requested'] == 0) == (op['status'] == 'FAIL_PREFLIGHT'),
           'Known recorded runtime verdict without requiring scientific success')
    status_path = attempt / 'retrieved/logs/runtime.status.json'
    if op['runtime_sessions_requested']:
        status = json.loads(t.regular_bytes(status_path))
        t.need(status['known_terminated'] is True and type(status['returncode']) is int,
               'Current runtime process must be known terminated')
    else:
        t.need(not status_path.exists(), 'No unrecorded runtime process')
    ack_raw = t.regular_bytes(PRIOR / 'acknowledgement-v1/result.json')
    t.need(t.sha(ack_raw) == ACK_SHA, 'Exact completed predecessor acknowledgment')
    ack = json.loads(ack_raw)
    t.need(ack['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job'] == PRIOR_JOB
           and ack['receipt_sha256'] == PRIOR_RECEIPT and ack['all_jobs_received'] is True
           and ack['remote_completion_confirmed'] is True
           and ack['exact_received_transition_only'] is True and ack['other_jobs_unchanged'] is True
           and ack['shutdown_timer_cancelled'] is True and ack['final_shutdown_requested'] is False
           and ack['final_deadline_uptime'] is None,
           'Direct predecessor custody closed')
    return dict(job=PRIOR_JOB, namespace=PRIOR_NAMESPACE, receipt_sha256=PRIOR_RECEIPT,
                acknowledgement_sha256=ACK_SHA)


def payload(candidate):
    candidate = Path(candidate)
    raw = t.regular_bytes(candidate / 'manifest.json')
    files = {}
    for path in candidate.rglob('*'):
        t.need(not path.is_symlink(), 'No candidate symlinks')
        if path.is_file():
            name = path.relative_to(candidate).as_posix()
            if name != 'manifest.json':
                t.safe_name(name)
                files[name] = t.regular_bytes(path)
    generation = remote.validate_candidate(files, raw)
    t.need(not ({'candidate-manifest.json', 'process_support.py', 'remote_once.py', 'package-manifest.json',
                 'operation.json', 'resources.json'} & set(files)), 'Candidate cannot shadow transport outputs')
    files['candidate-manifest.json'] = raw
    helpers = [('generation.py', candidate.parent / 'generation.py', generation['generator']),
               ('selection.py', SELECTOR, None)]
    for name, path, pin in helpers:
        helper_raw = t.regular_bytes(path)
        if name == 'selection.py':
            t.need(t.sha(helper_raw) == generation['pinned_selector_sha256'] == remote.SELECTOR_SHA,
                   'Exact preserved owner selector')
            pin = t.item(helper_raw)
        t.need(t.item(helper_raw) == pin, 'Actual generator helper unchanged since preparation: ' + name)
        target = 'provenance/generator/' + name
        t.need(target not in files, 'Candidate cannot shadow generator provenance')
        files[target] = helper_raw
    lineage_raw = t.regular_bytes(LINEAGE)
    remote.validate_lineage(lineage_raw)
    files['provenance/source-lineage.json'] = lineage_raw
    support = t.regular_bytes(SUPPORT)
    t.need(t.sha(support) == remote.SUPPORT_SHA, 'Exact reviewed bounded-process helper')
    files['process_support.py'] = support
    files['remote_once.py'] = t.regular_bytes(HERE / 'remote_once.py')
    for name, data in files.items():
        t.safe_name(name)
        if name.endswith('.py'):
            compile(data, name, 'exec')
    t.need(len(files) + 1 <= 2048, 'Package file capacity')
    return files, generation


def replace_once(text, before, after):
    t.need(text.count(before) == 1, 'Exact reviewed bootstrap anchor')
    return text.replace(before, after, 1)


def bootstrap():
    code = t.BOOTSTRAP
    code = replace_once(code, "('cslc','simfab','simulator','apptainer','singularity')",
                        "('cslc','ld.lld','simfab','simulator','apptainer','singularity')")
    code = replace_once(code, "need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')", """
need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')
need(state['state']['jobs'].get(prior_job,{}).get('phase')=='received'
     and state['state']['jobs'][prior_job]['receipt_sha256']==prior_receipt,'Exact acknowledged predecessor')
oldroot=P(prior_namespace)
need(oldroot.is_dir() and not oldroot.is_symlink() and oldroot.stat().st_uid==1000,'Preserved prior namespace')
oldreceipt=oldroot/'retrieval-manifest.json'
need(oldreceipt.is_file() and not oldreceipt.is_symlink() and digest(oldreceipt)==prior_receipt,'Exact preserved prior receipt')
""")
    code = replace_once(code, "need(time.time()+1500<deadline_epoch,'Package arrived with operation margin')",
                        "need(time.time()+660<deadline_epoch,'Selected-grid operation margin')")
    code = replace_once(code, "subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)", """
started=json.loads(subprocess.check_output(guard+['begin',job],timeout=30))
need(started['state']['jobs'][job]['phase']=='active' and started['state']['requested'] is False
     and started['state']['deadline_uptime'] is None and started['would_request_poweroff'] is False,
     'New durable compile job disarms shutdown before writes')
need({k:v for k,v in started['state']['jobs'].items() if k!=job}==state['state']['jobs'],'Prior jobs unchanged')
""")
    code = replace_once(code, "str(root/'runtime_remote.py')", "str(root/'remote_once.py')")
    code = replace_once(code, 'child.wait(timeout=1440)', 'child.wait(timeout=600)')
    code = replace_once(code, "need(operation['compile_invocations']==0,'Runtime-only scope')", """
labels=operation['compile_labels']
need(labels in ([],['compile']) and operation['compile_invocations']==len(labels),'At most one compiler')
need(operation['runtime_sessions_requested']==0 and operation['scientific_entrypoints']==0,'Compile-only selected grid')
if labels:need(json.loads((root/'logs/compile.status.json').read_text())['known_terminated'] is True,'Compiler custody')
""")
    compile(code, 'selected-grid-bootstrap', 'exec')
    return code


def verify_return(target, manifest, complete):
    raw = t.regular_bytes(target / 'retrieval-manifest.json')
    receipt = json.loads(raw)
    t.need(receipt['job'] == complete['job'] == JOB and receipt['returncode'] == complete['returncode'],
           'Returned operation identity')
    t.need(receipt['guard_phase'] == complete['guard_phase'] == 'awaiting_results'
           and receipt['shutdown_armed'] is complete['shutdown_armed'] is False, 'New job still held')
    actual = {}
    for path in target.rglob('*'):
        t.need(not path.is_symlink(), 'No returned symlinks')
        if path.is_file():
            actual[path.relative_to(target).as_posix()] = t.item(t.regular_bytes(path))
    t.need(set(actual) == set(receipt['files']) | {'retrieval-manifest.json'}, 'Closed returned inventory')
    t.need(all(actual[name] == pin for name, pin in receipt['files'].items()), 'Every returned hash verified')
    t.need(all(actual.get(name) == pin for name, pin in manifest['files'].items()), 'All packaged bytes preserved')
    t.need(json.loads(t.regular_bytes(target / 'package-manifest.json')) == manifest, 'Exact manifest persisted')
    operation = json.loads(t.regular_bytes(target / 'operation.json'))
    labels = operation['compile_labels']
    t.need(labels in ([], ['compile']) and operation['compile_invocations'] == len(labels), 'Single compiler scope')
    t.need(operation['runtime_sessions_requested'] == operation['scientific_entrypoints'] == 0, 'No runtime/science')
    if labels:
        status = json.loads(t.regular_bytes(target / 'logs/compile.status.json'))
        t.need(status['known_terminated'] is True, 'Compiler process custody known')
    return dict(receipt_sha256=t.sha(raw), files=len(actual), job=JOB,
                operation_returncode=receipt['returncode'], operation=operation)


def launch(candidate):
    attempt = HERE / 'compile-v1'
    t.need(not attempt.exists(), 'Single fresh compile-v1 only; no overwrite or retry')
    predecessor = prior()
    files, generation = payload(candidate)
    manifest = dict(schema='resident-hq-capacity-selected-compile-v1', remote_namespace=remote.NAMESPACE,
        deadline_epoch=time.time() + 1200, bounds=remote.BOUNDS, params=remote.PARAMS,
        compile_invocations_max=1, runtime_sessions=0, scientific_entrypoints=0,
        capacity_only=True, static_limit_bytes=remote.STATIC_LIMIT_BYTES,
        stub_grid_must_never_run=True, source_lineage_sha256=remote.LINEAGE_SHA,
        selected_owners=generation['selected_owners'], candidate_manifest_sha256=remote.CANDIDATE_MANIFEST_SHA,
        prior_receipt_sha256=PRIOR_RECEIPT, files={name: t.item(data) for name, data in files.items()})
    files['package-manifest.json'] = json.dumps(manifest, indent=2).encode()
    packed = t.pack(files)
    code = '\n'.join(['namespace=' + repr(remote.NAMESPACE), 'job=' + repr(JOB),
        'prior_job=' + repr(PRIOR_JOB), 'prior_namespace=' + repr(PRIOR_NAMESPACE),
        'prior_receipt=' + repr(PRIOR_RECEIPT), 'guard_sha=' + repr(t.GUARD_SHA),
        'deadline_epoch=' + repr(manifest['deadline_epoch']), 'package_sha=' + repr(t.sha(packed)),
        'package64=' + repr(base64.b64encode(packed).decode()), bootstrap()])
    compile(code, 'selected-grid-launch', 'exec')
    attempt.mkdir(exist_ok=False)
    t.save(attempt / 'intent.json', dict(action='one_selected_grid_compile_only', command=SSH, manifest=manifest,
        predecessor=predecessor, package_sha256=t.sha(packed), ssh_processes_requested=1,
        automatic_retry=False, arm_shutdown=False, generic_compile_success_is_not_fit=True,
        capacity_only=True, static_limit_bytes=remote.STATIC_LIMIT_BYTES, stub_grid_must_never_run=True))
    for name, data in [('package.tar.gz', packed), ('bootstrap.py', code.encode()),
                       ('launch-source.py', t.regular_bytes(Path(__file__))), ('transport-source.py', t.regular_bytes(TRANSPORT))]:
        with (attempt / name).open('xb') as stream:
            stream.write(data)
    result = dict(status='FAIL_TRANSPORT', ssh_processes_requested=1, automatic_retry=False, arm_shutdown=False)
    tick = time.monotonic()
    try:
        t.need(time.time() + remote.BOUNDS['transport_seconds'] < manifest['deadline_epoch'], 'Fresh transport deadline')
        with (attempt / 'stdout.txt').open('xb') as stdout, (attempt / 'stderr.txt').open('xb') as stderr:
            child = subprocess.run(SSH, input=code.encode(), stdout=stdout, stderr=stderr,
                                   timeout=remote.BOUNDS['transport_seconds'])
        result['returncode'] = child.returncode
        t.need(child.returncode == 0, 'Single SSH failed; no retry')
        frames, completion, registered = [], [], []
        for line in (attempt / 'stdout.txt').read_text().splitlines():
            if line.startswith('EVIDENCE '):frames.append(json.loads(line[9:]))
            elif line.startswith('COMPLETE '):completion.append(json.loads(line[9:]))
            elif line.startswith('REGISTERED '):registered.append(line[11:])
        t.need(len(frames) == len(completion) == 1 and registered == [JOB], 'One complete registered evidence frame')
        frame = frames[0]
        raw = base64.b64decode(frame['base64'], validate=True)
        t.need(t.item(raw) == dict(bytes=frame['bytes'], sha256=frame['sha256']), 'Returned archive identity')
        with (attempt / 'evidence.tar.gz').open('xb') as stream:
            stream.write(raw)
        target = attempt / 'retrieved'
        t.unpack_evidence(raw, target)
        result.update(verify_return(target, manifest, completion[0]))
        result['status'] = 'PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:
        result['error'] = repr(exc)
    result['wall_seconds'] = time.monotonic() - tick
    t.save(attempt / 'result.json', result)
    print(json.dumps({key: value for key, value in result.items() if key != 'operation'}, indent=2))
    if 'operation' in result:
        print(json.dumps(result['operation'], indent=2))
    return 0 if result['status'] == 'PASS_COMPLETE_RETRIEVAL' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', type=Path, default=HERE.parent / 'candidate-selected-v1')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review', action='store_true')
    mode.add_argument('--launch-approved', action='store_true')
    args = parser.parse_args()
    if args.review:
        files, generated = payload(args.candidate)
        bootstrap()
        print(json.dumps(dict(status='PASS_LOCAL_PAYLOAD_REVIEW_ONLY', package_files=len(files) + 1,
            unpacked_bytes=sum(map(len, files.values())), selected_owners=generated['selected_owners'],
            bounds=remote.BOUNDS, predecessor_pins_bound=bool(PRIOR_RECEIPT and ACK_SHA),
            launch_admission_checked=False, required_prior_job=PRIOR_JOB,
            capacity_only=True, static_limit_bytes=remote.STATIC_LIMIT_BYTES,
            compiler_invocations=0, network_connections=0), indent=2))
    else:
        raise SystemExit(launch(args.candidate))
