"""One exact-build I/O diagnostic with durable prior-job handoff; no retry."""
import argparse
import base64
import json
from pathlib import Path
import re
import subprocess
import time
import runtime_once as transport

HERE = Path(__file__).resolve().parent
BOUNDS = dict(runtime_seconds=180, runner_seconds=240, outer_seconds=300,
              transport_seconds=480, trace_limit_bytes=16 * 1024 * 1024)


def replace_once(text, before, after):
    transport.need(text.count(before) == 1, 'Exact reviewed bootstrap anchor')
    return text.replace(before, after, 1)


def bootstrap():
    code = transport.BOOTSTRAP
    code = replace_once(code, "need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')", r"""
pending={n:v for n,v in state['state']['jobs'].items() if v['phase']!='received'}
need(set(pending)=={prior_job} and pending[prior_job]['phase']=='awaiting_results','Only authenticated prior job may await results')
oldroot=P(prior_namespace)
need(oldroot.parent==P('/home/ubuntu') and oldroot.is_dir() and not oldroot.is_symlink()
     and oldroot.stat().st_uid==1000,'Preserved prior namespace identity')
oldreceipt=oldroot/'retrieval-manifest.json'
need(oldreceipt.is_file() and not oldreceipt.is_symlink() and digest(oldreceipt)==prior_receipt,
     'Remote receipt equals fully verified local prior evidence')
""")
    code = replace_once(code, "need(time.time()+1500<deadline_epoch,'Package arrived with operation margin')",
                        "need(time.time()+360<deadline_epoch,'Diagnostic arrived with operation margin')")
    code = replace_once(code, "subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)\nroot.mkdir(mode=0o700)", r"""
subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)
# The durable new active job precedes the prior receipt acknowledgement. Even
# controller failure after received cannot start a shutdown countdown.
ack=json.loads(subprocess.check_output(guard+['received',prior_job,'--receipt',prior_receipt],timeout=30))
need(ack['state']['jobs'][job]['phase']=='active','Durable diagnostic job remains active')
need(ack['state']['jobs'][prior_job]['phase']=='received'
     and ack['state']['jobs'][prior_job]['receipt_sha256']==prior_receipt,'Prior receipt acknowledged exactly')
need(ack['state']['phase']=='blocked' and ack['state']['deadline_uptime'] is None
     and ack['would_request_poweroff'] is False,'Active diagnostic prevents shutdown arming')
root.mkdir(mode=0o700)
""")
    code = replace_once(code, "str(root/'runtime_remote.py')", "str(root/'io_diagnostic_remote.py')")
    code = replace_once(code, 'child.wait(timeout=1440)', 'child.wait(timeout=300)')
    compile(code, 'diagnostic-bootstrap', 'exec')
    return code


def verify_prior(prior_name):
    transport.need(re.fullmatch(r'runtime-v[1-9][0-9]*', prior_name), 'Prior runtime-vN required')
    root = HERE / prior_name
    result = json.loads((root / 'result.json').read_text())
    transport.need(result['status'] == 'PASS_COMPLETE_RETRIEVAL', 'Prior complete retrieval required')
    intent = json.loads((root / 'intent.json').read_text())
    job = prior_name + '-full3000-operator'
    namespace = '/home/ubuntu/qeq-full3000-operator-20260912-' + prior_name
    transport.need(result['job'] == job and intent['manifest']['remote_namespace'] == namespace,
                   'Exact prior job and namespace')
    complete = dict(job=job, returncode=result['operation_returncode'],
                    guard_phase='awaiting_results', shutdown_armed=False)
    replay = transport.verify_return(root / 'retrieved', intent['manifest'], job, complete)
    transport.need(replay['receipt_sha256'] == result['receipt_sha256'], 'Prior receipt has not changed')
    return dict(job=job, namespace=namespace, receipt_sha256=replay['receipt_sha256'],
                operation_returncode=result['operation_returncode'],
                local_prior_result_sha256=transport.sha((root / 'result.json').read_bytes()))


def payload_files():
    compiled = transport.COMPILED
    proof = transport.regular_bytes(compiled / 'retrieval-manifest.json')
    transport.need(transport.sha(proof) == transport.COMPILE_RECEIPT, 'Pinned compile receipt')
    previous = json.loads(proof)
    expected = {n:e for n,e in previous['files'].items() if n.startswith('build/')}
    actual = set()
    for p in (compiled / 'build').rglob('*'):
        transport.need(not p.is_symlink(), 'No compiled build symlink')
        if p.is_file():
            actual.add(p.relative_to(compiled).as_posix())
    transport.need(set(expected) == actual and len(actual) == 1018, 'Exact preserved compiled inventory')
    files = {}
    for name, entry in expected.items():
        data = transport.regular_bytes(compiled / name)
        transport.need(transport.item(data) == entry, 'Preserved compiled bytes: ' + name)
        files[name] = data
    files['provenance/compile-retrieval-manifest.json'] = proof
    for destination, source in (('provenance/compile-memory.json', 'memory.json'),
                                ('process_support.py', 'process_support.py'), ('elf_gate.py', 'elf_gate.py')):
        data = transport.regular_bytes(compiled / source)
        transport.need(transport.item(data) == previous['files'][source], 'Preserved support: ' + source)
        files[destination] = data
    for name in ('io_diagnostic_driver.py', 'io_diagnostic_remote.py'):
        files[name] = transport.regular_bytes(HERE / name)
        compile(files[name], name, 'exec')
    transport.need(not any('fixture' in n or 'oracle' in n or n.endswith('.csl') for n in files),
                   'No chemical fixture, oracle or compiler sources')
    return files


def freeze(attempt, prior_name):
    transport.need(re.fullmatch(r'io-diagnostic-v[1-9][0-9]*', attempt.name), 'Fresh diagnostic-vN name')
    prior = verify_prior(prior_name)
    files = payload_files()
    manifest = dict(remote_namespace='/home/ubuntu/qeq-full3000-operator-20260912-' + attempt.name,
         deadline_epoch=time.time() + 780, bounds=BOUNDS, compile_invocations=0,
         runtime_sessions=1, full_solver=False, automatic_retry=False,
         prior_receipt_sha256=prior['receipt_sha256'], compile_receipt_sha256=transport.COMPILE_RECEIPT,
         files={n:transport.item(v) for n,v in files.items()})
    files['package-manifest.json'] = json.dumps(manifest, indent=2).encode()
    raw = transport.pack(files)
    attempt.mkdir(exist_ok=False)
    with (attempt / 'package.tar.gz').open('xb') as f:
        f.write(raw)
    transport.save(attempt / 'intent.json', dict(action='tiny_exact_build_io_diagnostic',
         command=transport.SSH, package_sha256=transport.sha(raw), manifest=manifest,
         job=attempt.name + '-full3000-operator', prior=prior,
         handoff='Begin new durable active job before prior received acknowledgement',
         acknowledge_current_guard=False, arm_shutdown=False))
    return raw, manifest, prior


def launch(attempt, prior_name):
    raw, manifest, prior = freeze(attempt, prior_name)
    job = attempt.name + '-full3000-operator'
    code = '\n'.join((
        'namespace=' + repr(manifest['remote_namespace']), 'job=' + repr(job),
        'prior_job=' + repr(prior['job']), 'prior_namespace=' + repr(prior['namespace']),
        'prior_receipt=' + repr(prior['receipt_sha256']), 'guard_sha=' + repr(transport.GUARD_SHA),
        'deadline_epoch=' + repr(manifest['deadline_epoch']), 'package_sha=' + repr(transport.sha(raw)),
        'package64=' + repr(base64.b64encode(raw).decode()), bootstrap()))
    compile(code, 'diagnostic-launch-bootstrap', 'exec')
    with (attempt / 'bootstrap.py').open('x', encoding='utf8') as f:
        f.write(code)
    with (attempt / 'launch-source.py').open('xb') as f:
        f.write(Path(__file__).read_bytes())
    with (attempt / 'transport-source.py').open('xb') as f:
        f.write(Path(transport.__file__).read_bytes())
    started = time.monotonic()
    record = dict(status='FAIL_TRANSPORT', returncode=None, ssh_processes_requested=1,
                  compile_invocations=0, prior_receipt_sha256=prior['receipt_sha256'],
                  acknowledge_current_guard=False, arm_shutdown=False)
    process = None
    try:
        with (attempt / 'stdout.txt').open('xb') as out, (attempt / 'stderr.txt').open('xb') as err:
            process = subprocess.Popen(transport.SSH, stdin=subprocess.PIPE, stdout=out, stderr=err)
            try:
                process.communicate(code.encode(), timeout=BOUNDS['transport_seconds'])
            except subprocess.TimeoutExpired:
                process.kill(); process.wait(timeout=5)
                raise RuntimeError('Diagnostic transport timeout; remote state unknown; no retry')
        record['returncode'] = process.returncode
        transport.need(process.returncode == 0, 'Diagnostic SSH failed; no retry')
        lines = (attempt / 'stdout.txt').read_text().splitlines()
        payloads = [json.loads(line[9:]) for line in lines if line.startswith('EVIDENCE ')]
        complete = [json.loads(line[9:]) for line in lines if line.startswith('COMPLETE ')]
        registered = [line[11:] for line in lines if line.startswith('REGISTERED ')]
        transport.need(len(payloads) == len(complete) == 1 and registered == [job], 'One complete registered capture')
        spec = payloads[0]
        raw = base64.b64decode(spec['base64'], validate=True)
        transport.need(transport.item(raw) == dict(bytes=spec['bytes'], sha256=spec['sha256']), 'Returned archive identity')
        with (attempt / 'evidence.tar.gz').open('xb') as f:
            f.write(raw)
        target = attempt / 'retrieved'
        transport.unpack_evidence(raw, target)
        record.update(transport.verify_return(target, manifest, job, complete[0]))
        record['status'] = 'PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:
        record['error'] = repr(exc)
        if process is not None:
            record['returncode'] = process.poll()
    record['wall_seconds'] = time.monotonic() - started
    transport.save(attempt / 'result.json', record)
    print(json.dumps(record, indent=2))
    return 0 if record['status'] == 'PASS_COMPLETE_RETRIEVAL' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--attempt', required=True)
    parser.add_argument('--prior-attempt', default='runtime-v1')
    args = parser.parse_args()
    if not re.fullmatch(r'io-diagnostic-v[1-9][0-9]*', args.attempt):
        parser.error('Fresh io-diagnostic-vN required')
    raise SystemExit(launch(HERE / args.attempt, args.prior_attempt))
