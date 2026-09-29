"""Runtime-only exact initialized-build transport with durable guard handoff."""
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
INPUT_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
PERMUTATION_SHA = '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182'
INITIALIZER_SHA = 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
BOUNDS = dict(runtime_seconds=1800, runner_seconds=1980, outer_seconds=2040,
              transport_seconds=2280, trace_limit_bytes=16 * 1024**2)


def bootstrap():
    code = d.bootstrap()
    code = d.replace_once(code, "str(root/'io_diagnostic_remote.py')", "str(root/'permutation_ordinary_runtime_remote.py')")
    code = d.replace_once(code, 'try:rc=child.wait(timeout=300)', r'''
def monitored_wait():
    end=time.monotonic()+2040
    next_report=time.monotonic()+60
    while child.poll() is None:
        remaining=end-time.monotonic()
        if remaining<=0:
            raise subprocess.TimeoutExpired(child.args,2040)
        try:child.wait(timeout=min(10,remaining))
        except subprocess.TimeoutExpired:pass
        if child.poll() is None and time.monotonic()>=next_report:
            stage=None
            log=root/'logs/runtime.stderr'
            if log.is_file() and not log.is_symlink():
                with log.open('rb') as f:
                    f.seek(max(0,log.stat().st_size-4096))
                    tail=f.read(4096).decode('utf8',errors='replace')
                for line in tail.splitlines():
                    try:value=json.loads(line)
                    except (ValueError,TypeError):continue
                    if isinstance(value,dict) and 'stage' in value:stage=value
            print('PROGRESS '+json.dumps(dict(runner_active=True,last_host_stage=stage,
                  note='Partial orchestration observation; no numerical verdict')),flush=True)
            next_report=time.monotonic()+60
    return child.returncode
try:rc=monitored_wait()
''')
    return d.replace_once(code, "need(time.time()+360<deadline_epoch,'Diagnostic arrived with operation margin')",
                           "need(time.time()+2100<deadline_epoch,'Runtime arrived with operation margin')")


def verify_compile(root):
    t.need(root.resolve() == (HERE / 'permutation-compile-v1').resolve(), 'Exact candidate compile attempt')
    r = json.loads(t.regular_bytes(root / 'result.json'))
    i = json.loads(t.regular_bytes(root / 'intent.json'))
    t.need(r['status'] == 'PASS_COMPLETE_RETRIEVAL' and r['operation_returncode'] == 0
           and r['returncode'] == 0 and r['ssh_processes_requested'] == 1,
           'Complete candidate compile retrieval')
    complete = dict(job=r['job'], returncode=0, guard_phase='awaiting_results', shutdown_armed=False)
    verified = s.verify_return(root / 'retrieved', i['manifest'], r['job'], complete)
    op = verified['operation']
    compiler = json.loads(t.regular_bytes(root / 'retrieved/logs/compile.status.json'))
    memory = json.loads(t.regular_bytes(root / 'retrieved/memory.json'))
    initialized = json.loads(t.regular_bytes(root / 'retrieved/initialized-memory.json'))
    t.need(verified['receipt_sha256'] == r['receipt_sha256']
           and r['job'] == 'permutation-compile-v1-full3000-operator'
           and i['manifest']['remote_namespace'] == '/home/ubuntu/qeq-full3000-operator-20260912-permutation-compile-v1'
           and op['status'] == 'PASS_COMPILED_PERMUTED_OPERATOR'
           and op['compile_invocations'] == 1 and op['runtime_sessions_requested'] == 0
           and op['scientific_entrypoints'] == 0 and op['input_arrays_sha256'] == INPUT_SHA
           and op['permutation_seed'] == 0 and op['representation'] == 'symmetric-seed0-permutation'
           and compiler['known_terminated'] is True and compiler['returncode'] == 0,
           'Successful exact candidate compilation with resolved process custody')
    t.need(memory['stored_compute_images'] == op['stored_compute_images'] == 1000
           and memory['max_low_memory_end'] == op['max_low_memory_end'] <= 49152
           and initialized['status'] == 'PASS_FULL3000_COMPILED_PERMUTED_MATRIX_INITIALIZERS'
           and initialized['compute_images'] == 1000
           and initialized['logical_elements_checked'] == 3108000
           and initialized['matrix_bytes_checked'] == 8976000,
           'All candidate images and exact initialized matrix qualified')
    t.need(i['manifest']['input_arrays_sha256'] == INPUT_SHA
           and i['manifest']['initializer_manifest_sha256'] == INITIALIZER_SHA
           and i['manifest']['permutation_archive_sha256'] == PERMUTATION_SHA
           and i['manifest']['params']['max_local_nnz'] == 1380,
           'Candidate input, permutation and capacity identity')
    return dict(job=r['job'], namespace=i['manifest']['remote_namespace'], receipt=r['receipt_sha256'])


def freeze(attempt, compiled_attempt, prelaunch_path):
    t.need(re.fullmatch(r'permutation-ordinary-runtime-v[1-9][0-9]*', attempt.name), 'Fresh scoped runtime namespace')
    prior = verify_compile(compiled_attempt)
    compiled = compiled_attempt / 'retrieved'
    preflight = t.check_preflight(HERE / 'numerical-oracle-v1/manifest.json')
    audit_raw = t.regular_bytes(prelaunch_path)
    audit = json.loads(audit_raw)
    t.need(audit['status'] == 'PASS_PERMUTED_ORDINARY_PRELAUNCH_AUDIT'
           and audit['compile_receipt_sha256'] == prior['receipt']
           and audit['input_arrays_sha256'] == INPUT_SHA
           and audit['source_ancestry_verified'] is True
           and audit['permutation_sha256'] == PERMUTATION_SHA
           and audit['numerical_preflight_sha256'] == preflight['sha256'],
           'Independent source, initializer and numerical prelaunch audit')
    proof_raw = t.regular_bytes(compiled / 'retrieval-manifest.json')
    proof = json.loads(proof_raw)
    files = {}
    for name, entry in proof['files'].items():
        if name.startswith('build/'):
            data = t.regular_bytes(compiled / name)
            t.need(t.item(data) == entry, 'New compiled bytes ' + name)
            files[name] = data
    actual = {p.relative_to(compiled).as_posix() for p in (compiled / 'build').rglob('*') if p.is_file()}
    t.need(actual == set(files), 'Closed exact compiled build')
    files['provenance/compile-retrieval-manifest.json'] = proof_raw
    files['provenance/prelaunch-audit.json'] = audit_raw
    for dest, src in [('process_support.py', 'process_support.py'), ('elf_gate.py', 'elf_gate.py'),
                      ('elf_initializers.py', 'elf_initializers.py'), ('initializer-manifest.json', 'initializer-manifest.json'),
                      ('provenance/compile-memory.json', 'memory.json'),
                      ('provenance/initialized-memory.json', 'initialized-memory.json'),
                      ('permutation.npz', 'permutation.npz'),
                      ('provenance/compile-operation.json', 'operation.json'),
                      ('provenance/compile-status.json', 'logs/compile.status.json')]:
        data = t.regular_bytes(compiled / src)
        t.need(t.item(data) == proof['files'][src], 'Exact compiler evidence ' + src)
        files[dest] = data
    t.need(t.item(files['elf_initializers.py']) == audit['initializer_inspector'], 'Reviewed exact candidate initializer inspector')
    t.need(t.sha(files['permutation.npz']) == PERMUTATION_SHA, 'Compiled candidate permutation')
    for dest, src in [('simulator_driver.py', 'permutation_known_answer_v1/driver.py'),
                      ('protocol_validation.py', 'permutation_known_answer_v1/protocol_validation.py'),
                      ('permutation_ordinary_runtime_remote.py', 'permutation_ordinary_runtime_remote.py'),
                      ('qualification-gate.md', 'permutation_known_answer_v1/GATE.md'),
                      ('fixture/manifest.json', 'partition_candidate_v1/input-v1/manifest.json'),
                      ('fixture/arrays.npz', 'partition_candidate_v1/input-v1/arrays.npz')]:
        files[dest] = t.regular_bytes(HERE / src)
    t.need(t.item(files['simulator_driver.py']) == audit['driver']
           and t.item(t.regular_bytes(HERE / 'permutation_known_answer_v1/audit.py')) == audit['capture_audit'],
           'Driver and numerical capture audit remain as prospectively reviewed')
    t.need(t.item(files['protocol_validation.py']) == audit['protocol_checker']
           and t.item(files['qualification-gate.md']) == audit['qualification_gate']
           and t.item(t.regular_bytes(HERE / 'permutation_known_answer_v1/audit_attempt.py')) == audit['source_inspector'],
           'All prospective qualification sources remain unchanged')
    t.need(audit['build_files'] == {n: e for n, e in proof['files'].items() if n.startswith('build/')}
           and audit['initialized_memory_sha256'] == t.sha(files['provenance/initialized-memory.json'])
           and audit['initializer_manifest_sha256'] == t.sha(files['initializer-manifest.json']),
           'Prelaunch proof binds complete new build and initialized matrix')
    t.need(t.item(files['fixture/arrays.npz']) == dict(bytes=5508605, sha256=INPUT_SHA), 'Exact input fixture')
    for name, data in files.items():
        if name.endswith('.py'):
            compile(data, name, 'exec')
    manifest = dict(remote_namespace='/home/ubuntu/qeq-full3000-operator-20260912-' + attempt.name,
                    deadline_epoch=time.time() + 3000, bounds=BOUNDS, compile_invocations=0,
                    runtime_sessions=1, full_solver=False, automatic_retry=False,
                    matrix_source='compiled-initializers', qualification_scope='permuted-ordinary-chi-known-answer-v1',
                    initializer_revision='permutation-storage-v1',
                    representation='symmetric-seed0-permutation', permutation_seed=0,
                    permutation_sha256=PERMUTATION_SHA, original_input_arrays_sha256=t.INPUT_SHA,
                    compile_receipt_sha256=prior['receipt'], prelaunch_audit_sha256=t.sha(audit_raw),
                    input_arrays_sha256=INPUT_SHA, local_preflight_sha256=preflight['sha256'],
                    files={n: t.item(v) for n, v in files.items()})
    files['package-manifest.json'] = json.dumps(manifest, indent=2).encode()
    raw = t.pack(files)
    attempt.mkdir(exist_ok=False)
    with (attempt / 'package.tar.gz').open('xb') as f:
        f.write(raw)
    t.save(attempt / 'intent.json', dict(action='full3000_permuted_ordinary_chi_runtime_only', command=t.SSH,
         manifest=manifest, package_sha256=t.sha(raw), prior=prior,
         compile_attempt=str(compiled_attempt.resolve()), local_numerical_preflight=preflight,
         independent_prelaunch_audit=str(prelaunch_path.resolve()), arm_shutdown=False, automatic_retry=False))
    return raw, manifest, prior


def launch(attempt, compiled_attempt, prelaunch_path):
    raw, m, prior = freeze(attempt, compiled_attempt, prelaunch_path)
    job = attempt.name + '-full3000-operator'
    code = '\n'.join(['namespace=' + repr(m['remote_namespace']), 'job=' + repr(job),
        'prior_job=' + repr(prior['job']), 'prior_namespace=' + repr(prior['namespace']),
        'prior_receipt=' + repr(prior['receipt']), 'guard_sha=' + repr(t.GUARD_SHA),
        'deadline_epoch=' + repr(m['deadline_epoch']), 'package_sha=' + repr(t.sha(raw)),
        'package64=' + repr(base64.b64encode(raw).decode()), bootstrap()])
    compile(code, 'preloaded-runtime-bootstrap', 'exec')
    with (attempt / 'bootstrap.py').open('x', encoding='utf8') as f:
        f.write(code)
    for name, path in [('launch-source.py', Path(__file__)), ('transport-source.py', Path(t.__file__)),
                       ('handoff-source.py', Path(d.__file__))]:
        with (attempt / name).open('xb') as f:
            f.write(path.read_bytes())
    start = time.monotonic()
    result = dict(status='FAIL_TRANSPORT', ssh_processes_requested=1, returncode=None,
                  arm_shutdown=False, automatic_retry=False)
    try:
        with (attempt / 'stdout.txt').open('xb') as out, (attempt / 'stderr.txt').open('xb') as err:
            p = subprocess.run(t.SSH, input=code.encode(), stdout=out, stderr=err, timeout=BOUNDS['transport_seconds'])
        result['returncode'] = p.returncode
        t.need(p.returncode == 0, 'SSH failed; no retry')
        lines = (attempt / 'stdout.txt').read_text().splitlines()
        payloads = [json.loads(line[9:]) for line in lines if line.startswith('EVIDENCE ')]
        complete = [json.loads(line[9:]) for line in lines if line.startswith('COMPLETE ')]
        registered = [line[11:] for line in lines if line.startswith('REGISTERED ')]
        t.need(len(payloads) == len(complete) == 1 and registered == [job], 'One complete registered evidence frame')
        payload = payloads[0]
        raw = base64.b64decode(payload['base64'], validate=True)
        t.need(t.item(raw) == dict(bytes=payload['bytes'], sha256=payload['sha256']), 'Archive identity')
        with (attempt / 'evidence.tar.gz').open('xb') as f:
            f.write(raw)
        target = attempt / 'retrieved'
        t.unpack_evidence(raw, target)
        result.update(t.verify_return(target, m, job, complete[0]))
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
    ap.add_argument('--compile-attempt', type=Path, required=True)
    ap.add_argument('--prelaunch-audit', type=Path, required=True)
    a = ap.parse_args()
    if not re.fullmatch(r'permutation-ordinary-runtime-v[1-9][0-9]*', a.attempt):
        ap.error('Fresh permutation-ordinary-runtime-vN required')
    raise SystemExit(launch(HERE / a.attempt, a.compile_attempt, a.prelaunch_audit))
