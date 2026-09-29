"""One fresh compile-only operation, preserving evidence and VM no-stop hold."""
import argparse
import base64
import json
from pathlib import Path
import re
import subprocess
import time
import runtime_once as t
import static_init_once as s
import io_diagnostic_once as d

HERE = Path(__file__).resolve().parent
PRIOR = 'static-init-smoke-v1'
RECEIPT = 'd765aa1c066efbd2b5fa6d79ff9e3a74130187e63a06e9eb6bd2cd3f410b5ecd'


def bootstrap():
    code = s.bootstrap()
    code = d.replace_once(code, "str(root/'static_init_remote.py')", "str(root/'preloaded_compile_remote.py')")
    code = d.replace_once(code, 'child.wait(timeout=420)', 'child.wait(timeout=1440)')
    code = d.replace_once(code, "need(time.time()+480<deadline_epoch,'Smoke arrived with operation margin')",
                          "need(time.time()+1500<deadline_epoch,'Compile arrived with operation margin')")
    return code


def verify_prior():
    root = HERE / PRIOR
    r = json.loads((root / 'result.json').read_text())
    i = json.loads((root / 'intent.json').read_text())
    t.need(r['status'] == 'PASS_COMPLETE_RETRIEVAL' and r['receipt_sha256'] == RECEIPT, 'Prior receipt')
    complete = dict(job=r['job'], returncode=r['operation_returncode'],
                    guard_phase='awaiting_results', shutdown_armed=False)
    verified = s.verify_return(root / 'retrieved', i['manifest'], r['job'], complete)
    t.need(verified['receipt_sha256'] == RECEIPT
           and verified['operation']['status'] == 'PASS_STATIC_INITIALIZATION_SMOKE', 'Prior bytes and successful smoke')
    return dict(job=r['job'], namespace=i['manifest']['remote_namespace'], receipt=RECEIPT)


def freeze(attempt):
    old = verify_prior()
    project = HERE / 'preloaded_v1'
    files = {'source/' + p.relative_to(project / 'source').as_posix(): t.regular_bytes(p)
             for p in (project / 'source').rglob('*') if p.is_file()}
    t.need(len(files) == 1009, 'Eight original CSLs, ancestor manifest and 1000 tile modules')
    for name in ('initializer-manifest.json', 'elf_initializers.py'):
        files[name] = t.regular_bytes(project / name)
    initializer = json.loads(files['initializer-manifest.json'])
    t.need(initializer['schema'] == 'full3000-public-csl-preloaded-matrix-v1'
           and initializer['input_archive'] == dict(bytes=5405060, sha256=t.INPUT_SHA)
           and initializer['compile_source_receipt_sha256'] == t.COMPILE_RECEIPT,
           'Exact frozen initializer ancestry and input')
    t.need(set(initializer['sources']) == {n[7:] for n in files if n.startswith('source/')}
           and all(t.item(files['source/' + n]) == e for n, e in initializer['sources'].items()),
           'Complete generated source hashes')
    t.need(t.item(t.regular_bytes(project / 'generate.py')) == initializer['producer'], 'Generator identity')
    files['preloaded_compile_remote.py'] = t.regular_bytes(HERE / 'preloaded_compile_remote.py')
    proof_raw = t.regular_bytes(t.COMPILED / 'retrieval-manifest.json')
    t.need(t.sha(proof_raw) == t.COMPILE_RECEIPT, 'Original compile receipt')
    proof = json.loads(proof_raw)
    for name in ('process_support.py', 'elf_gate.py'):
        data = t.regular_bytes(t.COMPILED / name)
        t.need(t.item(data) == proof['files'][name], 'Pinned support ' + name)
        files[name] = data
    for name, data in files.items():
        if name.endswith('.py'):
            compile(data, name, 'exec')
    manifest = dict(remote_namespace='/home/ubuntu/qeq-full3000-operator-20260912-' + attempt.name,
                    deadline_epoch=time.time() + 2400, compile_seconds=1200, runtime_sessions=0,
                    matrix_source='compiled-initializers', prior_receipt_sha256=RECEIPT,
                    input_arrays_sha256=t.INPUT_SHA,
                    files={n: t.item(data) for n, data in files.items()})
    files['package-manifest.json'] = json.dumps(manifest, indent=2).encode()
    raw = t.pack(files)
    attempt.mkdir(exist_ok=False)
    with (attempt / 'package.tar.gz').open('xb') as f:
        f.write(raw)
    t.save(attempt / 'intent.json', dict(action='full3000_preloaded_compile_only', manifest=manifest,
                                        package_sha256=t.sha(raw), prior=old,
                                        arm_shutdown=False, automatic_retry=False))
    return raw, manifest, old


def launch(attempt):
    raw, m, old = freeze(attempt)
    job = attempt.name + '-full3000-operator'
    code = '\n'.join(['namespace=' + repr(m['remote_namespace']), 'job=' + repr(job),
        'prior_job=' + repr(old['job']), 'prior_namespace=' + repr(old['namespace']),
        'prior_receipt=' + repr(old['receipt']), 'guard_sha=' + repr(t.GUARD_SHA),
        'deadline_epoch=' + repr(m['deadline_epoch']), 'package_sha=' + repr(t.sha(raw)),
        'package64=' + repr(base64.b64encode(raw).decode()), bootstrap()])
    compile(code, 'preloaded-compile-bootstrap', 'exec')
    with (attempt / 'bootstrap.py').open('x', encoding='utf8') as f:
        f.write(code)
    for name, path in [('launch-source.py', Path(__file__)), ('transport-source.py', Path(t.__file__)),
                       ('smoke-source.py', Path(s.__file__)), ('handoff-source.py', Path(d.__file__))]:
        with (attempt / name).open('xb') as f:
            f.write(path.read_bytes())
    start = time.monotonic()
    result = dict(status='FAIL_TRANSPORT', ssh_processes_requested=1, returncode=None,
                  arm_shutdown=False, automatic_retry=False)
    try:
        with (attempt / 'stdout.txt').open('xb') as out, (attempt / 'stderr.txt').open('xb') as err:
            p = subprocess.run(t.SSH, input=code.encode(), stdout=out, stderr=err, timeout=1800)
        result['returncode'] = p.returncode
        t.need(p.returncode == 0, 'SSH failed, no retry')
        lines = (attempt / 'stdout.txt').read_text().splitlines()
        frames = [json.loads(line[9:]) for line in lines if line.startswith('EVIDENCE ')]
        complete = [json.loads(line[9:]) for line in lines if line.startswith('COMPLETE ')]
        registered = [line[11:] for line in lines if line.startswith('REGISTERED ')]
        t.need(len(frames) == len(complete) == 1 and registered == [job], 'One complete registered evidence frame')
        payload = frames[0]
        data = base64.b64decode(payload['base64'], validate=True)
        t.need(t.item(data) == dict(bytes=payload['bytes'], sha256=payload['sha256']), 'Archive bytes')
        with (attempt / 'evidence.tar.gz').open('xb') as f:
            f.write(data)
        target = attempt / 'retrieved'
        t.unpack_evidence(data, target)
        result.update(s.verify_return(target, m, job, complete[0]))
        result['status'] = 'PASS_COMPLETE_RETRIEVAL'
    except BaseException as e:
        result['error'] = repr(e)
    result['wall_seconds'] = time.monotonic() - start
    t.save(attempt / 'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_COMPLETE_RETRIEVAL' else 2


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--attempt', required=True)
    args = ap.parse_args()
    if not re.fullmatch(r'preloaded-compile-v[1-9][0-9]*', args.attempt):
        ap.error('Fresh preloaded-compile-vN required')
    raise SystemExit(launch(HERE / args.attempt))
