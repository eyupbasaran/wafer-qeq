"""One compile-only seed-0 permutation operation; never launches on import."""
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
PROJECT = HERE / 'partition_candidate_v1'
PRIOR = 'ordinary-runtime-v1'
RECEIPT = '0c01d31f2e1c9328e2fed6bcf17e4ada554ab8de065d117958025e5ab670778a'
AUDIT_SHA = '9da80782b0e1bb4ce60c50f3d0a6da2c87f3bb6e2832d84285f6e37824271b1a'
AUDIT_LAUNCH_SHA = 'aa850980838074d3aecaf7f3f90f118ae847b035c6b99c55732a2ccae0141fde'
BOUNDS = dict(compile_seconds=1200, runner_seconds=1380, outer_seconds=1440, transport_seconds=1800)
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25, max_local_nnz=1380,
              max_local_nnz_cols=75, max_local_nnz_rows=120, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=120)


def bootstrap():
    code = s.bootstrap()
    code = d.replace_once(code, "str(root/'static_init_remote.py')", "str(root/'permutation_compile_remote.py')")
    code = d.replace_once(code, 'child.wait(timeout=420)', 'child.wait(timeout=1440)')
    code = d.replace_once(code, "need(time.time()+480<deadline_epoch,'Smoke arrived with operation margin')",
                          "need(time.time()+1500<deadline_epoch,'Compile arrived with operation margin')")
    code = d.replace_once(code, "operation=json.loads((root/'operation.json').read_text())",
                          "operation=json.loads((root/'operation.json').read_text())\n"
                          "need(operation['runtime_sessions_requested']==0 and operation['scientific_entrypoints']==0,'Compile-only scope')")
    compile(code, 'permutation-compile-bootstrap', 'exec')
    return code


def verify_prior():
    root = HERE / PRIOR
    r = json.loads(t.regular_bytes(root / 'result.json'))
    i = json.loads(t.regular_bytes(root / 'intent.json'))
    t.need(r['status'] == 'PASS_COMPLETE_RETRIEVAL' and r['returncode'] == 0
           and r['receipt_sha256'] == RECEIPT and r['operation_returncode'] == 0,
           'Prior complete successful runtime retrieval')
    complete = dict(job=r['job'], returncode=r['operation_returncode'],
                    guard_phase='awaiting_results', shutdown_armed=False)
    verified = t.verify_return(root / 'retrieved', i['manifest'], r['job'], complete)
    t.need(verified['receipt_sha256'] == RECEIPT
           and r['job'] == 'ordinary-runtime-v1-full3000-operator'
           and i['manifest']['remote_namespace'] == '/home/ubuntu/qeq-full3000-operator-20260912-ordinary-runtime-v1'
           and verified['operation']['status'] == 'PASS_PRELOADED_ORDINARY_RUNTIME_PROTOCOL_ONLY'
           and verified['operation']['compile_invocations'] == 0
           and verified['operation']['runtime_sessions_requested'] == 1,
           'Exact prior runtime bytes and operation')
    process = json.loads(t.regular_bytes(root / 'retrieved/logs/runtime.status.json'))
    t.need(process['known_terminated'] is True and process['returncode'] == 0,
           'Prior simulator known terminated successfully')
    audit_path = HERE / 'ordinary_known_answer_v1/final-audit-v1/result.json'
    bounded_path = HERE / 'ordinary_known_answer_v1/final-audit-launch-v1/result.json'
    audit_raw = t.regular_bytes(audit_path)
    bounded_raw = t.regular_bytes(bounded_path)
    t.need(t.sha(audit_raw) == AUDIT_SHA and t.sha(bounded_raw) == AUDIT_LAUNCH_SHA,
           'Pinned actual independent numerical audit and bounded launch evidence')
    audit, bounded = json.loads(audit_raw), json.loads(bounded_raw)
    t.need(audit['status'] == 'PASS_FULL3000_SINGLE_ORDINARY_CHI_KNOWN_ANSWER'
           and audit['runtime_receipt_sha256'] == RECEIPT and audit['input_arrays_sha256'] == t.INPUT_SHA
           and len(audit['calls']) == 1 and audit['calls'][0]['numerical']['accepted'] is True
           and audit['calls'][0]['numerical']['entries'] == 3000
           and bounded['passed'] is True and bounded['known_terminated'] is True
           and bounded['returncode'] == 0, 'Prior independent known-answer audit passed')
    return dict(job=r['job'], namespace=i['manifest']['remote_namespace'], receipt=RECEIPT,
                independent_audit_sha256=AUDIT_SHA, independent_audit_launch_sha256=AUDIT_LAUNCH_SHA)


def check_candidate(project):
    from permutation_storage_v1.input_gate import qualify_candidate
    return qualify_candidate(project)


def freeze(attempt):
    t.need(re.fullmatch(r'permutation-compile-v[1-9][0-9]*', attempt.name), 'Fresh permutation-compile-vN name')
    old = verify_prior()
    semantic = check_candidate(PROJECT)
    files = {}
    for path in (PROJECT / 'source').rglob('*'):
        t.need(not path.is_symlink(), 'No candidate source links')
        if path.is_file():
            files['source/' + path.relative_to(PROJECT / 'source').as_posix()] = t.regular_bytes(path)
    t.need(len(files) == 1009, 'Closed source tree with1000 tile modules')
    for destination, path in (
            ('initializer-manifest.json', PROJECT / 'initializer-manifest.json'),
            ('candidate-input-manifest.json', PROJECT / 'input-v1/manifest.json'),
            ('permutation.npz', PROJECT / 'permutation.npz'),
            ('provenance/candidate-generator.py', PROJECT / 'generate.py'),
            ('elf_initializers.py', HERE / 'permutation_storage_v1/elf_initializers.py'),
            ('provenance/candidate-input-gate.py', HERE / 'permutation_storage_v1/input_gate.py'),
            ('permutation_compile_remote.py', HERE / 'permutation_compile_remote.py')):
        files[destination] = t.regular_bytes(path)
    initializer = json.loads(files['initializer-manifest.json'])
    t.need(semantic['status'] == 'PASS_INDEPENDENT_PERMUTATION_COMPILE_INPUT_GATE'
           and semantic['input_archive'] == initializer['input_archive']
           and semantic['initializer_manifest'] == t.item(files['initializer-manifest.json'])
           and semantic['permutation_archive'] == t.item(files['permutation.npz'])
           and semantic['source_files'] == {n[7:]: t.item(v) for n, v in files.items() if n.startswith('source/')},
           'Candidate source/data/permutation identities remained frozen after semantic checks')
    files['provenance/candidate-semantic-gate.json'] = json.dumps(semantic, indent=2).encode()
    original_raw = t.regular_bytes(t.COMPILED / 'retrieval-manifest.json')
    t.need(t.sha(original_raw) == t.COMPILE_RECEIPT, 'Original compile receipt')
    original = json.loads(original_raw)
    for name in ('process_support.py', 'elf_gate.py'):
        data = t.regular_bytes(t.COMPILED / name)
        t.need(t.item(data) == original['files'][name], 'Pinned support ' + name)
        files[name] = data
    for name, data in files.items():
        if name.endswith('.py'):
            compile(data, name, 'exec')
    manifest = dict(remote_namespace='/home/ubuntu/qeq-full3000-operator-20260912-' + attempt.name,
                    deadline_epoch=time.time() + 2400, bounds=BOUNDS,
                    compile_seconds=1200, compile_invocations=1, runtime_sessions=0,
                    scientific_entrypoints=0, matrix_source='compiled-initializers',
                    representation='symmetric-seed0-permutation', permutation_seed=0,
                    params=PARAMS, prior_receipt_sha256=RECEIPT,
                    original_input_arrays_sha256=t.INPUT_SHA,
                    input_arrays_sha256=initializer['input_archive']['sha256'],
                    input_archive=initializer['input_archive'],
                    permutation_archive_sha256=t.sha(files['permutation.npz']),
                    initializer_manifest_sha256=t.sha(files['initializer-manifest.json']),
                    semantic_gate_sha256=t.sha(files['provenance/candidate-semantic-gate.json']),
                    files={n: t.item(data) for n, data in files.items()})
    t.need(manifest['input_arrays_sha256'] != t.INPUT_SHA, 'Candidate must not masquerade as original input')
    files['package-manifest.json'] = json.dumps(manifest, indent=2).encode()
    raw = t.pack(files)
    attempt.mkdir(exist_ok=False)
    with (attempt / 'package.tar.gz').open('xb') as f:
        f.write(raw)
    t.save(attempt / 'intent.json', dict(action='full3000_seed0_permutation_compile_only', manifest=manifest,
             package_sha256=t.sha(raw), prior=old, arm_shutdown=False, acknowledge_current_guard=False,
             automatic_retry=False, compiler_invocations=1, runtime_sessions=0))
    return raw, manifest, old


def launch(attempt):
    raw, m, old = freeze(attempt)
    job = attempt.name + '-full3000-operator'
    code = '\n'.join(['namespace=' + repr(m['remote_namespace']), 'job=' + repr(job),
        'prior_job=' + repr(old['job']), 'prior_namespace=' + repr(old['namespace']),
        'prior_receipt=' + repr(old['receipt']), 'guard_sha=' + repr(t.GUARD_SHA),
        'deadline_epoch=' + repr(m['deadline_epoch']), 'package_sha=' + repr(t.sha(raw)),
        'package64=' + repr(base64.b64encode(raw).decode()), bootstrap()])
    compile(code, 'permutation-compile-launch', 'exec')
    with (attempt / 'bootstrap.py').open('x', encoding='utf8') as f:
        f.write(code)
    for name, path in [('launch-source.py', Path(__file__)), ('transport-source.py', Path(t.__file__)),
                       ('smoke-source.py', Path(s.__file__)), ('handoff-source.py', Path(d.__file__))]:
        with (attempt / name).open('xb') as f:
            f.write(t.regular_bytes(path))
    start = time.monotonic()
    result = dict(status='FAIL_TRANSPORT', ssh_processes_requested=1, returncode=None,
                  arm_shutdown=False, acknowledge_current_guard=False, automatic_retry=False)
    try:
        with (attempt / 'stdout.txt').open('xb') as out, (attempt / 'stderr.txt').open('xb') as err:
            process = subprocess.run(t.SSH, input=code.encode(), stdout=out, stderr=err,
                                     timeout=BOUNDS['transport_seconds'])
        result['returncode'] = process.returncode
        t.need(process.returncode == 0, 'SSH failed; no retry')
        lines = (attempt / 'stdout.txt').read_text().splitlines()
        frames = [json.loads(line[9:]) for line in lines if line.startswith('EVIDENCE ')]
        complete = [json.loads(line[9:]) for line in lines if line.startswith('COMPLETE ')]
        registered = [line[11:] for line in lines if line.startswith('REGISTERED ')]
        t.need(len(frames) == len(complete) == 1 and registered == [job], 'One complete registered evidence frame')
        payload = frames[0]
        data = base64.b64decode(payload['base64'], validate=True)
        t.need(t.item(data) == dict(bytes=payload['bytes'], sha256=payload['sha256']), 'Returned archive identity')
        with (attempt / 'evidence.tar.gz').open('xb') as f:
            f.write(data)
        target = attempt / 'retrieved'
        t.unpack_evidence(data, target)
        verified = s.verify_return(target, m, job, complete[0])
        t.need(verified['operation']['runtime_sessions_requested'] == 0
               and verified['operation']['scientific_entrypoints'] == 0, 'No runtime in compile-only evidence')
        result.update(verified)
        result['status'] = 'PASS_COMPLETE_RETRIEVAL'
    except BaseException as error:
        result['error'] = repr(error)
    result['wall_seconds'] = time.monotonic() - start
    t.save(attempt / 'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_COMPLETE_RETRIEVAL' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--attempt', required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'permutation-compile-v[1-9][0-9]*', args.attempt):
        parser.error('Fresh permutation-compile-vN required')
    raise SystemExit(launch(HERE / args.attempt))
