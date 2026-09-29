"""One fresh ordinary-only specialization compile; no remote work on import/review."""
import argparse
import ast
import base64
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
RESIDENT = WORKSPACE / 'continuation_research_20260914/resident_pcg_v1'
sys.path.insert(0, str(RESIDENT / 'memory_probe_v1'))
import probe_once as paired
t = paired.t
handoff = paired.handoff


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


remote = module(HERE / 'remote_once.py', 'ordinary_outline_remote')
SSH = list(paired.SSH)
t.need(SSH[-2] == 'ubuntu@13.60.206.150', 'Known predecessor SSH target before address-only adaptation')
SSH[-2] = 'ubuntu@13.60.240.29'
SOURCE_PARENT = RESIDENT / 'outline_inspect_v1/compile-v1'
PRIOR = WORKSPACE / 'continuation_research_20260915/resident_vector_v1/compile-v1'
PRIOR_LAUNCH = RESIDENT / 'outline_inspect_v1/launch_once.py'
PRIOR_LAUNCH_SHA = '37d4f36505855da315fa5c8c87bbb4c4407734a5a7c7a0529bdb8b76ec72361f'
PRIOR_ACK = WORKSPACE / 'continuation_research_20260915/resident_vector_v1/acknowledgement-v1/result.json'
PRIOR_ACK_SHA = 'bc3cf6ff92310dea51d8323b2eced9772606faf3de8060e1f57dcd5f2bfbfb03'
PRIOR_JOB = 'resident-vector-outline-compile-v1-20260915'
PRIOR_NAMESPACE = '/home/ubuntu/qeq-resident-pcg-vector-outline-20260915-compile-v1'
SESSION_DEADLINE_UTC = '2026-09-15T13:15:00Z'
SESSION_DEADLINE_EPOCH = 1789478100


class PayloadView:
    def __init__(self, files, name=''):
        self.files, self.name = files, name

    def __truediv__(self, other):
        return PayloadView(self.files, (self.name + '/' + str(other)).strip('/'))

    def read_bytes(self):
        return self.files[self.name]

    def read_text(self):
        return self.read_bytes().decode('utf8')


def original_verify_return():
    """Reuse the exact pinned prior verifier; avoid variant-name import collisions."""
    raw = t.regular_bytes(PRIOR_LAUNCH)
    t.need(t.sha(raw) == PRIOR_LAUNCH_SHA, 'Pinned original verifier source')
    tree = ast.parse(raw)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'verify_return']
    t.need(len(nodes) == 1, 'Exactly one original verification function')
    namespace = dict(json=json, t=t)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(PRIOR_LAUNCH), 'exec'), namespace)
    return namespace['verify_return']


def verify_return(target, manifest, job, complete):
    return original_verify_return()(target, manifest, job, complete)


def prior():
    r = json.loads(t.regular_bytes(PRIOR / 'result.json'))
    intended = json.loads(t.regular_bytes(PRIOR / 'intent.json'))['manifest']
    t.need(r['status'] == 'PASS_COMPLETE_RETRIEVAL' and r['receipt_sha256'] == remote.PRIOR_RECEIPT
           and r['job'] == PRIOR_JOB and intended['remote_namespace'] == PRIOR_NAMESPACE, 'Exact latest prior receipt')
    complete = dict(job=PRIOR_JOB, returncode=r['operation_returncode'], guard_phase='awaiting_results', shutdown_armed=False)
    proof = verify_return(PRIOR / 'retrieved', intended, PRIOR_JOB, complete)
    op = proof['operation']
    t.need(proof['receipt_sha256'] == remote.PRIOR_RECEIPT and op['compile_labels'] == ['pilot']
           and op['status'] == 'PASS_OUTLINE_OBJECT_CAPTURE_ONLY' and op['compile_passed'] is False
           and op['known_terminated'] is True and op['runtime_sessions_requested'] == op['scientific_entrypoints'] == 0,
           'Prior failed compile fully accounted, no runtime')
    raw = t.regular_bytes(PRIOR_ACK)
    t.need(t.sha(raw) == PRIOR_ACK_SHA, 'Pinned local prior acknowledgement')
    ack = json.loads(raw)
    t.need(ack['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['job'] == PRIOR_JOB
           and ack['receipt_sha256'] == remote.PRIOR_RECEIPT and ack['all_jobs_received'] is True,
           'Prior was already acknowledged; never acknowledge it again')
    return dict(job=PRIOR_JOB, namespace=PRIOR_NAMESPACE, receipt=remote.PRIOR_RECEIPT,
                local_acknowledgement_sha256=PRIOR_ACK_SHA)


def source_parent():
    """Authenticate the complete measured inspect-only source parent."""
    r = json.loads(t.regular_bytes(SOURCE_PARENT / 'result.json'))
    intended = json.loads(t.regular_bytes(SOURCE_PARENT / 'intent.json'))['manifest']
    t.need(r['status'] == 'PASS_COMPLETE_RETRIEVAL' and r['receipt_sha256'] == remote.SOURCE_RECEIPT,
           'Exact measured inspect-only source receipt')
    complete = dict(job=r['job'], returncode=r['operation_returncode'], guard_phase='awaiting_results', shutdown_armed=False)
    proof = verify_return(SOURCE_PARENT / 'retrieved', intended, r['job'], complete)
    t.need(proof['receipt_sha256'] == remote.SOURCE_RECEIPT and proof['operation']['compile_labels'] == ['pilot']
           and proof['operation']['status'] == 'PASS_OUTLINE_OBJECT_CAPTURE_ONLY'
           and proof['operation']['compile_passed'] is False,
           'Complete inspect-only source custody; failed compile not promoted to fit')
    return intended

def payload(candidate):
    old = prior()
    intended = source_parent()
    graw = t.regular_bytes(candidate / 'manifest.json')
    generated = json.loads(graw)
    parent = {n[len('pilot/source/'):]: v for n, v in intended['files'].items() if n.startswith('pilot/source/')}
    actual = {}
    for p in (candidate / 'source').rglob('*'):
        t.need(not p.is_symlink(), 'No source links')
        if p.is_file():
            actual[p.relative_to(candidate / 'source').as_posix()] = t.regular_bytes(p)
    t.need({n: t.item(v) for n, v in actual.items()} == generated['source_files'], 'Closed generated inventory')
    t.need(set(actual) == set(parent) and len(actual) == 1010, 'Original selected source set')
    files = {'pilot/source/' + n: raw for n, raw in actual.items()}
    files['generation-manifest.json'] = graw
    files['parent-source-inventory.json'] = json.dumps(parent, indent=2).encode()
    remote.validate_source(dict(files={n: t.item(v) for n, v in files.items()}), PayloadView(files))
    for name in ('process_support.py', 'elf_initializers.py', 'elf_gate.py', 'initializer-manifest.json'):
        raw = t.regular_bytes(SOURCE_PARENT / 'retrieved' / name)
        t.need(t.item(raw) == intended['files'][name], 'Preserved qualified helper ' + name)
        files[name] = raw
    raw = t.regular_bytes(SOURCE_PARENT / 'retrieved/paired_probe.py')
    t.need(t.sha(raw) == remote.LIB_SHA, 'Exact paired capture library')
    files['paired_probe.py'] = raw
    files['remote_once.py'] = t.regular_bytes(HERE / 'remote_once.py')
    files['provenance/generation.py'] = t.regular_bytes(HERE / 'generation.py')
    for name, raw in files.items():
        t.safe_name(name)
        if name.endswith('.py'):
            compile(raw, name, 'exec')
    t.need(len(files) + 1 <= 2048, 'Bounded source package')
    return files, old, generated


def bootstrap():
    """Resume after completed receipt acknowledgement, with no old-job mutation."""
    code = t.BOOTSTRAP
    replace = handoff.replace_once
    code = replace(code, "('cslc','simfab','simulator','apptainer','singularity')",
                   "('cslc','ld.lld','simfab','simulator','apptainer','singularity')")
    code = replace(code, "need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')", """
need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')
need(prior_job in state['state']['jobs'] and state['state']['jobs'][prior_job]['phase']=='received'
     and state['state']['jobs'][prior_job]['receipt_sha256']==prior_receipt,'Exact prior already received')
oldroot=P(prior_namespace)
need(oldroot.parent==P('/home/ubuntu') and oldroot.is_dir() and not oldroot.is_symlink()
     and oldroot.stat().st_uid==1000,'Preserved prior namespace identity')
oldreceipt=oldroot/'retrieval-manifest.json'
need(oldreceipt.is_file() and not oldreceipt.is_symlink() and digest(oldreceipt)==prior_receipt,
     'Preserved prior receipt equals verified local evidence')
""")
    code = replace(code, "need(time.time()+1500<deadline_epoch,'Package arrived with operation margin')",
                   "need(time.time()+540<deadline_epoch,'Scalar diagnostic operation margin')")
    code = replace(code, "subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)", """
started=json.loads(subprocess.check_output(guard+['begin',job],timeout=30))
need(started['state']['jobs'][job]['phase']=='active' and started['state']['requested'] is False
     and started['state']['deadline_uptime'] is None and started['would_request_poweroff'] is False,
     'New durable job disarms shutdown before namespace writes')
need({k:v for k,v in started['state']['jobs'].items() if k!=job}==state['state']['jobs'],
     'All preserved jobs unchanged')
""")
    code = replace(code, "str(root/'runtime_remote.py')", "str(root/'remote_once.py')")
    code = replace(code, 'child.wait(timeout=1440)', 'child.wait(timeout=480)')
    code = replace(code, "need(operation['compile_invocations']==0,'Runtime-only scope')",
                   "labels=operation['compile_labels']\n"
                   "need(labels in ([],['pilot']) and operation['compile_invocations']==len(labels),'At most one pilot compiler')\n"
                   "need(operation['runtime_sessions_requested']==0 and operation['scientific_entrypoints']==0,'Compile-only stub-grid scope')\n"
                   "if labels:\n"
                   "    need(json.loads((root/'logs/pilot.status.json').read_text())['known_terminated'] is True,'Compiler custody')")
    compile(code, 'ordinary-specialized-bootstrap', 'exec')
    return code


def launch(candidate, attempt):
    t.need(attempt.resolve() == HERE / 'compile-v1' and not attempt.exists(), 'Only fresh compile-v1 is reviewed')
    t.need(time.time() + remote.BOUNDS['transport_seconds'] < SESSION_DEADLINE_EPOCH,
           'Sufficient bounded session time before preparation')
    files, old, generated = payload(candidate)
    manifest = dict(schema='resident-pcg-ordinary-specialized-compile-v1',
                    remote_namespace='/home/ubuntu/qeq-resident-pcg-ordinary-specialized-20260915-' + attempt.name,
                    deadline_epoch=min(time.time() + 1000, SESSION_DEADLINE_EPOCH),
                    session_deadline_utc=SESSION_DEADLINE_UTC, session_deadline_epoch=SESSION_DEADLINE_EPOCH,
                    bounds=remote.BOUNDS, params=paired.PARAMS,
                    selected_owners=paired.OWNERS, collector=paired.COLLECTOR, compile_invocations_max=1,
                    runtime_sessions=0, scientific_entrypoints=0, prior_receipt_sha256=remote.PRIOR_RECEIPT,
                    source_lineage_receipt_sha256=remote.SOURCE_RECEIPT,
                    files={n: t.item(v) for n, v in files.items()})
    files['package-manifest.json'] = json.dumps(manifest, indent=2).encode()
    raw = t.pack(files)
    job = 'resident-ordinary-specialized-' + attempt.name + '-20260915'
    code = '\n'.join(['namespace=' + repr(manifest['remote_namespace']), 'job=' + repr(job),
                      'prior_job=' + repr(old['job']), 'prior_namespace=' + repr(old['namespace']),
                      'prior_receipt=' + repr(old['receipt']), 'guard_sha=' + repr(t.GUARD_SHA),
                      'deadline_epoch=' + repr(manifest['deadline_epoch']), 'package_sha=' + repr(t.sha(raw)),
                      'package64=' + repr(base64.b64encode(raw).decode()), bootstrap()])
    compile(code, 'ordinary-specialized-launch', 'exec')
    attempt.mkdir(exist_ok=False)
    with (attempt / 'package.tar.gz').open('xb') as f:
        f.write(raw)
    t.save(attempt / 'intent.json', dict(action='one_ordinary_mode_specialization_compile_only', manifest=manifest,
                                       prior=old, command=SSH, package_sha256=t.sha(raw),
                                       ssh_processes_requested=1, automatic_retry=False, arm_shutdown=False,
                                       acknowledge_prior=False, session_deadline_utc=SESSION_DEADLINE_UTC,
                                       session_deadline_epoch=SESSION_DEADLINE_EPOCH))
    with (attempt / 'bootstrap.py').open('x', encoding='utf8') as f:
        f.write(code)
    for name, path in [('launch-source.py', Path(__file__)), ('transport-source.py', Path(t.__file__)),
                       ('handoff-source.py', Path(handoff.__file__)), ('paired-source.py', Path(paired.__file__)),
                       ('verifier-source.py', PRIOR_LAUNCH)]:
        with (attempt / name).open('xb') as f:
            f.write(t.regular_bytes(path))
    result = dict(status='FAIL_TRANSPORT', ssh_processes_requested=1, automatic_retry=False, arm_shutdown=False)
    tick = time.monotonic()
    try:
        t.need(time.time() + remote.BOUNDS['transport_seconds'] < SESSION_DEADLINE_EPOCH,
               'Sufficient bounded session time immediately before sole SSH process')
        with (attempt / 'stdout.txt').open('xb') as out, (attempt / 'stderr.txt').open('xb') as err:
            process = subprocess.run(SSH, input=code.encode(), stdout=out, stderr=err, timeout=660)
        result['returncode'] = process.returncode
        t.need(process.returncode == 0, 'SSH failed; no retry')
        frames, completes, registered = [], [], []
        for line in (attempt / 'stdout.txt').read_text().splitlines():
            if line.startswith('EVIDENCE '):
                frames.append(json.loads(line[9:]))
            elif line.startswith('COMPLETE '):
                completes.append(json.loads(line[9:]))
            elif line.startswith('REGISTERED '):
                registered.append(line[11:])
        t.need(len(frames) == len(completes) == 1 and registered == [job], 'Exactly one complete evidence frame')
        frame = frames[0]
        data = base64.b64decode(frame['base64'], validate=True)
        t.need(t.item(data) == dict(bytes=frame['bytes'], sha256=frame['sha256']), 'Archive identity')
        with (attempt / 'evidence.tar.gz').open('xb') as f:
            f.write(data)
        target = attempt / 'retrieved'
        t.unpack_evidence(data, target)
        result.update(verify_return(target, manifest, job, completes[0]))
        result['status'] = 'PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:
        result['error'] = repr(exc)
    result['wall_seconds'] = time.monotonic() - tick
    t.save(attempt / 'result.json', result)
    print(json.dumps({k: v for k, v in result.items() if k != 'operation'}, indent=2))
    if 'operation' in result:
        print(json.dumps({k: result['operation'][k] for k in ('status', 'compile_invocations', 'compile_passed')
                          if k in result['operation']}, indent=2))
    return 0 if result['status'] == 'PASS_COMPLETE_RETRIEVAL' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate', type=Path, default=HERE / 'candidate-v1')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review', action='store_true')
    mode.add_argument('--launch-approved', action='store_true')
    parser.add_argument('--attempt', default='compile-v1')
    args = parser.parse_args()
    if args.attempt != 'compile-v1':
        parser.error('Only fresh compile-v1 is reviewed')
    if args.review:
        files, old, generated = payload(args.candidate)
        bootstrap()
        print(json.dumps(dict(status='PASS_LOCAL_PAYLOAD_REVIEW_ONLY', files=len(files) + 1,
                              unpacked_bytes=sum(map(len, files.values())), output_kernel=generated['output_kernel'],
                              prior=old, bounds=remote.BOUNDS, network_connections=0, compiler_invocations=0), indent=2))
    else:
        raise SystemExit(launch(args.candidate, HERE / args.attempt))
